"""Regional analysis on the existing AOI, separated at latitude -6.4 degrees.
This is a geographical partition of the study AOI, not administrative boundaries.
Run: python -m src.analyze_regional
"""
from contextlib import ExitStack
from pathlib import Path
import csv
import hashlib
import json
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from rasterio.windows import Window
from shapely.geometry import shape, mapping, box
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parents[1]
YEARS=list(range(2019,2026))
REGIONS=['mainland','bawean']
NODATA=-9999

def read_csv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def read_json(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()

def grid(d): return d.crs,d.transform,d.width,d.height

def div(a,b): return float(a)/float(b) if b else None

def close(a,b,name):
    if not np.isclose(float(a),float(b),rtol=0,atol=1e-6):
        raise ValueError(f'{name}: {a} != {b}')

def save(p,rows):
    temp=p.with_suffix('.csv.tmp')
    with temp.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    temp.replace(p)

def main(root=ROOT):
    cfg=read_json(root/'config/project.json')
    if cfg['run_id']!='gresik-v2' or cfg['years']!=YEARS: raise ValueError('Expected gresik-v2 and 2019-2025')
    tables=root/'outputs/tables'; rasters=root/'outputs/rasters'
    qa={int(r['year']):r for r in read_csv(tables/'annual_raster_qa.csv')}
    annual={int(r['year']):r for r in read_csv(tables/'annual.csv')}
    common={int(r['year']):r for r in read_csv(tables/'annual_common_valid.csv')}
    overlap={int(r['year']):r for r in read_csv(tables/'rf_gmw_overlap.csv')}
    change=read_json(tables/'change.json')
    paths=[rasters/f'annual_{y}.tif' for y in YEARS]
    for y,p in zip(YEARS,paths):
        if qa[y]['status']!='PASS' or sha(p)!=qa[y]['annual_sha256'] or overlap[y]['annual_sha256']!=qa[y]['annual_sha256']:
            raise ValueError(f'{y}: QA hash mismatch')
        ref=root/f'data/processed/reference/mangrove_gresik_{y}.gpkg'
        if sha(ref)!=overlap[y]['reference_sha256']: raise ValueError(f'{y}: GMW reference changed')
    # Count pixels, not rounded areas. Order of annual counts: valid, mangrove, common mangrove, neither, RF only, GMW only, overlap.
    counts=np.zeros((2,7,7),dtype=np.int64)
    sums=np.zeros((2,7,4),dtype=np.float64) # NDVI/EVI observed and fixed coverage
    region_n=np.zeros(2,dtype=np.int64); fixed_n=np.zeros(2,dtype=np.int64)
    transitions=np.zeros((2,4),dtype=np.int64) # neither, gain, loss, stable
    delta=np.zeros((2,2),dtype=np.float64)
    with ExitStack() as st:
        ds=[st.enter_context(rasterio.open(p)) for p in paths]
        os=[st.enter_context(rasterio.open(rasters/f'reference_overlap/rf_gmw_{y}.tif')) for y in YEARS]
        first=ds[0]; t=first.transform
        if str(first.crs)!=cfg['crs'] or not np.allclose([t.a,t.b,t.d,t.e],[20,0,0,-20],rtol=0,atol=1e-8): raise ValueError('Unexpected raster grid')
        for d in ds+os:
            if grid(d)!=grid(first) or d.nodata!=NODATA: raise ValueError(f'Grid/NoData mismatch: {d.name}')
        if any(d.count!=4 for d in ds) or any(d.count!=1 for d in os): raise ValueError('Band count mismatch')
        pixel_ha=abs(t.a*t.e)/10000
        geometries=[f['geometry'] for f in read_json(root/cfg['aoi'])['features']]
        area=unary_union([shape(g) for g in geometries])
        if not area.is_valid or area.is_empty: raise ValueError('Invalid AOI')
        # Same latitude split as the project's preprocessing maps; no clipping of AOI extent.
        zones=[area.intersection(box(-180,-90,180,-6.4)),area.intersection(box(-180,-6.4,180,90))]
        if any(z.is_empty or z.geom_type not in ('Polygon','MultiPolygon') for z in zones): raise ValueError('Expected two polygonal regions')
        def mask(geoms):
            return geometry_mask([transform_geom('EPSG:4326',first.crs,g) for g in geoms],out_shape=(first.height,first.width),transform=t,invert=True)
        roi=mask(geometries); masks=[mask([mapping(z)]) for z in zones]
        if (masks[0]&masks[1]).any() or not np.array_equal(masks[0]|masks[1],roi): raise ValueError('Regional partition is not identical to original AOI')
        for y0 in range(0,first.height,512):
            for x0 in range(0,first.width,512):
                w=Window(x0,y0,min(512,first.width-x0),min(512,first.height-y0)); sl=np.s_[y0:y0+int(w.height),x0:x0+int(w.width)]
                if not roi[sl].any(): continue
                a=[d.read(window=w) for d in ds]; o=[d.read(1,window=w) for d in os]
                valid=[roi[sl]&np.isin(z[0],[0,1])&np.isfinite(z).all(axis=0)&(z!=NODATA).all(axis=0)&(z[3]>0) for z in a]
                mang=[v&(z[0]==1) for v,z in zip(valid,a)]
                fixed=np.logical_and.reduce(valid)
                for i in range(7):
                    if not np.array_equal(np.isin(o[i],[0,1,2,3]),valid[i]) or not np.array_equal(np.isin(o[i],[1,3]),mang[i]) or not np.isin(o[i],[0,1,2,3,NODATA]).all(): raise ValueError(f'{YEARS[i]}: overlap raster inconsistent with annual raster')
                for r,m in enumerate(masks):
                    z=m[sl]; region_n[r]+=int(z.sum()); fixed_n[r]+=int((z&fixed).sum())
                    for i in range(7):
                        v=z&valid[i]; mg=z&mang[i]; fm=mg&fixed
                        counts[r,i,:3]+=[v.sum(),mg.sum(),fm.sum()]
                        counts[r,i,3:]+=np.bincount(o[i][v],minlength=4)
                        sums[r,i]+=[a[i][1][mg].sum(dtype=np.float64),a[i][2][mg].sum(dtype=np.float64),a[i][1][fm].sum(dtype=np.float64),a[i][2][fm].sum(dtype=np.float64)]
                    c=z&valid[0]&valid[-1]; st_m=c&mang[0]&mang[-1]
                    transitions[r]+=[(c&~mang[0]&~mang[-1]).sum(),(c&~mang[0]&mang[-1]).sum(),(c&mang[0]&~mang[-1]).sum(),st_m.sum()]
                    delta[r]+=[np.subtract(a[-1][b][st_m],a[0][b][st_m],dtype=np.float64).sum() for b in (1,2)]
    if not region_n.all(): raise ValueError('Empty regional AOI')
    for i,y in enumerate(YEARS):
        v,m,f,n,rf,gm,b=counts[:,i].sum(axis=0)
        for a,key in [(v,'valid_ha'),(m,'mangrove_ha')]: close(a*pixel_ha,annual[y][key],f'{y} {key}')
        close(f*pixel_ha,common[y]['common_mangrove_ha'],f'{y} common mangrove')
        close(fixed_n.sum()*pixel_ha,common[y]['common_valid_ha'],f'{y} common valid')
        for a,key in [(n,'neither_ha'),(rf,'rf_only_ha'),(gm,'gmw_only_ha'),(b,'overlap_ha')]: close(a*pixel_ha,overlap[y][key],f'{y} {key}')
        for j,key in enumerate(['ndvi_mean','evi_mean']): close(div(sums[:,i,j].sum(),m),annual[y][key],f'{y} {key}')
    n,g,l,s=transitions.sum(axis=0)
    for a,key in [(n,'stable_non_ha'),(g,'gain_ha'),(l,'loss_ha'),(s,'stable_mangrove_ha'),(g-l,'net_ha'),(n+g+l+s,'comparable_ha')]: close(a*pixel_ha,change[key],key)
    for j,key in enumerate(['stable_ndvi_delta','stable_evi_delta']): close(div(delta[:,j].sum(),s),change[key],key)
    rows=[]; changes=[]
    for r,name in enumerate(REGIONS):
        for i,y in enumerate(YEARS):
            v,m,f,n,rf,gm,b=map(int,counts[r,i]); ss=sums[r,i]
            rows.append(dict(region=name,year=y,aoi_grid_ha=region_n[r]*pixel_ha,valid_ha=v*pixel_ha,coverage_pct=div(100*v,region_n[r]),mangrove_ha=m*pixel_ha,ndvi_mean=div(ss[0],m),evi_mean=div(ss[1],m),common_valid_ha=fixed_n[r]*pixel_ha,common_coverage_pct=div(100*fixed_n[r],region_n[r]),common_mangrove_ha=f*pixel_ha,common_ndvi_mean=div(ss[2],f),common_evi_mean=div(ss[3],f),gmw_grid_valid_ha=(gm+b)*pixel_ha,overlap_ha=b*pixel_ha,rf_only_ha=rf*pixel_ha,gmw_only_ha=gm*pixel_ha,neither_ha=n*pixel_ha,jaccard_iou=div(b,rf+gm+b)))
        n,g,l,s=map(int,transitions[r]); c=n+g+l+s
        changes.append(dict(region=name,start_year=2019,end_year=2025,comparable_ha=c*pixel_ha,comparable_coverage_pct=div(100*c,region_n[r]),start_mangrove_ha=(s+l)*pixel_ha,end_mangrove_ha=(s+g)*pixel_ha,gain_ha=g*pixel_ha,loss_ha=l*pixel_ha,stable_mangrove_ha=s*pixel_ha,stable_non_ha=n*pixel_ha,net_ha=(g-l)*pixel_ha,net_pct=div(100*(g-l),s+l),stable_ndvi_delta=div(delta[r,0],s),stable_evi_delta=div(delta[r,1],s)))
        print(f'{name}: AOI grid={region_n[r]*pixel_ha:.2f} | common valid={fixed_n[r]*pixel_ha:.2f} | gain={g*pixel_ha:.2f} | loss={l*pixel_ha:.2f} | net={(g-l)*pixel_ha:.2f} ha')
    save(tables/'regional_annual.csv',rows); save(tables/'regional_change.csv',changes)
    print('PASS: regional sums match annual, common valid, overlap, and endpoint change tables.')
    print('Saved regional_annual.csv and regional_change.csv. No raster modified.')

if __name__=='__main__': main()

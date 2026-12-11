"""Export verified S2 results into data/pro_s2; keep S1 data intact."""
import csv, json, hashlib, shutil, tempfile, os
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import calculate_default_transform, reproject, Resampling, transform_bounds, transform_geom
from rasterio.windows import Window
from PIL import Image
from .common import ROOT, config, read_json, write_json

COLORS={"classification":{0:(0,0,0,0),1:(62,220,103,255)},"full":{0:(181,171,135,125),1:(62,220,103,255)},"change":{0:(0,0,0,0),1:(77,223,103,255),2:(236,83,65,255),3:(17,128,87,255)},"overlap":{0:(0,0,0,0),1:(236,166,59,255),2:(75,147,219,255),3:(28,180,107,255)}}

def table(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        def cell(v):
            if not v: return None
            try: return float(v)
            except ValueError: return v
        return [{k:cell(v) for k,v in r.items()} for r in csv.DictReader(f)]

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def export_layer(ds, band, window, mask, kind, target):
    a=ds.read(band,window=window).astype('float32'); a[~mask|~np.isfinite(a)|(a==ds.nodata)]=-9999
    src_tr=ds.window_transform(window)
    bounds=rasterio.transform.array_bounds(a.shape[0],a.shape[1],src_tr)
    tr,w,h=calculate_default_transform(ds.crs,'EPSG:3857',a.shape[1],a.shape[0],*bounds)
    # Separate regional windows, native-scale display; cap only very large windows.
    factor=max(1,max(w,h)/3000); nw,nh=max(1,round(w/factor)),max(1,round(h/factor)); tr=tr*tr.scale(w/nw,h/nh)
    dest=np.full((nh,nw),-9999,dtype='float32')
    reproject(a,dest,src_transform=src_tr,src_crs=ds.crs,src_nodata=-9999,dst_transform=tr,dst_crs='EPSG:3857',dst_nodata=-9999,resampling=Resampling.nearest)
    rgba=np.zeros((nh,nw,4),dtype='uint8'); valid=np.isfinite(dest)&(dest!=-9999)
    if kind in COLORS:
        for val,color in COLORS[kind].items():rgba[dest==val]=color
    else:
        if kind=='count':
            t=np.clip(dest[valid]/70,0,1); low=np.array([126,79,166]); high=np.array([244,217,81])
        else:
            t=np.clip((dest[valid]+.2)/1.2,0,1); low=np.array([209,155,91]);high=np.array([20,135,65])
        rgba[valid,:3]=(low[None,:]*(1-t[:,None])+high[None,:]*t[:,None]).astype('uint8');rgba[valid,3]=255
    Image.fromarray(rgba).save(target,optimize=True)
    west,south,east,north=transform_bounds('EPSG:3857','EPSG:4326',*rasterio.transform.array_bounds(nh,nw,tr))
    return [[south,west],[north,east]]

def main():
    cfg=config(); exp=ROOT/'outputs/experiments/s2_topography'; root=exp/'final_analysis'; tabs=root/'tables'; ras=root/'rasters'; years=cfg['years']
    manifest=read_json(root/'manifest.json')
    if manifest['status']!='exploratory_results' or manifest['years']!=years:raise ValueError('S2 final analysis mismatch')
    for p,h in manifest['outputs_sha256'].items():
        if digest(root/p)!=h:raise ValueError(f'S2 checksum changed: {p}')
    spec=read_json(ROOT/'outputs/models/model_spec.json')
    for p,h in spec['signature'].items():
        if digest(ROOT/p)!=h:raise ValueError(f'Locked input changed: {p}')
    annual=table(tabs/'annual.csv'); change=read_json(tabs/'change.json'); metrics=[]
    for y in years:
        record=exp/f'validation_{y}.json'
        if digest(record)!=manifest['inputs'][str(y)]['validation_sha256']:raise ValueError(f'Validation checksum changed: {y}')
        metrics.append(dict(read_json(record)['S2'],year=y))
    print('S2 final analysis and validation checksums verified')
    if [int(r['year']) for r in annual]!=years:raise ValueError('Annual years mismatch')
    aoi=read_json(ROOT/cfg['aoi']); parent=ROOT/'web/public/data'; parent.mkdir(parents=True,exist_ok=True)
    target=parent/'pro_s2'; work=Path(tempfile.mkdtemp(prefix='.pro-s2-',dir=parent))
    try:
        with rasterio.open(ras/f'annual_{years[0]}.tif') as ds:
            grid=(ds.crs,ds.transform,ds.width,ds.height); geoms=[transform_geom('EPSG:4326',ds.crs,f['geometry']) for f in aoi['features']]
            mask=geometry_mask(geoms,out_shape=(ds.height,ds.width),transform=ds.transform,invert=True)
            # split at -6.4 degrees by pixel-center latitude (same rule as regional analysis)
            from pyproj import Transformer
            rows,cols=np.nonzero(mask); xs,ys=rasterio.transform.xy(ds.transform,rows,cols)
            _,lat=Transformer.from_crs(ds.crs,'EPSG:4326',always_xy=True).transform(xs,ys)
            zones={}
            for region,sel in [('mainland',np.asarray(lat)<-6.4),('bawean',np.asarray(lat)>=-6.4)]:
                rr,cc=rows[sel],cols[sel]; r0,r1,c0,c1=rr.min(),rr.max()+1,cc.min(),cc.max()+1
                win=Window(int(c0),int(r0),int(c1-c0),int(r1-r0)); m=np.zeros((int(win.height),int(win.width)),bool);m[rr-r0,cc-c0]=True;zones[region]=(win,m)
        layers=[]
        def add(path,kind,band,year):
            with rasterio.open(path) as ds:
                if (ds.crs,ds.transform,ds.width,ds.height)!=grid:raise ValueError(f'Grid mismatch {path}')
                for region,(win,m) in zones.items():
                    name=f'{kind}_{year or "endpoint"}_{region}.png';bounds=export_layer(ds,band,win,m,kind,work/name);layers.append(dict(id=name,year=year,kind=kind,region=region,url=name,bounds=bounds))
        for y,row in zip(years,annual):
            p=ras/f'annual_{y}.tif'
            with rasterio.open(p) as ds:
                if ds.count!=4 or ds.nodata!=-9999 or (ds.crs,ds.transform,ds.width,ds.height)!=grid:raise ValueError(f'Invalid raster {p}')
                a=ds.read(1); area=(mask&(a==1)).sum()*.04
                if abs(area-row['mangrove_ha'])>.001 or np.any(mask&~np.isin(a,[0,1,-9999])):raise ValueError(f'Annual QA mismatch {y}')
            for kind,b in [('classification',1),('full',1),('ndvi',2),('evi',3),('count',4)]:add(p,kind,b,y)
            op=ras/'reference_overlap'/f'rf_gmw_{y}.tif'
            if op.exists():add(op,'overlap',1,y)
            print('Web overlays:',y,flush=True)
        add(ras/f'change_{change["start_year"]}_{change["end_year"]}.tif','change',1,None)
        shutil.copy2(ROOT/cfg['aoi'],work/'aoi.geojson')
        admin=ROOT/'data/processed/aoi/admin_gresik.geojson'
        if admin.exists():shutil.copy2(admin,work/'admin.geojson')
        extras={}; downloads=[]
        for name in ['annual','annual_common_valid','change_pairs','regional_annual','regional_common_valid','regional_change_pairs','regional_overlap','rf_gmw_overlap','model_comparison','validation_comparison']:
            p=tabs/f'{name}.csv'
            shutil.copy2(p,work/p.name); downloads.append(p.name); extras[name]=table(p)
        # Preserve existing frontend's regional view schema, without changing original analysis CSVs.
        for r in extras['regional_annual']:
            key=(r['region'],r['year'])
            for name in ('regional_common_valid','regional_overlap'):
                match=next(x for x in extras[name] if (x['region'],x['year'])==key)
                for k,v in match.items():
                    if k not in r:r[k]=v
        shutil.copy2(tabs/'change.json',work/'change.json'); downloads.append('change.json')
        shutil.copy2(root/'manifest.json',work/'analysis_manifest.json'); downloads.append('analysis_manifest.json')
        figures=exp/'final_figures'
        if figures.is_dir():
            for f in sorted(figures.rglob('*.png')):
                rel=Path('figures')/f.relative_to(figures); (work/rel).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,work/rel);downloads.append(rel.as_posix())
        write_json(work/'manifest.json',dict(schema_version=1,status='results',run_id=manifest['run_id'],model='S2',evaluation='exploratory_validation',aoi='aoi.geojson',admin='admin.geojson' if admin.exists() else None,annual=annual,change=change,metrics=metrics,layers=layers,extras=extras,downloads=downloads))
        old=parent/'pro_s2.previous'
        if old.exists():shutil.rmtree(old)
        if target.exists():target.rename(old)
        try:work.rename(target)
        except Exception:
            if old.exists():old.rename(target)
            raise
        if old.exists():shutil.rmtree(old)
        print('WebGIS S2 ready:',target)
    finally:
        if work.exists():shutil.rmtree(work)
if __name__=='__main__':main()

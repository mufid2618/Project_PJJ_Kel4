"""Read-only QA for additional pilot years. Run: python -m src.analyze_topography_pilots --years 2019 2022."""
import argparse
from pathlib import Path
import csv, json, hashlib
import numpy as np
import rasterio
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom, transform
from rasterio.windows import Window
from shapely.geometry import shape, mapping, box
from shapely.ops import unary_union
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch

ROOT=Path(__file__).resolve().parents[1]
N=-9999
BANDS=['class_s1_matched','class_s2','elevation_m','slope_deg','NDVI','EVI','valid_count']
MODELS=['s1_original','s1_matched','s2']
def readj(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def readc(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()
def save(p,rows):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def grid(d): return d.crs,d.transform,d.width,d.height
def available(a): return np.isfinite(a)&(a!=N)
def area(m): return round(int(m.sum())*.04,2)
def ratio(a,b): return a/b if b else None

def inspect(a,p):
    """NaN is accepted only as all-band missing, never as valid data."""
    ok=available(p); v=ok.all(axis=0); original=available(a).all(axis=0)
    issues=dict(infinite=int(np.isinf(p).sum()),partial_nodata=int((ok.any(axis=0)&~v).sum()),
        invalid_class=int((ok[:2]&~np.isin(p[:2],[0,1])).sum()),
        outside_baseline=int((v&~original).sum()),bad_slope=int((v&((p[3]<0)|(p[3]>90))).sum()),
        bad_ndvi=int((v&(np.abs(p[4])>1.00001)).sum()),bad_count=int((v&((p[6]<3)|(p[6]!=np.round(p[6])))).sum()))
    common=v&original
    for key, i,j in [('ndvi_mismatch',4,1),('evi_mismatch',5,2),('count_mismatch',6,3)]:
        z=p[i][common]; k=a[j][common]
        issues[key]=int((~(z==k if i==6 else np.isclose(z,k,rtol=1e-5,atol=1e-5))).sum())
    return issues,original,v

def stats(region,roi,a,p,o):
    _,orig,v=inspect(a,p); orig &=roi; paired=v&orig
    gmw=np.isin(o,[2,3]); m=[a[0]==1,p[0]==1,p[1]==1]
    if not np.array_equal(np.isin(o,[0,1,2,3])&roi,orig) or not np.array_equal(np.isin(o,[1,3])&roi,orig&m[0]):
        raise ValueError('Overlap raster differs from S1 baseline in '+region)
    rows=[]; union=area(paired); base=area(orig); gmw_ha=area(paired&gmw)
    for name,c in zip(MODELS,m):
        both=area(paired&c&gmw); rf=area(paired&c&~gmw); g=area(paired&~c&gmw)
        rows.append(dict(region=region,model=name,aoi_ha=area(roi),s1_original_valid_ha=base,paired_valid_ha=union,
            retained_pct=ratio(100*union,base),missing_ha=area(orig&~paired),s1_original_mangrove_lost_support_ha=area(orig&~paired&m[0]),
            mangrove_ha=area(paired&c),gmw_valid_ha=gmw_ha,overlap_ha=both,rf_only_ha=rf,gmw_only_ha=g,jaccard_iou=ratio(both,both+rf+g),
            mangrove_elev_0_10_ha=area(paired&c&(p[2]>=0)&(p[2]<=10)),mangrove_elev_gt_10_ha=area(paired&c&(p[2]>10)),
            mangrove_elev_gt_30_ha=area(paired&c&(p[2]>30)),mangrove_elev_gt_50_ha=area(paired&c&(p[2]>50))))
    trans=dict(region=region,paired_valid_ha=union,removed_mangrove_ha=area(paired&m[1]&~m[2]),added_mangrove_ha=area(paired&~m[1]&m[2]),
        retained_mangrove_ha=area(paired&m[1]&m[2]),removed_rf_only_ha=area(paired&m[1]&~m[2]&~gmw),removed_overlap_ha=area(paired&m[1]&~m[2]&gmw),
        added_gmw_ha=area(paired&~m[1]&m[2]&gmw),added_outside_gmw_ha=area(paired&~m[1]&m[2]&~gmw),
        original_vs_matched_disagreement_ha=area(paired&(m[0]!=m[1])))
    return rows,trans,paired,m,orig

def draw(path,region,roi,p,paired,m,orig,extent,year):
    fig,axs=plt.subplots(2,3,figsize=(14,9),layout='constrained')
    colors=['#e4e2d7','#1a754b','#9a9fa3']; cm=ListedColormap(colors); cm.set_bad('#ffffff')
    for ax,c,title in zip(axs[0],m,['S1 original (paired)','S1 matched','S2 topografi']):
        z=np.where(roi,np.where(paired,c.astype(int),2),-1)
        ax.imshow(np.ma.masked_equal(z,-1),cmap=cm,vmin=0,vmax=2,extent=extent,interpolation='nearest'); ax.set_title(title)
    z=np.where(roi,np.where(paired,m[1].astype(int)+2*m[2].astype(int),4),-1)
    c=ListedColormap(['#e4e2d7','#d77b35','#409cc0','#1a754b','#9a9fa3']); c.set_bad('#ffffff')
    axs[1,0].imshow(np.ma.masked_equal(z,-1),cmap=c,vmin=0,vmax=4,extent=extent,interpolation='nearest');axs[1,0].set_title('Perubahan S1 matched → S2')
    for ax,band,title in [(axs[1,1],2,'Elevasi (m)'),(axs[1,2],3,'Slope (derajat)')]:
        im=ax.imshow(np.ma.masked_where(~paired,p[band]),cmap='terrain' if band==2 else 'viridis',extent=extent,interpolation='nearest'); fig.colorbar(im,ax=ax,shrink=.7);ax.set_title(title)
    for ax in axs.ravel(): ax.set_xlabel('Easting (m)');ax.set_ylabel('Northing (m)');ax.ticklabel_format(style='plain',useOffset=False)
    fig.suptitle(f'PILOT {year} | {region.upper()} | Grid 20 m | EPSG:32749',fontweight='bold')
    fig.legend(handles=[Patch(color=co,label=la) for co,la in zip(['#e4e2d7','#1a754b','#d77b35','#409cc0','#9a9fa3'],['Non-mangrove','Mangrove / tetap','S1 saja (dihapus)','S2 saja (ditambah)','Tidak valid bersama'])],loc='outside lower center',ncol=3,fontsize=9)
    fig.savefig(path,dpi=160);plt.close(fig)

def review(year, root=ROOT):
    cfg=readj(root/'config/project.json'); out=root/'outputs/experiments/s2_topography'; tables=root/'outputs/tables'; rasters=root/'outputs/rasters'
    ap=rasters/f'annual_{year}.tif'; pp=out/f'rasters/s2_pilot_{year}.tif'; op=rasters/f'reference_overlap/rf_gmw_{year}.tif'
    task=readj(out/f'task_s2_pilot_{year}.json'); record=out/f'validation_{year}.json'; spec=readj(root/'outputs/models/model_spec.json')
    if cfg['run_id']!='gresik-v2' or task['year']!=year or task['bands']!=BANDS or task['signature']!=spec['signature'] or sha(record)!=task['validation_sha256']: raise ValueError('Pilot task/validation metadata mismatch')
    for path,h in spec['signature'].items():
        if sha(root/path.replace('\\','/'))!=h: raise ValueError('Locked input changed: '+path)
    qa=next(r for r in readc(tables/'annual_raster_qa.csv') if r['year']==str(year))
    if qa['status']!='PASS' or sha(ap)!=qa['annual_sha256']: raise ValueError('S1 QA checksum mismatch')
    ref=next(r for r in readc(tables/'rf_gmw_overlap.csv') if r['year']==str(year))
    if ref['annual_sha256']!=qa['annual_sha256'] or sha(root/f'data/processed/reference/mangrove_gresik_{year}.gpkg')!=ref['reference_sha256']: raise ValueError('Reference provenance mismatch')
    result=out/f'pilot_review_{year}'; result.mkdir(exist_ok=False)
    qc={}; totals={'original_valid_pixels':0,'paired_valid_pixels':0,'nan_values':0}; rows=[]; transitions=[]; audits=[]
    with rasterio.open(ap) as ad,rasterio.open(pp) as pd,rasterio.open(op) as od:
        if grid(ad)!=grid(pd) or grid(ad)!=grid(od) or (ad.count,pd.count,od.count)!=(4,7,1) or str(pd.crs)!='EPSG:32749' or any(d.nodata!=N for d in [ad,pd,od]) or any(t!='float32' for t in pd.dtypes): raise ValueError('Raster metadata/grid mismatch')
        if any(d and d!=b for d,b in zip(pd.descriptions,BANDS)): raise ValueError('Pilot band order mismatch')
        if not np.allclose([pd.transform.a,pd.transform.b,pd.transform.d,pd.transform.e],[20,0,0,-20]): raise ValueError('Unexpected grid resolution')
        for y in range(0,pd.height,512):
            for x in range(0,pd.width,512):
                w=Window(x,y,min(512,pd.width-x),min(512,pd.height-y)); a=ad.read(window=w); p=pd.read(window=w)
                issues,orig,v=inspect(a,p)
                for k,n in issues.items(): qc[k]=qc.get(k,0)+n
                totals['original_valid_pixels']+=int(orig.sum());totals['paired_valid_pixels']+=int(v.sum());totals['nan_values']+=int(np.isnan(p).sum())
        report=dict(year=year,status='FAIL' if any(qc.values()) or not totals['paired_valid_pixels'] else 'PASS',**qc,**totals,pilot_sha256=sha(pp),annual_sha256=qa['annual_sha256'],overlap_sha256=sha(op),band_names_present=all(pd.descriptions),note='NaN on wholly missing pixels accepted; no files modified. Task metadata is not proof of raster provenance.')
        (result/'qa.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('QA:',report)
        if report['status']!='PASS': raise SystemExit('QA FAILED: inspect qa.json before interpreting results.')
        geom=unary_union([shape(f['geometry']) for f in readj(root/cfg['aoi'])['features']])
        for region,zone in [('mainland',box(-180,-90,180,-6.4)),('bawean',box(-180,-6.4,180,90))]:
            g=transform_geom('EPSG:4326',pd.crs,mapping(geom.intersection(zone))); w=geometry_window(pd,[g]); t=pd.window_transform(w)
            roi=geometry_mask([g],out_shape=(int(w.height),int(w.width)),transform=t,invert=True)
            a=ad.read(window=w);p=pd.read(window=w);o=od.read(1,window=w)
            rs,ts,paired,m,orig=stats(region,roi,a,p,o);rows.extend(rs);transitions.append(ts)
            l,b,r,top=rasterio.windows.bounds(w,pd.transform);draw(result/f'comparison_{region}.png',region,roi,p,paired,m,orig,(l,r,b,top),year)
            print(region, 'retained:',rs[0]['retained_pct'], 'S1 matched:',rs[1]['mangrove_ha'],'S2:',rs[2]['mangrove_ha'],'IoU matched/S2:',rs[1]['jaccard_iou'],rs[2]['jaccard_iou'])
    # Regional sums must reconcile with previous AOI statistics before publishing results.
    prev=next(r for r in readc(tables/'annual.csv') if r['year']==str(year))
    if abs(sum(r['s1_original_valid_ha'] for r in rows if r['model']=='s1_original')-float(prev['valid_ha']))>1e-5: raise ValueError('AOI partition differs from annual baseline')
    save(result/'regional_comparison.csv',rows);save(result/'class_transitions.csv',transitions)
    print('Saved:',result,'\nDescriptive paired comparison only; GMW is not independent truth. High-elevation bins are diagnostics, not classification thresholds.')
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--years',nargs='+',type=int,default=[2019,2022])
    args=parser.parse_args()
    cfg=readj(ROOT/'config/project.json')
    if len(set(args.years))!=len(args.years) or not set(args.years)<=set(cfg['pilot_years'])-{2025}:
        parser.error('Choose additional pilot years only (2019, 2022); keep 2025 review unchanged.')
    out=ROOT/'outputs/experiments/s2_topography'
    for year in args.years:
        if (out/f'pilot_review_{year}').exists():
            raise FileExistsError(f'Existing review for {year}; archive it before rerunning.')
        for file in (out/f'rasters/s2_pilot_{year}.tif',out/f'task_s2_pilot_{year}.json',out/f'validation_{year}.json'):
            if not file.is_file(): raise FileNotFoundError(file)
    for year in args.years:
        print(f'=== PILOT {year} ===',flush=True)
        review(year)

if __name__=='__main__': main()

"""Offline final S2 exploratory analysis. Run from project root: python -m src.analyze_s2_final
Never changes locked S1, pilot rasters or web data. Outputs a separate final_analysis directory.
"""
from pathlib import Path
from contextlib import ExitStack
import csv, json, hashlib, tempfile, shutil
import numpy as np
import rasterio as rio
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom
from rasterio.windows import Window
from shapely.geometry import shape, mapping, box
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parents[1]
YEARS=list(range(2019,2026)); N=-9999; PIX=.04
BANDS=('class_s1_matched','class_s2','elevation_m','slope_deg','NDVI','EVI','valid_count')
def readj(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def writej(p,obj): p.write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf-8')
def readc(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def writec(p,rows):
    with p.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def area(mask): return round(int(mask.sum())*PIX,2)
def mean(a,m): return float(np.mean(a[m],dtype=np.float64)) if m.any() else None
def valid(a): return (np.isfinite(a)&(a!=N)).all(axis=0)
def grid(ds): return ds.crs,ds.transform,ds.width,ds.height
def windows(ds):
    for y in range(0,ds.height,512):
        for x in range(0,ds.width,512): yield Window(x,y,min(512,ds.width-x),min(512,ds.height-y))
def annual(a,roi,year):
    v=valid(a)&roi;m=v&(a[0]==1)
    return dict(year=year,valid_ha=area(v),mangrove_ha=area(m),coverage_pct=100*v.sum()/roi.sum(),ndvi_mean=mean(a[1],m),evi_mean=mean(a[2],m))
def changes(a,b,roi,y,z):
    v=valid(a)&valid(b)&roi; m=a[0]==1;n=b[0]==1
    gain=v&~m&n; loss=v&m&~n; stable=v&m&n; non=v&~m&~n
    out=np.full(v.shape,N,dtype=np.int16)
    for i,k in enumerate((non,gain,loss,stable)):out[k]=i
    return dict(start_year=y,end_year=z,comparable_ha=area(v),gain_ha=area(gain),loss_ha=area(loss),stable_mangrove_ha=area(stable),stable_non_ha=area(non),net_ha=round(area(gain)-area(loss),2),stable_ndvi_delta=mean(b[1]-a[1],stable),stable_evi_delta=mean(b[2]-a[2],stable)),out

def main(root=ROOT):
    base=root/'outputs/experiments/s2_topography'; out=base/'final_analysis'; cfg=readj(root/'config/project.json'); spec=readj(root/'outputs/models/model_spec.json')
    require(not out.exists(),f'Existing output: {out}. Archive it before rerunning.')
    require(cfg['run_id']=='gresik-v2' and cfg['years']==YEARS and spec['chosen']=='S1','Unexpected locked run')
    for p,h in spec['signature'].items(): require(sha(root/p.replace('\\','/'))==h,f'Locked input changed: {p}')
    refs={}; validations=[]; comparisons=[]; inputs={}
    for y in YEARS:
        p=base/f'rasters/s2_pilot_{y}.tif'; a=root/f'outputs/rasters/annual_{y}.tif'; o=root/f'outputs/rasters/reference_overlap/rf_gmw_{y}.tif'; q=readj(base/f'pilot_review_{y}/qa.json'); t=readj(base/f'task_s2_pilot_{y}.json'); r=base/f'validation_{y}.json'
        require(q['status']=='PASS' and q['paired_valid_pixels']==q['original_valid_pixels'],f'QA/coverage failed: {y}')
        for path,key in [(p,'pilot_sha256'),(a,'annual_sha256'),(o,'overlap_sha256')]: require(sha(path)==q[key],f'Checksum changed: {path}')
        require(t['year']==y and t['bands']==list(BANDS) and t['signature']==spec['signature'] and sha(r)==t['validation_sha256'],f'Task/validation mismatch: {y}')
        rec=readj(r); refs[y]=(p,a,o); inputs[str(y)]={k:q[k] for k in ('pilot_sha256','annual_sha256','overlap_sha256')};inputs[str(y)]['validation_sha256']=sha(r)
        for name in ('S1_matched','S2'):
            v=rec[name]; validations.append(dict(year=y,model=name,n_valid=v['n_valid'],overall_accuracy=v['overall_accuracy'],macro_f1=v['macro_f1'],kappa=v['kappa'],mangrove_precision=v['mangrove_precision'],mangrove_recall=v['mangrove_recall'],mangrove_f1=v['mangrove_f1'],evaluation='exploratory_validation'))
        comparisons.extend(dict(year=y,**r) for r in readc(base/f'pilot_review_{y}/regional_comparison.csv'))
    geom=unary_union([shape(f['geometry']) for f in readj(root/cfg['aoi'])['features']])
    stage=Path(tempfile.mkdtemp(prefix='.s2_final_',dir=base))
    try:
        ras=stage/'rasters'; tables=stage/'tables'; ras.mkdir(); tables.mkdir(); (ras/'reference_overlap').mkdir()
        # Normalize S2 into the original four-band analytical format; retain seven-band sources unchanged.
        for y,(p,a,o) in refs.items():
            with rio.open(p) as pd,rio.open(a) as ad,rio.open(o) as od:
                require(grid(pd)==grid(ad)==grid(od) and (pd.count,ad.count,od.count)==(7,4,1) and str(pd.crs)=='EPSG:32749' and pd.nodata==N,f'Grid/bands: {y}')
                require(np.allclose([pd.transform.a,pd.transform.b,pd.transform.d,pd.transform.e],[20,0,0,-20]),'Grid resolution')
                require(all(not d or d==b for d,b in zip(pd.descriptions,BANDS)),f'Band order: {y}')
                profile=pd.profile.copy(); profile.update(count=4,dtype='float32',nodata=N,compress='deflate',tiled=True,blockxsize=256,blockysize=256)
                op=profile.copy();op.update(count=1,dtype='int16')
                with rio.open(ras/f'annual_{y}.tif','w',**profile) as dst,rio.open(ras/f'reference_overlap/rf_gmw_{y}.tif','w',**op) as ov:
                    for i,n in enumerate(('class','NDVI','EVI','valid_count'),1):dst.set_band_description(i,n)
                    for w in windows(pd):
                        p7=pd.read(window=w); a4=ad.read(window=w); o1=od.read(1,window=w); v=valid(p7)
                        require(not np.isinf(p7).any() and not ((np.isfinite(p7)&(p7!=N)).any(axis=0)&~v).any(),f'Partial invalid: {y}')
                        require(np.array_equal(v,valid(a4)),f'Coverage differs: {y}')
                        require(np.isin(p7[:2,v],[0,1]).all(),f'Invalid class: {y}')
                        require(np.allclose(p7[4:6,v],a4[1:3,v],atol=1e-5,rtol=1e-5) and np.array_equal(p7[6,v],a4[3,v]),f'Indices differ: {y}')
                        s=p7[[1,4,5,6]].copy();s[:,~v]=N;dst.write(s,window=w)
                        # Existing overlap grid encodes GMW coverage on AOI pixels.
                        vm=v&np.isin(o1,[0,1,2,3]); g=np.isin(o1,[2,3]); z=np.full(v.shape,N,np.int16); z[vm]=(s[0,vm]==1).astype(np.int16)+2*g[vm].astype(np.int16);ov.write(z,1,window=w)
            print(f'{y}: normalized S2 raster + overlap',flush=True)
        # Process geographically separated windows, avoiding allocation of seven full AOI bounding rectangles.
        regannual=[]; regcommon=[]; regpairs=[]; regoverlap=[]; totals={y:[] for y in YEARS}; common_totals={y:[] for y in YEARS}; pairs_totals={k:[] for k in list(zip(YEARS[:-1],YEARS[1:]))+[(2019,2025)]}; overlap_totals={y:[] for y in YEARS}
        with ExitStack() as stack:
            ds={y:stack.enter_context(rio.open(ras/f'annual_{y}.tif')) for y in YEARS}; first=ds[2019]
            prof=first.profile.copy();prof.update(count=1,dtype='int16',nodata=N)
            change=stack.enter_context(rio.open(ras/'change_2019_2025.tif','w',**prof))
            for w in windows(first):change.write(np.full((int(w.height),int(w.width)),N,np.int16),1,window=w)
            for region,zone in [('mainland',box(-180,-90,180,-6.4)),('bawean',box(-180,-6.4,180,90))]:
                g=transform_geom('EPSG:4326',first.crs,mapping(geom.intersection(zone))); w=geometry_window(first,[g]);roi=geometry_mask([g],out_shape=(int(w.height),int(w.width)),transform=first.window_transform(w),invert=True)
                arrays={y:d.read(window=w) for y,d in ds.items()}; common=roi.copy()
                for a in arrays.values(): common &= valid(a)
                prev=None
                for y,a in arrays.items():
                    r=annual(a,roi,y); c=annual(a,common,y); match=next(x for x in comparisons if x['year']==y and x['region']==region and x['model']=='s2');require(abs(r['mangrove_ha']-float(match['mangrove_ha']))<1e-6,f'Regional area mismatch {region}/{y}')
                    with rio.open(ras/f'reference_overlap/rf_gmw_{y}.tif') as d:o=d.read(1,window=w)
                    v=valid(a)&roi;require(np.array_equal(v,np.isin(o,[0,1,2,3])&roi),f'Overlap mask {region}/{y}')
                    rr=dict(year=y,rf_mangrove_ha=area(v&(a[0]==1)),gmw_grid_valid_ha=area(v&np.isin(o,[2,3])),overlap_ha=area(v&(o==3)),rf_only_ha=area(v&(o==1)),gmw_only_ha=area(v&(o==2)))
                    union=rr['overlap_ha']+rr['rf_only_ha']+rr['gmw_only_ha'];rr['jaccard_iou']=rr['overlap_ha']/union if union else None
                    regoverlap.append(dict(region=region,**rr));overlap_totals[y].append(rr)
                    cr=dict(year=y,observed_valid_ha=r['valid_ha'],observed_mangrove_ha=r['mangrove_ha'],common_valid_ha=area(common),common_coverage_pct=100*common.sum()/roi.sum(),common_mangrove_ha=c['mangrove_ha'],common_mangrove_pct=100*c['mangrove_ha']/area(common),common_ndvi_mean=c['ndvi_mean'],common_evi_mean=c['evi_mean'],change_from_previous_ha=None if prev is None else round(c['mangrove_ha']-prev,2));prev=c['mangrove_ha']
                    regannual.append(dict(region=region,aoi_ha=area(roi),**r));regcommon.append(dict(region=region,**cr));totals[y].append((area(roi),r));common_totals[y].append((area(roi),cr))
                for y,z in pairs_totals:
                    r,img=changes(arrays[y],arrays[z],roi,y,z);regpairs.append(dict(region=region,**r));pairs_totals[y,z].append(r)
                    if (y,z)==(2019,2025):change.write(img,1,window=w)
                print(f'{region}: regional and temporal statistics complete',flush=True)
                del arrays
        def weighted(rows,key,weight):
            pairs=[(r[key],r[weight]) for r in rows if r[key] is not None and r[weight]>0]; n=sum(w for _,w in pairs); return sum(v*w for v,w in pairs)/n if n else None
        def total(rows,key):return round(sum(r[key] for r in rows),2)
        annuals=[];commons=[];pairlist=[];overlaps=[]; prev=None
        for y in YEARS:
            aoi=sum(x for x,_ in totals[y]); rows=[r for _,r in totals[y]]; v=total(rows,'valid_ha');m=total(rows,'mangrove_ha'); annuals.append(dict(year=y,valid_ha=v,mangrove_ha=m,coverage_pct=100*v/aoi,ndvi_mean=weighted(rows,'ndvi_mean','mangrove_ha'),evi_mean=weighted(rows,'evi_mean','mangrove_ha')))
            rows=[r for _,r in common_totals[y]];cv=total(rows,'common_valid_ha');cm=total(rows,'common_mangrove_ha');commons.append(dict(year=y,observed_valid_ha=v,observed_mangrove_ha=m,common_valid_ha=cv,common_coverage_pct=100*cv/aoi,common_mangrove_ha=cm,common_mangrove_pct=100*cm/cv,common_ndvi_mean=weighted(rows,'common_ndvi_mean','common_mangrove_ha'),common_evi_mean=weighted(rows,'common_evi_mean','common_mangrove_ha'),change_from_previous_ha=None if prev is None else round(cm-prev,2)));prev=cm
            rows=overlap_totals[y]; rr=dict(year=y,**{k:total(rows,k) for k in ('rf_mangrove_ha','gmw_grid_valid_ha','overlap_ha','rf_only_ha','gmw_only_ha')});u=rr['overlap_ha']+rr['rf_only_ha']+rr['gmw_only_ha'];rr['jaccard_iou']=rr['overlap_ha']/u if u else None;overlaps.append(rr)
        for (y,z),rows in pairs_totals.items():
            r=dict(start_year=y,end_year=z,**{k:total(rows,k) for k in ('comparable_ha','gain_ha','loss_ha','stable_mangrove_ha','stable_non_ha','net_ha')});r.update(stable_ndvi_delta=weighted(rows,'stable_ndvi_delta','stable_mangrove_ha'),stable_evi_delta=weighted(rows,'stable_evi_delta','stable_mangrove_ha'));require(abs(r['comparable_ha']-sum(r[k] for k in ('gain_ha','loss_ha','stable_mangrove_ha','stable_non_ha')))<1e-5,'Change partition mismatch');pairlist.append(r)
        for name,rows in [('annual',annuals),('annual_common_valid',commons),('change_pairs',pairlist),('rf_gmw_overlap',overlaps),('regional_annual',regannual),('regional_common_valid',regcommon),('regional_change_pairs',regpairs),('regional_overlap',regoverlap),('model_comparison',comparisons),('validation_comparison',validations)]:writec(tables/f'{name}.csv',rows)
        writej(tables/'change.json',pairlist[-1]);writej(stage/'manifest.json',dict(run_id='gresik-v2-s2',status='exploratory_results',years=YEARS,inputs=inputs,outputs_sha256={str(p.relative_to(stage)).replace('\\','/'):sha(p) for p in stage.rglob('*') if p.is_file()},note='No independent S2 test. GMW-derived reference agreement only. S1 preserved.'))
        stage.rename(out); print('PASS: S2 final analysis saved:',out);print('Endpoint change:',pairlist[-1]);print('No independent test used; original S1 and pilots unchanged.')
    except BaseException:
        shutil.rmtree(stage,ignore_errors=True);raise
if __name__=='__main__':main()

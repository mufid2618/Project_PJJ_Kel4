"""Map review of locked RF results against same-season Sentinel-2 and GMW.
Run from project root: python -m src.visualize_classification_review
No input rasters, model, labels or configuration are modified.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds, Window
from rasterio.warp import transform_geom
from shapely.geometry import shape, mapping, box
from shapely.ops import unary_union
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MaxNLocator

ROOT = Path(__file__).resolve().parents[1]
NODATA = -9999
YEARS = list(range(2019, 2026))
ZONES = [('mainland', 'Daratan Gresik', box(-180,-90,180,-6.4)),
         ('bawean', 'Pulau Bawean', box(-180,-6.4,180,90))]
CLASSES = ['Keduanya non-mangrove','RF saja','GMW saja','RF dan GMW']
COLORS = ['#d9d6ca','#d88029','#4979a5','#226844']

def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def grid(d): return d.crs,d.transform,d.width,d.height

def crop(ds, geom):
    w=from_bounds(*geom.bounds,transform=ds.transform)
    x0=max(0,int(np.floor(w.col_off))); y0=max(0,int(np.floor(w.row_off)))
    x1=min(ds.width,int(np.ceil(w.col_off+w.width))); y1=min(ds.height,int(np.ceil(w.row_off+w.height)))
    if x1<=x0 or y1<=y0: raise ValueError('Empty regional window')
    return Window(x0,y0,x1-x0,y1-y0)

def rgb(p,valid,indices):
    # Same fixed 0-0.30 reflectance stretch for all years and zones.
    values=np.moveaxis(p[indices],0,-1)
    values=np.where(valid[...,None],values,0)
    values=np.clip(values/0.30,0,1)
    return np.dstack((values,valid.astype(np.float32)))

def verify_and_stats(a,p,o,roi,record,year,region):
    valid=roi & np.isin(a[0],[0,1]) & np.isfinite(a).all(axis=0) & (a!=NODATA).all(axis=0) & (a[3]>0)
    pv=roi & np.isfinite(p).all(axis=0) & (p!=NODATA).all(axis=0)
    if not np.array_equal(valid,pv): raise ValueError(f'{year} {region}: preview mask mismatch')
    if not np.isin(o,[0,1,2,3,NODATA]).all(): raise ValueError('Invalid overlap classes')
    if not np.array_equal(np.isin(o,[0,1,2,3]),valid): raise ValueError('Overlap mask mismatch')
    if not np.array_equal(np.isin(o,[1,3]),valid&(a[0]==1)): raise ValueError('RF classes mismatch')
    for k,v in [('aoi_grid_ha',roi.sum()),('valid_ha',valid.sum()),('mangrove_ha',(valid&(a[0]==1)).sum()),('rf_only_ha',(o==1).sum()),('gmw_only_ha',(o==2).sum()),('overlap_ha',(o==3).sum())]:
        if not np.isclose(float(record[k]),v*0.04,rtol=0,atol=1e-6): raise ValueError(f'{year} {region}: {k} mismatch')
    rows=[]
    for c,label in [(1,'rf_only'),(2,'gmw_only'),(3,'overlap')]:
        m=valid&(o==c)
        row=dict(year=year,region=region,category=label,pixels=int(m.sum()),area_ha=float(m.sum()*0.04))
        for b,name in [(1,'ndvi'),(2,'evi'),(3,'valid_count')]:
            z=a[b][m]
            q=np.percentile(z,[10,25,50,75,90]) if len(z) else [None]*5
            row.update({f'{name}_{k}':float(v) if v is not None else None for k,v in zip(['p10','p25','median','p75','p90'],q)})
            row[f'{name}_mean']=float(z.mean(dtype=np.float64)) if len(z) else None
        row['evi_outside_minus1_to2_pixels']=int((m&((a[2]<-1)|(a[2]>2))).sum())
        rows.append(row)
    return valid,rows

def draw(path,year,region,region_label,a,p,o,roi,valid,bounds,record,max_count):
    left,bottom,right,top=bounds
    ext=(left,right,bottom,top)
    fig,axs=plt.subplots(2,3,figsize=(15,12),facecolor='#f6f5ef')
    axs=axs.ravel()
    cmap=ListedColormap(COLORS); cmap.set_bad('#f6f5ef')
    cls=ListedColormap(['#d9d6ca','#226844']); cls.set_bad('#f6f5ef')
    ndvi=plt.get_cmap('RdYlGn').copy(); ndvi.set_bad('#f6f5ef')
    count_cmap=plt.get_cmap('viridis').copy(); count_cmap.set_bad('#f6f5ef')
    for ax in axs:
        ax.set_facecolor('#f6f5ef'); ax.set_aspect('equal')
        # Gray background identifies inside-AOI pixels lacking observations.
        ax.imshow(np.ma.masked_where(~roi|valid,np.ones(roi.shape)),extent=ext,cmap=ListedColormap(['#777e83']),vmin=0,vmax=1,interpolation='nearest')
    axs[0].imshow(rgb(p,valid,[0,1,2]),extent=ext,interpolation='nearest'); axs[0].set_title('A  |  RGB Sentinel-2')
    axs[1].imshow(rgb(p,valid,[3,0,1]),extent=ext,interpolation='nearest'); axs[1].set_title('B  |  False color NIR–Red–Green')
    axs[2].imshow(np.ma.masked_where(~valid,o),extent=ext,cmap=cmap,norm=BoundaryNorm(np.arange(-.5,4.5),4),interpolation='nearest'); axs[2].set_title('C  |  Kesesuaian RF–GMW')
    axs[3].imshow(np.ma.masked_where(~valid,a[0]),extent=ext,cmap=cls,vmin=0,vmax=1,interpolation='nearest'); axs[3].set_title('D  |  Klasifikasi Random Forest')
    im=axs[4].imshow(np.ma.masked_where(~valid,a[1]),extent=ext,cmap=ndvi,vmin=-1,vmax=1,interpolation='nearest'); axs[4].set_title('E  |  NDVI'); fig.colorbar(im,ax=axs[4],fraction=.035,pad=.025,shrink=.65)
    im=axs[5].imshow(np.ma.masked_where(~valid,a[3]),extent=ext,cmap=count_cmap,vmin=0,vmax=max_count,interpolation='nearest'); axs[5].set_title('F  |  Jumlah observasi valid'); fig.colorbar(im,ax=axs[5],fraction=.035,pad=.025,shrink=.65)
    for ax in axs:
        ax.set_xlim(left,right); ax.set_ylim(bottom,top)
        ax.xaxis.set_major_locator(MaxNLocator(4)); ax.yaxis.set_major_locator(MaxNLocator(5))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x/1000:.0f}')); ax.yaxis.set_major_formatter(FuncFormatter(lambda y,_:f'{y/1000:.0f}'))
        ax.tick_params(labelsize=7); ax.set_xlabel('Easting (km)',fontsize=8); ax.set_ylabel('Northing (km)',fontsize=8)
    # Projected scale and grid-north indication; not a claim of true-north bearing.
    ax=axs[0]; width=right-left; height=top-bottom
    length=max(v for v in [20,50,100,200,500,1000,2000,5000,10000] if v<=max(20,width*.24))
    x=left+.07*width; y=bottom+.07*height
    ax.plot([x,x+length],[y,y],color='black',lw=5,solid_capstyle='butt'); ax.plot([x,x+length],[y,y],color='white',lw=2.5,solid_capstyle='butt'); ax.text(x+length/2,y+.018*height,f'{length/1000:g} km' if length>=1000 else f'{length} m',ha='center',fontsize=8,bbox=dict(facecolor='white',edgecolor='none',alpha=.9,pad=1))
    ax.annotate('N grid',xy=(.92,.94),xytext=(.92,.81),xycoords='axes fraction',ha='center',fontsize=8,arrowprops=dict(arrowstyle='-|>',color='black'),bbox=dict(facecolor='white',edgecolor='none',alpha=.9,pad=1))
    fig.suptitle(f'{region_label.upper()}  /  {year}     |     REVIEW KLASIFIKASI',fontsize=19,fontweight='bold',x=.05,ha='left',y=.98,color='#223b2c')
    fig.text(.05,.945,f"Cakupan valid {float(record['coverage_pct']):.2f}%   •   RF saja {float(record['rf_only_ha']):,.2f} ha   •   IoU {float(record['jaccard_iou'])*100:.2f}%",fontsize=11)
    handles=[Patch(facecolor=c,label=l) for c,l in zip(COLORS,CLASSES)]+[Patch(facecolor='#777e83',label='NoData dalam AOI')]
    fig.legend(handles=handles,loc='lower center',bbox_to_anchor=(.5,.048),ncol=5,fontsize=9,frameon=False)
    fig.text(.05,.025,'Sentinel-2 SR • Mei–Oktober • RGB/NIR stretch 0–0,30 • GMW • RF S1 • UTM 49S / EPSG:32749 • grid asli 20 m',fontsize=9)
    fig.text(.05,.012,'Review visual internal; GMW-derived labels dan komposit input RF bukan validasi lapangan independen. Warna hanya untuk tampilan.',fontsize=8,color='#555555')
    fig.subplots_adjust(left=.075,right=.96,top=.9,bottom=.115,wspace=.36,hspace=.26)
    fig.savefig(path,dpi=180,facecolor=fig.get_facecolor()); plt.close(fig)

def main(root=ROOT,years=(2019,2022,2025)):
    cfg=json.loads((root/'config/project.json').read_text(encoding='utf-8-sig'))
    if cfg['run_id']!='gresik-v2' or cfg['years']!=YEARS: raise ValueError('Expected gresik-v2, 2019-2025')
    tables=root/'outputs/tables'; rasters=root/'outputs/rasters'; out=root/'outputs/maps/classification_review'; out.mkdir(parents=True,exist_ok=True)
    qa={int(r['year']):r for r in read_csv(tables/'annual_raster_qa.csv')}
    regional={(r['region'],int(r['year'])):r for r in read_csv(tables/'regional_annual.csv')}
    geom=unary_union([shape(f['geometry']) for f in json.loads((root/cfg['aoi']).read_text(encoding='utf-8-sig'))['features']])
    paths={y:(rasters/f'annual_{y}.tif',root/f'outputs/preview/preview_{y}.tif',rasters/f'reference_overlap/rf_gmw_{y}.tif') for y in years}
    max_count=3
    for y,(ap,pp,op) in paths.items():
        if qa[y]['status']!='PASS' or digest(ap)!=qa[y]['annual_sha256'] or digest(pp)!=qa[y]['preview_sha256']: raise ValueError(f'{y}: QA checksum mismatch')
        with rasterio.open(ap) as d:
            for _,w in d.block_windows(4):
                z=d.read(4,window=w); v=np.isfinite(z)&(z!=NODATA)
                if v.any(): max_count=max(max_count,float(z[v].max()))
    rows=[]
    for y,(ap,pp,op) in paths.items():
        with rasterio.open(ap) as ad,rasterio.open(pp) as pd,rasterio.open(op) as od:
            if grid(ad)!=grid(pd) or grid(ad)!=grid(od) or (ad.count,pd.count,od.count)!=(4,7,1) or str(ad.crs)!='EPSG:32749' or any(d.nodata!=NODATA for d in (ad,pd,od)): raise ValueError('Raster metadata mismatch')
            if not np.allclose([ad.transform.a,ad.transform.b,ad.transform.d,ad.transform.e],[20,0,0,-20],rtol=0,atol=1e-8): raise ValueError('Wrong raster resolution')
            for region,label,zone in ZONES:
                g=shape(transform_geom('EPSG:4326',ad.crs,mapping(geom.intersection(zone))))
                w=crop(ad,g); t=ad.window_transform(w)
                roi=geometry_mask([mapping(g)],out_shape=(int(w.height),int(w.width)),transform=t,invert=True)
                a=ad.read(window=w); p=pd.read(window=w); o=od.read(1,window=w)
                record=regional[region,y]
                valid,stats=verify_and_stats(a,p,o,roi,record,y,region); rows.extend(stats)
                path=out/f'review_{y}_{region}.png'; draw(path,y,region,label,a,p,o,roi,valid,ad.window_bounds(w),record,max_count)
                print(f'{y} {region}: PASS | {path.name}',flush=True)
    suffix='_'.join(map(str,years)); dest=tables/f'classification_review_stats_{suffix}.csv'
    with dest.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(f'Saved {dest} and {len(years)*2} review maps. Visual inspection still required.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--years',nargs='+',type=int,choices=YEARS,default=[2019,2022,2025])
    args=parser.parse_args(); main(years=sorted(set(args.years)))

"""Targeted post-hoc map audit, not a new test set or accuracy estimator.
Run from project root: python -m src.prepare_spatial_audit
Uses the verified 2025 rasters and creates 24 candidate locations and local image chips.
Does not change model, samples, or input rasters.
"""
import csv
import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform, transform_geom
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from .visualize_classification_review import (ROOT, ZONES, NODATA, read_csv, digest, grid, crop, rgb, verify_and_stats)

YEAR = 2025
SEED = 42
HALF = 20  # 41 x 41 pixels = 820 m


def select_points(o, t, category, n, rng):
    """Uniformly select occupied 1-km grid blocks, then one pixel per block.
    This deliberately spreads a targeted audit across the mapped area.
    """
    rows, cols = np.where(o == category)
    if not len(rows):
        raise ValueError(f'No candidate pixels for category {category}')
    x, y = rasterio.transform.xy(t, rows, cols)
    blocks = np.column_stack((np.floor(np.asarray(x)/1000), np.floor(np.asarray(y)/1000))).astype(np.int64)
    unique, inverse = np.unique(blocks, axis=0, return_inverse=True)
    inverse = inverse.ravel()
    if len(unique) < n:
        raise ValueError(f'Only {len(unique)} occupied blocks for class {category}; need {n}')
    choices = rng.choice(len(unique), size=n, replace=False)
    return [(int(rows[i]), int(cols[i])) for b in choices for i in [rng.choice(np.flatnonzero(inverse == b))]]


def draw_page(path, samples, a, p, o):
    fig, axes = plt.subplots(len(samples), 3, figsize=(9, 2.7*len(samples)+.8), squeeze=False)
    cmap = ListedColormap(['#d9d6ca','#d88029','#4979a5','#226844']); cmap.set_bad('#777e83')
    for i, (row, r, c) in enumerate(samples):
        # Pad chips beyond regional raster extent with explicit NoData.
        r0, r1 = max(0,r-HALF), min(o.shape[0],r+HALF+1)
        c0, c1 = max(0,c-HALF), min(o.shape[1],c+HALF+1)
        sl = np.s_[r0:r1,c0:c1]
        q = np.full((p.shape[0],2*HALF+1,2*HALF+1), NODATA, dtype=np.float32)
        m = np.full((2*HALF+1,2*HALF+1), NODATA, dtype=np.int16)
        target = np.s_[r0-r+HALF:r1-r+HALF,c0-c+HALF:c1-c+HALF]
        q[:,target[0],target[1]] = p[:,sl[0],sl[1]]; m[target] = o[sl]
        valid = np.isin(m,[0,1,2,3])
        for j, (idx, label) in enumerate([([0,1,2],'RGB'),([3,0,1],'NIR–Red–Green')]):
            axes[i,j].set_facecolor('#777e83'); axes[i,j].imshow(rgb(q,valid,idx),interpolation='nearest')
        axes[i,2].imshow(np.ma.masked_where(~valid,m),cmap=cmap,norm=BoundaryNorm(np.arange(-.5,4.5),4),interpolation='nearest')
        for ax in axes[i]:
            ax.scatter([HALF],[HALF],marker='+',s=150,c='white',linewidths=2)
            ax.scatter([HALF],[HALF],marker='+',s=85,c='black',linewidths=1)
            ax.set_xticks([]); ax.set_yticks([])
        axes[i,0].set_ylabel(f"{row['audit_id']}\n{row['category']}",fontsize=9)
        axes[i,2].set_xlabel(f"NDVI {row['ndvi']:.3f} | EVI {row['evi']:.3f}",fontsize=9)
    for ax, title in zip(axes[0], ['RGB Sentinel-2','False color','RF–GMW']): ax.set_title(title)
    fig.suptitle('Audit visual 2025 | 820 m × 820 m per panel',fontsize=14,fontweight='bold')
    fig.text(.5,.02,'Oranye: RF saja | Hijau: keduanya | Biru: GMW saja | Abu: NoData\nTanda +: piksel audit. Komposit internal, bukan bukti independen.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.055,1,.96)); fig.savefig(path,dpi=160); plt.close(fig)


def main(root=ROOT):
    cfg=json.loads((root/'config/project.json').read_text(encoding='utf-8-sig'))
    if cfg['run_id']!='gresik-v2': raise ValueError('Expected gresik-v2')
    tables=root/'outputs/tables'; rasters=root/'outputs/rasters'
    out=root/'outputs/maps/spatial_audit_2025'; dest=tables/'spatial_audit_2025.csv'
    if dest.exists() or out.exists(): raise FileExistsError('Audit output exists. Preserve the existing review before regenerating.')
    qa={int(r['year']):r for r in read_csv(tables/'annual_raster_qa.csv')}[YEAR]
    records={(r['region'],int(r['year'])):r for r in read_csv(tables/'regional_annual.csv')}
    ap=rasters/f'annual_{YEAR}.tif'; pp=root/f'outputs/preview/preview_{YEAR}.tif'; op=rasters/f'reference_overlap/rf_gmw_{YEAR}.tif'
    if qa['status']!='PASS' or digest(ap)!=qa['annual_sha256'] or digest(pp)!=qa['preview_sha256']: raise ValueError('QA hash mismatch')
    geom=unary_union([shape(f['geometry']) for f in json.loads((root/cfg['aoi']).read_text(encoding='utf-8-sig'))['features']])
    rng=np.random.default_rng(SEED); results=[]; out.mkdir(parents=True)
    with rasterio.open(ap) as ad,rasterio.open(pp) as pd,rasterio.open(op) as od:
        if grid(ad)!=grid(pd) or grid(ad)!=grid(od) or (ad.count,pd.count,od.count)!=(4,7,1) or str(ad.crs)!='EPSG:32749' or any(d.nodata!=NODATA for d in (ad,pd,od)): raise ValueError('Raster metadata mismatch')
        if not np.allclose([ad.transform.a,ad.transform.b,ad.transform.d,ad.transform.e],[20,0,0,-20],rtol=0,atol=1e-8): raise ValueError('Wrong raster resolution')
        for region,label,zone in ZONES:
            g=shape(transform_geom('EPSG:4326',ad.crs,mapping(geom.intersection(zone))))
            w=crop(ad,g); t=ad.window_transform(w)
            roi=geometry_mask([mapping(g)],out_shape=(int(w.height),int(w.width)),transform=t,invert=True)
            a=ad.read(window=w); p=pd.read(window=w); o=od.read(1,window=w)
            valid,_=verify_and_stats(a,p,o,roi,records[region,YEAR],YEAR,region)
            samples=[]
            for category, name, n in [(1,'rf_only',8),(3,'overlap',4)]:
                for r,c in select_points(o,t,category,n,rng):
                    if not valid[r,c]: raise ValueError('Sample outside valid coverage')
                    x,y=rasterio.transform.xy(t,r,c); lon,lat=transform(ad.crs,'EPSG:4326',[x],[y]); lat,lon=lat[0],lon[0]
                    row=dict(audit_id=f'{region.upper()}-{len(samples)+1:02d}',year=YEAR,region=region,category=name,latitude=lat,longitude=lon,easting=x,northing=y,ndvi=float(a[1,r,c]),evi=float(a[2,r,c]),valid_count=int(a[3,r,c]),review_label='',imagery_date='',evidence_source='',notes='')
                    samples.append((row,r,c)); results.append(row)
            for i in range(0,len(samples),4): draw_page(out/f'{region}_{i//4+1:02d}.png',samples[i:i+4],a,p,o)
            print(f'{region}: 8 RF-only + 4 overlap points')
    with dest.open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0])); writer.writeheader(); writer.writerows(results)
    print(f'Saved {dest} and {out}. Review pending; no accuracy estimate.')

if __name__=='__main__': main()

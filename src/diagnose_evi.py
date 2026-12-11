"""Offline EVI denominator sensitivity on existing seven-band preview rasters.
Run from repo root: python -m src.diagnose_evi --years 2019 2022 2025
No edits to configuration, rasters, or labels; no GEE requests.
"""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window
from shapely.geometry import box
from .visualize_preprocessing import read_geom, mask_geom, verify, valid_pixels

ROOT = Path(__file__).resolve().parents[1]


def summarize(evi, denominator, numerator, total, year, region, threshold):
    # A diagnostic mask, not an approved scientific threshold. Use original
    # exported EVI for statistics; recomputed denominator is from float32 SR.
    keep = np.abs(denominator) > threshold
    retained = evi[keep]
    extreme = (evi < -1) | (evi > 2)
    n = len(evi)
    q = np.quantile(retained, [.01, .5, .99]) if retained.size else [np.nan]*3
    return dict(year=year, region=region, denominator_min_abs=threshold,
                total_pixels=total, baseline_valid_pixels=n,
                retained_pixels=len(retained), removed_pixels=n-len(retained),
                coverage_pct=100*len(retained)/total if total else np.nan,
                coverage_loss_pp=100*(n-len(retained))/total if total else np.nan,
                negative_denominator_pixels=int((denominator<0).sum()),
                extreme_before=int(extreme.sum()),
                extreme_removed=int((extreme & ~keep).sum()),
                extreme_remaining=int((extreme & keep).sum()),
                evi_min=float(retained.min()) if retained.size else np.nan,
                evi_max=float(retained.max()) if retained.size else np.nan,
                evi_mean=float(retained.mean()) if retained.size else np.nan,
                evi_p01=q[0],evi_median=q[1],evi_p99=q[2],
                near_zero_denom_among_extreme=int((extreme & (np.abs(denominator)<=.05)).sum()),
                negative_denom_among_extreme=int((extreme & (denominator<0)).sum()))


def scan(ds, aoi, reference):
    totals = dict(AOI=0, GMW=0, outside_GMW=0)
    arrays = {k: [] for k in totals}
    for r in range(0,ds.height,512):
        for c in range(0,ds.width,512):
            w=Window(c,r,min(512,ds.width-c),min(512,ds.height-r))
            tile=box(*ds.window_bounds(w))
            if not aoi.intersects(tile): continue
            shape=(int(w.height),int(w.width)); t=ds.window_transform(w)
            am=mask_geom(aoi.intersection(tile),shape,t)
            if not am.any(): continue
            gm=mask_geom(reference.intersection(tile),shape,t) & am if reference.intersects(tile) else np.zeros(shape,bool)
            values,valid=valid_pixels(ds.read(window=w,masked=True,out_dtype='float32'))
            for name,mask in [('AOI',am),('GMW',gm),('outside_GMW',am & ~gm)]:
                totals[name]+=int(mask.sum())
                ok=mask & valid
                if not ok.any(): continue
                red,blue,nir=(values[i][ok].astype('float64') for i in (0,2,3))
                d=nir+6*red-7.5*blue+1
                num=2.5*(nir-red)
                arrays[name].append(np.column_stack((values[5][ok].astype('float64'),d,num)))
    return totals, {k:np.concatenate(v) if v else np.empty((0,3)) for k,v in arrays.items()}


def main():
    cfg=json.loads((ROOT/'config/project.json').read_text(encoding='utf-8'))
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--years',nargs='+',type=int,default=cfg['pilot_years'])
    p.add_argument('--thresholds',nargs='+',type=float,default=[.01,.05,.10,.20])
    args=p.parse_args()
    if not set(args.years)<=set(cfg['years']) or any(not 0<t<=1 for t in args.thresholds): p.error('Invalid years/thresholds')
    aoi=read_geom(ROOT/cfg['aoi'],cfg['crs']); rows=[]
    for year in sorted(set(args.years)):
        ref=read_geom(ROOT/f'data/processed/reference/mangrove_gresik_{year}.gpkg',cfg['crs'])
        with rasterio.open(ROOT/f'outputs/preview/preview_{year}.tif') as ds:
            verify(ds,cfg,aoi)
            totals,arrays=scan(ds,aoi,ref)
        for region,values in arrays.items():
            evi,den,num=values.T
            # Baseline keeps all existing exported valid pixels, even if SR
            # quantization makes the recomputed denominator exactly zero.
            for threshold in [-1.,*sorted(set(args.thresholds))]:
                row=summarize(evi,den,num,totals[region],year,region,threshold)
                if threshold<0: row['denominator_min_abs']=0.; row['scenario']='baseline_exported'
                else: row['scenario']='diagnostic_abs_denominator'
                rows.append(row)
                if region in ('AOI','GMW'):
                    print(f'{year} {region:4s} {row["scenario"]:26s} {row["denominator_min_abs"]:.2f} | coverage={row["coverage_pct"]:.4f}% | lost={row["coverage_loss_pp"]:.4f} pp | extreme={row["extreme_remaining"]} | EVI min/max={row["evi_min"]:.4f}/{row["evi_max"]:.4f} | mean={row["evi_mean"]:.4f}')
    out=ROOT/'outputs/tables'/('evi_diagnostic_'+'_'.join(map(str,sorted(set(args.years))))+'.csv')
    out.parent.mkdir(parents=True,exist_ok=True); pd.DataFrame(rows).to_csv(out,index=False)
    print('Saved:',out)
    print('Diagnostic only. [-1,2] is an inspection range, not a mathematical EVI bound. No changes applied.')

if __name__=='__main__': main()

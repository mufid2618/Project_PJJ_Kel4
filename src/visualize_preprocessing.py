"""Inspect GEE preview GeoTIFFs (7 bands) on the fixed Gresik 20 m grid.
Run from repo root: python -m src.visualize_preprocessing --years 2019 2022 2025
Outputs are QA only, not Random Forest results or independent label validation.
"""
import argparse
import json
from pathlib import Path
import warnings

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.windows import Window, from_bounds
from rasterio.enums import Resampling
from affine import Affine
from shapely.geometry import box, mapping
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

ROOT = Path(__file__).resolve().parents[1]
BANDS = ('B4', 'B3', 'B2', 'B8', 'NDVI', 'EVI', 'valid_count')
NODATA = -9999


def read_geom(path, crs):
    frame = gpd.read_file(path)
    if frame.empty or frame.crs is None:
        raise ValueError(f'Empty or missing CRS: {path}')
    g = frame.to_crs(crs).geometry.union_all()
    if g.is_empty or not g.is_valid:
        raise ValueError(f'Invalid geometry: {path}')
    return g


def mask_geom(geom, shape, transform):
    if geom.is_empty:
        return np.zeros(shape, dtype=bool)
    return rasterize([(mapping(geom), 1)], out_shape=shape, transform=transform,
                     fill=0, all_touched=False, dtype='uint8').astype(bool)


def percent(a, b):
    return 100.0 * a / b if b else float('nan')


def valid_pixels(data):
    values = np.asarray(data.filled(np.nan), dtype=np.float32)
    valid = np.isfinite(values).all(axis=0) & (values != NODATA).all(axis=0)
    return values, valid


def verify(ds, cfg, aoi):
    if ds.count != 7 or ds.crs != rasterio.crs.CRS.from_string(cfg['crs']):
        raise ValueError(f'{ds.name}: expected 7 bands, {cfg["crs"]}; got {ds.count}, {ds.crs}')
    a, b, c, d, e, f = cfg['transform']
    t = ds.transform
    if not np.allclose([t.a,t.b,t.d,t.e], [a,b,d,e], atol=1e-8, rtol=0):
        raise ValueError(f'{ds.name}: resolution/rotation does not match config: {t}')
    offsets = np.array([(t.c-c)/a, (t.f-f)/e])
    if not np.allclose(offsets, np.round(offsets), atol=1e-6, rtol=0):
        raise ValueError(f'{ds.name}: grid origin not aligned: {t}')
    if ds.nodata != NODATA:
        raise ValueError(f'{ds.name}: expected NoData {NODATA}, got {ds.nodata}')
    for actual, expected in zip(ds.descriptions, BANDS):
        if actual and actual != expected:
            raise ValueError(f'{ds.name}: unexpected band description {actual!r}; expected {expected!r}')
    if not all(ds.descriptions):
        warnings.warn('Some band descriptions absent; assuming documented pipeline export order.')
    if not box(*ds.bounds).buffer(20).covers(aoi):
        raise ValueError(f'{ds.name}: raster extent does not cover AOI; check missing tiles')
    return (ds.width, ds.height, tuple(ds.transform), str(ds.crs))


def scan(ds, aoi, ref, year, cfg):
    n = dict(aoi_pixels=0, valid_pixels=0, reference_pixels=0, reference_valid_pixels=0,
             valid_count_below_min=0, valid_count_noninteger=0, ndvi_outside_unit=0)
    edges = {'NDVI': np.linspace(-1, 1, 101), 'EVI': np.linspace(-1, 2, 121)}
    accum = {k: dict(count=0, total=0., min=np.inf, max=-np.inf,
                     histogram=np.zeros(len(v)-1, dtype=np.int64), below=0, above=0)
             for k,v in edges.items()}
    # Windowed reading avoids loading all seven bands over the entire bounding box.
    for r in range(0, ds.height, 512):
        for c in range(0, ds.width, 512):
            w = Window(c,r,min(512,ds.width-c),min(512,ds.height-r))
            bounds = ds.window_bounds(w)
            tile = box(*bounds)
            if not aoi.intersects(tile):
                continue
            shape = (int(w.height),int(w.width))
            transform = ds.window_transform(w)
            am = mask_geom(aoi.intersection(tile), shape, transform)
            if not am.any():
                continue
            rm = mask_geom(ref.intersection(tile), shape, transform) & am if ref.intersects(tile) else np.zeros(shape,bool)
            data, valid = valid_pixels(ds.read(window=w, masked=True, out_dtype='float32'))
            ok = valid & am
            n['aoi_pixels'] += int(am.sum())
            n['valid_pixels'] += int(ok.sum())
            n['reference_pixels'] += int(rm.sum())
            n['reference_valid_pixels'] += int((rm & ok).sum())
            count = data[6][ok]
            n['valid_count_below_min'] += int((count < cfg['min_observations']).sum())
            n['valid_count_noninteger'] += int((np.abs(count-np.round(count)) > 1e-4).sum())
            n['ndvi_outside_unit'] += int((np.abs(data[4][ok]) > 1.00001).sum())
            for k, band in [('NDVI',4),('EVI',5)]:
                x = data[band][ok]
                if not x.size:
                    continue
                s = accum[k]; bins = edges[k]
                s['count'] += x.size; s['total'] += float(x.sum(dtype=np.float64))
                s['min'] = min(s['min'], float(x.min())); s['max'] = max(s['max'], float(x.max()))
                s['histogram'] += np.histogram(x,bins=bins)[0]
                s['below'] += int((x<bins[0]).sum()); s['above'] += int((x>bins[-1]).sum())
    if not n['aoi_pixels'] or not n['reference_pixels'] or not n['valid_pixels']:
        raise ValueError(f'{year}: empty AOI/reference/valid pixels')
    row = dict(year=year, **n, coverage_aoi_pct=percent(n['valid_pixels'], n['aoi_pixels']),
               coverage_reference_pct=percent(n['reference_valid_pixels'], n['reference_pixels']),
               invalid_reference_ha=(n['reference_pixels']-n['reference_valid_pixels'])*abs(ds.transform.a*ds.transform.e)/10000,
               resolution_m=abs(ds.transform.a), crs=str(ds.crs), width=ds.width, height=ds.height)
    for k,s in accum.items():
        key=k.lower()
        row.update({f'{key}_mean': s['total']/s['count'], f'{key}_min':s['min'], f'{key}_max':s['max'],
                    f'{key}_hist_below':s['below'], f'{key}_hist_above':s['above']})
    if any(n[k] for k in ('valid_count_below_min','valid_count_noninteger','ndvi_outside_unit')):
        warnings.warn(f'{year}: unexpected valid_count or NDVI values; inspect QA table before proceeding')
    return row, edges, accum


def cropped_window(ds, geom):
    w = from_bounds(*geom.bounds, transform=ds.transform)
    c0=max(0,int(np.floor(w.col_off))-1); r0=max(0,int(np.floor(w.row_off))-1)
    c1=min(ds.width,int(np.ceil(w.col_off+w.width))+1); r1=min(ds.height,int(np.ceil(w.row_off+w.height))+1)
    if c1<=c0 or r1<=r0:
        raise ValueError('Region outside raster')
    return Window(c0,r0,c1-c0,r1-r0)


def draw_region(ds, geom, ref, year, region, out):
    w = cropped_window(ds, geom)
    factor=max(1, max(w.width,w.height)/1400)
    shape=(max(1,int(np.ceil(w.height/factor))),max(1,int(np.ceil(w.width/factor))))
    t=ds.window_transform(w)*Affine.scale(w.width/shape[1], w.height/shape[0])
    am=mask_geom(geom,shape,t)
    data, valid=valid_pixels(ds.read(window=w, out_shape=(7,*shape), masked=True,
                                     out_dtype='float32',resampling=Resampling.nearest))
    ok=valid & am
    left,bottom,right,top=ds.window_bounds(w); extent=(left,right,bottom,top)
    def rgb(indices):
        x=np.moveaxis(np.clip(data[list(indices)]/0.30,0,1),0,-1)
        x=np.nan_to_num(x,nan=0.)
        return np.dstack([x,ok.astype(float)])
    def scalar(band):
        return np.ma.array(data[band], mask=~ok)
    fig, ax=plt.subplots(2,3,figsize=(15,10),layout='constrained')
    ax=ax.ravel()
    ax[0].imshow(rgb([0,1,2]),extent=extent); ax[0].set_title('RGB (B4/B3/B2)')
    ax[1].imshow(rgb([3,0,1]),extent=extent); ax[1].set_title('False color (B8/B4/B3)')
    for i,band,name,cmap,lo,hi in [(2,4,'NDVI','RdYlGn',-1,1),(3,5,'EVI','RdYlGn',-1,1),(4,6,'Valid observations','viridis',3,30)]:
        im=ax[i].imshow(scalar(band),extent=extent,cmap=cmap,vmin=lo,vmax=hi)
        ax[i].set_title(name); fig.colorbar(im,ax=ax[i],shrink=.65,extend='both' if i==3 else 'max' if i==4 else 'neither')
    qa=np.ma.array(ok.astype('uint8'),mask=~am)
    im=ax[5].imshow(qa,extent=extent,cmap=ListedColormap(['#d64c4c','#4b9d79']),vmin=0,vmax=1,interpolation='nearest')
    cb=fig.colorbar(im,ax=ax[5],ticks=[.25,.75],shrink=.65); cb.ax.set_yticklabels(['NoData','Valid'])
    rg=ref.intersection(geom)
    if not rg.is_empty:
        gpd.GeoSeries([rg],crs=ds.crs).boundary.plot(ax=ax[5],color='#17202a',linewidth=.35,aspect=None)
    ax[5].set_title('Coverage + GMW outline')
    for a in ax:
        a.set_xlim(left,right); a.set_ylim(bottom,top); a.set_aspect('equal'); a.set_xticks([]); a.set_yticks([])
        a.set_facecolor('#eeeeee')
    fig.suptitle(f'{year} | {region} | Sentinel-2 preprocessing (May–Oct)\nUTM 49S • display resampled • RGB fixed stretch 0–0.30 • color limits only for display',fontsize=14)
    fig.savefig(out/f'preprocessing_{year}_{region}.png',dpi=150); plt.close(fig)


def draw_hist(year,edges,accum,out):
    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    for ax,(k,bins) in zip(axes,edges.items()):
        s=accum[k]
        ax.stairs(s['histogram'],bins,fill=True,alpha=.7)
        ax.set(title=f'{k} | outside shown range: {s["below"]+s["above"]:,}',xlabel=k,ylabel='Valid pixel count')
        ax.grid(alpha=.2)
    fig.suptitle(f'{year} — valid pixels in AOI (not mangrove-only)')
    fig.savefig(out/f'histogram_{year}.png',dpi=150); plt.close(fig)


def main():
    cfg=json.loads((ROOT/'config/project.json').read_text(encoding='utf-8'))
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--years',nargs='+',type=int,default=cfg['pilot_years']); args=p.parse_args()
    if not set(args.years)<=set(cfg['years']): p.error('Years outside config')
    out=ROOT/'outputs/maps/preprocessing'; out.mkdir(parents=True,exist_ok=True)
    tables=ROOT/'outputs/tables'; tables.mkdir(parents=True,exist_ok=True)
    aoi=read_geom(ROOT/cfg['aoi'],cfg['crs'])
    aoi_ll=gpd.GeoSeries([aoi],crs=cfg['crs']).to_crs('EPSG:4326').iloc[0]
    # Regional panels only: no changes to analysis AOI or grid.
    regions={}
    for name,b in [('mainland',box(110,-9,115,-6.4)),('bawean',box(110,-6.4,115,-4))]:
        part=aoi_ll.intersection(b)
        if not part.is_empty: regions[name]=gpd.GeoSeries([part],crs='EPSG:4326').to_crs(cfg['crs']).iloc[0]
    rows=[]; signature=None
    for year in sorted(set(args.years)):
        path=ROOT/f'outputs/preview/preview_{year}.tif'
        ref=read_geom(ROOT/f'data/processed/reference/mangrove_gresik_{year}.gpkg',cfg['crs'])
        with rasterio.open(path) as ds:
            sig=verify(ds,cfg,aoi)
            if signature is not None and signature!=sig: raise ValueError('Preview raster grids/extents differ between years')
            signature=sig
            row,edges,accum=scan(ds,aoi,ref,year,cfg)
            print(f'{year}: AOI {row["coverage_aoi_pct"]:.4f}% | GMW reference {row["coverage_reference_pct"]:.4f}% | invalid reference {row["invalid_reference_ha"]:.2f} ha')
            print(f'  QA: count below min={row["valid_count_below_min"]}; noninteger={row["valid_count_noninteger"]}; NDVI outside [-1,1]={row["ndvi_outside_unit"]}')
            for name,geom in regions.items(): draw_region(ds,geom,ref,year,name,out)
            draw_hist(year,edges,accum,out); rows.append(row)
    suffix='_'.join(str(y) for y in sorted(set(args.years)))
    csv=tables/f'preprocessing_qa_{suffix}.csv'; pd.DataFrame(rows).to_csv(csv,index=False)
    print('QA table:',csv); print('Maps:',out)
    print('Inspect the plots and QA warnings. Reference coverage is rasterized GMW, not classification accuracy. No final labels written.')

if __name__=='__main__': main()

"""Compare RF and annual GMW on the identical 20 m grid and valid AOI.
Run at repository root: python -m src.analyze_reference_overlap
GMW was used to derive labels: agreement is descriptive, not independent accuracy.
"""
import csv
import hashlib
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask, rasterize
from rasterio.warp import transform_geom
from rasterio.windows import Window

ROOT = Path(__file__).resolve().parents[1]
NODATA = -9999
YEARS = list(range(2019, 2026))


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def ratio(a, b):
    return a / b if b else None


def grid(ds):
    return ds.crs, ds.transform, ds.width, ds.height


def compare_block(a, roi, gmw):
    """0 neither; 1 RF only; 2 GMW only; 3 both; -9999 invalid/outside AOI."""
    valid = roi & np.isin(a[0], [0, 1]) & np.isfinite(a).all(axis=0) & (a != NODATA).all(axis=0) & (a[3] > 0)
    out = np.full(roi.shape, NODATA, dtype=np.int16)
    out[valid] = (a[0][valid] == 1).astype(np.int16) + 2 * gmw[valid].astype(np.int16)
    counts = np.bincount(out[valid], minlength=4).astype(np.int64)
    return out, counts


def main(root=ROOT):
    cfg = read_json(root / 'config/project.json')
    if cfg['run_id'] != 'gresik-v2' or cfg['years'] != YEARS:
        raise ValueError('Expected gresik-v2, 2019-2025')
    tables = root / 'outputs/tables'
    qa = {int(r['year']): r for r in read_csv(tables / 'annual_raster_qa.csv')}
    annual = {int(r['year']): r for r in read_csv(tables / 'annual.csv')}
    refs = root / 'data/processed/reference'
    rasters = root / 'outputs/rasters'
    outdir = rasters / 'reference_overlap'
    if set(qa) != set(YEARS) or set(annual) != set(YEARS):
        raise ValueError('Incomplete QA or annual table')
    # Validate every input before creating result files.
    for y in YEARS:
        p = rasters / f'annual_{y}.tif'
        if qa[y]['status'] != 'PASS' or sha256(p) != qa[y]['annual_sha256']:
            raise ValueError(f'{y}: annual raster hash differs from QA')
        if not (refs / f'mangrove_gresik_{y}.gpkg').is_file():
            raise FileNotFoundError(refs / f'mangrove_gresik_{y}.gpkg')
    outdir.mkdir(parents=True, exist_ok=True)
    rows = []
    first_grid = None
    staged = []
    for y in YEARS:
        rp = refs / f'mangrove_gresik_{y}.gpkg'
        with rasterio.open(rasters / f'annual_{y}.tif') as ds:
            if ds.count != 4 or str(ds.crs) != cfg['crs'] or ds.nodata != NODATA:
                raise ValueError(f'{y}: bad raster metadata')
            t = ds.transform
            if not np.allclose([t.a,t.b,t.d,t.e], [20,0,0,-20], rtol=0, atol=1e-8):
                raise ValueError(f'{y}: unexpected pixel geometry')
            pixel_ha = abs(t.a*t.e)/10000
            if first_grid is None:
                first_grid = grid(ds)
                aoigeom = [transform_geom('EPSG:4326', ds.crs, f['geometry']) for f in read_json(root / cfg['aoi'])['features']]
                roi = geometry_mask(aoigeom, out_shape=(ds.height, ds.width), transform=t, invert=True)
                aoi_n = int(roi.sum())
                if not aoi_n:
                    raise ValueError('Empty AOI')
            if grid(ds) != first_grid:
                raise ValueError(f'{y}: mismatched annual grid')
            g = gpd.read_file(rp, layer='mangrove')
            if g.crs is None or g.empty:
                raise ValueError(f'{y}: empty or missing CRS GMW')
            g = g.to_crs(ds.crs)
            if g.geometry.isna().any() or g.geometry.is_empty.any() or not g.geometry.is_valid.all() or not g.geom_type.isin(['Polygon','MultiPolygon']).all():
                raise ValueError(f'{y}: invalid reference geometry; inspect GPKG')
            # Use a pixel center rule, not all_touched. Overlaps burn the same value 1.
            gm = rasterize(((geom, 1) for geom in g.geometry), out_shape=roi.shape,
                           transform=t, fill=0, dtype='uint8', all_touched=False).astype(bool)
            gm &= roi
            gm_all = int(gm.sum())
            if not gm_all:
                raise ValueError(f'{y}: no GMW pixel within AOI')
            count = np.zeros(4, dtype=np.int64)
            dest = outdir / f'rf_gmw_{y}.tif'
            temp = outdir / f'.rf_gmw_{y}.tmp.tif'
            profile = dict(driver='GTiff',height=ds.height,width=ds.width,count=1,dtype='int16',
                           crs=ds.crs,transform=t,nodata=NODATA,compress='deflate',tiled=True,
                           blockxsize=256,blockysize=256)
            with rasterio.open(temp, 'w', **profile) as dst:
                dst.set_band_description(1, 'RF_GMW_overlap')
                dst.update_tags(run_id=cfg['run_id'],year=str(y),
                                classes='0=neither,1=RF_only,2=GMW_only,3=both,-9999=invalid_or_outside_AOI',
                                reference_rule='pixel_center; GMW-derived labels; descriptive agreement')
                for row in range(0,ds.height,512):
                    for col in range(0,ds.width,512):
                        w = Window(col,row,min(512,ds.width-col),min(512,ds.height-row))
                        sl = np.s_[row:row+int(w.height),col:col+int(w.width)]
                        out, n = compare_block(ds.read(window=w), roi[sl], gm[sl])
                        count += n
                        dst.write(out,1,window=w)
            neither, rf_only, gm_only, both = map(int,count)
            valid_n = int(count.sum())
            rf_n = rf_only+both
            gm_valid = gm_only+both
            if not valid_n or gm_valid > gm_all:
                raise ValueError(f'{y}: invalid comparison counts')
            if not np.isclose(valid_n*pixel_ha,float(annual[y]['valid_ha']),rtol=0,atol=1e-6) or not np.isclose(rf_n*pixel_ha,float(annual[y]['mangrove_ha']),rtol=0,atol=1e-6):
                raise ValueError(f'{y}: annual.csv does not match overlap raster')
            rows.append(dict(year=y, aoi_grid_ha=aoi_n*pixel_ha, valid_ha=valid_n*pixel_ha,
                coverage_pct=100*valid_n/aoi_n, rf_mangrove_ha=rf_n*pixel_ha,
                gmw_grid_all_aoi_ha=gm_all*pixel_ha, gmw_grid_valid_ha=gm_valid*pixel_ha,
                gmw_grid_nodata_ha=(gm_all-gm_valid)*pixel_ha, overlap_ha=both*pixel_ha,
                rf_only_ha=rf_only*pixel_ha, gmw_only_ha=gm_only*pixel_ha,
                neither_ha=neither*pixel_ha, rf_minus_gmw_valid_ha=(rf_only-gm_only)*pixel_ha,
                jaccard_iou=ratio(both,rf_only+gm_only+both),
                dice=ratio(2*both,rf_n+gm_valid),
                gmw_overlap_fraction=ratio(both,gm_valid), rf_overlap_fraction=ratio(both,rf_n),
                reference_sha256=sha256(rp), annual_sha256=qa[y]['annual_sha256']))
            staged.append((temp,dest))
            print(f'{y}: RF={rf_n*pixel_ha:.2f} | GMW valid={gm_valid*pixel_ha:.2f} | both={both*pixel_ha:.2f} | RF only={rf_only*pixel_ha:.2f} | GMW only={gm_only*pixel_ha:.2f} ha')
    csvpath = tables / 'rf_gmw_overlap.csv'
    tmpcsv = csvpath.with_suffix('.csv.tmp')
    with tmpcsv.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    for temp,dest in staged:
        temp.replace(dest)
    tmpcsv.replace(csvpath)
    print('PASS: QA hashes, annual totals and common-grid comparison verified.')
    print('Saved:', csvpath, 'and', outdir)
    print('GMW polygon absence is not independent ground truth; RF-only is not proven error or new mangrove.')


if __name__ == '__main__':
    main()

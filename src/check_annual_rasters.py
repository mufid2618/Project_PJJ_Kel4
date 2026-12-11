"""QA annual GeoTIFF vs verified V2 preview. Run: python -m src.check_annual_rasters"""
import csv
import json
import hashlib
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.windows import Window

ROOT = Path(__file__).resolve().parents[1]
NODATA = -9999


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def grid(ds):
    return ds.crs, ds.transform, ds.width, ds.height


def check_metadata(ds, cfg, names):
    if ds.count != len(names) or ds.crs != CRS.from_string(cfg['crs']) or ds.nodata != NODATA:
        raise ValueError(f'{ds.name}: wrong count, CRS or NoData')
    if any(t != 'float32' for t in ds.dtypes):
        raise ValueError(f'{ds.name}: expected float32')
    t = ds.transform
    a,b,c,d,e,f = cfg['transform']
    if not np.allclose([t.a,t.b,t.d,t.e],[a,b,d,e],rtol=0,atol=1e-8):
        raise ValueError(f'{ds.name}: wrong pixel size/rotation')
    for q in ((t.c-c)/a,(t.f-f)/e):
        if abs(q-round(q)) > 1e-6:
            raise ValueError(f'{ds.name}: misaligned grid origin')
    for actual, expected in zip(ds.descriptions,names):
        if actual and actual != expected:
            raise ValueError(f'{ds.name}: unexpected band {actual!r}; expected {expected!r}')
    return all(ds.descriptions)


def check_year(root, cfg, year, previous_grid=None):
    annual = root / f'outputs/rasters/annual_{year}.tif'
    preview = root / f'outputs/preview/preview_{year}.tif'
    counters = dict(valid_pixels=0,mangrove_pixels=0,non_mangrove_pixels=0,
                    invalid_class=0,nonfinite_values=0,partial_nodata=0,
                    mask_mismatch=0,ndvi_mismatch=0,evi_mismatch=0,count_mismatch=0,
                    ndvi_outside_unit=0,count_below_min=0,count_noninteger=0,
                    evi_outside_inspection=0)
    with rasterio.open(annual) as a, rasterio.open(preview) as p:
        named_a = check_metadata(a,cfg,('class','NDVI','EVI','valid_count'))
        named_p = check_metadata(p,cfg,('B4','B3','B2','B8','NDVI','EVI','valid_count'))
        g = grid(a)
        if g != grid(p) or (previous_grid is not None and g != previous_grid):
            raise ValueError(f'{year}: grid/extent differs from preview or other annual raster')
        for y in range(0,a.height,512):
            for x in range(0,a.width,512):
                w = Window(x,y,min(512,a.width-x),min(512,a.height-y))
                av, pv = a.read(window=w), p.read(window=w)
                aok = np.isfinite(av) & (av != NODATA)
                pok = np.isfinite(pv) & (pv != NODATA)
                v, ref = aok.all(axis=0), pok.all(axis=0)
                common = v & ref
                cl, nd, ev, ct = av
                counters['nonfinite_values'] += int((~np.isfinite(av)).sum())
                counters['partial_nodata'] += int((aok.any(axis=0) & ~v).sum())
                counters['mask_mismatch'] += int((v != ref).sum())
                counters['invalid_class'] += int((~np.isin(cl,[0,1,NODATA])).sum())
                counters['valid_pixels'] += int(v.sum())
                counters['mangrove_pixels'] += int((v & (cl==1)).sum())
                counters['non_mangrove_pixels'] += int((v & (cl==0)).sum())
                counters['ndvi_outside_unit'] += int((v & (np.abs(nd)>1.00001)).sum())
                counters['count_below_min'] += int((v & (ct<cfg['min_observations'])).sum())
                counters['count_noninteger'] += int((v & (np.abs(ct-np.round(ct))>1e-4)).sum())
                counters['evi_outside_inspection'] += int((v & ((ev< -1)|(ev>2))).sum())
                for k, i, j in [('ndvi_mismatch',1,4),('evi_mismatch',2,5),('count_mismatch',3,6)]:
                    aa, pp = av[i][common], pv[j][common]
                    equal = aa == pp if k=='count_mismatch' else np.isclose(aa,pp,rtol=1e-5,atol=1e-5)
                    counters[k] += int((~equal).sum())
        problems = [k for k,n in counters.items() if n and k not in ('valid_pixels','mangrove_pixels','non_mangrove_pixels','evi_outside_inspection')]
        if not counters['valid_pixels']: problems.append('no_valid_pixels')
        if not counters['mangrove_pixels'] or not counters['non_mangrove_pixels']: problems.append('missing_class')
        row = dict(year=year,status='FAIL' if problems else 'PASS',crs=str(a.crs),width=a.width,height=a.height,
                   bands=a.count,nodata=a.nodata,band_descriptions_verified=bool(named_a and named_p),
                   **counters,issues=';'.join(problems))
    row['annual_sha256']=digest(annual)
    row['preview_sha256']=digest(preview)
    return row,g


def main():
    cfg=json.loads((ROOT/'config/project.json').read_text(encoding='utf-8-sig'))
    if cfg['run_id'] != 'gresik-v2': raise ValueError('Expected gresik-v2 config')
    spec=json.loads((ROOT/'outputs/models/model_spec.json').read_text(encoding='utf-8-sig'))
    if spec['chosen']!='S1' or spec['features']!=['B2','B3','B4','B8','B11','B12','NDVI','EVI']:
        raise ValueError('Expected locked S1')
    # Check the locked inputs, including config; handle Windows path separators.
    for path,expected in spec['signature'].items():
        if digest(ROOT/path.replace('\\','/'))!=expected:
            raise ValueError(f'Locked input changed: {path}')
    rows=[]; first=None
    for y in cfg['years']:
        try:
            task=json.loads((ROOT/f'outputs/tables/task_annual_{y}.json').read_text(encoding='utf-8-sig'))
            if task['year']!=y or task['run_id']!=cfg['run_id']:
                raise ValueError('Annual task record is not for current run/year')
            row,g=check_year(ROOT,cfg,y,first)
            if first is None: first=g
            row['task_id']=task['task_id']
        except (OSError,ValueError,KeyError,rasterio.errors.RasterioError) as exc:
            row=dict(year=y,status='FAIL',issues=str(exc))
        rows.append(row)
        print(f"{y}: {row['status']} | valid={row.get('valid_pixels','-')} | mask mismatch={row.get('mask_mismatch','-')} | NDVI/EVI/count mismatch={row.get('ndvi_mismatch','-')}/{row.get('evi_mismatch','-')}/{row.get('count_mismatch','-')} | {row.get('issues','')}")
        if row.get('band_descriptions_verified') is False:
            print('  NOTE: Missing band descriptions; using documented export order.')
    dest=ROOT/'outputs/tables/annual_raster_qa.csv'; dest.parent.mkdir(parents=True,exist_ok=True)
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with dest.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    print('Saved:',dest)
    if any(row['status']!='PASS' for row in rows):
        raise SystemExit('QA FAILED. Inspect CSV before analysis.')
    print('All annual rasters passed QA against local V2 previews.')
    print('EVI outside [-1,2] is reported, not clipped or treated as failure.')
    print('QA does not establish export provenance from TIFF metadata or independent map accuracy.')

if __name__=='__main__': main()

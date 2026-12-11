"""Coverage-controlled annual trend and adjacent-year transitions; no raster changes.
Run from project root: python -m src.analyze_temporal
"""
import csv
import hashlib
import json
from contextlib import ExitStack
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from rasterio.windows import Window

ROOT = Path(__file__).resolve().parents[1]
NODATA = -9999


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def save_csv(path, rows):
    temp = path.with_suffix('.csv.tmp')
    with temp.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    temp.replace(path)


def safe_div(a, b):
    return a / b if b else None


def grid(ds):
    return ds.crs, ds.transform, ds.width, ds.height


def main(root=ROOT):
    cfg = read_json(root / 'config/project.json')
    years = cfg['years']
    if cfg['run_id'] != 'gresik-v2' or years != list(range(2019, 2026)):
        raise ValueError('Expected gresik-v2, 2019–2025')
    tables = root / 'outputs/tables'
    qa = {int(r['year']): r for r in read_csv(tables / 'annual_raster_qa.csv')}
    annual = {int(r['year']): r for r in read_csv(tables / 'annual.csv')}
    old_change = read_json(tables / 'change.json')
    if set(qa) != set(years) or set(annual) != set(years):
        raise ValueError('QA or annual table missing years')
    paths = [root / f'outputs/rasters/annual_{y}.tif' for y in years]
    for y, path in zip(years, paths):
        if qa[y]['status'] != 'PASS' or sha256(path) != qa[y]['annual_sha256']:
            raise ValueError(f'{y}: raster not verified by latest QA')
    pairs = list(zip(range(6), range(1, 7))) + [(0, 6)]
    # Each pair: common count, stable non, gain, loss, stable mangrove, stable NDVI/EVI delta sums.
    counts = {p: np.zeros(5, dtype=np.int64) for p in pairs}
    deltas = {p: np.zeros(2, dtype=np.float64) for p in pairs}
    observed = np.zeros((7, 2), dtype=np.int64)  # valid, mangrove within AOI
    fixed = np.zeros(7, dtype=np.int64)
    fixed_sums = np.zeros((7, 2), dtype=np.float64)
    aoi_n = common_n = 0
    with ExitStack() as stack:
        ds = [stack.enter_context(rasterio.open(p)) for p in paths]
        first = ds[0]
        for d in ds:
            if grid(d) != grid(first) or d.count != 4 or d.nodata != NODATA or str(d.crs) != cfg['crs']:
                raise ValueError(f'Grid/band/CRS/NoData mismatch: {d.name}')
        t = first.transform
        if not np.allclose([t.a, t.b, t.d, t.e], [20, 0, 0, -20], rtol=0, atol=1e-8):
            raise ValueError('Expected 20m north-up grid')
        pixel_ha = abs(t.a * t.e) / 10000
        geom = [transform_geom('EPSG:4326', first.crs, f['geometry']) for f in read_json(root / cfg['aoi'])['features']]
        # Use the same center-of-pixel AOI rule as src.analyze.
        mask = geometry_mask(geom, out_shape=(first.height, first.width), transform=t, invert=True)
        for y in range(0, first.height, 512):
            for x in range(0, first.width, 512):
                w = Window(x, y, min(512, first.width-x), min(512, first.height-y))
                roi = mask[y:y+int(w.height), x:x+int(w.width)]
                if not roi.any():
                    continue
                aoi_n += int(roi.sum())
                a = [d.read(window=w) for d in ds]
                valid = [roi & np.isin(z[0], [0, 1]) & np.isfinite(z).all(axis=0) & (z != NODATA).all(axis=0) & (z[3] > 0) for z in a]
                mang = [v & (z[0] == 1) for v,z in zip(valid,a)]
                common = np.logical_and.reduce(valid)
                common_n += int(common.sum())
                for i in range(7):
                    observed[i] += [int(valid[i].sum()), int(mang[i].sum())]
                    m = common & mang[i]
                    fixed[i] += int(m.sum())
                    fixed_sums[i] += [a[i][b][m].sum(dtype=np.float64) for b in (1,2)]
                for p in pairs:
                    i,j = p
                    c = valid[i] & valid[j]
                    gain = c & ~mang[i] & mang[j]
                    loss = c & mang[i] & ~mang[j]
                    stable = c & mang[i] & mang[j]
                    non = c & ~mang[i] & ~mang[j]
                    counts[p] += [int(q.sum()) for q in (c,non,gain,loss,stable)]
                    deltas[p] += [np.subtract(a[j][b][stable],a[i][b][stable],dtype=np.float64).sum() for b in (1,2)]
    if not aoi_n or not common_n:
        raise ValueError('No common valid area across all seven years')
    fixed_rows = []
    for i,y in enumerate(years):
        v,m = observed[i]
        if not np.isclose(v*pixel_ha, float(annual[y]['valid_ha']), rtol=0, atol=1e-6) or not np.isclose(m*pixel_ha, float(annual[y]['mangrove_ha']), rtol=0, atol=1e-6):
            raise ValueError(f'{y}: annual.csv does not agree with current rasters')
        fixed_rows.append(dict(year=y, observed_valid_ha=v*pixel_ha, observed_mangrove_ha=m*pixel_ha,
            common_valid_ha=common_n*pixel_ha, common_coverage_pct=100*common_n/aoi_n,
            common_mangrove_ha=fixed[i]*pixel_ha, common_mangrove_pct=100*fixed[i]/common_n,
            common_ndvi_mean=safe_div(float(fixed_sums[i,0]),int(fixed[i])),
            common_evi_mean=safe_div(float(fixed_sums[i,1]),int(fixed[i])),
            change_from_previous_ha=None if i==0 else (fixed[i]-fixed[i-1])*pixel_ha))
    pair_rows = []
    for p in pairs:
        i,j = p
        c,n,g,l,s = (int(q) for q in counts[p])
        if c != n+g+l+s or not c:
            raise ValueError(f'Invalid transition partition {years[i]}–{years[j]}')
        pair_rows.append(dict(start_year=years[i],end_year=years[j],comparable_ha=c*pixel_ha,
            comparable_coverage_pct=100*c/aoi_n, start_mangrove_ha=(s+l)*pixel_ha,
            end_mangrove_ha=(s+g)*pixel_ha,gain_ha=g*pixel_ha,loss_ha=l*pixel_ha,
            stable_mangrove_ha=s*pixel_ha,stable_non_ha=n*pixel_ha,net_ha=(g-l)*pixel_ha,
            net_pct=safe_div(100*(g-l),s+l),stable_ndvi_delta=safe_div(float(deltas[p][0]),s),
            stable_evi_delta=safe_div(float(deltas[p][1]),s)))
    endpoint=pair_rows[-1]
    for key in ('start_year','end_year','comparable_ha','gain_ha','loss_ha','stable_mangrove_ha','stable_non_ha','net_ha'):
        if not np.isclose(endpoint[key], old_change[key], rtol=0, atol=1e-6):
            raise ValueError(f'Endpoint disagrees with change.json: {key}')
    for key in ('stable_ndvi_delta','stable_evi_delta'):
        if (endpoint[key] is None) != (old_change[key] is None) or (endpoint[key] is not None and not np.isclose(endpoint[key],old_change[key],rtol=0,atol=1e-6)):
            raise ValueError(f'Endpoint disagrees with change.json: {key}')
    save_csv(tables/'annual_common_valid.csv',fixed_rows)
    save_csv(tables/'change_pairs.csv',pair_rows)
    print(f'All-year common valid area: {common_n*pixel_ha:.2f} ha ({100*common_n/aoi_n:.2f}%)')
    for r in fixed_rows:
        print(f"{r['year']}: common mangrove={r['common_mangrove_ha']:.2f} ha")
    for r in pair_rows:
        print(f"{r['start_year']}-{r['end_year']}: gain={r['gain_ha']:.2f} | loss={r['loss_ha']:.2f} | net={r['net_ha']:.2f} ha")
    print('PASS: annual totals, endpoint transitions and QA raster hashes verified.')
    print('Saved annual_common_valid.csv and change_pairs.csv. No rasters changed.')


if __name__ == '__main__':
    main()

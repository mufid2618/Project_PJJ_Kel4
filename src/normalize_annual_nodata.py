"""Normalize only NaN outside verified valid support; keep original GEE files.
Run from project root: python -m src.normalize_annual_nodata
"""
import csv
import json
import os
import shutil
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window
from .check_annual_rasters import check_year, digest, grid, NODATA

ROOT = Path(__file__).resolve().parents[1]


def windows(ds):
    for y in range(0, ds.height, 512):
        for x in range(0, ds.width, 512):
            yield Window(x, y, min(512, ds.width-x), min(512, ds.height-y))


def normalized(a, p):
    ref = (np.isfinite(p) & (p != NODATA)).all(axis=0)
    valid = np.isfinite(a) & (a != NODATA)
    if np.isinf(a).any() or (valid.any(axis=0) & ~valid.all(axis=0)).any():
        raise ValueError('Infinity or partial NoData found')
    if not np.array_equal(valid.all(axis=0), ref):
        raise ValueError('Valid mask differs from preview')
    if not np.isin(a[0][np.isfinite(a[0])], [0, 1, NODATA]).all():
        raise ValueError('Unexpected finite class')
    nans = np.isnan(a)
    if (nans.any(axis=0) & ref).any():
        raise ValueError('NaN on valid reference pixel')
    return np.where(nans, np.float32(NODATA), a), int(nans.sum())


def convert(srcpath, preview, target):
    count = 0
    with rasterio.open(srcpath) as a, rasterio.open(preview) as p:
        if grid(a) != grid(p):
            raise ValueError('Grid differs from preview')
        profile = a.profile.copy()
        # Lossless compression; preserve original grid, dtype, count, CRS and nodata.
        profile.update(driver='GTiff', compress='deflate', predictor=3,
                       tiled=True, blockxsize=256, blockysize=256, nodata=NODATA)
        with rasterio.open(target, 'w', **profile) as dst:
            dst.update_tags(**a.tags())
            for i, name in enumerate(a.descriptions, 1):
                if name:
                    dst.set_band_description(i, name)
                dst.update_tags(i, **a.tags(i))
            dst.scales = a.scales
            dst.offsets = a.offsets
            for w in windows(a):
                expected, n = normalized(a.read(window=w), p.read(window=w))
                dst.write(expected, window=w)
                count += n
    # Reopen the output: verify every value against exactly the intended substitution.
    with rasterio.open(srcpath) as a, rasterio.open(preview) as p, rasterio.open(target) as b:
        if grid(a) != grid(b) or a.count != b.count or a.dtypes != b.dtypes or b.nodata != NODATA or a.descriptions != b.descriptions:
            raise ValueError('Output metadata mismatch')
        for w in windows(a):
            expected, _ = normalized(a.read(window=w), p.read(window=w))
            if not np.array_equal(expected, b.read(window=w)):
                raise ValueError('Output values differ from intended NaN substitution')
    return count


def main():
    cfg = json.loads((ROOT/'config/project.json').read_text(encoding='utf-8-sig'))
    spec = json.loads((ROOT/'outputs/models/model_spec.json').read_text(encoding='utf-8-sig'))
    if cfg['run_id'] != 'gresik-v2' or spec['chosen'] != 'S1':
        raise ValueError('Expected gresik-v2 and locked S1')
    for path, expected in spec['signature'].items():
        if digest(ROOT/path.replace('\\', '/')) != expected:
            raise ValueError(f'Locked input changed: {path}')
    rasters = ROOT/'outputs/rasters'
    backup = rasters/'original_gee'
    log = ROOT/'outputs/tables/annual_nodata_normalization.csv'
    if log.exists() or backup.exists():
        raise FileExistsError('Existing normalization log/backup; inspect before rerunning. No files changed.')
    first = None
    rows = []
    for y in cfg['years']:
        task = json.loads((ROOT/f'outputs/tables/task_annual_{y}.json').read_text(encoding='utf-8-sig'))
        if task['year'] != y or task['run_id'] != cfg['run_id']:
            raise ValueError(f'{y}: wrong export record')
        row, g = check_year(ROOT, cfg, y, first)
        first = g if first is None else first
        if set(filter(None, row['issues'].split(';'))) - {'invalid_class', 'nonfinite_values'}:
            raise ValueError(f'{y}: other QA failures: {row["issues"]}')
        rows.append(row)
        print(f'{y}: preflight {row["issues"] or "PASS"}', flush=True)
    backup.mkdir()
    # Back up every original before replacing any active raster.
    for row in rows:
        y = row['year']
        src = rasters/f'annual_{y}.tif'
        dst = backup/src.name
        shutil.copy2(src, dst)
        if digest(dst) != row['annual_sha256']:
            raise ValueError(f'{y}: backup checksum mismatch')
    records = []
    for row in rows:
        y = row['year']
        src = rasters/f'annual_{y}.tif'
        original = backup/src.name
        tmp = rasters/f'.annual_{y}_normalized.tmp.tif'
        if tmp.exists():
            raise FileExistsError(tmp)
        if digest(src) != row['annual_sha256']:
            raise ValueError(f'{y}: source changed since preflight')
        try:
            n = convert(original, ROOT/f'outputs/preview/preview_{y}.tif', tmp)
            new_sha = digest(tmp)
            os.replace(tmp, src)
        finally:
            tmp.unlink(missing_ok=True)
        records.append(dict(year=y, nan_values_replaced=n, valid_pixels=row['valid_pixels'],
                            mangrove_pixels=row['mangrove_pixels'], non_mangrove_pixels=row['non_mangrove_pixels'],
                            original_sha256=row['annual_sha256'], normalized_sha256=new_sha,
                            preview_sha256=row['preview_sha256']))
        print(f'{y}: PASS | NaN replaced={n} | all other values unchanged', flush=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0])); writer.writeheader(); writer.writerows(records)
    print('Original GEE rasters:', backup)
    print('Normalization log:', log)
    print('Run python -m src.check_annual_rasters before analysis.')


if __name__ == '__main__':
    main()

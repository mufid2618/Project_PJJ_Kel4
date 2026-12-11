"""Generate provisional GMW-based sample candidates; run from repository root.
No final train/val/test files are written. Review labels before splitting.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer

from .common import ROOT, config
from .check_samples import spatial_key

CRS = 'EPSG:32749'
SPLITS = ('train', 'val', 'test')
TARGET = {'train': 150, 'val': 50, 'test': 50}
TO_WGS84 = Transformer.from_crs(CRS, 'EPSG:4326', always_xy=True)


def read_geom(path):
    frame = gpd.read_file(path)
    if frame.empty or frame.crs is None:
        raise ValueError(f'Empty data or missing CRS: {path}')
    geom = frame.to_crs(CRS).geometry.make_valid().union_all()
    if geom.is_empty or not geom.is_valid:
        raise ValueError(f'Invalid geometry: {path}')
    return geom


def assigned_split(block, seed):
    u = int(hashlib.sha256(f'{seed}:{block}'.encode()).hexdigest()[:8], 16) / 2**32
    return 'train' if u < .6 else 'val' if u < .8 else 'test'


def draw(geom, targets, rng, seed, used, block_counts, max_per_block=5):
    """Draw on the exact 20 m pixel centres; avoid repeats and limit clustering."""
    if geom.is_empty:
        raise ValueError('Candidate stratum is empty')
    shapely.prepare(geom)
    xmin, ymin, xmax, ymax = geom.bounds
    lo = np.floor(np.array([xmin, ymin]) / 20).astype(int)
    hi = np.ceil(np.array([xmax, ymax]) / 20).astype(int)
    got = Counter()
    rows = []
    for _ in range(160):
        if all(got[s] >= targets[s] for s in SPLITS):
            break
        ij = rng.integers(lo, hi, size=(50000, 2))
        xy = ij * 20 + 10
        inside = shapely.contains_xy(geom, xy[:, 0], xy[:, 1])
        for i, j in ij[inside]:
            if all(got[s] >= targets[s] for s in SPLITS):
                break
            key = (int(i), int(j))
            if key in used:
                continue
            x, y = int(i)*20+10, int(j)*20+10
            block = f'{x//1000}:{y//1000}'
            split = assigned_split(block, seed)
            if got[split] >= targets[split] or block_counts[block] >= max_per_block:
                continue
            lon, lat = TO_WGS84.transform(x, y)
            if spatial_key(lon, lat) != (block, key):
                raise ValueError('Pixel/block mismatch with check_samples.py')
            used.add(key)
            block_counts[block] += 1
            got[split] += 1
            rows.append((lon, lat, block, split))
    if any(got[s] != targets[s] for s in SPLITS):
        raise ValueError(f'Insufficient candidates: {dict(got)}; target {targets}. '
                         'Review geometry and block distribution; do not silently relax rules.')
    return rows


def generate_year(aoi, ref, year, seed):
    # A full 20 m inward buffer is conservative; narrow stands may be missed.
    pos = aoi.intersection(ref.buffer(-20))
    near = aoi.intersection(ref.buffer(500)).difference(ref.buffer(60)).buffer(-0.01)
    far = aoi.difference(ref.buffer(500)).buffer(-0.01)
    half = {s: TARGET[s]//2 for s in SPLITS}
    used = set()
    features = []
    class_blocks = {0: Counter(), 1: Counter()}
    for index, (cls, stratum, geom, targets) in enumerate([
        (1, 'gmw_interior_20m', pos, TARGET),
        (0, 'outside_gmw_60_500m', near, half),
        (0, 'outside_gmw_gt500m', far, {s: TARGET[s]-half[s] for s in SPLITS}),
    ]):
        rng = np.random.default_rng(np.random.SeedSequence([seed, year, index]))
        rows = draw(geom, targets, rng, seed, used, class_blocks[cls])
        for lon, lat, block, split in rows:
            features.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [lon, lat]},
                'properties': {'sample_id': f'{year}_{cls}_{len(features)+1:04d}', 'year': year,
                    'class_id': cls, 'source': f'GMW v4.1.12 {year}; {stratum}',
                    'confidence': 'provisional', 'review_status': 'pending',
                    'stratum': stratum, 'block_id': block, 'split': split}})
    return features


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--years', nargs='+', type=int)
    args = ap.parse_args()
    cfg = config()
    years = sorted(set(args.years or cfg['years']))
    if not set(years).issubset(cfg['years']):
        ap.error('Year outside project config')
    if cfg['crs'] != CRS or cfg['transform'] != [20,0,0,0,-20,10000000]:
        raise ValueError('This generator assumes the frozen UTM 49S 20 m grid')
    if (ROOT/'outputs/models/model_spec.json').exists():
        raise ValueError('Model locked: do not regenerate candidate labels for this run')
    aoi = read_geom(ROOT/cfg['aoi'])
    features = []
    stats = []
    for year in years:
        ref = read_geom(ROOT/f'data/processed/reference/mangrove_gresik_{year}.gpkg')
        fs = generate_year(aoi, ref, year, cfg['seed'])
        features.extend(fs)
        for split in SPLITS:
            for cls in (0, 1):
                rows = [f['properties'] for f in fs if f['properties']['split']==split and f['properties']['class_id']==cls]
                stats.append(dict(year=year, split=split, class_id=cls, candidates=len(rows),
                                  blocks=len({r['block_id'] for r in rows}),
                                  review_status='pending'))
        print(f'{year}: {len(fs)} provisional candidates')
    out = ROOT/'data/processed/samples/draft'
    out.mkdir(parents=True, exist_ok=True)
    suffix = 'all' if years == sorted(cfg['years']) else '_'.join(map(str, years))
    path = out/f'candidates_{suffix}.geojson'
    if path.exists():
        raise FileExistsError(f'{path} already exists; preserve previous review before regenerating')
    path.write_text(json.dumps({'type':'FeatureCollection','features':features}, indent=2), encoding='utf-8')
    table = ROOT/'outputs/tables'/f'sample_candidates_{suffix}.csv'
    table.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(stats)
    df.to_csv(table, index=False)
    print(df.to_string(index=False))
    print(f'Total: {len(features)} candidates; all pending review')
    print(f'Draft: {path.relative_to(ROOT)}\nSummary: {table.relative_to(ROOT)}')
    print('No final split files written. Review candidate labels and imagery before using split_samples.')


if __name__ == '__main__':
    main()

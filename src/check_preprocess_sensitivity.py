"""Compare Cloud Score+ thresholds using the existing GEE preprocessing.
Run from repository root: python -m src.check_preprocess_sensitivity --years 2022
No config edits, exports, or model training. Results are coverage diagnostics only.
"""
import argparse
import csv
import os
import json

import ee
import geopandas as gpd
from dotenv import load_dotenv
from shapely.geometry import mapping

from .common import ROOT, config, read_json
from .preprocess import build


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--years', nargs='+', type=int, default=[2022])
    ap.add_argument('--thresholds', nargs='+', type=float, default=[0.60, 0.55])
    args = ap.parse_args()
    cfg = config()
    if not set(args.years) <= set(cfg['years']):
        ap.error('Tahun di luar config')
    if any(not 0 < t <= 1 for t in args.thresholds):
        ap.error('Threshold harus antara 0 dan 1')
    load_dotenv(ROOT / '.env')
    project = os.getenv('EE_PROJECT')
    if not project:
        raise ValueError('Isi EE_PROJECT dalam .env')
    ee.Initialize(project=project)
    data = read_json(ROOT / cfg['aoi'])
    aoi = ee.FeatureCollection([ee.Feature(ee.Geometry(f['geometry'])) for f in data['features']]).geometry()
    # Same mainland/Bawean latitude separator used in the AOI workflow.
    north = ee.Geometry.Rectangle([110, -6.4, 115, -4], None, False)
    bawean = aoi.intersection(north, 1)
    rows = []
    out = ROOT / 'outputs/tables' / ('sensitivity_' + '_'.join(map(str, args.years)) + '.csv')
    out.parent.mkdir(parents=True, exist_ok=True)
    for year in args.years:
        ref = gpd.read_file(ROOT / f'data/processed/reference/mangrove_gresik_{year}.gpkg').to_crs(4326)
        # Use the reference polygons, not the entire bounding box.
        geom = json.loads(json.dumps(mapping(ref.geometry.union_all())))
        gmw = ee.Geometry(geom).intersection(aoi, 1)
        for threshold in args.thresholds:
            local_cfg = dict(cfg, cloud_threshold=threshold)
            print(f'{year}: cs_cdf >= {threshold:.2f}; min obs={cfg["min_observations"]}', flush=True)
            stack, n = build(aoi, year, local_cfg)
            mask = stack.select('NDVI').mask().unmask(0, False).clip(aoi).rename('valid')
            row = dict(year=year, cloud_threshold=threshold, min_observations=cfg['min_observations'], raw_scenes=n)
            for name, region in [('aoi', aoi), ('bawean', bawean), ('gmw', gmw)]:
                result = mask.reduceRegion(reducer=ee.Reducer.mean(), geometry=region,
                    crs=cfg['crs'], crsTransform=cfg['transform'], maxPixels=10**9, tileScale=4).getInfo()
                value = result.get('valid')
                if value is None:
                    raise ValueError(f'No coverage result for {year}/{name}')
                row[f'coverage_{name}_pct'] = 100 * value
                print(f'  {name}: {100*value:.4f}%', flush=True)
            rows.append(row)
            # Save completed comparisons even if a later request times out.
            with out.open('w', newline='', encoding='utf-8') as f:
                w = csv.DictWriter(f, fieldnames=list(row))
                w.writeheader(); w.writerows(rows)
    print(f'Saved: {out}')
    print('Coverage only; visually inspect a new composite before changing the final configuration.')


if __name__ == '__main__':
    main()

"""Attach native SRTM terrain values to the 24 diagnostic audit points.
Run from project root: python -m src.audit_topography
No changes to S1 inputs, labels, rasters, or model configuration.
"""
import csv
import math
import os
from pathlib import Path

import ee
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DATASET = 'USGS/SRTMGL1_003'


def main():
    load_dotenv(ROOT / '.env')
    project = os.getenv('EE_PROJECT')
    if not project:
        raise ValueError('EE_PROJECT missing in .env')
    src = ROOT / 'outputs/tables/spatial_audit_2025.csv'
    dst = ROOT / 'outputs/tables/spatial_audit_topography_2025.csv'
    with src.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    expected = {f'{r}-{i:02d}' for r in ('MAINLAND','BAWEAN') for i in range(1,13)}
    if len(rows) != 24 or {r['audit_id'] for r in rows} != expected:
        raise ValueError('Expected 24 unique audit IDs')
    for r in rows:
        lon, lat = float(r['longitude']), float(r['latitude'])
        if not (112 <= lon <= 113 and -8 <= lat <= -5):
            raise ValueError(f'Unexpected coordinates: {r["audit_id"]}')
        if int(r['year']) != 2025:
            raise ValueError('Expected 2025 audit')
    ee.Initialize(project=project)
    dem = ee.Image(DATASET).select('elevation')
    terrain = dem.rename('elevation_m').addBands(ee.Terrain.slope(dem).rename('slope_deg'))
    fc = ee.FeatureCollection([
        ee.Feature(ee.Geometry.Point([float(r['longitude']), float(r['latitude'])]), {'audit_id':r['audit_id']})
        for r in rows
    ])
    # Use native DEM projection; calculate slope before any reprojection.
    sampled = terrain.reduceRegions(collection=fc, reducer=ee.Reducer.first(), crs=dem.projection()).getInfo()
    lookup = {f['properties']['audit_id']: f['properties'] for f in sampled['features']}
    if set(lookup) != expected:
        raise ValueError('Unexpected missing or extra audit IDs in GEE response')
    out = []
    for r in rows:
        p = lookup[r['audit_id']]
        vals = {}
        for k in ('elevation_m','slope_deg'):
            x = p.get(k)
            vals[k] = float(x) if x is not None and math.isfinite(float(x)) else None
        if vals['slope_deg'] is not None and not 0 <= vals['slope_deg'] <= 90:
            raise ValueError(f'Invalid slope: {r["audit_id"]}')
        row = dict(r, **vals, terrain_status='PASS' if all(v is not None for v in vals.values()) else 'MISSING', terrain_source=DATASET)
        out.append(row)
        print(f"{r['audit_id']:12} | {r['category']:8} | elevation={vals['elevation_m']} m | slope={vals['slope_deg']} deg | {row['terrain_status']}")
    tmp = dst.with_suffix('.csv.tmp')
    with tmp.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader(); w.writerows(out)
    tmp.replace(dst)
    print(f'Saved: {dst}')
    print('Diagnostic only. No model changes or accuracy estimates.')


if __name__ == '__main__':
    main()

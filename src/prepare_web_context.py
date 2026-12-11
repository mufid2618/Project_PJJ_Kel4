"""Publish AOI and actual model metrics for WebGIS before annual rasters are ready.
Run from the repository root: python -m src.prepare_web_context
Does not change the frozen model, samples, manifest or any scientific outputs.
"""
import json
import math
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def main():
    cfg = read(ROOT / 'config/project.json')
    dest = ROOT / 'web/public/data'
    dest.mkdir(parents=True, exist_ok=True)
    # Context has its own AOI; never overwrite aoi.geojson from export_web.
    aoi = ROOT / cfg['aoi']
    geo = read(aoi)
    if geo.get('type') != 'FeatureCollection' or not geo.get('features'):
        raise ValueError('AOI must be a nonempty GeoJSON FeatureCollection')
    model_path = ROOT / 'outputs/models/model_spec.json'
    model = read(model_path) if model_path.exists() else None
    metrics = []
    for year in cfg['years']:
        p = ROOT / f'outputs/tables/metrics_{year}.json'
        if not p.exists():
            print(f'{year}: metrics not available'); continue
        if not model:
            raise ValueError('Testing metrics exist but model_spec.json is missing')
        row = read(p)
        matrix = row['confusion_matrix']
        if row['year'] != year or len(matrix) != 2 or any(len(r) != 2 for r in matrix):
            raise ValueError(f'Invalid metrics: {year}')
        if any(not isinstance(v, int) or v < 0 for r in matrix for v in r):
            raise ValueError(f'Invalid confusion matrix: {year}')
        if sum(sum(r) for r in matrix) != row['n_valid'] or not 0 < row['n_valid'] <= row['n_requested']:
            raise ValueError(f'Invalid sample counts: {year}')
        if abs((matrix[0][0]+matrix[1][1])/row['n_valid']-row['overall_accuracy']) > 1e-8:
            raise ValueError(f'Accuracy does not match confusion matrix: {year}')
        for key in ('overall_accuracy','macro_f1','mangrove_precision','mangrove_recall','mangrove_f1'):
            if not math.isfinite(row[key]) or not 0 <= row[key] <= 1:
                raise ValueError(f'Invalid {key}: {year}')
        metrics.append(row)
    if model:
        # Verify the locked inputs before showing associated evaluation metrics.
        import hashlib
        for relative, expected in model['signature'].items():
            p = ROOT / relative.replace('\\','/')
            if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
                raise ValueError(f'Locked input signature mismatch: {relative}')
    out = {'schema_version':1,'run_id':cfg['run_id'],'aoi':'context_aoi.geojson',
           'years':cfg['years'],'metrics':metrics,'resolution':abs(cfg['transform'][0]),
           'crs':cfg['crs'],'model':{k:model[k] for k in ('chosen','features','means')} if model else None}
    shutil.copy2(aoi, dest/'context_aoi.geojson')
    tmp=dest/'context.json.tmp'
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    tmp.replace(dest/'context.json')
    print(f'Web context ready: {dest} | {len(metrics)} actual evaluation years')
    print('No annual raster statistics simulated; export_web will supply final results.')

if __name__ == '__main__':
    main()

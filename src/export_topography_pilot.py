"""Export paired S1/S2 pilot, without changing the locked baseline.
Run from root: python -m src.export_topography_pilot --year 2025
"""
import argparse
import os
from pathlib import Path
from .common import ROOT, config, read_json, write_json
from .pipeline import signature, digest
from .preprocess import FEATURES, build
from .model import train, score
from .check_samples import check
from . import experiment_topography as exp


def main():
    import ee
    from dotenv import load_dotenv
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--year', type=int, default=2025)
    args = parser.parse_args()
    year = args.year
    cfg = config()
    if year not in cfg['pilot_years']:
        parser.error('Year must be a configured pilot year.')
    sig = signature()
    spec = read_json(ROOT/'outputs/models/model_spec.json')
    if spec['chosen'] != 'S1' or spec['features'] != FEATURES or spec['signature'] != sig:
        raise ValueError('Locked baseline signature/features differ.')
    out = ROOT/'outputs/experiments/s2_topography'
    record_path = out/f'validation_{year}.json'
    record = read_json(record_path)
    if record['s1_signature'] != sig or record['script_sha256'] != digest(Path(exp.__file__)):
        raise ValueError('Experiment inputs or script changed. Stop.')
    task_path = out/f'task_s2_pilot_{year}.json'
    if task_path.exists():
        raise FileExistsError(f'{task_path} exists. Inspect existing export before retrying.')
    check(('train','val'), [year])
    load_dotenv(ROOT/'.env')
    project = os.getenv('EE_PROJECT')
    if not project or project == 'your-google-cloud-project-id':
        raise ValueError('Set EE_PROJECT in .env')
    ee.Initialize(project=project)
    aoi = ee.FeatureCollection([ee.Feature(ee.Geometry(f['geometry']))
        for f in read_json(ROOT/cfg['aoi'])['features']]).geometry()
    proj = ee.Projection(cfg['crs'], cfg['transform'])
    stack, n = build(aoi, year, cfg)
    if n != record['raw_scenes']:
        raise ValueError('Scene count changed since validation.')
    dem = ee.Image(exp.DEM_ID).select('elevation')
    terrain = dem.rename(exp.EXTRA[0]).addBands(ee.Terrain.slope(dem).rename(exp.EXTRA[1])).toFloat().reproject(proj)
    base = stack.select(FEATURES)
    extended = base.addBands(terrain).select(exp.S2)
    paired = {}
    for split in ('train','val'):
        _, original_ids, original_hist, requested = exp.extract(base, split, year, cfg)
        table, ids, hist, requested2 = exp.extract(extended, split, year, cfg)
        expected = record['sample_support'][split]
        actual = dict(requested=requested, s1_valid=len(original_ids), paired_valid=len(ids),
                      terrain_missing=len(original_ids-ids), s1_class_counts=original_hist,
                      paired_class_counts=hist, missing_sample_ids=sorted(original_ids-ids))
        if requested != requested2 or not ids <= original_ids or actual != expected:
            raise ValueError(f'Sample support differs from validation: {split}')
        paired[split] = table.sort('sample_id')
        print(f'{year} {split}: paired={len(ids)} missing terrain={len(original_ids-ids)}', flush=True)
    models = {}
    metrics = {}
    for name, features in [('S1_matched', FEATURES), ('S2', exp.S2)]:
        model = train(paired['train'], features, cfg)
        result = score(paired['val'], model, record['sample_support']['val']['paired_valid'])
        if result['confusion_matrix'] != record[name]['confusion_matrix']:
            raise ValueError(f'Validation confusion matrix changed for {name}: {result}')
        models[name] = model
        metrics[name] = result
        print(f'{name}: reproduced validation {result["confusion_matrix"]}', flush=True)
    # Use exactly the same spatial support for both predictions and all bands.
    common = extended.mask().reduce(ee.Reducer.min())
    paired_stack = extended.updateMask(common)
    c1 = paired_stack.select(FEATURES).classify(models['S1_matched']).rename('class_s1_matched')
    c2 = paired_stack.select(exp.S2).classify(models['S2']).rename('class_s2')
    bands = ['class_s1_matched','class_s2','elevation_m','slope_deg','NDVI','EVI','valid_count']
    image = c1.addBands(c2).addBands(paired_stack.select(exp.EXTRA)).addBands(stack.select(['NDVI','EVI','valid_count']))
    image = image.select(bands).updateMask(common).clip(aoi).toFloat().unmask(-9999, False)
    if signature() != sig or digest(Path(exp.__file__)) != record['script_sha256']:
        raise ValueError('Inputs changed during export preparation.')
    prefix = f's2_pilot_{year}'
    folder = 'PJJ_Kel4_s2_topography'
    task = ee.batch.Export.image.toDrive(image=image, description=prefix,
        folder=folder, fileNamePrefix=prefix, region=aoi, crs=cfg['crs'],
        crsTransform=cfg['transform'], maxPixels=1e10, fileFormat='GeoTIFF',
        formatOptions={'noData':-9999})
    task.start()
    write_json(task_path, dict(task_id=task.id, year=year, run_id='gresik-v2-s2-pilot',
        drive_folder=folder, bands=bands, signature=sig, validation_sha256=digest(record_path),
        experiment_sha256=record['script_sha256'], export_script_sha256=digest(Path(__file__)),
        validation_reproduced=metrics, terrain=record['terrain'],
        status='submitted_not_verified'))
    print('Submitted:', task.id)
    print('Drive folder:', folder)
    print('Bands:', bands)
    print('Task record:', task_path)
    print('Pilot only. Do not replace S1 annual rasters. QA after download required.')

if __name__ == '__main__':
    main()

"""Exploratory paired S1/S2 validation; never reads test or overwrites S1.
Run: python -m src.experiment_topography --years 2019 2022 2025
"""
import argparse
import os
from pathlib import Path

from .common import ROOT, config, read_json, write_json
from .pipeline import signature, digest
from .preprocess import FEATURES, build
from .model import labels, train, score
from .check_samples import check

DEM_ID = 'USGS/SRTMGL1_003'
EXTRA = ['elevation_m', 'slope_deg']
S2 = FEATURES + EXTRA


def extract(stack, split, year, cfg):
    import ee
    pts = labels(split, year)
    table = stack.sampleRegions(
        collection=pts, properties=['class_id', 'sample_id'],
        projection=ee.Projection(cfg['crs'], cfg['transform']),
        tileScale=4, geometries=False)
    ids = table.aggregate_array('sample_id').getInfo()
    hist = table.aggregate_histogram('class_id').getInfo()
    requested = pts.size().getInfo()
    if len(ids) != len(set(ids)) or sum(hist.values()) != len(ids):
        raise ValueError(f'Duplicate or inconsistent samples: {year}/{split}')
    if not hist.get('0') or not hist.get('1'):
        raise ValueError(f'Empty class: {year}/{split}: {hist}')
    return table, set(ids), hist, requested


def main():
    import ee
    from dotenv import load_dotenv
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--years', nargs='+', type=int)
    args = parser.parse_args()
    cfg = config()
    years = args.years or cfg['pilot_years']
    if len(set(years)) != len(years) or not set(years) <= set(cfg['pilot_years']):
        parser.error('Use unique pilot years from config.')
    spec = read_json(ROOT/'outputs/models/model_spec.json')
    sig = signature()
    if spec['chosen'] != 'S1' or spec['features'] != FEATURES or spec['signature'] != sig:
        raise ValueError('Locked S1 signature or features differ. Stop; do not edit S1.')
    check(('train', 'val'), years)
    load_dotenv(ROOT/'.env')
    project = os.getenv('EE_PROJECT')
    if not project or project == 'your-google-cloud-project-id':
        raise ValueError('Set EE_PROJECT in .env')
    ee.Initialize(project=project)
    out = ROOT/'outputs/experiments/s2_topography'
    aoi = ee.FeatureCollection([
        ee.Feature(ee.Geometry(f['geometry']))
        for f in read_json(ROOT/cfg['aoi'])['features']]).geometry()
    proj = ee.Projection(cfg['crs'], cfg['transform'])
    # Compute slope on the native DEM, before clipping or reprojection.
    dem = ee.Image(DEM_ID).select('elevation')
    slope = ee.Terrain.slope(dem)
    # Nearest-neighbour (Earth Engine default), no filling of missing terrain.
    terrain = dem.rename(EXTRA[0]).addBands(slope.rename(EXTRA[1])).toFloat().reproject(proj)
    records = []
    for year in years:
        if signature() != sig:
            raise ValueError('S1 input changed during experiment.')
        stack, n = build(aoi, year, cfg)
        base = stack.select(FEATURES)
        extended = base.addBands(terrain).select(S2)
        pairs = {}
        sample_info = {}
        for split in ('train', 'val'):
            _, original_ids, original_hist, requested = extract(base, split, year, cfg)
            paired, ids, hist, requested2 = extract(extended, split, year, cfg)
            if requested != requested2 or not ids <= original_ids:
                raise ValueError(f'Sample support inconsistent: {year}/{split}')
            # Both models use exactly the same retained rows, in the same order.
            pairs[split] = paired.sort('sample_id')
            sample_info[split] = dict(requested=requested, s1_valid=len(original_ids),
                paired_valid=len(ids), terrain_missing=len(original_ids-ids),
                s1_class_counts=original_hist, paired_class_counts=hist,
                missing_sample_ids=sorted(original_ids-ids))
            print(f'{year} {split}: requested={requested} S1={len(original_ids)} '
                  f'paired={len(ids)} missing_terrain={len(original_ids-ids)} classes={hist}', flush=True)
        nval = sample_info['val']['paired_valid']
        result = dict(year=year, raw_scenes=n, sample_support=sample_info)
        for name, features in [('S1_matched', FEATURES), ('S2', S2)]:
            model = train(pairs['train'], features, cfg)
            result[name] = score(pairs['val'], model, nval)
            if result[name]['n_valid'] != nval:
                raise ValueError(f'Unexpected validation sample loss: {year}/{name}')
        baseline_path = ROOT/f'outputs/tables/experiments_{year}.json'
        if baseline_path.exists():
            previous = read_json(baseline_path)
            if previous.get('signature') != sig:
                raise ValueError('Original experiment signature differs.')
            result['S1_original_validation'] = previous['S1']
        result['delta_macro_f1'] = result['S2']['macro_f1'] - result['S1_matched']['macro_f1']
        result['s1_signature'] = sig
        result['terrain'] = dict(dataset=DEM_ID, slope='ee.Terrain.slope native DEM',
                                 resampling='nearest', missing='excluded from both paired models')
        result['script_sha256'] = digest(Path(__file__))
        write_json(out/f'validation_{year}.json', result)
        records.append(result)
        print(f"{year}: S1 matched F1={result['S1_matched']['macro_f1']:.6f} | "
              f"S2 F1={result['S2']['macro_f1']:.6f} | delta={result['delta_macro_f1']:+.6f}", flush=True)
        print('Confusion S1:', result['S1_matched']['confusion_matrix'],
              '| S2:', result['S2']['confusion_matrix'], flush=True)
    summary = dict(years=years, n_years=len(records),
        mean_s1_matched_macro_f1=sum(r['S1_matched']['macro_f1'] for r in records)/len(records),
        mean_s2_macro_f1=sum(r['S2']['macro_f1'] for r in records)/len(records),
        total_missing_train=sum(r['sample_support']['train']['terrain_missing'] for r in records),
        total_missing_val=sum(r['sample_support']['val']['terrain_missing'] for r in records),
        records=records, status='exploratory_validation_only_no_model_selection')
    summary['mean_delta_macro_f1'] = summary['mean_s2_macro_f1']-summary['mean_s1_matched_macro_f1']
    write_json(out/('summary_'+'_'.join(map(str, years))+'.json'), summary)
    print('Mean F1 S1 matched:', summary['mean_s1_matched_macro_f1'])
    print('Mean F1 S2:', summary['mean_s2_macro_f1'])
    print('Total missing terrain (train/val):', summary['total_missing_train'], summary['total_missing_val'])
    print('Saved:', out)
    print('Exploratory validation only. Check map terrain coverage and independent labels before model selection.')


if __name__ == '__main__':
    main()

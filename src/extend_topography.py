"""Extend fixed S2 method to non-pilot years, without touching S1 or pilot files.
Run: python -m src.extend_topography export --years 2020 2021 2023 2024
Then: python -m src.extend_topography review --years 2020 2021 2023 2024
No test labels are read. Validation is exploratory, not independent accuracy.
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

BANDS = ['class_s1_matched', 'class_s2', 'elevation_m', 'slope_deg', 'NDVI', 'EVI', 'valid_count']


def preflight(cfg, out):
    sig = signature()
    spec = read_json(ROOT/'outputs/models/model_spec.json')
    if spec['chosen'] != 'S1' or spec['features'] != FEATURES or spec['signature'] != sig:
        raise ValueError('Locked S1 inputs differ.')
    exp_hash = digest(Path(exp.__file__))
    for y in cfg['pilot_years']:
        record = out/f'validation_{y}.json'
        rec = read_json(record)
        task = read_json(out/f'task_s2_pilot_{y}.json')
        qa = read_json(out/f'pilot_review_{y}/qa.json')
        if rec['s1_signature'] != sig or rec['script_sha256'] != exp_hash or task['signature'] != sig or task['validation_sha256'] != digest(record):
            raise ValueError(f'Pilot inputs differ: {y}')
        if qa['status'] != 'PASS' or qa['original_valid_pixels'] != qa['paired_valid_pixels']:
            raise ValueError(f'Pilot QA or coverage failed: {y}')
        if digest(out/f'rasters/s2_pilot_{y}.tif') != qa['pilot_sha256']:
            raise ValueError(f'Pilot raster checksum differs: {y}')
        if digest(ROOT/f'outputs/rasters/annual_{y}.tif') != qa['annual_sha256']:
            raise ValueError(f'Baseline raster checksum differs: {y}')
    return sig, exp_hash


def export(years, cfg, out, sig, exp_hash):
    import ee
    from dotenv import load_dotenv
    check(('train','val'), years)
    load_dotenv(ROOT/'.env')
    project = os.getenv('EE_PROJECT')
    if not project or project == 'your-google-cloud-project-id':
        raise ValueError('Set EE_PROJECT in .env')
    ee.Initialize(project=project)
    aoi = ee.FeatureCollection([ee.Feature(ee.Geometry(f['geometry'])) for f in read_json(ROOT/cfg['aoi'])['features']]).geometry()
    proj = ee.Projection(cfg['crs'], cfg['transform'])
    dem = ee.Image(exp.DEM_ID).select('elevation')
    terrain = dem.rename(exp.EXTRA[0]).addBands(ee.Terrain.slope(dem).rename(exp.EXTRA[1])).toFloat().reproject(proj)
    script_hash = digest(Path(__file__))
    for year in years:
        record_path = out/f'validation_{year}.json'
        task_path = out/f'task_s2_pilot_{year}.json'
        raster_path = out/f'rasters/s2_pilot_{year}.tif'
        if any(p.exists() for p in (record_path,task_path,raster_path)):
            raise FileExistsError(f'Existing year {year} files; inspect before retrying.')
        if signature()!=sig or digest(Path(exp.__file__))!=exp_hash:
            raise ValueError('Inputs changed.')
        stack,n = build(aoi,year,cfg)
        base=stack.select(FEATURES)
        extended=base.addBands(terrain).select(exp.S2)
        pairs={}; support={}
        for split in ('train','val'):
            _,orig_ids,orig_hist,requested=exp.extract(base,split,year,cfg)
            table,ids,hist,requested2=exp.extract(extended,split,year,cfg)
            if requested!=requested2 or not ids<=orig_ids:
                raise ValueError(f'Sample support inconsistent: {year}/{split}')
            pairs[split]=table.sort('sample_id')
            support[split]=dict(requested=requested,s1_valid=len(orig_ids),paired_valid=len(ids),terrain_missing=len(orig_ids-ids),s1_class_counts=orig_hist,paired_class_counts=hist,missing_sample_ids=sorted(orig_ids-ids))
            print(f'{year} {split}: requested={requested} paired={len(ids)} terrain_missing={len(orig_ids-ids)}',flush=True)
        rec=dict(year=year,raw_scenes=n,sample_support=support,s1_signature=sig,
                 terrain=dict(dataset=exp.DEM_ID,slope='ee.Terrain.slope native DEM',resampling='nearest',missing='excluded from both paired models'),
                 script_sha256=script_hash,helper_experiment_sha256=exp_hash,
                 status='fixed_s2_extension_exploratory_validation')
        models={}
        for name,features in [('S1_matched',FEATURES),('S2',exp.S2)]:
            models[name]=train(pairs['train'],features,cfg)
            rec[name]=score(pairs['val'],models[name],support['val']['paired_valid'])
            if rec[name]['n_valid']!=support['val']['paired_valid']:
                raise ValueError('Unexpected validation sample loss.')
        rec['delta_macro_f1']=rec['S2']['macro_f1']-rec['S1_matched']['macro_f1']
        print(f"{year}: S1={rec['S1_matched']['macro_f1']:.6f} S2={rec['S2']['macro_f1']:.6f} delta={rec['delta_macro_f1']:+.6f}",flush=True)
        common=extended.mask().reduce(ee.Reducer.min())
        paired_stack=extended.updateMask(common)
        c1=paired_stack.select(FEATURES).classify(models['S1_matched']).rename(BANDS[0])
        c2=paired_stack.select(exp.S2).classify(models['S2']).rename(BANDS[1])
        image=c1.addBands(c2).addBands(paired_stack.select(exp.EXTRA)).addBands(stack.select(['NDVI','EVI','valid_count']))
        image=image.select(BANDS).updateMask(common).clip(aoi).toFloat().unmask(-9999,False)
        if signature()!=sig or digest(Path(exp.__file__))!=exp_hash or digest(Path(__file__))!=script_hash:
            raise ValueError('Inputs changed before export.')
        prefix=f's2_pilot_{year}'; folder='PJJ_Kel4_s2_topography'
        task=ee.batch.Export.image.toDrive(image=image,description=prefix,folder=folder,fileNamePrefix=prefix,region=aoi,crs=cfg['crs'],crsTransform=cfg['transform'],maxPixels=1e10,fileFormat='GeoTIFF',formatOptions={'noData':-9999})
        write_json(record_path,rec)
        task.start()
        write_json(task_path,dict(task_id=task.id,year=year,run_id='gresik-v2-s2-extension',drive_folder=folder,bands=BANDS,signature=sig,validation_sha256=digest(record_path),experiment_sha256=exp_hash,export_script_sha256=script_hash,terrain=rec['terrain'],status='submitted_not_verified'))
        print(f'{year}: Submitted {task.id}',flush=True)
    print('Exports submitted. Download GeoTIFF files before running review.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['export','review'])
    parser.add_argument('--years',nargs='+',type=int,default=[2020,2021,2023,2024])
    args=parser.parse_args();cfg=config();out=ROOT/'outputs/experiments/s2_topography'
    if len(set(args.years))!=len(args.years) or not set(args.years)<=set(cfg['years'])-set(cfg['pilot_years']):
        parser.error('Choose remaining non-pilot years only.')
    sig,exp_hash=preflight(cfg,out)
    if args.stage=='export':
        export(args.years,cfg,out,sig,exp_hash)
    else:
        from .analyze_topography_pilots import review
        for y in args.years:
            if (out/f'pilot_review_{y}').exists():
                raise FileExistsError(f'Existing review {y}; inspect before rerunning.')
            for p in (out/f'rasters/s2_pilot_{y}.tif',out/f'validation_{y}.json',out/f'task_s2_pilot_{y}.json'):
                if not p.is_file(): raise FileNotFoundError(p)
        for y in args.years:
            review(y)
            qa=read_json(out/f'pilot_review_{y}/qa.json')
            if qa['original_valid_pixels']!=qa['paired_valid_pixels']:
                print(f'WARNING {y}: terrain reduced valid coverage; investigate before final analysis.')
    print('S1 and existing pilot results preserved. No independent test evaluation performed.')

if __name__=='__main__':
    main()

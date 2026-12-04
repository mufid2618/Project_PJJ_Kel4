"""GEE entrypoint. Run from repo root: python -m src.pipeline --help."""
import argparse, hashlib
from .common import ROOT, config, read_json, write_json
from .preprocess import BANDS, FEATURES

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def signature():
    cfg=config()
    return {str(p.relative_to(ROOT)):digest(p) for p in [ROOT/'config/project.json', ROOT/cfg['aoi'], ROOT/'data/processed/samples/train.geojson', ROOT/'data/processed/samples/val.geojson',ROOT/'src/preprocess.py',ROOT/'src/model.py']}

def main():
    import os, ee
    from dotenv import load_dotenv
    from .preprocess import build
    from .model import samples,train,score
    from .check_samples import check
    cfg=config()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['check','preview','experiment','lock','evaluate','export'])
    parser.add_argument('--years',nargs='+',type=int)
    args=parser.parse_args(); years=args.years or cfg['years']
    if not set(years)<=set(cfg['years']): parser.error('Tahun di luar config')
    out=ROOT/'outputs'; specpath=out/'models/model_spec.json'
    if args.stage=='lock':
        if specpath.exists(): raise ValueError('Model sudah locked; arsipkan run jika eksperimen baru yang sah.')
        sig=signature(); records=[read_json(out/f'tables/experiments_{y}.json') for y in cfg['pilot_years']]
        if any(x['signature']!=sig for x in records): raise ValueError('Input berubah; ulang experiment sebelum lock.')
        means={k:sum(r[k]['macro_f1'] for r in records)/len(records) for k in ('S0','S1')}
        chosen=max(('S0','S1'),key=lambda k:means[k]); write_json(specpath,dict(chosen=chosen,features=BANDS if chosen=='S0' else FEATURES,means=means,signature=sig)); print(means,chosen); return
    load_dotenv(ROOT/'.env'); project=os.getenv('EE_PROJECT')
    if not project or project=='your-google-cloud-project-id': raise ValueError('Isi EE_PROJECT dalam .env')
    ee.Initialize(project=project)
    aoidata=read_json(ROOT/cfg['aoi']); aoi=ee.FeatureCollection([ee.Feature(ee.Geometry(f['geometry'])) for f in aoidata['features']]).geometry()
    if args.stage=='experiment':
        if specpath.exists(): raise ValueError('Model sudah locked')
        check(('train','val'),years)
    if args.stage in ('evaluate','export'):
        spec=read_json(specpath)
        if spec['signature']!=signature(): raise ValueError('Input/config berubah setelah model lock')
        check(('train','val','test') if args.stage=='evaluate' else ('train','val'),years)
    for year in years:
        stack, n=build(aoi,year,cfg); print(f'{year}: {n} raw scenes')
        if args.stage=='check':
            valid=stack.select('NDVI').mask().unmask(0,False).clip(aoi).reduceRegion(reducer=ee.Reducer.mean(),geometry=aoi,crs=cfg['crs'],crsTransform=cfg['transform'],maxPixels=1e9,tileScale=4).getInfo()
            print('Valid fraction approx:',valid); continue
        if args.stage=='preview':
            image=stack.select(['B4','B3','B2','B8','NDVI','EVI','valid_count']); prefix=f'preview_{year}'
        else:
            tr,_=samples(stack,'train',year,cfg)
            if args.stage=='experiment':
                va,requested=samples(stack,'val',year,cfg)
                record={k:score(va,train(tr,features,cfg),requested) for k,features in [('S0',BANDS),('S1',FEATURES)]}
                record['signature']=signature();write_json(out/f'tables/experiments_{year}.json',record); print(year,record['S0']['macro_f1'],record['S1']['macro_f1']);continue
            model=train(tr,spec['features'],cfg)
            if args.stage=='evaluate':
                te,requested=samples(stack,'test',year,cfg); result=score(te,model,requested);result['year']=year
                write_json(out/f'tables/metrics_{year}.json',result);print(result);continue
            image=stack.select(spec['features']).classify(model).rename('class').addBands(stack.select(['NDVI','EVI','valid_count']));prefix=f'annual_{year}'
        task=ee.batch.Export.image.toDrive(image=image.toFloat().unmask(-9999,False),description=prefix,folder=cfg['drive_folder'],fileNamePrefix=prefix,region=aoi,crs=cfg['crs'],crsTransform=cfg['transform'],maxPixels=1e10,fileFormat='GeoTIFF',formatOptions={'noData':-9999})
        task.start(); print('Submitted:',task.id); write_json(out/f'tables/task_{prefix}.json',dict(task_id=task.id,year=year,run_id=cfg['run_id']))

if __name__=='__main__': main()

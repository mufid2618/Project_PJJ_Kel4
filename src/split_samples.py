"""Assign stable 1-km blocks and deterministic splits to labeled points before model lock."""
import argparse, hashlib
from .common import ROOT, config, read_json, write_json
from .check_samples import spatial_key, check

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input',help='GeoJSON points with sample_id,year,class_id,source,confidence')
    ap.add_argument('--years',nargs='+',type=int)
    args=ap.parse_args();cfg=config();splits={s:[] for s in ('train','val','test')}
    if (ROOT/'outputs/models/model_spec.json').exists(): raise ValueError('Model locked; do not re-split')
    for f in read_json(args.input)['features']:
        if f['geometry']['type']!='Point': raise ValueError('Point required')
        block,_=spatial_key(*f['geometry']['coordinates'][:2])
        u=int(hashlib.sha256(f"{cfg['seed']}:{block}".encode()).hexdigest()[:8],16)/2**32
        split='train' if u<.6 else 'val' if u<.8 else 'test'
        f['properties'].update(block_id=block,split=split)
        splits[split].append(f)
    for split,features in splits.items(): write_json(ROOT/f'data/processed/samples/{split}.geojson',{'type':'FeatureCollection','features':features})
    for k,v in sorted(check(years=args.years).items()): print(k,v)
    print('Review sample balance, block map and independence before lock. If needed, revise sampling, not the test after model selection.')

if __name__=='__main__': main()

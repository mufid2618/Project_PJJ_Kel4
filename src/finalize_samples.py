"""Freeze QA-filtered reference labels for gresik-v2. No model fitting or test scoring.
Run: python -m src.finalize_samples --confirm-v2
"""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from pyproj import Transformer
from .qa_label_candidates import classify, boolean, read

ROOT = Path(__file__).resolve().parents[1]
YEARS = list(range(2019, 2026))
TRANSFORM = Transformer.from_crs('EPSG:4326', 'EPSG:32749', always_xy=True)
SPLITS = ('train', 'val', 'test')
TARGET = {'train': 150, 'val': 50, 'test': 50}

def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(root):
    cfg_path = root/'config/project.json'
    cfg = load(cfg_path)
    if (cfg['run_id'] != 'gresik-v2' or cfg['years'] != YEARS or cfg['crs'] != 'EPSG:32749'
            or cfg['transform'] != [20,0,0,0,-20,10000000] or cfg['cloud_threshold'] != .6
            or cfg['min_observations'] != 3 or cfg['evi_min_abs_denominator'] != .2
            or cfg['month_start'] != 5 or cfg['month_end_exclusive'] != 11):
        raise ValueError('Expected verified gresik-v2 configuration')
    base = root/'data/processed/samples'
    draft = base/'draft'
    candpath = draft/'candidates_all.geojson'
    qapath = draft/'qa_review/train_val_qa_all.csv'
    manifest = root/'outputs/tables/sample_finalization.json'
    summary = root/'outputs/tables/final_sample_counts.csv'
    paths = {s:base/f'{s}.geojson' for s in SPLITS}
    if (root/'outputs/models/model_spec.json').exists():
        raise ValueError('Model already locked. Do not change the samples.')
    for path in [*paths.values(), manifest, summary]:
        if path.exists():
            raise FileExistsError(f'{path} already exists. Preserve existing outputs; no overwrite.')
    fs = load(candpath)['features']
    if len(fs) != 3500:
        raise ValueError('Expected 3500 original candidate points')
    records = read(qapath)
    if len(records) != 2800:
        raise ValueError('Expected 2800 train/val QA rows')
    inputs = [cfg_path,candpath,qapath]
    reviews, current_qa, test_qa = {}, {}, {}
    for y in YEARS:
        for name, store in [(f'review_{y}_train_val.csv',reviews),
                            (f'imagery_review/qa_{y}_train_val.csv',current_qa),
                            (f'imagery_review/qa_{y}_test.csv',test_qa)]:
            path=draft/name
            rows=read(path)
            if len(rows) != (100 if store is test_qa else 400) or set(rows)&set(store):
                raise ValueError(f'Unexpected QA/review IDs: {path}')
            if any(r['year'] != str(y) for r in rows.values()):
                raise ValueError(f'Year mismatch: {path}')
            store.update(rows);inputs.append(path)
    if records.keys()!=reviews.keys() or records.keys()!=current_qa.keys():
        raise ValueError('Train/val QA and latest reviews differ; rerun qa_label_candidates')
    ids, blocks, pixels, initial = set(), {}, {}, Counter()
    output = {s:[] for s in SPLITS}
    counts, provenance, excluded = Counter(), Counter(), Counter()
    expected_tv, expected_test = set(), set()
    for f in fs:
        p=f['properties']; g=f['geometry']; sid=p['sample_id']; y=p['year']; s=p['split']; c=p['class_id']
        if sid in ids or type(y) is not int or y not in YEARS or s not in SPLITS or type(c) is not int or c not in (0,1):
            raise ValueError(f'Invalid/duplicate candidate: {sid}')
        ids.add(sid);initial[y,s,c]+=1
        if g['type']!='Point': raise ValueError(f'Point required: {sid}')
        lon,lat=g['coordinates'][:2]
        if not (-180<=lon<=180 and -90<=lat<=90): raise ValueError(f'Invalid coordinates: {sid}')
        x,yy=TRANSFORM.transform(lon,lat)
        block=f'{math.floor(x/1000)}:{math.floor(yy/1000)}'; pixel=(math.floor(x/20),math.floor(yy/20))
        if block != p['block_id'] or blocks.setdefault(block,s)!=s:
            raise ValueError(f'Invalid/cross-split block: {sid}')
        u=int(hashlib.sha256(f"{cfg['seed']}:{block}".encode()).hexdigest()[:8],16)/2**32
        if s != ('train' if u<.6 else 'val' if u<.8 else 'test'):
            raise ValueError(f'Split hash mismatch: {sid}')
        old, py=pixels.setdefault(pixel,(s,set()))
        if old!=s or y in py: raise ValueError(f'Pixel duplication/leakage: {sid}')
        py.add(y)
        if s=='test':
            expected_test.add(sid); q=test_qa[sid]
            if not boolean(q['valid']):
                reason='raster_invalid'; prov='excluded'
            else:
                reason='eligible'; prov='gmw_derived_test'
            review=None
        else:
            expected_tv.add(sid); r=records[sid]; review=reviews[sid];q=current_qa[sid]
            # Reconcile every review field with the latest review; no silent reuse of stale QA.
            if any(r.get(k)!=v for k,v in review.items()):
                raise ValueError(f'Stale review: {sid}; rerun qa_label_candidates')
            prov,reason=classify(review,q)
            if (r['label_provenance'],r['qa_reason'],boolean(r['eligible_for_reference_model']),boolean(r['pixel_valid'])) != (prov,reason,reason=='eligible',boolean(q['valid'])):
                raise ValueError(f'Stale QA: {sid}; rerun qa_label_candidates')
            if abs(float(r['lon'])-lon)>1e-8 or abs(float(r['lat'])-lat)>1e-8 or r['block_id']!=block:
                raise ValueError(f'Coordinate/block mismatch: {sid}')
            if any(r[k]!=str(v) for k,v in [('year',y),('split',s),('class_id',c),('stratum',p['stratum'])]):
                raise ValueError(f'Review metadata mismatch: {sid}')
        if any(q[k]!=str(v) for k,v in [('year',y),('split',s),('class_id',c),('stratum',p['stratum'])]):
            raise ValueError(f'QA metadata mismatch: {sid}')
        if reason!='eligible':
            excluded[s,reason]+=1;continue
        new=dict(p, label_provenance=prov, qa_run_id=cfg['run_id'], pixel_valid=True,
                 confidence='visual_review_reference' if prov=='visual_review_accept' else 'reference_derived',
                 review_status='accept' if prov=='visual_review_accept' else 'pending')
        if review is not None and prov=='visual_review_accept':
            for k in ('reference_source','reference_date','notes'):new[k]=review[k]
        output[s].append(dict(type='Feature',geometry=g,properties=new))
        counts[y,s,c]+=1;provenance[s,prov]+=1
    if expected_tv!=records.keys() or expected_test!=test_qa.keys():
        raise ValueError('QA includes unexpected candidate IDs')
    for y in YEARS:
        for s in SPLITS:
            for c in (0,1):
                if initial[y,s,c]!=TARGET[s] or not counts[y,s,c]:
                    raise ValueError(f'Unexpected initial count or empty final class {y}/{s}/{c}')
    # All checks complete before writing; preserve draft labels and existing model locks.
    for s,path in paths.items():
        with path.open('x',encoding='utf-8') as fh:
            json.dump({'type':'FeatureCollection','features':output[s]},fh,ensure_ascii=False,indent=2,allow_nan=False)
    summary.parent.mkdir(parents=True,exist_ok=True)
    with summary.open('x',encoding='utf-8',newline='') as fh:
        w=csv.writer(fh);w.writerow(['year','split','class_id','candidates','eligible','excluded'])
        for y in YEARS:
            for s in SPLITS:
                for c in (0,1):w.writerow([y,s,c,initial[y,s,c],counts[y,s,c],initial[y,s,c]-counts[y,s,c]])
    info={'run_id':cfg['run_id'],'test_protocol':'GMW-derived held-out spatial blocks; raster-valid only; no independent field truth; no test-driven tuning',
          'raster_version_confirmed_by_operator':True,'inputs_sha256':{str(p.relative_to(root)):digest(p) for p in inputs},
          'outputs_sha256':{str(p.relative_to(root)):digest(p) for p in [*paths.values(),summary]},
          'counts':{s:len(output[s]) for s in SPLITS},
          'provenance':[dict(split=s,label_provenance=p,count=n) for (s,p),n in sorted(provenance.items())],
          'exclusions':[dict(split=s,reason=r,count=n) for (s,r),n in sorted(excluded.items())]}
    with manifest.open('x',encoding='utf-8') as fh:json.dump(info,fh,indent=2)
    for s in SPLITS:print(f'{s}: {len(output[s])} eligible; saved {paths[s].relative_to(root)}')
    print('Total eligible:',sum(map(len,output.values())))
    print('Summary:',summary.relative_to(root));print('Frozen manifest:',manifest.relative_to(root))
    print('No model trained. Test is GMW reference agreement only. Original review files unchanged.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--confirm-v2',action='store_true',help='Confirm all QA tables came from verified V2 raster files')
    args=ap.parse_args()
    if not args.confirm_v2:ap.error('Confirm QA raster provenance with --confirm-v2')
    run(ROOT)

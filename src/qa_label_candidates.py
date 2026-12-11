"""Join existing V2 imagery QA with reviewed train/validation CSVs.
Run at repo root: python -m src.qa_label_candidates
No test access, no overwriting reviews, no fabricated manual acceptance.
"""
import csv
from collections import Counter
from pathlib import Path

YEARS = range(2019, 2026)
ROOT = Path(__file__).resolve().parents[1]
KEYS = ('year', 'split', 'class_id', 'stratum')


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    ids = [r['sample_id'] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError(f'Duplicate sample_id: {path}')
    return {r['sample_id']: r for r in rows}


def boolean(value):
    if value.strip().lower() not in ('true', 'false'):
        raise ValueError(f'Invalid QA boolean: {value!r}')
    return value.strip().lower() == 'true'


def classify(r, q):
    d = r['decision']
    if d not in ('accept', 'reject', 'uncertain', 'pending'):
        raise ValueError(f'Unknown decision: {d}')
    if not boolean(q['valid']):
        return 'excluded', 'raster_invalid'
    if d == 'reject':
        return 'excluded', 'review_reject'
    if d == 'uncertain':
        return 'excluded', 'review_uncertain'
    if d == 'accept':
        if all(r[k].strip() for k in ('reference_source', 'reference_date', 'notes')):
            return 'visual_review_accept', 'eligible'
        return 'excluded', 'incomplete_review_evidence'
    if any(r[k].strip() for k in ('reference_source', 'reference_date', 'notes')):
        return 'excluded', 'pending_with_review_evidence'
    # Reference label is provisional; outside GMW does not prove absence of mangrove.
    return 'gmw_derived_unreviewed', 'eligible'


def run(root):
    draft = root / 'data/processed/samples/draft'
    all_rows = []
    summary = Counter()
    audit = Counter()
    blocks = {}
    for year in YEARS:
        review = read(draft / f'review_{year}_train_val.csv')
        qa = read(draft / 'imagery_review' / f'qa_{year}_train_val.csv')
        if len(review) != 400 or review.keys() != qa.keys():
            raise ValueError(f'{year}: expected 400 matching review and QA IDs')
        for sid, r in review.items():
            q = qa[sid]
            if any(r[k] != q[k] for k in KEYS) or r['year'] != str(year):
                raise ValueError(f'{sid}: review/QA metadata mismatch')
            if r['split'] not in ('train', 'val') or r['class_id'] not in ('0', '1'):
                raise ValueError(f'{sid}: unexpected split/class')
            block = r['block_id']
            if blocks.setdefault(block, r['split']) != r['split']:
                raise ValueError(f'Cross-split block: {block}')
            provenance, reason = classify(r, q)
            valid = boolean(q['valid']); drawn = boolean(q['audit'])
            eligible = reason == 'eligible'
            all_rows.append(dict(r, pixel_valid=valid, audit_draw=drawn,
                qa_flags=q.get('flags',''), label_provenance=provenance,
                eligible_for_reference_model=eligible, qa_reason=reason))
            key = (year, r['split'], r['class_id'])
            summary[(*key, provenance, reason)] += 1
            audit[(*key, 'candidates')] += 1
            audit[(*key, 'valid')] += valid
            audit[(*key, 'valid_review_decisions')] += valid and r['decision'] != 'pending'
            audit[(*key, 'audit_draw')] += drawn
            audit[(*key, 'audit_draw_decided_valid')] += drawn and valid and r['decision'] != 'pending'
            audit[(*key, 'eligible')] += eligible
    for y in YEARS:
        for split, target in [('train',150),('val',50)]:
            for cls in ('0','1'):
                if audit[(y,split,cls,'candidates')] != target:
                    raise ValueError(f'{y}/{split}/{cls}: unexpected candidate count')
    out = draft / 'qa_review'; out.mkdir(exist_ok=True)
    def write(name, rows):
        rows = list(rows)
        with (out/name).open('w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    write('train_val_qa_all.csv', all_rows)
    write('label_provenance_summary.csv', (dict(year=y,split=s,class_id=c,label_provenance=p,qa_reason=r,count=n)
        for (y,s,c,p,r),n in sorted(summary.items())))
    cols = ('candidates','valid','valid_review_decisions','audit_draw','audit_draw_decided_valid','eligible')
    write('audit_coverage.csv', (dict(year=y,split=s,class_id=c,**{k:audit[(y,s,c,k)] for k in cols},
        remaining_review_target=max(0,(15 if s=='train' else 5)-audit[(y,s,c,'valid_review_decisions')]))
        for y in YEARS for s in ('train','val') for c in ('0','1')))
    print('QA result:', len(all_rows), 'candidates')
    for (p,r),n in sorted(Counter((x['label_provenance'],x['qa_reason']) for x in all_rows).items()):
        print(f'  {p} / {r}: {n}')
    print('Saved:', out)
    print('Original reviews unchanged. Test not accessed. No final GeoJSON written.')
    print('QA tables must originate from verified gresik-v2 rasters; version not inferred from CSV.')


if __name__ == '__main__':
    run(ROOT)

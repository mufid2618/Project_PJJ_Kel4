from .common import ROOT, config, read_json
from pyproj import Transformer
from math import floor

TRANSFORMER = Transformer.from_crs('EPSG:4326','EPSG:32749',always_xy=True)

def spatial_key(lon,lat):
    x,y=TRANSFORMER.transform(lon,lat)
    return f'{floor(x/1000)}:{floor(y/1000)}', (floor(x/20),floor(y/20))

def check(split_names=('train','val','test'), years=None):
    years = set(years or config()['years'])
    blocks, ids, points, counts = {}, set(), {}, {}
    for split in split_names:
        f = read_json(ROOT/f'data/processed/samples/{split}.geojson')
        for item in f['features']:
            p, g = item['properties'], item['geometry']
            if g['type'] != 'Point' or p['class_id'] not in (0,1) or type(p['year']) is not int or p['split'] != split:
                raise ValueError(f'Label/geometry/split invalid: {p}')
            if not all(p.get(k) for k in ('sample_id','block_id','source','confidence')):
                raise ValueError('Metadata label kosong')
            if p['sample_id'] in ids: raise ValueError('sample_id duplikat')
            ids.add(p['sample_id'])
            block = p['block_id']
            if blocks.setdefault(block,split) != split: raise ValueError(f'Leakage blok {block}')
            lon, lat = g['coordinates'][:2]
            if not (-180 <= lon <= 180 and -90 <= lat <= 90): raise ValueError('Koordinat invalid')
            expected_block, point=spatial_key(lon,lat)
            if block != expected_block: raise ValueError(f'block_id harus {expected_block}, bukan {block}')
            old_split, old_years = points.setdefault(point,(split,set()))
            if old_split != split or p['year'] in old_years: raise ValueError('Titik bocor/duplikat')
            old_years.add(p['year'])
            k=(split,p['year'],p['class_id']); counts[k]=counts.get(k,0)+1
        for year in years:
            for c in (0,1):
                if not counts.get((split,year,c)): raise ValueError(f'Kelas kosong: {split}/{year}/{c}')
    return counts

if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--years',nargs='+',type=int)
    args=parser.parse_args()
    for k,v in sorted(check(years=args.years).items()): print(k,v)

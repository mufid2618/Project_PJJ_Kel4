"""QA and interactive maps for provisional GMW candidates. No final labels written."""
import argparse
import csv
import hashlib
import html
from collections import Counter
from pathlib import Path

import folium
import geopandas as gpd
from shapely.geometry import Point, box
from pyproj import Transformer
from .common import ROOT, config, read_json
from .check_samples import spatial_key

CRS = 'EPSG:32749'
SPLITS = ('train', 'val', 'test')
COLORS = {0: '#e44d42', 1: '#1fb75a'}
BLOCK_COLORS = {'train':'#367bdb', 'val':'#e5a235', 'test':'#985ac7'}
TO_UTM = Transformer.from_crs('EPSG:4326', CRS, always_xy=True)

def assigned_split(block, seed):
    u = int(hashlib.sha256(f'{seed}:{block}'.encode()).hexdigest()[:8], 16) / 2**32
    return 'train' if u < .6 else 'val' if u < .8 else 'test'

def read_frame(path):
    g = gpd.read_file(path)
    if g.empty or g.crs is None:
        raise ValueError(f'Empty file or missing CRS: {path}')
    return g.to_crs(CRS)

def validate(features, aoi, refs, cfg, years):
    ids, pixels, blocks = set(), {}, {}
    count = Counter()
    strata = {}
    for y, geom in refs.items():
        strata[y] = {'gmw_interior_20m':(1, geom.buffer(-20)),
                     'outside_gmw_60_500m':(0, geom.buffer(500).difference(geom.buffer(60))),
                     'outside_gmw_gt500m':(0, aoi.difference(geom.buffer(500)))}
    for f in features:
        p, g = f['properties'], f['geometry']
        sid, y, c, s = p['sample_id'], p['year'], p['class_id'], p['split']
        if g['type'] != 'Point' or y not in years or c not in (0,1) or s not in SPLITS or sid in ids:
            raise ValueError(f'Invalid/duplicate sample: {sid}')
        if p['review_status'] != 'pending':
            raise ValueError(f'Expected original pending candidates: {sid}')
        ids.add(sid)
        lon, lat = g['coordinates'][:2]
        b, px = spatial_key(lon,lat)
        if p['block_id'] != b or assigned_split(b,cfg['seed']) != s or blocks.setdefault(b,s) != s:
            raise ValueError(f'Block/split inconsistency: {sid}')
        prev_split, prev_years = pixels.setdefault(px,(s,set()))
        if prev_split != s or y in prev_years:
            raise ValueError(f'Pixel leakage/duplicate: {sid}')
        prev_years.add(y)
        x,y_utm = TO_UTM.transform(lon,lat)
        if abs(x-(px[0]*20+10)) > .01 or abs(y_utm-(px[1]*20+10)) > .01:
            raise ValueError(f'Point not on pixel centre: {sid}')
        pt = Point(x,y_utm)
        expected_class, zone = strata[y][p['stratum']]
        if expected_class != c or not aoi.covers(pt) or not zone.covers(pt):
            raise ValueError(f'Outside AOI or expected reference stratum: {sid}')
        count[y,s,c,b] += 1
        if count[y,s,c,b] > 5:
            raise ValueError(f'More than 5 points per class/block/year: {sid}')
    for y in years:
        for s in SPLITS:
            for c in (0,1):
                n = sum(v for (yy,ss,cc,b),v in count.items() if (yy,ss,cc)==(y,s,c))
                if n == 0: raise ValueError(f'Missing class: {y}/{s}/{c}')
    return len(blocks)

def make_map(year, selected, aoi_frame, ref_frame, admin_frame, path, title):
    m = folium.Map(tiles=None, control_scale=True, prefer_canvas=True)
    folium.TileLayer('OpenStreetMap', name='OpenStreetMap (context)').add_to(m)
    folium.TileLayer(tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', attr='Esri World Imagery',name='Esri imagery (date not verified)',show=False).add_to(m)
    for frame,name,color,fill in [(aoi_frame,'AOI','#28c7ff',0),(admin_frame,'Administrative boundary','#ffe45c',0),(ref_frame,f'GMW reference {year}','#299b58',.18)]:
        g = frame[['geometry']].to_crs(4326)
        folium.GeoJson(g.to_json(),name=name,style_function=lambda _, c=color, f=fill: {'color':c,'weight':1.2,'fillOpacity':f},show=name!='Administrative boundary').add_to(m)
    for s in SPLITS:
        fs = [f for f in selected if f['properties']['split']==s]
        if not fs: continue
        block_ids = sorted({f['properties']['block_id'] for f in fs})
        geoms = []
        for b in block_ids:
            i,j = map(int,b.split(':')); geoms.append(box(i*1000,j*1000,(i+1)*1000,(j+1)*1000))
        grid = gpd.GeoDataFrame({'block_id':block_ids},geometry=geoms,crs=CRS).to_crs(4326)
        folium.GeoJson(grid.to_json(),name=f'{s} blocks (1 km)',show=False,style_function=lambda _, c=BLOCK_COLORS[s]:{'color':c,'weight':1.1,'fillOpacity':.08},tooltip=folium.GeoJsonTooltip(fields=['block_id'])).add_to(m)
        for c in (0,1):
            label = 'mangrove' if c==1 else 'non-mangrove'
            group = folium.FeatureGroup(name=f'{s}: {label} candidates',show=True)
            for f in fs:
                p = f['properties']
                if p['class_id'] != c: continue
                lon,lat = f['geometry']['coordinates'][:2]
                detail = '<br>'.join(f'{k}: {html.escape(str(p[k]))}' for k in ('sample_id','year','split','class_id','stratum','block_id','review_status'))
                folium.CircleMarker([lat,lon],radius=4,color=COLORS[c],fill=True,fill_color=COLORS[c],fill_opacity=.85,weight=1,popup=folium.Popup(detail,max_width=300),tooltip=p['sample_id']).add_to(group)
            group.add_to(m)
    b = aoi_frame.to_crs(4326).total_bounds
    m.fit_bounds([[b[1],b[0]],[b[3],b[2]]])
    folium.LayerControl(collapsed=False).add_to(m)
    note = f'<div style="position:fixed;bottom:25px;left:20px;z-index:9999;background:white;padding:10px;border:1px solid #999;max-width:320px;font:13px Arial"><b>{html.escape(title)}</b><br>Green: candidate mangrove; red: candidate non-mangrove.<br>GMW-based provisional labels. Basemap date not verified; not historical validation.</div>'
    m.get_root().html.add_child(folium.Element(note))
    m.save(str(path))

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--years',nargs='+',type=int)
    args = ap.parse_args(); cfg=config(); years=sorted(set(args.years or cfg['years']))
    if not set(years)<=set(cfg['years']): ap.error('Year outside config')
    suffix = 'all' if years==sorted(cfg['years']) else '_'.join(map(str,years))
    draft = ROOT/'data/processed/samples/draft'
    path = draft/f'candidates_{suffix}.geojson'
    features = read_json(path)['features']
    aoi = read_frame(ROOT/cfg['aoi']); admin=read_frame(ROOT/'data/processed/aoi/admin_gresik.geojson')
    ref_frames = {y:read_frame(ROOT/f'data/processed/reference/mangrove_gresik_{y}.gpkg') for y in years}
    refs={y:g.geometry.make_valid().union_all() for y,g in ref_frames.items()}
    nblocks=validate(features,aoi.geometry.make_valid().union_all(),refs,cfg,years)
    print(f'PASS: {len(features)} candidates; {nblocks} unique spatial blocks; no duplicate pixels or cross-split blocks; AOI/stratum/grid checks passed.')
    out=draft/'maps'; out.mkdir(parents=True,exist_ok=True)
    for y in years:
        fs=[f for f in features if f['properties']['year']==y]
        for label, splits in [('train_val',('train','val')),('test',('test',))]:
            target=out/f'samples_{y}_{label}.html'
            make_map(y,[f for f in fs if f['properties']['split'] in splits],aoi,ref_frames[y],admin,target,f'{y} — {label} (provisional)')
            print('Map:',target.relative_to(ROOT))
        for label,splits in [('train_val',('train','val')),('test',('test',))]:
            target=draft/f'review_{y}_{label}.csv'
            if target.exists():
                print('Review CSV preserved:',target.relative_to(ROOT)); continue
            fields=['sample_id','year','split','class_id','block_id','stratum','lon','lat','decision','reference_source','reference_date','notes']
            with target.open('w',encoding='utf-8-sig',newline='') as file:
                w=csv.DictWriter(file,fieldnames=fields); w.writeheader()
                for f in fs:
                    p=f['properties']
                    if p['split'] not in splits: continue
                    lon,lat=f['geometry']['coordinates'][:2]
                    w.writerow({**{k:p[k] for k in fields[:6]},'lon':lon,'lat':lat,'decision':'pending'})
            print('Review template:',target.relative_to(ROOT))
    print('No final labels written. Review against year-matched imagery; GMW-only agreement is not independent accuracy.')

if __name__=='__main__': main()

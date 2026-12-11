"""Build local, year-matched sample review pages from V2 preview GeoTIFFs.
Run from repo root: python -m src.review_sample_imagery --years 2019 2022 2025
No labels are finalized. Browser decisions are exported to CSV manually.
"""
import argparse
import base64
import csv
import html
import io
import json
from collections import Counter
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window
from pyproj import Transformer
from PIL import Image, ImageDraw
from .common import ROOT, config, read_json

FIELDS = ['sample_id','year','split','class_id','block_id','stratum','lon','lat','decision','reference_source','reference_date','notes']
BANDS = ('B4','B3','B2','B8','NDVI','EVI','valid_count')


def verify(ds, cfg):
    if ds.count != 7 or ds.crs != rasterio.crs.CRS.from_string(cfg['crs']) or ds.nodata != -9999:
        raise ValueError(f'Unexpected band count/CRS/NoData: {ds.name}')
    a,b,c,d,e,f = cfg['transform']; t = ds.transform
    if not np.allclose([t.a,t.b,t.d,t.e],[a,b,d,e],rtol=0,atol=1e-8):
        raise ValueError(f'Unexpected raster grid: {ds.name}')
    offset = np.array([(t.c-c)/a,(t.f-f)/e])
    if not np.allclose(offset,np.round(offset),rtol=0,atol=1e-6):
        raise ValueError(f'Raster not aligned: {ds.name}')
    if any(x and x != y for x,y in zip(ds.descriptions,BANDS)):
        raise ValueError(f'Unexpected band order: {ds.descriptions}')


def make_chip(ds, x, y, min_obs, half=20):
    r,c = ds.index(x,y)
    if not (0 <= r < ds.height and 0 <= c < ds.width):
        raise ValueError(f'Candidate outside raster: {x}, {y}')
    n = 2*half+1
    z = ds.read(window=Window(c-half,r-half,n,n),boundless=True,masked=True,out_dtype='float32').filled(np.nan)
    valid = np.isfinite(z).all(axis=0) & (z != -9999).all(axis=0) & (z[6]>=min_obs)
    def panel(idx):
        q=np.moveaxis(np.clip(np.nan_to_num(z[list(idx)],nan=0.)/.30,0,1),0,-1)
        q=(q*255).astype('uint8'); q[~valid]=[85,85,85]
        im=Image.fromarray(q).resize((246,246),Image.Resampling.NEAREST)
        draw=ImageDraw.Draw(im); p=123
        draw.rectangle((p-5,p-5,p+5,p+5),outline='white',width=2)
        return im
    rgb=panel((0,1,2)); fc=panel((3,0,1))
    joined=Image.new('RGB',(492,246)); joined.paste(rgb,(0,0)); joined.paste(fc,(246,0))
    buf=io.BytesIO(); joined.save(buf,format='PNG')
    ok=bool(valid[half,half]); v=z[:,half,half]
    return dict(chip=base64.b64encode(buf.getvalue()).decode('ascii'),valid=ok,
                ndvi=round(float(v[4]),4) if ok else None,evi=round(float(v[5]),4) if ok else None,
                observations=int(round(float(v[6]))) if ok else None)


PAGE = r'''<!doctype html><html lang="id"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Review kandidat __TITLE__</title><style>
body{font:16px system-ui,sans-serif;color:#182523;background:#f2f5f4;margin:0}main{max-width:850px;margin:20px auto;padding:20px;background:white;border:1px solid #cbd5d1;border-radius:12px}h1{font-size:24px;margin:0 0 8px}p{line-height:1.45}button,input,textarea{font:inherit}button{padding:9px 14px;border:1px solid #82948c;border-radius:6px;background:white;cursor:pointer}button:disabled{opacity:.45;cursor:not-allowed}button.primary{background:#176244;color:white}#chip{width:100%;max-width:640px;image-rendering:pixelated;display:block;background:#555}.labels{display:flex;max-width:640px;justify-content:space-around;font-weight:bold} .controls{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}#meta,#status{white-space:pre-wrap;background:#f1f5f2;padding:10px;border-radius:6px}label{display:block;margin:8px 0}input,textarea{box-sizing:border-box;width:100%;padding:8px;border:1px solid #b2beb9;border-radius:4px}#jump{width:90px}.warning{color:#8b321b}small{color:#4b5b56}progress{width:100%}</style>
<main><h1>Review kandidat — __TITLE__</h1><p>Komposit Sentinel-2 pada tahun yang sama (Mei–Oktober). Kotak putih = piksel sampel 20 m. Abu-abu = NoData. Citra komposit bukan ground truth lapangan; GMW adalah sumber kandidat, bukan referensi independen.</p>
<p id="summary"></p><progress id="progress" max="1" value="0"></progress><div id="meta"></div><div class="labels"><span>RGB</span><span>False color (NIR–Red–Green)</span></div><img id="chip" alt="Citra sekitar kandidat">
<p id="status"></p><label>Sumber bukti (isi sesuai yang benar-benar diperiksa)<input id="source" placeholder="Contoh: Sentinel-2 SR median composite; interpretasi visual"></label><label>Periode / tanggal bukti<input id="date" placeholder="Contoh: 2022-05-01/2022-10-31 (komposit)"></label><button onclick="useComposite()">Gunakan komposit yang ditampilkan sebagai sumber</button><label>Catatan<textarea id="notes" rows="2" placeholder="Vegetasi pesisir, tambak, perairan, ambigu, dsb."></textarea></label>
<div class="controls"><button id="accept" class="primary" onclick="decide('accept')">A — Terima label</button><button onclick="decide('reject')">R — Tolak</button><button onclick="decide('uncertain')">U — Ragu</button><button onclick="decide('pending')">P — Pending</button></div>
<div class="controls"><button onclick="go(-1)">← Sebelumnya</button><button onclick="go(1)">Berikutnya →</button><input id="jump" type="number" min="1" aria-label="Nomor sampel"><button onclick="jumpTo()">Ke nomor</button><button onclick="nextPending()">Cari pending</button></div>
<div class="controls"><button class="primary" onclick="download()">Ekspor CSV keputusan</button></div><p><small>Ekspor CSV berkala. Halaman ini tidak menulis langsung ke repository dan keputusan yang belum diekspor hilang saat ditutup. Untuk melanjutkan sesi, simpan CSV hasil ekspor menggantikan template review tahun/split yang sama lalu buat ulang halaman. Jangan gunakan hasil test untuk tuning RF.</small></p></main>
<script id="payload" type="application/json">__DATA__</script><script>
const data=JSON.parse(document.getElementById('payload').textContent), rows=data.rows, fields=data.fields;let i=0;
const $=id=>document.getElementById(id);function stats(){let n=rows.filter(x=>x.decision!=='pending').length;let counts={accept:0,reject:0,uncertain:0,pending:0};rows.forEach(x=>counts[x.decision]=(counts[x.decision]||0)+1);$('summary').textContent=`${n}/${rows.length} diputuskan | diterima ${counts.accept} | ditolak ${counts.reject} | ragu ${counts.uncertain} | pending ${counts.pending}`;$('progress').max=rows.length;$('progress').value=n;}
function render(){let x=rows[i];$('meta').textContent=`${i+1}/${rows.length} | ${x.sample_id} | ${x.year} | ${x.split}\nKandidat: ${x.class_id==1?'Mangrove':'Non-mangrove'} | ${x.stratum}\nBlok: ${x.block_id} | Lon ${Number(x.lon).toFixed(6)}, Lat ${Number(x.lat).toFixed(6)}`;$('chip').src='data:image/png;base64,'+x.chip;$('status').textContent=`Piksel: ${x.valid?'VALID':'NODATA / tidak valid'} | NDVI ${x.ndvi??'—'} | EVI ${x.evi??'—'} | Observasi ${x.observations??'—'} | Keputusan: ${x.decision}`;$('status').className=x.valid?'':'warning';$('accept').disabled=!x.valid;$('source').value=x.reference_source||'';$('date').value=x.reference_date||'';$('notes').value=x.notes||'';$('jump').value=i+1;$('jump').max=rows.length;stats();}
function useComposite(){let y=rows[i].year;$('source').value='Sentinel-2 SR Harmonized, median composite gresik-v2; interpretasi visual';$('date').value=`${y}-05-01/${y}-10-31 (komposit)`;}
function saveText(){let x=rows[i];x.reference_source=$('source').value;x.reference_date=$('date').value;x.notes=$('notes').value;}
function go(d){saveText();i=Math.max(0,Math.min(rows.length-1,i+d));render();}function jumpTo(){let v=Number($('jump').value);if(Number.isInteger(v)&&v>=1&&v<=rows.length){saveText();i=v-1;render();}}
function nextPending(){saveText();let j=rows.findIndex((x,j)=>j>i&&x.decision==='pending');if(j<0)j=rows.findIndex(x=>x.decision==='pending');if(j>=0){i=j;render();}else alert('Tidak ada pending.');}
function decide(d){let x=rows[i];if(d==='accept'&&!x.valid)return;saveText();if(d==='accept'&&(!x.reference_source.trim()||!x.reference_date.trim())){alert('Isi sumber dan periode bukti yang benar-benar diperiksa dahulu.');return;}x.decision=d;if(i<rows.length-1)i++;render();}
function download(){saveText();const esc=s=>'"'+String(s??'').replaceAll('"','""')+'"';let csv='\ufeff'+fields.join(',')+'\r\n'+rows.map(x=>fields.map(k=>esc(x[k])).join(',')).join('\r\n')+'\r\n';let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));a.download=data.filename;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}
document.addEventListener('keydown',e=>{if(['INPUT','TEXTAREA','BUTTON'].includes(e.target.tagName))return;let k=e.key.toLowerCase();if(k==='arrowright'){e.preventDefault();go(1);}else if(k==='arrowleft'){e.preventDefault();go(-1);}else if(k==='a')decide('accept');else if(k==='r')decide('reject');else if(k==='u')decide('uncertain');else if(k==='p')decide('pending');});render();
</script></html>'''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--years',nargs='+',type=int,required=True)
    p.add_argument('--group',choices=['train_val','test'],default='train_val')
    p.add_argument('--preview-dir',default='outputs/preview')
    args=p.parse_args(); cfg=config(); years=sorted(set(args.years))
    if not set(years)<=set(cfg['years']): p.error('Year outside config')
    if cfg.get('run_id')!='gresik-v2' or cfg.get('evi_min_abs_denominator')!=.2:
        raise ValueError('Expected gresik-v2 config with EVI threshold 0.2')
    draft=ROOT/'data/processed/samples/draft'; out=draft/'imagery_review'; out.mkdir(exist_ok=True)
    fs=read_json(draft/'candidates_all.geojson')['features']; index={f['properties']['sample_id']:f for f in fs}
    if len(index)!=len(fs): raise ValueError('Duplicate candidate sample_id')
    groups=('train','val') if args.group=='train_val' else ('test',)
    to_utm=Transformer.from_crs('EPSG:4326',cfg['crs'],always_xy=True)
    for year in years:
        tif=ROOT/args.preview_dir/f'preview_{year}.tif'
        template=draft/f'review_{year}_{args.group}.csv'
        with template.open(encoding='utf-8-sig',newline='') as file: rows=list(csv.DictReader(file))
        expected={f['properties']['sample_id'] for f in fs if f['properties']['year']==year and f['properties']['split'] in groups}
        if len(rows)!=len(expected) or {r['sample_id'] for r in rows}!=expected:
            raise ValueError(f'{template.name}: IDs do not match full candidates')
        counts=Counter()
        with rasterio.open(tif) as ds:
            verify(ds,cfg)
            for row in rows:
                f=index[row['sample_id']]; props=f['properties']; lon,lat=f['geometry']['coordinates'][:2]
                if any(str(props[k])!=row[k] for k in FIELDS[:6]) or abs(float(row['lon'])-lon)>1e-8 or abs(float(row['lat'])-lat)>1e-8:
                    raise ValueError(f'Candidate metadata mismatch: {row["sample_id"]}')
                if row['decision'] not in ('pending','accept','reject','uncertain'): raise ValueError(f'Unknown decision: {row["decision"]}')
                row.update(make_chip(ds,*to_utm.transform(lon,lat),cfg['min_observations']))
                counts[(row['split'],row['class_id'],row['valid'])]+=1
                if row['decision']=='accept' and not row['valid']:
                    row['decision']='pending'; row['notes']=(row.get('notes','')+' | Recheck: current raster pixel invalid').strip(' |')
        payload=json.dumps(dict(rows=rows,fields=FIELDS,filename=template.name),ensure_ascii=False).replace('<','\\u003c')
        page=PAGE.replace('__TITLE__',html.escape(f'{year} / {args.group} / {cfg["run_id"]}')).replace('__DATA__',payload)
        target=out/f'review_{year}_{args.group}.html'; target.write_text(page,encoding='utf-8')
        print(f'{year}: {len(rows)} candidates | valid={sum(r["valid"] for r in rows)} | invalid={sum(not r["valid"] for r in rows)}')
        for k,n in sorted(counts.items()): print(' ',k,n)
        print('Page:',target.relative_to(ROOT))
    print('No final labels written. Use verified V2 raster files; run ID cannot be inferred from GeoTIFF metadata.')

if __name__=='__main__': main()

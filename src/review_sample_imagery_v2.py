"""Build local, year-matched sample review pages from V2 preview GeoTIFFs.
Run from repo root: python -m src.review_sample_imagery --years 2019 2022 2025
No labels are finalized. Browser decisions are exported to CSV manually.
V2: multiscale contrast stretch, deterministic audit, QA flags and review filters.
"""
import argparse
import base64
import csv
import html
import hashlib
import math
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


def make_chip(ds, x, y, min_obs, half=50):
    r,c = ds.index(x,y)
    if not (0 <= r < ds.height and 0 <= c < ds.width):
        raise ValueError(f'Candidate outside raster: {x}, {y}')
    n=2*half+1
    z=ds.read(window=Window(c-half,r-half,n,n),boundless=True,masked=True,out_dtype='float32').filled(np.nan)
    valid=np.isfinite(z).all(axis=0) & (z != -9999).all(axis=0) & (z[6]>=min_obs)
    def panel(indices, h):
        sl=slice(half-h,half+h+1)
        v=valid[sl,sl]; a=z[list(indices),sl,sl]
        # Common stretch across the three channels preserves their relative colors.
        values=a[:,v]
        lo,hi=np.percentile(values,[2,98]) if values.size else (0.,.3)
        hi=max(float(hi),float(lo)+.04)
        q=np.moveaxis(np.clip((np.nan_to_num(a,nan=lo)-lo)/(hi-lo),0,1)**.75,0,-1)
        q=(q*255).astype('uint8'); q[~v]=[85,85,85]
        im=Image.fromarray(q).resize((303,303),Image.Resampling.NEAREST)
        draw=ImageDraw.Draw(im); center=151.5; radius=303/(2*h+1)/2
        draw.rectangle((round(center-radius),round(center-radius),round(center+radius)-1,round(center+radius)-1),outline='white',width=1)
        return im
    chips={}
    for h,label in [(12,'500'),(25,'1000'),(50,'2000')]:
        joined=Image.new('RGB',(606,303)); joined.paste(panel((0,1,2),h),(0,0)); joined.paste(panel((3,0,1),h),(303,0))
        buf=io.BytesIO(); joined.save(buf,format='PNG',compress_level=3)
        chips[label]=base64.b64encode(buf.getvalue()).decode('ascii')
    ok=bool(valid[half,half]); v=z[:,half,half]
    near=valid[half-2:half+3,half-2:half+3]; flags=[]
    if not ok: flags.append('Piksel tidak valid')
    else:
        if v[6]<=min_obs+1: flags.append('Observasi mendekati minimum')
        if v[5]<-1 or v[5]>2: flags.append('EVI di luar rentang inspeksi')
        if near.mean()<.8: flags.append('Tetangga banyak NoData')
    return dict(chips=chips,valid=ok,flags=flags,ndvi=round(float(v[4]),4) if ok else None,
                evi=round(float(v[5]),4) if ok else None,observations=int(round(float(v[6]))) if ok else None)


def mark_audit(rows, seed, fraction):
    # Fixed, reproducible audit draw within year/split/class/stratum, independent of indices.
    groups={}
    for r in rows:
        r['audit']=False
        if r['valid']:
            groups.setdefault((r['year'],r['split'],r['class_id'],r['stratum']),[]).append(r)
    for group in groups.values():
        group.sort(key=lambda r:hashlib.sha256(f"{seed}:{r['sample_id']}".encode()).hexdigest())
        for r in group[:math.ceil(len(group)*fraction)]: r['audit']=True
    for r in rows:
        if r['class_id']=='0' and r['stratum']=='outside_gmw_60_500m': r['flags'].append('Non-mangrove dekat referensi GMW')


PAGE = r'''<!doctype html><html lang="id"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Review kandidat __TITLE__</title><style>
body{font:16px system-ui,sans-serif;color:#182523;background:#f2f5f4;margin:0}main{max-width:1150px;margin:20px auto;padding:20px;background:white;border:1px solid #cbd5d1;border-radius:12px}h1{font-size:24px;margin:0 0 8px}p{line-height:1.45}button,input,textarea,select{font:inherit}button{padding:9px 14px;border:1px solid #82948c;border-radius:6px;background:white;cursor:pointer}button:disabled{opacity:.45;cursor:not-allowed}button.primary{background:#176244;color:white}#chip{width:100%;max-width:960px;image-rendering:pixelated;display:block;background:#555}.labels{display:flex;max-width:960px;justify-content:space-around;font-weight:bold} .controls{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}#meta,#status{white-space:pre-wrap;background:#f1f5f2;padding:10px;border-radius:6px}label{display:block;margin:8px 0}input,textarea{box-sizing:border-box;width:100%;padding:8px;border:1px solid #b2beb9;border-radius:4px}#jump{width:90px}.warning{color:#8b321b}small{color:#4b5b56}progress{width:100%}</style>
<main><h1>Review kandidat — __TITLE__</h1><p>Komposit Sentinel-2 pada tahun yang sama (Mei–Oktober). Kotak putih = piksel sampel 20 m. Abu-abu = NoData. Citra komposit bukan ground truth lapangan; GMW adalah sumber kandidat, bukan referensi independen.</p>
<p>Kontras persentil 2–98 dan gamma hanya untuk tampilan, tidak mengubah reflektansi atau label. Cakupan lebih luas membantu interpretasi konteks, bukan meningkatkan resolusi asli. Prioritas adalah flag QA, bukan prediksi kelas. Audit dipilih secara deterministik per tahun/split/kelas/strata di antara piksel valid. Kandidat yang belum ditinjau tetap pending.</p>
<p id="summary"></p><div class="controls"><label>Filter <select id="filter" onchange="applyFilter()"><option value="all">Semua</option><option value="pending">Pending</option><option value="priority">Prioritas QA (valid, pending)</option><option value="audit">Audit acak (valid, pending)</option><option value="invalid">Tidak valid</option></select></label><label>Kelas <select id="classFilter" onchange="applyFilter()"><option value="all">Semua</option><option value="1">Mangrove</option><option value="0">Non-mangrove</option></select></label><label>Split <select id="splitFilter" onchange="applyFilter()"><option value="all">Semua</option><option value="train">Train</option><option value="val">Validation</option><option value="test">Test</option></select></label></div><progress id="progress" max="1" value="0"></progress><div id="meta"></div><div class="labels"><span>RGB</span><span>False color (NIR–Red–Green)</span></div><div class="controls"><label>Cakupan <select id="scale" onchange="showChip()"><option value="500">500 m</option><option value="1000" selected>1 km (1.020 m)</option><option value="2000">2 km (2.020 m)</option></select></label><a id="context" target="_blank" rel="noopener noreferrer">Peta satelit konteks (bukan bukti historis)</a></div><img id="chip" alt="Citra sekitar kandidat">
<p id="status"></p><p id="flags"></p><label>Sumber bukti (isi sesuai yang benar-benar diperiksa)<input id="source" placeholder="Contoh: Sentinel-2 SR median composite; interpretasi visual"></label><label>Periode / tanggal bukti<input id="date" placeholder="Contoh: 2022-05-01/2022-10-31 (komposit)"></label><button onclick="useComposite()">Gunakan komposit yang ditampilkan sebagai sumber</button><label>Catatan<textarea id="notes" rows="2" placeholder="Vegetasi pesisir, tambak, perairan, ambigu, dsb."></textarea></label>
<div class="controls"><label>Catatan cepat (pilih hanya jika sesuai pengamatan) <select id="quick" onchange="quickNote()"><option value="">Pilih catatan…</option><option>Vegetasi pesisir; konteks mendukung mangrove.</option><option>Vegetasi lebat, jenis vegetasi tidak dapat dipastikan.</option><option>Perairan terlihat jelas pada lokasi sampel.</option><option>Tambak atau lahan terbuka terlihat jelas pada lokasi sampel.</option><option>Vegetasi daratan; konteks tidak mendukung mangrove.</option><option>Resolusi citra tidak cukup untuk memastikan kelas.</option><option>Piksel campuran atau batas objek tidak jelas.</option><option>Piksel tidak valid berdasarkan QA raster.</option></select></label></div>
<div class="controls"><button onclick="rejectInvalid()">Tolak semua piksel tidak valid (QA saja)</button></div>
<div class="controls"><button id="accept" class="primary" onclick="decide('accept')">A — Terima label</button><button onclick="decide('reject')">R — Tolak</button><button onclick="decide('uncertain')">U — Ragu</button><button onclick="decide('pending')">P — Pending</button></div>
<div class="controls"><button onclick="go(-1)">← Sebelumnya</button><button onclick="go(1)">Berikutnya →</button><input id="jump" type="number" min="1" aria-label="Nomor sampel"><button onclick="jumpTo()">Ke nomor</button><button onclick="nextPending()">Cari pending</button></div>
<div class="controls"><button class="primary" onclick="download()">Ekspor CSV keputusan</button></div><p><small>Ekspor CSV berkala. Halaman ini tidak menulis langsung ke repository dan keputusan yang belum diekspor hilang saat ditutup. Untuk melanjutkan sesi, simpan CSV hasil ekspor menggantikan template review tahun/split yang sama lalu buat ulang halaman. Jangan gunakan hasil test untuk tuning RF.</small></p></main>
<script id="payload" type="application/json">__DATA__</script><script>
const data=JSON.parse(document.getElementById('payload').textContent), rows=data.rows, fields=data.fields;let i=0, visible=rows.map((_,j)=>j);
const $=id=>document.getElementById(id);function stats(){let n=rows.filter(x=>x.decision!=='pending').length;let counts={accept:0,reject:0,uncertain:0,pending:0};rows.forEach(x=>counts[x.decision]=(counts[x.decision]||0)+1);$('summary').textContent=`Filter: ${visible.length}/${rows.length} | ${n}/${rows.length} diputuskan | diterima ${counts.accept} | ditolak ${counts.reject} | ragu ${counts.uncertain} | pending ${counts.pending}`;$('progress').max=rows.length;$('progress').value=n;}
function render(){let x=rows[i];$('meta').textContent=`${i+1}/${rows.length} | ${x.sample_id} | ${x.year} | ${x.split}\nKandidat: ${x.class_id==1?'Mangrove':'Non-mangrove'} | ${x.stratum}\nBlok: ${x.block_id} | Lon ${Number(x.lon).toFixed(6)}, Lat ${Number(x.lat).toFixed(6)}`;showChip();$('flags').textContent='Flag QA: '+(x.flags.join('; ')||'tidak ada')+' | Audit: '+(x.audit?'ya':'tidak');$('context').href='https://www.google.com/maps/@'+Number(x.lat)+','+Number(x.lon)+',16z/data=!3m1!1e3';$('status').textContent=`Piksel: ${x.valid?'VALID':'NODATA / tidak valid'} | NDVI ${x.ndvi??'—'} | EVI ${x.evi??'—'} | Observasi ${x.observations??'—'} | Keputusan: ${x.decision}`;$('status').className=x.valid?'':'warning';$('accept').disabled=!x.valid;$('source').value=x.reference_source||'';$('date').value=x.reference_date||'';$('notes').value=x.notes||'';$('quick').value='';$('jump').value=i+1;$('jump').max=rows.length;stats();}
function showChip(){$('chip').src='data:image/png;base64,'+rows[i].chips[$('scale').value];}
function quickNote(){let q=$('quick').value;if(q)$('notes').value=[$('notes').value.trim(),q].filter(Boolean).join(' | ');$('quick').value='';}
function matching(x){let f=$('filter').value,c=$('classFilter').value,s=$('splitFilter').value;return (c==='all'||String(x.class_id)===c)&&(s==='all'||x.split===s)&&(f==='all'||f==='pending'&&x.decision==='pending'||f==='priority'&&x.valid&&x.flags.length&&x.decision==='pending'||f==='audit'&&x.audit&&x.decision==='pending'||f==='invalid'&&!x.valid);}
function applyFilter(){saveText();visible=rows.map((x,j)=>matching(x)?j:-1).filter(j=>j>=0);if(!visible.length){alert('Tidak ada kandidat yang cocok. Filter direset.');$('filter').value='all';$('classFilter').value='all';$('splitFilter').value='all';visible=rows.map((_,j)=>j);}if(!visible.includes(i))i=visible[0];render();}
function rejectInvalid(){saveText();let targets=rows.filter(x=>!x.valid&&x.decision==='pending');if(!targets.length){alert('Tidak ada piksel tidak valid yang pending.');return;}if(!confirm('Tolak '+targets.length+' piksel pending berdasarkan QA raster (bukan interpretasi visual)?'))return;targets.forEach(x=>{x.decision='reject';x.reference_source='QA otomatis raster Sentinel-2 gresik-v2';x.reference_date=`${x.year}-05-01/${x.year}-10-31 (komposit)`;x.notes=(x.notes?x.notes+' | ':'')+'Piksel tidak valid berdasarkan QA; bukan penilaian kelas visual.';});applyFilter();}
function useComposite(){let y=rows[i].year;$('source').value='Sentinel-2 SR Harmonized, median composite gresik-v2; interpretasi visual';$('date').value=`${y}-05-01/${y}-10-31 (komposit)`;}
function saveText(){let x=rows[i];x.reference_source=$('source').value;x.reference_date=$('date').value;x.notes=$('notes').value;}
function go(d){saveText();let j=visible.indexOf(i);i=visible[Math.max(0,Math.min(visible.length-1,j+d))];render();}function jumpTo(){let v=Number($('jump').value);if(Number.isInteger(v)&&v>=1&&v<=rows.length){saveText();if(!visible.includes(v-1)){alert('Nomor di luar filter.');return;}i=v-1;render();}}
function nextPending(){saveText();let j=visible.find(j=>j>i&&rows[j].decision==='pending');if(j===undefined)j=visible.find(j=>rows[j].decision==='pending');if(j>=0){i=j;render();}else alert('Tidak ada pending.');}
function decide(d){let x=rows[i];if(d==='accept'&&!x.valid)return;saveText();if(d==='accept'&&(!x.reference_source.trim()||!x.reference_date.trim())){alert('Isi sumber dan periode bukti yang benar-benar diperiksa dahulu.');return;}x.decision=d;let next=visible.find(j=>j>i&&matching(rows[j]));if(next===undefined)next=visible.find(j=>j!==i&&matching(rows[j]));if(next!==undefined)i=next;visible=visible.filter(j=>matching(rows[j]));if(!visible.length){$('filter').value='all';$('classFilter').value='all';$('splitFilter').value='all';visible=rows.map((_,j)=>j);alert('Filter selesai.');}if(!visible.includes(i))i=visible[0];render();}
function download(){saveText();const esc=s=>'"'+String(s??'').replaceAll('"','""')+'"';let csv='\ufeff'+fields.join(',')+'\r\n'+rows.map(x=>fields.map(k=>esc(x[k])).join(',')).join('\r\n')+'\r\n';let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));a.download=data.filename;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}
document.addEventListener('keydown',e=>{if(['INPUT','TEXTAREA','BUTTON','SELECT','A'].includes(e.target.tagName))return;let k=e.key.toLowerCase();if(k==='arrowright'){e.preventDefault();go(1);}else if(k==='arrowleft'){e.preventDefault();go(-1);}else if(k==='a')decide('accept');else if(k==='r')decide('reject');else if(k==='u')decide('uncertain');else if(k==='p')decide('pending');});render();
</script></html>'''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--years',nargs='+',type=int,required=True)
    p.add_argument('--group',choices=['train_val','test'],default='train_val')
    p.add_argument('--preview-dir',default='outputs/preview')
    p.add_argument('--audit-fraction',type=float,default=.10)
    args=p.parse_args();
    if not 0<args.audit_fraction<=1: p.error('audit fraction must be in (0,1]')
    cfg=config(); years=sorted(set(args.years))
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
        mark_audit(rows,cfg['seed'],args.audit_fraction)
        qa=out/f'qa_{year}_{args.group}.csv'
        with qa.open('w',encoding='utf-8-sig',newline='') as qf:
            fields=['sample_id','year','split','class_id','stratum','valid','ndvi','evi','observations','audit','flags']
            writer=csv.DictWriter(qf,fieldnames=fields,extrasaction='ignore');writer.writeheader()
            writer.writerows(dict(r,flags='; '.join(r['flags'])) for r in rows)
        print(f'Audit draw: {sum(r["audit"] for r in rows)} | valid priority: {sum(r["valid"] and bool(r["flags"]) for r in rows)}')
        print('QA:',qa.relative_to(ROOT))
        payload=json.dumps(dict(rows=rows,fields=FIELDS,filename=template.name),ensure_ascii=False).replace('<','\\u003c')
        page=PAGE.replace('__TITLE__',html.escape(f'{year} / {args.group} / {cfg["run_id"]}')).replace('__DATA__',payload)
        target=out/f'review_{year}_{args.group}.html'; target.write_text(page,encoding='utf-8')
        print(f'{year}: {len(rows)} candidates | valid={sum(r["valid"] for r in rows)} | invalid={sum(not r["valid"] for r in rows)}')
        for k,n in sorted(counts.items()): print(' ',k,n)
        print('Page:',target.relative_to(ROOT))
    print('No final labels written. Use verified V2 raster files; run ID cannot be inferred from GeoTIFF metadata.')

if __name__=='__main__': main()

"""Visualisasi pendukung laporan PJJ Gresik (offline, tanpa GEE).

Run: python -m src.visualize_report
Only reads existing source data. Never reads test.geojson, retrains RF,
changes locked inputs or overwrites scientific raster/figure directories.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Patch
from matplotlib.ticker import FuncFormatter, MaxNLocator
import geopandas as gpd
import numpy as np
from shapely import make_valid, union_all
from shapely.geometry import box
from shapely.validation import explain_validity

ROOT = Path(__file__).resolve().parents[1]
YEARS = list(range(2019, 2026))
CRS = 'EPSG:32749'
GREEN, BLUE, GOLD, RED, INK = '#276445', '#416d90', '#b4863e', '#b05248', '#233b31'
MUTED, PALE = '#64746b', '#edf3ee'
CLASSES = {0: 'Non-mangrove', 1: 'Mangrove'}
SPLITS = {'train': 'Training', 'val': 'Validation', 'test': 'Testing'}
COLORS = {'train': GREEN, 'val': GOLD, 'test': BLUE}
# Local geographic envelopes only; avoid projecting global/polar bounds.
REGIONS = [('Daratan Gresik', box(110, -8, 115, -6.4)), ('Pulau Bawean', box(110, -6.4, 115, -4))]

def projected_zone(zone):
    # Densify before projection to preserve the latitude boundary in UTM.
    return gpd.GeoSeries([zone.segmentize(0.01)], crs='EPSG:4326').to_crs(CRS).iloc[0]


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


# Maximum sum of absolute per-feature area changes for display repair only.
# 0.1 ha = 1000 m²; never write repaired geometries back to model inputs.
MAX_REPAIR_DELTA_HA = 0.1


def polygon_parts(geom):
    if geom.geom_type == 'Polygon' and not geom.is_empty:
        yield geom
    elif geom.geom_type in ('MultiPolygon', 'GeometryCollection'):
        for part in geom.geoms:
            yield from polygon_parts(part)


def read_geo(path):
    g = gpd.read_file(path)
    if g.empty or g.crs is None or g.geometry.is_empty.any() or g.geometry.isna().any():
        raise ValueError(f'Geometri kosong/CRS tidak diketahui: {path}')
    g = g.to_crs(CRS)
    if g.geometry.is_empty.any() or g.geometry.isna().any():
        raise ValueError(f'Geometri kosong setelah reproyeksi: {path}')
    invalid = ~g.geometry.is_valid
    if not invalid.any():
        return g

    # AOI/reference can acquire tiny self-intersections on reprojection.
    # Repair a display-only copy, never the locked source file.
    repaired = g.geometry.copy()
    total_delta = 0.0
    for idx, geom in g.geometry[invalid].items():
        reason = explain_validity(geom)
        if geom.geom_type not in ('Polygon', 'MultiPolygon'):
            raise ValueError(f'Geometri non-poligon tidak valid: {path}; {reason}')
        pieces = list(polygon_parts(make_valid(geom)))
        if not pieces:
            raise ValueError(f'Perbaikan tidak menghasilkan poligon: {path}; {reason}')
        fixed = union_all(pieces)
        if fixed.is_empty or not fixed.is_valid or fixed.geom_type not in ('Polygon', 'MultiPolygon'):
            raise ValueError(f'Perbaikan geometri tampilan gagal: {path}; {reason}')
        delta_ha = abs(fixed.area - geom.area) / 10000
        if not np.isfinite(delta_ha):
            raise ValueError(f'Luas geometri tidak finite: {path}')
        total_delta += delta_ha
        repaired.loc[idx] = fixed
        print(f'INFO: {path.name} fitur {idx}: {reason}; delta luas {delta_ha:.9f} ha', flush=True)
    if total_delta > MAX_REPAIR_DELTA_HA:
        raise ValueError(f'Perubahan luas perbaikan {total_delta:.6f} ha melebihi {MAX_REPAIR_DELTA_HA} ha: {path}. Input tidak diubah.')
    g = g.copy().set_geometry(repaired)
    if not g.geometry.is_valid.all():
        raise ValueError(f'Geometri tampilan masih tidak valid: {path}')
    print(f'PASS: perbaikan tampilan {path.name}, {int(invalid.sum())} fitur, total delta luas {total_delta:.9f} ha. File asli tidak diubah.', flush=True)
    return g


def load(root, year):
    cfg = read_json(root/'config/project.json')
    if cfg['run_id'] != 'gresik-v2' or cfg['years'] != YEARS or cfg['crs'] != CRS:
        raise ValueError('Konfigurasi bukan run gresik-v2 yang diharapkan.')
    aoi = read_geo(root/cfg['aoi'])
    aoi_area = aoi.geometry.union_all().area / 10000
    print(f"AOI UTM untuk visualisasi: {aoi_area:,.3f} ha", flush=True)
    # Documented vector area for gresik-v2 (docs/PROGRESS_A1.md).
    if abs(aoi_area - 69530.930) > MAX_REPAIR_DELTA_HA:
        raise ValueError(f'Luas AOI tampilan berbeda dari luas vektor gresik-v2 (69530.930 ha): {aoi_area:.6f} ha. Input tidak diubah.')
    admin = read_geo(root/'data/processed/aoi/admin_gresik.geojson')
    samples = {}
    counts = {}
    for r in read_csv(root/'outputs/tables/final_sample_counts.csv'):
        k = (int(r['year']), r['split'], int(r['class_id']))
        if k in counts or int(r['eligible']) + int(r['excluded']) != int(r['candidates']):
            raise ValueError(f'Jumlah sampel tidak konsisten: {k}')
        counts[k] = int(r['eligible'])
    if set(counts) != {(y, s, c) for y in YEARS for s in SPLITS for c in CLASSES}:
        raise ValueError('Tabel jumlah sampel tidak lengkap.')
    blocks, ids = {}, set()
    for split in ('train', 'val'):
        g = read_geo(root/f'data/processed/samples/{split}.geojson')
        if not g.geom_type.eq('Point').all() or not g['split'].eq(split).all():
            raise ValueError(f'Geometri/split salah: {split}')
        tally = Counter((int(r.year), int(r.class_id)) for r in g.itertuples())
        if tally != Counter({(y,c): counts[y,split,c] for y in YEARS for c in CLASSES}):
            raise ValueError(f'Jumlah GeoJSON tidak cocok dengan CSV: {split}')
        for r in g.itertuples():
            if r.sample_id in ids or blocks.setdefault(r.block_id, split) != split:
                raise ValueError('Duplikasi sample_id atau blok train/val bocor.')
            ids.add(r.sample_id)
        samples[split] = g
    matrices = []
    for y in YEARS:
        m = read_json(root/f'outputs/tables/metrics_{y}.json')
        raw = np.asarray(m['confusion_matrix'], dtype=float)
        if raw.shape != (2,2) or not np.isfinite(raw).all() or (raw < 0).any() or not np.equal(raw, np.floor(raw)).all():
            raise ValueError(f'Confusion matrix salah: {y}')
        cm = raw.astype(int)
        if (m['year'] != y or cm.sum() != m['n_valid'] or
                not np.array_equal(cm.sum(axis=1), [counts[y,'test',0], counts[y,'test',1]]) or
                not np.isclose(np.trace(cm)/cm.sum(), m['overall_accuracy'])):
            raise ValueError(f'Metrik tidak konsisten: {y}')
        matrices.append(cm)
    ref = read_geo(root/f'data/processed/reference/mangrove_gresik_{year}.gpkg')
    return cfg, aoi, admin, samples, counts, matrices, ref


def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':INK,
                         'axes.labelcolor':INK,'axes.titlesize':12,'axes.titleweight':'bold',
                         'axes.spines.top':False,'axes.spines.right':False,
                         'axes.edgecolor':'#a6b6ac','grid.alpha':.22,'savefig.facecolor':'white'})


def save(fig, path, dpi):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches='tight', pad_inches=.18)
    plt.close(fig)
    print(f'Saved: {path}', flush=True)


def flow(path, title, stages, footer, dpi, cols=2):
    """Read left-to-right in each row, snake order between rows."""
    rows = (len(stages)+cols-1)//cols
    fig, ax = plt.subplots(figsize=(10.8, 1.55*rows+1.4))
    ax.set(xlim=(0,1), ylim=(0,1)); ax.axis('off')
    fig.suptitle(title, fontsize=17, fontweight='bold', y=.97)
    xgap, w = .065, (1-.10-(cols-1)*.065)/cols
    step, h = 1/rows, .69/rows
    cells=[]
    for i,(heading, detail) in enumerate(stages):
        r,c=divmod(i,cols); c=c if r%2==0 else cols-1-c
        x=.05+c*(w+xgap); y=1-(r+.5)*step-h/2
        cells.append((x,y))
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.008,rounding_size=.012',facecolor=PALE,edgecolor=GREEN,lw=1.15))
        ax.text(x+w/2,y+h*.70,heading,ha='center',va='center',fontsize=11,fontweight='bold')
        ax.text(x+w/2,y+h*.32,detail,ha='center',va='center',fontsize=9,linespacing=1.28)
    for (x,y),(xx,yy) in zip(cells,cells[1:]):
        if y==yy:
            start=(x+w+.009,y+h/2) if xx>x else (x-.009,y+h/2)
            end=(xx-.009,yy+h/2) if xx>x else (xx+w+.009,yy+h/2)
        else:
            start=(x+w/2,y-.009); end=(xx+w/2,yy+h+.009)
        ax.annotate('',xy=end,xytext=start,arrowprops={'arrowstyle':'-|>','color':MUTED,'lw':1.5})
    fig.text(.5,.025,footer,ha='center',fontsize=9,color=MUTED)
    save(fig,path,dpi)


def draw_location(ax, aoi, admin, zone=None):
    if zone is not None:
        mask=projected_zone(zone)
        aoi=aoi.clip(mask); admin=admin.clip(mask)
    a=aoi; b=admin
    if a.empty: raise ValueError('AOI regional kosong.')
    a.plot(ax=ax,facecolor='#dcebd4',edgecolor=GREEN,linewidth=.7,zorder=1)
    if not b.empty: b.boundary.plot(ax=ax,color='#67776e',linewidth=.6,zorder=2)
    xmin,ymin,xmax,ymax=a.total_bounds
    dx,dy=xmax-xmin,ymax-ymin
    ax.set_xlim(xmin-dx*.08,xmax+dx*.08); ax.set_ylim(ymin-dy*.08,ymax+dy*.08)
    ax.set_aspect('equal'); ax.set_facecolor('#f7fafb')
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x/1000:.0f}'))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x/1000:.0f}'))
    ax.xaxis.set_major_locator(MaxNLocator(4)); ax.yaxis.set_major_locator(MaxNLocator(5))
    ax.set_xlabel('Easting (km)'); ax.set_ylabel('Northing (km)'); ax.tick_params(labelsize=8)
    ax.annotate('N grid',xy=(.93,.95),xytext=(.93,.83),xycoords='axes fraction',textcoords='axes fraction',ha='center',fontsize=8,arrowprops={'arrowstyle':'-|>','color':INK})
    l,r=ax.get_xlim(); btm,top=ax.get_ylim(); width=r-l
    km=max((k for k in [.1,.2,.5,1,2,5,10,20,50,100] if k*1000<=width*.25),default=.1)
    x=l+.06*width; y=btm+.05*(top-btm)
    ax.plot([x,x+km*1000],[y,y],color=INK,lw=2.4,zorder=10)
    ax.text(x+km*500,y+.012*(top-btm),f'{km:g} km',ha='center',fontsize=8,zorder=10,bbox={'facecolor':'white','edgecolor':'none','alpha':.85,'pad':1})


def location_map(path,aoi,admin,dpi):
    fig,axs=plt.subplots(1,3,figsize=(13,7.3),gridspec_kw={'width_ratios':[.9,1.2,1.2]})
    draw_location(axs[0],aoi,admin); axs[0].set_title('Keseluruhan AOI')
    for ax,(label,zone) in zip(axs[1:],REGIONS):
        draw_location(ax,aoi,admin,zone); ax.set_title(label)
    fig.suptitle('Lokasi penelitian mangrove — Gresik dan Bawean',fontsize=17,fontweight='bold')
    fig.legend(handles=[Patch(facecolor='#dcebd4',edgecolor=GREEN,label='AOI final'),Patch(facecolor='none',edgecolor='#67776e',label='Batas administratif ADM2')],loc='lower center',bbox_to_anchor=(.5,.075),ncol=2,frameon=False)
    fig.text(.5,.03,'Sumber: geoBoundaries ADM2 dan AOI penelitian | UTM 49S | Panel detail tidak satu skala; AOI bukan batas administrasi.',ha='center',fontsize=9,color=MUTED)
    fig.subplots_adjust(left=.07,right=.98,bottom=.18,top=.88,wspace=.46)
    save(fig,path,dpi)


def reference_map(path,aoi,admin,ref,year,dpi):
    fig,axs=plt.subplots(1,2,figsize=(11.5,7))
    for ax,(label,zone) in zip(axs,REGIONS):
        draw_location(ax,aoi,admin,zone); ax.set_title(label)
        g=ref.clip(projected_zone(zone))
        if not g.empty: g.plot(ax=ax,facecolor=GREEN,edgecolor=GREEN,linewidth=.18,zorder=3)
    fig.suptitle(f'Referensi Global Mangrove Watch — {year}',fontsize=16,fontweight='bold')
    fig.legend(handles=[Patch(facecolor=GREEN,label='GMW v4.1.12'),Patch(facecolor='#dcebd4',edgecolor=GREEN,label='AOI penelitian')],loc='lower center',bbox_to_anchor=(.5,.07),ncol=2,frameon=False)
    fig.text(.5,.025,'GMW terpotong AOI; bukan hasil Random Forest atau ground truth lapangan independen.',ha='center',fontsize=9,color=MUTED)
    fig.subplots_adjust(left=.08,right=.98,bottom=.18,top=.88,wspace=.35)
    save(fig,path,dpi)


def sample_map(path,aoi,admin,samples,year,dpi):
    fig,axs=plt.subplots(2,2,figsize=(11,10.2))
    for row,(split,g) in enumerate(samples.items()):
        for ax,(label,zone) in zip(axs[row],REGIONS):
            draw_location(ax,aoi,admin,zone)
            # Exact region assignment by original latitude; plot UTM points.
            pts=g[g.year==year]
            lat=pts.to_crs('EPSG:4326').geometry.y
            pts=pts[lat < -6.4] if label == 'Daratan Gresik' else pts[lat >= -6.4]
            for c,color in [(0,RED),(1,GREEN)]:
                p=pts[pts.class_id==c]
                ax.scatter(p.geometry.x,p.geometry.y,c=color,s=15,linewidths=.35,edgecolors='white',zorder=5)
            ax.set_title(f'{SPLITS[split]} — {label} (n={len(pts)})',fontsize=11)
    fig.suptitle(f'Distribusi sampel aktual train/validation — {year}',fontsize=16,fontweight='bold')
    fig.legend(handles=[Patch(facecolor=RED,label='Non-mangrove (0)'),Patch(facecolor=GREEN,label='Mangrove (1)')],loc='lower center',bbox_to_anchor=(.5,.055),ncol=2,frameon=False)
    fig.text(.5,.023,'Sumber: train.geojson dan val.geojson final | Koordinat test tidak dibaca atau ditampilkan.',ha='center',fontsize=9,color=MUTED)
    fig.subplots_adjust(left=.08,right=.98,top=.91,bottom=.12,hspace=.42,wspace=.35)
    save(fig,path,dpi)


def sample_counts(path,counts,dpi):
    fig,axs=plt.subplots(1,2,figsize=(12,5.3),gridspec_kw={'width_ratios':[1.5,1]})
    x=np.arange(len(YEARS)); bottom=np.zeros(len(YEARS))
    for split in SPLITS:
        a=np.array([sum(counts[y,split,c] for c in CLASSES) for y in YEARS])
        axs[0].bar(x,a,bottom=bottom,label=SPLITS[split],color=COLORS[split]); bottom+=a
    for xx,n in zip(x,bottom): axs[0].text(xx,n+7,str(int(n)),ha='center',fontsize=8)
    axs[0].set(xticks=x,xticklabels=YEARS,ylabel='Jumlah sampel',ylim=(0,max(bottom)*1.14),title='Sampel final per tahun'); axs[0].legend(frameon=False,loc='lower right')
    x2=np.arange(3)
    for c,color,off in [(0,RED,-.18),(1,GREEN,.18)]:
        vals=[sum(counts[y,s,c] for y in YEARS) for s in SPLITS]
        bars=axs[1].bar(x2+off,vals,.34,label=CLASSES[c],color=color)
        axs[1].bar_label(bars,fontsize=9,padding=3)
    axs[1].set(xticks=x2,xticklabels=list(SPLITS.values()),ylabel='Jumlah sampel',title='Komposisi kelas tiap split'); axs[1].set_ylim(0,max(sum(counts[y,s,c] for y in YEARS) for s in SPLITS for c in CLASSES)*1.18); axs[1].legend(frameon=False)
    for ax in axs: ax.grid(axis='y'); ax.set_axisbelow(True)
    fig.suptitle(f'Komposisi dataset final — {sum(counts.values()):,} sampel'.replace(',','.'),fontweight='bold',fontsize=16)
    fig.text(.5,.025,'Sumber: final_sample_counts.csv | Test hanya ditampilkan sebagai agregat jumlah.',ha='center',fontsize=9,color=MUTED)
    fig.subplots_adjust(bottom=.16,top=.83,wspace=.35)
    save(fig,path,dpi)


def blocks_diagram(path,dpi):
    fig,ax=plt.subplots(figsize=(9.5,5.2)); ax.set_aspect('equal'); ax.set(xlim=(0,9.1),ylim=(0,5)); ax.axis('off')
    grid=[['train','train','val','train','test'],['val','train','train','test','train'],['train','test','train','val','train'],['train','val','train','train','test']]
    for i,row in enumerate(grid):
        for j,s in enumerate(row):
            x=.25+j*.87; y=3.75-i*.87
            ax.add_patch(Rectangle((x,y),.84,.84,facecolor=COLORS[s],edgecolor='white',lw=1.2,alpha=.87))
            ax.text(x+.42,y+.42,s.upper(),ha='center',va='center',fontsize=8,color='white',fontweight='bold')
    ax.text(.25,.62,'Satu kotak = blok 1 km × 1 km (ilustrasi)',fontsize=9)
    ax.text(4.9,4.38,'Aturan pembagian',fontweight='bold',fontsize=12)
    ax.text(4.9,3.93,'1. Blok UTM 49S berukuran 1 km\n2. Hash blok + seed 42\n3. Split tetap lintas tahun\n4. Train / val / test tidak berbagi blok\n5. Target sampel 60 / 20 / 20',va='top',fontsize=10,linespacing=1.65)
    fig.suptitle('Prinsip spatial block splitting',fontweight='bold',fontsize=16)
    fig.legend(handles=[Patch(facecolor=COLORS[s],label=SPLITS[s]) for s in SPLITS],loc='lower center',bbox_to_anchor=(.5,.075),ncol=3,frameon=False)
    fig.text(.5,.022,'Diagram konseptual, bukan lokasi blok sebenarnya. Tidak menampilkan koordinat test.',ha='center',fontsize=9,color=MUTED)
    save(fig,path,dpi)


def matrices_plot(path,matrices,dpi,pooled=False):
    if pooled:
        fig,ax=plt.subplots(figsize=(6.5,5.8)); axes=[ax]; data=[sum(matrices)]; labels=['Gabungan 2019–2025']
    else:
        fig,axs=plt.subplots(2,4,figsize=(13,6.6)); axes=axs.ravel(); data=matrices; labels=[str(y) for y in YEARS]; axes[-1].axis('off')
    vmax=max(int(m.max()) for m in data)
    for ax,m,label in zip(axes,data,labels):
        ax.imshow(m,cmap='Greens',vmin=0,vmax=vmax)
        for i in range(2):
            for j in range(2):
                ax.text(j,i,f'{m[i,j]}',ha='center',va='center',fontweight='bold',fontsize=17 if pooled else 13,color='white' if m[i,j]>.62*vmax else INK)
        ax.set(xticks=[0,1],yticks=[0,1],xticklabels=['Non-mangrove','Mangrove'],yticklabels=['Non-mangrove','Mangrove'],xlabel='Prediksi RF',ylabel='Referensi GMW')
        ax.tick_params(labelsize=8); ax.set_title(f'{label}\nn={m.sum()} | OA={100*np.trace(m)/m.sum():.2f}%',fontsize=10)
    fig.suptitle('Confusion matrix S1 original — held-out test',fontsize=16,fontweight='bold')
    fig.text(.5,.023,'Sumber: metrics_YYYY.json | Kesesuaian terhadap label GMW; bukan akurasi lapangan independen.',ha='center',fontsize=9,color=MUTED)
    fig.subplots_adjust(left=.14 if pooled else .085,right=.98,top=.81 if pooled else .86,bottom=.12,hspace=.55,wspace=.66)
    save(fig,path,dpi)


def rf_diagram(path,cfg,dpi):
    fig,ax=plt.subplots(figsize=(11,6.4)); ax.set(xlim=(0,1),ylim=(0,1)); ax.axis('off')
    def node(x,y,w,h,title,body):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.008,rounding_size=.012',facecolor=PALE,edgecolor=GREEN,lw=1.2))
        ax.text(x+w/2,y+h*.7,title,ha='center',fontweight='bold',fontsize=11)
        ax.text(x+w/2,y+h*.31,body,ha='center',va='center',fontsize=9)
    for i,(t,b) in enumerate([('S0 — 6 fitur','B2, B3, B4, B8, B11, B12'),('S1 — 8 fitur','S0 + NDVI dan EVI'),('S2 — 10 fitur','S1 + elevasi dan slope')]):
        x=.03+i*.33; node(x,.76,.28,.17,t,b)
        ax.annotate('',xy=(.5,.62),xytext=(x+.14,.75),arrowprops={'arrowstyle':'-|>','color':MUTED})
    node(.23,.43,.54,.18,'Random Forest — Smile GEE',f"{cfg['trees']} pohon, seed {cfg['seed']}\nModel dilatih terpisah untuk setiap tahun")
    ax.annotate('',xy=(.5,.30),xytext=(.5,.42),arrowprops={'arrowstyle':'-|>','color':MUTED})
    node(.23,.11,.54,.18,'Agregasi voting pohon','Prediksi 0: non-mangrove | 1: mangrove')
    fig.suptitle('Skenario fitur dan prinsip Random Forest',fontsize=17,fontweight='bold')
    fig.text(.5,.03,'Konseptual: tiga skenario dilatih terpisah. S1 locked; S1 matched versus S2 dievaluasi pada validation yang sama.',ha='center',fontsize=9,color=MUTED)
    save(fig,path,dpi)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--year',type=int,choices=YEARS,default=2025,help='Tahun peta sampel dan GMW (default 2025)')
    p.add_argument('--dpi',type=int,choices=[150,200,300],default=300)
    args=p.parse_args(); year=args.year; dpi=args.dpi
    cfg,aoi,admin,samples,counts,matrices,ref=load(ROOT,year)
    style(); out=ROOT/'reports/figures'; b3=out/'bab_3'; b4=out/'bab_4'
    flow(b3/'diagram_alir_penelitian.png','Diagram alir penelitian 2019–2025',[
        ('A1 — AOI dan referensi','geoBoundaries ADM2 + GMW\nAOI tetap, grid UTM 49S 20 m'),
        ('A2 — Preprocessing','Sentinel-2 SR, Cloud Score+, SCL\nKomposit median, NDVI/EVI'),
        ('A3 — Sampling','Label berbasis GMW, blok spasial 1 km\nTrain / validation / test'),
        ('A4 — Klasifikasi','RF S0/S1; lock S1, test dan QA\nAudit spasial → eksperimen S2'),
        ('A5 — Analisis','Luas, indeks, overlap, gain/loss\nCommon valid area, peta & grafik'),
        ('A6 — WebGIS','Exporter S1/S2 → data statis\nReact, TypeScript, Leaflet')],
        'Alur konseptual implementasi aktual; A3 memakai referensi A1 dan mask valid A2.',dpi)
    location_map(b3/'peta_lokasi_penelitian.png',aoi,admin,dpi)
    reference_map(b3/f'peta_referensi_gmw_{year}.png',aoi,admin,ref,year,dpi)
    flow(b3/'diagram_preprocessing.png','Pipeline preprocessing Sentinel-2 V2',[
        ('01 — Seleksi citra','SR Harmonized; AOI tetap\nMei–Oktober tiap tahun'),
        ('02 — Mask kualitas','Cloud Score+ ≥ 0,60; SCL 0/1/3/8/9/10/11 dibuang\nMask tepi B8A dan B9'),
        ('03 — Reflektansi dan grid','Enam band × 0,0001; bilinear\nGrid tetap 20 m; mask bersama'),
        ('04 — Komposit median','Minimal 3 observasi valid\nClip AOI'),
        ('05 — Indeks vegetasi','NDVI = (NIR−Red)/(NIR+Red)\nEVI = 2,5(NIR−Red)/(NIR+6Red−7,5Blue+1)'),
        ('06 — QA / keluaran','|penyebut EVI| > 0,20; mask bersama\nPreview: RGB, NIR, NDVI, EVI, valid_count')],
        'Sumber metode: src/preprocess.py dan config/project.json (gresik-v2). Diagram, bukan citra satelit.',dpi)
    sample_map(b3/f'distribusi_sampel_{year}.png',aoi,admin,samples,year,dpi)
    blocks_diagram(b3/'spatial_block_splitting.png',dpi)
    rf_diagram(b3/'skenario_random_forest.png',cfg,dpi)
    flow(b3/'arsitektur_webgis.png','Arsitektur WebGIS — komputasi terpisah dari tampilan',[
        ('Google Earth Engine','Sentinel-2, SRTM, RF tahunan\nEkspor raster hasil penelitian'),
        ('Python lokal','QA, statistik, common valid area\nPeta ilmiah dan tabel'),
        ('Exporter S1 / S2','PNG overlay EPSG:3857, GeoJSON\nManifest JSON, CSV, figures'),
        ('Data siap pakai','web/public/data/pro dan pro_s2\nDistribusi melalui Google Drive'),
        ('React + TypeScript + Leaflet','Source code GitHub; npm ci / npm run dev\nTidak memerlukan Python atau GEE'),
        ('Browser pengguna','Peta, tahun, model, analisis dan evaluasi\nBasemap online Esri/OSM')],
        'Alur konseptual; tanpa backend/database. Luas ilmiah dihitung pada raster UTM, bukan overlay browser.',dpi)
    sample_counts(b4/'komposisi_dataset.png',counts,dpi)
    matrices_plot(b4/'confusion_matrix_s1.png',matrices,dpi,pooled=True)
    matrices_plot(b4/'confusion_matrix_s1_tahunan.png',matrices,dpi)
    print(f'PASS: 11 gambar pendukung tersedia di {out}.')
    print('Tidak ada raster atau input model yang diubah. Test hanya berupa agregat CSV/JSON.')
    print('Screenshot review sampel dan WebGIS diambil dari aplikasi aktual secara manual.')


if __name__=='__main__':
    main()

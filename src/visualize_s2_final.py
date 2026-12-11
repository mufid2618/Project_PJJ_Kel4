"""Offline S2 scientific figures. Run python -m src.visualize_s2_final.
Reads final_analysis only; writes separate figures directory. No GEE required.
"""
from pathlib import Path
import argparse, csv, json, hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm, Normalize
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
import rasterio as rio
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom
from rasterio.plot import plotting_extent
from shapely.geometry import shape, mapping, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
YEARS = list(range(2019, 2026))
GREEN, SAGE, RED, GOLD, INK = '#23573c','#91ad79','#b95146','#ba8a48','#26382f'
NODATA = '#777d83'
REGIONS = [('mainland','Daratan Gresik',box(-180,-90,180,-6.4)),('bawean','Pulau Bawean',box(-180,-6.4,180,90))]

def readj(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def readc(p):
    with p.open(encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def verify(base):
    m=readj(base/'manifest.json')
    if m['run_id']!='gresik-v2-s2' or m['years']!=YEARS or m['status']!='exploratory_results': raise ValueError('Unexpected S2 manifest')
    for path,digest in m['outputs_sha256'].items():
        if sha(base/path)!=digest: raise ValueError(f'Checksum mismatch: {path}')
    print('PASS: final_analysis manifest checksums',flush=True)

def num(r,k): return float(r[k]) if r[k] not in ('',None) else np.nan

def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':INK,'text.color':INK,'axes.titleweight':'bold','axes.edgecolor':'#b9c4b8','grid.alpha':.22,'figure.facecolor':'white','axes.facecolor':'white','legend.frameon':False,'savefig.facecolor':'white'})

def save(fig,path,dpi):
    fig.savefig(path,dpi=dpi,bbox_inches='tight',pad_inches=.18)
    plt.close(fig)
    print('Saved:',path.name,flush=True)

def note(fig,text): fig.text(.5,.015,text,ha='center',va='bottom',fontsize=8,color='#526057')

def outline(ax,g):
    for p in (g.geoms if hasattr(g,'geoms') else [g]):
        if p.geom_type!='Polygon': continue
        x,y=p.exterior.xy; ax.plot(x,y,color='#374c48',linewidth=.45)
        for ring in p.interiors:
            x,y=ring.xy; ax.plot(x,y,color='#374c48',linewidth=.35)

def scalebar(ax,extent):
    l,r,b,t=extent; span=r-l
    km=max(k for k in [.1,.2,.5,1,2,5,10,20,50,100] if k*1000<=max(span*.25,100))
    x=l+.045*span; y=b+.055*(t-b)
    ax.plot([x,x+km*1000],[y,y],color=INK,lw=2.5,solid_capstyle='butt')
    ax.text(x+km*500,y+.013*(t-b),f'{km:g} km',ha='center',va='bottom',fontsize=8,bbox=dict(facecolor='white',alpha=.85,edgecolor='none',pad=1))
    ax.annotate('N',xy=(.94,.94),xytext=(.94,.83),xycoords='axes fraction',textcoords='axes fraction',ha='center',fontsize=9,fontweight='bold',arrowprops=dict(arrowstyle='-|>',color=INK,lw=1.1))

def map_data(ds,geom,zone,band):
    g=transform_geom('EPSG:4326',ds.crs,mapping(geom.intersection(zone)))
    w=geometry_window(ds,[g]); tr=ds.window_transform(w)
    a=ds.read(band,window=w); roi=geometry_mask([g],out_shape=a.shape,transform=tr,invert=True)
    valid=roi & np.isfinite(a) & (a!=ds.nodata)
    return a,roi,valid,plotting_extent(a,tr),shape(g)

def draw(ax,ds,geom,zone,band,kind):
    a,roi,v,ext,g=map_data(ds,geom,zone,band)
    # Outside AOI remains white; missing within AOI has separate gray color.
    bg=np.ma.masked_where(~roi,np.ones(a.shape,dtype=np.uint8))
    ax.imshow(bg,extent=ext,cmap=ListedColormap([NODATA]),vmin=0,vmax=1,interpolation='nearest')
    arr=np.ma.masked_where(~v,a)
    colors={'classification':['#ded8c8',GREEN], 'change':['#ded8c8','#7cb85c',RED,GREEN], 'overlap':['#ded8c8',GOLD,'#507e9d',GREEN]}
    if kind in colors:
        cs=colors[kind]; cmap=ListedColormap(cs); norm=BoundaryNorm(np.arange(-.5,len(cs)+.5),len(cs))
    else:
        cmap=plt.get_cmap('YlGn'); norm=Normalize(-.2,1,clip=True)
    artist=ax.imshow(arr,extent=ext,cmap=cmap,norm=norm,interpolation='nearest')
    outline(ax,g); scalebar(ax,ext)
    ax.set_xlim(ext[:2]); ax.set_ylim(ext[2:]); ax.set_aspect('equal')
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x/1000:.0f}')); ax.yaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x/1000:.0f}'))
    ax.locator_params(axis='both',nbins=4); ax.tick_params(labelsize=7)
    ax.set_xlabel('Easting (km)',fontsize=8); ax.set_ylabel('Northing (km)',fontsize=8)
    return artist

def map_sheet(path,geom,band,kind,title,dest,dpi):
    fig,axes=plt.subplots(1,2,figsize=(12,7.5),layout='constrained')
    fig.suptitle(title,fontsize=17,fontweight='bold')
    with rio.open(path) as ds:
        if str(ds.crs)!='EPSG:32749' or ds.nodata!=-9999: raise ValueError(f'Unexpected grid/nodata: {path}')
        for ax,(_,label,zone) in zip(axes,REGIONS):
            im=draw(ax,ds,geom,zone,band,kind); ax.set_title(label,fontsize=12)
    leg={'classification':[('Non-mangrove','#ded8c8'),('Mangrove',GREEN)],'change':[('Stable non-mangrove','#ded8c8'),('Gain','#7cb85c'),('Loss',RED),('Stable mangrove',GREEN)],'overlap':[('Neither','#ded8c8'),('RF only',GOLD),('GMW only','#507e9d'),('Overlap',GREEN)]}
    if kind in leg:
        axes[0].legend(handles=[Patch(facecolor=c,label=t) for t,c in leg[kind]+[('NoData dalam AOI',NODATA),('Di luar AOI','white')]],loc='upper center',bbox_to_anchor=(.5,-.13),ncol=2,fontsize=8)
    else:
        c=fig.colorbar(im,ax=axes,location='bottom',shrink=.65,pad=.07,extend='both'); c.set_label(f'{kind.upper()} | rentang tampilan -0,2 sampai 1 (bukan clipping data)')
        axes[0].legend(handles=[Patch(facecolor=NODATA,label='NoData dalam AOI'),Patch(facecolor='white',edgecolor='#bbb',label='Di luar AOI')],loc='upper center',bbox_to_anchor=(.5,-.13),fontsize=8)
    fig.supxlabel('Sentinel-2 SR | RF S2 + SRTM | EPSG:32749, grid 20 m | AOI penelitian; bukan batas administrasi resmi',fontsize=8)
    save(fig,dest,dpi)

def chart(out,name,title,series,ylabel,dpi,footer,ylim=None):
    fig,ax=plt.subplots(figsize=(10,5.4));fig.subplots_adjust(bottom=.20,top=.85,left=.12,right=.97)
    for label,ys,colour in series: ax.plot(YEARS,ys,marker='o',lw=2.2,label=label,color=colour)
    ax.set_title(title,loc='left',fontsize=15,pad=15);ax.set_xticks(YEARS);ax.set_ylabel(ylabel);ax.grid(axis='y');ax.legend(loc='best');
    if ylim:ax.set_ylim(*ylim)
    note(fig,footer);save(fig,out/name,dpi)

def graphs(root,base,out,dpi):
    t=base/'tables'; a=readc(t/'annual.csv'); c=readc(t/'annual_common_valid.csv'); s1=readc(root/'outputs/tables/annual.csv'); v=readc(t/'validation_comparison.csv'); comp=readc(t/'model_comparison.csv'); reg=readc(t/'regional_common_valid.csv'); pairs=readc(t/'change_pairs.csv')
    def ys(rows,key):return [num(next(r for r in rows if int(r['year'])==y),key) for y in YEARS]
    chart(out,'01_luas_mangrove.png','Tren luas mangrove S2',[('Luas teramati',ys(a,'mangrove_ha'),GREEN),('Cakupan valid tetap',ys(c,'common_mangrove_ha'),GOLD)],'Luas (ha)',dpi,'Cakupan tetap = irisan piksel valid seluruh tujuh tahun.')
    chart(out,'02_perbandingan_model.png','Luas teramati: S1 dan S2',[('S1 original',ys(s1,'mangrove_ha'),GOLD),('S2',ys(a,'mangrove_ha'),GREEN)],'Luas (ha)',dpi,'Perbedaan prediksi antar-model; bukan perubahan tutupan aktual.')
    chart(out,'03_indeks_vegetasi.png','Indeks vegetasi pada cakupan valid tetap',[('NDVI',ys(c,'common_ndvi_mean'),GREEN),('EVI',ys(c,'common_evi_mean'),GOLD)],'Rata-rata indeks',dpi,'Indeks dihitung pada piksel yang diprediksi mangrove tiap tahun; bukan kohort mangrove tetap.',(0,1))
    chart(out,'04_cakupan_citra.png','Cakupan observasi valid S2',[('Cakupan tahunan',ys(a,'coverage_pct'),GREEN),('Cakupan tetap',ys(c,'common_coverage_pct'),GOLD)],'Cakupan AOI (%)',dpi,'NoData tidak dianggap kehilangan mangrove.',(0,105))
    chart(out,'05_regional.png','Tren mangrove regional pada cakupan tetap',[(label,ys([r for r in reg if r['region']==k],'common_mangrove_ha'),col) for (k,label,_),col in zip(REGIONS,[GREEN,GOLD])],'Luas (ha)',dpi,'Zonasi geografis berdasarkan lintang -6,4 derajat; bukan batas administratif.')
    chart(out,'06_validation.png','Perbandingan Macro F1 validation',[(label,[100*x for x in ys([r for r in v if r['model']==k],'macro_f1')],col) for k,label,col in [('S1_matched','S1 matched',GOLD),('S2','S2',GREEN)]],'Macro F1 (%)',dpi,'Validation eksploratif, label berbasis GMW; bukan akurasi independen.',(0,100))
    for k,label,_ in REGIONS:
        chart(out,f'07_iou_{k}.png',f'Kesesuaian spasial dengan GMW — {label}',[(lab,[100*x for x in ys([r for r in comp if r['region']==k and r['model']==m],'jaccard_iou')],col) for m,lab,col in [('s1_matched','S1 matched',GOLD),('s2','S2',GREEN)]],'Jaccard IoU (%)',dpi,'GMW merupakan referensi pemetaan, bukan ground truth independen.',(0,100))
    fig,ax=plt.subplots(figsize=(10,5.4));fig.subplots_adjust(bottom=.22,top=.86,left=.12,right=.97)
    p=[r for r in pairs if int(r['end_year'])-int(r['start_year'])==1]; x=np.arange(len(p)); ax.bar(x-.19,[num(r,'gain_ha') for r in p],.38,color=GREEN,label='Gain');ax.bar(x+.19,[num(r,'loss_ha') for r in p],.38,color=RED,label='Loss');ax.set_xticks(x,[f"{r['start_year']}–{r['end_year']}" for r in p],rotation=20);ax.set_ylabel('Luas (ha)');ax.set_title('Perubahan mangrove antartahun S2',loc='left',fontsize=15);ax.grid(axis='y');ax.legend();note(fig,'Area valid bersama berbeda untuk tiap pasangan tahun.');save(fig,out/'08_change_pairs.png',dpi)

def main(root=ROOT,years=YEARS,dpi=300):
    style();base=root/'outputs/experiments/s2_topography/final_analysis';verify(base)
    cfg=readj(root/'config/project.json'); geom=unary_union([shape(f['geometry']) for f in readj(root/cfg['aoi'])['features']])
    out=base.parent/'final_figures'; maps=out/'maps'; charts=out/'charts';maps.mkdir(parents=True,exist_ok=True);charts.mkdir(parents=True,exist_ok=True)
    for y in years:
        p=base/f'rasters/annual_{y}.tif'
        for b,kind,title in [(1,'classification','Klasifikasi mangrove'),(2,'ndvi','Indeks NDVI'),(3,'evi','Indeks EVI')]:
            map_sheet(p,geom,b,kind,f'{title} S2 | {y}',maps/f'{kind}_{y}.png',dpi)
        map_sheet(base/f'rasters/reference_overlap/rf_gmw_{y}.tif',geom,1,'overlap',f'Kesesuaian RF S2 dan GMW | {y}',maps/f'overlap_{y}.png',dpi)
    map_sheet(base/'rasters/change_2019_2025.tif',geom,1,'change','Perubahan tutupan mangrove S2 | 2019–2025',maps/'change_2019_2025.png',dpi)
    graphs(root,base,charts,dpi);print('Figures saved:',out,'\nNo original raster or final_analysis file modified.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--years',type=int,nargs='+',default=YEARS,choices=YEARS);p.add_argument('--dpi',type=int,default=300,choices=[150,200,300]);a=p.parse_args();main(years=sorted(set(a.years)),dpi=a.dpi)

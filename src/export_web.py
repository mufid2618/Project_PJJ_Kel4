"""Build local web data from actual analysis outputs, not simulated values."""
import csv, shutil
import numpy as np
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling, transform_bounds
from PIL import Image
from .common import ROOT, config, read_json, write_json

CLASS={0:(171,157,132,180),1:(15,125,76,255)}
CHANGE={0:(188,183,170,160),1:(34,197,94,255),2:(220,66,53,255),3:(17,103,69,255)}
def overlay(path,band,target,kind):
    with rasterio.open(path) as ds:
        tr,width,height=calculate_default_transform(ds.crs,'EPSG:3857',ds.width,ds.height,*ds.bounds)
        # Preserve display extent; cap PNG size for local viewing.
        factor=max(1,max(width,height)/1800)
        if factor>1:
            neww,newh=max(1,int(width/factor)),max(1,int(height/factor));tr=tr*tr.scale(width/neww,height/newh);width,height=neww,newh
        a=np.full((height,width),-9999,dtype='float32')
        reproject(source=rasterio.band(ds,band),destination=a,src_transform=ds.transform,src_crs=ds.crs,src_nodata=-9999,dst_transform=tr,dst_crs='EPSG:3857',dst_nodata=-9999,resampling=Resampling.nearest if kind in ('classification','change') else Resampling.bilinear)
        rgba=np.zeros((height,width,4),dtype='uint8');mask=(a!=-9999)&np.isfinite(a)
        if kind in ('classification','change'):
            for val,color in (CLASS if kind=='classification' else CHANGE).items(): rgba[a==val]=color
        else:
            # Fixed display scale -0.2..1; values are not clipped in scientific rasters.
            t=np.clip((a[mask]+.2)/1.2,0,1)
            rgba[mask]=np.stack([215*(1-t)+20*t,155*(1-t)+135*t,92*(1-t)+65*t,np.full_like(t,255)],axis=1).astype('uint8')
        Image.fromarray(rgba).save(target)
        west,south,east,north=transform_bounds('EPSG:3857','EPSG:4326',*rasterio.transform.array_bounds(height,width,tr))
        return [[south,west],[north,east]]

def main():
    cfg=config();root=ROOT/'outputs'; dest=ROOT/'web/public/data';dest.mkdir(parents=True,exist_ok=True)
    # Remove stale manifest first, so a failed run cannot masquerade as new results.
    (dest/'manifest.json').unlink(missing_ok=True)
    with (root/'tables/annual.csv').open(encoding='utf-8') as f:
        annual=[{k:(int(v) if k=='year' else float(v) if v else None) for k,v in row.items()} for row in csv.DictReader(f)]
    if [r['year'] for r in annual]!=cfg['years']: raise ValueError('Annual table differs from config')
    change=read_json(root/'tables/change.json'); metrics=[read_json(root/f'tables/metrics_{y}.json') for y in cfg['years']]
    layers=[]
    def add(path,band,kind,year):
        name=f'{kind}_{year if year is not None else "endpoint"}.png'
        bounds=overlay(path,band,dest/name,kind);layers.append(dict(id=name,year=year,kind=kind,url=name,bounds=bounds))
    for y in cfg['years']:
        for b,kind in enumerate(['classification','ndvi','evi'],1): add(root/f'rasters/annual_{y}.tif',b,kind,y)
    add(root/f'rasters/change_{change["start_year"]}_{change["end_year"]}.tif',1,'change',None)
    shutil.copy2(ROOT/cfg['aoi'],dest/'aoi.geojson');shutil.copy2(root/'tables/annual.csv',dest/'annual.csv')
    write_json(dest/'manifest.json',dict(schema_version=1,run_id=cfg['run_id'],status='results',aoi='aoi.geojson',annual=annual,change=change,metrics=metrics,layers=layers));print('Web data ready:',dest)

if __name__=='__main__': main()

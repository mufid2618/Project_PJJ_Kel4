"""Compute statistics on aligned annual rasters. NoData is never non-mangrove."""
import csv
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from .common import ROOT, config, read_json, write_json

def valid(a):
    return np.isin(a[0],[0,1]) & np.isfinite(a).all(axis=0) & (a != -9999).all(axis=0) & (a[3] > 0)

def mean(a, mask): return float(a[mask].mean()) if mask.any() else None

def annual_stats(a, mask, pixel_ha, year):
    v=valid(a)&mask; m=v&(a[0]==1)
    return dict(year=year,valid_ha=float(v.sum()*pixel_ha),mangrove_ha=float(m.sum()*pixel_ha),coverage_pct=float(v.sum()/mask.sum()*100),ndvi_mean=mean(a[1],m),evi_mean=mean(a[2],m))

def change_stats(a,b,mask,pixel_ha,start,end):
    common=valid(a)&valid(b)&mask
    if not common.any(): raise ValueError('No comparable pixels')
    gain=common&(a[0]==0)&(b[0]==1); loss=common&(a[0]==1)&(b[0]==0)
    stable=common&(a[0]==1)&(b[0]==1); non=common&(a[0]==0)&(b[0]==0)
    out=np.full(a[0].shape,-9999,dtype=np.int16)
    for c,m in enumerate([non,gain,loss,stable]): out[m]=c
    area=lambda m:float(m.sum()*pixel_ha)
    return out, dict(start_year=start,end_year=end,comparable_ha=area(common),gain_ha=area(gain),loss_ha=area(loss),stable_mangrove_ha=area(stable),stable_non_ha=area(non),net_ha=area(gain)-area(loss),stable_ndvi_delta=mean(b[1]-a[1],stable),stable_evi_delta=mean(b[2]-a[2],stable))

def main():
    cfg=config(); years=cfg['years']; root=ROOT/'outputs'; rows=[]; endpoints={}; profile=None; grid=None
    geometries=[f['geometry'] for f in read_json(ROOT/cfg['aoi'])['features']]
    for y in years:
        with rasterio.open(root/f'rasters/annual_{y}.tif') as src:
            if src.count!=4 or str(src.crs)!=cfg['crs'] or src.nodata!=-9999: raise ValueError(f'Band/CRS/NoData invalid {y}')
            current=(src.crs,src.transform,src.width,src.height)
            if grid is None:
                grid=current; profile=src.profile.copy()
                tr=src.transform; expected=cfg['transform']
                if tr.a!=expected[0] or tr.e!=expected[4] or tr.b!=0 or tr.d!=0 or abs((tr.c-expected[2])/tr.a-round((tr.c-expected[2])/tr.a))>1e-6 or abs((tr.f-expected[5])/tr.e-round((tr.f-expected[5])/tr.e))>1e-6: raise ValueError('Wrong grid alignment')
                pixel_ha=abs(tr.a*tr.e)/10000
                mask=geometry_mask([transform_geom('EPSG:4326',src.crs,g) for g in geometries],out_shape=(src.height,src.width),transform=tr,invert=True)
                if not mask.any(): raise ValueError('Empty AOI mask')
            if current!=grid: raise ValueError(f'Grid mismatch: {y}; mosaic/align before analysis')
            a=src.read()
            if np.any(~np.isin(a[0],[0,1,-9999])): raise ValueError(f'Invalid class {y}')
            row=annual_stats(a,mask,pixel_ha,y)
            if not row['valid_ha']: raise ValueError(f'No valid area {y}')
            rows.append(row)
            if y in (years[0],years[-1]): endpoints[y]=a
    start,end=years[0],years[-1]; result,stat=change_stats(endpoints[start],endpoints[end],mask,pixel_ha,start,end)
    profile.update(count=1,dtype='int16',nodata=-9999,compress='deflate')
    with rasterio.open(root/f'rasters/change_{start}_{end}.tif','w',**profile) as dst: dst.write(result,1)
    with (root/'tables/annual.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    write_json(root/'tables/change.json',stat);print(stat)

if __name__=='__main__': main()

"""GEE functions; initialize ee before calling."""
import ee
BANDS = ['B2','B3','B4','B8','B11','B12']
FEATURES = BANDS + ['NDVI','EVI']

def collection(aoi, year, cfg):
    start = ee.Date.fromYMD(year,cfg['month_start'],1)
    end = ee.Date.fromYMD(year,cfg['month_end_exclusive'],1)
    raw = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(aoi).filterDate(start,end)
    qa = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED').filterBounds(aoi).filterDate(start,end)
    linked = raw.linkCollection(qa,['cs_cdf'])
    projection=ee.Projection(cfg['crs'],cfg['transform'])
    def clean(img):
        scl = img.select('SCL')
        mask = img.select('cs_cdf').gte(cfg['cloud_threshold'])
        for code in [0,1,3,8,9,10,11]: mask = mask.And(scl.neq(code))
        mask = mask.And(img.select('B8A').mask()).And(img.select('B9').mask())
        # Reproject continuous bands separately; preserve nearest mask and require all features valid.
        sr = img.select(BANDS).multiply(0.0001).updateMask(mask).resample('bilinear').reproject(projection)
        return sr.updateMask(mask.reproject(projection)).updateMask(sr.mask().reduce(ee.Reducer.min())).copyProperties(img,['system:time_start'])
    return raw, linked.map(clean)

def build(aoi,year,cfg):
    raw, clean = collection(aoi,year,cfg)
    n=raw.size().getInfo()
    if n == 0: raise ValueError(f'No scene: {year}')
    proj=ee.Projection(cfg['crs'],cfg['transform'])
    count=clean.select('B4').count().rename('valid_count').setDefaultProjection(proj).clip(aoi)
    comp=clean.median().setDefaultProjection(proj).updateMask(count.gte(cfg['min_observations'])).clip(aoi)
    nir,red,blue=comp.select('B8'),comp.select('B4'),comp.select('B2')
    d1=nir.add(red); d2=nir.add(red.multiply(6)).subtract(blue.multiply(7.5)).add(1)
    ndvi=nir.subtract(red).divide(d1).updateMask(d1.abs().gt(1e-6)).rename('NDVI')
    evi = (
    nir.subtract(red)
    .multiply(2.5)
    .divide(d2)
    .updateMask(
        d2.abs().gt(cfg['evi_min_abs_denominator'])
    )
    .rename('EVI')
)
    stack=comp.addBands([ndvi,evi,count]); stack=stack.updateMask(stack.mask().reduce(ee.Reducer.min()))
    return stack, n

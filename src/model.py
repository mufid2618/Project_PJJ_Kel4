import ee
from .preprocess import BANDS, FEATURES
from .common import ROOT, read_json

def labels(split,year):
    data=read_json(ROOT/f'data/processed/samples/{split}.geojson')
    items=[ee.Feature(ee.Geometry(x['geometry']),x['properties']) for x in data['features'] if x['properties']['year']==year]
    if not items: raise ValueError(f'No labels: {split} {year}')
    return ee.FeatureCollection(items)

def samples(stack,split,year,cfg):
    pts=labels(split,year)
    table=stack.select(FEATURES).sampleRegions(collection=pts,properties=['class_id','sample_id'],projection=ee.Projection(cfg['crs'],cfg['transform']),tileScale=4)
    hist=table.aggregate_histogram('class_id').getInfo()
    if not hist.get('0') or not hist.get('1'): raise ValueError(f'Valid samples missing class: {split}/{year}: {hist}')
    return table, pts.size().getInfo()

def train(table,features,cfg):
    return ee.Classifier.smileRandomForest(numberOfTrees=cfg['trees'],seed=cfg['seed']).train(features=table,classProperty='class_id',inputProperties=features)

def score(table,model,requested):
    from .metrics import from_confusion
    cm=table.classify(model).errorMatrix('class_id','classification',[0,1]).array().getInfo()
    return from_confusion(cm,requested)

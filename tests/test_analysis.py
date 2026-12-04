import numpy as np
import pytest
from src.analyze import annual_stats, change_stats
from src.metrics import from_confusion

def ras(classes):
    c=np.array(classes,dtype=float); return np.stack([c,np.full_like(c,.4),np.full_like(c,.3),np.full_like(c,3)])

def test_nodata_not_loss():
    a=ras([[0,1,1],[1,0,-9999]]); b=ras([[1,0,1],[-9999,0,1]])
    mask=np.ones((2,3),bool); codes,s=change_stats(a,b,mask,.04,2019,2025)
    assert codes.tolist()==[[1,2,3],[-9999,0,-9999]]
    assert s['comparable_ha']==pytest.approx(.16)
    assert s['gain_ha']==s['loss_ha']==pytest.approx(.04)
    assert s['net_ha']==0
    row=annual_stats(a,mask,.04,2019)
    assert row['mangrove_ha']==pytest.approx(.12)
    assert row['coverage_pct']==pytest.approx(5/6*100)

def test_metrics():
    m=from_confusion([[8,2],[1,9]],22)
    assert m['overall_accuracy']==pytest.approx(.85)
    assert m['n_valid']==20
    assert m['mangrove_recall']==pytest.approx(.9)
    assert m['mangrove_precision']==pytest.approx(9/11)

def test_no_overlap():
    with pytest.raises(ValueError): change_stats(ras([[-9999]]),ras([[1]]),np.ones((1,1),bool),.04,2019,2025)

def test_web_overlay(tmp_path):
    import rasterio
    from rasterio.transform import from_origin
    from PIL import Image
    from src.export_web import overlay
    tif=tmp_path/'sample.tif'; png=tmp_path/'sample.png'
    with rasterio.open(tif,'w',driver='GTiff',width=2,height=2,count=1,dtype='float32',crs='EPSG:32749',transform=from_origin(650000,9230000,20,20),nodata=-9999) as ds:
        ds.write(np.array([[0,1],[-9999,1]],dtype='float32'),1)
    bounds=overlay(tif,1,png,'classification')
    assert bounds[0][0]<bounds[1][0] and bounds[0][1]<bounds[1][1]
    assert Image.open(png).mode=='RGBA'

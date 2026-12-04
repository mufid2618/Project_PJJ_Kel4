"""Potong referensi GMW dengan AOI tetap (kandidat atau final), tanpa QGIS."""
from pathlib import Path
import argparse
import geopandas as gpd
import pyogrio
from shapely import make_valid, union_all
from src.prepare_coastal_aoi import polygons
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CRS = 'EPSG:32749'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--aoi', default='data/processed/aoi/aoi.geojson')
    p.add_argument('--years', nargs='+', type=int, default=list(range(2019,2026)))
    p.add_argument('--layer', help='Nama layer GPKG jika terdapat beberapa layer poligon.')
    p.add_argument('--preview', action='store_true', help='Hanya hitung statistik, tidak menulis referensi final.')
    a = p.parse_args()
    if not set(a.years).issubset(range(2019,2026)):
        p.error('Tahun harus 2019–2025.')
    aoi = gpd.read_file(ROOT / a.aoi).to_crs(CRS)
    mask = aoi.geometry.union_all()
    if mask.is_empty or not mask.is_valid:
        raise ValueError('AOI kosong/tidak valid.')
    out = ROOT / 'data/processed/reference'; out.mkdir(parents=True, exist_ok=True)
    admin = gpd.read_file(ROOT / 'data/processed/aoi/admin_gresik.geojson').to_crs(CRS).geometry.union_all()
    search = gpd.GeoSeries([mask.union(admin)], crs=CRS)
    rows = []
    preview_geoms = []
    for year in sorted(set(a.years)):
        path = ROOT / f'data/raw/mangrove/mangrove_{year}.gpkg'
        if not path.is_file():
            raise FileNotFoundError(path)
        layers = gpd.list_layers(path)
        options = layers[layers.geometry_type.fillna('').str.contains('Polygon',case=False)].name.tolist()
        layer = a.layer or (options[0] if len(options)==1 else None)
        if layer is None:
            raise ValueError(f'{path.name}: pilih layer poligon lewat --layer. Layer: {layers.to_dict("records")}')
        info = pyogrio.read_info(path, layer=layer)
        if not info['crs']:
            raise ValueError(f'{path.name}: CRS tidak tersedia.')
        bbox = tuple(search.to_crs(info['crs']).total_bounds)
        # Spatial filter avoids reading the entire global GeoPackage into memory.
        src = gpd.read_file(path, layer=layer, bbox=bbox, engine='pyogrio').to_crs(CRS)
        src = src[src.geometry.notna() & ~src.geometry.is_empty].copy()
        src.geometry = src.geometry.make_valid()
        clipped = gpd.clip(src, mask, keep_geom_type=False)
        # Keep only polygonal portions of intersections; dissolve to avoid double-counting.
        parts = [part for g in clipped.geometry for part in polygons(make_valid(g))]
        geom = union_all(parts)
        area = geom.area / 10000
        if a.preview:
            outside = gpd.clip(src, admin.difference(mask), keep_geom_type=False)
            missed = union_all([part for g in outside.geometry for part in polygons(make_valid(g))])
            print(f'{year}: referensi di dalam admin tetapi di luar AOI = {missed.area/10000:,.3f} ha')
            preview_geoms.append(missed)
        rows.append({'year':year,'reference_area_ha':round(area,3),'source':path.name,'layer':layer})
        print(f'{year}: {area:,.3f} ha (referensi GMW, bukan hasil Random Forest)')
        if not a.preview:
            frame = gpd.GeoDataFrame({'year':[year]*len(polygons(geom))},geometry=polygons(geom),crs=CRS).to_crs(4326)
            frame.to_file(out / f'mangrove_gresik_{year}.gpkg',layer='mangrove',driver='GPKG',index=False)
    if not a.preview:
        pd.DataFrame(rows).to_csv(out/'reference_area.csv',index=False)
    else:
        missed = union_all(preview_geoms)
        if not missed.is_empty:
            print('Periksa poligon referensi yang terlewat sebelum menetapkan AOI.')
            maps = ROOT / 'outputs/maps'; maps.mkdir(parents=True, exist_ok=True)
            gpd.GeoDataFrame({'note':['GMW outside candidate within admin']}, geometry=[missed], crs=CRS).to_crs(4326).to_file(maps/'reference_outside_candidate.geojson',driver='GeoJSON',index=False)
            print('Lokasi terlewat: outputs/maps/reference_outside_candidate.geojson')
        print('Preview saja: tidak ada file referensi final yang ditulis.')

if __name__ == '__main__':
    main()

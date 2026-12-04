"""Filter batas administratif Gresik; AOI pesisir masih perlu dibuat di QGIS."""
import argparse
import geopandas as gpd
from .common import ROOT

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input')
    parser.add_argument('--field', default='shapeName')
    args = parser.parse_args()
    g = gpd.read_file(args.input)
    if args.field not in g.columns:
        raise ValueError(f'Kolom nama tidak ada. Kolom: {list(g.columns)}')
    sel = g[g[args.field].astype(str).str.strip().str.casefold().isin(['gresik','kabupaten gresik'])]
    if len(sel) != 1 or sel.crs is None or not sel.is_valid.all():
        raise ValueError('Periksa nama, CRS, jumlah fitur dan validitas geometri di QGIS.')
    out = ROOT / 'data/processed/aoi'
    out.mkdir(parents=True, exist_ok=True)
    sel = sel.to_crs(4326)
    sel.to_file(out/'admin_gresik.geojson', driver='GeoJSON')
    sel[['geometry']].to_file(out/'admin_gresik.shp')
    print('Batas admin tersimpan. Delineasi AOI pesisir final secara terpisah.')

if __name__ == '__main__': main()

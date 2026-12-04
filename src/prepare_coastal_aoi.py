"""Delineasi awal AOI pesisir dari pendekatan batas daratan ADM2, tanpa QGIS.
Jalankan dari root repository: python -m src.prepare_coastal_aoi
"""
from pathlib import Path
import argparse
import geopandas as gpd
import matplotlib.pyplot as plt
from shapely import make_valid, union_all
from shapely.geometry import Polygon, MultiPolygon, GeometryCollection

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/processed/aoi'
CRS = 'EPSG:32749'


def polygons(g):
    if g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    if isinstance(g, (MultiPolygon, GeometryCollection)):
        return [p for part in g.geoms for p in polygons(part)]
    return []


def polygonal(g):
    return union_all(polygons(make_valid(g)))


def coastal_zone(admin, land, inland, offshore):
    # Union of neighbouring administrative land removes shared inland borders.
    coast_proxy = land.boundary
    inland_zone = admin.intersection(coast_proxy.buffer(inland))
    offshore_zone = admin.buffer(offshore).difference(land)
    return polygonal(inland_zone.union(offshore_zone))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inland-m', type=float, default=3000)
    p.add_argument('--offshore-m', type=float, default=1000)
    a = p.parse_args()
    if min(a.inland_m, a.offshore_m) <= 0:
        p.error('Lebar buffer harus positif.')
    admin = gpd.read_file(OUT / 'admin_gresik.geojson').to_crs(4326)
    x0, y0, x1, y1 = admin.total_bounds
    # Read full features within a generous window, not clipped fragments.
    pad = max(0.15, max(a.inland_m, a.offshore_m) / 100000 * 2)
    neighbours = gpd.read_file(ROOT / 'data/raw/boundaries/geoBoundaries-IDN-ADM2.geojson', bbox=(x0-pad,y0-pad,x1+pad,y1+pad))
    if neighbours.empty or neighbours.crs is None:
        raise ValueError('Batas administrasi sekitar Gresik tidak terbaca.')
    admin_m = polygonal(admin.to_crs(CRS).geometry.union_all())
    land_m = polygonal(neighbours.to_crs(CRS).geometry.make_valid().union_all().union(admin_m))
    zone = coastal_zone(admin_m, land_m, a.inland_m, a.offshore_m)
    if zone.is_empty or not zone.is_valid:
        raise ValueError('Kandidat AOI kosong atau tidak valid.')
    result = gpd.GeoDataFrame({'method':['ADM2_land_proxy'], 'inland_m':[a.inland_m], 'offshore_m':[a.offshore_m]}, geometry=[zone], crs=CRS).to_crs(4326)
    result.to_file(OUT / 'aoi_candidate.geojson', driver='GeoJSON', index=False)
    # Separate panels make the disconnected island/mainland easier to inspect.
    fig, axes = plt.subplots(1, 2, figsize=(12, 7))
    b = result.total_bounds
    for ax, title, ymin, ymax in [(axes[0],'Gresik daratan',b[1]-.02,-6.4),(axes[1],'Bawean dan pulau sekitar',-6.4,b[3]+.02)]:
        admin.plot(ax=ax, color='#e6e6e6', edgecolor='#555555', linewidth=.6)
        result.plot(ax=ax,color='#339966',alpha=.65,edgecolor='#12664b',linewidth=.4)
        ax.set(xlim=(b[0]-.02,b[2]+.02),ylim=(ymin,ymax),title=title,xlabel='Longitude',ylabel='Latitude')
        # Tighten empty sea space around the actual features in each panel.
        subset = result.clip((b[0]-.02,ymin,b[2]+.02,ymax))
        if not subset.empty:
            l,s,r,n = subset.total_bounds
            ax.set(xlim=(l-.02,r+.02),ylim=(s-.02,n+.02))
    fig.suptitle('Kandidat AOI pesisir — hijau: AOI; abu-abu: administrasi')
    fig.tight_layout()
    maps = ROOT / 'outputs/maps'; maps.mkdir(parents=True,exist_ok=True)
    fig.savefig(maps / 'aoi_candidate.png',dpi=160,bbox_inches='tight'); plt.close(fig)
    print(f'Kandidat AOI: {zone.area/10000:,.2f} ha; valid: {zone.is_valid}')
    print('Simpan: data/processed/aoi/aoi_candidate.geojson dan outputs/maps/aoi_candidate.png')
    print('BELUM FINAL: periksa coastline proxy, muara, batas tetangga, pulau, dan cakupan GMW seluruh tahun sebelum menyetujui AOI.')

if __name__ == '__main__':
    main()

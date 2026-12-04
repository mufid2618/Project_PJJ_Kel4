"""Perluas kandidat AOI di sekitar referensi historis terlewat, tanpa QGIS."""
from pathlib import Path
import argparse
import geopandas as gpd
import matplotlib.pyplot as plt
from shapely import make_valid, union_all
from shapely.geometry import Polygon, MultiPolygon, GeometryCollection

ROOT = Path(__file__).resolve().parents[1]
CRS = 'EPSG:32749'


def polygonal(g):
    g = make_valid(g)
    if isinstance(g, Polygon):
        return g
    if isinstance(g, (MultiPolygon, GeometryCollection)):
        return union_all([polygonal(p) for p in g.geoms])
    return Polygon()


def read_geom(path):
    frame = gpd.read_file(path)
    if frame.crs is None or frame.empty:
        raise ValueError(f'CRS tidak tersedia atau file kosong: {path}')
    geom = polygonal(frame.to_crs(CRS).geometry.make_valid().union_all())
    if geom.is_empty or not geom.is_valid:
        raise ValueError(f'Geometri tidak valid: {path}')
    return geom


def refine(candidate, admin, missed, padding):
    missed = polygonal(missed.intersection(admin).difference(candidate))
    if missed.is_empty:
        raise ValueError('Tidak ada poligon terlewat baru; periksa apakah file preview sesuai kandidat terakhir.')
    extension = polygonal(missed.buffer(padding).intersection(admin).difference(candidate))
    revised = polygonal(candidate.union(extension))
    if revised.is_empty or not revised.is_valid:
        raise ValueError('AOI revisi kosong/tidak valid.')
    return revised, extension, missed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--padding-m', type=float, default=500)
    a = p.parse_args()
    if not 0 < a.padding_m <= 2000:
        p.error('Padding lokal harus > 0 dan <= 2000 m.')
    aoi = ROOT / 'data/processed/aoi'
    maps = ROOT / 'outputs/maps'
    candidate_path = aoi / 'aoi_candidate.geojson'
    missed_path = maps / 'reference_outside_candidate.geojson'
    if missed_path.stat().st_mtime < candidate_path.stat().st_mtime:
        raise ValueError('Preview lebih lama daripada kandidat. Jalankan preview terbaru dulu.')
    candidate = read_geom(candidate_path)
    admin = read_geom(aoi / 'admin_gresik.geojson')
    missed = read_geom(missed_path)
    revised, extension, missed = refine(candidate, admin, missed, a.padding_m)
    def frame(g, **props):
        return gpd.GeoDataFrame(props, geometry=[g], crs=CRS)
    frame(revised, method=['ADM2_proxy_plus_local_GMW_buffer'], padding_m=[a.padding_m]).to_crs(4326).to_file(aoi / 'aoi_revised.geojson', driver='GeoJSON', index=False)
    frame(extension, padding_m=[a.padding_m]).to_crs(4326).to_file(maps / 'aoi_extension.geojson', driver='GeoJSON', index=False)
    fig, axes = plt.subplots(1, 2, figsize=(12, 7))
    for ax in axes:
        frame(admin).plot(ax=ax,color='#dddddd',edgecolor='#555555',linewidth=.5)
        frame(candidate).plot(ax=ax,color='#76b89a',edgecolor='#39785d',linewidth=.5)
        frame(extension).plot(ax=ax,color='#f0bc60',edgecolor='#a36818',linewidth=.5)
        frame(missed).plot(ax=ax,color='#b93838',linewidth=.3)
        ax.set_aspect('equal'); ax.set_xlabel('Easting (m)'); ax.set_ylabel('Northing (m)')
        ax.ticklabel_format(style='plain',useOffset=False)
    # Focus on the mainland, then on missed polygons and their surroundings.
    bounds = frame(revised).to_crs(4326).clip((110,-8,115,-6.4)).to_crs(CRS).total_bounds
    if all(map(lambda x: x == x, bounds)):
        x0,y0,x1,y1 = bounds; axes[0].set(xlim=(x0-1000,x1+1000),ylim=(y0-1000,y1+1000))
    x0,y0,x1,y1 = extension.bounds
    axes[1].set(xlim=(x0-1000,x1+1000),ylim=(y0-1000,y1+1000))
    axes[0].set_title('Gresik daratan'); axes[1].set_title('Detail penyesuaian lokal')
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color='#dddddd',label='Administrasi'),Patch(color='#76b89a',label='AOI awal'),Patch(color='#f0bc60',label='Perluasan'),Patch(color='#b93838',label='Referensi terlewat')],loc='lower center',ncol=2)
    fig.tight_layout(rect=(0,.10,1,1)); fig.savefig(maps/'aoi_revised.png',dpi=160,bbox_inches='tight'); plt.close(fig)
    print(f'Referensi terlewat (gabungan): {missed.area/10000:,.3f} ha')
    print(f'Luas tambahan: {extension.area/10000:,.3f} ha')
    print(f'Kandidat revisi: {revised.area/10000:,.3f} ha; valid: {revised.is_valid}')
    print(f'Sisa poligon terlewat setelah perluasan: {missed.difference(revised).area/10000:,.6f} ha')
    print('Simpan: data/processed/aoi/aoi_revised.geojson; outputs/maps/aoi_revised.png; outputs/maps/aoi_extension.geojson')
    print('BELUM FINAL: cek preview semua tahun, citra muara dan area batas sebelum mengunci AOI.')

if __name__ == '__main__':
    main()

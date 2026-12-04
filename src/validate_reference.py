
from pathlib import Path
import geopandas as gpd
import pandas as pd

BASE = Path("data/processed")
CRS = "EPSG:32749"

# Membaca batas wilayah
admin = gpd.read_file(
    BASE / "aoi/admin_gresik.geojson"
).to_crs(CRS).geometry.union_all()

aoi = gpd.read_file(
    BASE / "aoi/aoi.geojson"
).to_crs(CRS).geometry.union_all()

expected = pd.read_csv(
    BASE / "reference/reference_area.csv"
).set_index("year")

results = []

print("=" * 70)
print("VALIDASI DATA REFERENSI MANGROVE GRESIK")
print("=" * 70)

for year in range(2019, 2026):
    path = BASE / f"reference/mangrove_gresik_{year}.gpkg"
    gdf = gpd.read_file(path).to_crs(CRS)

    valid = bool(gdf.is_valid.all())
    empty = bool(gdf.is_empty.any() or gdf.geometry.isna().any())
    
    if not valid or empty or len(gdf) == 0:
        raise ValueError(f"Geometri bermasalah pada tahun {year}")

    geom = gdf.geometry.union_all()

    total_ha = geom.area / 10000
    inside_admin_ha = geom.intersection(admin).area / 10000
    outside_admin_ha = geom.difference(admin).area / 10000
    outside_aoi_ha = geom.difference(aoi).area / 10000

    expected_ha = float(expected.loc[year, "reference_area_ha"])
    difference_ha = abs(total_ha - expected_ha)

    passed = outside_aoi_ha <= 0.01 and difference_ha <= 0.01

    results.append({
        "year": year,
        "features": len(gdf),
        "geometry_valid": valid,
        "total_ha": round(total_ha, 3),
        "inside_admin_ha": round(inside_admin_ha, 3),
        "outside_admin_ha": round(outside_admin_ha, 3),
        "outside_aoi_ha": round(outside_aoi_ha, 6),
        "difference_ha": round(difference_ha, 6),
        "passed": passed
    })

    print(f"\nTahun {year}")
    print(f"Jumlah fitur       : {len(gdf)}")
    print(f"Geometri valid     : {valid}")
    print(f"Total luas         : {total_ha:,.3f} ha")
    print(f"Dalam administrasi : {inside_admin_ha:,.3f} ha")
    print(f"Luar administrasi  : {outside_admin_ha:,.3f} ha")
    print(f"Luar AOI           : {outside_aoi_ha:.6f} ha")
    print(f"Selisih luas CSV   : {difference_ha:.6f} ha")
    print(f"Status             : {'PASS' if passed else 'FAIL'}")

df = pd.DataFrame(results)

output = BASE / "reference/reference_validation.csv"
df.to_csv(output, index=False)

print("\n" + "=" * 70)
print("Hasil validasi:", output)

if df["passed"].all():
    print("SEMUA DATA LULUS VALIDASI")
else:
    raise SystemExit("PERIKSA KEMBALI DATA YANG TIDAK LULUS")


import os
import ee
import json
from dotenv import load_dotenv

# Membaca konfigurasi .env
load_dotenv()
project_id = os.getenv("EE_PROJECT")

# Inisialisasi Google Earth Engine
ee.Initialize(project=project_id)

print("Google Earth Engine terhubung")
print("Project ID:", project_id)

# Membaca AOI final Gresik
with open("data/processed/aoi/aoi.geojson", "r") as f:
    geojson = json.load(f)

aoi = ee.FeatureCollection(geojson).geometry()

area_ha = aoi.area(
    maxError=1,
    proj=ee.Projection("EPSG:32749")
).getInfo() / 10000

print(f"Luas AOI UTM: {area_ha:,.3f} ha")

# Pemeriksaan ketersediaan Sentinel-2
print("\nKETERSEDIAAN CITRA SENTINEL-2")
print("=" * 45)

for year in range(2019, 2026):

    collection = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate(f"{year}-05-01", f"{year}-11-01")
    )

    count = collection.size().getInfo()

    print(f"{year}: {count} citra")

print("=" * 45)
print("Pengujian selesai.")

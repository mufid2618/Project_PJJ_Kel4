
import folium
import geopandas as gpd
from pathlib import Path

aoi = gpd.read_file(
    "data/processed/aoi/aoi_revised.geojson"
).to_crs(4326)

admin = gpd.read_file(
    "data/processed/aoi/admin_gresik.geojson"
).to_crs(4326)

m = folium.Map(
    location=[-6.5, 112.6],
    zoom_start=9
)

folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri World Imagery",
    name="Citra Satelit"
).add_to(m)

folium.GeoJson(
    admin,
    name="Batas Administrasi",
    style_function=lambda x: {
        "color": "yellow",
        "weight": 2,
        "fillOpacity": 0
    }
).add_to(m)

folium.GeoJson(
    aoi,
    name="AOI Revisi",
    style_function=lambda x: {
        "color": "#00ff88",
        "weight": 2,
        "fillOpacity": 0.15
    }
).add_to(m)

folium.LayerControl().add_to(m)

xmin, ymin, xmax, ymax = aoi.total_bounds
m.fit_bounds([[ymin, xmin], [ymax, xmax]])

output = Path("outputs/maps/aoi_interactive.html")
output.parent.mkdir(parents=True, exist_ok=True)

m.save(str(output))
print("Peta tersimpan:", output)

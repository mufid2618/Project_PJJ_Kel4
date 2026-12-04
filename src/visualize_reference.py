
from pathlib import Path
import geopandas as gpd
import folium

base = Path("data/processed")

admin = gpd.read_file(
    base / "aoi/admin_gresik.geojson"
).to_crs(4326)

aoi = gpd.read_file(
    base / "aoi/aoi.geojson"
).to_crs(4326)

m = folium.Map(location=[-6.5, 112.6], zoom_start=9)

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
    name="Batas AOI",
    style_function=lambda x: {
        "color": "cyan",
        "weight": 2,
        "fillOpacity": 0
    }
).add_to(m)

for year in [2019, 2025]:
    ref = gpd.read_file(
        base / f"reference/mangrove_gresik_{year}.gpkg"
    ).to_crs(4326)

    inside = gpd.clip(ref, admin)

    outside = gpd.overlay(
        ref, admin[["geometry"]],
        how="difference"
    )

    for data, label, color in [
        (inside, "Dalam administrasi", "#00ff44"),
        (outside, "Luar administrasi", "#ff3333")
    ]:
        if not data.empty:
            folium.GeoJson(
                data,
                name=f"{label} {year}",
                show=(year == 2025),
                style_function=lambda x, c=color: {
                    "color": c,
                    "fillColor": c,
                    "weight": 1,
                    "fillOpacity": 0.7
                }
            ).add_to(m)

folium.LayerControl().add_to(m)

xmin, ymin, xmax, ymax = aoi.total_bounds
m.fit_bounds([[ymin, xmin], [ymax, xmax]])

output = Path("outputs/maps/reference_interactive.html")
output.parent.mkdir(parents=True, exist_ok=True)

m.save(str(output))
print("Peta tersimpan:", output)

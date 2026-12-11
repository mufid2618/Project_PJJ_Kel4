# Arsitektur sistem dan alur data

## 1. Pipeline ilmiah dan WebGIS

```mermaid
flowchart TD
 A[ADM2 dan GMW] --> B[AOI tetap dan grid 20 m]
 B --> C[Sentinel-2 V2: masking dan komposit]
 B --> D[Sampling blok 1 km]
 C --> E[NDVI dan EVI]
 D --> F[RF S0 dan S1]
 E --> F
 F --> G[Lock S1 dan test referensi]
 G --> H[Ekspor dan QA S1]
 H --> I[Audit spasial Bawean]
 J[SRTM elevasi dan slope] --> K[RF S2]
 I --> K
 E --> K
 D --> K
 K --> L[Validation dan QA S2]
 H --> M[Analisis lokal S1]
 L --> N[Analisis lokal S2]
 M --> O[Exporter pro]
 N --> P[Exporter pro_s2]
 O --> Q[Paket data siap pakai]
 P --> Q
 Q --> R[React TypeScript Leaflet]
```

## 2. Lapisan tanggung jawab

| Lapisan | Teknologi | Keluaran |
| --- | --- | --- |
| Komputasi cloud | GEE, Sentinel-2, SRTM, Smile RF | GeoTIFF melalui Drive |
| Analisis ilmiah lokal | Python, GeoPandas, Rasterio, NumPy, Matplotlib | Luas, indeks, perubahan, QA, tabel dan peta |
| Publikasi data | Exporter Python | JSON, CSV, GeoJSON, PNG dalam `pro/` dan `pro_s2/` |
| Presentasi | React 18, TypeScript, Vite, Leaflet | Peta interaktif, statistik, unduhan |

GEE tidak diakses browser. Exporter dijalankan pemilik hasil, tidak oleh pengguna demo. WebGIS menggunakan fetch berkas lokal lewat server Vite; basemap online memerlukan jaringan. Tidak ada backend analisis, database, login, atau kredensial GEE di frontend. Overlay EPSG:3857 untuk display saja; luas dihitung dari grid analitis EPSG:32749. S2 default, S1 original pembanding; S1 matched hanya untuk perbandingan eksperimen. Lihat [DATA](DATA.md) dan [A6](PROGRESS_A6.md).

# Dataset dan kontrak

| Data | Sumber | Format/kegunaan |
|---|---|---|
| Batas Gresik | [geoBoundaries ADM2 Indonesia](https://www.geoboundaries.org/api/current/gbOpen/IDN/ADM2/) | JSON metadata berisi `gjDownloadURL` / `staticDownloadLink`; unduh GeoJSON atau ZIP SHP, filter Gresik |
| Alternatif batas | [FAO GAUL 2025 L2](https://developers.google.com/earth-engine/datasets/catalog/FAO_GAUL_2025_level2) | FeatureCollection `FAO/GAUL/2025/level2`; cek lisensi sebelum distribusi |
| GMW | [v4.1.12, DOI 10.5281/zenodo.21346457](https://zenodo.org/records/21346457) | GPKG tahunan 1985–2025; 2019–2025 sudah diunduh dan dipotong lokal |
| S2 | [SR Harmonized](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) | `COPERNICUS/S2_SR_HARMONIZED`, citra utama |
| Cloud mask | [Cloud Score+](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_CLOUD_SCORE_PLUS_V1_S2_HARMONIZED) | `GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED` |

## Data yang tersedia per 10 Desember 2026
- Raw lokal (tidak dilacak Git): `data/raw/boundaries/geoBoundaries-IDN-ADM2.geojson`, `data/raw/mangrove/mangrove_YYYY.gpkg` untuk 2019–2025.
- `data/processed/aoi/`: `admin_gresik.geojson` dan shapefile lengkap; kandidat, revisi dan `aoi.geojson` final berikut shapefile. AOI final 69.530,930 ha, EPSG:4326 untuk vektor, EPSG:32749 untuk luas.
- `data/processed/reference/`: `mangrove_gresik_YYYY.gpkg` (layer `mangrove`), `reference_area.csv`, `reference_validation.csv`; semua tahun PASS, geometri valid dan 0 ha di luar AOI.
- `outputs/maps/`: `aoi_candidate.png`, `aoi_revised.png`, `aoi_extension.geojson`, `aoi_interactive.html`, `reference_interactive.html`.
- GEE Sentinel-2 SR: 801 granule mentah (lihat PROGRESS), belum lolos cloud masking atau QA. Sampel, komposit tervalidasi, hasil RF dan output analisis masih belum tersedia sebagai hasil penelitian.

AOI disusun dengan Python dari batas daratan ADM2 sebagai proxy garis pantai dan buffer 5 km/1 km; perluasan lokal 500 m memakai gabungan referensi GMW terlewat dalam admin untuk 2019–2025. AOI tetap bukan batas administrasi resmi atau batas mangrove satu tahun. Sebagian referensi berada di luar admin; laporkan lingkup AOI dan admin terpisah. Penggunaan GMW untuk penyesuaian AOI dan label membatasi independensi evaluasi; GMW bukan hasil RF atau ground truth lapangan. Jangan upload dataset global/credential ke Git. Lengkapi `data/metadata/sources.csv` dengan versi, tanggal akses, lisensi dan sumber aktual yang diverifikasi (belum lengkap).

## Kontrak input
- `data/processed/aoi/aoi.geojson`: FeatureCollection polygon/multipolygon, EPSG:4326 lon,lat. Pilot temporal memakai AOI final pada 2019/2022/2025; tidak membutuhkan `pilot.geojson`.
- `data/processed/samples/{train,val,test}.geojson`: FeatureCollection Point, EPSG:4326. Properties: `sample_id` unik, `year` integer, `class_id` 0/1, `block_id` string `floor(easting/1000):floor(northing/1000)` (grid 1 km tetap EPSG:32749), `source` string bertanggal, `confidence` string, `split` train/val/test. Jangan menyimpan data test di branch model sebelum lock; distribusikan privat atau lokal. `check_samples` verifikasi blok, label, duplikasi, coverage kelas per tahun; tim tetap cek posisi/tanggal secara manual. Untuk mempermudah, gunakan `python -m src.split_samples path/to/labeled_points.geojson --years 2019 2022 2025` (dari satu GeoJSON berlabel tanpa block_id/split). Hash seed:blok memberi split konsisten lintas tahun; jalankan sebelum lock, lalu cek distribusi dan independensi. Setelah label seluruh tahun lengkap, jalankan tanpa --years. Jangan mengulang split setelah melihat metrik test.
- `config/project.json`: satu konfigurasi yang disetujui; tahun, musim, CRS/transform, model. `EE_PROJECT` di `.env` lokal.

## Kontrak output
`outputs/rasters/annual_YYYY.tif` float32 GeoTIFF, 4 band (class, NDVI, EVI, valid_count), EPSG:32749, transform dan extent sama semua tahun, NoData -9999. Class 0/1. Valid_count pada raster ini hanya untuk piksel yang lolos mask bersama; QA sebelum mask dicatat terpisah. GEE batch export harus selesai, file diunduh manual. `change_2019_2025.tif` kode 0 stable non, 1 gain, 2 loss, 3 stable mangrove, -9999 NoData. AOI raster mask menggunakan geometri final. Jangan isi missing tahun dengan 0.

`outputs/tables/annual.csv`: year, valid_ha, mangrove_ha, coverage_pct, ndvi_mean, evi_mean. `change.json`: start_year,end_year,comparable_ha,gain_ha,loss_ha,stable_mangrove_ha,stable_non_ha,net_ha,stable_ndvi_delta,stable_evi_delta. `metrics_YYYY.json`: year, n_requested,n_valid,confusion_matrix (baris aktual, kolom prediksi [0,1]), overall_accuracy,kappa,macro_f1,mangrove_precision,mangrove_recall,mangrove_f1. `experiments_YYYY.json` untuk validation, `model_spec.json` hasil lock. `qa.csv` catatan QA manual/scene/coverage. Jangan campur hasil beda run; arsipkan folder outputs dan config sebelum mengulang.

## Kontrak web
`web/public/data/manifest.json` berisi `schema_version:1`, `run_id`, `status:"results"`, `aoi:"aoi.geojson"`, `annual` list row annual.csv, `change` object, `metrics` array, `layers` array (id, year atau null, kind, url relatif terhadap data/, bounds [[south,west],[north,east]]). PNG overlay transparan direproject EPSG:3857 dengan nearest (kategori) dan bilinear (indeks), koordinat bounds WGS84. URL relatif. Manifest tidak dibuat sampai data nyata tersedia. A6 dapat membuat fixture terpisah tetapi tidak digunakan default.

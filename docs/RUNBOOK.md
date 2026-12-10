# Runbook (dari root repository)

1. Setup README, aktifkan GEE noncommercial, isi `.env`, `earthengine authenticate` (atau `python -c "import ee; ee.Authenticate()"`). Tidak perlu service account untuk penelitian lokal.
2. AOI dan referensi sudah tersedia di Git. Untuk melanjutkan, tidak perlu unduh raw atau mengulang delineasi. Verifikasi dari root:
   ```powershell
   python -m src.validate_reference
   python -m src.test_gee
   ```
   Target: semua referensi PASS, luas 69,530.930 ha, 801 granule S2 awal. Untuk reproduksi dari raw, lihat bagian khusus di bawah.
3. `python -m src.pipeline check --years 2019 2022 2025` untuk scene/coverage awal; lihat RGB/false color dengan GEE atau Python (Rasterio/Matplotlib); `check --years 2019 2020 2021 2022 2023 2024 2025`. Isi QA. Untuk inspeksi komposit tanpa label: `python -m src.pipeline preview --years 2019 2022 2025` (Drive GeoTIFF RGB/NIR/NDVI/EVI/valid_count).
4. Buat label menurut DATA dengan Python/GeoPandas dan interpretasi visual GEE/Folium. Opsional `python -m src.split_samples path/to/labeled_points.geojson --years 2019 2022 2025` untuk split awal; setelah seluruh label tahun lengkap, jalankan tanpa --years. `python -m src.check_samples` (A3 saja sebelum model lock). Freeze train/val semua tahun sebelum experiment karena hash input digunakan untuk lock. Pastikan split tidak bocor dan semua tahun cukup data. Model memakai train/val saja.
5. `python -m src.pipeline experiment --years 2019 2022 2025`. Review `outputs/tables/experiments_YYYY.json`. `python -m src.pipeline lock` mengunci fitur dari rata-rata macro F1 val, bukan test. A3 review sebelum lock. Jangan hapus lock untuk tuning test.
6. `python -m src.pipeline export --years 2019 2022 2025`, lanjut `--years 2020 2021 2023 2024`. Cek task ID/status di Earth Engine Task Manager. Unduh dari folder Drive `PJJ_Kel4` ke `outputs/rasters/annual_YYYY.tif`. Jika multi-tile, mosaic dengan Rasterio/GDAL mempertahankan grid. Jangan jalankan analyze sebelum file tersedia.
7. A3: `python -m src.pipeline evaluate --years 2019 2020 2021 2022 2023 2024 2025` hanya setelah lock. Periksa `metrics_YYYY.json` dan laporan mask. Jangan gunakan test untuk pemilihan model.
8. `python -m src.analyze` memerlukan 7 raster dan AOI; `python -m src.export_web` membuat artefak web. Jika scope berubah, ubah config dengan persetujuan dan pastikan endpoint tetap ada; jangan mengisi hasil missing. Buat peta final dengan Python (Rasterio/GeoPandas/Matplotlib), cek luas dan warna.
9. `cd web`, `npm install`, `npm run dev`, `npm run build`. Data publik lokal dibuat dari hasil nyata, bukan fixture. Backup manifest + PNG + CSV + hasil penelitian dan catat versi.

`src.test_gee` sudah berhasil dijalankan dengan akun pelaksana. `pipeline check`, `preview`, eksperimen, ekspor dan evaluasi belum terverifikasi sebagai hasil penelitian. Jika task gagal, cek akses, label, scene count, quota dan AOI. Hentikan jika QA rendah, kelas hilang atau grid berbeda; jangan abaikan error. `python -m pytest -q` menguji logika offline, bukan akurasi model aktual.

## Reproduksi AOI dan referensi dari raw (opsional, bukan tahap berikutnya)
Unduh sumber sesuai DATA, ekstrak GPKG 2019–2025 ke `data/raw/mangrove/mangrove_YYYY.gpkg`. Simpan GeoJSON ADM2 pada path berikut. Jalankan di salinan kerja/backup bila ingin mereproduksi, karena beberapa output akan ditulis ulang.

```powershell
python -m src.prepare_aoi data/raw/boundaries/geoBoundaries-IDN-ADM2.geojson
python -m src.prepare_coastal_aoi --inland-m 5000 --offshore-m 1000
python -m src.prepare_reference --aoi data/processed/aoi/aoi_candidate.geojson --preview
python -m src.refine_coastal_aoi --padding-m 500
python -m src.prepare_reference --aoi data/processed/aoi/aoi_revised.geojson --preview
python -m src.visualize_aoi
```

Periksa geometri/peta dan preview semua tahun sebelum mengunci AOI. Hasil aktual: kandidat 68.900,83 ha, gabungan referensi terlewat di dalam admin 35,643 ha, tambahan 630,102 ha, AOI revisi 69.530,930 ha. Preview revisi: 0 ha referensi terlewat di dalam admin untuk semua tahun. Setelah verifikasi:

```powershell
Copy-Item data/processed/aoi/aoi_revised.geojson data/processed/aoi/aoi.geojson
python -c "import geopandas as gpd; gpd.read_file('data/processed/aoi/aoi.geojson')[['geometry']].to_file('data/processed/aoi/aoi.shp')"
python -m src.prepare_reference --aoi data/processed/aoi/aoi.geojson
python -m src.validate_reference
python -m src.visualize_reference
python -m src.test_gee
```

Jangan mengubah AOI setelah mulai eksperimen tanpa mencatat keputusan dan mengulang output yang terdampak. Peta Folium memakai basemap online opsional; geometri lokal tetap tersedia. File preview terlewat merupakan artefak sementara yang dapat tertinggal setelah preview nol; jangan gunakan untuk refinement ulang.

## Tahap aktif A2 — pilot preprocessing
```powershell
python -m src.pipeline check --years 2019 2022 2025
```
Periksa output/coverage dan kesalahan sebelum `preview`. Jangan langsung mengekspor tujuh tahun sebelum QA pilot. Parameter konfigurasi awal tidak otomatis berarti lolos QA.

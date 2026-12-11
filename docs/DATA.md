# Dataset, metadata dan kontrak data

## 1. Sumber yang digunakan

| Dataset | Fungsi | Sumber |
| --- | --- | --- |
| geoBoundaries ADM2 Indonesia | Proxy batas Gresik | [API geoBoundaries](https://www.geoboundaries.org/api/current/gbOpen/IDN/ADM2/) |
| GMW v4.1.12 (2019–2025) | Referensi AOI, label, dan agreement | [Zenodo DOI](https://doi.org/10.5281/zenodo.21346457) |
| Sentinel-2 SR Harmonized | Reflektansi 6 band dan indeks | [GEE catalog](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) |
| Cloud Score+ | Mask kualitas | [GEE catalog](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_CLOUD_SCORE_PLUS_V1_S2_HARMONIZED) |
| SRTM DEM | Elevasi/slope S2 | [GEE catalog](https://developers.google.com/earth-engine/datasets/catalog/USGS_SRTMGL1_003) |

[Register metadata](../data/metadata/sources.csv) diisi berdasarkan sumber yang tercatat di repo. Tanggal akses dan lisensi yang belum dibuktikan sengaja ditandai belum diverifikasi; bukan klaim lisensi baru. FAO GAUL pernah menjadi alternatif, bukan input aktual. Sumber foto/basemap dibedakan dari data ilmiah.

## 2. Input dan penyimpanan

| Path | Isi | Distribusi |
| --- | --- | --- |
| `data/raw/boundaries/geoBoundaries-IDN-ADM2.geojson` | ADM2 global | Lokal/backup |
| `data/raw/mangrove/mangrove_YYYY.gpkg` | GMW mentah | Lokal/backup |
| `data/processed/aoi/aoi.geojson` | AOI tetap, EPSG:4326 | Git |
| `data/processed/reference/mangrove_gresik_YYYY.gpkg` | GMW terpotong, layer mangrove | Git |
| `data/processed/samples/train.geojson`, `val.geojson` | Sampel final | Git |
| `data/processed/samples/test.geojson`, `draft/` | Test privat dan proses labeling | Lokal/backup privat |
| `config/project.json` | Parameter gresik-v2 | Git, terkunci |

Sampel berupa titik EPSG:4326; `sample_id`, `year`, `class_id` (0 non-mangrove, 1 mangrove), `block_id`, `source`, `confidence`, `split`. Blok 1 km EPSG:32749 memakai floor easting/northing; split konsisten lintas tahun. Jangan mengubah dataset final atau AOI terkunci. Rincian [A1](PROGRESS_A1.md), [A3](PROGRESS_A3.md).

## 3. Kontrak raster

Semua raster analitis menggunakan grid 20 m EPSG:32749, transform `[20,0,0,0,-20,10000000]`. Luas piksel 0,04 ha. Luas AOI vektor 69.530,930 ha, raster pusat piksel 69.531,12 ha.

| Raster | Band/kode | Penyimpanan |
| --- | --- | --- |
| `outputs/preview/preview_YYYY.tif` | B4, B3, B2, B8, NDVI, EVI, valid_count | Lokal |
| `outputs/rasters/annual_YYYY.tif` | class, NDVI, EVI, valid_count | S1 lokal, float32 |
| `outputs/experiments/s2_topography/rasters/s2_pilot_YYYY.tif` | class_s1_matched, class_s2, elevation_m, slope_deg, NDVI, EVI, valid_count | S2 ekspor lokal, float32 |
| `.../final_analysis/rasters/annual_YYYY.tif` | class, NDVI, EVI, valid_count | S2 analitis lokal, float32 |
| `change_2019_2025.tif` | 0 stable non, 1 gain, 2 loss, 3 stable mangrove | Lokal, masing-masing model |
| `reference_overlap/rf_gmw_YYYY.tif` | 0 neither, 1 RF-only, 2 GMW-only, 3 both | Lokal, masing-masing model |

NoData -9999 pada raster normalisasi. NaN seluruh band pada ekspor asli ditangani sesuai QA, bukan dikonversi menjadi kelas 0. Analisis memakai mask AOI dan support valid. Model S1 original tidak ditimpa oleh S2. Raster mentah dan artefak ekspor dipertahankan.

## 4. Kontrak statistik dan evaluasi

S1: `outputs/tables/`; S2: `outputs/experiments/s2_topography/final_analysis/tables/`. `annual.csv` memuat year, valid_ha, mangrove_ha, coverage_pct, ndvi_mean, evi_mean; `annual_common_valid.csv` memakai support tujuh tahun; `change.json` memakai support endpoint dan gain/loss/stable/net/delta indeks. `change_pairs.csv` support per pasangan. `rf_gmw_overlap.csv` memuat kesesuaian peta; bukan akurasi independen. `metrics_YYYY.json` S1 adalah test referensi; confusion matrix aktual baris, prediksi kolom [0,1]. `validation_YYYY.json` S2 dan `validation_comparison.csv` merupakan validation eksploratif, bukan test. Manifest dan checksum untuk konsistensi. Lihat [RESULTS](RESULTS.md).

## 5. Kontrak WebGIS

`web/public/data/pro/` (S1), `web/public/data/pro_s2/` (S2) masing-masing memuat `manifest.json`, `aoi.geojson`, overlay PNG regional dengan bounds WGS84, tabel dan unduhan yang tersedia. Manifest schema_version 1, status results, annual, change, metrics, layers; paket S2 juga mencatat model/evaluation. File dimuat relatif terhadap paket yang dipilih. Kedua folder di-ignore Git, didistribusikan melalui [Google Drive](https://drive.google.com/drive/folders/12gVDrZVyTuQtTMJmfCj220JJIb5afRGe?usp=sharing). Jangan hanya menyalin manifest. Basemap Esri/OSM bukan hasil penginderaan jauh penelitian.

## 6. Backup dan batas penggunaan

Simpan raster, test privat, task JSON, manifest, tabel dan konfigurasi di backup berakses terbatas. Jangan distribusikan credential. Data WebGIS siap pakai tidak cukup untuk mereproduksi eksperimen. Lihat [FINAL_RUNBOOK](FINAL_RUNBOOK.md).

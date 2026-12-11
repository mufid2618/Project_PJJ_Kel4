# A2 — Preprocessing Sentinel-2 dan indeks vegetasi

**PIC:** Tanti Eka Lestari. **Status:** tujuh raster V2 lolos QA numerik.

## 1. Metode dan konfigurasi final

AOI tetap 69530.930 ha, UTM 49S (EPSG:32749), mencakup pesisir Gresik daratan dan Bawean. Dataset COPERNICUS/S2_SR_HARMONIZED, periode 1 Mei inklusif hingga 1 November eksklusif tiap tahun 2019–2025; komposit median, scaling reflektansi 0.0001, grid 20 m, Cloud Score+ `cs_cdf >= 0.60`, masking SCL dan tepi citra, minimum tiga observasi valid. Band B2/B3/B4/B8/B11/B12 dan indeks NDVI/EVI. NoData -9999; penyebut EVI dimask dengan `abs(denominator) > 0.20`; mask bersama untuk fitur. Parameter 0.20 merupakan keputusan QA empiris, bukan standar universal EVI.

### Uji sensitivitas dan perbaikan EVI

- Tahun 2022: penurunan threshold Cloud Score+ dari 0.60 ke 0.55 hanya meningkatkan coverage AOI 86.8882% ke 87.0610%, Bawean 69.4831% ke 69.8876%, GMW 95.5243% ke 95.7202%. Threshold 0.60 dipertahankan.
- Pada raster pilot V1 (2019, 2022, 2025), 5379 piksel berada di luar rentang inspeksi EVI [-1, 2]. Masking absolut penyebut 0.20 menurunkannya menjadi 110 pada ekspor V2 aktual (97.96%), tanpa menurunkan coverage GMW pada tiga tahun pilot. Rentang tersebut bukan batas matematis EVI.
- Seluruh tujuh raster V2 berhasil diekspor dan diperiksa secara lokal. Ekspor awal 2020 mengalami keterlambatan; raster 2020 akhirnya tersedia dan lolos QA. Arsip V1 dan tabel diagnosis disimpan lokal.

### Hasil QA raster lokal

| Tahun | Granule S2 | Coverage AOI (%) | Coverage GMW (%) | GMW invalid (ha) | EVI di luar rentang inspeksi |
|---|---:|---:|---:|---:|---:|
| 2019 | 110 | 99.7356 | 100.0000 | 0.00 | 60 |
| 2020 | 112 | 99.1867 | 100.0000 | 0.00 | 11 |
| 2021 | 111 | 99.3395 | 100.0000 | 0.00 | 11 |
| 2022 | 111 | 86.8393 | 95.5044 | 140.92 | 24 |
| 2023 | 110 | 97.3666 | 100.0000 | 0.00 | 17 |
| 2024 | 111 | 95.7681 | 99.9896 | 0.36 | 46 |
| 2025 | 136 | 91.4225 | 99.2189 | 29.68 | 26 |

Rata-rata coverage AOI 95.6655%, GMW 99.2447%. Total 11640522 piksel-tahun valid, 195 di luar rentang inspeksi EVI (0.001675%). Seluruh raster 2020 × 8314 piksel, grid konsisten, nol pelanggaran observasi minimum, integer observasi dan NDVI [-1,1]. NoData tidak boleh ditafsirkan sebagai non-mangrove atau kehilangan mangrove. Coverage raster GMW bukan akurasi klasifikasi. Coverage GEE dari reduksi mask adalah estimasi terpisah dari QA raster lokal.

Bukti: `outputs/tables/preprocessing_qa_2019_2020_2021_2022_2023_2024_2025.csv`, `qa_v2.csv`, `sensitivity_2022.csv`, `evi_diagnostic_2019_2022_2025.csv`, `outputs/maps/preprocessing/`, catatan task ekspor dan terminal pengguna. Inspeksi visual semua peta dan metadata sumber belum dikonfirmasi selesai.

## Serah terima

Komposit dan mask bersama menjadi input A3/A4. Bukti: [QA seluruh tahun](../outputs/tables/preprocessing_qa_2019_2020_2021_2022_2023_2024_2025.csv), [uji sensitivitas](../outputs/tables/sensitivity_2022.csv), [diagnostik EVI](../outputs/tables/evi_diagnostic_2019_2022_2025.csv). Raster preview disimpan lokal. Lanjut ke [A3](PROGRESS_A3.md).

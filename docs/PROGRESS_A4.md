# A4 — Random Forest, evaluasi dan QA

PIC Zaka Ahmad Ghofari. Status teknis S1 dan S2 selesai; S2 tidak memiliki test independen.

## Baseline terkunci S1 (gresik-v2)

RF Smile GEE, 100 trees, seed 42; satu model dilatih per tahun. S0: B2/B3/B4/B8/B11/B12. S1: S0 + NDVI/EVI. Kedua skenario memakai preprocessing serta split spasial sama. Model dipilih berdasarkan rata-rata macro F1 validation tiga tahun pilot.

| Tahun | S0 macro F1 | S1 macro F1 |
|---|---:|---:|
| 2019 | 0.959116 | 0.959116 |
| 2022 | 0.939443 | 0.951632 |
| 2025 | 0.917447 | 0.958723 |
| Mean | 0.938668 | 0.956490 |

`outputs/models/model_spec.json` mengunci S1 dan signature config, AOI, train, val, preprocess.py dan model.py. Jangan ubah input atau hapus lock. Dataset final 2.028 train, 670 validation, 678 test. Test berbasis label GMW pada blok terpisah, bukan ground truth independen lapangan.

## Test S1

Confusion matrix: baris referensi [0,1], kolom prediksi [0,1].

| Tahun | n | TN | FP | FN | TP | OA (%) | Macro F1 (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2019 | 100 | 47 | 3 | 5 | 45 | 92.00 | 92.00 |
| 2020 | 100 | 46 | 4 | 3 | 47 | 93.00 | 93.00 |
| 2021 | 100 | 49 | 1 | 1 | 49 | 98.00 | 98.00 |
| 2022 | 86 | 40 | 0 | 2 | 44 | 97.67 | 97.67 |
| 2023 | 99 | 48 | 1 | 4 | 46 | 94.95 | 94.95 |
| 2024 | 98 | 48 | 0 | 2 | 48 | 97.96 | 97.96 |
| 2025 | 95 | 44 | 1 | 2 | 48 | 96.84 | 96.84 |

Gabungan TN=322, FP=10, FN=19, TP=327; OA 649/678=95,72%. Ini agreement sampel referensi, bukan estimasi berbobot luas. Bukti `outputs/tables/metrics_YYYY.json`, `experiments_YYYY.json`.

## Ekspor dan QA

Ketujuh GeoTIFF tersedia. Ekspor awal 2019 dibatalkan dan diulang. Metadata NoData -9999, tetapi NaN ditemukan pada piksel tidak valid seluruh band. Diagnostik menunjukkan tidak ada Infinity, kelas finite invalid, partial NoData atau mismatch mask preview V2. `normalize_annual_nodata.py` mengganti 60.193.152 nilai NaN per raster (empat band), mempertahankan nilai lainnya; `original_gee/` adalah cadangan asli. `check_annual_rasters.py` PASS tujuh tahun: mismatch mask, NDVI/EVI/count semuanya nol. EVI ekstrem dicatat tanpa clipping.

Bukti `annual_nodata_normalization.csv`, `annual_raster_qa.csv`, task JSON lokal. QA numerik bukan validasi akurasi atau bukti asal ekspor. Untuk eksperimen S2 lihat EXPERIMENT_TOPOGRAPHY.md.


## Navigasi

[A3 — Sampling](PROGRESS_A3.md) · [Eksperimen topografi S2](EXPERIMENT_TOPOGRAPHY.md) · [A5 — Analisis](PROGRESS_A5.md)

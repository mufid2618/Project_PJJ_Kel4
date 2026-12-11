# Eksperimen topografi S2

## Motivasi dan desain

Peta S1 menunjukkan RF-only pada vegetasi bagian dalam Bawean. Audit 24 lokasi tahun 2025: 8 RF-only dan 4 overlap pada masing-masing region. Enam titik RF-only Bawean berada pada elevasi 78–215 m; overlap 2–9 m. Ini diagnostik terpilih, bukan sampel acak akurasi. S2 menambahkan elevasi `USGS/SRTMGL1_003` dan slope `ee.Terrain.slope` ke delapan fitur S1. Sumber DEM sekitar 30 m, diselaraskan ke grid 20 m; tidak menambah informasi resolusi asli. Tidak ada hard threshold elevasi.

S1 matched dilatih kembali pada support sampel yang sama dengan S2. RF 100 trees, seed 42, train per tahun. S1 matched tidak sama dengan S1 original; perbedaan 2025 perlu diakui (hasil historis dan hasil retraining berbeda). Penyebab pasti belum dibuktikan. Perbandingan terkontrol menggunakan S1 matched, bukan S1 original. Tidak ada labeling ulang atau test baru.

## Validation seluruh tahun

| Tahun | n | S1 matched macro F1 (%) | S2 macro F1 (%) |
|---|---:|---:|---:|
| 2019 | 98 | 95.9116 | 95.9116 |
| 2020 | 98 | 95.9167 | 95.9167 |
| 2021 | 99 | 94.9474 | 95.9592 |
| 2022 | 83 | 95.1632 | 96.3771 |
| 2023 | 99 | 93.9388 | 94.9474 |
| 2024 | 96 | 95.8315 | 95.8315 |
| 2025 | 97 | 93.8085 | 95.8723 |
| Mean | — | 95.0739 | 95.8308 |

Pooled OA: S1 matched 637/670=95,0746%; S2 642/670=95,8209%. Peningkatan mean macro F1 0,7569 poin persentase. Pilot 2019/2022/2025: mean 94,9611% ke 96,0537%. Semua 854 train dan 278 val pilot memiliki terrain valid. Tidak boleh membandingkan OA validation ini langsung dengan OA test S1 sebagai eksperimen terkontrol.

## Kesesuaian spasial (IoU, persen)

| Tahun | Mainland S1 matched | Mainland S2 | Bawean S1 matched | Bawean S2 |
|---|---:|---:|---:|---:|
| 2019 | 55.43 | 55.59 | 19.92 | 23.00 |
| 2020 | 57.28 | 58.11 | 32.43 | 42.23 |
| 2021 | 54.29 | 53.47 | 22.19 | 29.61 |
| 2022 | 53.37 | 52.93 | 19.88 | 28.85 |
| 2023 | 52.99 | 56.54 | 30.31 | 39.13 |
| 2024 | 57.08 | 57.29 | 29.49 | 58.47 |
| 2025 | 56.26 | 56.44 | 32.76 | 60.02 |

Mean IoU Bawean 26,71% ke 40,19% (+13,48 pp), membaik semua tahun. Mainland turun 2021 dan 2022. Tahun 2025 prediksi Bawean >50 m turun dari 456,28 menjadi 47,84 ha (-89,52%), enam titik diagnostik tinggi menjadi non-mangrove, delapan titik overlap seluruh region tetap diprediksi mangrove oleh S2. Ambang 50 m hanya indikator audit. RF-only bukan otomatis salah, GMW bukan ground truth independen.

## Ekspor dan analisis

Pilot 2019/2022/2025: `experiment_topography`, `export_topography_pilot`, `analyze_topography_pilot(s)`. Ekstensi 2020/2021/2023/2024: `extend_topography export` dan `review`. Semua tujuh raster QA PASS, cakupan S1 dipertahankan 100%, mismatch NDVI/EVI/count nol. Sumber tujuh band: S1 matched class, S2 class, elevation, slope, NDVI, EVI, valid_count. Simpan raster asli dan JSON task/validation/QA. `analyze_s2_final` menurunkan raster empat band normalisasi, analisis regional, overlap, dan manifest. S2 dipilih sebagai model pemetaan eksploratif utama, S1 dipertahankan. Tidak ada evaluasi test independen S2.

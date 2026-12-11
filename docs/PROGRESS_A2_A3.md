# Log progres A2–A3 — 11 Desember 2026

Dokumen tambahan untuk `docs/PROGRESS.md` (log A1 dan persiapan referensi tetap dipertahankan). PIC adalah pembagian awal tugas, bukan bukti kontribusi aktual. Pengerjaan teknis yang dilaporkan di sini dilakukan oleh Mufid Dhamarjati Kusuma.

## Status aktual

| Bagian | PIC awal | Status | Pelaksana teknis aktual |
|---|---|---|---|
| A1 — AOI/setup/integrasi | Mufid Dhamarjati Kusuma | Persiapan selesai; integrasi akhir dan metadata sumber perlu dilengkapi | Mufid |
| A2 — Preprocessing/indeks | Tanti Eka Lestari | V2 tujuh tahun lolos QA numerik; inspeksi visual menyeluruh belum dikonfirmasi | Mufid |
| A3 — Sampling/validasi | Nicolaus Narindra Lianto | Finalisasi 3376 sampel dan validasi struktural selesai | Mufid |
| A4 — Random Forest | Zaka Ahmad Ghofari | Siap eksperimen S0/S1; belum ada metrik model | Belum ada hasil aktual |
| A5 — Change/statistik/peta | Dimas Hafid Fathoni | Unit test awal lulus; belum ada hasil klasifikasi untuk dianalisis | Mufid (pengujian) |
| A6 — WebGIS | Rasyid Tri Sasongko | Starter dijalankan; integrasi hasil belum dilakukan | Mufid (setup awal) |

## A2 — Preprocessing final gresik-v2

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

Bukti: `outputs/tables/preprocessing_qa_2019_2020_2021_2022_2023_2024_2025.csv`, `qa_v2.csv` (jika tersimpan), `sensitivity_2022.csv`, `evi_diagnostic_2019_2022_2025.csv`, `outputs/maps/preprocessing/`, catatan task ekspor dan terminal pengguna. Inspeksi visual semua peta dan metadata sumber belum dikonfirmasi selesai.

## A3 — Sampling dan finalisasi

Referensi GMW 2019–2025 terpotong AOI, bukan ground truth lapangan. Kandidat awal 3500 titik (500/tahun), kelas 0 non-mangrove dan 1 mangrove. Sampling pada pusat piksel 20 m, blok spasial 1 km, split deterministik menggunakan seed 42 dan hash blok, target 60/20/20. Aturan kandidat mangrove minimal 20 m di dalam referensi; non-mangrove minimal 60 m dari referensi, strata dekat 60–500 m dan jauh >500 m. Validasi kandidat: 676 blok unik, tidak ada duplikasi piksel dalam tahun atau kebocoran blok lintas split; AOI, strata dan grid lulus.

### Review dan penyaringan

Review menggunakan komposit Sentinel-2 sesuai tahun (RGB, false color, NDVI, EVI, jumlah observasi); perbaikan kontras hanya membantu tampilan, tidak menambah resolusi asli. Peta tambahan yang tanggalnya tidak diketahui hanya untuk konteks. Keputusan terima/tolak/ragu/pending dipertahankan; koreksi konsistensi berdasarkan catatan, tanpa mengarang bukti visual.

- 310 keputusan tercatat pada train/val: 279 terima, 5 tolak, 26 ragu; 2490 pending sebelum QA.
- 308 keputusan pada piksel valid; 28/28 kelompok tahun/split/kelas memenuhi target jumlah keputusan valid (15 train dan 5 val per kelas/tahun).
- Audit acak tidak lengkap: 36 dari 289 kandidat yang ditandai audit acak memiliki keputusan valid. Review aktual merupakan pemeriksaan visual sebagian, bukan audit acak representatif. Jangan mengekstrapolasi tingkat kesalahan label ke seluruh kandidat.
- QA train/val: 279 diterima visual, 2419 label turunan GMW belum direview, 102 dikeluarkan (69 raster invalid, 26 ragu, 3 tolak, 4 pending dengan bukti review). Alasan eksklusi bersifat eksklusif menurut urutan QA, sehingga jumlah tolak setelah QA berbeda dari keputusan awal.
- Test: 700 kandidat, 678 valid dan 22 invalid; seluruh label test turunan GMW. Tidak ada review manual test yang diklaim. Evaluasi mengukur kesesuaian terhadap referensi GMW pada blok terpisah, bukan akurasi lapangan independen atau estimasi akurasi seluruh AOI.

### Dataset final (setelah QA)

| Tahun | Train 0 | Train 1 | Val 0 | Val 1 | Test 0 | Test 1 | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2019 | 150 | 139 | 50 | 48 | 50 | 50 | 487 |
| 2020 | 147 | 150 | 49 | 49 | 50 | 50 | 495 |
| 2021 | 148 | 149 | 50 | 49 | 50 | 50 | 496 |
| 2022 | 135 | 142 | 43 | 40 | 40 | 46 | 446 |
| 2023 | 144 | 148 | 49 | 50 | 49 | 50 | 490 |
| 2024 | 141 | 147 | 48 | 48 | 48 | 50 | 482 |
| 2025 | 140 | 148 | 47 | 50 | 45 | 50 | 480 |
| Total | 1005 | 1023 | 336 | 334 | 332 | 346 | 3376 |

Train 2028, val 670, test 678; total 3376/3500 (96.46%). Provenance: train 198 visual/1830 GMW; val 81 visual/589 GMW; test 678 GMW. Tidak perlu oversampling/undersampling pada tahap ini. Semua kelas tersedia pada setiap tahun dan split.

Bukti lokal: `data/processed/samples/draft/qa_review/audit_coverage.csv`, `label_provenance_summary.csv`, `train_val_qa_all.csv`; `data/processed/samples/{train,val,test}.geojson`; `outputs/tables/final_sample_counts.csv`; `outputs/tables/sample_finalization.json` (SHA-256 input/output). Jangan mengubah dataset final tanpa prosedur run baru yang terdokumentasi. Simpan test dan data draft secara lokal, tidak dipakai untuk pemilihan fitur/parameter.

Perintah yang berhasil (terminal pengguna):

```powershell
python -m src.finalize_samples --confirm-v2
python -m src.check_samples --years 2019 2020 2021 2022 2023 2024 2025
python -m pytest -v
```

Unit test: 4 passed, 2 PendingDeprecationWarning dari Rasterio, 27.78 s; `test_nodata_not_loss`, `test_metrics`, `test_no_overlap`, `test_web_overlay`. Tidak membuktikan akurasi model atau analisis raster aktual.

## Tahap berikutnya — A4

Verifikasi checksum dataset final dan konfigurasi sebelum eksperimen. S0: RF 100 trees, seed 42, enam band spektral. S1: parameter sama, ditambah NDVI/EVI. Eksperimen pilot 2019/2022/2025 dengan train/val pada mask yang sama; pemilihan berdasarkan rata-rata macro-F1 validation, tie S0 sesuai kode pipeline. Kunci konfigurasi sebelum evaluasi test seluruh tahun. Jangan mengubah test atau memilih model berdasarkan hasil test. Belum ada training, akurasi, peta RF, atau statistik perubahan aktual yang dapat dilaporkan.

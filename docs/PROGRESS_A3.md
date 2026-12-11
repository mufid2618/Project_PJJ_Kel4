# A3 — Sampling, labeling dan validasi

**PIC:** Nicolaus Narindra Lianto. **Status:** finalisasi dan QA struktural 3.376 sampel selesai; label independen lapangan belum tersedia.

## 1. Metode sampling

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

## Serah terima

Dataset train/validation dikunci sebagai input model S1; test privat tidak diunggah. Bukti: [jumlah sampel](../outputs/tables/final_sample_counts.csv), [manifest finalisasi](../outputs/tables/sample_finalization.json). Evaluasi S1 dan eksperimen S2 dijelaskan pada [A4](PROGRESS_A4.md) dan [eksperimen topografi](EXPERIMENT_TOPOGRAPHY.md).

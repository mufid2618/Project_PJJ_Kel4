# TODO — Sprint 7 hari (Kelompok 4)

H1–H7 relatif terhadap hari mulai yang disepakati; bukan tanggal deadline resmi. Starter tidak dihitung sebagai pekerjaan penelitian selesai. Centang hanya untuk pekerjaan yang benar-benar selesai dan memiliki bukti. Review/PR dicatat terpisah apabila belum dilakukan. Pembagian PIC/branch/reviewer berikut adalah rencana awal, bukan klaim kontribusi aktual. Pelaksana teknis saat ini Mufid; akses IAM anggota ditunda. Lihat [docs/PROGRESS.md](docs/PROGRESS.md). Prioritas P0 = wajib ilmiah; P1 = WebGIS lokal minimum; P2 = opsional. Jika tertinggal, potong P2/P1 sebelum mengurangi luaran P0.

| PIC | Tanggung jawab | Branch | Reviewer |
|---|---|---|---|
| Mufid Dhamarjati Kusuma | AOI, setup, integrasi | feat/aoi-setup | Tanti, Dimas |
| Tanti Eka Lestari | Preprocessing dan indeks | feat/preprocessing | Mufid, Zaka |
| Nicolaus Narindra Lianto | Sampling dan evaluasi independen | feat/sampling-validation | Mufid, Zaka |
| Zaka Ahmad Ghofari | Random Forest | feat/random-forest | Tanti, Nicolaus |
| Dimas Hafid Fathoni | Change detection, statistik, peta | feat/change-analysis | Nicolaus, Rasyid |
| Rasyid Tri Sasongko | WebGIS dan QA | feat/webgis | Dimas, Mufid |

## Gate harian
| Hari | Target akhir hari | Handoff |
|---|---|---|
| H1 | Jurnal dibaca, AOI final dan pilot, grid, autentikasi, sumber dan proposal | A1 → semua |
| H2 | 3 komposit pilot lolos QA awal; label train/val/test pilot; UI status kosong | A2/A3 → A4, A5/A6 |
| H3 | Band-only vs band+NDVI/EVI pada 2019/2022/2025; model spec dikunci; sampel tahun lain selesai | A4 → A3/A5 |
| H4 | Prediksi 7 tahun, task export selesai/terpantau, evaluasi test per tahun | A4/A3 → A5 |
| H5 | Luas, gain/loss, NDVI/EVI, peta tematik; paket web nyata | A5 → A6 |
| H6 | Integrasi, rerun pilot, laporan lengkap, rekam video | Semua → A1 |
| H7 | Review final, build web, backup, video dan pengumpulan | Semua |

## A1 — Mufid: AOI, setup, integrasi
- [x] Setup repo, lingkungan Python, data mentah, validasi AOI/referensi dan push hasil.
- [x] Commit/push `src/test_gee.py`; kode terverifikasi ada di main.
- [x] Pembaruan dokumentasi status, metode dan runbook (per 10 Desember 2026).
- [ ] A1-01 (H1 P0) Baca jurnal dan susun proposal 1–2 halaman bersama; finalisasi topik, hipotesis, perubahan metodologi. Output `reports/proposal.md`.
- [x] A1-02 (H1 P0) Registrasi GEE noncommercial, `.env`, autentikasi dan koneksi Python; `python -m src.test_gee` sukses pada AOI final (801 granule). Akses anggota ditunda; `pipeline check` termasuk QA A2.
- [x] A1-03 (H1 P0) Unduh geoBoundaries ADM2, filter Gresik dengan `src/prepare_aoi.py`, cek geometri dan peta Python/Folium; GeoJSON dan shapefile tersedia.
- [x] A1-04 (H1 P0) Delineasi koridor tetap dengan proxy batas daratan ADM2, buffer 5 km ke darat/1 km ke luar daratan, penyesuaian lokal 500 m pada referensi historis yang terlewat di dalam admin. AOI final 69.530,930 ha, GeoJSON dan shapefile tersedia; luas GEE UTM konsisten. Pilot menggunakan tiga tahun pada AOI final, bukan file pilot terpisah.
- [ ] A1-05 (H1 P0) Konfigurasi AOI, tahun, grid 20 m EPSG:32749 dan musim Mei–Oktober tersedia. Lengkapi metadata versi/tanggal akses/lisensi sumber dan QA parameter masking sebelum freeze penuh; catat keputusan.
- [ ] A1-06 (H2–H4 P0) Catat commit dan hasil per bagian, task ID export dan storage; review pipeline dan kontrak. PR/reviewer anggota dapat digunakan bila ada review aktual.
- [ ] A1-07 (H5–H6 P0) Ulang satu pilot dari clean checkout; verifikasi input, konfigurasi, keluaran, checksum dan langkah reproduksi; gabungkan laporan.
- [ ] A1-08 (H7 P0) Final review, arsip, kontribusi, submit; bagian video pembuka dan AOI.

## A2 — Tanti: citra dan indeks
- [ ] A2-01 (H1 P0) Cek scene Sentinel-2 SR dan Cloud Score+ per tahun, AOI dan musim; dokumentasikan band/resolusi.
  - [x] Ketersediaan S2 SR awal semua tahun: 801 granule (`src/test_gee.py`, dijalankan Mufid).
  - [ ] Periksa Cloud Score+ yang terhubung, coverage/jumlah observasi dan metadata band; jalankan pilot QA.
- [ ] A2-02 (H2 P0) Review/sempurnakan `src/preprocess.py`: cloud/shadow mask, SCL, edge mask, reflectance 0–1, minimum observasi. Band kontinu di grid 20 m; mask kategorikal nearest.
- [ ] A2-03 (H2 P0) Review NDVI/EVI, denominator, shared mask; cek RGB dan false color, histogram dan coverage pilot.
- [ ] A2-04 (H2 P0) Beri A3 komposit/tanggal referensi dan A4 feature stack konsisten. Catat coverage dan jumlah scene dalam `outputs/tables/qa.csv`.
- [ ] A2-05 (H3 P0) QA semua 7 tahun, bila awan tinggi perbaiki musim/threshold konsisten dan catat. Jangan memilih berdasarkan hasil perubahan.
- [ ] A2-06 (H4–H6 P0) Bantu ekspor/cek raster, isi notebook preprocessing, tulis metode dan ilustrasi sebelum/sesudah masking, rekam video.

## A3 — Nicolaus: sampel dan uji akurasi
- [ ] A3-01 (H1 P0) Persiapan referensi dan aturan label.
  - [x] GMW 2019–2025 diunduh, dipotong dan divalidasi (Mufid); 7/7 PASS; GPKG dan dua CSV tersedia.
  - [ ] Lengkapi metadata tanggal/lisensi dan aturan label 0/1, negatif sulit (tambak, air, vegetasi darat).
- [ ] A3-02 (H2 P0) Buat titik pilot dengan Python/GeoPandas/GEE dan cek visual. Gunakan blok 1 km, split 60/20/20; lokasi/blok sama di semua tahun tidak boleh pindah split. Target awal 100 train/30 val/30 test per kelas per epoch; jumlah aktual berdasar kualitas, bukan target wajib palsu.
- [ ] A3-03 (H2 P0) Simpan `train.geojson`, `val.geojson`, `test.geojson` terpisah, isi year/class_id/block_id/source/confidence; jalankan `python -m src.check_samples --years 2019 2022 2025`. Serahkan hanya train/val ke A4; test dibekukan.
- [ ] A3-04 (H3 P0) Selesaikan label tahun sisanya sebelum eksperimen final H3 (hash input dikunci), cek duplikasi dan distribusi; dua reviewer cek titik test (citra historis bertanggal independen jika tersedia). Jika GMW/Sentinel saja, sebut agreement terhadap referensi, bukan ground truth lapangan.
- [ ] A3-05 (H4 P0) Sesudah model spec terkunci, jalankan tahap evaluate per tahun; laporkan OA, kappa, macro F1, precision/recall/F1 mangrove, confusion matrix dan jumlah titik valid/ter-mask. Jangan tuning pada test.
- [ ] A3-06 (H5–H6 P0) Analisis FP/FN, tabel akurasi dan grafik, kontribusi metode evaluasi dan video.

## A4 — Zaka: Random Forest
- [ ] A4-01 (H2 P0) Review `src/model.py`; pastikan band dan sampling grid sama, tidak ada label/koordinat sebagai fitur.
- [ ] A4-02 (H3 P0) Setelah train/val semua tahun dibekukan, jalankan `experiment` pada pilot (S0: band; S1: band+NDVI/EVI) RF 100 trees seed 42; bandingkan macro F1 val dengan sampel valid sama. Simpan per tahun dan rata-rata; tie pilih model sederhana.
- [ ] A4-03 (H3 P0) Freeze konfigurasi `outputs/models/model_spec.json` melalui `lock` setelah review A3; jangan lihat test dulu. Bila opsi tidak lengkap, laporkan, jangan lock palsu.
- [ ] A4-04 (H4 P0) Jalankan `export` untuk semua 7 tahun; unduh semua GeoTIFF dari Drive ke `outputs/rasters/` dengan nama `annual_YYYY.tif`. Pantau task id dan pastikan file selesai. Jika file terbagi tile, mosaic pada grid asli terlebih dulu.
- [ ] A4-05 (H4 P0) Beri A3 model spec dan prediksi; beri A5 raster, QA dan versi run; review peta untuk tambak/air/vegetasi lain.
- [ ] A4-06 (H5–H6 P0) Notebook klasifikasi, tabel eksperimen, uraian model dan rekam video.

## A5 — Dimas: analisis perubahan, peta, statistik
- [ ] A5-01 (H2 P0) Review `src/analyze.py` dan unit test sintetis; kelas 0/1, -9999 NoData; CRS/transform/dimensi identik; fail jika tidak sama.
- [ ] A5-02 (H3 P0) Siapkan layout peta Python (Matplotlib/GeoPandas/Rasterio) untuk AOI, klasifikasi, NDVI/EVI, gain/loss; gunakan legenda, skala, utara, sumber, tahun.
- [ ] A5-03 (H5 P0) Hitung area teramati per tahun, coverage, mean NDVI/EVI pada mangrove; hitung perbandingan 2019–2025 pada mask valid bersama. Gain 0→1, loss 1→0, stable mangrove 1→1, stable non 0→0; NoData bukan loss.
- [ ] A5-04 (H5 P0) Hitung delta luas bersih dan perubahan indeks pada stable mangrove, tulis interpretasi tanpa menyamakan indeks dengan kesehatan langsung; cek identitas net=gain-loss.
- [ ] A5-05 (H5 P0/P1) Jalankan `analyze` lalu `export_web`; serahkan CSV, change GeoTIFF, PNG dan manifest ke A6; buat peta ilmiah final dengan Python.
- [ ] A5-06 (H6 P0) Tulis hasil/pembahasan, grafik tren, keterbatasan, rekam bagian video.

## A6 — Rasyid: WebGIS lokal dan QA
- [ ] A6-01 (H1 P1) `npm install`, commit package-lock; pelajari kontrak manifest dan starter React TS/Leaflet.
- [ ] A6-02 (H2 P1) UI filter tahun/layer, legenda, empty/loading/error state. Boleh buat fixture berlabel DEMO terpisah, jangan dipakai untuk hasil final.
- [ ] A6-03 (H3–H4 P1) Uji overlay, bounds, opacity, tren luas/NDVI/EVI, panel metrik/coverage, metodologi dan responsivitas; basemap online opsional, attribution.
- [ ] A6-04 (H5 P1) Integrasikan manifest nyata dari A5, cek angka terhadap CSV/raster dan overlay dengan Python/Folium. Tidak boleh menampilkan data palsu.
- [ ] A6-05 (H6 P1) `npm run build`, fresh clone + artefak, screenshot dan catat bug. Tulis cara run web dan rekam demo.
- [ ] A6-06 (H7 P2) Hosting hanya jika seluruh luaran wajib siap dan tim sepakat; tidak perlu database, login, backend.

## Checklist bersama sebelum submit (H7)
- [ ] Proposal, jurnal DOI, AOI/shapefile, sumber data dan QA citra lengkap.
- [ ] Klasifikasi dan metrik test nyata; analisis perubahan dan coverage konsisten; tidak ada dummy.
- [ ] Peta tematik, laporan ilmiah, script reproducible, konfigurasi, task log dan sumber label terdokumentasi.
- [ ] Laporan dan video sesuai ketentuan dosen, kontribusi tiap anggota dicatat.
- [ ] Fresh clone dapat mengikuti RUNBOOK; data besar dibagikan terpisah; tidak ada secret; backup sebelum submit.
- [ ] Jika 7 epoch tidak selesai, laporkan tahun aktual dengan jujur, prioritaskan endpoint 2019/2025, minta persetujuan dosen untuk penyesuaian judul/lingkup (jangan mengisi angka interpolasi).

# Project PJJ — Kelompok 4 IF-A

## Judul final
Analisis Spasial-Temporal Perubahan Luas dan Kondisi Vegetasi Mangrove di Pesisir Kabupaten Gresik Tahun 2019-2025 Menggunakan Citra Sentinel-2, Indeks NDVI dan EVI, serta Algoritma Random Forest Berbasis Google Earth Engine.

Repositori penelitian aktif. Persiapan AOI, referensi GMW dan koneksi GEE telah berhasil; hasil klasifikasi belum tersedia. Target 7 hari. Web lokal opsional sebagai media visualisasi; tidak perlu hosting, database atau login.

## Mulai di sini
- [TODO.md](TODO.md): pembagian awal 6 anggota, target harian dan checklist.
- [PROGRESS.md](docs/PROGRESS.md): catatan hasil aktual, bukti dan pelaksana teknis per bagian.
- [PROJECT.md](docs/PROJECT.md): metodologi, jurnal, batasan.
- [DATA.md](docs/DATA.md): sumber, shapefile, sampel dan kontrak data.
- [ARCHITECTURE.md](docs/ARCHITECTURE.md): alur sistem dan struktur.
- [WORKFLOW.md](docs/WORKFLOW.md): Git, uji, laporan dan video.
- [RUNBOOK.md](docs/RUNBOOK.md): perintah pemrosesan dari awal.
- [decisions.md](docs/decisions.md): keputusan yang perlu dikunci.

## Quick start (Windows PowerShell)
```powershell
 git clone https://github.com/mufid2618/Project_PJJ_Kel4.git
 cd Project_PJJ_Kel4
 py -3.11 -m venv .venv
 .\.venv\Scripts\Activate.ps1
 python -m pip install -r requirements.txt
 if (-not (Test-Path .env)) { Copy-Item .env.example .env }
 python -m pytest -q
```
Isi `EE_PROJECT` di `.env` dengan Cloud project noncommercial yang sudah aktif; jalankan `earthengine authenticate`, lalu `python -m src.test_gee`. Python 3.11/3.12 disarankan. Jalankan perintah dari root repository. Untuk frontend, gunakan Node 22 LTS atau versi kompatibel Vite.

```powershell
cd web
npm install
npm run dev
```
Buka URL yang ditampilkan Vite. Starter menunjukkan status belum ada data, bukan angka simulasi. Untuk pemrosesan data ikuti RUNBOOK. WebGIS hanya memuat artefak lokal yang sudah dihasilkan; tidak butuh kredensial GEE.

## Status per 10 Desember 2026
- A1: batas administrasi, AOI tetap, shapefile, referensi GMW 2019–2025 dan pengujian GEE selesai. Luas AOI 69.530,930 ha (EPSG:32749), meliputi pesisir Gresik daratan, Bawean dan pulau sekitar.
- Tersedia 801 granule Sentinel-2 SR untuk Mei–Oktober 2019–2025 sebelum cloud masking. Ini bukan ukuran coverage valid atau jumlah scene bebas awan.
- A2: berikutnya QA dan komposit pilot 2019/2022/2025 melalui pipeline. A3–A6 dan integrasi akhir belum teruji dengan hasil nyata.
- Pengerjaan teknis saat ini dilakukan Mufid; pembagian A1–A6 tetap mengikuti tanggung jawab awal. Akses IAM anggota ditunda. Catat pelaksana aktual, jangan menyamakan pembagian awal dengan kontribusi aktual.
- Pengolahan menggunakan Python/GEE, GeoPandas, Rasterio, Matplotlib dan Folium tanpa QGIS. Data mentah global dan credential tetap lokal.
- Lihat [PROGRESS.md](docs/PROGRESS.md) untuk bukti, statistik referensi dan batasan. Tidak ada klaim hasil Random Forest sebelum klasifikasi serta evaluasi selesai.

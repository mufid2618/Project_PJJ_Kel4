# Project PJJ — Kelompok 4 IF-A

**Analisis Spasial-Temporal Perubahan Luas dan Kondisi Vegetasi Mangrove di Pesisir Kabupaten Gresik Tahun 2019–2025 Menggunakan Citra Sentinel-2, Indeks NDVI dan EVI, serta Algoritma Random Forest Berbasis Google Earth Engine.**

Penelitian pemetaan eksploratif dengan AOI pesisir tetap, komposit musiman Sentinel-2, Random Forest tahunan dan analisis spasial-temporal berbasis piksel. S1 merupakan baseline terkunci; S2 menambahkan elevasi dan kemiringan lereng untuk mengurangi kebingungan spektral di Bawean. WebGIS React/TypeScript/Leaflet berjalan lokal tanpa database, login atau backend analisis.

## Status per 11 Desember 2026

- AOI vektor 69.530,930 ha; grid 20 m UTM 49S, 69.531,12 ha berdasarkan pusat piksel.
- Preprocessing V2 dan 3.376 sampel final tersedia; tujuh raster S1 dan tujuh raster S2 lolos QA numerik.
- S1 test: 649/678 sesuai label referensi (95,72%). S2 validation eksploratif: 642/670 (95,82%); bukan test independen.
- S2: luas teramati 4.265,04 ha (2019) dan 4.826,00 ha (2025); net change +868,92 ha pada area valid bersama 63.546,24 ha.
- 29 peta dan sembilan grafik S2 berhasil dibuat. Pemeriksaan visual final, build/demo WebGIS terbaru, metadata sumber dan publikasi Git masih perlu konfirmasi.
- Pelaksana teknis aktual: Mufid Dhamarjati Kusuma; PIC A1–A6 adalah pembagian awal, bukan bukti kontribusi anggota lain.

## Dokumentasi
- [Status final](docs/FINAL_STATUS.md) — status, PIC, keputusan, dan arsitektur terkini.
- [A4](docs/PROGRESS_A4.md) — S0/S1, test dan QA; [Eksperimen topografi](docs/EXPERIMENT_TOPOGRAPHY.md) — S2.
- [A5](docs/PROGRESS_A5.md) — analisis dan visualisasi; [Hasil](docs/RESULTS.md) — statistik penelitian.
- [A6](docs/PROGRESS_A6.md) — WebGIS; [Panduan reproduksi terkini](docs/FINAL_RUNBOOK.md).
- [Keterbatasan](docs/LIMITATIONS.md) — cakupan, label, metrik, interpretasi.
- Riwayat: [A1](docs/PROGRESS.md), [A2/A3](docs/PROGRESS_A2_A3.md), [data](docs/DATA.md), [rancangan metodologi](docs/PROJECT.md), [arsitektur awal](docs/ARCHITECTURE.md), [workflow awal](docs/WORKFLOW.md), [keputusan awal](docs/decisions.md), [runbook awal](docs/RUNBOOK.md), [backlog awal](TODO.md). Rujuk status dan runbook terkini jika ada perbedaan.

## Setup Windows (PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m pytest -q
```

Isi EE_PROJECT dan autentikasi GEE hanya untuk komputasi cloud. Analisis lokal memakai raster hasil ekspor. Clone saja tidak menyediakan raster besar, test privat, task JSON yang di-ignore atau data web hasil generate. Pulihkan dari backup sesuai FINAL_RUNBOOK. Jangan mengubah input yang terkunci atau mengulang tahap selesai pada workspace utama.

Untuk demo setelah data dan backup yang diperlukan tersedia, jalankan exporter S1/S2 dari root, kemudian `cd web`, `npm install` bila perlu, `npm run build`, `npm run dev`. Basemap satelit memerlukan koneksi internet; peta overlay ilmiah berasal dari raster sendiri. Jangan memakai angka simulasi atau menyatakan akurasi lapangan dari agreement GMW.

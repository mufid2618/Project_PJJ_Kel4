# Project PJJ — Kelompok 4 IF-A

## Judul final
Analisis Spasial-Temporal Perubahan Luas dan Kondisi Vegetasi Mangrove di Pesisir Kabupaten Gresik Tahun 2019-2025 Menggunakan Citra Sentinel-2, Indeks NDVI dan EVI, serta Algoritma Random Forest Berbasis Google Earth Engine.

Repositori starter penelitian, bukan hasil penelitian final. Target 7 hari. Web lokal opsional sebagai media visualisasi; tidak perlu hosting, database atau login.

## Mulai di sini
- [TODO.md](TODO.md): pembagian tugas 6 anggota, target harian dan handoff.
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
 Copy-Item .env.example .env
 python -m pytest -q
```
Isi `EE_PROJECT` di `.env` dengan Cloud project noncommercial yang sudah aktif; jalankan `earthengine authenticate`. Python 3.11/3.12 disarankan. Jalankan perintah dari root repository. Untuk frontend, gunakan Node 22 LTS atau versi kompatibel Vite.

```powershell
cd web
npm install
npm run dev
```
Buka URL yang ditampilkan Vite. Starter menunjukkan status belum ada data, bukan angka simulasi. Untuk pemrosesan data ikuti RUNBOOK. WebGIS hanya memuat artefak lokal yang sudah dihasilkan; tidak butuh kredensial GEE.

## Status
- Starter: dokumentasi, fungsi dasar preprocessing, model, evaluasi, analisis raster dan UI.
- Belum tersedia: shapefile terverifikasi, AOI pesisir, label, hasil RF, metrik nyata, peta akhir, video.
- GEE membutuhkan akun serta data input kelompok. Jangan centang pekerjaan penelitian sebelum ada bukti.

# WebGIS Mangrove Gresik — panduan pengguna

Website menampilkan hasil penelitian 2019–2025, dengan S2 topografi sebagai default dan S1 original sebagai pembanding. **Tidak perlu Python, GEE, `.env`, database atau training ulang** untuk menjalankan paket siap pakai.

## Persiapan dan instalasi

1. Instal [Node.js](https://nodejs.org/) (disarankan 22 LTS), Git opsional bila memakai ZIP GitHub.
2. Clone `git clone https://github.com/mufid2618/Project_PJJ_Kel4.git`.
3. Unduh [data WebGIS](https://drive.google.com/drive/folders/12gVDrZVyTuQtTMJmfCj220JJIb5afRGe?usp=sharing) dan extract/salin seluruh paket agar struktur menjadi:

```text
web/public/
├── images/        # dari GitHub
└── data/          # dari Google Drive
    ├── pro/
    │   └── manifest.json
    └── pro_s2/
        └── manifest.json
```

Dari root repository:

```powershell
Test-Path web/public/data/pro/manifest.json
Test-Path web/public/data/pro_s2/manifest.json
cd web
npm ci
npm run dev
```

Kedua manifest harus ada; pertahankan semua file overlay dan pendukung. Buka URL Vite (biasanya http://localhost:5173). Tekan Ctrl+C untuk berhenti. Build opsional: `npm run build` lalu `npm run preview`.

## Penggunaan

Pilih model, tahun, wilayah (Gresik, Bawean, seluruh AOI), layer dan opacity. Gunakan menu analisis, evaluasi, metodologi, data dan tentang. Basemap Esri/OSM butuh internet; overlay berasal dari hasil penelitian, bukan live GEE. S1 memakai test agreement GMW, S2 validation eksploratif. Grafik dan area dihitung sebelumnya, bukan dari layar.

## Troubleshooting

- Manifest tidak ditemukan: periksa folder `web/public/data/`, jangan nested `data/data/`.
- Peta dasar kosong: cek jaringan; jangan menyimpulkan raster penelitian hilang hanya karena basemap gagal.
- Instalasi/build gagal: cek Node.js, jalankan `npm ci` di folder `web`, baca error terminal.
- Hasil tidak berubah: cek paket model yang sesuai, reload; build ulang untuk production preview.

## Untuk pengembang

Generate ulang paket hanya bila backup penelitian lengkap; [README_S2.md](README_S2.md) dan [FINAL_RUNBOOK](../docs/FINAL_RUNBOOK.md). Build terakhir berhasil, uji browser lengkap pada laptop anggota belum dikonfirmasi. [Panduan root lengkap](../README.md#cara-menjalankan-webgis).

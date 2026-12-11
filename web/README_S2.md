# WebGIS — kontrak S1/S2 dan exporter

Pengguna biasa ikuti [README.md](README.md); paket [Google Drive](https://drive.google.com/drive/folders/12gVDrZVyTuQtTMJmfCj220JJIb5afRGe?usp=sharing) tidak memerlukan GEE atau Python.

## Regenerasi (pemilik hasil penelitian)

Dari root, dengan raster, QA, manifest, validation JSON dan input terkunci yang lengkap:

```powershell
python -m src.export_web_pro
python -m src.export_web_s2
cd web
npm ci
npm run build
npm run dev
```

Jalankan exporter hanya bila perlu; paket S1 `pro/`, S2 `pro_s2/`, terpisah dan di-ignore. S2 default; manifest dibaca dari paket aktif. S1 original test 678 sampel, S2 exploratory validation 670 sampel; perbandingan terkontrol memakai S1 matched. Raster tampilan EPSG:3857 bukan dasar hitungan luas. Jangan edit input lock atau menghapus backup; lihat [FINAL_RUNBOOK](../docs/FINAL_RUNBOOK.md).

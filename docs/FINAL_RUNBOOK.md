# Panduan reproduksi terkini (Windows PowerShell)

Jalankan dari root, kecuali perintah npm. Panduan ini memisahkan pemulihan hasil yang sudah selesai dari reproduksi eksperimen di workspace terpisah. Jangan menjalankan ulang semua tahap pada workspace utama: beberapa script menolak output yang sudah ada atau menulis ulang hasil. Gunakan `.env` dan akses GEE sendiri, jangan commit credential.

## 1. Inventaris dan backup

Git menyimpan source, config, data proses terpilih, tabel dan manifest. Backup terpisah harus mempertahankan path berikut:
- `data/raw/` jika perlu reproduksi input; `data/processed/samples/test.geojson` privat dan draft sampling bila diperlukan.
- `outputs/preview/` V2, `outputs/rasters/` S1 termasuk original_gee dan reference_overlap.
- `outputs/experiments/s2_topography/rasters/s2_pilot_YYYY.tif`, `pilot_review_YYYY/qa.json` dan tabel review, `validation_YYYY.json`, **`task_s2_pilot_YYYY.json`** untuk seluruh tahun, `final_analysis/` dan `final_figures/`.
- JSON task GEE lain untuk riwayat, `outputs/models/model_spec.json` dan `outputs/tables/` termasuk sample_finalization.json.
- Paket generate `web/public/data/pro/`, `pro_s2/` opsional sebagai backup demo; foto banner dengan sumber/lisensi.

Task JSON sengaja di-ignore, tetapi dibutuhkan script final S2. Jangan menghapusnya atau membuat task ID palsu. Manifest final merujuk raster yang tidak ikut Git: clean clone tanpa backup tidak cukup untuk regenerasi. Simpan file asli, hash, hak akses dan lokasi backup. Jangan membagikan kredensial atau test privat.

## 2. Demo siap pakai dan regenerasi (dua jalur berbeda)

### 2.1 Pengguna WebGIS

Clone repository, unduh paket [Google Drive](https://drive.google.com/drive/folders/12gVDrZVyTuQtTMJmfCj220JJIb5afRGe?usp=sharing), salin seluruh `pro/` dan `pro_s2/` ke `web/public/data/`, lalu dari root:

```powershell
cd web
npm ci
npm run dev
```

Tidak perlu Python, GEE, `.env`, raster penelitian, atau exporter. Lihat [panduan root](../README.md#cara-menjalankan-webgis).

### 2.2 Pemilik data penelitian lengkap

Jika perlu memeriksa dan membuat ulang paket data (bukan untuk demo biasa):

```powershell
python -m pytest -q
python -m src.check_annual_rasters
# Hanya bila perlu regenerasi paket S1:
# python -m src.export_web_pro
python -m src.export_web_s2
cd web
npm ci
npm run build
npm run dev
```

Exporter memerlukan raster, manifest, tabel, QA dan input terkunci yang lengkap. Jangan menjalankan pada clone yang hanya memiliki paket demo. Kembali `cd ..` sebelum Python/Git.

## 3. Reproduksi baseline S1 (salinan workspace)

Referensi dan AOI terpotong sudah tersedia di Git; metode persiapan raw lihat runbook historis. Konfigurasi aktual gresik-v2, ekspor Drive `PJJ_Kel4_v2`. Pulihkan dataset final (train/val/test) dari backup; jangan mengacak ulang. Periksa checksum sample_finalization.json.

```powershell
python -m src.validate_reference
python -m src.test_gee
python -m src.check_samples
# Hanya run baru yang sah, tanpa lock lama:
# python -m src.pipeline experiment --years 2019 2022 2025
# python -m src.pipeline lock
# python -m src.pipeline evaluate --years 2019 2020 2021 2022 2023 2024 2025
# python -m src.pipeline export --years 2019 2020 2021 2022 2023 2024 2025
```

Unduh ekspor setelah sukses ke `outputs/rasters/annual_YYYY.tif`. Preview V2 dari `pipeline preview` ke `outputs/preview/preview_YYYY.tif`. Periksa NaN dan mismatch; normalisasi hanya bila diperlukan dan backup asli ada. `normalize_annual_nodata` bukan tahap yang harus diulang pada raster sudah normal. Setelah QA PASS:

```powershell
python -m src.analyze
python -m src.analyze_temporal
python -m src.analyze_reference_overlap
python -m src.analyze_regional
python -m src.visualize_classification_review --years 2019 2022 2025
python -m src.prepare_spatial_audit
```

## 4. Reproduksi eksperimen S2 (salinan workspace)

S1 locked dan semua hasil yang diperlukan harus tersedia. `audit_topography` memerlukan GEE. Jangan gunakan data test untuk tuning S2.

```powershell
python -m src.audit_topography
python -m src.experiment_topography --years 2019 2022 2025
python -m src.export_topography_pilot --year 2019
python -m src.export_topography_pilot --year 2022
python -m src.export_topography_pilot --year 2025
```

Unduh dari Drive PJJ_Kel4_s2_topography ke `outputs/experiments/s2_topography/rasters/`. Jangan menimpa annual S1. QA pilot:

```powershell
python -m src.analyze_topography_pilot
python -m src.analyze_topography_pilots --years 2019 2022
python -m src.extend_topography export --years 2020 2021 2023 2024
```

Setelah ekspor tambahan selesai dan diunduh:

```powershell
python -m src.extend_topography review --years 2020 2021 2023 2024
python -m src.analyze_s2_final
python -m src.visualize_s2_final
```

Final analysis mensyaratkan folder `final_analysis` belum ada; jangan hapus hasil untuk memaksa ulang. Arsipkan atau gunakan workspace terpisah. Jangan mengedit script eksperimen atau input terkunci karena hash digunakan untuk pemeriksaan. Jika perbedaan output/urutan training, simpan bukti dan jangan mengklaim reproduksi identik. Cloud collections dapat berubah; catat versi dan tanggal akses.

## 5. Publikasi Git

Cek `git status --short`, `git ls-files -ci --exclude-standard`, `git diff --cached --stat` dan isi file staged. `.env`, test, raster besar, task JSON, data web generate dan dependency tidak ikut commit. Periksa lisensi foto, metadata sumber, ukuran total gambar; simpan hanya hasil visual yang diperlukan atau arsipkan. Tidak perlu mengubah config/lock. Lihat FINAL_STATUS untuk pekerjaan yang belum dikonfirmasi.

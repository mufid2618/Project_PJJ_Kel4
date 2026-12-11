# A5 — Analisis spasial-temporal dan visualisasi

PIC awal Dimas Hafid Fathoni. S1 baseline tetap tersedia; S2 dianalisis pada folder terpisah.

## S1

`analyze`, `analyze_temporal`, `analyze_reference_overlap`, `analyze_regional` menghasilkan annual.csv, change.json, annual_common_valid.csv, change_pairs.csv, rf_gmw_overlap.csv, regional_annual.csv dan regional_change.csv. Common valid tujuh tahun 59.431,08 ha; net endpoint +1.410,84 ha. IoU keseluruhan 44,85–51,90%. Regional dipisahkan pada lintang -6,4° (zona geografis, bukan batas administratif). S1 mainland endpoint net +1.555,96 ha, Bawean -145,12 ha. Audit review enam peta, statistik tiga kategori overlap dan 24 titik menunjukkan potensi kebingungan spektral; memotivasi S2.

## S2

`analyze_s2_final.py` memeriksa signature, QA dan checksum pilot/annual/overlap/validation, serta metadata task. Menurunkan raster S2 empat band, menghitung statistik pada mask AOI, menyalin kategori GMW dari grid overlap tervalidasi, menganalisis endpoint dan semua pasangan berurutan. Manifest mencatat input dan checksum output. Folder output harus belum ada saat menjalankan analisis ulang; gunakan salinan kerja.

Path: `outputs/experiments/s2_topography/final_analysis/`.
- `rasters/annual_YYYY.tif` band class, NDVI, EVI, valid_count; EPSG:32749, 20 m, Float32, -9999.
- `rasters/change_2019_2025.tif`, `rasters/reference_overlap/rf_gmw_YYYY.tif`. Overlap 0 neither, 1 RF-only, 2 GMW-only, 3 both, -9999 NoData.
- `tables/annual.csv`, `annual_common_valid.csv`, `change.json`, `change_pairs.csv`, `rf_gmw_overlap.csv`, `regional_annual.csv`, `regional_common_valid.csv`, `regional_change_pairs.csv`, `regional_overlap.csv`, `model_comparison.csv`, `validation_comparison.csv`.
- `manifest.json` berstatus exploratory_results. Sumber S1 dan pilot tidak diubah.

`visualize_s2_final.py` memverifikasi manifest dan menghasilkan 7 klasifikasi, 7 NDVI, 7 EVI, 7 overlap, 1 change map dan 9 grafik (38 gambar), di `final_figures/maps` dan `final_figures/charts`. Hasil pembuatan dikonfirmasi terminal; inspeksi visual akhir seluruh gambar belum dikonfirmasi. Lihat RESULTS untuk angka utama. Gunakan legenda, skala, arah utara grid, pemisahan NoData/outside AOI dan skala indeks tetap; cek sebelum publikasi.


## Navigasi

[A4 — Model](PROGRESS_A4.md) · [Hasil penelitian](RESULTS.md) · [A6 — WebGIS](PROGRESS_A6.md)

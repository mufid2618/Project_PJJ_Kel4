# Panduan penggunaan dan reproduksi

- **Pengguna website:** [README root](../README.md#cara-menjalankan-webgis) atau [web/README.md](../web/README.md). Tidak perlu akses GEE.
- **Pemroses penelitian:** [FINAL_RUNBOOK.md](FINAL_RUNBOOK.md) untuk pemulihan dan reproduksi S1/S2, termasuk metadata task yang tidak ikut Git.

## Reproduksi AOI dan referensi dari raw (opsional)

Gunakan workspace salinan/backup, bukan hasil final. Unduh ADM2 dan GMW sesuai [DATA](DATA.md); simpan pada path kontrak. Jangan mengulang hanya untuk demo.

```powershell
python -m src.prepare_aoi data/raw/boundaries/geoBoundaries-IDN-ADM2.geojson
python -m src.prepare_coastal_aoi --inland-m 5000 --offshore-m 1000
python -m src.prepare_reference --aoi data/processed/aoi/aoi_candidate.geojson --preview
python -m src.refine_coastal_aoi --padding-m 500
python -m src.prepare_reference --aoi data/processed/aoi/aoi_revised.geojson --preview
python -m src.visualize_aoi
```

Periksa geometri, peta, luas dan cakupan referensi. Setelah verifikasi pada run baru:

```powershell
Copy-Item data/processed/aoi/aoi_revised.geojson data/processed/aoi/aoi.geojson
python -c "import geopandas as gpd; gpd.read_file('data/processed/aoi/aoi.geojson')[['geometry']].to_file('data/processed/aoi/aoi.shp')"
python -m src.prepare_reference --aoi data/processed/aoi/aoi.geojson
python -m src.validate_reference
python -m src.visualize_reference
python -m src.test_gee
```

`test_gee` membutuhkan akses GEE sendiri. Hasil historis dan parameter ada pada [A1](PROGRESS_A1.md). Jangan gunakan file preview terlewat yang tertinggal untuk refinement ulang; jangan mengubah AOI yang sudah terkunci. Panduan awal lengkap tetap ada pada [riwayat Git](https://github.com/mufid2618/Project_PJJ_Kel4/blob/593d8e2/docs/RUNBOOK.md).

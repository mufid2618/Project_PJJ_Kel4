# Arsitektur

```mermaid
flowchart TD
  A[ADM2 + AOI + label GMW/interpretasi] --> C[Python / GEE]
  B[Sentinel-2 + Cloud Score+] --> C
  C --> D[Komposit + NDVI EVI]
  D --> E[RF train / validation / test]
  E --> F[Batch export Drive GeoTIFF]
  F --> G[Python rasterio: luas, change, indeks]
  G --> H[Peta Python dan laporan/video]
  G --> I[PNG / CSV / manifest JSON]
  I --> J[React TypeScript + Leaflet lokal]
```

- Python memakai GEE untuk komputasi satelit/ML; GEE task tidak otomatis menjadi file lokal. Unduh ke path kontrak setelah status COMPLETED. A1 mencatat task ID, config, versi, sumber dan checksum.
- `src/preprocess.py`, `model.py`, `pipeline.py`: operasi GEE. `check_samples.py`, `split_samples.py`, `prepare_aoi.py`, `prepare_coastal_aoi.py`, `refine_coastal_aoi.py`, `prepare_reference.py`, `validate_reference.py`: input/validasi lokal. `visualize_aoi.py`, `visualize_reference.py`: QA peta Folium. `test_gee.py`: uji koneksi, luas UTM dan ketersediaan citra awal. `analyze.py`: hitungan lokal pada grid tetap. `export_web.py`: artefak display. `tests/`: uji offline. `notebooks/`: narasi eksperimen; panggil modul src, bukan logika duplikat.
- `data/raw/`, `data/processed/`, `outputs/`: data/hasil lokal; Git melacak metadata/template dan hasil AOI/referensi terpotong serta peta QA yang sudah tersedia; data raw global dan GeoTIFF besar tetap lokal. `reports/`: draft laporan, peta final bisa dibagikan di luar Git.
- `web/`: Vite React TypeScript, Leaflet. Fetch JSON/PNG dari static folder; tidak ada API key, login, DB atau server Python saat demo. Peta offline tanpa basemap; basemap online opsional bila ditambahkan dengan atribusi. npm dev server adalah server lokal saja.
- Hosting opsional. Jangan commit credential, raw GMW, file TIFF besar, node_modules atau venv. Lock dependency setelah install nyata. Lihat RUNBOOK.

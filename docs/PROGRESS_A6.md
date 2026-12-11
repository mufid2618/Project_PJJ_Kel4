# A6 — WebGIS Mangrove Gresik

**PIC:** Rasyid Tri Sasongko. **Status:** kode integrasi dan production build selesai; uji penerimaan browser menyeluruh belum dikonfirmasi.

## 1. Tujuan dan implementasi

WebGIS menampilkan hasil penelitian dua model tanpa login, backend analisis, database atau akses GEE. React 18, TypeScript, Vite, Leaflet dan CSS. S2 default, S1 original pembanding. Pengguna memilih tahun, model, wilayah, layer, opacity; statistik, evaluasi, grafik dan unduhan membaca paket aktif. S1 test dan S2 exploratory validation diberi label berbeda. Perbandingan eksperimen memakai S1 matched.

## 2. Paket data

`src/export_web_pro.py` menghasilkan `web/public/data/pro/`, `src/export_web_s2.py` menghasilkan `pro_s2/`. Exporter hanya untuk pemilik hasil lengkap. Pengguna demo mengunduh paket siap pakai melalui [Google Drive](https://drive.google.com/drive/folders/12gVDrZVyTuQtTMJmfCj220JJIb5afRGe?usp=sharing) dan mengikuti [panduan penggunaan](../web/README.md). PNG display EPSG:3857, statistik ilmiah dari raster UTM 20 m. Basemap Esri/OSM online bukan komposit Sentinel-2 tahunan.

## 3. Pengujian yang telah dilakukan

- `npm run build` (TypeScript `tsc --noEmit`, Vite 6.4.6): berhasil, 72 modul, 3,51 s.
- Unit test Python `test_web_overlay`: PASS bersama tiga test lainnya.
- Kode, dokumentasi dan foto lokal sudah dipush; data generate sengaja tidak tracked.

Build tidak membuktikan data yang diunduh oleh pengguna lain lengkap atau semua interaksi browser berfungsi. Uji penerimaan berikut masih perlu dicatat.

## 4. Checklist demo

- [ ] Clone bersih, unduh data, `npm ci`, `npm run dev` tanpa Python/GEE.
- [ ] Default S2: 2025 = 4826,00 ha; net endpoint = +868,92 ha; OA validation 95,82% (670 sampel).
- [ ] S1: 2025 = 5470,72 ha; net endpoint = +1410,84 ha; OA test 95,72% (678 sampel).
- [ ] Ganti model/tahun/wilayah dan layer yang tersedia; cek legenda, opacity, grafik, unduhan, console browser dan tampilan responsif.
- [ ] Periksa akses Drive pada akun anggota, sumber/lisensi foto aktual dan atribusi basemap.

Lihat [arsitektur](ARCHITECTURE.md), [panduan](../web/README.md), [hasil](RESULTS.md).

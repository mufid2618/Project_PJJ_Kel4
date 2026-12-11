# A6 — WebGIS Professional S1/S2

PIC Rasyid Tri Sasongko. Frontend React 18, TypeScript, Vite, Leaflet, CSS khusus. Banner foto mangrove lokal dengan transisi hijau ke transparan; pemilihan foto aktual dan lisensinya perlu diperiksa. Jangan mengklaim foto Gresik bila tidak terbukti.

## Integrasi

- `src/export_web_pro.py` menghasilkan `web/public/data/pro/` untuk S1 original.
- `src/export_web_s2.py` membaca manifest hasil S2 dan validation JSON, menghasilkan `web/public/data/pro_s2/` terpisah; S2 default.
- `web/src/App.tsx`, `types.ts`, `style.css`, `main.tsx` dan `index.html` menyusun antarmuka. Model, tahun, layer, opacity dan wilayah harus memengaruhi data/overlay yang relevan. Peta dasar Esri World Imagery online dengan atribusi; posisi wilayah geografis nyata. Overlay EPSG:3857 hanya display, kategori nearest dan indeks bilinear; luas dihitung dari raster analitis UTM, bukan layar.
- Unduhan tabel/GeoJSON/peta ilmiah mengikuti paket hasil. Statistik S1 test dan S2 exploratory validation dipisahkan; perbandingan eksperimen menggunakan S1 matched/S2.

## Uji penerimaan yang masih perlu dikonfirmasi

1. Dari root `python -m src.export_web_s2`; S1 exporter hanya bila paket pro belum ada.
2. `cd web`, `npm run build`, `npm run dev`.
3. Default S2: 2025=4826,00 ha; net=868,92 ha; OA validation 95,82% (670). S1: 2025=5470,72 ha; net=1410,84 ha; OA test 95,72% (678).
4. Ganti model dan tahun, periksa layer klasifikasi/NDVI/EVI/change/overlap yang tersedia, region, legenda, opacity, unduhan, responsivitas, atribusi dan error browser.
5. Pastikan tidak ada dummy data, tidak ada secret, data generate tidak tracked. Simpan foto lokal hanya setelah lisensi dan kredit diperiksa. Basemap online memerlukan koneksi; jangan menjanjikan demo offline penuh.

Kode update tersedia, namun hasil build dan pemeriksaan browser dengan data aktual belum dikonfirmasi pada catatan ini. Panduan `web/README_S2.md` dan FINAL_RUNBOOK.md.

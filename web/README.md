# Mangrove Gresik — WebGIS dashboard

Patch untuk projek yang sudah ada. Gabungkan isi folder `src/` dan `web/` ke root projek. Jangan hapus folder public/data lama atau mengubah config, preprocessing, model, atau raster S1. Pertahankan package.json, package-lock.json, tsconfig dan main.tsx yang sudah ada.

## Menjalankan (PowerShell, dari root)

```powershell
python -m src.export_web_pro
New-Item -ItemType Directory -Force web/public/images | Out-Null
Invoke-WebRequest -Uri 'https://upload.wikimedia.org/wikipedia/commons/8/87/Mangrove_Ujungpangkah_Gresik.jpg' -OutFile web/public/images/mangrove-gresik.jpg
cd web
npm install
npm run build
npm run dev
```

Jika pengunduhan foto gagal, buka URL foto di browser dan simpan JPG sebagai `web/public/images/mangrove-gresik.jpg`. Situs juga mencoba URL asli sebagai fallback; jika jaringan gagal, banner tetap hijau solid. Foto asli: Pemerintah Jawa Timur (2023), [Mangrove Ujungpangkah Gresik](https://commons.wikimedia.org/wiki/File:Mangrove_Ujungpangkah_Gresik.jpg), Wikimedia Commons, ditandai public domain Indonesia. Foto ditampilkan menggunakan crop CSS; bukan citra hasil klasifikasi.

Exporter menghasilkan `web/public/data/pro/` terpisah dari paket lama. Ia memeriksa signature S1, status/checksum QA annual, grid, dan luas mangrove annual; tidak mengubah raster. File overlap dan analisis tambahan berasal dari output lokal yang sudah dibuat; tidak ada angka dummy. Data S2 belum digunakan sebagai hasil akhir; ringkasan eksperimen opsional tersedia sebagai unduhan. Data QA/tabel dan GeoJSON bukan publikasi otomatis; jalankan lokal. Tambahkan `web/public/data/pro/` ke `.gitignore` bila paket lokal tidak ingin dipush. Jangan commit raster besar.

## Overlay

- PNG RGBA regional diproyeksikan ke EPSG:3857, dengan batas geografis aktual. Resolusi mendekati grid sumber untuk masing-masing region; batas 3000 piksel per sisi untuk tampilan. Tidak mengubah data ilmiah. Klasifikasi/indeks memakai nearest untuk menghindari kelas semu; CSS pixelated.
- Default: mangrove hijau terang, non-mangrove transparan; mode dua kelas menampilkan non-mangrove. NoData dan luar AOI transparan. Peta satelit Esri membutuhkan internet; ini bukan komposit Sentinel-2 tahunan. Batas AOI ditampilkan terpisah, batas admin opsional.
- Default zoom daratan Gresik untuk memperlihatkan detail. Pilih Bawean atau seluruh AOI; Bawean tetap di utara sesuai koordinat, bukan dipindah seperti mockup. Navigasi wilayah merupakan inset kontrol, bukan peta inset geografis.
- Grafik dan tabel menggunakan statistik aktual; net change pada common valid area bukan selisih luas tahunan. Akurasi S1 adalah kesesuaian test GMW-derived, bukan akurasi independen seluruh peta.

## Batas uji

Python exporter dan TSX diperiksa sintaksnya; uji browser/build lengkap harus dilakukan di laptop karena lingkungan pembuatan paket tidak memiliki dependensi npm React/Leaflet dan akses jaringan. Data raster aktual tidak tersedia di lingkungan pembuatan paket. Jika muncul error, kirim output terminal `npm run build` atau exporter.

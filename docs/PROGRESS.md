# Log progres penelitian — 10 Desember 2026

## Pembagian awal dan kontribusi aktual
PIC adalah pengelompokan pekerjaan, bukan bukti siapa yang mengerjakan. Berdasarkan keputusan pengguna, pengerjaan teknis saat ini dilakukan Mufid Dhamarjati Kusuma. Review anggota lain dan kontribusi nonteknis dicatat bila benar-benar dilakukan; akses IAM anggota ditunda.

| Bagian | PIC awal | Status aktual | Pelaksana teknis / bukti |
|---|---|---|---|
| A1 — AOI/setup/integrasi | Mufid | Persiapan selesai; integrasi akhir dan metadata lengkap belum | Mufid; AOI, GPKG, CSV, test_gee.py |
| A2 — Preprocessing/indeks | Tanti Eka Lestari | Ketersediaan S2 awal selesai; QA pilot berikutnya | Mufid; test_gee.py dan output terminal |
| A3 — Sampling/validasi | Nicolaus Narindra Lianto | Referensi GMW selesai; label dan evaluasi belum | Mufid; 7 GPKG, reference_validation.csv |
| A4 — RF | Zaka Ahmad Ghofari | Starter tersedia; eksperimen belum teruji | Belum ada hasil aktual |
| A5 — Change/statistik/peta | Dimas Hafid Fathoni | Starter tersedia; hasil RF belum tersedia | Belum ada hasil perubahan RF |
| A6 — WebGIS | Rasyid Tri Sasongko | Starter tersedia; integrasi hasil belum | Belum ada hasil WebGIS tervalidasi |

## A1 — Tahapan yang sudah dilakukan
- Setup repo, Python/venv, dependensi, raw ADM2 dan GMW 2019–2025; hasil terpotong sudah di-push, raw global tidak dilacak.
- Ekstraksi batas admin Gresik; GeoJSON dan shapefile tersedia. Kandidat awal 3 km/1 km (53.994,94 ha); disempurnakan menjadi 5 km/1 km (68.900,83 ha).
- Preview seluruh tahun dan perluasan lokal dengan padding 500 m: referensi gabungan terlewat 35,643 ha; tambahan 630,102 ha; final 69.530,930 ha (695,3093 km²). Preview akhir 0 ha terlewat di dalam admin.
- Final `data/processed/aoi/aoi.geojson` dan shapefile; QA visual via `outputs/maps/aoi_interactive.html` dan `reference_interactive.html`.
- Registrasi GEE noncommercial Community Tier, `.env` lokal, autentikasi dan pengujian. Luas GEE default 69.831,83 ha; GEE UTM 49S 69.530,92953354493 ha, konsisten dengan GeoPandas pada tiga desimal. Gunakan UTM 49S untuk luas.
- `src/test_gee.py` sudah tersedia di main; uji koneksi berhasil menurut terminal pengguna. Jangan commit `.env` atau token.

## A2/A3 — Bukti persiapan data
Angka berikut menggunakan titik sebagai pemisah desimal sebagaimana CSV. S2 SR Harmonized: 1 Mei inklusif sampai 1 November eksklusif; jumlah granule sebelum mask. Referensi GMW v4.1.12: luas hasil potong pada AOI tetap, bukan hasil RF.

| Tahun | Granule S2 | GMW total (ha) | Dalam admin (ha) | Luar admin (ha) | Luar AOI (ha) | Validasi referensi |
|---|---:|---:|---:|---:|---:|---|
| 2019 | 110 | 2736.708 | 2136.118 | 600.590 | 0 | PASS |
| 2020 | 112 | 2922.011 | 2215.104 | 706.907 | 0 | PASS |
| 2021 | 111 | 3021.177 | 2259.846 | 761.331 | 0 | PASS |
| 2022 | 111 | 3140.941 | 2264.883 | 876.058 | 0 | PASS |
| 2023 | 110 | 3256.685 | 2280.149 | 976.536 | 0 | PASS |
| 2024 | 111 | 3453.386 | 2377.054 | 1076.332 | 0 | PASS |
| 2025 | 136 | 3807.612 | 2666.005 | 1141.606 | 0 | PASS |

Total S2: 801 granule. Seluruh geometri valid dan ketujuh tahun PASS. Sumber: `data/processed/reference/reference_area.csv`, `reference_validation.csv`, `src/test_gee.py` dan output terminal pengguna. AOI menggunakan proxy garis pantai ADM2 dan GMW historis untuk refinement; area luar admin tidak otomatis merupakan wilayah resmi Gresik. Validasi geometri bukan validasi akurasi klasifikasi. Penggunaan GMW untuk AOI/label perlu diakui sebagai keterbatasan independensi.

## A3 — Persiapan pilot, 11 Desember 2026

- Disusun draf aturan kelas, pemisahan blok, dan evaluasi pada bagian metode laporan. Kontribusi ini mencakup persiapan A3 di branch `A3`. [Draf metode A3](../reports/LAPORAN.md#31-sampel-referensi-dan-evaluasi-klasifikasi-a3)
- Inventaris awal berisi 16 kandidat pada 15 blok 1 km di Ujungpangkah, kawasan pesisir Gresik daratan, dan Bawean. Enam kandidat dipilih dari bagian dalam irisan poligon GMW 2019, 2022, dan 2025. Sepuluh kandidat lainnya diperiksa pada citra Sentinel-2 L2A bertanggal melalui RGB dan kelas SCL. Titik dekat batas air dan vegetasi atau dengan bukti visual yang berubah ditandai untuk peninjauan. [GMW v4.1.12](https://doi.org/10.5281/zenodo.21346457) · [Contoh citra Gresik 2019](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/S2B_49MFN_20190713_0_L2A) · [Contoh citra Bawean 2022](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/S2A_49MFP_20220602_0_L2A) · [Contoh citra Bawean 2025](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/S2C_49MFP_20250904_0_L2A)
- Penelusuran rujukan terpisah menemukan foto observasi individu mangrove dan studi lapangan setempat. Kecocokan tanggal dan ketelitian pada skala piksel untuk set uji pilot belum terverifikasi. Penetapan label tahunan dan pembagian sampel menunggu komposit pilot A2, periode citra, serta hasil QA dan `valid_count`. [Contoh studi lapangan Bawean](https://doi.org/10.52046/agrikan.v17i1.2007)

## Tahap berikutnya
1. A2: jalankan `python -m src.pipeline check --years 2019 2022 2025`, evaluasi Cloud Score+, coverage, mask dan observasi valid; lalu preview komposit, NDVI/EVI. Catat bukti QA sebelum tujuh tahun.
2. A3: label, split blok, validasi sampel; lengkapi metadata sumber aktual yang masih kosong.
3. A4: eksperimen S0/S1, lock dengan validation, evaluasi test dan ekspor.
4. A5/A6: statistik, change detection, peta, WebGIS; integrasi, laporan dan video.

## Format pencatatan tambahan
Tanggal | Bagian A1–A6 | Pekerjaan | Pelaksana aktual | File/perintah/bukti | Status | Kendala/review

Jangan mengisi status selesai tanpa hasil nyata. Jangan menyatakan review, metrik, coverage, kontribusi anggota atau hasil RF yang belum ada.

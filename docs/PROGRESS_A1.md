# A1 — Persiapan AOI, data, dan lingkungan penelitian

**PIC:** Mufid Dhamarjati Kusuma. **Status:** persiapan teknis selesai; metadata sumber masih perlu verifikasi. Pelaksana teknis aktual tercatat dalam [PROGRESS.md](PROGRESS.md).

## 1. Tujuan

Menentukan area penelitian tetap untuk tujuh tahun, menyiapkan referensi mangrove, serta memastikan akses Google Earth Engine (GEE) dan grid analisis dapat digunakan oleh tahapan berikutnya. AOI (area of interest) mencakup koridor pesisir daratan Gresik, Bawean, dan pulau sekitar; bukan seluruh wilayah administratif maupun batas mangrove satu tahun.

## 2. Input dan konfigurasi

| Komponen | Nilai |
| --- | --- |
| Batas wilayah | geoBoundaries ADM2 Indonesia, ekstraksi Gresik |
| Referensi | GMW v4.1.12, 2019–2025 |
| Vektor | EPSG:4326 |
| Analisis luas dan grid | EPSG:32749 (UTM 49S), 20 m × 20 m |
| Periode | 1 Mei hingga 31 Oktober setiap tahun |
| Lingkungan | Python 3.11, venv, GeoPandas, Rasterio, GEE |
| Konfigurasi | `config/project.json`, run `gresik-v2` |

## 3. Tahapan dan hasil delineasi

| Tahap | Hasil |
| --- | --- |
| Ekstraksi ADM2 | `admin_gresik.geojson` dan shapefile |
| Kandidat awal: 3 km darat / 1 km laut | 53.994,94 ha |
| Kandidat revisi: 5 km darat / 1 km laut | 68.900,83 ha |
| Gabungan referensi terlewat di dalam admin | 35,643 ha |
| Perluasan lokal 500 m | Tambahan 630,102 ha |
| AOI final | 69.530,930 ha (vektor UTM) |
| Rasterisasi pusat piksel | 69.531,12 ha |

Batas daratan ADM2 dipakai sebagai proxy garis pantai. Perluasan lokal mengakomodasi referensi historis yang terlewat. AOI final digunakan pada seluruh tahun dan pilot 2019/2022/2025. Selisih kecil luas vektor/raster berasal dari rasterisasi pusat piksel; gunakan denominator raster untuk coverage raster. Luas GEE UTM yang dicatat 69.530,92953354493 ha, konsisten dengan GeoPandas pada tiga desimal.

![AOI kandidat](../outputs/maps/aoi_candidate.png)

![AOI revisi](../outputs/maps/aoi_revised.png)

## 4. Validasi referensi dan ketersediaan citra

| Tahun | Granule Sentinel-2 | GMW total (ha) | Dalam admin (ha) | Luar admin (ha) | Luar AOI (ha) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 2019 | 110 | 2736.708 | 2136.118 | 600.590 | 0 | PASS |
| 2020 | 112 | 2922.011 | 2215.104 | 706.907 | 0 | PASS |
| 2021 | 111 | 3021.177 | 2259.846 | 761.331 | 0 | PASS |
| 2022 | 111 | 3140.941 | 2264.883 | 876.058 | 0 | PASS |
| 2023 | 110 | 3256.685 | 2280.149 | 976.536 | 0 | PASS |
| 2024 | 111 | 3453.386 | 2377.054 | 1076.332 | 0 | PASS |
| 2025 | 136 | 3807.612 | 2666.005 | 1141.606 | 0 | PASS |

Seluruh geometri referensi valid; 801 granule merupakan ketersediaan sebelum cloud masking, bukan jumlah citra bebas awan. Luas GMW adalah luas referensi yang dipotong pada AOI tetap, bukan hasil klasifikasi RF. Area luar admin tidak boleh diklaim sebagai wilayah resmi kabupaten. GMW dipakai pula untuk refinement AOI sehingga perbandingan peta tidak independen.

## 5. Script dan artefak

| Modul | Fungsi |
| --- | --- |
| `prepare_aoi` | Ekstraksi batas administratif |
| `prepare_coastal_aoi` | Buffer koridor pesisir |
| `refine_coastal_aoi` | Penyesuaian kandidat dengan referensi |
| `prepare_reference`, `validate_reference` | Potong dan cek referensi tujuh tahun |
| `visualize_aoi`, `visualize_reference` | Peta pemeriksaan AOI/referensi |
| `test_gee` | Uji akses, luas UTM, dan ketersediaan Sentinel-2 |

Bukti: [AOI final](../data/processed/aoi/aoi.geojson), [reference_area.csv](../data/processed/reference/reference_area.csv), [reference_validation.csv](../data/processed/reference/reference_validation.csv), [peta AOI](../outputs/maps/aoi_interactive.html), [peta referensi](../outputs/maps/reference_interactive.html), [konfigurasi](../config/project.json). File raw global tidak ikut Git.

## 6. Cara verifikasi (bukan menjalankan ulang seluruh penelitian)

Dari root projek dengan lingkungan Python yang sudah dipasang:

```powershell
python -m src.validate_reference
```

Untuk pemroses yang memiliki akses GEE sendiri, `python -m src.test_gee` memerlukan `.env` dan autentikasi. Pengguna WebGIS dengan paket data siap pakai **tidak memerlukan akses GEE**. Reproduksi AOI dari raw hanya pada workspace terpisah; lihat [RUNBOOK.md](RUNBOOK.md). Jangan mengubah AOI atau konfigurasi terkunci.

## 7. Serah terima dan pekerjaan tersisa

- [x] AOI, shapefile, grid, referensi tahunan, koneksi GEE dan ketersediaan Sentinel-2.
- [x] Input digunakan oleh preprocessing, sampling dan klasifikasi seluruh tahun.
- [ ] Konfirmasi versi rilis geoBoundaries, tanggal akses dan lisensi setiap sumber pada [sources.csv](../data/metadata/sources.csv), termasuk bukti atribusi.
- [ ] Pastikan backup raw, raster, metadata ekspor dan data privat tersedia sesuai kebijakan akses.

Lanjut ke [A2 — Preprocessing](PROGRESS_A2.md).

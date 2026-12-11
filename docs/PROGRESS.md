# Progres penelitian A1–A6


| Tahap | PIC awal | Hasil aktual | Dokumentasi |
| --- | --- | --- | --- |
| A1 | Mufid Dhamarjati Kusuma | AOI, referensi, grid dan akses GEE selesai | [A1](PROGRESS_A1.md) |
| A2 | Tanti Eka Lestari | 7 komposit V2 lolos QA numerik | [A2](PROGRESS_A2.md) |
| A3 | Nicolaus Narindra Lianto | 3376 sampel final; review visual sebagian | [A3](PROGRESS_A3.md) |
| A4 | Zaka Ahmad Ghofari | S0/S1, lock, test S1; S2 eksploratif, semua raster lolos QA | [A4](PROGRESS_A4.md) |
| A5 | Dimas Hafid Fathoni | Analisis S1/S2, 29 peta dan 9 grafik S2 | [A5](PROGRESS_A5.md) |
| A6 | Rasyid Tri Sasongko | WebGIS S1/S2, production build berhasil | [A6](PROGRESS_A6.md) |

## Bukti pengujian dan publikasi

- Python `compileall` berhasil; `pytest -v`: 4 passed, 2 PendingDeprecationWarning Rasterio (37,63 s).
- TypeScript dan Vite production build berhasil: 72 modul, 3,51 s.
- Sembilan commit teknis dan dokumentasi telah tersinkron sampai `ec41d02`; README berikutnya sudah tersedia di branch `main`.
- Data WebGIS di luar Git; pengguna demo mengikuti [panduan WebGIS](../README.md#cara-menjalankan-webgis).

## Pekerjaan yang masih terbuka

Metadata tanggal akses/lisensi, pemeriksaan visual seluruh peta, uji penerimaan browser dan demo clone bersih pada laptop lain, backup data privat, laporan serta presentasi. S2 belum memiliki test independen. Lihat [FINAL_STATUS.md](FINAL_STATUS.md), [TODO.md](../TODO.md) dan [LIMITATIONS.md](LIMITATIONS.md).

Riwayat tahap awal: [log progres sebelum perapian](https://github.com/mufid2618/Project_PJJ_Kel4/blob/593d8e2/docs/PROGRESS.md).

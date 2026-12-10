# Decision log

| ID | Status | Keputusan | Alasan / bukti |
|---|---|---|---|
| D01 | Final (user) | Judul Gresik 2019–2025, Sentinel-2 NDVI/EVI RF GEE | Judul disepakati |
| D02 | Final (user) | Sprint 7 hari; hosting opsional | Batas waktu |
| D03 | Final untuk run awal | AOI koridor Gresik daratan/Bawean, 5 km/1 km + padding lokal GMW 500 m; pilot temporal 2019/2022/2025 | AOI 69.530,930 ha; validasi referensi dan GEE UTM |
| D04 | Konfigurasi awal | Mei–Oktober; Cloud Score+ 0.60; min 3; 20 m UTM 49S | 801 granule tersedia; masking/coverage masih perlu QA H2 |
| D05 | Usulan | RF 100 trees; S0 vs S1, seed 42, split blok | Freeze H3 |
| D06 | Rencana | Web statis lokal, tanpa backend/database | Hemat waktu |
| D07 | Final (user) | Tanpa QGIS; Python, GEE, Folium/Matplotlib untuk pengolahan dan peta | Script dan peta QA tersedia |
| D08 | Final (user, 2026-12-10) | Mufid mengerjakan teknis seluruh bagian; PIC awal tetap dipakai untuk pengelompokan; IAM anggota ditunda | Instruksi pengguna; kontribusi aktual dicatat terpisah |

Catat tanggal, PIC, perubahan config, bukti, dampak dan reviewer setiap keputusan. Jangan ubah grid/model diam-diam.

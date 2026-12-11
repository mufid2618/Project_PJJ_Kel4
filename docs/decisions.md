# Decision log — keputusan teknis

| ID | Keputusan | Dasar/implikasi |
| --- | --- | --- |
| D01 | Gresik 2019–2025, Sentinel-2 NDVI/EVI RF GEE | Judul disepakati |
| D02 | Sprint awal 7 hari, hosting opsional | Lingkup penelitian |
| D03 | AOI proxy ADM2 5 km/1 km + padding GMW 500 m | 69.530,930 ha vektor |
| D04 | Mei–Oktober, Cloud Score+ 0,60, min 3, 20 m UTM 49S | Parameter final V2 setelah QA |
| D05 | RF 100 trees seed 42, split blok 1 km | S0/S1 terkontrol |
| D06 | WebGIS statis tanpa backend/database | Penyajian hasil lokal |
| D07 | Tanpa QGIS | Python/GEE/Folium/Matplotlib |
| D08 | PIC awal tetap; pelaksana teknis aktual tercatat terpisah | IAM anggota ditunda |
| D09 | Mask absolut penyebut EVI >0,20 | Keputusan empiris QA, bukan standar universal |
| D10 | Lock S1 dengan validation pilot sebelum test | Jangan ubah input/hash |
| D11 | Normalisasi NaN seluruh band menjadi -9999 | Pertahankan raster asli |
| D12 | Analisis common valid area | NoData tidak dihitung loss |
| D13 | S2 terpisah, fitur elevasi dan slope SRTM | Tidak hard threshold, tidak test baru |
| D14 | Paket pro dan pro_s2, S2 default | S1 test dan S2 validation berbeda |
| D15 | Raw, raster besar, task JSON, test privat, data web generate di-ignore | Backup terpisah |
| D16 | Distribusi demo via GitHub + Google Drive | Pengguna demo tanpa Python/GEE |

Rincian bukti: [A1–A6](PROGRESS.md), [eksperimen](EXPERIMENT_TOPOGRAPHY.md), [hasil](RESULTS.md). Perubahan metodologi memerlukan run baru terdokumentasi, bukan mengedit input terkunci.

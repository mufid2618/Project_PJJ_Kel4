# Mangrove Gresik — Project Penginderaan Jarak Jauh Kelompok 4 IF-A

**Analisis Spasial-Temporal Perubahan Luas dan Kondisi Vegetasi Mangrove di Pesisir Kabupaten Gresik Tahun 2019–2025 Menggunakan Citra Sentinel-2, Indeks NDVI dan EVI, serta Algoritma Random Forest Berbasis Google Earth Engine.**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Google Earth Engine](https://img.shields.io/badge/Google%20Earth%20Engine-Remote%20Sensing-4285F4)
![React](https://img.shields.io/badge/React-18-087EA4?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-1.9-199900?logo=leaflet&logoColor=white)

Projek penelitian penginderaan jauh untuk memetakan persebaran mangrove, menganalisis perubahan luas, serta mengamati kondisi vegetasi secara spasial dan temporal di pesisir daratan Kabupaten Gresik dan Pulau Bawean. Hasil pengolahan citra dan analisis statistik disajikan melalui peta ilmiah, grafik, tabel, dan **WebGIS interaktif**.

**[Repository GitHub](https://github.com/mufid2618/Project_PJJ_Kel4) · [Unduh data WebGIS (Google Drive)](https://drive.google.com/drive/folders/12gVDrZVyTuQtTMJmfCj220JJIb5afRGe?usp=sharing) · [Hasil penelitian](docs/RESULTS.md) · [Panduan reproduksi](docs/FINAL_RUNBOOK.md)**

## Daftar isi

- [Cara menjalankan WebGIS](#cara-menjalankan-webgis)
- [Tentang penelitian](#tentang-penelitian)
- [Fitur WebGIS](#fitur-webgis)
- [Data dan teknologi](#data-dan-teknologi)
- [Metodologi penelitian](#metodologi-penelitian)
- [Hasil penelitian](#hasil-penelitian)
- [Struktur repository](#struktur-repository)
- [Menjalankan pipeline penelitian](#menjalankan-pipeline-penelitian)
- [Dokumentasi](#dokumentasi)
- [Tim dan pembagian tugas](#tim-dan-pembagian-tugas)
- [Keterbatasan dan status projek](#keterbatasan-dan-status-projek)
- [Referensi dan atribusi](#referensi-dan-atribusi)

## Cara menjalankan WebGIS

> **Untuk anggota kelompok, dosen, atau pengguna yang hanya ingin menjalankan website:** cukup gunakan source code dari GitHub dan paket data WebGIS siap pakai dari Google Drive. Tidak perlu Python, QGIS, akun Google Earth Engine, database, backend Python, training ulang, atau unduhan raster TIFF penelitian.

### 1. Persiapan

- [Git](https://git-scm.com/downloads) untuk clone repository (opsional jika mengunduh ZIP source code dari GitHub).
- [Node.js](https://nodejs.org/) — disarankan Node.js 22 LTS yang kompatibel dengan Vite 6; npm sudah disertakan bersama Node.js.
- Browser modern (Chrome, Edge, Firefox, atau sejenisnya).
- Koneksi internet untuk instalasi dependency, unduhan data, dan basemap satelit/peta dasar online.
- [Visual Studio Code](https://code.visualstudio.com/) opsional sebagai editor.

Periksa instalasi melalui terminal:

```powershell
git --version
node --version
npm --version
```

### 2. Clone repository

Buka PowerShell atau terminal VS Code pada lokasi tempat projek akan disimpan:

```powershell
git clone https://github.com/mufid2618/Project_PJJ_Kel4.git
cd Project_PJJ_Kel4
```

Jika sudah memiliki repository, gunakan `git pull origin main` setelah memastikan perubahan lokal aman. Alternatif tanpa Git: unduh source code melalui menu **Code → Download ZIP** pada halaman repository, extract, dan buka folder hasil extract.

### 3. Unduh dan pasang data WebGIS

**[Buka folder Google Drive — Data WebGIS Mangrove Gresik](https://drive.google.com/drive/folders/12gVDrZVyTuQtTMJmfCj220JJIb5afRGe?usp=sharing)**

1. Unduh paket data WebGIS dari tautan tersebut (ZIP atau folder data yang tersedia).
2. Extract jika berbentuk ZIP.
3. Salin folder `data` yang memuat `pro` dan `pro_s2` ke dalam `Project_PJJ_Kel4/web/public/`.
4. Jika hasil unduhan langsung berisi `pro` dan `pro_s2`, buat folder `web/public/data/`, lalu salin kedua folder itu ke dalamnya.
5. Pertahankan seluruh isi masing-masing paket, termasuk manifest, overlay peta, GeoJSON, tabel, dan file pendukung. Jangan hanya menyalin `manifest.json`.

Pastikan struktur akhirnya **tepat seperti ini**:

```text
Project_PJJ_Kel4/
└── web/
    ├── package.json
    ├── package-lock.json
    ├── src/
    └── public/
        ├── images/                    # Aset dari GitHub
        │   ├── SOURCE.md
        │   └── mangrove-gresik.jpg
        └── data/                      # Data dari Google Drive
            ├── pro/                   # S1 original (baseline)
            │   ├── manifest.json
            │   └── ...                # Overlay dan data pendukung
            └── pro_s2/                # S2 (topografi)
                ├── manifest.json
                └── ...                # Overlay, tabel, visualisasi
```

**Penting:** folder yang dibutuhkan adalah `web/public/data/`, bukan `data/` di root penelitian. Hindari folder ganda `web/public/data/data/`. Data hasil generate sengaja tidak disimpan di Git karena `.gitignore`; clone GitHub saja belum menyediakan overlay dan statistik untuk WebGIS.

Periksa dari root projek:

```powershell
Test-Path web/public/data/pro/manifest.json
Test-Path web/public/data/pro_s2/manifest.json
```

Kedua perintah harus menghasilkan `True`. Pemeriksaan ini hanya memastikan manifest ada, bukan memastikan seluruh file overlay lengkap.

### 4. Instal dependency dan jalankan

Dari root projek:

```powershell
cd web
npm ci
npm run dev
```

`npm ci` memasang dependency berdasarkan `package-lock.json` yang tersedia di repository. Instalasi hanya diperlukan pada setup awal atau ketika lockfile berubah.

Buka **[http://localhost:5173](http://localhost:5173)** di browser. Jika port tersebut sedang digunakan, ikuti URL yang ditampilkan Vite pada terminal. Biarkan terminal tetap berjalan selama menggunakan WebGIS; tekan `Ctrl + C` untuk menghentikannya.

Untuk menjalankan lagi pada kesempatan berikutnya, cukup masuk ke folder `web` dan jalankan `npm run dev`.

### 5. Build dan preview produksi (opsional)

Dari folder `web/` setelah dependency dan paket data tersedia:

```powershell
npm run build
npm run preview
```

Build menjalankan pemeriksaan TypeScript dan menghasilkan website statis di `web/dist/`. Buka URL preview yang muncul pada terminal (umumnya `http://localhost:4173`). Preview ini untuk pengujian lokal, bukan publikasi hosting otomatis.

### 6. Menggunakan website

- Buka halaman **Beranda** untuk melihat ringkasan penelitian. Model S2 merupakan pilihan default.
- Pilih **S1 — Baseline** atau **S2 — Topografi** untuk membandingkan hasil pemetaan.
- Pada halaman **Peta**, pilih tahun 2019–2025, wilayah daratan Gresik/Bawean/seluruh AOI, layer, basemap, dan transparansi overlay sesuai kontrol yang tersedia.
- Gunakan halaman **Analisis** untuk membaca tren luas, indeks vegetasi, perubahan tutupan, dan statistik regional.
- Gunakan halaman **Evaluasi** untuk memahami metrik dan confusion matrix; bedakan test S1 dari validation S2.
- Halaman **Metodologi**, **Data**, dan **Tentang** menyediakan penjelasan metode, unduhan artefak yang tersedia, dan informasi penelitian.

### Troubleshooting

| Masalah | Solusi |
| --- | --- |
| `npm` atau `node` tidak dikenali | Instal Node.js, kemudian buka ulang terminal. |
| `npm ci` gagal | Pastikan sedang berada di folder `web/`, versi Node kompatibel, koneksi internet tersedia, dan package-lock.json tidak rusak. |
| Manifest tidak ditemukan / data tidak muncul | Periksa kedua path manifest pada langkah 3, struktur folder, dan isi lengkap paket data. Jangan menjalankan exporter Python jika hanya ingin membuka demo. |
| S1 atau S2 kosong saat dipilih | Pastikan masing-masing paket `pro/` dan `pro_s2/` tersedia lengkap. |
| Peta satelit tidak muncul | Periksa koneksi internet dan akses tile provider. Data overlay lokal berbeda dari basemap online. |
| Port 5173 sedang dipakai | Gunakan URL alternatif yang dicetak oleh Vite. |
| Perubahan data tidak terlihat | Muat ulang halaman dan periksa bahwa paket yang digunakan sesuai versi source code. Build ulang jika menggunakan production preview. |

## Tentang penelitian

Mangrove merupakan vegetasi pesisir yang memiliki peran ekologis penting. Pemetaan multitemporal membantu mengamati persebaran dan perubahan tutupan mangrove. Penelitian ini menggunakan komposit Sentinel-2 tahunan dengan periode pengamatan konsisten untuk mengurangi pengaruh awan dan mempelajari perubahan tutupan dalam tujuh tahun.

Tujuan penelitian:

1. Memetakan persebaran dan luas mangrove tahunan 2019–2025 pada AOI tetap.
2. Mengidentifikasi gain, loss, stable mangrove, dan perubahan bersih pada piksel valid bersama.
3. Menganalisis NDVI/EVI sebagai indikator kehijauan spektral vegetasi mangrove.
4. Membandingkan penggunaan band spektral, indeks vegetasi, serta fitur topografi dalam Random Forest.
5. Menyajikan hasil pemetaan, evaluasi, dan statistik melalui WebGIS lokal.

| Parameter | Keterangan |
| --- | --- |
| Wilayah | Pesisir daratan Gresik, Pulau Bawean, dan pulau sekitar dalam AOI penelitian |
| Periode | 2019–2025 (7 tahun) |
| Musim pengamatan | Mei–Oktober setiap tahun |
| Luas AOI vektor | 69.530,930 ha |
| Luas AOI berdasarkan pusat piksel | 69.531,12 ha |
| Grid analisis | 20 × 20 meter (0,04 ha/piksel) |
| Sistem koordinat | WGS 84 / UTM zone 49S (EPSG:32749) |
| Klasifikasi | 0 = non-mangrove; 1 = mangrove |
| Algoritma | Google Earth Engine Smile Random Forest, 100 trees, seed 42; model dilatih per tahun |

AOI adalah koridor studi pesisir, bukan batas administrasi resmi. Delineasi menggunakan batas daratan ADM2 sebagai proxy garis pantai, buffer 5 km ke darat dan 1 km ke laut, serta penyesuaian lokal 500 m berdasarkan referensi GMW.

## Fitur WebGIS

| Fitur | Deskripsi |
| --- | --- |
| Dashboard | Ringkasan luas, indeks vegetasi, perubahan, dan evaluasi berdasarkan hasil aktual |
| Pemilihan model | S1 original sebagai baseline dan S2 sebagai model pemetaan eksploratif utama |
| Peta interaktif | Leaflet, basemap Esri World Imagery atau OpenStreetMap, batas AOI dan overlay regional |
| Layer penelitian | Klasifikasi mangrove, NDVI, EVI, perubahan dan kesesuaian RF–GMW sesuai ketersediaan paket |
| Analisis temporal | Tren 2019–2025, luas teramati, common valid area, gain/loss, dan perubahan bersih |
| Analisis regional | Daratan Gresik dan Bawean |
| Evaluasi | Metrik klasifikasi, confusion matrix, serta perbandingan eksperimen |
| Data penelitian | Unduhan artefak dan visualisasi yang tercantum dalam paket data |
| Arsitektur | Frontend statis, tanpa login, database atau API backend analisis |

Overlay peta merupakan raster tampilan yang direproyeksi ke EPSG:3857. Luas dan statistik ilmiah dihitung sebelumnya dari raster analitis 20 m, bukan dari gambar di layar. Basemap satelit bukan komposit Sentinel-2 tahunan penelitian.

## Data dan teknologi

### Sumber data

| Dataset | Fungsi | Sumber |
| --- | --- | --- |
| Sentinel-2 Level-2A SR Harmonized | Citra multispektral utama, 801 granule sebelum masking | [GEE — Sentinel-2 SR](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) |
| Cloud Score+ | Penyaringan awan dan kualitas piksel | [GEE — Cloud Score+](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_CLOUD_SCORE_PLUS_V1_S2_HARMONIZED) |
| Global Mangrove Watch v4.1.12 | Referensi delineasi, label dan perbandingan spasial | [Zenodo](https://zenodo.org/records/21346457) |
| geoBoundaries ADM2 Indonesia | Batas wilayah dan persiapan AOI | [geoBoundaries](https://www.geoboundaries.org/api/current/gbOpen/IDN/ADM2/) |
| SRTM DEM | Elevasi dan kemiringan lereng untuk S2 | [GEE — SRTM](https://developers.google.com/earth-engine/datasets/catalog/USGS_SRTMGL1_003) |

Rujukan dataset terperinci: [docs/DATA.md](docs/DATA.md). Verifikasi tanggal akses dan ketentuan lisensi masing-masing sumber sebelum redistribusi data mentah.

### Teknologi

- **Pengolahan citra dan model:** Python 3.11, Google Earth Engine, Smile Random Forest.
- **Analisis geospasial:** GeoPandas, Shapely, Rasterio, NumPy, Pandas, Matplotlib, Folium.
- **Frontend WebGIS:** React 18, TypeScript, Vite 6, Leaflet, React Leaflet, CSS.
- **Penyimpanan dan kolaborasi:** GeoTIFF, GeoJSON, GeoPackage, CSV, JSON, PNG, Git/GitHub, Google Drive.

## Metodologi penelitian

```mermaid
flowchart TD
    A[Persiapan AOI dan referensi GMW] --> B[Sentinel-2 SR dan Cloud Score+]
    A --> C[Sampling dan split blok spasial]
    B --> D[Komposit tahunan, NDVI, EVI]
    C --> E[Eksperimen RF S0 dan S1]
    D --> E
    E --> F[Model lock S1, test referensi, ekspor dan QA]
    F --> G[Audit spasial Bawean dan topografi]
    G --> H[S2: tambahan elevasi dan slope]
    C --> H
    D --> H
    H --> I[Validation berpasangan, ekspor dan QA S2]
    F --> J[Analisis spasial-temporal S1 dan S2]
    I --> J
    J --> K[Peta, grafik dan tabel ilmiah]
    J --> L[Exporter data WebGIS]
    L --> M[React TypeScript Leaflet]
```

1. **AOI dan referensi:** persiapan koridor pesisir yang sama untuk seluruh tahun dan pemotongan referensi GMW.
2. **Preprocessing:** Sentinel-2 SR, Cloud Score+ `cs_cdf >= 0.60`, masking SCL dan tepi citra, scaling reflektansi, komposit median musiman serta minimum tiga observasi valid. EVI menggunakan mask penyebut absolut >0,20 sebagai keputusan QA empiris.
3. **Indeks vegetasi:** NDVI = (NIR − Red)/(NIR + Red); EVI = 2,5 × (NIR − Red)/(NIR + 6 × Red − 7,5 × Blue + 1). Indeks dihitung dari reflektansi yang telah diskalakan.
4. **Sampling:** 3.376 sampel final (2.028 train, 670 validation, 678 test), pemisahan blok spasial 1 km yang konsisten lintas tahun. Label terutama berasal dari GMW, dengan review visual sebagian train/validation.
5. **Model:** eksperimen S0/S1, lock S1 berdasarkan validation pilot, evaluasi test S1 terhadap label referensi, kemudian eksperimen S2 dengan elevasi dan slope untuk mengurangi kebingungan spektral di Bawean.
6. **Ekspor dan QA:** tujuh raster S1 dan tujuh raster S2 lolos QA numerik; grid, NoData, checksum, kelas, dan kesesuaian fitur diperiksa.
7. **Analisis:** hitung luas dari piksel valid, change detection pada area valid bersama, indeks vegetasi, serta perbandingan spasial dan regional.
8. **Visualisasi:** peta dan grafik ilmiah, lalu generate paket statis WebGIS untuk dua model.

| Skenario | Fitur | Peran |
| --- | --- | --- |
| S0 | B2, B3, B4, B8, B11, B12 (6 fitur) | Pembanding band-only |
| S1 | 6 band + NDVI + EVI (8 fitur) | Baseline terkunci |
| S2 | Fitur S1 + elevasi + slope (10 fitur) | Model pemetaan eksploratif utama |

Perbandingan efek fitur topografi menggunakan **S1 matched** (retraining pada support sampel yang sama) dan S2. S1 matched berbeda dari S1 original; pilihan S1 dalam WebGIS adalah S1 original. S2 tidak menggunakan hard threshold elevasi untuk klasifikasi.

## Hasil penelitian

### Luas mangrove tahunan

| Tahun | S1 original (ha) | S2 (ha) | S2 common valid 7 tahun (ha) | Coverage AOI |
| --- | ---: | ---: | ---: | ---: |
| 2019 | 4.430,52 | 4.265,04 | 3.575,00 | 99,74% |
| 2020 | 4.117,92 | 3.638,20 | 3.311,72 | 99,19% |
| 2021 | 4.811,92 | 4.548,60 | 4.006,80 | 99,34% |
| 2022 | 4.512,32 | 4.411,20 | 4.356,56 | 86,84% |
| 2023 | 4.786,16 | 4.427,28 | 4.062,16 | 97,37% |
| 2024 | 5.075,40 | 4.577,16 | 4.372,08 | 95,77% |
| 2025 | 5.470,72 | 4.826,00 | 4.662,52 | 91,42% |

![Grafik luas mangrove](outputs/experiments/s2_topography/final_figures/charts/01_luas_mangrove.png)

### Perubahan mangrove S2 (2019–2025)

| Parameter | Hasil |
| --- | ---: |
| Area valid bersama kedua tahun | 63.546,24 ha |
| Gain | 2.069,56 ha |
| Loss | 1.200,64 ha |
| Stable mangrove | 2.756,44 ha |
| Net change | **+868,92 ha** |
| Delta NDVI stable mangrove | +0,0972 |
| Delta EVI stable mangrove | +0,0452 |

Pada area valid bersama seluruh tujuh tahun seluas 59.431,08 ha, luas mangrove terpetakan meningkat dari 3.575,00 ha menjadi 4.662,52 ha (+1.087,52 ha atau 30,42%). Ini berbeda dari net change endpoint karena mask perbandingannya berbeda.

![Peta perubahan mangrove 2019–2025](outputs/experiments/s2_topography/final_figures/maps/change_2019_2025.png)

### Evaluasi model

| Evaluasi | Hasil | Interpretasi |
| --- | ---: | --- |
| S0 — Macro F1 rata-rata validation pilot | 93,87% | Tiga tahun pilot |
| S1 original — Macro F1 rata-rata validation pilot | 95,65% | Pemilihan baseline |
| S1 original — Overall Accuracy test | 95,72% (649/678) | Held-out label GMW pada blok terpisah |
| S1 matched — Macro F1 rata-rata validation | 95,07% | Pembanding eksperimen tujuh tahun |
| S2 — Macro F1 rata-rata validation | 95,83% | Eksperimen tujuh tahun |
| S2 — Overall Accuracy validation gabungan | 95,82% (642/670) | Bukan test independen |

S2 meningkatkan rata-rata IoU terhadap GMW di Bawean dari 26,71% menjadi 40,19% (S1 matched versus S2); pada 2025 meningkat dari 32,76% menjadi 60,02%. Prediksi mangrove Bawean pada elevasi >50 m pada 2025 turun dari 456,28 ha menjadi 47,84 ha. Elevasi tersebut hanya indikator diagnostik, bukan batas klasifikasi. IoU daratan Gresik sedikit menurun pada 2021 dan 2022.

![Perbandingan IoU Bawean](outputs/experiments/s2_topography/final_figures/charts/07_iou_bawean.png)

Selengkapnya: [Hasil penelitian](docs/RESULTS.md), [Eksperimen topografi](docs/EXPERIMENT_TOPOGRAPHY.md), [Keterbatasan](docs/LIMITATIONS.md).

## Struktur repository

```text
Project_PJJ_Kel4/
├── README.md
├── TODO.md
├── .gitignore
├── .env.example
├── requirements.txt
├── config/
│   └── project.json                      # Konfigurasi gresik-v2
├── data/
│   ├── raw/                              # Data mentah lokal
│   ├── processed/                        # AOI, referensi, sampel
│   └── metadata/
├── docs/                                 # Dokumentasi penelitian A1–A6
├── src/                                  # Pipeline Python/GEE dan exporter
├── tests/                                # Unit test Python
├── outputs/
│   ├── preview/                          # Komposit V2 (TIFF lokal)
│   ├── rasters/                          # Raster S1 (lokal)
│   ├── models/                           # Model lock S1
│   ├── tables/                           # Statistik, metrik, QA S1
│   ├── maps/                             # Peta QA/audit
│   └── experiments/s2_topography/
│       ├── rasters/                      # Raster ekspor S2 (lokal)
│       ├── pilot_review_YYYY/            # QA dan perbandingan
│       ├── final_analysis/               # Raster lokal, tabel, manifest
│       └── final_figures/                # 29 peta dan 9 grafik
└── web/
    ├── src/                              # React, TypeScript, CSS
    ├── public/
    │   ├── images/                       # Aset tampilan
    │   └── data/                         # Paket demo (Google Drive/lokal)
    │       ├── pro/
    │       └── pro_s2/
    ├── package.json
    └── package-lock.json
```

Struktur ini mencakup file Git dan artefak lokal yang diperlukan. Folder data mentah, raster besar, label test privat, metadata task GEE, `.env`, dependency dan paket web hasil generate tidak ikut Git sesuai aturan ignore. Beberapa hasil tabel, manifest dan visualisasi tersedia langsung di GitHub.

## Menjalankan pipeline penelitian

Bagian ini **khusus pengembang yang ingin mereproduksi atau melanjutkan pemrosesan penelitian**, bukan prasyarat menjalankan WebGIS dengan paket siap pakai.

### Setup lingkungan Python (Windows PowerShell)

Dari root repository:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -v
```

Untuk komputasi cloud GEE saja:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Isi `EE_PROJECT` menggunakan Cloud project GEE milik sendiri yang telah terdaftar, lalu:

```powershell
earthengine authenticate
python -m src.test_gee
```

### Modul utama

| Modul | Fungsi |
| --- | --- |
| `prepare_aoi`, `prepare_coastal_aoi`, `refine_coastal_aoi`, `prepare_reference` | Persiapan AOI dan referensi |
| `preprocess`, `pipeline` | Komposit, masking, indeks, eksperimen dan ekspor GEE |
| `generate_sample_candidates`, `finalize_samples`, `check_samples` | Sampling dan QA dataset |
| `model`, `metrics` | Random Forest dan metrik |
| `normalize_annual_nodata`, `check_annual_rasters` | Normalisasi dan QA raster S1 |
| `analyze`, `analyze_temporal`, `analyze_regional`, `analyze_reference_overlap` | Statistik dan change detection S1 |
| `audit_topography`, `experiment_topography`, `export_topography_pilot`, `extend_topography` | Audit dan pengembangan S2 |
| `analyze_topography_pilot`, `analyze_topography_pilots` | QA dan perbandingan raster eksperimen |
| `analyze_s2_final`, `visualize_s2_final` | Analisis final S2 dan visualisasi |
| `export_web_pro`, `export_web_s2` | Generate paket data WebGIS S1 dan S2 |

**Ikuti [FINAL_RUNBOOK.md](docs/FINAL_RUNBOOK.md) untuk urutan reproduksi lengkap**, pemulihan backup, dan perintah setiap tahapan. Jangan menjalankan ulang seluruh pipeline pada workspace hasil penelitian yang sudah final. Model S1 terkunci menggunakan checksum input; jangan mengubah konfigurasi, dataset, `preprocess.py` atau `model.py` secara sembarangan.

### Generate ulang data WebGIS (opsional, khusus pemilik hasil penelitian)

Jika memiliki raster penelitian lengkap, tabel QA, manifest, konfigurasi terkunci, dan artefak yang diperlukan, jalankan dari root repository:

```powershell
python -m src.export_web_pro
python -m src.export_web_s2
```

Kedua exporter membuat `web/public/data/pro/` dan `web/public/data/pro_s2/`. Exporter tidak diperlukan ketika paket siap pakai dari Google Drive sudah lengkap. Clone bersih dan paket demo tidak cukup untuk mereproduksi seluruh eksperimen GEE: diperlukan backup raster, metadata task S2, sampel test privat, dan data penelitian lainnya. Jangan mendistribusikan token atau credential GEE.

## Dokumentasi

### Dokumen terkini

| Dokumen | Isi |
| --- | --- |
| [FINAL_STATUS.md](docs/FINAL_STATUS.md) | Status, arsitektur dan keputusan penelitian |
| [PROGRESS_A4.md](docs/PROGRESS_A4.md) | Random Forest baseline dan QA raster |
| [EXPERIMENT_TOPOGRAPHY.md](docs/EXPERIMENT_TOPOGRAPHY.md) | Audit dan pengembangan S2 |
| [PROGRESS_A5.md](docs/PROGRESS_A5.md) | Analisis dan visualisasi |
| [PROGRESS_A6.md](docs/PROGRESS_A6.md) | Integrasi WebGIS |
| [RESULTS.md](docs/RESULTS.md) | Hasil dan statistik utama |
| [LIMITATIONS.md](docs/LIMITATIONS.md) | Keterbatasan metodologis |
| [FINAL_RUNBOOK.md](docs/FINAL_RUNBOOK.md) | Reproduksi lengkap dan backup |

### Dokumen historis dan referensi teknis

[PROGRESS.md](docs/PROGRESS.md) · [PROGRESS_A2_A3.md](docs/PROGRESS_A2_A3.md) · [DATA.md](docs/DATA.md) · [PROJECT.md](docs/PROJECT.md) · [ARCHITECTURE.md](docs/ARCHITECTURE.md) · [WORKFLOW.md](docs/WORKFLOW.md) · [RUNBOOK.md](docs/RUNBOOK.md) · [decisions.md](docs/decisions.md) · [TODO.md](TODO.md).

Dokumen historis mencatat rencana dan perkembangan awal. Gunakan README ini untuk menjalankan demo dan FINAL_RUNBOOK untuk pemrosesan penelitian terkini apabila terdapat perbedaan dengan catatan lama. [web/README.md](web/README.md) dan [web/README_S2.md](web/README_S2.md) merupakan catatan pengembangan exporter/frontend; pengguna demo mengikuti panduan root ini.

## Tim dan pembagian tugas

Kelompok 4 IF-A — Program Studi Informatika, Universitas Pembangunan Nasional "Veteran" Yogyakarta.

| Anggota | PIC awal |
| --- | --- |
| Mufid Dhamarjati Kusuma | A1 — AOI, persiapan data dan integrasi |
| Tanti Eka Lestari | A2 — Preprocessing dan indeks vegetasi |
| Nicolaus Narindra Lianto | A3 — Sampling dan validasi |
| Zaka Ahmad Ghofari | A4 — Random Forest |
| Dimas Hafid Fathoni | A5 — Analisis spasial-temporal dan visualisasi |
| Rasyid Tri Sasongko | A6 — WebGIS |

PIC adalah pembagian tanggung jawab awal. Pelaksana teknis aktual yang tercatat dalam dokumentasi penelitian adalah Mufid Dhamarjati Kusuma; tabel tidak mengklaim kontribusi teknis anggota lain tanpa bukti. Kontribusi akademik, review dan presentasi dicatat sesuai pelaksanaan aktual.

## Keterbatasan dan status projek

- Label dan evaluasi sangat bergantung pada GMW; hasil agreement/IoU bukan akurasi independen lapangan. S2 merupakan pengembangan eksploratif dan belum diuji dengan dataset independen baru.
- Cakupan valid berubah antartahun; NoData tidak boleh dianggap non-mangrove atau loss. Common valid area mengurangi perbedaan cakupan, tetapi tidak menghapus seluruh bias temporal.
- Gain/loss merupakan perubahan kelas hasil pemetaan, bukan bukti penyebab perubahan ekologis. NDVI/EVI merupakan indikator spektral, bukan pengukuran langsung kesehatan, karbon atau biomassa.
- DEM SRTM memiliki resolusi sumber sekitar 30 m; penyelarasan ke grid 20 m tidak menambah resolusi asli. S2 belum menghilangkan seluruh mismatch.
- QA numerik dan unit test menguji konsistensi teknis, bukan kebenaran ilmiah semua prediksi.

**Status teknis per 11 Desember 2026:** preprocessing, sampling, klasifikasi S1/S2, QA tujuh raster per model, analisis, 38 visualisasi S2, dan integrasi kode WebGIS telah selesai secara teknis. Unit test Python: 4 passed (2 warning Rasterio). Production build frontend: berhasil (TypeScript dan Vite). Sembilan commit final telah dipush ke GitHub sampai commit `ec41d02`. Pemeriksaan visual seluruh peta, penerimaan fitur WebGIS melalui browser, kelengkapan metadata/lisensi, dan uji demo menggunakan paket unduhan pada laptop lain masih perlu dikonfirmasi. Lihat [LIMITATIONS.md](docs/LIMITATIONS.md).

## Referensi dan atribusi

- Asy'Ari dkk. (2022). *Mapping mangrove forest distribution on Banten, Jakarta, and West Java Ecotone Zone from Sentinel-2-derived indices using cloud computing based Random Forest*. JPSL, 12(1), 97–111. [DOI: 10.29244/jpsl.12.1.97-111](https://doi.org/10.29244/jpsl.12.1.97-111).
- Sumber citra, DEM, batas wilayah dan referensi GMW tercantum pada bagian data dan [DATA.md](docs/DATA.md).
- Basemap: Esri World Imagery dan OpenStreetMap dengan atribusi pada peta. Basemap adalah data konteks, bukan hasil klasifikasi penelitian.
- Foto banner: Pemerintah Jawa Timur (2023), sebagaimana dicatat dalam [SOURCE.md](web/public/images/SOURCE.md). [Halaman sumber dan lisensi foto](https://commons.wikimedia.org/wiki/File:Mangrove_Ujungpangkah_Gresik.jpg). Periksa kesesuaian foto aktual dan izin distribusinya.

---

**Akses cepat:** [GitHub](https://github.com/mufid2618/Project_PJJ_Kel4) · [Data WebGIS di Google Drive](https://drive.google.com/drive/folders/12gVDrZVyTuQtTMJmfCj220JJIb5afRGe?usp=sharing) · [Cara menjalankan WebGIS](#cara-menjalankan-webgis)

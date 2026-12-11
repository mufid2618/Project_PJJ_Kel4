# Metodologi penelitian aktual

Judul: Analisis Spasial-Temporal Perubahan Luas dan Kondisi Vegetasi Mangrove di Pesisir Kabupaten Gresik Tahun 2019–2025 Menggunakan Citra Sentinel-2, Indeks NDVI dan EVI, serta Algoritma Random Forest Berbasis Google Earth Engine.

Rujukan utama: Asy’Ari dkk. (2022), *Mapping mangrove forest distribution on Banten, Jakarta, and West Java Ecotone Zone from Sentinel-2-derived indices using cloud computing based Random Forest*, JPSL 12(1), 97–111. [DOI](https://doi.org/10.29244/jpsl.12.1.97-111). Penelitian ini mengadaptasi tema dan pendekatan, bukan klaim replikasi identik.

## Pertanyaan penelitian

1. Bagaimana luas dan persebaran mangrove terpetakan pada setiap tahun 2019–2025?
2. Bagaimana gain, loss, stable dan net change pada piksel yang dapat dibandingkan?
3. Bagaimana perubahan NDVI/EVI pada mangrove dan stable mangrove?
4. Apakah indeks spektral meningkatkan macro F1 validation dibanding enam band saja?
5. Pertanyaan eksploratif lanjutan: apakah fitur topografi mengurangi kebingungan spektral, khususnya di Bawean?

## Metode aktual

### A1 — AOI dan referensi

AOI tetap 69.530,930 ha; proxy ADM2, koridor 5 km darat/1 km offshore, penyesuaian lokal 500 m pada gabungan GMW terlewat. Vektor EPSG:4326, grid analisis UTM 49S (EPSG:32749), 20 m. GMW bukan ground truth lapangan. [Detail A1](PROGRESS_A1.md).

### A2 — Preprocessing dan indeks

Sentinel-2 SR Harmonized, 801 granule sebelum mask, periode Mei–Oktober, skala 0,0001, Cloud Score+ cs_cdf ≥0,60; SCL 0,1,3,8,9,10,11 dibuang, mask tepi B8A/B9, komposit median, minimum 3 observasi. Band kontinu bilinear pada grid tetap. Mask bersama enam band dan indeks. NDVI = (NIR−Red)/(NIR+Red); EVI = 2,5(NIR−Red)/(NIR+6Red−7,5Blue+1); mask absolut penyebut EVI >0,20 merupakan hasil QA empiris, bukan standar universal. [Detail A2](PROGRESS_A2.md).

### A3 — Sampling dan pemisahan spasial

3500 kandidat, 500 per tahun; label GMW, buffer interior 20 m untuk mangrove, jarak ≥60 m untuk non-mangrove. Blok 1 km, split deterministik lintas tahun. Setelah QA 2028 train, 670 validation, 678 test. 279 train/val diterima visual; test seluruhnya turunan GMW. [Detail A3](PROGRESS_A3.md).

### A4 — Random Forest dan topografi

RF Smile 100 trees, seed 42, model dilatih per tahun. S0 enam band B2/B3/B4/B8/B11/B12; S1 menambah NDVI/EVI, dipilih berdasarkan macro F1 validation tiga pilot dan dikunci sebelum test. S2 menambah elevasi dan slope SRTM (sekitar 30 m diselaraskan ke 20 m), setelah audit S1. Perbandingan S2 memakai S1 matched dengan support sampel sama. Tidak ada batas elevasi keras, tidak ada test independen S2. [A4](PROGRESS_A4.md), [eksperimen S2](EXPERIMENT_TOPOGRAPHY.md).

### A5 — Analisis spasial-temporal

Area = piksel × 0,04 ha. Luas tahunan teramati harus dibedakan dari common valid tujuh tahun dan endpoint. Gain/loss/stable berdasarkan piksel valid bersama; NoData bukan loss. NDVI/EVI dihitung pada mangrove terprediksi; delta stable pada piksel mangrove yang tetap. Regional daratan/Bawean dipisahkan lintang −6,4° sebagai zona geografis, bukan batas resmi. IoU mengukur kesesuaian peta terhadap GMW, bukan akurasi lapangan. [A5](PROGRESS_A5.md), [hasil](RESULTS.md).

### A6 — Penyajian

WebGIS menggunakan paket overlay dan statistik hasil komputasi, bukan melakukan training atau mengakses GEE di browser. [A6](PROGRESS_A6.md). Laporan dan interpretasi harus menyebut [keterbatasan](LIMITATIONS.md).

# Metodologi penelitian

Judul: Analisis Spasial-Temporal Perubahan Luas dan Kondisi Vegetasi Mangrove di Pesisir Kabupaten Gresik Tahun 2019-2025 Menggunakan Citra Sentinel-2, Indeks NDVI dan EVI, serta Algoritma Random Forest Berbasis Google Earth Engine.

Jurnal utama: Asy'Ari dkk. (2022), *Mapping mangrove forest distribution on Banten, Jakarta, and West Java Ecotone Zone from Sentinel-2-derived indices using cloud computing based Random Forest*, JPSL 12(1), 97–111. [DOI](https://doi.org/10.29244/jpsl.12.1.97-111). Tim wajib membaca metode lengkap sebelum menyatakan replikasi parameter. Pengembangan: AOI pesisir Gresik, multi-temporal 2019–2025, perbandingan fitur band-only vs band+NDVI/EVI, change detection dan visualisasi lokal.

## Pertanyaan penelitian
1. Berapa luas dan persebaran mangrove terpetakan tiap tahun?
2. Di mana gain/loss/stable dan perubahan bersih 2019–2025 pada piksel valid bersama?
3. Bagaimana perubahan NDVI/EVI pada mangrove, terutama stable mangrove?
4. Apakah NDVI/EVI meningkatkan macro F1 validation dibanding band saja?

Hipotesis: indeks spektral membantu pemisahan mangrove/non-mangrove. Arah perubahan luas tidak ditetapkan terlebih dahulu.

## Metode
Parameter preprocessing dan RF berikut adalah rancangan yang harus diuji; belum merupakan hasil eksperimen aktual.
- AOI tetap: koridor pesisir Gresik daratan, Bawean dan pulau sekitar seluas 69.530,930 ha. Delineasi Python memakai gabungan batas daratan ADM2 sebagai proxy garis pantai, buffer 5 km inland dan 1 km offshore serta perluasan lokal 500 m terhadap gabungan referensi GMW yang terlewat di dalam admin. Bukan batas resmi/garis pantai aktual; sebagian AOI di luar admin. Penggunaan GMW untuk penyesuaian cakupan perlu dicatat sebagai keterbatasan independensi. Pilot temporal 2019/2022/2025 pada AOI tetap. Jangan membatasi pada extent mangrove satu tahun. Grid UTM 49S EPSG:32749, 20 m; bukan resolusi 10 m murni.
- Sentinel-2 L2A SR Harmonized, band B2 B3 B4 B8 B11 B12 (10/20 m); periode Mei–Oktober sama setiap tahun; Cloud Score+ `cs_cdf >= 0.60`, SCL 0,1,3,8,9,10,11 dibuang, minimum 3 observasi bersih. QA coverage dan visual wajib, pengaruh pasang surut tetap dicatat. Continuous band menggunakan bilinear saat reproyeksi, mask nearest. Skala reflektansi 0.0001. Median komposit, kemudian indeks.
- NDVI=(NIR−Red)/(NIR+Red). EVI=2.5×(NIR−Red)/(NIR+6×Red−7.5×Blue+1). Gunakan reflectance, mask denominator mendekati nol, jangan clip EVI secara arbitrer. Indeks adalah indikator spektral kehijauan, bukan pengukuran kesehatan, biomassa atau usia langsung.
- Label 0 non-mangrove (air, tambak, vegetasi darat, lahan terbuka, bangunan), 1 mangrove. GMW bertahun sama sebagai rujukan training; interpretasi visual dan referensi independen bertanggal untuk test bila tersedia. Bagi blok spasial tetap train/val/test; blok sama tidak boleh pindah split lintas tahun. Catat ambiguitas, support, label source. Hindari titik berdekatan lintas split bila mungkin.
- RF GEE Smile 100 trees seed 42. Eksperimen S0 enam band, S1 enam band+NDVI/EVI, pakai mask dan sampel sama. Pilih rata-rata macro F1 val 2019/2022/2025, tie pilih S0. Freeze konfigurasi sebelum test. Train per tahun; tidak ada test masuk training. Laporkan metrik test per tahun dan confusion matrix. Bila rujukan tidak independen, laporkan agreement bukan validasi lapangan.
- Klasifikasi raster tahunan 0/1, NoData -9999. Area = jumlah piksel × 400 m² / 10000 (ha). Luas tahunan teramati bukan estimasi total bebas bias awan; bandingkan coverage. Endpoint gunakan piksel valid bersama, gain/loss/net dan stable. Mean delta NDVI/EVI pada stable mangrove; jangan hitung masked sebagai nol. Area akurasi-adjusted opsional, bukan klaim dari hitungan piksel mentah.
- Output: peta komposit/indeks/klasifikasi/perubahan, grafik tren, tabel akurasi, laporan, script, video. WebGIS lokal tambahan, tidak menggantikan laporan.

## Risiko 7 hari
Pilot 3 epoch lebih dulu, tetapi target final 7 epoch. Jika gagal cakupan/label, dokumentasikan sebab; prioritaskan endpoint dan minta persetujuan dosen untuk lingkup revisi. Jangan interpolasi atau mengarang hasil. Tambahan indeks NDMI/MNDWI, tuning luas, perbandingan SVM, hosting ditunda.

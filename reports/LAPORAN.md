# Template laporan akhir (belum ada hasil)

## Abstrak
Diisi setelah eksperimen.
## 1 Pendahuluan — A1
## 2 Tinjauan pustaka dan jurnal acuan — semua
## 3 Metode — A1–A4

### 3.1 Sampel referensi dan evaluasi klasifikasi (A3)

**Draf metode.** Rancangan ini menggunakan pilot 2019, 2022, dan 2025 sebelum perluasan ke seluruh tahun 2019–2025. Titik diperiksa pada komposit Sentinel-2 per tahun dalam grid UTM zona 49S (EPSG:32749) berukuran 20 m. Pemeriksaan visual menggunakan RGB dan warna semu, dengan jumlah observasi valid dan mask untuk menilai apakah piksel layak dipakai. [Metodologi proyek](../docs/PROJECT.md#metode) · [Sentinel-2 Surface Reflectance Harmonized](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED)

Kelas `1` mewakili mangrove dan kelas `0` mewakili tutupan lain, termasuk air terbuka, tambak, vegetasi darat, lahan terbuka, dan bangunan. Poligon Global Mangrove Watch (GMW) versi 4.1.12 pada tahun yang sama digunakan untuk mengarahkan pemilihan sebagian kandidat mangrove. Interpretasi kelas juga mempertimbangkan bentuk dan konteks objek. Titik dengan awan, bayangan, perbedaan antarsumber, atau potensi campuran kelas pada satu piksel ditinjau ulang sebelum diberi label. Untuk setiap titik dan tahun, dicatat koordinat, `sample_id`, `class_id`, `block_id`, sumber bertanggal, dan tingkat keyakinan. [GMW versi 4.1.12](https://doi.org/10.5281/zenodo.21346457) · [Kontrak sampel](../docs/DATA.md#kontrak-input)

Titik dikelompokkan dalam blok spasial tetap berukuran 1 km pada EPSG:32749. Hash blok dengan seed `42` menentukan pembagian mendekati 60% latih, 20% validasi, dan 20% uji. Seluruh titik dalam blok yang sama mendapat pembagian yang sama lintas tahun. Sebelum pemodelan, periksa duplikasi, kebocoran blok, serta jumlah label tiap kelas, tahun, dan bagian. Data validasi digunakan untuk pemilihan konfigurasi model. Data uji disimpan terpisah untuk evaluasi setelah konfigurasi dikunci. [Implementasi pembagian](../src/split_samples.py) · [Pemeriksaan sampel](../src/check_samples.py) · [Roberts dkk. (2017)](https://doi.org/10.1111/ecog.02881)

Untuk titik uji, utamakan rujukan terpisah yang memiliki tanggal, koordinat, dan ketelitian spasial yang memadai. Foto organisme mendukung keberadaan individu pada tanggal pengamatan. Penetapan kelas satu piksel juga memerlukan bukti cakupan tajuk atau tutupan di sekelilingnya. Jika rujukan uji hanya memakai GMW atau citra Sentinel-2 yang berkaitan dengan data pemodelan, laporkan hasil sebagai kesesuaian terhadap referensi tersebut dan jelaskan keterbatasannya. [Rancangan pelabelan dan evaluasi](../docs/PROJECT.md#metode)

Evaluasi per tahun menggunakan confusion matrix dengan baris kelas rujukan dan kolom kelas prediksi. Metrik yang dilaporkan meliputi akurasi keseluruhan, kappa, macro F1, serta precision, recall, dan F1 kelas mangrove. Catat juga jumlah titik uji yang diminta, jumlah titik valid, serta selisihnya untuk menunjukkan jumlah titik yang tidak menghasilkan prediksi valid. [Implementasi metrik](../src/metrics.py) · [Tahapan evaluasi](../docs/RUNBOOK.md)

## 4 Hasil dan pembahasan — A3–A6
Masukkan tabel coverage, metrik test, luas dan perubahan, peta, grafik serta keterbatasan. Tidak ada angka dummy.
## 5 Kesimpulan — semua
## Daftar pustaka
## Lampiran
Script, config, sumber label, task log, kontribusi, link video.

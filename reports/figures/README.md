# Visualisasi pendukung laporan

Jalankan dari root `Project_PJJ_Kel4` setelah mengaktifkan `.venv` yang sudah tersedia:

```powershell
python -m src.visualize_report
```

Default: peta sampel dan GMW tahun 2025, keluaran PNG 300 dpi. Pilihan:

```powershell
python -m src.visualize_report --year 2019
python -m src.visualize_report --year 2022 --dpi 150
```

Tidak perlu GEE, `.env`, raster TIFF, atau koordinat test privat. Semua input utama adalah file yang sudah dilacak Git. Jangan mengubah model, data terkunci, atau mengulang training. Menjalankan script kembali mengganti gambar generik dengan nama yang sama di `reports/figures/`, tetapi tidak mengganti gambar dari tahun lain yang memiliki nama tahun atau gambar asli di `outputs/`.

## Daftar gambar (default)

| File | Bab | Jenis dan sumber |
|---|---|---|
| `bab_3/diagram_alir_penelitian.png` | III | Konseptual: alur A1–A6 |
| `bab_3/peta_lokasi_penelitian.png` | III | Aktual: AOI dan admin; keseluruhan dan detail dua wilayah, bukan inset Provinsi Jawa Timur |
| `bab_3/peta_referensi_gmw_2025.png` | III | Aktual: GeoPackage GMW 2025 |
| `bab_3/diagram_preprocessing.png` | III | Konseptual: `src/preprocess.py`, konfigurasi V2 |
| `bab_3/distribusi_sampel_2025.png` | III | Aktual: train dan val tahun 2025 saja, per kelas dan wilayah |
| `bab_3/spatial_block_splitting.png` | III | Konseptual: blok 1 km, bukan lokasi blok aktual |
| `bab_3/skenario_random_forest.png` | III | Konseptual: fitur dan voting RF S0/S1/S2 |
| `bab_3/arsitektur_webgis.png` | III | Konseptual: GEE dan Python offline untuk hasil; aplikasi statis |
| `bab_4/komposisi_dataset.png` | IV | Aktual: `outputs/tables/final_sample_counts.csv` |
| `bab_4/confusion_matrix_s1.png` | IV | Aktual: gabungan held-out test S1, label GMW |
| `bab_4/confusion_matrix_s1_tahunan.png` | IV | Aktual: metrik test S1 per tahun |

Peta menggunakan pembagian wilayah geografis lintang -6,4°, bukan batas administratif kedua zona. GMW bukan ground truth lapangan independen. Matriks S1 bukan matriks uji S2. Diagram konsep diberi keterangan yang membedakan dari peta aktual.

## Screenshot yang perlu diambil manual

Simpan di `bab_4/screenshots/`: Beranda, Peta (S2 dan bila perlu S1), Analisis, Evaluasi, Metodologi, Data/Unduhan. Ambil dari WebGIS yang berjalan dengan data aktual. Jangan memakai mockup. Untuk contoh review sampel, gunakan HTML review train/val lokal (jangan test), simpan screenshot tanpa data privat yang tidak diperlukan. Peta lokasi yang dihasilkan memiliki overview AOI dan panel detail; jika dosen mewajibkan inset provinsi, tambahkan dari batas provinsi aktual yang terverifikasi.

## Pemeriksaan

Pastikan teks dan legenda terbaca pada ukuran cetak, peta memakai AOI final, jumlah dataset 3.376 (train 2.028, val 670, test 678) dan pooled S1 649/678 = 95,72%. Script memvalidasi jumlah train/val, ID unik, blok train/val, serta konsistensi matriks dengan jumlah test agregat. Ini bukan pengganti QA ilmiah atau validasi lapangan.

Pengujian pembuatan paket: kompilasi Python dan eksekusi 11 PNG pada fixture menggunakan sampel eligible dari CSV QA, metrik agregat penelitian dan geometri AOI/GMW sintetis khusus uji. Tidak ada gambar fixture yang disertakan. Eksekusi dengan GeoJSON/GPKG asli harus dilakukan di workspace penelitian.

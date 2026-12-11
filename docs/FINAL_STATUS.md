# Status final penelitian — 11 Desember 2026

Dokumen ini memperbarui status dalam log historis PROGRESS.md dan PROGRESS_A2_A3.md, tanpa menghapus bukti serta keputusan lama. Sumber: terminal pelaksana, tabel hasil yang ditampilkan, pemeriksaan visual audit dan kode repository; bukan audit langsung seluruh file lokal.

| Bagian | PIC awal | Status terkini | Pelaksana teknis aktual |
|---|---|---|---|
| A1 AOI/setup | Mufid Dhamarjati Kusuma | AOI, referensi, akses GEE selesai; metadata lisensi/tanggal akses perlu cek | Mufid |
| A2 preprocessing | Tanti Eka Lestari | V2 tujuh tahun QA numerik PASS | Mufid |
| A3 sampling | Nicolaus Narindra Lianto | 3.376 sampel final; review visual sebagian, test GMW-derived | Mufid |
| A4 RF | Zaka Ahmad Ghofari | S0/S1 eksperimen, S1 test, S2 eksploratif dan semua ekspor QA selesai | Mufid |
| A5 analisis | Dimas Hafid Fathoni | Statistik S1/S2, 38 visualisasi S2 dihasilkan; inspeksi final belum dikonfirmasi | Mufid |
| A6 WebGIS | Rasyid Tri Sasongko | Kode S1/S2 tersedia; build dan demo versi terakhir belum dikonfirmasi | Mufid |

Kontribusi nonteknis dan review anggota lain belum diverifikasi. Akses IAM anggota ditunda. Jangan mengklaim PIC sebagai pelaksana aktual.

## Arsitektur terkini

```mermaid
flowchart TD
 A[ADM2 + GMW + AOI tetap] --> B[Sentinel-2 V2: mask, median, indeks]
 A --> C[Label blok spasial train/val/test]
 B --> D[RF S0 dan S1]
 C --> D
 D --> E[Lock S1 dan evaluasi test referensi]
 E --> F[Ekspor dan QA S1]
 F --> G[Audit spasial dan topografi]
 G --> H[RF S2: tambahan elevasi dan slope]
 B --> H
 C --> H
 H --> I[Validation berpasangan dan ekspor tujuh tahun]
 I --> J[QA dan analisis lokal S2]
 F --> K[Analisis lokal S1]
 J --> L[Peta ilmiah dan tabel]
 K --> L
 L --> M[Exporter overlay EPSG:3857 dan manifest]
 M --> N[React TypeScript Leaflet]
```

## Keputusan lanjutan (tambahan decision log)
- D09: gresik-v2 mempertahankan threshold cloud 0,60, minimum 3 observasi dan mask penyebut EVI absolut >0,20. Bukan ambang EVI universal.
- D10: lock S1 berdasarkan macro F1 validation pilot; hasil test tidak digunakan untuk lock awal. S1 tetap utuh.
- D11: perbaikan representasi NaN ke -9999 hanya pada piksel tidak valid; raster asli disimpan dan checksum diperiksa.
- D12: gunakan common valid area untuk perubahan; NoData tidak dihitung loss.
- D13: eksperimen S2 terpisah dengan SRTM elevasi/slope sebagai fitur, bukan hard threshold. Pemilihan S2 untuk pemetaan eksploratif dilakukan setelah audit S1; bukan evaluasi test baru.
- D14: dua paket web lokal, pro (S1) dan pro_s2 (S2); S2 default. Metrik validation dan test diberi label berbeda.
- D15: data besar, test lokal, metadata task ekspor, dan data web generate tidak masuk Git; arsipkan untuk reproduksi. Commit sumber, ringkasan dan visualisasi terpilih setelah pengecekan.

## Pekerjaan final yang belum terkonfirmasi
1. Inspeksi peta S2 final: klasifikasi, change, indeks, overlap, NoData, koordinat/legenda.
2. Uji `npm run build` dan demo S1/S2: model, tahun, layer, region, angka, unduhan dan atribusi foto/basemap.
3. Lengkapi metadata sumber; validasi lisensi foto banner aktual.
4. Backup artefak lokal dan task JSON; jalankan uji terbaru; stage terpilih, periksa diff, commit/push.
5. Laporan, slide dan demo; batasan S2 tetap ditampilkan.

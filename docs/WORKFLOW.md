# Workflow 7 hari

Gunakan `TODO.md` sebagai backlog. Branch per PIC, PR kecil dengan reviewer. Mulai dari `main` terbaru; `git switch -c feat/nama-tugas`; commit dengan ID (contoh `feat: A2-02 mask clouds`); `git push -u origin feat/nama-tugas`. PR berisi perubahan, cara menguji, file output (link storage bila besar), screenshot/QA, kendala. Jangan commit test labels sebelum lock. Tidak ada force push main. Standup 10–15 menit per hari: selesai, target, blocker, bantuan. H1 freeze kontrak, H3 freeze model, H5 freeze output, H6 freeze fitur, H7 hanya perbaikan kritis.

## Prioritas dan mitigasi
- P0: proposal, data, preprocessing, indeks, RF, test, perubahan, peta, laporan, video. P1: web lokal; P2: hosting/fitur tambahan. Jika H3 pilot gagal, seluruh anggota bantu data/sampling, jangan menambah fitur web. Jika GEE task lambat, prioritaskan 2019 dan 2025, lalu tahun tengah; catat missing epoch dan konsultasikan penyesuaian.
- Cek input, hasil, NoData, coverage, split, data source dan task status. Test lokal `python -m pytest -q`; UI `npm run build`; test manual dari clean clone. Hasil nyata harus bisa dibandingkan dengan QGIS dan tabel. Simpan data besar terpisah dengan checksum, daftar path, hak akses; jangan commit kunci/akun.

## Laporan/video
A1 pendahuluan, AOI, integrasi; A2 data/preprocessing/indeks; A3 sampling/akurasi; A4 model/eksperimen; A5 hasil peta/statistik/pembahasan; A6 WebGIS dan demo. Semua review kesimpulan, keterbatasan, referensi, kontribusi. Video: pembuka topik, jurnal dan AOI, preprocessing, model dan evaluasi, hasil perubahan, demo jika siap, kesimpulan. Durasi mengikuti dosen; jangan mengarang hasil atau menyatakan hosting wajib. Backup laporan dan video sebelum deadline.

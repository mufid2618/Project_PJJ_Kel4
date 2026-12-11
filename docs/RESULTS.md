# Hasil penelitian — S1 baseline dan S2 topografi

Angka bersumber dari output terminal analisis final 11 Desember 2026. Titik adalah pemisah desimal. Luas adalah hitungan piksel 20 × 20 m (0,04 ha) pada AOI dan mask valid, bukan estimasi luas terkoreksi akurasi. S2 adalah model pemetaan eksploratif utama.

## Luas dan cakupan

| Tahun | Coverage (%) | S1 teramati (ha) | S2 teramati (ha) | S2 common 7 tahun (ha) | S2 mainland (ha) | S2 Bawean (ha) |
|---|---:|---:|---:|---:|---:|---:|
| 2019 | 99.7356 | 4430.52 | 4265.04 | 3575.00 | 3006.00 | 1259.04 |
| 2020 | 99.1867 | 4117.92 | 3638.20 | 3311.72 | 2947.04 | 691.16 |
| 2021 | 99.3395 | 4811.92 | 4548.60 | 4006.80 | 3499.24 | 1049.36 |
| 2022 | 86.8393 | 4512.32 | 4411.20 | 4356.56 | 3755.48 | 655.72 |
| 2023 | 97.3666 | 4786.16 | 4427.28 | 4062.16 | 3646.32 | 780.96 |
| 2024 | 95.7681 | 5075.40 | 4577.16 | 4372.08 | 4051.68 | 525.48 |
| 2025 | 91.4225 | 5470.72 | 4826.00 | 4662.52 | 4352.88 | 473.12 |

S2: selisih luas teramati +560,96 ha (13,15%); pada common valid tujuh tahun 59.431,08 ha (85,47% AOI grid), +1.087,52 ha (30,42%). Common area mengurangi pengaruh missing coverage, tetapi tidak mewakili seluruh AOI secara acak. Penurunan 2022 pada luas teramati berbalik menjadi kenaikan pada cakupan tetap; 2023 arah sebaliknya. Tren regional teramati tidak boleh dianggap change detection tanpa mask bersama.

## Change detection endpoint

| Kategori | S1 (ha) | S2 (ha) |
|---|---:|---:|
| Comparable | 63546.24 | 63546.24 |
| Gain | 2446.36 | 2069.56 |
| Loss | 1035.52 | 1200.64 |
| Stable mangrove | 3024.36 | 2756.44 |
| Stable non | 57040.00 | 57519.60 |
| Net | 1410.84 | 868.92 |

S2 pada endpoint common: awal 3957,08 ha, akhir 4826,00 ha (+21,96%). Kode change 0 stable non, 1 gain, 2 loss, 3 stable mangrove, -9999 NoData. Gain/loss adalah perubahan kelas terpetakan, bukan bukti sebab ekologis. Net bukan penjumlahan net pasangan dengan cakupan berbeda.

## Indeks vegetasi S2

| Tahun | NDVI teramati | EVI teramati | NDVI common | EVI common |
|---|---:|---:|---:|---:|
| 2019 | .680663 | .438385 | .652271 | .415434 |
| 2020 | .728972 | .456227 | .720005 | .450041 |
| 2021 | .689565 | .424764 | .670696 | .410736 |
| 2022 | .741757 | .447280 | .740538 | .446667 |
| 2023 | .703817 | .419130 | .690551 | .410022 |
| 2024 | .700825 | .430320 | .695402 | .427783 |
| 2025 | .715968 | .436149 | .712225 | .433309 |

Indeks pada piksel yang diklasifikasikan mangrove masing-masing tahun. Stable mangrove endpoint S2 delta NDVI +0,0971965 dan EVI +0,0451839. Stable S1 +0,0884653 dan +0,0428924. Kehijauan spektral bukan bukti langsung kesehatan, biomassa, atau umur.

## Interpretasi

Topografi memperbaiki kewajaran spasial Bawean, tetapi mismatch tetap ada. S2 validation 95,83% macro F1 rata-rata dan 95,82% OA pooled; S1 test 95,72% agreement. Jangan menggabungkan keduanya sebagai skor uji model akhir. Lihat EXPERIMENT_TOPOGRAPHY dan LIMITATIONS. Angka regional S2 change endpoint harus dibaca dari `regional_change_pairs.csv`, bukan diperkirakan dari selisih luas teramati.

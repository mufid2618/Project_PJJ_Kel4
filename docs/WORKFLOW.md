# Workflow pemeliharaan dan finalisasi

Tahapan A1–A6 telah menghasilkan luaran teknis. [TODO](../TODO.md) adalah checklist akhir; [PROGRESS](PROGRESS.md) adalah status per bagian. Riwayat sprint awal disimpan dalam Git. PIC adalah pembagian awal; kontribusi aktual hanya dicatat dengan bukti.

## Aturan pemeliharaan

1. Backup hasil dan data privat. Jangan edit input lock S1/S2 tanpa run baru.
2. Untuk perubahan dokumentasi/frontend, gunakan `git status`, staging selektif, `git diff --cached --check`, `git diff --cached --stat`.
3. Python: `python -m compileall -q src`, `python -m pytest -v`. Frontend: `cd web`, `npm ci`, `npm run build`; uji browser bila menyentuh UI.
4. Jangan commit `.env`, credential, test privat, raster besar, metadata task, atau `web/public/data/`. Cek daftar file dan izin distribusi. Tidak perlu force push.
5. Untuk reproduksi gunakan [FINAL_RUNBOOK](FINAL_RUNBOOK.md); untuk demo tanpa komputasi gunakan [web/README.md](../web/README.md).

## Luaran akademik

Periksa visualisasi, metodologi, metadata, laporan, slide, demo dan tanya jawab. Nyatakan bahwa S2 validation eksploratif; tidak memiliki test independen baru. Jangan mengklaim semua label diverifikasi atau semua anggota mengerjakan teknis tanpa catatan. Rujukan lama: [workflow sprint](https://github.com/mufid2618/Project_PJJ_Kel4/blob/593d8e2/docs/WORKFLOW.md).

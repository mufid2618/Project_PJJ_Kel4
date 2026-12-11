# WebGIS S1 / S2

Merge this patch with the existing repository. Existing photo, package.json, package-lock.json and S1 exporter remain untouched. App defaults to S2. Run from root:

```powershell
python -m src.export_web_pro # only if S1 data not already generated
python -m src.export_web_s2
cd web
npm run build
npm run dev
```

S2 data goes into web/public/data/pro_s2, S1 uses pro. Both are generated locally. S2 is exploratory validation (670 samples), S1 held-out reference agreement (678 samples); do not compare those metrics as a controlled experiment. Paired validation table compares S1 matched/S2. Map layers are reprojected display rasters, not scientific area calculations. Figures are copied from final_figures when available.

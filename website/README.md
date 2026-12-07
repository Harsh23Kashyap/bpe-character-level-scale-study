# Study site

Static site for this study: the paper, the reproduction of its Table 3 prompt metrics, the model-size extension and a prompt explorer over the 30 evaluation prompts.

- `npm ci && npm run build` writes `dist/` (`index.html`, `404.html`, `data.json`). `build/project_data.py` builds `public/data.json` from the validated results and stops if a validation did not pass or an input hash changed.
- `npm run check` compares every projected field back to `claims.json`, the per-prompt result files and the medians in `results/extension/analysis.json`.
- `python3 website/tools/check_export.py <export.json>`, run from the package folder, checks a record exported from the explorer against `dist/data.json`.
- `SITE_BASE` sets the base path at build time; the default is relative (`./`).
- QA: `cd ../../toolkit/qa && node qa.mjs <package folder>`, configured by `qa.config.json`.

Design: `UI-SPEC.md`, `palette.json` (contrast pairs), `design-entry.json`, review in `UNSLOP_REVIEW.md`.

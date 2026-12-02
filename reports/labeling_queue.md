# Labelling queue: egypt_labs (not generated yet)

The Egypt lab reports were not available in the workspace where this was prepared, so the 40-report sample has not been drawn. In the repo, run:

```bash
python scripts/datasets/inspect_truth.py data/egypt_labs      # confirm there are no label files
python scripts/datasets/make_labeling_queue.py --src data/egypt_labs --n 40 --seed 20261202
```

That overwrites this file with the 40 picks, stratified by scan type (pdf-to-image, scanner-scanned, mobile-scanned). It also creates one truth stub per report in `data/truth/egypt_labs/` with `status: todo`.

Rules:
- `todo` → `draft`: optional vision-model pre-fill, **only after you add API keys and confirm**. No API credits were used here.
- `draft` → `verified`: you checked every field against the image by hand. Review at least 10.
- Only `verified` truth counts toward accuracy scores.

If the scan types are not in the folder or file names, edit `SCAN_TYPES` at the top of the script. It warns when files fall into `unknown`.

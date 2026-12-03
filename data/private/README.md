# Your own documents (optional)

Put **consented, de-identified** documents here to evaluate the service on real cases. Everything in this
folder except this README, `truth_template.json`, `LABELING.md` and `truth.example.json` is git-ignored.

**Nothing here is ever sent to a model provider unless you set `ALLOW_PRIVATE_DATA=true` in `.env`.**
(The part-1 name `MEDREC_ALLOW_PRIVATE_TO_PROVIDERS=1` is still accepted.) Dry runs and the mock provider never
send anything anywhere.

1. Remove names, national ID / Iqama numbers, MRNs, phone numbers and addresses before adding a file.
2. Copy the file in, e.g. `data/private/p001.pdf` (PDF, DOCX, JPG, PNG, HEIC, WEBP or TIFF).
3. Copy `truth_template.json` to `p001.truth.json` and fill it **exactly as printed** (see `LABELING.md` for
   the lab fields; medications follow the same rule: `frequency` as printed, e.g. `1+0+1`; `null` when not printed).
4. Set `"status": "verified"` only after checking every field against the document. Only `verified` counts.
5. Run: `make eval-ingestion DATASETS=private DRY_RUN=1` (no API calls), then without `DRY_RUN` once keys
   and `ALLOW_PRIVATE_DATA=true` are set.

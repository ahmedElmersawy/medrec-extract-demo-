"""Sample briefs of the made-up test patients -> services/brief/samples/ (git-ignored). For the doctor review.

    make brief-samples                 # each patient in its own language, plus p01/p02/p03 in all three
    python services/brief/tools/make_samples.py --out DIR
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (HERE.parent / "tests", HERE.parent, ROOT / "services" / "record", ROOT):
    sys.path.insert(0, str(p))

from brief.build import build_brief
from brief.pdf import render
from brief.translate import mock
from brief_helpers import AS_OF_DATE, request_for
from patients import PATIENTS


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=HERE.parent / "samples")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for p in PATIENTS:
        if "error" in p.expect:
            continue
        langs = ["en", "ar", "both"] if p.pid[:3] in ("p01", "p02", "p03") else [p.options.get("language", "both")]
        for lang in langs:
            c = build_brief(request_for(p, language=lang), as_of=AS_OF_DATE, translate=mock)
            pdf, pages, _ = render(c)
            f = a.out / f"{p.pid}_{lang}.pdf"
            f.write_bytes(pdf)
            print(f"{f.name}: {pages} pages")
    # DRAFT (D128): allergies and conditions from the documents, for the doctor review only
    from test_recorded import P as recorded
    for lang in ("en", "ar", "both"):
        c = build_brief(request_for(recorded, language=lang, show_recorded_allergies_conditions=True),
                        as_of=AS_OF_DATE, translate=mock)
        pdf, pages, _ = render(c)
        f = a.out / f"draft_recorded_allergies_conditions_{lang}.pdf"
        f.write_bytes(pdf)
        print(f"{f.name}: {pages} pages")


if __name__ == "__main__":
    main()

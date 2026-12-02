#!/usr/bin/env python3
"""Check whether PDFs have a usable text layer, with Arabic-specific checks.

For each PDF it runs `pdftotext -layout` (poppler-utils) and reports:
  chars              non-whitespace characters extracted
  has_text           chars > 50
  arabic_ratio       share of letters that are Arabic
  pres_forms_ratio   share of Arabic chars in presentation-form blocks
                     (U+FB50-FDFF, U+FE70-FEFF). A high value usually means
                     glyphs were extracted instead of letters, so search and copy break.
  reversed_hint      among frequent Arabic words (من، في، تاريخ، المريض...),
                     the share found spelled backwards (a sign of visual-order text)
  junk_ratio         share of characters from scripts that should not be there
                     (CJK, private use, replacement char)
  verdict            ok | no_text | suspect_broken

Usage:
    python scripts/datasets/check_text_layer.py data/external/**/*.pdf --csv reports/text_layer.csv
"""
from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

AR = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]")
PRES = re.compile(r"[ﭐ-﷿ﹰ-﻿]")
JUNK = re.compile(r"[぀-ヿ一-鿿-�]")
LETTER = re.compile(r"[^\W\d_]", re.UNICODE)
AR_WORD = re.compile(r"[ء-ي]{2,}")
# Frequent words in Arabic medical documents. If their reversed spellings dominate,
# the text layer is in visual (right-to-left stored left-to-right) order.
COMMON = ["من", "في", "على", "إلى", "الى", "تاريخ", "التاريخ", "الصفحة", "صفحة", "المريض", "اسم",
          "النتيجة", "نتيجة", "التحليل", "تحليل", "الدم", "الطبيب", "المختبر", "مستشفى", "رقم", "العمر"]


def extract(pdf: Path) -> str:
    try:
        out = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"],
                             capture_output=True, timeout=120)
    except FileNotFoundError:
        sys.exit("pdftotext not found: install poppler-utils")
    return out.stdout.decode("utf-8", errors="replace")


def analyse(text: str) -> dict:
    stripped = re.sub(r"\s+", "", text)
    letters = LETTER.findall(text)
    ar = AR.findall(text)
    words = Counter(AR_WORD.findall(text))
    fwd = sum(words[w] for w in COMMON)
    bwd = sum(words[w[::-1]] for w in COMMON)
    r = dict(
        chars=len(stripped),
        arabic_ratio=round(len(ar) / max(len(letters), 1), 3),
        pres_forms_ratio=round(len(PRES.findall(text)) / max(len(ar), 1), 3),
        reversed_hint=round(bwd / max(fwd + bwd, 1), 3),
        junk_ratio=round(len(JUNK.findall(text)) / max(len(stripped), 1), 3),
    )
    r["has_text"] = r["chars"] > 50
    if not r["has_text"]:
        r["verdict"] = "no_text"
    elif r["pres_forms_ratio"] > 0.3 or r["reversed_hint"] > 0.2 or r["junk_ratio"] > 0.01:
        r["verdict"] = "suspect_broken"
    else:
        r["verdict"] = "ok"
    return r


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs", nargs="+", type=Path)
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()
    rows = []
    for pdf in args.pdfs:
        r = dict(file=str(pdf), **analyse(extract(pdf)))
        rows.append(r)
        print(f"{r['verdict']:15s} chars={r['chars']:<7} ar={r['arabic_ratio']:<6} "
              f"pres={r['pres_forms_ratio']:<6} rev={r['reversed_hint']:<6} junk={r['junk_ratio']:<6} {pdf}")
    if args.csv and rows:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()

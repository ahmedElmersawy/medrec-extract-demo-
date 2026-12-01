"""Snapshot visual results + test logs into test_results/<milestone>/ (tracked in git).

    uv run python -m tools.capture_results --milestone m2

m2 writes:
  preview.png                     contact sheet of all 25 documents (page 1)
  documents/<doc>_p<N>.jpg        every page, with the TRUTH box of every lab value drawn in green
  checks/*.png                    zoomed crops used to verify Arabic rendering, poor photos, the 13.5 trap
  pytest.txt                      full test-suite output at capture time
  README.md                       index of everything above
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pymupdf

REPO = Path(__file__).resolve().parent.parent
SYN = REPO / "data" / "synthetic"
OUT_ROOT = REPO / "test_results"
GREEN = (40, 160, 40)
DOC_DPI = 90
JPEG_Q = 78


def page_images(path: Path, dpi: int = DOC_DPI) -> list[np.ndarray]:
    """BGR images of every page of a PDF or a JPG."""
    if path.suffix.lower() == ".jpg":
        img = cv2.imread(str(path))
        scale = 1100 / max(img.shape[:2])
        return [cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)]
    out = []
    for page in pymupdf.open(path):
        pix = page.get_pixmap(dpi=dpi, alpha=False)
        rgb = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3)
        out.append(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    return out


def draw_truth(img: np.ndarray, results: list[dict], page: int) -> np.ndarray:
    img = img.copy()
    h, w = img.shape[:2]
    for r in results:
        if r["page"] != page or not r.get("bbox"):
            continue
        x0, y0, x1, y1 = r["bbox"]
        p0, p1 = (int(x0 * w) - 2, int(y0 * h) - 2), (int(x1 * w) + 2, int(y1 * h) + 2)
        cv2.rectangle(img, p0, p1, GREEN, 2)
        cv2.putText(img, r["tid"], (p1[0] + 3, p1[1] - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, GREEN, 1, cv2.LINE_AA)
    return img


def crop_around(path: Path, bbox: list[float], page: int, dpi: int, pad: tuple[float, float]) -> np.ndarray:
    img = page_images(path, dpi)[page - 1]
    h, w = img.shape[:2]
    x0, y0, x1, y1 = bbox
    px, py = pad
    return img[max(0, int((y0 - py) * h)):int((y1 + py) * h), max(0, int((x0 - px) * w)):int((x1 + px) * w)]


def capture_m2(out: Path) -> list[tuple[str, str]]:
    truths = {json.loads(p.read_text())["document_id"]: json.loads(p.read_text())
              for p in sorted(SYN.glob("*.truth.json"))}
    if not truths:
        sys.exit("No dataset found: run `uv run python -m dataset.generate --seed 42` first.")
    index: list[tuple[str, str]] = []

    shutil.copy(SYN / "preview.png", out / "preview.png")
    index.append(("preview.png", "Contact sheet: page 1 of all 25 synthetic documents."))

    docs = out / "documents"
    docs.mkdir()
    for doc_id, t in truths.items():
        for pno, img in enumerate(page_images(SYN / t["file"]), start=1):
            name = f"{doc_id}_p{pno}.jpg"
            cv2.imwrite(str(docs / name), draw_truth(img, t["results"], pno), [cv2.IMWRITE_JPEG_QUALITY, JPEG_Q])
    index.append(("documents/", "Every page of every document; green box = truth location of each lab value "
                                "(label = truth `tid` in `<doc>.truth.json`)."))

    checks = out / "checks"
    checks.mkdir()
    ar = SYN / truths["06_digital_ar_en"]["file"]
    ar_img = page_images(ar, 130)[0]
    cv2.imwrite(str(checks / "arabic_render_06_header_table.png"), ar_img[: int(ar_img.shape[0] * 0.37)])
    index.append(("checks/arabic_render_06_header_table.png",
                  "Arabic shaping + RTL check (doc 06): joined letters, RTL labels, Arabic-Indic digits, `٫`, "
                  "and Arabic-digit ranges that read right-to-left (trap `arabic_digit_range_rtl`)."))

    t10 = truths["10_scanned_en"]
    hgb = next(r for r in t10["results"] if r["test_name_canonical"] == "hemoglobin")
    cv2.imwrite(str(checks / "trap_13_5_scanned_10.png"),
                draw_truth(crop_around(SYN / t10["file"], hgb["bbox"], 1, 200, (0.25, 0.04)), [], 1))
    index.append(("checks/trap_13_5_scanned_10.png", "Trap `ocr_13_5`: hemoglobin 13.5 on the harshest scan (doc 10)."))

    for doc_id in ("18_photo_en", "19_photo_ar_en"):
        img = page_images(SYN / truths[doc_id]["file"])[0]
        h = img.shape[0]
        cv2.imwrite(str(checks / f"poor_photo_{doc_id[:2]}.png"), img[int(h * 0.12):int(h * 0.5)])
    index.append(("checks/poor_photo_18.png, poor_photo_19.png",
                  "The two deliberately poor photos, cropped: blurred and low-contrast but still human-readable."))

    t03 = truths["03_digital_en"]
    crp = next(r for r in t03["results"] if r["value_raw"] == "<0.5")
    cv2.imwrite(str(checks / "trap_less_than_0_5_doc03.png"),
                crop_around(SYN / t03["file"], crp["bbox"], 1, 160, (0.45, 0.03)))
    index.append(("checks/trap_less_than_0_5_doc03.png", "Trap `less_than_0_5`: CRP printed as `<0.5` (doc 03)."))

    t20 = truths["20_multipage_en"]
    index.append((f"documents/20_multipage_en_p{t20['blank_pages'][0]}.jpg", "Trap `blank_page`: the blank last page."))
    return index


def run_pytest(out: Path) -> str:
    res = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:warnings"], cwd=REPO,
                         capture_output=True, text=True)
    (out / "pytest.txt").write_text(res.stdout + res.stderr, encoding="utf-8")
    return res.stdout.strip().splitlines()[-1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--milestone", required=True, choices=["m2"])
    args = ap.parse_args(argv)
    out = OUT_ROOT / args.milestone
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    index = {"m2": capture_m2}[args.milestone](out)
    summary = run_pytest(out)
    manifest = json.loads((SYN / "manifest.json").read_text())
    lines = [f"# {args.milestone.upper()} results", "",
             f"Dataset seed: `{manifest['seed']}` · generator v{manifest['generator_version']} · "
             f"regenerate with `uv run python -m tools.capture_results --milestone {args.milestone}`", "",
             f"**Tests:** `{summary}` (full log: [pytest.txt](pytest.txt))", "",
             "| File | What it shows |", "|---|---|"]
    lines += [f"| `{f}` | {d} |" for f, d in index]
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    print(f"{out.relative_to(REPO)}: {sum(1 for p in out.rglob('*') if p.is_file())} files, "
          f"{size / 1e6:.1f} MB · {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

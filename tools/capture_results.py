"""Snapshot visual results + test logs into test_results/<milestone>/ (tracked in git).

    uv run python -m tools.capture_results --milestone m2
    uv run python -m tools.capture_results --milestone f0_m2   # Feature 0 service skeleton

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
    index.append(("documents/", ("Every page of every document; green box = truth location of each lab value "
                                "(label = truth `tid` in `<doc>.truth.json`).")))

    checks = out / "checks"
    checks.mkdir()
    ar = SYN / truths["06_digital_ar_en"]["file"]
    ar_img = page_images(ar, 130)[0]
    cv2.imwrite(str(checks / "arabic_render_06_header_table.png"), ar_img[: int(ar_img.shape[0] * 0.37)])
    index.append(("checks/arabic_render_06_header_table.png",
                  ("Arabic shaping + RTL check (doc 06): joined letters, RTL labels, Arabic-Indic digits, `٫`, "
                  "and Arabic-digit ranges that read right-to-left (trap `arabic_digit_range_rtl`).")))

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


def capture_f0_m2(out: Path) -> list[tuple[str, str]]:
    """Feature 0 M2: start the service (no keys -> mock provider), screenshot Swagger UI, save sample JSON."""
    import os
    import time
    import urllib.request

    from playwright.sync_api import sync_playwright

    port, key = 8799, "capture-key"
    env = {**os.environ, "INTERNAL_API_KEY": key, "ANTHROPIC_API_KEY": "", "OPENAI_API_KEY": ""}
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port)],
                            cwd=REPO / "services" / "ingestion", env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1)
                break
            except OSError:
                time.sleep(0.25)
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            pg.goto(f"http://127.0.0.1:{port}/docs")
            pg.wait_for_selector(".opblock", timeout=15000)
            pg.click("#operations-ingestion-ingest_upload_api_v1_ai_ingest_upload_post .opblock-summary")
            pg.wait_for_timeout(800)
            pg.screenshot(path=str(out / "swagger_docs.png"), full_page=True)
            b.close()
        health = urllib.request.urlopen(f"http://127.0.0.1:{port}/health").read().decode()
        sample = subprocess.run(["curl", "-s", "-X", "POST", f"http://127.0.0.1:{port}/api/v1/ai/ingest-upload",
                                 "-H", f"X-Internal-API-Key: {key}", "-F", "include_raw_text=false",
                                 "-F", f"file=@{SYN / '20_multipage_en.pdf'}"], capture_output=True, text=True).stdout
        unauth = subprocess.run(["curl", "-s", "-X", "POST", f"http://127.0.0.1:{port}/api/v1/ai/ingest-upload",
                                 "-F", f"file=@{SYN / '03_digital_en.pdf'}"], capture_output=True, text=True).stdout
    finally:
        proc.terminate()
        proc.wait(timeout=10)
    (out / "health.json").write_text(json.dumps(json.loads(health), indent=2) + "\n", encoding="utf-8")
    (out / "sample_upload_mock.json").write_text(json.dumps(json.loads(sample), indent=2, ensure_ascii=False) + "\n",
                                                 encoding="utf-8")
    (out / "sample_error_401.json").write_text(json.dumps(json.loads(unauth), indent=2) + "\n", encoding="utf-8")
    return [
        ("swagger_docs.png", ("Swagger UI (`/docs`) served by the service with no API keys: upload endpoint, "
                             "X-Internal-API-Key auth, success schema and the error shape for every status code.")),
        ("health.json", "`/health` with no keys: provider fell back to `mock` (D38)."),
        ("sample_upload_mock.json", ("Upload of synthetic `20_multipage_en.pdf` (mock provider, no fixture): per-page "
                                    "routes, fail-closed review reasons, mock warning.")),
        ("sample_error_401.json", "Missing `X-Internal-API-Key` -> 401 in the structured error shape."),
    ]


def _png_b64(img_bgr: np.ndarray, max_w: int = 220) -> str:
    import base64

    scale = max_w / img_bgr.shape[1]
    small = cv2.resize(img_bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return base64.b64encode(cv2.imencode(".png", small)[1].tobytes()).decode()


def _html_screenshot(html: str, path: Path) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1200, "height": 800})
        pg.set_content(html)
        pg.screenshot(path=str(path), full_page=True)
        b.close()


def capture_f0_m3(out: Path) -> list[tuple[str, str]]:
    """Feature 0 M3: router decisions on fixture PDFs, HEIC round trip, text-layer report on synthetic PDFs."""
    import io

    from PIL import Image

    sys.path.insert(0, str(REPO / "services" / "ingestion"))
    from app.services.image_prep import prepare_images

    from medrec.textlayer import classify_page
    from tests import pdf_fixtures as F
    from tests.test_to_heic import _mod as to_heic
    from tests.test_to_heic import upright_page

    cases = [
        ("clean English", [("text", F.EN_LINES, "en")]),
        ("clean Arabic (prose)", [("text", F.AR_PLAIN, "ar")]),
        ("Arabic table rows (any writer)", [("text", F.AR_LINES, "ar")]),
        ("Arabic, reversed (visual order)", [("text", F.reversed_lines(F.AR_LINES), "ar")]),
        ("Arabic, fragmented (Chromium-style)", [("text", F.fragmented_lines(F.AR_LINES), "ar")]),
        ("Arabic, presentation-form glyphs", [("ar_shaped", F.AR_LINES)]),
        ("Arabic with Arabic-Indic digits", [("text", F.with_arabic_indic_digits(F.AR_LINES), "ar")]),
        ("scan, no text layer", [("scan",)]),
        ("scan with OCR text layer", [("ocr_scan", F.EN_LINES)]),
        ("blank page", [("blank",)]),
    ]
    rows = []
    for name, spec in cases:
        page = pymupdf.open(stream=F.build_pdf(spec), filetype="pdf")[0]
        v = classify_page(page)
        pix = page.get_pixmap(dpi=60, alpha=False)
        img = cv2.cvtColor(np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3), cv2.COLOR_RGB2BGR)
        sig = v.signals
        branch = {"text": "pdf_text", "vision": "vision", "blank": "skipped"}[v.kind]
        color = {"pdf_text": "#1a7f37", "vision": "#9a6700", "skipped": "#57606a"}[branch]
        rows.append(f"<tr><td>{name}</td><td><img src='data:image/png;base64,{_png_b64(img, 150)}'></td>"
                    f"<td style='color:{color};font-weight:600'>{branch}</td><td><code>{v.reason}</code></td>"
                    f"<td class=s>chars {sig['chars']} · letter/digit {sig['letter_digit_ratio']} · "
                    f"pres-forms {sig['presentation_form_ratio']} · reversed {sig['reversal_rev']}/fwd {sig['reversal_fwd']}"
                    f" · 1-letter {sig['single_letter_arabic_ratio']} · Arabic-Indic digits {sig['arabic_indic_digits']}"
                    f" · image {sig['image_coverage']}</td></tr>")
    css = ("body{font-family:-apple-system,Helvetica,sans-serif;margin:20px} td,th{border-bottom:1px solid #ddd;"
           "padding:6px 10px;vertical-align:middle;text-align:left} .s{font-size:12px;color:#444} img{border:1px solid #ccc}")
    _html_screenshot(f"<style>{css}</style><h2>Per-page router on fixture PDFs (medrec/textlayer.py)</h2>"
                     "<p>The page image is what a human sees; the route is decided from the <b>text layer</b> "
                     "underneath, which is why the Arabic pages that look fine still go to vision.</p>"
                     "<table><tr><th>fixture</th><th>page</th><th>branch</th><th>reason</th><th>signals</th></tr>"
                     + "".join(rows) + "</table>", out / "router_fixtures.png")

    cells = []
    m = to_heic()
    for tag in (1, 3, 6, 8):
        data = m.make_heic(upright_page(), tag)
        stored = upright_page().rotate(m.ORIENTATIONS[tag], expand=True)
        [prep] = prepare_images(data, kind="heif", max_edge=1568)
        dec = Image.open(io.BytesIO(prep.data))
        pair = []
        for im in (stored, dec):
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            arr = cv2.imdecode(np.frombuffer(buf.getvalue(), np.uint8), cv2.IMREAD_COLOR)
            pair.append(_png_b64(arr, 110))
        cells.append(f"<td><b>EXIF {tag}</b>{' + irot' if tag != 1 else ' (no rotation)'}<br><img src='data:image/png;base64,{pair[0]}'> &rarr; "
                     f"<img src='data:image/png;base64,{pair[1]}'></td>")
    _html_screenshot(f"<style>{css} img{{margin:6px}}</style><h2>HEIC round trip (iPhone-style: irot + EXIF)</h2>"
                     "<p>Left: pixels as stored in the file. Right: after <code>image_prep</code>. The black marker "
                     "must be top-left on every right-hand image: rotated exactly once.</p><table><tr>"
                     + "".join(cells) + "</tr></table>", out / "heic_roundtrip.png")

    subprocess.run([sys.executable, "scripts/datasets/check_text_layer.py", *sorted(str(x.relative_to(REPO)) for x in SYN.glob("*.pdf")),
                    "--pages", "--csv", str(out / "text_layer_synthetic.csv")], cwd=REPO, check=True,
                   capture_output=True)
    return [
        ("router_fixtures.png", ("Per-page route + reason + signals for 9 fixture PDFs (clean EN/AR, reversed, "
                                "fragmented, presentation-form, Arabic-Indic digits, scan, OCR layer, blank).")),
        ("heic_roundtrip.png", "iPhone-style HEIC (irot + EXIF 1/3/6/8): stored pixels vs. prepared image, upright once."),
        ("text_layer_synthetic.csv", ("`check_text_layer.py --pages` on the 25 part-1 synthetic docs (per document "
                                     "and per page). The Chromium-made Arabic PDFs are `suspect_broken`.")),
    ]


def _thumb(path: Path, width: int = 230) -> np.ndarray:
    """First page of a pdf / jpg / heic / docx as a BGR thumbnail (docx: its text, typed onto a card)."""
    from PIL import Image, ImageDraw
    from pillow_heif import register_heif_opener

    register_heif_opener()
    s = path.suffix.lower()
    if s == ".pdf":
        doc = pymupdf.open(path)
        if doc.needs_pass or doc.page_count == 0:
            im = Image.new("RGB", (595, 842), "#eee")
            ImageDraw.Draw(im).text((40, 400), "encrypted / empty", fill="black")
        else:
            pix = doc[0].get_pixmap(dpi=40, alpha=False)
            im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    elif s == ".docx":
        sys.path.insert(0, str(REPO / "services" / "ingestion"))
        from app.services.docx_reader import read_docx

        im = Image.new("RGB", (595, 842), "white")
        txt = read_docx(path.read_bytes()).text
        ImageDraw.Draw(im).multiline_text((30, 30), "[DOCX]\n" + "\n".join(
            line[:70] for line in txt.splitlines()[:40] if line.isascii()), fill="black", spacing=6)
    elif path.stat().st_size == 0 or s not in (".jpg", ".jpeg", ".png", ".heic"):
        im = Image.new("RGB", (595, 842), "#eee")
        ImageDraw.Draw(im).text((40, 400), f"{s} ({path.stat().st_size} bytes)", fill="black")
    else:
        from PIL import ImageOps

        im = Image.open(path)
        im = (im if s == ".heic" else ImageOps.exif_transpose(im)).convert("RGB")
    im.thumbnail((width, int(width * 1.45)))
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)


def _sheet(items: list[tuple[str, Path]], out: Path, cols: int = 5, width: int = 230) -> None:
    tiles = []
    for label, p in items:
        t = _thumb(p, width)
        canvas = np.full((int(width * 1.45) + 34, width + 10, 3), 255, np.uint8)
        canvas[5:5 + t.shape[0], 5:5 + t.shape[1]] = t
        cv2.putText(canvas, label[:34], (5, canvas.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (30, 30, 30), 1,
                    cv2.LINE_AA)
        tiles.append(canvas)
    rows = [np.hstack(tiles[i:i + cols] + [np.full_like(tiles[0], 255)] * (cols - len(tiles[i:i + cols])))
            for i in range(0, len(tiles), cols)]
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85] if out.suffix == ".jpg" else [])


def capture_f0_m5(out: Path) -> list[tuple[str, str]]:
    """Feature 0 M5: contact sheets (redistributable data only), coverage, text-layer, patient-data counts."""
    import csv as _csv
    import random as _random

    man = list(_csv.DictReader((REPO / "data" / "manifest.csv").open(encoding="utf-8")))
    by_ds: dict[str, list[dict]] = {}
    for r in man:
        by_ds.setdefault(r["dataset"], []).append(r)
    rng = _random.Random(20261202)
    committed = {"synthetic", "synthetic_f0", "clinocr"}  # D52: synthetic or redistributable (MIT) only
    items = []
    for ds in sorted(by_ds):
        if ds in committed:
            for r in rng.sample(by_ds[ds], min(3, len(by_ds[ds]))):
                items.append((f"{ds}: {r['doc_type']}/{r['source_format']}", REPO / r["path"]))
    _sheet(items, out / "contact_sheet_3_per_dataset.jpg", cols=3)
    kinds: dict[tuple[str, str], dict] = {}
    for r in by_ds.get("synthetic_f0", []):
        kinds.setdefault((r["doc_type"], r["source_format"]), r)
    _sheet([(f"{k[0]}/{k[1]}", REPO / r["path"]) for k, r in sorted(kinds.items())],
           out / "contact_sheet_f0_types_formats.jpg", cols=6)
    # local-only sheets for data that must not be committed (never opened by the assistant)
    local = REPO / "data" / "external" / "_contact_sheets"
    for ds in sorted(set(by_ds) - committed):
        _sheet([(r["doc_id"], REPO / r["path"]) for r in rng.sample(by_ds[ds], min(3, len(by_ds[ds])))],
               local / f"{ds}.jpg", cols=3)
    for name in ("dataset_coverage.md", "patient_data_check.md", "labeling_queue.md", "text_layer_external.csv"):
        shutil.copy(REPO / "reports" / name, out / name)
    return [
        ("contact_sheet_3_per_dataset.jpg", ("3 random documents from each dataset that may be committed (part-1 "
                                            "synthetic, Feature 0 synthetic, ClinOCR-Bench MIT). Real or eval-only "
                                            "sets get local-only sheets in `data/external/_contact_sheets/` (D52).")),
        ("contact_sheet_f0_types_formats.jpg", "One Feature 0 synthetic document per doc_type × source_format."),
        ("dataset_coverage.md", "Counts per dataset/split/label status and the coverage matrix (thin cells flagged)."),
        ("patient_data_check.md", "Local-OCR patient-identifier counts (no text kept)."),
        ("labeling_queue.md", "The seeded 40-report egypt_labs labelling queue (stubs: todo)."),
        ("text_layer_external.csv", "Per-page text-layer verdicts for external + part-1 synthetic PDFs."),
    ]


def capture_f0_m6(out: Path) -> list[tuple[str, str]]:
    """Feature 0 M6: dry-run plan + estimate for the default real run, and the mock-truth wiring check."""
    import os

    env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY")}
    dry = subprocess.run([sys.executable, "-m", "medrec.eval.ingestion", "--dry-run"], cwd=REPO, env=env,
                         capture_output=True, text=True)
    (out / "dry_run.txt").write_text(dry.stdout.replace(str(REPO), "<repo>"), encoding="utf-8")
    subprocess.run([sys.executable, "-m", "medrec.eval.ingestion", "--provider", "mock-truth"], cwd=REPO, env=env,
                   capture_output=True, text=True, check=True)
    shutil.copy(REPO / "reports" / "ingestion_results.md", out / "mock_truth_results.md")
    shutil.copy(REPO / "reports" / "ingestion_failures.md", out / "mock_truth_failures.md")
    return [
        ("dry_run.txt", ("`make eval-ingestion DRY_RUN=1` with no keys: per-page routes summarised per dataset and the "
                        "ESTIMATED cost of the default real run (held datasets excluded). No API calls.")),
        ("mock_truth_results.md", ("Wiring check: the mock provider answered from the truth files, so every field "
                                  "should score 100 %. NOT model results.")),
        ("mock_truth_failures.md", ("The failures report format (expected vs actual JSON + thumbnail path), from the "
                                   "wiring check.")),
    ]


def run_pytest(out: Path) -> str:
    res = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:warnings"], cwd=REPO,
                         capture_output=True, text=True)
    log = (res.stdout + res.stderr).replace(str(REPO), "<repo>")  # no local user paths in the repo
    (out / "pytest.txt").write_text(log, encoding="utf-8")
    return res.stdout.strip().splitlines()[-1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--milestone", required=True, choices=["m2", "f0_m2", "f0_m3", "f0_m4", "f0_m5", "f0_m6"])
    args = ap.parse_args(argv)
    out = OUT_ROOT / args.milestone
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    index = {"m2": capture_m2, "f0_m2": capture_f0_m2, "f0_m3": capture_f0_m3, "f0_m4": capture_f0_m2, "f0_m5": capture_f0_m5, "f0_m6": capture_f0_m6}[args.milestone](out)
    summary = run_pytest(out)
    manifest = json.loads((SYN / "manifest.json").read_text())
    lines = [f"# {args.milestone.upper()} results", "",
             (f"Dataset seed: `{manifest['seed']}` · generator v{manifest['generator_version']} · "
             f"regenerate with `uv run python -m tools.capture_results --milestone {args.milestone}`"), "",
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

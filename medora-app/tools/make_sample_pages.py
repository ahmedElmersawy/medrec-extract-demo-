"""Makes the page images behind the made-up sample records: one PDF per sample document, drawn from the same JSON
the app reads (src/data/patients/*.json), so a source chip can open "the real page" and highlight the cited line.
Every page says it is a made-up test document. Run: uv run --with reportlab python -I tools/make_sample_pages.py"""
import json
import pathlib
import sys
import textwrap

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
OUT = ROOT / "public" / "samples"
OUT.mkdir(parents=True, exist_ok=True)
TITLES = {"laboratory_report": "Laboratory report", "prescription": "Prescription", "radiology_report": "Imaging report",
          "discharge_summary": "Discharge summary", "other": "Clinical document"}
W, H = A4
M = 48

def page_of(x): return x.get("page") or 1

def draw(doc, patient):
    e = doc["extraction"]
    pts = {p["page"]: p["text"] for p in e.get("page_texts") or []}
    n = max([page_of(x) for x in (e.get("labs") or []) + (e.get("medications") or [])] + list(pts) + [1])
    c = canvas.Canvas(str(OUT / f"{doc['document_id']}.pdf"), pagesize=A4)
    c.setTitle(doc["label"]); c.setAuthor("Medora test data (made up)")
    for p in range(1, n + 1):
        c.setFillGray(0.93); c.rect(0, H - 26, W, 26, stroke=0, fill=1); c.setFillGray(0.25)
        c.setFont("Helvetica-Bold", 9); c.drawCentredString(W / 2, H - 17, "MADE-UP TEST DOCUMENT  ·  NOT A REAL PATIENT  ·  FOR TESTING MEDORA ONLY")
        c.setFillGray(0); y = H - 64
        c.setFont("Helvetica-Bold", 15); c.drawString(M, y, e.get("organization") or "Test clinic (synthetic)"); y -= 20
        c.setFont("Helvetica", 11); c.drawString(M, y, f"{TITLES.get(e.get('document_type'), 'Clinical document')}  ·  Report date {e.get('report_date') or '-'}"); y -= 15
        c.drawString(M, y, f"Patient: {patient}  ·  Page {p} of {n}"); y -= 14
        c.setLineWidth(0.6); c.line(M, y, W - M, y); y -= 26
        if p == 1:
            al = e.get("allergies") or []
            if al:
                c.setFont("Helvetica-Bold", 11); c.drawString(M, y, "Allergies"); y -= 16; c.setFont("Helvetica", 10.5)
                for a in al: c.drawString(M + 8, y, " · ".join(filter(None, [a.get("substance"), a.get("reactions")]))); y -= 14
                y -= 10
            co = e.get("conditions") or []
            if co:
                c.setFont("Helvetica-Bold", 11); c.drawString(M, y, "Problems / conditions"); y -= 16; c.setFont("Helvetica", 10.5)
                for x in co: c.drawString(M + 8, y, x.get("name") or ""); y -= 14
                y -= 10
        labs = [x for x in e.get("labs") or [] if page_of(x) == p]
        if labs:
            cols = [M, M + 190, M + 260, M + 320, M + 430]
            c.setFont("Helvetica-Bold", 10)
            for x, h in zip(cols, ["Test", "Result", "Units", "Reference range", "Flag"]): c.drawString(x, y, h)
            y -= 6; c.line(M, y, W - M, y); y -= 15; c.setFont("Helvetica", 10.5)
            for x in labs:
                for cx, v in zip(cols, [x.get("test_name"), x.get("value"), x.get("unit"), x.get("reference_range"), x.get("flag")]):
                    if v: c.drawString(cx, y, str(v))
                y -= 18
            y -= 10
        meds = [x for x in e.get("medications") or [] if page_of(x) == p]
        if meds:
            c.setFont("Helvetica-Bold", 11); c.drawString(M, y, "Medicines"); y -= 18; c.setFont("Helvetica", 10.5)
            for x in meds:
                line = "  ·  ".join(filter(None, [x.get("name"), x.get("dosage"), x.get("frequency"), x.get("route"), x.get("duration"), x.get("instructions")]))
                for k, part in enumerate(textwrap.wrap(line, 92)): c.drawString(M + (8 if k == 0 else 20), y, part); y -= 14
                y -= 4
            y -= 10
        if p == 1 and e.get("vitals"):
            c.setFont("Helvetica-Bold", 11); c.drawString(M, y, "Vital signs"); y -= 16; c.setFont("Helvetica", 10.5)
            for v in e["vitals"]: c.drawString(M + 8, y, " ".join(filter(None, [v.get("name"), str(v.get("value") or ""), v.get("unit")]))); y -= 14
            y -= 10
        if p in pts:
            c.setFont("Helvetica", 10.5)
            for para in pts[p].split("\n"):
                for part in textwrap.wrap(para, 96) or [""]:
                    if y < 60: break
                    c.drawString(M, y, part); y -= 14
                y -= 4
        c.setFont("Helvetica", 8); c.setFillGray(0.4); c.drawString(M, 30, f"Synthetic document {doc['document_id']} · made for testing, no real person"); c.setFillGray(0)
        c.showPage()
    c.save()

count = 0
for f in sorted((ROOT / "src" / "data" / "patients").glob("*.json")):
    data = json.loads(f.read_text())
    who = (data.get("about") or {}).get("name") if isinstance(data.get("about"), dict) else None
    for d in data["documents"]:
        draw(d, who or f"Test patient {f.stem.upper()}"); count += 1
print("made", count, "PDFs in", OUT)

"""HTML -> PDF with headless Chromium (correct Arabic shaping and RTL), plus truth boxes."""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import Browser

A4_CSS_PX = (794, 1123)  # 210 x 297 mm at 96 CSS px/in

_BOX_JS = """
() => {
  const out = {};
  document.querySelectorAll('.page').forEach((p, i) => {
    const pr = p.getBoundingClientRect();
    p.querySelectorAll('[data-tid]').forEach(el => {
      const r = el.getBoundingClientRect();
      out[el.dataset.tid] = [i + 1, (r.left - pr.left) / pr.width, (r.top - pr.top) / pr.height,
                             (r.right - pr.left) / pr.width, (r.bottom - pr.top) / pr.height];
    });
  });
  return out;
}
"""


def render_pdf(browser: Browser, html: str, html_path: Path, pdf_path: Path) -> dict[str, list[float]]:
    """Render `html` to `pdf_path`. Returns {tid: [page, x0, y0, x1, y1]} in normalized page coords."""
    html_path.write_text(html, encoding="utf-8")
    page = browser.new_page(viewport={"width": A4_CSS_PX[0], "height": A4_CSS_PX[1]})
    try:
        page.emulate_media(media="print")
        page.goto(html_path.as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready.then(() => true)")
        boxes = page.evaluate(_BOX_JS)
        page.pdf(path=str(pdf_path), prefer_css_page_size=True, print_background=True)
    finally:
        page.close()
    return boxes

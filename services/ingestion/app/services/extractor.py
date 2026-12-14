"""Orchestrates one document: route pages, call the provider per branch (vision in batches),
merge per-call answers into one internal ExtractionResult. Every item keeps its page."""

from __future__ import annotations

import io
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from app.config import Settings
from app.errors import ServiceError
from app.services import docx_reader, image_prep, pdf_reader, router_engine
from app.services.filetype import DetectedFile
from app.services.llm.base import CallContext, ImageInput, LLMCallResult, LLMProvider, TextInput
from app.services.result import Allergy, CallStats, Condition, ExtractionResult, Lab, Medication, PageRoute
from medrec.deid import Pseudonymizer


def _batches(items: list, size: int) -> list[list]:
    return [items[i:i + size] for i in range(0, len(items), max(1, size))]


def _record(result: ExtractionResult, res: LLMCallResult, branch: str, pages: list[int]) -> None:
    u = res.usage
    result.calls.append(CallStats(branch=branch, pages=pages, model=u.model, input_tokens=u.input_tokens,  # type: ignore[arg-type]
                                  output_tokens=u.output_tokens, cache_read_tokens=u.cache_read_tokens,
                                  cache_write_tokens=u.cache_write_tokens, latency_ms=res.latency_ms,
                                  retried=res.retried, model_requested=u.model_requested or u.model,
                                  thinking_tokens=u.thinking_tokens, stop_reason=u.stop_reason,
                                  retries=u.retries, ttft_ms=u.ttft_ms))


class _Clock:
    """Accumulates wall time per processing stage (ms)."""

    def __init__(self) -> None:
        self.ms: dict[str, float] = {}

    def add(self, stage: str, t0: float) -> None:
        self.ms[stage] = self.ms.get(stage, 0.0) + (time.perf_counter() - t0) * 1000


def _image_info(page: int, data: bytes, page_width_pt: float | None = None) -> dict:
    from PIL import Image

    with Image.open(io.BytesIO(data)) as im:
        w, h = im.size
    return {"page": page, "width_px": w, "height_px": h, "image_bytes": len(data),
            "dpi": round(w * 72 / page_width_pt) if page_width_pt else None}


def _merge(result: ExtractionResult, answers: list[tuple[LLMCallResult, list[int]]], vision_pages: set[int]) -> None:
    answers = sorted(answers, key=lambda a: min(a[1]))
    types: Counter[str] = Counter()
    langs: set[str] = set()
    for res, pages in answers:
        ext = res.extraction
        allowed = set(pages)
        if ext.document_type != "other":
            types[ext.document_type] += len(pages)
        if ext.language:
            langs.add(ext.language)
        result.organization = result.organization or ext.organization
        result.report_date_original = result.report_date_original or ext.report_date_original
        result.handwriting_present |= ext.handwriting_present

        def fix_page(p: int, allowed: set[int] = allowed, pages: list[int] = pages) -> int:
            if p in allowed:
                return p
            if len(pages) == 1:  # single-page call: the item can only be on that page
                return pages[0]
            if "item_page_outside_call" not in result.review_reasons:
                result.review_reasons.append("item_page_outside_call")
            return p

        result.labs += [Lab(x.test_name, x.value, x.unit, x.reference_range, x.flag, fix_page(x.page))
                        for x in ext.labs]
        result.medications += [Medication(x.name, x.dosage, x.route, x.frequency, x.duration, x.instructions,
                                          fix_page(x.page)) for x in ext.medications]
        result.allergies += [Allergy(substance=x.substance, category=None, criticality=None, reactions=x.reactions,
                                     clinical_status=None, verification_status=None, recorded_at=None,
                                     page=fix_page(x.page)) for x in ext.allergies]
        result.conditions += [Condition(name=x.name, category=None, clinical_status=None, verification_status=None,
                                        onset=x.onset, recorded_at=None, page=fix_page(x.page))
                              for x in ext.conditions]
        for pt in ext.page_texts:
            if pt.page in vision_pages and pt.page in allowed:
                result.page_texts[pt.page] = pt.text
    if types:
        result.document_type = types.most_common(1)[0][0]  # type: ignore[assignment]
    if "mixed" in langs or {"ar", "en"} <= langs:
        result.language = "mixed"
    elif langs:
        result.language = next(iter(langs))  # type: ignore[assignment]


def _read(data: bytes, detected: DetectedFile, settings: Settings, result_warnings: list[str],
          reasons: list[str], clock: _Clock | None = None, infos: list[dict] | None = None,
          ) -> tuple[list[PageRoute], list[tuple[int, str]], list[tuple[int, bytes, str]], str]:
    """Route every page and gather what each branch needs. Returns (routes, text pages, images, source).
    `clock` collects stage times (text_extraction / render_image_prep); `infos` the size of each image sent."""
    clock = clock or _Clock()
    infos = infos if infos is not None else []
    text_pages: list[tuple[int, str]] = []
    images: list[tuple[int, bytes, str]] = []
    if detected.kind == "docx":
        t0 = time.perf_counter()
        content = docx_reader.read_docx(data)
        clock.add("text_extraction", t0)
        has_text = bool(content.text.strip())
        prepared = []
        if not has_text:
            t0 = time.perf_counter()
            for blob in content.images:
                prepared += image_prep.prepare_images(blob, kind="docx_image", max_edge=settings.max_image_edge)
            clock.add("render_image_prep", t0)
        elif content.images:  # text plus large pictures: the pictures may hold results we do not read
            reasons.append("docx_embedded_images_not_read")
        routes = router_engine.route_docx(has_text, len(prepared))
        if has_text:
            text_pages = [(1, content.text)]
        images = [(i, im.data, im.media_type) for i, im in enumerate(prepared, start=1)]
        infos += [_image_info(i, b) for i, b, _ in images]
        return routes, text_pages, images, "docx"
    if detected.kind == "pdf":
        with pdf_reader.open_pdf(data) as doc:
            t0 = time.perf_counter()
            routes = router_engine.route_pdf(doc)  # reads every page's text layer to decide the route
            clock.add("text_extraction", t0)
            for r in routes:
                page = doc[r.page - 1]
                if r.branch == "pdf_text":
                    t0 = time.perf_counter()
                    text_pages.append((r.page, pdf_reader.page_text(page)))
                    clock.add("text_extraction", t0)
                elif r.branch == "vision":
                    t0 = time.perf_counter()
                    img = pdf_reader.render_page(page, dpi=settings.render_dpi, max_edge=settings.max_image_edge)
                    clock.add("render_image_prep", t0)
                    images.append((r.page, img, "image/png"))
                    infos.append(_image_info(r.page, img, page.rect.width))
        return routes, text_pages, images, "pdf"
    t0 = time.perf_counter()
    prepared = image_prep.prepare_images(data, kind=detected.kind, max_edge=settings.max_image_edge)
    clock.add("render_image_prep", t0)
    routes = router_engine.route_images(len(prepared))
    for r, im in zip(routes, prepared):
        r.signals.update(im.signals)
    images = [(i, im.data, im.media_type) for i, im in enumerate(prepared, start=1)]
    infos += [{"page": i, "width_px": im.width, "height_px": im.height, "image_bytes": len(im.data), "dpi": None}
              for i, im in enumerate(prepared, start=1)]
    return routes, text_pages, images, "image"


def _read_parts(parts: list[tuple[bytes, DetectedFile]], settings: Settings, warnings: list[str],
                reasons: list[str], clock: _Clock, infos: list[dict],
                ) -> tuple[list[PageRoute], list[tuple[int, str]], list[tuple[int, bytes, str]], str]:
    """Several files of ONE report (e.g. a report sent as 3 photos): read each, number the pages in upload order."""
    routes: list[PageRoute] = []
    text_pages: list[tuple[int, str]] = []
    images: list[tuple[int, bytes, str]] = []
    sources: set[str] = set()
    for data, det in parts:
        off = len(routes)
        part_infos: list[dict] = []
        r, t, im, src = _read(data, det, settings, warnings, reasons, clock, part_infos)
        for x in r:
            x.page += off
        routes += r
        text_pages += [(p + off, s) for p, s in t]
        images += [(p + off, b, m) for p, b, m in im]
        infos += [dict(i, page=i["page"] + off) for i in part_infos]
        sources.add(src)
    return routes, text_pages, images, ("pdf" if "pdf" in sources else next(iter(sources)))


def extract(data: bytes | list[tuple[bytes, DetectedFile]], detected: DetectedFile | None, provider: LLMProvider,
            settings: Settings, ctx: CallContext) -> ExtractionResult:
    """`data` is one file (with `detected`), or a list of (bytes, detected) parts of one report."""
    warnings: list[str] = []
    reasons: list[str] = []
    clock = _Clock()
    infos: list[dict] = []
    if isinstance(data, list):
        routes, text_pages, images, source = _read_parts(data, settings, warnings, reasons, clock, infos)
        detected = data[0][1]
    else:
        routes, text_pages, images, source = _read(data, detected, settings, warnings, reasons, clock, infos)
    if all(r.branch == "skipped" for r in routes):
        raise ServiceError("empty_document", "No readable content: the document is blank.")

    result = ExtractionResult(source_kind=detected.kind, page_count=len(routes), routes=routes,
                              provider=provider.name, review_reasons=reasons, warnings=warnings)
    result.page_texts = {p: t for p, t in text_pages}
    result.page_images = infos
    jobs: list[tuple[str, list[int], Callable[[], LLMCallResult]]] = []
    if text_pages:
        sent = text_pages
        if settings.deid_text:  # one pseudonymizer per document: the same name gets the same placeholder
            pz = Pseudonymizer()
            sent = [(p, pz.mask(t)) for p, t in text_pages]
            result.identifiers_masked = pz.count
        tin = TextInput(source=source, pages=sent)  # type: ignore[arg-type]
        jobs.append(("docx_text" if source == "docx" else "pdf_text", [p for p, _ in text_pages],
                     lambda tin=tin: provider.extract_from_text(tin, ctx)))
    for batch in _batches(images, settings.vision_batch_pages):
        iin = ImageInput(pages=batch)
        jobs.append(("vision", [p for p, _, _ in batch], lambda iin=iin: provider.extract_from_images(iin, ctx)))

    # Calls run in parallel; any failure fails the whole document (fail closed, no partial success).
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=max(1, min(settings.llm_concurrency, len(jobs) or 1))) as pool:
        futures = [pool.submit(fn) for _, _, fn in jobs]
        results = [f.result() for f in futures]
    clock.add("llm_wait", t0)
    result.timings_ms = clock.ms
    answers: list[tuple[LLMCallResult, list[int]]] = []
    for (branch, pages, _), res in zip(jobs, results):
        _record(result, res, branch, pages)
        answers.append((res, pages))
    if any(getattr(res, "used_backup", False) for res in results):
        result.warnings.append("backup_model_used: the main model failed; a backup model answered")

    _merge(result, answers, vision_pages={p for p, _, _ in images})
    pages_text = {p: t for p, t in text_pages}
    _check_allergies(result, pages_text)
    _check_conditions(result, pages_text)
    return result


def _on_page(items: list, name_of, text_pages: dict[int, str]) -> tuple[list, int]:
    """(kept, dropped): an item read from a page with a text layer must have its name written on that page (the
    model cannot add one there). Items read from images cannot be checked this way."""
    from medrec.catalog import normalize_name
    from medrec.parsing import normalize_digits

    def norm(s: str) -> str:
        return " ".join(normalize_name(normalize_digits(s)).split())

    kept, dropped = [], 0
    for x in items:
        name = (name_of(x) or "").strip()
        page_text = text_pages.get(x.page or 0)
        if not name or (page_text is not None and norm(name) not in norm(page_text)):
            dropped += 1
            continue
        kept.append(x)
    return kept, dropped


def _flag(result: ExtractionResult, kept: list, dropped: int, kind: str, what: str) -> None:
    if dropped:
        result.warnings.append(f"{kind}_dropped: {dropped} {what} item(s) without a name or not found in the "
                               "page text")
    if kept and f"{kind}_read_by_model" not in result.review_reasons:
        result.review_reasons.append(f"{kind}_read_by_model")


def _check_allergies(result: ExtractionResult, text_pages: dict[int, str]) -> None:
    """Model-read allergies: the page-text check, then every kept one is flagged for review."""
    result.allergies, dropped = _on_page(result.allergies, lambda a: a.substance, text_pages)
    _flag(result, result.allergies, dropped, "allergies", "allergy")


def _check_conditions(result: ExtractionResult, text_pages: dict[int, str]) -> None:
    """Model-read conditions: the page-text check, then every kept one is flagged for review."""
    result.conditions, dropped = _on_page(result.conditions, lambda c: c.name, text_pages)
    _flag(result, result.conditions, dropped, "conditions", "condition")

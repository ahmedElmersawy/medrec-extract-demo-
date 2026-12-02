"""Orchestrates one document: route pages, call the provider per branch (vision in batches),
merge per-call answers into one internal ExtractionResult. Every item keeps its page."""

from __future__ import annotations

from collections import Counter

from app.config import Settings
from app.services import docx_reader, image_prep, pdf_reader, router_engine
from app.services.filetype import DetectedFile
from app.services.llm.base import CallContext, ImageInput, LLMCallResult, LLMProvider, TextInput
from app.services.result import CallStats, ExtractionResult, Lab, Medication, PageRoute


def _batches(items: list, size: int) -> list[list]:
    return [items[i:i + size] for i in range(0, len(items), max(1, size))]


def _record(result: ExtractionResult, res: LLMCallResult, branch: str, pages: list[int]) -> None:
    u = res.usage
    result.calls.append(CallStats(branch=branch, pages=pages, model=u.model, input_tokens=u.input_tokens,  # type: ignore[arg-type]
                                  output_tokens=u.output_tokens, cache_read_tokens=u.cache_read_tokens,
                                  cache_write_tokens=u.cache_write_tokens, latency_ms=res.latency_ms,
                                  retried=res.retried))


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

        def fix_page(p: int) -> int:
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
        for pt in ext.page_texts:
            if pt.page in vision_pages and pt.page in allowed:
                result.page_texts[pt.page] = pt.text
    if types:
        result.document_type = types.most_common(1)[0][0]  # type: ignore[assignment]
    if "mixed" in langs or {"ar", "en"} <= langs:
        result.language = "mixed"
    elif langs:
        result.language = next(iter(langs))  # type: ignore[assignment]


def extract(data: bytes, detected: DetectedFile, provider: LLMProvider, settings: Settings,
            ctx: CallContext) -> ExtractionResult:
    text_pages: list[tuple[int, str]] = []
    images: list[tuple[int, bytes, str]] = []
    routes: list[PageRoute]
    source = "pdf"

    if detected.kind == "docx":
        source = "docx"
        routes = router_engine.route_docx()
        text = docx_reader.read_docx(data)
        if text.strip():
            text_pages = [(1, text)]
    elif detected.kind == "pdf":
        with pdf_reader.open_pdf(data) as doc:
            routes = router_engine.route_pdf(doc)
            for r in routes:
                page = doc[r.page - 1]
                if r.branch == "pdf_text":
                    text_pages.append((r.page, pdf_reader.page_text(page)))
                else:
                    img = pdf_reader.render_page(page, dpi=settings.render_dpi, max_edge=settings.max_image_edge)
                    images.append((r.page, img, "image/png"))
    else:
        prepared = image_prep.prepare_images(data, max_edge=settings.max_image_edge)
        routes = router_engine.route_images(len(prepared))
        images = [(i, b, mt) for i, (b, mt) in enumerate(prepared, start=1)]

    result = ExtractionResult(source_kind=detected.kind, page_count=len(routes), routes=routes,
                              provider=provider.name)
    result.page_texts = {p: t for p, t in text_pages}
    answers: list[tuple[LLMCallResult, list[int]]] = []

    if text_pages:
        res = provider.extract_from_text(TextInput(source=source, pages=text_pages), ctx)  # type: ignore[arg-type]
        pages = [p for p, _ in text_pages]
        _record(result, res, "docx_text" if source == "docx" else "pdf_text", pages)
        answers.append((res, pages))
    elif detected.kind == "docx":
        result.warnings.append("docx_has_no_text")

    for batch in _batches(images, settings.vision_batch_pages):
        res = provider.extract_from_images(ImageInput(pages=batch), ctx)
        pages = [p for p, _, _ in batch]
        _record(result, res, "vision", pages)
        answers.append((res, pages))

    _merge(result, answers, vision_pages={p for p, _, _ in images})
    return result

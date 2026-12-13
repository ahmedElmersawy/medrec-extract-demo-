"""Deterministic validator: turns raw strings into a LabResult, computes flags, sets review reasons.

Fail closed: any exception while finalizing a value yields needs_review=True with a reason,
never a silently "normal" result.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path

import yaml

from medrec import CONFIG_DIR
from medrec.catalog import Catalog, default_catalog, normalize_name
from medrec.parsing import compute_flag, flags_disagree, parse_date, parse_ref_range, parse_value
from medrec.schema import BBox, DocumentExtraction, LabResult, SourceMethod

# Stable review-reason codes (used by the router's quality gate and the metrics).
UNKNOWN_TEST = "unknown_test_name"
AMBIGUOUS_TEST = "ambiguous_test_name"
VALUE_EMPTY = "value_empty"
VALUE_NON_NUMERIC = "value_non_numeric"
VALUE_UNPARSED = "value_unparsed"
VALUE_AMBIGUOUS_SEPARATOR = "value_ambiguous_thousands_separator"
UNIT_MISSING = "unit_missing"
UNIT_NOT_ALLOWED = "unit_not_allowed"
IMPLAUSIBLE = "implausible_value"
RANGE_MISSING = "ref_range_missing"
RANGE_UNPARSED = "ref_range_unparsed"
RANGE_MULTIPLE = "ref_range_multiple"
RANGE_LOW_GE_HIGH = "ref_range_low_not_below_high"
FLAG_MISMATCH = "flag_mismatch_printed_vs_computed"
PAGE_OUT_OF_RANGE = "page_out_of_range"
DUPLICATE_CONFLICT = "duplicate_test_conflict"
LOW_MODEL_CONFIDENCE = "model_confidence_low"
VALIDATOR_EXCEPTION = "validator_exception"


@dataclass(frozen=True)
class ValidatorPolicy:
    model_confidence_review_below: float = 0.5
    review_missing_ref_range: bool = True

    @classmethod
    def load(cls, path: Path | None = None) -> ValidatorPolicy:
        cfg = yaml.safe_load((path or CONFIG_DIR / "routing.yaml").read_text(encoding="utf-8"))
        v = cfg.get("validator", {})
        return cls(
            model_confidence_review_below=float(v.get("model_confidence_review_below", 0.5)),
            review_missing_ref_range=bool(v.get("review_missing_ref_range", True)),
        )


@lru_cache(maxsize=1)
def default_policy() -> ValidatorPolicy:
    return ValidatorPolicy.load()


@dataclass
class RawItem:
    """What an approach read off the page, before any deterministic processing."""

    test_name_raw: str
    value_raw: str
    unit_raw: str | None
    ref_range_raw: str | None
    flag_printed: str | None
    page: int
    bbox: BBox | None = None
    source_cell: str | None = None
    model_confidence: float | None = None
    extra_reasons: list[str] = field(default_factory=list)


def _clean(s: str | None) -> str | None:
    if s is None:
        return None
    s = s.strip()
    return s or None


def finalize_result(
    item: RawItem,
    *,
    method: SourceMethod,
    page_count: int,
    catalog: Catalog | None = None,
    policy: ValidatorPolicy | None = None,
) -> LabResult:
    """Deterministic post-processing of one raw item. Never raises."""
    catalog = catalog or default_catalog()
    policy = policy or default_policy()
    try:
        return _finalize(item, method=method, page_count=page_count, catalog=catalog, policy=policy)
    except Exception as exc:  # noqa: BLE001  fail closed
        return LabResult(
            test_name_raw=str(item.test_name_raw),
            test_name_canonical=None,
            value_raw=str(item.value_raw),
            value_numeric=None,
            unit_raw=item.unit_raw,
            ref_range_raw=item.ref_range_raw,
            ref_low=None,
            ref_high=None,
            flag_printed=item.flag_printed,
            flag_computed="unknown",
            page=item.page if isinstance(item.page, int) else 0,
            bbox=None,
            source_method=method,
            needs_review=True,
            review_reasons=[f"{VALIDATOR_EXCEPTION}:{type(exc).__name__}"],
        )


def _finalize(
    item: RawItem, *, method: SourceMethod, page_count: int, catalog: Catalog, policy: ValidatorPolicy
) -> LabResult:
    reasons: list[str] = list(item.extra_reasons)
    name = item.test_name_raw.strip()
    unit = _clean(item.unit_raw)
    rng_raw = _clean(item.ref_range_raw)
    flag_printed = _clean(item.flag_printed)

    # -- test name
    canonical = catalog.canonical_for(name, unit)
    if canonical is None:
        reasons.append(AMBIGUOUS_TEST if len(catalog.candidates(name)) > 1 else UNKNOWN_TEST)

    # -- value
    pv = parse_value(item.value_raw)
    if pv.error == "empty":
        reasons.append(VALUE_EMPTY)
    elif pv.error == "non_numeric":
        reasons.append(VALUE_NON_NUMERIC)
    elif pv.error:
        reasons.append(VALUE_UNPARSED)
    if "comma_as_thousands_separator_ambiguous" in pv.rules:
        reasons.append(VALUE_AMBIGUOUS_SEPARATOR)

    # -- unit + plausibility (only checkable for known tests)
    if unit is None:
        if pv.numeric is not None:
            reasons.append(UNIT_MISSING)
    elif canonical is not None:
        if not catalog.unit_allowed(canonical, unit):
            reasons.append(UNIT_NOT_ALLOWED)
        elif pv.numeric is not None:
            lo, hi = catalog.plausible_range(canonical, unit)  # type: ignore[misc]
            if not lo <= pv.numeric <= hi:
                reasons.append(IMPLAUSIBLE)

    # -- reference range + flags
    pr = parse_ref_range(rng_raw)
    if pr.error == "empty":
        if policy.review_missing_ref_range and pv.numeric is not None:
            reasons.append(RANGE_MISSING)
    elif pr.error == "multiple_ranges":
        reasons.append(RANGE_MULTIPLE)
    elif pr.error == "low_not_below_high":
        reasons.append(RANGE_LOW_GE_HIGH)
    elif pr.error:
        reasons.append(RANGE_UNPARSED)
    flag = compute_flag(pv, pr)
    if flags_disagree(flag_printed, flag):
        reasons.append(FLAG_MISMATCH)

    # -- source location
    page = int(item.page)
    if not 1 <= page <= page_count:
        reasons.append(PAGE_OUT_OF_RANGE)
    bbox = item.bbox if item.bbox is not None and item.bbox.page == page else None

    # -- model confidence may only ADD review, never remove it
    conf = item.model_confidence
    if conf is not None and conf < policy.model_confidence_review_below:
        reasons.append(LOW_MODEL_CONFIDENCE)

    ok_range = pr.error is None
    return LabResult(
        test_name_raw=name,
        test_name_canonical=canonical,
        value_raw=item.value_raw,
        value_numeric=pv.numeric,
        value_qualifier=pv.qualifier,
        value_parse_rules=list(pv.rules),
        unit_raw=unit,
        ref_range_raw=rng_raw,
        ref_low=pr.low if ok_range else None,
        ref_high=pr.high if ok_range else None,
        flag_printed=flag_printed,
        flag_computed=flag,
        page=page,
        bbox=bbox,
        source_cell=item.source_cell,
        source_method=method,
        model_confidence=conf,
        needs_review=bool(reasons),
        review_reasons=list(dict.fromkeys(reasons)),
    )


# ---------------------------------------------------------------- document-level checks


def _mark(r: LabResult, reason: str) -> None:
    if reason not in r.review_reasons:
        r.review_reasons.append(reason)
    r.needs_review = True


def validate_document(doc: DocumentExtraction, *, today: date | None = None) -> DocumentExtraction:
    """Dates, page existence, duplicate conflicts. Mutates and returns `doc`."""
    today = today or date.today()
    reasons: list[str] = []

    parsed: dict[str, date | None] = {}
    for label, raw in (("report_date", doc.report_date_raw), ("collection_date", doc.collection_date_raw)):
        pdt = parse_date(raw)
        iso = pdt.iso
        if pdt.error and pdt.error != "empty":
            reasons.append(f"{label}_{pdt.error}")
        d = date.fromisoformat(iso) if iso else None
        if d and d > today:
            reasons.append(f"{label}_in_future")
        parsed[label] = d
        setattr(doc, label, iso)
    rd, cd = parsed["report_date"], parsed["collection_date"]
    if rd and cd and rd < cd:
        reasons.append("report_date_before_collection_date")

    for r in doc.results:
        if doc.page_count and not 1 <= r.page <= doc.page_count:
            _mark(r, PAGE_OUT_OF_RANGE)

    groups: dict[tuple[int, str], list[LabResult]] = defaultdict(list)
    for r in doc.results:
        key = r.test_name_canonical or "raw:" + normalize_name(r.test_name_raw)
        groups[(r.page, key)].append(r)
    for items in groups.values():
        values = {r.value_numeric if r.value_numeric is not None else r.value_raw.strip() for r in items}
        if len(items) > 1 and len(values) > 1:
            for r in items:
                _mark(r, DUPLICATE_CONFLICT)

    doc.document_review_reasons = list(dict.fromkeys(doc.document_review_reasons + reasons))
    return doc

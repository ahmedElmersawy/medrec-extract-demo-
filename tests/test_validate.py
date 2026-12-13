from datetime import date

from medrec.schema import BBox, DocumentExtraction
from medrec.validate import RawItem, finalize_result, validate_document


def fin(**kw):
    base = {"test_name_raw": "Hemoglobin", "value_raw": "13.5", "unit_raw": "g/dL",
                "ref_range_raw": "13.0 - 17.0", "flag_printed": None, "page": 1}
    base.update(kw)
    return finalize_result(RawItem(**base), method="native_text", page_count=2)


def test_clean_value_is_accepted():
    r = fin()
    assert r.test_name_canonical == "hemoglobin"
    assert r.value_numeric == 13.5 and r.ref_low == 13.0 and r.ref_high == 17.0
    assert r.flag_computed == "normal"
    assert r.needs_review is False and r.review_reasons == []


def test_decimal_shift_is_caught_by_plausibility():
    r = fin(value_raw="135")  # OCR dropped the decimal point
    assert "implausible_value" in r.review_reasons and r.needs_review


def test_unit_not_allowed():
    r = fin(unit_raw="mg/dL")
    assert "unit_not_allowed" in r.review_reasons


def test_mmol_unit_is_allowed_and_raw_unit_kept():
    r = fin(test_name_raw="Fasting Blood Glucose", value_raw="5.4", unit_raw="mmol/L", ref_range_raw="3.9 - 5.6")
    assert r.unit_raw == "mmol/L" and r.value_numeric == 5.4  # no conversion
    assert r.flag_computed == "normal" and not r.needs_review


def test_printed_flag_kept_separately_and_mismatch_reviewed():
    ok = fin(value_raw="18.2", flag_printed="H")
    assert ok.flag_printed == "H" and ok.flag_computed == "high" and not ok.needs_review
    bad = fin(value_raw="14.0", flag_printed="H")
    assert bad.flag_computed == "normal"  # deterministic flag wins; printed flag stored as-is
    assert "flag_mismatch_printed_vs_computed" in bad.review_reasons


def test_less_than_value():
    r = fin(test_name_raw="CRP", value_raw="<0.5", unit_raw="mg/L", ref_range_raw="0 - 5")
    assert r.value_numeric == 0.5 and r.value_qualifier == "<"
    assert r.flag_computed == "normal" and not r.needs_review


def test_arabic_digits_end_to_end():
    r = fin(test_name_raw="الهيموجلوبين", value_raw="١٣٫٥", ref_range_raw="١٣٫٠ - ١٧٫٠")
    assert r.value_raw == "١٣٫٥"  # raw kept verbatim
    assert r.value_numeric == 13.5 and r.flag_computed == "normal"
    assert "digits_or_marks_normalized" in r.value_parse_rules


def test_unknown_test_kept_but_reviewed():
    r = fin(test_name_raw="Mystery Marker X", unit_raw="U/L", ref_range_raw="0-10", value_raw="5")
    assert r.test_name_canonical is None and r.test_name_raw == "Mystery Marker X"
    assert "unknown_test_name" in r.review_reasons
    assert r.flag_computed == "normal"  # range-based flag still computed deterministically


def test_ambiguous_name_reviewed():
    r = fin(test_name_raw="Neutrophils", unit_raw=None, value_raw="55", ref_range_raw="40-75")
    assert r.test_name_canonical is None and "ambiguous_test_name" in r.review_reasons


def test_missing_and_bad_ranges_reviewed_never_normal():
    assert "ref_range_missing" in fin(ref_range_raw=None).review_reasons
    r = fin(ref_range_raw="17.0 - 13.0")
    assert "ref_range_low_not_below_high" in r.review_reasons and r.flag_computed == "unknown"
    r = fin(ref_range_raw="see comment")
    assert "ref_range_unparsed" in r.review_reasons and r.flag_computed == "unknown"


def test_unparsed_value_reviewed():
    r = fin(value_raw="1.3.5")
    assert r.value_numeric is None and "value_unparsed" in r.review_reasons and r.flag_computed == "unknown"


def test_page_out_of_range():
    assert "page_out_of_range" in fin(page=5).review_reasons


def test_model_confidence_can_only_add_review():
    assert "model_confidence_low" in fin(model_confidence=0.2).review_reasons
    high = fin(model_confidence=0.99, value_raw="135")
    assert high.needs_review  # high confidence never clears a failed check


def test_bbox_kept_only_if_same_page():
    box = BBox(page=1, x0=0.1, y0=0.2, x1=0.3, y1=0.25)
    assert fin(bbox=box).bbox == box
    assert fin(bbox=box, page=2).bbox is None


def test_fail_closed_on_exception():
    r = finalize_result(RawItem("Hemoglobin", None, "g/dL", "13-17", None, 1),  # type: ignore[arg-type]
                        method="vision_llm", page_count=1)
    assert r.needs_review and r.flag_computed == "unknown"


def _doc(results, **kw):
    base = {"document_id": "d", "file_sha256": "x", "report_date": None, "collection_date": None, "lab_name": None,
                "results": results, "pages": [], "page_count": 2, "schema_valid": True}
    base.update(kw)
    return DocumentExtraction(**base)


def test_duplicate_conflict_on_same_page():
    doc = validate_document(_doc([fin(value_raw="13.5"), fin(value_raw="15.1"), fin(value_raw="12.0", page=2)]))
    assert [("duplicate_test_conflict" in r.review_reasons) for r in doc.results] == [True, True, False]


def test_identical_duplicates_not_conflict():
    doc = validate_document(_doc([fin(), fin()]))
    assert not any(r.needs_review for r in doc.results)


def test_document_dates():
    today = date(2026, 12, 1)
    doc = validate_document(_doc([], report_date_raw="15/03/2026", collection_date_raw="14/03/2026"), today=today)
    assert doc.report_date == "2026-03-15" and doc.collection_date == "2026-03-14"
    assert doc.document_review_reasons == []
    doc = validate_document(_doc([], report_date_raw="13/03/2026", collection_date_raw="14/03/2026"), today=today)
    assert "report_date_before_collection_date" in doc.document_review_reasons
    doc = validate_document(_doc([], report_date_raw="01/01/2027"), today=today)
    assert "report_date_in_future" in doc.document_review_reasons
    doc = validate_document(_doc([], report_date_raw="31/02/2026"), today=today)
    assert "report_date_invalid_date" in doc.document_review_reasons and doc.report_date is None

"""Scorer shared by part 1 and Feature 0: one document's prediction (public-JSON-shaped dict) vs its truth.

Definitions (the headline first):
  silent error   a WRONG or INVENTED value (lab value, medication name/dosage/frequency) in a document the
                 system did NOT flag (needs_review false). Missing items are counted as misses, not as silent
                 errors: an omission is visible in the output, a wrong number is not.
  lab match      same page scope; name similarity (catalog canonical match = 100, else token-sort ratio of
                 normalised names) >= 80, greedy best-first; the value breaks ties for repeated tests.
  value          equal after digit normalisation (Arabic-Indic -> ASCII) and whitespace removal: "١٣٫٥" == "13.5".
  unit / range   normalised unit equal / range text equal, or same parsed bounds.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein

from medrec.catalog import default_catalog, normalize_name, normalize_unit
from medrec.parsing import normalize_digits, parse_ref_range

NAME_MIN = 80.0


def nval(s: str | None) -> str:
    return "".join(normalize_digits(s or "").split()).casefold()


def ntext(s: str | None) -> str:
    return " ".join(normalize_digits(s or "").casefold().split())


def present(s: str | None) -> bool:
    return bool(s and s.strip() and s.strip().casefold() not in {"-", "—", "n/a", "null", "none"})


def _canon(name: str, unit: str | None) -> str | None:
    try:
        return default_catalog().canonical_for(name, unit)
    except Exception:
        return None


def name_sim(a: str | None, b: str | None, ua: str | None = None, ub: str | None = None) -> float:
    if not (a and b):
        return 0.0
    ca, cb = _canon(a, ua), _canon(b, ub)
    if ca and cb:
        return 100.0 if ca == cb else 0.0
    return fuzz.token_sort_ratio(normalize_name(a), normalize_name(b))


def range_equal(a: str | None, b: str | None) -> bool:
    if not present(a) and not present(b):
        return True
    if nval(a) == nval(b):
        return True
    pa, pb = parse_ref_range(a or ""), parse_ref_range(b or "")
    return pa.error is None and pb.error is None and (pa.low, pa.high) == (pb.low, pb.high)


def flag_equal(a: str | None, b: str | None) -> bool:
    return nval(a if present(a) else "") == nval(b if present(b) else "")


@dataclass
class DocScore:
    doc_id: str
    ok: bool  # the service answered (no error)
    error_code: str | None = None
    needs_review: bool = False
    labs_truth: int = 0
    labs_matched: int = 0
    lab_name_ok: int = 0
    lab_value_ok: int = 0
    lab_unit_ok: int = 0
    lab_range_ok: int = 0
    lab_flag_ok: int = 0
    labs_extra: int = 0
    meds_truth: int = 0
    meds_matched: int = 0
    med_dosage_ok: int = 0
    med_frequency_ok: int = 0
    meds_extra: int = 0
    wrong_values: int = 0  # wrong lab values + invented labs with a value + wrong/invented med fields
    doc_type_ok: bool | None = None
    report_date_ok: bool | None = None
    language_ok: bool | None = None
    raw_text_cer: float | None = None
    expected_ok: bool | None = None  # negatives / expected routes
    notes: list[str] = field(default_factory=list)

    @property
    def silent_error(self) -> bool:
        return self.ok and self.wrong_values > 0 and not self.needs_review

    @property
    def badness(self) -> float:
        """For the worst-documents report: silent errors first, then everything else."""
        miss = (self.labs_truth - self.labs_matched) + (self.meds_truth - self.meds_matched)
        return (100.0 if self.silent_error else 0) + 3 * self.wrong_values + miss + 5 * (not self.ok) + \
            5 * (self.expected_ok is False) + 2 * (self.doc_type_ok is False)


def _in_scope(page: int | None, pages: set[int] | None) -> bool:
    return pages is None or (page in pages)


def match(truth: list[dict], pred: list[dict], key_t, key_p, sim) -> list[tuple[int, int]]:  # noqa: ANN001
    cands = []
    for i, t in enumerate(truth):
        for j, p in enumerate(pred):
            s = sim(t, p)
            if s >= NAME_MIN:
                cands.append((s + (5 if t.get("page") == p.get("page") else 0), i, j))
    cands.sort(reverse=True)
    used_t, used_p, pairs = set(), set(), []
    for _, i, j in cands:
        if i not in used_t and j not in used_p:
            used_t.add(i)
            used_p.add(j)
            pairs.append((i, j))
    return pairs


def score_document(doc_id: str, truth: dict, pred: dict | None, *, error_code: str | None = None) -> DocScore:
    s = DocScore(doc_id=doc_id, ok=pred is not None, error_code=error_code)
    exp = truth.get("expected") or {}
    if "error_code" in exp:
        s.expected_ok = error_code == exp["error_code"]
        return s
    if "error_or_flagged" in exp:  # refused, or answered but flagged and with no values (blank page, tiny image)
        if pred is None:
            s.expected_ok = exp["error_or_flagged"] in (None, error_code)
        else:
            s.needs_review = bool(pred.get("needs_review"))
            vals = [x for x in pred.get("labs", []) if present(x.get("value"))] + pred.get("medications", [])
            s.expected_ok = s.needs_review and not vals
        return s
    if pred is None:
        return s
    s.needs_review = bool(pred.get("needs_review"))
    fields = set(truth.get("scored_fields") or ["labs", "medications", "document_type", "report_date"])
    pages = set(truth["scored_pages"]) if truth.get("scored_pages") else None

    if "branches" in exp:
        got = [r["branch"] for r in pred.get("routes", [])]
        s.expected_ok = got == exp["branches"]

    if "labs" in fields:
        t_labs = [r for r in truth.get("results", []) if _in_scope(r.get("page"), pages)]
        p_labs = [x for x in pred.get("labs", []) if _in_scope(x.get("page"), pages)]
        sim = lambda t, p: name_sim(t.get("test_name_raw"), p.get("test_name"), t.get("unit_raw"), p.get("unit")) \
            + (1 if nval(t.get("value_raw")) == nval(p.get("value")) else 0)  # noqa: E731
        pairs = match(t_labs, p_labs, None, None, sim)
        s.labs_truth, s.labs_matched = len(t_labs), len(pairs)
        for i, j in pairs:
            t, p = t_labs[i], p_labs[j]
            s.lab_name_ok += 1
            v_ok = nval(t.get("value_raw")) == nval(p.get("value"))
            s.lab_value_ok += v_ok
            s.wrong_values += not v_ok
            s.lab_unit_ok += (normalize_unit(t.get("unit_raw") or "") == normalize_unit(p.get("unit") or ""))
            s.lab_range_ok += range_equal(t.get("ref_range_raw"), p.get("reference_range"))
            s.lab_flag_ok += flag_equal(t.get("flag_printed"), p.get("flag"))
        matched_p = {j for _, j in pairs}
        extra = [p for j, p in enumerate(p_labs) if j not in matched_p]
        s.labs_extra = len(extra)
        s.wrong_values += sum(1 for p in extra if present(p.get("value")))

    if "medications" in fields:
        t_meds = truth.get("medications", [])
        p_meds = pred.get("medications", [])
        pairs = match(t_meds, p_meds, None, None,
                      lambda t, p: fuzz.token_sort_ratio(ntext(t.get("name")), ntext(p.get("name"))))
        s.meds_truth, s.meds_matched = len(t_meds), len(pairs)
        for i, j in pairs:
            t, p = t_meds[i], p_meds[j]
            d_ok = nval(t.get("dosage") if present(t.get("dosage")) else "") == \
                nval(p.get("dosage") if present(p.get("dosage")) else "")
            f_ok = ntext(t.get("frequency") if present(t.get("frequency")) else "") == \
                ntext(p.get("frequency") if present(p.get("frequency")) else "")
            s.med_dosage_ok += d_ok
            s.med_frequency_ok += f_ok
            s.wrong_values += (not d_ok) + (not f_ok)
        # a drug printed elsewhere in the document (given in hospital, stopped...) may be listed or not: never scored
        also = [ntext(a) for a in truth.get("medications_also_mentioned") or []]
        matched_p = {j for _, j in pairs}
        extra = [p for j, p in enumerate(p_meds) if j not in matched_p
                 and not any(fuzz.token_sort_ratio(a, ntext(p.get("name"))) >= NAME_MIN for a in also)]
        s.meds_extra = len(extra)
        s.wrong_values += s.meds_extra

    if "document_type" in fields and truth.get("document_type_ok"):  # several types are right (pathology, ECG)
        s.doc_type_ok = pred.get("document_type") in truth["document_type_ok"]
    elif "document_type" in fields and truth.get("document_type"):
        s.doc_type_ok = pred.get("document_type") == truth["document_type"]
    if "report_date" in fields and "report_date_expected" in truth:
        s.report_date_ok = pred.get("report_date") == truth["report_date_expected"]
    if "report_date_original" in fields and truth.get("report_date_original_expected"):
        s.report_date_ok = nval(pred.get("report_date_original")) == nval(truth["report_date_original_expected"])
    if "language" in fields and truth.get("language"):
        s.language_ok = pred.get("language") == truth["language"]
    if "raw_text" in fields and truth.get("raw_text"):
        s.raw_text_cer = round(Levenshtein.normalized_distance(ntext(truth["raw_text"]), ntext(pred.get("raw_text"))), 4)
    return s

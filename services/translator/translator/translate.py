"""Build the patient-facing explanation of one Layer 0 report.

Order of work:
1. Code computes every fact (position against the printed range, printed-flag disagreement, plausibility).
2. The model is asked only for general text about test and medicine NAMES (no values, ranges, doses,
   dates, people or organisations are sent).
3. Every AI sentence is checked (safety.check_text); failures are dropped, never repaired.
4. Code assembles the response: source items copied unchanged, AI text labelled and linked by item_id.
A model failure is not an error: the response still has every fact and code-written sentence.
"""

from __future__ import annotations

from dataclasses import dataclass

from translator import wording
from translator.errors import ProviderFailed, ServiceError
from translator.facts import LabFacts, lab_facts
from translator.llm.base import AnswerItem, AskItem, Explainer
from translator.safety import check_text
from translator.schemas import (
    LabExplained,
    MedicationExplained,
    ModelInfo,
    Overview,
    TranslateRequest,
    TranslateResponse,
)


@dataclass
class Stats:
    explained: int = 0
    rejected: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


def _position_text(f: LabFacts, lang: str) -> str:
    if f.position == "not_compared":
        text = wording.NOT_COMPARED[lang][f.not_compared_reason or "range_not_understood"]
    else:
        text = wording.POSITION[lang][f.position]
    if f.printed_flag_disagrees:
        text += " " + wording.FLAG_DISAGREES[lang]
    return text


def _clean(name: str | None) -> str | None:
    s = " ".join((name or "").split())
    return s or None


def translate(req: TranslateRequest, explainer: Explainer, request_id: str, *, max_labs: int,
              max_meds: int) -> tuple[TranslateResponse, Stats]:
    rep, lang = req.report, req.language
    if len(rep.labs) > max_labs or len(rep.medications) > max_meds:
        raise ServiceError("too_many_items", f"At most {max_labs} lab results and {max_meds} medicines per report.")

    facts = [lab_facts(l.test_name, l.value, l.unit, l.reference_range, l.flag) for l in rep.labs]

    ask: list[AskItem] = []
    for i, (lab, f) in enumerate(zip(rep.labs, facts, strict=True)):
        if name := _clean(lab.test_name):
            ask.append(AskItem(item_id=f"lab-{i}", kind="lab_test", name=name, unit=_clean(lab.unit),
                               position=f.position))
    for i, med in enumerate(rep.medications):
        if name := _clean(med.name):
            ask.append(AskItem(item_id=f"med-{i}", kind="medicine", name=name))

    warnings: list[str] = []
    stats = Stats()
    answers: dict[str, AnswerItem] = {}
    model_used = explainer.model
    if ask:
        try:
            res = explainer.explain(ask, lang)
            model_used = res.model
            stats.input_tokens, stats.output_tokens = res.input_tokens, res.output_tokens
            asked = {a.item_id for a in ask}
            for a in res.answer.items:
                if a.item_id in asked and a.item_id not in answers:  # ignore unknown or repeated ids
                    answers[a.item_id] = a
        except ProviderFailed as e:
            warnings.append(f"ai_explanations_unavailable: {e.reason}")

    def checked(text: str | None, *number_sources: str | None) -> str | None:
        if text is None:
            return None
        if check_text(text, lang, item_texts=number_sources) is None:
            return text.strip()
        stats.rejected += 1
        return None

    labs_out: list[LabExplained] = []
    for i, (lab, f) in enumerate(zip(rep.labs, facts, strict=True)):
        a = answers.get(f"lab-{i}")
        about = checked(a.about, lab.test_name) if a else None
        ctx = None
        if about and a and f.position in ("above_range", "below_range"):
            ctx = checked(a.general_context, lab.test_name)
        labs_out.append(LabExplained(
            item_id=f"lab-{i}", source=lab, position=f.position, not_compared_reason=f.not_compared_reason,
            printed_flag_disagrees=f.printed_flag_disagrees, position_text=_position_text(f, lang),
            about_test=about, general_context=ctx, explanation_source="ai" if about else "none",
            needs_review=f.needs_review))

    meds_out: list[MedicationExplained] = []
    for i, med in enumerate(rep.medications):
        a = answers.get(f"med-{i}")
        about = checked(a.about, med.name) if a else None
        meds_out.append(MedicationExplained(item_id=f"med-{i}", source=med, about_medicine=about,
                                            explanation_source="ai" if about else "none"))

    stats.explained = sum(x.explanation_source == "ai" for x in [*labs_out, *meds_out])
    if stats.rejected:
        warnings.append(f"ai_text_rejected: {stats.rejected} explanation(s) failed the safety checks and were removed")
    if not rep.labs and not rep.medications:
        warnings.append("nothing_to_explain: the report has no lab results or medicines "
                        "(free-text reports are not explained in this version)")

    count = {p: sum(f.position == p for f in facts)
             for p in ("above_range", "below_range", "within_range", "not_compared")}
    overview = Overview(
        labs_total=len(facts), above_range=count["above_range"], below_range=count["below_range"],
        within_range=count["within_range"], not_compared=count["not_compared"],
        printed_flag_disagreements=sum(f.printed_flag_disagrees for f in facts),
        text=wording.overview_text(lang, len(facts), count["above_range"], count["below_range"],
                                   count["within_range"], count["not_compared"]))

    disclaimer = wording.DISCLAIMER[lang]
    if rep.needs_review:
        disclaimer += " " + wording.UNREVIEWED[lang]

    resp = TranslateResponse(
        request_id=request_id, document_id=req.document_id, language=lang, disclaimer=disclaimer,
        based_on_unreviewed_extraction=rep.needs_review, overview=overview, labs=labs_out, medications=meds_out,
        model=ModelInfo(provider=explainer.name, model=model_used), warnings=warnings)
    return resp, stats

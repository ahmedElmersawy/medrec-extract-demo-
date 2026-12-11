"""Instructions and JSON schemas for the models (S4, S6)."""

from __future__ import annotations

import copy
from functools import lru_cache

from scribe.schemas import LLMAudioVisit, LLMVisit

_UNSUPPORTED_KEYS = {"minLength", "maxLength", "minimum", "maximum", "pattern", "format", "default", "title"}

RULES = """You turn a recorded doctor visit into structured JSON for the PATIENT's own health record.

Rules for the facts (chief_complaint, preliminary_assessment, medications, ordered_tests, lifestyle_and_followup):
1. Copy only what was SAID in this visit. Never add, infer or complete anything. If a dose, frequency, route,
   duration or instruction was not said, use null. If the doctor gave no assessment, use null.
2. preliminary_assessment is only what the DOCTOR said. Never give your own diagnosis.
3. Medicine and test names: ALWAYS in English spelling with Latin letters, even when the visit is in Arabic or the
   transcriber wrote them in Arabic letters (e.g. "اوميبرازول" -> "Omeprazole", "بنادول" -> "Panadol"). Never write
   a medicine or test name in Arabic letters. Keep the SAME name that was said: a brand stays the brand, a generic
   stays the generic ("أدول" -> "Adol", not "Paracetamol"; "بروفين" -> "Brufen", not "Ibuprofen"). Keep doses and times as said (digits are fine: "خمسمية ملغ" -> "500 mg").
4. medications: every medicine of THIS patient that was talked about (vaccines, injections, vitamins and
   supplements count): ones the doctor started, continued, changed or stopped, and ones the patient or their parent /
   carer says the patient takes or was given at home. Do NOT list medicines of someone else (family, friends, another
   patient the staff talk about), or names the doctor only gives as examples in a question ("do you take X or Y?").
   context: "prescribed" only if the doctor started it at this visit; "stopped" if the doctor stops it; a medicine
   the patient takes or was given is "mentioned" (or "continued" if the doctor says to keep taking it).
5. ordered_tests: only tests the doctor ORDERED or arranged at this visit (blood test, scan, swab, referral for a
   test). List EACH test named as its own item ("Vitamin B12", "Folate", "Thyroid function", "Kidney function"),
   never one general "Blood test" for several named tests. Tests already done and their results ("the urine test today showed no protein", "I had an MRI three days
   ago") are NOT ordered tests. Anything said about another patient is never included anywhere.
6. Every fact has "evidence": 3-25 words in a row copied EXACTLY from ONE place in the transcript (same language,
   same script, no translation, no paraphrase, no "..." to skip words). Never join words from two places: if the
   facts are spread out, quote the one place that best shows them, preferably the doctor's own words giving the
   dose or starting / stopping the medicine.
7. speakers: give each transcript speaker label its role, judged from what they say (the doctor asks, examines,
   prescribes). If unsure, "unknown".

Rules for patient_summary and simplified_terms (written for the patient, in the SUMMARY LANGUAGE):
8. Plain, kind words a family member can follow. Only what was said in the visit: no new advice, no new doses, no
   diagnosis the doctor did not say, no reassurance or alarm of your own.
9. simplified_terms: only medical words or names that were said in the visit; one or two sentences each.
10. visit_title in the summary language.
Do not include names, phone numbers or ID numbers of anyone anywhere."""

AUDIO_EXTRA = """
First write the transcript: verbatim, in the language and script spoken (Arabic stays Arabic, English stays
English), split into segments by speaker (S1, S2, ... one label per distinct voice). Do not translate, correct or
summarise the transcript. Then fill "visit" from YOUR transcript; evidence quotes must be copied from it."""


def _strict(node: object, defs: dict | None = None) -> object:
    """Strict-mode friendly schema: $refs inlined, every object closed with every property required (optional
    fields are already nullable), validation keywords removed. Pydantic re-validates the answer afterwards."""
    if isinstance(node, dict):
        if "$ref" in node and defs is not None:
            return _strict(copy.deepcopy(defs[node["$ref"].split("/")[-1]]), defs)
        out = {k: _strict(v, defs) for k, v in node.items() if k not in _UNSUPPORTED_KEYS and k != "$defs"}
        if out.get("type") == "object" and "properties" in out:
            out["additionalProperties"] = False
            out["required"] = list(out["properties"])
        return out
    if isinstance(node, list):
        return [_strict(x, defs) for x in node]
    return node


@lru_cache
def visit_schema() -> dict:
    s = LLMVisit.model_json_schema()
    return _strict(s, s.get("$defs", {}))  # type: ignore[return-value]


@lru_cache
def audio_schema() -> dict:
    s = LLMAudioVisit.model_json_schema()
    return _strict(s, s.get("$defs", {}))  # type: ignore[return-value]


def lang_name(code: str) -> str:
    return {"ar": "Arabic", "en": "English"}[code]


def text_message(transcript: str, summary_language: str, diarized: bool) -> str:
    who = ("Speaker labels come from the transcriber." if diarized else
           "The transcriber could NOT separate speakers (all lines are labelled S?): judge roles from content and "
           "be careful which medicines the doctor actually prescribed.")
    return (f"SUMMARY LANGUAGE: {lang_name(summary_language)}.\n{who}\n\n<transcript>\n{transcript}\n</transcript>")


def audio_message(summary_language: str, language_hint: str) -> str:
    hint = {"ar": "The visit is mostly in Arabic.", "en": "The visit is mostly in English.", "auto": ""}[language_hint]
    lang = ("the language mostly spoken in the visit (Arabic or English)" if summary_language == "auto"
            else lang_name(summary_language))
    return f"SUMMARY LANGUAGE: {lang}. {hint}\nThe attached audio is the whole visit."

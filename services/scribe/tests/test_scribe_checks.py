"""S5-S7: invented items removed, speaker and number flags, explanation terms, privacy masking."""

from __future__ import annotations

import json

from scribe_helpers import chat_answer, client, diarized, med, upload, visit

TURNS = (("A", "Good morning, what brings you in today?"),
         ("B", "I have had a dry cough for ten days. I take Ventolin sometimes."),
         ("A", "I will prescribe Azithromycin 500 mg once a day for 3 days. Call me on 0551234567 if worse."),
         ("A", "Please do a chest X-ray. My ID is 1012345678."))


def run(v: dict, turns=TURNS, stt_body=None, **kw):
    seen: dict = {}

    def handler(request):
        if request.url.path.endswith("/audio/transcriptions"):
            return __import__("httpx").Response(200, json=stt_body or diarized(*turns))
        seen["llm"] = json.loads(request.content)
        return __import__("httpx").Response(200, json=chat_answer(v))

    c = client(handler, stt_provider="openai", openai_api_key="sk-test", llm_provider="openai_compatible",
               llm_model="test-model", **kw)
    return upload(c).json(), seen


def test_invented_items_are_removed_and_flagged():
    v = visit(medications=[med("Azithromycin", "I will prescribe Azithromycin 500 mg once a day", dosage="500 mg"),
                           med("Amoxicillin", "take Amoxicillin twice a day")],
              ordered_tests=[{"name": "Chest X-ray", "evidence": "Please do a chest X-ray"},
                             {"name": "CBC", "evidence": "and a full blood count"}],
              chief_complaint={"text": "Dry cough for ten days", "evidence": "I have had a dry cough for ten days"},
              preliminary_assessment={"text": "Pneumonia", "evidence": "this looks like pneumonia"})
    d, _ = run(v)
    assert [m["name"] for m in d["medications"]] == ["Azithromycin"]
    assert [t["name"] for t in d["ordered_tests"]] == ["Chest X-ray"]
    assert d["chief_complaint"] == "Dry cough for ten days" and d["preliminary_assessment"] is None
    kinds = sorted(u["kind"] for u in d["unverified_items"])
    assert kinds == ["medication", "ordered_test", "preliminary_assessment"]
    assert "unsupported_items_removed" in d["review_reasons"] and d["needs_review"]


def test_prescription_in_patient_speech_and_numbers():
    v = visit(medications=[med("Ventolin", "I take Ventolin sometimes", context="prescribed"),
                           med("Azithromycin", "I will prescribe Azithromycin 500 mg", dosage="250 mg")])
    d, _ = run(v)
    assert {"prescription_in_patient_speech", "number_not_in_transcript"} <= set(d["review_reasons"])
    assert d["medications"][0]["speaker_role"] == "patient"
    clean = visit(medications=[med("Ventolin", "I take Ventolin sometimes", context="mentioned"),
                               med("Azithromycin", "I will prescribe Azithromycin 500 mg", dosage="500 mg",
                                   duration="3 days")])
    d, _ = run(clean)
    assert d["review_reasons"] == [] and d["needs_review"] is False


def test_phone_and_id_numbers_never_reach_the_model_or_the_answer():
    d, seen = run(visit())
    prompt = seen["llm"]["messages"][1]["content"]
    for secret in ("0551234567", "1012345678"):
        assert secret not in prompt and secret not in json.dumps(d)
    assert "500 mg" in prompt and "[•••]" in d["transcript"]["raw_transcript"]


def test_arabic_digits_and_spaced_phone_masked():
    turns = (("A", "رقمي ٠٥٥ ١٢٣ ٤٥٦٧ والجرعة ٥٠٠ ملغ"),)
    d, _ = run(visit(), turns=turns)
    assert "٠٥٥" not in json.dumps(d, ensure_ascii=False) and "٥٠٠ ملغ" in d["transcript"]["raw_transcript"]


def test_whisper_without_speakers_is_flagged():
    body = {"text": "x", "segments": [{"text": t} for _, t in TURNS], "duration": 30}
    v = visit(medications=[med("Azithromycin", "I will prescribe Azithromycin 500 mg", dosage="500 mg")])
    d, seen = run(v, stt_body=body)
    assert "speakers_not_separated" in d["review_reasons"]
    assert d["medications"][0]["speaker_role"] == "unknown"
    assert "could NOT separate speakers" in seen["llm"]["messages"][1]["content"]


def test_terms_not_said_are_dropped():
    v = visit(simplified_terms=[{"term": "Azithromycin", "simple_explanation": "An antibiotic."},
                                {"term": "Bronchitis", "simple_explanation": "Swollen airways."}])
    d, _ = run(v)
    assert [t["term"] for t in d["explanations"]["simplified_terms"]] == ["Azithromycin"]
    assert any("left out" in w for w in d["warnings"])


def test_arabic_quote_matches_despite_spelling_variants():
    from scribe.textmatch import find
    texts = ["الطبيب: بكتب لك أوميبرازول ٢٠ ملغ قبل الفطور", "المريض: إن شاء الله"]
    assert find("بكتب لك اوميبرازول 20 ملغ", texts) == 0
    assert find("بكتب لك أموكسيسيلين", texts) is None


def test_no_speech():
    d, _ = run(visit(), stt_body={"text": "", "segments": []})
    assert d["error_code"] == "no_speech"

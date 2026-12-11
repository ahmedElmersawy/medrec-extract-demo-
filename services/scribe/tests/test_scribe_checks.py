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
    removed = {u["text"]: u["evidence"] for u in d["unverified_items"]}
    assert removed["Amoxicillin"] == "take Amoxicillin twice a day"  # the failed quote is kept for review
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


def test_quote_ignores_arabic_article_and_unit_spelling():
    from scribe.textmatch import find
    assert find("البانادول حبتين", ["وتاخذ له شي", "بانادول حبتين"]) == 1
    assert find("give him aspirin 300 milligrams chewable", ["joy give him aspirin 300 mg chewable and gtn"]) == 0
    assert find("give him aspirin 300 micrograms chewable", ["joy give him aspirin 300 mg chewable and gtn"]) is None
    assert find("ثلاث مرات في اليوم 7 ايام", ["كريم فيوسيدين 3 مرات في يوم 7 ايام"]) == 0
    assert find("خمس مرات في اليوم 7 ايام", ["كريم فيوسيدين 3 مرات في يوم 7 ايام"]) is None


def test_quote_ignores_filler_sounds():
    from scribe.textmatch import find
    texts = ["Patient: I took some, um, um, Nurofen yesterday, uh, for the pain."]
    assert find("I took some Nurofen yesterday for the pain", texts) == 0
    assert find("I took some Ibuprofen yesterday for the pain", texts) is None


def test_long_quote_may_miss_one_word_but_never_the_name():
    from scribe.textmatch import find
    texts = ["Doctor: we will stop Diamicron and give you instead a tablet called Sitagliptin 100 mg once a day"]
    q = "we will stop Diamicron and hand you instead a tablet called Sitagliptin 100 mg once a day"
    assert find(q, texts, "Sitagliptin") == 0  # one paraphrased word
    swapped = "we will stop Diamicron and give you instead a tablet called Sitagliptan 100 mg once a day"
    assert find(swapped.replace("Sitagliptan", "Vildagliptin"), texts, "Vildagliptin") is None  # name swapped
    assert find("we will stop Diamicron and hand you instead a capsule called Sitagliptin", texts) is None  # 2 words


def test_quote_may_run_over_three_segments():
    from scribe.textmatch import find
    texts = ["Doctor: so we will try", "a stronger cream,", "Betnovate, twice a day.", "Patient: okay"]
    assert find("so we will try a stronger cream Betnovate twice a day", texts) == 0
    assert find("so we will try a stronger cream Dermovate four times a day", texts) is None


def test_quote_with_ellipsis_needs_every_part_close_together():
    from scribe.textmatch import find
    texts = ["Doctor: I'm going to prescribe you fexofenadine.", "Patient: right", "Doctor: one tablet a day",
             "Patient: thanks", "Doctor: okay", "Doctor: okay", "Doctor: and Betnovate cream twice daily"]
    assert find("I'm going to prescribe you fexofenadine... one tablet a day", texts) == 0
    assert find("I'm going to prescribe you fexofenadine... two tablets at night", texts) is None  # made-up part
    assert find("prescribe you fexofenadine... and Betnovate cream twice daily", texts) is None  # parts far apart
    assert find("prescribe... Betnovate", texts) is None  # one-word scraps prove nothing


def test_no_speech():
    d, _ = run(visit(), stt_body={"text": "", "segments": []})
    assert d["error_code"] == "no_speech"

"""Stand-in providers: no network, no keys. They answer with a made-up visit (or, for the benchmark's wiring
check, with the answer key registered for that audio / transcript). Every answer they give is marked mock."""

from __future__ import annotations

import hashlib

from scribe.audio import Audio
from scribe.providers import AudioResult, LLMResult, Seg, STTResult, Usage
from scribe.schemas import LLMAudioVisit, LLMSegment, LLMVisit

# Made-up visit (Gulf Arabic with English medicine and test names). Not real data.
SAMPLE: list[tuple[str, str]] = [
    ("S1", "السلام عليكم، وش تشتكي منه اليوم؟"),
    ("S2", "وعليكم السلام دكتور، عندي حرقان في الصدر بعد الأكل من أسبوع تقريبا."),
    ("S1", "تاخذ أي أدوية حاليا؟"),
    ("S2", "آخذ Panadol أحيانا إذا صار عندي صداع."),
    ("S1", "طيب، الأعراض تشير إلى ارتجاع المريء، يعني GERD. بكتب لك Esomeprazole 40 mg مرة يوميا قبل الفطور لمدة 14 يوم."),
    ("S1", "وأبغاك تسوي تحليل H. pylori في البراز وتحليل CBC."),
    ("S1", "تجنب الأكل الحار والقهوة على الريق، وراجعني بعد أسبوعين مع النتائج."),
    ("S2", "إن شاء الله، شكرا دكتور."),
]


def _sample_visit(lang: str) -> dict:
    ar = lang == "ar"
    return {
        "speakers": [{"label": "S1", "role": "doctor"}, {"label": "S2", "role": "patient"}],
        "visit_title": "زيارة بسبب حرقة المعدة" if ar else "Heartburn visit",
        "chief_complaint": {"text": "حرقان في الصدر بعد الأكل من أسبوع" if ar else
                            "Burning in the chest after meals for about a week",
                            "evidence": "عندي حرقان في الصدر بعد الأكل من أسبوع تقريبا"},
        "preliminary_assessment": {"text": "ارتجاع المريء (GERD)",
                                   "evidence": "الأعراض تشير إلى ارتجاع المريء، يعني GERD"},
        "medications": [
            {"name": "Esomeprazole", "dosage": "40 mg", "frequency": "once a day", "route": None,
             "duration": "14 days", "instructions": "before breakfast", "context": "prescribed",
             "evidence": "بكتب لك Esomeprazole 40 mg مرة يوميا قبل الفطور لمدة 14 يوم"},
            {"name": "Panadol", "dosage": None, "frequency": "sometimes, for headache", "route": None,
             "duration": None, "instructions": None, "context": "mentioned",
             "evidence": "آخذ Panadol أحيانا إذا صار عندي صداع"},
        ],
        "ordered_tests": [
            {"name": "H. pylori stool antigen", "evidence": "تحليل H. pylori في البراز"},
            {"name": "CBC", "evidence": "وتحليل CBC"},
        ],
        "lifestyle_and_followup": [
            {"text": "تجنب الأكل الحار والقهوة على الريق" if ar else
             "Avoid spicy food and coffee on an empty stomach",
             "evidence": "تجنب الأكل الحار والقهوة على الريق"},
            {"text": "مراجعة بعد أسبوعين مع النتائج" if ar else "Follow-up in two weeks with the results",
             "evidence": "وراجعني بعد أسبوعين مع النتائج"},
        ],
        "patient_summary": (
            "راجعت الطبيب بسبب حرقان في الصدر بعد الأكل منذ أسبوع. قال الطبيب إن الأعراض تشير إلى ارتجاع المريء، "
            "ووصف دواء إيزوميبرازول 40 ملغ مرة يوميًا قبل الفطور لمدة 14 يومًا، وطلب تحليل جرثومة المعدة في البراز "
            "وتحليل صورة الدم الكاملة. طلب منك تجنب الأكل الحار والقهوة على معدة فارغة، والعودة بعد أسبوعين مع النتائج."
            if ar else
            "You saw the doctor for burning in the chest after meals for a week. The doctor said the symptoms point to "
            "acid reflux and prescribed Esomeprazole 40 mg once a day before breakfast for 14 days. The doctor ordered a "
            "stool test for H. pylori and a complete blood count, asked you to avoid spicy food and coffee on an empty "
            "stomach, and to come back in two weeks with the results."),
        "simplified_terms": [
            {"term": "GERD", "simple_explanation":
                "ارتجاع المريء: رجوع حمض المعدة إلى أنبوب الطعام، فيسبب حرقة بعد الأكل." if ar else
                "Acid reflux: stomach acid flowing back into the food pipe, causing heartburn after meals."},
            {"term": "H. pylori", "simple_explanation":
                "جرثومة قد تعيش في المعدة وتسبب التهابها؛ يُبحث عنها في عينة البراز." if ar else
                "A germ that can live in the stomach and irritate it; the stool test looks for it."},
            {"term": "CBC", "simple_explanation":
                "صورة الدم الكاملة: تحليل يعدّ خلايا الدم." if ar else
                "Complete blood count: a blood test that counts the blood cells."},
        ],
    }


def sample_transcript() -> str:
    return "\n".join(f"{s}: {t}" for s, t in SAMPLE)


# Benchmark wiring check: answer keys registered per audio / transcript (sha256) by the eval tool.
TRUTH_AUDIO: dict[str, list[tuple[str, str]]] = {}
TRUTH_VISIT: dict[str, dict] = {}


def sha(data: bytes | str) -> str:
    return hashlib.sha256(data.encode() if isinstance(data, str) else data).hexdigest()


def _empty_visit(lang: str) -> dict:
    return {"speakers": [], "visit_title": None, "chief_complaint": None, "preliminary_assessment": None,
            "medications": [], "ordered_tests": [], "lifestyle_and_followup": [],
            "patient_summary": "" , "simplified_terms": []}


class MockSTT:
    name = "mock"
    model = "mock"

    def transcribe(self, audio: Audio, language_hint: str) -> STTResult:
        turns = TRUTH_AUDIO.get(sha(audio.data), SAMPLE)
        return STTResult([Seg(s, t) for s, t in turns], True, "mock", None, None)


class MockLLM:
    name = "mock"
    model = "mock"

    def structure(self, transcript: str, summary_language: str, diarized: bool) -> LLMResult:
        if sha(transcript) in TRUTH_VISIT:
            visit = TRUTH_VISIT[sha(transcript)]
        elif transcript == sample_transcript():
            visit = _sample_visit(summary_language)
        else:
            visit = _empty_visit(summary_language)
        return LLMResult(LLMVisit.model_validate(visit), Usage("mock"))


class MockAudio:
    name = "mock"
    model = "mock"

    def process(self, audio: Audio, summary_language: str, language_hint: str) -> AudioResult:
        turns = TRUTH_AUDIO.get(sha(audio.data), SAMPLE)
        lang = summary_language if summary_language != "auto" else "ar"
        text = "\n".join(f"{s}: {t}" for s, t in turns)
        visit = TRUTH_VISIT.get(sha(text)) or (_sample_visit(lang) if turns is SAMPLE else _empty_visit(lang))
        parsed = LLMAudioVisit(language="mixed", transcript=[LLMSegment(speaker=s, text=t) for s, t in turns],
                               visit=LLMVisit.model_validate(visit))
        return AudioResult(parsed, Usage("mock"))

"""Offline explainer for tests and local runs: fixed sentences, no network."""

from __future__ import annotations

from translator.llm.base import Answer, AnswerItem, AskItem, ExplainResult, Explainer

_ABOUT = {
    ("lab_test", "en"): "This test measures a substance in your blood or body fluids.",
    ("lab_test", "ar"): "يقيس هذا التحليل مادة في الدم أو في سوائل الجسم.",
    ("medicine", "en"): "This is a medicine your doctor listed on the report.",
    ("medicine", "ar"): "هذا دواء مذكور في التقرير من قبل طبيبك.",
}
_CONTEXT = {
    "en": "A result outside the range can have different causes, and a doctor reads it with your other "
          "results. Discuss it with your doctor.",
    "ar": "قد يكون للنتيجة خارج المعدل أسباب مختلفة، ويقرؤها الطبيب مع نتائجك الأخرى. ناقشها مع طبيبك.",
}


class MockExplainer(Explainer):
    name = "mock"
    model = "mock"

    def explain(self, items: list[AskItem], language: str) -> ExplainResult:
        out = []
        for it in items:
            ctx = _CONTEXT[language] if it.position in ("above_range", "below_range") else None
            out.append(AnswerItem(item_id=it.item_id, about=_ABOUT[(it.kind, language)], general_context=ctx))
        return ExplainResult(Answer(items=out), self.model)

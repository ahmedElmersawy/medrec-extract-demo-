# Layer 1: Plain-Language Report Translator, first version

> **Scheme change (2026-12-09):** the product pyramid is now 0 Ingestion, 1 Speech-to-Text (AI scribe),
> 2 Text LLM (RAG): AI Health Assistant & Plain-Language Summaries, 3 AI Doctor Visit Brief. This translator is
> the first piece of **layer 2** (plain-language summaries). It is parked on this branch until layer 2 starts.
>
> **Reordered later on 2026-12-09:** 0 Ingestion, 1 Patient record & timeline (`docs/DESIGN_layer1_record.md`),
> 2 Doctor visit brief, 3 Visit recorder / scribe, 4 Assistant & plain-language summaries. The translator now
> belongs to **layer 4**.

Status: first working version on branch `layer1-translator` (2026-12-09). Mock model by default; one live
check with Gemini Flash-Lite on a made-up report.

## Decisions made (please review)

| # | Decision | Why | Change it if… |
|---|---|---|---|
| 1 | Separate service (`services/translator`) that takes the Layer 0 JSON | Layer 0 stays extraction-only; the backend can store the Layer 0 result and translate later or again in the other language | the backend prefers one call that does both |
| 2 | Below / within / above is computed **by code** against the range printed on the same report | an LLM must not judge results; the printed range is the lab's own | — |
| 3 | We never say "normal" or "abnormal", only "within / above / below the printed range" | the range is the lab's; only a doctor decides what it means for the patient | product wants other wording |
| 4 | Ranges for a sex or age group (`M: 13-17 F: 12-15`, `Adult: …`) are **not compared** | we do not know the patient's sex or age; comparing could be wrong | the backend can send sex and age: then the right range can be chosen |
| 5 | The model sees **names only** (test name, unit, position, medicine name), no values, doses, dates, organisations or text | less patient data sent; the model cannot restate a number wrongly | — |
| 6 | AI text is general ("what this test measures"); no causes list, no diagnosis, no advice; always "discuss with your doctor" | keeps this as health information, not medical care or advice | — |
| 7 | Every AI sentence is checked and **dropped** if it has a number, diagnosis/advice words, wrong language or garbled letters | fail closed: an item without an AI sentence is safe, a wrong one is not | — |
| 8 | A model failure still returns 200 with all code-written facts and a warning | the patient still sees their results and positions | the backend prefers an error to retry |
| 9 | Medicines: only "what this kind of medicine is generally used for", never dose or schedule | dosing text is treatment advice | — |
| 10 | Default model: Claude Haiku (cheapest that is likely good at Arabic) | cost; names-only prompts are small | the model test shows otherwise |

## What is not done yet

1. **Model choice for Layer 1.** Needs keys. Plan: 30 made-up reports (15 ar, 15 en) through 3–4 cheap
   models; count dropped sentences automatically; an Arabic reader (you) grades 60 sentences for correctness,
   spelling and tone. Cost is small (names only): about $0.001–0.005 per report.
2. **Free-text reports** (radiology, discharge text): not explained. Needs its own design: values in free
   text cannot be checked the same way.
3. **Patient sex and age** from the backend, to choose sex/age ranges (decision 4).
4. **Caching explanations per test name and language** (cheaper, same wording every time). Needs a store;
   this service keeps nothing on disk on purpose.
5. **Wording review** of the fixed sentences in `services/translator/translator/wording.py` by a native
   Arabic speaker and, ideally, a doctor.

## First live check (made-up data, Gemini Flash-Lite, free tier)

- English: clear, all checks passed after the fix for Arabic test names inside English text.
- Arabic: understandable but with spelling mistakes ("دوء" for "دواء", "إزيم" for "إنزيم") and one
  non-Arabic letter ("صڭة"). Garbled letters are now dropped; spelling mistakes are not caught. This is
  the main reason the model test needs an Arabic reader.

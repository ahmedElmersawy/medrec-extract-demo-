# PDF and Gemini stack for the visit brief (bilingual 1-page PDF + Gemini suggested questions)

Research date: 18 December 2026. All page contents were read on that date unless a different date is given.

## 1. Library versions: reportlab, arabic-reshaper, python-bidi

### Takeaway
All three versions in the spec are correct and are the latest on PyPI: ReportLab 5.1.3 (1 Dec 2026), arabic-reshaper 3.1.0 (2 Nov 2026) and python-bidi 0.6.12 (20 Oct 2026). The 5.x line changed security defaults and removed old options. It did not change the PDF output, platypus, or the TTF font handling.

### Cited Findings
- reportlab latest = **5.1.3, released 1 Dec 2026**. Release history: 5.1.2 (25 Nov 2026), 5.1.1 (24 Nov 2026), 5.1.0 (22 Oct 2026), 5.0.1 (20 Aug 2026), 5.0.0 (18 Jun 2026), 4.5.1 (12 May 2026), 4.5.0 (29 Apr 2026), 4.4.10 (12 Feb 2026), 4.4.9 (15 Jan 2026) — [PyPI reportlab](https://pypi.org/project/reportlab/)
- The reportlab PyPI page lists the extras `accel`, `pycairo`, `bidi` and `shaping`. The page does not say what they do — [PyPI reportlab](https://pypi.org/project/reportlab/)
- The 5.0.0 release (18 Jun 2026) has "no new features" and no change in functionality or PDF output compared with 4.5. It comes from security reviews — [ReportLab 5.0 release notes](https://docs.reportlab.com/releases/notes/whats-new-50/)
- 5.0 breaking changes:
  - `trustedHosts` set to `None` now means **no** remote image source is trusted. Each host has to be whitelisted with the `RL_trustedHosts` env var or the `trustedHosts` setting.
  - The `_renderPM` and `_rl_renderPM` C extensions are removed. renderPM still works through rlPyCairo.
  - pyRXP is deprecated (ReportLab uses lxml).
  
  Source: [ReportLab 5.0 release notes](https://docs.reportlab.com/releases/notes/whats-new-50/)
- 5.0 requires Python ≥3.9 and lists support for Python 3.10–3.14 — [Release Notes 5.0 / PyPI metadata via search summary](https://docs.reportlab.com/releases/notes/whats-new-50/)
- 5.1 release notes contain:
  - rl_safe_eval sandbox-escape fixes (`str.format_map`, `g=None` globals, `visit_FunctionDef`)
  - "Use latin1 encoding in Canvas.getpdfdata"
  - trusted-host checks now also apply to redirected hosts
  - RLextra changes for accessible lists and actualText
  
  There is nothing on Arabic, RTL, shaping, platypus or TTF changes — [ReportLab 5.1 release notes](https://docs.reportlab.com/releases/notes/whats-new-51/)
- arabic-reshaper latest = **3.1.0, released 2 Nov 2026**. Before that: 3.0.1 (28 Apr 2026), 3.0.0 (10 Jan 2023). 2.1.2–2.1.4 are yanked — [PyPI arabic-reshaper](https://pypi.org/project/arabic-reshaper/)
- python-bidi latest = **0.6.12, released 20 Oct 2026**. It has two implementations:
  - `from bidi import get_display` is the Rust/unicode-bidi wrapper. It "implements higher version of the algorithm", with some gaps tracked in issue #25.
  - `from bidi.algorithm import get_display` is the older pure-Python one, "compatible with previous versions".
  
  Source: [PyPI python-bidi](https://pypi.org/project/python-bidi/)

### Inferences
- Pinning `reportlab==5.1.3`, `arabic-reshaper==3.1.0`, `python-bidi==0.6.12` matches the current state. A service that only uses local TTF fonts and platypus should see no 4.x→5.x breakage. The exception is remote images: if the PDF fetches a remote logo or image by URL, `trustedHosts` must be set.
- Pick one python-bidi import path on purpose. The Rust path (`from bidi import get_display`) is the modern default, and its output can differ slightly from the legacy Python path.

### Gaps
- I could not open the full ReportLab CHANGES.md for 5.1.1–5.1.3. The docs/hg changelog pages returned 403 or listed only links. The point releases may contain small fixes that are not covered here.
- I did not get the release dates of earlier python-bidi versions (the PyPI page was truncated). I did not read the changelog for 3.1.0 vs 3.0.x in arabic-reshaper.

## 2. Native Arabic shaping/RTL in ReportLab (HarfBuzz) — does it replace arabic-reshaper + python-bidi?

### Takeaway
ReportLab has had **experimental** native RTL and shaping since 4.4.0 (April 2025). It uses HarfBuzz for shaping and a bidi library, `rlbidi`. It is enabled with `pip install reportlab[bidi]` and `wordWrap='RTL'` on the paragraph style. ReportLab still calls it experimental with an undocumented, changing API. 5.0 and 5.1 did not promote it to stable. So arabic-reshaper + python-bidi is still the lower-risk choice for production. The native route is worth a side-by-side test.

### Cited Findings
- 4.4.0 (announced 17 Apr 2025) added experimental support for Arabic, Hebrew, Persian, South Asian, Thai and Khmer. Shaping is built on HarfBuzz, and "bidirectional text libraries" handle reordering. "we don't promise we're rendering these languages correctly". The team planned to call it 5.0 once the output was confirmed — [ReportLab Substack, 4.4.0](https://reportlab.substack.com/p/reportlab-440-arabic-accessible-tables); [reportlab-users announcement](https://pairlist2.pair.net/pipermail/reportlab-users/2025-April/012355.html)
- In practice, 5.0 shipped (June 2026) as a security-only release with "no new features". The notes say nothing about RTL or shaping, so the "5.0 = all scripts" plan did not happen — [ReportLab 5.0 release notes](https://docs.reportlab.com/releases/notes/whats-new-50/)
- How to enable it, according to the official Arabic page:
  - Install reportlab > 4.4.0 with the bidi extra (`reportlab[bidi]`), or install `rlbidi` from ReportLab's own index (`pip install rlbidi -i https://www.reportlab.com/pypi`).
  - Use a TrueType font.
  - Set `wordWrap="RTL"` on the paragraph style, e.g. `<paraStyle name="normal_arabic" parent="normal" wordWrap="RTL" alignment="right"/>`.
  - Suggested fonts are Amiri, Noto Naskh Arabic and Tahoma. Arial "seems to give reasonable results".
  
  Source: [ReportLab Arabic docs](https://docs.reportlab.com/rl-arabic/)
- The same page carries these caveats:
  - The feature is experimental and needs native-speaker review.
  - `rlbidi` is hosted only on ReportLab's repository for now.
  - "The API is not formally documented and is likely to change".
  - Open-source users are pointed to `tests/test_arabic.py` for examples.
  
  Source: [ReportLab Arabic docs](https://docs.reportlab.com/rl-arabic/)
- ReportLab's Arabic example lists known problems: a bug in the bidi+shaped case for drawString, and problems with shaped glyphs inside paragraphs. It advises using `wordWrap=RTL` for Arabic paragraphs and **not** setting `shaping=1` there — [ReportLab test_062_arabic example (via search summary)](https://www.reportlab.com/examples/rml/test/test_062_arabic.pdf)
- The shaping tests in ReportLab's suite are skipped unless `uharfbuzz` is installed, which suggests uharfbuzz is the shaping backend — [Debian source test_arabic.py](https://sources.debian.org/src/python-reportlab/4.4.9-1/tests/test_arabic.py)
- The PyPI metadata now includes a `shaping` extra alongside `bidi` — [PyPI reportlab](https://pypi.org/project/reportlab/)

### Inferences
- Recommended for the demo/1-page brief: keep **arabic-reshaper + python-bidi**. Reshape and reorder each Arabic string before passing it to a `Paragraph` with a TTF Arabic font (Amiri or Noto Naskh Arabic) and right alignment. This path is well known and does not depend on a ReportLab-only index.
- Optional experiment: `reportlab[bidi,shaping]` plus `wordWrap='RTL'`, with **no** manual reshape. Never combine the two paths: pre-reshaping text and then letting ReportLab bidi it again would reverse the order twice.
- Whichever path is chosen, an Arabic speaker must check the rendered output, especially lam-alef ligatures, digits and mixed English drug names inside Arabic lines.

### Gaps
- I found no official documentation for a `shaping` ParagraphStyle attribute or rl_config flag in 5.x, and none for exactly what the `shaping` extra installs (presumably uharfbuzz, not confirmed).
- I found no statement saying whether `rlbidi` is now on PyPI or merged into reportlab 5.1.x.

## 3. Guaranteeing the PDF fits on exactly one page

### Takeaway
Measure the content first with `flowable.wrap(availWidth, availHeight)` (or `wrapOn`). Then put the variable-length block inside `KeepInFrame(maxWidth, maxHeight, content, mode='shrink')` so it scales down instead of spilling onto a second page. Keep a hard content budget upstream: cap the number of items and the characters per item. Assert the page count after building.

### Cited Findings
- `KeepInFrame` lives in `reportlab/platypus/flowables.py`. It takes maxWidth, maxHeight, content and `mode`, and the default mode is `shrink`. The alternatives are `truncate` (cut off), `overflow` and `error` — [reportlab flowables.py source](https://sources.debian.org/data/main/p/python-reportlab/4.4.9-1/src/reportlab/platypus/flowables.py); [reportlab-users "Truncating a flowable to fit a frame"](https://groups.google.com/g/reportlab-users/c/uqW7qVWjlYo)
- A common pattern is to wrap a table or block in `KeepInFrame(..., mode="shrink")` sized to the frame — [reportlab-users 2008 thread](https://pairlist2.pair.net/pipermail/reportlab-users/2008-March/006828.html)
- A single flowable taller than its frame raises `LayoutError` instead of splitting. Tables with oversize cells are a frequent cause — [reportlab-users "Table cell too large vertically"](https://groups.google.com/g/reportlab-users/c/wlIN3Fsg2VA)
- ReportLab's own KeepInFrame test output shows the modes in action — [test_029_keepinframe.pdf](https://www.reportlab.com/examples/rml/test/test_029_keepinframe.pdf)

### Inferences
- Recommended recipe:
  1. Build a single-frame `SimpleDocTemplate` or `BaseDocTemplate`.
  2. Sum `w, h = f.wrap(frame.width, frame.height)` over the fixed sections.
  3. Give the remaining height to `KeepInFrame(frame.width, remaining, variable_flowables, mode='shrink')`.
  4. Cap the shrink factor. If the needed scale falls below about 0.8, drop optional sections (for example the 4th question, or older meds) and re-measure, so the text stays readable.
  5. After `doc.build`, check that `doc.page == 1`, or read the PDF with pypdf and assert one page, in a test.
- Use `mode='error'` in unit tests and `mode='shrink'` in production. That way the tests catch content-budget regressions instead of silently shrinking the text.

### Gaps
- I found no current official user-guide text describing exactly how shrink scales (proportional font scaling) or how it interacts with hAlign/vAlign. Only source code and mailing-list descriptions were found.

## 4. Gemini model availability (deprecations page) — is gemini-2.5-flash-lite alive? Current Flash-Lite / Flash ids

### Takeaway
On the Gemini Developer API, `gemini-2.5-flash-lite` is **not deprecated**, but it is restricted to projects that have used Gemini 2.5 before and is not recommended for new projects. On Vertex AI it **retired on 20 Oct 2026**. The current stable Lite model is **`gemini-3.5-flash-lite`** (released 21 Jul 2026, no shutdown date announced). The current Flash model is **`gemini-3.8-flash`** (released 2 Sep 2026, no shutdown announced). A new Gemini 4 family (`gemini-4-hydrogen/neon/carbon`) now exists.

### Cited Findings
- Deprecations table for Flash and Flash-Lite. "Shutdown dates … indicate the earliest possible dates on which a model might be retired." Source: [Gemini API deprecations](https://aistudio.google.com/docs/deprecations) (ai.google.dev/gemini-api/docs/deprecations now 301-redirects here)
  - `gemini-3.8-flash`: released 2 Sep 2026, no shutdown announced.
  - `gemini-3.7-flash`: released 13 Aug 2026. The endpoint stays up and automatically routes to gemini-3.8-flash.
  - `gemini-3.6-flash`: released 21 Jul 2026, no shutdown announced.
  - `gemini-3.5-flash-lite`: released 21 Jul 2026, no shutdown announced.
  - `gemini-3.5-flash`: released 19 May 2026. It routes to gemini-3.6-flash.
  - `gemini-3.1-flash-lite`: released 7 May 2026, earliest shutdown **7 May 2027**, replacement gemini-3.5-flash-lite.
  - `gemini-3.1-flash-lite-preview`: shut down 25 May 2026.
  - `gemini-2.5-flash-lite`: released 22 Jul 2025, "not deprecated and remains available through the API until further notice". Access requires prior Gemini 2.5 model usage.
  - `gemini-2.5-flash`: shutdown **1 Dec 2026**, replacement gemini-3.5-flash-lite.
  - `gemini-2.5-pro`: shutdown 1 Dec 2026. It routes to gemini-3.8-flash.
  - `gemini-2.0-flash` and `gemini-2.0-flash-lite`: shutdown 1 Jun 2026.
- Models page:
  - `gemini-3.5-flash-lite` is "the fastest, most cost-effective 3.5 model for high-throughput execution" (stable).
  - `gemini-3.1-flash-lite` is stable.
  - `gemini-2.5-flash-lite` is "not deprecated, but limited access" and newer models are recommended.
  - Gemini 4 ids: `gemini-4-carbon` (top tier), `gemini-4-neon` (frontier, fast) and `gemini-4-hydrogen` (efficient everyday model, recommended for new projects). `gemini-4-argon` is listed as deprecated.
  
  Source: [Gemini API models](https://aistudio.google.com/docs/models)
- Vertex AI model page: "This model [Gemini 2.5 Flash-Lite] is being retired on October 20th, 2026" on the Gemini/Vertex platform, though it "may remain accessible through the Gemini API" — [Vertex AI Gemini 2.5 Flash-Lite](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/gemini/2-5-flash-lite)
- Conflict between surfaces: the Developer API says 2.5-flash-lite is "not deprecated", while Vertex AI says it was retired 20 Oct 2026. Both can be true because they are different platforms — [Gemini API deprecations](https://aistudio.google.com/docs/deprecations) vs [Vertex AI 2.5 Flash-Lite](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/gemini/2-5-flash-lite)

### Inferences
- Do **not** pin `gemini-2.5-flash-lite` for a new service. New projects or keys may not be able to call it at all. This matches the team's own note that only 3.5-flash-lite and 3.8-flash work on the free key.
- Recommended default: `gemini-3.5-flash-lite`, with `gemini-3.8-flash` as a quality fallback. Make the model id a config value, because Google now auto-routes old Flash endpoints to newer models, and output can change without a code change.
- `gemini-4-hydrogen` may be a worthwhile future candidate. Its pricing and deprecation status were not verified.

### Gaps
- `gemini-4-*` models were not in the deprecations Flash/Lite table I read. I did not check their pricing or stable/preview status.
- The deprecations page shows no last-updated date.

## 5. Gemini API data terms: free vs paid, training, human review, retention, ZDR

### Takeaway
On the **free (Unpaid) tier**, Google uses prompts and responses to improve its products, and human reviewers may read them. Google says not to send personal or sensitive data. On the **Paid tier** (a Cloud project with active billing), prompts are not used for training. They are logged for **55 days** for abuse monitoring only. **Guaranteed zero data retention is offered only via Vertex AI**, not the Developer API. Patient data must therefore never go through a free key.

### Cited Findings
- Unpaid Services (terms effective 23 Mar 2026), source [Gemini API Additional Terms](https://aistudio.google.com/docs/terms):
  - "Google uses the content you submit to the Services and any generated responses to provide, improve, and develop" products and ML technologies.
  - "human reviewers may read, annotate, and process your API input and output", after the data is disconnected from the account.
  - "Do not submit sensitive, confidential, or personal information to the Unpaid Services."
- Paid Services, source [Gemini API Additional Terms](https://aistudio.google.com/docs/terms):
  - "Google doesn't use your prompts … or responses to improve our products".
  - Google "logs prompts and responses for a limited period of time, solely for detecting and preventing violations" of the Prohibited Use Policy.
  - The API counts as Paid "only when accessing the API through a Cloud Project associated with an active billing account".
- Other terms points, source [Gemini API Additional Terms](https://aistudio.google.com/docs/terms):
  - Users must be 18+.
  - Only Paid Services may be used to serve users in the EEA, UK and Switzerland.
  - Grounding with Google Search/Maps data is stored for 30 days.
- The pricing page row "Used to improve our products" says Free = Yes and Paid = No for 3.5-flash-lite, 3.1-flash-lite, 2.5-flash-lite, 3.8-flash and 3.6-flash — [Gemini API pricing](https://aistudio.google.com/docs/pricing)
- Abuse monitoring keeps prompts, contextual information and outputs for **55 days**. That data is used only for policy enforcement and not to train models other than policy-enforcement models — [Gemini API abuse monitoring](https://ai.google.dev/gemini-api/docs/usage-policies)
- Separate from abuse logs: the AI Studio "data logging" feature (project-private logs) keeps logs for up to 55 days by default. They can be auto-deleted after 7/14/28/55 days — [Gemini API logs policy](https://ai.google.dev/gemini-api/docs/logs-policy)
- ZDR page: "if your workload requires guaranteed zero data retention or enterprise data processing agreements, use Vertex AI" — [Gemini API ZDR (search summary)](https://ai.google.dev/gemini-api/docs/zdr?hl=en)
- Vertex AI (Gemini Enterprise Agent Platform) data governance, source [Vertex AI data governance / ZDR](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/data-governance):
  - No training on customer data "without your prior permission or instruction".
  - Google may log prompts for abuse detection under Cloud ToS §4.3.
  - To get ZDR: keep request-response logging off (the default), set Interactions API `store=false`, and disable caching (`disableCache: true`, or `retentionType: EPHEMERAL`).
  - Features that keep data and cannot be turned off: Grounding with Search (3 days), Maps (30 days) and Deep Research (7 days). Avoid them.

### Inferences
- For any real patient data (PDPL/HIPAA context), use the Paid tier at minimum. Vertex AI with ZDR settings plus a BAA/DPA is preferable. Keep the free key for synthetic test patients only.
- Even on the paid Developer API, prompts sit in Google's abuse logs for 55 days. That should be disclosed in the privacy notice or DPIA. Send de-identified summaries (no name or ID) to the model.

### Gaps
- I did not find the formal process for getting the Cloud ToS §4.3 abuse-logging exemption for Google models on Vertex. The page only says to contact the account team for Advanced AI features.
- I did not verify a HIPAA BAA's coverage of the Gemini Developer API versus Vertex AI in December 2026.

## 6. Data residency: Vertex AI regions in KSA (Dammam me-central2) and Flash-Lite availability

### Takeaway
Google Cloud has a Dammam region (me-central2), and Vertex's endpoint tables include a Dammam column. But the **Gemini 3.5 Flash-Lite model page lists only `global`, `us`, `eu` and `asia-south1`**, so Flash-Lite is **not** confirmed in Dammam or Doha. Google also states that "Endpoints don't guarantee data residency or in-region ML processing." In-Kingdom processing with Gemini Flash-Lite is not available as far as documentation shows.

### Cited Findings
- Vertex locations page:
  - The Middle East table header is "Tel Aviv (me-west1) | Doha (me-central1) | Dammam (me-central2)", with rows for Gemini 2.5, 3.1 and 3.5 Flash-Lite. The availability cells came through empty in the fetch, so availability could not be read.
  - The page also says "Endpoints don't guarantee data residency or in-region ML processing."
  
  Source: [Vertex AI deployments and endpoints](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/locations)
- `gemini-3.5-flash-lite` on Vertex, source [Vertex AI Gemini 3.5 Flash-Lite](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/gemini/3-5-flash-lite):
  - ML processing: `us`, `eu`, `asia-south1`.
  - Standard PayGo: `global`, `us`, `eu`.
  - me-central1 and me-central2 are **not listed**.
  - Structured output is supported.
- The Vertex 2.5 Flash-Lite page lists no regions and says the model retired 20 Oct 2026 — [Vertex AI Gemini 2.5 Flash-Lite](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/gemini/2-5-flash-lite)
- The data-governance page does not mention Dammam or Saudi Arabia. In-memory cache is processed "in the region that serves the request", and the global endpoint may serve from any region — [Vertex AI data governance](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/data-governance)

### Inferences
- Unless Google's console or a test call to `me-central2` proves otherwise, assume Gemini Flash-Lite processing happens outside KSA (US/EU). For PDPL this is a cross-border transfer. It needs a lawful transfer basis and de-identification.
- The closest Google option is probably the `eu` endpoint, which gives an EU ML-processing guarantee, not KSA.

### Gaps
- The checkmark cells in the endpoint table did not render, so I could not confirm or rule out any Gemini model in me-central2. Verify this live with a test request to `me-central2-aiplatform.googleapis.com`.

## 7. Structured output best practice and pricing for the recommended Flash-Lite model

### Takeaway
Use JSON-schema structured output with a Pydantic model (e.g. `questions: list[str]` with `minItems: 3`, `maxItems: 4`). Only `minItems` and `maxItems` are enforced, so string length and content must still be validated in code. Pricing on the Gemini API paid tier (Standard), per 1M tokens:
- `gemini-3.5-flash-lite`: $0.30 input / $2.50 output
- `gemini-3.1-flash-lite`: $0.25 / $1.50
- `gemini-2.5-flash-lite`: $0.10 / $0.40
- `gemini-3.8-flash`: $0.75 / $3.75 until 31 Dec 2026, then $1.50 / $7.50 from 1 Jan 2027

### Cited Findings
- Structured output now appears in the docs with the Interactions API: `client.interactions.create(model=..., input=..., response_format={"type":"text","mime_type":"application/json","schema": Feedback.model_json_schema()})`, then `Feedback.model_validate_json(interaction.output_text)` — [Gemini API structured output](https://aistudio.google.com/docs/structured-output)
- Schema support, source [Gemini API structured output](https://aistudio.google.com/docs/structured-output):
  - Supported types: string, number, integer, boolean, object, array, null. Plus `properties`, `required`, `additionalProperties`, `enum`, `format`, `minimum`/`maximum`, `items`, `prefixItems`, `minItems`/`maxItems`, `title`, `description`.
  - `minLength`, `maxLength`, `uniqueItems` and similar are **silently stripped, not enforced**. Only `minItems`/`maxItems` are enforced.
  - `oneOf` acts like `anyOf`, and `allOf` is ignored.
  - Schemas that are too large or too deeply nested fail with 400 INVALID_ARGUMENT.
- Tips from the same page:
  - Keep property names short.
  - Make fields `required`, and allow null for fields that can be empty.
  - Put rules in `description`.
  - "always validate values in your application".
  
  Source: [Gemini API structured output](https://aistudio.google.com/docs/structured-output)
- Structured output combined with tools is in preview for Gemini 4 and Gemini 3 series models (e.g. `gemini-3.8-flash`) — [Gemini API structured output](https://aistudio.google.com/docs/structured-output)
- Vertex confirms that `gemini-3.5-flash-lite` supports structured output — [Vertex AI Gemini 3.5 Flash-Lite](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/gemini/3-5-flash-lite)
- Pricing (Standard tier, per 1M tokens), source [Gemini API pricing](https://aistudio.google.com/docs/pricing):
  - `gemini-3.5-flash-lite`: $0.30 input (text/image/video/audio), $2.50 output.
  - `gemini-3.1-flash-lite`: $0.25 input (text/image/video), $0.50 input (audio), $1.50 output.
  - `gemini-2.5-flash-lite`: $0.10 input (text/image/video), $0.30 input (audio), $0.40 output.
  - `gemini-3.8-flash` and `gemini-3.6-flash`: $0.75 input / $3.75 output through 31 Dec 2026, then $1.50 / $7.50 from 1 Jan 2027.
  - All of these are free of charge on the free tier.

### Inferences
- Suggested schema: `{"questions": array of string, minItems 3, maxItems 4}`, and optionally `language` as an enum `["ar","en"]`, or paired `{en, ar}` objects. Enforce the per-question character cap and dedupe in Python, then retry or truncate.
- Cost per brief is negligible. For example, 2k input + 200 output tokens on 3.5-flash-lite costs about $0.0006 + $0.0005 ≈ **$0.001** per brief. This figure is computed from the list prices above.
- 3.5-flash-lite is 3× the input and about 6× the output price of 2.5-flash-lite. 3.1-flash-lite is a cheaper fallback that stays stable until at least 7 May 2027.
- The older `generate_content(..., config={"response_mime_type":"application/json","response_json_schema": ...})` path is probably still supported in google-genai. Verify it against the SDK version you pin.

### Gaps
- The structured-output page I read covers only the Interactions API. I did not confirm the current `generateContent` parameter names (`response_json_schema` vs `response_schema`) or the current `google-genai` PyPI version.
- I did not read Vertex AI pricing for 3.5-flash-lite (it may differ from the Developer API), Batch or Flex discounts, or `gemini-4-hydrogen` pricing.

## 8. Alternatives with in-Kingdom hosting (brief)

### Takeaway
As of mid-December 2026, secondary sources say Google Cloud Dammam (resold through CNTXT) is the only clearly live hyperscaler region in KSA. Even there, managed Gemini Flash-Lite is not documented as available. Azure's Saudi region is announced for Q4 2026, with ALLaM via Microsoft Foundry. AWS is announced for December 2026. HUMAIN's ALLaM is the main local Arabic LLM. All of this comes from blogs and aggregators and should be verified with the providers.

### Cited Findings
- Google Cloud Dammam region:
  - It has been operational since about Nov 2023, with Vertex AI core capabilities since May 2024.
  - Saudi customers buy through the reseller CNTXT.
  - Dammam reportedly lacks A2/A3/A4 GPU machine families.
  
  Sources: [ISMENA: Google Cloud vs AWS in Saudi (2026)](https://www.ismena.com/articles/google-cloud-vs-aws-saudi-arabia/); [Cloud providers in Saudi Arabia (2026)](https://burhanhumayun.com/blog/cloud-providers-saudi-arabia/) (secondary)
- Azure "Saudi Arabia East" is announced for Q4 2026 (one source says November 2026). After an August 2026 HUMAIN–Microsoft announcement, ALLaM is to be offered via Microsoft Foundry. Azure OpenAI in-Kingdom was not confirmed — [The Stratify: ALLaM on Microsoft Foundry](https://thestratify.ai/blog/allam-microsoft-foundry-saudi-enterprise-architecture); [vision2030.ai Saudi cloud regions](https://vision2030.ai/sectors/technology/saudi-arabia-cloud-regions/) (secondary)
- AWS Saudi region is announced for December 2026. ALLaM on Bedrock is reported as scheduled, but the Bedrock scope at launch is not confirmed — [burhanhumayun.com](https://burhanhumayun.com/blog/cloud-providers-saudi-arabia/) (secondary)
- HUMAIN (PIF-owned): its flagship is ALLaM, an Arabic-first LLM. ALLaM 7B Instruct (preview) is on Hugging Face under Apache 2.0. HUMAIN is "not a cloud you can buy" — [Wikipedia: Humain](https://en.wikipedia.org/wiki/Humain); [burhanhumayun.com](https://burhanhumayun.com/blog/cloud-providers-saudi-arabia/)
- One source says no hyperscaler offered an in-region frontier-model endpoint in KSA. Self-hosting open-weight models on local GPUs is the main in-Kingdom option — [invisom: AI data residency KSA/UAE](https://www.invisom.com/insights/data-residency-sovereign-cloud-ai-saudi-uae/) (secondary)

### Inferences
- If in-Kingdom processing becomes a hard requirement, the realistic paths are:
  1. A self-hosted open-weight model, for example ALLaM-7B, on in-Kingdom GPUs (Dammam GCE without A-series GPUs, or a Riyadh colocation).
  2. Wait for ALLaM on Azure Foundry or Bedrock in the new KSA regions.
  
  For 3–4 suggested questions, a 7B model is likely adequate in quality, but it needs its own evaluation.

### Gaps
- All in-Kingdom alternative facts come from secondary blogs. I did not verify them against Microsoft, AWS or Google region service pages, or HUMAIN's own API offering.

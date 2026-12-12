"""Plain-language notes for terms a CEO or non-technical reader may not know.

Every generated document ends with a "Notes" section holding the terms (from GLOSSARY) that appear in its text, in
the order of this list. A document that uses none of them gets no notes. Patterns are case-sensitive unless they
start with (?i).
"""

from __future__ import annotations

import re

GLOSSARY: list[tuple[str, str, str]] = [  # (term as shown, pattern, meaning)
    # ---- product and project words
    ("Layer 0, 1, 2, 3, 4", r"\bLayers? [0-4]\b",
     "The product's building blocks in order: 0 reads documents, 1 builds the patient record, 2 doctor visit brief, "
     "3 visit scribe, 4 assistant and plain-language summaries."),
    ("Feature 0 / Feature 1", r"\bFeature [01]\b",
     "Feature 0 = the document reader (Layer 0). Feature 1 = the visit scribe."),
    ("MVP", r"\bMVP\b", "Minimum viable product: the smallest version that is useful enough to launch and learn from."),
    ("Specification (spec)", r"(?i)\bspec(ification)?s?\b", "The written description of what a feature must do."),
    ("Milestone (M1-M6)", r"\bM[1-6]\b", "A numbered stage of the work plan."),
    ("Decisions D32-D55", r"\bD\d{2}\b", "Numbered decisions recorded in the project's decisions file."),
    ("Ingestion", r"(?i)\bingest(ion|s|ed)?\b", "Taking in a document or file and turning it into our standard data."),
    ("Scribe", r"(?i)\bscribe\b", "The service that listens to a recorded doctor visit and writes the notes."),
    ("Timeline / patient record", r"(?i)\btimeline\b",
     "All of one patient's documents in date order, with tests and medicines tracked over time."),
    ("Intake channel", r"(?i)\bintake\b", "A way a record reaches the app: photo, upload, email, WhatsApp, file, link."),
    # ---- software words
    ("AI model", r"\b(AI model|model)s?\b", "The AI software that reads documents or audio and writes the answer."),
    ("LLM", r"\bLLMs?\b", "Large language model: an AI that reads and writes text (e.g. Gemini, Claude, GPT)."),
    ("Gemini / Claude / GPT", r"\b(Gemini|Claude|GPT)\b",
     "AI model families from Google, Anthropic and OpenAI."),
    ("Haiku / Sonnet / Opus", r"\b(Haiku|Sonnet|Opus)\b",
     "Claude models from smallest and cheapest (Haiku) to largest and most capable (Opus)."),
    ("Flash / Flash-Lite", r"\bFlash\b", "Fast, low-cost Gemini models; Flash-Lite is the cheapest."),
    ("Qwen", r"\bQwen", "An open AI model that we could run on our own servers (self-host)."),
    ("Self-host", r"(?i)\bself-host", "Running the AI model on our own servers instead of a provider's."),
    ("OpenRouter", r"\bOpenRouter\b", "A service that gives access to many AI models with one account and key."),
    ("AI provider", r"(?i)\b(AI|model|OpenRouter) providers?\b|\bprovider data terms\b",
     "The company whose AI model we call (Google, Anthropic, OpenAI...)."),
    ("Backup (fallback) model", r"(?i)\b(fallback|backup model)\b",
     "A second AI model from another company used automatically if the first one fails."),
    ("Vision model", r"(?i)\bvision\b", "An AI model that can read images such as scans and photos."),
    ("OCR", r"\bOCR\b", "Optical character recognition: turning a picture of text into text."),
    ("Speech-to-text (STT)", r"(?i)\b(speech-to-text|STT)\b", "Software that writes down what was said in a recording."),
    ("Whisper", r"\bWhisper\b", "Free, open-source speech-to-text software that runs on our own computer."),
    ("Transcript", r"(?i)\btranscripts?\b", "The written text of everything said in a recording."),
    ("Diarize / speakers", r"(?i)\bdiariz", "Telling the speakers apart in a recording (doctor, patient...)."),
    ("Prompt", r"(?i)\bprompts?\b", "The written instructions we give the AI model."),
    ("Token", r"(?i)\btokens?\b", "The unit AI companies charge by: roughly 3-4 letters of text."),
    ("Free key / free tier", r"(?i)\bfree key\b|\bfree-tier\b|\bfree daily quota\b|\bfree tier may use data\b|\bfree Gemini\b",
     "A no-cost AI account with daily limits; the provider may use the data, so no real patient data goes to it."),
    ("API", r"\bAPIs?\b", "A way for one piece of software to call another over the internet."),
    ("API key", r"(?i)\bAPI keys?\b|\bpaid keys?\b", "A password that lets our service use an AI company's model; paid "
                                                      "keys come with no-training, no-storage terms."),
    ("Endpoint", r"(?i)\bendpoints?\b", "One address (function) of a service that other software calls."),
    ("Backend", r"(?i)\bbackend\b", "The main server software of the app, which calls our AI services."),
    ("Microservice / service", r"(?i)\bmicroservice\b", "A small separate program that does one job for the app."),
    ("Webhook", r"(?i)\bwebhooks?\b", "An automatic message one system sends another when something happens."),
    ("Docker / container", r"(?i)\b(docker|container)\b", "A standard package that runs our service the same way on "
                                                          "any server."),
    ("SDK", r"\bSDKs?\b", "A ready-made code library for using a service."),
    ("JSON", r"\bJSON\b", "A standard structured text format that software reads; our common data format."),
    ("Schema", r"(?i)\bschemas?\b", "The fixed list of fields and rules the JSON must follow."),
    ("Load test", r"(?i)\bload test", "Sending many files at once to check the service stays fast and stable."),
    ("Automated tests", r"(?i)\bautomated tests\b", "Checks that run by themselves to catch mistakes in the code."),
    ("Repository / git / commit", r"\bGitHub\b|\b[Cc]ommitted\b|\bgit\b",
     "Where the code is stored with its full history (GitHub); a commit is one saved change."),
    ("Branch", r"(?i)\bbranch (feature|layer)", "A separate line of work in the code that is merged later."),
    ("README", r"\bREADME\b", "The how-to file that comes with the code."),
    ("Text layer", r"(?i)\btext layer\b", "The real text inside a digital PDF; scans have none and must be read by AI."),
    ("File types", r"\b(HEIC|AVIF|TIFF|WEBP|JPEG|PNG|DOCX)\b",
     "Picture and document formats: HEIC = iPhone photo, TIFF = fax, DOCX = Word."),
    ("Audio formats", r"\b(M4A|MP3|WAV|OGG|FLAC|AAC)\b", "Common sound-recording file formats."),
    ("HTTP 404 / 429", r"\bHTTP 4\d\d\b", "Error answers from a server: 404 = not available, 429 = daily limit reached."),
    ("SSRF", r"\bSSRF\b", "A kind of attack where a link tricks the server into reaching internal systems; blocked."),
    ("PII / PHI", r"\b(PII|PHI)\b", "Personal (and health) information that identifies a person."),
    ("Masked", r"(?i)\bmask(ed|ing)?\b", "Names and numbers replaced by placeholders so they are not shown or sent."),
    ("Zero data retention (ZDR)", r"(?i)\b(ZDR|zero data retention|zero disk retention)\b",
     "The provider or service keeps no copy of the data after answering."),
    ("DPA", r"\bDPA\b", "Data processing agreement: the contract on how a supplier handles our data."),
    # ---- testing words
    ("Benchmark", r"(?i)\bbenchmark", "A fair test of several options on the same material, to compare them."),
    ("Test set / dataset", r"(?i)\bdatasets?\b", "A collection of documents or recordings used for testing."),
    ("Public datasets", r"(?i)\bpublic (datasets?|test|practice)", "Collections published openly for research; "
                                                                     "no private patient data."),
    ("Synthetic / made-up", r"(?i)\b(synthetic|made-up)\b", "Created by us or a tool, with no real patient."),
    ("Answer key (ground truth)", r"(?i)\b(answer keys?|ground truth|truth)\b",
     "The correct answer for each test item, used to score the AI."),
    ("Labelling", r"(?i)\blabel(l)?ing\b", "A person writing or checking the correct answer for a test document."),
    ("Pass marks / targets", r"(?i)\bpass marks?\b|\bquality targets\b|\bpass/fail targets\b", "The minimum score an option must reach, agreed before "
                                                               "testing so the bar is not moved afterwards."),
    ("Hard gate", r"(?i)\bhard gates?\b|\bGate\b", "A rule that rules an option out completely if it is missed."),
    ("Silent error", r"(?i)\bsilent[- ]error", "A wrong value that the system did not flag, so nobody would check it."),
    ("Printed flag (H / L)", r"(?i)\bprinted flag\b",
     "The high / low mark the lab printed next to a result; copied as printed, never worked out by the AI."),
    ("Flagged / needs review", r"(?i)\b(flag(ged|s)?|needs review)\b",
     "Marked for a person to check before the result is used. A flag is not an error."),
    ("Held documents / held", r"(?i)\bheld (docs?|documents?|files)\b|\(\d+ held\)|\bthe held\b|\bheld docs\b",
     "Test documents that contain real people's names. They may go only to paid AI services that promise not to "
     "keep or train on the data."),
    ("No held", r"(?i)\bno held\b|\bwithout the held\b",
     "This model is tested WITHOUT the documents that contain real names (its service may keep data)."),
    ("Holdout / locked documents", r"(?i)\b(holdout|locked)\b",
     "Documents kept aside and used once, at the end, for the final fair score."),
    ("Dev (development) set", r"\(dev\)|\bdev\b", "The documents used during testing; the holdout is kept separate."),
    ("G01-G13", r"\bG\d{2}\b", "The 13 groups of test documents, e.g. G02 Arabic lab reports, G04 handwritten "
                               "prescriptions (full list in the 'Layer 0 test data' sheet)."),
    ("Behaviour tests", r"(?i)\bbehaviou?r\b", "Files the service must refuse or flag: not medical, broken, too big, "
                                              "password-protected."),
    ("Files / pages", r"(?i)\bfiles / pages\b|\d+ ?/ ?\d+ \(\d+ held\)",
     "Number of files sent to the AI, and the total pages inside them (one file can have many pages)."),
    ("Arrival route", r"(?i)\barrival routes?\b", "How a document reaches us: digital PDF, scan, phone photo, Word..."),
    ("Text accuracy / CER", r"\bCER\b|(?i:text accuracy)",
     "How much of the correct text the AI copied; CER is the share of characters it got wrong (0 = perfect)."),
    ("Recall / found", r"(?i)\brecall\b", "Of the items that should be found, the share the AI did find."),
    ("95th percentile", r"(?i)\bpercentile\b", "The time that 95 out of 100 files stay under."),
    ("Judge model", r"(?i)\bjudge\b", "An AI model used only to mark the answers against the answer key."),
    ("Trap items", r"(?i)\btraps?\b", "Things said in a visit that must NOT go into this patient's record "
                                     "(e.g. a friend's medicine)."),
    ("Quote check (evidence)", r"(?i)\bquote check\b|\bevidence quotes?\b|\bhas \"evidence\"|\bfact has evidence",
     "Every fact must come with the exact words from the transcript; a fact whose words cannot be found is removed."),
    ("Approach A / B", r"\bApproach [AB]\b|\bapproach [AB]\b",
     "A: the audio goes to one AI model. B: speech-to-text first, then a text AI model."),
    ("Set-up", r"(?i:\bset-ups\b)|\bSet-up\b", "One combination of AI models tested together."),
    ("Wrong items", r"(?i)\bwrong items\b", "Items the scribe listed that should not be in this patient's record."),
    ("Est. cost", r"(?i)\best\. cost\b", "Estimated cost of the whole test run for that model, at paid prices."),
    # ---- health data standards and systems
    ("EHR", r"\bEHRs?\b", "Electronic health record: the hospital's patient record system (e.g. Epic, Oracle Health)."),
    ("FHIR", r"\bFHIR\b", "The international standard format for exchanging health records between systems."),
    ("SMART on FHIR", r"\bSMART on FHIR\b", "The standard way an app connects to a hospital's FHIR system with the "
                                            "patient's permission."),
    ("SMART Health Card / Link, QR", r"\bSMART Health (Cards?|Links?)\b|\bQR\b",
     "A QR code or link holding signed health data, such as a vaccination record."),
    ("IPS", r"\bIPS\b", "International Patient Summary: a short standard health summary in FHIR."),
    ("HL7 / C-CDA", r"\b(HL7|C-CDA|CDA)\b", "Older standards for health messages and documents."),
    ("Medical code systems", r"\b(LOINC|SNOMED|ICD(-10)?|CPT|UCUM|CVX|NDC|HCPCS|ACHI|NICIP)\b",
     "Standard code lists for tests, diagnoses, procedures, units, vaccines and drugs."),
    ("DICOM", r"\bDICOM\b", "The standard format for medical images (X-ray, CT, MRI)."),
    ("Hijri dates", r"(?i)\bhijri\b", "Islamic calendar dates; kept as printed, never converted."),
    ("Sehhaty", r"\bSehhaty\b", "The Saudi Ministry of Health's patient app."),
    ("Wasfaty", r"\bWasfaty\b", "Saudi Arabia's national e-prescription system."),
    ("NPHIES", r"\bNPHIES\b", "Saudi Arabia's national insurance-claims platform (run by CHI); not open to patient apps."),
    ("CHI", r"\bCHI\b", "Council of Health Insurance, the Saudi insurance regulator."),
    ("NHIC", r"\bNHIC\b", "National Health Information Center: sets Saudi health-data standards and exchange."),
    ("HIE", r"\bHIEs?\b", "Health information exchange: a network that shares records between hospitals."),
    ("MOH", r"\bMOH\b", "Ministry of Health."),
    ("SFDA", r"\bSFDA\b", "Saudi Food and Drug Authority; also regulates medical-device software."),
    ("MDS-G010 / G027", r"\bMDS-G\d+", "SFDA guidance documents that decide when software counts as a medical device."),
    ("PDPL", r"\bPDPL\b", "Saudi Arabia's Personal Data Protection Law."),
    ("SDAIA", r"\bSDAIA\b", "Saudi Data and AI Authority: enforces the PDPL."),
    ("NCA", r"\bNCA\b", "National Cybersecurity Authority (Saudi security rules)."),
    ("DPO", r"\bDPO\b", "Data protection officer: the person responsible for personal-data compliance."),
    ("GCC", r"\bGCC\b", "Gulf Cooperation Council countries: Saudi Arabia, UAE, Kuwait, Qatar, Bahrain, Oman."),
    ("NABIDH / Malaffi / Riayati", r"\b(NABIDH|Malaffi|Riayati)\b", "Health information exchanges in the UAE "
                                                                     "(Dubai, Abu Dhabi, federal)."),
    ("HIPAA", r"\bHIPAA\b", "The US health-privacy law."),
    ("TEFCA", r"\bTEFCA\b", "The US national framework for sharing health records between networks."),
    ("TPA", r"\bTPAs?\b", "Third-party administrator: a company that handles insurance claims for insurers."),
    ("B2B", r"\bB2B\b", "Business-to-business: selling to companies (hospitals, insurers) rather than to patients."),
    ("Saudi hospital groups", r"\b(KFSH|KFMC|NGHA|MNGHA|JHAH|IMC|HMG)\b",
     "Saudi hospital groups: King Faisal Specialist, King Fahad Medical City, National Guard, Johns Hopkins Aramco, "
     "International Medical Center, Dr. Sulaiman Al Habib (HMG)."),
    ("Epic / Oracle Health / TrakCare / BESTCare", r"\b(Epic|Oracle Health|TrakCare|BESTCare)\b",
     "Brands of hospital record systems (EHRs)."),
    ("Apple Health / Health Connect", r"\b(Apple Health|Health Connect|HealthKit)\b",
     "The health-data stores on iPhone and Android phones."),
    ("Meta business account", r"(?i)\bmeta business\b|\bWhatsApp Business\b",
     "The company account Meta requires before an app can run a WhatsApp bot."),
    ("SAR", r"\bSAR\b", "Saudi riyal."),
    ("USD / $", r"\bUSD\b", "US dollars."),
]

_COMPILED = [(t, re.compile(p), m) for t, p, m in GLOSSARY]


def notes_for(text: str, limit: int | None = None) -> list[tuple[str, str]]:
    """The (term, meaning) pairs whose pattern appears in `text`, in GLOSSARY order."""
    out = [(t, m) for t, rx, m in _COMPILED if rx.search(text)]
    return out[:limit] if limit else out


def blocks_text(blocks: list[tuple]) -> str:
    """Plain text of firm_docx blocks (headings, paragraphs, lists, tables, code)."""
    parts: list[str] = []

    def add(x) -> None:  # noqa: ANN001
        if isinstance(x, str):
            parts.append(x)
        elif isinstance(x, (list, tuple)):
            for y in x:
                add(y)
    for b in blocks:
        add(b[1])
    return "\n".join(parts)


def story_text(story: list) -> str:
    """Plain text of a reportlab story (paragraphs and tables)."""
    parts: list[str] = []
    for f in story:
        if hasattr(f, "getPlainText"):
            parts.append(f.getPlainText())
        elif hasattr(f, "_cellvalues"):
            for row in f._cellvalues:  # noqa: SLF001
                for c in row:
                    parts.append(c.getPlainText() if hasattr(c, "getPlainText") else
                                 " ".join(x.getPlainText() for x in c if hasattr(x, "getPlainText"))
                                 if isinstance(c, list) else str(c))
    return "\n".join(parts)


DEV_NOTE = ("This document is written for developers. File names, function names and settings in it are for the "
            "builders and are not explained here; the notes cover the ideas.")


def pdf_notes(story: list, S: dict, width: float, extra: list[tuple[str, str]] | None = None) -> list:
    """A 'Notes' heading and table for a reportlab story (empty list when no term is used)."""
    from reportlab.platypus import Paragraph

    from firm_style import pdf_table

    pairs = (extra or []) + notes_for(story_text(story))
    if not pairs:
        return []
    rows = [["Term", "What it means"]] + [[t, m] for t, m in pairs]
    return [Paragraph("Notes", S["h"]),
            Paragraph("Plain-language meaning of the terms used in this report.", S["p"]),
            pdf_table(rows, [width * 0.26, width * 0.74], S)]

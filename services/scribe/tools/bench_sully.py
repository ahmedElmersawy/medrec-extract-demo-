"""Run the scribe on the Sully visits (Arabic: open-clinical-conversations-ar, moderate audio; English: PriMock57
part of open-clinical-conversations) with several model set-ups, through the service's own code
(scribe.pipeline.process). Public, fully synthetic / role-played data: no patient data.

    uv run python services/scribe/tools/bench_sully.py [CONFIG ...]
    BENCH_RUN=2 uv run python services/scribe/tools/bench_sully.py A_gemini-3.5-flash-lite   # a repeat run

Answers -> downloaded_test_data/scribe_sully/results/<config>/<visit>.json (git-ignored). Scoring: judge_sully.py.
"""

from __future__ import annotations

import json
import sys
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.path[:0] = [str(ROOT), str(REPO)]

from scribe.audio import check
from scribe.config import Settings
from scribe.errors import ServiceError
from scribe.pipeline import Options, Providers, build_providers, process
from scribe.providers import Http, OpenAICompatLLM, Seg, STTResult

DATA = REPO / "downloaded_test_data/scribe_sully"
GEMINI_OPENAI = "https://generativelanguage.googleapis.com/v1beta/openai"

# The spec's Gemini 2.5 Flash / Flash-Lite (and every Pro model) answer HTTP 404 on the free key used on
# 10 December 2026; only these two current models answer, so the comparison is between them.
CONFIGS = {  # name: (approach, model)  B = local Whisper large-v3-turbo, then the text model
    "A_gemini-3.5-flash-lite": ("A", "gemini-3.5-flash-lite"),
    "A_gemini-3.8-flash": ("A", "gemini-3.8-flash"),
    "B_whisper+gemini-3.5-flash-lite": ("B", "gemini-3.5-flash-lite"),
    "B_whisper+gemini-3.8-flash": ("B", "gemini-3.8-flash"),
}


def visits() -> list[tuple[str, str, Path]]:
    ar = sorted((DATA / "ar").glob("*/moderate.flac"))
    en = sorted((DATA / "en").glob("*.mp3"))
    return [(f.parent.name, "ar", f) for f in ar] + [(f.stem, "en", f) for f in en]


class WhisperSTT:
    """Stage 1 of approach B, already run locally by whisper_local.py (no speakers)."""
    name = "whisper-local"

    def __init__(self, vid: str) -> None:
        self.d = json.loads((DATA / "whisper" / f"{vid}.json").read_text())

    def transcribe(self, audio, language_hint):
        segs = [Seg("S?", s["text"], s["start"], s["end"]) for s in self.d["segments"]]
        return STTResult(segs, False, "whisper-large-v3-turbo (local)", self.d["seconds"], self.d.get("language"))


def key() -> str:
    for line in (REPO / "services/ingestion/.env").read_text().splitlines():
        if line.startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("GEMINI_API_KEY not found")


def run_config(name: str, gkey: str, lock: threading.Lock) -> None:
    approach, model = CONFIGS[name]
    s = Settings(_env_file=None, internal_api_key="x", approach=approach, audio_provider="gemini", audio_model=model,
                 gemini_api_key=gkey, max_output_tokens=32768, provider_timeout_seconds=600, provider_max_retries=1)
    # BENCH_RUN=2, 3...: a repeat run of the same set-up in its own folder (measures run-to-run variance)
    run = __import__("os").environ.get("BENCH_RUN", "")
    out = DATA / "results" / (f"{name}__run{run}" if run else name)
    out.mkdir(parents=True, exist_ok=True)
    for vid, lang, f in visits()[: int(__import__("os").environ.get("BENCH_LIMIT", "999"))]:
        dest = out / f"{vid}.json"
        if dest.exists() and "error" not in json.loads(dest.read_text()):
            continue
        if approach == "B" and not (DATA / "whisper" / f"{vid}.json").exists():
            continue
        audio = check(f.read_bytes(), f.name, s.max_audio_bytes)
        if approach == "A":
            prov = build_providers(s)
        else:
            llm = OpenAICompatLLM(s, Http(), base_url=GEMINI_OPENAI, key=gkey, model=model)
            prov = Providers(stt=lambda v=vid: WhisperSTT(v), llm=lambda m=llm: m, audio=None)
        rec: dict = {"config": out.name, "visit": vid, "language": lang}  # out.name includes __runN
        for attempt in range(6):
            t0 = time.perf_counter()
            try:
                r = process(audio, Options(vid, lang, "auto", True, None), s, prov, str(uuid.uuid4()))
                rec |= {"wall_seconds": round(time.perf_counter() - t0, 1), "answer": r.model_dump(mode="json")}
                rec.pop("error", None)
                break
            except ServiceError as e:
                rec |= {"error": e.error_code, "message": e.message, "wall_seconds": round(time.perf_counter() - t0, 1)}
                if not any(x in e.message for x in ("429", "503", "500", "timed out", "validation")) or attempt == 5:
                    break
                time.sleep(30 * (attempt + 1))
        dest.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
        with lock:
            print(f"{name} {vid}: " + (f"ERROR {rec['error']} {rec['message']}" if "error" in rec else
                                      f"{rec['wall_seconds']} s, {len(rec['answer']['medications'])} meds"), flush=True)


def main() -> None:
    names = sys.argv[1:] or list(CONFIGS)
    gkey = key()
    lock = threading.Lock()
    threads = [threading.Thread(target=run_config, args=(n, gkey, lock)) for n in names]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


if __name__ == "__main__":
    main()

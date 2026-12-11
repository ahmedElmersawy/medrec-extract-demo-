"""Approach B, stage 1 with the PDF's free option: Whisper large-v3-turbo run locally on the CPU (faster-whisper,
int8). MLX does not run on the M5 GPU yet (Metal kernel error), so this is slower than a GPU would be.
Writes <out>/<id>.json = {"segments": [{"text","start","end"}], "seconds", "language"} per audio file.

    uv run --with faster-whisper python services/scribe/tools/whisper_local.py OUT_DIR FILE [FILE...]
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

MODEL = "large-v3-turbo"


def load_16k(path: Path) -> np.ndarray:
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", str(path), str(wav)], check=True)
        with wave.open(str(wav)) as w:
            pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return pcm.astype(np.float32) / 32768.0


def main() -> None:
    import os

    from faster_whisper import WhisperModel

    dev = os.environ.get("WHISPER_DEVICE", "cpu")
    model = WhisperModel(MODEL, device=dev, compute_type="int8" if dev == "cpu" else "float16",
                         cpu_threads=os.cpu_count() or 8)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for f in map(Path, sys.argv[2:]):
        vid = f.parent.name if f.stem in ("moderate", "clean", "hard") else f.stem
        dest = out / f"{vid}.json"
        if dest.exists():
            continue
        audio = load_16k(f)
        t0 = time.perf_counter()
        lang = "en" if f.suffix == ".mp3" else "ar"  # the visit language is known for the Sully sets
        it, _info = model.transcribe(audio, language=lang, condition_on_previous_text=False, vad_filter=True)
        segs = [{"text": s.text.strip(), "start": round(s.start, 2), "end": round(s.end, 2)} for s in it
                if s.text.strip()]
        secs = time.perf_counter() - t0
        r = {"language": lang}
        dest.write_text(json.dumps({"segments": segs, "seconds": round(len(audio) / 16000, 1),
                                    "language": r.get("language"), "stt_seconds": round(secs, 1)},
                                   ensure_ascii=False))
        print(f"{vid}: {len(audio) / 16000:.0f} s audio in {secs:.0f} s, language {r.get('language')}", flush=True)


if __name__ == "__main__":
    main()

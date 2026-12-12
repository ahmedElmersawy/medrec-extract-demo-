"""Turn testset/scripts.json into audio with the Mac's built-in voices (macOS `say` + `afconvert`).

Wiring checks only: synthetic voices are cleaner than a real clinic, and one Arabic voice reads every Arabic part.
Output (git-ignored): testset/audio/<id>.m4a + manifest.json (sha256 of each file).
    uv run python services/scribe/tools/make_audio.py
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "testset"
VOICES = {  # (voice, words per minute) per role; Arabic has one system voice (Majed), told apart by speed
    "ar": {"doctor": ("Majed", 165), "patient": ("Majed", 195), "companion": ("Majed", 210)},
    "en": {"doctor": ("Eddy (English (US))", 175), "patient": ("Flo (English (US))", 185),
           "companion": ("Flo (English (US))", 200)},
}


def is_arabic(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and sum("؀" <= c <= "ۿ" for c in letters) / len(letters) >= 0.3


def say(text: str, role: str, out: Path) -> None:
    voice, rate = VOICES["ar" if is_arabic(text) else "en"][role]
    subprocess.run(["say", "-v", voice, "-r", str(rate), "--file-format=WAVE", "--data-format=LEI16@16000",
                    "-o", str(out), text], check=True)


def main() -> None:
    if not (shutil.which("say") and shutil.which("afconvert")):
        sys.exit("needs macOS (say, afconvert)")
    visits = json.loads((HERE / "scripts.json").read_text(encoding="utf-8"))["visits"]
    out_dir = HERE / "audio"
    out_dir.mkdir(exist_ok=True)
    manifest = {}
    with tempfile.TemporaryDirectory() as tmp:
        for v in visits:
            frames = b""
            for i, (role, text) in enumerate(v["turns"]):
                part = Path(tmp) / f"{v['id']}_{i}.wav"
                say(text, role, part)
                with wave.open(str(part)) as w:
                    frames += w.readframes(w.getnframes()) + b"\0\0" * (16000 * 7 // 10)  # 0.7 s pause
            wav = Path(tmp) / f"{v['id']}.wav"
            with wave.open(str(wav), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(16000)
                w.writeframes(frames)
            m4a = out_dir / f"{v['id']}.m4a"
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "48000", str(wav), str(m4a)], check=True)
            data = m4a.read_bytes()
            manifest[v["id"]] = {"file": m4a.name, "sha256": hashlib.sha256(data).hexdigest(),
                                 "seconds": round(len(frames) / 32000, 1), "bytes": len(data)}
            print(f"{v['id']}: {manifest[v['id']]['seconds']} s, {len(data) // 1024} KB")
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()

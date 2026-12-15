"""Embedding adapters for the page search. Real patient text: a paid key whose terms forbid keeping and training
on the data (the free Gemini tier may use it: made-up text only). Names and ID numbers are masked before any call.

- mock: offline and deterministic (hashed words and letter trigrams). Finds shared words, not meaning, and does not
  match Arabic to English. For tests and runs without a key.
- gemini: gemini-embedding-001, task type RETRIEVAL_DOCUMENT for pages and RETRIEVAL_QUERY for questions; one
  model for Arabic and English, so an Arabic question finds an English report.
Vectors are L2-normalised, so cosine similarity is a dot product.
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Literal

from assistant.config import Settings
from assistant.safety import norm

Kind = Literal["document", "query"]
_WORD = re.compile(r"\w+")


def _unit(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [round(x / n, 6) for x in v]


class Embedder:
    name: str = "base"
    model: str = ""
    dims: int = 0
    min_score: float = 0.35  # search.rank(): below this a chunk is not sent (calibrated per model)

    def embed(self, texts: list[str], kind: Kind) -> list[list[float]]:  # pragma: no cover - interface
        raise NotImplementedError


class MockEmbedder(Embedder):
    name = "mock"
    model = "mock-hash-256"
    dims = 256
    min_score = 0.15

    def embed(self, texts: list[str], kind: Kind) -> list[list[float]]:
        out = []
        for t in texts:
            v = [0.0] * self.dims
            words = [w for w in _WORD.findall(norm(t)) if len(w) > 2]
            feats = words + [w[i:i + 3] for w in words for i in range(len(w) - 2)]
            for f in feats:
                h = int.from_bytes(hashlib.blake2b(f.encode(), digest_size=4).digest(), "big")
                v[h % self.dims] += 1.0 if f in words else 0.3
            out.append(_unit(v))
        return out


class GeminiEmbedder(Embedder):
    name = "gemini"
    BATCH = 100
    # Measured on the made-up test set (15 Dec 2026): the right chunk scored 0.72-0.96, chunks about something
    # else 0.52-0.64. Kept low on purpose: a missed page is worse than an extra one the model ignores.
    min_score = 0.5

    def __init__(self, settings: Settings, key: str, client: Any = None) -> None:
        from google import genai  # optional dependency
        from google.genai import types

        self.types = types
        self.model = settings.embed_model
        self.dims = settings.embed_dims
        self.client = client or genai.Client(api_key=key, http_options=types.HttpOptions(
            timeout=int(settings.llm_timeout_seconds * 1000)))

    def embed(self, texts: list[str], kind: Kind) -> list[list[float]]:
        task = "RETRIEVAL_DOCUMENT" if kind == "document" else "RETRIEVAL_QUERY"
        cfg = self.types.EmbedContentConfig(task_type=task, output_dimensionality=self.dims)
        out: list[list[float]] = []
        for i in range(0, len(texts), self.BATCH):
            batch = texts[i:i + self.BATCH]
            resp = self.client.models.embed_content(model=self.model, contents=batch, config=cfg)
            vecs = [list(e.values) for e in resp.embeddings]
            if len(vecs) != len(batch) or any(len(v) != self.dims for v in vecs):
                raise ValueError("embedding count or size does not match")
            out += [_unit(v) for v in vecs]
        return out


def build_embedder(settings: Settings) -> tuple[Embedder, bool]:
    """(embedder, fell_back_to_mock): a missing key falls back to the mock and /health says so."""
    if settings.embed_provider == "gemini":
        key = settings.key_for("gemini")
        if not key:
            return MockEmbedder(), True
        return GeminiEmbedder(settings, key), False
    return MockEmbedder(), False

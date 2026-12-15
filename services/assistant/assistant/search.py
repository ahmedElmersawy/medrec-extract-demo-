"""Reference ranking for the page search, for the backend to copy (in SQL) and for the team test page.

The backend owns the index. A typical query in PostgreSQL with pgvector:

    SELECT ... FROM page_chunks
    WHERE user_id = :current_user_id                       -- always, in the query itself
    ORDER BY embedding <=> :question_vector LIMIT 20       -- cosine distance

then re-rank those 20 with rank() below (meaning + shared words, so an exact drug name or number counts) and send
the best 5 to /chat as passages. /chat drops any passage whose user_id is not the request's.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from assistant.safety import norm

_WORD = re.compile(r"\w+")
_STOP = {"the", "and", "for", "what", "was", "were", "did", "does", "say", "says", "about", "with", "from", "that",
         "this", "which", "when", "where", "how", "who", "have", "has", "had", "are", "you", "your", "my", "mine",
         "ما", "ماذا", "متى", "هل", "في", "على", "من", "عن", "الى", "إلى", "التي", "الذي", "كان", "كانت", "ذكر",
         "يقول", "تقرير", "تقريري"}


@dataclass
class Hit:
    index: int
    score: float


def _words(text: str) -> set[str]:
    return {w for w in _WORD.findall(norm(text)) if (len(w) > 2 or w.isdigit()) and w not in _STOP}


def rank(question: str, question_vec: Sequence[float], chunks: Sequence[dict], *, min_score: float,
         k: int = 5) -> list[Hit]:
    """chunks: dicts with 'embedding' and 'text' (one patient's only). Score = cosine + 0.15 x share of the
    question's words found in the chunk. Best first, at most k, none below min_score (Embedder.min_score: an
    unrelated page only invites the model to stretch)."""
    qw = _words(question)
    hits = []
    for i, c in enumerate(chunks):
        vec = c["embedding"]
        cos = sum(a * b for a, b in zip(question_vec, vec, strict=False))
        overlap = len(qw & _words(c["text"])) / len(qw) if qw else 0.0
        score = cos + 0.15 * overlap
        if score >= min_score:
            hits.append(Hit(i, round(score, 4)))
    hits.sort(key=lambda h: -h.score)
    return hits[:k]

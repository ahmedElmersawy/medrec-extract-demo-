"""Page text -> chunks for the page search. Code only.

Each page is cut on its own (a chunk never spans two pages, so every chunk has one page to cite): paragraphs are
kept whole when they fit, long ones are cut at sentence ends, and a sentence longer than the limit is cut at a
space. Chunks are about `max_chars` long; consecutive chunks of a page repeat the last sentence of the previous
one, so a fact split across the cut can still be found.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_PARA = re.compile(r"\n\s*\n")
_SENT = re.compile(r"(?<=[.!?؟。])\s+|\n")
_SPACE = re.compile(r"[ \t\r\f\v]+")


@dataclass(frozen=True)
class PageChunk:
    page: int
    n: int
    text: str


def _pieces(text: str, max_chars: int) -> list[str]:
    """Sentences (or parts of an over-long sentence), each at most max_chars."""
    out: list[str] = []
    for s in _SENT.split(text):
        s = s.strip()
        while len(s) > max_chars:
            cut = s.rfind(" ", 0, max_chars)
            cut = cut if cut > max_chars // 2 else max_chars
            out.append(s[:cut].strip())
            s = s[cut:].strip()
        if s:
            out.append(s)
    return out


def chunk_page(page: int, text: str, max_chars: int = 1000) -> list[PageChunk]:
    text = "\n".join(_SPACE.sub(" ", line).strip() for line in text.splitlines())
    paras = [p.strip() for p in _PARA.split(text) if p.strip()]
    chunks: list[str] = []
    cur: list[str] = []
    for para in paras:
        for s in [para] if len(para) <= max_chars else _pieces(para, max_chars):
            if cur and sum(len(x) + 1 for x in cur) + len(s) > max_chars:
                chunks.append("\n".join(cur))
                last = cur[-1]  # repeated at the start of the next chunk when short
                cur = [last] if len(last) < max_chars // 3 and len(last) + len(s) + 1 <= max_chars else []
            cur.append(s)
    if cur:
        chunks.append("\n".join(cur))
    return [PageChunk(page=page, n=i + 1, text=c) for i, c in enumerate(chunks)]

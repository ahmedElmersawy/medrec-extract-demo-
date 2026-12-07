"""Cost from real usage (never estimated when usage exists) + clearly-labelled estimates for dry runs.
Prices: config/prices.yaml (re-checked dates recorded there)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from medrec import CONFIG_DIR


@dataclass(frozen=True)
class Cost:
    usd: float
    priced: bool  # False: the model is not in prices.yaml (e.g. a server-side fallback) -> excluded from totals


@lru_cache
def prices(path: Path | None = None) -> dict:
    return yaml.safe_load((path or CONFIG_DIR / "prices.yaml").read_text(encoding="utf-8"))


def price_entry(model: str) -> dict | None:
    """Price row for a model id, also for router ids: 'anthropic/claude-sonnet-5.5' -> claude-sonnet-5-5."""
    table = prices()["llm"]
    if model in table:
        return table[model]
    name = model.split("/")[-1].split(":")[0]  # drop vendor prefix and ':variant' suffix
    return table.get(name) or table.get(name.replace(".", "-"))


def llm_cost(model: str, *, input_tokens: int, output_tokens: int, cache_read_tokens: int = 0,
             cache_write_tokens: int = 0) -> Cost:
    p = price_entry(model)
    if p is None:
        return Cost(0.0, False)
    prompt = input_tokens + cache_read_tokens + cache_write_tokens
    long_ctx = "long_context_threshold_tokens" in p and prompt > p["long_context_threshold_tokens"]
    inp = p["long_context_input_per_mtok"] if long_ctx else p["input_per_mtok"]
    out = p["long_context_output_per_mtok"] if long_ctx else p["output_per_mtok"]
    usd = (input_tokens * inp + output_tokens * out
           + cache_read_tokens * p.get("cache_read_per_mtok", inp)
           + cache_write_tokens * p.get("cache_write_5m_per_mtok", inp)) / 1e6
    return Cost(usd, True)


def image_tokens(width: int, height: int) -> int:
    """Visual tokens per image: ceil(w/28) * ceil(h/28) (Claude vision docs, checked 2026-12-02)."""
    return math.ceil(width / 28) * math.ceil(height / 28)


def text_tokens_estimate(text: str) -> int:
    """Rough token estimate for planning only (Arabic tokenises denser than English)."""
    arabic = sum(1 for c in text if "؀" <= c <= "ۿ")
    return int((len(text) - arabic) / 3.6 + arabic / 2.2) + 1

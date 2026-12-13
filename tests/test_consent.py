"""medrec.consent: the patient's switches, read strictly; no header means no consent."""

from __future__ import annotations

import pytest

from medrec.consent import ConsentError, message, missing_for_ai, parse


def test_parse():
    assert parse(None) == parse("") == parse("  ") == frozenset()
    assert parse(" AI, abroad ,store") == {"ai", "abroad", "store"}
    with pytest.raises(ConsentError):
        parse("ai,all")


def test_what_is_missing():
    assert missing_for_ai(frozenset(), provider_abroad=True) == ["ai", "abroad"]
    assert missing_for_ai(frozenset({"ai"}), provider_abroad=True) == ["abroad"]
    assert missing_for_ai(frozenset({"ai"}), provider_abroad=False) == []
    assert missing_for_ai(frozenset({"abroad"}), provider_abroad=False) == ["ai"]
    assert "outside Saudi Arabia" in message(["abroad"]) and "Nothing was sent" in message(["ai"])

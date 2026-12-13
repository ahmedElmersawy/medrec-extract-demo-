"""The patient's three consent switches, sent by the app backend with every request (PDPL).

Header: X-Patient-Consent: store,ai,abroad   (any order; only the switches that are ON)

- store:  keep the patient's records in the app. The services keep nothing, so they never check it; the app
          backend does. Accepted here so one header can carry all three.
- ai:     the patient's data may be processed by an AI model.
- abroad: the patient's data may be sent to an AI provider outside Saudi Arabia.

A service checks consent only right before data would go to an AI provider. Code-only steps (FHIR, Apple
Health, health links, the brief itself, the mock provider) never need it. A missing or empty header means no
consent: fail closed. Standard library only, so any service can copy this one file.
"""

from __future__ import annotations

HEADER = "X-Patient-Consent"
SWITCHES = ("store", "ai", "abroad")


class ConsentError(ValueError):
    """The header has a value that is not one of SWITCHES."""


def parse(value: str | None) -> frozenset[str]:
    if not value or not value.strip():
        return frozenset()
    got = {x.strip().lower() for x in value.split(",") if x.strip()}
    bad = got - set(SWITCHES)
    if bad:
        raise ConsentError(f"{HEADER} may only contain {', '.join(SWITCHES)}.")
    return frozenset(got)


def missing_for_ai(consent: frozenset[str], provider_abroad: bool) -> list[str]:
    """The switches still needed before data may go to the AI provider ([] = allowed)."""
    need = ["ai"] + (["abroad"] if provider_abroad else [])
    return [x for x in need if x not in consent]


def message(missing: list[str]) -> str:
    words = {"ai": "processing by AI", "abroad": "transfer to an AI provider outside Saudi Arabia"}
    return ("The patient has not agreed to " + " and ".join(words[x] for x in missing) +
            f". Nothing was sent to the AI provider. Send {HEADER} with the patient's choices.")

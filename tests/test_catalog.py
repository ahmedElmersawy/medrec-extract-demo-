import pytest

from medrec.catalog import default_catalog, normalize_name, normalize_unit


@pytest.mark.parametrize(
    "a, b",
    [
        ("الهيموجلوبين", "هيموجلوبين"),  # definite article dropped
        ("هيموجلوبيـــن", "هيموجلوبين"),  # tatweel stripped
        ("الكُولِسْتِرُول", "كولسترول"),  # diacritics stripped
        ("أنسولين", "انسولين"),  # alef forms unified
        ("فيتامين د", "فيتامين د"),
        ("Hemoglobin", "HEMOGLOBIN"),
        ("ﺍﻟﺤﺪﻳﺪ", "الحديد"),  # presentation forms folded by NFKC
    ],
)
def test_normalize_name_equivalences(a, b):
    assert normalize_name(a) == normalize_name(b)


@pytest.mark.parametrize(
    "a, b",
    [("µmol/L", "umol/L"), ("μIU/mL", "uIU/mL"), ("x10³/µL", "10^3/uL"), ("10*3/uL", "10^3/uL"), ("MG/DL", "mg/dL")],
)
def test_normalize_unit(a, b):
    assert normalize_unit(a) == normalize_unit(b)


@pytest.mark.parametrize(
    "name, unit, canonical",
    [
        ("Hemoglobin", "g/dL", "hemoglobin"),
        ("HGB", None, "hemoglobin"),
        ("الهيموجلوبين", "g/dL", "hemoglobin"),
        ("Free T4 (FT4)", "ng/dL", "ft4"),
        ("ALT (SGPT)", "U/L", "alt"),
        ("HbA1c", "%", "hba1c"),
        ("السكر التراكمي", "%", "hba1c"),
        ("Neutrophils", "%", "neutrophils_pct"),  # unit disambiguates
        ("Neutrophils", "10^3/uL", "neutrophils_abs"),
        ("Neutrophils", None, None),  # ambiguous without unit -> None
        ("Mystery Marker X", "U/L", None),
    ],
)
def test_canonical_for(name, unit, canonical):
    assert default_catalog().canonical_for(name, unit) == canonical


def test_only_intended_synonym_collisions():
    shared = {frozenset(v) for v in default_catalog()._synonyms.values() if len(v) > 1}
    assert shared <= {frozenset({"neutrophils_pct", "neutrophils_abs"}),
                      frozenset({"lymphocytes_pct", "lymphocytes_abs"})}


def test_units_and_plausibility():
    cat = default_catalog()
    assert cat.unit_allowed("glucose_fasting", "mmol/L")
    assert cat.unit_allowed("glucose_fasting", "mg/dL")
    assert not cat.unit_allowed("hemoglobin", "mg/dL")
    lo, hi = cat.plausible_range("hemoglobin", "g/dL")
    assert lo <= 13.5 <= hi and not lo <= 135 <= hi

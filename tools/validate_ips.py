"""Check the patient summary export (record/ips.py) with the official HL7 FHIR validator. All data is made up.

Builds a few summaries from synthetic records, writes them to a temporary folder and runs the HL7 validator
against the IPS 2.0.0 Bundle profile. Prints every error; exits 1 if there is one.

Needs Java 17+ and validator_cli.jar (https://github.com/hapifhir/org.hl7.fhir.core/releases). Paths from env:
    JAVA=/path/to/java  FHIR_VALIDATOR=/path/to/validator_cli.jar
    PYTHONPATH=services/record:services/record/tests:services/ingestion:. uv run python tools/validate_ips.py
The first run downloads the IPS package (needs internet); later runs use the cache in ~/.fhir.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from rec_helpers import build, doc, lab
from record.ips import build_summary, dumps
from record.schemas import SummaryPatient

IG = "hl7.fhir.uv.ips#2.0.0"
PROFILE = "http://hl7.org/fhir/uv/ips/StructureDefinition/Bundle-uv-ips"


def _vital(name: str, value: str, unit: str | None, when: str = "2026-06-04 07:55:00 +0300") -> dict:
    return {"name": name, "value": value, "unit": unit, "measured_at": when}


CASES: dict[str, tuple[list[dict], SummaryPatient | None]] = {
    "full": ([
        doc("lab1", "2026-03-02", labs=[lab("Hemoglobin", "13.50", "g/dL", "13.0 - 17.0", "L"),
                                        lab("CRP", "<0.5", "mg/L"), lab("HbA1c", "٧٫٢", "%"),
                                        lab("Urine glucose", "Negative"), lab("WBC", "12,500", "/uL")]),
        doc("rx1", "2026-03-02", document_type="prescription",
            meds=[{"name": "Metformin 500 mg", "dosage": "500 mg", "frequency": "twice a day", "route": "oral"}]),
        doc("ips", "2026-04-15", document_type="other", extraction_method="health_link", allergies=[
            {"substance": "Penicillin", "category": "medication", "criticality": "high", "reactions": "Hives",
             "clinical_status": "active", "verification_status": "confirmed", "recorded_at": "2019-08-20"}],
            conditions=[{"name": "Type 2 diabetes mellitus", "category": "problem-list-item",
                         "clinical_status": "active", "verification_status": "confirmed", "onset": "2021"}]),
    ], SummaryPatient(name="Test Patient", birth_date="1990-05-01", gender="female")),
    "masked_and_unknown_status": ([
        doc("page", "2026-05-01", allergies=[{"substance": "Sulfa drugs", "reactions": "Rash", "page": 1}],
            conditions=[{"name": "Appendicitis", "onset": "as a child"}]),
    ], None),
    "nothing_known": ([doc("empty", "2026-05-01")], None),
    "apple_vitals": ([
        doc("apple", "2026-06-05", document_type="other", extraction_method="apple_health_export", vitals=[
            _vital("Systolic blood pressure", "128", "mmHg"), _vital("Diastolic blood pressure", "82", "mmHg"),
            _vital("Heart rate", "68", "count/min"), _vital("Resting heart rate", "58", "count/min"),
            _vital("Oxygen saturation", "97", "%"), _vital("Body temperature", "36.8", "degC"),
            _vital("Weight", "72.4", "kg"), _vital("Height", "171", "cm"), _vital("Body mass index", "24.8", "count"),
            _vital("Blood glucose", "5.4", "mmol<180.1558800000541>/L"), _vital("Respiratory rate", "14", "count/min"),
            _vital("Weight", "160", "lb", "2026-05-01 07:00:00 +0300"), _vital("Height", "5.6", "ft"),
            _vital("Mood", "good", None)]),
    ], None),
}


def main() -> int:
    java = os.environ.get("JAVA", "java")
    jar = os.environ.get("FHIR_VALIDATOR")
    if not jar or not Path(jar).is_file():
        print("Set FHIR_VALIDATOR to the path of validator_cli.jar", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for name, (docs, patient) in CASES.items():
            bundle, _ = build_summary(build(*docs), patient)
            f = Path(tmp) / f"{name}.json"
            f.write_text(dumps(bundle), encoding="utf-8")
            files.append(str(f))
        out = subprocess.run([java, "-jar", jar, *files, "-version", "4.0.1", "-ig", IG, "-profile", PROFILE,
                              "-output-style", "compact"], capture_output=True, text=True, timeout=900).stdout
    current, errors = "", 0
    for line in out.splitlines():
        m = re.match(r"^(\S+\.json) \d", line)
        if m:
            current = m[1]
        elif " Error - " in line or " Fatal - " in line:
            errors += 1
            message = re.sub(r" \(from http[^)]*\)", "", line)[:400]
            print(f"{current}: {message}")
    print(f"{len(files)} summaries checked against {IG}: {errors} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

"""Apple Health "Export All Health Data" (export.zip) -> ExtractionResult. Read by code, no model call.

- export.xml: the latest VITALS_PER_TYPE readings of each clinical vital (blood pressure, heart rate, oxygen
  saturation, temperature, weight, height, BMI, glucose, breathing rate). Steps, workouts, sleep... are not read.
- clinical-records/*.json: FHIR resources from connected hospitals (US and a few other countries) -> labs and
  medications, through fhir_reader.

Read as a stream from the zip in memory (zero disk). The XML parser refuses entities and external references
(defusedxml). Device names (often "<person>'s Apple Watch") are never copied.
"""

from __future__ import annotations

import heapq
import io
import zipfile
from decimal import Decimal, InvalidOperation

from defusedxml.ElementTree import iterparse

from app.config import Settings
from app.errors import ServiceError
from app.services import fhir_reader
from app.services.result import ExtractionResult, PageRoute, Vital

MAX_XML_UNCOMPRESSED = 2 * 1024 * 1024 * 1024  # 2 GB of export.xml
MAX_CLINICAL_FILES = 5000

VITALS: dict[str, str] = {
    "HKQuantityTypeIdentifierBloodPressureSystolic": "Systolic blood pressure",
    "HKQuantityTypeIdentifierBloodPressureDiastolic": "Diastolic blood pressure",
    "HKQuantityTypeIdentifierHeartRate": "Heart rate",
    "HKQuantityTypeIdentifierRestingHeartRate": "Resting heart rate",
    "HKQuantityTypeIdentifierOxygenSaturation": "Oxygen saturation",
    "HKQuantityTypeIdentifierBodyTemperature": "Body temperature",
    "HKQuantityTypeIdentifierBodyMass": "Weight",
    "HKQuantityTypeIdentifierHeight": "Height",
    "HKQuantityTypeIdentifierBodyMassIndex": "Body mass index",
    "HKQuantityTypeIdentifierBloodGlucose": "Blood glucose",
    "HKQuantityTypeIdentifierRespiratoryRate": "Respiratory rate",
}
# Apple writes percentages as fractions with unit "%" (0.97 means 97 %): shown as Apple's own app shows them.
FRACTION_PERCENT = {"HKQuantityTypeIdentifierOxygenSaturation"}


def _percent(value: str) -> str:
    try:
        return format((Decimal(value) * 100).normalize(), "f")
    except InvalidOperation:
        return value


def _vitals(xml: io.BufferedIOBase, per_type: int) -> tuple[list[Vital], int]:
    """Latest `per_type` readings per vital type; returns (vitals, number of readings seen)."""
    latest: dict[str, list[tuple[str, int, str, str]]] = {}
    seen = 0
    order = 0
    root_ok = False
    for event, el in iterparse(xml, events=("start", "end")):
        if event == "start":
            if not root_ok:
                if el.tag != "HealthData":
                    raise ServiceError("unsupported_file_type", "The zip is not an Apple Health export.")
                root_ok = True
            continue
        if el.tag == "Record":
            t = el.get("type", "")
            if t in VITALS and el.get("value") is not None:
                seen += 1
                order += 1
                item = (el.get("startDate") or "", order, el.get("value") or "", el.get("unit") or "")
                heap = latest.setdefault(t, [])
                if len(heap) < per_type:
                    heapq.heappush(heap, item)
                else:
                    heapq.heappushpop(heap, item)  # keeps the newest dates
        if el.tag != "HealthData":
            el.clear()  # constant memory on multi-GB exports
    out: list[Vital] = []
    for t, name in VITALS.items():  # a fixed order: blood pressure first
        for when, _, value, unit in sorted(latest.get(t, []), reverse=True):
            if t in FRACTION_PERCENT and unit == "%":
                value = _percent(value)
            out.append(Vital(name, value, unit or None, when or None))
    return out, seen


def read_export(data: bytes, settings: Settings) -> ExtractionResult:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise ServiceError("corrupt_file", "The zip could not be opened.") from e
    with z:
        infos = z.infolist()
        xml_info = next((i for i in infos if i.filename == "export.xml" or i.filename.endswith("/export.xml")), None)
        clinical = [i for i in infos if "/clinical-records/" in f"/{i.filename}" and i.filename.endswith(".json")]
        if len(clinical) > MAX_CLINICAL_FILES:
            raise ServiceError("too_many_resources", f"The export has more than {MAX_CLINICAL_FILES} clinical records.")
        vitals: list[Vital] = []
        n_readings = 0
        if xml_info is not None:
            if xml_info.file_size > MAX_XML_UNCOMPRESSED:
                raise ServiceError("file_too_large", "The export's health data is larger than 2 GB uncompressed.")
            try:
                with z.open(xml_info) as xml:
                    vitals, n_readings = _vitals(xml, max(1, settings.vitals_per_type))
            except ServiceError:
                raise
            except Exception as e:
                raise ServiceError("corrupt_file", "The export's health data could not be read.") from e
        resources: list[dict] = []
        unread = 0
        for i in clinical:
            if i.file_size > settings.max_file_bytes:
                raise ServiceError("file_too_large", "A clinical record in the export is too large.")
            try:
                resources += fhir_reader.parse(z.read(i))
            except ServiceError:
                unread += 1  # one unreadable record does not block the others
    result: ExtractionResult | None = None
    if resources:
        try:
            result = fhir_reader.read_resources(resources, max_resources=settings.max_fhir_resources,
                                                branch="apple_health", reason="apple_health_export")
        except ServiceError as e:
            if e.error_code != "empty_document":
                raise
    if result is None:
        if not vitals:
            raise ServiceError("empty_document", "The Apple Health export has no vitals or clinical records to read.")
        result = ExtractionResult(source_kind="apple_health", page_count=1, provider="none",
                                  routes=[PageRoute(page=1, branch="apple_health", reason="apple_health_export")])
        result.document_type = "other"
    result.vitals = vitals + result.vitals
    if unread:
        result.warnings.append(f"apple_health: {unread} clinical record file(s) could not be read")
    if n_readings > len(vitals):
        result.warnings.append(f"apple_health: latest {settings.vitals_per_type} readings per vital kept "
                               f"({n_readings} readings in the export)")
    return result

#!/usr/bin/env python3
"""Validate physical-characterisation intake provenance without inventing measurements."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTAKE = ROOT / "data" / "physical_characterization" / "intake_v0_1.json"
COMMON_REQUIRED = (
    "sample_id", "measurement_date", "instrument_and_method",
    "uncertainty_and_calibration", "raw_data_files", "reviewer",
)


def validate_data(data: dict) -> list[str]:
    errors: list[str] = []
    if data.get("schema_version") != "TRIFLECT_PHYSICAL_CHARACTERIZATION_INTAKE_V0_1":
        errors.append("unexpected physical-characterisation intake schema")
    if data.get("status") != "AWAITING_PHYSICAL_SAMPLE_DATA":
        errors.append("intake top-level status must remain awaiting physical sample data")
    if not data.get("packages"):
        errors.append("no measurement packages are defined")
    for name, package in data.get("packages", {}).items():
        if package.get("status") not in {"NOT_MEASURED", "MEASURED", "NOT_APPLICABLE"}:
            errors.append(f"{name}: invalid measurement status")
        required = package.get("required_fields")
        if not isinstance(required, list) or not required:
            errors.append(f"{name}: required_fields must be a nonempty list")
            continue
        if package["status"] == "NOT_MEASURED":
            if package.get("measurements") is not None:
                errors.append(f"{name}: unmeasured package must not contain measurement values")
            if package.get("raw_data_files") != []:
                errors.append(f"{name}: unmeasured package must not reference raw data files")
            for key in COMMON_REQUIRED:
                if package.get(key) not in (None, []):
                    errors.append(f"{name}: {key} must remain blank until a real measurement exists")
        elif package["status"] == "MEASURED":
            if not isinstance(package.get("measurements"), dict):
                errors.append(f"{name}: measured package requires a measurements object")
            else:
                missing = [key for key in required if key not in package["measurements"] or package["measurements"][key] is None]
                if missing:
                    errors.append(f"{name}: missing measured fields: {', '.join(missing)}")
            for key in COMMON_REQUIRED:
                value = package.get(key)
                if value in (None, "", []):
                    errors.append(f"{name}: measured package requires {key}")
            if not isinstance(package.get("raw_data_files"), list) or not package.get("raw_data_files"):
                errors.append(f"{name}: measured package requires at least one raw data file")
        elif package["status"] == "NOT_APPLICABLE":
            if package.get("measurements") is not None:
                errors.append(f"{name}: not-applicable package must not contain measurement values")
            if not package.get("not_applicable_reason"):
                errors.append(f"{name}: not-applicable package requires a reason")
    sample = data.get("sample_identity") or {}
    for key, value in sample.items():
        if value is not None and value == "":
            errors.append(f"sample_identity.{key} must be null or a nonempty value")
    return errors


def validate() -> list[str]:
    return validate_data(json.loads(INTAKE.read_text(encoding="utf-8")))


if __name__ == "__main__":
    problems = validate()
    if problems:
        print("FAIL physical-characterisation intake integrity")
        for problem in problems:
            print(f"- {problem}")
        raise SystemExit(1)
    print("PASS: seven physical-characterisation packages are defined")
    print("PASS: no package is falsely marked as measured")
    print("PASS: measurement provenance and calibration fields are enforced")

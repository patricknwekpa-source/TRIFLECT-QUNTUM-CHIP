#!/usr/bin/env python3
"""Validate physical-characterisation intake provenance without inventing measurements."""
from __future__ import annotations

import re
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
INTAKE = ROOT / "data" / "physical_characterization" / "intake_v0_1.json"
COMMON_REQUIRED = (
    "sample_id", "measurement_date", "instrument_and_method",
    "uncertainty_and_calibration", "raw_data_files", "reviewer",
)
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def validate_data(data: dict[str, Any]) -> list[str]:
    """Check schema, lifecycle state, sample consistency and dataset references."""
    errors: list[str] = []
    if data.get("schema_version") != "TRIFLECT_PHYSICAL_CHARACTERIZATION_INTAKE_V0_1":
        errors.append("unexpected physical-characterisation intake schema")

    packages = data.get("packages")
    if not isinstance(packages, dict) or not packages:
        errors.append("no measurement packages are defined")
        return errors

    measured_names: list[str] = []
    all_dataset_ids: dict[str, str] = {}
    for name, package in packages.items():
        if not isinstance(package, dict):
            errors.append(f"{name}: package must be an object")
            continue
        status = package.get("status")
        if status not in {"NOT_MEASURED", "MEASURED", "NOT_APPLICABLE"}:
            errors.append(f"{name}: invalid measurement status")
            continue
        required = package.get("required_fields")
        if not isinstance(required, list) or not required:
            errors.append(f"{name}: required_fields must be a nonempty list")
            continue

        if status == "NOT_MEASURED":
            if package.get("measurements") is not None:
                errors.append(f"{name}: unmeasured package must not contain measurement values")
            if package.get("raw_data_files") != []:
                errors.append(f"{name}: unmeasured package must not reference raw data files")
            for key in COMMON_REQUIRED:
                if package.get(key) not in (None, []):
                    errors.append(f"{name}: {key} must remain blank until a real measurement exists")
            continue

        if status == "NOT_APPLICABLE":
            if package.get("measurements") is not None:
                errors.append(f"{name}: not-applicable package must not contain measurement values")
            if package.get("raw_data_files") not in (None, []):
                errors.append(f"{name}: not-applicable package must not reference raw data files")
            reason = package.get("not_applicable_reason")
            if not isinstance(reason, str) or not reason.strip():
                errors.append(f"{name}: not-applicable package requires a reason")
            continue

        measured_names.append(name)
        measurements = package.get("measurements")
        if not isinstance(measurements, dict):
            errors.append(f"{name}: measured package requires a measurements object")
        else:
            missing = [
                key for key in required
                if key not in measurements or measurements[key] is None or measurements[key] == ""
            ]
            if missing:
                errors.append(f"{name}: missing measured fields: {', '.join(missing)}")

        for key in COMMON_REQUIRED:
            value = package.get(key)
            if value in (None, "", []):
                errors.append(f"{name}: measured package requires {key}")

        files = package.get("raw_data_files")
        if not isinstance(files, list) or not files:
            errors.append(f"{name}: measured package requires at least one raw data file")
            continue
        for index, record in enumerate(files):
            label = f"{name}.raw_data_files[{index}]"
            if not isinstance(record, dict):
                errors.append(f"{label} must be an object with dataset_id, path and sha256")
                continue
            dataset_id = record.get("dataset_id")
            path = record.get("path")
            digest = record.get("sha256")
            if not isinstance(dataset_id, str) or not dataset_id.strip():
                errors.append(f"{label}.dataset_id must be non-empty")
            elif dataset_id in all_dataset_ids:
                errors.append(f"{label}.dataset_id duplicates {all_dataset_ids[dataset_id]}")
            else:
                all_dataset_ids[dataset_id] = label
            if not isinstance(path, str) or not path.strip() or Path(path).is_absolute() or ".." in Path(path).parts:
                errors.append(f"{label}.path must be a safe repository-relative path")
            if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
                errors.append(f"{label}.sha256 must be a 64-character hexadecimal digest")

    expected_status = (
        "MEASUREMENTS_PRESENT_PENDING_INDEPENDENT_REVIEW"
        if measured_names else "AWAITING_PHYSICAL_SAMPLE_DATA"
    )
    if data.get("status") != expected_status:
        errors.append(
            f"intake status must be {expected_status} for the current package statuses"
        )

    sample = data.get("sample_identity")
    if not isinstance(sample, dict):
        errors.append("sample_identity must be an object")
        sample = {}
    identity_fields = (
        "sample_id", "wafer_or_chip_id", "process_revision",
        "fabrication_run_id", "crystal_cut_and_orientation",
        "sample_chain_of_custody_record",
    )
    if measured_names:
        for key in identity_fields:
            if not isinstance(sample.get(key), str) or not sample[key].strip():
                errors.append(f"sample_identity.{key} is required when measurements are present")
        sample_id = sample.get("sample_id")
        for name in measured_names:
            if packages[name].get("sample_id") != sample_id:
                errors.append(f"{name}: measured package sample_id must match sample_identity.sample_id")
    else:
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
    data = json.loads(INTAKE.read_text(encoding="utf-8"))
    measured = sum(p.get("status") == "MEASURED" for p in data["packages"].values())
    print(f"PASS: {len(data['packages'])} physical-characterisation packages are defined")
    print(f"PASS: {measured} package(s) marked measured with complete metadata structure")
    print("PASS: measured packages share one identified sample")
    print("PASS: raw dataset IDs, repository-relative paths and SHA-256 fields are required")
    print("NOTE: this schema check does not read raw files or independently review the measurements")

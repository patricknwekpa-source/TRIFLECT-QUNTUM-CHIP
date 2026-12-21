#!/usr/bin/env python3
"""Validate provenance and numeric integrity of a TRIFLECT experimental CSV dataset.

This validator preserves raw files unchanged and creates only a validation
summary. It does not promote a physical-characterisation package to MEASURED;
qualified review and explicit intake-register updates remain separate steps.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data" / "experimental_datasets" / "manifest_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "experimental_data" / "validation_summary.json"
ALLOWED_PACKAGES = {
    "cryogenic_snv_spectroscopy", "sem_afm_fib_morphology",
    "stack_and_interface_cross_section", "optical_constants_vs_wavelength_and_temperature",
    "dbr_witness_coupon", "optical_port_calibration", "aln_actuator"
}


class DatasetInputError(ValueError):
    """Raised when experimental dataset provenance or content is invalid."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_manifest(manifest_path: Path) -> dict[str, Any]:
    manifest_path = manifest_path.resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != "TRIFLECT_EXPERIMENTAL_DATASET_V0_1":
        raise DatasetInputError("Unsupported experimental dataset schema_version.")
    if manifest.get("status") != "RAW_DATA_CAPTURED":
        raise DatasetInputError("status must be RAW_DATA_CAPTURED; templates and unrecorded inputs stay blocked.")
    if manifest.get("classification") != "EXPERIMENTAL_RAW_DATA_PENDING_REVIEW":
        raise DatasetInputError("classification must be EXPERIMENTAL_RAW_DATA_PENDING_REVIEW.")
    required = ("dataset_id", "package", "sample_id", "measurement_date", "instrument",
                "method", "calibration_record", "data_file", "expected_sha256")
    for key in required:
        if manifest.get(key) in (None, "", [], {}):
            raise DatasetInputError(f"{key} is required.")
    if manifest["package"] not in ALLOWED_PACKAGES:
        raise DatasetInputError("package must match one of the seven physical-characterisation intake packages.")
    if len(str(manifest["expected_sha256"])) != 64 or any(
        character not in "0123456789abcdef" for character in str(manifest["expected_sha256"]).lower()
    ):
        raise DatasetInputError("expected_sha256 must be a 64-character hexadecimal digest.")

    columns = manifest.get("required_numeric_columns")
    units = manifest.get("units")
    if not isinstance(columns, list) or not columns or not isinstance(units, dict):
        raise DatasetInputError("required_numeric_columns and units must define at least one measured column.")
    if len(set(columns)) != len(columns) or any(not isinstance(name, str) or not name for name in columns):
        raise DatasetInputError("required_numeric_columns must contain unique non-empty names.")
    if any(not units.get(name) for name in columns):
        raise DatasetInputError("Every required numeric column must have an explicit unit.")
    uncertainty_columns = manifest.get("uncertainty_columns") or []
    if not isinstance(uncertainty_columns, list) or not set(uncertainty_columns).issubset(set(columns)):
        raise DatasetInputError("uncertainty_columns must be a subset of required_numeric_columns.")

    data_path = (manifest_path.parent / str(manifest["data_file"])).resolve()
    try:
        data_path.relative_to(manifest_path.parent)
    except ValueError as exc:
        raise DatasetInputError("data_file must remain inside the manifest directory.") from exc
    if not data_path.is_file():
        raise DatasetInputError(f"Raw data file does not exist: {manifest['data_file']}")
    actual_digest = sha256_file(data_path)
    if actual_digest.lower() != str(manifest["expected_sha256"]).lower():
        raise DatasetInputError("Raw data SHA-256 does not match expected_sha256; preserve and re-register the source file.")

    try:
        with data_path.open("r", newline="", encoding="utf-8-sig") as stream:
            reader = csv.DictReader(stream)
            if not reader.fieldnames:
                raise DatasetInputError("CSV must contain a header row.")
            missing = sorted(set(columns) - set(reader.fieldnames))
            if missing:
                raise DatasetInputError("CSV is missing required numeric columns: " + ", ".join(missing))
            count = 0
            values: dict[str, list[float]] = {name: [] for name in columns}
            for row_number, row in enumerate(reader, start=2):
                for name in columns:
                    try:
                        value = float(row[name])
                    except (TypeError, ValueError) as exc:
                        raise DatasetInputError(f"CSV row {row_number}, column {name} is not numeric.") from exc
                    if not math.isfinite(value):
                        raise DatasetInputError(f"CSV row {row_number}, column {name} is not finite.")
                    if name in uncertainty_columns and value < 0:
                        raise DatasetInputError(f"CSV row {row_number}, uncertainty {name} cannot be negative.")
                    values[name].append(value)
                count += 1
    except UnicodeDecodeError as exc:
        raise DatasetInputError("CSV must be UTF-8 encoded.") from exc
    if count < 1:
        raise DatasetInputError("CSV must contain at least one data row.")

    summaries = {}
    for name, series in values.items():
        summaries[name] = {
            "unit": units[name], "count": len(series), "minimum": min(series),
            "maximum": max(series), "mean": sum(series) / len(series),
            "column_role": "uncertainty" if name in uncertainty_columns else "measurement"
        }
    return {
        "status": "DATASET_VALIDATED_PENDING_QUALIFIED_REVIEW",
        "dataset_id": manifest["dataset_id"], "package": manifest["package"],
        "sample_id": manifest["sample_id"], "measurement_date": manifest["measurement_date"],
        "instrument": manifest["instrument"], "method": manifest["method"],
        "calibration_record": manifest["calibration_record"],
        "raw_file": manifest["data_file"], "raw_file_sha256": actual_digest,
        "row_count": count, "column_summary": summaries,
        "review_state": "PENDING; no physical-characterisation intake status was changed",
        "limitations": [
            "Schema, file integrity and numeric columns were validated; scientific suitability and calibration were not independently assessed.",
            "The raw CSV was read only and was not modified.",
            "This report does not promote any package from NOT_MEASURED to MEASURED.",
            "A qualified reviewer must check units, instrument calibration, uncertainty model, sample identity and analysis method."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.manifest.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        report = validate_manifest(args.manifest)
    except (DatasetInputError, KeyError, TypeError, ValueError, OSError) as exc:
        if args.expect_blocked:
            print(json.dumps({"status": "PASS_FAIL_CLOSED_EXPERIMENTAL_DATA_TEMPLATE",
                              "manifest_sha256": digest, "validation_executed": False,
                              "reason": str(exc)}, indent=2))
            return 0
        print(json.dumps({"status": "BLOCKED_INCOMPLETE_EXPERIMENTAL_DATASET",
                          "manifest_sha256": digest, "reason": str(exc)}, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected experimental dataset template to remain blocked.")
    report["manifest_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

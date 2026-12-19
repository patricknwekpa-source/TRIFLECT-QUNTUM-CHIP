#!/usr/bin/env python3
"""Audit material-property intake rows without adopting literature constants.

Rows marked UNKNOWN must not contain numeric optical properties. Rows marked
REFERENCE_ONLY must cite a source and explicitly remain non-device inputs.
Project measurements require wavelength, temperature, process/sample identity,
uncertainty and traceable source.
"""
from __future__ import annotations
import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "config" / "material_properties_template.csv"
DEFAULT_REFERENCE_REGISTER = ROOT / "config" / "material_reference_sources.csv"
REFERENCE_REQUIRED = [
    "material", "source_id", "title", "doi_or_url", "data_scope",
    "wavelength_range_nm", "temperature_scope", "sample_or_process",
    "reported_data", "what_it_supports", "what_it_does_not_support", "adoption_status",
]
REQUIRED = [
    "material", "role", "lambda_nm", "temperature_K",
    "crystal_orientation_or_film_process", "polarization_or_tensor_axis",
    "n_real", "k_imag", "uncertainty", "source_doi_or_url", "status",
]
NUMERIC = ("lambda_nm", "temperature_K", "n_real", "k_imag")


def number_or_blank(value: str, field: str, row_number: int):
    if value is None or not value.strip():
        return None
    try:
        number = float(value)
    except ValueError as exc:
        raise ValueError(f"Row {row_number}: {field} must be numeric or blank.") from exc
    if not math.isfinite(number):
        raise ValueError(f"Row {row_number}: {field} must be finite.")
    return number


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--reference-register", type=Path, default=DEFAULT_REFERENCE_REGISTER)
    parser.add_argument("--expect-template", action="store_true")
    args = parser.parse_args()
    with args.csv.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames or []
        missing = [field for field in REQUIRED if field not in columns]
        if missing:
            raise SystemExit(f"Missing material intake columns: {missing}")
        rows = list(reader)

    audited = []
    numeric_count = 0
    for row_number, row in enumerate(rows, start=2):
        material = str(row.get("material", "")).strip()
        if not material:
            continue
        status = str(row.get("status", "")).strip().upper()
        values = {field: number_or_blank(row.get(field, ""), field, row_number)
                  for field in NUMERIC}
        has_numeric = any(value is not None for value in values.values())
        if status.startswith("UNKNOWN"):
            if has_numeric:
                raise ValueError(
                    f"Row {row_number} ({material}): UNKNOWN rows must keep all numeric fields blank."
                )
        elif status == "REFERENCE_ONLY_NOT_DEVICE_INPUT":
            if not row.get("source_doi_or_url", "").strip():
                raise ValueError(f"Row {row_number}: reference-only values need a source.")
            if not row.get("crystal_orientation_or_film_process", "").strip():
                raise ValueError(f"Row {row_number}: reference-only values need sample/process context.")
        elif status == "MEASURED_PROJECT_SAMPLE":
            required_nonempty = [
                "lambda_nm", "temperature_K", "crystal_orientation_or_film_process",
                "n_real", "k_imag", "uncertainty", "source_doi_or_url",
            ]
            absent = [field for field in required_nonempty if not row.get(field, "").strip()]
            if absent:
                raise ValueError(f"Row {row_number} ({material}): incomplete measurement metadata: {absent}")
            if values["lambda_nm"] <= 0 or values["temperature_K"] < 0 or values["n_real"] < 1 or values["k_imag"] < 0:
                raise ValueError(f"Row {row_number} ({material}): optical values are outside the valid range.")
            numeric_count += 1
        elif status == "LITERATURE_REFERENCE_ONLY":
            if not row.get("source_doi_or_url", "").strip():
                raise ValueError(f"Row {row_number}: literature references need a source.")
            if not row.get("crystal_orientation_or_film_process", "").strip():
                raise ValueError(f"Row {row_number}: literature references need process/sample context.")
        elif status:
            raise ValueError(f"Row {row_number}: unrecognised material status '{status}'.")
        else:
            raise ValueError(f"Row {row_number}: status is required.")

        audited.append({
            "material": material,
            "role": row.get("role", ""),
            "status": status,
            "contains_numeric_data": has_numeric,
            "source_present": bool(row.get("source_doi_or_url", "").strip()),
        })

    with args.reference_register.open("r", newline="", encoding="utf-8") as handle:
        reference_reader = csv.DictReader(handle)
        reference_columns = reference_reader.fieldnames or []
        reference_missing = [field for field in REFERENCE_REQUIRED if field not in reference_columns]
        if reference_missing:
            raise SystemExit(f"Material reference register missing columns: {reference_missing}")
        reference_rows = list(reference_reader)

    audited_references = []
    for row_number, row in enumerate(reference_rows, start=2):
        material = str(row.get("material", "")).strip()
        if not material:
            raise SystemExit(f"Reference register row {row_number}: material is required.")
        for field in ("source_id", "title", "doi_or_url", "data_scope",
                      "wavelength_range_nm", "temperature_scope", "sample_or_process",
                      "reported_data", "what_it_supports", "what_it_does_not_support"):
            if not str(row.get(field, "")).strip():
                raise SystemExit(f"Reference register row {row_number}: {field} is required.")
        source = str(row["doi_or_url"]).strip()
        if not (source.startswith("https://") or source.startswith("http://")
                or source.lower().startswith("doi:")):
            raise SystemExit(f"Reference register row {row_number}: source must be a URL or DOI.")
        status = str(row.get("adoption_status", "")).strip().upper()
        if status != "REFERENCE_ONLY_NOT_DEVICE_INPUT":
            raise SystemExit(
                f"Reference register row {row_number}: literature rows must remain REFERENCE_ONLY_NOT_DEVICE_INPUT."
            )
        audited_references.append({
            "material": material,
            "source_id": row["source_id"],
            "source_present": True,
            "status": status,
        })

    if args.expect_template:
        if numeric_count:
            raise SystemExit("Expected a blank template, but project measurement rows were found.")
        if any(item["status"].startswith("UNKNOWN") is False for item in audited):
            raise SystemExit("Expected all template entries to remain UNKNOWN.")
    print(json.dumps({
        "status": "PASS_MATERIAL_INPUT_PROVENANCE_AUDIT",
        "input_file": str(args.csv),
        "rows_checked": len(audited),
        "project_measurement_rows": numeric_count,
        "material_reference_rows": len(audited_references),
        "reference_rows": audited_references,
        "rows": audited,
        "interpretation": "This checks metadata completeness only. It does not assess scientific source quality or applicability to the device.",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

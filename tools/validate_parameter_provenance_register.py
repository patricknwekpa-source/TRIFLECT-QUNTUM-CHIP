#!/usr/bin/env python3
"""Validate the prioritized TRIFLECT parameter provenance register.

This tool checks that indexed values match their authoritative JSON inputs and
that the physical material-properties template remains explicitly UNKNOWN.
It does not authenticate external publications, measurements, or reviewers.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REGISTER_PATH = ROOT / "config" / "parameter_provenance_register_v0_1.json"
ALLOWED_CLASSIFICATIONS = {
    "PROJECT_DESIGN_TARGET",
    "ANALYST_ASSUMPTION",
    "DERIVED_FROM_ASSUMED_INPUTS",
    "SYNTHETIC_SCENARIO",
    "LITERATURE_REFERENCE_ONLY",
}
FORBIDDEN_CLASSIFICATIONS = {
    "MEASURED",
    "EXPERIMENTALLY_VALIDATED",
    "DEVICE_VALIDATED",
    "FABRICATION_APPROVED",
}


class ProvenanceRegisterError(ValueError):
    """Raised when the provenance register is inconsistent or misleading."""


def _read_json(path: Path, cache: dict[Path, Any]) -> Any:
    if path not in cache:
        try:
            cache[path] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProvenanceRegisterError(f"Could not read JSON source {path.relative_to(ROOT)}: {exc}") from exc
    return cache[path]


def _json_pointer(document: Any, pointer: str) -> Any:
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise ProvenanceRegisterError("Each JSON source pointer must begin with '/'.")
    value = document
    for raw_part in pointer[1:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        try:
            if isinstance(value, list):
                value = value[int(part)]
            elif isinstance(value, dict):
                value = value[part]
            else:
                raise KeyError(part)
        except (KeyError, IndexError, ValueError, TypeError) as exc:
            raise ProvenanceRegisterError(f"JSON pointer does not resolve: {pointer}") from exc
    return value


def validate_register_data(register: dict[str, Any], root: Path = ROOT) -> dict[str, int]:
    if register.get("schema_version") != "TRIFLECT_PARAMETER_PROVENANCE_REGISTER_V0_1":
        raise ProvenanceRegisterError("Unexpected or missing register schema_version.")
    if register.get("status") != "PROVENANCE_INDEX_ONLY_NOT_MEASUREMENT":
        raise ProvenanceRegisterError("Register must retain its provenance-only status.")
    if register.get("not_device_measurements") is not True:
        raise ProvenanceRegisterError("Register must explicitly state that it is not device measurement data.")

    allowed = set(register.get("classifications", []))
    if allowed != ALLOWED_CLASSIFICATIONS:
        raise ProvenanceRegisterError("The declared classification set must match the controlled vocabulary.")

    entries = register.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ProvenanceRegisterError("Register must contain a non-empty entries array.")

    required_text = (
        "id", "parameter", "unit", "classification", "source_file",
        "json_pointer", "applicability", "limitations",
        "replacement_or_review_requirement",
    )
    seen: set[str] = set()
    cache: dict[Path, Any] = {}

    for entry in entries:
        if not isinstance(entry, dict):
            raise ProvenanceRegisterError("Each register entry must be an object.")
        for field in required_text:
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise ProvenanceRegisterError(f"Entry is missing required text field {field!r}.")
        entry_id = entry["id"]
        if entry_id in seen:
            raise ProvenanceRegisterError(f"Duplicate register entry id: {entry_id}")
        seen.add(entry_id)

        classification = entry["classification"]
        if classification in FORBIDDEN_CLASSIFICATIONS or classification not in ALLOWED_CLASSIFICATIONS:
            raise ProvenanceRegisterError(f"Unapproved evidence classification for {entry_id}: {classification}")
        source_rel = Path(entry["source_file"])
        if source_rel.is_absolute() or ".." in source_rel.parts or source_rel.suffix.lower() != ".json":
            raise ProvenanceRegisterError(f"Unsafe or unsupported JSON source path for {entry_id}.")
        source_path = (root / source_rel).resolve()
        if root.resolve() not in source_path.parents:
            raise ProvenanceRegisterError(f"Source path escapes repository root for {entry_id}.")
        document = _read_json(source_path, cache)
        source_value = _json_pointer(document, entry["json_pointer"])
        if source_value != entry.get("value"):
            raise ProvenanceRegisterError(
                f"Recorded value drift for {entry_id}: register={entry.get('value')!r}, source={source_value!r}."
            )

        if classification == "LITERATURE_REFERENCE_ONLY":
            if not entry.get("reference_id") or not entry.get("reference_url"):
                raise ProvenanceRegisterError(f"Literature entry {entry_id} must carry reference_id and reference_url.")
            if entry["source_file"] != "config/literature_reference_benchmarks.json":
                raise ProvenanceRegisterError(f"Literature entry {entry_id} must point to the literature benchmark register.")

    missing = register.get("missing_device_inputs")
    if not isinstance(missing, dict):
        raise ProvenanceRegisterError("Missing-device-inputs contract is required.")
    csv_rel = Path(missing.get("source_file", ""))
    if csv_rel.is_absolute() or ".." in csv_rel.parts:
        raise ProvenanceRegisterError("Unsafe missing-input CSV path.")
    csv_path = (root / csv_rel).resolve()
    if root.resolve() not in csv_path.parents or not csv_path.is_file():
        raise ProvenanceRegisterError("Missing-input CSV file is unavailable.")
    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    row_by_material = {row.get("material"): row for row in rows}
    materials = missing.get("materials")
    if not isinstance(materials, list) or not materials:
        raise ProvenanceRegisterError("Missing-input contract must name materials.")
    blank_fields = missing.get("required_blank_fields")
    if not isinstance(blank_fields, list) or not blank_fields:
        raise ProvenanceRegisterError("Missing-input contract must name fields that remain blank.")
    for material in materials:
        row = row_by_material.get(material)
        if row is None:
            raise ProvenanceRegisterError(f"Expected material row {material!r} is absent from the template.")
        if row.get("status") != missing.get("expected_status"):
            raise ProvenanceRegisterError(
                f"{material} must remain {missing.get('expected_status')}; got {row.get('status')!r}."
            )
        for field in blank_fields:
            if field not in row:
                raise ProvenanceRegisterError(f"Required blank field {field!r} is absent from the CSV schema.")
            if (row.get(field) or "").strip():
                raise ProvenanceRegisterError(
                    f"{material}.{field} must remain blank until traceable device evidence is reviewed."
                )

    return {
        "entries": len(entries),
        "literature_entries": sum(e["classification"] == "LITERATURE_REFERENCE_ONLY" for e in entries),
        "synthetic_entries": sum(e["classification"] == "SYNTHETIC_SCENARIO" for e in entries),
        "assumption_entries": sum(e["classification"] == "ANALYST_ASSUMPTION" for e in entries),
        "missing_material_rows": len(materials),
    }


def validate_register(register_path: Path = REGISTER_PATH, root: Path = ROOT) -> dict[str, int]:
    try:
        register = json.loads(register_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProvenanceRegisterError(f"Could not read register: {exc}") from exc
    return validate_register_data(register, root)


def main() -> int:
    try:
        summary = validate_register()
    except ProvenanceRegisterError as exc:
        print(f"FAIL: {exc}")
        return 1
    print("PASS: parameter provenance register is consistent with its source configurations.")
    print(json.dumps(summary, indent=2, sort_keys=True))
    print("Physical material-property inputs remain UNKNOWN and blank as required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

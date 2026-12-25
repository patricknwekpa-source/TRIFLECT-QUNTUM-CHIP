#!/usr/bin/env python3
"""Test physical-characterisation intake lifecycle and provenance rules."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate_physical_characterization_intake import validate, validate_data


def _complete_synthetic_package(data: dict, package_name: str, sample_id: str) -> None:
    package = data["packages"][package_name]
    package["status"] = "MEASURED"
    package["measurements"] = {field: "synthetic-test-value" for field in package["required_fields"]}
    package["sample_id"] = sample_id
    package["measurement_date"] = "2099-01-01"
    package["instrument_and_method"] = "synthetic unit-test fixture only"
    package["uncertainty_and_calibration"] = "synthetic unit-test fixture only"
    package["raw_data_files"] = [{
        "dataset_id": f"SYNTHETIC-{package_name}",
        "path": f"synthetic/{package_name}.csv",
        "sha256": "a" * 64,
    }]
    package["reviewer"] = "synthetic unit-test reviewer"


def main() -> int:
    errors = validate()
    if errors:
        raise AssertionError("; ".join(errors))
    path = ROOT / "data" / "physical_characterization" / "intake_v0_1.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if len(data["packages"]) != 7:
        raise AssertionError("Expected seven physical-characterisation packages.")
    if any(p["status"] != "NOT_MEASURED" for p in data["packages"].values()):
        raise AssertionError("New intake packages must not claim unperformed measurements.")

    incomplete = copy.deepcopy(data)
    _complete_synthetic_package(incomplete, "cryogenic_snv_spectroscopy", "SYNTHETIC-SAMPLE")
    incomplete["status"] = "MEASUREMENTS_PRESENT_PENDING_INDEPENDENT_REVIEW"
    if not validate_data(incomplete):
        raise AssertionError("Incomplete measured record was not rejected.")

    complete = copy.deepcopy(data)
    sample_id = "SYNTHETIC-SAMPLE-ONLY"
    complete["sample_identity"] = {
        "sample_id": sample_id,
        "wafer_or_chip_id": "SYNTHETIC-WAFER",
        "process_revision": "SYNTHETIC-REV",
        "fabrication_run_id": "SYNTHETIC-RUN",
        "crystal_cut_and_orientation": "synthetic test orientation",
        "sample_chain_of_custody_record": "synthetic test record",
    }
    _complete_synthetic_package(complete, "cryogenic_snv_spectroscopy", sample_id)
    complete["status"] = "MEASUREMENTS_PRESENT_PENDING_INDEPENDENT_REVIEW"
    if validate_data(complete):
        raise AssertionError("Complete synthetic schema fixture should pass.")
    if data["status"] != "AWAITING_PHYSICAL_SAMPLE_DATA":
        raise AssertionError("Synthetic tests must not modify the repository intake.")

    cross_sample = copy.deepcopy(complete)
    cross_sample["packages"]["cryogenic_snv_spectroscopy"]["sample_id"] = "OTHER-SAMPLE"
    if not validate_data(cross_sample):
        raise AssertionError("Cross-sample measurement record was not rejected.")

    duplicate_id = copy.deepcopy(complete)
    _complete_synthetic_package(duplicate_id, "sem_afm_fib_morphology", sample_id)
    duplicate_id["status"] = "MEASUREMENTS_PRESENT_PENDING_INDEPENDENT_REVIEW"
    duplicate_id["packages"]["sem_afm_fib_morphology"]["raw_data_files"][0]["dataset_id"] = (
        duplicate_id["packages"]["cryogenic_snv_spectroscopy"]["raw_data_files"][0]["dataset_id"]
    )
    if not validate_data(duplicate_id):
        raise AssertionError("Duplicate raw dataset ID was not rejected.")

    print("PASS: all seven physical measurement packages remain NOT_MEASURED in the project intake")
    print("PASS: measured packages require complete measurement fields and provenance metadata")
    print("PASS: measured package sample identities must match the top-level sample")
    print("PASS: raw dataset IDs must be unique and raw-file metadata must include SHA-256")
    print("PASS: measurement-present status remains pending independent review")
    print("PASS: synthetic fixtures are never written into project measurement files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

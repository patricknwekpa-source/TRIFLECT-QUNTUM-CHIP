#!/usr/bin/env python3
"""Test the physical-characterisation intake template and anti-fabrication rules."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate_physical_characterization_intake import validate, validate_data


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

    fake = copy.deepcopy(data)
    package = fake["packages"]["cryogenic_snv_spectroscopy"]
    package["status"] = "MEASURED"
    package["measurements"] = {"transition_wavelength_nm": 619}
    package["sample_id"] = "SAMPLE"
    package["measurement_date"] = "2026-12-19"
    package["instrument_and_method"] = "synthetic unit-test fixture only"
    package["uncertainty_and_calibration"] = "synthetic unit-test fixture only"
    package["raw_data_files"] = []
    package["reviewer"] = "synthetic test reviewer"
    # The validator must reject a measured status with omitted fields/raw evidence.
    if not validate_data(fake):
        raise AssertionError("Incomplete measured record was not rejected.")

    complete = copy.deepcopy(data)
    package = complete["packages"]["cryogenic_snv_spectroscopy"]
    package["status"] = "MEASURED"
    package["measurements"] = {field: "synthetic-test-value" for field in package["required_fields"]}
    package["sample_id"] = "SYNTHETIC-TEST-ONLY"
    package["measurement_date"] = "2099-01-01"
    package["instrument_and_method"] = "synthetic unit-test fixture only"
    package["uncertainty_and_calibration"] = "synthetic unit-test fixture only"
    package["raw_data_files"] = ["synthetic-test-only.csv"]
    package["reviewer"] = "synthetic unit-test reviewer"
    if validate_data(complete):
        raise AssertionError("Complete provenance fixture should pass schema validation; it is not a repository measurement.")

    print("PASS: all seven physical measurement packages start unmeasured")
    print("PASS: measured records require complete fields and provenance evidence")
    print("PASS: no synthetic values are inserted into physical measurement intake")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

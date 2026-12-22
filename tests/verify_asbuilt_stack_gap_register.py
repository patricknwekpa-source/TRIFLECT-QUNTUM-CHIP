#!/usr/bin/env python3
"""Regression tests for the fail-closed nominal/as-built stack gap register."""
from __future__ import annotations
import json
import sys
from copy import deepcopy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.validate_asbuilt_stack_gap_register import StackGapRegisterError, validate

def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))

def must_reject(register: dict, nominal: dict, intake: dict, label: str) -> None:
    try:
        validate(register, nominal, intake)
    except StackGapRegisterError:
        return
    raise AssertionError(f"Unsafe register mutation was accepted: {label}")

def main() -> None:
    register = load("config/asbuilt_stack_gap_register_v0_1.json")
    nominal = load("design/nominal_integration_design_v0_2.json")
    intake = load("data/physical_characterization/intake_v0_1.json")
    result = validate(register, nominal, intake)
    assert result["status"] == "PASS_NOMINAL_STACK_GAP_REGISTER_FAIL_CLOSED"
    assert result["module_count"] == 8
    assert result["measurement_package_count"] == 7
    assert result["sample_identity_supplied"] is False
    assert result["fabrication_authorized"] is False

    mutated = deepcopy(register)
    mutated["modules"][0]["physical_measurement_status"] = "MEASURED"
    must_reject(mutated, nominal, intake, "nominal module marked measured")
    mutated = deepcopy(register)
    mutated["authorizations"]["fabrication_authorized"] = True
    must_reject(mutated, nominal, intake, "fabrication authorization enabled")
    mutated = deepcopy(register)
    mutated["sample_identity"]["sample_id"] = "UNVERIFIED-DEVICE"
    must_reject(mutated, nominal, intake, "sample identity invented")
    mutated = deepcopy(register)
    mutated["measurement_packages"].pop()
    must_reject(mutated, nominal, intake, "measurement package omitted")
    mutated = deepcopy(register)
    mutated["interfaces"][0]["asbuilt_status"] = "VERIFIED"
    must_reject(mutated, nominal, intake, "interface marked verified without evidence")
    mutated = deepcopy(register)
    mutated["stack_topology"]["status"] = "FROZEN"
    must_reject(mutated, nominal, intake, "vertical stack falsely frozen")

    print("PASS: nominal and measured data are explicitly separated.")
    print("PASS: all eight physical modules remain unmeasured and as-built dimensions remain null.")
    print("PASS: all seven intake packages are linked and remain NOT_MEASURED.")
    print("PASS: invented sample IDs, unverified interfaces, false stack freeze and fabrication authorization are rejected.")

if __name__ == "__main__":
    main()

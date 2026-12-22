#!/usr/bin/env python3
"""Validate the nominal-versus-measured TRIFLECT stack gap register."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "config" / "asbuilt_stack_gap_register_v0_1.json"
NOMINAL = ROOT / "design" / "nominal_integration_design_v0_2.json"
INTAKE = ROOT / "data" / "physical_characterization" / "intake_v0_1.json"
EXPECTED_MODULES = {
    "silicon_handle_and_buried_oxide", "sin_photonic_core", "exposed_oxide_window",
    "diamond_snv_membrane_and_nanobeam", "diamond_sin_transfer_interface",
    "aln_strain_actuator", "actuator_electrodes", "dbr_reflector",
}

class StackGapRegisterError(ValueError):
    """Raised when the gap register becomes ambiguous or not fail-closed."""

def validate(register: dict[str, Any], nominal: dict[str, Any], intake: dict[str, Any]) -> dict[str, Any]:
    if register.get("schema_version") != "TRIFLECT_ASBUILT_STACK_GAP_REGISTER_V0_1":
        raise StackGapRegisterError("Unsupported stack gap register schema_version.")
    if register.get("status") != "NOMINAL_REFERENCE_ONLY_AWAITING_MEASUREMENTS":
        raise StackGapRegisterError("Register must remain nominal-only until physical evidence exists.")
    auth = register.get("authorizations") or {}
    for field in ("model_authorized", "physical_measurement_claim", "physical_mask_generation_authorized", "fabrication_authorized"):
        if auth.get(field) is not False:
            raise StackGapRegisterError(f"authorizations.{field} must remain false.")
    sample = register.get("sample_identity") or {}
    for field in ("sample_id", "wafer_id", "chip_id", "fabrication_run_id", "process_revision"):
        if sample.get(field) is not None:
            raise StackGapRegisterError(f"sample_identity.{field} must remain null until verified.")
    if sample.get("status") != "NOT_SUPPLIED":
        raise StackGapRegisterError("sample_identity.status must remain NOT_SUPPLIED.")
    if register.get("stack_topology", {}).get("status") != "NOT_FROZEN":
        raise StackGapRegisterError("Physical vertical stack topology must remain NOT_FROZEN.")

    nominal_point = nominal.get("operating_point") or {}
    target = register.get("operating_point") or {}
    if target.get("target_wavelength_nm") != nominal_point.get("target_wavelength_nm"):
        raise StackGapRegisterError("Register wavelength target differs from canonical nominal design.")
    if target.get("target_temperature_K") != nominal_point.get("target_temperature_K"):
        raise StackGapRegisterError("Register temperature target differs from canonical nominal design.")
    if target.get("status") != "PROJECT_TARGET_NOT_SAMPLE_MEASURED":
        raise StackGapRegisterError("Operating point must be labelled as a project target, not a sample measurement.")

    modules = register.get("modules")
    if not isinstance(modules, list):
        raise StackGapRegisterError("modules must be a list.")
    ids = {item.get("id") for item in modules if isinstance(item, dict)}
    if ids != EXPECTED_MODULES:
        raise StackGapRegisterError("Module inventory does not match the controlled expected module set.")
    for item in modules:
        if item.get("physical_measurement_status") != "NOT_MEASURED":
            raise StackGapRegisterError(f"{item.get('id')}: physical_measurement_status must remain NOT_MEASURED.")
        if item.get("asbuilt_dimensions") is not None:
            raise StackGapRegisterError(f"{item.get('id')}: asbuilt_dimensions must remain null.")
        reference = item.get("nominal_reference") or {}
        if not reference.get("classification") or not reference.get("source_files"):
            raise StackGapRegisterError(f"{item.get('id')}: nominal data need a classification and source files.")
        if item.get("stack_position_status") in (None, "", "AS_BUILT_CONFIRMED"):
            raise StackGapRegisterError(f"{item.get('id')}: stack position must not be presented as as-built.")

    interfaces = register.get("interfaces")
    if not isinstance(interfaces, list) or not interfaces:
        raise StackGapRegisterError("At least one explicit interface gap record is required.")
    for item in interfaces:
        if item.get("asbuilt_status") != "NOT_MEASURED":
            raise StackGapRegisterError(f"{item.get('id')}: interface must remain NOT_MEASURED.")
        if not item.get("model_assumption") or not item.get("required_measurements"):
            raise StackGapRegisterError(f"{item.get('id')}: model assumption and measurement list are required.")

    intake_packages = intake.get("packages") or {}
    linked = register.get("measurement_packages")
    if not isinstance(linked, list):
        raise StackGapRegisterError("measurement_packages must be a list.")
    linked_by_id = {item.get("id"): item for item in linked if isinstance(item, dict)}
    if set(linked_by_id) != set(intake_packages):
        raise StackGapRegisterError("Register measurement-package list differs from the canonical intake.")
    for package_id, source in intake_packages.items():
        if source.get("status") != "NOT_MEASURED":
            raise StackGapRegisterError(f"Canonical intake package {package_id} is no longer NOT_MEASURED; review this register.")
        if linked_by_id[package_id].get("status") != source.get("status"):
            raise StackGapRegisterError(f"Register status for {package_id} differs from canonical intake.")
        if not linked_by_id[package_id].get("priority"):
            raise StackGapRegisterError(f"Register package {package_id} needs an explicit priority.")

    gates = register.get("release_boundary") or {}
    for field in ("physical_inputs_reviewed", "process_selected", "process_specific_drc_passed", "physical_mask_generation_authorized", "fabrication_authorized"):
        if gates.get(field) is not False:
            raise StackGapRegisterError(f"release_boundary.{field} must remain false.")
    sequence = register.get("execution_sequence")
    if not isinstance(sequence, list) or [item.get("step") for item in sequence] != list(range(1, len(sequence) + 1)):
        raise StackGapRegisterError("execution_sequence must have contiguous numbered steps.")
    return {
        "status":"PASS_NOMINAL_STACK_GAP_REGISTER_FAIL_CLOSED",
        "module_count":len(modules), "interface_count":len(interfaces),
        "measurement_package_count":len(linked), "sample_identity_supplied":False,
        "asbuilt_dimensions_supplied":False, "physical_measurement_claim":False,
        "fabrication_authorized":False,
        "interpretation":"Nominal/reference provenance and measurement gaps are internally consistent; no physical sample has been validated."
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", type=Path, default=REGISTER)
    parser.add_argument("--nominal", type=Path, default=NOMINAL)
    parser.add_argument("--intake", type=Path, default=INTAKE)
    args = parser.parse_args()
    register = json.loads(args.register.read_text(encoding="utf-8"))
    nominal = json.loads(args.nominal.read_text(encoding="utf-8"))
    intake = json.loads(args.intake.read_text(encoding="utf-8"))
    print(json.dumps(validate(register, nominal, intake), indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

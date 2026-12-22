#!/usr/bin/env python3
"""Regression tests for the consolidated 619 nm physical-stack readiness gate."""
from __future__ import annotations

import json
import sys
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate_619nm_device_readiness import (
    ReadinessInputError,
    REQUIRED_MATERIALS,
    assess,
    audit_material_rows,
    audit_waveguide_proposal,
)


def load_json(relative: str) -> dict:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def material_row(
    *,
    material: str = "Si3N4",
    status: str = "UNKNOWN",
    wavelength: str = "",
    temperature: str = "",
    n_real: str = "",
    k_imag: str = "",
    uncertainty: str = "",
) -> dict[str, str]:
    return {
        "material": material,
        "role": "synthetic unit-test row",
        "lambda_nm": wavelength,
        "temperature_K": temperature,
        "crystal_orientation_or_film_process": "synthetic fixture only",
        "polarization_or_tensor_axis": "synthetic fixture only",
        "n_real": n_real,
        "k_imag": k_imag,
        "uncertainty": uncertainty,
        "source_doi_or_url": "measurement:SYNTHETIC-UNIT-TEST-ONLY",
        "status": status,
    }


def must_reject_unknown_numeric_values() -> None:
    row = material_row(status="UNKNOWN", n_real="2.04")
    try:
        audit_material_rows([row])
    except ReadinessInputError:
        return
    raise AssertionError("UNKNOWN material row containing a numeric index was accepted.")


def main() -> None:
    report = assess(ROOT)
    assert report["schema_version"] == "TRIFLECT_619NM_PHYSICAL_STACK_READINESS_V0_1"
    assert report["status"] == "BLOCKED_PHYSICAL_STACK_AND_619NM_OPTICAL_READINESS"
    assert report["target"]["wavelength_nm"] == 619.0
    assert report["target"]["temperature_K_range"] == [2.0, 4.0]
    assert report["blocker_count"] >= 7

    checks = report["checks"]
    assert checks["intake"]["status"] == "PASS_INTAKE_SCHEMA_AND_PROVENANCE_RULES"
    assert checks["intake"]["package_count"] == 7
    assert checks["intake"]["measured_package_count"] == 0
    assert checks["stack_gap_register"]["status"] == "PASS_NOMINAL_GAP_REGISTER_INTEGRITY"
    assert checks["asbuilt_3d_stack"]["status"] == "BLOCKED"
    assert checks["reviewed_sin_cross_section"]["status"] == "BLOCKED"
    assert checks["material_properties"]["project_measurement_rows"] == 0
    assert checks["material_properties"]["unknown_rows"] == 5
    assert set(checks["material_properties"]["required_materials_missing_619nm_2to4K_data"]) == set(REQUIRED_MATERIALS)
    assert checks["dbr_material_properties"]["status"] == "BLOCKED_NO_DBR_SAMPLE_DATA"
    assert checks["619nm_waveguide_proposal"]["status"] == "PROPOSAL_ONLY_NOT_DEVICE_INPUT"
    assert checks["619nm_waveguide_proposal"]["assumed_indices_used_as_measurements"] is False
    assert checks["process_pdk"]["status"] == "NOT_SELECTED"
    assert report["authorization"]["device_specific_solver_run_authorized_by_this_report"] is False
    assert report["authorization"]["physical_mask_generation_authorized"] is False
    assert report["authorization"]["fabrication_authorized"] is False

    # Literature rows may be tracked, but they never count as sample measurements.
    reference = material_row(
        material="Si3N4",
        status="LITERATURE_REFERENCE_ONLY",
        n_real="",
        k_imag="",
        uncertainty="",
    )
    reference["source_doi_or_url"] = "doi:10.0000/synthetic-unit-test"
    summary = audit_material_rows([reference])
    assert summary["reference_only_rows"] == 1
    assert summary["project_measurement_rows"] == 0
    assert "Si3N4" in summary["required_materials_missing_619nm_2to4K_data"]

    # A measured value at a different wavelength/temperature is validly recorded,
    # but does not satisfy the 619 nm / 2–4 K device-input gate.
    off_target = material_row(
        status="MEASURED_PROJECT_SAMPLE",
        wavelength="638",
        temperature="300",
        n_real="2.0",
        k_imag="0.0",
        uncertainty="0.01",
    )
    summary = audit_material_rows([off_target])
    assert summary["project_measurement_rows"] == 1
    assert summary["target_matching_materials"] == []
    assert set(summary["required_materials_missing_619nm_2to4K_data"]) == set(REQUIRED_MATERIALS)

    # One matching material is not enough to imply a complete stack.
    matching = material_row(
        status="MEASURED_PROJECT_SAMPLE",
        wavelength="619",
        temperature="3",
        n_real="2.0",
        k_imag="0.0",
        uncertainty="0.01",
    )
    summary = audit_material_rows([matching])
    assert summary["target_matching_materials"] == ["Si3N4"]
    assert len(summary["required_materials_missing_619nm_2to4K_data"]) == len(REQUIRED_MATERIALS) - 1

    must_reject_unknown_numeric_values()

    # The existing 300 x 120 nm candidate may not be relabelled as a reviewed device.
    proposal = load_json("config/proposed_sin_waveguide_619nm_v1.json")
    altered = deepcopy(proposal)
    altered["status"] = "REVIEWED_PHYSICAL_INPUT"
    try:
        audit_waveguide_proposal(altered)
    except ReadinessInputError:
        pass
    else:
        raise AssertionError("A proposal relabelled as physical input was accepted.")

    print("PASS: the current TRIFLECT readiness report remains blocked without sample data.")
    print("PASS: nominal stack-gap consistency is distinguished from physical stack validation.")
    print("PASS: literature and off-target material values do not satisfy the 619 nm / 2–4 K gate.")
    print("PASS: UNKNOWN numeric values and proposal-to-measurement promotion are rejected.")
    print("All test records are synthetic and are not inserted into project measurement files.")


if __name__ == "__main__":
    main()

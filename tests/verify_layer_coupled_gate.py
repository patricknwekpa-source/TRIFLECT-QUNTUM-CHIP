#!/usr/bin/env python3
"""Synthetic invariants for the Layer 2 -> Layer 1 reflected-gate chain."""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.layer_coupled_gate import (  # noqa: E402
    LayerCoupledGateInputError,
    analyze,
)


def encode(matrix: np.ndarray) -> list:
    return [[[float(value.real), float(value.imag)] for value in row] for row in matrix]


def reviewed_config(operator_grid: list[np.ndarray] | None = None) -> dict:
    identity = np.eye(4, dtype=complex)
    cz = np.diag([1, 1, 1, -1]).astype(complex)
    if operator_grid is None:
        operator_grid = [math.sqrt(0.9) * identity, math.sqrt(0.9) * cz]
    return {
        "schema_version": "TRIFLECT_LAYER_COUPLED_GATE_V1",
        "status": "REVIEWED_LAYER_COUPLED_GATE_INPUT",
        "model_authorized": True,
        "gate_name": "synthetic controlled-phase reflection",
        "target_unitary_4x4": encode(cz),
        "layer2_control": {
            "structural_coordinate_positions_nm": [0.0, 1.0]
        },
        "interlayer_transfer": {
            "gain_layer2_to_layer1": 2.0,
            "offset_layer1_nm": 0.0,
            "calibration_record": "SYNTHETIC TEST FIXTURE ONLY"
        },
        "layer1_reflection_response": {
            "layer1_deformation_grid_nm": [0.0, 2.0],
            "effective_reflection_kraus_operators": [encode(x) for x in operator_grid]
        },
        "provenance": {
            "layer2_motion_source": "SYNTHETIC TEST FIXTURE ONLY",
            "interlayer_transfer_calibration": "SYNTHETIC TEST FIXTURE ONLY",
            "layer1_reflection_characterization": "SYNTHETIC TEST FIXTURE ONLY",
            "optical_protocol_and_feedforward": "SYNTHETIC TEST FIXTURE ONLY",
            "logical_gate_specification": "SYNTHETIC TEST FIXTURE ONLY",
            "device_or_sample_id": "SYNTHETIC TEST FIXTURE ONLY",
            "operating_point": "SYNTHETIC TEST FIXTURE ONLY",
            "uncertainty_record": "SYNTHETIC TEST FIXTURE ONLY"
        },
        "review": {
            "layer2_motion_reviewed": True,
            "interlayer_transfer_reviewed": True,
            "layer1_reflection_response_reviewed": True,
            "logical_gate_reviewed": True,
            "operator_composition_reviewed": True,
            "reviewer_role": "synthetic test",
            "review_date": "synthetic",
            "review_record": "SYNTHETIC TEST FIXTURE ONLY"
        }
    }


def test_blank_template_remains_blocked() -> None:
    template = json.loads((ROOT / "config" / "layer_coupled_gate_template.json").read_text())
    try:
        analyze(template)
    except LayerCoupledGateInputError:
        return
    raise AssertionError("Blank Layer 2/Layer 1 gate template was incorrectly authorized.")


def test_layer2_motion_maps_to_layer1_and_generates_target_gate() -> None:
    report = analyze(reviewed_config())
    chain = report["layer_control_chain"]
    assert chain["layer2_control_positions_nm"] == [0.0, 1.0]
    assert chain["mapped_layer1_deformation_positions_nm"] == [0.0, 2.0]
    assert chain["slot_records"][1]["response_interpolation"]["lower_grid_nm"] == 2.0
    metrics = report["metrics"]
    assert math.isclose(metrics["accepted_reflection_probability_per_attempt_maximally_mixed_input"], 0.81, abs_tol=1e-10)
    assert math.isclose(metrics["conditional_choi_process_fidelity_given_accepted_reflection"], 1.0, abs_tol=1e-10)
    assert math.isclose(metrics["average_gate_fidelity_CPTP_if_success_is_state_independent"], 1.0, abs_tol=1e-10)
    assert metrics["success_is_input_state_independent"] is True


def test_input_dependent_success_does_not_claim_standard_cptp_fidelity() -> None:
    cz = np.diag([1, 1, 1, -1]).astype(complex)
    contraction = np.diag([1.0, 0.9, 0.8, 0.7]).astype(complex) @ cz
    config = reviewed_config([contraction, contraction])
    report = analyze(config)
    assert report["metrics"]["success_is_input_state_independent"] is False
    assert report["metrics"]["average_gate_fidelity_CPTP_if_success_is_state_independent"] is None
    assert report["metrics"]["success_weighted_average_gate_fidelity_given_accepted_reflection"] <= 1.0


def test_noncontractive_reflection_operator_is_rejected() -> None:
    identity = np.eye(4, dtype=complex)
    invalid = 1.01 * identity
    try:
        analyze(reviewed_config([invalid, invalid]))
    except LayerCoupledGateInputError as exc:
        assert "contraction" in str(exc)
        return
    raise AssertionError("A non-contractive accepted reflection operator was accepted.")


def test_unmeasured_interlayer_extrapolation_is_rejected() -> None:
    config = reviewed_config()
    config["layer2_control"]["structural_coordinate_positions_nm"] = [2.0]
    try:
        analyze(config)
    except LayerCoupledGateInputError as exc:
        assert "extrapolation is forbidden" in str(exc)
        return
    raise AssertionError("The model extrapolated beyond the calibrated Layer 1 response grid.")


def test_nonmonotonic_layer1_response_grid_is_rejected() -> None:
    config = reviewed_config()
    config["layer1_reflection_response"]["layer1_deformation_grid_nm"] = [2.0, 1.0]
    try:
        analyze(config)
    except LayerCoupledGateInputError as exc:
        assert "strictly increasing" in str(exc)
        return
    raise AssertionError("A nonmonotonic Layer 1 response grid was accepted.")


def main() -> None:
    test_blank_template_remains_blocked()
    test_layer2_motion_maps_to_layer1_and_generates_target_gate()
    test_input_dependent_success_does_not_claim_standard_cptp_fidelity()
    test_noncontractive_reflection_operator_is_rejected()
    test_unmeasured_interlayer_extrapolation_is_rejected()
    test_nonmonotonic_layer1_response_grid_is_rejected()
    print("PASS: Layer 2 motion -> interlayer transfer -> Layer 1 reflection -> logical gate tests")


if __name__ == "__main__":
    main()

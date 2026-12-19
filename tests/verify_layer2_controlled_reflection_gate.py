#!/usr/bin/env python3
"""Synthetic verification for the Layer 2 coherent control / Layer 1 reflection gate."""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.layer2_controlled_reflection_gate import (  # noqa: E402
    ControlledReflectionGateInputError,
    analyze,
)


def encode(matrix: np.ndarray) -> list:
    return [[[float(value.real), float(value.imag)] for value in row] for row in matrix]


def reviewed_config(visibility: float = 1.0) -> dict:
    identity = np.eye(4, dtype=complex)
    target = np.diag([1.0, 1.0, 1.0, -1.0]).astype(complex)
    return {
        "schema_version": "TRIFLECT_LAYER2_CONTROLLED_REFLECTION_GATE_V1",
        "status": "REVIEWED_LAYER2_CONTROLLED_REFLECTION_GATE_INPUT",
        "model_authorized": True,
        "gate_name": "synthetic controlled reflection",
        "operating_point": {"wavelength_nm": 619.0, "temperature_K": 3.0},
        "layer2_logical_control": {
            "structural_coordinate_sequences_nm_by_basis": {
                "0": [0.0],
                "1": [1.0]
            }
        },
        "interlayer_transfer": {
            "gain_layer2_to_layer1": 1.0,
            "offset_layer1_nm": 0.0,
            "calibration_record": "SYNTHETIC TEST FIXTURE ONLY"
        },
        "layer1_cavity_mechanics": {
            "reference_layer1_deformation_nm": 0.0,
            "cavity_detuning_at_reference_rad_per_s": 0.0,
            "cavity_detuning_sensitivity_rad_per_s_per_nm": 2.0e9,
            "sensitivity_source": "SYNTHETIC TEST FIXTURE ONLY"
        },
        "cavity_qed": {
            "rates_rad_per_s": {
                "cavity_external_energy_decay_rate_kappa_ex": 5.0e9,
                "cavity_internal_energy_decay_rate_kappa_i": 1.0e9,
                "emitter_cavity_coupling_g": 2.0e9,
                "emitter_population_decay_rate_gamma": 1.0e8,
                "emitter_pure_dephasing_rate_gamma_phi": 1.0e7
            },
            "emitter_detuning_rad_per_s": 0.0,
            "spin_selectivity": {
                "spin_0_transition_coupled": True,
                "spin_1_transition_coupled": False,
                "selection_rule_source": "SYNTHETIC TEST FIXTURE ONLY"
            }
        },
        "structural_control_coherence": {
            "branch_coherence_visibility": visibility,
            "measurement_record": "SYNTHETIC TEST FIXTURE ONLY"
        },
        "target_unitary_4x4": encode(target),
        "provenance": {
            "layer2_logical_motion_map_source": "SYNTHETIC TEST FIXTURE ONLY",
            "structural_branch_coherence_measurement": "SYNTHETIC TEST FIXTURE ONLY",
            "interlayer_transfer_calibration": "SYNTHETIC TEST FIXTURE ONLY",
            "cavity_detuning_motion_sensitivity_source": "SYNTHETIC TEST FIXTURE ONLY",
            "cavity_qed_rate_sources": "SYNTHETIC TEST FIXTURE ONLY",
            "snv_selection_rule_source": "SYNTHETIC TEST FIXTURE ONLY",
            "target_gate_and_feedforward_definition": "SYNTHETIC TEST FIXTURE ONLY",
            "device_or_sample_id": "SYNTHETIC TEST FIXTURE ONLY",
            "operating_point": "SYNTHETIC TEST FIXTURE ONLY",
            "uncertainty_record": "SYNTHETIC TEST FIXTURE ONLY"
        },
        "review": {
            "layer2_logical_motion_map_reviewed": True,
            "coherent_control_preservation_reviewed": True,
            "interlayer_transfer_reviewed": True,
            "layer1_cavity_motion_sensitivity_reviewed": True,
            "cavity_qed_parameters_reviewed": True,
            "snv_selection_rules_reviewed": True,
            "target_gate_and_feedforward_reviewed": True,
            "reviewer_role": "synthetic test",
            "review_date": "synthetic",
            "review_record": "SYNTHETIC TEST FIXTURE ONLY"
        }
    }


def shared_config() -> dict:
    return {"wavelength_nm": 619.0, "temperature_K_range": [2.0, 4.0]}


def test_blank_template_remains_blocked() -> None:
    template = json.loads(
        (ROOT / "config" / "layer2_controlled_reflection_gate_template.json").read_text()
    )
    try:
        analyze(template, shared_config())
    except ControlledReflectionGateInputError:
        return
    raise AssertionError("Blank coherent controlled-reflection gate template was authorized.")


def test_two_layer2_basis_trajectories_generate_two_qubit_operator() -> None:
    report = analyze(reviewed_config(), shared_config())
    assert report["logical_basis"]["ordering"] == ["|00>", "|01>", "|10>", "|11>"]
    branch0 = report["control_path"]["layer2_basis_0"]
    branch1 = report["control_path"]["layer2_basis_1"]
    assert np.allclose(branch0["mapped_layer1_deformation_nm"], [0.0])
    assert np.allclose(branch1["mapped_layer1_deformation_nm"], [1.0])
    assert np.allclose(branch0["cavity_detuning_sequence_rad_per_s"], [0.0])
    assert np.allclose(branch1["cavity_detuning_sequence_rad_per_s"], [2.0e9])

    diagonal = report["composite_reflection_operator_diagonal_real_imag"]
    assert len(diagonal) == 4
    assert report["metrics"]["nonlocal_reflection_is_entangling_in_ideal_diagonal_model"] is True
    assert report["metrics"]["entangling_controlled_reflection_with_measured_coherence"] is True
    assert report["metrics"]["structural_control_coherence_preserved"] is True
    assert abs(report["metrics"]["nonlocal_controlled_phase_rad"]) > 0.1
    metrics = report["metrics"]
    assert 0.0 < metrics["accepted_reflection_probability_per_attempt_maximally_mixed_input"] <= 1.0
    assert 0.0 <= metrics["conditional_choi_process_fidelity_given_accepted_reflection"] <= 1.0
    assert metrics["success_is_input_state_independent"] is False
    assert metrics["average_gate_fidelity_CPTP_if_success_is_state_independent"] is None


def test_zero_structural_coherence_removes_control_entangling_action() -> None:
    coherent = analyze(reviewed_config(1.0), shared_config())
    dephased = analyze(reviewed_config(0.0), shared_config())
    f_coherent = coherent["metrics"]["conditional_choi_process_fidelity_given_accepted_reflection"]
    f_dephased = dephased["metrics"]["conditional_choi_process_fidelity_given_accepted_reflection"]
    assert f_dephased < f_coherent
    assert dephased["metrics"]["structural_control_coherence_preserved"] is False
    assert dephased["metrics"]["entangling_controlled_reflection_with_measured_coherence"] is False
    assert len(dephased["kraus_operators_after_structural_branch_dephasing"]) == 2


def test_identical_layer2_trajectories_are_not_a_controlled_gate() -> None:
    config = reviewed_config()
    config["layer2_logical_control"]["structural_coordinate_sequences_nm_by_basis"]["1"] = [0.0]
    try:
        analyze(config, shared_config())
    except ControlledReflectionGateInputError as exc:
        assert "distinct structural trajectories" in str(exc)
        return
    raise AssertionError("Identical control trajectories were accepted as a controlled gate.")


def test_invalid_coherence_visibility_is_rejected() -> None:
    config = reviewed_config()
    config["structural_control_coherence"]["branch_coherence_visibility"] = 1.1
    try:
        analyze(config, shared_config())
    except ControlledReflectionGateInputError as exc:
        assert "visibility must be in [0, 1]" in str(exc)
        return
    raise AssertionError("Invalid structural coherence visibility was accepted.")


def test_nonselective_layer1_response_is_rejected() -> None:
    config = reviewed_config()
    config["cavity_qed"]["spin_selectivity"]["spin_1_transition_coupled"] = True
    try:
        analyze(config, shared_config())
    except ControlledReflectionGateInputError as exc:
        assert "different booleans" in str(exc)
        return
    raise AssertionError("Nonselective Layer 1 reflection was accepted as a spin-controlled response.")


def main() -> None:
    test_blank_template_remains_blocked()
    test_two_layer2_basis_trajectories_generate_two_qubit_operator()
    test_zero_structural_coherence_removes_control_entangling_action()
    test_identical_layer2_trajectories_are_not_a_controlled_gate()
    test_invalid_coherence_visibility_is_rejected()
    test_nonselective_layer1_response_is_rejected()
    print("PASS: coherent Layer 2 motion -> Layer 1 spin reflection -> two-qubit gate tests")


if __name__ == "__main__":
    main()

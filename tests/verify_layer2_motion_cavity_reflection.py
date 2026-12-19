#!/usr/bin/env python3
"""Synthetic tests for Layer 2 motion -> Layer 1 cavity reflection."""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.layer2_motion_cavity_reflection import (  # noqa: E402
    LayerMotionReflectionInputError,
    simulate,
)


def reviewed_config() -> dict:
    return {
        "schema_version": "TRIFLECT_LAYER2_TO_LAYER1_CAVITY_REFLECTION_V1",
        "status": "REVIEWED_LAYER2_MOTION_CAVITY_REFLECTION_INPUT",
        "model_authorized": True,
        "operating_point": {"wavelength_nm": 619.0, "temperature_K": 3.0},
        "layer2_control": {"structural_coordinate_positions_nm": [0.0, 1.0, 2.0]},
        "interlayer_transfer": {
            "gain_layer2_to_layer1": 2.0,
            "offset_layer1_nm": 0.1,
            "calibration_record": "SYNTHETIC TEST FIXTURE ONLY"
        },
        "layer1_cavity_mechanics": {
            "reference_layer1_deformation_nm": 0.1,
            "cavity_detuning_at_reference_rad_per_s": 0.0,
            "cavity_detuning_sensitivity_rad_per_s_per_nm": 2.0e8,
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
        "provenance": {
            "layer2_motion_source": "SYNTHETIC TEST FIXTURE ONLY",
            "interlayer_transfer_calibration": "SYNTHETIC TEST FIXTURE ONLY",
            "cavity_frequency_motion_sensitivity_source": "SYNTHETIC TEST FIXTURE ONLY",
            "cavity_qed_rate_sources": "SYNTHETIC TEST FIXTURE ONLY",
            "snv_selection_rule_source": "SYNTHETIC TEST FIXTURE ONLY",
            "device_or_sample_id": "SYNTHETIC TEST FIXTURE ONLY",
            "operating_point": "SYNTHETIC TEST FIXTURE ONLY",
            "uncertainty_record": "SYNTHETIC TEST FIXTURE ONLY"
        },
        "review": {
            "layer2_motion_reviewed": True,
            "interlayer_transfer_reviewed": True,
            "cavity_mechanical_sensitivity_reviewed": True,
            "cavity_qed_parameters_reviewed": True,
            "snv_selection_rules_reviewed": True,
            "reviewer_role": "synthetic test",
            "review_date": "synthetic",
            "review_record": "SYNTHETIC TEST FIXTURE ONLY"
        }
    }


def shared_config() -> dict:
    return {"wavelength_nm": 619.0, "temperature_K_range": [2.0, 4.0]}


def test_blank_template_remains_blocked() -> None:
    template = json.loads(
        (ROOT / "config" / "layer2_motion_cavity_reflection_template.json").read_text()
    )
    try:
        simulate(template, shared_config())
    except LayerMotionReflectionInputError:
        return
    raise AssertionError("Blank Layer 2/Layer 1 cavity-reflection template was authorized.")


def test_motion_maps_to_layer1_detuning_and_spin_reflection() -> None:
    report = simulate(reviewed_config(), shared_config())
    chain = report["control_chain"]
    assert chain["layer2_structural_coordinate_positions_nm"] == [0.0, 1.0, 2.0]
    assert chain["mapped_layer1_deformation_positions_nm"] == [0.1, 2.1, 4.1]
    detunings = [x["layer1_cavity_detuning_rad_per_s"] for x in report["responses"]]
    assert np.allclose(detunings, [0.0, 4.0e8, 8.0e8], rtol=1e-12, atol=1e-6)

    first = report["responses"][0]
    assert first["spin_conditioned_complex_amplitude_contrast"] > 0.1
    assert first["spin_branches"]["spin_0"]["transition_coupled"] is True
    assert first["spin_branches"]["spin_1"]["transition_coupled"] is False
    assert len(first["single_spin_reflection_operator_real_imag"]) == 2

    last = report["responses"][-1]
    assert not math.isclose(
        first["spin_branches"]["spin_0"]["reflection_probability"],
        last["spin_branches"]["spin_0"]["reflection_probability"],
        rel_tol=1e-9,
        abs_tol=1e-9,
    )


def test_selection_rules_must_be_spin_selective() -> None:
    config = reviewed_config()
    config["cavity_qed"]["spin_selectivity"]["spin_1_transition_coupled"] = True
    try:
        simulate(config, shared_config())
    except LayerMotionReflectionInputError as exc:
        assert "different boolean values" in str(exc)
        return
    raise AssertionError("Nonselective cavity reflection was accepted as a spin interface.")


def test_operating_point_must_match_shared_design_window() -> None:
    config = reviewed_config()
    config["operating_point"]["temperature_K"] = 5.0
    try:
        simulate(config, shared_config())
    except LayerMotionReflectionInputError as exc:
        assert "temperature" in str(exc).lower()
        return
    raise AssertionError("An operating temperature outside the configured range was accepted.")


def test_nonphysical_reflection_probability_is_rejected() -> None:
    config = reviewed_config()
    config["cavity_qed"]["rates_rad_per_s"]["cavity_internal_energy_decay_rate_kappa_i"] = -1.0e9
    try:
        simulate(config, shared_config())
    except LayerMotionReflectionInputError:
        return
    raise AssertionError("A negative cavity internal decay rate was accepted.")


def main() -> None:
    test_blank_template_remains_blocked()
    test_motion_maps_to_layer1_detuning_and_spin_reflection()
    test_selection_rules_must_be_spin_selective()
    test_operating_point_must_match_shared_design_window()
    test_nonphysical_reflection_probability_is_rejected()
    print("PASS: Layer 2 motion -> Layer 1 cavity detuning -> spin-dependent reflection tests")


if __name__ == "__main__":
    main()

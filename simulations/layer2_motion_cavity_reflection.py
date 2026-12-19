#!/usr/bin/env python3
"""Map Layer 2 motion into Layer 1 SnV-cavity spin-dependent reflection.

This reuses the project's single-sided cavity-QED input-output expression.
Layer 2 motion is mapped to a Layer 1 deformation, then a reviewed
displacement-to-cavity-detuning calibration shifts the Layer 1 cavity response.
The output is a single-spin reflection component response, not a two-qubit gate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

try:
    from simulations.sn_v_cavity_qed_input_output import reflection_coefficient
except ModuleNotFoundError:  # direct script execution from the simulations directory
    from sn_v_cavity_qed_input_output import reflection_coefficient

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SHARED = ROOT / "config" / "design_assumptions.json"
DEFAULT_CONFIG = ROOT / "config" / "layer2_motion_cavity_reflection_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "layer2_motion_cavity_reflection" / "summary.json"


class LayerMotionReflectionInputError(ValueError):
    """Raised when motion transfer or Layer 1 cavity-QED inputs are incomplete."""


def finite_number(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise LayerMotionReflectionInputError(f"{name} must be a finite number.")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise LayerMotionReflectionInputError(f"{name} must be a finite number.") from exc
    if not math.isfinite(result):
        raise LayerMotionReflectionInputError(f"{name} must be a finite number.")
    return result


def require_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise LayerMotionReflectionInputError(f"{name} is required.")
    return value.strip()


def finite_vector(value: Any, name: str) -> np.ndarray:
    try:
        result = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise LayerMotionReflectionInputError(f"{name} must be a numeric vector.") from exc
    if result.ndim != 1 or result.size < 1 or not np.all(np.isfinite(result)):
        raise LayerMotionReflectionInputError(f"{name} must be a finite one-dimensional vector.")
    return result


def validate_config(config: dict[str, Any], shared: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_LAYER2_MOTION_CAVITY_REFLECTION_INPUT":
        raise LayerMotionReflectionInputError("status must be REVIEWED_LAYER2_MOTION_CAVITY_REFLECTION_INPUT.")
    if config.get("model_authorized") is not True:
        raise LayerMotionReflectionInputError("model_authorized must be true after review.")

    review = config.get("review") or {}
    for key in ("layer2_motion_reviewed", "interlayer_transfer_reviewed",
                "cavity_mechanical_sensitivity_reviewed", "cavity_qed_parameters_reviewed",
                "snv_selection_rules_reviewed"):
        if review.get(key) is not True:
            raise LayerMotionReflectionInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        require_text(review.get(key), f"review.{key}")

    provenance = config.get("provenance") or {}
    for key in ("layer2_motion_source", "interlayer_transfer_calibration",
                "cavity_frequency_motion_sensitivity_source", "cavity_qed_rate_sources",
                "snv_selection_rule_source", "device_or_sample_id", "operating_point",
                "uncertainty_record"):
        require_text(provenance.get(key), f"provenance.{key}")

    operating = config.get("operating_point") or {}
    wavelength = finite_number(operating.get("wavelength_nm"), "operating_point.wavelength_nm")
    temperature = finite_number(operating.get("temperature_K"), "operating_point.temperature_K")
    if not math.isclose(wavelength, float(shared["wavelength_nm"]), rel_tol=0, abs_tol=1e-8):
        raise LayerMotionReflectionInputError("Operating wavelength must match config/design_assumptions.json.")
    temperature_range = shared.get("temperature_K_range", [])
    if len(temperature_range) != 2 or not float(temperature_range[0]) <= temperature <= float(temperature_range[1]):
        raise LayerMotionReflectionInputError("Temperature must lie within the shared configured temperature range.")

    control = config.get("layer2_control") or {}
    q2 = finite_vector(control.get("structural_coordinate_positions_nm"),
                       "layer2_control.structural_coordinate_positions_nm")

    transfer = config.get("interlayer_transfer") or {}
    gain = finite_number(transfer.get("gain_layer2_to_layer1"), "interlayer_transfer.gain_layer2_to_layer1")
    offset = finite_number(transfer.get("offset_layer1_nm"), "interlayer_transfer.offset_layer1_nm")
    require_text(transfer.get("calibration_record"), "interlayer_transfer.calibration_record")
    q1 = gain * q2 + offset

    mechanical = config.get("layer1_cavity_mechanics") or {}
    q1_reference = finite_number(mechanical.get("reference_layer1_deformation_nm"),
                                 "layer1_cavity_mechanics.reference_layer1_deformation_nm")
    detuning_reference = finite_number(mechanical.get("cavity_detuning_at_reference_rad_per_s"),
                                       "layer1_cavity_mechanics.cavity_detuning_at_reference_rad_per_s")
    sensitivity = finite_number(mechanical.get("cavity_detuning_sensitivity_rad_per_s_per_nm"),
                                "layer1_cavity_mechanics.cavity_detuning_sensitivity_rad_per_s_per_nm")
    require_text(mechanical.get("sensitivity_source"), "layer1_cavity_mechanics.sensitivity_source")
    cavity_detunings = detuning_reference + sensitivity * (q1 - q1_reference)

    cavity = config.get("cavity_qed") or {}
    rates = cavity.get("rates_rad_per_s") or {}
    required_rates = (
        "cavity_external_energy_decay_rate_kappa_ex",
        "cavity_internal_energy_decay_rate_kappa_i",
        "emitter_cavity_coupling_g",
        "emitter_population_decay_rate_gamma",
        "emitter_pure_dephasing_rate_gamma_phi",
    )
    rate_values = {key: finite_number(rates.get(key), f"cavity_qed.rates_rad_per_s.{key}")
                   for key in required_rates}
    if rate_values["cavity_external_energy_decay_rate_kappa_ex"] <= 0:
        raise LayerMotionReflectionInputError("External cavity decay rate must be positive.")
    if rate_values["cavity_internal_energy_decay_rate_kappa_i"] < 0:
        raise LayerMotionReflectionInputError("Internal cavity decay rate must be nonnegative.")
    if rate_values["emitter_cavity_coupling_g"] < 0:
        raise LayerMotionReflectionInputError("Emitter-cavity coupling must be nonnegative.")
    if rate_values["emitter_population_decay_rate_gamma"] <= 0:
        raise LayerMotionReflectionInputError("Emitter population decay rate must be positive.")
    if rate_values["emitter_pure_dephasing_rate_gamma_phi"] < 0:
        raise LayerMotionReflectionInputError("Emitter pure-dephasing rate must be nonnegative.")

    selectivity = cavity.get("spin_selectivity") or {}
    spin0 = selectivity.get("spin_0_transition_coupled")
    spin1 = selectivity.get("spin_1_transition_coupled")
    if not isinstance(spin0, bool) or not isinstance(spin1, bool) or spin0 == spin1:
        raise LayerMotionReflectionInputError(
            "spin_0_transition_coupled and spin_1_transition_coupled must be different boolean values."
        )
    require_text(selectivity.get("selection_rule_source"), "cavity_qed.spin_selectivity.selection_rule_source")
    emitter_detuning = finite_number(cavity.get("emitter_detuning_rad_per_s"),
                                     "cavity_qed.emitter_detuning_rad_per_s")
    return {
        "wavelength_nm": wavelength,
        "temperature_K": temperature,
        "q2": q2,
        "q1": q1,
        "gain": gain,
        "offset": offset,
        "q1_reference": q1_reference,
        "cavity_detunings": cavity_detunings,
        "emitter_detuning": emitter_detuning,
        "rates": rate_values,
        "spin_selectivity": {"spin_0": spin0, "spin_1": spin1},
        "provenance": provenance,
    }


def simulate(config: dict[str, Any], shared: dict[str, Any]) -> dict[str, Any]:
    validated = validate_config(config, shared)
    rates = validated["rates"]
    outputs: list[dict[str, Any]] = []
    for index, (q2, q1, delta_c) in enumerate(zip(
        validated["q2"], validated["q1"], validated["cavity_detunings"]
    )):
        branches: dict[str, Any] = {}
        amplitudes: dict[str, complex] = {}
        for label in ("spin_0", "spin_1"):
            amplitude = reflection_coefficient(
                rates["cavity_external_energy_decay_rate_kappa_ex"],
                rates["cavity_internal_energy_decay_rate_kappa_i"],
                rates["emitter_cavity_coupling_g"],
                rates["emitter_population_decay_rate_gamma"],
                rates["emitter_pure_dephasing_rate_gamma_phi"],
                float(delta_c),
                validated["emitter_detuning"],
                validated["spin_selectivity"][label],
            )
            probability = float(abs(amplitude) ** 2)
            if probability > 1.0 + 1e-8:
                raise LayerMotionReflectionInputError(
                    f"{label} reflection probability exceeds one at control slot {index}; "
                    "the supplied rates, detunings or model assumptions are not passive/consistent."
                )
            amplitudes[label] = amplitude
            branches[label] = {
                "transition_coupled": validated["spin_selectivity"][label],
                "reflection_amplitude_real_imag": [float(amplitude.real), float(amplitude.imag)],
                "reflection_probability": probability,
                "reflection_phase_rad": float(np.angle(amplitude)),
                "unreflected_fraction": float(max(0.0, 1.0 - probability)),
            }
        r0, r1 = amplitudes["spin_0"], amplitudes["spin_1"]
        outputs.append({
            "control_slot": index,
            "layer2_structural_coordinate_nm": float(q2),
            "mapped_layer1_deformation_nm": float(q1),
            "layer1_cavity_detuning_rad_per_s": float(delta_c),
            "spin_branches": branches,
            "spin_conditioned_complex_amplitude_contrast": float(abs(r0 - r1)),
            "spin_conditioned_relative_phase_contrast_rad": float(np.angle(r0 * np.conjugate(r1))),
            "single_spin_reflection_operator_real_imag": [
                [[float(r0.real), float(r0.imag)], [0.0, 0.0]],
                [[0.0, 0.0], [float(r1.real), float(r1.imag)]],
            ],
        })

    return {
        "status": "LAYER2_MOTION_TO_LAYER1_CAVITY_REFLECTION_COMPLETED",
        "model_scope": (
            "Quasi-static affine displacement transfer plus a linear weak-excitation single-sided "
            "SnV-cavity input-output response at each Layer 1 deformation point."
        ),
        "operating_point": {
            "wavelength_nm": validated["wavelength_nm"],
            "temperature_K": validated["temperature_K"],
        },
        "control_chain": {
            "layer2_structural_coordinate_positions_nm": validated["q2"].tolist(),
            "interlayer_transfer_gain": validated["gain"],
            "interlayer_transfer_offset_nm": validated["offset"],
            "mapped_layer1_deformation_positions_nm": validated["q1"].tolist(),
            "reference_layer1_deformation_nm": validated["q1_reference"],
            "reference_cavity_detuning_rad_per_s": float(config["layer1_cavity_mechanics"]["cavity_detuning_at_reference_rad_per_s"]),
            "cavity_detuning_sensitivity_rad_per_s_per_nm": float(config["layer1_cavity_mechanics"]["cavity_detuning_sensitivity_rad_per_s_per_nm"]),
        },
        "cavity_qed": {
            "rates_rad_per_s": validated["rates"],
            "emitter_detuning_rad_per_s": validated["emitter_detuning"],
            "spin_selectivity": validated["spin_selectivity"],
            "cooperativity": (
                4 * rates["emitter_cavity_coupling_g"] ** 2 /
                ((rates["cavity_external_energy_decay_rate_kappa_ex"] +
                  rates["cavity_internal_energy_decay_rate_kappa_i"]) *
                 rates["emitter_population_decay_rate_gamma"])
            ),
        },
        "provenance": validated["provenance"],
        "responses": outputs,
        "limitations": [
            "The transfer from Layer 2 to Layer 1 is a reviewed static gain/offset and the cavity-frequency response is a local linear sensitivity; no mechanical dynamics, hysteresis or nonlinear mode coupling is solved.",
            "The sensitivity must come from an independently validated mechanical/optomechanical calculation or measurement for the actual device and operating point.",
            "The cavity response is a one-port, one-effective-transition, weak-excitation model. It does not derive SnV selection rules.",
            "The 2x2 output is a single-spin cavity-reflection component response, not a 4x4 two-spin logical gate. A photon-routing, two-node interaction, accepted detector-outcome and feed-forward model is still required to derive the logical two-qubit Kraus operators.",
            "The result is a simulation from supplied inputs, not a measured TRIFLECT response."
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shared-config", type=Path, default=DEFAULT_SHARED)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    config_raw = args.config.read_bytes()
    shared_raw = args.shared_config.read_bytes()
    config = json.loads(config_raw.decode("utf-8"))
    shared = json.loads(shared_raw.decode("utf-8"))
    try:
        report = simulate(config, shared)
    except (LayerMotionReflectionInputError, KeyError, TypeError, ValueError, np.linalg.LinAlgError) as exc:
        if args.expect_blocked:
            print(f"PASS: incomplete Layer 2/Layer 1 cavity-reflection inputs are blocked: {exc}")
            return 0
        raise SystemExit(f"Layer 2 motion / Layer 1 cavity reflection analysis blocked: {exc}") from exc
    if args.expect_blocked:
        raise SystemExit("Expected the Layer 2 motion / Layer 1 cavity-reflection template to remain blocked.")
    report["configuration_sha256"] = hashlib.sha256(config_raw).hexdigest()
    report["shared_configuration_sha256"] = hashlib.sha256(shared_raw).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "output": str(args.output),
                      "control_chain": report["control_chain"], "responses": report["responses"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

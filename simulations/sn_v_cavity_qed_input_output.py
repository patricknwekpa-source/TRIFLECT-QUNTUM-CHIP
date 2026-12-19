#!/usr/bin/env python3
"""Single-sided SnV-cavity input-output reflection model.

For a weak coherent probe and one optical emitter transition:
  r(Delta_c, Delta_a) = 1 - kappa_ex /
      [kappa/2 - i*Delta_c + g^2/(gamma_perp - i*Delta_a)]
where kappa = kappa_ex + kappa_i and
gamma_perp = gamma_population/2 + gamma_pure_dephasing.

This is a linear, one-port, weak-excitation model. It requires reviewed,
sample-specific rates and selection rules. It is not a multi-level SnV model.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SHARED = ROOT / "config" / "design_assumptions.json"
DEFAULT_CONFIG = ROOT / "config" / "sn_v_cavity_qed_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "sn_v_cavity_qed" / "summary.json"


class CavityQEDInputError(ValueError):
    """Raised when reviewed cavity-QED inputs are incomplete or invalid."""


def validate_config(config: dict[str, Any]) -> None:
    if config.get("status") != "REVIEWED_CAVITY_QED_INPUT":
        raise CavityQEDInputError("status must be REVIEWED_CAVITY_QED_INPUT.")
    if config.get("model_authorized") is not True:
        raise CavityQEDInputError("model_authorized must be true after model review.")
    review = config.get("review") or {}
    for key in ("model_reviewed", "parameter_provenance_reviewed", "selection_rules_reviewed"):
        if review.get(key) is not True:
            raise CavityQEDInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise CavityQEDInputError(f"review.{key} is required.")

    rates = config.get("rates_rad_per_s") or {}
    required_rates = (
        "cavity_external_energy_decay_rate_kappa_ex",
        "cavity_internal_energy_decay_rate_kappa_i",
        "emitter_cavity_coupling_g",
        "emitter_population_decay_rate_gamma",
        "emitter_pure_dephasing_rate_gamma_phi",
    )
    for key in required_rates:
        value = rates.get(key)
        if value is None or not math.isfinite(float(value)):
            raise CavityQEDInputError(f"rates_rad_per_s.{key} must be finite and supplied.")
    if float(rates["cavity_external_energy_decay_rate_kappa_ex"]) <= 0:
        raise CavityQEDInputError("External cavity energy-decay rate must be positive.")
    if float(rates["cavity_internal_energy_decay_rate_kappa_i"]) < 0:
        raise CavityQEDInputError("Internal cavity energy-decay rate must be nonnegative.")
    if float(rates["emitter_cavity_coupling_g"]) < 0:
        raise CavityQEDInputError("Emitter-cavity coupling g must be nonnegative.")
    if float(rates["emitter_population_decay_rate_gamma"]) <= 0:
        raise CavityQEDInputError("Emitter population decay rate must be positive.")
    if float(rates["emitter_pure_dephasing_rate_gamma_phi"]) < 0:
        raise CavityQEDInputError("Emitter pure-dephasing rate must be nonnegative.")

    selectivity = config.get("spin_selectivity") or {}
    s0 = selectivity.get("spin_0_transition_coupled")
    s1 = selectivity.get("spin_1_transition_coupled")
    if not isinstance(s0, bool) or not isinstance(s1, bool):
        raise CavityQEDInputError("Both spin-branch coupling flags must be boolean.")
    if s0 == s1:
        raise CavityQEDInputError("The two spin branches must have different coupling flags to model spin-selective reflection.")
    if not selectivity.get("selection_rule_source"):
        raise CavityQEDInputError("spin_selectivity.selection_rule_source is required.")

    cases = config.get("detuning_cases")
    if not isinstance(cases, list) or not cases:
        raise CavityQEDInputError("detuning_cases must be a non-empty list.")
    for i, case in enumerate(cases):
        if not isinstance(case, dict):
            raise CavityQEDInputError(f"detuning_cases[{i}] must be an object.")
        for key in ("cavity_detuning_rad_per_s", "emitter_detuning_rad_per_s"):
            value = case.get(key)
            if value is None or not math.isfinite(float(value)):
                raise CavityQEDInputError(f"detuning_cases[{i}].{key} must be finite and supplied.")

    provenance = config.get("provenance") or {}
    for key in (
        "cavity_external_loss_source", "cavity_internal_loss_source",
        "emitter_coupling_source_or_fit", "emitter_decay_source",
        "emitter_dephasing_source", "sample_or_device_id",
    ):
        if not provenance.get(key):
            raise CavityQEDInputError(f"provenance.{key} is required.")


def reflection_coefficient(
    kappa_external: float,
    kappa_internal: float,
    coupling_g: float,
    gamma_population: float,
    gamma_pure_dephasing: float,
    cavity_detuning: float,
    emitter_detuning: float,
    emitter_coupled: bool,
) -> complex:
    kappa_total = kappa_external + kappa_internal
    gamma_perp = gamma_population / 2.0 + gamma_pure_dephasing
    denominator = kappa_total / 2.0 - 1j * cavity_detuning
    if emitter_coupled:
        denominator += coupling_g ** 2 / (gamma_perp - 1j * emitter_detuning)
    if abs(denominator) <= 1e-30:
        raise CavityQEDInputError("Input-output denominator is singular for the supplied rates/detunings.")
    return 1.0 - kappa_external / denominator


def simulate(config: dict[str, Any], wavelength_nm: float) -> dict[str, Any]:
    validate_config(config)
    rates = config["rates_rad_per_s"]
    selectivity = config["spin_selectivity"]
    kex = float(rates["cavity_external_energy_decay_rate_kappa_ex"])
    ki = float(rates["cavity_internal_energy_decay_rate_kappa_i"])
    g = float(rates["emitter_cavity_coupling_g"])
    gamma = float(rates["emitter_population_decay_rate_gamma"])
    gamma_phi = float(rates["emitter_pure_dephasing_rate_gamma_phi"])
    kappa = kex + ki
    gamma_perp = gamma / 2 + gamma_phi
    cooperativity = 4 * g ** 2 / (kappa * gamma) if gamma > 0 else None

    outputs = []
    for case in config["detuning_cases"]:
        dc = float(case["cavity_detuning_rad_per_s"])
        da = float(case["emitter_detuning_rad_per_s"])
        branches = {}
        for label, coupled in (
            ("spin_0", bool(selectivity["spin_0_transition_coupled"])),
            ("spin_1", bool(selectivity["spin_1_transition_coupled"])),
        ):
            coefficient = reflection_coefficient(kex, ki, g, gamma, gamma_phi, dc, da, coupled)
            branches[label] = {
                "transition_coupled": coupled,
                "reflection_amplitude_real_imag": [float(coefficient.real), float(coefficient.imag)],
                "reflection_probability": float(abs(coefficient) ** 2),
                "reflection_phase_rad": float(np.angle(coefficient)),
                "unreflected_fraction": float(max(0.0, 1.0 - abs(coefficient) ** 2)),
            }
        r0 = complex(*branches["spin_0"]["reflection_amplitude_real_imag"])
        r1 = complex(*branches["spin_1"]["reflection_amplitude_real_imag"])
        outputs.append({
            "cavity_detuning_rad_per_s": dc,
            "emitter_detuning_rad_per_s": da,
            "branches": branches,
            "complex_reflection_amplitude_contrast": float(abs(r0 - r1)),
            "reflection_probability_contrast": float(
                abs(branches["spin_0"]["reflection_probability"] -
                    branches["spin_1"]["reflection_probability"])
            ),
            "relative_phase_contrast_rad": float(np.angle(r0 * np.conjugate(r1))),
        })

    return {
        "status": "SINGLE_SIDED_CAVITY_QED_INPUT_OUTPUT_COMPLETED",
        "wavelength_reference_nm": wavelength_nm,
        "model_scope": config["model_scope"],
        "linewidth_convention": {
            "kappa": "total cavity energy-decay rate kappa_ex + kappa_i",
            "gamma": "emitter excited-state population-decay rate",
            "gamma_perp": "optical dipole coherence half-width gamma/2 + gamma_phi",
            "cooperativity": "C = 4*g^2/(kappa*gamma), with gamma_phi treated separately in the reflection denominator",
        },
        "derived": {
            "cavity_total_energy_decay_rate_rad_per_s": kappa,
            "emitter_coherence_half_width_rad_per_s": gamma_perp,
            "single_emitter_cooperativity_C": cooperativity,
        },
        "input_parameter_provenance": config["provenance"],
        "detuning_responses": outputs,
        "limitations": [
            "Single-sided one-port cavity, linear weak-excitation regime and one effective emitter transition.",
            "Spin selectivity is represented by user-supplied transition-coupled flags; the model does not derive SnV selection rules.",
            "No multi-level spin dynamics, optical pulse propagation, spectral diffusion, phonon sidebands, detector model or quantum trajectories.",
            "Unreflected power includes all unobserved channels and must not be interpreted as absorption alone.",
            "A passing calculation is a model result, not measured TRIFLECT performance.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shared-config", type=Path, default=DEFAULT_SHARED)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()

    raw = args.config.read_bytes()
    shared_raw = args.shared_config.read_bytes()
    config = json.loads(raw.decode("utf-8"))
    shared = json.loads(shared_raw.decode("utf-8"))
    digest = hashlib.sha256(raw).hexdigest()
    shared_digest = hashlib.sha256(shared_raw).hexdigest()
    try:
        report = simulate(config, float(shared["wavelength_nm"]))
    except (CavityQEDInputError, TypeError, KeyError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_CAVITY_QED_TEMPLATE",
                "configuration_sha256": digest,
                "simulation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_CAVITY_QED_INPUT",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the cavity-QED template to be blocked.")
    report["configuration_sha256"] = digest
    report["shared_configuration_sha256"] = shared_digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

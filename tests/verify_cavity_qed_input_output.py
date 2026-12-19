#!/usr/bin/env python3
"""Synthetic one-port cavity-QED algebra checks; not SnV device data."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.sn_v_cavity_qed_input_output import (  # noqa: E402
    reflection_coefficient,
    simulate,
)


def main() -> int:
    # Synthetic rates in rad/s: kappa_ex=10, kappa_i=0, g=3,
    # gamma_population=1, gamma_phi=0, all exactly on resonance.
    dark = reflection_coefficient(10.0, 0.0, 3.0, 1.0, 0.0, 0.0, 0.0, False)
    bright = reflection_coefficient(10.0, 0.0, 3.0, 1.0, 0.0, 0.0, 0.0, True)
    assert abs(dark - (-1.0 + 0j)) < 1e-12
    assert abs(bright - (1.0 - 10.0 / 23.0)) < 1e-12
    assert abs(dark) ** 2 <= 1.0 + 1e-12
    assert abs(bright) ** 2 <= 1.0 + 1e-12

    config = {
        "status": "REVIEWED_CAVITY_QED_INPUT",
        "model_authorized": True,
        "model_scope": "synthetic one-port unit test",
        "rates_rad_per_s": {
            "cavity_external_energy_decay_rate_kappa_ex": 10.0,
            "cavity_internal_energy_decay_rate_kappa_i": 0.0,
            "emitter_cavity_coupling_g": 3.0,
            "emitter_population_decay_rate_gamma": 1.0,
            "emitter_pure_dephasing_rate_gamma_phi": 0.0
        },
        "spin_selectivity": {
            "spin_0_transition_coupled": True,
            "spin_1_transition_coupled": False,
            "selection_rule_source": "synthetic algebra test"
        },
        "detuning_cases": [{
            "cavity_detuning_rad_per_s": 0.0,
            "emitter_detuning_rad_per_s": 0.0
        }],
        "provenance": {
            "cavity_external_loss_source": "synthetic",
            "cavity_internal_loss_source": "synthetic",
            "emitter_coupling_source_or_fit": "synthetic",
            "emitter_decay_source": "synthetic",
            "emitter_dephasing_source": "synthetic",
            "sample_or_device_id": "synthetic-only"
        },
        "review": {
            "model_reviewed": True,
            "parameter_provenance_reviewed": True,
            "selection_rules_reviewed": True,
            "reviewer_role": "synthetic unit test",
            "review_date": "2026-12-19",
            "review_record": "No physical system is represented."
        }
    }
    report = simulate(config, 619.0)
    assert abs(report["derived"]["single_emitter_cooperativity_C"] - 3.6) < 1e-12
    row = report["detuning_responses"][0]
    assert row["complex_reflection_amplitude_contrast"] > 0
    assert row["reflection_probability_contrast"] > 0

    # g=0 removes spin selectivity from an otherwise unchanged one-port cavity.
    config["rates_rad_per_s"]["emitter_cavity_coupling_g"] = 0.0
    no_coupling = simulate(config, 619.0)
    same = no_coupling["detuning_responses"][0]["complex_reflection_amplitude_contrast"]
    assert same < 1e-12
    print("PASS: synthetic one-port reflection, cooperativity and spin-contrast benchmarks.")
    print("Synthetic rates are algebraic test values, not SnV parameters or device predictions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

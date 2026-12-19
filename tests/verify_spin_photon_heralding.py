#!/usr/bin/env python3
"""Synthetic mathematical checks for the generic two-node density-matrix engine."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.spin_photon_heralding import run_protocol  # noqa: E402


def encoded(matrix: np.ndarray) -> list:
    return np.stack((matrix.real, matrix.imag), axis=-1).tolist()


def main() -> int:
    phi_plus = np.array([1, 0, 0, 1], dtype=complex) / np.sqrt(2)
    psi_plus = np.array([0, 1, 1, 0], dtype=complex) / np.sqrt(2)
    bell_states = [
        phi_plus,
        np.array([1, 0, 0, -1], dtype=complex) / np.sqrt(2),
        psi_plus,
        np.array([0, 1, -1, 0], dtype=complex) / np.sqrt(2),
    ]
    effects = [np.outer(state, state.conj()) for state in bell_states]
    pair_state = np.outer(phi_plus, phi_plus.conj())
    identity = np.eye(4, dtype=complex)
    target = psi_plus
    config = {
        "status": "REVIEWED_PROTOCOL_SIMULATION_INPUT",
        "model_authorized": True,
        "node_a_spin_photon_density_matrix": encoded(pair_state),
        "node_b_spin_photon_density_matrix": encoded(pair_state),
        "photon_optical_unitary_4x4": encoded(identity),
        "detector_outcomes": {
            "phi_plus": {
                "effect_4x4": encoded(effects[0]),
                "accepted": False,
                "spin_correction_4x4": encoded(identity),
            },
            "phi_minus": {
                "effect_4x4": encoded(effects[1]),
                "accepted": False,
                "spin_correction_4x4": encoded(identity),
            },
            "psi_plus": {
                "effect_4x4": encoded(effects[2]),
                "accepted": True,
                "spin_correction_4x4": encoded(identity),
            },
            "psi_minus": {
                "effect_4x4": encoded(effects[3]),
                "accepted": False,
                "spin_correction_4x4": encoded(identity),
            },
        },
        "target_bell_state_vector": encoded(target),
        "noise": {
            "single_spin_depolarizing_probability_per_node": 0.0,
            "false_herald_probability_given_accepted": 0.0,
            "false_herald_spin_density_matrix": None,
        },
        "review": {
            "protocol_reviewed": True,
            "physics_reviewed": True,
            "reviewer_role": "synthetic mathematical unit test",
            "review_date": "2026-12-19",
            "review_record": "Not a physical protocol; four Bell projectors test the linear algebra.",
        },
    }
    result = run_protocol(config)
    assert abs(result["success_probability_per_attempt"] - 0.25) < 1e-10
    assert abs(result["aggregate"]["bell_state_fidelity"] - 1.0) < 1e-10
    assert abs(result["aggregate"]["concurrence"] - 1.0) < 1e-10
    assert abs(result["aggregate"]["negativity"] - 0.5) < 1e-10
    assert abs(result["aggregate"]["trace"] - 1.0) < 1e-10
    print("PASS: ideal synthetic Bell-measurement benchmark gives p=1/4 and a unit-fidelity Bell pair.")
    print("This is an algebraic unit test only; it does not represent the TRIFLECT optical protocol.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Synthetic gate-fidelity benchmarks; no TRIFLECT device data are used."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.quantum_gate_fidelity import analyse_channel, summarize  # noqa: E402


def encode(matrix: np.ndarray) -> list:
    return np.stack((matrix.real, matrix.imag), axis=-1).tolist()


def make_reviewed_config(target: np.ndarray, kraus: list[np.ndarray], leakage: float = 0.0) -> dict:
    d = target.shape[0]
    return {
        "status": "REVIEWED_GATE_CHARACTERIZATION_INPUT",
        "model_authorized": True,
        "gate_name": "synthetic identity benchmark",
        "computational_dimension": d,
        "target_unitary": encode(target),
        "kraus_operators": [encode(k) for k in kraus],
        "leakage_probability": leakage,
        "state_sampling": {"haar_state_count": 1200, "random_seed": 619},
        "uncertainty_ensemble": None,
        "provenance": {
            "process_tomography_or_model_source": "synthetic unit test",
            "calibration_record": "synthetic only",
            "sample_or_device_id": "none - synthetic",
            "operating_point": "algebraic benchmark",
        },
        "review": {
            "channel_reviewed": True,
            "target_gate_reviewed": True,
            "leakage_model_reviewed": True,
            "reviewer_role": "synthetic unit test",
            "review_date": "2026-12-19",
            "review_record": "Synthetic mathematical benchmark; not actual device performance.",
        },
    }


def main() -> int:
    identity = np.eye(2, dtype=complex)
    identity_metrics = analyse_channel(identity, [identity], 0.0, 100, 7)
    # Two-qubit CNOT process also has unit process and average gate fidelity.
    cnot = np.array([
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1],
        [0, 0, 1, 0],
    ], dtype=complex)
    cnot_metrics = analyse_channel(cnot, [cnot], 0.0, 100, 9)
    assert abs(cnot_metrics["process_fidelity_normalized_choi"] - 1.0) < 1e-12
    assert abs(cnot_metrics["average_gate_fidelity"] - 1.0) < 1e-12
    assert abs(identity_metrics["process_fidelity_normalized_choi"] - 1.0) < 1e-12
    assert abs(identity_metrics["average_gate_fidelity"] - 1.0) < 1e-12
    assert abs(identity_metrics["haar_state_fidelity_sampling"]["mean"] - 1.0) < 1e-12

    # Qubit amplitude damping: F_process = (1 + sqrt(1-gamma))^2 / 4.
    gamma = 0.2
    k0 = np.array([[1, 0], [0, np.sqrt(1 - gamma)]], dtype=complex)
    k1 = np.array([[0, np.sqrt(gamma)], [0, 0]], dtype=complex)
    metrics = analyse_channel(identity, [k0, k1], 0.0, 200, 11)
    expected_process = (1 + np.sqrt(1 - gamma)) ** 2 / 4
    expected_average = (2 * expected_process + 1) / 3
    assert abs(metrics["process_fidelity_normalized_choi"] - expected_process) < 1e-12
    assert abs(metrics["average_gate_fidelity"] - expected_average) < 1e-12
    assert metrics["haar_state_fidelity_sampling"]["fifth_percentile"] <= metrics["haar_state_fidelity_sampling"]["mean"]

    config = make_reviewed_config(identity, [identity], leakage=0.03)
    report = summarize(config)
    assert abs(report["metrics"]["leakage_adjusted_average_gate_fidelity"] - 0.97) < 1e-12

    # Explicit ensemble: ideal and a synthetic amplitude-damping instance.
    config["uncertainty_ensemble"] = [
        {"kraus_operators": [encode(identity)], "leakage_probability": 0.0},
        {"kraus_operators": [encode(k0), encode(k1)], "leakage_probability": 0.03},
    ]
    ensemble = summarize(config)["uncertainty_ensemble"]
    assert ensemble["sample_count"] == 2
    assert ensemble["average_gate_fidelity_fifth_percentile"] <= ensemble["average_gate_fidelity_mean"]

    print("PASS: identity, amplitude damping, leakage adjustment and uncertainty ensemble.")
    print("All matrices and rates in this test are synthetic; no TRIFLECT gate fidelity is claimed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Synthetic mathematical checks for gate realism, scale and yield screening."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.gate_realism_scaling import (  # noqa: E402
    GateRealismInputError,
    analyse_gate,
    analyse_network_scenario,
    summarize,
)


def encode(matrix: np.ndarray) -> list:
    return np.stack((matrix.real, matrix.imag), axis=-1).tolist()


def gate_fixture() -> dict:
    cnot = np.array([
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 0, 1],
        [0, 0, 1, 0],
    ], dtype=complex)
    return {
        "computational_dimension": 4,
        "target_unitary": encode(cnot),
        "gate_duration_s": 60e-9,
        "T1_s": [80e-6, 90e-6],
        "T2_s": [50e-6, 55e-6],
        "control_overrotation_rad": [0.004, -0.003],
        "control_detuning_hz": [0.0, 0.0],
        "control_error_axis": ["x", "y"],
        "active_spectators_per_qubit": 2,
        "crosstalk_phase_flip_probability_per_spectator": 3e-4,
        "leakage_probability": 0.002,
    }


def make_network(count: int) -> dict:
    frequencies = [5.0e9 + index * 30.0e6 for index in range(count)]
    edges = [[index, index + 1] for index in range(count - 1)]
    return {
        "qubit_count": count,
        "qubit_frequencies_hz": frequencies,
        "coupling_edges": edges,
        "control_channels_required": count,
        "control_channels_available": count,
        "max_coupler_degree_allowed": 4,
    }


def reviewed_config() -> dict:
    gate = gate_fixture()
    return {
        "status": "REVIEWED_GATE_REALISM_INPUT",
        "model_authorized": True,
        "gate_name": "synthetic CNOT benchmark",
        "gate": gate,
        "minimum_frequency_separation_hz": 10.0e6,
        "network_scenarios": [make_network(10), make_network(50), make_network(100)],
        "fabrication_yield": {
            "sample_count": 30,
            "random_seed": 619,
            "minimum_average_gate_fidelity": 0.98,
            "parameters": [
                {
                    "name": "synthetic_lithographic_drift",
                    "unit": "nm",
                    "distribution": "uniform",
                    "lower": -1.0,
                    "upper": 1.0,
                    "sensitivity_source": "synthetic unit-test coefficient only",
                    "sensitivities": {
                        "control_overrotation_rad_per_unit": 2e-4
                    },
                }
            ],
        },
        "provenance": {
            "device_or_sample_id": "synthetic only",
            "gate_model_source": "synthetic unit-test CNOT",
            "calibration_record": "not a device calibration",
            "geometry_or_process_source": "synthetic network graph",
            "operating_point": "algebraic benchmark",
        },
        "review": {
            "noise_model_reviewed": True,
            "network_topology_reviewed": True,
            "fabrication_sensitivity_reviewed": True,
            "provenance_reviewed": True,
            "reviewer_role": "synthetic unit test",
            "review_date": "2026-12-19",
            "review_record": "Synthetic only; not TRIFLECT characterization.",
        },
    }


def main() -> int:
    gate = gate_fixture()
    metrics = analyse_gate(gate)
    assert 0.0 < metrics["leakage_adjusted_average_gate_fidelity"] < 1.0
    assert metrics["coherence_time_ratios"]["worst_gate_time_over_T1"] > 0.0
    assert metrics["coherence_time_ratios"]["worst_gate_time_over_T2"] > 0.0
    assert metrics["noise_model"]["crosstalk_active_spectators_per_qubit"] == 2
    expected_xt = 0.5 * (1.0 - (1.0 - 2.0 * 3e-4) ** 2)
    assert abs(metrics["noise_model"]["crosstalk_effective_phase_flip_probability"] - expected_xt) < 1e-15
    assert metrics["error_budget"]["sum_check_absolute_error"] < 1e-12
    assert abs(
        sum(metrics["error_budget"]["contributions_fraction"].values())
        - metrics["leakage_adjusted_gate_error"]
    ) < 1e-12

    # Slower gates accumulate more T1/T2 error when all other inputs are held fixed.
    slower = copy.deepcopy(gate)
    slower["gate_duration_s"] *= 5.0
    slower["control_overrotation_rad"] = [0.0, 0.0]
    slow_metrics = analyse_gate(slower)
    faster = copy.deepcopy(slower)
    faster["gate_duration_s"] /= 5.0
    fast_metrics = analyse_gate(faster)
    assert slow_metrics["leakage_adjusted_average_gate_fidelity"] < fast_metrics[
        "leakage_adjusted_average_gate_fidelity"
    ]

    # A physically inconsistent T2 input is rejected.
    invalid = copy.deepcopy(gate)
    invalid["T2_s"][0] = 3.0 * invalid["T1_s"][0]
    try:
        analyse_gate(invalid)
    except GateRealismInputError:
        pass
    else:
        raise AssertionError("T2 > 2*T1 was not rejected.")

    # Frequency crowding, degree and connectivity are independently evaluated.
    crowded = make_network(10)
    crowded["qubit_frequencies_hz"][1] = crowded["qubit_frequencies_hz"][0] + 1.0e6
    network = analyse_network_scenario(crowded, gate, 10.0e6)
    assert network["frequency_crowded_edge_count"] == 1
    assert network["network_connectivity_pass"] is True
    assert network["frequency_crowding_pass"] is False
    assert network["maximum_graph_degree"] == 2

    # The full synthetic config exercises 10/50/100 scaling and Monte Carlo yield.
    report = summarize(reviewed_config())
    assert [row["qubit_count"] for row in report["network_scaling_analysis"]] == [10, 50, 100]
    assert len(report["fabrication_yield_analysis"]) == 3
    assert all(0.0 <= row["fidelity_yield_fraction"] <= 1.0
               for row in report["fabrication_yield_analysis"])
    assert all(row["sample_count"] == 30 for row in report["fabrication_yield_analysis"])

    # Error budget is evaluated for every scale with its own worst graph degree.
    assert all(
        row["worst_degree_gate_error_budget"]["sum_check_absolute_error"] < 1e-12
        for row in report["network_scaling_analysis"]
    )

    print("PASS: T1/T2 decoherence, gate-time exposure, control distortion, crosstalk, leakage,")
    print("      Shapley error budget, frequency crowding, 10/50/100 scaling and Monte Carlo yield.")
    print("Synthetic test fixtures are not TRIFLECT device or foundry data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

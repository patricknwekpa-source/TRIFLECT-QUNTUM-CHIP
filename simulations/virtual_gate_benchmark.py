#!/usr/bin/env python3
"""Generate a reproducible, explicitly illustrative virtual gate-fidelity benchmark."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
from typing import Any
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.gate_realism_scaling import analyse_gate, analyse_network_scenario  # noqa: E402
DEFAULT_CONFIG = ROOT / "config" / "virtual_gate_benchmark_assumptions.json"
DEFAULT_OUTPUT = ROOT / "results" / "virtual_gate_benchmark" / "summary.json"

CNOT = np.array([
    [1, 0, 0, 0],
    [0, 1, 0, 0],
    [0, 0, 0, 1],
    [0, 0, 1, 0],
], dtype=complex)


def apply_multipliers(base: dict[str, Any], factors: dict[str, float]) -> dict[str, Any]:
    gate = copy.deepcopy(base)
    gate["target_unitary"] = CNOT.real.tolist()
    gate["gate_duration_s"] *= float(factors["gate_duration"])
    gate["T1_s"] = [value * float(factors["T1"]) for value in gate["T1_s"]]
    gate["T2_s"] = [value * float(factors["T2"]) for value in gate["T2_s"]]
    gate["control_overrotation_rad"] = [
        value * float(factors["control_overrotation"])
        for value in gate["control_overrotation_rad"]
    ]
    gate["control_detuning_hz"] = [
        value * float(factors["detuning"])
        for value in gate["control_detuning_hz"]
    ]
    gate["crosstalk_phase_flip_probability_per_spectator"] *= float(
        factors["crosstalk_probability"]
    )
    gate["leakage_probability"] *= float(factors["leakage_probability"])
    if not 0.0 <= gate["leakage_probability"] <= 1.0:
        raise ValueError("Scenario leakage probability is outside [0,1].")
    if not 0.0 <= gate["crosstalk_phase_flip_probability_per_spectator"] <= 1.0:
        raise ValueError("Scenario crosstalk probability is outside [0,1].")
    return gate


def network_fixture(count: int, spec: dict[str, Any]) -> dict[str, Any]:
    base_frequency = float(spec["frequency_base_hz"])
    spacing = float(spec["frequency_spacing_hz"])
    edges = [[index, index + 1] for index in range(count - 1)]
    return {
        "qubit_count": count,
        "qubit_frequencies_hz": [base_frequency + index * spacing for index in range(count)],
        "coupling_edges": edges,
        "control_channels_required": count * int(spec["control_channels_per_qubit"]),
        "control_channels_available": count * int(spec["control_channels_per_qubit"]),
        "max_coupler_degree_allowed": int(spec["max_coupler_degree_allowed"]),
    }


def build_report(config: dict[str, Any], config_sha256: str) -> dict[str, Any]:
    if config.get("benchmark_status") != "ILLUSTRATIVE_VIRTUAL_ONLY":
        raise ValueError("Only ILLUSTRATIVE_VIRTUAL_ONLY is accepted by this runner.")
    if config.get("not_measured_device_data") is not True:
        raise ValueError("not_measured_device_data must be true.")
    if config.get("not_foundry_process_data") is not True:
        raise ValueError("not_foundry_process_data must be true.")
    if not config.get("assumption_basis"):
        raise ValueError("assumption_basis is required.")

    base_gate = config["gate"]
    profile_specs = config["scenario_multipliers"]
    profiles = {}
    for name in ("favourable", "nominal_illustration", "stress"):
        if name not in profile_specs:
            raise ValueError(f"Missing scenario profile {name}.")
        varied_gate = apply_multipliers(base_gate, profile_specs[name])
        metrics = analyse_gate(varied_gate)
        fidelity = float(metrics["leakage_adjusted_average_gate_fidelity"])
        profiles[name] = {
            "gate_parameters": varied_gate,
            "metrics": metrics,
            "average_gate_fidelity_percent": 100.0 * metrics["average_gate_fidelity_computational"],
            "leakage_adjusted_average_gate_fidelity_percent": 100.0 * fidelity,
            "leakage_adjusted_gate_error_percent": 100.0 * (1.0 - fidelity),
        }

    threshold = float(config["comparison"]["illustrative_average_gate_fidelity_threshold"])
    nominal_fidelity = profiles["nominal_illustration"]["metrics"]["leakage_adjusted_average_gate_fidelity"]
    comparison = {
        "threshold": threshold,
        "threshold_percent": 100.0 * threshold,
        "threshold_label": config["comparison"]["threshold_label"],
        "nominal_leakage_adjusted_fidelity_to_threshold_ratio": nominal_fidelity / threshold,
        "nominal_margin_percentage_points": 100.0 * (nominal_fidelity - threshold),
        "nominal_passes_illustrative_threshold": nominal_fidelity >= threshold,
    }

    network_spec = config["virtual_network"]
    network_results = []
    for count in network_spec["qubit_counts"]:
        scenario = network_fixture(int(count), network_spec)
        result = analyse_network_scenario(
            scenario,
            profiles["nominal_illustration"]["gate_parameters"],
            float(network_spec["minimum_frequency_separation_hz"]),
        )
        result["fixture_type"] = "synthetic nearest-neighbour frequency/topology fixture"
        network_results.append(result)

    nominal_metrics = profiles["nominal_illustration"]["metrics"]
    return {
        "schema_version": "TRIFLECT_VIRTUAL_GATE_BENCHMARK_REPORT_V1",
        "status": "VIRTUAL_BENCHMARK_COMPLETED_NOT_DEVICE_PERFORMANCE",
        "benchmark_name": config["benchmark_name"],
        "gate_type": config["gate_type"],
        "not_measured_device_data": True,
        "not_foundry_process_data": True,
        "assumption_basis": config["assumption_basis"],
        "configuration_sha256": config_sha256,
        "nominal_virtual_gate_fidelity": {
            "process_fidelity_percent": 100.0 * nominal_metrics["process_fidelity_normalized_choi"],
            "average_gate_fidelity_percent": 100.0 * nominal_metrics["average_gate_fidelity_computational"],
            "leakage_adjusted_average_gate_fidelity_percent": 100.0 * nominal_metrics["leakage_adjusted_average_gate_fidelity"],
            "leakage_adjusted_gate_error_percent": 100.0 * nominal_metrics["leakage_adjusted_gate_error"],
            "virtual_gate_fidelity_ratio_to_threshold": comparison["nominal_leakage_adjusted_fidelity_to_threshold_ratio"],
            "threshold_comparison": comparison,
            "gate_time_over_T1": nominal_metrics["coherence_time_ratios"]["gate_time_over_T1_per_qubit"],
            "gate_time_over_T2": nominal_metrics["coherence_time_ratios"]["gate_time_over_T2_per_qubit"],
            "error_budget_percent_of_infidelity": nominal_metrics["error_budget"]["contributions_percent_points"],
            "error_budget_share_percent": nominal_metrics["error_budget"]["contributions_of_total_error_percent"],
            "error_budget_sum_check": nominal_metrics["error_budget"]["sum_check_absolute_error"],
            "error_budget_method": nominal_metrics["error_budget"]["method"],
        },
        "sensitivity_profiles": {
            name: {
                "average_gate_fidelity_percent": row["average_gate_fidelity_percent"],
                "leakage_adjusted_average_gate_fidelity_percent": row["leakage_adjusted_average_gate_fidelity_percent"],
                "leakage_adjusted_gate_error_percent": row["leakage_adjusted_gate_error_percent"],
                "gate_duration_s": row["gate_parameters"]["gate_duration_s"],
            }
            for name, row in profiles.items()
        },
        "virtual_network_scaling": network_results,
        "interpretation_limits": config["interpretation_limits"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    raw = args.config.read_bytes()
    config = json.loads(raw.decode("utf-8"))
    digest = hashlib.sha256(raw).hexdigest()
    report = build_report(config, digest)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "configuration_sha256": digest,
        "nominal_virtual_process_fidelity_percent": report["nominal_virtual_gate_fidelity"]["process_fidelity_percent"],
        "nominal_virtual_average_gate_fidelity_percent": report["nominal_virtual_gate_fidelity"]["average_gate_fidelity_percent"],
        "nominal_virtual_leakage_adjusted_fidelity_percent": report["nominal_virtual_gate_fidelity"]["leakage_adjusted_average_gate_fidelity_percent"],
        "virtual_fidelity_ratio_to_illustrative_threshold": report["nominal_virtual_gate_fidelity"]["virtual_gate_fidelity_ratio_to_threshold"],
        "error_budget_percent_of_infidelity": report["nominal_virtual_gate_fidelity"]["error_budget_percent_of_infidelity"],
        "scale_cases": [
            {
                "qubits": row["qubit_count"],
                "connected": row["network_connectivity_pass"],
                "frequency_crowding_pass": row["frequency_crowding_pass"],
                "control_capacity_pass": row["wiring_capacity_pass"],
                "network_gate_fidelity_percent": 100.0 * row["worst_degree_gate_fidelity"],
            }
            for row in report["virtual_network_scaling"]
        ],
        "output": str(args.output),
        "warning": "Virtual illustrative benchmark only; not measured TRIFLECT device performance or foundry evidence."
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

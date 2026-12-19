#!/usr/bin/env python3
"""Regression test for the reproducible illustrative virtual gate benchmark."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.virtual_gate_benchmark import DEFAULT_CONFIG, build_report  # noqa: E402


def main() -> int:
    raw = DEFAULT_CONFIG.read_bytes()
    config = json.loads(raw.decode("utf-8"))
    report = build_report(config, hashlib.sha256(raw).hexdigest())
    nominal = report["nominal_virtual_gate_fidelity"]

    assert report["status"] == "VIRTUAL_BENCHMARK_COMPLETED_NOT_DEVICE_PERFORMANCE"
    assert report["not_measured_device_data"] is True
    assert report["not_foundry_process_data"] is True
    assert 0.99 < nominal["leakage_adjusted_average_gate_fidelity_percent"] < 100.0
    assert abs(nominal["leakage_adjusted_average_gate_fidelity_percent"] - 99.71877520880814) < 1e-9
    assert abs(nominal["process_fidelity_percent"] - 99.79822688327009) < 1e-9
    assert abs(nominal["average_gate_fidelity_percent"] - 99.83858150661608) < 1e-9
    assert abs(nominal["virtual_gate_fidelity_ratio_to_threshold"] - 1.0021987458171673) < 1e-10
    assert nominal["error_budget_sum_check"] < 1e-12
    assert abs(sum(nominal["error_budget_share_percent"].values()) - 100.0) < 1e-8

    cases = report["sensitivity_profiles"]
    assert cases["favourable"]["leakage_adjusted_average_gate_fidelity_percent"] > cases["nominal_illustration"]["leakage_adjusted_average_gate_fidelity_percent"]
    assert cases["stress"]["leakage_adjusted_average_gate_fidelity_percent"] < cases["nominal_illustration"]["leakage_adjusted_average_gate_fidelity_percent"]

    networks = report["virtual_network_scaling"]
    assert [row["qubit_count"] for row in networks] == [10, 50, 100]
    assert all(row["network_connectivity_pass"] for row in networks)
    assert all(row["frequency_crowding_pass"] for row in networks)
    assert all(row["wiring_capacity_pass"] for row in networks)
    assert all(row["fixture_type"].startswith("synthetic") for row in networks)

    print("PASS: reproducible virtual CNOT benchmark, fidelity ratio, Shapley error budget,")
    print("      favourable/nominal/stress sensitivity and synthetic 10/50/100 network cases.")
    print("The output is an illustrative virtual benchmark, not device or foundry performance.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

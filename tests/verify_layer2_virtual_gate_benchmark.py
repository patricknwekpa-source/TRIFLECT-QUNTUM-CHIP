#!/usr/bin/env python3
"""Regression checks for the synthetic Layer 2 controlled-Z virtual benchmark."""
from __future__ import annotations

import sys
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.layer2_virtual_gate_benchmark import (
    DEFAULT_CONFIG,
    build_report,
)


def main() -> int:
    raw = DEFAULT_CONFIG.read_bytes()
    config = json.loads(raw.decode("utf-8"))
    report, rows = build_report(config, hashlib.sha256(raw).hexdigest())
    assert report["status"] == "VIRTUAL_LAYER2_CONTROLLED_Z_BENCHMARK_COMPLETED_NOT_DEVICE_PERFORMANCE"
    assert report["not_measured_device_data"] is True
    assert report["not_calibrated_device_data"] is True
    assert report["not_foundry_process_data"] is True

    metrics = report["nominal_virtual_gate_metrics"]
    assert abs(metrics["nonlocal_controlled_phase_rad"] - math.pi) < 1e-8
    assert abs(100 * metrics["conditional_choi_process_fidelity"] - 99.49840571965464) < 1e-8
    assert abs(100 * metrics["success_weighted_average_gate_fidelity"] - 99.59872457572371) < 1e-8
    assert abs(100 * metrics["accepted_reflection_probability_per_attempt_maximally_mixed_input"] - 96.85353151833733) < 1e-8
    assert metrics["success_is_input_state_independent"] is False
    assert metrics["conventional_cptp_average_gate_fidelity"] is None
    assert abs(metrics["nonlocal_phase_error_rad"]) < 1e-8

    vis = [row for row in rows if row["sweep"] == "structural_coherence_visibility"]
    assert len(vis) == 6
    assert vis[0]["success_weighted_average_gate_fidelity_percent"] < vis[-1]["success_weighted_average_gate_fidelity_percent"]
    loss = [row for row in rows if row["sweep"] == "internal_to_external_cavity_loss_ratio"]
    assert len(loss) == 5
    assert loss[0]["accepted_reflection_probability_percent"] > loss[-1]["accepted_reflection_probability_percent"]
    drift = [row for row in rows if row["sweep"] == "detuning_calibration_error_fraction"]
    assert len(drift) == 7
    central = next(row for row in drift if row["input_value"] == 0.0)
    assert central["success_weighted_average_gate_fidelity_percent"] == max(
        row["success_weighted_average_gate_fidelity_percent"] for row in drift
    )
    print("PASS: Layer 2 motion -> Layer 1 SnV reflection virtual CZ, phase feed-forward,")
    print("      heralded process metrics, state-dependent success and sensitivity sweeps.")
    print("This is a synthetic architecture benchmark, not physical device performance.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

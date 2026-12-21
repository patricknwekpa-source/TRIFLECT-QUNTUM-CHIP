#!/usr/bin/env python3
"""Synthetic tests for bounded DBR optimisation; not coating qualification."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.dbr_robust_optimization import (
    OptimizationInputError, build_thicknesses, run, stack_reflectance
)


def fixture() -> dict:
    return {
        "status": "REVIEWED_DBR_OPTIMIZATION_INPUT",
        "model_authorized": True,
        "design": {
            "center_wavelength_nm": 619.0, "bandwidth_nm": 12.0, "pair_count": 4,
            "incident_index": 2.41187, "exit_index": 1.0,
            "first_layer": {"name": "silica", "n_real": 1.45743, "quarter_wave_thickness_nm": 106.18},
            "second_layer": {"name": "high_index", "n_real": 2.12, "quarter_wave_thickness_nm": 72.995},
            "incidence_angles_deg": [0.0, 5.0], "wavelength_samples": 7
        },
        "optimizer": {
            "scale_bounds": [0.98, 1.02], "chirp_bounds": [-0.01, 0.01],
            "robustness_weight": 0.25, "max_iterations": 18,
            "monte_carlo_samples": 120, "tolerance_sigma_nm": 0.25, "random_seed": 619
        },
        "review": {
            "optical_indices_reviewed": True, "layer_order_reviewed": True,
            "objective_reviewed": True, "reviewer_role": "synthetic test",
            "review_date": "2026-12-21", "review_record": "Synthetic values only."
        }
    }


def main() -> int:
    thicknesses = build_thicknesses(np.asarray([1.0, 1.0, 0.0, 0.0]), 4, 106.18, 72.995)
    assert len(thicknesses) == 8 and np.all(thicknesses > 0)
    r = stack_reflectance(619.0, 0.0, "TE", 2.41187, 1.0,
                          np.asarray([1.45743, 2.12]*4), thicknesses)
    assert 0.0 <= r <= 1.0
    report = run(fixture())
    assert report["status"] == "DBR_ROBUST_OPTIMIZATION_COMPLETED"
    assert len(report["optimised_stack_layer_thickness_nm"]) == 8
    assert all(value > 0 for value in report["optimised_stack_layer_thickness_nm"])
    mc = report["independent_layer_error_monte_carlo"]
    assert mc["sample_count"] == 120
    assert 0.0 <= mc["p05_band_angle_reflectance_fraction"] <= mc["p95_band_angle_reflectance_fraction"] <= 1.0
    blocked = fixture()
    blocked["model_authorized"] = False
    try:
        run(blocked)
    except OptimizationInputError:
        pass
    else:
        raise AssertionError("Unreviewed DBR design must be rejected.")
    print("PASS: bounded DBR optimisation, finite stack and manufacturing-error ensemble.")
    print("The test uses synthetic real-index values, not sample data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

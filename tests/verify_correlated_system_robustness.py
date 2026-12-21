#!/usr/bin/env python3
"""Synthetic tests for correlated system uncertainty propagation."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.system_robustness import RobustnessInputError, run


def fixture() -> dict:
    return {
        "status": "REVIEWED_SYSTEM_ROBUSTNESS_INPUT",
        "model_authorized": True,
        "monte_carlo": {"sample_count": 12000, "random_seed": 991},
        "success_factors": [
            {"name": "capture", "distribution": "uniform", "low": 0.7, "high": 0.9, "source": "synthetic"},
            {"name": "collection", "distribution": "beta_scaled", "alpha": 5, "beta": 2,
             "low": 0.6, "high": 0.95, "source": "synthetic"}
        ],
        "gate_fidelity_factors": [],
        "correlation_model": {
            "method": "gaussian_copula", "factor_names": ["capture", "collection"],
            "matrix": [[1.0, 0.75], [0.75, 1.0]]
        },
        "review": {
            "architecture_reviewed": True, "distribution_sources_reviewed": True,
            "reviewer_role": "synthetic test", "review_date": "2026-12-21",
            "review_record": "Synthetic correlated distributions only."
        },
        "independence_assumption": "A positive latent Gaussian-copula correlation is supplied for this test."
    }


def main() -> int:
    config = fixture()
    report = run(config)
    assert report["correlation_model"]["method"] == "gaussian_copula"
    assert report["correlation_interpretation"].startswith("Gaussian-copula")
    assert report["end_to_end_chain_success_probability_per_attempt"]["fifth_percentile"] > 0
    repeat = run(config)
    assert report["end_to_end_chain_success_probability_per_attempt"] == repeat["end_to_end_chain_success_probability_per_attempt"]

    invalid = fixture()
    invalid["correlation_model"]["matrix"] = [[1.0, 1.2], [1.2, 1.0]]
    try:
        run(invalid)
    except RobustnessInputError:
        pass
    else:
        raise AssertionError("Invalid correlation matrix must be rejected.")
    print("PASS: reproducible Gaussian-copula uncertainty propagation and invalid-matrix rejection.")
    print("Input distributions are synthetic and are not a TRIFLECT process prediction.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

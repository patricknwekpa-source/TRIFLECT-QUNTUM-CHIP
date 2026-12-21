#!/usr/bin/env python3
"""Synthetic tests for geometric tolerance propagation; not device yield."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.fabrication_tolerance import ToleranceInputError, run


def fixture() -> dict:
    return {
        "status": "REVIEWED_FABRICATION_TOLERANCE_INPUT",
        "model_authorized": True,
        "input_classification": "SYNTHETIC_TEST_ONLY",
        "monte_carlo": {"sample_count": 12000, "random_seed": 619},
        "dimensions": [
            {"name": "beam_width", "unit": "nm", "distribution": "normal",
             "mean": 260.0, "standard_deviation": 2.0,
             "acceptance_min": 250.0, "acceptance_max": 270.0, "source": "synthetic"},
            {"name": "membrane_thickness", "unit": "nm", "distribution": "normal",
             "mean": 188.0, "standard_deviation": 1.5,
             "acceptance_min": 180.0, "acceptance_max": 196.0, "source": "synthetic"}
        ],
        "correlation_model": {
            "method": "gaussian_copula",
            "factor_names": ["beam_width", "membrane_thickness"],
            "matrix": [[1.0, 0.65], [0.65, 1.0]]
        },
        "review": {
            "geometry_reviewed": True, "tolerance_sources_reviewed": True,
            "reviewer_role": "synthetic test", "review_date": "2026-12-21",
            "review_record": "Synthetic fixture only; not process capability data."
        }
    }


def main() -> int:
    report = run(fixture())
    assert report["status"] == "GEOMETRY_TOLERANCE_MONTE_CARLO_COMPLETED"
    assert 0.99 < report["joint_geometric_conformance_fraction"] <= 1.0
    assert report["correlation_model"]["method"] == "gaussian_copula"
    assert report["sample_pearson_correlation_matrix"][0][1] > 0.55
    assert len(report["dimension_statistics"]) == 2
    repeat = run(fixture())
    assert report["joint_geometric_conformance_fraction"] == repeat["joint_geometric_conformance_fraction"]
    bad = fixture()
    bad["correlation_model"]["matrix"] = [[1.0, 1.2], [1.2, 1.0]]
    try:
        run(bad)
    except ToleranceInputError:
        pass
    else:
        raise AssertionError("Non-PSD correlation matrix should be rejected.")
    print("PASS: reproducible correlated geometry tolerance screen and correlation validation.")
    print("Results are geometric conformance for synthetic test inputs, not fabrication yield.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

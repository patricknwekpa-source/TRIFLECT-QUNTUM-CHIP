#!/usr/bin/env python3
"""Synthetic distribution-propagation tests; not TRIFLECT device uncertainty."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.system_robustness import run  # noqa: E402


def main() -> int:
    config = {
        "status": "REVIEWED_SYSTEM_ROBUSTNESS_INPUT",
        "model_authorized": True,
        "monte_carlo": {"sample_count": 5000, "random_seed": 619},
        "success_factors": [
            {"name": "source_capture", "distribution": "uniform", "low": 0.8, "high": 0.9, "source": "synthetic"},
            {"name": "path_transmission", "distribution": "constant", "value": 0.5, "source": "synthetic"},
            {"name": "detector_efficiency", "distribution": "beta_scaled", "alpha": 8, "beta": 2, "low": 0.7, "high": 1.0, "source": "synthetic"},
        ],
        "gate_fidelity_factors": [
            {"name": "single_qubit_gate", "distribution": "uniform", "low": 0.98, "high": 0.999, "source": "synthetic"}
        ],
        "review": {
            "architecture_reviewed": True,
            "distribution_sources_reviewed": True,
            "reviewer_role": "synthetic unit test",
            "review_date": "2026-12-19",
            "review_record": "Test distributions only; not a device model."
        },
        "independence_assumption": "Independent synthetic distributions for unit test."
    }
    report = run(config)
    total = report["end_to_end_chain_success_probability_per_attempt"]
    assert 0.8 * 0.5 * 0.7 <= total["minimum_sampled"] + 1e-12
    assert total["maximum_sampled"] <= 0.9 * 0.5 * 1.0 + 1e-12
    assert len(report["success_factors"]) == 3
    assert len(report["gate_fidelity_factors_separate_from_chain_success"]) == 1
    assert 0.98 <= report["gate_fidelity_factors_separate_from_chain_success"][0]["fifth_percentile"] <= 0.999
    print("PASS: deterministic Monte Carlo chain-probability and separate gate-fidelity propagation.")
    print("All distributions are synthetic and do not represent TRIFLECT process/device uncertainty.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

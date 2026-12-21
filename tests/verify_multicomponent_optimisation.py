#!/usr/bin/env python3
"""Synthetic test of multi-component design optimisation."""
from __future__ import annotations

import csv
import hashlib
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.multicomponent_design_optimisation import MultiOptimisationError, run


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        data_path = base/"sweep.csv"
        xs = np.linspace(-1.0, 1.0, 5)
        ys = np.linspace(-1.0, 1.0, 4)
        rows = []
        for x in xs:
            for y in ys:
                rows.append({
                    "x_design": x, "y_design": y,
                    "reflectance": 0.96-0.02*(x-0.1)**2-0.03*(y+0.2)**2,
                    "transfer": 0.91-0.04*(x-0.1)**2-0.02*(y+0.2)**2,
                    "source_id": "SYNTHETIC_RESPONSE_SURFACE"
                })
        with data_path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        digest = hashlib.sha256(data_path.read_bytes()).hexdigest()
        config = {
            "schema_version": "TRIFLECT_MULTICOMPONENT_OPTIMISATION_V0_1",
            "status": "REVIEWED_MULTICOMPONENT_OPTIMISATION_INPUT",
            "model_authorized": True,
            "dataset": {"dataset_id": "SYNTHETIC-OPT", "classification": "DECLARED_SCENARIO_SWEEP",
                        "data_file": "sweep.csv", "expected_sha256": digest, "source_id_column": "source_id"},
            "design_variables": [
                {"name": "x", "column": "x_design", "minimum": -1, "maximum": 1, "unit": "normalised"},
                {"name": "y", "column": "y_design", "minimum": -1, "maximum": 1, "unit": "normalised"}
            ],
            "component_metrics": [
                {"name": "reflectance", "column": "reflectance", "goal": "maximize",
                 "weight": 1.0, "minimum_cv_r2": 0.98, "unit": "fraction"},
                {"name": "transfer", "column": "transfer", "goal": "maximize",
                 "weight": 1.0, "minimum_cv_r2": 0.98, "unit": "fraction"}
            ],
            "optimizer": {"uncertainty_penalty_weight": 0.1, "max_iterations": 35,
                          "population_size": 8, "random_seed": 619},
            "review": {"dataset_provenance_reviewed": True, "model_scope_reviewed": True,
                       "objective_weights_reviewed": True, "reviewer_role": "synthetic test",
                       "review_date": "2026-12-21", "review_record": "Test fixture only."}
        }
        report = run(config, base)
        assert report["status"] == "MULTICOMPONENT_DESIGN_OPTIMISATION_COMPLETED"
        assert report["dataset"]["classification"] == "DECLARED_SCENARIO_SWEEP"
        candidate = report["optimisation"]["candidate_design"]
        assert abs(candidate["x"]["value"]-0.1) < 0.06
        assert abs(candidate["y"]["value"]+0.2) < 0.06
        assert len(report["surrogate"]["component_diagnostics"]) == 2
        assert report["observed_sweep"]["pareto_front_count"] >= 1

        config["dataset"]["expected_sha256"] = "0"*64
        try:
            run(config, base)
        except MultiOptimisationError:
            pass
        else:
            raise AssertionError("Incorrect sweep-file hash must be rejected.")
    print("PASS: multi-component quadratic surrogate, leave-one-out validation, Pareto screening and bounded optimisation.")
    print("Synthetic test data only; no actual chip design candidate is recommended.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

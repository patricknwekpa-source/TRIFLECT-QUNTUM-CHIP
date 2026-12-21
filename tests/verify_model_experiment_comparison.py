#!/usr/bin/env python3
"""Synthetic tests for the model-versus-experiment validation screen."""
from __future__ import annotations

import csv
import hashlib
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.compare_model_to_experiment import ComparisonInputError, run


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        data = base/"comparison.csv"
        rows = [
            {"observed": 1.02, "predicted": 1.00, "measurement_sigma": 0.05, "model_sigma": 0.05},
            {"observed": 0.98, "predicted": 1.00, "measurement_sigma": 0.05, "model_sigma": 0.05},
            {"observed": 1.04, "predicted": 1.00, "measurement_sigma": 0.05, "model_sigma": 0.05}
        ]
        with data.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        digest = hashlib.sha256(data.read_bytes()).hexdigest()
        config = {
            "schema_version": "TRIFLECT_MODEL_EXPERIMENT_COMPARISON_V0_1",
            "status": "REVIEWED_MODEL_EXPERIMENT_COMPARISON_INPUT", "model_authorized": True,
            "dataset_id": "SYNTHETIC-COMP", "sample_id": "SYNTHETIC-SAMPLE",
            "quantity_name": "test optical observable", "unit": "arb",
            "measurement_source_id": "SYNTHETIC-MEASUREMENT",
            "model_source_id": "SYNTHETIC-MODEL",
            "data_file": "comparison.csv", "expected_sha256": digest,
            "columns": {"observed": "observed", "predicted": "predicted",
                        "measurement_standard_uncertainty": "measurement_sigma",
                        "model_standard_uncertainty": "model_sigma"},
            "acceptance": {"maximum_absolute_mean_normalized_residual": 1.0,
                           "minimum_fraction_within_two_sigma": 0.9},
            "review": {"data_provenance_reviewed": True, "uncertainty_model_reviewed": True,
                       "reviewer_role": "synthetic test", "review_date": "2026-12-21",
                       "review_record": "Synthetic data only."}
        }
        report = run(config, base)
        assert report["status"] == "MODEL_EXPERIMENT_COMPARISON_SCREEN_COMPLETED"
        assert report["record_count"] == 3
        assert report["declared_screen"]["consistent_with_declared_thresholds"] is True
        assert report["review_state"] == "PENDING_QUALIFIED_SUBSYSTEM_REVIEW"

        config["expected_sha256"] = "0"*64
        try:
            run(config, base)
        except ComparisonInputError:
            pass
        else:
            raise AssertionError("Incorrect source hash must be rejected.")
    print("PASS: raw-data integrity, combined uncertainty, normalized residual and coverage reporting.")
    print("Synthetic fixture only; it does not validate a TRIFLECT subsystem.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

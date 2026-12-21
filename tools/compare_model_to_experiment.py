#!/usr/bin/env python3
"""Compare reviewed model predictions with experimental observations and uncertainties.

The tool checks data integrity, units and uncertainty columns, then reports
normalised residuals, bias, RMSE, coverage and reduced chi-square screening.
It does not auto-promote a physical-characterisation package to MEASURED or
declare a subsystem physically validated.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "model_experiment_comparison_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "model_experiment_comparison" / "summary.json"


class ComparisonInputError(ValueError):
    """Raised when model/experiment comparison inputs are incomplete."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_config(config: dict[str, Any]) -> None:
    if config.get("schema_version") != "TRIFLECT_MODEL_EXPERIMENT_COMPARISON_V0_1":
        raise ComparisonInputError("Unsupported model-experiment comparison schema_version.")
    if config.get("status") != "REVIEWED_MODEL_EXPERIMENT_COMPARISON_INPUT":
        raise ComparisonInputError("status must be REVIEWED_MODEL_EXPERIMENT_COMPARISON_INPUT.")
    if config.get("model_authorized") is not True:
        raise ComparisonInputError("model_authorized must be true only after the comparison inputs are reviewed.")
    for key in ("dataset_id", "sample_id", "quantity_name", "unit",
                "measurement_source_id", "model_source_id", "data_file", "expected_sha256"):
        if config.get(key) in (None, "", [], {}):
            raise ComparisonInputError(f"{key} is required.")
    digest = str(config["expected_sha256"]).lower()
    if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        raise ComparisonInputError("expected_sha256 must be a 64-character SHA-256 digest.")
    columns = config.get("columns") or {}
    for key in ("observed", "predicted", "measurement_standard_uncertainty", "model_standard_uncertainty"):
        if not columns.get(key):
            raise ComparisonInputError(f"columns.{key} is required.")
    acceptance = config.get("acceptance") or {}
    for key in ("maximum_absolute_mean_normalized_residual", "minimum_fraction_within_two_sigma"):
        if acceptance.get(key) is None:
            raise ComparisonInputError(f"acceptance.{key} is required.")
        value = float(acceptance[key])
        if not math.isfinite(value) or value < 0:
            raise ComparisonInputError(f"acceptance.{key} must be finite and nonnegative.")
    if float(acceptance["minimum_fraction_within_two_sigma"]) > 1:
        raise ComparisonInputError("minimum_fraction_within_two_sigma must not exceed 1.")
    review = config.get("review") or {}
    for key in ("data_provenance_reviewed", "uncertainty_model_reviewed"):
        if review.get(key) is not True:
            raise ComparisonInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise ComparisonInputError(f"review.{key} is required.")


def run(config: dict[str, Any], base_directory: Path | None = None) -> dict[str, Any]:
    validate_config(config)
    base = (base_directory or ROOT).resolve()
    data_path = (base / str(config["data_file"])).resolve()
    try:
        data_path.relative_to(base)
    except ValueError as exc:
        raise ComparisonInputError("data_file must remain inside the supplied base directory.") from exc
    if not data_path.is_file():
        raise ComparisonInputError("The registered comparison CSV does not exist.")
    digest = sha256_file(data_path)
    if digest.lower() != str(config["expected_sha256"]).lower():
        raise ComparisonInputError("Comparison CSV SHA-256 does not match expected_sha256.")
    columns = config["columns"]
    requested = [
        columns["observed"], columns["predicted"],
        columns["measurement_standard_uncertainty"], columns["model_standard_uncertainty"]
    ]
    if len(set(requested)) != 4:
        raise ComparisonInputError("The four comparison columns must be distinct.")
    try:
        with data_path.open("r", newline="", encoding="utf-8-sig") as stream:
            reader = csv.DictReader(stream)
            if not reader.fieldnames:
                raise ComparisonInputError("Comparison CSV must contain a header.")
            missing = sorted(set(requested)-set(reader.fieldnames))
            if missing:
                raise ComparisonInputError("Comparison CSV is missing columns: "+", ".join(missing))
            observed, predicted, sigma_measurement, sigma_model = [], [], [], []
            for row_number, row in enumerate(reader, start=2):
                try:
                    values = [float(row[column]) for column in requested]
                except (TypeError, ValueError) as exc:
                    raise ComparisonInputError(f"Non-numeric comparison entry at CSV row {row_number}.") from exc
                if not all(math.isfinite(value) for value in values):
                    raise ComparisonInputError(f"Non-finite comparison entry at CSV row {row_number}.")
                obs, pred, sm, sp = values
                if sm < 0 or sp < 0:
                    raise ComparisonInputError(f"Standard uncertainties cannot be negative at CSV row {row_number}.")
                if sm == 0 and sp == 0:
                    raise ComparisonInputError(f"Combined uncertainty is zero at CSV row {row_number}.")
                observed.append(obs)
                predicted.append(pred)
                sigma_measurement.append(sm)
                sigma_model.append(sp)
    except UnicodeDecodeError as exc:
        raise ComparisonInputError("Comparison CSV must be UTF-8 encoded.") from exc
    if not observed:
        raise ComparisonInputError("Comparison CSV contains no records.")
    obs = np.asarray(observed)
    pred = np.asarray(predicted)
    sigma_m = np.asarray(sigma_measurement)
    sigma_p = np.asarray(sigma_model)
    combined = np.sqrt(sigma_m**2 + sigma_p**2)
    residual = obs-pred
    normalized = residual/combined
    coverage1 = float(np.mean(np.abs(normalized) <= 1.0))
    coverage2 = float(np.mean(np.abs(normalized) <= 2.0))
    mean_normalized = float(np.mean(normalized))
    reduced_chi2 = float(np.mean(normalized**2))
    acceptance = config["acceptance"]
    consistent = (
        abs(mean_normalized) <= float(acceptance["maximum_absolute_mean_normalized_residual"])
        and coverage2 >= float(acceptance["minimum_fraction_within_two_sigma"])
    )
    return {
        "status": "MODEL_EXPERIMENT_COMPARISON_SCREEN_COMPLETED",
        "interpretation": "Consistency screen only; it is not a complete uncertainty budget or automatic physical-validation sign-off.",
        "dataset_id": config["dataset_id"],
        "sample_id": config["sample_id"],
        "quantity_name": config["quantity_name"],
        "unit": config["unit"],
        "measurement_source_id": config["measurement_source_id"],
        "model_source_id": config["model_source_id"],
        "raw_csv_sha256": digest,
        "record_count": int(obs.size),
        "statistics": {
            "mean_observed": float(np.mean(obs)),
            "mean_predicted": float(np.mean(pred)),
            "mean_bias_observed_minus_predicted": float(np.mean(residual)),
            "root_mean_square_error": float(np.sqrt(np.mean(residual**2))),
            "mean_absolute_normalized_residual": float(np.mean(np.abs(normalized))),
            "mean_normalized_residual": mean_normalized,
            "reduced_chi_square_screen": reduced_chi2,
            "fraction_within_one_combined_standard_uncertainty": coverage1,
            "fraction_within_two_combined_standard_uncertainties": coverage2
        },
        "declared_screen": {
            "consistent_with_declared_thresholds": bool(consistent),
            "maximum_absolute_mean_normalized_residual": float(acceptance["maximum_absolute_mean_normalized_residual"]),
            "minimum_fraction_within_two_sigma": float(acceptance["minimum_fraction_within_two_sigma"])
        },
        "review_state": "PENDING_QUALIFIED_SUBSYSTEM_REVIEW",
        "limitations": [
            "Measurement and model standard uncertainties are combined in quadrature; covariance is not supported in this version.",
            "The comparison assumes each row has independent uncertainty and matching quantity units/conditions.",
            "The tool does not assess calibration validity, sample registration or model completeness.",
            "No physical-characterisation intake status is modified; qualified review is still required."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    manifest_digest = hashlib.sha256(raw).hexdigest()
    try:
        report = run(json.loads(raw.decode("utf-8")), args.config.resolve().parent.parent)
    except (ComparisonInputError, KeyError, TypeError, ValueError, OSError) as exc:
        if args.expect_blocked:
            print(json.dumps({"status": "PASS_FAIL_CLOSED_MODEL_EXPERIMENT_TEMPLATE",
                              "configuration_sha256": manifest_digest,
                              "comparison_executed": False, "reason": str(exc)}, indent=2))
            return 0
        print(json.dumps({"status": "BLOCKED_INCOMPLETE_MODEL_EXPERIMENT_COMPARISON",
                          "configuration_sha256": manifest_digest, "reason": str(exc)}, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected model-experiment comparison template to remain blocked.")
    report["configuration_sha256"] = manifest_digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

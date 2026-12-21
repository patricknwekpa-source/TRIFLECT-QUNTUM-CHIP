#!/usr/bin/env python3
"""Multi-component TRIFLECT design optimisation from reviewed solver/measurement sweeps.

Fits leave-one-out-validated quadratic response surfaces for several component
metrics, then performs bounded weighted optimisation with a CV-error penalty.
It deliberately does not launch Meep/MPB or invent missing sweep results.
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
from scipy.optimize import differential_evolution

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "multicomponent_optimisation_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "multicomponent_optimisation" / "summary.json"
ALLOWED_CLASSIFICATIONS = {"REVIEWED_SOLVER_SWEEP", "REVIEWED_MEASURED_DATA", "DECLARED_SCENARIO_SWEEP"}


class MultiOptimisationError(ValueError):
    """Raised when the multi-component optimisation dataset is incomplete or weak."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_config(config: dict[str, Any]) -> None:
    if config.get("schema_version") != "TRIFLECT_MULTICOMPONENT_OPTIMISATION_V0_1":
        raise MultiOptimisationError("Unsupported multi-component optimisation schema_version.")
    if config.get("status") != "REVIEWED_MULTICOMPONENT_OPTIMISATION_INPUT":
        raise MultiOptimisationError("status must be REVIEWED_MULTICOMPONENT_OPTIMISATION_INPUT.")
    if config.get("model_authorized") is not True:
        raise MultiOptimisationError("model_authorized must be true after review.")
    review = config.get("review") or {}
    for key in ("dataset_provenance_reviewed", "model_scope_reviewed", "objective_weights_reviewed"):
        if review.get(key) is not True:
            raise MultiOptimisationError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise MultiOptimisationError(f"review.{key} is required.")
    dataset = config.get("dataset") or {}
    for key in ("dataset_id", "classification", "data_file", "expected_sha256", "source_id_column"):
        if not dataset.get(key):
            raise MultiOptimisationError(f"dataset.{key} is required.")
    if dataset["classification"] not in ALLOWED_CLASSIFICATIONS:
        raise MultiOptimisationError("dataset.classification must be a reviewed solver sweep, measured data or declared scenario sweep.")
    digest = str(dataset["expected_sha256"]).lower()
    if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        raise MultiOptimisationError("dataset.expected_sha256 must be a 64-character SHA-256 digest.")
    variables = config.get("design_variables")
    metrics = config.get("component_metrics")
    if not isinstance(variables, list) or len(variables) < 2:
        raise MultiOptimisationError("At least two design_variables are required.")
    if not isinstance(metrics, list) or len(metrics) < 2:
        raise MultiOptimisationError("At least two component_metrics are required for multi-component optimisation.")
    names: set[str] = set()
    columns: set[str] = {str(dataset["source_id_column"])}
    for index, variable in enumerate(variables):
        for key in ("name", "column", "minimum", "maximum", "unit"):
            if variable.get(key) in (None, ""):
                raise MultiOptimisationError(f"design_variables[{index}].{key} is required.")
        low, high = float(variable["minimum"]), float(variable["maximum"])
        if not math.isfinite(low) or not math.isfinite(high) or high <= low:
            raise MultiOptimisationError(f"design_variables[{index}] bounds are invalid.")
        if variable["name"] in names or variable["column"] in columns:
            raise MultiOptimisationError("Design variable names and CSV columns must be unique.")
        names.add(variable["name"])
        columns.add(variable["column"])
    metric_names: set[str] = set()
    for index, metric in enumerate(metrics):
        for key in ("name", "column", "goal", "weight", "minimum_cv_r2", "unit"):
            if metric.get(key) in (None, ""):
                raise MultiOptimisationError(f"component_metrics[{index}].{key} is required.")
        if metric["goal"] not in ("maximize", "minimize"):
            raise MultiOptimisationError(f"component_metrics[{index}].goal must be maximize or minimize.")
        if float(metric["weight"]) <= 0 or not math.isfinite(float(metric["weight"])):
            raise MultiOptimisationError(f"component_metrics[{index}].weight must be finite and positive.")
        if not -1.0 <= float(metric["minimum_cv_r2"]) <= 1.0:
            raise MultiOptimisationError(f"component_metrics[{index}].minimum_cv_r2 must lie in [-1,1].")
        if metric["name"] in metric_names or metric["column"] in columns:
            raise MultiOptimisationError("Component metric names and CSV columns must be unique.")
        metric_names.add(metric["name"])
        columns.add(metric["column"])
    optimizer = config.get("optimizer") or {}
    if float(optimizer.get("uncertainty_penalty_weight", -1)) < 0:
        raise MultiOptimisationError("optimizer.uncertainty_penalty_weight must be nonnegative.")
    if int(optimizer.get("max_iterations", 0)) < 1 or int(optimizer.get("population_size", 0)) < 5:
        raise MultiOptimisationError("optimizer max_iterations and population_size are too small.")


def polynomial_features(x: np.ndarray) -> np.ndarray:
    """Quadratic basis: intercept, linear, pure squares, pairwise cross terms."""
    count, dimensions = x.shape
    terms = [np.ones(count)]
    terms.extend(x[:, i] for i in range(dimensions))
    terms.extend(x[:, i]**2 for i in range(dimensions))
    for i in range(dimensions):
        for j in range(i+1, dimensions):
            terms.append(x[:, i]*x[:, j])
    return np.column_stack(terms)


def fit_with_leave_one_out(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, dict[str, float]]:
    design = polynomial_features(x)
    if design.shape[0] < 3*design.shape[1]:
        raise MultiOptimisationError(
            f"Need at least {3*design.shape[1]} sweep rows for this quadratic response surface; received {design.shape[0]}."
        )
    coefficients, _, rank, _ = np.linalg.lstsq(design, y, rcond=None)
    if rank < design.shape[1]:
        raise MultiOptimisationError("Sweep design matrix is rank-deficient; add independent design points.")
    residuals = np.empty_like(y)
    for index in range(y.size):
        keep = np.arange(y.size) != index
        loo_coefficients, _, loo_rank, _ = np.linalg.lstsq(design[keep], y[keep], rcond=None)
        if loo_rank < design.shape[1]:
            raise MultiOptimisationError("Leave-one-out design matrix is rank-deficient.")
        residuals[index] = y[index] - float(design[index] @ loo_coefficients)
    sse = float(np.sum(residuals**2))
    sst = float(np.sum((y-np.mean(y))**2))
    if sst <= np.finfo(float).eps:
        raise MultiOptimisationError("A component metric is constant and cannot be optimised.")
    r2 = 1.0 - sse/sst
    rmse = math.sqrt(float(np.mean(residuals**2)))
    return coefficients, {"leave_one_out_r2": r2, "leave_one_out_rmse": rmse}


def pareto_indices(values: np.ndarray, goals: list[str]) -> list[int]:
    benefits = values.copy().astype(float)
    for column, goal in enumerate(goals):
        if goal == "minimize":
            benefits[:, column] *= -1
    keep = []
    for index, candidate in enumerate(benefits):
        dominated = False
        for other_index, other in enumerate(benefits):
            if other_index == index:
                continue
            if np.all(other >= candidate) and np.any(other > candidate):
                dominated = True
                break
        if not dominated:
            keep.append(index)
    return keep


def run(config: dict[str, Any], base_directory: Path | None = None) -> dict[str, Any]:
    validate_config(config)
    base = (base_directory or ROOT).resolve()
    data_path = (base / str(config["dataset"]["data_file"])).resolve()
    try:
        data_path.relative_to(base)
    except ValueError as exc:
        raise MultiOptimisationError("dataset.data_file must remain inside the supplied base directory.") from exc
    if not data_path.is_file():
        raise MultiOptimisationError(f"Sweep CSV does not exist: {data_path}")
    actual_hash = sha256_file(data_path)
    if actual_hash.lower() != str(config["dataset"]["expected_sha256"]).lower():
        raise MultiOptimisationError("Sweep CSV SHA-256 does not match the reviewed dataset manifest.")

    variables = config["design_variables"]
    metrics = config["component_metrics"]
    columns = [item["column"] for item in variables] + [item["column"] for item in metrics]
    source_column = str(config["dataset"]["source_id_column"])
    with data_path.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise MultiOptimisationError("Sweep CSV must contain a header.")
        required_missing = sorted(set(columns+[source_column]) - set(reader.fieldnames))
        if required_missing:
            raise MultiOptimisationError("Sweep CSV is missing columns: "+", ".join(required_missing))
        rows = list(reader)
    if not rows:
        raise MultiOptimisationError("Sweep CSV contains no observations.")
    sources = [str(row.get(source_column, "")).strip() for row in rows]
    if any(not value for value in sources):
        raise MultiOptimisationError("Every sweep row must carry a non-empty source identifier.")

    x_raw = np.asarray([[float(row[v["column"]]) for v in variables] for row in rows], dtype=float)
    y = np.asarray([[float(row[m["column"]]) for m in metrics] for row in rows], dtype=float)
    if not np.all(np.isfinite(x_raw)) or not np.all(np.isfinite(y)):
        raise MultiOptimisationError("Sweep data contains non-finite or non-numeric values.")
    bounds = np.asarray([[float(v["minimum"]), float(v["maximum"])] for v in variables], dtype=float)
    tolerance = 1e-9
    if np.any(x_raw < bounds[:, 0]-tolerance) or np.any(x_raw > bounds[:, 1]+tolerance):
        raise MultiOptimisationError("Sweep data contains design points outside declared optimisation bounds.")
    scale = (bounds[:, 1]-bounds[:, 0])/2
    center = (bounds[:, 1]+bounds[:, 0])/2
    x = (x_raw-center)/scale
    if np.unique(x, axis=0).shape[0] != x.shape[0]:
        raise MultiOptimisationError("Duplicate design points are not allowed in the sweep dataset.")

    models: list[np.ndarray] = []
    diagnostics: list[dict[str, Any]] = []
    for index, metric in enumerate(metrics):
        coeffs, stats = fit_with_leave_one_out(x, y[:, index])
        if stats["leave_one_out_r2"] < float(metric["minimum_cv_r2"]):
            raise MultiOptimisationError(
                f"Metric {metric['name']} leave-one-out R2={stats['leave_one_out_r2']:.4f} "
                f"is below the required {float(metric['minimum_cv_r2']):.4f}; add better sweep data or revise the surrogate."
            )
        models.append(coeffs)
        diagnostics.append({"name": metric["name"], "unit": metric["unit"], **stats})

    min_y, max_y = np.min(y, axis=0), np.max(y, axis=0)
    ranges = np.maximum(max_y-min_y, np.finfo(float).eps)
    weights = np.asarray([float(metric["weight"]) for metric in metrics])
    goals = [metric["goal"] for metric in metrics]
    uncertainty_weight = float(config["optimizer"]["uncertainty_penalty_weight"])
    cv_rmse = np.asarray([item["leave_one_out_rmse"] for item in diagnostics])

    def predictions(normalized_design: np.ndarray) -> np.ndarray:
        feat = polynomial_features(np.asarray(normalized_design, dtype=float).reshape(1, -1))[0]
        return np.asarray([float(feat @ model) for model in models])

    def score(normalized_design: np.ndarray) -> float:
        predicted = predictions(normalized_design)
        benefit = np.where(np.asarray(goals) == "maximize",
                           (predicted-min_y)/ranges,
                           (max_y-predicted)/ranges)
        uncertainty_penalty = uncertainty_weight*cv_rmse/ranges
        return float(np.sum(weights*(benefit-uncertainty_penalty))/np.sum(weights))

    result = differential_evolution(
        lambda candidate: -score(candidate),
        bounds=[(-1.0, 1.0)]*len(variables),
        seed=int(config["optimizer"].get("random_seed", 619)),
        maxiter=int(config["optimizer"]["max_iterations"]),
        popsize=int(config["optimizer"]["population_size"]),
        polish=True,
        updating="immediate",
        workers=1,
        tol=1e-8
    )
    if not np.all(np.isfinite(result.x)) or not math.isfinite(float(result.fun)):
        raise MultiOptimisationError("Multi-component optimiser did not produce finite candidate parameters.")
    best_x = center + scale*result.x
    best_metrics = predictions(result.x)
    pareto = pareto_indices(y, goals)
    candidate = {v["name"]: {"value": float(best_x[i]), "unit": v["unit"]}
                 for i, v in enumerate(variables)}
    metric_predictions = {m["name"]: {"predicted_value": float(best_metrics[i]), "unit": m["unit"],
                                      "goal": m["goal"], "leave_one_out_r2": diagnostics[i]["leave_one_out_r2"],
                                      "leave_one_out_rmse": diagnostics[i]["leave_one_out_rmse"]}
                         for i, m in enumerate(metrics)}
    return {
        "status": "MULTICOMPONENT_DESIGN_OPTIMISATION_COMPLETED",
        "dataset": {
            "dataset_id": config["dataset"]["dataset_id"],
            "classification": config["dataset"]["classification"],
            "row_count": len(rows),
            "source_identifiers": sorted(set(sources)),
            "sha256": actual_hash
        },
        "surrogate": {
            "model": "quadratic response surface",
            "validation": "leave-one-out cross-validation",
            "component_diagnostics": diagnostics
        },
        "optimisation": {
            "method": "SciPy differential_evolution over declared design bounds",
            "success": bool(result.success),
            "message": str(result.message),
            "objective_score": score(result.x),
            "candidate_design": candidate,
            "predicted_component_metrics": metric_predictions,
            "uncertainty_penalty_weight": uncertainty_weight
        },
        "observed_sweep": {
            "candidate_count": len(rows),
            "pareto_front_count": len(pareto),
            "pareto_front_row_indices_zero_based": pareto
        },
        "limitations": [
            "This optimiser fits response surfaces to supplied solver or measurement sweeps; it does not call full-wave or quantum solvers at every trial point.",
            "Predictions are interpolation/surrogate estimates within the declared design bounds and require direct re-evaluation using the underlying physics solvers.",
            "The leave-one-out score is a data-quality screen, not a guarantee of extrapolation accuracy or uncertainty coverage.",
            "The optimiser cannot discover missing physical inputs or replace sample-specific measurements.",
            "Scenario-sweep results must remain labelled as scenarios and must not be reported as measured device predictions."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        report = run(json.loads(raw.decode("utf-8")), args.config.resolve().parent.parent)
    except (MultiOptimisationError, KeyError, TypeError, ValueError, OSError) as exc:
        if args.expect_blocked:
            print(json.dumps({"status": "PASS_FAIL_CLOSED_MULTICOMPONENT_OPTIMISATION_TEMPLATE",
                              "configuration_sha256": digest, "optimisation_executed": False,
                              "reason": str(exc)}, indent=2))
            return 0
        print(json.dumps({"status": "BLOCKED_INCOMPLETE_MULTICOMPONENT_OPTIMISATION",
                          "configuration_sha256": digest, "reason": str(exc)}, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the multi-component optimisation template to remain blocked.")
    report["configuration_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

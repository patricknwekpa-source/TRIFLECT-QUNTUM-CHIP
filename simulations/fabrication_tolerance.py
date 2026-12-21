#!/usr/bin/env python3
"""Monte Carlo geometry-tolerance screen for reviewed TRIFLECT dimensions.

This estimates geometric conformance to user-supplied dimensional windows. It
is not a process-yield prediction and does not calculate optical performance.
All distributions and acceptance limits must come from reviewed sources or be
explicitly labelled scenario assumptions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.special import ndtr, ndtri

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "fabrication_tolerance_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "fabrication_tolerance" / "summary.json"


class ToleranceInputError(ValueError):
    """Raised when geometry-tolerance inputs are incomplete or invalid."""


def validate_correlation(dimensions: list[dict[str, Any]], model: Any) -> dict[str, Any] | None:
    if model is None:
        return None
    if not isinstance(model, dict) or model.get("method") != "gaussian_copula":
        raise ToleranceInputError("correlation_model must be null or use gaussian_copula.")
    names = [item["name"] for item in dimensions]
    if model.get("factor_names") != names:
        raise ToleranceInputError("correlation_model.factor_names must match dimensions order.")
    matrix = np.asarray(model.get("matrix"), dtype=float)
    n = len(names)
    if matrix.shape != (n, n) or not np.all(np.isfinite(matrix)):
        raise ToleranceInputError(f"Correlation matrix must be finite and {n}x{n}.")
    if not np.allclose(matrix, matrix.T, atol=1e-10, rtol=0):
        raise ToleranceInputError("Correlation matrix must be symmetric.")
    if not np.allclose(np.diag(matrix), 1.0, atol=1e-10, rtol=0):
        raise ToleranceInputError("Correlation matrix diagonal must equal one.")
    if np.max(np.abs(matrix)) > 1.0 + 1e-10 or np.min(np.linalg.eigvalsh(matrix)) < -1e-10:
        raise ToleranceInputError("Correlation matrix must be positive semidefinite with entries in [-1,1].")
    return {"method": "gaussian_copula", "factor_names": names, "matrix": matrix.tolist()}


def validate_dimension(item: Any, index: int) -> None:
    if not isinstance(item, dict):
        raise ToleranceInputError(f"dimensions[{index}] must be an object.")
    for field in ("name", "unit", "source", "distribution"):
        if not item.get(field):
            raise ToleranceInputError(f"dimensions[{index}].{field} is required.")
    kind = item["distribution"]
    if kind == "normal":
        mean = float(item["mean"])
        sigma = float(item["standard_deviation"])
        if not math.isfinite(mean) or not math.isfinite(sigma) or sigma < 0:
            raise ToleranceInputError(f"dimensions[{index}] has invalid normal parameters.")
    elif kind == "uniform":
        low, high = float(item["low"]), float(item["high"])
        if not math.isfinite(low) or not math.isfinite(high) or high <= low:
            raise ToleranceInputError(f"dimensions[{index}] has invalid uniform bounds.")
    elif kind == "constant":
        if not math.isfinite(float(item["value"])):
            raise ToleranceInputError(f"dimensions[{index}].value must be finite.")
    else:
        raise ToleranceInputError(f"dimensions[{index}].distribution must be normal, uniform or constant.")
    lower, upper = item.get("acceptance_min"), item.get("acceptance_max")
    if (lower is None) != (upper is None):
        raise ToleranceInputError(f"dimensions[{index}] must supply both acceptance_min and acceptance_max.")
    if lower is not None:
        lower, upper = float(lower), float(upper)
        if not math.isfinite(lower) or not math.isfinite(upper) or upper < lower:
            raise ToleranceInputError(f"dimensions[{index}] has invalid acceptance limits.")


def validate_review(config: dict[str, Any]) -> None:
    if config.get("status") != "REVIEWED_FABRICATION_TOLERANCE_INPUT":
        raise ToleranceInputError("status must be REVIEWED_FABRICATION_TOLERANCE_INPUT.")
    if config.get("model_authorized") is not True:
        raise ToleranceInputError("model_authorized must be true after review.")
    review = config.get("review") or {}
    for key in ("geometry_reviewed", "tolerance_sources_reviewed"):
        if review.get(key) is not True:
            raise ToleranceInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise ToleranceInputError(f"review.{key} is required.")


def run(config: dict[str, Any]) -> dict[str, Any]:
    validate_review(config)
    settings = config.get("monte_carlo") or {}
    count = int(settings.get("sample_count", 0))
    seed = int(settings.get("random_seed", 619))
    if count < 1000:
        raise ToleranceInputError("monte_carlo.sample_count must be at least 1000.")
    dimensions = config.get("dimensions")
    if not isinstance(dimensions, list) or not dimensions:
        raise ToleranceInputError("dimensions must be a non-empty list.")
    names: list[str] = []
    for index, item in enumerate(dimensions):
        validate_dimension(item, index)
        if item["name"] in names:
            raise ToleranceInputError(f"Dimension names must be unique: {item['name']}")
        names.append(item["name"])
    correlation = validate_correlation(dimensions, config.get("correlation_model"))
    rng = np.random.default_rng(seed)
    if correlation is None:
        uniforms = rng.random((count, len(dimensions)))
    else:
        matrix = np.asarray(correlation["matrix"], dtype=float)
        values, vectors = np.linalg.eigh(matrix)
        root = vectors @ np.diag(np.sqrt(np.clip(values, 0.0, None)))
        latent = rng.standard_normal((count, len(dimensions))) @ root.T
        uniforms = np.clip(ndtr(latent), np.finfo(float).eps, 1.0 - np.finfo(float).eps)

    samples: dict[str, np.ndarray] = {}
    rows = []
    for column, item in enumerate(dimensions):
        u = uniforms[:, column]
        kind = item["distribution"]
        if kind == "normal":
            values = float(item["mean"]) + float(item["standard_deviation"]) * ndtri(u)
        elif kind == "uniform":
            values = float(item["low"]) + (float(item["high"]) - float(item["low"])) * u
        else:
            values = np.full(count, float(item["value"]), dtype=float)
        samples[item["name"]] = values
        row: dict[str, Any] = {
            "name": item["name"], "unit": item["unit"], "distribution": kind,
            "source": item["source"], "mean": float(np.mean(values)),
            "standard_deviation": float(np.std(values, ddof=1)) if count > 1 else 0.0,
            "p05": float(np.percentile(values, 5)),
            "median": float(np.percentile(values, 50)),
            "p95": float(np.percentile(values, 95)),
            "minimum_sampled": float(np.min(values)),
            "maximum_sampled": float(np.max(values)),
        }
        if item.get("acceptance_min") is not None:
            accepted = (values >= float(item["acceptance_min"])) & (values <= float(item["acceptance_max"]))
            row["dimension_conformance_fraction"] = float(np.mean(accepted))
        rows.append(row)

    sample_correlation: list[list[float | None]] = []
    ordered = [samples[name] for name in names]
    for left in ordered:
        row: list[float | None] = []
        for right in ordered:
            if np.std(left) == 0 or np.std(right) == 0:
                row.append(None)
            else:
                row.append(float(np.corrcoef(left, right)[0, 1]))
        sample_correlation.append(row)

    if all(item.get("acceptance_min") is not None for item in dimensions):
        accepted_all = np.ones(count, dtype=bool)
        for item in dimensions:
            values = samples[item["name"]]
            accepted_all &= (values >= float(item["acceptance_min"])) & (values <= float(item["acceptance_max"]))
        joint_conformance = float(np.mean(accepted_all))
    else:
        joint_conformance = None

    return {
        "status": "GEOMETRY_TOLERANCE_MONTE_CARLO_COMPLETED",
        "classification": config.get("input_classification", "UNSPECIFIED_REVIEWED_INPUT"),
        "monte_carlo": {"sample_count": count, "random_seed": seed},
        "correlation_model": correlation,
        "sample_pearson_correlation_matrix": sample_correlation,
        "dimension_statistics": rows,
        "joint_geometric_conformance_fraction": joint_conformance,
        "interpretation": "Geometric acceptance screen only; not fabrication yield and not optical/quantum performance.",
        "limitations": [
            "Input distributions and dimensional acceptance windows are supplied by the user and are not inferred.",
            "A Gaussian copula captures only the supplied dependence structure; it does not model process drift or spatial correlations.",
            "Conformance fraction is not production yield because defects, metrology error, process dependencies and downstream assembly are omitted.",
            "Optical and quantum performance must be evaluated by the relevant electromagnetic and protocol models."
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
        report = run(json.loads(raw.decode("utf-8")))
    except (ToleranceInputError, KeyError, TypeError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({"status": "PASS_FAIL_CLOSED_TOLERANCE_TEMPLATE",
                              "configuration_sha256": digest, "simulation_executed": False,
                              "reason": str(exc)}, indent=2))
            return 0
        print(json.dumps({"status": "BLOCKED_INCOMPLETE_TOLERANCE_INPUT",
                          "configuration_sha256": digest, "reason": str(exc)}, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected fabrication-tolerance template to remain blocked.")
    report["configuration_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

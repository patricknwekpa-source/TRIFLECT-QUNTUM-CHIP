#!/usr/bin/env python3
"""Monte Carlo propagation for TRIFLECT system success and gate-fidelity factors.

Success probabilities are multiplied into an end-to-end per-attempt success
probability. Gate fidelities are sampled/reported separately: they are not
multiplied into event probability and are not assumed to compose as scalars.
The default template is intentionally incomplete and fail-closed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.special import betaincinv, ndtr, ndtri

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "system_robustness_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "system_robustness" / "summary.json"


class RobustnessInputError(ValueError):
    """Raised when reviewed system distributions are missing or invalid."""


def validate_review(config: dict[str, Any]) -> None:
    if config.get("status") != "REVIEWED_SYSTEM_ROBUSTNESS_INPUT":
        raise RobustnessInputError("status must be REVIEWED_SYSTEM_ROBUSTNESS_INPUT.")
    if config.get("model_authorized") is not True:
        raise RobustnessInputError("model_authorized must be true after architecture/input review.")
    require_assumption = config.get("independence_assumption")
    if not isinstance(require_assumption, str) or not require_assumption.strip():
        raise RobustnessInputError("independence_assumption must document the factor-correlation assumption.")
    review = config.get("review") or {}
    for key in ("architecture_reviewed", "distribution_sources_reviewed"):
        if review.get(key) is not True:
            raise RobustnessInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise RobustnessInputError(f"review.{key} is required.")


def validate_factor(factor: Any, index: int, group: str) -> None:
    if not isinstance(factor, dict):
        raise RobustnessInputError(f"{group}[{index}] must be an object.")
    if not factor.get("name") or not factor.get("source"):
        raise RobustnessInputError(f"{group}[{index}] requires name and source.")
    kind = factor.get("distribution")
    if kind == "uniform":
        low, high = float(factor["low"]), float(factor["high"])
        if not math.isfinite(low) or not math.isfinite(high) or not 0 <= low <= high <= 1:
            raise RobustnessInputError(f"{group}[{index}] uniform bounds must satisfy 0 <= low <= high <= 1.")
    elif kind == "normal_bounded":
        mean, std = float(factor["mean"]), float(factor["standard_deviation"])
        low, high = float(factor["low"]), float(factor["high"])
        if not all(math.isfinite(value) for value in (mean, std, low, high)) or not 0 <= low <= high <= 1 or not low <= mean <= high or std < 0:
            raise RobustnessInputError(f"{group}[{index}] has invalid bounded-normal parameters.")
    elif kind == "beta_scaled":
        alpha, beta = float(factor["alpha"]), float(factor["beta"])
        low, high = float(factor["low"]), float(factor["high"])
        if not all(math.isfinite(value) for value in (alpha, beta, low, high)) or alpha <= 0 or beta <= 0 or not 0 <= low < high <= 1:
            raise RobustnessInputError(f"{group}[{index}] has invalid scaled-beta parameters.")
    elif kind == "constant":
        value = float(factor["value"])
        if not math.isfinite(value) or not 0 <= value <= 1:
            raise RobustnessInputError(f"{group}[{index}] constant value must lie in [0,1].")
    else:
        raise RobustnessInputError(
            f"{group}[{index}] distribution must be uniform, normal_bounded, beta_scaled or constant."
        )


def draw_factor(rng: np.random.Generator, factor: dict[str, Any], count: int) -> np.ndarray:
    kind = factor["distribution"]
    if kind == "uniform":
        return rng.uniform(float(factor["low"]), float(factor["high"]), count)
    if kind == "normal_bounded":
        values = rng.normal(float(factor["mean"]), float(factor["standard_deviation"]), count)
        return np.clip(values, float(factor["low"]), float(factor["high"]))
    if kind == "beta_scaled":
        low, high = float(factor["low"]), float(factor["high"])
        return low + (high - low) * rng.beta(float(factor["alpha"]), float(factor["beta"]), count)
    if kind == "constant":
        return np.full(count, float(factor["value"]), dtype=float)
    raise RobustnessInputError(f"Unsupported distribution: {kind}")


def validate_correlation_model(factors: list[dict[str, Any]], model: Any) -> dict[str, Any] | None:
    """Validate a Gaussian-copula correlation model for success factors."""
    if model is None:
        return None
    if not isinstance(model, dict) or model.get("method") != "gaussian_copula":
        raise RobustnessInputError("correlation_model must be null or use method='gaussian_copula'.")
    names = model.get("factor_names")
    if not isinstance(names, list) or names != [factor["name"] for factor in factors]:
        raise RobustnessInputError("correlation_model.factor_names must exactly match success_factors order.")
    matrix = np.asarray(model.get("matrix"), dtype=float)
    size = len(factors)
    if matrix.shape != (size, size) or not np.all(np.isfinite(matrix)):
        raise RobustnessInputError(f"correlation_model.matrix must be a finite {size}x{size} matrix.")
    if not np.allclose(matrix, matrix.T, atol=1e-10, rtol=0):
        raise RobustnessInputError("correlation_model.matrix must be symmetric.")
    if not np.allclose(np.diag(matrix), np.ones(size), atol=1e-10, rtol=0):
        raise RobustnessInputError("correlation_model.matrix must have a unit diagonal.")
    if np.max(np.abs(matrix)) > 1.0 + 1e-10 or np.min(np.linalg.eigvalsh(matrix)) < -1e-10:
        raise RobustnessInputError("correlation_model.matrix must be positive semidefinite with entries in [-1,1].")
    return {"method": "gaussian_copula", "factor_names": list(names), "matrix": matrix.tolist()}


def draw_success_factors(
    rng: np.random.Generator,
    factors: list[dict[str, Any]],
    count: int,
    correlation_model: dict[str, Any] | None,
) -> dict[str, np.ndarray]:
    """Draw marginal distributions independently or through a Gaussian copula.

    The supplied matrix is the latent Gaussian correlation matrix. Nonlinear
    marginal transforms need not preserve the same Pearson correlations.
    """
    if correlation_model is None:
        return {factor["name"]: draw_factor(rng, factor, count) for factor in factors}
    matrix = np.asarray(correlation_model["matrix"], dtype=float)
    eigenvalues, eigenvectors = np.linalg.eigh(matrix)
    root = eigenvectors @ np.diag(np.sqrt(np.clip(eigenvalues, 0.0, None)))
    latent = rng.standard_normal((count, len(factors))) @ root.T
    uniforms = np.clip(ndtr(latent), np.finfo(float).eps, 1.0 - np.finfo(float).eps)
    draws: dict[str, np.ndarray] = {}
    for index, factor in enumerate(factors):
        u = uniforms[:, index]
        kind = factor["distribution"]
        if kind == "uniform":
            low, high = float(factor["low"]), float(factor["high"])
            values = low + (high - low) * u
        elif kind == "normal_bounded":
            values = np.clip(
                float(factor["mean"]) + float(factor["standard_deviation"]) * ndtri(u),
                float(factor["low"]), float(factor["high"]),
            )
        elif kind == "beta_scaled":
            low, high = float(factor["low"]), float(factor["high"])
            values = low + (high - low) * betaincinv(
                float(factor["alpha"]), float(factor["beta"]), u
            )
        elif kind == "constant":
            values = np.full(count, float(factor["value"]), dtype=float)
        else:
            raise RobustnessInputError(f"Unsupported distribution: {kind}")
        draws[factor["name"]] = np.asarray(values, dtype=float)
    return draws


def stats(values: np.ndarray) -> dict[str, float]:
    return {
        "mean": float(np.mean(values)),
        "standard_deviation": float(np.std(values, ddof=1)) if values.size > 1 else 0.0,
        "median": float(np.percentile(values, 50)),
        "fifth_percentile": float(np.percentile(values, 5)),
        "ninety_fifth_percentile": float(np.percentile(values, 95)),
        "minimum_sampled": float(np.min(values)),
        "maximum_sampled": float(np.max(values)),
    }


def sensitivity_correlation(samples: np.ndarray, outcome: np.ndarray) -> float | None:
    if samples.size == 0 or np.std(samples) == 0 or np.std(outcome) == 0:
        return None
    return float(np.corrcoef(samples, outcome)[0, 1])


def run(config: dict[str, Any]) -> dict[str, Any]:
    validate_review(config)
    settings = config.get("monte_carlo") or {}
    count = int(settings.get("sample_count", 0))
    seed = int(settings.get("random_seed", 619))
    if count < 1000:
        raise RobustnessInputError("sample_count must be at least 1000 for this uncertainty screen.")
    success_factors = config.get("success_factors")
    if not isinstance(success_factors, list) or not success_factors:
        raise RobustnessInputError("success_factors must be a non-empty list.")
    gate_factors = config.get("gate_fidelity_factors") or []
    if not isinstance(gate_factors, list):
        raise RobustnessInputError("gate_fidelity_factors must be a list or null.")
    names = []
    for group_name, group in (("success_factors", success_factors), ("gate_fidelity_factors", gate_factors)):
        for index, factor in enumerate(group):
            validate_factor(factor, index, group_name)
            if factor["name"] in names:
                raise RobustnessInputError(f"Factor names must be unique; duplicate: {factor['name']}")
            names.append(factor["name"])

    correlation_model = validate_correlation_model(success_factors, config.get("correlation_model"))
    rng = np.random.default_rng(seed)
    success_draws = draw_success_factors(rng, success_factors, count, correlation_model)
    total_success = np.ones(count, dtype=float)
    for values in success_draws.values():
        total_success *= values

    success_rows = []
    for factor in success_factors:
        values = success_draws[factor["name"]]
        success_rows.append({
            "name": factor["name"],
            "source": factor["source"],
            "distribution": factor["distribution"],
            **stats(values),
            "pearson_correlation_with_chain_success": sensitivity_correlation(values, total_success),
        })

    gate_rows = []
    for factor in gate_factors:
        values = draw_factor(rng, factor, count)
        gate_rows.append({
            "name": factor["name"],
            "source": factor["source"],
            "distribution": factor["distribution"],
            **stats(values),
        })

    return {
        "status": "SYSTEM_ROBUSTNESS_MONTE_CARLO_COMPLETED",
        "monte_carlo": {"sample_count": count, "random_seed": seed},
        "independence_assumption": config.get("independence_assumption"),
        "correlation_model": correlation_model,
        "correlation_interpretation": (
            "Gaussian-copula latent correlation; transformed marginal Pearson correlations may differ."
            if correlation_model is not None else
            "Success factors sampled independently; this is only an explicit simplifying assumption."
        ),
        "end_to_end_chain_success_probability_per_attempt": stats(total_success),
        "success_factors": success_rows,
        "gate_fidelity_factors_separate_from_chain_success": gate_rows,
        "limitations": [
            "Each input distribution is user-supplied; the tool does not estimate physical uncertainty from evidence.",
            "Correlated success factors are supported only through a user-supplied Gaussian copula; correlations are not inferred from data.",
            "Gate-fidelity factors are sampled independently and are not included in the success-factor copula.",
            "Success probability is a simple product of the listed conditional stage probabilities.",
            "Gate fidelities are reported separately because average gate fidelities do not generally compose by scalar multiplication.",
            "Pearson correlations are screening sensitivities, not causal attribution or a global variance decomposition.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    config = json.loads(raw.decode("utf-8"))
    digest = hashlib.sha256(raw).hexdigest()
    try:
        report = run(config)
    except (RobustnessInputError, KeyError, TypeError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_ROBUSTNESS_TEMPLATE",
                "configuration_sha256": digest,
                "simulation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_SYSTEM_ROBUSTNESS_INPUT",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected system robustness template to remain blocked.")
    report["configuration_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

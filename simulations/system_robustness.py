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

    rng = np.random.default_rng(seed)
    success_draws: dict[str, np.ndarray] = {
        factor["name"]: draw_factor(rng, factor, count) for factor in success_factors
    }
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
        "end_to_end_chain_success_probability_per_attempt": stats(total_success),
        "success_factors": success_rows,
        "gate_fidelity_factors_separate_from_chain_success": gate_rows,
        "limitations": [
            "Each input distribution is user-supplied; the tool does not estimate physical uncertainty from evidence.",
            "All factors are independently sampled; correlated errors are not represented.",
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

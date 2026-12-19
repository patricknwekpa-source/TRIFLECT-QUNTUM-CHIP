#!/usr/bin/env python3
"""Evidence-gated comparison of TRIFLECT with a conventional spin-photon link.

The comparison requires matched source, detector, wavelength, temperature and
node-separation conditions, plus paired uncertainty scenarios. It reports
heralded Bell-state fidelity and entanglement generation rate separately.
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
DEFAULT_CONFIG = ROOT / "config" / "interconnect_architecture_comparison_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "interconnect_architecture_comparison" / "summary.json"


class ComparisonInputError(ValueError):
    """Raised when the architecture comparison lacks matched reviewed evidence."""


COMMON_CONDITIONS = (
    "spin_species",
    "host_material",
    "operating_wavelength_nm",
    "operating_temperature_K",
    "node_separation_m",
    "source_quality_record",
    "detector_configuration_id",
    "detector_calibration_record",
    "target_bell_state",
)


def _finite(value: Any, name: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ComparisonInputError(f"{name} must be a finite number.") from exc
    if not math.isfinite(result):
        raise ComparisonInputError(f"{name} must be finite.")
    return result


def validate_common_conditions(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ComparisonInputError("common_conditions must be an object.")
    missing = [key for key in COMMON_CONDITIONS if value.get(key) in (None, "")]
    if missing:
        raise ComparisonInputError(f"Missing matched comparison conditions: {missing}.")
    for key in ("operating_wavelength_nm", "operating_temperature_K", "node_separation_m"):
        number = _finite(value[key], f"common_conditions.{key}")
        if number < 0 or (key == "operating_wavelength_nm" and number <= 0):
            raise ComparisonInputError(f"common_conditions.{key} has an invalid sign.")
    return value


def parse_architecture(name: str, value: Any) -> tuple[list[dict[str, float]], dict[str, Any]]:
    if not isinstance(value, dict):
        raise ComparisonInputError(f"architectures.{name} must be an object.")
    for key in ("architecture_name", "model_version", "result_source", "provenance_record"):
        if not isinstance(value.get(key), str) or not value[key].strip():
            raise ComparisonInputError(f"architectures.{name}.{key} is required.")
    rows = value.get("uncertainty_ensemble")
    if not isinstance(rows, list) or len(rows) < 2:
        raise ComparisonInputError(f"architectures.{name}.uncertainty_ensemble needs at least two paired scenarios.")
    parsed = []
    seen = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ComparisonInputError(f"architectures.{name}.uncertainty_ensemble[{index}] must be an object.")
        scenario_id = row.get("scenario_id")
        if not isinstance(scenario_id, str) or not scenario_id.strip() or scenario_id in seen:
            raise ComparisonInputError(f"architectures.{name} scenario IDs must be unique non-empty strings.")
        seen.add(scenario_id)
        probability = _finite(row.get("herald_probability_per_attempt"), f"{name}[{index}].herald_probability_per_attempt")
        fidelity = _finite(row.get("conditional_bell_state_fidelity"), f"{name}[{index}].conditional_bell_state_fidelity")
        repetition = _finite(row.get("attempt_repetition_rate_hz"), f"{name}[{index}].attempt_repetition_rate_hz")
        if not 0 <= probability <= 1:
            raise ComparisonInputError(f"{name}[{index}] herald probability must lie in [0,1].")
        if not 0 <= fidelity <= 1:
            raise ComparisonInputError(f"{name}[{index}] Bell-state fidelity must lie in [0,1].")
        if repetition <= 0:
            raise ComparisonInputError(f"{name}[{index}] repetition rate must be positive.")
        parsed.append({
            "scenario_id": scenario_id,
            "herald_probability_per_attempt": probability,
            "conditional_bell_state_fidelity": fidelity,
            "attempt_repetition_rate_hz": repetition,
            "entanglement_generation_rate_hz": probability * repetition,
        })
    return parsed, {
        "architecture_name": value["architecture_name"],
        "model_version": value["model_version"],
        "result_source": value["result_source"],
        "provenance_record": value["provenance_record"],
    }


def summarize(values: np.ndarray) -> dict[str, float]:
    return {
        "mean": float(np.mean(values)),
        "standard_deviation": float(np.std(values, ddof=1)),
        "fifth_percentile": float(np.percentile(values, 5)),
        "median": float(np.percentile(values, 50)),
        "ninety_fifth_percentile": float(np.percentile(values, 95)),
        "minimum": float(np.min(values)),
        "maximum": float(np.max(values)),
    }


def analyze(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_INTERCONNECT_ARCHITECTURE_COMPARISON":
        raise ComparisonInputError("status must be REVIEWED_INTERCONNECT_ARCHITECTURE_COMPARISON.")
    if config.get("model_authorized") is not True:
        raise ComparisonInputError("model_authorized must be true after comparison review.")
    review = config.get("review") or {}
    for key in ("conditions_matched", "baseline_reviewed", "models_reviewed", "uncertainty_method_reviewed"):
        if review.get(key) is not True:
            raise ComparisonInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not isinstance(review.get(key), str) or not review[key].strip():
            raise ComparisonInputError(f"review.{key} is required.")

    conditions = validate_common_conditions(config.get("common_conditions"))
    architectures = config.get("architectures")
    if not isinstance(architectures, dict) or set(architectures) != {"triflect", "conventional"}:
        raise ComparisonInputError("architectures must contain exactly triflect and conventional.")
    triflect_rows, triflect_meta = parse_architecture("triflect", architectures["triflect"])
    conventional_rows, conventional_meta = parse_architecture("conventional", architectures["conventional"])

    tri_ids = [row["scenario_id"] for row in triflect_rows]
    conventional_ids = [row["scenario_id"] for row in conventional_rows]
    if tri_ids != conventional_ids:
        raise ComparisonInputError(
            "TRIFLECT and conventional uncertainty ensembles must use identical paired scenario IDs and ordering."
        )

    tri_rate = np.asarray([row["entanglement_generation_rate_hz"] for row in triflect_rows])
    conv_rate = np.asarray([row["entanglement_generation_rate_hz"] for row in conventional_rows])
    tri_fid = np.asarray([row["conditional_bell_state_fidelity"] for row in triflect_rows])
    conv_fid = np.asarray([row["conditional_bell_state_fidelity"] for row in conventional_rows])
    tri_prob = np.asarray([row["herald_probability_per_attempt"] for row in triflect_rows])
    conv_prob = np.asarray([row["herald_probability_per_attempt"] for row in conventional_rows])

    delta_rate = tri_rate - conv_rate
    delta_fidelity = tri_fid - conv_fid
    tri_dominates = bool(np.all(delta_rate >= -1e-12) and np.all(delta_fidelity >= -1e-12)
                         and (np.any(delta_rate > 1e-12) or np.any(delta_fidelity > 1e-12)))
    conventional_dominates = bool(np.all(delta_rate <= 1e-12) and np.all(delta_fidelity <= 1e-12)
                                 and (np.any(delta_rate < -1e-12) or np.any(delta_fidelity < -1e-12)))
    if tri_dominates:
        verdict = "TRIFLECT_PARETO_DOMINATES_IN_ALL_PAIRED_SCENARIOS"
    elif conventional_dominates:
        verdict = "CONVENTIONAL_PARETO_DOMINATES_IN_ALL_PAIRED_SCENARIOS"
    elif float(np.mean(delta_rate)) > 0 and float(np.mean(delta_fidelity)) < 0:
        verdict = "TRIFLECT_RATE_ADVANTAGE_WITH_FIDELITY_TRADEOFF"
    elif float(np.mean(delta_rate)) < 0 and float(np.mean(delta_fidelity)) > 0:
        verdict = "TRIFLECT_FIDELITY_ADVANTAGE_WITH_RATE_TRADEOFF"
    else:
        verdict = "NO_UNIFORM_ARCHITECTURAL_DOMINANCE"

    tri_rate_mean = float(np.mean(tri_rate))
    conv_rate_mean = float(np.mean(conv_rate))
    return {
        "status": "INTERCONNECT_ARCHITECTURE_COMPARISON_COMPLETED",
        "comparison_scope": "heralded remote spin-spin entanglement generation; not logical gate fidelity",
        "common_conditions": conditions,
        "architectures": {
            "triflect": {
                **triflect_meta,
                "herald_probability_per_attempt": summarize(tri_prob),
                "conditional_bell_state_fidelity": summarize(tri_fid),
                "entanglement_generation_rate_hz": summarize(tri_rate),
            },
            "conventional": {
                **conventional_meta,
                "herald_probability_per_attempt": summarize(conv_prob),
                "conditional_bell_state_fidelity": summarize(conv_fid),
                "entanglement_generation_rate_hz": summarize(conv_rate),
            },
        },
        "paired_differences_triflect_minus_conventional": {
            "herald_probability_per_attempt": summarize(tri_prob - conv_prob),
            "conditional_bell_state_fidelity": summarize(delta_fidelity),
            "entanglement_generation_rate_hz": summarize(delta_rate),
            "fraction_of_scenarios_triflect_higher_rate": float(np.mean(delta_rate > 0)),
            "fraction_of_scenarios_triflect_higher_fidelity": float(np.mean(delta_fidelity > 0)),
        },
        "mean_entanglement_rate_ratio_triflect_over_conventional": (
            tri_rate_mean / conv_rate_mean if conv_rate_mean > 0 else None
        ),
        "paired_scenario_verdict": verdict,
        "scenario_count": len(triflect_rows),
        "uncertainty_interpretation": (
            "Percentiles describe the supplied paired scenario ensemble. They are not statistical confidence "
            "intervals unless the input ensemble is itself generated from a justified probability model."
        ),
        "fidelity_boundary": (
            "Conditional Bell-state fidelity is a state metric. This comparison does not establish logical "
            "average gate fidelity; that requires a separately specified target gate and process characterization."
        ),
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
        report = analyze(json.loads(raw.decode("utf-8")))
    except (ComparisonInputError, TypeError, KeyError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_COMPARISON_TEMPLATE",
                "configuration_sha256": digest,
                "simulation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_COMPARISON_INPUT",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the blank architecture-comparison template to remain blocked.")
    report["configuration_sha256"] = digest
    report["configuration_path"] = str(args.config.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

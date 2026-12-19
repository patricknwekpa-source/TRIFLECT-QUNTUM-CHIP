#!/usr/bin/env python3
"""Quantum gate/channel fidelity analysis from reviewed target and Kraus operators.

Computes normalized-Choi process fidelity, exact average gate fidelity,
sampled Haar-state fidelity statistics, trace-preservation and Choi-positivity
checks, plus an explicitly labelled leakage-adjusted metric. A channel must be
supplied as a complete CPTP Kraus set on the computational subspace.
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
DEFAULT_CONFIG = ROOT / "config" / "quantum_gate_fidelity_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "quantum_gate_fidelity" / "summary.json"


class GateFidelityInputError(ValueError):
    """Raised when target-gate or quantum-channel data are incomplete/invalid."""


def parse_complex(value: Any, shape: tuple[int, ...], name: str) -> np.ndarray:
    try:
        array = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise GateFidelityInputError(f"{name} must be a numeric array.") from exc
    if array.shape == shape + (2,):
        result = array[..., 0] + 1j * array[..., 1]
    elif array.shape == shape:
        result = array.astype(complex)
    else:
        raise GateFidelityInputError(
            f"{name} must have shape {shape} (real) or {shape + (2,)} ([real,imag])."
        )
    if not np.all(np.isfinite(result)):
        raise GateFidelityInputError(f"{name} contains non-finite entries.")
    return result


def require_unitary(matrix: np.ndarray, name: str, tolerance: float = 1e-8) -> None:
    identity = np.eye(matrix.shape[0], dtype=complex)
    if not np.allclose(matrix.conj().T @ matrix, identity, atol=tolerance, rtol=0):
        raise GateFidelityInputError(f"{name} is not unitary within tolerance {tolerance:g}.")


def parse_kraus(values: Any, dimension: int, name: str = "kraus_operators") -> list[np.ndarray]:
    if not isinstance(values, list) or not values:
        raise GateFidelityInputError(f"{name} must be a non-empty list of square Kraus matrices.")
    result = []
    for index, value in enumerate(values):
        result.append(parse_complex(value, (dimension, dimension), f"{name}[{index}]"))
    return result


def channel_completeness(kraus: list[np.ndarray]) -> tuple[np.ndarray, float]:
    dimension = kraus[0].shape[1]
    completeness = sum((operator.conj().T @ operator for operator in kraus),
                       np.zeros((dimension, dimension), dtype=complex))
    error = float(np.linalg.norm(completeness - np.eye(dimension), ord=2))
    return completeness, error


def normalized_choi(kraus: list[np.ndarray]) -> np.ndarray:
    """Return normalized Choi state J = sum |K_i>><<K_i| / d."""
    dimension = kraus[0].shape[1]
    choi = np.zeros((dimension * dimension, dimension * dimension), dtype=complex)
    for operator in kraus:
        vector = operator.reshape(-1, order="F") / math.sqrt(dimension)
        choi += np.outer(vector, vector.conj())
    return (choi + choi.conj().T) / 2


def process_fidelity(kraus: list[np.ndarray], target: np.ndarray) -> float:
    """Normalized-Choi overlap F_process = sum |Tr(U†K_i)|² / d²."""
    dimension = target.shape[0]
    return float(sum(abs(np.trace(target.conj().T @ operator)) ** 2 for operator in kraus)
                 / (dimension ** 2))


def average_gate_fidelity(process: float, dimension: int) -> float:
    return float((dimension * process + 1.0) / (dimension + 1.0))


def apply_channel(kraus: list[np.ndarray], density: np.ndarray) -> np.ndarray:
    output = sum((operator @ density @ operator.conj().T for operator in kraus),
                 np.zeros_like(density, dtype=complex))
    return (output + output.conj().T) / 2


def pure_state_fidelity(target_state: np.ndarray, density: np.ndarray) -> float:
    return float(np.vdot(target_state, density @ target_state).real)


def sampled_state_fidelities(
    kraus: list[np.ndarray],
    target: np.ndarray,
    count: int,
    seed: int,
) -> np.ndarray:
    if count < 1:
        raise GateFidelityInputError("haar_state_count must be positive.")
    rng = np.random.default_rng(seed)
    dimension = target.shape[0]
    values = np.empty(count, dtype=float)
    for sample_index in range(count):
        state = rng.normal(size=dimension) + 1j * rng.normal(size=dimension)
        norm = np.linalg.norm(state)
        if norm <= 0:
            raise RuntimeError("Haar random state generator produced a zero vector.")
        state /= norm
        ideal = target @ state
        actual = apply_channel(kraus, np.outer(state, state.conj()))
        values[sample_index] = pure_state_fidelity(ideal, actual)
    return values


def analyse_channel(
    target: np.ndarray,
    kraus: list[np.ndarray],
    leakage_probability: float,
    haar_state_count: int,
    random_seed: int,
) -> dict[str, Any]:
    dimension = target.shape[0]
    if not 0.0 <= leakage_probability <= 1.0:
        raise GateFidelityInputError("leakage_probability must lie in [0,1].")
    completeness, tp_error = channel_completeness(kraus)
    if tp_error > 1e-7:
        raise GateFidelityInputError(
            f"Kraus set is not trace preserving (spectral-norm error={tp_error:.3g}); "
            "provide a complete computational-subspace CPTP channel."
        )

    choi = normalized_choi(kraus)
    choi_eigenvalues = np.linalg.eigvalsh(choi)
    minimum_choi_eigenvalue = float(choi_eigenvalues.min())
    if minimum_choi_eigenvalue < -1e-9:
        raise GateFidelityInputError("Normalized Choi matrix is not positive semidefinite.")

    f_process = process_fidelity(kraus, target)
    f_average = average_gate_fidelity(f_process, dimension)
    sampled = sampled_state_fidelities(kraus, target, haar_state_count, random_seed)
    effective_fidelity = (1.0 - leakage_probability) * f_average
    return {
        "computational_dimension": dimension,
        "kraus_operator_count": len(kraus),
        "trace_preservation": {
            "spectral_norm_error": tp_error,
            "minimum_completeness_eigenvalue": float(np.linalg.eigvalsh(completeness).min()),
            "maximum_completeness_eigenvalue": float(np.linalg.eigvalsh(completeness).max()),
            "passes_1e-7_tolerance": tp_error <= 1e-7,
        },
        "choi_positivity": {
            "minimum_normalized_choi_eigenvalue": minimum_choi_eigenvalue,
            "trace": float(np.trace(choi).real),
            "passes_1e-9_tolerance": minimum_choi_eigenvalue >= -1e-9,
        },
        "process_fidelity_normalized_choi": f_process,
        "average_gate_fidelity": f_average,
        "average_gate_infidelity": 1.0 - f_average,
        "leakage_probability_external_input": leakage_probability,
        "leakage_adjusted_average_gate_fidelity": effective_fidelity,
        "leakage_adjusted_gate_error": 1.0 - effective_fidelity,
        "leakage_metric_assumption": (
            "Leakage is orthogonal to the target computational output; adjusted fidelity "
            "is (1 - leakage_probability) * computational-subspace average gate fidelity."
        ),
        "haar_state_fidelity_sampling": {
            "state_count": int(haar_state_count),
            "random_seed": int(random_seed),
            "mean": float(np.mean(sampled)),
            "standard_deviation": float(np.std(sampled, ddof=1)) if len(sampled) > 1 else 0.0,
            "fifth_percentile": float(np.percentile(sampled, 5)),
            "minimum_sampled": float(np.min(sampled)),
            "maximum_sampled": float(np.max(sampled)),
            "warning": "Minimum sampled fidelity is not a certified worst-case gate fidelity.",
        },
    }


def summarize(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_GATE_CHARACTERIZATION_INPUT":
        raise GateFidelityInputError("status must be REVIEWED_GATE_CHARACTERIZATION_INPUT.")
    if config.get("model_authorized") is not True:
        raise GateFidelityInputError("model_authorized must be true after gate/channel review.")
    review = config.get("review") or {}
    for key in ("channel_reviewed", "target_gate_reviewed", "leakage_model_reviewed"):
        if review.get(key) is not True:
            raise GateFidelityInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise GateFidelityInputError(f"review.{key} is required.")
    provenance = config.get("provenance") or {}
    for key in ("process_tomography_or_model_source", "calibration_record", "sample_or_device_id", "operating_point"):
        if not provenance.get(key):
            raise GateFidelityInputError(f"provenance.{key} is required.")

    dimension = int(config.get("computational_dimension", 0))
    if dimension < 2 or dimension > 64:
        raise GateFidelityInputError("computational_dimension must be between 2 and 64.")
    target = parse_complex(config.get("target_unitary"), (dimension, dimension), "target_unitary")
    require_unitary(target, "target_unitary")
    kraus = parse_kraus(config.get("kraus_operators"), dimension)
    state_sampling = config.get("state_sampling") or {}
    state_count = int(state_sampling.get("haar_state_count", 2000))
    seed = int(state_sampling.get("random_seed", 619))
    leakage = float(config.get("leakage_probability"))
    base = analyse_channel(target, kraus, leakage, state_count, seed)

    uncertainty = config.get("uncertainty_ensemble")
    uncertainty_summary = None
    if uncertainty is not None:
        if not isinstance(uncertainty, list) or not uncertainty:
            raise GateFidelityInputError("uncertainty_ensemble must be null or a non-empty list.")
        samples = []
        for index, sample in enumerate(uncertainty):
            if not isinstance(sample, dict):
                raise GateFidelityInputError(f"uncertainty_ensemble[{index}] must be an object.")
            sample_kraus = parse_kraus(sample.get("kraus_operators"), dimension,
                                       f"uncertainty_ensemble[{index}].kraus_operators")
            sample_leakage = float(sample.get("leakage_probability", leakage))
            metrics = analyse_channel(target, sample_kraus, sample_leakage, state_count, seed + index + 1)
            samples.append({
                "sample_index": index,
                "process_fidelity": metrics["process_fidelity_normalized_choi"],
                "average_gate_fidelity": metrics["average_gate_fidelity"],
                "leakage_adjusted_average_gate_fidelity": metrics["leakage_adjusted_average_gate_fidelity"],
                "average_gate_infidelity": metrics["average_gate_infidelity"],
            })
        fidelities = np.asarray([row["average_gate_fidelity"] for row in samples])
        adjusted = np.asarray([row["leakage_adjusted_average_gate_fidelity"] for row in samples])
        uncertainty_summary = {
            "sample_count": len(samples),
            "average_gate_fidelity_mean": float(np.mean(fidelities)),
            "average_gate_fidelity_standard_deviation": float(np.std(fidelities, ddof=1)) if len(fidelities) > 1 else 0.0,
            "average_gate_fidelity_fifth_percentile": float(np.percentile(fidelities, 5)),
            "leakage_adjusted_average_gate_fidelity_mean": float(np.mean(adjusted)),
            "leakage_adjusted_average_gate_fidelity_fifth_percentile": float(np.percentile(adjusted, 5)),
            "samples": samples,
        }

    return {
        "status": "QUANTUM_GATE_FIDELITY_ANALYSIS_COMPLETED",
        "gate_name": config.get("gate_name"),
        "provenance": provenance,
        "metrics": base,
        "uncertainty_ensemble": uncertainty_summary,
        "interpretation": [
            "Process fidelity is the overlap of the normalized experimental/model Choi state with the ideal target-unitary Choi state.",
            "Average gate fidelity is exactly related to process fidelity for a trace-preserving channel: F_avg = (d*F_process + 1)/(d+1).",
            "Leakage-adjusted fidelity assumes leaked population is orthogonal to the target computational output and uses the separately supplied leakage probability.",
            "Haar sampling reports typical/worst sampled pure-state outputs but does not certify a mathematical minimum over all input states.",
            "This is a model/process-characterization calculation, not a randomized-benchmarking measurement unless the supplied channel was reconstructed from a documented RB/tomography procedure.",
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
        report = summarize(config)
    except (GateFidelityInputError, TypeError, KeyError, ValueError, np.linalg.LinAlgError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_GATE_FIDELITY_TEMPLATE",
                "configuration_sha256": digest,
                "simulation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_GATE_FIDELITY_INPUT",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the gate-fidelity template to be blocked.")
    report["configuration_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Outcome-resolved fidelity analysis for a heralded two-qubit TRIFLECT gate.

The accepted event maps are completely-positive and trace-nonincreasing on the
computational subspace. Separate leakage effects account for heralded events
whose output lies outside that subspace. Feed-forward is assumed to have already
mapped every accepted detector outcome into the same logical output frame.

This is NOT the Bell-state fidelity of a remote entanglement-generation primitive.
A concrete target two-qubit unitary and reviewed process data are mandatory.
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
DEFAULT_CONFIG = ROOT / "config" / "triflect_heralded_gate_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "triflect_heralded_gate_fidelity" / "summary.json"


class HeraldedGateInputError(ValueError):
    """Raised when the target gate or heralded process data are incomplete/invalid."""


def parse_complex(value: Any, shape: tuple[int, ...], name: str) -> np.ndarray:
    try:
        arr = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise HeraldedGateInputError(f"{name} must be a finite numeric array.") from exc
    if arr.shape == shape + (2,):
        result = arr[..., 0] + 1j * arr[..., 1]
    elif arr.shape == shape:
        result = arr.astype(complex)
    else:
        raise HeraldedGateInputError(
            f"{name} must have shape {shape}, or {shape + (2,)} for [real, imaginary]."
        )
    if not np.all(np.isfinite(result)):
        raise HeraldedGateInputError(f"{name} contains non-finite entries.")
    return result


def require_hermitian(matrix: np.ndarray, name: str, tolerance: float = 1e-9) -> None:
    if not np.allclose(matrix, matrix.conj().T, atol=tolerance, rtol=0):
        raise HeraldedGateInputError(f"{name} must be Hermitian.")


def positive_effect(matrix: np.ndarray, name: str, tolerance: float = 1e-9) -> np.ndarray:
    require_hermitian(matrix, name)
    hermitian = (matrix + matrix.conj().T) / 2
    eigenvalues = np.linalg.eigvalsh(hermitian)
    if float(eigenvalues.min()) < -tolerance:
        raise HeraldedGateInputError(
            f"{name} must be positive semidefinite; minimum eigenvalue={eigenvalues.min():.4g}."
        )
    return hermitian


def require_unitary(matrix: np.ndarray, name: str, tolerance: float = 1e-8) -> None:
    if not np.allclose(matrix.conj().T @ matrix, np.eye(matrix.shape[0]), atol=tolerance, rtol=0):
        raise HeraldedGateInputError(f"{name} must be unitary.")


def parse_kraus(values: Any, dimension: int, name: str) -> list[np.ndarray]:
    if not isinstance(values, list) or not values:
        raise HeraldedGateInputError(f"{name} must be a non-empty list of Kraus matrices.")
    return [
        parse_complex(value, (dimension, dimension), f"{name}[{index}]")
        for index, value in enumerate(values)
    ]


def kraus_effect(kraus: list[np.ndarray], dimension: int) -> np.ndarray:
    result = sum(
        (operator.conj().T @ operator for operator in kraus),
        np.zeros((dimension, dimension), dtype=complex),
    )
    return (result + result.conj().T) / 2


def choi_subchannel(kraus: list[np.ndarray], dimension: int) -> np.ndarray:
    """Unnormalized Choi operator J=sum |K_i>><<K_i|/d; trace=p(success|I/d)."""
    result = np.zeros((dimension * dimension, dimension * dimension), dtype=complex)
    for operator in kraus:
        vector = operator.reshape(-1, order="F") / math.sqrt(dimension)
        result += np.outer(vector, vector.conj())
    return (result + result.conj().T) / 2


def process_overlap_numerator(kraus: list[np.ndarray], target: np.ndarray) -> float:
    return float(sum(abs(np.trace(target.conj().T @ operator)) ** 2 for operator in kraus))


def state_independent_effect(effect: np.ndarray, tolerance: float = 1e-8) -> tuple[bool, float]:
    dimension = effect.shape[0]
    average = float(np.trace(effect).real / dimension)
    deviation = float(np.linalg.norm(effect - average * np.eye(dimension), ord=2))
    return deviation <= tolerance * max(1.0, abs(average)), deviation


def haar_statistics(
    target: np.ndarray,
    kraus: list[np.ndarray],
    herald_effect: np.ndarray,
    computational_effect: np.ndarray,
    count: int,
    seed: int,
) -> dict[str, Any]:
    if count < 100:
        raise HeraldedGateInputError("haar_state_count must be at least 100.")
    rng = np.random.default_rng(seed)
    dimension = target.shape[0]
    herald_probabilities = np.empty(count, dtype=float)
    conditional_fidelities = np.empty(count, dtype=float)
    computational_probabilities = np.empty(count, dtype=float)
    computational_fidelities = np.empty(count, dtype=float)

    for index in range(count):
        state = rng.normal(size=dimension) + 1j * rng.normal(size=dimension)
        state /= np.linalg.norm(state)
        density = np.outer(state, state.conj())
        p_herald = max(0.0, float(np.trace(herald_effect @ density).real))
        p_comp = max(0.0, float(np.trace(computational_effect @ density).real))
        numerator = 0.0
        for operator in kraus:
            amplitude = np.vdot(state, target.conj().T @ operator @ state)
            numerator += float(abs(amplitude) ** 2)
        herald_probabilities[index] = p_herald
        computational_probabilities[index] = p_comp
        conditional_fidelities[index] = numerator / p_herald if p_herald > 1e-15 else np.nan
        computational_fidelities[index] = numerator / p_comp if p_comp > 1e-15 else np.nan

    finite_herald = np.isfinite(conditional_fidelities)
    finite_comp = np.isfinite(computational_fidelities)
    weighted_herald = (
        float(np.sum(herald_probabilities[finite_herald] * conditional_fidelities[finite_herald])
              / np.sum(herald_probabilities[finite_herald]))
        if np.any(finite_herald) and np.sum(herald_probabilities[finite_herald]) > 0 else None
    )
    weighted_comp = (
        float(np.sum(computational_probabilities[finite_comp] * computational_fidelities[finite_comp])
              / np.sum(computational_probabilities[finite_comp]))
        if np.any(finite_comp) and np.sum(computational_probabilities[finite_comp]) > 0 else None
    )
    return {
        "state_count": count,
        "random_seed": seed,
        "herald_probability_mean": float(np.mean(herald_probabilities)),
        "herald_probability_fifth_percentile": float(np.percentile(herald_probabilities, 5)),
        "herald_probability_minimum_sampled": float(np.min(herald_probabilities)),
        "herald_probability_maximum_sampled": float(np.max(herald_probabilities)),
        "conditional_fidelity_given_herald_unweighted_mean": (
            float(np.nanmean(conditional_fidelities)) if np.any(finite_herald) else None
        ),
        "conditional_fidelity_given_herald_success_weighted_mean": weighted_herald,
        "conditional_fidelity_given_computational_output_unweighted_mean": (
            float(np.nanmean(computational_fidelities)) if np.any(finite_comp) else None
        ),
        "conditional_fidelity_given_computational_output_success_weighted_mean": weighted_comp,
        "warning": (
            "Haar-sampled minima are not certified worst-case bounds. Success-weighted "
            "averages are the event-conditioned quantities; unweighted means answer a "
            "different question when the herald probability depends on the input state."
        ),
    }


def analyze(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_TRIFLECT_HERALDED_GATE_INPUT":
        raise HeraldedGateInputError("status must be REVIEWED_TRIFLECT_HERALDED_GATE_INPUT.")
    if config.get("model_authorized") is not True:
        raise HeraldedGateInputError("model_authorized must be true after the gate protocol is reviewed.")

    review = config.get("review") or {}
    for key in ("target_gate_reviewed", "accepted_outcomes_reviewed", "process_data_reviewed",
                "leakage_model_reviewed", "feedforward_frame_reviewed"):
        if review.get(key) is not True:
            raise HeraldedGateInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not isinstance(review.get(key), str) or not review[key].strip():
            raise HeraldedGateInputError(f"review.{key} is required.")

    provenance = config.get("provenance") or {}
    for key in ("protocol_definition", "process_tomography_or_model_source",
                "detector_calibration_record", "sample_or_device_id", "operating_point",
                "uncertainty_record"):
        if not isinstance(provenance.get(key), str) or not provenance[key].strip():
            raise HeraldedGateInputError(f"provenance.{key} is required.")

    dimension = config.get("computational_dimension")
    if isinstance(dimension, bool) or dimension != 4:
        raise HeraldedGateInputError("This TRIFLECT logical-gate analysis requires computational_dimension=4.")
    dimension = 4
    target = parse_complex(config.get("target_unitary_4x4"), (dimension, dimension), "target_unitary_4x4")
    require_unitary(target, "target_unitary_4x4")

    outcome_names = config.get("accepted_detector_outcomes")
    kraus_by_outcome = config.get("computational_kraus_by_outcome")
    leakage_by_outcome = config.get("leakage_effect_by_outcome")
    if not isinstance(outcome_names, list) or not outcome_names:
        raise HeraldedGateInputError("accepted_detector_outcomes must be a non-empty list.")
    if len(set(outcome_names)) != len(outcome_names) or not all(
        isinstance(name, str) and name.strip() for name in outcome_names
    ):
        raise HeraldedGateInputError("Accepted detector outcome names must be unique non-empty strings.")
    if not isinstance(kraus_by_outcome, dict) or not isinstance(leakage_by_outcome, dict):
        raise HeraldedGateInputError("Kraus and leakage-effect objects are required, keyed by outcome.")
    if set(kraus_by_outcome) != set(outcome_names) or set(leakage_by_outcome) != set(outcome_names):
        raise HeraldedGateInputError("Kraus and leakage-effect keys must exactly match accepted detector outcomes.")

    state_sampling = config.get("state_sampling") or {}
    count = int(state_sampling.get("haar_state_count", 3000))
    seed = int(state_sampling.get("random_seed", 619))

    aggregate_kraus: list[np.ndarray] = []
    aggregate_leakage = np.zeros((dimension, dimension), dtype=complex)
    per_outcome: dict[str, Any] = {}

    for name in outcome_names:
        kraus = parse_kraus(kraus_by_outcome[name], dimension, f"computational_kraus_by_outcome.{name}")
        leak = positive_effect(
            parse_complex(leakage_by_outcome[name], (dimension, dimension),
                          f"leakage_effect_by_outcome.{name}"),
            f"leakage_effect_by_outcome.{name}",
        )
        computational = kraus_effect(kraus, dimension)
        event_effect = positive_effect(computational + leak, f"{name} accepted-event effect")
        event_eigenvalues = np.linalg.eigvalsh(event_effect)
        if float(event_eigenvalues.min()) < -1e-9 or float(event_eigenvalues.max()) > 1.0 + 1e-8:
            raise HeraldedGateInputError(f"{name} accepted-event effect must lie between zero and identity.")

        tr_comp = float(np.trace(computational).real)
        tr_leak = float(np.trace(leak).real)
        tr_event = float(np.trace(event_effect).real)
        if tr_event <= 1e-14:
            raise HeraldedGateInputError(f"{name} has zero accepted-event probability.")
        overlap = process_overlap_numerator(kraus, target)
        conditional_process = overlap / (dimension * tr_comp) if tr_comp > 1e-14 else None
        f_avg_comp_weighted = (
            (tr_comp + overlap) / ((dimension + 1.0) * tr_comp)
            if tr_comp > 1e-14 else None
        )
        comp_state_independent, comp_effect_deviation = state_independent_effect(computational)
        standard_f_avg_comp = (
            (dimension * conditional_process + 1.0) / (dimension + 1.0)
            if comp_state_independent and conditional_process is not None else None
        )
        f_avg_event = (tr_comp + overlap) / ((dimension + 1.0) * tr_event)
        per_outcome[name] = {
            "accepted_event_probability_per_attempt_maximally_mixed_input": tr_event / dimension,
            "computational_output_probability_per_attempt_maximally_mixed_input": tr_comp / dimension,
            "leakage_probability_per_attempt_maximally_mixed_input": tr_leak / dimension,
            "computational_fraction_given_herald": tr_comp / tr_event,
            "leakage_fraction_given_herald": tr_leak / tr_event,
            "conditional_choi_overlap_given_computational_output": conditional_process,
            "computational_success_is_state_independent": comp_state_independent,
            "computational_success_effect_scalar_identity_deviation": comp_effect_deviation,
            "average_gate_fidelity_CPTP_if_success_is_state_independent": standard_f_avg_comp,
            "success_weighted_average_gate_fidelity_given_computational_output": f_avg_comp_weighted,
            "success_weighted_average_gate_fidelity_given_herald_including_leakage": f_avg_event,
            "success_effect_minimum_eigenvalue": float(event_eigenvalues.min()),
            "success_effect_maximum_eigenvalue": float(event_eigenvalues.max()),
        }
        aggregate_kraus.extend(kraus)
        aggregate_leakage += leak

    computational_effect = positive_effect(kraus_effect(aggregate_kraus, dimension),
                                           "aggregate computational success effect")
    leakage_effect = positive_effect(aggregate_leakage, "aggregate leakage effect")
    herald_effect = positive_effect(computational_effect + leakage_effect, "aggregate herald effect")
    no_herald_effect = positive_effect(np.eye(dimension) - herald_effect, "no-herald effect")
    completeness = computational_effect + leakage_effect + no_herald_effect
    completeness_error = float(np.linalg.norm(completeness - np.eye(dimension), ord=2))
    if completeness_error > 1e-8:
        raise HeraldedGateInputError("Heralded computational, leakage and no-herald effects do not close to identity.")

    tr_comp = float(np.trace(computational_effect).real)
    tr_leak = float(np.trace(leakage_effect).real)
    tr_herald = float(np.trace(herald_effect).real)
    if tr_herald <= 1e-14 or tr_comp <= 1e-14:
        raise HeraldedGateInputError("Aggregate accepted herald or computational-output probability is zero.")

    overlap = process_overlap_numerator(aggregate_kraus, target)
    conditional_process = overlap / (dimension * tr_comp)
    average_gate_comp_weighted = (tr_comp + overlap) / ((dimension + 1.0) * tr_comp)
    average_gate_herald = (tr_comp + overlap) / ((dimension + 1.0) * tr_herald)
    comp_state_independent, comp_effect_deviation = state_independent_effect(computational_effect)
    standard_average_gate_fidelity = (
        (dimension * conditional_process + 1.0) / (dimension + 1.0)
        if comp_state_independent else None
    )

    choi = choi_subchannel(aggregate_kraus, dimension) / (tr_comp / dimension)
    choi_eigenvalues = np.linalg.eigvalsh(choi)
    choi_trace = float(np.trace(choi).real)
    if float(choi_eigenvalues.min()) < -1e-8 or not math.isclose(choi_trace, 1.0, abs_tol=1e-8):
        raise HeraldedGateInputError("Conditional computational Choi state failed positivity or trace checks.")

    success_eigenvalues = np.linalg.eigvalsh(herald_effect)
    comp_eigenvalues = np.linalg.eigvalsh(computational_effect)
    leakage_given_herald = tr_leak / tr_herald
    comp_given_herald = tr_comp / tr_herald
    if not math.isclose(comp_given_herald + leakage_given_herald, 1.0, abs_tol=1e-8):
        raise HeraldedGateInputError("Conditional computational and leakage fractions do not sum to one.")

    sampled = haar_statistics(
        target, aggregate_kraus, herald_effect, computational_effect, count, seed
    )
    return {
        "status": "TRIFLECT_HERALDED_GATE_FIDELITY_ANALYSIS_COMPLETED",
        "gate_name": config.get("gate_name"),
        "logical_operation": "reviewed two-qubit target unitary with outcome-dependent feed-forward already included in the supplied Kraus operators",
        "conditioning": "accepted herald events; success-weighted Haar average reported separately from the computational-output-only fidelity",
        "provenance": provenance,
        "accepted_detector_outcomes": outcome_names,
        "metrics": {
            "heralding_probability_per_attempt_maximally_mixed_input": tr_herald / dimension,
            "no_herald_probability_per_attempt_maximally_mixed_input": float(np.trace(no_herald_effect).real) / dimension,
            "computational_output_probability_per_attempt_maximally_mixed_input": tr_comp / dimension,
            "leakage_probability_per_attempt_maximally_mixed_input": tr_leak / dimension,
            "computational_fraction_given_herald": comp_given_herald,
            "leakage_fraction_given_herald": leakage_given_herald,
            "conditional_choi_overlap_given_computational_output": conditional_process,
            "computational_success_is_state_independent": comp_state_independent,
            "computational_success_effect_scalar_identity_deviation": comp_effect_deviation,
            "average_gate_fidelity_CPTP_if_success_is_state_independent": standard_average_gate_fidelity,
            "success_weighted_average_gate_fidelity_given_computational_output": average_gate_comp_weighted,
            "success_weighted_average_gate_fidelity_given_herald_including_leakage": average_gate_herald,
            "conditional_normalized_choi_trace": choi_trace,
            "conditional_normalized_choi_minimum_eigenvalue": float(choi_eigenvalues.min()),
            "accepted_event_effect_eigenvalue_range": [
                float(success_eigenvalues.min()), float(success_eigenvalues.max())
            ],
            "computational_success_effect_eigenvalue_range": [
                float(comp_eigenvalues.min()), float(comp_eigenvalues.max())
            ],
            "no_herald_effect_minimum_eigenvalue": float(np.linalg.eigvalsh(no_herald_effect).min()),
            "effect_completeness_spectral_norm_error": completeness_error,
        },
        "per_outcome": per_outcome,
        "haar_state_sampling": sampled,
        "interpretation": [
            "This is a heralded logical-gate process analysis; it is not the Bell-state fidelity of a spin-entanglement resource-generation event.",
            "The success effect may be input-state dependent. The reported heralding probability is averaged over the maximally mixed computational input; eigenvalue ranges quantify its exact pure-state minimum and maximum.",
            "The computational-output conditional process and average gate fidelities condition on both accepted heralding and remaining in the computational output space.",
            "The success-weighted average gate fidelity including leakage counts leakage as zero overlap with the ideal computational target. It is the Haar average over successful herald events, not an unweighted average over input states.",
            "The supplied leakage effects represent heralded noncomputational output probability. No-herald probability is separate. Coherences between computational and external leakage subspaces are not reconstructed by this effect-only leakage model.",
            "Accepted-outcome Kraus operators must already include the documented feed-forward/Pauli-frame correction into a common logical output frame.",
            "The model does not create a logical gate from a Bell-pair protocol. A concrete target unitary and complete outcome-resolved process data are required."
        ],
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
        config = json.loads(raw.decode("utf-8"))
        report = analyze(config)
    except (HeraldedGateInputError, TypeError, KeyError, ValueError, np.linalg.LinAlgError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_HERALDED_GATE_TEMPLATE",
                "configuration_sha256": digest,
                "simulation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_HERALDED_GATE_INPUT",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the blank heralded gate template to remain blocked.")
    report["configuration_sha256"] = digest
    report["configuration_path"] = str(args.config.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

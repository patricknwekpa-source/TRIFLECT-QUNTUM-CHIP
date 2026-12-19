#!/usr/bin/env python3
"""Generic two-node spin-photon heralding simulator using explicit density matrices.

This engine does not define TRIFLECT's physical protocol. All state preparation,
optical transformation, detector POVM effects, herald patterns and corrections
must be supplied in a reviewed input file. The template is deliberately blocked.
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
DEFAULT_CONFIG = ROOT / "config" / "spin_photon_density_matrix_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "spin_photon_heralding" / "summary.json"
I2 = np.eye(2, dtype=complex)
I4 = np.eye(4, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.array([[1, 0], [0, -1]], dtype=complex)


class ProtocolInputError(ValueError):
    """Raised when the supplied protocol is incomplete or mathematically invalid."""


def parse_complex(value: Any, shape: tuple[int, ...], name: str) -> np.ndarray:
    arr = np.asarray(value, dtype=float)
    if arr.shape == shape + (2,):
        result = arr[..., 0] + 1j * arr[..., 1]
    elif arr.shape == shape:
        result = arr.astype(complex)
    else:
        raise ProtocolInputError(
            f"{name} must have shape {shape} (real) or {shape + (2,)} ([real, imag])."
        )
    if not np.all(np.isfinite(result)):
        raise ProtocolInputError(f"{name} contains non-finite entries.")
    return result


def require_density_matrix(rho: np.ndarray, name: str, tolerance: float = 1e-9) -> None:
    if not np.allclose(rho, rho.conj().T, atol=tolerance):
        raise ProtocolInputError(f"{name} must be Hermitian.")
    if not math.isclose(float(np.trace(rho).real), 1.0, abs_tol=tolerance):
        raise ProtocolInputError(f"{name} must have unit trace.")
    eigenvalues = np.linalg.eigvalsh((rho + rho.conj().T) / 2)
    if float(eigenvalues.min()) < -tolerance:
        raise ProtocolInputError(f"{name} must be positive semidefinite.")


def require_unitary(matrix: np.ndarray, name: str, tolerance: float = 1e-8) -> None:
    if not np.allclose(matrix.conj().T @ matrix, np.eye(matrix.shape[0]), atol=tolerance):
        raise ProtocolInputError(f"{name} must be unitary.")


def reorder_node_pairs(rho_ab: np.ndarray) -> np.ndarray:
    """Reorder |sA,pA,sB,pB> to |sA,sB,pA,pB>."""
    tensor = rho_ab.reshape((2,) * 8)
    tensor = tensor.transpose(0, 2, 1, 3, 4, 6, 5, 7)
    return tensor.reshape(16, 16)


def partial_trace_photons(rho: np.ndarray) -> np.ndarray:
    """Trace photon A/B from |spinA,spinB,photonA,photonB> ordering."""
    return np.einsum("apbp->ab", rho.reshape(4, 4, 4, 4))


def measurement_sqrt(effect: np.ndarray, name: str) -> np.ndarray:
    if not np.allclose(effect, effect.conj().T, atol=1e-9):
        raise ProtocolInputError(f"Detector effect {name} must be Hermitian.")
    values, vectors = np.linalg.eigh((effect + effect.conj().T) / 2)
    if values.min() < -1e-9:
        raise ProtocolInputError(f"Detector effect {name} must be positive semidefinite.")
    return (vectors * np.sqrt(np.clip(values, 0.0, None))) @ vectors.conj().T


def apply_local_depolarization(rho: np.ndarray, probability: float) -> np.ndarray:
    """Apply a standard single-qubit depolarizing channel independently to both spins."""
    if not 0.0 <= probability <= 1.0:
        raise ProtocolInputError("Spin depolarizing probability must lie in [0,1].")
    result = rho.copy()
    for operator in (X, Y, Z):
        for spin_index in (0, 1):
            local = np.kron(operator, I2) if spin_index == 0 else np.kron(I2, operator)
            result = (1.0 - probability) * result + (probability / 3.0) * (
                local @ result @ local.conj().T
            )
    return (result + result.conj().T) / 2


def concurrence(rho: np.ndarray) -> float:
    spin_flip = np.kron(Y, Y)
    product = rho @ spin_flip @ rho.conj() @ spin_flip
    values = np.linalg.eigvals(product)
    roots = np.sqrt(np.clip(values.real, 0.0, None))
    roots.sort()
    roots = roots[::-1]
    return float(max(0.0, roots[0] - roots[1] - roots[2] - roots[3]))


def negativity(rho: np.ndarray) -> float:
    partial_transpose = rho.reshape(2, 2, 2, 2).transpose(0, 3, 2, 1).reshape(4, 4)
    values = np.linalg.eigvalsh((partial_transpose + partial_transpose.conj().T) / 2)
    return float(max(0.0, -float(values[values < 0].sum())))


def encode_complex_array(array: np.ndarray) -> list[Any]:
    values = np.asarray(array)
    encoded = np.stack((values.real, values.imag), axis=-1)
    return encoded.tolist()


def run_protocol(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_PROTOCOL_SIMULATION_INPUT":
        raise ProtocolInputError("status must be REVIEWED_PROTOCOL_SIMULATION_INPUT.")
    if config.get("model_authorized") is not True:
        raise ProtocolInputError("model_authorized must be true after protocol review.")
    review = config.get("review") or {}
    for key in ("protocol_reviewed", "physics_reviewed"):
        if review.get(key) is not True:
            raise ProtocolInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise ProtocolInputError(f"review.{key} is required.")

    rho_a = parse_complex(config.get("node_a_spin_photon_density_matrix"), (4, 4), "node A state")
    rho_b = parse_complex(config.get("node_b_spin_photon_density_matrix"), (4, 4), "node B state")
    require_density_matrix(rho_a, "node A spin-photon state")
    require_density_matrix(rho_b, "node B spin-photon state")

    optical = parse_complex(config.get("photon_optical_unitary_4x4"), (4, 4), "photon optical unitary")
    require_unitary(optical, "photon optical unitary")
    target = parse_complex(config.get("target_bell_state_vector"), (4,), "target Bell vector")
    target_norm = float(np.vdot(target, target).real)
    if not math.isclose(target_norm, 1.0, abs_tol=1e-9):
        raise ProtocolInputError("Target Bell vector must be normalized.")

    outcomes = config.get("detector_outcomes")
    if not isinstance(outcomes, dict) or not outcomes:
        raise ProtocolInputError("detector_outcomes must be a non-empty object.")
    effects: dict[str, np.ndarray] = {}
    corrections: dict[str, np.ndarray] = {}
    accepted: dict[str, bool] = {}
    for name, details in outcomes.items():
        if not isinstance(details, dict):
            raise ProtocolInputError(f"Detector outcome {name} must be an object.")
        effects[name] = parse_complex(details.get("effect_4x4"), (4, 4), f"{name} effect")
        measurement_sqrt(effects[name], name)
        correction = parse_complex(
            details.get("spin_correction_4x4"), (4, 4), f"{name} spin correction"
        )
        require_unitary(correction, f"{name} spin correction")
        corrections[name] = correction
        accepted[name] = details.get("accepted") is True
    if not any(accepted.values()):
        raise ProtocolInputError("At least one detector outcome must be accepted.")
    if not np.allclose(sum(effects.values()), I4, atol=1e-8):
        raise ProtocolInputError("All detector effects must form a complete POVM summing to identity.")

    noise = config.get("noise") or {}
    depolarizing = float(noise.get("single_spin_depolarizing_probability_per_node"))
    false_probability = float(noise.get("false_herald_probability_given_accepted"))
    if not 0 <= depolarizing <= 1 or not 0 <= false_probability <= 1:
        raise ProtocolInputError("Noise probabilities must lie in [0,1].")
    false_state = None
    if false_probability > 0:
        false_state = parse_complex(
            noise.get("false_herald_spin_density_matrix"), (4, 4), "false herald spin state"
        )
        require_density_matrix(false_state, "false herald spin state")

    # Tensor the independent node pairs, then gather both stationary spins and photons.
    joint = reorder_node_pairs(np.kron(rho_a, rho_b))
    joint_unitary = np.kron(I4, optical)
    joint = joint_unitary @ joint @ joint_unitary.conj().T

    per_outcome: dict[str, Any] = {}
    aggregate_unnormalized = np.zeros((4, 4), dtype=complex)
    success_probability = 0.0
    for name, effect in effects.items():
        if not accepted[name]:
            continue
        root_effect = measurement_sqrt(effect, name)
        measurement = np.kron(I4, root_effect)
        post_measurement = measurement @ joint @ measurement.conj().T
        spin_unnormalized = partial_trace_photons(post_measurement)
        probability = float(np.trace(spin_unnormalized).real)
        if probability < -1e-9:
            raise ProtocolInputError(f"Outcome {name} produced a negative probability.")
        if probability <= 1e-15:
            per_outcome[name] = {"probability": 0.0, "status": "ZERO_PROBABILITY"}
            continue
        conditional = spin_unnormalized / probability
        corrected = corrections[name] @ conditional @ corrections[name].conj().T
        corrected = apply_local_depolarization(corrected, depolarizing)
        if false_probability > 0 and false_state is not None:
            corrected = (1 - false_probability) * corrected + false_probability * false_state
        corrected = (corrected + corrected.conj().T) / 2
        require_density_matrix(corrected, f"conditional state for {name}")
        fidelity = float(np.vdot(target, corrected @ target).real)
        per_outcome[name] = {
            "probability_per_attempt": probability,
            "bell_state_fidelity": fidelity,
            "concurrence": concurrence(corrected),
            "negativity": negativity(corrected),
            "conditional_spin_density_matrix": encode_complex_array(corrected),
        }
        aggregate_unnormalized += probability * corrected
        success_probability += probability

    if success_probability <= 0:
        raise ProtocolInputError("The sum of accepted detector-outcome probabilities is zero.")
    aggregate = aggregate_unnormalized / success_probability
    require_density_matrix(aggregate, "aggregate conditional spin state")

    return {
        "status": "DENSITY_MATRIX_PROTOCOL_SIMULATION_COMPLETED",
        "conditioning": "probability per attempted node-pair preparation; accepted detector outcomes only",
        "basis_order": "spin_A, spin_B, photon_A, photon_B; each qubit uses |0>, |1>",
        "success_probability_per_attempt": success_probability,
        "accepted_outcomes": [name for name, is_accepted in accepted.items() if is_accepted],
        "noise": {
            "single_spin_depolarizing_probability_per_node": depolarizing,
            "false_herald_probability_given_accepted": false_probability,
        },
        "per_outcome": per_outcome,
        "aggregate": {
            "bell_state_fidelity": float(np.vdot(target, aggregate @ target).real),
            "concurrence": concurrence(aggregate),
            "negativity": negativity(aggregate),
            "conditional_spin_density_matrix": encode_complex_array(aggregate),
            "trace": float(np.trace(aggregate).real),
            "minimum_eigenvalue": float(np.linalg.eigvalsh(aggregate).min()),
        },
        "limitations": [
            "The simulator is only as physical as the supplied state preparation, optical unitary, detector POVM and correction matrices.",
            "It does not infer those matrices from the proposed TRIFLECT optical layout.",
            "Optical spectral diffusion, pulse dynamics, cavity QED and detector timing must be encoded in reviewed inputs or a more detailed model.",
            "Results are mathematical model outputs, not experimental entanglement evidence.",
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
    config_hash = hashlib.sha256(raw).hexdigest()
    try:
        report = run_protocol(config)
    except (ProtocolInputError, TypeError, KeyError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_PROTOCOL_TEMPLATE",
                "configuration_sha256": config_hash,
                "reason": str(exc),
                "simulation_executed": False,
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_PROTOCOL_INPUT",
            "configuration_sha256": config_hash,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected incomplete protocol template to be blocked.")
    report["configuration"] = str(args.config.resolve())
    report["configuration_sha256"] = config_hash
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

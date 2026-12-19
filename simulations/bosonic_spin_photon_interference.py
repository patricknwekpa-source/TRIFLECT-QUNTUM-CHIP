#!/usr/bin/env python3
"""Bosonic two-photon interference and heralded spin-state model for TRIFLECT.

Maps two source-labelled polarization qubits (one photon from each remote node)
into a four-mode, two-boson Fock space. A 4x4 single-photon unitary acts on
path x polarization modes; exact output occupation patterns condition the spins.

This is a theory/software layer, not a frozen physical TRIFLECT protocol.
Indistinguishable photons, lossless linear optics and ideal number-resolving
detection are assumed. Device-specific inputs remain explicit reviewed data.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulations.spin_photon_heralding import (
    ProtocolInputError,
    concurrence,
    encode_complex_array,
    parse_complex,
    reorder_node_pairs,
    require_density_matrix,
    require_unitary,
    negativity,
)

DEFAULT_CONFIG = ROOT / "config" / "bosonic_spin_photon_interference_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "bosonic_spin_photon_interference" / "summary.json"
I4 = np.eye(4, dtype=complex)
MODE_NAMES = ("L_H", "L_V", "R_H", "R_V")
INPUT_MODE_NAMES = ("A_H", "A_V", "B_H", "B_V")


def fock_basis() -> list[tuple[int, int]]:
    """Two-boson occupation basis represented by sorted output-mode pairs."""
    return list(itertools.combinations_with_replacement(range(4), 2))


def pair_to_counts(pair: tuple[int, int]) -> tuple[int, int, int, int]:
    counts = [0, 0, 0, 0]
    counts[pair[0]] += 1
    counts[pair[1]] += 1
    return tuple(counts)


def counts_to_pair(counts: Any) -> tuple[int, int, int, int]:
    """Validate an exact two-photon four-mode number pattern."""
    if not isinstance(counts, (list, tuple)) or len(counts) != 4:
        raise ProtocolInputError("Each photon_counts value must contain four mode occupancies.")
    parsed: list[int] = []
    for value in counts:
        if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < 0:
            raise ProtocolInputError("Photon mode occupancies must be nonnegative integers.")
        parsed.append(int(value))
    if sum(parsed) != 2:
        raise ProtocolInputError("Every detector pattern must contain exactly two photons.")
    return tuple(parsed)  # type: ignore[return-value]


def pattern_index(counts: tuple[int, int, int, int]) -> int:
    """Return the row index of an occupation pattern in fock_basis()."""
    pair = tuple(index for index, number in enumerate(counts) for _ in range(number))
    if len(pair) != 2:
        raise ProtocolInputError("Invalid two-photon occupation pattern.")
    try:
        return fock_basis().index(pair)
    except ValueError as exc:
        raise ProtocolInputError("Invalid detector occupation pattern.") from exc


def build_two_photon_isometry(
    single_photon_unitary: np.ndarray,
) -> tuple[list[tuple[int, int]], np.ndarray]:
    """Lift a four-mode single-photon unitary to the two-boson Fock sector.

    Input columns: [A_H, A_V, B_H, B_V]. Output rows:
    [L_H, L_V, R_H, R_V]. Input polarization-pair columns are |p_A,p_B>.
    Output rows are normalized occupation states |1_m,1_n> (m<n) and |2_m>.
    """
    unitary = np.asarray(single_photon_unitary, dtype=complex)
    require_unitary(unitary, "single-photon optical mode unitary")
    basis = fock_basis()
    isometry = np.zeros((len(basis), 4), dtype=complex)

    for polarization_a in range(2):
        for polarization_b in range(2):
            input_a = polarization_a
            input_b = 2 + polarization_b
            column = 2 * polarization_a + polarization_b
            for row, (mode_m, mode_n) in enumerate(basis):
                if mode_m == mode_n:
                    amplitude = (
                        math.sqrt(2.0)
                        * unitary[mode_m, input_a]
                        * unitary[mode_m, input_b]
                    )
                else:
                    amplitude = (
                        unitary[mode_m, input_a] * unitary[mode_n, input_b]
                        + unitary[mode_n, input_a] * unitary[mode_m, input_b]
                    )
                isometry[row, column] = amplitude

    if not np.allclose(isometry.conj().T @ isometry, np.eye(4), atol=1e-8):
        raise ProtocolInputError("Lifted two-photon map is not isometric; check mode convention.")
    return basis, isometry


def conditional_spin_state(
    joint_spin_photon_density: np.ndarray,
    two_photon_amplitudes: np.ndarray,
) -> tuple[float, np.ndarray]:
    """Project photon modes onto one Fock pattern and trace out the photons."""
    rho = np.asarray(joint_spin_photon_density, dtype=complex)
    ket = np.asarray(two_photon_amplitudes, dtype=complex)
    if rho.shape != (16, 16) or ket.shape != (4,):
        raise ProtocolInputError("Expected a 16x16 joint state and a four-component pattern row.")
    # Matrix flattening is |spin_A spin_B, pol_A pol_B>; reshape axes are
    # (spin row, photon row, spin column, photon column).
    tensor = rho.reshape(4, 4, 4, 4)
    unnormalized = np.einsum("p,sptq,q->st", ket, tensor, ket.conj(), optimize=True)
    unnormalized = (unnormalized + unnormalized.conj().T) / 2
    probability = float(np.trace(unnormalized).real)
    if probability < -1e-9:
        raise ProtocolInputError("A detector pattern produced a negative probability.")
    if probability <= 1e-15:
        return 0.0, np.zeros((4, 4), dtype=complex)
    conditional = unnormalized / probability
    require_density_matrix(conditional, "conditional two-spin state")
    return probability, conditional


def run_protocol(config: dict[str, Any]) -> dict[str, Any]:
    """Run the reviewed two-source, bosonic linear-optics heralding model."""
    if config.get("status") != "REVIEWED_BOSONIC_PROTOCOL_SIMULATION_INPUT":
        raise ProtocolInputError("status must be REVIEWED_BOSONIC_PROTOCOL_SIMULATION_INPUT.")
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

    optical = parse_complex(
        config.get("single_photon_mode_unitary_4x4"), (4, 4), "single-photon mode unitary"
    )
    require_unitary(optical, "single-photon mode unitary")
    target = parse_complex(config.get("target_bell_state_vector"), (4,), "target Bell vector")
    if not math.isclose(float(np.vdot(target, target).real), 1.0, abs_tol=1e-9):
        raise ProtocolInputError("Target Bell vector must be normalized.")

    patterns = config.get("detector_patterns")
    if not isinstance(patterns, dict) or not patterns:
        raise ProtocolInputError("detector_patterns must be a non-empty object.")

    basis, isometry = build_two_photon_isometry(optical)
    expected_counts = {pair_to_counts(pair) for pair in basis}
    seen_counts: set[tuple[int, int, int, int]] = set()
    parsed_patterns: dict[str, dict[str, Any]] = {}
    accepted_count = 0

    for name, details in patterns.items():
        if not isinstance(name, str) or not isinstance(details, dict):
            raise ProtocolInputError("Each detector pattern must have a string name and an object value.")
        counts = counts_to_pair(details.get("photon_counts"))
        if counts in seen_counts:
            raise ProtocolInputError(f"Duplicate detector photon_counts pattern: {counts}.")
        seen_counts.add(counts)
        accepted = details.get("accepted") is True
        correction = I4
        if accepted:
            accepted_count += 1
            correction = parse_complex(
                details.get("spin_correction_4x4"), (4, 4), f"{name} spin correction"
            )
            require_unitary(correction, f"{name} spin correction")
        parsed_patterns[name] = {
            "counts": counts,
            "row": pattern_index(counts),
            "accepted": accepted,
            "correction": correction,
        }

    if seen_counts != expected_counts:
        missing = sorted(expected_counts - seen_counts)
        extra = sorted(seen_counts - expected_counts)
        raise ProtocolInputError(
            "Detector patterns must form the complete ideal two-photon PNR basis; "
            f"missing={missing}, extra={extra}."
        )
    if accepted_count == 0:
        raise ProtocolInputError("At least one detector pattern must be accepted.")

    # Input order is |spin_A,pol_A,spin_B,pol_B>; gather spins and photon labels.
    joint = reorder_node_pairs(np.kron(rho_a, rho_b))
    require_density_matrix(joint, "joint two-node spin-photon input state")

    per_pattern: dict[str, Any] = {}
    accepted_unnormalized = np.zeros((4, 4), dtype=complex)
    herald_probability = 0.0
    total_output_probability = 0.0

    for name, details in parsed_patterns.items():
        amplitudes = isometry[details["row"], :]
        probability, conditional = conditional_spin_state(joint, amplitudes)
        total_output_probability += probability
        record: dict[str, Any] = {
            "photon_counts": list(details["counts"]),
            "accepted": details["accepted"],
            "probability_per_attempt": probability,
        }
        if details["accepted"] and probability > 1e-15:
            correction = details["correction"]
            corrected = correction @ conditional @ correction.conj().T
            corrected = (corrected + corrected.conj().T) / 2
            require_density_matrix(corrected, f"corrected spin state for {name}")
            fidelity = float(np.vdot(target, corrected @ target).real)
            record.update({
                "bell_state_fidelity": fidelity,
                "concurrence": concurrence(corrected),
                "negativity": negativity(corrected),
                "conditional_spin_density_matrix": encode_complex_array(corrected),
            })
            accepted_unnormalized += probability * corrected
            herald_probability += probability
        elif details["accepted"]:
            record["status"] = "ZERO_PROBABILITY"
        per_pattern[name] = record

    if not math.isclose(total_output_probability, 1.0, abs_tol=1e-8):
        raise ProtocolInputError(
            f"Complete detector basis probabilities sum to {total_output_probability:.12g}, not one."
        )
    if herald_probability <= 1e-15:
        raise ProtocolInputError("The accepted detector patterns have zero total probability.")

    aggregate = accepted_unnormalized / herald_probability
    require_density_matrix(aggregate, "aggregate heralded spin state")
    return {
        "status": "BOSONIC_SPIN_PHOTON_SIMULATION_COMPLETED",
        "conditioning": "accepted exact two-photon output occupation patterns per attempted node-pair preparation",
        "input_basis_order": "spin_A,spin_B,pol_A,pol_B; each local pair uses |spin,polarization>",
        "input_mode_order": list(INPUT_MODE_NAMES),
        "output_mode_order": list(MODE_NAMES),
        "fock_basis_order": [list(pair) for pair in basis],
        "optical_model": "lossless four-mode passive linear optics with perfectly indistinguishable photons",
        "total_output_probability": total_output_probability,
        "herald_probability_per_attempt": herald_probability,
        "accepted_patterns": [name for name, details in parsed_patterns.items() if details["accepted"]],
        "per_pattern": per_pattern,
        "aggregate": {
            "bell_state_fidelity": float(np.vdot(target, aggregate @ target).real),
            "concurrence": concurrence(aggregate),
            "negativity": negativity(aggregate),
            "conditional_spin_density_matrix": encode_complex_array(aggregate),
            "trace": float(np.trace(aggregate).real),
            "minimum_eigenvalue": float(np.linalg.eigvalsh(aggregate).min()),
        },
        "limitations": [
            "The model assumes perfectly indistinguishable photons; temporal, spectral, spatial and polarization-mode mismatch are not included.",
            "The optical network is lossless and detectors are ideal, four-mode, photon-number-resolving; finite efficiency, dark counts, dead time and threshold-detector coarse graining are not included.",
            "Input spin-photon states and the optical mode unitary must be derived from a reviewed SnV/cavity/device protocol; the model does not infer SnV selection rules or transition rates.",
            "No cavity-QED dynamics, spectral diffusion, spin decoherence, feed-forward latency or finite wavepacket envelope is inferred by this model.",
            "Outputs are conditional mathematical model results, not experimental entanglement evidence or measured TRIFLECT performance."
        ]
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
                "status": "PASS_FAIL_CLOSED_BOSONIC_TEMPLATE",
                "configuration_sha256": config_hash,
                "reason": str(exc),
                "simulation_executed": False
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_BOSONIC_PROTOCOL_INPUT",
            "configuration_sha256": config_hash,
            "reason": str(exc)
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected incomplete bosonic protocol template to be blocked.")
    report["configuration"] = str(args.config.resolve())
    report["configuration_sha256"] = config_hash
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

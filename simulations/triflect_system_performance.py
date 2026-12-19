#!/usr/bin/env python3
"""TRIFLECT system-level two-node model with loss, distinguishability and cryogenic spin noise.

This model extends the ideal bosonic interference engine. It includes:
- partial photon indistinguishability as a two-photon internal-state overlap;
- independent, staged upstream efficiencies for the two source nodes;
- output-mode path transmission and detector quantum efficiency;
- unitary polarization transformations in each output path;
- thermal spin relaxation and pure dephasing derived from T1/T2, temperature
  and spin splitting before the photonic herald measurement.

It remains a reduced model. It does not infer parameters from a physical device.
"""
from __future__ import annotations

import argparse
import hashlib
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
from simulations.bosonic_spin_photon_interference import (
    fock_basis,
    pair_to_counts,
    pattern_index,
    build_two_photon_isometry,
)

DEFAULT_CONFIG = ROOT / "config" / "bosonic_spin_photon_interference_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "triflect_system_performance" / "summary.json"
I2 = np.eye(2, dtype=complex)
I4 = np.eye(4, dtype=complex)
PAULI_Z = np.diag([1.0, -1.0]).astype(complex)
PLANCK_H = 6.62607015e-34
BOLTZMANN = 1.380649e-23
MODE_NAMES = ("L_H", "L_V", "R_H", "R_V")


def _finite_probability(value: Any, name: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ProtocolInputError(f"{name} must be a finite probability in [0,1].") from exc
    if not math.isfinite(result) or not 0.0 <= result <= 1.0:
        raise ProtocolInputError(f"{name} must be a finite probability in [0,1].")
    return result


def _require_record(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProtocolInputError(f"{name} must identify a source/evidence record.")
    return value.strip()


def _apply_spin_kraus(rho_spin_photon: np.ndarray, kraus: list[np.ndarray]) -> np.ndarray:
    result = np.zeros((4, 4), dtype=complex)
    for operator in kraus:
        full = np.kron(operator, I2)
        result += full @ rho_spin_photon @ full.conj().T
    result = (result + result.conj().T) / 2
    require_density_matrix(result, "spin-photon state after cryogenic spin channel")
    return result


def thermal_spin_channel(
    t1_s: float,
    t2_s: float,
    storage_time_s: float,
    temperature_K: float,
    spin_splitting_hz: float,
) -> tuple[list[np.ndarray], list[np.ndarray], dict[str, float]]:
    """Return generalized-amplitude-damping and pure-dephasing Kraus operators.

    Computational |0> is the lower-energy spin state. T2 includes the
    Markovian amplitude-damping contribution 1/(2*T1) and pure dephasing.
    """
    values = (t1_s, t2_s, storage_time_s, temperature_K, spin_splitting_hz)
    if not all(math.isfinite(float(x)) for x in values):
        raise ProtocolInputError("Spin coherence parameters must all be finite.")
    if t1_s <= 0 or t2_s <= 0 or storage_time_s < 0 or temperature_K < 0 or spin_splitting_hz <= 0:
        raise ProtocolInputError("T1/T2 and spin splitting must be positive; time and temperature nonnegative.")
    if t2_s > 2.0 * t1_s * (1.0 + 1e-10):
        raise ProtocolInputError("Physical Markovian consistency requires T2 <= 2*T1.")

    if temperature_K == 0.0:
        p_excited = 0.0
    else:
        exponent = PLANCK_H * spin_splitting_hz / (BOLTZMANN * temperature_K)
        p_excited = 0.0 if exponent > 700 else 1.0 / (1.0 + math.exp(exponent))

    gamma = -math.expm1(-storage_time_s / t1_s)
    gamma = min(1.0, max(0.0, gamma))
    p_ground = 1.0 - p_excited
    sqrt_survival = math.sqrt(max(0.0, 1.0 - gamma))
    sqrt_decay = math.sqrt(gamma)

    amplitude_damping = [
        math.sqrt(p_ground) * np.array([[1, 0], [0, sqrt_survival]], dtype=complex),
        math.sqrt(p_ground) * np.array([[0, sqrt_decay], [0, 0]], dtype=complex),
        math.sqrt(p_excited) * np.array([[sqrt_survival, 0], [0, 1]], dtype=complex),
        math.sqrt(p_excited) * np.array([[0, 0], [sqrt_decay, 0]], dtype=complex),
    ]

    pure_dephasing_rate = 1.0 / t2_s - 1.0 / (2.0 * t1_s)
    if pure_dephasing_rate < -1e-10 / t2_s:
        raise ProtocolInputError("T2 implies a negative pure-dephasing rate; check T1/T2 inputs.")
    pure_dephasing_rate = max(0.0, pure_dephasing_rate)
    coherence_factor = math.exp(-storage_time_s * pure_dephasing_rate)
    phase_flip_probability = 0.5 * (1.0 - coherence_factor)
    pure_dephasing = [
        math.sqrt(1.0 - phase_flip_probability) * I2,
        math.sqrt(phase_flip_probability) * PAULI_Z,
    ]

    # Explicitly check trace preservation before the channel is applied.
    for name, operators in (("amplitude damping", amplitude_damping), ("pure dephasing", pure_dephasing)):
        total = sum((k.conj().T @ k for k in operators), np.zeros((2, 2), complex))
        if not np.allclose(total, I2, atol=1e-9):
            raise ProtocolInputError(f"{name} Kraus operators are not trace preserving.")

    return amplitude_damping, pure_dephasing, {
        "T1_s": t1_s,
        "T2_s": t2_s,
        "spin_splitting_hz": spin_splitting_hz,
        "temperature_K": temperature_K,
        "storage_time_s": storage_time_s,
        "thermal_equilibrium_excited_population": p_excited,
        "amplitude_damping_probability": gamma,
        "pure_dephasing_coherence_factor": coherence_factor,
    }


def apply_cryogenic_spin_noise(
    rho: np.ndarray,
    node_cfg: dict[str, Any],
    temperature_K: float,
    storage_time_s: float,
    node_name: str,
) -> tuple[np.ndarray, dict[str, float]]:
    t1, t2, splitting = (
        float(node_cfg.get("T1_s")),
        float(node_cfg.get("T2_s")),
        float(node_cfg.get("spin_splitting_hz")),
    )
    amplitude, dephasing, report = thermal_spin_channel(
        t1, t2, storage_time_s, temperature_K, splitting
    )
    result = _apply_spin_kraus(rho, amplitude)
    result = _apply_spin_kraus(result, dephasing)
    report["node"] = node_name
    return result, report


def effective_optical_unitary(config: dict[str, Any]) -> tuple[np.ndarray, list[np.ndarray]]:
    optical = parse_complex(
        config.get("single_photon_mode_unitary_4x4"), (4, 4), "single-photon mode unitary"
    )
    require_unitary(optical, "single-photon mode unitary")
    effects = config.get("system_effects") or {}
    jones = parse_complex(
        effects.get("path_polarization_unitaries_2x2"),
        (2, 2, 2),
        "path polarization Jones matrices",
    )
    blocks = np.zeros((4, 4), dtype=complex)
    for path_index in range(2):
        require_unitary(jones[path_index], f"path {path_index} polarization Jones matrix")
        start = 2 * path_index
        blocks[start:start + 2, start:start + 2] = jones[path_index]
    effective = blocks @ optical
    require_unitary(effective, "effective optical unitary including polarization drift")
    return effective, [jones[0], jones[1]]


def validate_system_effects(effects: dict[str, Any]) -> dict[str, Any]:
    required_stages = (
        "snv_cavity_collection",
        "diamond_to_sin_transfer",
        "input_link_transmission",
    )
    upstream: dict[str, dict[str, float]] = {}
    for node in ("node_a", "node_b"):
        details = effects.get("upstream_efficiencies", {}).get(node)
        if not isinstance(details, dict):
            raise ProtocolInputError(f"system_effects.upstream_efficiencies.{node} is required.")
        upstream[node] = {}
        for stage in required_stages:
            upstream[node][stage] = _finite_probability(
                details.get(stage), f"{node}.{stage}"
            )
        _require_record(details.get("evidence_record"), f"{node}.evidence_record")

    path_tx = effects.get("output_mode_path_transmission")
    detector_eff = effects.get("detector_quantum_efficiency")
    if not isinstance(path_tx, list) or len(path_tx) != 4:
        raise ProtocolInputError("output_mode_path_transmission must contain four mode efficiencies.")
    if not isinstance(detector_eff, list) or len(detector_eff) != 4:
        raise ProtocolInputError("detector_quantum_efficiency must contain four mode efficiencies.")
    path_tx_values = [_finite_probability(v, f"output_mode_path_transmission[{i}]") for i, v in enumerate(path_tx)]
    detector_values = [_finite_probability(v, f"detector_quantum_efficiency[{i}]") for i, v in enumerate(detector_eff)]
    _require_record(effects.get("output_path_evidence_record"), "output_path_evidence_record")
    _require_record(effects.get("detector_evidence_record"), "detector_evidence_record")

    indistinguishability = _finite_probability(
        effects.get("photon_indistinguishability"), "photon_indistinguishability"
    )
    _require_record(effects.get("photon_indistinguishability_evidence_record"), "photon_indistinguishability_evidence_record")
    _require_record(effects.get("path_polarization_evidence_record"), "path_polarization_evidence_record")
    _require_record(effects.get("spin_coherence_evidence_record"), "spin_coherence_evidence_record")
    spin = effects.get("spin_coherence")
    if not isinstance(spin, dict):
        raise ProtocolInputError("system_effects.spin_coherence is required.")
    temperature = float(spin.get("temperature_K"))
    storage_time = float(spin.get("storage_time_s"))
    if not math.isfinite(temperature) or temperature < 0 or not math.isfinite(storage_time) or storage_time < 0:
        raise ProtocolInputError("Spin temperature and storage time must be finite and nonnegative.")
    for node in ("node_a", "node_b"):
        node_values = spin.get(node)
        if not isinstance(node_values, dict):
            raise ProtocolInputError(f"system_effects.spin_coherence.{node} is required.")
        for key in ("T1_s", "T2_s", "spin_splitting_hz"):
            value = float(node_values.get(key))
            if not math.isfinite(value) or value <= 0:
                raise ProtocolInputError(f"system_effects.spin_coherence.{node}.{key} must be positive.")

    return {
        "upstream": upstream,
        "node_a_upstream_efficiency": math.prod(upstream["node_a"].values()),
        "node_b_upstream_efficiency": math.prod(upstream["node_b"].values()),
        "path_transmission": path_tx_values,
        "detector_efficiency": detector_values,
        "output_mode_efficiency": [a * b for a, b in zip(path_tx_values, detector_values)],
        "photon_indistinguishability": indistinguishability,
        "spin_coherence": spin,
        "temperature_K": temperature,
        "storage_time_s": storage_time,
    }


def _projected_spin_unnormalized(joint: np.ndarray, amplitudes: np.ndarray) -> np.ndarray:
    tensor = joint.reshape(4, 4, 4, 4)
    result = np.einsum(
        "p,sptq,q->st", amplitudes, tensor, amplitudes.conj(), optimize=True
    )
    return (result + result.conj().T) / 2


def pattern_spin_state(
    joint: np.ndarray,
    optical: np.ndarray,
    row_index: int,
    pair: tuple[int, int],
    indistinguishability: float,
    ideal_isometry: np.ndarray,
) -> tuple[float, np.ndarray]:
    """Condition on a two-photon pattern with partial internal-state overlap.

    For distinct output modes, the distinguishable model sums the two labelled
    assignments incoherently. The indistinguishable model adds their amplitudes.
    The overlap factor is xi=|<phi_A|phi_B>|^2 and weights the exchange terms.
    """
    mode_m, mode_n = pair
    distinguishable_states = []
    for output_a, output_b in ([(mode_m, mode_n)] if mode_m == mode_n else
                               [(mode_m, mode_n), (mode_n, mode_m)]):
        assignment = np.zeros(4, dtype=complex)
        for pol_a in range(2):
            for pol_b in range(2):
                column = 2 * pol_a + pol_b
                assignment[column] = (
                    optical[output_a, pol_a] * optical[output_b, 2 + pol_b]
                )
        distinguishable_states.append(_projected_spin_unnormalized(joint, assignment))

    rho_distinguishable = sum(distinguishable_states, np.zeros((4, 4), complex))
    rho_indistinguishable = _projected_spin_unnormalized(joint, ideal_isometry[row_index])
    rho = (
        (1.0 - indistinguishability) * rho_distinguishable
        + indistinguishability * rho_indistinguishable
    )
    rho = (rho + rho.conj().T) / 2
    probability = float(np.trace(rho).real)
    if probability < -1e-9:
        raise ProtocolInputError("Partial-distinguishability model produced a negative pattern probability.")
    if probability <= 1e-15:
        return 0.0, np.zeros((4, 4), dtype=complex)
    conditional = rho / probability
    require_density_matrix(conditional, "conditional spin state with partial distinguishability")
    return probability, conditional


def run_system_model(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_BOSONIC_PROTOCOL_SIMULATION_INPUT":
        raise ProtocolInputError("status must be REVIEWED_BOSONIC_PROTOCOL_SIMULATION_INPUT.")
    if config.get("model_authorized") is not True:
        raise ProtocolInputError("model_authorized must be true after protocol review.")
    review = config.get("review") or {}
    for key in ("protocol_reviewed", "physics_reviewed"):
        if review.get(key) is not True:
            raise ProtocolInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        _require_record(review.get(key), f"review.{key}")

    effects = validate_system_effects(config.get("system_effects") or {})
    temperature = effects["temperature_K"]
    storage_time = effects["storage_time_s"]
    spin_cfg = effects["spin_coherence"]
    rho_a = parse_complex(config.get("node_a_spin_photon_density_matrix"), (4, 4), "node A state")
    rho_b = parse_complex(config.get("node_b_spin_photon_density_matrix"), (4, 4), "node B state")
    require_density_matrix(rho_a, "node A spin-photon state")
    require_density_matrix(rho_b, "node B spin-photon state")
    rho_a, decoherence_a = apply_cryogenic_spin_noise(
        rho_a, spin_cfg["node_a"], temperature, storage_time, "node_a"
    )
    rho_b, decoherence_b = apply_cryogenic_spin_noise(
        rho_b, spin_cfg["node_b"], temperature, storage_time, "node_b"
    )

    optical, jones = effective_optical_unitary(config)
    target = parse_complex(config.get("target_bell_state_vector"), (4,), "target Bell vector")
    if not math.isclose(float(np.vdot(target, target).real), 1.0, abs_tol=1e-9):
        raise ProtocolInputError("Target Bell vector must be normalized.")

    patterns = config.get("detector_patterns")
    if not isinstance(patterns, dict) or not patterns:
        raise ProtocolInputError("detector_patterns must be a non-empty object.")
    basis, isometry = build_two_photon_isometry(optical)
    expected = {pair_to_counts(pair) for pair in basis}
    seen: set[tuple[int, int, int, int]] = set()
    parsed: dict[str, dict[str, Any]] = {}
    for name, details in patterns.items():
        if not isinstance(name, str) or not isinstance(details, dict):
            raise ProtocolInputError("Each detector pattern must have a string name and object value.")
        counts = details.get("photon_counts")
        if not isinstance(counts, list) or len(counts) != 4:
            raise ProtocolInputError(f"{name}.photon_counts must be a four-element list.")
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in counts) or sum(counts) != 2:
            raise ProtocolInputError(f"{name}.photon_counts must be four nonnegative integers summing to two.")
        count_tuple = tuple(counts)
        if count_tuple in seen:
            raise ProtocolInputError(f"Duplicate detector occupation pattern: {count_tuple}.")
        seen.add(count_tuple)
        accepted = details.get("accepted") is True
        correction = I4
        if accepted:
            correction = parse_complex(details.get("spin_correction_4x4"), (4, 4), f"{name} spin correction")
            require_unitary(correction, f"{name} spin correction")
        parsed[name] = {
            "counts": count_tuple,
            "pair": tuple(index for index, number in enumerate(count_tuple) for _ in range(number)),
            "row": pattern_index(count_tuple),
            "accepted": accepted,
            "correction": correction,
        }
    if seen != expected:
        raise ProtocolInputError(
            f"Detector patterns must form the complete two-photon basis; missing={sorted(expected-seen)}."
        )
    if not any(v["accepted"] for v in parsed.values()):
        raise ProtocolInputError("At least one detector pattern must be accepted.")

    joint = reorder_node_pairs(np.kron(rho_a, rho_b))
    require_density_matrix(joint, "joint two-node spin-photon state")
    eta_a = effects["node_a_upstream_efficiency"]
    eta_b = effects["node_b_upstream_efficiency"]
    upstream_pair_efficiency = eta_a * eta_b
    xi = effects["photon_indistinguishability"]
    mode_eff = effects["output_mode_efficiency"]

    total_optical_probability = 0.0
    two_photon_detection_probability = 0.0
    ideal_herald_probability = 0.0
    herald_probability = 0.0
    accepted_unnormalized = np.zeros((4, 4), dtype=complex)
    per_pattern: dict[str, Any] = {}

    for name, details in parsed.items():
        pair = details["pair"]
        optical_probability, conditional = pattern_spin_state(
            joint, optical, details["row"], pair, xi, isometry
        )
        total_optical_probability += optical_probability
        output_efficiency = math.prod(mode_eff[index] for index in pair)
        detected_probability = optical_probability * upstream_pair_efficiency * output_efficiency
        two_photon_detection_probability += detected_probability
        record: dict[str, Any] = {
            "photon_counts": list(details["counts"]),
            "accepted": details["accepted"],
            "probability_before_losses_per_attempt": optical_probability,
            "probability_with_system_losses_per_attempt": detected_probability,
            "output_mode_efficiency_product": output_efficiency,
        }
        if details["accepted"]:
            ideal_herald_probability += optical_probability
            herald_probability += detected_probability
            if detected_probability > 1e-15:
                corrected = details["correction"] @ conditional @ details["correction"].conj().T
                corrected = (corrected + corrected.conj().T) / 2
                require_density_matrix(corrected, f"corrected conditional spin state for {name}")
                record.update({
                    "bell_state_fidelity": float(np.vdot(target, corrected @ target).real),
                    "concurrence": concurrence(corrected),
                    "negativity": negativity(corrected),
                    "conditional_spin_density_matrix": encode_complex_array(corrected),
                })
                accepted_unnormalized += detected_probability * corrected
            else:
                record["status"] = "ZERO_DETECTED_PROBABILITY"
        per_pattern[name] = record

    if not math.isclose(total_optical_probability, 1.0, abs_tol=1e-8):
        raise ProtocolInputError(
            f"Complete ideal detector basis sums to {total_optical_probability:.12g}, not one."
        )
    if two_photon_detection_probability > 1.0 + 1e-8:
        raise ProtocolInputError("Total two-photon detection probability exceeds one.")
    if herald_probability <= 1e-15:
        raise ProtocolInputError("Accepted detector patterns have zero detected probability.")

    aggregate = accepted_unnormalized / herald_probability
    require_density_matrix(aggregate, "aggregate herald-conditioned spin state")
    return {
        "status": "TRIFLECT_SYSTEM_LEVEL_TWO_NODE_MODEL_COMPLETED",
        "conditioning": "accepted exact two-photon PNR patterns, including the explicitly modelled upstream and output losses",
        "optical_mode_order": list(MODE_NAMES),
        "optical_model": "four-mode passive unitary; two-photon internal-state overlap; mode-dependent output transmission and detector efficiency",
        "photon_indistinguishability": xi,
        "path_polarization_jones_matrices": [encode_complex_array(v) for v in jones],
        "cryogenic_spin_channel": {
            "model": "thermal generalized amplitude damping plus Markovian pure dephasing",
            "node_a": decoherence_a,
            "node_b": decoherence_b,
        },
        "system_efficiencies": {
            "node_a_upstream_efficiency": eta_a,
            "node_b_upstream_efficiency": eta_b,
            "combined_upstream_two_photon_efficiency": upstream_pair_efficiency,
            "output_mode_path_transmission": effects["path_transmission"],
            "detector_quantum_efficiency": effects["detector_efficiency"],
            "combined_output_mode_efficiency": mode_eff,
        },
        "total_optical_probability_before_losses": total_optical_probability,
        "two_photon_detection_probability_per_attempt": two_photon_detection_probability,
        "ideal_herald_probability_before_system_losses": ideal_herald_probability,
        "herald_probability_per_attempt": herald_probability,
        "aggregate": {
            "bell_state_fidelity": float(np.vdot(target, aggregate @ target).real),
            "concurrence": concurrence(aggregate),
            "negativity": negativity(aggregate),
            "conditional_spin_density_matrix": encode_complex_array(aggregate),
            "trace": float(np.trace(aggregate).real),
            "minimum_eigenvalue": float(np.linalg.eigvalsh(aggregate).min()),
        },
        "per_pattern": per_pattern,
        "limitations": [
            "Photon distinguishability is reduced to a single scalar overlap xi=|<phi_A|phi_B>|^2 independent of spin and polarization; it is not a wavepacket-resolved spectral/temporal model.",
            "The upstream stage efficiencies are assumed independent, polarization-independent and spin-independent. Their evidence must not double-count the same optical loss.",
            "Output path transmission and detector efficiency are mode-dependent but assumed linear, independent and free of dark counts, dead time, saturation and threshold-detector ambiguity.",
            "Polarization drift is represented by static unitary Jones matrices for the two output paths; time-correlated drift, stochastic polarization noise and feedback are not modelled.",
            "The cryogenic spin model assumes a two-level thermal bath with Markovian T1/T2 dynamics and a known splitting; non-Markovian noise, spectral diffusion, spin pumping and optical-excitation back-action are omitted.",
            "The optical unitary, SnV spin-photon states, selection rules, path Jones matrices and efficiency evidence must be supplied from a reviewed physical protocol.",
            "Outputs are mathematical model results, not measured TRIFLECT performance or experimental entanglement evidence."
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
    digest = hashlib.sha256(raw).hexdigest()
    try:
        report = run_system_model(config)
    except (ProtocolInputError, TypeError, KeyError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_SYSTEM_MODEL_TEMPLATE",
                "configuration_sha256": digest,
                "reason": str(exc),
                "simulation_executed": False,
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_SYSTEM_MODEL_INPUT",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected incomplete system-level template to remain blocked.")
    report["configuration_sha256"] = digest
    report["configuration_path"] = str(args.config.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

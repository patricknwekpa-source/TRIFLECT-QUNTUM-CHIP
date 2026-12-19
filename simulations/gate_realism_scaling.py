#!/usr/bin/env python3
"""Review-gated gate realism, network scaling and fabrication-yield screening.

This is a reduced-order, gate-local screening model. It combines T1/T2
decoherence, coherent control rotation/detuning, spectator-induced phase
crosstalk and an external leakage probability. It then evaluates a supplied
connectivity/frequency map and propagates reviewed fabrication sensitivities.

It is not a substitute for pulse-level Hamiltonian simulation, device
tomography, electromagnetic/circuit extraction, wafer maps or measured yield.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "gate_realism_scaling_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "gate_realism_scaling" / "summary.json"

ERROR_SOURCES = ("T1_T2_decoherence", "control_distortion", "crosstalk", "leakage")
SENSITIVITY_KEYS = (
    "gate_time_fraction_per_unit",
    "control_overrotation_rad_per_unit",
    "detuning_hz_per_unit",
    "leakage_probability_per_unit",
    "crosstalk_probability_per_unit",
    "T1_fraction_per_unit",
    "T2_fraction_per_unit",
)


class GateRealismInputError(ValueError):
    """Raised when reviewed gate, network or fabrication inputs are invalid."""


def _finite(value: Any, name: str, minimum: float | None = None) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise GateRealismInputError(f"{name} must be a finite number.") from exc
    if not math.isfinite(number):
        raise GateRealismInputError(f"{name} must be finite.")
    if minimum is not None and number < minimum:
        raise GateRealismInputError(f"{name} must be >= {minimum:g}.")
    return number


def _positive_int(value: Any, name: str, maximum: int | None = None) -> int:
    if isinstance(value, bool) or int(value) != value:
        raise GateRealismInputError(f"{name} must be an integer.")
    number = int(value)
    if number < 1 or (maximum is not None and number > maximum):
        bound = f" between 1 and {maximum}" if maximum is not None else " >= 1"
        raise GateRealismInputError(f"{name} must be{bound}.")
    return number


def parse_matrix(value: Any, dimension: int, name: str) -> np.ndarray:
    try:
        array = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise GateRealismInputError(f"{name} must be a numeric matrix.") from exc
    if array.shape == (dimension, dimension, 2):
        matrix = array[..., 0] + 1j * array[..., 1]
    elif array.shape == (dimension, dimension):
        matrix = array.astype(complex)
    else:
        raise GateRealismInputError(
            f"{name} must have shape {(dimension, dimension)} or "
            f"{(dimension, dimension, 2)} [real, imaginary]."
        )
    if not np.all(np.isfinite(matrix)):
        raise GateRealismInputError(f"{name} contains non-finite values.")
    return matrix


def require_unitary(matrix: np.ndarray, name: str) -> None:
    if not np.allclose(matrix.conj().T @ matrix, np.eye(matrix.shape[0]), atol=1e-8, rtol=0):
        raise GateRealismInputError(f"{name} is not unitary within 1e-8.")


def _kron_all(matrices: list[np.ndarray]) -> np.ndarray:
    result = matrices[0]
    for matrix in matrices[1:]:
        result = np.kron(result, matrix)
    return result


def _tensor_kraus(local_channels: list[list[np.ndarray]]) -> list[np.ndarray]:
    return [_kron_all(list(operators)) for operators in itertools.product(*local_channels)]


def _compose(left: list[np.ndarray], right: list[np.ndarray]) -> list[np.ndarray]:
    """Kraus operators for left-channel after right-channel."""
    return [a @ b for a in left for b in right]


def _amplitude_damping(t1_s: float, duration_s: float) -> list[np.ndarray]:
    gamma = -math.expm1(-duration_s / t1_s)
    return [
        np.array([[1.0, 0.0], [0.0, math.sqrt(max(0.0, 1.0 - gamma))]], dtype=complex),
        np.array([[0.0, math.sqrt(max(0.0, gamma))], [0.0, 0.0]], dtype=complex),
    ]


def _pure_dephasing(t1_s: float, t2_s: float, duration_s: float) -> list[np.ndarray]:
    inverse_tphi = 1.0 / t2_s - 1.0 / (2.0 * t1_s)
    if inverse_tphi < -1e-12:
        raise GateRealismInputError("T2 must satisfy T2 <= 2*T1 for every qubit.")
    if inverse_tphi <= 1e-15:
        return [np.eye(2, dtype=complex)]
    coherence = math.exp(-duration_s * inverse_tphi)
    phase_flip_probability = (1.0 - coherence) / 2.0
    return [
        math.sqrt(1.0 - phase_flip_probability) * np.eye(2, dtype=complex),
        math.sqrt(phase_flip_probability) * np.array([[1.0, 0.0], [0.0, -1.0]], dtype=complex),
    ]


def _rotation(axis: str, angle_rad: float) -> np.ndarray:
    identity = np.eye(2, dtype=complex)
    pauli = {
        "x": np.array([[0.0, 1.0], [1.0, 0.0]], dtype=complex),
        "y": np.array([[0.0, -1.0j], [1.0j, 0.0]], dtype=complex),
        "z": np.array([[1.0, 0.0], [0.0, -1.0]], dtype=complex),
    }[axis]
    return math.cos(angle_rad / 2.0) * identity - 1.0j * math.sin(angle_rad / 2.0) * pauli


def _validate_gate(gate: dict[str, Any]) -> tuple[np.ndarray, int]:
    dimension = int(gate.get("computational_dimension", 0))
    if dimension not in (2, 4):
        raise GateRealismInputError("computational_dimension must be 2 or 4 (one- or two-qubit gate).")
    local_qubits = int(round(math.log2(dimension)))
    target = parse_matrix(gate.get("target_unitary"), dimension, "target_unitary")
    require_unitary(target, "target_unitary")
    duration = _finite(gate.get("gate_duration_s"), "gate_duration_s", 1e-18)
    t1 = gate.get("T1_s")
    t2 = gate.get("T2_s")
    overrotation = gate.get("control_overrotation_rad")
    detuning = gate.get("control_detuning_hz")
    axes = gate.get("control_error_axis")
    for values, name in (
        (t1, "T1_s"), (t2, "T2_s"), (overrotation, "control_overrotation_rad"),
        (detuning, "control_detuning_hz"), (axes, "control_error_axis"),
    ):
        if not isinstance(values, list) or len(values) != local_qubits:
            raise GateRealismInputError(f"{name} must contain {local_qubits} entries.")
    for index in range(local_qubits):
        t1_i = _finite(t1[index], f"T1_s[{index}]", 1e-18)
        t2_i = _finite(t2[index], f"T2_s[{index}]", 1e-18)
        if t2_i > 2.0 * t1_i * (1.0 + 1e-12):
            raise GateRealismInputError(f"T2_s[{index}] must not exceed 2*T1_s[{index}].")
        _finite(overrotation[index], f"control_overrotation_rad[{index}]")
        _finite(detuning[index], f"control_detuning_hz[{index}]")
        if axes[index] not in ("x", "y", "z"):
            raise GateRealismInputError("control_error_axis entries must be x, y or z.")
    leakage = _finite(gate.get("leakage_probability"), "leakage_probability")
    if not 0.0 <= leakage <= 1.0:
        raise GateRealismInputError("leakage_probability must lie in [0,1].")
    p_xt = _finite(gate.get("crosstalk_phase_flip_probability_per_spectator"),
                   "crosstalk_phase_flip_probability_per_spectator")
    if not 0.0 <= p_xt <= 1.0:
        raise GateRealismInputError("crosstalk probability per spectator must lie in [0,1].")
    spectators = gate.get("active_spectators_per_qubit")
    if isinstance(spectators, bool) or int(spectators) != spectators or int(spectators) < 0:
        raise GateRealismInputError("active_spectators_per_qubit must be a non-negative integer.")
    return target, local_qubits


def _channel_kraus(
    gate: dict[str, Any],
    target: np.ndarray,
    local_qubits: int,
    components: set[str],
    spectators: int,
) -> list[np.ndarray]:
    dimension = target.shape[0]
    duration = float(gate["gate_duration_s"])
    identity = np.eye(2, dtype=complex)

    if "control_distortion" in components:
        rotations = []
        for index in range(local_qubits):
            angle = (
                float(gate["control_overrotation_rad"][index])
                + 2.0 * math.pi * float(gate["control_detuning_hz"][index]) * duration
            )
            rotations.append(_rotation(gate["control_error_axis"][index], angle))
        control = _kron_all(rotations)
    else:
        control = np.eye(dimension, dtype=complex)
    current = [control @ target]

    if "T1_T2_decoherence" in components:
        local = []
        for t1, t2 in zip(gate["T1_s"], gate["T2_s"]):
            amplitude = _amplitude_damping(float(t1), duration)
            dephasing = _pure_dephasing(float(t1), float(t2), duration)
            local.append(_compose(dephasing, amplitude))
        current = _compose(_tensor_kraus(local), current)

    if "crosstalk" in components and spectators > 0:
        per_spectator = float(gate["crosstalk_phase_flip_probability_per_spectator"])
        total_probability = 0.5 * (1.0 - (1.0 - 2.0 * per_spectator) ** spectators)
        local_xt = [
            [
                math.sqrt(1.0 - total_probability) * identity,
                math.sqrt(total_probability) * np.array([[1.0, 0.0], [0.0, -1.0]], dtype=complex),
            ]
            for _ in range(local_qubits)
        ]
        current = _compose(_tensor_kraus(local_xt), current)
    return current


def _average_gate_fidelity(target: np.ndarray, kraus: list[np.ndarray]) -> tuple[float, float]:
    dimension = target.shape[0]
    completeness = sum((k.conj().T @ k for k in kraus), np.zeros((dimension, dimension), dtype=complex))
    tp_error = float(np.linalg.norm(completeness - np.eye(dimension), ord=2))
    if tp_error > 1e-7:
        raise GateRealismInputError(f"Composed noise channel is not trace preserving (error {tp_error:.3g}).")
    process = float(sum(abs(np.trace(target.conj().T @ k)) ** 2 for k in kraus) / (dimension ** 2))
    average = (dimension * process + 1.0) / (dimension + 1.0)
    return float(average), process


def _subset_error(
    gate: dict[str, Any],
    target: np.ndarray,
    local_qubits: int,
    components: set[str],
    spectators: int,
) -> float:
    kraus = _channel_kraus(gate, target, local_qubits, components, spectators)
    average, _ = _average_gate_fidelity(target, kraus)
    if "leakage" in components:
        average *= 1.0 - float(gate["leakage_probability"])
    return 1.0 - average


def _combined_fidelity(gate: dict[str, Any], spectators: int) -> float:
    """Fast path for Monte Carlo: evaluate the full channel without Shapley subsets."""
    target, local_qubits = _validate_gate(gate)
    kraus = _channel_kraus(gate, target, local_qubits, set(ERROR_SOURCES), spectators)
    average, _ = _average_gate_fidelity(target, kraus)
    return float(average * (1.0 - float(gate["leakage_probability"])))


def _shapley_error_budget(
    gate: dict[str, Any], target: np.ndarray, local_qubits: int, spectators: int
) -> dict[str, Any]:
    count = len(ERROR_SOURCES)
    values: dict[frozenset[str], float] = {}
    for size in range(count + 1):
        for subset in itertools.combinations(ERROR_SOURCES, size):
            key = frozenset(subset)
            values[key] = _subset_error(gate, target, local_qubits, set(key), spectators)
    contributions = {}
    for source in ERROR_SOURCES:
        contribution = 0.0
        others = [item for item in ERROR_SOURCES if item != source]
        for size in range(count):
            for subset in itertools.combinations(others, size):
                key = frozenset(subset)
                weight = (
                    math.factorial(size) * math.factorial(count - size - 1)
                    / math.factorial(count)
                )
                contribution += weight * (values[key | {source}] - values[key])
        contributions[source] = float(contribution)
    total = values[frozenset(ERROR_SOURCES)]
    return {
        "method": "four-factor Shapley attribution over all 16 source subsets",
        "contributions_fraction": contributions,
        "contributions_percent_points": {key: 100.0 * value for key, value in contributions.items()},
        "contributions_of_total_error_percent": {
            key: (100.0 * value / total if abs(total) > 1e-15 else 0.0)
            for key, value in contributions.items()
        },
        "total_combined_error_fraction": total,
        "total_combined_error_percent": 100.0 * total,
        "sum_check_absolute_error": abs(sum(contributions.values()) - total),
        "interpretation": (
            "Shapley contributions sum exactly to the combined leakage-adjusted infidelity. "
            "They allocate interaction terms symmetrically; a contribution can be negative "
            "when one error partially cancels another coherent error."
        ),
    }


def analyse_gate(gate: dict[str, Any], spectators_override: int | None = None) -> dict[str, Any]:
    target, local_qubits = _validate_gate(gate)
    spectators = int(gate["active_spectators_per_qubit"] if spectators_override is None else spectators_override)
    if spectators < 0:
        raise GateRealismInputError("spectators_override must be non-negative.")
    all_components = set(ERROR_SOURCES)
    kraus = _channel_kraus(gate, target, local_qubits, all_components, spectators)
    average, process = _average_gate_fidelity(target, kraus)
    leakage_adjusted = average * (1.0 - float(gate["leakage_probability"]))
    duration = float(gate["gate_duration_s"])
    t1_ratios = [duration / float(value) for value in gate["T1_s"]]
    t2_ratios = [duration / float(value) for value in gate["T2_s"]]
    detuning_angles = [
        2.0 * math.pi * float(value) * duration for value in gate["control_detuning_hz"]
    ]
    per_spectator = float(gate["crosstalk_phase_flip_probability_per_spectator"])
    effective_xt = 0.5 * (1.0 - (1.0 - 2.0 * per_spectator) ** spectators) if spectators else 0.0
    return {
        "computational_dimension": target.shape[0],
        "local_qubit_count": local_qubits,
        "gate_duration_s": duration,
        "coherence_time_ratios": {
            "gate_time_over_T1_per_qubit": t1_ratios,
            "gate_time_over_T2_per_qubit": t2_ratios,
            "worst_gate_time_over_T1": max(t1_ratios),
            "worst_gate_time_over_T2": max(t2_ratios),
            "note": "Ratios are exposure indicators, not standalone fidelity estimates.",
        },
        "noise_model": {
            "T1_T2_decoherence_enabled": True,
            "T1_s": list(map(float, gate["T1_s"])),
            "T2_s": list(map(float, gate["T2_s"])),
            "control_overrotation_rad": list(map(float, gate["control_overrotation_rad"])),
            "detuning_hz": list(map(float, gate["control_detuning_hz"])),
            "detuning_phase_rad": detuning_angles,
            "crosstalk_active_spectators_per_qubit": spectators,
            "crosstalk_probability_per_spectator": per_spectator,
            "crosstalk_effective_phase_flip_probability": effective_xt,
            "leakage_probability_external_input": float(gate["leakage_probability"]),
            "assumptions": [
                "Independent Markovian amplitude damping and pure dephasing during the gate.",
                "T2 is decomposed using 1/Tphi = 1/T2 - 1/(2*T1); the local channels are tensor-product channels.",
                "Control distortion is a coherent local rotation after the ideal gate; detuning contributes 2*pi*delta_f*gate_time.",
                "Crosstalk is represented as independent local Z phase flips, accumulated over the declared active-spectator count.",
                "Leakage is an external probability and is treated as orthogonal to the computational target output.",
            ],
        },
        "process_fidelity_normalized_choi": process,
        "average_gate_fidelity_computational": average,
        "average_gate_infidelity_computational": 1.0 - average,
        "leakage_adjusted_average_gate_fidelity": leakage_adjusted,
        "leakage_adjusted_gate_error": 1.0 - leakage_adjusted,
        "error_budget": _shapley_error_budget(gate, target, local_qubits, spectators),
    }


def _connected(node_count: int, edges: list[tuple[int, int]]) -> bool:
    if node_count == 0:
        return False
    adjacency = [[] for _ in range(node_count)]
    for first, second in edges:
        adjacency[first].append(second)
        adjacency[second].append(first)
    visited = {0}
    stack = [0]
    while stack:
        node = stack.pop()
        for neighbor in adjacency[node]:
            if neighbor not in visited:
                visited.add(neighbor)
                stack.append(neighbor)
    return len(visited) == node_count


def analyse_network_scenario(
    scenario: dict[str, Any], gate: dict[str, Any], frequency_threshold_hz: float
) -> dict[str, Any]:
    count = _positive_int(scenario.get("qubit_count"), "qubit_count", 10000)
    frequencies = scenario.get("qubit_frequencies_hz")
    if not isinstance(frequencies, list) or len(frequencies) != count:
        raise GateRealismInputError(
            f"qubit_frequencies_hz must contain exactly {count} reviewed frequencies."
        )
    frequencies = [_finite(value, f"qubit_frequencies_hz[{i}]", 1.0) for i, value in enumerate(frequencies)]
    edge_values = scenario.get("coupling_edges")
    if not isinstance(edge_values, list) or not edge_values:
        raise GateRealismInputError("coupling_edges must be a non-empty reviewed edge list.")
    edges: list[tuple[int, int]] = []
    seen = set()
    for index, edge in enumerate(edge_values):
        if not isinstance(edge, list) or len(edge) != 2:
            raise GateRealismInputError(f"coupling_edges[{index}] must be a two-index pair.")
        first = int(edge[0])
        second = int(edge[1])
        if first == second or min(first, second) < 0 or max(first, second) >= count:
            raise GateRealismInputError(f"coupling_edges[{index}] contains an invalid node pair.")
        normalized = tuple(sorted((first, second)))
        if normalized in seen:
            raise GateRealismInputError(f"coupling_edges contains duplicate edge {normalized}.")
        seen.add(normalized)
        edges.append(normalized)

    degrees = [0] * count
    edge_gaps = []
    for first, second in edges:
        degrees[first] += 1
        degrees[second] += 1
        edge_gaps.append(abs(frequencies[first] - frequencies[second]))
    max_degree = max(degrees)
    mean_degree = float(np.mean(degrees))
    minimum_gap = min(edge_gaps) if edge_gaps else None
    crowded = sum(gap < frequency_threshold_hz for gap in edge_gaps)
    required_channels = int(scenario.get("control_channels_required", -1))
    available_channels = int(scenario.get("control_channels_available", -1))
    max_degree_allowed = int(scenario.get("max_coupler_degree_allowed", -1))
    if min(required_channels, available_channels, max_degree_allowed) < 0:
        raise GateRealismInputError("Control-channel counts and max_coupler_degree_allowed must be non-negative.")
    connected = _connected(count, edges)
    wiring_pass = required_channels <= available_channels and max_degree <= max_degree_allowed
    frequency_pass = crowded == 0
    gate_result = analyse_gate(gate, spectators_override=max_degree)
    return {
        "qubit_count": count,
        "coupling_edge_count": len(edges),
        "mean_graph_degree": mean_degree,
        "maximum_graph_degree": max_degree,
        "connected_graph": connected,
        "minimum_connected_pair_frequency_separation_hz": minimum_gap,
        "frequency_separation_threshold_hz": frequency_threshold_hz,
        "frequency_crowded_edge_count": crowded,
        "frequency_crowded_edge_fraction": crowded / len(edges),
        "control_channels_required": required_channels,
        "control_channels_available": available_channels,
        "control_channel_shortfall": max(0, required_channels - available_channels),
        "maximum_coupler_degree_allowed": max_degree_allowed,
        "wiring_capacity_pass": wiring_pass,
        "frequency_crowding_pass": frequency_pass,
        "network_connectivity_pass": connected,
        "network_screen_pass": bool(connected and wiring_pass and frequency_pass),
        "worst_degree_gate_fidelity": gate_result["leakage_adjusted_average_gate_fidelity"],
        "worst_degree_gate_error_budget": gate_result["error_budget"],
        "screening_boundary": (
            "Frequency-neighbour separation, declared channel counts and graph degree are "
            "screening metrics only. This does not solve a many-body spectrum, microwave "
            "control network, routing parasitics or simultaneous-gate Hamiltonian."
        ),
    }


def _sample_parameter(spec: dict[str, Any], rng: np.random.Generator) -> float:
    distribution = spec.get("distribution")
    if distribution == "normal_bounded":
        mean = _finite(spec.get("mean"), f"{spec.get('name')}.mean")
        sigma = _finite(spec.get("sigma"), f"{spec.get('name')}.sigma", 0.0)
        lower = _finite(spec.get("lower"), f"{spec.get('name')}.lower")
        upper = _finite(spec.get("upper"), f"{spec.get('name')}.upper")
        if lower >= upper or not lower <= mean <= upper:
            raise GateRealismInputError(f"{spec.get('name')} requires lower < mean < upper (or equal at a boundary).")
        return float(np.clip(rng.normal(mean, sigma), lower, upper))
    if distribution == "uniform":
        lower = _finite(spec.get("lower"), f"{spec.get('name')}.lower")
        upper = _finite(spec.get("upper"), f"{spec.get('name')}.upper")
        if lower >= upper:
            raise GateRealismInputError(f"{spec.get('name')} requires lower < upper.")
        return float(rng.uniform(lower, upper))
    if distribution == "constant":
        return _finite(spec.get("mean"), f"{spec.get('name')}.mean")
    raise GateRealismInputError(
        f"{spec.get('name')} distribution must be normal_bounded, uniform or constant."
    )


def _fabrication_parameters(fabrication: dict[str, Any]) -> list[dict[str, Any]]:
    parameters = fabrication.get("parameters")
    if not isinstance(parameters, list) or not parameters:
        raise GateRealismInputError("fabrication.parameters must be a non-empty reviewed list.")
    for index, spec in enumerate(parameters):
        if not isinstance(spec, dict) or not spec.get("name") or not spec.get("unit"):
            raise GateRealismInputError(f"fabrication.parameters[{index}] needs name and unit.")
        if not spec.get("sensitivity_source"):
            raise GateRealismInputError(f"{spec['name']}.sensitivity_source is required.")
        sensitivity = spec.get("sensitivities")
        if not isinstance(sensitivity, dict):
            raise GateRealismInputError(f"{spec['name']}.sensitivities must be an object.")
        values = []
        for key in SENSITIVITY_KEYS:
            values.append(_finite(sensitivity.get(key, 0.0), f"{spec['name']}.sensitivities.{key}"))
        if not any(abs(value) > 0 for value in values):
            raise GateRealismInputError(f"{spec['name']} must have at least one non-zero reviewed sensitivity.")
    return parameters


def _perturb_gate(
    nominal: dict[str, Any], specs: list[dict[str, Any]], deltas: list[float]
) -> dict[str, Any]:
    import copy
    varied = copy.deepcopy(nominal)
    accum = {key: 0.0 for key in SENSITIVITY_KEYS}
    for spec, delta in zip(specs, deltas):
        for key in SENSITIVITY_KEYS:
            accum[key] += float(spec["sensitivities"].get(key, 0.0)) * delta
    varied["gate_duration_s"] *= 1.0 + accum["gate_time_fraction_per_unit"]
    varied["T1_s"] = [value * (1.0 + accum["T1_fraction_per_unit"]) for value in varied["T1_s"]]
    varied["T2_s"] = [value * (1.0 + accum["T2_fraction_per_unit"]) for value in varied["T2_s"]]
    varied["control_overrotation_rad"] = [
        value + accum["control_overrotation_rad_per_unit"] for value in varied["control_overrotation_rad"]
    ]
    varied["control_detuning_hz"] = [
        value + accum["detuning_hz_per_unit"] for value in varied["control_detuning_hz"]
    ]
    varied["leakage_probability"] += accum["leakage_probability_per_unit"]
    varied["crosstalk_phase_flip_probability_per_spectator"] += accum["crosstalk_probability_per_unit"]
    return varied


def _yield_for_scenario(
    gate: dict[str, Any],
    scenario_result: dict[str, Any],
    fabrication: dict[str, Any],
    specs: list[dict[str, Any]],
) -> dict[str, Any]:
    count = _positive_int(fabrication.get("sample_count"), "fabrication.sample_count", 50000)
    seed = int(fabrication.get("random_seed", 619))
    threshold = _finite(fabrication.get("minimum_average_gate_fidelity"),
                         "fabrication.minimum_average_gate_fidelity")
    if not 0.0 <= threshold <= 1.0:
        raise GateRealismInputError("minimum_average_gate_fidelity must lie in [0,1].")
    rng = np.random.default_rng(seed + int(scenario_result["qubit_count"]))
    fidelities = []
    pass_count = 0
    invalid_count = 0
    spectators = int(scenario_result["maximum_graph_degree"])
    for _ in range(count):
        deltas = [_sample_parameter(spec, rng) for spec in specs]
        varied = _perturb_gate(gate, specs, deltas)
        try:
            fidelity = _combined_fidelity(varied, spectators)
            if not math.isfinite(fidelity) or not 0.0 <= fidelity <= 1.0:
                raise GateRealismInputError("Sampled fidelity is outside [0,1].")
            fidelities.append(fidelity)
            pass_count += int(fidelity >= threshold)
        except (GateRealismInputError, OverflowError, ValueError):
            invalid_count += 1
            fidelities.append(0.0)
    fidelity_yield = pass_count / count
    network_pass = bool(scenario_result["network_screen_pass"])
    return {
        "qubit_count": int(scenario_result["qubit_count"]),
        "sample_count": count,
        "random_seed": seed + int(scenario_result["qubit_count"]),
        "minimum_average_gate_fidelity_threshold": threshold,
        "fidelity_yield_fraction": fidelity_yield,
        "fidelity_yield_percent": 100.0 * fidelity_yield,
        "network_screen_pass": network_pass,
        "combined_network_and_fidelity_yield_fraction": fidelity_yield if network_pass else 0.0,
        "invalid_or_nonphysical_sample_count": invalid_count,
        "fidelity_distribution": {
            "mean": float(np.mean(fidelities)),
            "standard_deviation": float(np.std(fidelities, ddof=1)) if len(fidelities) > 1 else 0.0,
            "fifth_percentile": float(np.percentile(fidelities, 5)),
            "median": float(np.median(fidelities)),
            "minimum_sampled": float(np.min(fidelities)),
            "warning": "A finite Monte Carlo sample is not a certified wafer-level yield estimate.",
        },
        "fabrication_sampling_assumptions": [
            "Each parameter uses its declared distribution; normal_bounded draws are clipped to declared bounds.",
            "Parameter draws are independent; spatial wafer correlations and process covariance are not modelled.",
            "Sensitivity coefficients must come from a reviewed device model or measured calibration, not guessed defaults.",
            "The model propagates parameter-to-gate sensitivities; it does not simulate lithography, etch, deposition or packaging physics.",
        ],
    }


def summarize(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_GATE_REALISM_INPUT":
        raise GateRealismInputError("status must be REVIEWED_GATE_REALISM_INPUT.")
    if config.get("model_authorized") is not True:
        raise GateRealismInputError("model_authorized must be true after review.")
    review = config.get("review") or {}
    for key in (
        "noise_model_reviewed", "network_topology_reviewed",
        "fabrication_sensitivity_reviewed", "provenance_reviewed",
    ):
        if review.get(key) is not True:
            raise GateRealismInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise GateRealismInputError(f"review.{key} is required.")
    provenance = config.get("provenance") or {}
    for key in (
        "device_or_sample_id", "gate_model_source", "calibration_record",
        "geometry_or_process_source", "operating_point",
    ):
        if not provenance.get(key):
            raise GateRealismInputError(f"provenance.{key} is required.")

    gate = config.get("gate") or {}
    _validate_gate(gate)
    threshold = _finite(config.get("minimum_frequency_separation_hz"),
                        "minimum_frequency_separation_hz", 0.0)
    scenarios = config.get("network_scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise GateRealismInputError("network_scenarios must be a non-empty list.")
    by_count = {}
    network_results = []
    for scenario in scenarios:
        result = analyse_network_scenario(scenario, gate, threshold)
        if result["qubit_count"] in by_count:
            raise GateRealismInputError("network_scenarios contains duplicate qubit_count.")
        by_count[result["qubit_count"]] = scenario
        network_results.append(result)
    missing = sorted({10, 50, 100} - set(by_count))
    if missing:
        raise GateRealismInputError(f"network_scenarios must include 10, 50 and 100 qubit cases; missing {missing}.")
    fabrication = config.get("fabrication_yield") or {}
    specs = _fabrication_parameters(fabrication)
    nominal = analyse_gate(gate)
    yield_results = [
        _yield_for_scenario(gate, result, fabrication, specs)
        for result in network_results
    ]
    return {
        "status": "GATE_REALISM_SCALING_AND_YIELD_ANALYSIS_COMPLETED",
        "gate_name": config.get("gate_name"),
        "provenance": provenance,
        "nominal_gate_analysis": nominal,
        "network_scaling_analysis": network_results,
        "fabrication_yield_analysis": yield_results,
        "interpretation": [
            "Gate fidelity is evaluated with explicit T1/T2, coherent control error, spectator phase crosstalk and external leakage inputs.",
            "Error-budget percentages are Shapley allocations and sum to the combined leakage-adjusted gate infidelity; they are not independent additive physical measurements.",
            "Gate-time/T1 and gate-time/T2 ratios are reported alongside the channel fidelity, not used as substitutes for it.",
            "Network scaling results depend on supplied frequencies, graph edges and declared control/coupler capacities; they are reduced-order screens, not a full scalable-chip simulation.",
            "Fabrication yield is conditional on the supplied distributions and sensitivity coefficients; it is not a measured foundry yield or wafer-level qualification.",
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
    except (GateRealismInputError, TypeError, KeyError, ValueError, OverflowError, np.linalg.LinAlgError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_GATE_REALISM_TEMPLATE",
                "configuration_sha256": digest,
                "simulation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_GATE_REALISM_INPUT",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the gate-realism template to be blocked.")
    report["configuration_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

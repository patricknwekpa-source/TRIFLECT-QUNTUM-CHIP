#!/usr/bin/env python3
"""Layer-coupled logical-gate model driven by Layer 2 structural motion.

The commanded Layer 2 generalized coordinate is transferred through a reviewed
interlayer calibration to a Layer 1 deformation coordinate. A calibrated
spin-conditioned effective reflection Kraus operator is interpolated at each
Layer 1 coordinate and the accepted operators are composed in time order.

The reflection operators are NOT bare mirror reflectances. Each 4x4 matrix must
represent the accepted logical-spin branch after optical preparation,
Layer-1 scattering, output-mode selection/measurement, and feed-forward.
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
DEFAULT_CONFIG = ROOT / "config" / "layer_coupled_gate_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "layer_coupled_gate" / "summary.json"
DIMENSION = 4


class LayerCoupledGateInputError(ValueError):
    """Raised when the layer-control chain or reflected logical process is invalid."""


def parse_complex(value: Any, shape: tuple[int, ...], name: str) -> np.ndarray:
    try:
        arr = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise LayerCoupledGateInputError(f"{name} must be a finite numeric array.") from exc
    if arr.shape == shape + (2,):
        result = arr[..., 0] + 1j * arr[..., 1]
    elif arr.shape == shape:
        result = arr.astype(complex)
    else:
        raise LayerCoupledGateInputError(
            f"{name} must have shape {shape}, or {shape + (2,)} for [real, imaginary]."
        )
    if not np.all(np.isfinite(result)):
        raise LayerCoupledGateInputError(f"{name} contains non-finite entries.")
    return result


def parse_real_vector(value: Any, name: str, minimum_length: int = 1) -> np.ndarray:
    try:
        result = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise LayerCoupledGateInputError(f"{name} must be a numeric vector.") from exc
    if result.ndim != 1 or result.size < minimum_length or not np.all(np.isfinite(result)):
        raise LayerCoupledGateInputError(
            f"{name} must be a finite one-dimensional vector with at least {minimum_length} value(s)."
        )
    return result


def require_reviewed_record(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise LayerCoupledGateInputError(f"{name} is required.")
    return value.strip()


def require_unitary(matrix: np.ndarray, name: str, tolerance: float = 1e-8) -> None:
    if not np.allclose(matrix.conj().T @ matrix, np.eye(matrix.shape[0]), atol=tolerance, rtol=0):
        raise LayerCoupledGateInputError(f"{name} must be unitary.")


def validate_contraction(operator: np.ndarray, name: str, tolerance: float = 1e-9) -> float:
    """Require K†K <= I; return the largest singular value."""
    effect = (operator.conj().T @ operator)
    effect = (effect + effect.conj().T) / 2
    minimum = float(np.linalg.eigvalsh(effect).min())
    maximum = float(np.linalg.eigvalsh(effect).max())
    if minimum < -tolerance or maximum > 1.0 + tolerance:
        raise LayerCoupledGateInputError(
            f"{name} must be a contraction (K†K <= I); maximum effect eigenvalue={maximum:.6g}."
        )
    return float(np.linalg.svd(operator, compute_uv=False).max())


def interpolate_operator(grid: np.ndarray, operators: list[np.ndarray], coordinate: float) -> tuple[np.ndarray, dict[str, Any]]:
    tolerance = 1e-10
    if coordinate < grid[0] - tolerance or coordinate > grid[-1] + tolerance:
        raise LayerCoupledGateInputError(
            f"Mapped Layer 1 coordinate {coordinate:.6g} nm is outside the calibrated response range "
            f"[{grid[0]:.6g}, {grid[-1]:.6g}] nm; extrapolation is forbidden."
        )
    if coordinate <= grid[0]:
        return operators[0].copy(), {"lower_grid_nm": float(grid[0]), "upper_grid_nm": float(grid[0]), "weight": 0.0}
    if coordinate >= grid[-1]:
        return operators[-1].copy(), {"lower_grid_nm": float(grid[-1]), "upper_grid_nm": float(grid[-1]), "weight": 0.0}
    upper = int(np.searchsorted(grid, coordinate, side="right"))
    lower = upper - 1
    weight = float((coordinate - grid[lower]) / (grid[upper] - grid[lower]))
    # Convex interpolation preserves the contraction property of calibrated Kraus operators.
    operator = (1.0 - weight) * operators[lower] + weight * operators[upper]
    return operator, {
        "lower_grid_nm": float(grid[lower]),
        "upper_grid_nm": float(grid[upper]),
        "weight": weight,
    }


def state_independent_success(effect: np.ndarray, tolerance: float = 1e-8) -> tuple[bool, float]:
    dimension = effect.shape[0]
    probability = float(np.trace(effect).real / dimension)
    deviation = float(np.linalg.norm(effect - probability * np.eye(dimension), ord=2))
    return deviation <= tolerance * max(1.0, abs(probability)), deviation


def analyze(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_LAYER_COUPLED_GATE_INPUT":
        raise LayerCoupledGateInputError("status must be REVIEWED_LAYER_COUPLED_GATE_INPUT.")
    if config.get("model_authorized") is not True:
        raise LayerCoupledGateInputError("model_authorized must be true after technical review.")

    review = config.get("review") or {}
    for key in ("layer2_motion_reviewed", "interlayer_transfer_reviewed",
                "layer1_reflection_response_reviewed", "logical_gate_reviewed",
                "operator_composition_reviewed"):
        if review.get(key) is not True:
            raise LayerCoupledGateInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        require_reviewed_record(review.get(key), f"review.{key}")

    provenance = config.get("provenance") or {}
    for key in ("layer2_motion_source", "interlayer_transfer_calibration",
                "layer1_reflection_characterization", "optical_protocol_and_feedforward",
                "logical_gate_specification", "device_or_sample_id", "operating_point",
                "uncertainty_record"):
        require_reviewed_record(provenance.get(key), f"provenance.{key}")

    target = parse_complex(config.get("target_unitary_4x4"), (DIMENSION, DIMENSION), "target_unitary_4x4")
    require_unitary(target, "target_unitary_4x4")

    control = config.get("layer2_control") or {}
    q2 = parse_real_vector(control.get("structural_coordinate_positions_nm"),
                           "layer2_control.structural_coordinate_positions_nm")
    if q2.size < 1:
        raise LayerCoupledGateInputError("At least one Layer 2 control/interaction slot is required.")

    transfer = config.get("interlayer_transfer") or {}
    gain = transfer.get("gain_layer2_to_layer1")
    offset = transfer.get("offset_layer1_nm")
    if isinstance(gain, bool) or not isinstance(gain, (int, float)) or not math.isfinite(gain):
        raise LayerCoupledGateInputError("interlayer_transfer.gain_layer2_to_layer1 must be finite.")
    if isinstance(offset, bool) or not isinstance(offset, (int, float)) or not math.isfinite(offset):
        raise LayerCoupledGateInputError("interlayer_transfer.offset_layer1_nm must be finite.")
    gain, offset = float(gain), float(offset)
    require_reviewed_record(transfer.get("calibration_record"), "interlayer_transfer.calibration_record")
    q1 = gain * q2 + offset

    response = config.get("layer1_reflection_response") or {}
    grid = parse_real_vector(response.get("layer1_deformation_grid_nm"),
                             "layer1_reflection_response.layer1_deformation_grid_nm", 2)
    if np.any(np.diff(grid) <= 0):
        raise LayerCoupledGateInputError("Layer 1 response-grid coordinates must be strictly increasing.")
    raw_operators = response.get("effective_reflection_kraus_operators")
    if not isinstance(raw_operators, list) or len(raw_operators) != grid.size:
        raise LayerCoupledGateInputError(
            "effective_reflection_kraus_operators must contain one 4x4 operator per response-grid coordinate."
        )
    operators: list[np.ndarray] = []
    grid_operator_norms: list[float] = []
    for index, raw in enumerate(raw_operators):
        operator = parse_complex(raw, (DIMENSION, DIMENSION),
                                 f"effective_reflection_kraus_operators[{index}]")
        grid_operator_norms.append(validate_contraction(operator, f"Layer 1 response operator {index}"))
        operators.append(operator)

    slot_records: list[dict[str, Any]] = []
    composite = np.eye(DIMENSION, dtype=complex)
    for slot, coordinate in enumerate(q1):
        reflected, bracket = interpolate_operator(grid, operators, float(coordinate))
        largest_singular = validate_contraction(reflected, f"interpolated Layer 1 operator at slot {slot}")
        # Time ordering: the later slot acts on the left of the accumulated map.
        composite = reflected @ composite
        slot_records.append({
            "slot": slot,
            "layer2_structural_coordinate_nm": float(q2[slot]),
            "mapped_layer1_deformation_nm": float(coordinate),
            "response_interpolation": bracket,
            "effective_reflection_operator_largest_singular_value": largest_singular,
        })

    success_effect = composite.conj().T @ composite
    success_effect = (success_effect + success_effect.conj().T) / 2
    effect_eigenvalues = np.linalg.eigvalsh(success_effect)
    if float(effect_eigenvalues.min()) < -1e-8 or float(effect_eigenvalues.max()) > 1.0 + 1e-8:
        raise LayerCoupledGateInputError("Composed accepted-reflection effect must satisfy 0 <= K†K <= I.")
    no_herald_effect = np.eye(DIMENSION) - success_effect
    if float(np.linalg.eigvalsh((no_herald_effect + no_herald_effect.conj().T) / 2).min()) < -1e-8:
        raise LayerCoupledGateInputError("Composed no-herald effect is not positive semidefinite.")

    trace_effect = float(np.trace(success_effect).real)
    if trace_effect <= 1e-14:
        raise LayerCoupledGateInputError("The composed accepted-reflection operation has zero success probability.")
    overlap = float(abs(np.trace(target.conj().T @ composite)) ** 2)
    process_fidelity = overlap / (DIMENSION * trace_effect)
    success_weighted_average = (trace_effect + overlap) / ((DIMENSION + 1.0) * trace_effect)
    state_independent, effect_deviation = state_independent_success(success_effect)
    standard_average = (
        (DIMENSION * process_fidelity + 1.0) / (DIMENSION + 1.0)
        if state_independent else None
    )
    probability_mean = trace_effect / DIMENSION
    return {
        "status": "LAYER_COUPLED_GATE_ANALYSIS_COMPLETED",
        "gate_name": config.get("gate_name"),
        "operation_definition": (
            "Layer 2 structural-coordinate sequence mapped through a reviewed interlayer calibration "
            "to Layer 1 deformation; the calibrated spin-conditioned accepted-reflection operators "
            "are then composed in time order."
        ),
        "provenance": provenance,
        "layer_control_chain": {
            "layer2_control_positions_nm": q2.tolist(),
            "interlayer_transfer_gain_layer2_to_layer1": gain,
            "interlayer_transfer_offset_layer1_nm": offset,
            "mapped_layer1_deformation_positions_nm": q1.tolist(),
            "layer1_response_grid_nm": grid.tolist(),
            "layer1_grid_operator_largest_singular_values": grid_operator_norms,
            "slot_records": slot_records,
            "composition_order": "K_total = K_slot_N ... K_slot_2 K_slot_1; later control slots multiply on the left",
        },
        "metrics": {
            "accepted_reflection_probability_per_attempt_maximally_mixed_input": probability_mean,
            "no_herald_probability_per_attempt_maximally_mixed_input": float(np.trace(no_herald_effect).real) / DIMENSION,
            "conditional_choi_process_fidelity_given_accepted_reflection": process_fidelity,
            "success_weighted_average_gate_fidelity_given_accepted_reflection": success_weighted_average,
            "success_is_input_state_independent": state_independent,
            "average_gate_fidelity_CPTP_if_success_is_state_independent": standard_average,
            "accepted_reflection_effect_eigenvalue_range": [
                float(effect_eigenvalues.min()), float(effect_eigenvalues.max())
            ],
            "accepted_reflection_effect_scalar_identity_deviation": effect_deviation,
            "no_herald_effect_minimum_eigenvalue": float(np.linalg.eigvalsh(no_herald_effect).min()),
            "target_operator_overlap_numerator": overlap,
        },
        "composite_accepted_reflection_kraus_operator": [
            [[float(value.real), float(value.imag)] for value in row] for row in composite
        ],
        "interpretation": [
            "The gate operation is generated by the Layer 2 control trajectory through its calibrated effect on the Layer 1 spin-conditioned reflection response; it is not inserted as an unrelated abstract gate.",
            "The Layer 1 matrices must be effective logical-spin Kraus operators for an accepted reflected optical branch after optical preparation, output-mode selection or detection, and feed-forward. Bare DBR reflectance or a scalar mirror coefficient is insufficient.",
            "The interlayer gain and offset are a calibrated transfer relation, not an assumption that separated structures are mechanically joined. If Layer 3 or another control path mediates the response, that path must be included in its calibration.",
            "The standard CPTP average gate fidelity is reported only when the accepted-reflection probability is input-state independent. Otherwise use the success-weighted metric and the exact success-effect eigenvalue range.",
            "This first implementation has one accepted reflection branch and no separate computational leakage subspace. Multiple detector outcomes, leakage, spin dephasing and additional loss channels require an outcome-resolved extension or the existing heralded-gate model.",
            "The response grid is interpolated only within its measured/simulated range; no extrapolation is permitted. Interpolated operators are rechecked for contraction.",
            "A numerical result from this model is only as physical as the Layer 2 motion, interlayer calibration and Layer 1 reflection operators supplied with traceable provenance."
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()

    config_bytes = args.config.read_bytes()
    config = json.loads(config_bytes)
    try:
        result = analyze(config)
    except LayerCoupledGateInputError as exc:
        if args.expect_blocked:
            print(f"PASS: incomplete/unapproved layer-coupled input is blocked: {exc}")
            return 0
        raise SystemExit(f"Layer-coupled gate analysis blocked: {exc}") from exc
    if args.expect_blocked:
        raise SystemExit("Expected the layer-coupled gate template to remain blocked, but it was authorized.")
    result["input_sha256"] = hashlib.sha256(config_bytes).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "output": str(args.output),
                      "metrics": result["metrics"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

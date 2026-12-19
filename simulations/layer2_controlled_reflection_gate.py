#!/usr/bin/env python3
"""Two-qubit controlled reflection gate from Layer 2 motion and Layer 1 SnV reflection.

Layer 2 logical |0> and |1> follow distinct coherent structural trajectories.
Those trajectories are transferred to Layer 1 deformation, shifted into cavity
detuning, and evaluated with the SnV-cavity spin-branch reflection response.
The four complex amplitudes form a diagonal 4x4 controlled-reflection operator.
A calibrated control-branch coherence visibility accounts for dephasing caused
by distinguishability of the two structural trajectories.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

try:
    from simulations.sn_v_cavity_qed_input_output import reflection_coefficient
except ModuleNotFoundError:
    from sn_v_cavity_qed_input_output import reflection_coefficient

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SHARED = ROOT / "config" / "design_assumptions.json"
DEFAULT_CONFIG = ROOT / "config" / "layer2_controlled_reflection_gate_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "layer2_controlled_reflection_gate" / "summary.json"
DIMENSION = 4


class ControlledReflectionGateInputError(ValueError):
    """Raised when the coherent motion-controlled reflection gate is not reviewed/physical."""


def finite_number(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise ControlledReflectionGateInputError(f"{name} must be a finite number.")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ControlledReflectionGateInputError(f"{name} must be a finite number.") from exc
    if not math.isfinite(result):
        raise ControlledReflectionGateInputError(f"{name} must be a finite number.")
    return result


def require_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ControlledReflectionGateInputError(f"{name} is required.")
    return value.strip()


def finite_vector(value: Any, name: str) -> np.ndarray:
    try:
        result = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ControlledReflectionGateInputError(f"{name} must be a numeric vector.") from exc
    if result.ndim != 1 or result.size < 1 or not np.all(np.isfinite(result)):
        raise ControlledReflectionGateInputError(f"{name} must be a finite, non-empty vector.")
    return result


def parse_complex_matrix(value: Any, shape: tuple[int, int], name: str) -> np.ndarray:
    try:
        arr = np.asarray(value, dtype=float)
    except (TypeError, ValueError) as exc:
        raise ControlledReflectionGateInputError(f"{name} must be a finite matrix.") from exc
    if arr.shape == shape + (2,):
        matrix = arr[..., 0] + 1j * arr[..., 1]
    elif arr.shape == shape:
        matrix = arr.astype(complex)
    else:
        raise ControlledReflectionGateInputError(
            f"{name} must have shape {shape}, or {shape + (2,)} as [real, imaginary]."
        )
    if not np.all(np.isfinite(matrix)):
        raise ControlledReflectionGateInputError(f"{name} contains non-finite values.")
    return matrix


def require_unitary(matrix: np.ndarray, name: str) -> None:
    if not np.allclose(matrix.conj().T @ matrix, np.eye(matrix.shape[0]), atol=1e-8, rtol=0):
        raise ControlledReflectionGateInputError(f"{name} must be unitary.")


def validated_inputs(config: dict[str, Any], shared: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_LAYER2_CONTROLLED_REFLECTION_GATE_INPUT":
        raise ControlledReflectionGateInputError(
            "status must be REVIEWED_LAYER2_CONTROLLED_REFLECTION_GATE_INPUT."
        )
    if config.get("model_authorized") is not True:
        raise ControlledReflectionGateInputError("model_authorized must be true after technical review.")

    review = config.get("review") or {}
    for key in (
        "layer2_logical_motion_map_reviewed",
        "coherent_control_preservation_reviewed",
        "interlayer_transfer_reviewed",
        "layer1_cavity_motion_sensitivity_reviewed",
        "cavity_qed_parameters_reviewed",
        "snv_selection_rules_reviewed",
        "target_gate_and_feedforward_reviewed",
    ):
        if review.get(key) is not True:
            raise ControlledReflectionGateInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        require_text(review.get(key), f"review.{key}")

    provenance = config.get("provenance") or {}
    for key in (
        "layer2_logical_motion_map_source",
        "structural_branch_coherence_measurement",
        "interlayer_transfer_calibration",
        "cavity_detuning_motion_sensitivity_source",
        "cavity_qed_rate_sources",
        "snv_selection_rule_source",
        "target_gate_and_feedforward_definition",
        "device_or_sample_id",
        "operating_point",
        "uncertainty_record",
    ):
        require_text(provenance.get(key), f"provenance.{key}")

    operating = config.get("operating_point") or {}
    wavelength = finite_number(operating.get("wavelength_nm"), "operating_point.wavelength_nm")
    temperature = finite_number(operating.get("temperature_K"), "operating_point.temperature_K")
    if not math.isclose(wavelength, float(shared["wavelength_nm"]), rel_tol=0, abs_tol=1e-8):
        raise ControlledReflectionGateInputError(
            "Operating wavelength must match config/design_assumptions.json."
        )
    temperature_range = shared.get("temperature_K_range", [])
    if len(temperature_range) != 2 or not float(temperature_range[0]) <= temperature <= float(temperature_range[1]):
        raise ControlledReflectionGateInputError(
            "Temperature must lie inside the shared configured temperature range."
        )

    control = config.get("layer2_logical_control") or {}
    sequences = control.get("structural_coordinate_sequences_nm_by_basis") or {}
    if set(sequences) != {"0", "1"}:
        raise ControlledReflectionGateInputError(
            "Layer 2 must provide separate structural coordinate sequences for logical basis states '0' and '1'."
        )
    q20 = finite_vector(sequences["0"], "layer2_logical_control.structural_coordinate_sequences_nm_by_basis.0")
    q21 = finite_vector(sequences["1"], "layer2_logical_control.structural_coordinate_sequences_nm_by_basis.1")
    if q20.size != q21.size:
        raise ControlledReflectionGateInputError(
            "Layer 2 logical basis trajectories must contain the same number of ordered interaction slots."
        )
    if np.allclose(q20, q21, atol=1e-12, rtol=0):
        raise ControlledReflectionGateInputError(
            "Layer 2 logical basis states must produce distinct structural trajectories for a controlled response."
        )
    transfer = config.get("interlayer_transfer") or {}
    gain = finite_number(transfer.get("gain_layer2_to_layer1"), "interlayer_transfer.gain_layer2_to_layer1")
    offset = finite_number(transfer.get("offset_layer1_nm"), "interlayer_transfer.offset_layer1_nm")
    require_text(transfer.get("calibration_record"), "interlayer_transfer.calibration_record")
    q10, q11 = gain * q20 + offset, gain * q21 + offset

    mechanics = config.get("layer1_cavity_mechanics") or {}
    q1_ref = finite_number(mechanics.get("reference_layer1_deformation_nm"),
                           "layer1_cavity_mechanics.reference_layer1_deformation_nm")
    dc_ref = finite_number(mechanics.get("cavity_detuning_at_reference_rad_per_s"),
                           "layer1_cavity_mechanics.cavity_detuning_at_reference_rad_per_s")
    dc_sensitivity = finite_number(mechanics.get("cavity_detuning_sensitivity_rad_per_s_per_nm"),
                                   "layer1_cavity_mechanics.cavity_detuning_sensitivity_rad_per_s_per_nm")
    require_text(mechanics.get("sensitivity_source"), "layer1_cavity_mechanics.sensitivity_source")
    dc0 = dc_ref + dc_sensitivity * (q10 - q1_ref)
    dc1 = dc_ref + dc_sensitivity * (q11 - q1_ref)

    cavity = config.get("cavity_qed") or {}
    rates_raw = cavity.get("rates_rad_per_s") or {}
    rate_keys = (
        "cavity_external_energy_decay_rate_kappa_ex",
        "cavity_internal_energy_decay_rate_kappa_i",
        "emitter_cavity_coupling_g",
        "emitter_population_decay_rate_gamma",
        "emitter_pure_dephasing_rate_gamma_phi",
    )
    rates = {key: finite_number(rates_raw.get(key), f"cavity_qed.rates_rad_per_s.{key}")
             for key in rate_keys}
    if rates["cavity_external_energy_decay_rate_kappa_ex"] <= 0:
        raise ControlledReflectionGateInputError("External cavity energy decay rate must be positive.")
    if rates["cavity_internal_energy_decay_rate_kappa_i"] < 0:
        raise ControlledReflectionGateInputError("Internal cavity energy decay rate must be nonnegative.")
    if rates["emitter_cavity_coupling_g"] < 0:
        raise ControlledReflectionGateInputError("Emitter-cavity coupling must be nonnegative.")
    if rates["emitter_population_decay_rate_gamma"] <= 0:
        raise ControlledReflectionGateInputError("Emitter population decay rate must be positive.")
    if rates["emitter_pure_dephasing_rate_gamma_phi"] < 0:
        raise ControlledReflectionGateInputError("Emitter pure-dephasing rate must be nonnegative.")
    selectivity = cavity.get("spin_selectivity") or {}
    spin0, spin1 = selectivity.get("spin_0_transition_coupled"), selectivity.get("spin_1_transition_coupled")
    if not isinstance(spin0, bool) or not isinstance(spin1, bool) or spin0 == spin1:
        raise ControlledReflectionGateInputError(
            "Spin-0 and spin-1 transition coupling flags must be different booleans."
        )
    require_text(selectivity.get("selection_rule_source"), "cavity_qed.spin_selectivity.selection_rule_source")
    emitter_detuning = finite_number(cavity.get("emitter_detuning_rad_per_s"),
                                     "cavity_qed.emitter_detuning_rad_per_s")

    coherence = config.get("structural_control_coherence") or {}
    visibility = finite_number(coherence.get("branch_coherence_visibility"),
                               "structural_control_coherence.branch_coherence_visibility")
    if not 0.0 <= visibility <= 1.0:
        raise ControlledReflectionGateInputError("branch_coherence_visibility must be in [0, 1].")
    require_text(coherence.get("measurement_record"),
                 "structural_control_coherence.measurement_record")

    target_raw = config.get("target_unitary_4x4")
    target = parse_complex_matrix(target_raw, (DIMENSION, DIMENSION), "target_unitary_4x4")
    require_unitary(target, "target_unitary_4x4")

    return {
        "wavelength_nm": wavelength,
        "temperature_K": temperature,
        "q20": q20, "q21": q21, "q10": q10, "q11": q11,
        "gain": gain, "offset": offset,
        "q1_ref": q1_ref, "dc_ref": dc_ref, "dc_sensitivity": dc_sensitivity,
        "dc0": dc0, "dc1": dc1, "rates": rates,
        "spin0_coupled": spin0, "spin1_coupled": spin1,
        "emitter_detuning": emitter_detuning, "visibility": visibility,
        "target": target, "provenance": provenance,
    }


def analyze(config: dict[str, Any], shared: dict[str, Any]) -> dict[str, Any]:
    v = validated_inputs(config, shared)
    rates = v["rates"]
    control_basis_data: dict[str, Any] = {}
    # Basis ordering is |Layer2,Layer1> = |00>, |01>, |10>, |11>.
    final_amplitudes: dict[str, complex] = {}
    for control_label, q2, q1, dc_sequence in (
        ("0", v["q20"], v["q10"], v["dc0"]),
        ("1", v["q21"], v["q11"], v["dc1"]),
    ):
        branch_data = []
        products = {"spin_0": 1.0 + 0.0j, "spin_1": 1.0 + 0.0j}
        for slot, (q2_position, q1_position, detuning) in enumerate(zip(q2, q1, dc_sequence)):
            spin_amplitudes: dict[str, complex] = {}
            for spin_label, coupled in (
                ("spin_0", v["spin0_coupled"]),
                ("spin_1", v["spin1_coupled"]),
            ):
                amplitude = reflection_coefficient(
                    rates["cavity_external_energy_decay_rate_kappa_ex"],
                    rates["cavity_internal_energy_decay_rate_kappa_i"],
                    rates["emitter_cavity_coupling_g"],
                    rates["emitter_population_decay_rate_gamma"],
                    rates["emitter_pure_dephasing_rate_gamma_phi"],
                    float(detuning),
                    v["emitter_detuning"],
                    coupled,
                )
                probability = float(abs(amplitude) ** 2)
                if probability > 1.0 + 1e-8:
                    raise ControlledReflectionGateInputError(
                        f"{spin_label} reflection probability exceeds one in control branch {control_label}, slot {slot}."
                    )
                spin_amplitudes[spin_label] = amplitude
                products[spin_label] *= amplitude
            branch_data.append({
                "interaction_slot": slot,
                "layer2_coordinate_nm": float(q2_position),
                "mapped_layer1_deformation_nm": float(q1_position),
                "cavity_detuning_rad_per_s": float(detuning),
                "spin_0_reflection_amplitude_real_imag": [
                    float(spin_amplitudes["spin_0"].real), float(spin_amplitudes["spin_0"].imag)
                ],
                "spin_1_reflection_amplitude_real_imag": [
                    float(spin_amplitudes["spin_1"].real), float(spin_amplitudes["spin_1"].imag)
                ],
                "spin_0_reflection_probability": float(abs(spin_amplitudes["spin_0"]) ** 2),
                "spin_1_reflection_probability": float(abs(spin_amplitudes["spin_1"]) ** 2),
                "spin_branch_phase_contrast_rad": float(np.angle(
                    spin_amplitudes["spin_0"] * np.conjugate(spin_amplitudes["spin_1"])
                )),
            })
        control_basis_data[control_label] = {
            "layer2_structural_coordinates_nm": q2.tolist(),
            "mapped_layer1_deformation_nm": q1.tolist(),
            "cavity_detuning_sequence_rad_per_s": dc_sequence.tolist(),
            "interaction_slots": branch_data,
        }
        final_amplitudes[f"{control_label}0"] = products["spin_0"]
        final_amplitudes[f"{control_label}1"] = products["spin_1"]

    diagonal = np.array([
        final_amplitudes["00"], final_amplitudes["01"],
        final_amplitudes["10"], final_amplitudes["11"],
    ], dtype=complex)
    reflection_operator = np.diag(diagonal)
    if float(np.max(np.abs(diagonal))) > 1.0 + 1e-8:
        raise ControlledReflectionGateInputError("Composed reflected logical amplitudes must remain contractive.")

    # A phase-damping channel models loss of coherence between distinguishable
    # Layer 2 structural branches, without inventing a coherent gate fidelity.
    visibility = v["visibility"]
    dephase_0 = math.sqrt((1.0 + visibility) / 2.0) * np.eye(DIMENSION, dtype=complex)
    z_control = np.diag([1.0, 1.0, -1.0, -1.0]).astype(complex)
    dephase_1 = math.sqrt((1.0 - visibility) / 2.0) * z_control
    kraus = [dephase_0 @ reflection_operator]
    if np.linalg.norm(dephase_1) > 1e-14:
        kraus.append(dephase_1 @ reflection_operator)

    effect = sum((item.conj().T @ item for item in kraus),
                 np.zeros((DIMENSION, DIMENSION), dtype=complex))
    effect = (effect + effect.conj().T) / 2.0
    effect_eigenvalues = np.linalg.eigvalsh(effect)
    if float(effect_eigenvalues.min()) < -1e-8 or float(effect_eigenvalues.max()) > 1.0 + 1e-8:
        raise ControlledReflectionGateInputError("Accepted reflected operation is not trace-nonincreasing.")
    no_herald_effect = np.eye(DIMENSION) - effect
    if float(np.linalg.eigvalsh((no_herald_effect + no_herald_effect.conj().T) / 2).min()) < -1e-8:
        raise ControlledReflectionGateInputError("No-reflection effect is not positive semidefinite.")

    trace_effect = float(np.trace(effect).real)
    if trace_effect <= 1e-14:
        raise ControlledReflectionGateInputError("Accepted reflected operation has zero success probability.")
    overlap = float(sum(abs(np.trace(v["target"].conj().T @ item)) ** 2 for item in kraus))
    process_fidelity = overlap / (DIMENSION * trace_effect)
    success_weighted_average = (trace_effect + overlap) / ((DIMENSION + 1.0) * trace_effect)
    success_independent = float(np.linalg.norm(
        effect - (trace_effect / DIMENSION) * np.eye(DIMENSION), ord=2
    )) <= 1e-8 * max(1.0, trace_effect / DIMENSION)
    standard_average = (
        (DIMENSION * process_fidelity + 1.0) / (DIMENSION + 1.0)
        if success_independent else None
    )

    nonlocal_product = (
        final_amplitudes["00"] * final_amplitudes["11"] *
        np.conjugate(final_amplitudes["01"]) * np.conjugate(final_amplitudes["10"])
    )
    entangling_phase = float(np.angle(nonlocal_product)) if abs(nonlocal_product) > 1e-14 else None
    entangling = (
        bool(abs(np.exp(1j * entangling_phase) - 1.0) > 1e-6)
        if entangling_phase is not None else None
    )
    target = v["target"]
    return {
        "status": "LAYER2_CONTROLLED_LAYER1_REFLECTION_GATE_ANALYSIS_COMPLETED",
        "gate_name": config.get("gate_name"),
        "logical_basis": {
            "ordering": ["|00>", "|01>", "|10>", "|11>"],
            "first_qubit": "Layer 2 logical structural-control basis state",
            "second_qubit": "Layer 1 SnV spin basis state",
        },
        "operation_definition": (
            "The Layer 2 logical basis states drive distinct coherent structural trajectories. "
            "Each trajectory is transferred to Layer 1 deformation and cavity detuning; the "
            "spin-dependent Layer 1 reflection amplitudes form the four diagonal entries of "
            "the two-qubit controlled-reflection operator."
        ),
        "control_path": {
            "layer2_basis_0": control_basis_data["0"],
            "layer2_basis_1": control_basis_data["1"],
            "interlayer_transfer_gain": v["gain"],
            "interlayer_transfer_offset_nm": v["offset"],
            "layer1_cavity_reference_deformation_nm": v["q1_ref"],
            "cavity_detuning_reference_rad_per_s": v["dc_ref"],
            "cavity_detuning_sensitivity_rad_per_s_per_nm": v["dc_sensitivity"],
        },
        "structural_control_coherence": {
            "branch_coherence_visibility": visibility,
            "interpretation": "Real visibility applied as a phase-damping channel between Layer 2 logical structural branches; 1 preserves coherence, 0 fully dephases it.",
        },
        "cavity_qed": {
            "rates_rad_per_s": rates,
            "emitter_detuning_rad_per_s": v["emitter_detuning"],
            "spin_0_transition_coupled": v["spin0_coupled"],
            "spin_1_transition_coupled": v["spin1_coupled"],
        },
        "composite_reflection_operator_diagonal_real_imag": [
            [float(x.real), float(x.imag)] for x in diagonal
        ],
        "composite_reflection_operator_4x4": [
            [[float(x.real), float(x.imag)] for x in row]
            for row in reflection_operator
        ],
        "kraus_operators_after_structural_branch_dephasing": [
            [[[float(x.real), float(x.imag)] for x in row] for row in item]
            for item in kraus
        ],
        "metrics": {
            "accepted_reflection_probability_per_attempt_maximally_mixed_input": trace_effect / DIMENSION,
            "no_reflection_probability_per_attempt_maximally_mixed_input": float(np.trace(no_herald_effect).real) / DIMENSION,
            "conditional_choi_process_fidelity_given_accepted_reflection": process_fidelity,
            "success_weighted_average_gate_fidelity_given_accepted_reflection": success_weighted_average,
            "average_gate_fidelity_CPTP_if_success_is_state_independent": standard_average,
            "success_is_input_state_independent": success_independent,
            "accepted_effect_eigenvalue_range": [float(effect_eigenvalues.min()), float(effect_eigenvalues.max())],
            "nonlocal_controlled_phase_rad": entangling_phase,
            "nonlocal_reflection_is_entangling_in_ideal_diagonal_model": entangling,
            "structural_control_coherence_preserved": bool(visibility > 1e-8),
            "entangling_controlled_reflection_with_measured_coherence": (
                bool(entangling and visibility > 1e-8) if entangling is not None else None
            ),
            "distance_of_nonlocal_phase_from_ideal_CZ_rad": (
                float(abs(np.angle(np.exp(1j * (entangling_phase - math.pi)))))
                if entangling_phase is not None else None
            ),
            "target_process_overlap_numerator": overlap,
        },
        "provenance": v["provenance"],
        "interpretation": [
            "The 4x4 gate is constructed from the Layer 2 logical basis-dependent structural trajectories and the Layer 1 SnV spin-dependent cavity reflections; it is not entered as an unrelated abstract gate.",
            "A nonzero nonlocal controlled phase is an entangling interaction in the ideal diagonal two-qubit model. The process fidelity is compared against the reviewed target unitary, including declared local phase/feed-forward corrections.",
            "Structural branch coherence visibility is essential. A classical actuator command that does not preserve coherence between the two Layer 2 logical basis branches is not, by itself, a coherent two-qubit gate.",
            "The single-sided cavity-QED model is weak-excitation and one-effective-transition. It does not include full multi-level SnV dynamics, photon wavepacket scattering, extra optical ports, detector outcomes or two-node routing.",
            "The accepted reflection map is trace-decreasing; its complement is no-reflection/rejected event. All optical loss channels are lumped into failure in this reduced model.",
            "The result is a numerical prediction only to the extent that the motion map, interlayer transfer, cavity sensitivity, cavity rates, selection rules and coherence visibility are physically sourced and reviewed."
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shared-config", type=Path, default=DEFAULT_SHARED)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    config_raw = args.config.read_bytes()
    shared_raw = args.shared_config.read_bytes()
    config = json.loads(config_raw.decode("utf-8"))
    shared = json.loads(shared_raw.decode("utf-8"))
    try:
        report = analyze(config, shared)
    except (ControlledReflectionGateInputError, KeyError, TypeError, ValueError, np.linalg.LinAlgError) as exc:
        if args.expect_blocked:
            print(f"PASS: incomplete Layer 2 controlled-reflection gate inputs are blocked: {exc}")
            return 0
        raise SystemExit(f"Layer 2 controlled-reflection gate analysis blocked: {exc}") from exc
    if args.expect_blocked:
        raise SystemExit("Expected the Layer 2 controlled-reflection gate template to remain blocked.")
    report["configuration_sha256"] = hashlib.sha256(config_raw).hexdigest()
    report["shared_configuration_sha256"] = hashlib.sha256(shared_raw).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "output": str(args.output),
                      "metrics": report["metrics"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

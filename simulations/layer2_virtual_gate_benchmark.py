#!/usr/bin/env python3
"""Architecture-specific virtual benchmark for the TRIFLECT Layer 2 reflection CZ.

All input values are explicitly synthetic. The script reuses the repository's
single-sided SnV-cavity reflection coefficient, optimizes a symmetric
Layer-2-controlled detuning pair for a CZ nonlocal phase, assumes ideal local
Z phase feed-forward, and reports heralded-channel metrics and sensitivity.
"""
from __future__ import annotations

import argparse
import csv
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
DEFAULT_CONFIG = ROOT / "config" / "layer2_virtual_gate_benchmark_assumptions.json"
DEFAULT_OUTPUT_DIR = ROOT / "results" / "layer2_virtual_gate"
DIMENSION = 4
TARGET_CZ = np.diag([1.0, 1.0, 1.0, -1.0]).astype(complex)
Z_CONTROL = np.diag([1.0, 1.0, -1.0, -1.0]).astype(complex)


def _finite_positive(value: Any, name: str, allow_zero: bool = False) -> float:
    result = float(value)
    if not math.isfinite(result) or (result < 0 if allow_zero else result <= 0):
        raise ValueError(f"{name} must be finite and {'nonnegative' if allow_zero else 'positive'}.")
    return result


def validate_config(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("benchmark_status") != "ILLUSTRATIVE_VIRTUAL_ONLY":
        raise ValueError("Only ILLUSTRATIVE_VIRTUAL_ONLY configurations are accepted.")
    for flag in ("not_measured_device_data", "not_calibrated_device_data", "not_foundry_process_data"):
        if config.get(flag) is not True:
            raise ValueError(f"{flag} must be true.")
    if not config.get("assumption_basis"):
        raise ValueError("assumption_basis is required.")
    operating = config.get("operating_point") or {}
    _finite_positive(operating.get("wavelength_nm"), "operating_point.wavelength_nm")
    _finite_positive(operating.get("temperature_K"), "operating_point.temperature_K")
    control = config.get("layer2_control") or {}
    coords = control.get("structural_coordinates_nm") or {}
    if set(coords) != {"0", "1"}:
        raise ValueError("Layer 2 must specify both logical structural coordinates.")
    q0 = float(coords["0"])
    q1 = float(coords["1"])
    if not math.isfinite(q0) or not math.isfinite(q1) or math.isclose(q0, q1, abs_tol=1e-12):
        raise ValueError("Layer 2 logical trajectories must be distinct finite coordinates.")
    transfer = _finite_positive(control.get("interlayer_transfer_gain"), "interlayer_transfer_gain")
    detuning_reference = float(control.get("cavity_detuning_reference_rad_per_s", 0.0))
    if not math.isfinite(detuning_reference) or abs(detuning_reference) > 1e-12:
        raise ValueError("This symmetric virtual CZ screen assumes zero reference cavity detuning.")
    offset = float(control.get("interlayer_transfer_offset_nm"))
    if not math.isfinite(offset):
        raise ValueError("interlayer_transfer_offset_nm must be finite.")
    rates = config.get("cavity_qed") or {}
    _finite_positive(rates.get("kappa_external_rad_per_s"), "kappa_external_rad_per_s")
    _finite_positive(rates.get("kappa_internal_rad_per_s"), "kappa_internal_rad_per_s", allow_zero=True)
    _finite_positive(rates.get("emitter_cavity_coupling_g_rad_per_s"), "emitter_cavity_coupling_g_rad_per_s")
    _finite_positive(rates.get("emitter_population_decay_gamma_rad_per_s"), "emitter_population_decay_gamma_rad_per_s")
    _finite_positive(rates.get("emitter_pure_dephasing_gamma_phi_rad_per_s"), "emitter_pure_dephasing_gamma_phi_rad_per_s", allow_zero=True)
    _finite_positive(rates.get("emitter_detuning_rad_per_s"), "emitter_detuning_rad_per_s", allow_zero=True)
    if rates.get("spin_0_transition_coupled") is not True or rates.get("spin_1_transition_coupled") is not False:
        raise ValueError("This virtual profile expects mutually exclusive spin-branch coupling flags.")
    visibility = float(config.get("structural_branch_coherence_visibility"))
    if not math.isfinite(visibility) or not 0.0 <= visibility <= 1.0:
        raise ValueError("structural_branch_coherence_visibility must lie in [0,1].")
    feedforward = config.get("phase_feedforward") or {}
    if feedforward.get("enabled") is not True:
        raise ValueError("The virtual CZ benchmark requires explicit ideal local phase feed-forward.")
    if feedforward.get("implementation_status") != "VIRTUAL_IDEAL_CORRECTION_ONLY":
        raise ValueError("Phase feed-forward must remain labelled virtual-only.")
    return {
        "q0": q0, "q1": q1, "gain": transfer, "offset": offset,
        "rates": rates, "visibility": visibility,
        "sweeps": config.get("sensitivity_sweeps") or {},
    }


def _reflection_pair(detuning: float, rates: dict[str, Any]) -> tuple[complex, complex]:
    args = (
        float(rates["kappa_external_rad_per_s"]),
        float(rates["kappa_internal_rad_per_s"]),
        float(rates["emitter_cavity_coupling_g_rad_per_s"]),
        float(rates["emitter_population_decay_gamma_rad_per_s"]),
        float(rates["emitter_pure_dephasing_gamma_phi_rad_per_s"]),
        float(detuning),
        float(rates["emitter_detuning_rad_per_s"]),
    )
    coupled = reflection_coefficient(*args, True)
    uncoupled = reflection_coefficient(*args, False)
    if abs(coupled) > 1.0 + 1e-8 or abs(uncoupled) > 1.0 + 1e-8:
        raise ValueError("Reflection response is non-contractive for this one-port virtual model.")
    return coupled, uncoupled


def _phase_ratio(detuning: float, rates: dict[str, Any]) -> float:
    coupled, uncoupled = _reflection_pair(detuning, rates)
    return float(np.angle(coupled / uncoupled))


def optimize_cz_detuning(rates: dict[str, Any]) -> float:
    """Find d>0 where arg(r_coupled/r_uncoupled)=pi/2.

    Symmetric Layer-2 branches at -d and +d then produce a CZ nonlocal
    phase (modulo 2*pi) in the ideal diagonal reflection model.
    """
    kappa = float(rates["kappa_external_rad_per_s"]) + float(rates["kappa_internal_rad_per_s"])
    low = max(1.0, kappa * 1e-10)
    high = kappa * 100.0
    target = math.pi / 2.0
    f_low = _phase_ratio(low, rates) - target
    f_high = _phase_ratio(high, rates) - target
    if f_low * f_high > 0:
        raise ValueError("Could not bracket the pi/2 spin-branch phase point for this parameter set.")
    for _ in range(120):
        middle = (low + high) / 2.0
        f_middle = _phase_ratio(middle, rates) - target
        if f_middle > 0:
            low = middle
        else:
            high = middle
    return (low + high) / 2.0


def evaluate_gate(
    rates: dict[str, Any],
    visibility: float,
    detuning_calibration_error_fraction: float = 0.0,
) -> dict[str, Any]:
    """Evaluate a heralded diagonal CZ channel after ideal local phase correction."""
    if not 0.0 <= float(visibility) <= 1.0:
        raise ValueError("visibility must lie in [0,1].")
    nominal_detuning = optimize_cz_detuning(rates)
    actual_detuning = nominal_detuning * (1.0 + float(detuning_calibration_error_fraction))
    if actual_detuning <= 0:
        raise ValueError("Actual detuning must remain positive.")
    c_neg, u_neg = _reflection_pair(-actual_detuning, rates)
    c_pos, u_pos = _reflection_pair(actual_detuning, rates)
    amplitudes = np.asarray([c_neg, u_neg, c_pos, u_pos], dtype=complex)
    magnitudes = np.abs(amplitudes)
    if not np.all(np.isfinite(magnitudes)) or float(np.max(magnitudes)) > 1.0 + 1e-8:
        raise ValueError("Invalid reflected logical amplitudes.")

    nonlocal_phase = float(np.angle(amplitudes[0] * amplitudes[3] *
                                    np.conjugate(amplitudes[1]) * np.conjugate(amplitudes[2])))
    phase_error = float(np.angle(np.exp(1j * (nonlocal_phase - math.pi))))

    # Calibrate the global phase and two independent local Z phases using the
    # first three basis branches. The remaining |11> phase is the invariant
    # nonlocal phase; any mismatch from pi remains as a real CZ error.
    raw_phases = np.angle(amplitudes)
    global_phase = -float(raw_phases[0])
    z_spin = float(raw_phases[0] - raw_phases[1])
    z_control = float(raw_phases[0] - raw_phases[2])
    local_phase_vector = np.asarray([
        global_phase,
        global_phase + z_spin,
        global_phase + z_control,
        global_phase + z_spin + z_control,
    ])
    corrected = amplitudes * np.exp(1j * local_phase_vector)
    residual = np.asarray([1.0, 1.0, 1.0, np.exp(1j * phase_error)], dtype=complex)

    # The structural-branch visibility is a phase-damping channel on the
    # Layer-2 control qubit. Both accepted Kraus branches are included.
    c0 = math.sqrt((1.0 + float(visibility)) / 2.0)
    c1 = math.sqrt((1.0 - float(visibility)) / 2.0)
    trace_effect = float(np.sum(magnitudes ** 2))
    trace_target_k0 = complex(np.sum(magnitudes * residual))
    trace_target_k1 = complex(np.sum(np.asarray([1, 1, -1, -1]) * magnitudes * residual))
    overlap = c0 ** 2 * abs(trace_target_k0) ** 2 + c1 ** 2 * abs(trace_target_k1) ** 2
    process_fidelity = float(overlap / (DIMENSION * trace_effect))
    success_weighted_average = float((trace_effect + overlap) / ((DIMENSION + 1.0) * trace_effect))
    basis_success = magnitudes ** 2
    success_mean = float(trace_effect / DIMENSION)
    success_independent = bool(float(np.max(basis_success) - np.min(basis_success)) <= 1e-10)
    conventional_average = (
        float((DIMENSION * process_fidelity + 1.0) / (DIMENSION + 1.0))
        if success_independent else None
    )
    return {
        "optimized_detuning_rad_per_s": float(nominal_detuning),
        "actual_detuning_rad_per_s": float(actual_detuning),
        "nonlocal_controlled_phase_rad": nonlocal_phase,
        "nonlocal_phase_error_rad": phase_error,
        "nonlocal_phase_error_deg": float(np.degrees(phase_error)),
        "ideal_local_phase_feedforward_rad": {
            "global_phase": global_phase,
            "z_rotation_layer2_control": z_control,
            "z_rotation_layer1_spin": z_spin,
        },
        "reflection_amplitudes_basis_order_00_01_10_11_real_imag": [
            [float(value.real), float(value.imag)] for value in amplitudes
        ],
        "basis_accepted_reflection_probabilities": [float(value) for value in basis_success],
        "accepted_reflection_probability_per_attempt_maximally_mixed_input": success_mean,
        "accepted_reflection_probability_minimum_basis_input": float(np.min(basis_success)),
        "accepted_reflection_probability_maximum_basis_input": float(np.max(basis_success)),
        "success_is_input_state_independent": success_independent,
        "conditional_choi_process_fidelity": process_fidelity,
        "success_weighted_average_gate_fidelity": success_weighted_average,
        "conventional_cptp_average_gate_fidelity": conventional_average,
        "corrected_reflection_amplitudes_basis_order_00_01_10_11_real_imag": [
            [float(value.real), float(value.imag)] for value in corrected
        ],
    }


def build_sensitivity_rows(config: dict[str, Any], validated: dict[str, Any]) -> list[dict[str, Any]]:
    base_rates = dict(validated["rates"])
    rows: list[dict[str, Any]] = []
    for visibility in validated["sweeps"].get("coherence_visibilities", []):
        result = evaluate_gate(base_rates, float(visibility))
        rows.append({
            "sweep": "structural_coherence_visibility",
            "input_value": float(visibility),
            "optimized_detuning_billion_rad_per_s": result["optimized_detuning_rad_per_s"] / 1e9,
            "nonlocal_phase_error_deg": result["nonlocal_phase_error_deg"],
            "conditional_process_fidelity_percent": 100.0 * result["conditional_choi_process_fidelity"],
            "success_weighted_average_gate_fidelity_percent": 100.0 * result["success_weighted_average_gate_fidelity"],
            "accepted_reflection_probability_percent": 100.0 * result["accepted_reflection_probability_per_attempt_maximally_mixed_input"],
        })
    base_kex = float(base_rates["kappa_external_rad_per_s"])
    for ratio in validated["sweeps"].get("internal_to_external_cavity_loss_ratios", []):
        rates = dict(base_rates)
        rates["kappa_internal_rad_per_s"] = base_kex * float(ratio)
        result = evaluate_gate(rates, validated["visibility"])
        rows.append({
            "sweep": "internal_to_external_cavity_loss_ratio",
            "input_value": float(ratio),
            "optimized_detuning_billion_rad_per_s": result["optimized_detuning_rad_per_s"] / 1e9,
            "nonlocal_phase_error_deg": result["nonlocal_phase_error_deg"],
            "conditional_process_fidelity_percent": 100.0 * result["conditional_choi_process_fidelity"],
            "success_weighted_average_gate_fidelity_percent": 100.0 * result["success_weighted_average_gate_fidelity"],
            "accepted_reflection_probability_percent": 100.0 * result["accepted_reflection_probability_per_attempt_maximally_mixed_input"],
        })
    for error in validated["sweeps"].get("detuning_calibration_error_fractions", []):
        result = evaluate_gate(base_rates, validated["visibility"], float(error))
        rows.append({
            "sweep": "detuning_calibration_error_fraction",
            "input_value": 100.0 * float(error),
            "optimized_detuning_billion_rad_per_s": result["optimized_detuning_rad_per_s"] / 1e9,
            "nonlocal_phase_error_deg": result["nonlocal_phase_error_deg"],
            "conditional_process_fidelity_percent": 100.0 * result["conditional_choi_process_fidelity"],
            "success_weighted_average_gate_fidelity_percent": 100.0 * result["success_weighted_average_gate_fidelity"],
            "accepted_reflection_probability_percent": 100.0 * result["accepted_reflection_probability_per_attempt_maximally_mixed_input"],
        })
    return rows


def build_report(config: dict[str, Any], config_sha256: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    validated = validate_config(config)
    base = evaluate_gate(validated["rates"], validated["visibility"])
    detuning_sensitivity = base["optimized_detuning_rad_per_s"] / (
        validated["gain"] * (validated["q1"] - validated["q0"]) / 2.0
    )
    if not math.isfinite(detuning_sensitivity) or detuning_sensitivity <= 0:
        raise ValueError("Derived virtual cavity detuning sensitivity must be finite and positive.")
    mapped_q0 = validated["gain"] * validated["q0"] + validated["offset"]
    mapped_q1 = validated["gain"] * validated["q1"] + validated["offset"]
    rows = build_sensitivity_rows(config, validated)
    report = {
        "schema_version": "TRIFLECT_LAYER2_VIRTUAL_GATE_REPORT_V1",
        "status": "VIRTUAL_LAYER2_CONTROLLED_Z_BENCHMARK_COMPLETED_NOT_DEVICE_PERFORMANCE",
        "benchmark_name": config["benchmark_name"],
        "target_gate": config["target_gate"],
        "not_measured_device_data": True,
        "not_calibrated_device_data": True,
        "not_foundry_process_data": True,
        "assumption_basis": config["assumption_basis"],
        "configuration_sha256": config_sha256,
        "operating_point": config["operating_point"],
        "architecture_path": {
            "layer2_coordinates_nm": {"0": validated["q0"], "1": validated["q1"]},
            "mapped_layer1_deformation_nm": {"0": mapped_q0, "1": mapped_q1},
            "interlayer_transfer_gain": validated["gain"],
            "interlayer_transfer_offset_nm": validated["offset"],
            "virtual_cavity_detuning_sensitivity_rad_per_s_per_nm": detuning_sensitivity,
            "layer1_cavity_detuning_rad_per_s": {
                "control_0": -base["optimized_detuning_rad_per_s"],
                "control_1": base["optimized_detuning_rad_per_s"],
            },
            "basis_order": ["|00>", "|01>", "|10>", "|11>"],
            "qubit_roles": {
                "first": "Layer 2 coherent structural-control basis",
                "second": "Layer 1 SnV spin basis",
            },
        },
        "synthetic_cavity_qed_parameters": {
            **validated["rates"],
            "single_emitter_cooperativity_using_population_decay_only": float(
                4.0 * float(validated["rates"]["emitter_cavity_coupling_g_rad_per_s"]) ** 2 /
                ((float(validated["rates"]["kappa_external_rad_per_s"]) +
                  float(validated["rates"]["kappa_internal_rad_per_s"])) *
                 float(validated["rates"]["emitter_population_decay_gamma_rad_per_s"]))
            ),
        },
        "structural_branch_coherence_visibility": validated["visibility"],
        "nominal_virtual_gate_metrics": base,
        "sensitivity_rows": rows,
        "interpretation_limits": config["interpretation_limits"],
        "reporting_note": (
            "The success-weighted average gate fidelity is conditional on accepted reflection and "
            "is not the conventional deterministic CPTP average gate fidelity because the accepted "
            "probability depends on the computational basis input."
        ),
    }
    return report, rows


def write_sensitivity_csv(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "sweep", "input_value", "optimized_detuning_billion_rad_per_s", "nonlocal_phase_error_deg",
        "conditional_process_fidelity_percent", "success_weighted_average_gate_fidelity_percent",
        "accepted_reflection_probability_percent",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_plot(rows: list[dict[str, Any]], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), constrained_layout=True)
    specifications = [
        ("structural_coherence_visibility", "Branch coherence visibility", "Fidelity (%)"),
        ("internal_to_external_cavity_loss_ratio", "Internal / external cavity loss", "Fidelity (%)"),
        ("detuning_calibration_error_fraction", "Detuning calibration error (%)", "Fidelity (%)"),
    ]
    for axis, (kind, title, ylabel) in zip(axes, specifications):
        group = [row for row in rows if row["sweep"] == kind]
        x = [row["input_value"] * (100.0 if kind == "structural_coherence_visibility" else 1.0) for row in group]
        y = [row["success_weighted_average_gate_fidelity_percent"] for row in group]
        axis.plot(x, y, marker="o", linewidth=2.1)
        axis.set_title(title, fontsize=10, weight="bold")
        axis.set_xlabel("Visibility (%)" if kind == "structural_coherence_visibility" else
                        "κᵢ / κₑ" if kind == "internal_to_external_cavity_loss_ratio" else "Calibration error (%)")
        axis.set_ylabel(ylabel)
        axis.grid(True, alpha=0.28)
        axis.set_ylim(min(y) - 0.35, max(y) + 0.35)
    fig.suptitle("TRIFLECT Layer 2 virtual CZ — sensitivity screen", fontsize=14, weight="bold")
    fig.text(0.5, -0.02, "Synthetic inputs • ideal local phase feed-forward • conditional reflected channel",
             ha="center", fontsize=9)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, format="svg", bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    raw = args.config.read_bytes()
    config = json.loads(raw.decode("utf-8"))
    digest = hashlib.sha256(raw).hexdigest()
    report, rows = build_report(config, digest)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_sensitivity_csv(rows, args.output_dir / "sensitivity.csv")
    write_plot(rows, args.output_dir / "sensitivity.svg")
    nominal = report["nominal_virtual_gate_metrics"]
    print(json.dumps({
        "status": report["status"],
        "configuration_sha256": digest,
        "conditional_process_fidelity_percent": 100.0 * nominal["conditional_choi_process_fidelity"],
        "success_weighted_average_gate_fidelity_percent": 100.0 * nominal["success_weighted_average_gate_fidelity"],
        "accepted_reflection_probability_percent": 100.0 * nominal["accepted_reflection_probability_per_attempt_maximally_mixed_input"],
        "nonlocal_controlled_phase_rad": nominal["nonlocal_controlled_phase_rad"],
        "conventional_cptp_average_gate_fidelity": nominal["conventional_cptp_average_gate_fidelity"],
        "output_dir": str(args.output_dir),
        "warning": "Synthetic virtual Layer 2 gate benchmark only; not measured or calibrated device performance."
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

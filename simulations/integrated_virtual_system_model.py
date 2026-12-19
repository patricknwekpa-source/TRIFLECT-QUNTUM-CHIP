#!/usr/bin/env python3
"""Integrated virtual TRIFLECT screen from optical actuator through two-node heralding.

The run reuses actual repository numerical outputs/models where available and
explicitly labelled virtual inputs where physical geometry or characterization
is missing. It never silently promotes assumed inputs to device measurements.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.aln_piezo_optical_model import (
    inverse_index_voigt_to_tensor,
    solve_constitutive_response,
    strain_voigt_to_tensor,
)
from simulations.bosonic_spin_photon_interference import (
    build_two_photon_isometry,
    fock_basis,
    pair_to_counts,
    pattern_index,
)
from simulations.dbr_dispersive_tmm import transfer_matrix_rt
from simulations.layer2_virtual_gate_benchmark import evaluate_gate, optimize_cz_detuning
from simulations.spin_photon_heralding import (
    concurrence,
    negativity,
    reorder_node_pairs,
    require_density_matrix,
)
from simulations.triflect_system_performance import (
    pattern_spin_state,
    thermal_spin_channel,
)

DEFAULT_CONFIG = ROOT / "config" / "integrated_virtual_system_assumptions.json"
DEFAULT_OUTPUT_DIR = ROOT / "results" / "integrated_virtual_system"
MPB_SUMMARY = ROOT / "results" / "mpb_full_vector_waveguide" / "mpb_waveguide_summary.json"
LEGACY_DBR_SUMMARY = ROOT / "results" / "v7_first_order" / "simulation_summary.json"
SHARED_CONFIG = ROOT / "config" / "design_assumptions.json"
VIRTUAL_GATE_CONFIG = ROOT / "config" / "layer2_virtual_gate_benchmark_assumptions.json"
C0 = 299792458.0
H_PLANCK = 6.62607015e-34
K_BOLTZMANN = 1.380649e-23
TARGET_BELL = np.asarray([0.0, 1.0, 1.0, 0.0], dtype=complex) / math.sqrt(2.0)
I2 = np.eye(2, dtype=complex)
I4 = np.eye(4, dtype=complex)
Z_CONTROL = np.diag([1.0, 1.0, -1.0, -1.0]).astype(complex)
Z_SPIN_A = np.diag([1.0, 1.0, -1.0, -1.0]).astype(complex)


class IntegratedVirtualInputError(ValueError):
    """Invalid or incomplete input to the integrated virtual system screen."""


def read_json(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def finite(value: Any, name: str, minimum: float | None = None,
           maximum: float | None = None) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise IntegratedVirtualInputError(f"{name} must be a finite number.") from exc
    if not math.isfinite(result):
        raise IntegratedVirtualInputError(f"{name} must be finite.")
    if minimum is not None and result < minimum:
        raise IntegratedVirtualInputError(f"{name} must be >= {minimum}.")
    if maximum is not None and result > maximum:
        raise IntegratedVirtualInputError(f"{name} must be <= {maximum}.")
    return result


def load_optical_baselines() -> dict[str, Any]:
    mpb, mpb_hash = read_json(MPB_SUMMARY)
    dbr_legacy, dbr_hash = read_json(LEGACY_DBR_SUMMARY)
    shared, shared_hash = read_json(SHARED_CONFIG)
    if mpb.get("status") != "FULL_VECTOR_EIGENMODE_SCREENING_COMPLETED":
        raise IntegratedVirtualInputError("Stored MPB result is absent or has an unexpected status.")
    mode = mpb.get("representative_highest_resolution_largest_supercell", {})
    band1 = mode.get("band_1", {})
    band2 = mode.get("band_2", {})
    neff = finite(band1.get("effective_index"), "MPB band-1 effective index", 1.0)
    ng = finite(band1.get("group_index_estimate"), "MPB group index", 1.0)
    core_fraction = finite(band1.get("core_electric_energy_fraction"),
                           "MPB core energy fraction", 0.0, 1.0)
    qwaveguide = shared["waveguide"]
    dbr = shared["dbr"]
    pair_count = int(dbr["pair_count"])
    first = str(dbr["first_layer_from_diamond"])
    second = next(name for name in dbr["materials"] if name != first)
    layers: list[tuple[complex, float]] = []
    for _ in range(pair_count):
        for material in (first, second):
            item = dbr["materials"][material]
            layers.append((complex(float(item["refractive_index_assumed"]), 0.0),
                           float(item["quarter_wave_thickness_nm_calculated"])))
    reflectance, transmittance, absorptance, reflection, transmission = transfer_matrix_rt(
        float(shared["wavelength_nm"]), 0.0, "TE",
        complex(float(dbr["incident_index_assumed"]), 0.0),
        complex(float(dbr["exit_index_assumed"]), 0.0),
        layers,
    )
    legacy_reflectance = float(dbr_legacy["dbr"]["reflectance_at_619_pct"]) / 100.0
    if not math.isclose(reflectance, legacy_reflectance, rel_tol=0.0, abs_tol=2e-10):
        raise IntegratedVirtualInputError(
            "Re-evaluated legacy DBR TMM does not reproduce the stored v7 design point."
        )
    return {
        "mpb": {
            "status": mpb["status"],
            "workflow_run_id": mpb.get("workflow_run_id"),
            "source_commit": mpb.get("commit"),
            "configuration_sha256": mpb.get("configuration_sha256"),
            "geometry_status": mpb.get("cross_section_status"),
            "wavelength_nm": float(mpb["inputs"]["wavelength_nm"]),
            "core_width_nm": float(mpb["inputs"]["core_width_nm"]),
            "core_height_nm": float(mpb["inputs"]["core_height_nm"]),
            "fundamental_effective_index": neff,
            "group_index_estimate": ng,
            "core_energy_fraction": core_fraction,
            "quasi_tm_effective_index": finite(band2.get("effective_index"),
                                                "MPB band-2 effective index", 1.0),
            "mesh_domain_converged_for_assumed_geometry": bool(
                mpb.get("convergence", {}).get("mesh_converged_within_tolerance")
                and mpb.get("convergence", {}).get("domain_converged_within_tolerance")
            ),
            "summary_sha256": mpb_hash,
        },
        "dbr": {
            "model": "Existing planar transfer_matrix_rt() with legacy constant-real-index quarter-wave stack",
            "pair_count": pair_count,
            "wavelength_nm": float(shared["wavelength_nm"]),
            "reflectance": float(reflectance),
            "reflectance_percent": 100.0 * float(reflectance),
            "transmittance": float(transmittance),
            "absorptance": float(absorptance),
            "power_balance_residual": float(1.0 - reflectance - transmittance - absorptance),
            "reflection_amplitude_real_imag": [float(reflection.real), float(reflection.imag)],
            "transmission_amplitude_real_imag": [float(transmission.real), float(transmission.imag)],
            "legacy_v7_summary_sha256": dbr_hash,
            "shared_design_assumptions_sha256": shared_hash,
            "complex_dispersion_data_available": False,
        },
    }


def run_aln_virtual_actuator(
    config: dict[str, Any], wavelength_nm: float, voltage: float
) -> dict[str, Any]:
    """Run the repository AlN constitutive/photoelastic kernels on virtual tensors."""
    cfg = config["aln_virtual_actuator"]
    gap_m = finite(cfg["electrode_gap_um"], "AlN electrode gap", 0.0) * 1e-6
    length_m = finite(cfg["active_length_um"], "AlN active length", 0.0) * 1e-6
    field = (finite(voltage, "AlN drive voltage") / gap_m) * np.asarray(
        cfg["electric_field_axis_xyz"], dtype=float
    )
    maximum_field = finite(cfg["maximum_electric_field_V_per_m"],
                           "AlN maximum electric field", 0.0)
    field_magnitude = float(np.linalg.norm(field))
    if field_magnitude > maximum_field + 1e-9:
        raise IntegratedVirtualInputError("Required virtual AlN field exceeds the configured scenario limit.")

    stiffness = np.asarray(cfg["elastic_stiffness_C_E_Pa"], dtype=float)
    piezo = np.asarray(cfg["piezoelectric_stress_tensor_C_per_m2"], dtype=float)
    dielectric = np.asarray(cfg["relative_permittivity"], dtype=float)
    photoelastic = np.asarray(cfg["photoelastic_tensor_6x6"], dtype=float)
    indices = np.asarray(cfg["optical_principal_indices_xyz"], dtype=float)
    polarization = np.asarray(cfg["optical_polarization_xyz"], dtype=float)
    overlap = finite(cfg["optical_mode_overlap_fraction"], "AlN optical overlap", 0.0, 1.0)
    if stiffness.shape != (6, 6) or piezo.shape != (3, 6):
        raise IntegratedVirtualInputError("AlN virtual stiffness/piezoelectric tensor dimensions are invalid.")
    if dielectric.shape != (3, 3) or photoelastic.shape != (6, 6) or indices.shape != (3,):
        raise IntegratedVirtualInputError("AlN virtual optical/dielectric tensor dimensions are invalid.")
    if np.min(np.linalg.eigvalsh((stiffness + stiffness.T) / 2)) <= 0:
        raise IntegratedVirtualInputError("AlN elastic stiffness must be positive definite.")
    if np.min(np.linalg.eigvalsh((dielectric + dielectric.T) / 2)) <= 0:
        raise IntegratedVirtualInputError("AlN permittivity must be positive definite.")
    if not math.isclose(float(np.linalg.norm(polarization)), 1.0, abs_tol=1e-9):
        raise IntegratedVirtualInputError("AlN optical polarization must be a unit vector.")

    strain = solve_constitutive_response(
        stiffness, piezo, field, list(cfg["mechanical_clamped_strain_components"])
    )
    strain_tensor = strain_voigt_to_tensor(strain)
    actuation_axis = np.asarray(cfg["actuation_axis_xyz"], dtype=float)
    if not math.isclose(float(np.linalg.norm(actuation_axis)), 1.0, abs_tol=1e-9):
        raise IntegratedVirtualInputError("AlN actuation axis must be a unit vector.")
    axial_strain = float(actuation_axis @ strain_tensor @ actuation_axis)
    displacement_nm = axial_strain * length_m * 1e9

    delta_b_voigt = photoelastic @ strain
    delta_b = inverse_index_voigt_to_tensor(delta_b_voigt)
    base_b = np.diag(1.0 / np.square(indices))
    b0 = float(polarization @ base_b @ polarization)
    b1 = float(polarization @ (base_b + delta_b) @ polarization)
    if b0 <= 0 or b1 <= 0:
        raise IntegratedVirtualInputError("AlN photoelastic perturbation makes optical impermeability non-positive.")
    n0 = 1.0 / math.sqrt(b0)
    n1 = 1.0 / math.sqrt(b1)
    delta_n = n1 - n0
    delta_lambda_nm = wavelength_nm * overlap * delta_n / n0
    wavelength_m = wavelength_nm * 1e-9
    delta_lambda_m = delta_lambda_nm * 1e-9
    delta_frequency_hz = -C0 / (wavelength_m ** 2) * delta_lambda_m
    return {
        "voltage_V": float(voltage),
        "electric_field_V_per_m": field.tolist(),
        "electric_field_magnitude_V_per_m": field_magnitude,
        "strain_voigt_engineering": strain.tolist(),
        "axial_strain": axial_strain,
        "free_or_constrained_displacement_nm": float(displacement_nm),
        "baseline_effective_index": float(n0),
        "perturbed_effective_index": float(n1),
        "delta_index_material": float(delta_n),
        "mode_overlap_fraction": overlap,
        "first_order_resonance_wavelength_shift_nm": float(delta_lambda_nm),
        "first_order_frequency_shift_Hz": float(delta_frequency_hz),
        "model_scope": "Repository quasi-static linear piezoelectric constitutive and first-order photoelastic kernels; synthetic tensors and geometry.",
    }


def _apply_spin_kraus(rho: np.ndarray, kraus: list[np.ndarray]) -> np.ndarray:
    result = np.zeros((4, 4), dtype=complex)
    for operator in kraus:
        full = np.kron(operator, I2)
        result += full @ rho @ full.conj().T
    result = (result + result.conj().T) / 2.0
    require_density_matrix(result, "virtual spin-photon state after spin-memory channel")
    return result


def build_node_spin_photon_state(
    gate_amplitudes: list[complex], visibility: float,
    t1_s: float, t2_s: float, storage_time_s: float,
    temperature_K: float, spin_splitting_hz: float
) -> tuple[np.ndarray, dict[str, Any]]:
    """Build a synthetic spin-photon pair from the Layer-2-controlled reflection branch."""
    r0, r1 = gate_amplitudes[0], gate_amplitudes[1]
    relative_phase = float(np.angle(r1 / r0))
    r1_corrected = r1 * np.exp(-1j * relative_phase)
    ket = np.asarray([r0, 0.0, 0.0, r1_corrected], dtype=complex)
    norm = float(np.linalg.norm(ket))
    if norm <= 1e-15:
        raise IntegratedVirtualInputError("Virtual spin-photon source state has zero norm.")
    ket /= norm
    rho = np.outer(ket, ket.conj())

    visibility = finite(visibility, "structural coherence visibility", 0.0, 1.0)
    dephase = [
        math.sqrt((1.0 + visibility) / 2.0) * I4,
        math.sqrt((1.0 - visibility) / 2.0) * np.kron(
            np.diag([1.0, -1.0]), I2
        ),
    ]
    rho = sum((operator @ rho @ operator.conj().T for operator in dephase),
              np.zeros((4, 4), dtype=complex))

    amplitude_kraus, pure_dephasing_kraus, noise_report = thermal_spin_channel(
        t1_s, t2_s, storage_time_s, temperature_K, spin_splitting_hz
    )
    rho = _apply_spin_kraus(rho, amplitude_kraus)
    rho = _apply_spin_kraus(rho, pure_dephasing_kraus)
    require_density_matrix(rho, "virtual source spin-photon state")
    return rho, {
        "reflection_relative_phase_corrected_rad": relative_phase,
        "normalized_source_ket_real_imag": [
            [[float(x.real), float(x.imag)] for x in ket]
        ][0],
        "structural_branch_coherence_visibility": visibility,
        "spin_memory_noise": noise_report,
    }


def run_two_node_bell_screen(
    config: dict[str, Any], gate_result: dict[str, Any],
    indistinguishability: float | None = None,
    storage_time_s: float | None = None,
) -> dict[str, Any]:
    protocol = config["two_node_virtual_protocol"]
    xi = finite(
        protocol["source_photon_indistinguishability"] if indistinguishability is None
        else indistinguishability,
        "photon indistinguishability", 0.0, 1.0
    )
    storage = finite(protocol["storage_time_s"] if storage_time_s is None
                     else storage_time_s, "spin storage time", 0.0)
    amplitudes = [
        complex(float(item[0]), float(item[1]))
        for item in gate_result["reflection_amplitudes_basis_order_00_01_10_11_real_imag"]
    ]
    node_a, noise_a = build_node_spin_photon_state(
        amplitudes[:2],
        float(config["snv_cavity_virtual"]["structural_branch_coherence_visibility"]),
        float(protocol["spin_T1_s"]), float(protocol["spin_T2_s"]), storage,
        float(protocol["temperature_K"]), float(protocol["spin_splitting_hz"]),
    )
    node_b, noise_b = build_node_spin_photon_state(
        amplitudes[:2],
        float(config["snv_cavity_virtual"]["structural_branch_coherence_visibility"]),
        float(protocol["spin_T1_s"]), float(protocol["spin_T2_s"]), storage,
        float(protocol["temperature_K"]), float(protocol["spin_splitting_hz"]),
    )
    joint = reorder_node_pairs(np.kron(node_a, node_b))
    require_density_matrix(joint, "virtual two-node spin-photon state")

    root2 = math.sqrt(2.0)
    beamsplitter = np.asarray([
        [1/root2, 0, 1/root2, 0],
        [0, 1/root2, 0, 1/root2],
        [1/root2, 0, -1/root2, 0],
        [0, 1/root2, 0, -1/root2],
    ], dtype=complex)
    rotation = math.radians(float(protocol["receiver_path_polarization_rotation_deg"]))
    jones_receiver = np.asarray([
        [math.cos(rotation), -math.sin(rotation)],
        [math.sin(rotation), math.cos(rotation)],
    ], dtype=complex)
    path_jones = np.zeros((4, 4), dtype=complex)
    path_jones[:2, :2] = I2
    path_jones[2:, 2:] = jones_receiver
    optical = path_jones @ beamsplitter
    basis, isometry = build_two_photon_isometry(optical)
    if not np.allclose(isometry.conj().T @ isometry, np.eye(4), atol=1e-8):
        raise IntegratedVirtualInputError("Two-photon optical map is not isometric.")

    accepted = {tuple(pair) for pair in protocol["accepted_two_photon_patterns"]}
    z_corrected = {tuple(pair) for pair in protocol["spin_A_Z_correction_patterns"]}
    per_pattern: dict[str, Any] = {}
    accepted_unnormalized = np.zeros((4, 4), dtype=complex)
    accepted_probability = 0.0
    total_probability = 0.0
    for pair in fock_basis():
        row = pattern_index(pair_to_counts(pair))
        probability, conditional = pattern_spin_state(
            joint, optical, row, pair, xi, isometry
        )
        total_probability += probability
        if pair not in accepted:
            continue
        correction = Z_SPIN_A if pair in z_corrected else I4
        corrected = correction @ conditional @ correction.conj().T
        corrected = (corrected + corrected.conj().T) / 2.0
        require_density_matrix(corrected, f"corrected PNR outcome {pair}")
        fidelity = float(np.vdot(TARGET_BELL, corrected @ TARGET_BELL).real)
        name = "-".join(str(value) for value in pair)
        per_pattern[name] = {
            "fock_output_pair": list(pair),
            "probability_before_system_losses_per_attempt": float(probability),
            "accepted": True,
            "spin_A_Z_feedforward_applied": pair in z_corrected,
            "conditional_bell_state_fidelity": fidelity,
            "concurrence": concurrence(corrected),
            "negativity": negativity(corrected),
        }
        accepted_unnormalized += probability * corrected
        accepted_probability += probability

    if not math.isclose(total_probability, 1.0, abs_tol=1e-8):
        raise IntegratedVirtualInputError(
            f"Bosonic output probabilities sum to {total_probability:.12g}, not one."
        )
    if accepted_probability <= 1e-15:
        raise IntegratedVirtualInputError("Virtual two-node accepted PNR probability is zero.")
    aggregate = accepted_unnormalized / accepted_probability
    require_density_matrix(aggregate, "aggregate two-node conditional spin state")
    return {
        "status": "VIRTUAL_TWO_NODE_CONDITIONAL_SPIN_SIMULATION_COMPLETED",
        "conditioning": "Accepted exact two-photon PNR patterns per attempted two-node spin-photon preparation.",
        "target_bell_state": "(|01> + |10>)/sqrt(2)",
        "target_bell_state_vector": [[0.0, 0.0], [1/root2, 0.0], [1/root2, 0.0], [0.0, 0.0]],
        "source_photon_indistinguishability": xi,
        "path_polarization_rotation_deg": float(protocol["receiver_path_polarization_rotation_deg"]),
        "spin_storage_time_s": storage,
        "node_a_source_and_noise": noise_a,
        "node_b_source_and_noise": noise_b,
        "accepted_detector_patterns": [list(pair) for pair in sorted(accepted)],
        "per_pattern": per_pattern,
        "complete_PNR_output_probability": float(total_probability),
        "accepted_PNR_herald_probability_before_path_and_detector_losses": float(accepted_probability),
        "aggregate_conditional_spin_state_real_imag": [
            [[[float(x.real), float(x.imag)] for x in row] for row in aggregate]
        ][0],
        "aggregate": {
            "bell_state_fidelity": float(np.vdot(TARGET_BELL, aggregate @ TARGET_BELL).real),
            "concurrence": concurrence(aggregate),
            "negativity": negativity(aggregate),
        },
    }


def build_sensitivity(
    config: dict[str, Any], gate_result: dict[str, Any],
    baseline_bell: dict[str, Any], eta_base: float,
    repetition_rate: float,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for value in config["sensitivity"]["photon_indistinguishability"]:
        bsm = run_two_node_bell_screen(config, gate_result, indistinguishability=float(value))
        rows.append({
            "sweep": "photon_indistinguishability",
            "input_value": float(value),
            "virtual_gate_success_weighted_average_fidelity_percent":
                100.0 * gate_result["success_weighted_average_gate_fidelity"],
            "two_node_bell_fidelity_percent": 100.0 * bsm["aggregate"]["bell_state_fidelity"],
            "accepted_PNR_probability_percent":
                100.0 * bsm["accepted_PNR_herald_probability_before_path_and_detector_losses"],
            "end_to_end_pair_probability_percent":
                100.0 * bsm["accepted_PNR_herald_probability_before_path_and_detector_losses"] * eta_base ** 2,
            "end_to_end_entanglement_rate_per_s":
                bsm["accepted_PNR_herald_probability_before_path_and_detector_losses"] * eta_base ** 2 * repetition_rate,
        })
    for value in config["sensitivity"]["transfer_efficiency"]:
        scale = float(value) / float(config["link_assumptions"]["diamond_to_sin_transfer_efficiency"])
        eta = eta_base * scale
        p_pair = baseline_bell["accepted_PNR_herald_probability_before_path_and_detector_losses"] * eta ** 2
        rows.append({
            "sweep": "diamond_to_sin_transfer_efficiency",
            "input_value": float(value),
            "virtual_gate_success_weighted_average_fidelity_percent":
                100.0 * gate_result["success_weighted_average_gate_fidelity"],
            "two_node_bell_fidelity_percent": 100.0 * baseline_bell["aggregate"]["bell_state_fidelity"],
            "accepted_PNR_probability_percent":
                100.0 * baseline_bell["accepted_PNR_herald_probability_before_path_and_detector_losses"],
            "end_to_end_pair_probability_percent": 100.0 * p_pair,
            "end_to_end_entanglement_rate_per_s": p_pair * repetition_rate,
        })
    for value_us in config["sensitivity"]["storage_time_us"]:
        bsm = run_two_node_bell_screen(config, gate_result, storage_time_s=float(value_us) * 1e-6)
        rows.append({
            "sweep": "spin_storage_time_us",
            "input_value": float(value_us),
            "virtual_gate_success_weighted_average_fidelity_percent":
                100.0 * gate_result["success_weighted_average_gate_fidelity"],
            "two_node_bell_fidelity_percent": 100.0 * bsm["aggregate"]["bell_state_fidelity"],
            "accepted_PNR_probability_percent":
                100.0 * bsm["accepted_PNR_herald_probability_before_path_and_detector_losses"],
            "end_to_end_pair_probability_percent":
                100.0 * bsm["accepted_PNR_herald_probability_before_path_and_detector_losses"] * eta_base ** 2,
            "end_to_end_entanglement_rate_per_s":
                bsm["accepted_PNR_herald_probability_before_path_and_detector_losses"] * eta_base ** 2 * repetition_rate,
        })
    rates = {
        "kappa_external_rad_per_s": float(config["snv_cavity_virtual"]["kappa_external_rad_per_s"]),
        "kappa_internal_rad_per_s": float(config["snv_cavity_virtual"]["kappa_internal_rad_per_s"]),
        "emitter_cavity_coupling_g_rad_per_s": float(config["snv_cavity_virtual"]["emitter_cavity_coupling_g_rad_per_s"]),
        "emitter_population_decay_gamma_rad_per_s": float(config["snv_cavity_virtual"]["emitter_population_decay_gamma_rad_per_s"]),
        "emitter_pure_dephasing_gamma_phi_rad_per_s": float(config["snv_cavity_virtual"]["emitter_pure_dephasing_gamma_phi_rad_per_s"]),
        "emitter_detuning_rad_per_s": float(config["snv_cavity_virtual"]["emitter_detuning_rad_per_s"]),
    }
    visibility = float(config["snv_cavity_virtual"]["structural_branch_coherence_visibility"])
    for error in config["sensitivity"]["actuator_voltage_error_fraction"]:
        gate = evaluate_gate(rates, visibility, float(error))
        rows.append({
            "sweep": "actuator_voltage_calibration_error",
            "input_value": 100.0 * float(error),
            "virtual_gate_success_weighted_average_fidelity_percent":
                100.0 * gate["success_weighted_average_gate_fidelity"],
            "two_node_bell_fidelity_percent": None,
            "accepted_PNR_probability_percent": None,
            "end_to_end_pair_probability_percent": None,
            "end_to_end_entanglement_rate_per_s": None,
        })
    return rows


def write_sensitivity_csv(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "sweep", "input_value",
        "virtual_gate_success_weighted_average_fidelity_percent",
        "two_node_bell_fidelity_percent", "accepted_PNR_probability_percent",
        "end_to_end_pair_probability_percent", "end_to_end_entanglement_rate_per_s",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_sensitivity_plot(rows: list[dict[str, Any]], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(15.2, 4.9), constrained_layout=True)
    specifications = [
        ("photon_indistinguishability", "Photon indistinguishability", "Bell-state fidelity (%)"),
        ("diamond_to_sin_transfer_efficiency", "Diamond-to-SiN transfer", "Pair probability (%)"),
        ("actuator_voltage_calibration_error", "AlN voltage calibration", "Gate fidelity (%)"),
    ]
    for axis, (kind, heading, ylabel) in zip(axes, specifications):
        group = [row for row in rows if row["sweep"] == kind]
        x = [row["input_value"] * (100 if kind in (
                 "photon_indistinguishability", "diamond_to_sin_transfer_efficiency"
             ) else 1) for row in group]
        if kind == "diamond_to_sin_transfer_efficiency":
            y = [row["end_to_end_pair_probability_percent"] for row in group]
            axis.set_xlabel("Transfer efficiency (%)")
        elif kind == "actuator_voltage_calibration_error":
            y = [row["virtual_gate_success_weighted_average_fidelity_percent"] for row in group]
            axis.set_xlabel("Voltage calibration error (%)")
        else:
            y = [row["two_node_bell_fidelity_percent"] for row in group]
            axis.set_xlabel("Indistinguishability (%)")
        axis.plot(x, y, marker="o", linewidth=2.0)
        axis.set_title(heading, fontsize=10, fontweight="bold")
        axis.set_ylabel(ylabel)
        axis.grid(True, alpha=0.28)
    fig.suptitle("TRIFLECT integrated virtual-system sensitivity screen", fontsize=14, fontweight="bold")
    fig.text(0.5, -0.015,
             "Synthetic AlN/cavity/link inputs · imported MPB and legacy DBR calculations · not device performance",
             ha="center", fontsize=9)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, format="svg", bbox_inches="tight")
    plt.close(fig)


def build_report(config: dict[str, Any], config_sha256: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if config.get("status") != "ILLUSTRATIVE_VIRTUAL_END_TO_END_ONLY":
        raise IntegratedVirtualInputError("Integrated profile must remain ILLUSTRATIVE_VIRTUAL_END_TO_END_ONLY.")
    for flag in ("not_measured_device_data", "not_calibrated_device_data", "not_foundry_process_data"):
        if config.get(flag) is not True:
            raise IntegratedVirtualInputError(f"{flag} must be true.")
    optical = load_optical_baselines()
    mpb = optical["mpb"]
    dbr = optical["dbr"]
    group_delay = (
        mpb["group_index_estimate"] * float(config["link_assumptions"]["waveguide_length_mm"]) * 1e-3 / C0
    )

    rates_cfg = config["snv_cavity_virtual"]
    rates = {
        "kappa_external_rad_per_s": float(rates_cfg["kappa_external_rad_per_s"]),
        "kappa_internal_rad_per_s": float(rates_cfg["kappa_internal_rad_per_s"]),
        "emitter_cavity_coupling_g_rad_per_s": float(rates_cfg["emitter_cavity_coupling_g_rad_per_s"]),
        "emitter_population_decay_gamma_rad_per_s": float(rates_cfg["emitter_population_decay_gamma_rad_per_s"]),
        "emitter_pure_dephasing_gamma_phi_rad_per_s": float(rates_cfg["emitter_pure_dephasing_gamma_phi_rad_per_s"]),
        "emitter_detuning_rad_per_s": float(rates_cfg["emitter_detuning_rad_per_s"]),
    }
    detuning_target = optimize_cz_detuning(rates)
    aln_reference = run_aln_virtual_actuator(
        config, float(dbr["wavelength_nm"]), float(config["aln_virtual_actuator"]["reference_voltage_V"])
    )
    df_per_v = float(aln_reference["first_order_frequency_shift_Hz"])
    if abs(df_per_v) <= 1e-12:
        raise IntegratedVirtualInputError("Virtual AlN optical tuning coefficient is too small to phase-match.")
    # The first-order photoelastic model is linear in strain, but converting
    # perturbed impermeability to refractive index introduces a small nonlinear
    # dependence on drive voltage. Solve the actual implemented response instead
    # of linearly extrapolating a 1 V coefficient.
    aln_cfg = config["aln_virtual_actuator"]
    max_voltage = (
        float(aln_cfg["maximum_electric_field_V_per_m"]) *
        float(aln_cfg["electrode_gap_um"]) * 1e-6
    )
    target_frequency_shift_hz = detuning_target / (2.0 * math.pi)
    max_drive = run_aln_virtual_actuator(
        config, float(dbr["wavelength_nm"]), max_voltage
    )
    if abs(float(max_drive["first_order_frequency_shift_Hz"])) < target_frequency_shift_hz:
        raise IntegratedVirtualInputError(
            "The allowed AlN virtual electric field cannot reach the CZ phase-matching detuning."
        )
    low_voltage, high_voltage = 0.0, max_voltage
    for _ in range(100):
        middle_voltage = 0.5 * (low_voltage + high_voltage)
        middle_drive = run_aln_virtual_actuator(
            config, float(dbr["wavelength_nm"]), middle_voltage
        )
        if abs(float(middle_drive["first_order_frequency_shift_Hz"])) < target_frequency_shift_hz:
            low_voltage = middle_voltage
        else:
            high_voltage = middle_voltage
    required_voltage = 0.5 * (low_voltage + high_voltage)
    aln_positive = run_aln_virtual_actuator(config, float(dbr["wavelength_nm"]), required_voltage)
    aln_negative = run_aln_virtual_actuator(config, float(dbr["wavelength_nm"]), -required_voltage)
    achieved_detuning = 2.0 * math.pi * abs(float(aln_positive["first_order_frequency_shift_Hz"]))
    if not math.isclose(achieved_detuning, detuning_target, rel_tol=1e-10, abs_tol=1e-3):
        raise IntegratedVirtualInputError("AlN-generated optical shift does not meet the virtual CZ phase-matching condition.")

    gate_result = evaluate_gate(
        rates, float(rates_cfg["structural_branch_coherence_visibility"])
    )
    if not math.isclose(gate_result["optimized_detuning_rad_per_s"], achieved_detuning,
                        rel_tol=1e-8, abs_tol=1e-3):
        raise IntegratedVirtualInputError("Layer 2 gate and AlN actuator detuning solutions do not match.")

    protocol = config["two_node_virtual_protocol"]
    bell = run_two_node_bell_screen(config, gate_result)
    shared, _ = read_json(SHARED_CONFIG)
    link = config["link_assumptions"]
    link_budget = shared["link_budget_inputs"]
    path_transmission = 10.0 ** (-finite(link["path_loss_db"], "waveguide path loss", 0.0) / 10.0)
    snv_reflection_probability = float(np.mean([
        abs(complex(*gate_result["reflection_amplitudes_basis_order_00_01_10_11_real_imag"][index])) ** 2
        for index in (0, 1)
    ]))
    stage_efficiencies = {
        "snv_cavity_reflection_probability": snv_reflection_probability,
        "source_collection": finite(link.get("source_collection_fraction",
                                             link_budget["emission_collection_fraction_assumed"]),
                                   "source collection", 0.0, 1.0),
        "diamond_to_sin_transfer_virtual_scenario": finite(
            link["diamond_to_sin_transfer_efficiency"], "diamond-to-SiN transfer", 0.0, 1.0
        ),
        "waveguide_path_transmission_from_db": path_transmission,
        "dbr_reflectance_legacy_tmm": dbr["reflectance"],
        "receiver_return_coupling": finite(link["receiver_return_coupling"],
                                           "receiver coupling", 0.0, 1.0),
        "routing_to_detector": finite(link["routing_to_detector"], "routing", 0.0, 1.0),
        "detector_efficiency": finite(link["detector_efficiency"], "detector efficiency", 0.0, 1.0),
    }
    eta_per_node = float(math.prod(stage_efficiencies.values()))
    pair_efficiency = eta_per_node ** 2
    p_bsm = float(bell["accepted_PNR_herald_probability_before_path_and_detector_losses"])
    p_pair = p_bsm * pair_efficiency
    repetition_rate = finite(protocol["repetition_rate_hz"], "repetition rate", 0.0)
    rate = p_pair * repetition_rate
    c_operativity = (
        4.0 * rates["emitter_cavity_coupling_g_rad_per_s"] ** 2 /
        ((rates["kappa_external_rad_per_s"] + rates["kappa_internal_rad_per_s"]) *
         rates["emitter_population_decay_gamma_rad_per_s"])
    )
    sensitivities = build_sensitivity(config, gate_result, bell, eta_per_node, repetition_rate)
    report = {
        "schema_version": "TRIFLECT_INTEGRATED_VIRTUAL_SYSTEM_REPORT_V1",
        "status": "INTEGRATED_VIRTUAL_SYSTEM_SCREEN_COMPLETED_NOT_DEVICE_PERFORMANCE",
        "benchmark_name": "TRIFLECT integrated virtual actuator-to-gate-to-two-node heralding screen",
        "not_measured_device_data": True,
        "not_calibrated_device_data": True,
        "not_foundry_process_data": True,
        "configuration_sha256": config_sha256,
        "assumption_basis": config["assumption_basis"],
        "component_models": {
            "sin_photonic_mode": {
                **mpb,
                "interpretation": "Imported full-vector MPB result; converged only for the stored legacy assumed geometry."
            },
            "dbr_mirror": {
                **dbr,
                "interpretation": "Existing planar constant-real-index DBR TMM calculation; not dispersive complex n,k."
            },
            "aln_actuator": {
                "reference_voltage_response": aln_reference,
                "phase_matched_positive_drive": aln_positive,
                "phase_matched_negative_drive": aln_negative,
                "virtual_phase_matched_drive_voltage_magnitude_V": required_voltage,
                "target_cavity_detuning_rad_per_s": detuning_target,
                "interpretation": "Existing AlN constitutive and photoelastic kernels evaluated with synthetic tensors/geometry; not FEM or measured actuator response."
            },
            "diamond_to_sin_transfer": {
                "status": "VIRTUAL_LINK_BUDGET_SCENARIO_ONLY",
                "efficiency": stage_efficiencies["diamond_to_sin_transfer_virtual_scenario"],
                "basis": link["diamond_to_sin_transfer_basis"],
                "physical_3d_meep_solver_status": "BLOCKED_MISSING_REVIEWED_GEOMETRY_MATERIALS_AND_PORTS",
            },
            "snv_cavity_interface": {
                "status": "ONE_PORT_CAVITY_INPUT_OUTPUT_VIRTUAL_SCREEN",
                "rates_rad_per_s": rates,
                "single_emitter_cooperativity_using_population_decay_only": c_operativity,
                "spin_dependent_reflection_probability_per_control_branch": [
                    abs(complex(*gate_result["reflection_amplitudes_basis_order_00_01_10_11_real_imag"][i])) ** 2
                    for i in (0, 1)
                ],
                "three_dimensional_nanobeam_purcell_result": None,
                "physical_fdfd_or_fdtd_status": "BLOCKED_MISSING_REVIEWED_NANOBEAM_GEOMETRY_AND_SNV_POSITION",
            },
            "waveguide_timing": {
                "assumed_path_length_mm": float(link["waveguide_length_mm"]),
                "MPB_group_index": mpb["group_index_estimate"],
                "group_delay_ps": group_delay * 1e12,
                "path_transmission_from_assumed_db_loss": path_transmission,
            },
        },
        "layer2_controlled_reflection_gate": {
            "target_operation": "CZ",
            "nonlocal_controlled_phase_rad": gate_result["nonlocal_controlled_phase_rad"],
            "nonlocal_phase_error_rad": gate_result["nonlocal_phase_error_rad"],
            "conditional_choi_process_fidelity": gate_result["conditional_choi_process_fidelity"],
            "success_weighted_average_gate_fidelity": gate_result["success_weighted_average_gate_fidelity"],
            "success_weighted_average_gate_fidelity_percent":
                100.0 * gate_result["success_weighted_average_gate_fidelity"],
            "accepted_reflection_probability_per_attempt_maximally_mixed_input":
                gate_result["accepted_reflection_probability_per_attempt_maximally_mixed_input"],
            "conventional_cptp_average_gate_fidelity": gate_result["conventional_cptp_average_gate_fidelity"],
            "feedforward": "Ideal local Z phase feed-forward only.",
        },
        "two_node_conditional_spin_simulation": bell,
        "end_to_end_virtual_link_budget": {
            "per_node_stage_efficiencies": stage_efficiencies,
            "per_node_total_detection_probability": eta_per_node,
            "two_node_preparation_and_detection_probability_factor": pair_efficiency,
            "accepted_PNR_herald_probability_before_path_and_detector_losses": p_bsm,
            "end_to_end_pair_herald_probability_per_attempt": p_pair,
            "end_to_end_pair_herald_probability_percent": 100.0 * p_pair,
            "assumed_repetition_rate_hz": repetition_rate,
            "virtual_entanglement_generation_rate_per_s": rate,
            "conditioning": "Accepted detector patterns and both photons detected; polarization-independent stage losses assumed.",
            "dark_count_false_herald_probability_assumed": float(protocol["dark_count_false_herald_probability"]),
        },
        "sensitivity_rows": sensitivities,
        "interpretation_limits": config["interpretation_limits"],
        "engineering_readout": (
            "The virtual toolchain now connects imported SiN mode data and the legacy DBR TMM result, "
            "a synthetic AlN actuator response, a synthetic SnV cavity-QED reflection state, and a "
            "two-photon conditional spin calculation. The remaining missing physical transfer, dispersive "
            "DBR, 3-D Purcell and frozen-protocol inputs are explicitly marked blocked."
        ),
    }
    return report, sensitivities


def write_outputs(report: dict[str, Any], rows: list[dict[str, Any]], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_sensitivity_csv(rows, output_dir / "sensitivity.csv")
    write_sensitivity_plot(rows, output_dir / "sensitivity.svg")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    config_raw = args.config.read_bytes()
    config = json.loads(config_raw.decode("utf-8"))
    digest = hashlib.sha256(config_raw).hexdigest()
    report, rows = build_report(config, digest)
    write_outputs(report, rows, args.output_dir)
    gate = report["layer2_controlled_reflection_gate"]
    system = report["two_node_conditional_spin_simulation"]
    link = report["end_to_end_virtual_link_budget"]
    print(json.dumps({
        "status": report["status"],
        "configuration_sha256": digest,
        "virtual_gate_success_weighted_average_fidelity_percent":
            gate["success_weighted_average_gate_fidelity_percent"],
        "conditional_choi_process_fidelity_percent":
            100.0 * gate["conditional_choi_process_fidelity"],
        "two_node_bell_state_fidelity_percent":
            100.0 * system["aggregate"]["bell_state_fidelity"],
        "two_node_concurrence": system["aggregate"]["concurrence"],
        "end_to_end_pair_herald_probability_percent":
            link["end_to_end_pair_herald_probability_percent"],
        "virtual_entanglement_generation_rate_per_s":
            link["virtual_entanglement_generation_rate_per_s"],
        "output_dir": str(args.output_dir),
        "warning": "Integrated virtual screen only; not calibrated device performance."
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

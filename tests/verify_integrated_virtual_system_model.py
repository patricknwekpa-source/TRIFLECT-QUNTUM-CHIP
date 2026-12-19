#!/usr/bin/env python3
"""Regression tests for the integrated TRIFLECT virtual system screen."""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.integrated_virtual_system_model import DEFAULT_CONFIG, build_report  # noqa: E402


def main() -> int:
    raw = DEFAULT_CONFIG.read_bytes()
    config = json.loads(raw.decode("utf-8"))
    report, rows = build_report(config, hashlib.sha256(raw).hexdigest())
    assert report["status"] == "INTEGRATED_VIRTUAL_SYSTEM_SCREEN_COMPLETED_NOT_DEVICE_PERFORMANCE"
    assert report["not_measured_device_data"] is True
    assert report["not_calibrated_device_data"] is True
    assert report["not_foundry_process_data"] is True

    mpb = report["component_models"]["sin_photonic_mode"]
    dbr = report["component_models"]["dbr_mirror"]
    aln = report["component_models"]["aln_actuator"]
    assert mpb["mesh_domain_converged_for_assumed_geometry"] is True
    assert math.isclose(mpb["fundamental_effective_index"], 1.5627350200461567, abs_tol=1e-10)
    assert math.isclose(dbr["reflectance_percent"], 99.97018695502378, abs_tol=1e-8)
    assert dbr["complex_dispersion_data_available"] is False
    assert aln["phase_matched_positive_drive"]["electric_field_magnitude_V_per_m"] <= config["aln_virtual_actuator"]["maximum_electric_field_V_per_m"]
    assert math.isclose(
        abs(aln["phase_matched_positive_drive"]["first_order_frequency_shift_Hz"]),
        aln["target_cavity_detuning_rad_per_s"] / (2 * math.pi),
        rel_tol=1e-8,
    )

    gate = report["layer2_controlled_reflection_gate"]
    assert abs(gate["nonlocal_controlled_phase_rad"] - math.pi) < 1e-8
    assert abs(gate["success_weighted_average_gate_fidelity_percent"] - 99.59872457572371) < 1e-8
    assert gate["conventional_cptp_average_gate_fidelity"] is None

    two_node = report["two_node_conditional_spin_simulation"]
    assert abs(two_node["complete_PNR_output_probability"] - 1.0) < 1e-8
    assert 0.0 < two_node["accepted_PNR_herald_probability_before_path_and_detector_losses"] <= 1.0
    assert 0.5 < two_node["aggregate"]["bell_state_fidelity"] <= 1.0
    assert 0.0 <= two_node["aggregate"]["concurrence"] <= 1.0
    assert 0.0 <= two_node["aggregate"]["negativity"] <= 0.5
    assert abs(100.0 * two_node["aggregate"]["bell_state_fidelity"] - 97.34801702949205) < 1e-8
    assert abs(two_node["accepted_PNR_herald_probability_before_path_and_detector_losses"] - 0.4999493034100892) < 1e-8

    link = report["end_to_end_virtual_link_budget"]
    assert 0.0 < link["end_to_end_pair_herald_probability_per_attempt"] < 1.0
    assert abs(link["end_to_end_pair_herald_probability_per_attempt"] - 0.0026915439767777973) < 1e-10
    assert abs(link["virtual_entanglement_generation_rate_per_s"] - 269.15439767777974) < 1e-7
    assert math.isclose(
        link["virtual_entanglement_generation_rate_per_s"],
        link["end_to_end_pair_herald_probability_per_attempt"] *
        link["assumed_repetition_rate_hz"],
        rel_tol=1e-10,
    )
    assert report["component_models"]["diamond_to_sin_transfer"]["physical_3d_meep_solver_status"].startswith("BLOCKED")
    assert report["component_models"]["snv_cavity_interface"]["three_dimensional_nanobeam_purcell_result"] is None

    assert any(row["sweep"] == "photon_indistinguishability" for row in rows)
    assert any(row["sweep"] == "diamond_to_sin_transfer_efficiency" for row in rows)
    assert any(row["sweep"] == "spin_storage_time_us" for row in rows)
    assert any(row["sweep"] == "actuator_voltage_calibration_error" for row in rows)
    print("PASS: integrated SiN/DBR/AlN/SnV virtual chain, two-node conditional spin state,")
    print("      herald probability, entanglement-rate accounting and sensitivity sweeps.")
    print("Physical transfer, 3-D Purcell, dispersive DBR and device calibration remain explicitly gated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

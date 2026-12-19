#!/usr/bin/env python3
"""Check that the next-stage TRIFLECT input templates remain explicitly blocked.

This is a template-integrity check, not a physics solver. It prevents unknown
geometry, material or protocol inputs from being silently populated with guesses.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

CONTRACTS: tuple[dict[str, Any], ...] = (
    {
        "path": Path("config/diamond_sin_transfer_template.json"),
        "status": "INCOMPLETE_TRANSFER_INPUTS",
        "false_flags": (
            "model_authorized",
            "review.geometry_reviewed",
            "review.materials_reviewed",
            "review.numerical_setup_reviewed",
        ),
        "unknown_paths": (
            "candidate_route.value",
            "geometry.diamond.source_drawing",
            "geometry.diamond.source_drawing_sha256",
            "geometry.diamond.geometry_revision",
            "geometry.diamond.membrane_thickness_nm",
            "geometry.diamond.beam_width_nm",
            "geometry.diamond.beam_end_profile",
            "geometry.diamond.support_and_suspension_geometry",
            "geometry.sin_waveguide.reviewed_device_cross_section_file",
            "geometry.sin_waveguide.source_drawing_sha256",
            "geometry.sin_waveguide.width_top_nm",
            "geometry.sin_waveguide.width_bottom_nm",
            "geometry.sin_waveguide.height_nm",
            "geometry.sin_waveguide.sidewall_profile_source",
            "geometry.transition.coupler_type",
            "geometry.transition.minimum_separation_nm",
            "geometry.transition.maximum_separation_nm",
            "geometry.transition.interaction_length_um",
            "geometry.transition.diamond_taper_profile",
            "geometry.transition.sin_taper_profile",
            "geometry.transition.transition_axis_and_reference",
            "geometry.transition.bond_or_gap_material",
            "geometry.transition.bond_or_gap_thickness_nm",
            "alignment.lateral_offset_nm",
            "alignment.vertical_offset_nm",
            "alignment.longitudinal_offset_nm",
            "alignment.angular_misalignment_deg",
            "alignment.tolerance_sweep_definition",
            "alignment.alignment_source_or_metrology_record",
            "materials.diamond.n_real_dataset",
            "materials.diamond.k_imag_dataset",
            "materials.diamond.temperature_K",
            "materials.diamond.source_or_measurement_id",
            "materials.diamond.uncertainty",
            "materials.sin.n_real_dataset",
            "materials.sin.k_imag_dataset",
            "materials.sin.temperature_K",
            "materials.sin.film_process_and_sample_id",
            "materials.sin.source_or_measurement_id",
            "materials.sin.uncertainty",
            "materials.gap_or_bond_layer.material_identity",
            "materials.gap_or_bond_layer.n_real_dataset",
            "materials.gap_or_bond_layer.k_imag_dataset",
            "materials.gap_or_bond_layer.temperature_K",
            "materials.gap_or_bond_layer.source_or_measurement_id",
            "materials.gap_or_bond_layer.uncertainty",
            "numerical_model.solver_and_version",
            "numerical_model.electromagnetic_formulation",
            "numerical_model.boundary_conditions",
            "numerical_model.input_and_output_port_planes",
            "numerical_model.wavelength_sweep_nm",
            "numerical_model.polarisation_cases",
            "numerical_model.mesh_convergence_levels",
            "numerical_model.domain_convergence_levels",
            "numerical_model.power_balance_tolerance",
            "review.reviewer_role",
            "review.review_date",
            "review.review_record",
        ),
    },
    {
        "path": Path("config/spin_photon_protocol_template.json"),
        "status": "INCOMPLETE_PROTOCOL_NOT_FROZEN",
        "false_flags": (
            "model_authorized",
            "review.protocol_reviewed",
            "review.physics_reviewed",
        ),
        "unknown_paths": (
            "spin_nodes.qubit_definition",
            "spin_nodes.basis_state_labels",
            "spin_nodes.state_initialisation_map",
            "spin_nodes.selected_sn_v_optical_transition",
            "spin_nodes.spin_transition_frequencies_hz",
            "spin_nodes.optical_transition_frequencies_hz",
            "spin_nodes.magnetic_field_vector_and_units",
            "spin_nodes.selection_rules_source",
            "spin_nodes.readout_model",
            "photon_states.encoding",
            "photon_states.polarisation_basis",
            "photon_states.temporal_wavepacket_definition",
            "photon_states.spectral_wavepacket_definition",
            "photon_states.spatial_mode_definition",
            "photon_states.normalisation_convention",
            "photon_states.emission_model_and_source",
            "excitation_and_timing.pulse_sequence",
            "excitation_and_timing.pulse_areas",
            "excitation_and_timing.pulse_durations_and_units",
            "excitation_and_timing.inter_node_timing_reference",
            "excitation_and_timing.repetition_and_reset_sequence",
            "interferometer.beamsplitter_unitary_and_source",
            "interferometer.input_port_assignment",
            "interferometer.phase_reference",
            "interferometer.path_length_difference_and_units",
            "interferometer.polarisation_compensation",
            "interferometer.optical_loss_model",
            "detection.detector_model",
            "detection.detector_efficiency_and_source",
            "detection.dark_count_rate_and_units",
            "detection.timing_resolution_and_units",
            "detection.accepted_detection_patterns",
            "detection.coincidence_window_and_units",
            "heralding_and_feed_forward.success_condition",
            "heralding_and_feed_forward.conditional_two_spin_state_derivation",
            "heralding_and_feed_forward.local_correction_by_detection_outcome",
            "heralding_and_feed_forward.discarded_outcomes_and_reason",
            "heralding_and_feed_forward.tomography_or_entanglement_witness",
            "noise_and_uncertainty.spin_dephasing_model_and_parameters",
            "noise_and_uncertainty.spin_relaxation_model_and_parameters",
            "noise_and_uncertainty.spectral_diffusion_model_and_parameters",
            "noise_and_uncertainty.photon_indistinguishability_model",
            "noise_and_uncertainty.dark_count_and_false_herald_model",
            "noise_and_uncertainty.parameter_uncertainty_sources",
            "simulation.framework_and_version",
            "simulation.state_or_density_matrix_convention",
            "simulation.solver_method",
            "simulation.monte_carlo_trial_count",
            "simulation.random_seed",
            "simulation.convergence_criteria",
            "review.reviewer_role",
            "review.review_date",
            "review.review_record",
        ),
    },
)


def get_path(payload: dict[str, Any], dotted_path: str) -> Any:
    current: Any = payload
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            raise ValueError(f"Missing required template field: {dotted_path}")
        current = current[part]
    return current


def is_blank(value: Any) -> bool:
    return value is None or value == "" or value == [] or value == {}


def validate_template(contract: dict[str, Any]) -> dict[str, Any]:
    path = ROOT / contract["path"]
    if not path.is_file():
        raise ValueError(f"Required template is missing: {contract['path']}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read valid JSON from {contract['path']}: {exc}") from exc

    if payload.get("schema_version") != "1.0":
        raise ValueError(f"{contract['path']} must declare schema_version 1.0.")
    if payload.get("status") != contract["status"]:
        raise ValueError(f"{contract['path']} has an unexpected status.")
    if payload.get("model_authorized") is not False:
        raise ValueError(f"{contract['path']} must keep model_authorized=false.")

    for dotted_path in contract["false_flags"]:
        if get_path(payload, dotted_path) is not False:
            raise ValueError(f"{contract['path']} must keep {dotted_path}=false.")

    nonblank = [
        dotted_path
        for dotted_path in contract["unknown_paths"]
        if not is_blank(get_path(payload, dotted_path))
    ]
    if nonblank:
        raise ValueError(
            f"{contract['path']} must keep unknown inputs blank; found: "
            + ", ".join(nonblank)
        )

    if not isinstance(payload.get("required_outputs"), list) and not isinstance(
        payload.get("required_reported_metrics"), list
    ):
        raise ValueError(f"{contract['path']} must list its future report outputs.")

    return {
        "file": str(contract["path"]),
        "status": contract["status"],
        "model_authorized": False,
        "unknown_input_fields_checked": len(contract["unknown_paths"]),
        "result": "BLOCKED_AS_DESIGNED",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--expect-template",
        action="store_true",
        help="require both source templates to remain incomplete and fail-closed",
    )
    args = parser.parse_args()
    if not args.expect_template:
        parser.error("Use --expect-template to run the template-integrity check.")

    reports = [validate_template(contract) for contract in CONTRACTS]
    print(
        json.dumps(
            {
                "status": "PASS_TEMPLATE_INTEGRITY_ONLY",
                "simulation_executed": False,
                "reports": reports,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Validate the literature-benchmarked TRIFLECT reference design package.

This validates provenance and arithmetic only. It does not authorize device solvers,
claim measured TRIFLECT performance, or create a fabrication layout.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "design" / "reference_design_v0_1.json"


def validate() -> list[str]:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    errors: list[str] = []
    if cfg.get("schema_version") != "TRIFLECT_RESEARCH_BENCHMARKED_REFERENCE_DESIGN_V0_1":
        errors.append("unexpected schema_version")
    if cfg.get("status") != "LITERATURE_BENCHMARKED_CONCEPT_NOT_DEVICE_DATA":
        errors.append("reference status must remain literature-only")
    for flag in ("is_triflect_measured_device_data", "solver_authorized", "fabrication_authorized"):
        if cfg.get(flag) is not False:
            errors.append(f"{flag} must remain false")

    sources = {item.get("id"): item for item in cfg.get("sources", [])}
    required_sources = {
        "CODREANU_PRX_2026",
        "LEE_PRAPPLIED_2026",
        "CHEN_OPTICA_QUANTUM_2024",
        "CLARK_NANOLETT_2024",
        "WANG_MICROMACHINES_2022",
        "LIU_BRUCH_TANG_AOP_2023",
        "RODRIGUEZ_DE_MARCOS_OME_2016",
    }
    missing = required_sources - set(sources)
    if missing:
        errors.append("missing source IDs: " + ", ".join(sorted(missing)))

    cavity = cfg["snv_cavity_references"]["primary_high_coherent_cavity"]
    geom = cavity["reported_design_table_geometry"]
    if geom["lattice_constant_nm"] != 206 or geom["hole_radius_nm"] != 71:
        errors.append("primary cavity reference dimensions changed unexpectedly")
    if geom["strong_mirror_unit_cells"] != 13 or geom["defect_half_cells_N"] != 7:
        errors.append("primary cavity mirror/defect counts changed unexpectedly")
    if cavity["measurement_context"]["purcell_reduced_lifetime_cooperativity"] != 20.3:
        errors.append("final journal cooperativity value should be 20.3, not preprint value")
    taper = cavity["reported_device_layout_table_II"]
    if taper["tapered_mirror_unit_cells"] != 7 or taper["coupling_taper_end_width_nm"] != 50:
        errors.append("published output-taper design values changed unexpectedly")
    if taper["coupling_taper_length_um_range"] != [8, 15] or taper["taper_end_to_substrate_distance_um"] != 60:
        errors.append("published output-taper length/clearance values changed unexpectedly")
    if not cavity["reported_fabrication_note"]["thickness_reconciliation_required"]:
        errors.append("230 nm / approximately 180 nm thickness conflict must remain visible")

    # Recompute the published smooth defect profile.
    a = float(geom["lattice_constant_nm"])
    d = float(geom["fractional_defect_deviation"])
    eta = float(geom["defect_profile_slope_parameter"])
    n = int(geom["defect_half_cells_N"])
    derived_periods = []
    for i in range(n + 1):
        x = i / n
        if x <= 0.5:
            y = 0.5 * (2 * x) ** eta
        else:
            y = 1 - 0.5 * (2 * (1 - x)) ** eta
        factor = 1 - d * (2 * y**3 - 3 * y**2 + 1)
        derived_periods.append(a * factor)
    stored_periods = cavity["derived_defect_pitch_profile"]["from_cavity_center_to_mirror_nm"]
    if len(derived_periods) != len(stored_periods):
        errors.append("derived defect-pitch profile length mismatch")
    else:
        for index, (computed, stored) in enumerate(zip(derived_periods, stored_periods)):
            if not math.isclose(computed, float(stored), rel_tol=0, abs_tol=0.001):
                errors.append(f"defect pitch {index} mismatch: {computed} != {stored}")

    coupler = cfg["diamond_sin_transfer_reference"]["reported_geometry"]
    if coupler["exposed_sin_waveguide_thickness_nm"] != 100:
        errors.append("published SiN reference thickness mismatch")
    if coupler["diamond_taper_length_um"] != 9 or coupler["sin_taper_length_um"] != 4:
        errors.append("published taper lengths changed unexpectedly")
    if coupler["diamond_sin_overlap_length_um_approx"] != 21:
        errors.append("published overlap length changed unexpectedly")
    transfer = cfg["diamond_sin_transfer_reference"]["reported_transfer"]
    if not math.isclose(float(transfer["simulated_transfer_efficiency_zero_angular_offset"]), 0.944, abs_tol=1e-12):
        errors.append("published aligned transfer reference mismatch")
    if not math.isclose(float(transfer["estimated_transfer_efficiency_at_0p5_degree_offset"]), 0.91, abs_tol=1e-12):
        errors.append("published misalignment transfer reference mismatch")

    # Verify the legacy quarter-wave arithmetic; never infer sample-specific DBR data.
    dbr = cfg["dbr_reference_design"]
    wavelength = float(dbr["wavelength_nm"])
    for material, index in dbr["material_indices_real_assumed"].items():
        expected = wavelength / (4 * float(index))
        actual = float(dbr["quarter_wave_layer_thickness_nm_calculated"][material])
        if not math.isclose(expected, actual, rel_tol=0, abs_tol=0.001):
            errors.append(f"quarter-wave thickness mismatch for {material}: {expected} != {actual}")
    total = float(dbr["pair_count"]) * sum(float(v) for v in dbr["quarter_wave_layer_thickness_nm_calculated"].values())
    if not math.isclose(total, float(dbr["total_12_pair_thickness_nm_calculated"]), rel_tol=0, abs_tol=0.01):
        errors.append("DBR total thickness arithmetic mismatch")

    actuator = cfg["aln_strain_actuator_reference"]
    if actuator["geometry_not_reported_in_main_text"] == []:
        errors.append("missing actuator geometry gate must remain explicit")
    if "reported_device_footprint_um2_approx" in actuator:
        errors.append("unsupported AlN footprint estimate must not be published")
    perf = actuator["reported_performance"]
    if perf["off_resonance_ac_transition_modulation_GHz_approx"] != 0.1 or perf["ac_transition_modulation_GHz_approx"] != 1.9:
        errors.append("AlN resonant and off-resonant response context must remain separate")
    if actuator["reported_performance"]["dc_optical_transition_tuning_GHz_lower_bound"] != 20:
        errors.append("published AlN/SnV tuning benchmark mismatch")


    # Parse every original reference drawing so malformed XML cannot silently enter the repo.
    drawing_paths = [
        "snv_single_sided_cavity_reference.svg",
        "diamond_sin_taper_reference.svg",
        "triflect_hybrid_cross_section_reference.svg",
        "dbr_quarter_wave_reference.svg",
        "aln_cantilever_strain_control_reference.svg",
    ]
    for filename in drawing_paths:
        drawing = ROOT / "docs" / "drawings" / filename
        if not drawing.is_file():
            errors.append(f"missing reference drawing: {filename}")
            continue
        try:
            ET.parse(drawing)
        except ET.ParseError as exc:
            errors.append(f"invalid SVG XML in {filename}: {exc}")
    cavity_drawing = ROOT / "docs" / "drawings" / "snv_single_sided_cavity_reference.svg"
    if cavity_drawing.is_file():
        drawing_text = cavity_drawing.read_text(encoding="utf-8")
        if '<circle cx="1500" cy="297" r="23" class="hole"/>' in drawing_text:
            errors.append("SnV marker must be in the central diamond bridge, not inside a drawn air hole")

    if not cfg["integration_boundaries"]:
        errors.append("integration boundaries must be explicit")
    if not cfg["proposed_engineering_decisions"]["unassigned_values_must_remain_null"]:
        errors.append("unknown device values must remain explicitly unassigned")
    return errors


if __name__ == "__main__":
    issues = validate()
    if issues:
        print("FAIL literature reference design validation")
        for issue in issues:
            print(f"- {issue}")
        raise SystemExit(1)
    print("PASS literature reference design integrity")
    print("PASS published cavity, taper, actuator and quarter-wave reference values")
    print("PASS unresolved device values and solver/fabrication gates remain closed")

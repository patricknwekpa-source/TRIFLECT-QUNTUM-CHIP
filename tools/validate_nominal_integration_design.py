#!/usr/bin/env python3
"""Validate the populated nominal TRIFLECT integration design without authorizing FDTD."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "design" / "nominal_integration_design_v0_2.json"
CAVITY = ROOT / "config" / "diamond_cavity_nominal_v0_2.json"
TRANSFER = ROOT / "config" / "diamond_sin_transfer_nominal_v0_2.json"


def _close(a: float, b: float, tol: float = 1e-8) -> bool:
    return math.isclose(float(a), float(b), rel_tol=0.0, abs_tol=tol)


def validate() -> list[str]:
    design = json.loads(DESIGN.read_text(encoding="utf-8"))
    cavity_cfg = json.loads(CAVITY.read_text(encoding="utf-8"))
    transfer_cfg = json.loads(TRANSFER.read_text(encoding="utf-8"))
    errors: list[str] = []

    if design.get("schema_version") != "TRIFLECT_NOMINAL_INTEGRATION_DESIGN_V0_2":
        errors.append("unexpected nominal design schema")
    if design.get("status") != "NOMINAL_ENGINEERING_REFERENCE_NOT_AS_BUILT_DEVICE_DATA":
        errors.append("nominal design must retain its non-measurement classification")
    for key in ("solver_authorized", "fabrication_authorized", "physical_measurement_claim"):
        if design.get("authorizations", {}).get(key) is not False:
            errors.append(f"design authorisation {key} must remain false")

    cav = design["cavity"]
    layout = cav["selected_cavity_hole_layout"]
    centres = [float(v) for v in layout["hole_centres_x_um"]]
    radii = [float(v) for v in layout["hole_radii_um"]]
    if not centres or len(centres) != len(radii):
        errors.append("nominal cavity hole arrays must be nonempty and aligned")
    if centres != sorted(centres):
        errors.append("nominal cavity hole centres must be sorted")
    if any(r <= 0 for r in radii):
        errors.append("nominal cavity hole radii must be positive")
    if int(layout["weak_mirror_cells"]) != 1:
        errors.append("selected nominal cavity must document weak-mirror count 1")
    if len(centres) != int(layout["hole_count"]):
        errors.append("nominal cavity hole_count disagrees with explicit arrays")

    emitter = [float(v) for v in design["snv_emitter"]["nominal_position_xyz_um"]]
    dipole = [float(v) for v in design["snv_emitter"]["selected_nominal_dipole_orientation_xyz"]]
    if len(emitter) != 3 or not all(math.isfinite(v) for v in emitter):
        errors.append("nominal emitter position must be a finite xyz vector")
    if len(dipole) != 3 or not _close(math.sqrt(sum(v*v for v in dipole)), 1.0, 1e-7):
        errors.append("selected SnV dipole must be a unit vector")
    if not _close(emitter[2], 0.006, 1e-9):
        errors.append("nominal 88 nm depth in a 188 nm membrane should map to z=+6 nm")
    for hx, hr in zip(centres, radii):
        if (emitter[0] - hx) ** 2 + emitter[1] ** 2 < hr ** 2:
            errors.append("nominal emitter point falls inside a reference air hole")
            break

    if cavity_cfg.get("model_authorized") is not False or cavity_cfg.get("fabrication_authorized") is not False:
        errors.append("nominal cavity input must stay unauthorized")
    if cavity_cfg.get("status") != "NOMINAL_RESEARCH_INPUT_NOT_AUTHORIZED":
        errors.append("nominal cavity status must remain blocked")
    if not _close(cavity_cfg["geometry_um"]["beam_thickness_um"], 0.188):
        errors.append("nominal cavity thickness mismatch")
    if cavity_cfg["geometry_um"].get("suspended_nanobeam_in_uniform_background") is not False:
        errors.append("cavity must explicitly distinguish the supported geometry model from the earlier suspended model")
    beam_segments = cavity_cfg["geometry_um"].get("beam_segments") or []
    support_blocks = cavity_cfg["geometry_um"].get("additional_blocks") or []
    if len(beam_segments) != 2:
        errors.append("nominal cavity requires a main beam segment and a single-sided output taper")
    if len(support_blocks) < 3:
        errors.append("nominal cavity requires explicit anchor neck, anchor pad and finite support surrogate")
    if beam_segments:
        ordered = sorted(beam_segments, key=lambda item: float(item["x_start_um"]))
        if not _close(ordered[0]["x_start_um"], -cavity_cfg["geometry_um"]["beam_length_um"]/2):
            errors.append("main cavity beam segment must begin at the declared beam edge")
        if not _close(ordered[-1]["x_end_um"], cavity_cfg["geometry_um"]["beam_length_um"]/2):
            errors.append("output taper must end at the declared beam edge")
        for previous, current in zip(ordered, ordered[1:]):
            if not _close(previous["x_end_um"], current["x_start_um"]):
                errors.append("cavity beam and output taper segments must be contiguous")
            if not _close(previous["width_end_um"], current["width_start_um"]):
                errors.append("cavity beam and output taper widths must join continuously")

    transfer = design["diamond_sin_transfer"]
    g = transfer_cfg["geometry_um"]
    if transfer_cfg.get("model_authorized") is not False or transfer_cfg.get("fabrication_authorized") is not False:
        errors.append("nominal transfer input must stay unauthorized")
    if transfer_cfg.get("status") != "NOMINAL_RESEARCH_INPUT_NOT_AUTHORIZED":
        errors.append("nominal transfer status must remain blocked")
    if not _close(g["coupler_length_um"], 21) or not _close(g["vertical_surface_gap_nm"], 0):
        errors.append("nominal transfer overlap/gap mismatch")
    if not _close(g["diamond_height_um"], 0.201) or not _close(g["sin_height_um"], 0.100):
        errors.append("nominal diamond/SiN height mismatch")
    if not _close(g["sin_width_start_um"], 0.010):
        errors.append("finite nominal SiN tip should be 10 nm")
    if len(g["alignment_cases"]) != 15:
        errors.append("expected 15 lateral/vertical alignment sensitivity cases")

    for material in ("diamond", "sin"):
        sections = sorted(
            [s for s in g["taper_sections"] if s["material"] == material],
            key=lambda s: float(s["x_start_um"]),
        )
        if not sections or not _close(sections[0]["x_start_um"], -g["coupler_length_um"]/2):
            errors.append(f"{material} sections must start at the left coupler plane")
            continue
        if not _close(sections[-1]["x_end_um"], g["coupler_length_um"]/2):
            errors.append(f"{material} sections must end at the right coupler plane")
        for previous, current in zip(sections, sections[1:]):
            if not _close(previous["x_end_um"], current["x_start_um"]):
                errors.append(f"{material} taper sections have an x gap or overlap")
            if not _close(previous["width_end_um"], current["width_start_um"]):
                errors.append(f"{material} taper widths are discontinuous")
        if any(float(s["width_start_um"]) <= 0 or float(s["width_end_um"]) <= 0 for s in sections):
            errors.append(f"{material} physical taper widths must be finite and positive")

    ports = g["port_planes"]
    expected_input = -g["coupler_length_um"]/2 - 0.25*g["access_length_um"]
    expected_output = g["coupler_length_um"]/2 + 0.50*g["access_length_um"]
    if not _close(ports["input_x_um"], expected_input) or not _close(ports["output_x_um"], expected_output):
        errors.append("nominal port planes do not match solver monitor coordinates")
    if transfer_cfg["materials"]["background_n_real"] != 1.0:
        errors.append("nominal external background should be air (n=1)")
    if transfer_cfg["background_stack_model"] != "explicit_regions":
        errors.append("nominal transfer config must exercise explicit stack regions")
    for region in g["background_regions"]:
        if len(region["center_xyz_um"]) != 3 or len(region["size_xyz_um"]) != 3:
            errors.append("background stack regions must use xyz centre and size")
        if any(float(v) <= 0 for v in region["size_xyz_um"]):
            errors.append("background stack region sizes must be positive")

    material = design["material_baseline"]
    if material["diamond"]["n_real"] <= material["silicon_nitride"]["n_real"]:
        errors.append("diamond index must exceed SiN index")
    if material["silicon_nitride"]["n_real"] <= material["silica"]["n_real"]:
        errors.append("SiN index must exceed fused silica index")
    dbr = design["dbr"]
    lam = float(dbr["wavelength_nm"])
    for name, n in dbr["assumed_indices"].items():
        expected = lam / (4 * float(n))
        if not _close(dbr["quarter_wave_layer_thickness_nm"][name], expected, 1e-6):
            errors.append(f"DBR quarter-wave thickness mismatch for {name}")
    expected_total = dbr["pair_count"] * sum(dbr["quarter_wave_layer_thickness_nm"].values())
    if not _close(expected_total/1000, dbr["total_thickness_um"], 1e-8):
        errors.append("DBR total stack thickness mismatch")

    physical = design["remaining_physical_verification"]
    if len(physical.get("required_before_claiming_device_prediction", [])) < 5:
        errors.append("physical measurement gates must remain explicit")
    if not physical.get("no_longer_unassigned_in_nominal_design"):
        errors.append("nominal design decisions list must be populated")

    return errors


if __name__ == "__main__":
    problems = validate()
    if problems:
        print("FAIL nominal integration design v0.2")
        for problem in problems:
            print(f"- {problem}")
        raise SystemExit(1)
    print("PASS: nominal v0.2 fields and geometry are populated")
    print("PASS: emitter, coupler, ports, material proxies and DBR arithmetic are self-consistent")
    print("PASS: as-built verification gates are explicit and all authorisation flags remain closed")

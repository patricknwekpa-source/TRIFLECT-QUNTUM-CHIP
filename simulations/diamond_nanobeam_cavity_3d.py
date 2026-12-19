#!/usr/bin/env python3
"""3-D Meep FDTD screening solver for a reviewed SnV diamond nanobeam.

The solver supports explicit beam taper segments and finite lossless support
solids, and reports resonance/Q plus a nondispersive ideal mode-volume/Purcell
estimate. A finite support surrogate is not a full wafer stack; dispersive or
absorbing materials and bonding layers require additional validated physics.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import meep as mp
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SHARED = ROOT / "config" / "design_assumptions.json"
DEFAULT_CONFIG = ROOT / "config" / "diamond_cavity_fdtd_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "diamond_cavity_3d" / "summary.json"


class CavityInputError(ValueError):
    """Raised when reviewed cavity inputs are incomplete."""


def hole_profile_um(geometry: dict[str, Any]) -> tuple[list[float], list[float]]:
    """Return explicit hole centres/radii, or convert the legacy symmetric pitch input."""
    explicit_centres = geometry.get("hole_centres_x_um")
    explicit_radii = geometry.get("hole_radii_um")
    if explicit_centres is not None:
        if not isinstance(explicit_centres, list) or not isinstance(explicit_radii, list):
            raise CavityInputError("Explicit hole_centres_x_um and hole_radii_um must both be arrays.")
        if not explicit_centres or len(explicit_centres) != len(explicit_radii):
            raise CavityInputError("Explicit hole centre/radius arrays must be nonempty and have equal lengths.")
        centres = [float(value) for value in explicit_centres]
        radii = [float(value) for value in explicit_radii]
        if not all(math.isfinite(value) for value in centres + radii):
            raise CavityInputError("Explicit hole centre/radius arrays must contain finite values.")
        if any(value <= 0 for value in radii):
            raise CavityInputError("Explicit hole radii must be positive.")
        return centres, radii

    period = float(geometry["lattice_period_um"])
    base_radius = float(geometry["hole_radius_um"])
    centres: list[float] = []
    radii: list[float] = []
    cumulative = 0.0
    for factor in geometry["period_scale_factors"]:
        cumulative += period * float(factor)
        centres.extend((-cumulative, cumulative))
        radii.extend((base_radius, base_radius))
    return centres, radii


def reference_geometry_preview(cfg: dict[str, Any]) -> dict[str, Any]:
    """Describe published geometry variants without creating Meep fields or running FDTD."""
    if cfg.get("status") != "REFERENCE_GEOMETRY_ONLY_NOT_AUTHORIZED":
        raise CavityInputError("Geometry-only mode requires a reference-only cavity preset.")
    if cfg.get("model_authorized") is not False or cfg.get("solver_authorized") is not False or cfg.get("fabrication_authorized") is not False:
        raise CavityInputError("Reference geometry presets must remain unauthorized.")
    reference = cfg.get("reference_geometry") or {}
    variants = reference.get("variants")
    if not isinstance(variants, list) or len(variants) != 6:
        raise CavityInputError("Reference cavity preset must provide all six weak-mirror variants.")
    reports = []
    for variant in variants:
        centres = variant.get("hole_centres_x_um")
        radii = variant.get("hole_radii_um")
        if not isinstance(centres, list) or not isinstance(radii, list) or len(centres) != len(radii) or not centres:
            raise CavityInputError("Each reference variant needs matching explicit hole centre/radius arrays.")
        if len(centres) != len(set(centres)):
            raise CavityInputError("Reference cavity hole centres must be unique.")
        if any(float(radius) <= 0 for radius in radii):
            raise CavityInputError("Reference cavity hole radii must be positive.")
        if len(centres) != int(variant.get("hole_count", -1)):
            raise CavityInputError("Reference cavity hole_count does not match the explicit arrays.")
        reports.append({
            "weak_mirror_cells": int(variant["weak_mirror_cells"]),
            "hole_count": len(centres),
            "x_extent_um": [min(centres), max(centres)],
            "hole_radius_extent_um": [min(radii), max(radii)],
            "hole_centres_x_um": centres,
            "hole_radii_um": radii,
            "taper_radius_interpolation": variant.get("taper_radius_interpolation"),
        })
    return {
        "status": "CAVITY_REFERENCE_GEOMETRY_PREVIEW_ONLY",
        "simulation_executed": False,
        "solver_authorized": False,
        "fabrication_authorized": False,
        "source_id": cfg.get("source_id"),
        "wavelength_nm": cfg.get("wavelength_nm"),
        "beam_width_nm": reference.get("beam_width_nm"),
        "thickness_variants_nm": reference.get("thickness_variants_nm"),
        "variants": reports,
        "unresolved_inputs": cfg.get("required_device_inputs", []),
        "notes": cfg.get("notes", []),
    }


def validate_inputs(cfg: dict[str, Any], wavelength_nm: float) -> None:
    if cfg.get("status") != "REVIEWED_CAVITY_FDTD_INPUT":
        raise CavityInputError("status must be REVIEWED_CAVITY_FDTD_INPUT.")
    if cfg.get("model_authorized") is not True:
        raise CavityInputError("model_authorized must be true after review.")
    review = cfg.get("review") or {}
    for key in ("geometry_reviewed", "materials_reviewed", "boundary_conditions_reviewed"):
        if review.get(key) is not True:
            raise CavityInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise CavityInputError(f"review.{key} is required.")
    geometry = cfg.get("geometry_um") or {}
    required = ("beam_width_um", "beam_thickness_um", "beam_length_um",
                "emitter_position_xyz_um", "emitter_dipole_orientation_xyz",
                "mode_excitation_position_xyz_um")
    for key in required:
        if geometry.get(key) in (None, "", [], {}):
            raise CavityInputError(f"geometry_um.{key} is required.")
    explicit_holes = geometry.get("hole_centres_x_um") is not None
    if explicit_holes:
        # Published reference hole lists can be imported without collapsing them into
        # one pitch and one radius. Device-specific runs still need a reviewed beam,
        # emitter, materials and convergence package below.
        hole_centres, hole_radii = hole_profile_um(geometry)
    else:
        legacy_required = ("lattice_period_um", "hole_radius_um", "hole_count_each_side", "period_scale_factors")
        for key in legacy_required:
            if geometry.get(key) in (None, "", [], {}):
                raise CavityInputError(f"geometry_um.{key} is required unless explicit hole arrays are supplied.")
        hole_centres, hole_radii = hole_profile_um(geometry)
    additional_blocks = geometry.get("additional_blocks") or []
    if geometry.get("suspended_nanobeam_in_uniform_background") is not True and not additional_blocks:
        raise CavityInputError(
            "A non-suspended nanobeam requires explicit geometry_um.additional_blocks for support/stack solids."
        )
    beam_segments = geometry.get("beam_segments")
    if beam_segments is not None:
        if not isinstance(beam_segments, list) or not beam_segments:
            raise CavityInputError("geometry_um.beam_segments must be a nonempty list when supplied.")
        ordered_segments = sorted(beam_segments, key=lambda item: float(item.get("x_start_um", float("nan"))))
        if not math.isclose(float(ordered_segments[0]["x_start_um"]), -float(geometry["beam_length_um"])/2, abs_tol=1e-9):
            raise CavityInputError("Beam segments must begin at the declared beam left edge.")
        if not math.isclose(float(ordered_segments[-1]["x_end_um"]), float(geometry["beam_length_um"])/2, abs_tol=1e-9):
            raise CavityInputError("Beam segments must end at the declared beam right edge.")
        previous = None
        for segment in ordered_segments:
            for key in ("x_start_um", "x_end_um", "width_start_um", "width_end_um", "height_um"):
                if key not in segment or not math.isfinite(float(segment[key])):
                    raise CavityInputError(f"Every beam segment requires finite {key}.")
            if float(segment["x_end_um"]) <= float(segment["x_start_um"]):
                raise CavityInputError("Beam segment x_end_um must exceed x_start_um.")
            if min(float(segment["width_start_um"]), float(segment["width_end_um"]), float(segment["height_um"])) <= 0:
                raise CavityInputError("Beam segment widths and height must be positive.")
            if "center_z_um" in segment and not math.isfinite(float(segment["center_z_um"])):
                raise CavityInputError("Beam segment center_z_um must be finite when supplied.")
            if max(float(segment["width_start_um"]), float(segment["width_end_um"])) > float(geometry["beam_width_um"]) + 1e-9:
                raise CavityInputError("Beam segment width may not exceed the declared maximum beam width.")
            if previous is not None:
                if not math.isclose(float(previous["x_end_um"]), float(segment["x_start_um"]), abs_tol=1e-9):
                    raise CavityInputError("Beam segments must be contiguous without gaps or overlaps.")
                if not math.isclose(float(previous["width_end_um"]), float(segment["width_start_um"]), abs_tol=1e-9):
                    raise CavityInputError("Adjacent beam segments must join continuously in width.")
            previous = segment
    if not isinstance(additional_blocks, list):
        raise CavityInputError("geometry_um.additional_blocks must be a list.")
    for region in additional_blocks:
        if not isinstance(region, dict):
            raise CavityInputError("Each additional support/stack solid must be an object.")
        for key in ("center_xyz_um", "size_xyz_um", "n_real", "source_or_sample_id"):
            if region.get(key) in (None, "", [], {}):
                raise CavityInputError(f"additional_blocks.{key} is required.")
        centre = np.asarray(region["center_xyz_um"], dtype=float)
        size = np.asarray(region["size_xyz_um"], dtype=float)
        if centre.shape != (3,) or size.shape != (3,) or not np.all(np.isfinite(centre)) or not np.all(np.isfinite(size)):
            raise CavityInputError("Additional support/stack solids require finite xyz centre and size vectors.")
        if np.any(size <= 0) or not math.isfinite(float(region["n_real"])) or float(region["n_real"]) <= 0:
            raise CavityInputError("Additional support/stack solids require positive dimensions and refractive index.")
        if float(region.get("k_imag", 0.0)) != 0:
            raise CavityInputError("Additional cavity solids currently require lossless real indices.")

    materials = cfg.get("materials") or {}
    for key in ("diamond_n_real", "diamond_k_imag", "background_n_real",
                "background_k_imag", "diamond_source_or_sample_id",
                "background_source_or_sample_id"):
        if materials.get(key) in (None, "", [], {}):
            raise CavityInputError(f"materials.{key} is required.")
    if float(materials["diamond_k_imag"]) != 0 or float(materials["background_k_imag"]) != 0:
        raise CavityInputError("This initial Meep setup accepts lossless real indices only; use a dispersive/loss-aware model for nonzero k.")
    if float(materials["background_n_real"]) <= 0 or float(materials["diamond_n_real"]) <= float(materials["background_n_real"]):
        raise CavityInputError("Diamond index must be positive and exceed the background index.")
    values = [float(geometry[key]) for key in ("beam_width_um", "beam_thickness_um", "beam_length_um")]
    if min(values) <= 0:
        raise CavityInputError("Beam width, thickness and length must be positive.")
    if not explicit_holes:
        count = int(geometry["hole_count_each_side"])
        factors = geometry["period_scale_factors"]
        if count < 1 or not isinstance(factors, list) or len(factors) != count:
            raise CavityInputError("period_scale_factors must contain one entry per hole on each side.")
        if any(float(value) <= 0 for value in factors) or float(geometry["lattice_period_um"]) <= 0:
            raise CavityInputError("Legacy period and all period scale factors must be positive.")
    hole_pairs = sorted(zip(hole_centres, hole_radii))
    if any(radius * 2 >= float(geometry["beam_width_um"]) for radius in hole_radii):
        raise CavityInputError("Every hole diameter must be smaller than the beam width.")
    for (x0, r0), (x1, r1) in zip(hole_pairs, hole_pairs[1:]):
        if x1 - x0 <= r0 + r1:
            raise CavityInputError("Adjacent explicit holes overlap or touch.")
    if any(abs(x) + r >= float(geometry["beam_length_um"]) / 2 for x, r in hole_pairs):
        raise CavityInputError("Hole pattern does not fit inside the supplied beam length.")
    position = np.asarray(geometry["emitter_position_xyz_um"], dtype=float)
    dipole = np.asarray(geometry["emitter_dipole_orientation_xyz"], dtype=float)
    if position.shape != (3,) or not np.all(np.isfinite(position)):
        raise CavityInputError("emitter_position_xyz_um must be a finite 3-vector.")
    if dipole.shape != (3,) or not np.all(np.isfinite(dipole)) or np.linalg.norm(dipole) == 0:
        raise CavityInputError("emitter_dipole_orientation_xyz must be a nonzero finite 3-vector.")
    beam_half_extents = np.array([
        float(geometry["beam_length_um"]) / 2,
        float(geometry["beam_width_um"]) / 2,
        float(geometry["beam_thickness_um"]) / 2,
    ])
    if np.any(np.abs(position) >= beam_half_extents):
        raise CavityInputError("Emitter position must lie strictly inside the diamond beam envelope.")
    excitation_position = np.asarray(geometry["mode_excitation_position_xyz_um"], dtype=float)
    if excitation_position.shape != (3,) or not np.all(np.isfinite(excitation_position)):
        raise CavityInputError("mode_excitation_position_xyz_um must be a finite 3-vector.")
    if np.any(np.abs(excitation_position) >= beam_half_extents):
        raise CavityInputError("Mode-excitation position must lie strictly inside the diamond beam envelope.")
    if np.linalg.norm(excitation_position - position) <= 1e-12:
        raise CavityInputError("Mode-excitation point must be spatially distinct from the SnV emitter point.")
    for location_name, location in (("Emitter", position), ("Mode-excitation", excitation_position)):
        for hole_x, hole_radius in zip(hole_centres, hole_radii):
            radial_distance_sq = (float(location[0]) - hole_x) ** 2 + float(location[1]) ** 2
            if radial_distance_sq < hole_radius ** 2:
                raise CavityInputError(
                    f"{location_name} position falls inside a through-hole; place it in diamond material outside all etched holes."
                )
    simulation = cfg.get("simulation") or {}
    fractional_window = simulation.get("fractional_frequency_window")
    if fractional_window is None or not math.isfinite(float(fractional_window)) or not 0 < float(fractional_window) < 0.2:
        raise CavityInputError("simulation.fractional_frequency_window must lie in (0, 0.2).")
    cases = simulation.get("convergence_cases")
    if not isinstance(cases, list) or len(cases) < 2:
        raise CavityInputError("At least two resolution/PML convergence_cases are required.")
    for case in cases:
        if int(case["resolution_pixels_per_um"]) < 10 or float(case["pml_thickness_um"]) <= 0:
            raise CavityInputError("Each convergence case needs resolution >=10 px/um and positive PML.")
        padding = np.asarray(case["padding_um"], dtype=float)
        if padding.shape != (3,) or np.any(padding <= 0):
            raise CavityInputError("Each convergence case requires positive [x,y,z] padding_um.")
        if float(case["run_time_after_sources"]) <= 0:
            raise CavityInputError("run_time_after_sources must be positive.")
    for key in ("relative_resonance_tolerance", "relative_q_tolerance", "relative_mode_volume_tolerance"):
        if not 0 < float(simulation.get(key, 0)) < 0.5:
            raise CavityInputError(f"simulation.{key} must be a positive fractional tolerance below 0.5.")


def make_geometry(cfg: dict[str, Any]) -> tuple[list[Any], mp.Medium]:
    g = cfg["geometry_um"]
    m = cfg["materials"]
    diamond = mp.Medium(index=float(m["diamond_n_real"]))
    background = mp.Medium(index=float(m["background_n_real"]))
    length = float(g["beam_length_um"])
    width = float(g["beam_width_um"])
    thickness = float(g["beam_thickness_um"])
    geometry: list[Any] = []
    # Add finite support/stack regions first; beam and etched holes are then
    # placed explicitly so the local nanobeam profile remains well defined.
    for region in g.get("additional_blocks") or []:
        region_material = mp.Medium(index=float(region["n_real"]))
        geometry.append(mp.Block(
            size=mp.Vector3(*[float(value) for value in region["size_xyz_um"]]),
            center=mp.Vector3(*[float(value) for value in region["center_xyz_um"]]),
            material=region_material,
        ))
    segments = g.get("beam_segments")
    if segments:
        for segment in sorted(segments, key=lambda item: float(item["x_start_um"])):
            x0 = float(segment["x_start_um"])
            x1 = float(segment["x_end_um"])
            w0 = float(segment["width_start_um"])
            w1 = float(segment["width_end_um"])
            zc = float(segment.get("center_z_um", 0.0))
            vertices = [
                mp.Vector3(x0, -w0/2, 0),
                mp.Vector3(x1, -w1/2, 0),
                mp.Vector3(x1, w1/2, 0),
                mp.Vector3(x0, w0/2, 0),
            ]
            geometry.append(mp.Prism(
                vertices=vertices,
                height=float(segment["height_um"]),
                axis=mp.Vector3(0, 0, 1),
                center=mp.Vector3(0, 0, zc),
                material=diamond,
            ))
    else:
        geometry.append(mp.Block(
            size=mp.Vector3(length, width, thickness), material=diamond
        ))
    hole_centres, hole_radii = hole_profile_um(g)
    for x, radius in zip(hole_centres, hole_radii):
        geometry.append(mp.Cylinder(
            radius=float(radius),
            height=thickness * 1.5,
            axis=mp.Vector3(0, 0, 1),
            center=mp.Vector3(float(x), 0, 0),
            material=background,
        ))
    return geometry, background


def component_for_dipole(dipole: np.ndarray) -> Any:
    components = (mp.Ex, mp.Ey, mp.Ez)
    return components[int(np.argmax(np.abs(dipole)))]


def run_case(cfg: dict[str, Any], wavelength_nm: float, case: dict[str, Any]) -> dict[str, Any]:
    g = cfg["geometry_um"]
    m = cfg["materials"]
    simulation = cfg["simulation"]
    resolution = int(case["resolution_pixels_per_um"])
    pml = float(case["pml_thickness_um"])
    padding = [float(value) for value in case["padding_um"]]
    beam = [float(g["beam_length_um"]), float(g["beam_width_um"]), float(g["beam_thickness_um"])]
    domain_spans = list(beam)
    for region in g.get("additional_blocks") or []:
        centre = [float(value) for value in region["center_xyz_um"]]
        size = [float(value) for value in region["size_xyz_um"]]
        for axis in range(3):
            domain_spans[axis] = max(domain_spans[axis], 2 * abs(centre[axis]) + size[axis])
    cell = [domain_spans[i] + 2 * (pml + padding[i]) for i in range(3)]
    cell_vector = mp.Vector3(*cell)
    non_pml = mp.Vector3(*(value - 2 * pml for value in cell))
    source_position = np.asarray(g["emitter_position_xyz_um"], dtype=float)
    dipole = np.asarray(g["emitter_dipole_orientation_xyz"], dtype=float)
    dipole = dipole / np.linalg.norm(dipole)
    source_component = component_for_dipole(dipole)
    center = mp.Vector3(*source_position.tolist())
    f_target = 1000.0 / wavelength_nm
    bandwidth = f_target * float(simulation["fractional_frequency_window"])
    geometry, background = make_geometry(cfg)
    sources = [mp.Source(
        src=mp.GaussianSource(f_target, fwidth=bandwidth),
        component=source_component,
        center=center,
    )]
    sim = mp.Simulation(
        cell_size=cell_vector,
        geometry=geometry,
        sources=sources,
        boundary_layers=[mp.PML(pml)],
        default_material=background,
        resolution=resolution,
        dimensions=3,
    )
    harminv = mp.Harminv(source_component, center, f_target, bandwidth)
    sim.run(mp.after_sources(harminv), until_after_sources=float(case["run_time_after_sources"]))
    candidates = [
        mode for mode in harminv.modes
        if float(mode.freq) > 0 and float(mode.Q) > 0
        and abs(float(mode.freq) - f_target) <= bandwidth / 2
    ]
    if not candidates:
        raise RuntimeError("Harminv found no positive-Q cavity resonance in the requested frequency window.")
    mode = max(candidates, key=lambda item: abs(complex(getattr(item, "amp", 0j))))
    frequency = float(mode.freq)
    quality_factor = float(mode.Q)

    # A separate on-resonance DFT run provides the complex field profile used
    # for the dipole-position/orientation-specific electric mode volume.
    mode_probe_position = np.asarray(g["mode_excitation_position_xyz_um"], dtype=float)
    mode_source = [mp.Source(
        src=mp.GaussianSource(frequency, fwidth=max(frequency * 0.004, 1e-5)),
        component=source_component,
        center=mp.Vector3(*mode_probe_position.tolist()),
    )]
    sim_fields = mp.Simulation(
        cell_size=cell_vector,
        geometry=geometry,
        sources=mode_source,
        boundary_layers=[mp.PML(pml)],
        default_material=background,
        resolution=resolution,
        dimensions=3,
    )
    dft = sim_fields.add_dft_fields(
        [mp.Ex, mp.Ey, mp.Ez], frequency, 0, 1,
        center=mp.Vector3(), size=non_pml,
    )
    sim_fields.run(until_after_sources=float(case["run_time_after_sources"]))
    ex, ey, ez = [
        sim_fields.get_dft_array(dft, component, 0)
        for component in (mp.Ex, mp.Ey, mp.Ez)
    ]
    epsilon = sim_fields.get_array(mp.Dielectric, center=mp.Vector3(), size=non_pml)
    metadata = sim_fields.get_array_metadata(center=mp.Vector3(), size=non_pml)
    energy_density = epsilon * (np.abs(ex) ** 2 + np.abs(ey) ** 2 + np.abs(ez) ** 2)
    integral = float(np.sum(metadata.w * energy_density).real)
    coordinates = (metadata.x, metadata.y, metadata.z)
    nearest = tuple(int(np.argmin(np.abs(coordinates[i] - source_position[i]))) for i in range(3))
    local_field = np.array([ex[nearest], ey[nearest], ez[nearest]], dtype=complex)
    local_epsilon = float(epsilon[nearest])
    local_energy = local_epsilon * float(abs(np.vdot(dipole, local_field)) ** 2)
    if integral <= 0 or local_energy <= 0:
        raise RuntimeError("The resonant DFT field is zero at the supplied emitter position/orientation.")
    mode_volume = integral / local_energy
    local_index = math.sqrt(local_epsilon)
    wavelength_um = 1.0 / frequency
    purcell = (3.0 / (4.0 * math.pi ** 2)) * (wavelength_um / local_index) ** 3 * quality_factor / mode_volume
    return {
        "resolution_pixels_per_um": resolution,
        "pml_thickness_um": pml,
        "padding_um": padding,
        "resonance_frequency_per_um": frequency,
        "resonance_wavelength_nm": 1000.0 / frequency,
        "quality_factor_total": quality_factor,
        "effective_mode_volume_at_emitter_um3": mode_volume,
        "emitter_local_refractive_index": local_index,
        "dipole_oriented_ideal_purcell_estimate": purcell,
        "harminv_mode_error": float(getattr(mode, "err", 0.0)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shared-config", type=Path, default=DEFAULT_SHARED)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    parser.add_argument("--geometry-only", action="store_true",
                        help="Validate and print a literature reference geometry preview without running Meep.")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    cfg = json.loads(raw.decode("utf-8"))
    if args.geometry_only:
        report = reference_geometry_preview(cfg)
        text = json.dumps(report, indent=2)
        preview_output = args.output
        if preview_output == DEFAULT_OUTPUT:
            preview_output = ROOT / "results" / "reference_geometry" / "diamond_cavity_preview.json"
        preview_output.parent.mkdir(parents=True, exist_ok=True)
        preview_output.write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0
    shared_raw = args.shared_config.read_bytes()
    shared = json.loads(shared_raw.decode("utf-8"))
    digest = hashlib.sha256(raw).hexdigest()
    shared_digest = hashlib.sha256(shared_raw).hexdigest()
    wavelength_nm = float(shared["wavelength_nm"])
    try:
        validate_inputs(cfg, wavelength_nm)
    except (CavityInputError, KeyError, TypeError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_CAVITY_TEMPLATE",
                "configuration_sha256": digest,
                "simulation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_CAVITY_INPUT",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the cavity template to be blocked.")

    cases = cfg["simulation"]["convergence_cases"]
    results = [run_case(cfg, wavelength_nm, case) for case in cases]
    last = results[-1]
    previous = results[-2]
    def relative_change(key: str) -> float:
        return abs(float(last[key]) - float(previous[key])) / abs(float(last[key]))
    convergence = {
        "relative_resonance_wavelength_change": relative_change("resonance_wavelength_nm"),
        "relative_q_change": relative_change("quality_factor_total"),
        "relative_mode_volume_change": relative_change("effective_mode_volume_at_emitter_um3"),
    }
    tolerances = {
        "resonance": float(cfg["simulation"]["relative_resonance_tolerance"]),
        "q": float(cfg["simulation"]["relative_q_tolerance"]),
        "mode_volume": float(cfg["simulation"]["relative_mode_volume_tolerance"]),
    }
    convergence["within_all_configured_tolerances"] = (
        convergence["relative_resonance_wavelength_change"] <= tolerances["resonance"]
        and convergence["relative_q_change"] <= tolerances["q"]
        and convergence["relative_mode_volume_change"] <= tolerances["mode_volume"]
    )
    report = {
        "status": "CAVITY_3D_FDTD_COMPLETED" if convergence["within_all_configured_tolerances"] else "CAVITY_3D_FDTD_COMPLETED_CONVERGENCE_NOT_MET",
        "model_scope": (
            "finite diamond nanobeam with explicit taper sections and finite lossless support/stack regions"
            if cfg["geometry_um"].get("additional_blocks") or cfg["geometry_um"].get("beam_segments")
            else "finite suspended circular-hole diamond nanobeam in uniform nondispersive lossless background"
        ),
        "shared_configuration_sha256": shared_digest,
        "cavity_configuration_sha256": digest,
        "wavelength_target_nm": wavelength_nm,
        "material_inputs": cfg["materials"],
        "geometry_inputs_um": cfg["geometry_um"],
        "convergence": convergence,
        "configured_tolerances": tolerances,
        "cases": results,
        "selected_result": last,
        "caveats": [
            "No substrate, bonding layer, strain disorder, spectral diffusion, absorption, or material dispersion is included.",
            "The Purcell estimate is ideal, on-resonance, and uses the supplied emitter position and dipole orientation.",
            "No physical SnV device result is claimed until all input provenance is independently reviewed.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if convergence["within_all_configured_tolerances"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""3-D Meep FDTD eigenmode S-parameter screen for a diamond-to-SiN coupler.

The model supports a homogeneous background or finite explicit dielectric
regions, and constant-index or provenance-linked Lorentz-dispersive materials.
A straight-diamond reference run normalizes the incident mode. S11/S21 use
Meep eigenmode decomposition at reviewed port planes.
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
DEFAULT_CONFIG = ROOT / "config" / "diamond_sin_transfer_fdtd_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "diamond_sin_transfer_3d" / "summary.json"


class TransferInputError(ValueError):
    """Raised when transfer geometry/material inputs are incomplete."""


def validate_lorentzian_material_model(
    model: dict[str, Any], wavelengths_nm: list[float], material_name: str,
    operating_temperature_K: float | None,
) -> None:
    """Validate a provenance-linked Meep Lorentz susceptibility fit.

    Frequencies and damping rates use Meep's 1/um unit convention. A fitted
    model is deliberately opt-in; literature proxy indices remain the default.
    """
    if model.get("model") != "meep_lorentzian":
        raise TransferInputError(f"{material_name} dispersion model must use model='meep_lorentzian'.")
    for key in ("epsilon_inf", "valid_wavelength_range_nm", "temperature_K",
                "source_dataset_id", "fit_method", "poles"):
        if model.get(key) in (None, "", [], {}):
            raise TransferInputError(f"{material_name} dispersion model requires {key}.")
    epsilon_inf = float(model["epsilon_inf"])
    temperature = float(model["temperature_K"])
    wavelength_range = [float(value) for value in model["valid_wavelength_range_nm"]]
    if not math.isfinite(epsilon_inf) or epsilon_inf <= 0:
        raise TransferInputError(f"{material_name}.epsilon_inf must be finite and positive.")
    if not math.isfinite(temperature) or temperature <= 0:
        raise TransferInputError(f"{material_name}.temperature_K must be finite and positive.")
    if len(wavelength_range) != 2 or not all(math.isfinite(v) for v in wavelength_range):
        raise TransferInputError(f"{material_name}.valid_wavelength_range_nm must be [min,max].")
    if wavelength_range[0] <= 0 or wavelength_range[1] <= wavelength_range[0]:
        raise TransferInputError(f"{material_name} wavelength fit range is invalid.")
    if not wavelengths_nm:
        raise TransferInputError("A wavelength sweep is required when dispersive material fits are enabled.")
    if not all(wavelength_range[0] <= float(w) <= wavelength_range[1] for w in wavelengths_nm):
        raise TransferInputError(f"{material_name} dispersion fit does not cover every requested wavelength.")
    if operating_temperature_K is None or not math.isclose(
        temperature, float(operating_temperature_K), rel_tol=0.0, abs_tol=1e-6
    ):
        raise TransferInputError(
            f"{material_name} dispersion fit temperature must exactly match operating_point.temperature_K."
        )
    poles = model["poles"]
    if not isinstance(poles, list) or not poles:
        raise TransferInputError(f"{material_name}.poles must be a nonempty list.")
    for pole in poles:
        if not isinstance(pole, dict):
            raise TransferInputError(f"{material_name} Lorentz poles must be objects.")
        for key in ("frequency_per_um", "gamma_per_um", "sigma"):
            if key not in pole or not math.isfinite(float(pole[key])):
                raise TransferInputError(f"{material_name} Lorentz pole requires finite {key}.")
        if float(pole["frequency_per_um"]) <= 0 or float(pole["gamma_per_um"]) <= 0:
            raise TransferInputError(f"{material_name} Lorentz pole frequency and damping must be positive.")
        if float(pole["sigma"]) < 0:
            raise TransferInputError(f"{material_name} Lorentz pole sigma must be nonnegative.")


def make_meep_medium(index: float, dispersion_model: dict[str, Any] | None = None) -> Any:
    """Create a constant-index medium or a Meep Lorentz-dispersive medium.

    The Lorentz fit must come from a provenance-linked sample dataset. This
    builder does not infer fit coefficients from a single n,k point.
    """
    if dispersion_model is None:
        return mp.Medium(index=float(index))
    wavelength_range = [float(value) for value in dispersion_model["valid_wavelength_range_nm"]]
    susceptibilities = [
        mp.LorentzianSusceptibility(
            frequency=float(pole["frequency_per_um"]),
            gamma=float(pole["gamma_per_um"]),
            sigma=float(pole["sigma"]),
        )
        for pole in dispersion_model["poles"]
    ]
    return mp.Medium(
        epsilon=float(dispersion_model["epsilon_inf"]),
        E_susceptibilities=susceptibilities,
        valid_freq_range=mp.FreqRange(
            min=1000.0 / wavelength_range[1],
            max=1000.0 / wavelength_range[0],
        ),
    )


def material_medium(materials: dict[str, Any], material_name: str) -> Any:
    index = float(materials[f"{material_name}_n_real"])
    model = (materials.get("dispersion_models") or {}).get(material_name)
    return make_meep_medium(index, model)


def reference_geometry_preview(cfg: dict[str, Any]) -> dict[str, Any]:
    """Describe the published taper geometry without creating fields or running FDTD."""
    if cfg.get("status") != "REFERENCE_GEOMETRY_ONLY_NOT_AUTHORIZED":
        raise TransferInputError("Geometry-only mode requires a reference-only diamond/SiN preset.")
    if cfg.get("model_authorized") is not False or cfg.get("solver_authorized") is not False or cfg.get("fabrication_authorized") is not False:
        raise TransferInputError("Reference transfer presets must remain unauthorized.")
    reference = cfg.get("reference_geometry") or {}
    dimensions = reference.get("measured_reference_dimensions") or {}
    sections = reference.get("taper_sections_for_solver")
    if not isinstance(sections, list) or len(sections) != 2:
        raise TransferInputError("Reference transfer preset must contain diamond and SiN taper sections.")
    if {item.get("material") for item in sections} != {"diamond", "sin"}:
        raise TransferInputError("Reference taper sections must cover diamond and SiN.")
    section_reports = []
    for section in sections:
        if float(section["width_start_um"]) <= 0 or float(section["width_end_um"]) < 0:
            raise TransferInputError("Reference taper widths must be nonnegative with a positive input width.")
        if float(section["height_um"]) <= 0:
            raise TransferInputError("Reference taper heights must be positive.")
        section_reports.append({
            "material": section["material"],
            "x_start_um": section.get("x_start_um"),
            "x_end_um": section.get("x_end_um"),
            "width_start_um": section["width_start_um"],
            "width_end_um": section["width_end_um"],
            "height_um": section["height_um"],
            "placement_reviewed": section.get("x_start_um") is not None and section.get("x_end_um") is not None,
        })
    return {
        "status": "DIAMOND_SIN_REFERENCE_GEOMETRY_PREVIEW_ONLY",
        "simulation_executed": False,
        "solver_authorized": False,
        "fabrication_authorized": False,
        "source_id": cfg.get("source_id"),
        "wavelength_nm": cfg.get("wavelength_nm"),
        "model_scope": cfg.get("model_scope"),
        "reference_dimensions": dimensions,
        "reported_transfer": reference.get("reported_fdt_reference"),
        "overlap_length_um_approx": dimensions.get("diamond_sin_overlap_length_um_approx"),
        "taper_sections": section_reports,
        "unresolved_stack_and_port_inputs": {
            "coupler_length_um": reference.get("coupler_length_um"),
            "access_length_um": reference.get("access_length_um"),
            "vertical_surface_gap_nm": reference.get("vertical_surface_gap_nm"),
            "lateral_offset_nm": reference.get("lateral_offset_nm"),
            "substrate_layers": reference.get("substrate_layers"),
            "oxide_window_geometry": reference.get("oxide_window_geometry"),
            "bonding_or_contact_layer": reference.get("bonding_or_contact_layer"),
            "input_output_port_planes": reference.get("input_output_port_planes"),
            "mode_span_y_um": reference.get("mode_span_y_um"),
            "mode_span_z_um": reference.get("mode_span_z_um"),
        },
        "required_device_inputs": cfg.get("required_device_inputs", []),
        "notes": cfg.get("notes", []),
    }


def validate_inputs(cfg: dict[str, Any]) -> None:
    if cfg.get("status") != "REVIEWED_TRANSFER_FDTD_INPUT":
        raise TransferInputError("status must be REVIEWED_TRANSFER_FDTD_INPUT.")
    if cfg.get("model_authorized") is not True:
        raise TransferInputError("model_authorized must be true after review.")
    review = cfg.get("review") or {}
    for key in ("geometry_reviewed", "materials_reviewed", "alignment_reviewed", "numerical_setup_reviewed"):
        if review.get(key) is not True:
            raise TransferInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise TransferInputError(f"review.{key} is required.")
    if review.get("background_stack_reviewed") is not True:
        raise TransferInputError("review.background_stack_reviewed must be true.")
    stack_model = cfg.get("background_stack_model")
    if stack_model not in {"homogeneous_lossless", "explicit_regions"}:
        raise TransferInputError("background_stack_model must be homogeneous_lossless or explicit_regions.")
    g = cfg.get("geometry_um") or {}
    required_geometry = (
        "coupler_length_um", "access_length_um", "diamond_width_start_um",
        "diamond_width_end_um", "diamond_height_um", "sin_width_start_um",
        "sin_width_end_um", "sin_height_um", "vertical_surface_gap_nm",
        "mode_span_y_um", "mode_span_z_um", "alignment_cases",
    )
    for key in required_geometry:
        if g.get(key) in (None, "", [], {}):
            raise TransferInputError(f"geometry_um.{key} is required.")
    for key in required_geometry[:-1]:
        value = float(g[key])
        if key == "vertical_surface_gap_nm":
            if value < 0:
                raise TransferInputError("geometry_um.vertical_surface_gap_nm must be nonnegative.")
        elif value <= 0:
            raise TransferInputError(f"geometry_um.{key} must be positive.")
    if not isinstance(g["alignment_cases"], list) or not g["alignment_cases"]:
        raise TransferInputError("alignment_cases must be a non-empty list.")
    for case in g["alignment_cases"]:
        if not isinstance(case, dict) or "lateral_offset_nm" not in case or "vertical_gap_offset_nm" not in case:
            raise TransferInputError("Each alignment case needs lateral_offset_nm and vertical_gap_offset_nm.")
    sections = g.get("taper_sections")
    if sections is not None:
        if not isinstance(sections, list) or len(sections) < 2:
            raise TransferInputError("taper_sections must contain at least one diamond and one SiN segment.")
        seen_materials = set()
        for section in sections:
            if not isinstance(section, dict) or section.get("material") not in {"diamond", "sin"}:
                raise TransferInputError("Each taper section must identify material as diamond or sin.")
            seen_materials.add(section["material"])
            for key in ("x_start_um", "x_end_um", "width_start_um", "width_end_um"):
                if section.get(key) in (None, ""):
                    raise TransferInputError(f"taper_sections.{key} is required for a physical run.")
                if not math.isfinite(float(section[key])):
                    raise TransferInputError(f"taper_sections.{key} must be finite.")
            if float(section["x_end_um"]) <= float(section["x_start_um"]):
                raise TransferInputError("Each taper section must have x_end_um greater than x_start_um.")
            if float(section["width_start_um"]) <= 0 or float(section["width_end_um"]) <= 0:
                raise TransferInputError("Physical taper widths must be positive; nominal zero-width tips are preview-only.")
            if section.get("height_um") is not None and float(section["height_um"]) <= 0:
                raise TransferInputError("Taper section height_um must be positive.")
            if float(section["x_start_um"]) < -float(g["coupler_length_um"])/2 or float(section["x_end_um"]) > float(g["coupler_length_um"])/2:
                raise TransferInputError("Taper sections must lie inside the declared coupler_length_um interval.")
        if seen_materials != {"diamond", "sin"}:
            raise TransferInputError("Explicit taper_sections must include both diamond and SiN.")
        # Each material's sections must form a continuous guide across the declared
        # coupler interval and join the straight access sections without a width step.
        for material_name, start_key, end_key in (
            ("diamond", "diamond_width_start_um", "diamond_width_end_um"),
            ("sin", "sin_width_start_um", "sin_width_end_um"),
        ):
            material_sections = sorted(
                (section for section in sections if section["material"] == material_name),
                key=lambda item: float(item["x_start_um"]),
            )
            if abs(float(material_sections[0]["x_start_um"]) + float(g["coupler_length_um"]) / 2) > 1e-9:
                raise TransferInputError(f"{material_name} taper sections must begin at the left coupler plane.")
            if abs(float(material_sections[-1]["x_end_um"]) - float(g["coupler_length_um"]) / 2) > 1e-9:
                raise TransferInputError(f"{material_name} taper sections must end at the right coupler plane.")
            if not math.isclose(float(material_sections[0]["width_start_um"]), float(g[start_key]), rel_tol=0, abs_tol=1e-9):
                raise TransferInputError(f"{material_name} first taper width must match geometry_um.{start_key}.")
            if not math.isclose(float(material_sections[-1]["width_end_um"]), float(g[end_key]), rel_tol=0, abs_tol=1e-9):
                raise TransferInputError(f"{material_name} last taper width must match geometry_um.{end_key}.")
            for previous, current in zip(material_sections, material_sections[1:]):
                if abs(float(previous["x_end_um"]) - float(current["x_start_um"])) > 1e-9:
                    raise TransferInputError(f"{material_name} taper sections must be contiguous with no x-gap or overlap.")
                if not math.isclose(float(previous["width_end_um"]), float(current["width_start_um"]), rel_tol=0, abs_tol=1e-9):
                    raise TransferInputError(f"{material_name} adjacent taper sections must join continuously in width.")
    materials = cfg.get("materials") or {}
    for key in ("diamond_n_real", "diamond_k_imag", "sin_n_real", "sin_k_imag",
                "background_n_real", "background_k_imag", "diamond_source_or_sample_id",
                "sin_film_process_and_sample_id", "background_source_or_sample_id"):
        if materials.get(key) in (None, "", [], {}):
            raise TransferInputError(f"materials.{key} is required.")
    dispersion_models = materials.get("dispersion_models") or {}
    operating_point = cfg.get("operating_point") or {}
    wavelengths_for_fit = [float(v) for v in (operating_point.get("wavelength_sweep_nm") or [])]
    operating_temperature = operating_point.get("temperature_K")
    if set(dispersion_models) - {"diamond", "sin", "background"}:
        raise TransferInputError("dispersion_models may only define diamond, sin and background.")
    for material_name, k_key in (
        ("diamond", "diamond_k_imag"),
        ("sin", "sin_k_imag"),
        ("background", "background_k_imag"),
    ):
        if material_name in dispersion_models:
            if abs(float(materials[k_key])) > 1e-12:
                raise TransferInputError(
                    f"{material_name} cannot specify both a Lorentz fit and a separate constant k_imag value."
                )
            validate_lorentzian_material_model(
                dispersion_models[material_name], wavelengths_for_fit, material_name,
                None if operating_temperature is None else float(operating_temperature),
            )
        elif abs(float(materials[k_key])) > 1e-12:
            raise TransferInputError(
                f"{material_name} nonzero k requires a provenance-linked dispersion_models.{material_name} fit."
            )
    if not (float(materials["diamond_n_real"]) > float(materials["sin_n_real"]) > float(materials["background_n_real"]) >= 1):
        raise TransferInputError("Expected reference-index ordering: diamond > SiN > background >= 1 for this modal-port implementation.")
    background_regions = g.get("background_regions")
    if cfg["background_stack_model"] == "explicit_regions":
        if not isinstance(background_regions, list) or not background_regions:
            raise TransferInputError("explicit_regions requires at least one geometry_um.background_regions entry.")
        for region in background_regions:
            if not isinstance(region, dict):
                raise TransferInputError("Each background region must be a JSON object.")
            for key in ("center_xyz_um", "size_xyz_um", "n_real", "k_imag", "source_or_sample_id"):
                if region.get(key) in (None, "", [], {}):
                    raise TransferInputError(f"background_regions.{key} is required.")
            centre = np.asarray(region["center_xyz_um"], dtype=float)
            size = np.asarray(region["size_xyz_um"], dtype=float)
            if centre.shape != (3,) or size.shape != (3,) or not np.all(np.isfinite(centre)) or not np.all(np.isfinite(size)):
                raise TransferInputError("Each background region requires finite 3-vector centre and size.")
            if np.any(size <= 0) or float(region["n_real"]) <= 1:
                raise TransferInputError("Background regions require positive dimensions and n_real > 1.")
            region_model = region.get("dispersion_model")
            if region_model is not None:
                validate_lorentzian_material_model(
                    region_model, wavelengths_for_fit,
                    str(region.get("label", "background region")),
                    None if operating_temperature is None else float(operating_temperature),
                )
                if abs(float(region["k_imag"])) > 1e-12:
                    raise TransferInputError("A background region cannot combine a Lorentz fit and constant k_imag.")
            elif abs(float(region["k_imag"])) > 1e-12:
                raise TransferInputError("Lossy background regions require a provenance-linked Lorentz dispersion_model.")
    elif background_regions not in (None, []):
        raise TransferInputError("background_regions may only be supplied with background_stack_model=explicit_regions.")
    sim = cfg.get("simulation") or {}
    for key in ("resolution_cases", "fractional_source_bandwidth", "run_time_after_sources", "power_balance_tolerance"):
        if sim.get(key) in (None, "", [], {}):
            raise TransferInputError(f"simulation.{key} is required.")
    if not isinstance(sim["resolution_cases"], list) or len(sim["resolution_cases"]) < 2:
        raise TransferInputError("At least two resolution/PML convergence cases are required.")
    for case in sim["resolution_cases"]:
        if int(case["resolution_pixels_per_um"]) < 10 or float(case["pml_thickness_um"]) <= 0:
            raise TransferInputError("Each resolution case needs >=10 pixels/um and positive PML.")
        padding = np.asarray(case["padding_um"], dtype=float)
        if padding.shape != (3,) or np.any(padding <= 0):
            raise TransferInputError("Each resolution case needs positive [x,y,z] padding_um.")
    if not 0 < float(sim["fractional_source_bandwidth"]) < 0.2:
        raise TransferInputError("fractional_source_bandwidth must lie in (0,0.2).")
    if float(sim["run_time_after_sources"]) <= 0 or float(sim["power_balance_tolerance"]) <= 0:
        raise TransferInputError("Run time and power balance tolerance must be positive.")


def prism_taper(
    x0: float, x1: float, width0: float, width1: float,
    height: float, y_center: float, z_center: float, material: Any,
) -> Any:
    vertices = [
        mp.Vector3(x0, y_center - width0 / 2, 0),
        mp.Vector3(x1, y_center - width1 / 2, 0),
        mp.Vector3(x1, y_center + width1 / 2, 0),
        mp.Vector3(x0, y_center + width0 / 2, 0),
    ]
    return mp.Prism(
        vertices=vertices,
        height=height,
        axis=mp.Vector3(0, 0, 1),
        center=mp.Vector3(0, 0, z_center),
        material=material,
    )


def build_geometry(cfg: dict[str, Any], alignment: dict[str, Any], cell_x: float) -> tuple[list[Any], Any, Any, float, float]:
    g = cfg["geometry_um"]
    m = cfg["materials"]
    diamond = material_medium(m, "diamond")
    sin = material_medium(m, "sin")
    background = material_medium(m, "background")
    length = float(g["coupler_length_um"])
    access = float(g["access_length_um"])
    left = -length / 2
    right = length / 2
    dh = float(g["diamond_height_um"])
    sh = float(g["sin_height_um"])
    gap = (float(g["vertical_surface_gap_nm"]) + float(alignment["vertical_gap_offset_nm"])) * 1e-3
    if gap < 0:
        raise TransferInputError("Alignment case creates a negative vertical gap; zero-gap direct contact is permitted.")
    dy = float(alignment["lateral_offset_nm"]) * 1e-3
    diamond_z = gap / 2 + dh / 2
    sin_z = -gap / 2 - sh / 2
    geometry: list[Any] = []
    for region in g.get("background_regions") or []:
        region_material = make_meep_medium(float(region["n_real"]), region.get("dispersion_model"))
        geometry.append(mp.Block(
            size=mp.Vector3(*[float(value) for value in region["size_xyz_um"]]),
            center=mp.Vector3(*[float(value) for value in region["center_xyz_um"]]),
            material=region_material,
        ))
    geometry.extend([
        mp.Block(
            size=mp.Vector3(access, float(g["diamond_width_start_um"]), dh),
            center=mp.Vector3(left - access / 2, 0, diamond_z),
            material=diamond,
        ),
        mp.Block(
            size=mp.Vector3(access, float(g["sin_width_end_um"]), sh),
            center=mp.Vector3(right + access / 2, dy, sin_z),
            material=sin,
        ),
    ])
    if g.get("taper_sections") is not None:
        for section in g["taper_sections"]:
            if section["material"] == "diamond":
                material, y_center, z_center, height = diamond, 0.0, diamond_z, float(section.get("height_um", dh))
            else:
                material, y_center, z_center, height = sin, dy, sin_z, float(section.get("height_um", sh))
            geometry.append(prism_taper(
                float(section["x_start_um"]), float(section["x_end_um"]),
                float(section["width_start_um"]), float(section["width_end_um"]),
                height, y_center, z_center, material,
            ))
    else:
        geometry.extend([
            prism_taper(left, right, float(g["diamond_width_start_um"]),
                        float(g["diamond_width_end_um"]), dh, 0, diamond_z, diamond),
            prism_taper(left, right, float(g["sin_width_start_um"]),
                        float(g["sin_width_end_um"]), sh, dy, sin_z, sin),
        ])
    source_x = left - 0.70 * access
    input_monitor_x = left - 0.25 * access
    output_monitor_x = right + 0.50 * access
    return geometry, diamond, background, source_x, input_monitor_x


def mode_source(frequency: float, bandwidth: float, center: mp.Vector3,
                span_y: float, span_z: float, resolution: int) -> Any:
    return mp.EigenModeSource(
        src=mp.GaussianSource(frequency, fwidth=bandwidth),
        center=center,
        size=mp.Vector3(0, span_y, span_z),
        direction=mp.X,
        eig_band=1,
        eig_match_freq=True,
        eig_parity=mp.NO_PARITY,
        eig_resolution=resolution,
    )


def port_coefficients(sim: Any, monitor: Any) -> np.ndarray:
    result = sim.get_eigenmode_coefficients(monitor, [1], eig_parity=mp.NO_PARITY, direction=mp.X)
    return np.asarray(result.alpha)[0, 0, :]


def run_one(
    cfg: dict[str, Any], wavelength_nm: float,
    alignment: dict[str, Any], case: dict[str, Any],
) -> dict[str, Any]:
    g = cfg["geometry_um"]
    s = cfg["simulation"]
    resolution = int(case["resolution_pixels_per_um"])
    pml = float(case["pml_thickness_um"])
    padding = [float(v) for v in case["padding_um"]]
    coupler = float(g["coupler_length_um"])
    access = float(g["access_length_um"])
    base_widths = [float(g["diamond_width_start_um"]), float(g["diamond_width_end_um"]),
                    float(g["sin_width_start_um"]), float(g["sin_width_end_um"])]
    if g.get("taper_sections") is not None:
        base_widths.extend(float(value) for section in g["taper_sections"]
                           for value in (section["width_start_um"], section["width_end_um"]))
    max_width = max(base_widths)
    gap = (float(g["vertical_surface_gap_nm"]) + float(alignment["vertical_gap_offset_nm"])) * 1e-3
    z_span = float(g["diamond_height_um"]) + float(g["sin_height_um"]) + gap
    base_spans = [
        coupler + 2 * access,
        max_width + abs(float(alignment["lateral_offset_nm"])) * 1e-3,
        z_span,
    ]
    for region in g.get("background_regions") or []:
        centre = [float(value) for value in region["center_xyz_um"]]
        size = [float(value) for value in region["size_xyz_um"]]
        for axis in range(3):
            base_spans[axis] = max(base_spans[axis], 2 * abs(centre[axis]) + size[axis])
    cell = [base_spans[i] + 2 * (pml + padding[i]) for i in range(3)]
    frequency = 1000.0 / wavelength_nm
    bandwidth = frequency * float(s["fractional_source_bandwidth"])
    span_y = float(g["mode_span_y_um"])
    span_z = float(g["mode_span_z_um"])
    left = -coupler / 2
    right = coupler / 2
    source_x = left - 0.70 * access
    in_x = left - 0.25 * access
    out_x = right + 0.50 * access
    gap_m = gap
    diamond_z = gap_m / 2 + float(g["diamond_height_um"]) / 2
    sin_z = -gap_m / 2 - float(g["sin_height_um"]) / 2
    source_center = mp.Vector3(source_x, 0, diamond_z)
    in_center = mp.Vector3(in_x, 0, diamond_z)
    out_center = mp.Vector3(out_x, float(alignment["lateral_offset_nm"]) * 1e-3, sin_z)
    mode_region_in = mp.ModeRegion(center=in_center, size=mp.Vector3(0, span_y, span_z))
    mode_region_out = mp.ModeRegion(center=out_center, size=mp.Vector3(0, span_y, span_z))

    # Reference run: a straight diamond guide with the same source and input plane.
    diamond = material_medium(cfg["materials"], "diamond")
    background = material_medium(cfg["materials"], "background")
    ref_geometry = []
    for region in g.get("background_regions") or []:
        region_material = make_meep_medium(float(region["n_real"]), region.get("dispersion_model"))
        ref_geometry.append(mp.Block(
            size=mp.Vector3(*[float(value) for value in region["size_xyz_um"]]),
            center=mp.Vector3(*[float(value) for value in region["center_xyz_um"]]),
            material=region_material,
        ))
    ref_geometry.append(mp.Block(
        size=mp.Vector3(cell[0] - 2 * pml, float(g["diamond_width_start_um"]),
                        float(g["diamond_height_um"])),
        center=mp.Vector3(0, 0, diamond_z),
        material=diamond,
    ))
    ref_source = mode_source(frequency, bandwidth, source_center, span_y, span_z, resolution)
    ref_sim = mp.Simulation(
        cell_size=mp.Vector3(*cell),
        geometry=ref_geometry,
        sources=[ref_source],
        boundary_layers=[mp.PML(pml)],
        default_material=background,
        resolution=resolution,
        dimensions=3,
    )
    ref_monitor = ref_sim.add_mode_monitor(
        frequency, 0, 1, mp.ModeRegion(center=in_center, size=mp.Vector3(0, span_y, span_z))
    )
    ref_sim.run(until_after_sources=float(s["run_time_after_sources"]))
    incident = port_coefficients(ref_sim, ref_monitor)[0]
    if abs(incident) < 1e-12:
        raise RuntimeError("Straight-guide reference produced a zero incident eigenmode coefficient.")

    # Coupler run: counter-tapered waveguides, input/output modal ports and S parameters.
    geometry, _, background, _, _ = build_geometry(cfg, alignment, cell[0])
    source = mode_source(frequency, bandwidth, source_center, span_y, span_z, resolution)
    sim = mp.Simulation(
        cell_size=mp.Vector3(*cell),
        geometry=geometry,
        sources=[source],
        boundary_layers=[mp.PML(pml)],
        default_material=background,
        resolution=resolution,
        dimensions=3,
    )
    monitor_in = sim.add_mode_monitor(
        frequency, 0, 1, mp.ModeRegion(center=in_center, size=mp.Vector3(0, span_y, span_z))
    )
    monitor_out = sim.add_mode_monitor(
        frequency, 0, 1, mp.ModeRegion(center=out_center, size=mp.Vector3(0, span_y, span_z))
    )
    sim.run(until_after_sources=float(s["run_time_after_sources"]))
    in_coeff = port_coefficients(sim, monitor_in)
    out_coeff = port_coefficients(sim, monitor_out)
    s11 = in_coeff[1] / incident
    s21 = out_coeff[0] / incident
    reflectance = float(abs(s11) ** 2)
    transmission = float(abs(s21) ** 2)
    uncollected = 1.0 - reflectance - transmission
    if uncollected < -float(s["power_balance_tolerance"]):
        raise RuntimeError(
            f"Modal power balance is nonphysical by {uncollected:.3g}; check the mode normalization and simulation convergence."
        )
    return {
        "wavelength_nm": wavelength_nm,
        "resolution_pixels_per_um": resolution,
        "pml_thickness_um": pml,
        "alignment": alignment,
        "S11": [float(s11.real), float(s11.imag)],
        "S21": [float(s21.real), float(s21.imag)],
        "modal_reflectance": reflectance,
        "modal_transmission": transmission,
        "uncollected_or_radiated_fraction": max(0.0, uncollected),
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
            preview_output = ROOT / "results" / "reference_geometry" / "diamond_sin_preview.json"
        preview_output.parent.mkdir(parents=True, exist_ok=True)
        preview_output.write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0
    shared_raw = args.shared_config.read_bytes()
    shared = json.loads(shared_raw.decode("utf-8"))
    digest = hashlib.sha256(raw).hexdigest()
    shared_digest = hashlib.sha256(shared_raw).hexdigest()
    try:
        validate_inputs(cfg)
    except (TransferInputError, KeyError, TypeError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_TRANSFER_TEMPLATE",
                "configuration_sha256": digest,
                "simulation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_TRANSFER_INPUT",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the transfer FDTD template to be blocked.")

    wavelengths = cfg["operating_point"]["wavelength_sweep_nm"]
    if not isinstance(wavelengths, list) or not wavelengths:
        raise TransferInputError("operating_point.wavelength_sweep_nm must be a nonempty reviewed list.")
    results = []
    for wavelength in wavelengths:
        if float(wavelength) <= 0:
            raise TransferInputError("All wavelength-sweep values must be positive.")
        for alignment in cfg["geometry_um"]["alignment_cases"]:
            for case in cfg["simulation"]["resolution_cases"]:
                results.append(run_one(cfg, float(wavelength), alignment, case))
    grouped = {}
    for item in results:
        key = (item["wavelength_nm"], tuple(sorted(item["alignment"].items())))
        grouped.setdefault(str(key), []).append(item)
    convergence = {}
    for key, rows in grouped.items():
        rows.sort(key=lambda item: item["resolution_pixels_per_um"])
        if len(rows) >= 2:
            a, b = rows[-2], rows[-1]
            convergence[key] = {
                "relative_S11_power_change": abs(a["modal_reflectance"] - b["modal_reflectance"]) / max(abs(b["modal_reflectance"]), 1e-12),
                "relative_S21_power_change": abs(a["modal_transmission"] - b["modal_transmission"]) / max(abs(b["modal_transmission"]), 1e-12),
            }
    report = {
        "status": "DIAMOND_SIN_TRANSFER_FDTD_COMPLETED",
        "model_scope": cfg["model_scope"],
        "background_stack_model": cfg["background_stack_model"],
        "background_regions": cfg.get("geometry_um", {}).get("background_regions") or [],
        "material_dispersion_models": cfg.get("materials", {}).get("dispersion_models") or {},
        "configuration_sha256": digest,
        "shared_configuration_sha256": shared_digest,
        "wavelengths_nm": wavelengths,
        "results": results,
        "mesh_convergence_comparisons": convergence,
        "caveats": [
            "Background regions are finite isotropic blocks; a region is dispersive only when it supplies its own provenance-linked Lorentz fit. No anisotropy, roughness or graded-index profile is included.",
            "The complete oxide-window/socket/contact geometry must be represented by reviewed background regions and compared against device CAD/SEM; otherwise the model is only a homogeneous-background approximation.",
            "Materials without a supplied Lorentz fit remain constant-index and lossless. A fit must cover the complete wavelength sweep, match operating_point.temperature_K, and be sourced from the same-process sample.",
            "Lorentz fits use Meep's LorentzianSusceptibility model; they do not represent arbitrary anisotropic or spatially graded optical constants.",
            "A fitted material response is not a cryogenic correction unless the fit dataset itself was measured at the stated temperature.",
            "S parameters are for the first propagating eigenmode at the specified port planes; uncollected power includes radiation and other modes.",
            "The input geometry and optical constants must match a reviewed physical stack before these outputs are interpreted as device predictions.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Validate TRIFLECT's central assumptions, simulation settings and input templates.

This checks configuration structure, units and internal arithmetic. It does not
validate the assumed material values or establish physical device performance.
"""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "design_assumptions.json"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()
    config_path = args.config.resolve()
    cfg = json.loads(config_path.read_text(encoding="utf-8"))

    require("no project-device measurements" in cfg["data_status"].lower(),
            "Configuration must explicitly state that these are not project-device measurements.")
    wavelength = float(cfg["wavelength_nm"])
    require(wavelength > 0, "Design wavelength must be positive.")

    dbr = cfg["dbr"]
    pair_count = int(dbr["pair_count"])
    require(pair_count >= 1, "DBR pair_count must be >= 1.")
    materials = dbr["materials"]
    first = str(dbr["first_layer_from_diamond"])
    require(first in materials and len(materials) == 2,
            "DBR must define exactly two alternating materials and a valid first layer.")
    second = next(name for name in materials if name != first)
    layer_order = [name for _ in range(pair_count) for name in (first, second)]
    for name, entry in materials.items():
        n = float(entry["refractive_index_assumed"])
        thickness = float(entry["quarter_wave_thickness_nm_calculated"])
        require(n > 1.0, f"{name} assumed refractive index must be > 1.")
        expected = wavelength / (4.0 * n)
        require(abs(thickness - expected) <= max(1e-8, expected * 1e-8),
                f"{name} quarter-wave thickness is inconsistent with lambda/(4n).")
    require(float(dbr["incident_index_assumed"]) > 0, "DBR incident index must be positive.")
    require(float(dbr["exit_index_assumed"]) > 0, "DBR exit index must be positive.")

    wg = cfg["waveguide"]
    n_core = float(wg["core_index_assumed"])
    n_clad = float(wg["cladding_index_assumed"])
    width = float(wg["core_width_nm"])
    height = float(wg["core_height_nm"])
    require(n_core > n_clad > 1.0, "Waveguide indices must satisfy n_core > n_cladding > 1.")
    require(width > 0 and height > 0, "Waveguide width and height must be positive.")
    require(wg.get("geometry_status") == "LEGACY_V6_ASSUMED_NOT_MEASURED",
            "Waveguide geometry must remain explicitly tagged as a legacy assumption.")
    require(wg.get("sidewall_angle_deg") is None,
            "Unknown sidewall angle must remain null, not be silently assumed.")

    link = cfg["link_budget_inputs"]
    fraction_keys = [
        "emission_collection_fraction_assumed",
        "source_to_waveguide_transfer_fraction_assumed",
        "receiver_return_or_port_coupling_fraction_assumed",
        "routing_to_detector_fraction_assumed",
        "detector_efficiency_fraction_assumed",
        "bell_projection_fraction_idealised",
    ]
    for key in fraction_keys:
        value = float(link[key])
        require(0.0 < value <= 1.0, f"{key} must be in (0, 1].")
    require(float(link["waveguide_path_loss_dB_assumed"]) >= 0,
            "Waveguide path loss must be >= 0 dB.")

    sim = cfg["simulation_settings"]
    v7 = sim["v7"]
    v8 = sim["v8"]
    mpb = sim["mpb_full_vector_waveguide"]
    require(int(v7["dbr_spectrum"]["points"]) >= 3,
            "v7 DBR spectrum needs at least three samples.")
    require(len(v7["uniform_thickness_error_fraction"]) >= 3,
            "v7 thickness sweep is too short.")
    require(len(v8["dbr_incidence_angle_sweep_deg"]) >= 2,
            "v8 DBR angle sweep is too short.")
    mc = v8["monte_carlo"]
    require(int(mc["default_samples"]) >= int(mc["minimum_samples"]) >= 100,
            "Monte Carlo defaults must respect the configured minimum.")
    require(all(float(x) > 0 for x in mc["layer_thickness_sigma_nm"]),
            "Monte Carlo thickness scenarios must be positive.")
    scalar = v8["scalar_waveguide_2d"]
    require(all(float(x) > 0 for x in scalar["mesh_step_nm"]),
            "Scalar mesh steps must be positive.")
    require(all(float(x) > 0 for x in scalar["width_sweep_nm"]),
            "Scalar width sweep must be positive.")
    require(mpb["solver"] == "MPB via official PyMeep Python package",
            "Full-vector solver name must match the supported environment.")
    require(all(int(x) >= 20 for x in mpb["resolution_pixels_per_um"]),
            "MPB mesh resolutions should be at least 20 pixels per micrometre.")
    require(all(len(x) == 2 and min(float(v) for v in x) > 0
                for x in mpb["transverse_supercells_um"]),
            "MPB transverse supercells must be positive [y,z] dimensions.")
    require(int(mpb["num_bands"]) >= 2,
            "MPB must compute at least two bands to inspect mode families.")
    require(0 < float(mpb["relative_neff_convergence_tolerance"]) < 0.1,
            "MPB relative effective-index tolerance is unreasonable.")
    survey = mpb["higher_order_band_survey"]
    require(bool(survey["enabled"]), "Higher-order MPB band survey must remain enabled.")
    require(survey["band_indices"] == sorted(set(survey["band_indices"]))
            and len(survey["band_indices"]) >= 3
            and all(int(x) >= 1 for x in survey["band_indices"]),
            "Higher-order survey bands must be a sorted list of unique positive indices.")
    require(int(survey["resolution_pixels_per_um"]) in [int(x) for x in mpb["resolution_pixels_per_um"]],
            "Higher-order survey resolution must be one of the configured MPB mesh settings.")
    require([float(x) for x in survey["transverse_supercell_um"]] in
            [[float(y) for y in pair] for pair in mpb["transverse_supercells_um"]],
            "Higher-order survey supercell must match a configured MPB transverse supercell.")
    require(int(survey["k_bracket_samples"]) >= 3,
            "Higher-order direct root search needs at least three sampled k points.")

    device_template_path = ROOT / "config" / "device_cross_section_template.json"
    require(device_template_path.is_file(), "Missing device cross-section input template.")
    device_template = json.loads(device_template_path.read_text(encoding="utf-8"))
    require(device_template.get("status") == "TEMPLATE_ONLY",
            "The device cross-section template must remain marked TEMPLATE_ONLY until reviewed inputs are supplied.")
    require(device_template.get("operating_point", {}).get("wavelength_nm") is None,
            "Do not seed the physical device template with an unverified wavelength.")
    require(device_template.get("geometry", {}).get("core", {}).get("height_nm") is None,
            "Do not seed the physical device template with unverified core dimensions.")

    expected_headers = {
        ROOT / "config" / "material_properties_template.csv": [
            "material", "role", "lambda_nm", "temperature_K",
            "n_real", "k_imag", "uncertainty", "source_doi_or_url", "status"
        ],
        ROOT / "config" / "geometry_parameters_template.csv": [
            "component", "parameter", "value", "units", "source_file_or_drawing", "status"
        ],
        ROOT / "experiments" / "measurement_metadata_template.csv": [
            "sample_id", "component", "observable", "value", "units",
            "standard_uncertainty", "temperature_K", "measurement_date", "review_status"
        ],
    }
    template_summary = {}
    for path, required_columns in expected_headers.items():
        require(path.is_file(), f"Missing input template: {path.relative_to(ROOT)}")
        with path.open("r", newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            headers = reader.fieldnames or []
            missing = [column for column in required_columns if column not in headers]
            require(not missing, f"{path.name} is missing columns: {missing}")
            rows = list(reader)
        template_summary[str(path.relative_to(ROOT))] = {
            "columns": len(headers),
            "rows": len(rows),
            "required_columns_present": True,
        }

    report = {
        "status": "PASS_CONFIGURATION_STRUCTURE_AND_ARITHMETIC",
        "configuration": str(config_path.relative_to(ROOT))
            if config_path.is_relative_to(ROOT) else str(config_path),
        "data_status": cfg["data_status"],
        "wavelength_nm": wavelength,
        "dbr_layer_count": len(layer_order),
        "dbr_layer_order_from_incident_medium": layer_order,
        "waveguide_cross_section_nm": {"width": width, "height": height},
        "waveguide_geometry_status": wg["geometry_status"],
        "simulation_settings_valid": {
            "v7": True,
            "v8": True,
            "mpb_full_vector": bool(mpb["enabled"]),
        },
        "link_budget_inputs_valid": True,
        "templates": template_summary,
        "interpretation": "This checks structure, internal arithmetic and configured run settings only; it does not validate material values or physical device behaviour.",
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

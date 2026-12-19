#!/usr/bin/env python3
"""Validate TRIFLECT design assumptions and blank experiment/config templates.

The checker validates structure, units conventions and algebraic relationships.
It does not establish that assumed values describe a physical TRIFLECT device.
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
    require(first in materials, "DBR first_layer_from_diamond is not present in materials.")
    names = list(materials)
    require(len(names) == 2, "Current alternating DBR model expects exactly two material entries.")
    second = next(name for name in names if name != first)
    layer_order = [name for _ in range(pair_count) for name in (first, second)]
    for name in names:
        entry = materials[name]
        n = float(entry["refractive_index_assumed"])
        thickness = float(entry["quarter_wave_thickness_nm_calculated"])
        require(n > 1.0, f"{name} assumed refractive index must be > 1.")
        expected = wavelength / (4.0 * n)
        require(abs(thickness - expected) <= max(1e-8, expected*1e-8),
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
    path_loss = float(link["waveguide_path_loss_dB_assumed"])
    require(path_loss >= 0, "Waveguide path loss must be >= 0 dB.")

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
            "required_columns_present": True
        }

    report = {
        "status": "PASS_CONFIGURATION_STRUCTURE_AND_ARITHMETIC",
        "configuration": str(config_path.relative_to(ROOT)) if config_path.is_relative_to(ROOT) else str(config_path),
        "data_status": cfg["data_status"],
        "wavelength_nm": wavelength,
        "dbr_layer_count": len(layer_order),
        "dbr_layer_order_from_incident_medium": layer_order,
        "waveguide_cross_section_nm": {"width": width, "height": height},
        "link_budget_inputs_valid": True,
        "templates": template_summary,
        "interpretation": "This checks file structure and arithmetic consistency only; it does not validate material values or physical device behaviour."
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

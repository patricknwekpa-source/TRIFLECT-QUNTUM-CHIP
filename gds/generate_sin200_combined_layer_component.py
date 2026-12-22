#!/usr/bin/env python3
"""Reconstruct a combined-layer SiN200 638 nm reference grating component.

This test fixture places NITRIDE core geometry on 203/0 and NITRIDE_ETCH
trenches on 204/0 in the SAME GDS cell. It is not a TRIFLECT production mask.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import gdstk

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "sin200_reference_grating_638_test_v0_1.json"
DEFAULT_REGISTER = ROOT / "config" / "process_pdk_candidate_register_v0_1.json"
DEFAULT_OUTPUT = ROOT / "build" / "gds" / "sin200_combined_layer_component_test_only"
TOP_CELL = "TRIFLECT_SIN200_N638_COMBINED_LAYER_REFERENCE_TEST_ONLY"
GRID_TOLERANCE = 1e-9


class GeometryInputError(ValueError):
    """Raised when reconstructed source geometry is incomplete or rule-incompatible."""


def finite(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise GeometryInputError(f"{name} must be a finite number.")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise GeometryInputError(f"{name} must be a finite number.") from exc
    if not math.isfinite(result):
        raise GeometryInputError(f"{name} must be finite.")
    return result


def snap(value: float, grid_um: float) -> float:
    return round(round(value / grid_um) * grid_um, 9)


def get_track_and_rule(register: dict[str, Any], layer_name: str) -> tuple[dict[str, Any], dict[str, Any]]:
    track = next((x for x in register["process_tracks"] if x.get("id") == "SIN_ROUTING"), None)
    if track is None:
        raise GeometryInputError("SIN_ROUTING candidate track is missing.")
    layers = track["published_process_data"]["published_key_gds_layers"]
    layer = next((x for x in layers if x.get("name") == layer_name), None)
    if layer is None:
        raise GeometryInputError(f"Published source layer {layer_name} is missing.")
    layer_id = f'{int(layer["gds_layer"])}/{int(layer["datatype"])}'
    rule = next((x for x in track["layer_map_audit"]["rules"] if x.get("layer") == layer_id), None)
    if rule is None:
        raise GeometryInputError(f"Published source-rule summary for {layer_id} is missing.")
    return layer, rule


def load_inputs(config_path: Path, register_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    register = json.loads(register_path.read_text(encoding="utf-8"))
    if config.get("status") != "PUBLISHED_REFERENCE_COMPONENT_RECONSTRUCTION_TEST_ONLY":
        raise GeometryInputError("Only the explicit reference-reconstruction test config is accepted.")
    if register.get("status") != "CANDIDATE_REVIEW_ONLY_NO_PROCESS_SELECTED":
        raise GeometryInputError("The process candidate register must remain review-only.")
    return config, register


def derive_geometry(config: dict[str, Any], register: dict[str, Any]) -> dict[str, Any]:
    p = config["geometry"]
    grid = finite(config["derived_geometry"]["database_grid_um"], "database_grid_um")
    if grid <= 0:
        raise GeometryInputError("The source database grid must be positive.")

    wavelength = finite(p["wavelength_um"], "wavelength_um")
    width_in = finite(p["waveguide_input_width_um"], "waveguide_input_width_um")
    bend_radius = finite(p["cross_section_default_bend_radius_um"], "cross_section_default_bend_radius_um")
    period = finite(p["period_um"], "period_um")
    fill = finite(p["fill_factor"], "fill_factor")
    taper = finite(p["taper_length_um"], "taper_length_um")
    slab_width = finite(p["slab_width_um"], "slab_width_um")
    trench_span = finite(p["etched_trench_span_um"], "etched_trench_span_um")
    offset = finite(p["first_trench_offset_after_taper_um"], "first_trench_offset_after_taper_um")
    tail = finite(p["slab_tail_after_last_trench_um"], "slab_tail_after_last_trench_um")
    n_periods = p["n_periods"]

    if isinstance(n_periods, bool) or not isinstance(n_periods, int) or n_periods < 2:
        raise GeometryInputError("n_periods must be an integer of at least two.")
    if wavelength <= 0 or min(width_in, bend_radius, period, taper, slab_width, trench_span) <= 0:
        raise GeometryInputError("Wavelength, widths, radius, pitch and lengths must be positive.")
    if not 0 < fill < 1:
        raise GeometryInputError("fill_factor must be strictly between zero and one.")
    if offset < 0 or tail < 0 or trench_span < slab_width:
        raise GeometryInputError("Offsets must be non-negative and trench span must cover the slab.")

    core_layer, core_rule = get_track_and_rule(register, "SiN_Etch1_LF_200nm")
    etch_layer, etch_rule = get_track_and_rule(register, "SiN_Etch1_DF_200nm")
    core_pair = (int(core_layer["gds_layer"]), int(core_layer["datatype"]))
    etch_pair = (int(etch_layer["gds_layer"]), int(etch_layer["datatype"]))
    if core_pair == etch_pair:
        raise GeometryInputError("NITRIDE and NITRIDE_ETCH must be distinct GDS layer/datatype pairs.")

    tooth = snap(period * fill, grid)
    starts = [snap(taper + offset + index * period, grid) for index in range(n_periods)]
    gaps = [snap(starts[index + 1] - starts[index] - tooth, grid) for index in range(n_periods - 1)]
    if tooth <= 0 or any(gap <= 0 for gap in gaps):
        raise GeometryInputError("The snapped grating trenches overlap or leave no unetched ridge.")
    last_end = snap(starts[-1] + tooth, grid)
    slab_end = snap(last_end + tail, grid)
    overhang = snap((trench_span - slab_width) / 2, grid)
    trench_half_height = snap(slab_width / 2 + overhang, grid)

    absolute_min_core = finite(core_rule["minimum_width_um"], "203 minimum width")
    conditional_core = finite(core_rule["long_feature_width_um"], "203 long-feature width")
    absolute_min_etch = finite(etch_rule["minimum_width_um"], "204 minimum width")
    absolute_min_etch_gap = finite(etch_rule["minimum_gap_um"], "204 minimum gap")
    conditional_length = finite(core_rule["long_feature_scale_um"], "203 long-feature scale")
    etch_conditional_length = finite(etch_rule["long_feature_scale_um"], "204 long-feature scale")

    screened_core_width = min(width_in, slab_width)
    if screened_core_width < absolute_min_core - GRID_TOLERANCE:
        raise GeometryInputError("203/0 core width falls below the absolute minimum width.")
    if taper > conditional_length and screened_core_width < conditional_core - GRID_TOLERANCE:
        raise GeometryInputError("203/0 long taper falls below the conditional long-feature width.")
    if min(tooth, trench_span) < absolute_min_etch - GRID_TOLERANCE:
        raise GeometryInputError("204/0 trench feature falls below the absolute minimum width.")
    if min(gaps) < absolute_min_etch_gap - GRID_TOLERANCE:
        raise GeometryInputError("204/0 inter-trench gap falls below the absolute minimum gap.")

    etch_long_rule_applicable = trench_span > etch_conditional_length
    if etch_long_rule_applicable:
        if tooth < finite(etch_rule["long_feature_width_um"], "204 conditional width"):
            raise GeometryInputError("204/0 trench width fails the conditional long-feature width.")
        if min(gaps) < finite(etch_rule["long_feature_gap_um"], "204 conditional gap"):
            raise GeometryInputError("204/0 gap fails the conditional long-feature gap.")

    return {
        "wavelength_um": wavelength,
        "cross_section_name": str(p["cross_section_name"]),
        "waveguide_input_width_um": width_in,
        "cross_section_default_bend_radius_um": bend_radius,
        "period_um": period,
        "n_periods": n_periods,
        "fill_factor_source": fill,
        "tooth_width_raw_um": period * fill,
        "tooth_width_snapped_um": tooth,
        "trench_span_um": trench_span,
        "trench_half_height_um": trench_half_height,
        "trench_overhang_each_side_um": overhang,
        "taper_length_um": taper,
        "slab_width_um": slab_width,
        "first_trench_offset_after_taper_um": offset,
        "first_trench_start_x_um": starts[0],
        "last_trench_start_x_um": starts[-1],
        "last_trench_end_x_um": last_end,
        "slab_tail_after_last_trench_um": tail,
        "slab_end_x_um": slab_end,
        "trench_gap_min_um": min(gaps),
        "trench_gap_max_um": max(gaps),
        "fiber_port_center_x_um": snap((starts[0] + last_end) / 2, grid),
        "fiber_angle_from_vertical_deg": finite(p["fiber_angle_from_vertical_deg"], "fiber_angle"),
        "database_grid_um": grid,
        "nitride_layer": {
            "name": core_layer["name"],
            "gds_layer": core_pair[0],
            "datatype": core_pair[1]
        },
        "nitride_etch_layer": {
            "name": etch_layer["name"],
            "gds_layer": etch_pair[0],
            "datatype": etch_pair[1]
        },
        "rule_screen": {
            "status": "SOURCE_NUMERIC_RULE_SCREEN_PASS",
            "203_absolute_minimum_width_um": absolute_min_core,
            "203_conditional_long_feature_width_um": conditional_core,
            "203_screened_minimum_width_um": screened_core_width,
            "203_conditional_width_margin_um": screened_core_width - conditional_core,
            "203_gap_screen": "Single continuous core polygon; no adjacent 203/0 feature gap is present in this component.",
            "204_absolute_minimum_feature_width_um": absolute_min_etch,
            "204_absolute_minimum_gap_um": absolute_min_etch_gap,
            "204_screened_trench_width_um": min(tooth, trench_span),
            "204_screened_inter_trench_gap_um": min(gaps),
            "204_conditional_long_limits_applicable": etch_long_rule_applicable,
            "204_conditional_length_threshold_um": etch_conditional_length,
            "204_trench_transverse_span_um": trench_span,
            "204_feature_width_margin_um": min(tooth, trench_span) - absolute_min_etch,
            "204_gap_margin_um": min(gaps) - absolute_min_etch_gap,
            "scope": "Independent geometry arithmetic only; not the proprietary foundry pre-DRC."
        },
        "core_layer_gds_pair": core_pair,
        "etch_layer_gds_pair": etch_pair,
        "trench_starts_um": starts,
        "trench_gaps_um": gaps
    }


def build_gds(output_path: Path, model: dict[str, Any]) -> None:
    core = model["core_layer_gds_pair"]
    etch = model["etch_layer_gds_pair"]
    x1 = model["taper_length_um"]
    x2 = model["slab_end_x_um"]
    w0 = model["waveguide_input_width_um"] / 2
    w1 = model["slab_width_um"] / 2
    y = model["trench_half_height_um"]

    library = gdstk.Library(
        name="TRIFLECT_SIN200_N638_REFERENCE_COMPONENT_TEST",
        unit=1e-6,
        precision=1e-9
    )
    cell = library.new_cell(TOP_CELL)
    cell.add(gdstk.Polygon(
        [(0.0, -w0), (x1, -w1), (x2, -w1), (x2, w1), (x1, w1), (0.0, w0)],
        layer=core[0],
        datatype=core[1]
    ))
    trenches = [
        gdstk.rectangle(
            (start, -y),
            (start + model["tooth_width_snapped_um"], y),
            layer=etch[0],
            datatype=etch[1]
        )
        for start in model["trench_starts_um"]
    ]
    cell.add(*trenches)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    library.write_gds(output_path)


def generate(config_path: Path, register_path: Path, output_dir: Path) -> dict[str, Any]:
    config, register = load_inputs(config_path, register_path)
    model = derive_geometry(config, register)
    output_dir.mkdir(parents=True, exist_ok=True)
    gds_path = output_dir / "TRIFLECT_SIN200_N638_COMBINED_LAYER_REFERENCE_COMPONENT_TEST_ONLY_NOT_FOR_FABRICATION.gds"
    build_gds(gds_path, model)

    source = config["upstream_open_pdk_source"]
    sin_track = next(x for x in register["process_tracks"] if x.get("id") == "SIN_ROUTING")
    manifest = {
        "schema_version": "TRIFLECT_SIN200_COMBINED_LAYER_REFERENCE_COMPONENT_TEST_V0_1",
        "status": "SOURCE_REFERENCE_RECONSTRUCTION_GEOMETRY_SCREEN_PASS_NOT_FOUNDRY_DRC",
        "component": config["reference_component"],
        "candidate_pdk_source_commit": source["commit_sha"],
        "candidate_core_pdk_source_commit": sin_track["official_pdk_source_snapshot"]["commit_sha"],
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "candidate_register_sha256": hashlib.sha256(register_path.read_bytes()).hexdigest(),
        "gds_file": str(gds_path),
        "gds_sha256": hashlib.sha256(gds_path.read_bytes()).hexdigest(),
        "source_geometry": model,
        "source_layer_coexistence": {
            "both_layers_present_in_same_cell": True,
            "203_role": "NITRIDE core, taper and slab",
            "204_role": "NITRIDE_ETCH dark-field trench shapes",
            "net_nitride_semantics": "NITRIDE minus NITRIDE_ETCH",
            "field_polarity_for_production_submission_confirmed": False
        },
        "checks": {
            "gds_write": True,
            "gdstk_readback_pending_regression": True,
            "klayout_readback_pending_regression": True,
            "boolean_nitride_minus_etch_check_pending_regression": True,
            "source_numeric_rule_screen": model["rule_screen"]["status"],
            "official_proprietary_drc_executed": False,
            "foundry_signoff": False
        },
        "release_boundary": {
            "process_selected": False,
            "process_binding_applied_to_triflect_production_layouts": False,
            "field_polarity_confirmed": False,
            "official_proprietary_drc_executed": False,
            "foundry_full_drc": False,
            "foundry_signoff": False,
            "optical_performance_validated": False,
            "619nm_design_validated": False,
            "physical_mask_generation_authorized": False,
            "fabrication_authorized": False,
            "not_for_fabrication": True
        }
    }
    manifest_path = output_dir / "TRIFLECT_SIN200_N638_COMBINED_LAYER_REFERENCE_COMPONENT_TEST_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--register", type=Path, default=DEFAULT_REGISTER)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        result = generate(args.config, args.register, args.output_dir)
    except (GeometryInputError, KeyError, TypeError, ValueError) as exc:
        raise SystemExit(f"BLOCKED - invalid or incomplete source geometry: {exc}") from exc
    print(json.dumps({
        "status": result["status"],
        "gds_file": result["gds_file"],
        "gds_sha256": result["gds_sha256"],
        "geometry": result["source_geometry"],
        "release_boundary": result["release_boundary"]
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

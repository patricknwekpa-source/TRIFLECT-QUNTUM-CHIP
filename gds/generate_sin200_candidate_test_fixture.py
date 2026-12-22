#!/usr/bin/env python3
"""Generate isolated, test-only CORNERSTONE SiN200 per-layer geometry fixtures.

Two separate GDS test files are produced: one isolates the documented
light-field input layer (203/0), and one isolates the dark-field etch layer
(204/0). This is test isolation only, not a claim that process layers are
mutually exclusive. Published SiN200 component examples use 203/0 core/taper
geometry together with 204/0 etched trenches in the same grating component.

The files are not TRIFLECT production masks and are never suitable for
fabrication. The evaluator checks simple rectangle geometry against published
numeric width/space thresholds. It is not the proprietary CORNERSTONE DRC
macro and is not foundry sign-off.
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
DEFAULT_REGISTER = ROOT / "config" / "process_pdk_candidate_register_v0_1.json"
DEFAULT_OUTPUT = ROOT / "build" / "gds" / "sin200_candidate_test_only"
GRID_TOLERANCE = 1e-9
VARIANTS = {
    "LF": "SiN_Etch1_LF_200nm",
    "DF": "SiN_Etch1_DF_200nm",
}


def load_register(path: Path) -> dict[str, Any]:
    record = json.loads(path.read_text(encoding="utf-8"))
    if record.get("status") != "CANDIDATE_REVIEW_ONLY_NO_PROCESS_SELECTED":
        raise ValueError("Candidate register is not in review-only status.")
    return record


def source_layer_and_rule(record: dict[str, Any], variant: str) -> tuple[tuple[int, int], dict[str, Any]]:
    key = variant.upper()
    if key not in VARIANTS:
        raise ValueError(f"Unknown field variant: {variant}")
    track = next((x for x in record["process_tracks"] if x["id"] == "SIN_ROUTING"), None)
    if track is None:
        raise ValueError("SIN_ROUTING track is missing.")
    pdk_layers = track["published_process_data"]["published_key_gds_layers"]
    layer_name = VARIANTS[key]
    item = next((x for x in pdk_layers if x["name"] == layer_name), None)
    if item is None:
        raise ValueError(f"Source layer entry {layer_name} is missing.")
    layer_tuple = (int(item["gds_layer"]), int(item["datatype"]))
    layer_id = f"{layer_tuple[0]}/{layer_tuple[1]}"
    rule = next((x for x in track["layer_map_audit"]["rules"] if x["layer"] == layer_id), None)
    if rule is None:
        raise ValueError(f"Source DRC summary for layer {layer_id} is missing.")
    floorplan = next((x for x in pdk_layers if x["name"] == "Floorplan"), None)
    if floorplan is None:
        raise ValueError("Information-only Floorplan layer is missing from source register.")
    return layer_tuple, rule


def build_fixture(
    output_path: Path,
    register: dict[str, Any],
    variant: str,
    *,
    width_um: float | None = None,
    gap_um: float | None = None,
    length_um: float | None = None,
) -> dict[str, Any]:
    layer, rule = source_layer_and_rule(register, variant)
    track = next(x for x in register["process_tracks"] if x["id"] == "SIN_ROUTING")
    pdk_layers = track["published_process_data"]["published_key_gds_layers"]
    floorplan_item = next(x for x in pdk_layers if x["name"] == "Floorplan")
    floorplan_layer = (int(floorplan_item["gds_layer"]), int(floorplan_item["datatype"]))
    floorplan = track["layer_map_audit"]["floorplan_bbox_um"]
    grid_um = float(track["layer_map_audit"]["database_grid_um"])

    width = float(rule["long_feature_width_um"]) + 0.010 if width_um is None else float(width_um)
    gap = float(rule["long_feature_gap_um"]) + 0.010 if gap_um is None else float(gap_um)
    length = float(rule["long_feature_scale_um"]) + 1.0 if length_um is None else float(length_um)
    if not all(math.isfinite(x) for x in (width, gap, length)):
        raise ValueError("Fixture width, gap and length must be finite.")
    if min(width, gap, length) <= 0:
        raise ValueError("Fixture width, gap and length must be positive.")
    for value in (width, gap, length, 100.0, floorplan["width"], floorplan["height"]):
        if abs(round(value / grid_um) * grid_um - value) > GRID_TOLERANCE:
            raise ValueError(f"Fixture coordinate/dimension {value} um is off the {grid_um} um source grid.")

    cell_name = f"SIN200_{variant.upper()}_TEST_ONLY"
    lib = gdstk.Library(name=cell_name, unit=1e-6, precision=1e-9)
    cell = lib.new_cell(cell_name)
    cell.add(gdstk.rectangle(
        (0.0, 0.0),
        (float(floorplan["width"]), float(floorplan["height"])),
        layer=floorplan_layer[0],
        datatype=floorplan_layer[1],
    ))

    x0, x1 = 100.0, 100.0 + length
    y0 = 100.0
    y1 = y0 + width
    y2 = y1 + gap
    y3 = y2 + width
    cell.add(
        gdstk.rectangle((x0, y0), (x1, y1), layer=layer[0], datatype=layer[1]),
        gdstk.rectangle((x0, y2), (x1, y3), layer=layer[0], datatype=layer[1]),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lib.write_gds(output_path)
    return {
        "variant": variant.upper(),
        "file": str(output_path),
        "gds_layer": layer[0],
        "datatype": layer[1],
        "floorplan_layer": floorplan_layer[0],
        "floorplan_datatype": floorplan_layer[1],
        "feature_length_um": length,
        "feature_width_um": width,
        "edge_to_edge_gap_um": gap,
        "number_of_parallel_test_features": 2,
        "no_annotations": True,
        "no_heaters_or_pads": True,
        "no_cladding_openings": True,
    }


def _polygon_bbox(polygon: gdstk.Polygon) -> tuple[float, float, float, float]:
    points = polygon.points
    xs = [float(point[0]) for point in points]
    ys = [float(point[1]) for point in points]
    return min(xs), min(ys), max(xs), max(ys)


def evaluate_fixture(path: Path, register: dict[str, Any], variant: str) -> dict[str, Any]:
    layer, rule = source_layer_and_rule(register, variant)
    track = next(x for x in register["process_tracks"] if x["id"] == "SIN_ROUTING")
    floorplan_data = track["layer_map_audit"]["floorplan_bbox_um"]
    floorplan_layers = track["published_process_data"]["published_key_gds_layers"]
    floorplan_item = next(x for x in floorplan_layers if x["name"] == "Floorplan")
    floorplan_layer = (int(floorplan_item["gds_layer"]), int(floorplan_item["datatype"]))
    grid = float(track["layer_map_audit"]["database_grid_um"])
    library = gdstk.read_gds(path)
    top_cells = [cell for cell in library.cells if not cell.references]
    if len(top_cells) != 1:
        raise ValueError("Fixture must contain exactly one top-level cell.")
    cell = top_cells[0]

    process_polygons = [p for p in cell.polygons if (p.layer, p.datatype) == layer]
    floorplan_polygons = [p for p in cell.polygons if (p.layer, p.datatype) == floorplan_layer]
    allowed_layers = {layer, floorplan_layer}
    unexpected_layers = sorted({
        (p.layer, p.datatype) for p in cell.polygons
        if (p.layer, p.datatype) not in allowed_layers
    })
    violations: list[str] = []
    if unexpected_layers:
        violations.append("UNEXPECTED_GDS_LAYER")
    if len(process_polygons) != 2:
        violations.append("EXPECTED_TWO_PROCESS_FEATURES")
    if len(floorplan_polygons) != 1:
        violations.append("EXPECTED_ONE_FLOORPLAN_POLYGON")

    floorplan_bbox = _polygon_bbox(floorplan_polygons[0]) if len(floorplan_polygons) == 1 else None
    if floorplan_bbox is not None:
        bbox_width = floorplan_bbox[2] - floorplan_bbox[0]
        bbox_height = floorplan_bbox[3] - floorplan_bbox[1]
        if abs(bbox_width - float(floorplan_data["width"])) > GRID_TOLERANCE:
            violations.append("FLOORPLAN_WIDTH_MISMATCH")
        if abs(bbox_height - float(floorplan_data["height"])) > GRID_TOLERANCE:
            violations.append("FLOORPLAN_HEIGHT_MISMATCH")

    boxes = [_polygon_bbox(p) for p in process_polygons]
    grid_violations = 0
    for polygon in cell.polygons:
        for px, py in polygon.points:
            for value in (float(px), float(py)):
                if abs(round(value / grid) * grid - value) > GRID_TOLERANCE:
                    grid_violations += 1
    if grid_violations:
        violations.append("OFF_PROCESS_DATABASE_GRID")

    widths = [min(b[2] - b[0], b[3] - b[1]) for b in boxes]
    lengths = [max(b[2] - b[0], b[3] - b[1]) for b in boxes]
    if len(boxes) == 2:
        boxes_by_y = sorted(boxes, key=lambda b: b[1])
        x_overlap = max(0.0, min(boxes_by_y[0][2], boxes_by_y[1][2]) - max(boxes_by_y[0][0], boxes_by_y[1][0]))
        gap_um_actual = boxes_by_y[1][1] - boxes_by_y[0][3]
        if any(width < float(rule["minimum_width_um"]) - GRID_TOLERANCE for width in widths):
            violations.append("ABSOLUTE_MINIMUM_FEATURE_WIDTH")
        if gap_um_actual < float(rule["minimum_gap_um"]) - GRID_TOLERANCE:
            violations.append("ABSOLUTE_MINIMUM_GAP")
        long_feature = min(lengths) > float(rule["long_feature_scale_um"]) + grid
        if long_feature and any(width < float(rule["long_feature_width_um"]) - GRID_TOLERANCE for width in widths):
            violations.append("CONDITIONAL_LONG_FEATURE_WIDTH")
        if x_overlap > float(rule["long_feature_scale_um"]) + grid and gap_um_actual < float(rule["long_feature_gap_um"]) - GRID_TOLERANCE:
            violations.append("CONDITIONAL_LONG_FEATURE_GAP")
    else:
        x_overlap = 0.0
        gap_um_actual = None
        long_feature = False

    return {
        "status": "SOURCE_RULE_GEOMETRY_PASS" if not violations else "SOURCE_RULE_GEOMETRY_FAIL",
        "variant": variant.upper(),
        "gds_layer": layer[0],
        "datatype": layer[1],
        "feature_widths_um": widths,
        "feature_lengths_um": lengths,
        "minimum_edge_to_edge_gap_um": gap_um_actual,
        "long_feature_condition_met": long_feature,
        "grid_um": grid,
        "grid_violation_count": grid_violations,
        "floorplan_bbox_um": (
            {"width": floorplan_bbox[2] - floorplan_bbox[0],
             "height": floorplan_bbox[3] - floorplan_bbox[1]}
            if floorplan_bbox is not None else None
        ),
        "violations": violations,
        "rules_source": "Published SiN200 process_overview.yaml numeric rules transcribed in candidate register",
        "official_proprietary_drc_executed": False,
        "foundry_signoff": False,
        "not_for_fabrication": True,
    }


def generate_positive_variants(output_dir: Path, register: dict[str, Any]) -> dict[str, Any]:
    variants = {}
    for variant in ("LF", "DF"):
        file_path = output_dir / f"TRIFLECT_SIN200_{variant}_SOURCE_RULE_TEST_ONLY_NOT_FOR_FABRICATION.gds"
        build_info = build_fixture(file_path, register, variant)
        evaluated = evaluate_fixture(file_path, register, variant)
        if evaluated["violations"]:
            raise RuntimeError(f"{variant} positive test fixture failed: {evaluated['violations']}")
        build_info["sha256"] = hashlib.sha256(file_path.read_bytes()).hexdigest()
        build_info["evaluation"] = evaluated
        variants[variant] = build_info
    track = next(x for x in register["process_tracks"] if x["id"] == "SIN_ROUTING")
    return {
        "schema_version": "TRIFLECT_SIN200_MINIMAL_TEST_LAYOUT_V0_1",
        "status": "SOURCE_RULE_GEOMETRY_PASS_NOT_FOUNDRY_DRC",
        "candidate_pdk_source_commit": track["official_pdk_source_snapshot"]["commit_sha"],
        "process_binding_applied_to_triflect_layouts": False,
        "field_convention_confirmed": False,
        "per_layer_isolation_fixtures": True,
        "process_layer_coexistence_supported_by_published_component_examples": True,
        "no_claim_of_process_level_exclusivity": True,
        "process_layer_coexistence_reference": "https://gdsfactory.github.io/cspdk/cells_sin200/",
        "variants": variants,
        "omitted_layers": {
            "GDS_100_labels": "Omitted pending the documented YAML-versus-DRC label-check discrepancy.",
            "GDS_39_41_heater_and_pads": "Not required for this passive straight-waveguide geometry fixture.",
            "GDS_22_cladding_opening": "Not required for this fixture.",
        },
        "checks": {
            "gds_write_and_readback": True,
            "database_grid": "0.001 um",
            "floorplan_bbox_um": track["layer_map_audit"]["floorplan_bbox_um"],
            "source_rule_geometry_evaluator": True,
            "official_proprietary_drc_executed": False,
            "foundry_full_drc": False,
        },
        "release_boundary": {
            "process_selected": False,
            "physical_mask_generation_authorized": False,
            "fabrication_authorized": False,
            "not_for_fabrication": True,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", type=Path, default=DEFAULT_REGISTER)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    record = load_register(args.register)
    result = generate_positive_variants(args.output_dir, record)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest = args.output_dir / "TRIFLECT_SIN200_CANDIDATE_TEST_MANIFEST.json"
    manifest.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    result["manifest_file"] = str(manifest)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

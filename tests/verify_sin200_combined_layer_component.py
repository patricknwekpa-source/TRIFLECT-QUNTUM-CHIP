#!/usr/bin/env python3
"""Verify the combined-layer SiN200 638 nm reference component reconstruction."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import gdstk
import klayout.db as kdb

from gds.generate_sin200_combined_layer_component import (
    DEFAULT_CONFIG,
    DEFAULT_REGISTER,
    GeometryInputError,
    derive_geometry,
    generate,
    load_inputs,
)


def polygon_bbox(polygon: gdstk.Polygon) -> tuple[float, float, float, float]:
    points = polygon.points
    xs = [float(point[0]) for point in points]
    ys = [float(point[1]) for point in points]
    return min(xs), min(ys), max(xs), max(ys)


def verify_gdstk(path: Path, model: dict) -> None:
    library = gdstk.read_gds(path)
    assert len(library.cells) == 1
    cell = library.cells[0]
    assert cell.name == "TRIFLECT_SIN200_N638_COMBINED_LAYER_REFERENCE_TEST_ONLY"
    assert len(cell.references) == 0
    assert len(cell.labels) == 0

    core_pair = tuple(model["core_layer_gds_pair"])
    etch_pair = tuple(model["etch_layer_gds_pair"])
    assert {(p.layer, p.datatype) for p in cell.polygons} == {core_pair, etch_pair}
    core = [p for p in cell.polygons if (p.layer, p.datatype) == core_pair]
    trenches = [p for p in cell.polygons if (p.layer, p.datatype) == etch_pair]
    assert len(core) == 1
    assert len(trenches) == 30

    x0, y0, x1, y1 = polygon_bbox(core[0])
    assert abs(x0) < 1e-9
    assert abs(y0 + 2.75) < 1e-9
    assert abs(x1 - 228.420) < 1e-9
    assert abs(y1 - 2.75) < 1e-9

    boxes = sorted((polygon_bbox(p) for p in trenches), key=lambda b: b[0])
    for index, bbox in enumerate(boxes):
        assert abs((bbox[2] - bbox[0]) - 0.266) < 1e-9
        assert abs(bbox[1] + 3.25) < 1e-9
        assert abs(bbox[3] - 3.25) < 1e-9
        assert abs(bbox[0] - model["trench_starts_um"][index]) < 1e-9
        if index:
            assert abs((bbox[0] - boxes[index - 1][0]) - 0.504) < 1e-9
            assert abs((bbox[0] - boxes[index - 1][2]) - 0.238) < 1e-9

    for polygon in cell.polygons:
        for x, y in polygon.points:
            assert abs(round(float(x) / 0.001) * 0.001 - float(x)) < 1e-9
            assert abs(round(float(y) / 0.001) * 0.001 - float(y)) < 1e-9


def verify_klayout_and_layer_stack(path: Path, model: dict) -> None:
    layout = kdb.Layout()
    layout.read(str(path))
    assert abs(float(layout.dbu) - 0.001) < 1e-12
    top_cells = layout.top_cells()
    assert len(top_cells) == 1
    cell = top_cells[0]
    core_layer = layout.layer(*model["core_layer_gds_pair"])
    etch_layer = layout.layer(*model["etch_layer_gds_pair"])
    assert cell.shapes(core_layer).size() == 1
    assert cell.shapes(etch_layer).size() == 30

    core_region = kdb.Region(cell.shapes(core_layer)).merged()
    etch_region = kdb.Region(cell.shapes(etch_layer)).merged()
    overlap = (core_region & etch_region).merged()
    nitride_remaining = (core_region - etch_region).merged()
    assert overlap.count() == 30
    assert nitride_remaining.count() == 31

    dbu = float(layout.dbu)
    overlap_area_um2 = overlap.area() * dbu * dbu
    expected_overlap_um2 = 30 * 0.266 * 5.5
    assert abs(overlap_area_um2 - expected_overlap_um2) < 1e-6

    remaining_area_um2 = nitride_remaining.area() * dbu * dbu
    source_core_area_um2 = 200.0 * (0.36 + 5.5) / 2.0 + (228.420 - 200.0) * 5.5
    assert abs(remaining_area_um2 - (source_core_area_um2 - expected_overlap_um2)) < 1e-5


def verify_invalid_geometry_is_rejected(config: dict, register: dict) -> None:
    bad_core = json.loads(json.dumps(config))
    bad_core["geometry"]["waveguide_input_width_um"] = 0.34
    try:
        derive_geometry(bad_core, register)
    except GeometryInputError as exc:
        assert "conditional long-feature width" in str(exc)
    else:
        raise AssertionError("A sub-threshold 203/0 taper neck was accepted.")

    bad_trench = json.loads(json.dumps(config))
    bad_trench["geometry"]["fill_factor"] = 0.39
    try:
        derive_geometry(bad_trench, register)
    except GeometryInputError as exc:
        assert "absolute minimum width" in str(exc)
    else:
        raise AssertionError("A sub-minimum 204/0 trench was accepted.")

    bad_gap = json.loads(json.dumps(config))
    bad_gap["geometry"]["fill_factor"] = 0.61
    try:
        derive_geometry(bad_gap, register)
    except GeometryInputError as exc:
        assert "absolute minimum gap" in str(exc)
    else:
        raise AssertionError("A sub-minimum 204/0 gap was accepted.")


def main() -> int:
    config, register = load_inputs(DEFAULT_CONFIG, DEFAULT_REGISTER)
    model = derive_geometry(config, register)
    assert model["n_periods"] == 30
    assert model["core_layer_gds_pair"] == (203, 0)
    assert model["etch_layer_gds_pair"] == (204, 0)
    assert model["tooth_width_snapped_um"] == 0.266
    assert model["trench_gap_min_um"] == 0.238
    assert model["fiber_port_center_x_um"] == 210.979
    assert model["slab_end_x_um"] == 228.420
    assert model["rule_screen"]["status"] == "SOURCE_NUMERIC_RULE_SCREEN_PASS"
    assert abs(model["rule_screen"]["203_conditional_width_margin_um"] - 0.01) < 1e-12
    assert model["rule_screen"]["204_conditional_long_limits_applicable"] is False

    with tempfile.TemporaryDirectory(prefix="sin200-combined-layer-") as tmp:
        output_dir = Path(tmp)
        manifest = generate(DEFAULT_CONFIG, DEFAULT_REGISTER, output_dir)
        gds_path = Path(manifest["gds_file"])
        assert gds_path.exists()
        on_disk_manifest = json.loads(
            (output_dir / "TRIFLECT_SIN200_N638_COMBINED_LAYER_REFERENCE_COMPONENT_TEST_MANIFEST.json")
            .read_text(encoding="utf-8")
        )
        assert on_disk_manifest["source_layer_coexistence"]["both_layers_present_in_same_cell"] is True
        assert on_disk_manifest["release_boundary"]["field_polarity_confirmed"] is False
        assert on_disk_manifest["release_boundary"]["fabrication_authorized"] is False
        assert on_disk_manifest["release_boundary"]["not_for_fabrication"] is True
        verify_gdstk(gds_path, model)
        verify_klayout_and_layer_stack(gds_path, model)

    verify_invalid_geometry_is_rejected(config, register)

    print("PASS: one GDS cell contains 203/0 NITRIDE core/taper/slab and 30 204/0 NITRIDE_ETCH trenches.")
    print("PASS: snapped 638 nm reference geometry, pitch, trench width, gap, span and overhang are verified.")
    print("PASS: KLayout confirms NITRIDE minus NITRIDE_ETCH Boolean semantics and 31 remaining nitride regions.")
    print("PASS: below-threshold core width, trench width and trench gap inputs are rejected.")
    print("PASS: field polarity, process selection, proprietary DRC, optical validation and fabrication remain unapproved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

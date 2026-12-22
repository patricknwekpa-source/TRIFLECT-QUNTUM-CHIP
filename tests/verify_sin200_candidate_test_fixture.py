#!/usr/bin/env python3
"""Verify test-only SiN200 GDS variants, independent rule screening and fail cases."""
from __future__ import annotations

import json
import tempfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import gdstk
import klayout.db as kdb

from gds.generate_sin200_candidate_test_fixture import (
    build_fixture,
    evaluate_fixture,
    generate_positive_variants,
    load_register,
    source_layer_and_rule,
)

REGISTER = ROOT / "config" / "process_pdk_candidate_register_v0_1.json"
DEFAULT_FIXTURE_DIR = ROOT / "build" / "gds" / "sin200_candidate_test_only"


def verify_klayout_readback(path: Path, variant: str, register: dict) -> None:
    process_layer, _ = source_layer_and_rule(register, variant)
    track = next(x for x in register["process_tracks"] if x["id"] == "SIN_ROUTING")
    floorplan_item = next(
        x for x in track["published_process_data"]["published_key_gds_layers"]
        if x["name"] == "Floorplan"
    )
    layout = kdb.Layout()
    layout.read(str(path))
    assert abs(float(layout.dbu) - 0.001) < 1e-12
    top_cells = layout.top_cells()
    assert len(top_cells) == 1
    cell = top_cells[0]
    selected = layout.layer(*process_layer)
    alternate = layout.layer(204 if process_layer[0] == 203 else 203, 0)
    floorplan = layout.layer(int(floorplan_item["gds_layer"]), int(floorplan_item["datatype"]))
    assert cell.shapes(selected).size() == 2
    assert cell.shapes(alternate).size() == 0
    assert cell.shapes(floorplan).size() == 1
    floorplan_shape = next(iter(cell.shapes(floorplan)))
    bbox = floorplan_shape.bbox()
    assert abs(bbox.width() * layout.dbu - 11470.0) < 1e-9
    assert abs(bbox.height() * layout.dbu - 15450.0) < 1e-9


def verify_negative_cases(tmp: Path, register: dict, variant: str) -> None:
    _, rule = source_layer_and_rule(register, variant)
    width_good = float(rule["long_feature_width_um"]) + 0.010
    gap_good = float(rule["long_feature_gap_um"]) + 0.010
    min_width = float(rule["minimum_width_um"])
    min_gap = float(rule["minimum_gap_um"])

    cases = [
        ("conditional-width", width_good - 0.020, gap_good, "CONDITIONAL_LONG_FEATURE_WIDTH"),
        ("conditional-gap", width_good, gap_good - 0.020, "CONDITIONAL_LONG_FEATURE_GAP"),
        ("absolute-width", min_width - 0.010, gap_good, "ABSOLUTE_MINIMUM_FEATURE_WIDTH"),
        ("absolute-gap", width_good, min_gap - 0.010, "ABSOLUTE_MINIMUM_GAP"),
    ]
    for name, width, gap, expected in cases:
        candidate = tmp / f"{variant}_{name}.gds"
        build_fixture(candidate, register, variant, width_um=width, gap_um=gap)
        report = evaluate_fixture(candidate, register, variant)
        assert expected in report["violations"], (variant, name, report)


def main() -> int:
    register = load_register(REGISTER)
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture-dir", type=Path, default=DEFAULT_FIXTURE_DIR)
    args = parser.parse_args()

    manifest = generate_positive_variants(args.fixture_dir, register)
    manifest_path = args.fixture_dir / "TRIFLECT_SIN200_CANDIDATE_TEST_MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    for variant in ("LF", "DF"):
        file_path = args.fixture_dir / f"TRIFLECT_SIN200_{variant}_SOURCE_RULE_TEST_ONLY_NOT_FOR_FABRICATION.gds"
        raw = gdstk.read_gds(file_path)
        assert len(raw.cells) == 1
        result = evaluate_fixture(file_path, register, variant)
        assert result["status"] == "SOURCE_RULE_GEOMETRY_PASS"
        assert result["violations"] == []
        assert result["long_feature_condition_met"] is True
        assert result["minimum_edge_to_edge_gap_um"] > 0
        assert result["official_proprietary_drc_executed"] is False
        assert result["foundry_signoff"] is False
        verify_klayout_readback(file_path, variant, register)
        with tempfile.TemporaryDirectory(prefix=f"sin200-{variant.lower()}-negative-") as temp:
            verify_negative_cases(Path(temp), register, variant)

    assert manifest["field_convention_confirmed"] is False
    assert manifest["per_layer_isolation_fixtures"] is True
    assert manifest["process_layer_coexistence_supported_by_published_component_examples"] is True
    assert manifest["no_claim_of_process_level_exclusivity"] is True
    assert manifest["process_layer_coexistence_reference"] == "https://gdsfactory.github.io/cspdk/cells_sin200/"
    assert "lf_df_variants_are_mutually_exclusive_test_cases" not in manifest
    assert manifest["release_boundary"]["process_selected"] is False
    assert manifest["release_boundary"]["physical_mask_generation_authorized"] is False
    assert manifest["release_boundary"]["fabrication_authorized"] is False
    assert manifest["release_boundary"]["not_for_fabrication"] is True
    assert "GDS_100_labels" in manifest["omitted_layers"]

    print("PASS: separate LF and DF test-only GDS files are written and independently read by gdstk/KLayout.")
    print("PASS: both alternatives meet the published source width/gap thresholds on this synthetic rectangle fixture.")
    print("PASS: conditional and absolute width/gap negative cases are rejected for both alternatives.")
    print("PASS: no combined LF/DF mask, production mapping, proprietary DRC execution or fabrication release is claimed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

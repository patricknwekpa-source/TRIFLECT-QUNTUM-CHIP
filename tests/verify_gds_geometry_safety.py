#!/usr/bin/env python3
"""Regression tests for geometry validation in the legacy GDS generators."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gds.generate_nanobeam_pattern import validate_parameters as validate_nanobeam
from gds.generate_sin_photonic_test_layout import (
    minimum_bezier_radius,
    validate_layout_inputs as validate_sin_layout,
)


def nanobeam_fixture() -> dict:
    return {
        "beam_width_nm": 300,
        "beam_length_nm": 5000,
        "membrane_thickness_nm": 180,
        "lattice_period_nm": 200,
        "hole_radius_nm": 40,
        "hole_count_each_side": 3,
        "hole_shape": "circular",
        "period_scale_factors": [1.0, 1.0, 1.0],
        "geometry_reviewed": True,
    }


def sin_fixture() -> dict:
    return {
        "process_or_pdk": "SYNTHETIC_CI_FIXTURE_ONLY",
        "geometry": {
            "waveguide_width_nm": 500,
            "bend_radius_um": 5,
            "straight_length_um": 100,
            "sbend_offset_um": 20,
            "mmi_length_um": 20,
            "mmi_width_um": 10,
            "port_separation_um": 2,
        },
        "layer_map": {"waveguide_layer": 1, "annotation_layer": 100},
    }


def main() -> int:
    valid = validate_nanobeam(nanobeam_fixture())
    assert len(valid["positions_nm"]) == 6
    assert valid["minimum_edge_to_edge_hole_gap_nm"] > 0

    overlap = nanobeam_fixture()
    overlap["lattice_period_nm"] = 70
    try:
        validate_nanobeam(overlap)
    except ValueError as exc:
        assert "overlap or touch" in str(exc)
    else:
        raise AssertionError("Overlapping scaled nanobeam holes were not rejected.")

    nonfinite = nanobeam_fixture()
    nonfinite["beam_width_nm"] = float("nan")
    try:
        validate_nanobeam(nonfinite)
    except ValueError as exc:
        assert "finite" in str(exc)
    else:
        raise AssertionError("Non-finite nanobeam input was not rejected.")

    valid_sin = validate_sin_layout(sin_fixture())
    assert valid_sin["computed_minimum_radius_um"] >= valid_sin["bend_radius_um"] * 1.01
    p0, p1, p2, p3 = [tuple(point) for point in valid_sin["bezier_control_points"]]
    assert minimum_bezier_radius(p0, p1, p2, p3) == valid_sin["computed_minimum_radius_um"]

    too_tight = sin_fixture()
    too_tight["geometry"]["bend_radius_um"] = 100
    try:
        validate_sin_layout(too_tight)
    except ValueError as exc:
        assert "minimum local radius" in str(exc)
    else:
        raise AssertionError("S-bend below requested minimum radius was not rejected.")

    nonfinite_sin = sin_fixture()
    nonfinite_sin["geometry"]["sbend_offset_um"] = float("inf")
    try:
        validate_sin_layout(nonfinite_sin)
    except ValueError as exc:
        assert "finite" in str(exc)
    else:
        raise AssertionError("Non-finite S-bend input was not rejected.")

    print("PASS: actual scaled hole spacing, non-finite inputs and S-bend curvature are validated.")
    print("PASS: process strings in synthetic fixtures are labels, not verified PDK identities.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

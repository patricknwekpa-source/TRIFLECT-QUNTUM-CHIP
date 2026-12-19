#!/usr/bin/env python3
"""Verify nominal v0.2 inputs without performing physical FDTD."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate_nominal_integration_design import validate as validate_nominal
from simulations.diamond_sin_transfer_3d import (
    TransferInputError,
    build_geometry,
    validate_inputs as validate_transfer,
)


def main() -> int:
    errors = validate_nominal()
    if errors:
        raise AssertionError("Nominal design validator errors: " + "; ".join(errors))

    nominal_path = ROOT / "config" / "diamond_sin_transfer_nominal_v0_2.json"
    nominal = json.loads(nominal_path.read_text(encoding="utf-8"))
    try:
        validate_transfer(nominal)
    except TransferInputError:
        pass
    else:
        raise AssertionError("Transfer solver accepted an unauthorized nominal input.")

    # A test-only synthetic review record unlocks input validation, not an FDTD run.
    fixture = copy.deepcopy(nominal)
    fixture["status"] = "REVIEWED_TRANSFER_FDTD_INPUT"
    fixture["model_authorized"] = True
    fixture["review"] = {
        "geometry_reviewed": True,
        "materials_reviewed": True,
        "alignment_reviewed": True,
        "numerical_setup_reviewed": True,
        "background_stack_reviewed": True,
        "reviewer_role": "automated-unit-test-only",
        "review_date": "2099-01-01",
        "review_record": "synthetic test fixture; not an engineering review",
    }
    validate_transfer(fixture)
    alignment = fixture["geometry_um"]["alignment_cases"][7]  # centred, zero-gap case
    geometry, _, _, _, _ = build_geometry(fixture, alignment, 30.0)
    expected_shapes = (
        len(fixture["geometry_um"]["background_regions"]) + 2
        + len(fixture["geometry_um"]["taper_sections"])
    )
    if len(geometry) != expected_shapes:
        raise AssertionError("Meep builder did not preserve background, access and taper shapes.")

    # Direct-contact surfaces are coincident, not inverted.
    gap = (
        float(fixture["geometry_um"]["vertical_surface_gap_nm"])
        + float(alignment["vertical_gap_offset_nm"])
    ) * 1e-3
    diamond_z = gap/2 + fixture["geometry_um"]["diamond_height_um"]/2
    sin_z = -gap/2 - fixture["geometry_um"]["sin_height_um"]/2
    if abs((diamond_z - fixture["geometry_um"]["diamond_height_um"]/2)
           - (sin_z + fixture["geometry_um"]["sin_height_um"]/2)) > 1e-12:
        raise AssertionError("Zero-gap interface surfaces should meet at z=0.")

    negative_gap = copy.deepcopy(fixture)
    negative_gap["geometry_um"]["vertical_surface_gap_nm"] = -1
    try:
        validate_transfer(negative_gap)
    except TransferInputError:
        pass
    else:
        raise AssertionError("Negative physical gap must be rejected.")

    bad_air = copy.deepcopy(fixture)
    bad_air["materials"]["background_n_real"] = 0.99
    try:
        validate_transfer(bad_air)
    except TransferInputError:
        pass
    else:
        raise AssertionError("Background index below air must be rejected.")

    print("PASS: nominal v0.2 remains unauthorized by default")
    print("PASS: test-only review validates explicit taper sections, 0 nm contact and n=1 air")
    print("PASS: Meep geometry builder constructs the nominal stack without running FDTD")
    print("PASS: negative gap and nonphysical background index remain rejected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

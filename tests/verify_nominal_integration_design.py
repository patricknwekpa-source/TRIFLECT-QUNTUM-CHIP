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
    make_meep_medium,
    validate_lorentzian_material_model,
)
from simulations.diamond_nanobeam_cavity_3d import (
    CavityInputError,
    make_geometry as make_cavity_geometry,
    validate_inputs as validate_cavity,
)


def main() -> int:
    errors = validate_nominal()
    if errors:
        raise AssertionError("Nominal design validator errors: " + "; ".join(errors))

    cavity_path = ROOT / "config" / "diamond_cavity_nominal_v0_2.json"
    cavity = json.loads(cavity_path.read_text(encoding="utf-8"))
    cavity_shapes, _ = make_cavity_geometry(cavity)
    expected_cavity_shapes = (
        len(cavity["geometry_um"]["additional_blocks"])
        + len(cavity["geometry_um"]["beam_segments"])
        + len(cavity["geometry_um"]["hole_centres_x_um"])
    )
    if len(cavity_shapes) != expected_cavity_shapes:
        raise AssertionError("Cavity geometry builder omitted support solids, beam taper segments or etched holes.")
    # The nominal cavity must still reject a simulation until an independently
    # reviewed input package is supplied.
    try:
        validate_cavity(cavity, float(cavity["wavelength_nm"]))
    except CavityInputError:
        pass
    else:
        raise AssertionError("Cavity solver accepted the unauthorized nominal v0.2 config.")
    reviewed_cavity = copy.deepcopy(cavity)
    reviewed_cavity["status"] = "REVIEWED_CAVITY_FDTD_INPUT"
    reviewed_cavity["model_authorized"] = True
    reviewed_cavity["review"] = {
        "geometry_reviewed": True,
        "materials_reviewed": True,
        "boundary_conditions_reviewed": True,
        "reviewer_role": "automated-unit-test-only",
        "review_date": "2099-01-01",
        "review_record": "synthetic test fixture; not a real engineering review",
    }
    validate_cavity(reviewed_cavity, float(cavity["wavelength_nm"]))
    missing_support = copy.deepcopy(reviewed_cavity)
    missing_support["geometry_um"]["additional_blocks"] = []
    try:
        validate_cavity(missing_support, float(cavity["wavelength_nm"]))
    except CavityInputError:
        pass
    else:
        raise AssertionError("Non-suspended cavity accepted missing support geometry.")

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
    alignment = fixture["geometry_um"]["alignment_cases"][6]  # centred, zero-gap case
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

    synthetic_fit = {
        "model": "meep_lorentzian",
        "epsilon_inf": 2.0,
        "valid_wavelength_range_nm": [610, 630],
        "temperature_K": 3.0,
        "source_dataset_id": "synthetic-unit-test-fit-only",
        "fit_method": "synthetic Lorentz pole for API validation only",
        "poles": [{"frequency_per_um": 3.0, "gamma_per_um": 0.02, "sigma": 0.01}],
    }
    validate_lorentzian_material_model(synthetic_fit, [617, 619, 621], "synthetic", 3.0)
    dispersion_medium = make_meep_medium(1.91, synthetic_fit)
    if dispersion_medium is None:
        raise AssertionError("Meep Lorentzian medium builder returned no medium.")
    dispersive_fixture = copy.deepcopy(fixture)
    dispersive_fixture["materials"]["dispersion_models"] = {
        "diamond": synthetic_fit,
        "sin": {
            **synthetic_fit,
            "epsilon_inf": 2.2,
            "source_dataset_id": "synthetic-sin-unit-test-only",
        },
    }
    validate_transfer(dispersive_fixture)
    dispersive_geometry, _, _, _, _ = build_geometry(
        dispersive_fixture, dispersive_fixture["geometry_um"]["alignment_cases"][6], 30.0
    )
    if len(dispersive_geometry) != expected_shapes:
        raise AssertionError("Dispersive material models changed the transfer geometry shape count.")

    bad_temperature = copy.deepcopy(synthetic_fit)
    try:
        validate_lorentzian_material_model(bad_temperature, [619], "synthetic", 4.0)
    except TransferInputError:
        pass
    else:
        raise AssertionError("Dispersion fit at 3 K was accepted for a 4 K run.")
    bad_range = copy.deepcopy(synthetic_fit)
    bad_range["valid_wavelength_range_nm"] = [620, 630]
    try:
        validate_lorentzian_material_model(bad_range, [617, 619, 621], "synthetic", 3.0)
    except TransferInputError:
        pass
    else:
        raise AssertionError("Dispersion fit outside its wavelength range was accepted.")

    print("PASS: nominal v0.2 remains unauthorized by default")
    print("PASS: test-only review validates explicit taper sections, 0 nm contact and n=1 air")
    print("PASS: Meep geometry builder constructs the nominal stack without running FDTD")
    print("PASS: provenance-gated Lorentz dispersion input and Meep material construction")
    print("PASS: negative gap and nonphysical background index remain rejected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Verify published reference geometry imports without authorizing physical FDTD runs."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The script is executed as a file from tests/, so explicitly expose the repo
# root for the namespace-package imports used by the solver modules.
sys.path.insert(0, str(ROOT))

from simulations.diamond_nanobeam_cavity_3d import CavityInputError, make_geometry, validate_inputs as validate_cavity
from simulations.diamond_sin_transfer_3d import (
    TransferInputError,
    build_geometry as build_transfer_geometry,
    validate_inputs as validate_transfer,
)


def run_geometry_preview(script: str, config: str) -> dict:
    # Meep's MPI runtime may redirect or decorate child-process stdout. Read the
    # report file written by the real CLI instead of assuming stdout is JSON.
    with tempfile.TemporaryDirectory(prefix="triflect-geometry-preview-") as temp_dir:
        output_path = Path(temp_dir) / "preview.json"
        result = subprocess.run(
            [
                sys.executable, script, "--config", config,
                "--geometry-only", "--output", str(output_path),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"{script} geometry-only preview failed.\n"
                f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
            )
        if not output_path.is_file():
            raise RuntimeError(
                f"{script} did not write its geometry-only JSON report.\n"
                f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
            )
        report = json.loads(output_path.read_text(encoding="utf-8"))
    if report.get("simulation_executed") is not False:
        raise AssertionError(f"{script} geometry preview must not run FDTD.")
    if report.get("solver_authorized") is not False or report.get("fabrication_authorized") is not False:
        raise AssertionError(f"{script} reference geometry must remain unauthorized.")
    return report


def cavity_checks() -> None:
    config_path = "config/diamond_cavity_reference_geometry.json"
    preview = run_geometry_preview(
        "simulations/diamond_nanobeam_cavity_3d.py", config_path
    )
    if preview["source_id"] != "CODREANU_PRX_2026":
        raise AssertionError("Cavity preview source ID mismatch.")
    if len(preview["variants"]) != 6:
        raise AssertionError("Expected six weak-mirror cavity variants.")

    for variant in preview["variants"]:
        weak = variant["weak_mirror_cells"]
        centres = variant["hole_centres_x_um"]
        radii = variant["hole_radii_um"]
        if len(centres) != len(radii) or len(centres) != 34 + weak:
            raise AssertionError("Cavity hole count does not match 14 defect + 13 strong + weak + 7 taper cells.")
        paired = sorted(zip(centres, radii))
        if any(paired[i + 1][0] <= paired[i][0] for i in range(len(paired) - 1)):
            raise AssertionError("Cavity hole centres must be strictly ordered.")
        clearances = [
            paired[i + 1][0] - paired[i][0] - paired[i + 1][1] - paired[i][1]
            for i in range(len(paired) - 1)
        ]
        if min(clearances) <= 0:
            raise AssertionError("Cavity reference holes overlap.")
        if abs(min(radii) - 0.025) > 1e-9 or abs(max(radii) - 0.071) > 1e-9:
            raise AssertionError("Cavity taper radius range should span 71 nm to 25 nm.")
        if variant["taper_radius_interpolation"] is None:
            raise AssertionError("Taper interpolation assumption must be labelled.")

    # Construct Meep geometry only. The dimensions below are a test harness, not
    # a candidate device package and are never passed to Simulation.run().
    import json as _json
    ref_cfg = _json.loads((ROOT / config_path).read_text(encoding="utf-8"))
    variant = ref_cfg["reference_geometry"]["variants"][2]
    geometry_cfg = {
        "geometry_um": {
            "beam_width_um": 0.275,
            "beam_thickness_um": 0.230,
            "beam_length_um": 10.0,
            "hole_centres_x_um": variant["hole_centres_x_um"],
            "hole_radii_um": variant["hole_radii_um"],
        },
        "materials": {"diamond_n_real": 2.4, "background_n_real": 1.45},
    }
    geometry, _ = make_geometry(geometry_cfg)
    if len(geometry) != variant["hole_count"] + 1:
        raise AssertionError("Meep cavity geometry did not preserve the explicit hole list.")

    # The geometry reference cannot be run as a physical cavity configuration.
    blocked = {
        "status": "REVIEWED_CAVITY_FDTD_INPUT",
        "model_authorized": False,
    }
    try:
        validate_cavity(blocked, 619.0)
    except (CavityInputError, KeyError, TypeError, ValueError):
        pass
    else:
        raise AssertionError("Cavity solver accepted an unauthorized reference preset.")


def transfer_fixture() -> dict:
    return {
        "status": "REVIEWED_TRANSFER_FDTD_INPUT",
        "model_authorized": True,
        "background_stack_model": "homogeneous_lossless",
        "review": {
            "geometry_reviewed": True,
            "materials_reviewed": True,
            "alignment_reviewed": True,
            "numerical_setup_reviewed": True,
            "background_stack_reviewed": True,
            "reviewer_role": "software-test-fixture-only",
            "review_date": "2099-01-01",
            "review_record": "synthetic unit-test fixture; not a real review",
        },
        "geometry_um": {
            "coupler_length_um": 10.0,
            "access_length_um": 2.0,
            "diamond_width_start_um": 0.260,
            "diamond_width_end_um": 0.050,
            "diamond_height_um": 0.201,
            "sin_width_start_um": 1.000,
            "sin_width_end_um": 0.010,
            "sin_height_um": 0.100,
            "vertical_surface_gap_nm": 30.0,
            "mode_span_y_um": 2.0,
            "mode_span_z_um": 2.0,
            "alignment_cases": [{"lateral_offset_nm": 0.0, "vertical_gap_offset_nm": 0.0}],
            "taper_sections": [
                {
                    "material": "diamond",
                    "x_start_um": -5.0,
                    "x_end_um": 5.0,
                    "width_start_um": 0.260,
                    "width_end_um": 0.050,
                    "height_um": 0.201,
                },
                {
                    "material": "sin",
                    "x_start_um": -5.0,
                    "x_end_um": 5.0,
                    "width_start_um": 1.000,
                    "width_end_um": 0.010,
                    "height_um": 0.100,
                },
            ],
        },
        "materials": {
            "diamond_n_real": 2.4,
            "diamond_k_imag": 0.0,
            "sin_n_real": 2.0,
            "sin_k_imag": 0.0,
            "background_n_real": 1.45,
            "background_k_imag": 0.0,
            "diamond_source_or_sample_id": "unit-test-only",
            "sin_film_process_and_sample_id": "unit-test-only",
            "background_source_or_sample_id": "unit-test-only",
        },
        "simulation": {
            "resolution_cases": [
                {"resolution_pixels_per_um": 20, "pml_thickness_um": 1.0, "padding_um": [1, 1, 1]},
                {"resolution_pixels_per_um": 30, "pml_thickness_um": 1.2, "padding_um": [1.2, 1.2, 1.2]},
            ],
            "fractional_source_bandwidth": 0.01,
            "run_time_after_sources": 10.0,
            "power_balance_tolerance": 0.05,
        },
    }


def transfer_checks() -> None:
    config_path = "config/diamond_sin_reference_geometry.json"
    preview = run_geometry_preview(
        "simulations/diamond_sin_transfer_3d.py", config_path
    )
    if preview["source_id"] != "CHEN_OPTICA_QUANTUM_2024":
        raise AssertionError("Transfer preview source ID mismatch.")
    if preview["reference_dimensions"]["diamond_taper"]["length_um"] != 9:
        raise AssertionError("Published diamond taper length mismatch.")
    if preview["reference_dimensions"]["sin_taper"]["length_um"] != 4:
        raise AssertionError("Published SiN taper length mismatch.")
    if preview["overlap_length_um_approx"] != 21:
        raise AssertionError("Published overlap length mismatch.")
    if any(section["placement_reviewed"] for section in preview["taper_sections"]):
        raise AssertionError("Unknown taper x positions must remain unassigned.")
    if preview["unresolved_stack_and_port_inputs"]["vertical_surface_gap_nm"] is not None:
        raise AssertionError("Unknown diamond/SiN vertical gap must remain null.")

    fixture = transfer_fixture()
    validate_transfer(fixture)
    geometry, _, _, _, _ = build_transfer_geometry(
        fixture,
        fixture["geometry_um"]["alignment_cases"][0],
        20.0,
    )
    if len(geometry) != 4:
        raise AssertionError("Explicit taper-section builder should create two access blocks and two taper prisms.")

    # Explicit background-region stack blocks are passed to both the reference
    # and coupler geometries, and expand the simulation domain to include them.
    stacked = transfer_fixture()
    stacked["background_stack_model"] = "explicit_regions"
    stacked["geometry_um"]["background_regions"] = [
        {
            "label": "unit-test oxide substrate layer",
            "center_xyz_um": [0.0, 0.0, -0.65],
            "size_xyz_um": [10.0, 6.0, 1.0],
            "n_real": 1.45,
            "k_imag": 0.0,
            "source_or_sample_id": "unit-test-only",
        }
    ]
    validate_transfer(stacked)
    stacked_geometry, _, _, _, _ = build_transfer_geometry(
        stacked,
        stacked["geometry_um"]["alignment_cases"][0],
        20.0,
    )
    if len(stacked_geometry) != 5:
        raise AssertionError("Explicit stack geometry should add one background block before the four waveguide shapes.")

    missing_stack_review = transfer_fixture()
    missing_stack_review["review"]["background_stack_reviewed"] = False
    try:
        validate_transfer(missing_stack_review)
    except TransferInputError:
        pass
    else:
        raise AssertionError("Transfer solver accepted an unreviewed background-stack model.")

    # A nominal mathematical zero-width tip is acceptable in a paper reference
    # preview, but it is not a finite physical waveguide and must fail FDTD input validation.
    zero_tip = transfer_fixture()
    zero_tip["geometry_um"]["taper_sections"][1]["width_end_um"] = 0.0
    try:
        validate_transfer(zero_tip)
    except TransferInputError:
        pass
    else:
        raise AssertionError("Physical transfer solver accepted a zero-width SiN tip.")

    unauthorized = transfer_fixture()
    unauthorized["model_authorized"] = False
    try:
        validate_transfer(unauthorized)
    except TransferInputError:
        pass
    else:
        raise AssertionError("Transfer solver accepted an unauthorized reference preset.")


def main() -> int:
    cavity_checks()
    transfer_checks()
    print("PASS: SnV cavity explicit hole arrays and six mirror variants")
    print("PASS: diamond/SiN explicit taper-section geometry builder")
    print("PASS: geometry-only presets do not run FDTD or authorize device claims")
    print("PASS: missing stack, port, gap and emitter inputs remain blocked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Synthetic tests for the as-built stack validator; not a measured chip record."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate_asbuilt_3d_stack import AsBuiltStackError, validate


def fixture() -> dict:
    material = {
        "n_real": 2.0, "k_imag": 0.0, "n_standard_uncertainty": 0.01,
        "k_standard_uncertainty": 0.001, "wavelength_nm": 619.0,
        "measurement_temperature_K": 3.0, "source_dataset_id": "SYNTHETIC-OPTICAL-DATA"
    }
    return {
        "schema_version": "TRIFLECT_ASBUILT_3D_STACK_V0_1",
        "status": "REVIEWED_ASBUILT_DEVICE_STACK",
        "model_authorized": True, "fabrication_authorized": False,
        "sample_identity": {"sample_id": "SYNTHETIC-SAMPLE", "wafer_id": "W1",
                            "chip_id": "C1", "fabrication_run_id": "R1",
                            "process_revision": "SYNTHETIC-REV"},
        "coordinate_frame": "DEVICE_XYZ_RIGHT_HANDED",
        "operating_point": {"wavelength_nm": 619.0, "temperature_K": 3.0},
        "materials": {"m": material},
        "regions": [
            {"region_id": "substrate", "role": "substrate", "material_id": "m",
             "center_xyz_um": [0,0,-3], "size_xyz_um": [10,10,2], "source_dataset_id": "SYNTHETIC-GEOMETRY"},
            {"region_id": "box", "role": "buried_oxide", "material_id": "m",
             "center_xyz_um": [0,0,-1.5], "size_xyz_um": [10,10,1], "source_dataset_id": "SYNTHETIC-GEOMETRY"},
            {"region_id": "sin", "role": "sin_waveguide", "material_id": "m",
             "center_xyz_um": [0,0,-0.5], "size_xyz_um": [10,1,0.2], "source_dataset_id": "SYNTHETIC-GEOMETRY"},
            {"region_id": "diamond", "role": "diamond_membrane", "material_id": "m",
             "center_xyz_um": [0,0,0.2], "size_xyz_um": [10,2,0.4], "source_dataset_id": "SYNTHETIC-GEOMETRY"},
            {"region_id": "aln", "role": "aln_actuator", "material_id": "m",
             "center_xyz_um": [0,0,0.6], "size_xyz_um": [5,2,0.2], "source_dataset_id": "SYNTHETIC-GEOMETRY"},
            {"region_id": "dbr", "role": "dbr_layer", "material_id": "m",
             "center_xyz_um": [0,0,1.0], "size_xyz_um": [5,2,0.4], "source_dataset_id": "SYNTHETIC-GEOMETRY"},
            {"region_id": "electrode", "role": "electrode", "material_id": "m",
             "center_xyz_um": [0,0,0.75], "size_xyz_um": [5,2,0.1], "source_dataset_id": "SYNTHETIC-GEOMETRY"}
        ],
        "geometry_features": {
            "nanobeam_holes": [
                {"center_xyz_um": [-1.0,0,0.2], "radius_y_um": 0.08, "radius_z_um": 0.06, "source_dataset_id": "SYNTHETIC-SEM"},
                {"center_xyz_um": [1.0,0,0.2], "radius_y_um": 0.08, "radius_z_um": 0.06, "source_dataset_id": "SYNTHETIC-SEM"}
            ],
            "diamond_taper_sections": [
                {"x_start_um": -5.0, "x_end_um": -1.0, "width_start_um": 0.3, "width_end_um": 0.1,
                 "thickness_um": 0.4, "center_y_um": 0, "center_z_um": 0.2, "source_dataset_id": "SYNTHETIC-SEM"}
            ],
            "sin_taper_sections": [
                {"x_start_um": -4.0, "x_end_um": 4.0, "width_start_um": 0.1, "width_end_um": 1.0,
                 "thickness_um": 0.2, "center_y_um": 0, "center_z_um": -0.5, "source_dataset_id": "SYNTHETIC-SEM"}
            ],
            "oxide_window": {"center_xyz_um": [0,0,-1.0], "size_xyz_um": [8,4,0.2],
                             "etch_depth_um": 0.2, "source_dataset_id": "SYNTHETIC-CROSS-SECTION"},
            "dbr_layer_sequence": [
                {"layer_id": "dbr_1", "material_id": "m", "thickness_nm": 100, "source_dataset_id": "SYNTHETIC-DBR"},
                {"layer_id": "dbr_2", "material_id": "m", "thickness_nm": 70, "source_dataset_id": "SYNTHETIC-DBR"}
            ]
        },
        "emitter": {"position_xyz_um": [0,0,0.2], "dipole_unit_vector_xyz": [0,0,1],
                    "source_dataset_id": "SYNTHETIC-EMITTER-MAP"},
        "port_planes": {"input_plane_x_um": -4, "output_plane_x_um": 4,
                        "calibration_dataset_id": "SYNTHETIC-PORT-CAL"},
        "review": {
            "geometry_reviewed": True, "material_data_reviewed": True,
            "sample_identity_reviewed": True, "reviewer_role": "synthetic unit test",
            "review_date": "2026-12-21", "review_record": "Synthetic input only."
        }
    }


def main() -> int:
    report = validate(fixture())
    assert report["status"] == "ASBUILT_3D_STACK_CONTRACT_VALIDATED_PENDING_SOLVER_CONVERGENCE"
    assert report["region_count"] == 7
    assert report["emitter_registered_inside_diamond_region"] is True
    assert report["fabrication_authorized"] is False

    overlapping = fixture()
    overlapping["regions"][2]["center_xyz_um"] = [0,0,0.25]
    try:
        validate(overlapping)
    except AsBuiltStackError:
        pass
    else:
        raise AssertionError("Unapproved positive-volume region overlap must be rejected.")

    missing_role = fixture()
    missing_role["regions"] = [r for r in missing_role["regions"] if r["role"] != "electrode"]
    try:
        validate(missing_role)
    except AsBuiltStackError:
        pass
    else:
        raise AssertionError("Missing required stack role must be rejected.")
    print("PASS: as-built 3-D stack identity, material operating point, region geometry and emitter registration checks.")
    print("Fixture is synthetic; the repository still contains no measured as-built TRIFLECT stack.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

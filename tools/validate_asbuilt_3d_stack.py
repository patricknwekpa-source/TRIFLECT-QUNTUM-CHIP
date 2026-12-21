#!/usr/bin/env python3
"""Validate traceable as-built 3-D TRIFLECT stack geometry and optical materials.

The input contract is deliberately fail-closed. Validation proves that the
submitted stack description is complete and internally consistent; it does
not prove that the source measurements are scientifically correct or authorize
fabrication.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "asbuilt_3d_stack_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "asbuilt_3d_stack" / "validation.json"
REQUIRED_ROLES = {
    "substrate", "buried_oxide", "sin_waveguide", "diamond_membrane",
    "aln_actuator", "dbr_layer", "electrode"
}


class AsBuiltStackError(ValueError):
    """Raised when as-built stack geometry or evidence is incomplete."""


def _required(mapping: dict[str, Any], fields: tuple[str, ...], label: str) -> None:
    for field in fields:
        if mapping.get(field) in (None, "", [], {}):
            raise AsBuiltStackError(f"{label}.{field} is required.")


def _finite_vector(value: Any, length: int, label: str) -> np.ndarray:
    arr = np.asarray(value, dtype=float)
    if arr.shape != (length,) or not np.all(np.isfinite(arr)):
        raise AsBuiltStackError(f"{label} must be a finite vector of length {length}.")
    return arr


def validate(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("schema_version") != "TRIFLECT_ASBUILT_3D_STACK_V0_1":
        raise AsBuiltStackError("Unsupported as-built stack schema_version.")
    if config.get("status") != "REVIEWED_ASBUILT_DEVICE_STACK":
        raise AsBuiltStackError("status must be REVIEWED_ASBUILT_DEVICE_STACK.")
    if config.get("model_authorized") is not True:
        raise AsBuiltStackError("model_authorized must be true only after independent review.")
    if config.get("fabrication_authorized") is not False:
        raise AsBuiltStackError("fabrication_authorized must remain false in this input-validation workflow.")
    if config.get("coordinate_frame") != "DEVICE_XYZ_RIGHT_HANDED":
        raise AsBuiltStackError("coordinate_frame must be DEVICE_XYZ_RIGHT_HANDED.")

    sample = config.get("sample_identity") or {}
    _required(sample, ("sample_id", "wafer_id", "chip_id", "fabrication_run_id", "process_revision"), "sample_identity")
    for value in sample.values():
        if isinstance(value, str) and value.strip().upper() in {"UNKNOWN", "TBD", "PLACEHOLDER", "ASSUMED", "NOMINAL"}:
            raise AsBuiltStackError("Sample identity fields cannot be placeholders or nominal assumptions.")
    operating = config.get("operating_point") or {}
    _required(operating, ("wavelength_nm", "temperature_K"), "operating_point")
    wavelength, temperature = float(operating["wavelength_nm"]), float(operating["temperature_K"])
    if not all(math.isfinite(v) and v > 0 for v in (wavelength, temperature)):
        raise AsBuiltStackError("Operating wavelength and temperature must be finite and positive.")

    materials = config.get("materials")
    if not isinstance(materials, dict) or not materials:
        raise AsBuiltStackError("materials must be a non-empty object.")
    for material_id, material in materials.items():
        if not isinstance(material, dict):
            raise AsBuiltStackError(f"materials.{material_id} must be an object.")
        _required(material, (
            "n_real", "k_imag", "n_standard_uncertainty", "k_standard_uncertainty",
            "wavelength_nm", "measurement_temperature_K", "source_dataset_id"
        ), f"materials.{material_id}")
        n, k = float(material["n_real"]), float(material["k_imag"])
        un, uk = float(material["n_standard_uncertainty"]), float(material["k_standard_uncertainty"])
        lam, temp = float(material["wavelength_nm"]), float(material["measurement_temperature_K"])
        if not all(math.isfinite(v) for v in (n, k, un, uk, lam, temp)):
            raise AsBuiltStackError(f"materials.{material_id} contains non-finite values.")
        if n <= 0 or k < 0 or un < 0 or uk < 0:
            raise AsBuiltStackError(f"materials.{material_id} has invalid n, k or uncertainty.")
        if not math.isclose(lam, wavelength, rel_tol=0, abs_tol=1e-9):
            raise AsBuiltStackError(f"materials.{material_id} optical data wavelength does not match operating_point.")
        if not math.isclose(temp, temperature, rel_tol=0, abs_tol=1e-6):
            raise AsBuiltStackError(f"materials.{material_id} optical data temperature does not match operating_point.")
        if not str(material["source_dataset_id"]).strip():
            raise AsBuiltStackError(f"materials.{material_id}.source_dataset_id is empty.")

    regions = config.get("regions")
    if not isinstance(regions, list) or not regions:
        raise AsBuiltStackError("regions must be a non-empty list of as-built solid regions.")
    ids: set[str] = set()
    roles: set[str] = set()
    boxes: dict[str, tuple[np.ndarray, np.ndarray, dict[str, Any]]] = {}
    for index, region in enumerate(regions):
        if not isinstance(region, dict):
            raise AsBuiltStackError(f"regions[{index}] must be an object.")
        _required(region, ("region_id", "role", "material_id", "center_xyz_um", "size_xyz_um", "source_dataset_id"), f"regions[{index}]")
        region_id = str(region["region_id"])
        if region_id in ids:
            raise AsBuiltStackError(f"Duplicate region_id: {region_id}")
        ids.add(region_id)
        roles.add(str(region["role"]))
        if region["material_id"] not in materials:
            raise AsBuiltStackError(f"regions[{index}] references unknown material_id.")
        center = _finite_vector(region["center_xyz_um"], 3, f"regions[{index}].center_xyz_um")
        size = _finite_vector(region["size_xyz_um"], 3, f"regions[{index}].size_xyz_um")
        if np.any(size <= 0):
            raise AsBuiltStackError(f"regions[{index}].size_xyz_um must be strictly positive.")
        if not str(region["source_dataset_id"]).strip():
            raise AsBuiltStackError(f"regions[{index}].source_dataset_id is empty.")
        boxes[region_id] = (center-size/2, center+size/2, region)
    missing_roles = sorted(REQUIRED_ROLES - roles)
    if missing_roles:
        raise AsBuiltStackError("Missing required as-built region roles: " + ", ".join(missing_roles))

    # Axis-aligned bounding boxes may overlap only if both records explicitly
    # describe the intentional shared/overlapping interface.
    ids_ordered = list(boxes)
    checked_pairs = 0
    for i, left_id in enumerate(ids_ordered):
        left_low, left_high, left_region = boxes[left_id]
        for right_id in ids_ordered[i+1:]:
            right_low, right_high, right_region = boxes[right_id]
            extent = np.minimum(left_high, right_high) - np.maximum(left_low, right_low)
            if np.all(extent > 1e-9):
                allowed_left = set(left_region.get("overlap_allowed_with") or [])
                allowed_right = set(right_region.get("overlap_allowed_with") or [])
                if right_id not in allowed_left or left_id not in allowed_right:
                    raise AsBuiltStackError(
                        f"Regions {left_id} and {right_id} overlap in positive volume; "
                        "explicit mutual overlap_allowed_with entries are required for a reviewed abstraction."
                    )
            checked_pairs += 1

    emitter = config.get("emitter") or {}
    _required(emitter, ("position_xyz_um", "dipole_unit_vector_xyz", "source_dataset_id"), "emitter")
    position = _finite_vector(emitter["position_xyz_um"], 3, "emitter.position_xyz_um")
    dipole = _finite_vector(emitter["dipole_unit_vector_xyz"], 3, "emitter.dipole_unit_vector_xyz")
    if not math.isclose(float(np.linalg.norm(dipole)), 1.0, rel_tol=0, abs_tol=1e-6):
        raise AsBuiltStackError("emitter.dipole_unit_vector_xyz must be a unit vector.")
    diamond_regions = [boxes[rid] for rid in ids_ordered if boxes[rid][2]["role"] == "diamond_membrane"]
    inside = any(np.all(position >= low-1e-9) and np.all(position <= high+1e-9)
                 for low, high, _ in diamond_regions)
    if not inside:
        raise AsBuiltStackError("Emitter position must lie within a measured diamond_membrane region.")

    ports = config.get("port_planes") or {}
    _required(ports, ("input_plane_x_um", "output_plane_x_um", "calibration_dataset_id"), "port_planes")
    input_x, output_x = float(ports["input_plane_x_um"]), float(ports["output_plane_x_um"])
    if not math.isfinite(input_x) or not math.isfinite(output_x) or output_x <= input_x:
        raise AsBuiltStackError("Port planes must be finite and output_plane_x_um must exceed input_plane_x_um.")
    review = config.get("review") or {}
    for field in ("geometry_reviewed", "material_data_reviewed", "sample_identity_reviewed"):
        if review.get(field) is not True:
            raise AsBuiltStackError(f"review.{field} must be true.")
    _required(review, ("reviewer_role", "review_date", "review_record"), "review")

    return {
        "status": "ASBUILT_3D_STACK_CONTRACT_VALIDATED_PENDING_SOLVER_CONVERGENCE",
        "sample_identity": sample,
        "operating_point": operating,
        "region_count": len(regions),
        "material_count": len(materials),
        "region_roles_present": sorted(roles),
        "overlap_pairs_checked": checked_pairs,
        "emitter_registered_inside_diamond_region": True,
        "port_planes_registered": True,
        "fabrication_authorized": False,
        "interpretation": "Input contract and geometric consistency validated; physical truth, optical solver accuracy and fabrication readiness are not established.",
        "limitations": [
            "Regions are axis-aligned bounding boxes; curved/tapered boundaries require reviewed meshes or higher-order geometry.",
            "Optical n,k values are checked for operating-point match but not refitted or independently verified.",
            "A qualified reviewer must validate source data, sample identity, coordinate registration and uncertainty.",
            "Passing this validator does not authorize physical FDTD, foundry submission or fabrication."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        report = validate(json.loads(raw.decode("utf-8")))
    except (AsBuiltStackError, KeyError, TypeError, ValueError, OSError) as exc:
        if args.expect_blocked:
            print(json.dumps({"status": "PASS_FAIL_CLOSED_ASBUILT_STACK_TEMPLATE",
                              "configuration_sha256": digest, "validation_executed": False,
                              "reason": str(exc)}, indent=2))
            return 0
        print(json.dumps({"status": "BLOCKED_INCOMPLETE_ASBUILT_STACK",
                          "configuration_sha256": digest, "reason": str(exc)}, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected as-built stack template to remain blocked.")
    report["configuration_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

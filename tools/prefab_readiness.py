#!/usr/bin/env python3
"""Generate an evidence-aware pre-fabrication readiness report.

This tool audits declared inputs and evidence references. It does not run device
physics, validate external measurements, execute foundry DRC/LVS, or authorize
fabrication. Missing data is BLOCKED, never silently defaulted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "prefabrication_device_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "prefabrication_readiness" / "report.json"


def present(value: Any) -> bool:
    return value is not None and value != "" and value != [] and value != {}


def file_record(root: Path, value: Any) -> tuple[bool, str]:
    if not present(value):
        return False, "No evidence path supplied."
    path = (root / str(value)).resolve()
    if not path.is_relative_to(root.resolve()):
        return False, "Evidence path escapes repository root."
    if not path.is_file():
        return False, f"Evidence file not found: {value}"
    return True, f"File exists: {value}"


def check(config: dict[str, Any], root: Path) -> dict[str, Any]:
    geometry = config.get("geometry") or {}
    nanobeam = geometry.get("nanobeam") or {}
    transfer = geometry.get("transfer") or {}
    actuator = geometry.get("aln_actuator") or {}
    snv = config.get("snv") or {}
    materials = config.get("materials") or {}
    aln = config.get("aln") or {}
    foundry = config.get("foundry") or {}
    review = config.get("review") or {}

    drawing_ok, drawing_msg = file_record(root, geometry.get("source_drawing_path"))
    protocol_ok, protocol_msg = file_record(root, snv.get("protocol_config_path"))
    char_ok, char_msg = file_record(root, snv.get("characterization_record_path"))
    material_ok, material_msg = file_record(root, materials.get("device_specific_measurements_path"))
    aln_ok, aln_msg = file_record(root, aln.get("tensor_config_path"))

    geometry_fields = ["period_nm", "hole_radius_nm", "beam_width_nm", "beam_height_nm",
                       "mirror_period_count", "taper_period_count", "emitter_position_xyz_nm",
                       "emitter_orientation_xyz"]
    transfer_fields = ["diamond_sin_gap_nm", "diamond_taper_length_um", "sin_taper_length_um"]
    actuator_fields = ["film_thickness_um", "active_length_um", "electrode_gap_um",
                       "crystal_to_device_rotation_matrix"]
    geometry_values_ok = all(present(nanobeam.get(k)) for k in geometry_fields)
    transfer_values_ok = all(present(transfer.get(k)) for k in transfer_fields)
    actuator_values_ok = all(present(actuator.get(k)) for k in actuator_fields)

    snv_values_ok = all(present(snv.get(k)) for k in
                        ["T1_s", "T2_s", "gate_duration_s", "optical_linewidth_hz",
                         "selection_rule_source"])
    material_ok = material_ok and materials.get("all_device_material_inputs_reviewed") is True
    aln_ok = aln_ok and present(aln.get("tensor_temperature_K")) and aln.get("tensor_sources_reviewed") is True
    foundry_ok = all(present(foundry.get(k)) for k in
                     ["process_name", "pdk_version", "layer_map_path", "drc_deck_reference",
                      "lvs_deck_reference", "authorization_record"])

    items = [
        ("virtual_device_design", geometry_values_ok and drawing_ok and review.get("geometry_reviewed") is True,
         [drawing_msg, "Nanobeam geometry fields complete." if geometry_values_ok else "Nanobeam geometry incomplete.",
          "Geometry review flag is not approved." if review.get("geometry_reviewed") is not True else "Geometry review flag set."]),
        ("snv_theoretical_protocol_and_characterization", protocol_ok and protocol_ok and
         protocol_ok and review.get("protocol_reviewed") is True and (snv_values_ok or char_ok),
         [protocol_msg, char_msg, "Measured SnV parameters are incomplete." if not snv_values_ok else "SnV parameter fields complete."]),
        ("optical_materials_database", material_ok and review.get("materials_reviewed") is True,
         [material_msg, "Device material evidence/review is incomplete." if not material_ok else "Device material evidence flag set."]),
        ("aln_tensor_model", aln_ok and actuator_values_ok and review.get("aln_tensors_reviewed") is True,
         [aln_msg, "Actuator geometry or tensor review is incomplete." if not (aln_ok and actuator_values_ok) else "AlN input fields complete."]),
        ("portable_layout_and_foundry_verification", foundry_ok,
         ["Foundry process/PDK/layer-map/DRC/LVS authorization package incomplete." if not foundry_ok else "Foundry metadata fields present; external signoff still needs verification."]),
        ("end_to_end_virtual_integration", review.get("integration_reviewed") is True and all(
            present(v) for v in (config.get("device", {}).get("device_id"),
                                 config.get("device", {}).get("revision"))),
         ["Integration review and stable device revision are required."]),
    ]
    results = []
    for name, passed, evidence in items:
        results.append({"workstream": name, "status": "INPUTS_READY_FOR_REVIEW" if passed else "BLOCKED",
                        "checks": evidence})
    ready = all(row["status"] == "INPUTS_READY_FOR_REVIEW" for row in results)
    return {
        "schema_version": "TRIFLECT_PREFAB_READINESS_REPORT_V1",
        "status": "INPUTS_READY_FOR_REVIEW" if ready else "BLOCKED_INCOMPLETE_EVIDENCE",
        "simulation_executed": False,
        "fabrication_authorized": False,
        "device_id": (config.get("device") or {}).get("device_id"),
        "workstreams": results,
        "additional_required_evidence": [
            "A proposed geometry is not a measured geometry; label design-intent dimensions separately.",
            "Literature optical constants are reference-only unless applicability to the actual film, wavelength and temperature is established.",
            "Synthetic SnV parameters support scenario studies, not measured device claims.",
            "Foundry metadata does not replace official DRC/LVS logs, waiver disposition and authorized signoff.",
            "Every physical result must retain raw data, uncertainty, source identity, software revision and reviewer record."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    cfg = json.loads(raw.decode("utf-8"))
    report = check(cfg, ROOT)
    report["configuration_sha256"] = hashlib.sha256(raw).hexdigest()
    if args.expect_blocked and report["status"] != "BLOCKED_INCOMPLETE_EVIDENCE":
        raise SystemExit("Expected the blank pre-fabrication template to remain blocked.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "INPUTS_READY_FOR_REVIEW" or args.expect_blocked else 2


if __name__ == "__main__":
    raise SystemExit(main())

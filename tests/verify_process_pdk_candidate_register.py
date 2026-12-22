#!/usr/bin/env python3
"""Validate the reviewed SiN200 source record and keep process release gates closed."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "config" / "process_pdk_candidate_register_v0_1.json"
BINDING = ROOT / "config" / "photonic_process_binding_template_v0_1.json"

def main() -> int:
    record = json.loads(REGISTER.read_text(encoding="utf-8"))
    binding = json.loads(BINDING.read_text(encoding="utf-8"))

    assert record["schema_version"] == "TRIFLECT_PROCESS_PDK_CANDIDATE_REGISTER_V0_1"
    assert record["status"] == "CANDIDATE_REVIEW_ONLY_NO_PROCESS_SELECTED"
    tracks = {item["id"]: item for item in record["process_tracks"]}
    assert tracks["SIN_ROUTING"]["status"] == "PROMISING_CANDIDATE_NOT_SELECTED_OR_BOUND"
    assert tracks["DIAMOND_SNVCAVITY"]["status"] == "NO_PROCESS_SELECTED"
    assert tracks["ALN_ACTUATOR"]["status"] == "NO_PROCESS_SELECTED"
    assert tracks["ACTUATOR_ELECTRODES"]["status"] == "NO_PROCESS_SELECTED"
    assert tracks["DBR_COATING"]["status"] == "SEPARATE_COATING_WORKSTREAM"
    assert tracks["OPTIONAL_CMOS_CONTROLLER"]["status"] == "NOT_REQUIRED_FOR_PHOTONIC_CORE_AND_NOT_SELECTED"

    sin = tracks["SIN_ROUTING"]
    snapshot = sin["official_pdk_source_snapshot"]
    assert re.fullmatch(r"[0-9a-f]{40}", snapshot["commit_sha"])
    assert snapshot["github_commit_signature_verified"] is True
    source_files = {item["path"]: item["git_blob_sha1"] for item in snapshot["source_files"]}
    required = {
        "SiN200/process_overview.yaml",
        "SiN200/drc_rules.lydrc",
        "SiN200/layers.lyp",
        "SiN200/cross-sections/cross_sections.yaml",
        "SiN200/materials/SiN.csv",
        "SiN200/materials/SiO2.csv",
    }
    assert required <= set(source_files)
    assert all(re.fullmatch(r"[0-9a-f]{40}", sha) for sha in source_files.values())

    layers = {(item["gds_layer"], item["datatype"]) for item in sin["published_process_data"]["published_key_gds_layers"]}
    assert {(203,0),(204,0),(39,0),(41,0),(22,0),(99,0),(100,0)} <= layers
    layer_audit = sin["layer_map_audit"]
    assert layer_audit["waveguide_layer_choice"] == "wg_lf OR NOT wg_df"
    assert layer_audit["label_drc_conflict"]["exists"] is True
    assert layer_audit["drc_script"]["classification"] == "PRE_DRC_ONLY"
    assert layer_audit["drc_script"]["locally_executed_on_triflect_gds"] is False

    material = sin["source_material_data"]
    assert material["SiN"]["rows"] == 709
    assert material["SiO2"]["rows"] == 709
    assert material["SiN"]["extinction_coefficient_k_present"] is False
    assert material["SiO2"]["temperature_field_present"] is False

    licence = sin["licensing_assessment"]
    assert licence["core_pdk_repository_license_metadata_declared"] is False
    assert licence["foundry_drc_header_marks_proprietary"] is True
    assert licence["pdk_access_fee"] == "PUBLICLY_AVAILABLE_FREE_OF_COST"
    assert licence["nda_required_for_standard_pdk_access"] is False
    assert licence["community_repository_license"] == "TAPR_OPEN_HARDWARE_LICENSE_V1_0"
    assert sin["open_platform_assessment"]["community_license_applies_automatically_to_core_repository"] is False
    assert licence["classification"].startswith("PUBLIC_OPEN_PLATFORM_PDK_ACCESS_NO_COST_NO_NDA")

    assert sin["source_audit"]["completed"] is True
    assert sin["open_platform_assessment"]["official_cornerstone_open_platform_claim"] is True
    assert sin["open_platform_assessment"]["core_repository_license_metadata_declared"] is False
    assert sin["open_platform_assessment"]["foundry_drc_header_marks_proprietary"] is True
    alternatives = {item["name"]: item for item in record["alternative_candidates"]}
    assert alternatives["AIM Photonics Visible SiN PDK"]["public_availability_status"] == "COMING_SOON"
    assert alternatives["AIM Photonics SiN Near-Infrared PDK"]["disposition"] == "NOT_COMPATIBLE_WITH_CURRENT_TARGET"
    assert binding["fabrication_authorized"] is False
    assert binding["status"] == "BLOCKED_PROCESS_NOT_SELECTED"
    assert all(value is None for value in binding["process"].values())
    assert all(
        item["gds_layer"] is None and item["gds_datatype"] is None
        for item in binding["logical_to_process_layer_map"]
        if item["logical_role"] != "ANNOTATIONS_EXCLUDE_FROM_MASK"
    )
    assert all(value is False for value in binding["release_gates"].values())
    assert record["release_gates"]["sin200_pdk_access_terms_checked"] is True
    assert record["release_gates"]["sin200_core_file_redistribution_terms_confirmed"] is False
    completed_non_release_checks = {
        "sin200_pdk_access_terms_checked",
        "sin200_combined_layer_reference_component_checked",
        "sin200_reference_gds_geometry_comparison_checked",
        "sin200_loopback_integration_geometry_checked",
        "sin200_mmi_mzi_reference_integration_checked",
    }
    assert all(
        value is (key in completed_non_release_checks)
        for key, value in record["release_gates"].items()
    )
    assert record["release_gates"]["sin200_loopback_integration_geometry_checked"] is True
    loopback = sin["loopback_integration_test"]
    assert loopback["status"] == "GEOMETRY_CONNECTIVITY_CI_PASS"
    assert loopback["ci_validation"]["conclusion"] == "success"
    assert loopback["ci_validation"]["jobs_total"] == 6
    assert loopback["ci_validation"]["jobs_success"] == 6
    assert loopback["ci_validation"]["full_vector_higher_order_mpb_survey"] == "success"
    assert record["release_gates"]["sin200_mmi_mzi_reference_integration_checked"] is True
    mmi_mzi = sin["mmi_mzi_reference_integration_test"]
    assert mmi_mzi["status"] == "SOURCE_REFERENCE_GEOMETRY_AND_NETLIST_CI_PASS"
    assert mmi_mzi["last_successful_run_id"] == 51083580660
    assert mmi_mzi["last_successful_run_number"] == 416
    assert mmi_mzi["last_successful_head"] == "24b8e9dd05fe6ea101663334bcd581155582ba84"
    ci = mmi_mzi["ci_validation"]
    assert ci["conclusion"] == "success"
    assert ci["reference_files_verified"] == 6
    workflow = ci["workflow_run"]
    assert workflow["status"] == "completed" and workflow["conclusion"] == "success"
    assert workflow["jobs_total"] == 6 and workflow["jobs_success"] == 6
    assert workflow["full_vector_higher_order_mpb_survey"] == "success"
    assert ci["artifact_name"] == "triflect-sin200-mmi-mzi-reference-test-only"
    assert mmi_mzi["optical_performance_measured"] is False
    assert mmi_mzi["foundry_drc_executed"] is False
    assert mmi_mzi["fabrication_authorized"] is False

    print("PASS: frozen SiN200 source, layer semantics, stack and DRC limitations recorded.")
    print("PASS: material data and foundry-file licensing blockers are explicit.")
    print("PASS: completed source-geometry checks are recorded without opening process, mask or fabrication gates.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

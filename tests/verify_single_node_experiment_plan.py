#!/usr/bin/env python3
"""Check that the single-node execution plan and empty CSV starters match current contracts."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = ROOT / "config" / "single_node_experiment_plan_v0_1.json"
SINGLE_NODE_PATH = ROOT / "config" / "single_node_validation_template.json"
INTAKE_PATH = ROOT / "data" / "physical_characterization" / "intake_v0_1.json"

EXPECTED_DATASETS = {
    "motion_trace": "motion_trace_TEMPLATE.csv",
    "cavity_resonance_sweep": "cavity_resonance_sweep_TEMPLATE.csv",
    "spin_resolved_reflection": "spin_resolved_reflection_TEMPLATE.csv",
    "process_tomography_counts": "process_tomography_counts_TEMPLATE.csv",
    "process_tomography_bootstrap": "process_tomography_bootstrap_TEMPLATE.csv",
}

def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))

def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)

def main() -> int:
    plan = load_json(PLAN_PATH)
    single = load_json(SINGLE_NODE_PATH)
    intake = load_json(INTAKE_PATH)

    check(plan.get("schema_version") == "TRIFLECT_SINGLE_NODE_EXPERIMENT_EXECUTION_PLAN_V0_1",
          "Unexpected experiment-plan schema version.")
    check(plan.get("status") == "PLANNING_ONLY_NO_SAMPLE_MEASUREMENTS",
          "The plan must remain planning-only.")
    check(plan.get("release_boundary", {}).get("physical_measurements_present") is False,
          "The plan must not claim that physical measurements are present.")
    check(plan.get("release_boundary", {}).get("physical_solver_authorized") is False,
          "The plan must not authorize a physical solver.")
    check(plan.get("release_boundary", {}).get("fabrication_authorized") is False,
          "The plan must not authorize fabrication.")
    check(single.get("status") == "INCOMPLETE_NOT_AUTHORIZED",
          "The single-node input template must remain incomplete.")
    check(single.get("model_authorized") is False,
          "The single-node model authorization must remain closed.")

    gate_contract = plan.get("evidence_handoff_contract", {})
    expected_gates = {
        "raw_export_ingestion": ("config/single_node_data_ingestion_v0_1.json",
                                 "tools/validate_single_node_data_ingestion.py", "PASS_QC_FOR_REVIEW"),
        "sample_custody_and_calibration": ("config/single_node_measurement_handoff_v0_1.json",
                                           "tools/validate_single_node_measurement_handoff.py",
                                           "PASS_HANDOFF_FOR_INDEPENDENT_REVIEW"),
        "cross_package_source_linkage": ("config/single_node_evidence_linkage_v0_1.json",
                                         "tools/validate_single_node_evidence_linkage.py",
                                         "PASS_SOURCE_LINKAGE"),
        "uncertainty_aware_analysis": ("config/single_node_measurement_analysis_v0_1.json",
                                       "tools/analyze_single_node_measurements.py",
                                       "ANALYSIS_COMPLETE_PENDING_QUALIFIED_REVIEW"),
    }
    check(set(gate_contract) == set(expected_gates) | {"note"},
          "The plan must declare all four current upstream evidence gates.")
    for gate_id, (manifest_key, tool_key, expected_status) in expected_gates.items():
        record = gate_contract[gate_id]
        manifest = record.get("analysis_config_path") or record.get("handoff_manifest_path") or record.get("manifest_path")
        check(manifest == manifest_key, f"{gate_id} manifest path drifted.")
        validator = record.get("runner_path") or record.get("validator_path")
        check(validator == tool_key, f"{gate_id} validator path drifted.")
        status = record.get("expected_report_status") or record.get("pass_status")
        check(status == expected_status, f"{gate_id} expected status drifted.")
        check((ROOT / manifest_key).is_file(), f"Missing evidence-gate manifest: {manifest_key}")
        check((ROOT / tool_key).is_file(), f"Missing evidence-gate tool: {tool_key}")
    analysis_config = load_json(ROOT / "config" / "single_node_measurement_analysis_v0_1.json")
    handoff_config = load_json(ROOT / "config" / "single_node_measurement_handoff_v0_1.json")
    ingestion_config = load_json(ROOT / "config" / "single_node_data_ingestion_v0_1.json")
    check(analysis_config.get("status") == "INCOMPLETE_NOT_AUTHORIZED",
          "The uncertainty-aware analysis template must remain incomplete.")
    check(handoff_config.get("status") == "INCOMPLETE_NOT_AUTHORIZED",
          "The custody/calibration handoff template must remain incomplete.")
    check(ingestion_config.get("status") == "INCOMPLETE_NOT_AUTHORIZED",
          "The raw-export ingestion template must remain incomplete.")

    packages = intake.get("packages", {})
    expected_packages = set(plan.get("measurement_packages", []))
    check(expected_packages == set(packages),
          "Execution plan must reference exactly the seven intake package IDs.")
    check(all(record.get("status") == "NOT_MEASURED" for record in packages.values()),
          "This starter-pack upgrade must not change any physical package to measured.")

    stages = plan.get("stages", [])
    check(len(stages) == 8, "The execution plan must contain all eight ordered stages.")
    stage_ids = [stage.get("stage_id") for stage in stages]
    check(len(set(stage_ids)) == len(stage_ids), "Stage IDs must be unique.")
    known_before: set[str] = set()
    package_union: set[str] = set()
    dataset_union: set[str] = set()
    for index, stage in enumerate(stages, start=1):
        check(stage.get("sequence") == index, f"Stage sequence mismatch at item {index}.")
        prerequisites = set(stage.get("prerequisites", []))
        check(prerequisites.issubset(known_before),
              f"Stage {stage.get('stage_id')} has a forward or unknown prerequisite.")
        known_before.add(stage["stage_id"])
        package_union.update(stage.get("intake_packages", []))
        dataset_union.update(stage.get("single_node_datasets", []))
    check(package_union == expected_packages,
          "The ordered stages must collectively cover all seven measurement packages.")
    check(dataset_union == set(EXPECTED_DATASETS),
          "The ordered stages must collectively cover the five single-node evidence datasets.")

    starters = plan.get("starter_csv_templates", {})
    check(set(starters) == set(EXPECTED_DATASETS),
          "Starter CSV mapping must cover the five validator datasets.")
    contracts = single.get("measurement_contract", {})
    for dataset, filename in EXPECTED_DATASETS.items():
        relative = starters[dataset]
        expected_name = f"data/physical_characterization/templates/single_node/{filename}"
        check(relative == expected_name, f"Unexpected template path for {dataset}.")
        path = ROOT / relative
        check(path.is_file(), f"Missing header-only CSV starter: {relative}")
        check("TEMPLATE" in path.name, f"Template filename must be visibly marked TEMPLATE: {path.name}")
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader, None)
            rows = list(reader)
        expected_header = contracts.get(f"{dataset}_columns")
        check(header == expected_header, f"CSV columns drifted from measurement_contract for {dataset}.")
        check(rows == [], f"{relative} must remain header-only; no synthetic or example rows are allowed.")

    minima = plan.get("validator_structural_minima_not_physics_thresholds", {})
    check(minima.get("minimum_bootstrap_reconstructions") == 100,
          "Bootstrap structural minimum must match the current validator contract.")
    check(minima.get("note", "").find("not scientific performance") >= 0,
          "Structural minima must be labelled as non-physical acceptance thresholds.")

    print("PASS: the execution plan covers all seven physical-characterisation packages.")
    print("PASS: eight stages are ordered and their prerequisites point only to earlier stages.")
    print("PASS: all five header-only CSV starters exactly match the single-node validator contract.")
    print("PASS: no measurement status or solver/fabrication authorization was promoted.")
    print("PASS: parser minima are explicitly distinguished from scientific acceptance thresholds.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

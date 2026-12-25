#!/usr/bin/env python3
"""Synthetic tests for sample-identity and source-dataset linkage."""
from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate_single_node_evidence_linkage import validate_source_links, build_readiness_report

CORE = [
    "cryogenic_snv_spectroscopy",
    "sem_afm_fib_morphology",
    "stack_and_interface_cross_section",
    "optical_constants_vs_wavelength_and_temperature",
    "dbr_witness_coupon",
    "optical_port_and_power_calibration",
]
ALL = CORE + ["aln_film_and_actuator_characterization"]
SOURCES = {
    "motion_trace": {"aln_film_and_actuator_characterization"},
    "cavity_resonance_sweep": {
        "sem_afm_fib_morphology", "stack_and_interface_cross_section",
        "optical_constants_vs_wavelength_and_temperature", "dbr_witness_coupon",
    },
    "spin_resolved_reflection": {
        "cryogenic_snv_spectroscopy", "stack_and_interface_cross_section",
        "optical_constants_vs_wavelength_and_temperature", "dbr_witness_coupon",
        "optical_port_and_power_calibration",
    },
    "process_tomography_counts": {"cryogenic_snv_spectroscopy", "optical_port_and_power_calibration"},
    "process_tomography_bootstrap": set(),
}


def _write(path: Path, content: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _complete_fixture(root: Path) -> dict:
    sample_id = "SYNTHETIC-SAMPLE-ONLY"
    sample_fields = {
        "sample_id": sample_id,
        "wafer_or_chip_id": "SYNTHETIC-WAFER",
        "process_revision": "SYNTHETIC-REV",
        "fabrication_run_id": "SYNTHETIC-RUN",
        "crystal_cut_and_orientation": "synthetic test orientation",
        "sample_chain_of_custody_record": "synthetic chain-of-custody record",
    }
    intake = {
        "schema_version": "TRIFLECT_PHYSICAL_CHARACTERIZATION_INTAKE_V0_1",
        "status": "MEASUREMENTS_PRESENT_PENDING_INDEPENDENT_REVIEW",
        "sample_identity": sample_fields,
        "packages": {},
    }
    dataset_ids = {}
    for package_id in ALL:
        source_content = f"synthetic fixture for {package_id}\n"
        rel_path = f"evidence/intake/{package_id}.csv"
        digest = _write(root / rel_path, source_content)
        dataset_id = f"SYNTHETIC-DATASET-{package_id}"
        dataset_ids[package_id] = dataset_id
        intake["packages"][package_id] = {
            "status": "MEASURED",
            "required_fields": ["synthetic_required_field"],
            "measurements": {"synthetic_required_field": "fixture-only"},
            "sample_id": sample_id,
            "measurement_date": "2099-01-01",
            "instrument_and_method": "synthetic test fixture only",
            "uncertainty_and_calibration": "synthetic test fixture only",
            "raw_data_files": [{"dataset_id": dataset_id, "path": rel_path, "sha256": digest}],
            "reviewer": "synthetic unit-test reviewer",
        }
    intake_path = root / "data/physical_characterization/intake.json"
    intake_path.parent.mkdir(parents=True, exist_ok=True)
    intake_path.write_text(json.dumps(intake, indent=2) + "\n", encoding="utf-8")

    single_datasets = {}
    for name in SOURCES:
        rel_path = f"evidence/single_node/{name}.csv"
        digest = _write(root / rel_path, f"synthetic single-node evidence fixture {name}\n")
        derived = name == "process_tomography_bootstrap"
        single_datasets[name] = {
            "path": rel_path,
            "sha256": digest,
            "sample_id": sample_id,
            "evidence_class": "DERIVED_FROM_MEASURED_TRIFLECT_SAMPLE" if derived else "MEASURED_TRIFLECT_SAMPLE",
            "raw_data": not derived,
        }
    single_datasets["process_tomography_bootstrap"]["source_count_dataset_sha256"] = (
        single_datasets["process_tomography_counts"]["sha256"]
    )
    single_node = {"sample_id": sample_id, "datasets": single_datasets}
    single_path = root / "config/single_node.json"
    single_path.parent.mkdir(parents=True, exist_ok=True)
    single_path.write_text(json.dumps(single_node, indent=2) + "\n", encoding="utf-8")

    dataset_source_map = {}
    for dataset_name, package_set in SOURCES.items():
        dataset_source_map[dataset_name] = {
            "package_sources": {
                package_id: [dataset_ids[package_id]]
                for package_id in sorted(package_set)
            }
        }
    dataset_source_map["process_tomography_bootstrap"]["derived_from_single_node_dataset"] = (
        "process_tomography_counts"
    )
    linkage = {
        "schema_version": "TRIFLECT_SINGLE_NODE_EVIDENCE_LINKAGE_V0_1",
        "status": "TEST_FIXTURE_ONLY",
        "sample_id": sample_id,
        "intake_path": "data/physical_characterization/intake.json",
        "intake_sha256": hashlib.sha256(intake_path.read_bytes()).hexdigest(),
        "single_node_package_path": "config/single_node.json",
        "single_node_package_sha256": hashlib.sha256(single_path.read_bytes()).hexdigest(),
        "dataset_source_map": dataset_source_map,
    }
    return {
        "linkage": linkage,
        "intake": intake,
        "single_node": single_node,
        "dataset_ids": dataset_ids,
    }


def main() -> int:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        fixture = _complete_fixture(root)
        good = validate_source_links(fixture["linkage"], root)
        if good["status"] != "PASS_SOURCE_LINKAGE":
            raise AssertionError("; ".join(good["errors"]))
        if len(good["verified_intake_datasets"]) != 7:
            raise AssertionError("Expected seven verified raw intake datasets.")
        if len(good["verified_single_node_datasets"]) != 5:
            raise AssertionError("Expected five single-node evidence datasets.")

        cross_sample = copy.deepcopy(fixture["linkage"])
        cross_sample["sample_id"] = "OTHER-SAMPLE"
        if validate_source_links(cross_sample, root)["status"] != "BLOCKED":
            raise AssertionError("Cross-sample linkage was not rejected.")

        missing_source = copy.deepcopy(fixture["linkage"])
        missing_source["dataset_source_map"]["spin_resolved_reflection"]["package_sources"][
            "cryogenic_snv_spectroscopy"
        ] = ["UNKNOWN-DATASET"]
        if validate_source_links(missing_source, root)["status"] != "BLOCKED":
            raise AssertionError("Unknown source dataset ID was not rejected.")

        # A raw file modified after its manifest was created must fail its SHA-256 check.
        package_record = fixture["intake"]["packages"]["dbr_witness_coupon"]["raw_data_files"][0]
        raw_path = root / package_record["path"]
        raw_path.write_text(raw_path.read_text(encoding="utf-8") + "tampered\n", encoding="utf-8")
        tampered_intake = copy.deepcopy(fixture["linkage"])
        tampered_intake["intake_sha256"] = hashlib.sha256(
            (root / fixture["linkage"]["intake_path"]).read_bytes()
        ).hexdigest()
        if validate_source_links(tampered_intake, root)["status"] != "BLOCKED":
            raise AssertionError("Tampered raw evidence was not rejected.")

    # The real repository templates must continue to report blocked and deny authorizations.
    template = json.loads(
        (ROOT / "config/single_node_evidence_linkage_v0_1.json").read_text(encoding="utf-8")
    )
    report = build_readiness_report(template, ROOT)
    if report["status"] != "BLOCKED_SINGLE_NODE_EXPERIMENTAL_READINESS":
        raise AssertionError("The current repository should remain blocked without physical evidence.")
    if any(report["authorizations"].values()):
        raise AssertionError("The evidence-linkage report must not authorize solvers, masks or fabrication.")

    print("PASS: synthetic same-sample physical and single-node datasets link by unique dataset IDs")
    print("PASS: sample mismatches and unknown dataset IDs are rejected")
    print("PASS: raw evidence hash changes are rejected")
    print("PASS: current project templates remain blocked without physical measurements")
    print("PASS: no physical solver, mask, fabrication or two-node claim is authorized")
    print("NOTE: all positive fixture records are synthetic and remain in a temporary test directory")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

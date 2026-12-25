#!/usr/bin/env python3
"""Cross-link physical-characterisation intake records to the single-node evidence package."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "single_node_evidence_linkage_v0_1.json"
DEFAULT_OUTPUT = ROOT / "build" / "single_node_readiness" / "readiness.json"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

CORE_PACKAGES = (
    "cryogenic_snv_spectroscopy",
    "sem_afm_fib_morphology",
    "stack_and_interface_cross_section",
    "optical_constants_vs_wavelength_and_temperature",
    "dbr_witness_coupon",
    "optical_port_and_power_calibration",
)
ALL_REQUIRED_PACKAGES = CORE_PACKAGES + ("aln_film_and_actuator_characterization",)

EXPECTED_SOURCE_PACKAGES = {
    "motion_trace": {"aln_film_and_actuator_characterization"},
    "cavity_resonance_sweep": {
        "sem_afm_fib_morphology",
        "stack_and_interface_cross_section",
        "optical_constants_vs_wavelength_and_temperature",
        "dbr_witness_coupon",
    },
    "spin_resolved_reflection": {
        "cryogenic_snv_spectroscopy",
        "stack_and_interface_cross_section",
        "optical_constants_vs_wavelength_and_temperature",
        "dbr_witness_coupon",
        "optical_port_and_power_calibration",
    },
    "process_tomography_counts": {
        "cryogenic_snv_spectroscopy",
        "optical_port_and_power_calibration",
    },
    "process_tomography_bootstrap": set(),
}
SINGLE_NODE_DATASETS = tuple(EXPECTED_SOURCE_PACKAGES)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_path(root: Path, value: Any, label: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty relative path")
    relative = Path(value)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"{label} must remain inside the evidence root")
    target = (root / relative).resolve()
    if target != root.resolve() and root.resolve() not in target.parents:
        raise ValueError(f"{label} escapes the evidence root")
    return target


def _load_json(root: Path, relative: Any, label: str) -> tuple[dict[str, Any], Path]:
    path = _safe_path(root, relative, label)
    if not path.is_file():
        raise ValueError(f"{label} file does not exist: {relative}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{label} must contain a JSON object")
    return value, path


def _identity_errors(sample: dict[str, Any], package_id: str) -> list[str]:
    errors = []
    if package_id != sample.get("sample_id"):
        errors.append("single-node package sample_id does not match physical-characterisation sample")
    return errors


def validate_source_links(linkage: dict[str, Any], root: Path) -> dict[str, Any]:
    """Validate the cross-repository evidence links; does not run an optical solver."""
    errors: list[str] = []
    if linkage.get("schema_version") != "TRIFLECT_SINGLE_NODE_EVIDENCE_LINKAGE_V0_1":
        errors.append("unexpected single-node evidence linkage schema")

    try:
        intake, intake_path = _load_json(root, linkage.get("intake_path"), "intake_path")
        single_node, single_node_path = _load_json(
            root, linkage.get("single_node_package_path"), "single_node_package_path"
        )
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        return {
            "status": "BLOCKED",
            "errors": errors + [str(exc)],
            "sample_id": None,
            "verified_intake_datasets": [],
            "verified_single_node_datasets": [],
        }

    intake_digest = _sha256(intake_path)
    single_node_digest = _sha256(single_node_path)
    declared_intake_digest = linkage.get("intake_sha256")
    declared_single_digest = linkage.get("single_node_package_sha256")
    for label, declared, actual in (
        ("intake_sha256", declared_intake_digest, intake_digest),
        ("single_node_package_sha256", declared_single_digest, single_node_digest),
    ):
        if not isinstance(declared, str) or not SHA256_RE.fullmatch(declared.lower()):
            errors.append(f"{label} must contain a 64-character SHA-256 digest")
        elif declared.lower() != actual:
            errors.append(f"{label} does not match the current source file")

    sample_identity = intake.get("sample_identity")
    if not isinstance(sample_identity, dict):
        sample_identity = {}
        errors.append("physical-characterisation sample_identity is missing")
    sample_id = linkage.get("sample_id")
    if not isinstance(sample_id, str) or not sample_id.strip():
        errors.append("linkage sample_id must be populated")
    if sample_id != sample_identity.get("sample_id"):
        errors.append("linkage sample_id does not match the intake sample_id")
    errors.extend(_identity_errors(sample_identity, single_node.get("sample_id")))

    # Use the primary intake validator so package status transitions and required fields
    # have one authoritative implementation.
    try:
        from tools.validate_physical_characterization_intake import validate_data
    except ImportError as exc:
        errors.append(f"could not import physical-characterisation intake validator: {exc}")
        validate_data = None
    if validate_data is not None:
        errors.extend(f"intake: {item}" for item in validate_data(intake))

    for field in (
        "sample_id", "wafer_or_chip_id", "process_revision",
        "fabrication_run_id", "crystal_cut_and_orientation",
        "sample_chain_of_custody_record",
    ):
        value = sample_identity.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"sample_identity.{field} is required for a linked physical package")

    packages = intake.get("packages") if isinstance(intake.get("packages"), dict) else {}
    package_index: dict[str, dict[str, Any]] = {}
    verified_intake_datasets: list[dict[str, str]] = []
    for package_id in ALL_REQUIRED_PACKAGES:
        package = packages.get(package_id)
        if not isinstance(package, dict):
            errors.append(f"required physical-characterisation package is missing: {package_id}")
            continue
        if package.get("status") != "MEASURED":
            errors.append(f"{package_id} must be MEASURED before single-node evidence can be accepted")
            continue
        if package.get("sample_id") != sample_id:
            errors.append(f"{package_id} sample_id does not match the linked sample")
        records = package.get("raw_data_files")
        if not isinstance(records, list) or not records:
            errors.append(f"{package_id} requires raw_data_files")
            continue
        package_index[package_id] = {}
        for index, record in enumerate(records):
            label = f"{package_id}.raw_data_files[{index}]"
            if not isinstance(record, dict):
                errors.append(f"{label} must contain dataset_id, path and sha256")
                continue
            dataset_id = record.get("dataset_id")
            path_text = record.get("path")
            digest = record.get("sha256")
            if not isinstance(dataset_id, str) or not dataset_id.strip():
                errors.append(f"{label}.dataset_id is required")
                continue
            if dataset_id in package_index[package_id]:
                errors.append(f"{label}.dataset_id is duplicated within its package")
                continue
            if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest.lower()):
                errors.append(f"{label}.sha256 must be a 64-character hexadecimal digest")
                continue
            try:
                raw_path = _safe_path(root, path_text, f"{label}.path")
            except ValueError as exc:
                errors.append(str(exc))
                continue
            if not raw_path.is_file():
                errors.append(f"{label} source file does not exist: {path_text}")
                continue
            actual_digest = _sha256(raw_path)
            if actual_digest != digest.lower():
                errors.append(f"{label} source file SHA-256 mismatch")
                continue
            package_index[package_id][dataset_id] = record
            verified_intake_datasets.append({
                "package_id": package_id,
                "dataset_id": dataset_id,
                "sha256": actual_digest,
            })

    dataset_source_map = linkage.get("dataset_source_map")
    if not isinstance(dataset_source_map, dict):
        dataset_source_map = {}
        errors.append("dataset_source_map must be an object")
    verified_links: list[dict[str, Any]] = []
    for dataset_name, expected_packages in EXPECTED_SOURCE_PACKAGES.items():
        record = dataset_source_map.get(dataset_name)
        if not isinstance(record, dict):
            errors.append(f"dataset_source_map.{dataset_name} is required")
            continue
        if dataset_name == "process_tomography_bootstrap":
            if record.get("derived_from_single_node_dataset") != "process_tomography_counts":
                errors.append("process_tomography_bootstrap must identify process_tomography_counts as its source")
        package_sources = record.get("package_sources")
        if not isinstance(package_sources, dict):
            errors.append(f"dataset_source_map.{dataset_name}.package_sources must be an object")
            continue
        if set(package_sources) != expected_packages:
            errors.append(
                f"dataset_source_map.{dataset_name} must link exactly these packages: "
                + ", ".join(sorted(expected_packages))
            )
        for package_id in sorted(expected_packages):
            source_ids = package_sources.get(package_id)
            if not isinstance(source_ids, list) or not source_ids:
                errors.append(f"{dataset_name} must reference at least one dataset_id from {package_id}")
                continue
            available = package_index.get(package_id, {})
            for source_id in source_ids:
                if not isinstance(source_id, str) or source_id not in available:
                    errors.append(f"{dataset_name} references unknown dataset_id {source_id!r} in {package_id}")
            verified_links.append({
                "single_node_dataset": dataset_name,
                "package_id": package_id,
                "source_dataset_ids": source_ids,
            })

    datasets = single_node.get("datasets")
    if not isinstance(datasets, dict):
        errors.append("single-node config datasets must be an object")
        datasets = {}
    for name in SINGLE_NODE_DATASETS:
        record = datasets.get(name)
        if not isinstance(record, dict):
            errors.append(f"single-node config datasets.{name} is missing")
            continue
        if record.get("sample_id") != sample_id:
            errors.append(f"single-node dataset {name} sample_id does not match the physical sample")
        if name == "process_tomography_bootstrap":
            if record.get("raw_data") is not False or record.get("evidence_class") != "DERIVED_FROM_MEASURED_TRIFLECT_SAMPLE":
                errors.append("process_tomography_bootstrap must remain classified as derived, not raw")
        else:
            if record.get("raw_data") is not True or record.get("evidence_class") != "MEASURED_TRIFLECT_SAMPLE":
                errors.append(f"single-node dataset {name} must be classified as raw measured sample evidence")

    verified_single_node_datasets = [
        name for name in SINGLE_NODE_DATASETS
        if isinstance(datasets.get(name), dict) and datasets[name].get("sample_id") == sample_id
    ]
    return {
        "status": "PASS_SOURCE_LINKAGE" if not errors else "BLOCKED",
        "errors": errors,
        "sample_id": sample_id if isinstance(sample_id, str) else None,
        "intake_sha256": intake_digest,
        "single_node_package_sha256": single_node_digest,
        "verified_intake_dataset_count": len(verified_intake_datasets),
        "verified_intake_datasets": verified_intake_datasets,
        "verified_single_node_datasets": verified_single_node_datasets,
        "verified_source_links": verified_links,
    }


def build_readiness_report(linkage: dict[str, Any], root: Path) -> dict[str, Any]:
    linkage_report = validate_source_links(linkage, root)
    blockers = list(linkage_report["errors"])
    intake = {}
    single_node = {}
    try:
        intake, _ = _load_json(root, linkage.get("intake_path"), "intake_path")
        single_node, _ = _load_json(root, linkage.get("single_node_package_path"), "single_node_package_path")
    except (ValueError, OSError, json.JSONDecodeError):
        pass

    packages = intake.get("packages", {}) if isinstance(intake.get("packages"), dict) else {}
    core_ready = (
        all(isinstance(packages.get(name), dict) and packages[name].get("status") == "MEASURED"
            for name in CORE_PACKAGES)
        and not any(error.startswith("sample_identity.") for error in blockers)
    )
    actuator_ready = (
        isinstance(packages.get("aln_film_and_actuator_characterization"), dict)
        and packages["aln_film_and_actuator_characterization"].get("status") == "MEASURED"
    )

    deep_validation: dict[str, Any] = {
        "status": "NOT_RUN",
        "reason": "Source links must pass before the existing single-node validator is run.",
    }
    if not blockers:
        try:
            from tools.validate_single_node_package import validate_package
            deep_validation = validate_package(single_node, root)
        except Exception as exc:
            blockers.append(f"existing single-node evidence validator: {exc}")
            deep_validation = {"status": "BLOCKED", "reason": str(exc)}

    ready = not blockers and deep_validation.get("status") == "SINGLE_NODE_EVIDENCE_PACKAGE_VALIDATED"
    return {
        "schema_version": "TRIFLECT_SINGLE_NODE_EXPERIMENTAL_READINESS_REPORT_V0_1",
        "status": "SINGLE_NODE_EVIDENCE_PACKAGE_VALIDATED" if ready else "BLOCKED_SINGLE_NODE_EXPERIMENTAL_READINESS",
        "sample_id": linkage_report.get("sample_id"),
        "gates": {
            "sample_identity_and_provenance": "PASS" if linkage_report.get("sample_id") and not any("sample_identity" in item for item in blockers) else "BLOCKED",
            "core_node_characterisation": "READY" if core_ready else "BLOCKED",
            "actuator_motion_extension": "READY" if actuator_ready else "BLOCKED",
            "source_dataset_linkage": linkage_report["status"],
            "existing_single_node_package_validation": deep_validation.get("status", "NOT_RUN"),
            "two_node_entanglement_validation": "SEPARATE_FOLLOW_ON_MILESTONE_NOT_AUTHORIZED_BY_THIS_REPORT",
        },
        "physical_characterisation_package_status": {
            name: packages.get(name, {}).get("status", "MISSING")
            for name in ALL_REQUIRED_PACKAGES
        },
        "linkage": linkage_report,
        "single_node_validation": deep_validation,
        "blockers": blockers,
        "authorizations": {
            "device_specific_optical_solver_run_authorized_by_this_report": False,
            "physical_mask_generation_authorized": False,
            "fabrication_authorized": False,
            "two_node_entanglement_claim_authorized": False,
        },
        "limitations": [
            "This report checks evidence identity and linkage, then invokes the existing single-node evidence validator; it does not perform an experiment.",
            "Physical-characterisation data must be acquired and reviewed by qualified laboratory personnel. This document and validator are not equipment operating procedures.",
            "The AlN motion-to-reflection extension is distinct from the primary two-node two-photon-interference objective.",
            "A passing single-node evidence package does not establish remote two-node entanglement, fabrication readiness, foundry sign-off or a measured quantum gate.",
            "The existing single-node validator checks the submitted evidence and reconstruction structure; it does not independently certify instrument calibration or reviewer competence.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--evidence-root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    config_path = args.config.resolve()
    try:
        linkage = json.loads(config_path.read_text(encoding="utf-8"))
        report = build_readiness_report(linkage, args.evidence_root.resolve())
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        report = {
            "schema_version": "TRIFLECT_SINGLE_NODE_EXPERIMENTAL_READINESS_REPORT_V0_1",
            "status": "BLOCKED_SINGLE_NODE_EXPERIMENTAL_READINESS",
            "blockers": [str(exc)],
            "authorizations": {
                "device_specific_optical_solver_run_authorized_by_this_report": False,
                "physical_mask_generation_authorized": False,
                "fabrication_authorized": False,
                "two_node_entanglement_claim_authorized": False,
            },
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "sample_id": report.get("sample_id"),
        "gates": report.get("gates", {}),
        "blocker_count": len(report.get("blockers", [])),
        "output": str(args.output),
    }, indent=2))
    blocked = report["status"] != "SINGLE_NODE_EVIDENCE_PACKAGE_VALIDATED"
    if args.expect_blocked:
        if not blocked:
            raise SystemExit("The single-node readiness template unexpectedly passed; review before proceeding.")
        print("PASS: incomplete single-node evidence remains fail-closed.")
        return 0
    return 2 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())

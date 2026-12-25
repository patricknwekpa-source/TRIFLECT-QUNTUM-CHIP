#!/usr/bin/env python3
"""Check the TRIFLECT single-node collaborator bundle without creating evidence."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "config" / "single_node_collaborator_evidence_package_v0_1.json"

EXPECTED_PACKAGES = {
    "cryogenic_snv_spectroscopy",
    "sem_afm_fib_morphology",
    "stack_and_interface_cross_section",
    "optical_constants_vs_wavelength_and_temperature",
    "dbr_witness_coupon",
    "optical_port_and_power_calibration",
    "aln_film_and_actuator_characterization",
}


class CollaboratorPackageError(ValueError):
    """Raised when the collaborator bundle is incomplete or misclassified."""


def _load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CollaboratorPackageError(f"{label} is not readable JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise CollaboratorPackageError(f"{label} must contain a JSON object")
    return value


def _repo_file(root: Path, relative: Any, label: str) -> Path:
    if not isinstance(relative, str) or not relative.strip():
        raise CollaboratorPackageError(f"{label} must be a non-empty repository-relative path")
    candidate = Path(relative)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise CollaboratorPackageError(f"{label} must remain inside the repository root")
    resolved = (root / candidate).resolve()
    if resolved != root.resolve() and root.resolve() not in resolved.parents:
        raise CollaboratorPackageError(f"{label} escapes the repository root")
    if not resolved.is_file():
        raise CollaboratorPackageError(f"{label} file does not exist: {relative}")
    return resolved


def validate_package(manifest: dict[str, Any], root: Path = ROOT) -> dict[str, Any]:
    root = root.resolve()
    if manifest.get("schema_version") != "TRIFLECT_SINGLE_NODE_COLLABORATOR_EVIDENCE_PACKAGE_V0_1":
        raise CollaboratorPackageError("Unsupported collaborator evidence package schema_version")
    if manifest.get("status") != "PREPARED_TEMPLATE_ONLY":
        raise CollaboratorPackageError("status must remain PREPARED_TEMPLATE_ONLY")
    if manifest.get("classification") != "DOCUMENTATION_AND_EMPTY_TEMPLATES_NOT_DEVICE_MEASUREMENTS":
        raise CollaboratorPackageError("classification must identify documentation and empty templates only")
    if manifest.get("not_device_measurements") is not True:
        raise CollaboratorPackageError("not_device_measurements must be true")

    scope = manifest.get("scope")
    if not isinstance(scope, dict):
        raise CollaboratorPackageError("scope must be an object")
    for flag in (
        "remote_entanglement_demonstrated",
        "physical_measurements_present",
        "physical_solver_authorized",
        "fabrication_authorized",
    ):
        if scope.get(flag) is not False:
            raise CollaboratorPackageError(f"scope.{flag} must remain false")
    targets = scope.get("target_conditions")
    if not isinstance(targets, dict) or targets.get("classification") != "PROJECT_TARGETS_ONLY_NOT_SAMPLE_MEASUREMENTS":
        raise CollaboratorPackageError("target conditions must remain classified as project targets")

    packages = manifest.get("physical_characterization_package_ids")
    if not isinstance(packages, list) or set(packages) != EXPECTED_PACKAGES or len(packages) != len(EXPECTED_PACKAGES):
        raise CollaboratorPackageError("physical_characterization_package_ids must contain the seven unique intake packages")

    artifacts = manifest.get("required_artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise CollaboratorPackageError("required_artifacts must be a non-empty list")
    if len(artifacts) != len(set(artifacts)):
        raise CollaboratorPackageError("required_artifacts contains duplicate paths")
    for index, artifact in enumerate(artifacts):
        _repo_file(root, artifact, f"required_artifacts[{index}]")

    starters = manifest.get("single_node_starter_templates")
    expected_starters = {
        "motion_trace",
        "cavity_resonance_sweep",
        "spin_resolved_reflection",
        "process_tomography_counts",
        "process_tomography_bootstrap",
    }
    if not isinstance(starters, dict) or set(starters) != expected_starters:
        raise CollaboratorPackageError("single_node_starter_templates must list the five canonical single-node CSV starters")

    for dataset, relative in starters.items():
        path = _repo_file(root, relative, f"single_node_starter_templates.{dataset}")
        try:
            with path.open("r", newline="", encoding="utf-8-sig") as stream:
                reader = csv.DictReader(stream)
                header = reader.fieldnames or []
                rows = list(reader)
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            raise CollaboratorPackageError(f"{dataset} starter is not a valid UTF-8 CSV: {exc}") from exc
        if not header or len(header) != len(set(header)) or any(not field.strip() for field in header):
            raise CollaboratorPackageError(f"{dataset} starter must have unique, non-empty column headers")
        if rows:
            raise CollaboratorPackageError(f"{dataset} starter must remain header-only; sample data belong in separate files")

    intake_path = _repo_file(root, "data/physical_characterization/intake_v0_1.json", "physical-characterisation intake")
    intake = _load_json(intake_path, "physical-characterisation intake")
    intake_packages = intake.get("packages")
    if not isinstance(intake_packages, dict) or set(intake_packages) != EXPECTED_PACKAGES:
        raise CollaboratorPackageError("physical-characterisation intake must contain the seven expected package records")
    if intake.get("status") != "AWAITING_PHYSICAL_SAMPLE_DATA":
        raise CollaboratorPackageError("current physical-characterisation intake must remain awaiting sample data")
    for package_id in EXPECTED_PACKAGES:
        record = intake_packages[package_id]
        if not isinstance(record, dict) or record.get("status") != "NOT_MEASURED":
            raise CollaboratorPackageError(f"{package_id} must remain NOT_MEASURED at this package baseline")
        if record.get("measurements") is not None or record.get("raw_data_files") != []:
            raise CollaboratorPackageError(f"{package_id} must not contain unreviewed sample data in the baseline intake")

    blocked = manifest.get("required_incomplete_configuration_statuses")
    if not isinstance(blocked, dict) or not blocked:
        raise CollaboratorPackageError("required_incomplete_configuration_statuses must be populated")
    for relative, expected_status in blocked.items():
        config = _load_json(_repo_file(root, relative, f"blocked config {relative}"), f"blocked config {relative}")
        if config.get("status") != expected_status or expected_status != "INCOMPLETE_NOT_AUTHORIZED":
            raise CollaboratorPackageError(f"{relative} must remain INCOMPLETE_NOT_AUTHORIZED")
        if relative.endswith("single_node_validation_template.json"):
            if config.get("model_authorized") is not False or config.get("sample_id") is not None:
                raise CollaboratorPackageError("default single-node validation template must remain unauthorized and sample-unassigned")

    review = manifest.get("review_requirements")
    if not isinstance(review, dict) or review.get("minimum_independent_reviewers") != 2:
        raise CollaboratorPackageError("at least two independent reviewers must be required")
    if review.get("distinct_affiliations_required") is not True or review.get("independent_of_data_generation") is not True:
        raise CollaboratorPackageError("reviewers must be independent and from distinct affiliations")
    if not isinstance(review.get("required_scopes"), list) or not review["required_scopes"]:
        raise CollaboratorPackageError("reviewer scope must be explicit")

    return {
        "schema_version": "TRIFLECT_SINGLE_NODE_COLLABORATOR_EVIDENCE_PACKAGE_REPORT_V0_1",
        "status": "PASS_PACKAGE_INVENTORY_FOR_REVIEW",
        "artifact_count": len(artifacts),
        "starter_csv_count": len(starters),
        "physical_characterization_package_count": len(packages),
        "intake_package_status": "NOT_MEASURED",
        "single_node_validation_template_status": "INCOMPLETE_NOT_AUTHORIZED",
        "physical_measurements_present": False,
        "authorizations": {
            "measurement_approved": False,
            "independent_review_completed": False,
            "physical_solver_authorized": False,
            "fabrication_authorized": False,
            "two_node_entanglement_claim_authorized": False,
        },
        "limitations": [
            "This result checks the collaborator documentation inventory and blank-template baseline only.",
            "It does not authenticate a sample, measurement, calibration record, facility, operator, or reviewer.",
            "It is not a physical measurement, independent scientific approval, solver authorization, fabrication release, or entanglement claim.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--repository-root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        manifest = _load_json(args.manifest, "collaborator package manifest")
        report = validate_package(manifest, args.repository_root)
    except (CollaboratorPackageError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "BLOCKED_COLLABORATOR_PACKAGE_INVENTORY", "reason": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

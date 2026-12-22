#!/usr/bin/env python3
"""Consolidate TRIFLECT physical-stack and 619 nm optical-input readiness.

This is an evidence-status gate, not an optical solver. It reads the existing
sample-intake, as-built stack, cross-section, material and process records. It
never promotes proposal/literature values to project measurements and never
authorizes fabrication.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.validate_asbuilt_3d_stack import AsBuiltStackError, validate as validate_asbuilt_stack
from tools.validate_asbuilt_stack_gap_register import (
    StackGapRegisterError,
    validate as validate_stack_gap_register,
)
from tools.validate_device_cross_section import (
    DeviceConfigError,
    load_validated_device_config,
)
from tools.validate_physical_characterization_intake import validate_data as validate_intake_data

INTAKE_PATH = Path("data/physical_characterization/intake_v0_1.json")
STACK_GAP_PATH = Path("config/asbuilt_stack_gap_register_v0_1.json")
ASBUILT_STACK_PATH = Path("config/asbuilt_3d_stack_template.json")
CROSS_SECTION_PATH = Path("config/device_cross_section_template.json")
SHARED_CONFIG_PATH = Path("config/design_assumptions.json")
MATERIALS_PATH = Path("config/material_properties_template.csv")
DBR_MATERIALS_PATH = Path("config/dbr_material_optical_constants_template.csv")
WAVEGUIDE_PROPOSAL_PATH = Path("config/proposed_sin_waveguide_619nm_v1.json")
PROCESS_REGISTER_PATH = Path("config/process_pdk_candidate_register_v0_1.json")
NOMINAL_PATH = Path("design/nominal_integration_design_v0_2.json")

TARGET_WAVELENGTH_NM = 619.0
TARGET_TEMPERATURE_K = (2.0, 4.0)
REQUIRED_MATERIALS = ("Si3N4", "SiO2", "Diamond", "AlN", "Ta2O5")
MATERIAL_COLUMNS = (
    "material", "role", "lambda_nm", "temperature_K",
    "crystal_orientation_or_film_process", "polarization_or_tensor_axis",
    "n_real", "k_imag", "uncertainty", "source_doi_or_url", "status",
)
MATERIAL_NUMERIC_COLUMNS = ("lambda_nm", "temperature_K", "n_real", "k_imag")
P0_PACKAGES = (
    "stack_and_interface_cross_section",
    "sem_afm_fib_morphology",
    "optical_constants_vs_wavelength_and_temperature",
)


class ReadinessInputError(ValueError):
    """Raised when a readiness input is malformed or self-contradictory."""


def read_json(root: Path, relative_path: Path) -> dict[str, Any]:
    path = root / relative_path
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ReadinessInputError(f"{relative_path.as_posix()}: {exc}") from exc
    if not isinstance(data, dict):
        raise ReadinessInputError(f"{relative_path.as_posix()} must contain a JSON object.")
    return data


def _number_or_none(value: Any, label: str) -> float | None:
    if value in (None, ""):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ReadinessInputError(f"{label} must be numeric or blank.") from exc
    if not math.isfinite(number):
        raise ReadinessInputError(f"{label} must be finite.")
    return number


def audit_material_rows(rows: list[dict[str, str]]) -> dict[str, Any]:
    """Audit material-row status and identify sample data matching the target.

    Literature/reference-only rows are reported but never count as project
    measurements. UNKNOWN rows must keep numeric optical values blank.
    """
    audited: list[dict[str, Any]] = []
    target_materials: set[str] = set()
    measurement_rows = 0
    reference_rows = 0
    unknown_rows = 0

    for index, row in enumerate(rows, start=2):
        material = str(row.get("material", "")).strip()
        if not material:
            continue
        status = str(row.get("status", "")).strip().upper()
        numbers = {
            field: _number_or_none(row.get(field, ""), f"material row {index} {field}")
            for field in MATERIAL_NUMERIC_COLUMNS
        }
        has_numeric = any(value is not None for value in numbers.values())

        if status.startswith("UNKNOWN"):
            if has_numeric:
                raise ReadinessInputError(
                    f"material row {index} ({material}): UNKNOWN rows must keep numeric fields blank."
                )
            unknown_rows += 1
        elif status in {"REFERENCE_ONLY_NOT_DEVICE_INPUT", "LITERATURE_REFERENCE_ONLY"}:
            if not str(row.get("source_doi_or_url", "")).strip():
                raise ReadinessInputError(
                    f"material row {index} ({material}): reference-only rows require a source."
                )
            if not str(row.get("crystal_orientation_or_film_process", "")).strip():
                raise ReadinessInputError(
                    f"material row {index} ({material}): reference-only rows require process/sample context."
                )
            reference_rows += 1
        elif status == "MEASURED_PROJECT_SAMPLE":
            required = (
                "lambda_nm", "temperature_K", "crystal_orientation_or_film_process",
                "polarization_or_tensor_axis", "n_real", "k_imag", "uncertainty",
                "source_doi_or_url",
            )
            absent = [field for field in required if not str(row.get(field, "")).strip()]
            if absent:
                raise ReadinessInputError(
                    f"material row {index} ({material}): measured rows are missing {absent}."
                )
            lam = numbers["lambda_nm"]
            temperature = numbers["temperature_K"]
            n_real = numbers["n_real"]
            k_imag = numbers["k_imag"]
            uncertainty = _number_or_none(row.get("uncertainty", ""), f"material row {index} uncertainty")
            if (lam is None or temperature is None or n_real is None or k_imag is None
                    or uncertainty is None):
                raise ReadinessInputError(f"material row {index} ({material}): measured numeric values are incomplete.")
            if lam <= 0 or temperature < 0 or n_real < 1.0 or k_imag < 0 or uncertainty < 0:
                raise ReadinessInputError(f"material row {index} ({material}): measured values are outside valid ranges.")
            measurement_rows += 1
            if (math.isclose(lam, TARGET_WAVELENGTH_NM, rel_tol=0.0, abs_tol=1e-6)
                    and TARGET_TEMPERATURE_K[0] <= temperature <= TARGET_TEMPERATURE_K[1]):
                target_materials.add(material)
        else:
            raise ReadinessInputError(
                f"material row {index} ({material}): unrecognised or missing status {status!r}."
            )

        row_matches_target = (
            status == "MEASURED_PROJECT_SAMPLE"
            and numbers["lambda_nm"] is not None
            and numbers["temperature_K"] is not None
            and math.isclose(numbers["lambda_nm"], TARGET_WAVELENGTH_NM, rel_tol=0.0, abs_tol=1e-6)
            and TARGET_TEMPERATURE_K[0] <= numbers["temperature_K"] <= TARGET_TEMPERATURE_K[1]
        )
        audited.append({
            "material": material,
            "role": str(row.get("role", "")),
            "status": status,
            "contains_numeric_data": has_numeric,
            "counts_as_target_measurement": row_matches_target,
        })

    missing_materials = sorted(set(REQUIRED_MATERIALS) - target_materials)
    return {
        "status": "PASS_INPUT_ROW_INTEGRITY" if not missing_materials else "BLOCKED_MISSING_TARGET_MATERIAL_DATA",
        "rows_checked": len(audited),
        "project_measurement_rows": measurement_rows,
        "reference_only_rows": reference_rows,
        "unknown_rows": unknown_rows,
        "target_matching_materials": sorted(target_materials),
        "required_materials_missing_619nm_2to4K_data": missing_materials,
        "rows": audited,
        "interpretation": (
            "Only MEASURED_PROJECT_SAMPLE rows at 619 nm and within 2–4 K count. "
            "Literature, reference-only and assumed proposal values do not count."
        ),
    }


def audit_material_file(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            columns = reader.fieldnames or []
            missing = [column for column in MATERIAL_COLUMNS if column not in columns]
            if missing:
                raise ReadinessInputError(f"material table is missing columns: {missing}")
            return audit_material_rows(list(reader))
    except OSError as exc:
        raise ReadinessInputError(f"{path}: {exc}") from exc


def audit_dbr_material_file(path: Path) -> dict[str, Any]:
    required = (
        "wavelength_nm", "temperature_K", "material", "n_real", "k_imag",
        "source_id", "sample_id", "uncertainty_n", "uncertainty_k",
    )
    try:
        with path.open("r", newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            columns = reader.fieldnames or []
            missing = [column for column in required if column not in columns]
            if missing:
                raise ReadinessInputError(f"DBR material table is missing columns: {missing}")
            rows = list(reader)
    except OSError as exc:
        raise ReadinessInputError(f"{path}: {exc}") from exc
    if not rows:
        return {
            "status": "BLOCKED_NO_DBR_SAMPLE_DATA",
            "rows_checked": 0,
            "materials_at_target": [],
            "interpretation": "DBR optical constants must be tied to the deposited coating run and witness coupon.",
        }
    materials_at_target: set[str] = set()
    for index, row in enumerate(rows, start=2):
        for field in required:
            if not str(row.get(field, "")).strip():
                raise ReadinessInputError(f"DBR material row {index}: {field} is required.")
        numeric = {
            field: _number_or_none(row.get(field, ""), f"DBR material row {index} {field}")
            for field in ("wavelength_nm", "temperature_K", "n_real", "k_imag", "uncertainty_n", "uncertainty_k")
        }
        if any(value is None for value in numeric.values()):
            raise ReadinessInputError(f"DBR material row {index}: numeric data are incomplete.")
        if (numeric["n_real"] < 1 or numeric["k_imag"] < 0
                or numeric["uncertainty_n"] < 0 or numeric["uncertainty_k"] < 0):
            raise ReadinessInputError(f"DBR material row {index}: optical constants/uncertainties are invalid.")
        if (math.isclose(numeric["wavelength_nm"], TARGET_WAVELENGTH_NM, rel_tol=0.0, abs_tol=1e-6)
                and TARGET_TEMPERATURE_K[0] <= numeric["temperature_K"] <= TARGET_TEMPERATURE_K[1]):
            materials_at_target.add(str(row["material"]).strip())
    missing = sorted({"SiO2", "Ta2O5"} - materials_at_target)
    return {
        "status": "PASS_DBR_SAMPLE_DATA" if not missing else "BLOCKED_INCOMPLETE_DBR_SAMPLE_DATA",
        "rows_checked": len(rows),
        "materials_at_target": sorted(materials_at_target),
        "required_materials_missing": missing,
        "interpretation": "DBR optical constants must be tied to the deposited coating run and witness coupon.",
    }


def audit_waveguide_proposal(proposal: dict[str, Any]) -> dict[str, Any]:
    expected_status = "ENGINEERING_PROPOSAL_NOT_MEASURED_OR_FABRICATED"
    if proposal.get("status") != expected_status:
        raise ReadinessInputError(
            "619 nm waveguide proposal status changed unexpectedly; review provenance before treating it as a candidate."
        )
    operating = proposal.get("operating_point") or {}
    geometry = proposal.get("geometry") or {}
    optical = proposal.get("optical_constants") or {}
    if float(operating.get("wavelength_nm", -1)) != TARGET_WAVELENGTH_NM:
        raise ReadinessInputError("619 nm proposal wavelength does not match the project target.")
    if operating.get("temperature_K") is not None:
        raise ReadinessInputError(
            "Proposal temperature must remain null until a sample operating point is supported by evidence."
        )
    if not str(optical.get("status", "")).startswith("ASSUMED_LOSSLESS_CONSTANT_VALUES"):
        raise ReadinessInputError("Proposal optical constants must remain explicitly labelled as assumptions.")
    if geometry.get("substrate_material") is not None:
        raise ReadinessInputError("Proposal substrate must remain unspecified until actual stack identity is known.")
    return {
        "status": "PROPOSAL_ONLY_NOT_DEVICE_INPUT",
        "design_id": proposal.get("design_id"),
        "wavelength_nm": operating["wavelength_nm"],
        "temperature_K": None,
        "candidate_core_width_nm": geometry.get("core_width_nm"),
        "candidate_core_height_nm": geometry.get("core_height_nm"),
        "assumed_core_n": optical.get("core_n_real"),
        "assumed_cladding_n": optical.get("cladding_n_real"),
        "assumed_indices_used_as_measurements": False,
        "substrate_identified": False,
        "interpretation": (
            "The existing 300 nm x 120 nm geometry remains a simulation-screened candidate. "
            "Its 2.04/1.457 lossless indices and symmetric SiO2 environment are not measured device inputs."
        ),
    }


def _check_asbuilt_stack(data: dict[str, Any]) -> dict[str, Any]:
    try:
        report = validate_asbuilt_stack(data)
    except (AsBuiltStackError, KeyError, TypeError, ValueError) as exc:
        return {"status": "BLOCKED", "reason": str(exc)}
    return {"status": "PASS_INPUT_CONTRACT", "report": report}


def _check_device_cross_section(path: Path, shared: dict[str, Any]) -> dict[str, Any]:
    try:
        cfg, digest = load_validated_device_config(path, shared)
    except (DeviceConfigError, KeyError, TypeError, ValueError, OSError) as exc:
        return {"status": "BLOCKED", "reason": str(exc)}
    return {
        "status": "PASS_REVIEWED_CROSS_SECTION_INPUT",
        "device_id": cfg.get("device_id"),
        "configuration_sha256": digest,
        "wavelength_nm": cfg["operating_point"]["wavelength_nm"],
        "temperature_K": cfg["operating_point"]["temperature_K"],
        "interpretation": "Input contract only; solver convergence and physical truth remain separate gates.",
    }


def _check_stack_gap_register(root: Path, register: dict[str, Any], intake: dict[str, Any]) -> dict[str, Any]:
    nominal = read_json(root, NOMINAL_PATH)
    try:
        report = validate_stack_gap_register(register, nominal, intake)
    except (StackGapRegisterError, KeyError, TypeError, ValueError) as exc:
        return {"status": "BLOCKED_REGISTER_INTEGRITY", "reason": str(exc)}
    return {"status": "PASS_NOMINAL_GAP_REGISTER_INTEGRITY", "report": report}


def _sample_identity_gaps(intake: dict[str, Any]) -> list[str]:
    identity = intake.get("sample_identity") or {}
    required = ("sample_id", "wafer_or_chip_id", "process_revision", "fabrication_run_id")
    return [field for field in required if not str(identity.get(field) or "").strip()]


def _audit_intake(intake: dict[str, Any]) -> dict[str, Any]:
    errors = validate_intake_data(intake)
    packages = intake.get("packages") or {}
    package_records = []
    for package_id, package in packages.items():
        package_records.append({
            "id": package_id,
            "status": package.get("status"),
            "priority": None,
        })
    measured = [item["id"] for item in package_records if item["status"] == "MEASURED"]
    unmeasured = [item["id"] for item in package_records if item["status"] != "MEASURED"]
    identity_gaps = _sample_identity_gaps(intake)
    if measured and identity_gaps:
        errors.append("Measured packages cannot be accepted until top-level sample identity is complete.")
    sample_id = (intake.get("sample_identity") or {}).get("sample_id")
    for package_id in measured:
        record = packages[package_id]
        if record.get("sample_id") != sample_id:
            errors.append(f"{package_id}: package sample_id does not match the top-level sample identity.")
    return {
        "status": "PASS_INTAKE_SCHEMA_AND_PROVENANCE_RULES" if not errors else "BLOCKED_INVALID_INTAKE",
        "package_count": len(packages),
        "measured_package_count": len(measured) if not errors else 0,
        "measured_package_ids": measured if not errors else [],
        "unmeasured_package_ids": unmeasured,
        "sample_identity_missing_fields": identity_gaps,
        "errors": errors,
    }


def _process_status(register: dict[str, Any]) -> dict[str, Any]:
    status = str(register.get("status", "UNKNOWN"))
    selected = status.startswith("PROCESS_SELECTED") or status == "CONTROLLED_PROCESS_SELECTED"
    return {
        "status": "PROCESS_SELECTED" if selected else "NOT_SELECTED",
        "register_status": status,
        "process_tracks": [
            {"id": item.get("id"), "status": item.get("status")}
            for item in register.get("process_tracks", []) if isinstance(item, dict)
        ],
        "interpretation": (
            "A candidate/process snapshot is not a controlled process selection; current layer and polarity questions remain open."
            if not selected else
            "A selected-process label was found; process-owner evidence and revision control still require independent review."
        ),
    }


def assess(root: Path = ROOT) -> dict[str, Any]:
    intake = read_json(root, INTAKE_PATH)
    stack_gap = read_json(root, STACK_GAP_PATH)
    asbuilt_template = read_json(root, ASBUILT_STACK_PATH)
    shared = read_json(root, SHARED_CONFIG_PATH)
    proposal = read_json(root, WAVEGUIDE_PROPOSAL_PATH)
    process_register = read_json(root, PROCESS_REGISTER_PATH)

    intake_check = _audit_intake(intake)
    gap_check = _check_stack_gap_register(root, stack_gap, intake)
    stack_check = _check_asbuilt_stack(asbuilt_template)
    cross_section_check = _check_device_cross_section(root / CROSS_SECTION_PATH, shared)

    material_file = root / MATERIALS_PATH
    try:
        material_check = audit_material_file(material_file)
    except ReadinessInputError as exc:
        material_check = {"status": "BLOCKED_INVALID_MATERIAL_INPUT", "reason": str(exc)}

    try:
        dbr_check = audit_dbr_material_file(root / DBR_MATERIALS_PATH)
    except ReadinessInputError as exc:
        dbr_check = {"status": "BLOCKED_INVALID_DBR_INPUT", "reason": str(exc)}

    try:
        proposal_check = audit_waveguide_proposal(proposal)
    except (ReadinessInputError, KeyError, TypeError, ValueError) as exc:
        proposal_check = {"status": "BLOCKED_PROPOSAL_PROVENANCE", "reason": str(exc)}

    process_check = _process_status(process_register)
    accepted_measured = set(intake_check.get("measured_package_ids", []))
    p0_missing = [package_id for package_id in P0_PACKAGES if package_id not in accepted_measured]
    material_missing = material_check.get("required_materials_missing_619nm_2to4K_data", list(REQUIRED_MATERIALS))
    blockers: list[dict[str, str]] = []

    if intake_check["status"] != "PASS_INTAKE_SCHEMA_AND_PROVENANCE_RULES":
        blockers.append({
            "id": "physical_characterization_intake_integrity",
            "priority": "P0",
            "reason": "; ".join(intake_check.get("errors", [])) or "Physical-characterisation intake is not valid.",
        })
    if intake_check["sample_identity_missing_fields"]:
        blockers.append({
            "id": "sample_identity",
            "priority": "P0",
            "reason": "No complete sample/wafer/chip/process identity is recorded.",
        })
    for package_id in p0_missing:
        blockers.append({
            "id": f"measurement:{package_id}",
            "priority": "P0",
            "reason": "Required physical-characterisation package is not marked MEASURED with complete provenance.",
        })
    if material_missing or material_check.get("status") != "PASS_INPUT_ROW_INTEGRITY":
        blockers.append({
            "id": "same_process_optical_constants",
            "priority": "P0",
            "reason": "Project-sample n/k data for all required material systems at 619 nm and 2–4 K are not established.",
        })
    if stack_check["status"] != "PASS_INPUT_CONTRACT":
        blockers.append({
            "id": "asbuilt_3d_stack",
            "priority": "P0",
            "reason": stack_check.get("reason", "Reviewed as-built 3-D stack contract is incomplete."),
        })
    if cross_section_check["status"] != "PASS_REVIEWED_CROSS_SECTION_INPUT":
        blockers.append({
            "id": "reviewed_sin_cross_section",
            "priority": "P0",
            "reason": cross_section_check.get("reason", "Reviewed SiN physical cross-section is incomplete."),
        })
    if gap_check["status"] != "PASS_NOMINAL_GAP_REGISTER_INTEGRITY":
        blockers.append({
            "id": "stack_gap_register",
            "priority": "P0",
            "reason": gap_check.get("reason", "Nominal-versus-as-built stack register needs review."),
        })
    if dbr_check["status"] != "PASS_DBR_SAMPLE_DATA":
        blockers.append({
            "id": "dbr_witness_coupon",
            "priority": "P1",
            "reason": "No sample/run-linked DBR optical-constant and thickness dataset is present.",
        })
    if process_check["status"] != "PROCESS_SELECTED":
        blockers.append({
            "id": "controlled_process_selection",
            "priority": "P1",
            "reason": "No controlled process/PDK revision has been selected and confirmed.",
        })
    if proposal_check["status"] != "PROPOSAL_ONLY_NOT_DEVICE_INPUT":
        blockers.append({
            "id": "619nm_waveguide_candidate_provenance",
            "priority": "P0",
            "reason": proposal_check.get("reason", "619 nm candidate proposal provenance is not valid."),
        })

    package_statuses = [
        {"id": item.get("id"), "status": item.get("status"), "priority": item.get("priority")}
        for item in (stack_gap.get("measurement_packages") or [])
        if isinstance(item, dict)
    ]

    return {
        "schema_version": "TRIFLECT_619NM_PHYSICAL_STACK_READINESS_V0_1",
        "status": "BLOCKED_PHYSICAL_STACK_AND_619NM_OPTICAL_READINESS" if blockers else "READY_FOR_INDEPENDENT_SOLVER_REVIEW_NOT_FABRICATION",
        "target": {
            "wavelength_nm": TARGET_WAVELENGTH_NM,
            "temperature_K_range": list(TARGET_TEMPERATURE_K),
            "classification": "PROJECT_TARGET_NOT_SAMPLE_MEASURED",
        },
        "readiness_layers": {
            "physical_sample_identity": "BLOCKED" if intake_check["sample_identity_missing_fields"] else "RECORDED_REQUIRES_REVIEW",
            "physical_characterisation": "BLOCKED" if p0_missing else "P0_PACKAGES_RECORDED_REQUIRES_REVIEW",
            "619nm_project_material_constants": "BLOCKED" if material_missing else "DATA_ROWS_PRESENT_REQUIRES_SOURCE_REVIEW",
            "reviewed_asbuilt_3d_stack": stack_check["status"],
            "reviewed_sin_cross_section": cross_section_check["status"],
            "controlled_process_selection": process_check["status"],
            "waveguide_geometry": "PROPOSAL_ONLY_NOT_DEVICE_INPUT",
        },
        "checks": {
            "intake": intake_check,
            "stack_gap_register": gap_check,
            "asbuilt_3d_stack": stack_check,
            "reviewed_sin_cross_section": cross_section_check,
            "material_properties": material_check,
            "dbr_material_properties": dbr_check,
            "619nm_waveguide_proposal": proposal_check,
            "process_pdk": process_check,
            "measurement_packages": package_statuses,
        },
        "blocker_count": len(blockers),
        "blockers": blockers,
        "next_evidence_required": [
            "Record one physical sample identity, wafer/chip ID, fabrication run and controlled process revision.",
            "Complete calibrated stack/interface cross-section and SEM/AFM/FIB morphology records with coordinate registration and uncertainty.",
            "Obtain same-process material n and k data with source, film/process identity, uncertainty and validity covering 619 nm and the selected 2–4 K operating temperature.",
            "Populate the reviewed device cross-section and as-built 3-D stack only from those source datasets; obtain independent geometry, material and sample-identity review.",
            "Resolve the actual substrate, top/bottom cladding, oxide window, diamond-to-SiN gap/bond layer, AlN attachment and DBR location.",
            "After input review, run mesh/domain-converged optical modes and appropriate complex-index/finite-stack electromagnetic modelling; compare against independent measurements.",
            "Resolve process-owner PDK revision, layer semantics, mask polarity and process-specific DRC separately before any fabrication release.",
        ],
        "authorization": {
            "device_specific_solver_run_authorized_by_this_report": False,
            "foundry_drc_signoff": False,
            "physical_mask_generation_authorized": False,
            "fabrication_authorized": False,
        },
        "interpretation": (
            "This report combines repository input gates. It does not perform an optical simulation, validate measurement truth, "
            "freeze the physical stack, select a foundry process, or authorize fabrication."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect-blocked", action="store_true")
    parser.add_argument("--output", type=Path, default=None,
                        help="optional path for the JSON readiness report.")
    args = parser.parse_args()
    try:
        report = assess()
    except (ReadinessInputError, OSError, KeyError, TypeError, ValueError) as exc:
        report = {
            "schema_version": "TRIFLECT_619NM_PHYSICAL_STACK_READINESS_V0_1",
            "status": "BLOCKED_INVALID_READINESS_INPUT",
            "reason": str(exc),
            "authorization": {
                "device_specific_solver_run_authorized_by_this_report": False,
                "foundry_drc_signoff": False,
                "physical_mask_generation_authorized": False,
                "fabrication_authorized": False,
            },
        }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    blocked = str(report.get("status", "")).startswith("BLOCKED")
    if args.expect_blocked:
        if not blocked:
            raise SystemExit("Readiness inputs are no longer blocked; review and update the CI expectation deliberately.")
        if any((report.get("authorization") or {}).values()):
            raise SystemExit("A blocked readiness report must not grant authorization.")
        print("PASS: incomplete sample-specific physical and 619 nm optical inputs remain fail-closed.")
        return 0
    return 2 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())

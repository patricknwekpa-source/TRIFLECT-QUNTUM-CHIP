#!/usr/bin/env python3
"""Validate the provenance envelope around a TRIFLECT single-node data handoff.

This preflight verifies sample identity, custody-record integrity, instrument
metadata, calibration-document hashes and the underlying ingestion QC manifest.
It never changes raw files, evidence statuses, solver permissions or readiness.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date, datetime
from pathlib import Path
from typing import Any
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.validate_single_node_data_ingestion import (
    DATASETS,
    IngestionError,
    build_report,
    safe_path,
)

DEFAULT_CONFIG = ROOT / "config" / "single_node_measurement_handoff_v0_1.json"


class HandoffError(ValueError):
    """Raised when the sample-linked handoff envelope is incomplete or invalid."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HandoffError(f"{label} is not readable JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise HandoffError(f"{label} must be a JSON object")
    return value


def required_text(record: dict[str, Any], key: str, label: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise HandoffError(f"{label}.{key} is required")
    return value.strip()


def verified_file(root: Path, path_value: Any, hash_value: Any, label: str) -> tuple[Path, str]:
    path = safe_path(root, path_value, label + ".path")
    if not path.is_file():
        raise HandoffError(f"{label} file does not exist")
    actual = sha256_file(path)
    if not isinstance(hash_value, str) or len(hash_value) != 64:
        raise HandoffError(f"{label}.sha256 must be a SHA-256 digest")
    if actual != hash_value.lower():
        raise HandoffError(f"{label}.sha256 does not match the referenced file")
    return path, actual


def parse_timestamp(value: Any, label: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise HandoffError(f"{label} is required")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise HandoffError(f"{label} must be ISO-8601") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise HandoffError(f"{label} must include a timezone")
    return parsed


def validate_custody_record(record: dict[str, Any], sample_id: str) -> dict[str, Any]:
    if record.get("schema_version") != "TRIFLECT_SAMPLE_CUSTODY_RECORD_V0_1":
        raise HandoffError("sample custody record has an unsupported schema_version")
    if required_text(record, "sample_id", "sample_custody_record") != sample_id:
        raise HandoffError("sample custody record sample_id does not match the handoff")
    wafer_id = required_text(record, "wafer_or_chip_id", "sample_custody_record")
    process_revision = required_text(record, "process_revision", "sample_custody_record")
    events = record.get("custody_events")
    if not isinstance(events, list) or not events:
        raise HandoffError("sample_custody_record.custody_events must contain at least one event")
    previous: datetime | None = None
    checked_events = []
    for index, event in enumerate(events):
        label = f"sample_custody_record.custody_events[{index}]"
        if not isinstance(event, dict):
            raise HandoffError(f"{label} must be an object")
        timestamp = parse_timestamp(event.get("timestamp_utc"), label + ".timestamp_utc")
        for key in ("event_code", "from_role", "to_role", "record_reference"):
            required_text(event, key, label)
        if previous is not None and timestamp < previous:
            raise HandoffError("custody events must be listed in chronological order")
        previous = timestamp
        checked_events.append({
            "timestamp_utc": timestamp.isoformat(),
            "event_code": event["event_code"],
            "from_role": event["from_role"],
            "to_role": event["to_role"],
            "record_reference": event["record_reference"],
        })
    return {
        "sample_id": sample_id,
        "wafer_or_chip_id": wafer_id,
        "process_revision": process_revision,
        "custody_event_count": len(checked_events),
        "custody_events": checked_events,
    }


def validate_handoff(config: dict[str, Any], root: Path) -> dict[str, Any]:
    """Validate a complete provenance envelope without staging or modifying data."""
    blockers: list[str] = []
    if config.get("schema_version") != "TRIFLECT_SINGLE_NODE_MEASUREMENT_HANDOFF_V0_1":
        raise HandoffError("unsupported handoff schema_version")
    if config.get("status") != "READY_FOR_REVIEW":
        raise HandoffError("status must be READY_FOR_REVIEW; the blank template remains blocked")
    sample_id = required_text(config, "sample_id", "handoff")

    ingestion_path, ingestion_hash = verified_file(
        root, config.get("ingestion_manifest_path"), config.get("ingestion_manifest_sha256"),
        "ingestion_manifest",
    )
    ingestion = load_json(ingestion_path, "ingestion_manifest")
    if ingestion.get("sample_id") != sample_id:
        raise HandoffError("ingestion manifest sample_id does not match handoff sample_id")
    ingestion_report = build_report(ingestion, root, root / "build" / "single_node_ingestion", write=False)
    if ingestion_report.get("status") != "PASS_QC_FOR_REVIEW":
        reasons = ingestion_report.get("blockers") or ["ingestion preflight did not pass"]
        raise HandoffError("ingestion QC is blocked: " + "; ".join(reasons[:10]))

    custody_path, custody_hash = verified_file(
        root, config.get("sample_custody_record_path"), config.get("sample_custody_record_sha256"),
        "sample_custody_record",
    )
    custody = validate_custody_record(load_json(custody_path, "sample_custody_record"), sample_id)

    records = config.get("datasets")
    if not isinstance(records, dict) or set(records) != set(DATASETS):
        raise HandoffError("handoff datasets must contain exactly the five required dataset records")

    dataset_report: dict[str, Any] = {}
    source_paths: set[Path] = set()
    for name in DATASETS:
        item = records.get(name)
        label = "datasets." + name
        if not isinstance(item, dict):
            raise HandoffError(label + " is required")
        instrument_model = required_text(item, "instrument_model", label)
        instrument_serial_id = required_text(item, "instrument_serial_id", label)
        software_version = required_text(item, "acquisition_software_version", label)
        calibration_id = required_text(item, "calibration_id", label)

        calibration = ingestion["datasets"][name]["calibration"]
        if calibration_id != calibration["calibration_id"]:
            raise HandoffError(label + ".calibration_id does not match the ingestion manifest")
        calibration_path, calibration_hash = verified_file(
            root, item.get("calibration_record_path"), item.get("calibration_record_sha256"),
            label + ".calibration_record",
        )

        acquired = parse_timestamp(ingestion["datasets"][name]["acquired_utc"], label + ".acquired_utc")
        try:
            calibrated_on = date.fromisoformat(calibration["calibration_date"])
        except (KeyError, TypeError, ValueError) as exc:
            raise HandoffError(label + " has an invalid calibration_date") from exc
        if calibrated_on > acquired.date():
            raise HandoffError(label + " calibration date is later than acquisition date")

        raw_path = safe_path(root, ingestion["datasets"][name]["source_path"], label + ".source_path")
        if raw_path in source_paths:
            raise HandoffError("one raw CSV path cannot represent multiple measurement datasets")
        source_paths.add(raw_path)

        dataset_report[name] = {
            "dataset_id": ingestion["datasets"][name]["dataset_id"],
            "source_path": ingestion["datasets"][name]["source_path"],
            "source_sha256": ingestion["datasets"][name]["source_sha256"],
            "instrument_id": ingestion["datasets"][name]["instrument_id"],
            "instrument_model": instrument_model,
            "instrument_serial_id": instrument_serial_id,
            "operator_id": ingestion["datasets"][name]["operator_id"],
            "acquisition_software_version": software_version,
            "calibration_id": calibration_id,
            "calibration_record_path": item["calibration_record_path"],
            "calibration_record_sha256": calibration_hash,
            "calibration_date": calibration["calibration_date"],
            "acquired_utc": ingestion["datasets"][name]["acquired_utc"],
            "row_count": ingestion_report["datasets"][name]["row_count"],
        }

    return {
        "schema_version": "TRIFLECT_SINGLE_NODE_MEASUREMENT_HANDOFF_REPORT_V0_1",
        "status": "PASS_HANDOFF_FOR_INDEPENDENT_REVIEW",
        "sample_custody": custody,
        "sample_custody_record_path": config["sample_custody_record_path"],
        "sample_custody_record_sha256": custody_hash,
        "ingestion_manifest_path": config["ingestion_manifest_path"],
        "ingestion_manifest_sha256": ingestion_hash,
        "ingestion_qc_status": ingestion_report["status"],
        "dataset_count_validated": len(dataset_report),
        "datasets": dataset_report,
        "blockers": blockers,
        "authorizations": {
            "measurement_approved": False,
            "independent_review_completed": False,
            "evidence_status_promoted": False,
            "analysis_or_solver_authorized": False,
            "fabrication_authorized": False,
            "two_node_entanglement_claim_authorized": False,
        },
        "limitations": [
            "This is a provenance-envelope preflight; it does not authenticate instruments, calibration certificates, custody records or operator qualifications.",
            "Calibration evidence files are hash-checked but not interpreted or independently authenticated.",
            "A pass only means the handoff is structurally ready for independent review.",
            "No raw measurements are modified, staged or promoted by this validator.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--evidence-root", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path, default=ROOT / "build" / "single_node_handoff" / "report.json")
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    try:
        config = load_json(args.config, "handoff config")
        report = validate_handoff(config, args.evidence_root.resolve())
    except (OSError, HandoffError, IngestionError, KeyError, TypeError) as exc:
        report = {
            "schema_version": "TRIFLECT_SINGLE_NODE_MEASUREMENT_HANDOFF_REPORT_V0_1",
            "status": "BLOCKED",
            "blockers": [str(exc)],
            "authorizations": {
                "measurement_approved": False,
                "independent_review_completed": False,
                "evidence_status_promoted": False,
                "analysis_or_solver_authorized": False,
                "fabrication_authorized": False,
                "two_node_entanglement_claim_authorized": False,
            },
        }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "dataset_count_validated": report.get("dataset_count_validated", 0),
        "blocker_count": len(report.get("blockers", [])),
    }, indent=2))
    if args.expect_blocked:
        if report["status"] != "BLOCKED":
            raise SystemExit("Incomplete measurement handoff template unexpectedly passed.")
        print("PASS: blank measurement handoff template remains blocked.")
        return 0
    return 0 if report["status"] == "PASS_HANDOFF_FOR_INDEPENDENT_REVIEW" else 2


if __name__ == "__main__":
    raise SystemExit(main())

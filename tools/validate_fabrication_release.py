#!/usr/bin/env python3
"""Validate documented foundry release evidence without running DRC/LVS.

This tool verifies presence, hashes and sign-off metadata for a reviewed PDK,
physical GDS, layer map and external reports. It cannot establish that reports
are genuine or substitute for running the foundry's own sign-off tools.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "fabrication_release_template.json"


class FabricationReleaseError(ValueError):
    """Raised when fabrication-release evidence is incomplete or inconsistent."""


def digest_file(relative_path: str) -> str:
    candidate = (ROOT / relative_path).resolve()
    if ROOT.resolve() not in candidate.parents:
        raise FabricationReleaseError("Evidence paths must resolve inside the repository.")
    if not candidate.is_file():
        raise FabricationReleaseError(f"Evidence file does not exist: {relative_path}")
    return hashlib.sha256(candidate.read_bytes()).hexdigest()


def require_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FabricationReleaseError(f"{name} is required.")
    return value.strip()


def require_file_hash(path_value: Any, hash_value: Any, name: str) -> str:
    path_text = require_text(path_value, f"{name}.path")
    expected = require_text(hash_value, f"{name}.sha256")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
        raise FabricationReleaseError(f"{name}.sha256 must be 64 hexadecimal characters.")
    actual = digest_file(path_text)
    if actual.lower() != expected.lower():
        raise FabricationReleaseError(f"{name} SHA-256 does not match the supplied evidence file.")
    return actual


def validate(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_FABRICATION_RELEASE_INPUT":
        raise FabricationReleaseError("status must be REVIEWED_FABRICATION_RELEASE_INPUT.")
    if config.get("fabrication_release_authorized") is not True:
        raise FabricationReleaseError("fabrication_release_authorized must be true after formal approval.")

    foundry = config.get("foundry") or {}
    for key in ("organization", "process_name", "pdk_name", "pdk_version", "official_pdk_source_url"):
        require_text(foundry.get(key), f"foundry.{key}")
    if not str(foundry["official_pdk_source_url"]).startswith("https://"):
        raise FabricationReleaseError("The official PDK source must be an HTTPS URL.")
    pdk_digest = require_file_hash(foundry.get("pdk_archive_path"), foundry.get("pdk_archive_sha256"), "foundry.pdk_archive")

    layout = config.get("physical_layout") or {}
    for key in ("grid_nm", "die_size_um", "package_and_cryogenic_interconnect_review"):
        if layout.get(key) in (None, "", [], {}):
            raise FabricationReleaseError(f"physical_layout.{key} is required.")
    if float(layout["grid_nm"]) <= 0:
        raise FabricationReleaseError("physical_layout.grid_nm must be positive.")
    die_size = layout["die_size_um"]
    if not isinstance(die_size, list) or len(die_size) != 2 or any(float(v) <= 0 for v in die_size):
        raise FabricationReleaseError("physical_layout.die_size_um must contain positive [x,y] dimensions.")
    gds_digest = require_file_hash(layout.get("gds_path"), layout.get("gds_sha256"), "physical_layout.gds")
    layer_digest = require_file_hash(layout.get("layer_map_path"), layout.get("layer_map_sha256"), "physical_layout.layer_map")

    reports = config.get("signoff_reports") or {}
    for name, status_field in (("drc", "drc_status"), ("lvs", "lvs_status")):
        prefix = f"{name}_report"
        require_file_hash(reports.get(f"{prefix}_path"), reports.get(f"{prefix}_sha256"), prefix)
        url = require_text(reports.get(f"{prefix}_source_url"), f"{prefix}.source_url")
        if not url.startswith("https://"):
            raise FabricationReleaseError(f"{prefix}.source_url must be HTTPS.")
        if reports.get(status_field) != "PASS":
            raise FabricationReleaseError(f"{status_field} must be PASS.")
    drc_count = reports.get("drc_error_count")
    if isinstance(drc_count, bool) or not isinstance(drc_count, int) or drc_count != 0:
        raise FabricationReleaseError("drc_error_count must be exactly zero in the official DRC report.")
    require_file_hash(
        reports.get("erc_or_reliability_report_path"),
        reports.get("erc_or_reliability_report_sha256"),
        "erc_or_reliability_report"
    )
    erc_url = require_text(reports.get("erc_or_reliability_source_url"), "erc_or_reliability_report.source_url")
    if not erc_url.startswith("https://"):
        raise FabricationReleaseError("erc_or_reliability_report.source_url must be HTTPS.")

    review = config.get("review") or {}
    for key in ("layout_reviewed", "process_compatibility_reviewed", "packaging_reviewed",
                "cryogenic_reviewed", "independent_signoff_reviewed"):
        if review.get(key) is not True:
            raise FabricationReleaseError(f"review.{key} must be true.")
    for key in ("reviewer_roles", "review_date", "review_record"):
        require_text(review.get(key), f"review.{key}")
    authorization = config.get("release_authorization") or {}
    for key in ("project_owner_approval_record", "foundry_or_process_owner_acceptance_record",
                "authorized_release_identifier"):
        require_text(authorization.get(key), f"release_authorization.{key}")
    require_file_hash(
        authorization.get("project_owner_approval_record_path"),
        authorization.get("project_owner_approval_record_sha256"),
        "release_authorization.project_owner_approval_record"
    )
    require_file_hash(
        authorization.get("foundry_acceptance_record_path"),
        authorization.get("foundry_acceptance_record_sha256"),
        "release_authorization.foundry_acceptance_record"
    )

    return {
        "status": "PASS_DOCUMENTED_FABRICATION_RELEASE_EVIDENCE",
        "fabrication_release_authorized": True,
        "foundry": foundry,
        "verified_sha256": {
            "pdk_archive": pdk_digest,
            "physical_gds": gds_digest,
            "layer_map": layer_digest,
        },
        "signoff_report_files_hash_verified": True,
        "interpretation": (
            "Local file hashes and declared sign-off metadata are internally consistent. "
            "This software does not authenticate the issuing foundry, execute DRC/LVS or independently authorize fabrication."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    config = json.loads(raw.decode("utf-8"))
    try:
        report = validate(config)
    except (FabricationReleaseError, KeyError, TypeError, ValueError, OSError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_FABRICATION_RELEASE_TEMPLATE",
                "reason": str(exc),
                "simulation_executed": False,
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_FABRICATION_RELEASE_EVIDENCE",
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected fabrication release template to remain blocked.")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Fail-closed checker for process-specific TRIFLECT fabrication inputs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "config" / "fabrication_parameters_template.json"

REQUIRED_FIELDS = {
    "process": [
        "foundry_or_facility", "process_name", "pdk_name", "pdk_version",
        "design_rule_deck", "layer_map", "approved_stack_file",
    ],
    "device": [
        "die_size_um", "scribe_width_um", "alignment_mark_spec",
        "substrate", "top_cladding", "bottom_cladding",
    ],
}
REQUIRED_APPROVALS = [
    "full_vector_waveguide_model_reviewed",
    "diamond_cavity_geometry_reviewed",
    "aln_actuator_geometry_reviewed",
    "diamond_sin_interface_reviewed",
    "process_drc_passed",
    "process_lvs_or_connectivity_reviewed",
]


def validate(parameters: dict[str, Any]) -> dict[str, Any]:
    missing: list[str] = []
    for section, keys in REQUIRED_FIELDS.items():
        values = parameters.get(section)
        if not isinstance(values, dict):
            missing.extend(f"{section}.{key}" for key in keys)
            continue
        for key in keys:
            value = values.get(key)
            if value is None or value == "" or value == [] or value == {}:
                missing.append(f"{section}.{key}")

    requirements = parameters.get("requirements")
    if not isinstance(requirements, dict):
        missing.extend(f"requirements.{key}" for key in REQUIRED_APPROVALS)
    else:
        for key in REQUIRED_APPROVALS:
            # Absence, false, and truthy non-boolean values all remain blocked.
            if requirements.get(key) is not True:
                missing.append(f"requirements.{key}")

    return {
        "status": "READY_FOR_PROCESS_REVIEW" if not missing else "BLOCKED_NOT_FABRICATION_READY",
        "missing_or_unapproved": missing,
        "process_review_ready": not missing,
        "not_for_fabrication": True,
        "fabrication_authorized": False,
        "message": (
            "READY_FOR_PROCESS_REVIEW means only that required input fields and review flags are populated. "
            "This checker does not authenticate reviews, perform foundry DRC/LVS, or authorize fabrication."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", type=Path, default=DEFAULT)
    parser.add_argument(
        "--require-ready", action="store_true",
        help="return exit code 2 when required inputs or review flags are incomplete",
    )
    args = parser.parse_args()
    parameters = json.loads(args.parameters.read_text(encoding="utf-8"))
    if not isinstance(parameters, dict):
        raise SystemExit("Fabrication parameters must be a JSON object.")
    report = validate(parameters)
    print(json.dumps(report, indent=2))
    return 2 if args.require_ready and report["missing_or_unapproved"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

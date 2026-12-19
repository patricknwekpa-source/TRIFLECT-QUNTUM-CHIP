#!/usr/bin/env python3
"""Fail-closed checker for process-specific TRIFLECT fabrication inputs."""
from __future__ import annotations
import argparse, json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DEFAULT=ROOT/"config"/"fabrication_parameters_template.json"

def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters",type=Path,default=DEFAULT)
    parser.add_argument("--require-ready",action="store_true",
                        help="return exit code 2 when fabrication inputs are incomplete")
    args=parser.parse_args()
    p=json.loads(args.parameters.read_text(encoding="utf-8"))
    missing=[]
    for section, keys in {
        "process":["foundry_or_facility","process_name","pdk_name","pdk_version","design_rule_deck","layer_map","approved_stack_file"],
        "device":["die_size_um","scribe_width_um","alignment_mark_spec","substrate","top_cladding","bottom_cladding"]
    }.items():
        for key in keys:
            if p.get(section,{}).get(key) in (None,"",[],{}):
                missing.append(f"{section}.{key}")
    for key,value in p.get("requirements",{}).items():
        if value is not True:
            missing.append(f"requirements.{key}")
    report={
        "status":"READY_FOR_PROCESS_REVIEW" if not missing else "BLOCKED_NOT_FABRICATION_READY",
        "missing_or_unapproved":missing,
        "not_for_fabrication":bool(missing),
        "message":"This checker reports only completion of required inputs and review flags. It does not perform foundry DRC/LVS or certify fabrication."
    }
    print(json.dumps(report,indent=2))
    return 2 if args.require_ready and missing else 0

if __name__=="__main__":
    raise SystemExit(main())

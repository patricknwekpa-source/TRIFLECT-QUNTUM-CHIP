#!/usr/bin/env python3
"""Check that missing physical inputs correctly block device-specific outputs."""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args,cwd=ROOT,text=True,capture_output=True,check=False)

def main() -> int:
    gate=run([sys.executable,"gds/check_fabrication_inputs.py"])
    if gate.returncode!=0: raise RuntimeError(gate.stderr)
    report=json.loads(gate.stdout)
    assert report["status"]=="BLOCKED_NOT_FABRICATION_READY"
    assert report["not_for_fabrication"] is True
    aln=run([sys.executable,"simulations/aln_actuator_first_order.py"])
    assert aln.returncode==2 and "BLOCKED_MISSING_INPUTS" in aln.stdout
    cavity=run([sys.executable,"gds/generate_nanobeam_pattern.py","--parameters","config/diamond_cavity_template.json"])
    assert cavity.returncode!=0
    assert "BLOCKED - missing/unreviewed cavity geometry" in cavity.stderr or "BLOCKED - missing/unreviewed cavity geometry" in cavity.stdout
    sin=run([sys.executable,"gds/generate_sin_photonic_test_layout.py","--parameters","config/sin_photonic_layout_template.json"])
    assert sin.returncode!=0
    assert "BLOCKED - complete sourced geometry" in sin.stderr or "BLOCKED - complete sourced geometry" in sin.stdout
    print("Design-gate checks passed: incomplete fabrication, AlN, cavity and SiN inputs remain blocked.")
    print("No physical geometry or actuator result was invented from unknown inputs.")
    return 0

if __name__=="__main__":
    raise SystemExit(main())

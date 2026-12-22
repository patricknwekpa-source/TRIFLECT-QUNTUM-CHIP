#!/usr/bin/env python3
"""Check that missing physical inputs correctly block device-specific outputs."""
from __future__ import annotations
import json
import subprocess
import tempfile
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
    # Regression: all process/device identity fields may be complete, but
    # omitted review gates must still block process-review readiness.
    with tempfile.TemporaryDirectory(prefix="triflect-gate-") as tmp:
        complete = {
            "process": {
                "foundry_or_facility": "TEST_ONLY",
                "process_name": "TEST_ONLY",
                "pdk_name": "TEST_ONLY",
                "pdk_version": "TEST_ONLY",
                "design_rule_deck": "TEST_ONLY",
                "layer_map": "TEST_ONLY",
                "approved_stack_file": "TEST_ONLY",
            },
            "device": {
                "die_size_um": [100, 100],
                "scribe_width_um": 50,
                "alignment_mark_spec": "TEST_ONLY",
                "substrate": "TEST_ONLY",
                "top_cladding": "TEST_ONLY",
                "bottom_cladding": "TEST_ONLY",
            },
            "requirements": {},
        }
        config_path = Path(tmp) / "missing_review_flags.json"
        config_path.write_text(json.dumps(complete), encoding="utf-8")
        incomplete = run([sys.executable, "gds/check_fabrication_inputs.py", "--parameters", str(config_path)])
        assert incomplete.returncode == 0
        report = json.loads(incomplete.stdout)
        assert report["status"] == "BLOCKED_NOT_FABRICATION_READY"
        assert "requirements.process_drc_passed" in report["missing_or_unapproved"]
        assert "requirements.process_lvs_or_connectivity_reviewed" in report["missing_or_unapproved"]
        assert report["not_for_fabrication"] is True
        assert report["fabrication_authorized"] is False

        complete["requirements"] = {
            "full_vector_waveguide_model_reviewed": True,
            "diamond_cavity_geometry_reviewed": True,
            "aln_actuator_geometry_reviewed": True,
            "diamond_sin_interface_reviewed": True,
            "process_drc_passed": True,
            "process_lvs_or_connectivity_reviewed": True,
        }
        config_path.write_text(json.dumps(complete), encoding="utf-8")
        populated = run([sys.executable, "gds/check_fabrication_inputs.py", "--parameters", str(config_path)])
        assert populated.returncode == 0
        populated_report = json.loads(populated.stdout)
        assert populated_report["status"] == "READY_FOR_PROCESS_REVIEW"
        assert populated_report["process_review_ready"] is True
        assert populated_report["not_for_fabrication"] is True
        assert populated_report["fabrication_authorized"] is False

    print("Design-gate checks passed: incomplete fabrication, AlN, cavity and SiN inputs remain blocked.")
    print("Missing mandatory review flags block readiness; populated checklist never authorizes fabrication.")
    print("Missing mandatory review flags also block process-review readiness.")
    print("No physical geometry or actuator result was invented from unknown inputs.")
    return 0

if __name__=="__main__":
    raise SystemExit(main())

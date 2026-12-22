#!/usr/bin/env python3
"""Regression tests for source-derived SiN200 cross-section/rule screening."""
from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "config" / "process_pdk_candidate_register_v0_1.json"
SCRIPT = ROOT / "tools" / "sin200_candidate_design_rule_screen.py"

def main() -> int:
    result = subprocess.run([sys.executable, str(SCRIPT), "--register", str(REGISTER)],
                            cwd=ROOT, capture_output=True, text=True, check=True)
    report = json.loads(result.stdout)
    assert report["status"] == "SOURCE_DATA_SCREEN_ONLY_NOT_LAYOUT_DRC"
    profiles = {x["name"]: x for x in report["cross_section_profiles"]}
    assert set(profiles) == {"strip_520nm", "strip_638nm", "strip_780nm"}
    p638 = profiles["strip_638nm"]
    assert p638["published_core_width_nm"] == 360.0
    assert p638["published_minimum_bend_radius_um"] == 40.0
    assert p638["absolute_minimum_width_rule"]["threshold_nm"] == 200.0
    assert p638["absolute_minimum_width_rule"]["margin_nm"] == 160.0
    assert p638["conditional_long_feature_rule"]["threshold_nm"] == 350.0
    assert p638["conditional_long_feature_rule"]["nominal_margin_nm"] == 10.0
    assert p638["conditional_long_feature_rule"]["status"].startswith("NOMINALLY_ABOVE")
    assert profiles["strip_520nm"]["conditional_long_feature_rule"]["status"].startswith("SHAPE_CONTEXT_REQUIRED")
    assert profiles["strip_780nm"]["conditional_long_feature_rule"]["nominal_margin_nm"] == 150.0
    target = report["target_wavelength_assessment"]
    assert target["target_nm"] == 619.0
    assert target["inside_documented_sweep"] is True
    assert target["distance_from_lower_sweep_boundary_nm"] == 1.0
    assert target["has_exact_named_cross_section"] is False
    assert target["status"] == "WITHIN_MODEL_SWEEP_NEAR_LOWER_BOUND_NO_NAMED_PROFILE"
    assert report["layout_checks"]["KLayout_pre_drc_run"] == "NOT_RUN"
    assert report["layout_checks"]["foundry_full_drc"] == "NOT_RUN"
    assert report["release_boundary"]["process_selected"] is False
    assert report["release_boundary"]["physical_mask_generation_authorized"] is False
    assert report["release_boundary"]["fabrication_authorized"] is False
    assert report["release_boundary"]["not_for_fabrication"] is True
    print("PASS: SiN200 source profiles and width/bend rules are cross-checked.")
    print("PASS: conditional DRC remains shape-context dependent; no GDS DRC is claimed.")
    print("PASS: 619 nm is in the documented sweep but has no exact named cross-section.")
    print("PASS: no mask generation or fabrication release gate is opened.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Screen published CORNERSTONE SiN200 cross-sections against source rule metadata.

This is a source-data consistency and geometry-screening aid only. It does not
run KLayout, evaluate a TRIFLECT GDS, or provide foundry DRC sign-off.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTER = ROOT / "config" / "process_pdk_candidate_register_v0_1.json"

def build_report(record: dict[str, Any]) -> dict[str, Any]:
    track = next((item for item in record.get("process_tracks", []) if item.get("id") == "SIN_ROUTING"), None)
    if track is None:
        raise ValueError("SIN_ROUTING process track is missing.")
    rules = (track.get("layer_map_audit") or {}).get("rules", [])
    rule = next((item for item in rules if item.get("layer") == "203/0"), None)
    if rule is None:
        raise ValueError("Source rule record for SiN layer 203/0 is missing.")
    absolute_min = float(rule["minimum_width_um"])
    long_min = float(rule["long_feature_width_um"])
    scale = float(rule["long_feature_scale_um"])
    profiles = track.get("source_cross_sections") or []
    if not profiles:
        raise ValueError("No source cross-section profiles are recorded.")
    screened = []
    for profile in profiles:
        if profile.get("layer") != "203/0":
            continue
        width = float(profile["width_um"])
        absolute_margin = (width - absolute_min) * 1000.0
        conditional_margin = (width - long_min) * 1000.0
        screened.append({
            "name": profile["name"],
            "nominal_reference_wavelength_nm": int(profile["wavelength_nm"]),
            "published_core_width_nm": round(width * 1000.0, 3),
            "published_minimum_bend_radius_um": float(profile["minimum_bend_radius_um"]),
            "source_layer": profile["layer"],
            "absolute_minimum_width_rule": {
                "threshold_nm": round(absolute_min * 1000.0, 3),
                "margin_nm": round(absolute_margin, 3),
                "status": "ABOVE_THRESHOLD" if absolute_margin >= 0 else "BELOW_THRESHOLD",
            },
            "conditional_long_feature_rule": {
                "threshold_nm": round(long_min * 1000.0, 3),
                "feature_scale_um": scale,
                "nominal_margin_nm": round(conditional_margin, 3),
                "status": (
                    "NOMINALLY_ABOVE_THRESHOLD_SHAPE_CONTEXT_STILL_REQUIRED"
                    if conditional_margin >= 0
                    else "SHAPE_CONTEXT_REQUIRED_CANNOT_CLASSIFY_FROM_WIDTH_ALONE"
                ),
                "note": "Source DRC uses polygon area/perimeter context; cross-section width alone cannot determine whether this conditional check is triggered.",
            },
            "spacing_and_enclosure": "NOT_ASSESSED_NO_TRIFLECT_LAYOUT_GEOMETRY",
        })
    wa = track.get("wavelength_assessment") or {}
    lower, upper = [float(x) for x in wa["documented_straight_bend_taper_sweep_nm"]]
    target = float(wa["project_target_nm"])
    inside = lower <= target <= upper
    named = any(int(p["wavelength_nm"]) == int(target) for p in profiles)
    return {
        "schema_version": "TRIFLECT_SIN200_CANDIDATE_RULE_SCREEN_V0_1",
        "status": "SOURCE_DATA_SCREEN_ONLY_NOT_LAYOUT_DRC",
        "candidate": track.get("candidate"),
        "source_commit": (track.get("official_pdk_source_snapshot") or {}).get("commit_sha"),
        "cross_section_profiles": screened,
        "target_wavelength_assessment": {
            "target_nm": target,
            "documented_model_sweep_nm": [lower, upper],
            "inside_documented_sweep": inside,
            "distance_from_lower_sweep_boundary_nm": round(target - lower, 6),
            "has_exact_named_cross_section": named,
            "status": (
                "WITHIN_MODEL_SWEEP_NEAR_LOWER_BOUND_NO_NAMED_PROFILE"
                if inside and not named else "OUTSIDE_MODEL_SWEEP" if not inside else "NAMED_PROFILE_AVAILABLE"
            ),
        },
        "layout_checks": {
            "minimum_space": "NOT_ASSESSED",
            "mask_polarity": "NOT_CONFIRMED",
            "spacing_enclosure_overlay": "NOT_ASSESSED",
            "KLayout_pre_drc_run": "NOT_RUN",
            "foundry_full_drc": "NOT_RUN",
        },
        "release_boundary": {
            "process_selected": False,
            "physical_mask_generation_authorized": False,
            "fabrication_authorized": False,
            "not_for_fabrication": True,
        },
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", type=Path, default=DEFAULT_REGISTER)
    args = parser.parse_args()
    try:
        record = json.loads(args.register.read_text(encoding="utf-8"))
        output = build_report(record)
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(json.dumps({"status": "ERROR", "reason": str(exc)}, indent=2))
        return 2
    print(json.dumps(output, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Generate a dimensioned 2-D nanobeam hole-pattern GDS from reviewed inputs.

Geometry generation only. Output remains NOT_FOR_FABRICATION until a process/PDK
and design review exist. This script does not calculate resonance, Q or Purcell.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import gdstk

REQUIRED = [
    "beam_width_nm", "beam_length_nm", "membrane_thickness_nm", "lattice_period_nm",
    "hole_radius_nm", "hole_count_each_side", "hole_shape", "period_scale_factors",
]


def numeric(value: Any, name: str = "dimension") -> float:
    if isinstance(value, dict) and "value" in value:
        value = value["value"]
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number, not a boolean.")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite number.") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite.")
    return result


def validate_parameters(p: dict[str, Any]) -> dict[str, Any]:
    missing = [key for key in REQUIRED if p.get(key) in (None, "", [], {})]
    if p.get("geometry_reviewed") is not True:
        missing.append("geometry_reviewed must be true after a documented geometry review")
    if missing:
        raise ValueError("missing/unreviewed cavity geometry: " + ", ".join(missing))
    if p["hole_shape"] != "circular":
        raise ValueError("Only circular holes are implemented; choose circular or extend the geometry model.")

    width = numeric(p["beam_width_nm"], "beam_width_nm")
    length = numeric(p["beam_length_nm"], "beam_length_nm")
    thickness = numeric(p["membrane_thickness_nm"], "membrane_thickness_nm")
    pitch = numeric(p["lattice_period_nm"], "lattice_period_nm")
    radius = numeric(p["hole_radius_nm"], "hole_radius_nm")

    count_raw = p["hole_count_each_side"]
    count_value = numeric(count_raw, "hole_count_each_side")
    if not count_value.is_integer():
        raise ValueError("hole_count_each_side must be an integer.")
    count = int(count_value)

    if min(width, length, thickness, pitch, radius) <= 0 or count < 1:
        raise ValueError("All dimensions must be positive and hole count >= 1.")
    if 2 * radius >= width:
        raise ValueError("Hole diameter must be smaller than the beam width.")

    factors = p["period_scale_factors"]
    if not isinstance(factors, list) or len(factors) != count:
        raise ValueError("period_scale_factors must contain one factor per hole on each side.")
    parsed_factors = [numeric(value, f"period_scale_factors[{i}]") for i, value in enumerate(factors)]
    if any(value <= 0 for value in parsed_factors):
        raise ValueError("All period scale factors must be positive.")
    if any(abs(value - 1) > 0.5 for value in parsed_factors):
        raise ValueError("Period scaling factors outside 0.5–1.5 require explicit review.")

    # Construct the actual post-scaling centre array before evaluating spacing.
    cumulative = 0.0
    positions = []
    for factor in parsed_factors:
        cumulative += pitch * factor
        positions.extend((-cumulative, cumulative))
    ordered_positions = sorted(positions)
    if max(abs(x) for x in ordered_positions) + radius > length / 2:
        raise ValueError("Hole pattern exceeds beam length; increase beam_length_nm or reduce hole count/pitch.")

    clearances = [
        (ordered_positions[index + 1] - ordered_positions[index]) - 2 * radius
        for index in range(len(ordered_positions) - 1)
    ]
    min_clearance = min(clearances) if clearances else math.inf
    if min_clearance <= 0:
        raise ValueError(
            "Adjacent holes overlap or touch after period scaling; "
            "increase local pitch or reduce the hole radius."
        )

    return {
        "beam_width_nm": width,
        "beam_length_nm": length,
        "membrane_thickness_nm": thickness,
        "lattice_period_nm": pitch,
        "hole_radius_nm": radius,
        "hole_count_each_side": count,
        "period_scale_factors": parsed_factors,
        "positions_nm": ordered_positions,
        "minimum_edge_to_edge_hole_gap_nm": min_clearance,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", type=Path, required=True)
    parser.add_argument(
        "--output", type=Path,
        default=Path("build/gds/TRIFLECT_DIAMOND_NANOBEAM_NOT_FOR_FABRICATION.gds"),
    )
    args = parser.parse_args()
    p = json.loads(args.parameters.read_text(encoding="utf-8"))
    try:
        model = validate_parameters(p)
    except ValueError as exc:
        raise SystemExit(f"BLOCKED - missing/unreviewed cavity geometry: {exc}") from exc

    um = 1e-3
    width = model["beam_width_nm"] * um
    length = model["beam_length_nm"] * um
    radius = model["hole_radius_nm"] * um
    positions = [x * um for x in model["positions_nm"]]

    lib = gdstk.Library(name="TRIFLECT_NANOBEAM_GEOMETRY_ONLY", unit=1e-6, precision=1e-9)
    top = lib.new_cell("TRIFLECT_NANOBEAM_PLAN")
    top.add(gdstk.rectangle((-length / 2, -width / 2), (length / 2, width / 2), layer=2, datatype=0))
    for x in positions:
        top.add(gdstk.ellipse((x, 0), radius, layer=1, datatype=0))
    top.add(gdstk.Label(
        "2-D NANOBEAM GEOMETRY ONLY - NOT A CAVITY SOLUTION",
        (-length / 2, -width / 2 - 0.3), layer=100,
    ))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    lib.write_gds(args.output)
    manifest = {
        "status": "GEOMETRY_GENERATED_NOT_FOR_FABRICATION",
        "gds": str(args.output),
        "beam_width_nm": model["beam_width_nm"],
        "beam_length_nm": model["beam_length_nm"],
        "membrane_thickness_nm": model["membrane_thickness_nm"],
        "lattice_period_nm": model["lattice_period_nm"],
        "hole_radius_nm": model["hole_radius_nm"],
        "hole_count_total": len(positions),
        "minimum_edge_to_edge_hole_gap_nm": model["minimum_edge_to_edge_hole_gap_nm"],
        "layers": {
            "1/0": "hole/etch geometry",
            "2/0": "beam outline",
            "100/0": "annotation",
        },
        "cavity_resonance_simulated": False,
        "purcell_factor_simulated": False,
        "fabrication_ready": False,
        "geometry_reviewed_asserted_by_input": True,
        "independent_review_record_verified": False,
    }
    args.output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

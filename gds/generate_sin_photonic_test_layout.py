#!/usr/bin/env python3
"""Generate a parametric SiN test-layout GDS after physical inputs are supplied.

Creates straight, S-bend and 2x2 MMI geometry. The declared bend_radius_um is
enforced against the cubic Bezier path's computed minimum local radius.
Geometry is research-only and remains NOT_FOR_FABRICATION until a PDK and
process DRC/connectivity review exist.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import gdstk

REQUIRED = [
    "waveguide_width_nm", "bend_radius_um", "straight_length_um",
    "sbend_offset_um", "mmi_length_um", "mmi_width_um", "port_separation_um",
]


def cubic(p0, p1, p2, p3, n=1001):
    pts = []
    for i in range(n):
        t = i / (n - 1)
        u = 1 - t
        x = u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0]
        y = u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]
        pts.append((x, y))
    return pts


def minimum_bezier_radius(p0, p1, p2, p3, samples=4001) -> float:
    """Return the sampled minimum local curvature radius of a cubic Bezier."""
    minimum = math.inf
    for i in range(samples):
        t = i / (samples - 1)
        u = 1 - t
        dx = 3*u*u*(p1[0]-p0[0]) + 6*u*t*(p2[0]-p1[0]) + 3*t*t*(p3[0]-p2[0])
        dy = 3*u*u*(p1[1]-p0[1]) + 6*u*t*(p2[1]-p1[1]) + 3*t*t*(p3[1]-p2[1])
        ddx = 6*u*(p2[0]-2*p1[0]+p0[0]) + 6*t*(p3[0]-2*p2[0]+p1[0])
        ddy = 6*u*(p2[1]-2*p1[1]+p0[1]) + 6*t*(p3[1]-2*p2[1]+p1[1])
        speed = math.hypot(dx, dy)
        cross = abs(dx*ddy - dy*ddx)
        if speed <= 0:
            raise ValueError("S-bend Bezier has a zero-speed point.")
        if cross > 1e-15:
            radius = speed**3 / cross
            minimum = min(minimum, radius)
    return minimum


def finite(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite numeric input.")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be finite numeric input.") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite.")
    return result


def validate_layout_inputs(p: dict[str, Any]) -> dict[str, Any]:
    geometry = p.get("geometry") or {}
    layers = p.get("layer_map") or {}
    missing = [f"geometry.{key}" for key in REQUIRED if geometry.get(key) in (None, "", [], {})]
    missing += [
        f"layer_map.{key}"
        for key in ("waveguide_layer", "annotation_layer")
        if layers.get(key) is None
    ]
    process_label = p.get("process_or_pdk")
    if not isinstance(process_label, str) or not process_label.strip():
        missing.append("process_or_pdk label")
    if missing:
        raise ValueError("complete sourced geometry and process-layer inputs required: " + ", ".join(missing))

    width = finite(geometry["waveguide_width_nm"], "waveguide_width_nm") * 1e-3
    bend = finite(geometry["bend_radius_um"], "bend_radius_um")
    straight = finite(geometry["straight_length_um"], "straight_length_um")
    offset = finite(geometry["sbend_offset_um"], "sbend_offset_um")
    mmi_length = finite(geometry["mmi_length_um"], "mmi_length_um")
    mmi_width = finite(geometry["mmi_width_um"], "mmi_width_um")
    separation = finite(geometry["port_separation_um"], "port_separation_um")
    if min(width, bend, straight, mmi_length, mmi_width, separation) <= 0 or offset == 0:
        raise ValueError("Widths, radii, lengths and port separation must be positive; S-bend offset cannot be zero.")
    if separation <= width:
        raise ValueError("Port separation must exceed the waveguide width.")
    if mmi_width <= separation + 2 * width:
        raise ValueError("MMI width must exceed port separation plus two waveguide widths.")

    for key in ("waveguide_layer", "annotation_layer"):
        value = layers[key]
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 65535:
            raise ValueError(f"layer_map.{key} must be an integer GDS layer ID from 0 to 65535.")
    wg_layer = layers["waveguide_layer"]
    text_layer = layers["annotation_layer"]
    if wg_layer == text_layer:
        raise ValueError("Waveguide and annotation layer IDs must be distinct.")

    p0 = (0.0, 0.0)
    p3 = (straight, offset)
    p1 = (straight * 0.30, 0.0)
    p2 = (straight * 0.70, offset)
    computed_radius = minimum_bezier_radius(p0, p1, p2, p3)
    # A small guard band covers numerical sampling/interpolation error.
    if computed_radius < bend * 1.01:
        raise ValueError(
            f"S-bend minimum local radius {computed_radius:.6g} um is below "
            f"the requested {bend:.6g} um (including 1% guard band)."
        )

    return {
        "width_um": width,
        "bend_radius_um": bend,
        "computed_minimum_radius_um": computed_radius,
        "straight_length_um": straight,
        "sbend_offset_um": offset,
        "mmi_length_um": mmi_length,
        "mmi_width_um": mmi_width,
        "port_separation_um": separation,
        "waveguide_layer": wg_layer,
        "annotation_layer": text_layer,
        "process_label": process_label.strip(),
        "bezier_control_points": [list(p0), list(p1), list(p2), list(p3)],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", type=Path, required=True)
    parser.add_argument(
        "--output", type=Path,
        default=Path("build/gds/TRIFLECT_SIN_TEST_GEOMETRY_NOT_FOR_FABRICATION.gds"),
    )
    args = parser.parse_args()
    p = json.loads(args.parameters.read_text(encoding="utf-8"))
    try:
        model = validate_layout_inputs(p)
    except ValueError as exc:
        raise SystemExit(f"BLOCKED - complete sourced geometry and process-layer inputs required: {exc}") from exc

    width = model["width_um"]
    straight = model["straight_length_um"]
    offset = model["sbend_offset_um"]
    mmi_length = model["mmi_length_um"]
    mmi_width = model["mmi_width_um"]
    separation = model["port_separation_um"]
    wg_layer = model["waveguide_layer"]
    text_layer = model["annotation_layer"]

    p0, p1, p2, p3 = [tuple(point) for point in model["bezier_control_points"]]
    lib = gdstk.Library(name="TRIFLECT_SIN_TEST_LAYOUT", unit=1e-6, precision=1e-9)
    top = lib.new_cell("TRIFLECT_SIN_TEST_TOP")
    straight_cell = lib.new_cell("TEST_STRAIGHT")
    straight_cell.add(gdstk.FlexPath([(0, 0), (straight, 0)], width, layer=wg_layer))
    straight_cell.add(gdstk.Label("STRAIGHT TEST", (0, width), layer=text_layer))
    sbend_cell = lib.new_cell("TEST_S_BEND")
    sbend_cell.add(gdstk.FlexPath(cubic(p0, p1, p2, p3), width, layer=wg_layer))
    sbend_cell.add(gdstk.Label("S-BEND TEST", (0, width), layer=text_layer))
    mmi_cell = lib.new_cell("TEST_MMI_2X2")
    mmi_cell.add(gdstk.rectangle((0, -mmi_width/2), (mmi_length, mmi_width/2), layer=wg_layer))
    for y0 in (-separation/2, separation/2):
        mmi_cell.add(gdstk.FlexPath([(-straight/4, y0), (0, y0)], width, layer=wg_layer))
        mmi_cell.add(gdstk.FlexPath([(mmi_length, y0), (mmi_length + straight/4, y0)], width, layer=wg_layer))
    mmi_cell.add(gdstk.Label("2x2 MMI - RESEARCH GEOMETRY", (0, mmi_width/2 + 0.2), layer=text_layer))
    top.add(
        gdstk.Reference(straight_cell, origin=(0, 20)),
        gdstk.Reference(sbend_cell, origin=(0, 10 + offset)),
        gdstk.Reference(mmi_cell, origin=(straight + 20, 0)),
    )
    top.add(gdstk.Label("TRIFLECT SiN TEST GEOMETRY - NOT FOR FABRICATION", (0, -mmi_width), layer=text_layer))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    lib.write_gds(args.output)
    report = {
        "status": "RESEARCH_GEOMETRY_GENERATED_NOT_FOR_FABRICATION",
        "output": str(args.output),
        "process_or_pdk_label_only": model["process_label"],
        "process_identity_verified": False,
        "geometry": p["geometry"],
        "layer_map": p["layer_map"],
        "structures": ["straight waveguide", "cubic S-bend", "2x2 MMI envelope"],
        "requested_minimum_bend_radius_um": model["bend_radius_um"],
        "computed_minimum_bezier_radius_um": model["computed_minimum_radius_um"],
        "optical_simulation_performed": False,
        "process_DRC_performed": False,
        "photonic_connectivity_checked": False,
        "not_for_fabrication": True,
    }
    args.output.with_suffix(".manifest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

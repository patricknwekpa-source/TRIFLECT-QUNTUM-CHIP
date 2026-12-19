#!/usr/bin/env python3
"""Generate a parameterized nanobeam design-intent geometry manifest.

All dimensions are explicit user inputs. No defaults are supplied because a
design-intent geometry must not be confused with measured device dimensions.
This exports centerline hole coordinates and a JSON manifest, not foundry GDS.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


def generate(period_nm: float, hole_radius_nm: float, beam_width_nm: float,
             beam_height_nm: float, mirror_period_count: int,
             taper_period_count: int, taper_ratio: float = 0.8) -> dict:
    values = [period_nm, hole_radius_nm, beam_width_nm, beam_height_nm, taper_ratio]
    if not all(math.isfinite(float(x)) for x in values):
        raise ValueError("All geometric inputs must be finite.")
    if min(period_nm, hole_radius_nm, beam_width_nm, beam_height_nm) <= 0:
        raise ValueError("All dimensions must be positive.")
    if mirror_period_count < 1 or taper_period_count < 1:
        raise ValueError("Mirror and taper period counts must each be >= 1.")
    if not 0.2 <= taper_ratio <= 1.0:
        raise ValueError("taper_ratio must be in [0.2, 1.0].")
    if 2.0 * hole_radius_nm >= min(period_nm * taper_ratio, beam_width_nm):
        raise ValueError("Hole diameter must be smaller than the narrowest local period and beam width.")

    holes = []
    half_taper = taper_period_count
    total = 2 * (mirror_period_count + taper_period_count) + 1
    start = -(total - 1) / 2
    for index in range(total):
        signed_index = int(start + index)
        distance = abs(signed_index)
        if distance <= half_taper:
            fraction = distance / max(1, half_taper)
            local_period = period_nm * (taper_ratio + (1.0 - taper_ratio) * fraction)
        else:
            local_period = period_nm
        # Integrate local periods from the cavity centre to preserve symmetry.
        x = 0.0
        if signed_index > 0:
            for step in range(1, signed_index + 1):
                d = abs(step)
                frac = min(1.0, d / max(1, half_taper))
                p = period_nm * (taper_ratio + (1.0 - taper_ratio) * frac) if d <= half_taper else period_nm
                x += p
        elif signed_index < 0:
            for step in range(1, abs(signed_index) + 1):
                d = abs(step)
                frac = min(1.0, d / max(1, half_taper))
                p = period_nm * (taper_ratio + (1.0 - taper_ratio) * frac) if d <= half_taper else period_nm
                x -= p
        radius = hole_radius_nm * (0.85 + 0.15 * min(1.0, distance / max(1, half_taper)))
        holes.append({"index": signed_index, "x_nm": x, "y_nm": 0.0, "radius_nm": radius,
                      "local_period_nm": local_period})
    xs = [row["x_nm"] for row in holes]
    if xs != sorted(xs) or len(set(xs)) != len(xs):
        raise RuntimeError("Generated hole positions are not strictly ordered.")
    return {
        "schema_version": "TRIFLECT_NANOBEAM_DESIGN_INTENT_V1",
        "status": "DESIGN_INTENT_NOT_MEASURED_NOT_FABRICATION_READY",
        "units": "nm",
        "geometry": {"period_nm": period_nm, "hole_radius_nm": hole_radius_nm,
                     "beam_width_nm": beam_width_nm, "beam_height_nm": beam_height_nm,
                     "mirror_period_count_each_side": mirror_period_count,
                     "taper_period_count_each_side": taper_period_count,
                     "taper_ratio": taper_ratio, "hole_count": len(holes),
                     "length_nm": max(xs) - min(xs)},
        "holes": holes,
        "limitations": [
            "This is a 1-D symmetric hole-center design-intent parameterization.",
            "It does not solve an optical band structure or maximize Q/Purcell factor.",
            "It omits supports, sidewall angle, etch bias, minimum spacing, process bias and full 3-D geometry.",
            "It is not a foundry-ready layout and must be checked against a selected PDK."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--period-nm", type=float, required=True)
    parser.add_argument("--hole-radius-nm", type=float, required=True)
    parser.add_argument("--beam-width-nm", type=float, required=True)
    parser.add_argument("--beam-height-nm", type=float, required=True)
    parser.add_argument("--mirror-period-count", type=int, required=True)
    parser.add_argument("--taper-period-count", type=int, required=True)
    parser.add_argument("--taper-ratio", type=float, default=0.8)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = generate(args.period_nm, args.hole_radius_nm, args.beam_width_nm,
                      args.beam_height_nm, args.mirror_period_count,
                      args.taper_period_count, args.taper_ratio)
    raw = json.dumps(report, indent=2).encode()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(raw)
    report["output_sha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

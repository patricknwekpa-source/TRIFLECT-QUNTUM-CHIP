#!/usr/bin/env python3
"""Generate a dimensioned 2-D research layout from the canonical SnV cavity config.

This is a component-level geometry preview, not a fabrication mask. Logical
GDS layers are used until an approved process/PDK layer map is selected.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import gdstk

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "diamond_cavity_nominal_v0_2.json"
DEFAULT_OUTPUT = ROOT / "build" / "gds" / "TRIFLECT_DIAMOND_CAVITY_RESEARCH_NOT_FOR_FABRICATION.gds"
TOP_CELL = "TRIFLECT_DIAMOND_CAVITY_RESEARCH"
# Logical roles only. These numbers are deliberately NOT a foundry layer map.
LAYER_HOLES = (1, 0)
LAYER_DIAMOND = (2, 0)
LAYER_ANNOTATION = (100, 0)


class LayoutInputError(ValueError):
    """Raised when the nominal geometry is incomplete or inconsistent."""


def finite_number(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise LayoutInputError(f"{name} must be a finite number, not a boolean.")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise LayoutInputError(f"{name} must be a finite number.") from exc
    if not math.isfinite(result):
        raise LayoutInputError(f"{name} must be finite.")
    return result


def validate_config(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "NOMINAL_RESEARCH_INPUT_NOT_AUTHORIZED":
        raise LayoutInputError("Only the explicitly unauthorized nominal research config is accepted.")
    if config.get("fabrication_authorized") is not False:
        raise LayoutInputError("fabrication_authorized must remain false.")
    if config.get("solver_authorized") is not False:
        raise LayoutInputError("solver_authorized must remain false for this geometry-only export.")

    geometry = config.get("geometry_um") or {}
    beam_width = finite_number(geometry.get("beam_width_um"), "beam_width_um")
    beam_length = finite_number(geometry.get("beam_length_um"), "beam_length_um")
    beam_thickness = finite_number(geometry.get("beam_thickness_um"), "beam_thickness_um")
    if min(beam_width, beam_length, beam_thickness) <= 0:
        raise LayoutInputError("Beam width, length and thickness must be positive.")

    segments = geometry.get("beam_segments")
    if not isinstance(segments, list) or len(segments) != 2:
        raise LayoutInputError("Exactly two reviewed-in-config beam segments (main section and taper) are required.")
    segments = sorted(segments, key=lambda item: finite_number(item.get("x_start_um"), "segment.x_start_um"))
    parsed_segments = []
    for index, segment in enumerate(segments):
        x0 = finite_number(segment.get("x_start_um"), f"beam_segments[{index}].x_start_um")
        x1 = finite_number(segment.get("x_end_um"), f"beam_segments[{index}].x_end_um")
        w0 = finite_number(segment.get("width_start_um"), f"beam_segments[{index}].width_start_um")
        w1 = finite_number(segment.get("width_end_um"), f"beam_segments[{index}].width_end_um")
        height = finite_number(segment.get("height_um"), f"beam_segments[{index}].height_um")
        if x1 <= x0 or min(w0, w1, height) <= 0:
            raise LayoutInputError(f"Beam segment {index} has non-positive dimensions.")
        if not math.isclose(height, beam_thickness, abs_tol=tol if "tol" in locals() else 1e-8, rel_tol=0):
            raise LayoutInputError(f"Beam segment {index} thickness disagrees with beam_thickness_um.")
        parsed_segments.append({"x0": x0, "x1": x1, "w0": w0, "w1": w1, "height": height})
    main, taper = parsed_segments
    tol = 1e-8
    if not math.isclose(main["x0"], -beam_length / 2, abs_tol=tol, rel_tol=0):
        raise LayoutInputError("Main beam start does not match declared beam_length_um.")
    if not math.isclose(taper["x1"], beam_length / 2, abs_tol=tol, rel_tol=0):
        raise LayoutInputError("Output taper end does not match declared beam_length_um.")
    if not math.isclose(main["x1"], taper["x0"], abs_tol=tol, rel_tol=0):
        raise LayoutInputError("Main beam and output taper have a gap or overlap.")
    if not math.isclose(main["w1"], taper["w0"], abs_tol=tol, rel_tol=0):
        raise LayoutInputError("Main beam and output taper widths are discontinuous.")
    if not math.isclose(main["w0"], beam_width, abs_tol=tol, rel_tol=0):
        raise LayoutInputError("Main beam width disagrees with the declared beam width.")

    centres = geometry.get("hole_centres_x_um")
    radii = geometry.get("hole_radii_um")
    if not isinstance(centres, list) or not isinstance(radii, list) or not centres:
        raise LayoutInputError("Explicit nonempty hole-centre and hole-radius arrays are required.")
    if len(centres) != len(radii):
        raise LayoutInputError("Hole-centre and hole-radius arrays must have equal length.")
    parsed_holes = [
        (finite_number(x, f"hole_centres_x_um[{i}]"),
         finite_number(r, f"hole_radii_um[{i}]"))
        for i, (x, r) in enumerate(zip(centres, radii))
    ]
    if any(r <= 0 for _, r in parsed_holes):
        raise LayoutInputError("All hole radii must be positive.")
    if [x for x, _ in parsed_holes] != sorted(x for x, _ in parsed_holes):
        raise LayoutInputError("Hole centres must be sorted in ascending x order.")

    min_centre_spacing = math.inf
    min_edge_clearance = math.inf
    for index, (x, radius) in enumerate(parsed_holes):
        if not (main["x0"] + radius < x < main["x1"] - radius):
            raise LayoutInputError(f"Hole {index} is not fully contained in the perforated main-beam segment.")
        edge_clearance = beam_width / 2 - radius
        if edge_clearance <= 0:
            raise LayoutInputError(f"Hole {index} crosses the beam sidewall.")
        min_edge_clearance = min(min_edge_clearance, edge_clearance)
        if index:
            previous_x, previous_r = parsed_holes[index - 1]
            spacing = x - previous_x
            min_centre_spacing = min(min_centre_spacing, spacing)
            if spacing <= previous_r + radius:
                raise LayoutInputError(
                    f"Adjacent holes {index - 1} and {index} overlap or touch; "
                    "increase pitch or reduce hole radii."
                )

    emitter = geometry.get("emitter_position_xyz_um")
    if not isinstance(emitter, list) or len(emitter) != 3:
        raise LayoutInputError("A three-coordinate nominal emitter position is required.")
    emitter_x = finite_number(emitter[0], "emitter_position_xyz_um[0]")
    emitter_y = finite_number(emitter[1], "emitter_position_xyz_um[1]")
    for index, (x, radius) in enumerate(parsed_holes):
        if math.hypot(emitter_x - x, emitter_y) < radius:
            raise LayoutInputError(f"Nominal emitter projection falls inside hole {index}.")

    blocks = geometry.get("additional_blocks") or []
    block_by_label = {str(item.get("label")): item for item in blocks}
    for label in ("diamond anchor neck", "diamond anchor pad"):
        if label not in block_by_label:
            raise LayoutInputError(f"Missing required 2-D support feature: {label}.")
        item = block_by_label[label]
        centre = item.get("center_xyz_um")
        size = item.get("size_xyz_um")
        if not isinstance(centre, list) or len(centre) != 3 or not isinstance(size, list) or len(size) != 3:
            raise LayoutInputError(f"{label} must have xyz centre and size vectors.")
        for coordinate_index, value in enumerate(centre):
            finite_number(value, f"{label}.center[{coordinate_index}]")
        if any(finite_number(v, f"{label}.size") <= 0 for v in size):
            raise LayoutInputError(f"{label} dimensions must be positive.")
    # The 3-D support pedestal is intentionally excluded from this 2-D mask view.

    return {
        "beam_width_um": beam_width,
        "beam_length_um": beam_length,
        "beam_thickness_um": beam_thickness,
        "main": main,
        "taper": taper,
        "holes": parsed_holes,
        "minimum_hole_centre_spacing_um": None if math.isinf(min_centre_spacing) else min_centre_spacing,
        "minimum_side_rail_um": min_edge_clearance,
        "blocks": block_by_label,
    }


def add_rectangle(cell: gdstk.Cell, x0: float, y0: float, x1: float, y1: float, layer: tuple[int, int]) -> None:
    if x1 <= x0 or y1 <= y0:
        raise LayoutInputError("Cannot add a non-positive rectangle.")
    cell.add(gdstk.rectangle((x0, y0), (x1, y1), layer=layer[0], datatype=layer[1]))


def generate(config_path: Path, output_path: Path) -> dict[str, Any]:
    raw = config_path.read_bytes()
    config = json.loads(raw.decode("utf-8"))
    model = validate_config(config)
    top_lib = gdstk.Library(name="TRIFLECT_DIMENSIONED_CAVITY_RESEARCH", unit=1e-6, precision=1e-9)
    top = top_lib.new_cell(TOP_CELL)

    main = model["main"]
    taper = model["taper"]
    add_rectangle(
        top,
        main["x0"], -main["w0"] / 2,
        main["x1"], main["w1"] / 2,
        LAYER_DIAMOND,
    )
    top.add(gdstk.Polygon(
        [
            (taper["x0"], -taper["w0"] / 2),
            (taper["x1"], -taper["w1"] / 2),
            (taper["x1"], taper["w1"] / 2),
            (taper["x0"], taper["w0"] / 2),
        ],
        layer=LAYER_DIAMOND[0],
        datatype=LAYER_DIAMOND[1],
    ))

    for label in ("diamond anchor neck", "diamond anchor pad"):
        item = model["blocks"][label]
        cx, cy, _cz = [float(v) for v in item["center_xyz_um"]]
        sx, sy, _sz = [float(v) for v in item["size_xyz_um"]]
        add_rectangle(top, cx - sx / 2, cy - sy / 2, cx + sx / 2, cy + sy / 2, LAYER_DIAMOND)

    for x, radius in model["holes"]:
        top.add(gdstk.ellipse((x, 0), radius, layer=LAYER_HOLES[0], datatype=LAYER_HOLES[1]))

    emitter = [float(v) for v in config["geometry_um"]["emitter_position_xyz_um"]]
    top.add(gdstk.Label("SnV nominal XY projection; z is metadata only", (emitter[0], emitter[1]), layer=LAYER_ANNOTATION[0], texttype=LAYER_ANNOTATION[1]))
    top.add(gdstk.Label("RESEARCH GEOMETRY ONLY - NOT FOR FABRICATION", (-model["beam_length_um"] / 2, -model["beam_width_um"]), layer=LAYER_ANNOTATION[0], texttype=LAYER_ANNOTATION[1]))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    top_lib.write_gds(output_path)

    manifest = {
        "schema_version": "TRIFLECT_DIMENSIONED_CAVITY_LAYOUT_V0_1",
        "status": "DIMENSIONED_COMPONENT_GEOMETRY_GENERATED_NOT_FOR_FABRICATION",
        "gds_path": str(output_path),
        "source_config": str(config_path),
        "source_config_sha256": hashlib.sha256(raw).hexdigest(),
        "source_id": config.get("source_id"),
        "operating_wavelength_nm": config.get("wavelength_nm"),
        "cell": TOP_CELL,
        "coordinate_units": "micrometres",
        "dimensions": {
            "beam_length_um": model["beam_length_um"],
            "beam_width_um": model["beam_width_um"],
            "membrane_thickness_um": model["beam_thickness_um"],
            "hole_count": len(model["holes"]),
            "minimum_hole_centre_spacing_um": model["minimum_hole_centre_spacing_um"],
            "minimum_side_rail_um": model["minimum_side_rail_um"],
        },
        "logical_layers_only": {
            "1/0": "diamond hole/etch feature geometry; mask polarity unassigned",
            "2/0": "diamond plan-view material outline; not a complete 3-D stack",
            "100/0": "annotations; exclude from any physical mask export",
        },
        "process_pdk_selected": False,
        "foundry_layer_map_applied": False,
        "process_drc_performed": False,
        "photonic_connectivity_checked": False,
        "cavity_solver_executed": False,
        "geometry_reviewed_in_source_config": bool((config.get("review") or {}).get("geometry_reviewed", False)),
        "3d_support_pedestal_included": False,
        "fabrication_authorized": False,
        "not_for_fabrication": True,
        "limitations": [
            "The source dimensions are a nominal literature-informed engineering reference, not as-built sample metrology.",
            "GDS layer numbers are logical placeholders, not foundry or PDK layer assignments.",
            "The GDS is a 2-D plan view; membrane thickness, materials, support stack and vertical interfaces are metadata or omitted.",
            "No boolean mask polarity, process bias, minimum feature/spacing rule, DRC, connectivity LVS or fabrication sign-off is applied.",
            "The SnV marker is annotation only and is not an implantation or emitter-placement instruction.",
        ],
    }
    output_path.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    manifest = generate(args.config, args.output)
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

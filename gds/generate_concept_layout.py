#!/usr/bin/env python3
"""Generate a schematic-only TRIFLECT GDSII diagram.

Every geometry object is placed on annotation layers 100-103. No foundry mask
geometry is generated. The output name deliberately includes NOT_FOR_FABRICATION.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import gdstk

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PARAMS = ROOT / "gds" / "layout_parameters_concept.json"
DEFAULT_OUT = ROOT / "build" / "gds" / "TRIFLECT_CONCEPT_NOT_FOR_FABRICATION.gds"


def rect(cell: gdstk.Cell, box: list[float], layer: int) -> None:
    x1, y1, x2, y2 = map(float, box)
    if not (x2 > x1 and y2 > y1):
        raise ValueError(f"Invalid rectangle coordinates: {box}")
    cell.add(gdstk.rectangle((x1, y1), (x2, y2), layer=layer, datatype=0))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", type=Path, default=DEFAULT_PARAMS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    params = json.loads(args.parameters.read_text(encoding="utf-8"))
    if params.get("status") != "CONCEPTUAL_DIAGRAM_ONLY_NOT_FABRICATION":
        raise ValueError("The generator accepts only the explicitly conceptual layout status.")

    library = gdstk.Library(name="TRIFLECT_CONCEPT", unit=1e-6, precision=1e-9)
    top = library.new_cell("TRIFLECT_CONCEPT_TOP")

    # Annotation canvas and functional blocks - not mask geometry.
    rect(top, params["die_outline"], 100)
    for key in ("source_node", "interconnect", "partner_node"):
        rect(top, params[key], 101)

    source = params["source_node"]
    interconnect = params["interconnect"]
    partner = params["partner_node"]
    y = float(params["link_y"])
    width = float(params["link_width"])
    if width <= 0:
        raise ValueError("Concept connector width must be positive.")

    # Schematic links terminate at subsystem boxes. The width is a graphic
    # stroke in micrometres, not a proposed optical waveguide width.
    rect(top, [source[2], y-width/2, interconnect[0], y+width/2], 102)
    rect(top, [interconnect[2], y-width/2, partner[0], y+width/2], 102)

    labels = params["labels"]
    top.add(
        gdstk.Label(labels["source"], (source[0]+8, source[3]-24), layer=103),
        gdstk.Label(labels["interconnect"], (interconnect[0]+8, interconnect[3]-24), layer=103),
        gdstk.Label(labels["partner"], (partner[0]+8, partner[3]-24), layer=103),
        gdstk.Label(labels["caution"], (20, 25), layer=103),
    )

    # Save model scope as a GDS property via an external manifest; GDS labels
    # alone are not treated as a process or verification status.
    args.output.parent.mkdir(parents=True, exist_ok=True)
    library.write_gds(args.output)
    manifest = {
        "output": str(args.output),
        "status": params["status"],
        "cells": [cell.name for cell in library.cells],
        "annotation_layers_only": [100, 101, 102, 103],
        "not_for_fabrication": True,
        "source_parameters": str(args.parameters),
        "restriction": "No PDK, mask layer, DRC/LVS, waveguide, cavity or electrode geometry is represented."
    }
    args.output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

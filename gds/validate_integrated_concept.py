#!/usr/bin/env python3
"""Read back and validate hierarchical TRIFLECT concept GDS - annotation layers only."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import gdstk

EXPECTED = {
    "TRIFLECT_INTEGRATED_TOP", "TRIFLECT_SOURCE_NODE",
    "TRIFLECT_DIAMOND_CAVITY_DBR", "TRIFLECT_DIAMOND_SIN_TRANSFER",
    "TRIFLECT_SIN_INTERCONNECT", "TRIFLECT_ALN_TUNER",
    "TRIFLECT_PARTNER_NODE", "TRIFLECT_DETECTOR_INTERFACE"
}
ALLOWED = {(100, 0), (101, 0), (102, 0), (103, 0)}

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gds", nargs="?", type=Path,
        default=Path("build/gds/TRIFLECT_INTEGRATED_CONCEPT_NOT_FOR_FABRICATION.gds"))
    args = parser.parse_args()
    if not args.gds.is_file():
        raise FileNotFoundError(f"GDS not found: {args.gds}")
    lib = gdstk.read_gds(args.gds)
    names = {c.name for c in lib.cells}
    missing = EXPECTED - names
    if missing:
        raise RuntimeError(f"Missing hierarchical component cells: {sorted(missing)}")
    top = next(c for c in lib.cells if c.name == "TRIFLECT_INTEGRATED_TOP")
    if len(top.references) < 7:
        raise RuntimeError("Expected at least seven placed component references in the integrated top cell.")
    layers = set()
    polygon_count = 0
    label_count = 0
    for cell in lib.cells:
        polygon_count += len(cell.polygons)
        label_count += len(cell.labels)
        for p in cell.polygons:
            layers.add((p.layer, p.datatype))
        for lab in cell.labels:
            layers.add((lab.layer, lab.texttype))
        for ref in cell.references:
            if ref.cell_name not in names:
                raise RuntimeError(f"Reference to missing cell: {ref.cell_name}")
    if not layers or not layers.issubset(ALLOWED):
        raise RuntimeError(f"Non-concept layer found: {sorted(layers - ALLOWED)}")
    bbox = top.bounding_box()
    if bbox is None:
        raise RuntimeError("Top cell has no bounding box.")
    manifest_path = args.gds.with_suffix(".manifest.json")
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("not_for_fabrication") is not True:
        raise RuntimeError("Manifest must explicitly mark the GDS not for fabrication.")
    report = {
        "status": "PASS - hierarchical conceptual GDS only",
        "cells": sorted(names),
        "top_component_references": len(top.references),
        "layers": sorted([list(x) for x in layers]),
        "polygon_count": polygon_count,
        "label_count": label_count,
        "top_cell_bbox_diagram_units": [[float(x) for x in row] for row in bbox],
        "not_for_fabrication": True
    }
    print(json.dumps(report, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Read back and sanity-check a conceptual-only TRIFLECT GDSII file."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import gdstk


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gds", nargs="?", type=Path,
                        default=Path("build/gds/TRIFLECT_CONCEPT_NOT_FOR_FABRICATION.gds"))
    args = parser.parse_args()
    if not args.gds.is_file():
        raise FileNotFoundError(f"GDS file not found: {args.gds}")

    lib = gdstk.read_gds(args.gds)
    if not lib.cells:
        raise RuntimeError("GDS contains no cells.")
    cell_names = {cell.name for cell in lib.cells}
    if "TRIFLECT_CONCEPT_TOP" not in cell_names:
        raise RuntimeError("Expected TRIFLECT_CONCEPT_TOP cell was not found.")

    layers: set[tuple[int, int]] = set()
    polygon_count = 0
    label_count = 0
    for cell in lib.cells:
        polygon_count += len(cell.polygons)
        label_count += len(cell.labels)
        for polygon in cell.polygons:
            layers.add((polygon.layer, polygon.datatype))
        for label in cell.labels:
            layers.add((label.layer, label.texttype))

    allowed = {(100, 0), (101, 0), (102, 0), (103, 0)}
    if not layers.issubset(allowed):
        raise RuntimeError(f"Unexpected non-concept layers found: {sorted(layers - allowed)}")
    if not layers:
        raise RuntimeError("No conceptual annotation layers were found.")

    top = next(cell for cell in lib.cells if cell.name == "TRIFLECT_CONCEPT_TOP")
    bbox = top.bounding_box()
    if bbox is None:
        raise RuntimeError("Top cell has no bounding box.")
    bbox_list = [[float(v) for v in bbox[0]], [float(v) for v in bbox[1]]]

    manifest_path = args.gds.with_suffix(".manifest.json")
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing GDS manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("not_for_fabrication") is not True:
        raise RuntimeError("GDS manifest must explicitly mark the layout not for fabrication.")

    result = {
        "status": "PASS - conceptual GDS structure only",
        "file": str(args.gds),
        "cells": sorted(cell_names),
        "layers": sorted([list(item) for item in layers]),
        "polygon_count": polygon_count,
        "label_count": label_count,
        "top_cell_bbox_um": bbox_list,
        "not_for_fabrication": True
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

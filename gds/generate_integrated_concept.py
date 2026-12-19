#!/usr/bin/env python3
"""Build a hierarchical, schematic-only TRIFLECT GDS integration map.

All geometry is on annotation layers 100-103. Coordinates are diagram units,
not physical dimensions. The resulting GDS is never a fabrication mask.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import gdstk

ROOT = Path(__file__).resolve().parents[1]
PARAMS = ROOT / "gds" / "integrated_concept_parameters.json"
OUTPUT = ROOT / "build" / "gds" / "TRIFLECT_INTEGRATED_CONCEPT_NOT_FOR_FABRICATION.gds"
ALLOWED = (100, 101, 102, 103)


def rect(cell: gdstk.Cell, box: tuple[float, float, float, float], layer: int = 101) -> None:
    x1, y1, x2, y2 = box
    if x2 <= x1 or y2 <= y1:
        raise ValueError(f"Invalid diagram rectangle: {box}")
    cell.add(gdstk.rectangle((x1, y1), (x2, y2), layer=layer))


def label(cell: gdstk.Cell, text: str, pos: tuple[float, float], size: float = 12) -> None:
    cell.add(gdstk.Label(text, pos, layer=103, magnification=size / 12))


def block(name: str, width: float, height: float, heading: str,
          subtitle: str, notes: list[str]) -> gdstk.Cell:
    cell = LIB.new_cell(name)
    rect(cell, (0, 0, width, height), 101)
    label(cell, heading, (12, height - 24), 13)
    label(cell, subtitle, (12, height - 48), 10)
    y = height - 82
    for note in notes:
        rect(cell, (14, y - 8, width - 14, y + 8), 102)
        label(cell, note, (18, y - 3), 8)
        y -= 28
    return cell


def component_cells() -> dict[str, gdstk.Cell]:
    cells: dict[str, gdstk.Cell] = {}

    source = block(
        "TRIFLECT_SOURCE_NODE", 340, 220,
        "SOURCE SPIN NODE",
        "SnV diamond subsystem - schematic",
        ["diamond host / cryogenic node", "SnV spin preparation + optical excitation",
         "nanobeam cavity interface - geometry pending"]
    )
    # An illustrative emitter mark, not a physical emitter coordinate.
    source.add(gdstk.ellipse((170, 72), 5, layer=103))
    label(source, "SnV marker (illustrative)", (184, 68), 7)
    cells["source_node"] = source

    cavity = block(
        "TRIFLECT_DIAMOND_CAVITY_DBR", 300, 190,
        "DIAMOND CAVITY + DBR",
        "component envelope only",
        ["photonic-crystal nanobeam", "12-pair DBR concept", "hole radius / taper / Q not specified"]
    )
    # Repeated symbols indicate a periodic structure only; their spacing and
    # diameter are not a proposed cavity pitch or hole radius.
    for x in (72, 100, 128, 156, 184, 212):
        cavity.add(gdstk.ellipse((x, 64), 5, layer=102))
    label(cavity, "periodic-hole motif - not dimensioned", (20, 28), 7)
    cells["diamond_cavity_dbr"] = cavity

    transfer = block(
        "TRIFLECT_DIAMOND_SIN_TRANSFER", 230, 160,
        "DIAMOND - SiN TRANSFER",
        "interface envelope only",
        ["diamond taper / membrane", "alignment and gap are UNKNOWN", "coupling not simulated"]
    )
    rect(transfer, (20, 52, 95, 72), 102)
    rect(transfer, (135, 52, 210, 72), 102)
    label(transfer, "diamond", (22, 35), 8)
    label(transfer, "SiN", (160, 35), 8)
    cells["transfer_interface"] = transfer

    interconnect = block(
        "TRIFLECT_SIN_INTERCONNECT", 520, 250,
        "SiN PHOTONIC INTERCONNECT",
        "routing topology only - not waveguide geometry",
        ["input / output routing", "two-photon interference beamsplitter", "detector access"]
    )
    # Schematic optical network lines.
    interconnect.add(
        gdstk.FlexPath([(25, 110), (210, 110), (250, 145), (300, 145), (350, 110), (495, 110)],
                       5, layer=102),
        gdstk.FlexPath([(25, 72), (210, 72), (250, 37), (300, 37), (350, 72), (495, 72)],
                       5, layer=102)
    )
    rect(interconnect, (235, 20, 315, 165), 101)
    label(interconnect, "50:50 interference region (concept)", (220, 188), 8)
    cells["sin_interconnect"] = interconnect

    tuner = block(
        "TRIFLECT_ALN_TUNER", 280, 150,
        "AlN TUNING MODULE",
        "electromechanical concept only",
        ["AlN film + electrode geometry pending", "orientation / d_eff / strain unknown",
         "optical shift and coherence not simulated"]
    )
    rect(tuner, (30, 38, 250, 58), 102)
    rect(tuner, (75, 18, 95, 80), 102)
    rect(tuner, (185, 18, 205, 80), 102)
    cells["aln_tuner"] = tuner

    partner = block(
        "TRIFLECT_PARTNER_NODE", 340, 220,
        "PARTNER SPIN NODE",
        "SnV diamond subsystem - schematic",
        ["remote photon receive / interference", "SnV spin readout", "cryogenic node - geometry pending"]
    )
    partner.add(gdstk.ellipse((170, 72), 5, layer=103))
    label(partner, "SnV marker (illustrative)", (184, 68), 7)
    cells["partner_node"] = partner

    detector = block(
        "TRIFLECT_DETECTOR_INTERFACE", 280, 150,
        "DETECTOR INTERFACE",
        "readout port concept only",
        ["detector / fibre / package interface", "detector technology not selected",
         "port geometry and coupling unknown"]
    )
    cells["detector_interface"] = detector
    return cells


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters", type=Path, default=PARAMS)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    params = json.loads(args.parameters.read_text(encoding="utf-8"))
    if params.get("status") != "INTEGRATED_CONCEPT_ONLY_NOT_FOR_FABRICATION":
        raise ValueError("Integrated diagram must be explicitly marked conceptual-only.")

    global LIB
    LIB = gdstk.Library(name="TRIFLECT_INTEGRATION_CONCEPT", unit=1e-6, precision=1e-9)
    cells = component_cells()
    top = LIB.new_cell("TRIFLECT_INTEGRATED_TOP")

    x1, y1, x2, y2 = params["die_outline"]
    rect(top, (x1, y1, x2, y2), 100)
    label(top, "TRIFLECT - FUNCTIONAL INTEGRATION MAP", (40, y2 - 55), 18)
    label(top, "SCHEMATIC COORDINATES ONLY - NOT TO SCALE - NOT FOR FABRICATION", (40, 35), 12)

    for key, cell in cells.items():
        origin = tuple(params["cells"][key]["origin"])
        top.add(gdstk.Reference(cell, origin=origin))

    # Diagram-only links: they show intended functional connections; they
    # are not an optical route, netlist, or physical waveguide mask.
    routes = [
        [(440, 700), (550, 700)],
        [(780, 700), (820, 700), (850, 620)],
        [(1280, 620), (1510, 700)],
        [(1110, 800), (1110, 760)],
        [(1680, 590), (1680, 380)],
        [(250, 590), (250, 470)],
    ]
    for points in routes:
        top.add(gdstk.FlexPath(points, 5, layer=102))
    label(top, "functional path only; routing and coupling are unmodelled", (650, 740), 8)
    label(top, "DBR / cavity block is not a multilayer mask", (170, 260), 8)
    label(top, "AlN actuator block is not electrode geometry", (1085, 940), 8)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    LIB.write_gds(args.output)
    manifest = {
        "output": str(args.output),
        "status": params["status"],
        "cells": sorted(cell.name for cell in LIB.cells),
        "top_cell": "TRIFLECT_INTEGRATED_TOP",
        "annotation_layers_only": list(ALLOWED),
        "not_for_fabrication": True,
        "coordinate_units": "schematic only; not physical dimensions",
        "limitations": [
            "No PDK, foundry layer map, or design-rule deck.",
            "No actual waveguide routes, bends, tapers, cavity holes or electrode geometry.",
            "No DRC/LVS, electromagnetic, mechanical or quantum validation.",
            "Do not submit this GDS to a fabrication facility."
        ]
    }
    args.output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

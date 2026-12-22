#!/usr/bin/env python3
"""Verify the dimensioned research cavity GDS and KLayout read-back."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import gdstk
import klayout.db as kdb

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = ROOT / "gds" / "generate_dimensioned_cavity_layout.py"
CONFIG = ROOT / "config" / "diamond_cavity_nominal_v0_2.json"


def run_generator(config: Path, output: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(GENERATOR), "--config", str(config), "--output", str(output)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def main() -> int:
    # Process binding is intentionally blank: arbitrary logical layer values
    # must never be mistaken for a selected process PDK.
    binding = json.loads(
        (ROOT / "config" / "photonic_process_binding_template_v0_1.json").read_text(encoding="utf-8")
    )
    assert binding["status"] == "BLOCKED_PROCESS_NOT_SELECTED"
    assert binding["fabrication_authorized"] is False
    assert all(value is False for value in binding["release_gates"].values())
    for item in binding["logical_to_process_layer_map"]:
        if item["logical_role"] == "ANNOTATIONS_EXCLUDE_FROM_MASK":
            assert item["mask_polarity"] == "ANNOTATION_ONLY"
            continue
        assert item["gds_layer"] is None
        assert item["gds_datatype"] is None
        assert item["mask_polarity"] is None
    assert binding["process"]["pdk_name"] is None
    assert binding["process"]["pdk_version"] is None

    with tempfile.TemporaryDirectory(prefix="triflect-layout-") as tmp:
        work = Path(tmp)
        output = work / "TRIFLECT_DIAMOND_CAVITY_RESEARCH_NOT_FOR_FABRICATION.gds"
        result = run_generator(CONFIG, output)
        if result.returncode != 0:
            raise RuntimeError(f"Dimensioned cavity generation failed:\n{result.stdout}\n{result.stderr}")
        manifest_path = output.with_suffix(".manifest.json")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert manifest["not_for_fabrication"] is True
        assert manifest["fabrication_authorized"] is False
        assert manifest["process_pdk_selected"] is False
        assert manifest["foundry_layer_map_applied"] is False
        assert manifest["process_drc_performed"] is False
        assert manifest["photonic_connectivity_checked"] is False
        assert manifest["dimensions"]["hole_count"] == 35
        assert len(manifest["source_config_sha256"]) == 64

        lib = gdstk.read_gds(output)
        cell = next((c for c in lib.cells if c.name == "TRIFLECT_DIAMOND_CAVITY_RESEARCH"), None)
        assert cell is not None
        assert len([p for p in cell.polygons if p.layer == 1 and p.datatype == 0]) == 35
        assert any(p.layer == 2 and p.datatype == 0 for p in cell.polygons)
        assert any(label.layer == 100 for label in cell.labels)

        # Independent read-back using KLayout, the selected layout inspection tool.
        layout = kdb.Layout()
        layout.read(str(output))
        klayout_cell = layout.cell("TRIFLECT_DIAMOND_CAVITY_RESEARCH")
        assert klayout_cell is not None
        holes_layer = layout.layer(1, 0)
        body_layer = layout.layer(2, 0)
        annotation_layer = layout.layer(100, 0)
        assert klayout_cell.shapes(holes_layer).size() == 35
        assert klayout_cell.shapes(body_layer).size() >= 4
        assert klayout_cell.shapes(annotation_layer).size() >= 2
        assert abs(layout.dbu - 0.001) < 1e-12

        # Deliberately corrupt one centre to overlap its neighbour. The generator
        # must reject the file before writing a GDS artifact.
        bad_config = json.loads(CONFIG.read_text(encoding="utf-8"))
        centres = bad_config["geometry_um"]["hole_centres_x_um"]
        centres[1] = centres[0] + 0.01
        bad_path = work / "overlapping-holes.json"
        bad_path.write_text(json.dumps(bad_config), encoding="utf-8")
        bad_output = work / "should-not-exist.gds"
        rejected = run_generator(bad_path, bad_output)
        assert rejected.returncode != 0
        assert "overlap or touch" in (rejected.stdout + rejected.stderr)
        assert not bad_output.exists()

    print("PASS: dimensioned cavity geometry generated; gdstk and KLayout agree on the 35-hole layout.")
    print("PASS: process mapping, DRC, connectivity and fabrication authorization remain explicitly absent.")
    print("PASS: overlapping holes are rejected before GDS output.")
    print("PASS: process binding remains blank until official PDK/process evidence is supplied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

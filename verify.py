#!/usr/bin/env python3
"""Re-run TRIFLECT first-order models and check numerical consistency.

This verifies software execution only. It does not validate a device,
a full-vector electromagnetic model, or the quantum protocol.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "simulations" / "triflect_v7_simulations.py"

def main() -> int:
    with tempfile.TemporaryDirectory(prefix="triflect-verify-") as tmp:
        out = Path(tmp) / "results"
        env = os.environ.copy()
        env.setdefault("MPLBACKEND", "Agg")
        subprocess.run([sys.executable, str(SCRIPT), "--output-dir", str(out)], cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
        data = json.loads((out / "simulation_summary.json").read_text(encoding="utf-8"))
        dbr = data["dbr"]["reflectance_at_619_pct"]
        assert 99.90 < dbr < 100.0, f"Unexpected DBR reflectance: {dbr}"
        wg = data["waveguide"]
        neff = wg["lateral_scalar_eim_bound_modes_at_300nm"][0]
        assert wg["silica_cladding_index_input"] < neff < wg["si3n4_core_index_input"]
        assert wg["lateral_mode_count_at_300nm"] == 1
        link = data["link_budget"]
        assert 7.4 < link["recomputed_from_rounded_v6_inputs_pct"] < 7.8
        assert 0.7 < link["optionB_with_half_bell_projection_pct"] < 0.9
        required = ["dbr_spectrum.png", "dbr_spectrum.svg", "dbr_thickness_sensitivity.png", "dbr_thickness_sensitivity.svg", "dbr_thickness_sensitivity.csv", "waveguide_eim_width_sweep.png", "waveguide_eim_width_sweep.svg", "waveguide_width_sweep.csv", "link_budget_path_loss_sweep.csv"]
        missing = [name for name in required if not (out / name).is_file()]
        if missing: raise RuntimeError(f"Missing generated outputs: {missing}")
        print("TRIFLECT software verification passed.")
        print(f"DBR reflectance (ideal planar TMM): {dbr:.5f}%")
        print(f"Waveguide neff (scalar EIM): {neff:.6f}")
        print(f"Option A arithmetic audit: {link['recomputed_from_rounded_v6_inputs_pct']:.4f}%")
        print(f"Option B product-only estimate: {link['optionB_with_half_bell_projection_pct']:.4f}%")
        print("No physical validation is implied.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
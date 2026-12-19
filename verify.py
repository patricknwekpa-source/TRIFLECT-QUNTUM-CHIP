#!/usr/bin/env python3
"""Run TRIFLECT v7/v8 software reproducibility checks.

Passing this script verifies numerical execution and selected invariants only.
It does not validate a fabricated device, a full-vector Maxwell solution,
a cavity-QED interface, or a quantum-entanglement protocol.
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
V7_SCRIPT = ROOT / "simulations" / "triflect_v7_simulations.py"
V8_SCRIPT = ROOT / "simulations" / "triflect_v8_sensitivity_studies.py"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def run_script(script: Path, output: Path, env: dict[str, str], extra: list[str] | None = None) -> None:
    cmd = [sys.executable, str(script), "--output-dir", str(output)]
    if extra:
        cmd.extend(extra)
    subprocess.run(cmd, cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)


def main() -> int:
    env = os.environ.copy()
    env.setdefault("MPLBACKEND", "Agg")

    with tempfile.TemporaryDirectory(prefix="triflect-verify-") as tmp:
        root = Path(tmp)
        v7_out = root / "v7"
        v8_out = root / "v8"

        run_script(V7_SCRIPT, v7_out, env)
        v7 = json.loads((v7_out / "simulation_summary.json").read_text(encoding="utf-8"))

        dbr_v7 = float(v7["dbr"]["reflectance_at_619_pct"])
        assert 99.90 < dbr_v7 < 100.0, f"Unexpected v7 DBR reflectance: {dbr_v7}"

        wg_v7 = v7["waveguide"]
        neff_eim = float(wg_v7["lateral_scalar_eim_bound_modes_at_300nm"][0])
        assert wg_v7["silica_cladding_index_input"] < neff_eim < wg_v7["si3n4_core_index_input"]
        assert wg_v7["lateral_mode_count_at_300nm"] == 1

        link = v7["link_budget"]
        assert 7.4 < float(link["recomputed_from_rounded_v6_inputs_pct"]) < 7.8
        assert 0.7 < float(link["optionB_with_half_bell_projection_pct"]) < 0.9

        v7_required = [
            "dbr_spectrum.png", "dbr_spectrum.svg",
            "dbr_thickness_sensitivity.csv", "waveguide_eim_width_sweep.svg",
            "waveguide_width_sweep.csv", "link_budget_path_loss_sweep.csv",
        ]
        missing = [name for name in v7_required if not (v7_out / name).is_file()]
        if missing:
            raise RuntimeError(f"Missing v7 outputs: {missing}")

        run_script(V8_SCRIPT, v8_out, env, ["--mc-samples", "500"])
        v8 = json.loads((v8_out / "v8_sensitivity_summary.json").read_text(encoding="utf-8"))

        angle_rows = read_csv(v8_out / "dbr_angle_polarization_sweep.csv")
        normal = {row["polarization"]: float(row["reflectance_at_619_pct"])
                  for row in angle_rows if float(row["incidence_angle_deg"]) == 0.0}
        assert set(normal) == {"TE", "TM"}
        assert abs(normal["TE"] - normal["TM"]) < 1e-8
        assert 99.90 < normal["TE"] < 100.0

        mc_rows = read_csv(v8_out / "dbr_layer_error_monte_carlo.csv")
        assert len(mc_rows) == 3
        for row in mc_rows:
            p05 = float(row["p05_reflectance_pct"])
            median = float(row["median_reflectance_pct"])
            p95 = float(row["p95_reflectance_pct"])
            assert p05 <= median <= p95
            assert int(row["samples"]) == 500

        mesh_rows = read_csv(v8_out / "waveguide_2d_mesh_convergence.csv")
        assert len(mesh_rows) == 4
        final_neff = float(mesh_rows[-1]["fundamental_neff"])
        assert 1.45 < final_neff < 2.04

        width_rows = read_csv(v8_out / "waveguide_2d_cross_section_sweep.csv")
        nominal = next(row for row in width_rows if int(row["core_width_nm"]) == 300)
        assert int(nominal["scalar_bound_mode_count"]) == 1
        assert float(nominal["fundamental_neff"]) > 1.457
        assert float(width_rows[-1]["fundamental_neff"]) > float(width_rows[0]["fundamental_neff"])

        v8_required = [
            "dbr_angle_polarization_sweep.csv", "dbr_angle_polarization_sweep.svg",
            "dbr_layer_error_monte_carlo.csv", "dbr_layer_error_monte_carlo.svg",
            "waveguide_2d_mesh_convergence.csv", "waveguide_2d_mesh_convergence.svg",
            "waveguide_2d_cross_section_sweep.csv", "v8_sensitivity_summary.json",
        ]
        missing = [name for name in v8_required if not (v8_out / name).is_file()]
        if missing:
            raise RuntimeError(f"Missing v8 outputs: {missing}")

        print("TRIFLECT software verification passed.")
        print(f"v7 ideal DBR reflectance at 619 nm: {dbr_v7:.5f}%")
        print(f"v7 scalar EIM waveguide neff: {neff_eim:.6f}")
        print(f"v7 Option A arithmetic audit: {float(link['recomputed_from_rounded_v6_inputs_pct']):.4f}%")
        print(f"v8 scalar 2-D waveguide neff at 10 nm grid: {final_neff:.6f}")
        print(f"v8 DBR Monte Carlo scenarios: {len(mc_rows)} x 500 samples")
        print("These checks establish software reproducibility only; no physical validation is implied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

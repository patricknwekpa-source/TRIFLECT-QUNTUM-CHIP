#!/usr/bin/env python3
"""Run TRIFLECT v7/v8 software reproducibility and configuration-integrity checks.

A successful run verifies code execution and selected numerical invariants. It
does not validate a fabricated device, full-vector material realism, a cavity-QED
interface or a quantum-entanglement protocol.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config" / "design_assumptions.json"
V7_SCRIPT = ROOT / "simulations" / "triflect_v7_simulations.py"
V8_SCRIPT = ROOT / "simulations" / "triflect_v8_sensitivity_studies.py"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def run_script(script: Path, output: Path, env: dict[str, str],
               extra: list[str] | None = None) -> None:
    command = [
        sys.executable, str(script),
        "--config", str(CONFIG),
        "--output-dir", str(output),
    ]
    if extra:
        command.extend(extra)
    subprocess.run(command, cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)


def main() -> int:
    env = os.environ.copy()
    env.setdefault("MPLBACKEND", "Agg")
    config_hash = hashlib.sha256(CONFIG.read_bytes()).hexdigest()
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    target_wavelength_nm = float(config["wavelength_nm"])
    core = config["waveguide"]
    settings = config["simulation_settings"]

    with tempfile.TemporaryDirectory(prefix="triflect-verify-") as tmp:
        temp_root = Path(tmp)
        v7_out = temp_root / "v7"
        v8_out = temp_root / "v8"

        run_script(V7_SCRIPT, v7_out, env)
        v7 = json.loads((v7_out / "simulation_summary.json").read_text(encoding="utf-8"))
        assert v7["configuration_sha256"] == config_hash
        dbr_v7 = float(v7["dbr"]["reflectance_at_design_wavelength_pct"])
        assert 99.90 < dbr_v7 < 100.0, f"Unexpected v7 DBR reflectance: {dbr_v7}"

        wg_v7 = v7["waveguide"]
        neff_values = wg_v7["lateral_scalar_eim_bound_modes_at_configured_width"]
        assert neff_values, "Configured v7 waveguide should have at least one scalar EIM bound mode."
        neff_eim = float(neff_values[0])
        assert float(core["cladding_index_assumed"]) < neff_eim < float(core["core_index_assumed"])
        assert wg_v7["core_width_nm"] == float(core["core_width_nm"])
        assert wg_v7["core_height_nm"] == float(core["core_height_nm"])
        assert wg_v7["geometry_status"] == core["geometry_status"]

        link = v7["link_budget"]
        option_a = float(link["recomputed_from_configured_factors_pct"])
        option_b = float(link["optionB_with_configured_idealised_bell_projection_pct"])
        assert 7.4 < option_a < 7.8, f"Unexpected v7 Option A arithmetic audit: {option_a}"
        assert 0.7 < option_b < 0.9, f"Unexpected v7 Option B arithmetic audit: {option_b}"

        v7_required = [
            "dbr_spectrum.png", "dbr_spectrum.svg",
            "dbr_thickness_sensitivity.csv", "waveguide_eim_width_sweep.svg",
            "waveguide_width_sweep.csv", "link_budget_path_loss_sweep.csv",
            "run_manifest.json",
        ]
        missing = [name for name in v7_required if not (v7_out / name).is_file()]
        if missing:
            raise RuntimeError(f"Missing v7 outputs: {missing}")

        run_script(V8_SCRIPT, v8_out, env, ["--mc-samples", "500"])
        v8 = json.loads((v8_out / "v8_sensitivity_summary.json").read_text(encoding="utf-8"))
        assert v8["configuration_sha256"] == config_hash
        assert float(v8["waveguide_assumptions"]["core_width_nm"]) == float(core["core_width_nm"])
        assert float(v8["waveguide_assumptions"]["core_height_nm"]) == float(core["core_height_nm"])

        angle_rows = read_csv(v8_out / "dbr_angle_polarization_sweep.csv")
        normal = {
            row["polarization"]: float(row["reflectance_at_design_wavelength_pct"])
            for row in angle_rows if float(row["incidence_angle_deg"]) == 0.0
        }
        assert set(normal) == {"TE", "TM"}
        assert abs(normal["TE"] - normal["TM"]) < 1e-8
        assert 99.90 < normal["TE"] < 100.0

        mc_rows = read_csv(v8_out / "dbr_layer_error_monte_carlo.csv")
        assert len(mc_rows) == len(settings["v8"]["monte_carlo"]["layer_thickness_sigma_nm"])
        for row in mc_rows:
            p05 = float(row["p05_reflectance_pct"])
            median = float(row["median_reflectance_pct"])
            p95 = float(row["p95_reflectance_pct"])
            assert p05 <= median <= p95
            assert int(row["samples"]) == 500

        mesh_rows = read_csv(v8_out / "waveguide_2d_mesh_convergence.csv")
        assert len(mesh_rows) == len(settings["v8"]["scalar_waveguide_2d"]["mesh_step_nm"])
        final_neff = float(mesh_rows[-1]["fundamental_neff"])
        assert float(core["cladding_index_assumed"]) < final_neff < float(core["core_index_assumed"])

        width_rows = read_csv(v8_out / "waveguide_2d_cross_section_sweep.csv")
        assert len(width_rows) == len(settings["v8"]["scalar_waveguide_2d"]["width_sweep_nm"])
        nominal = next(
            row for row in width_rows
            if float(row["core_width_nm"]) == float(core["core_width_nm"])
        )
        assert int(nominal["scalar_bound_mode_count"]) >= 1
        assert float(nominal["fundamental_neff"]) > float(core["cladding_index_assumed"])
        assert float(width_rows[-1]["fundamental_neff"]) > float(width_rows[0]["fundamental_neff"])

        v8_required = [
            "dbr_angle_polarization_sweep.csv", "dbr_angle_polarization_sweep.svg",
            "dbr_layer_error_monte_carlo.csv", "dbr_layer_error_monte_carlo.svg",
            "waveguide_2d_mesh_convergence.csv", "waveguide_2d_mesh_convergence.svg",
            "waveguide_2d_cross_section_sweep.csv", "v8_sensitivity_summary.json",
            "run_manifest.json",
        ]
        missing = [name for name in v8_required if not (v8_out / name).is_file()]
        if missing:
            raise RuntimeError(f"Missing v8 outputs: {missing}")

        print("TRIFLECT v7/v8 configuration-driven software verification passed.")
        print(f"Shared configuration SHA-256: {config_hash}")
        print(f"Design wavelength: {target_wavelength_nm:g} nm")
        print(f"v7 ideal DBR reflectance: {dbr_v7:.5f}%")
        print(f"v7 scalar EIM neff at configured cross-section: {neff_eim:.6f}")
        print(f"v7 Option A product-only audit: {option_a:.4f}%")
        print(f"v8 scalar 2-D neff at finest configured grid: {final_neff:.6f}")
        print(f"v8 Monte Carlo scenarios: {len(mc_rows)} x 500 samples")
        print("No physical validation is implied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

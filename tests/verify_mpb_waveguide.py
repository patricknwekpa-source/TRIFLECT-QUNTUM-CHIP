#!/usr/bin/env python3
"""Validate the schema and physical bounds of a completed MPB mode-screen run."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import math

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "design_assumptions.json"
SUMMARY = ROOT / "results" / "mpb_full_vector_waveguide" / "mpb_waveguide_summary.json"


def main() -> int:
    if not SUMMARY.is_file():
        raise FileNotFoundError(f"MPB summary not found: {SUMMARY}")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    expected_hash = hashlib.sha256(CONFIG.read_bytes()).hexdigest()
    assert summary["configuration_sha256"] == expected_hash
    assert summary["status"] == "FULL_VECTOR_EIGENMODE_SCREENING_COMPLETED"
    assert summary["not_physical_validation"] is True

    core_n = float(config["waveguide"]["core_index_assumed"])
    clad_n = float(config["waveguide"]["cladding_index_assumed"])
    assert summary["inputs"]["core_width_nm"] == float(config["waveguide"]["core_width_nm"])
    assert summary["inputs"]["core_height_nm"] == float(config["waveguide"]["core_height_nm"])

    all_modes = [
        mode
        for run in summary["runs"]
        for mode in run["modes"]
    ]
    if not all_modes:
        raise AssertionError("MPB summary contains no guided modes.")
    for mode in all_modes:
        neff = float(mode["effective_index"])
        confinement = float(mode["core_electric_energy_fraction"])
        assert math.isfinite(neff) and clad_n < neff < core_n
        assert math.isfinite(confinement) and 0.0 <= confinement <= 1.0
    assert len(summary["runs"]) >= 1

    print("MPB full-vector mode-screen output passed schema and physical-bound checks.")
    print(f"Guided mode records across convergence runs: {len(all_modes)}")
    print(f"Configured cross-section: {summary['inputs']['core_width_nm']} x {summary['inputs']['core_height_nm']} nm")
    print(f"Convergence status: {summary['convergence']['status']}")
    print("The checked geometry is a legacy assumption, not an actual-device measurement.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

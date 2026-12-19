#!/usr/bin/env python3
"""Validate the independent scalar-slab sanity check output."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "design_assumptions.json"
REPORT = ROOT / "results" / "mpb_scalar_benchmark" / "analytic_slab_crosscheck.json"


def main() -> int:
    config_raw = CONFIG.read_bytes()
    cfg = json.loads(config_raw.decode("utf-8"))
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["configuration_sha256"] == hashlib.sha256(config_raw).hexdigest()
    assert report["status"] == "PASS_ANALYTICAL_SLAB_SANITY_CHECK"
    slab = float(report["analytical_scalar_slab"]["fundamental_even_TE_effective_index"])
    n_clad = float(cfg["waveguide"]["cladding_index_assumed"])
    n_core = float(cfg["waveguide"]["core_index_assumed"])
    assert n_clad < slab < n_core
    assert len(report["mpb_comparison"]) >= 2
    for row in report["mpb_comparison"]:
        assert row["within_expected_symmetric_slab_bound"] is True
        assert n_clad < float(row["mpb_full_vector_neff"]) < slab
    print("Independent scalar slab sanity check passed.")
    print(f"Analytical vertical TE0 n_eff: {slab:.6f}")
    print("MPB strip modes fall below this slab bound and above the cladding index.")
    print("This is a scalar plausibility bound, not a second full-vector solver.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

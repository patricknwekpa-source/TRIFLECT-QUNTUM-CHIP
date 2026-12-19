#!/usr/bin/env python3
"""Analytical symmetric-slab sanity cross-check against the provisional MPB guide.

This is an independent scalar 1-D slab calculation, not a second full-vector
strip-waveguide solver. The fundamental slab neff is an upper comparison bound
for a laterally confined strip mode under the same symmetric-cladding assumptions.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "design_assumptions.json"
DEFAULT_MPB = ROOT / "results" / "mpb_full_vector_waveguide" / "mpb_waveguide_summary.json"
DEFAULT_OUTPUT = ROOT / "results" / "mpb_scalar_benchmark" / "analytic_slab_crosscheck.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--mpb-summary", type=Path, default=DEFAULT_MPB)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    raw = args.config.read_bytes()
    cfg = json.loads(raw.decode("utf-8"))
    config_hash = hashlib.sha256(raw).hexdigest()
    wavelength_um = float(cfg["wavelength_nm"]) * 1e-3
    wg = cfg["waveguide"]
    n_core = float(wg["core_index_assumed"])
    n_clad = float(wg["cladding_index_assumed"])
    thickness_um = float(wg["core_height_nm"]) * 1e-3
    if not (n_core > n_clad > 1.0 and wavelength_um > 0 and thickness_um > 0):
        raise ValueError("Invalid scalar slab inputs.")

    k0 = 2.0 * np.pi / wavelength_um
    v_number = 0.5 * k0 * thickness_um * np.sqrt(n_core**2 - n_clad**2)
    upper_u = min(v_number, np.pi / 2.0) - 1e-12

    def even_te_residual(u: float) -> float:
        return u * np.tan(u) - np.sqrt(max(v_number**2 - u**2, 0.0))

    u0 = brentq(even_te_residual, 1e-12, upper_u, xtol=1e-14)
    slab_neff = np.sqrt(n_core**2 - (2.0 * u0 / (k0 * thickness_um)) ** 2)

    mpb = json.loads(args.mpb_summary.read_text(encoding="utf-8"))
    expected_hash = mpb["configuration_sha256"]
    if expected_hash != config_hash:
        raise ValueError(
            "MPB summary and scalar check use different design_assumptions.json hashes. "
            "Regenerate the MPB baseline before comparing."
        )
    resolution = int(max(cfg["simulation_settings"]["mpb_full_vector_waveguide"]["resolution_pixels_per_um"]))
    supercell = max(
        cfg["simulation_settings"]["mpb_full_vector_waveguide"]["transverse_supercells_um"],
        key=lambda pair: float(pair[0]) * float(pair[1]),
    )
    run_id = f"res{resolution}_y{float(supercell[0]):g}_z{float(supercell[1]):g}"
    mpb_run = next((run for run in mpb["runs"] if run["run_id"] == run_id), None)
    if mpb_run is None:
        raise ValueError(f"Could not find expected highest-resolution/largest-domain run {run_id}.")
    modes = mpb_run.get("modes", [])
    if not modes:
        raise ValueError("The selected MPB run contains no mode records.")

    comparisons = []
    for mode in modes:
        neff = float(mode["effective_index"])
        comparisons.append({
            "band": int(mode["band"]),
            "mpb_full_vector_neff": neff,
            "scalar_slab_neff_upper_reference": float(slab_neff),
            "within_expected_symmetric_slab_bound": bool(n_clad < neff < slab_neff),
            "relative_gap_to_scalar_slab_bound": float((slab_neff - neff) / slab_neff),
        })
    all_within = all(item["within_expected_symmetric_slab_bound"] for item in comparisons)
    result = {
        "status": "PASS_ANALYTICAL_SLAB_SANITY_CHECK" if all_within else "REVIEW_SCALAR_SLAB_BOUND",
        "configuration": str(args.config.resolve()),
        "configuration_sha256": config_hash,
        "mpb_summary": str(args.mpb_summary.resolve()),
        "inputs": {
            "wavelength_nm": float(cfg["wavelength_nm"]),
            "core_material": wg["core_material"],
            "core_index_assumed": n_core,
            "cladding_material": wg["cladding_material"],
            "cladding_index_assumed": n_clad,
            "core_height_nm": float(wg["core_height_nm"]),
            "model": "symmetric, lossless, isotropic 1-D slab; fundamental even TE branch",
        },
        "analytical_scalar_slab": {
            "normalised_frequency_V": float(v_number),
            "u_root": float(u0),
            "fundamental_even_TE_effective_index": float(slab_neff),
        },
        "mpb_comparison": comparisons,
        "scope_warning": "This is a scalar slab sanity bound, not an independent full-vector 2-D strip-waveguide solver and not physical-device validation.",
        "interpretation": (
            "The 2-D MPB strip-mode effective indices lie between the cladding index and the corresponding symmetric vertical-slab TE0 effective index."
            if all_within else
            "At least one MPB branch did not fall inside the expected scalar slab bound; inspect mode identity, geometry and solver setup."
        ),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not all_within:
        raise SystemExit(1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

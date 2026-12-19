#!/usr/bin/env python3
"""Synthetic transfer-matrix tests; not actual DBR material constants."""
from __future__ import annotations

import sys
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.dbr_dispersive_tmm import simulate, transfer_matrix_rt  # noqa: E402


def main() -> int:
    # Bare interface has the Fresnel normal-incidence result.
    r, t, a, _, _ = transfer_matrix_rt(
        619.0, 0.0, "TE", 2.0 + 0j, 1.5 + 0j, []
    )
    expected = ((2.0 - 1.5) / (2.0 + 1.5)) ** 2
    assert abs(r - expected) < 1e-12
    assert abs(a) < 1e-12
    assert abs(r + t - 1.0) < 1e-12

    # Synthetic eight-layer quarter-wave stack at its design wavelength.
    wavelength = 620.0
    n_low, n_high = 1.45 + 0j, 2.10 + 0j
    layers = []
    for _ in range(6):
        layers.append((n_low, wavelength / (4 * n_low.real)))
        layers.append((n_high, wavelength / (4 * n_high.real)))
    rb, tb, ab, _, _ = transfer_matrix_rt(
        wavelength, 0.0, "TE", 2.4 + 0j, 1.45 + 0j, layers
    )
    assert rb > 0.95
    assert abs(rb + tb + ab - 1.0) < 1e-9

    # A synthetic lossy finite layer must give nonnegative absorptance within tolerance.
    rl, tl, al, _, _ = transfer_matrix_rt(
        620.0, 10.0, "TM", 2.4 + 0j, 1.45 + 0j,
        [(2.1 + 0.01j, 73.8)],
    )
    assert 0 <= rl <= 1
    assert 0 <= tl <= 1
    assert -1e-9 <= al <= 1

    # Full-spectrum, multi-angle Monte Carlo path with synthetic optical-constant uncertainties.
    synthetic_table = {}
    for name, n_value, n_sigma in (
        ("diamond", 2.4, 0.001),
        ("silica", 1.45, 0.001),
        ("titania", 2.1, 0.004),
    ):
        synthetic_table[name] = {
            "wavelength_nm": np.array([600.0, 640.0]),
            "temperature_K": __import__("numpy").array([3.0, 3.0]),
            "n_real": __import__("numpy").array([n_value, n_value]),
            "k_imag": __import__("numpy").array([0.0, 0.0]),
            "uncertainty_n": __import__("numpy").array([n_sigma, n_sigma]),
            "uncertainty_k": __import__("numpy").array([0.0, 0.0]),
            "source_ids": ["synthetic"],
            "sample_ids": ["synthetic"],
        }
    config = {
        "status": "REVIEWED_DISPERSIVE_DBR_INPUT",
        "model_authorized": True,
        "target_temperature_K": 3.0,
        "temperature_tolerance_K": 0.0,
        "wavelength_sweep_nm": [600.0, 620.0, 640.0],
        "design_wavelength_nm": 620.0,
        "incidence_angles_deg": [0.0, 20.0],
        "polarizations": ["TE", "TM"],
        "incident_material": "diamond",
        "substrate_material": "silica",
        "layers_from_incident_side": [
            {"material": "titania", "thickness_nm": 73.8, "thickness_uncertainty_nm": 0.2},
            {"material": "silica", "thickness_nm": 106.9, "thickness_uncertainty_nm": 0.2},
        ],
        "uncertainty_analysis": {"sample_count": 100, "random_seed": 23},
        "review": {
            "layer_sequence_reviewed": True,
            "thicknesses_reviewed": True,
            "optical_constants_reviewed": True,
            "reviewer_role": "synthetic unit test",
            "review_date": "2026-12-19",
            "review_record": "Synthetic optical table only; not physical DBR data."
        }
    }
    report = simulate(config, synthetic_table)
    assert len(report["spectral_results"]) == 12
    assert report["uncertainty_analysis"]["sample_count"] == 100
    assert all("reflectance_uncertainty" in row for row in report["spectral_results"])
    assert set(report["polarization_summaries"]) == {"TE@0deg", "TE@20deg", "TM@0deg", "TM@20deg"}

    print("PASS: Fresnel limit, synthetic quarter-wave reflector and lossy TE/TM power accounting.")
    print("All refractive indices and thicknesses are synthetic test values only.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

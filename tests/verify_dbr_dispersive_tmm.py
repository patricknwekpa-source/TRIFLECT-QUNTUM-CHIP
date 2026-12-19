#!/usr/bin/env python3
"""Synthetic transfer-matrix tests; not actual DBR material constants."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.dbr_dispersive_tmm import transfer_matrix_rt  # noqa: E402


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

    print("PASS: Fresnel limit, synthetic quarter-wave reflector and lossy TE/TM power accounting.")
    print("All refractive indices and thicknesses are synthetic test values only.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

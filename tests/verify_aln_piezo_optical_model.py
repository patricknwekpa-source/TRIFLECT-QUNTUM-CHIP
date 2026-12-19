#!/usr/bin/env python3
"""Synthetic constitutive-law tests; not measured AlN material data."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.aln_piezo_optical_model import (  # noqa: E402
    inverse_index_voigt_to_tensor,
    solve_constitutive_response,
    strain_voigt_to_tensor,
)


def main() -> int:
    stiffness = np.eye(6) * 1.0e11
    piezo = np.zeros((3, 6))
    piezo[0, 0] = 0.5  # Deliberately synthetic unit-test coefficient.
    electric = np.array([1.0e6, 0.0, 0.0])
    free = solve_constitutive_response(stiffness, piezo, electric, [])
    assert abs(free[0] - 5.0e-6) < 1e-12
    assert np.max(np.abs(free[1:])) < 1e-12
    clamped = solve_constitutive_response(stiffness, piezo, electric, [0, 1, 2, 3, 4, 5])
    assert np.max(np.abs(clamped)) < 1e-12

    strain_tensor = strain_voigt_to_tensor(np.array([1, 2, 3, 4, 5, 6], dtype=float))
    assert np.allclose(strain_tensor, strain_tensor.T)
    assert strain_tensor[1, 2] == 2.0
    inverse = inverse_index_voigt_to_tensor(np.array([1, 2, 3, 4, 5, 6], dtype=float))
    assert inverse[1, 2] == 2.0
    assert inverse[0, 1] == 3.0

    print("PASS: synthetic linear-piezoelectric free/clamped response and Voigt tensor mapping.")
    print("Synthetic coefficients are algebraic test values, not AlN property data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

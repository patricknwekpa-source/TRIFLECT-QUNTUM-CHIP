#!/usr/bin/env python3
"""Synthetic checks for the reduced-order cantilever FEM."""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.aln_cantilever_reduced_fem import CantileverInputError, solve_beam


def main() -> int:
    E, rho = 300e9, 3260.0
    width, thickness, length = 5e-6, 0.5e-6, 100e-6
    curvature_per_volt, voltage = 2000.0, 0.01
    result = solve_beam(E, rho, width, thickness, length,
                        curvature_per_volt, voltage, element_count=20)
    expected_curvature = curvature_per_volt * voltage
    expected_tip = 0.5 * expected_curvature * length**2
    expected_slope = expected_curvature * length
    assert math.isclose(result["tip_deflection_m"], expected_tip, rel_tol=2e-8, abs_tol=1e-15)
    assert math.isclose(result["tip_slope_rad"], expected_slope, rel_tol=2e-8, abs_tol=1e-12)

    area = width * thickness
    inertia = width * thickness**3 / 12.0
    beta1 = 1.875104068711961
    expected_frequency = beta1**2/(2*math.pi*length**2)*math.sqrt(E*inertia/(rho*area))
    assert abs(result["first_bending_resonance_Hz"]/expected_frequency - 1.0) < 0.01

    doubled = solve_beam(E, rho, width, thickness, length,
                         curvature_per_volt, 2*voltage, element_count=20)
    assert math.isclose(doubled["tip_deflection_m"], 2*result["tip_deflection_m"], rel_tol=1e-10)
    try:
        solve_beam(E, rho, width, thickness, length, curvature_per_volt, voltage, element_count=1)
    except CantileverInputError:
        pass
    else:
        raise AssertionError("One-element invalid mesh should be rejected.")
    print("PASS: reduced FEM static response, first-mode frequency and voltage scaling.")
    print("All parameters are synthetic; no AlN device prediction is asserted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

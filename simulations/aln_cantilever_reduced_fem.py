#!/usr/bin/env python3
"""Reduced-order Euler-Bernoulli finite-element model for an AlN cantilever.

The model accepts a reviewed, stack-specific effective piezo-curvature-per-volt
coefficient and solves static deflection plus the first bending resonance. It
does not solve the 3-D electric field, piezoelectric tensor, multilayer neutral
axis, electrode fringing, nonlinearities or full device multiphysics.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.linalg import eigh

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "aln_cantilever_reduced_fem_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "aln_cantilever_reduced_fem" / "summary.json"


class CantileverInputError(ValueError):
    """Raised when cantilever FEM inputs are incomplete or invalid."""


def element_matrices(E: float, I: float, rho: float, area: float, length: float) -> tuple[np.ndarray, np.ndarray]:
    if min(E, I, rho, area, length) <= 0:
        raise CantileverInputError("E, I, density, area and element length must be positive.")
    l = length
    k = (E * I / l**3) * np.array([
        [12, 6*l, -12, 6*l],
        [6*l, 4*l*l, -6*l, 2*l*l],
        [-12, -6*l, 12, -6*l],
        [6*l, 2*l*l, -6*l, 4*l*l],
    ], dtype=float)
    m = (rho * area * l / 420.0) * np.array([
        [156, 22*l, 54, -13*l],
        [22*l, 4*l*l, 13*l, -3*l*l],
        [54, 13*l, 156, -22*l],
        [-13*l, -3*l*l, -22*l, 4*l*l],
    ], dtype=float)
    return k, m


def solve_beam(
    youngs_modulus_Pa: float,
    density_kg_m3: float,
    width_m: float,
    thickness_m: float,
    length_m: float,
    curvature_per_volt_per_m: float,
    voltage_V: float,
    element_count: int = 20,
) -> dict[str, float]:
    values = (youngs_modulus_Pa, density_kg_m3, width_m, thickness_m, length_m,
              curvature_per_volt_per_m, voltage_V)
    if not all(math.isfinite(float(value)) for value in values):
        raise CantileverInputError("All cantilever parameters must be finite.")
    if min(youngs_modulus_Pa, density_kg_m3, width_m, thickness_m, length_m) <= 0:
        raise CantileverInputError("Material properties and beam dimensions must be positive.")
    if isinstance(element_count, bool) or int(element_count) != element_count or element_count < 2:
        raise CantileverInputError("element_count must be an integer of at least 2.")

    area = width_m * thickness_m
    second_moment = width_m * thickness_m**3 / 12.0
    EI = youngs_modulus_Pa * second_moment
    nodes = int(element_count) + 1
    dof_count = 2 * nodes
    stiffness = np.zeros((dof_count, dof_count), dtype=float)
    mass = np.zeros_like(stiffness)
    force = np.zeros(dof_count, dtype=float)
    element_length = length_m / int(element_count)
    curvature = curvature_per_volt_per_m * voltage_V

    for element in range(int(element_count)):
        local_k, local_m = element_matrices(
            youngs_modulus_Pa, second_moment, density_kg_m3, area, element_length
        )
        indices = np.array([2*element, 2*element+1, 2*element+2, 2*element+3])
        stiffness[np.ix_(indices, indices)] += local_k
        mass[np.ix_(indices, indices)] += local_m
        # Consistent element load for a constant stress-free piezo curvature:
        # integral(B^T * EI * curvature dx) = EI*curvature*[0,-1,0,1].
        force[indices] += EI * curvature * np.array([0.0, -1.0, 0.0, 1.0])

    free = np.arange(2, dof_count)  # clamp transverse displacement and rotation at x=0
    kff = stiffness[np.ix_(free, free)]
    mff = mass[np.ix_(free, free)]
    try:
        displacement = np.zeros(dof_count, dtype=float)
        displacement[free] = np.linalg.solve(kff, force[free])
        eigenvalues = eigh(kff, mff, subset_by_index=[0, 0], eigvals_only=True)
    except (np.linalg.LinAlgError, ValueError) as exc:
        raise CantileverInputError(f"Reduced beam solve failed: {exc}") from exc
    if eigenvalues.size == 0 or not np.isfinite(eigenvalues[0]) or eigenvalues[0] <= 0:
        raise CantileverInputError("The first bending eigenvalue must be finite and positive.")

    return {
        "tip_deflection_m": float(displacement[-2]),
        "tip_slope_rad": float(displacement[-1]),
        "first_bending_resonance_Hz": float(math.sqrt(float(eigenvalues[0])) / (2.0 * math.pi)),
        "curvature_per_m": float(curvature),
        "second_moment_m4": float(second_moment),
        "flexural_rigidity_N_m2": float(EI),
        "element_count": int(element_count),
    }


def simulate(config: dict[str, Any]) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_REDUCED_ALN_CANTILEVER_INPUT":
        raise CantileverInputError("status must be REVIEWED_REDUCED_ALN_CANTILEVER_INPUT.")
    if config.get("model_authorized") is not True:
        raise CantileverInputError("model_authorized must be true after review.")
    review = config.get("review") or {}
    for key in ("effective_curvature_reviewed", "beam_geometry_reviewed", "material_data_reviewed"):
        if review.get(key) is not True:
            raise CantileverInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise CantileverInputError(f"review.{key} is required.")
    beam = config.get("beam") or {}
    required = ("youngs_modulus_Pa", "density_kg_m3", "width_m", "thickness_m",
                "length_m", "effective_piezo_curvature_per_volt_per_m",
                "applied_voltage_V", "element_count", "curvature_source")
    for key in required:
        if beam.get(key) in (None, "", [], {}):
            raise CantileverInputError(f"beam.{key} is required.")
    result = solve_beam(
        float(beam["youngs_modulus_Pa"]), float(beam["density_kg_m3"]),
        float(beam["width_m"]), float(beam["thickness_m"]), float(beam["length_m"]),
        float(beam["effective_piezo_curvature_per_volt_per_m"]),
        float(beam["applied_voltage_V"]), int(beam["element_count"]),
    )
    return {
        "status": "ALN_CANTILEVER_REDUCED_FEM_COMPLETED",
        "model_scope": "1-D Euler-Bernoulli Hermite beam FEM with externally supplied effective piezo curvature",
        "curvature_source": beam["curvature_source"],
        "results": result,
        "limitations": [
            "Effective curvature per volt must come from a reviewed stack calculation or calibration; it is not inferred here.",
            "No 3-D electric-field, electrode-fringing, multilayer neutral-axis or tensor-coupled solve is performed.",
            "Linear, small-deflection Euler-Bernoulli assumptions omit shear deformation, nonlinear response, hysteresis and damping.",
            "The first resonance is an ideal undamped beam eigenfrequency, not a measured actuator resonance."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        report = simulate(json.loads(raw.decode("utf-8")))
    except (CantileverInputError, KeyError, TypeError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({"status": "PASS_FAIL_CLOSED_ALN_CANTILEVER_TEMPLATE",
                              "configuration_sha256": digest, "simulation_executed": False,
                              "reason": str(exc)}, indent=2))
            return 0
        print(json.dumps({"status": "BLOCKED_INCOMPLETE_ALN_CANTILEVER_INPUT",
                          "configuration_sha256": digest, "reason": str(exc)}, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected reduced AlN cantilever template to remain blocked.")
    report["configuration_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

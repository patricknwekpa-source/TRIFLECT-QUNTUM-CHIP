#!/usr/bin/env python3
"""Bounded robust optimisation of a real-index DBR screening model.

Optimises two layer-thickness scale factors and linear pair-to-pair chirps over
a user-supplied wavelength/angle/TE-TM grid. A post-optimisation Monte Carlo
screen applies independent per-layer thickness error. This is not a coating
process model, dispersive-material simulation or physical device prediction.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "dbr_robust_optimization_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "dbr_robust_optimization" / "summary.json"


class OptimizationInputError(ValueError):
    """Raised when DBR optimisation inputs are incomplete or invalid."""


def validate_config(config: dict[str, Any]) -> None:
    if config.get("status") != "REVIEWED_DBR_OPTIMIZATION_INPUT":
        raise OptimizationInputError("status must be REVIEWED_DBR_OPTIMIZATION_INPUT.")
    if config.get("model_authorized") is not True:
        raise OptimizationInputError("model_authorized must be true after review.")
    review = config.get("review") or {}
    for key in ("optical_indices_reviewed", "layer_order_reviewed", "objective_reviewed"):
        if review.get(key) is not True:
            raise OptimizationInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise OptimizationInputError(f"review.{key} is required.")
    design = config.get("design") or {}
    required = ("center_wavelength_nm", "bandwidth_nm", "pair_count",
                "incident_index", "exit_index", "first_layer", "second_layer",
                "incidence_angles_deg", "wavelength_samples")
    for key in required:
        if design.get(key) in (None, "", [], {}):
            raise OptimizationInputError(f"design.{key} is required.")
    for name in ("first_layer", "second_layer"):
        layer = design[name]
        if not isinstance(layer, dict) or not layer.get("name"):
            raise OptimizationInputError(f"design.{name} must include a name.")
        for key in ("n_real", "quarter_wave_thickness_nm"):
            if not math.isfinite(float(layer[key])) or float(layer[key]) <= 0:
                raise OptimizationInputError(f"design.{name}.{key} must be finite and positive.")
    if not math.isfinite(float(design["center_wavelength_nm"])) or float(design["center_wavelength_nm"]) <= 0:
        raise OptimizationInputError("center_wavelength_nm must be finite and positive.")
    if not math.isfinite(float(design["bandwidth_nm"])) or not 0 < float(design["bandwidth_nm"]) < 2*float(design["center_wavelength_nm"]):
        raise OptimizationInputError("bandwidth_nm must be positive and smaller than twice the center wavelength.")
    if int(design["pair_count"]) < 2 or int(design["pair_count"]) > 30:
        raise OptimizationInputError("pair_count must be between 2 and 30.")
    if int(design["wavelength_samples"]) < 3:
        raise OptimizationInputError("wavelength_samples must be at least 3.")
    if min(float(design["incident_index"]), float(design["exit_index"])) <= 0:
        raise OptimizationInputError("Incident and exit indices must be positive.")
    if not isinstance(design["incidence_angles_deg"], list) or not design["incidence_angles_deg"]:
        raise OptimizationInputError("incidence_angles_deg must be a nonempty list.")
    if any(not 0 <= float(angle) < 89 for angle in design["incidence_angles_deg"]):
        raise OptimizationInputError("Incidence angles must lie in [0,89) degrees.")
    settings = config.get("optimizer") or {}
    if int(settings.get("monte_carlo_samples", 0)) < 100:
        raise OptimizationInputError("optimizer.monte_carlo_samples must be at least 100.")
    if float(settings.get("tolerance_sigma_nm", -1)) < 0:
        raise OptimizationInputError("optimizer.tolerance_sigma_nm must be nonnegative.")
    for key in ("scale_bounds", "chirp_bounds"):
        bounds = settings.get(key)
        if not isinstance(bounds, list) or len(bounds) != 2 or float(bounds[1]) <= float(bounds[0]):
            raise OptimizationInputError(f"optimizer.{key} must be [min,max] with max > min.")
    if not float(settings["scale_bounds"][0]) <= 1.0 <= float(settings["scale_bounds"][1]):
        raise OptimizationInputError("scale_bounds must contain the nominal scale 1.0.")
    if not float(settings["chirp_bounds"][0]) <= 0.0 <= float(settings["chirp_bounds"][1]):
        raise OptimizationInputError("chirp_bounds must contain the nominal chirp 0.0.")


def build_thicknesses(parameters: np.ndarray, pair_count: int,
                      first_base_nm: float, second_base_nm: float) -> np.ndarray:
    scale_a, scale_b, chirp_a, chirp_b = [float(value) for value in parameters]
    pair_coordinate = np.linspace(-1.0, 1.0, pair_count)
    values = []
    for coordinate in pair_coordinate:
        values.extend((
            first_base_nm * (scale_a + chirp_a * coordinate),
            second_base_nm * (scale_b + chirp_b * coordinate),
        ))
    thicknesses = np.asarray(values, dtype=float)
    if np.any(thicknesses <= 0) or not np.all(np.isfinite(thicknesses)):
        raise OptimizationInputError("Optimised layer thicknesses must all be finite and positive.")
    return thicknesses


def stack_reflectance(
    wavelength_nm: float, angle_deg: float, polarization: str,
    incident_index: float, exit_index: float,
    layer_indices: np.ndarray, thicknesses_nm: np.ndarray,
) -> float:
    if polarization not in ("TE", "TM"):
        raise OptimizationInputError("polarization must be TE or TM.")
    if wavelength_nm <= 0 or thicknesses_nm.shape != layer_indices.shape:
        raise OptimizationInputError("Wavelength and layer arrays are invalid.")
    theta0 = math.radians(angle_deg)
    invariant = incident_index * math.sin(theta0)
    sine_layers = invariant / layer_indices
    sine_exit = invariant / exit_index
    if np.any(np.abs(sine_layers) >= 1.0) or abs(sine_exit) >= 1.0:
        raise OptimizationInputError("The requested angle produces an evanescent layer or exit medium; reduce the angle.")
    angles = np.arcsin(sine_layers)
    exit_angle = math.asin(sine_exit)
    def admittance(index: float, angle: float) -> float:
        cosine = math.cos(angle)
        return index*cosine if polarization == "TE" else index/cosine
    q0 = admittance(incident_index, theta0)
    qs = admittance(exit_index, exit_angle)
    matrix = np.eye(2, dtype=complex)
    for index, thickness, angle in zip(layer_indices, thicknesses_nm, angles):
        q = admittance(float(index), float(angle))
        delta = 2.0*math.pi*float(index)*float(thickness)*math.cos(float(angle))/wavelength_nm
        layer = np.array([[math.cos(delta), 1j*math.sin(delta)/q],
                          [1j*q*math.sin(delta), math.cos(delta)]], dtype=complex)
        matrix = matrix @ layer
    b = matrix[0, 0] + matrix[0, 1]*qs
    c = matrix[1, 0] + matrix[1, 1]*qs
    denominator = q0*b + c
    if abs(denominator) <= 1e-15:
        raise OptimizationInputError("Transfer-matrix denominator is numerically singular.")
    return float(np.clip(abs((q0*b-c)/denominator)**2, 0.0, 1.0))


def run(config: dict[str, Any]) -> dict[str, Any]:
    validate_config(config)
    design = config["design"]
    settings = config["optimizer"]
    pairs = int(design["pair_count"])
    layer_a = design["first_layer"]
    layer_b = design["second_layer"]
    pair_indices = np.asarray([
        float(layer_a["n_real"]) if index % 2 == 0 else float(layer_b["n_real"])
        for index in range(2*pairs)
    ])
    wavelengths = np.linspace(
        float(design["center_wavelength_nm"])-float(design["bandwidth_nm"])/2,
        float(design["center_wavelength_nm"])+float(design["bandwidth_nm"])/2,
        int(design["wavelength_samples"]),
    )
    angles = [float(value) for value in design["incidence_angles_deg"]]
    n_in, n_out = float(design["incident_index"]), float(design["exit_index"])
    base_a = float(layer_a["quarter_wave_thickness_nm"])
    base_b = float(layer_b["quarter_wave_thickness_nm"])
    weight = float(settings.get("robustness_weight", 0.25))
    if not 0 <= weight <= 1:
        raise OptimizationInputError("robustness_weight must lie in [0,1].")

    def response(parameters: np.ndarray, thicknesses: np.ndarray | None = None) -> np.ndarray:
        layer_d = build_thicknesses(parameters, pairs, base_a, base_b) if thicknesses is None else thicknesses
        return np.asarray([
            stack_reflectance(float(wavelength), angle, pol, n_in, n_out, pair_indices, layer_d)
            for wavelength in wavelengths for angle in angles for pol in ("TE", "TM")
        ], dtype=float)

    def objective(parameters: np.ndarray) -> float:
        try:
            values = response(parameters)
            return -float(np.mean(values) - weight*np.std(values))
        except OptimizationInputError:
            return 1e6

    scale_bounds = tuple(float(v) for v in settings["scale_bounds"])
    chirp_bounds = tuple(float(v) for v in settings["chirp_bounds"])
    bounds = [scale_bounds, scale_bounds, chirp_bounds, chirp_bounds]
    initial = np.asarray([1.0, 1.0, 0.0, 0.0])
    baseline_values = response(initial)
    result = minimize(
        objective, initial, method="L-BFGS-B", bounds=bounds,
        options={"maxiter": int(settings.get("max_iterations", 120)), "ftol": 1e-10},
    )
    if not np.all(np.isfinite(result.x)) or not math.isfinite(float(result.fun)):
        raise OptimizationInputError("Optimizer did not produce finite design parameters.")
    best_thicknesses = build_thicknesses(result.x, pairs, base_a, base_b)
    nominal_values = response(result.x, best_thicknesses)

    rng = np.random.default_rng(int(settings.get("random_seed", 619)))
    count = int(settings["monte_carlo_samples"])
    sigma = float(settings["tolerance_sigma_nm"])
    perturbed_scores = np.empty(count, dtype=float)
    for sample in range(count):
        perturbed = np.maximum(
            best_thicknesses + rng.normal(0.0, sigma, size=best_thicknesses.size),
            1e-9,
        )
        perturbed_scores[sample] = float(np.mean(response(result.x, perturbed)))

    return {
        "status": "DBR_ROBUST_OPTIMIZATION_COMPLETED",
        "classification": "REVIEWED_REAL_INDEX_SCREENING_MODEL_NOT_DEVICE_VALIDATION",
        "optimizer": {
            "method": "L-BFGS-B", "success": bool(result.success),
            "message": str(result.message), "iterations": int(result.nit),
            "robustness_weight": weight,
            "parameters": {
                "first_layer_scale": float(result.x[0]), "second_layer_scale": float(result.x[1]),
                "first_layer_linear_chirp": float(result.x[2]), "second_layer_linear_chirp": float(result.x[3])
            }
        },
        "wavelength_grid_nm": wavelengths.tolist(),
        "incidence_angles_deg": angles,
        "baseline_band_angle_mean_reflectance_fraction": float(np.mean(baseline_values)),
        "optimised_band_angle_mean_reflectance_fraction": float(np.mean(nominal_values)),
        "optimised_band_angle_minimum_reflectance_fraction": float(np.min(nominal_values)),
        "optimised_stack_layer_thickness_nm": best_thicknesses.tolist(),
        "independent_layer_error_monte_carlo": {
            "sample_count": count, "random_seed": int(settings.get("random_seed", 619)),
            "per_layer_sigma_nm": sigma,
            "mean_band_angle_reflectance_fraction": float(np.mean(perturbed_scores)),
            "p05_band_angle_reflectance_fraction": float(np.percentile(perturbed_scores, 5)),
            "median_band_angle_reflectance_fraction": float(np.percentile(perturbed_scores, 50)),
            "p95_band_angle_reflectance_fraction": float(np.percentile(perturbed_scores, 95)),
            "fraction_above_99_percent": float(np.mean(perturbed_scores >= 0.99))
        },
        "limitations": [
            "Real refractive indices are treated as constant over wavelength; absorption and dispersion are omitted.",
            "The objective covers the supplied wavelength and angle grid only.",
            "Four low-dimensional parameters are optimised: two material-family scales and two linear pair chirps.",
            "Thickness errors are independent Gaussian scenarios; no deposition process covariance is inferred.",
            "A coating witness coupon and same-run complex optical constants are required before device-specific claims."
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
        report = run(json.loads(raw.decode("utf-8")))
    except (OptimizationInputError, KeyError, TypeError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({"status": "PASS_FAIL_CLOSED_DBR_OPTIMIZATION_TEMPLATE",
                              "configuration_sha256": digest, "optimization_executed": False,
                              "reason": str(exc)}, indent=2))
            return 0
        print(json.dumps({"status": "BLOCKED_INCOMPLETE_DBR_OPTIMIZATION_INPUT",
                          "configuration_sha256": digest, "reason": str(exc)}, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected DBR robust-optimisation template to remain blocked.")
    report["configuration_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

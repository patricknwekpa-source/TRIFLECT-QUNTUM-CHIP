#!/usr/bin/env python3
"""Tensor-based quasi-static AlN piezoelectric/photoelastic screening model.

Constitutive convention:
  T = C^E S - e^T E
  delta(1/n^2) = p : S
Voigt strain order is xx, yy, zz, yz, xz, xy with engineering shear entries.
This reduced model uses a uniform electric field and prescribed zero-strain
constraints; it is not a device finite-element or dynamic actuator simulation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SHARED = ROOT / "config" / "design_assumptions.json"
DEFAULT_CONFIG = ROOT / "config" / "aln_piezo_optical_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "aln_piezo_optical" / "summary.json"


class AlNInputError(ValueError):
    """Raised when a tensor or actuator input is missing or inconsistent."""


def finite_array(value: Any, shape: tuple[int, ...], name: str) -> np.ndarray:
    arr = np.asarray(value, dtype=float)
    if arr.shape != shape or not np.all(np.isfinite(arr)):
        raise AlNInputError(f"{name} must be a finite array with shape {shape}.")
    return arr


def symmetric_positive_definite(matrix: np.ndarray, name: str) -> None:
    if not np.allclose(matrix, matrix.T, atol=1e-8):
        raise AlNInputError(f"{name} must be symmetric.")
    if np.linalg.eigvalsh((matrix + matrix.T) / 2).min() <= 0:
        raise AlNInputError(f"{name} must be positive definite.")


def strain_voigt_to_tensor(strain: np.ndarray) -> np.ndarray:
    return np.array([
        [strain[0], strain[5] / 2, strain[4] / 2],
        [strain[5] / 2, strain[1], strain[3] / 2],
        [strain[4] / 2, strain[3] / 2, strain[2]],
    ], dtype=float)


def inverse_index_voigt_to_tensor(value: np.ndarray) -> np.ndarray:
    """Convert [xx,yy,zz,2yz,2xz,2xy] optical impermeability to a 3x3 tensor."""
    return np.array([
        [value[0], value[5] / 2, value[4] / 2],
        [value[5] / 2, value[1], value[3] / 2],
        [value[4] / 2, value[3] / 2, value[2]],
    ], dtype=float)


def solve_constitutive_response(
    stiffness: np.ndarray,
    piezoelectric: np.ndarray,
    electric_field: np.ndarray,
    clamped_components: list[int],
) -> np.ndarray:
    """Solve the linear elastic/piezoelectric system with zero-strain constraints."""
    constraints = sorted(set(int(index) for index in clamped_components))
    if any(index < 0 or index > 5 for index in constraints):
        raise AlNInputError("Clamped strain component indices must be integers 0 through 5.")
    forcing = piezoelectric.T @ electric_field
    if not constraints:
        return np.linalg.solve(stiffness, forcing)
    matrix = np.zeros((len(constraints), 6), dtype=float)
    for row, index in enumerate(constraints):
        matrix[row, index] = 1.0
    kkt = np.block([
        [stiffness, matrix.T],
        [matrix, np.zeros((len(constraints), len(constraints)))],
    ])
    rhs = np.concatenate((forcing, np.zeros(len(constraints))))
    solution = np.linalg.solve(kkt, rhs)
    return solution[:6]


def simulate(config: dict[str, Any], wavelength_nm: float) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_ALN_MODEL_INPUT":
        raise AlNInputError("status must be REVIEWED_ALN_MODEL_INPUT.")
    if config.get("model_authorized") is not True:
        raise AlNInputError("model_authorized must be true after review.")
    review = config.get("review") or {}
    for field in ("tensor_orientation_reviewed", "geometry_reviewed", "material_data_reviewed"):
        if review.get(field) is not True:
            raise AlNInputError(f"review.{field} must be true.")
    for field in ("reviewer_role", "review_date", "review_record"):
        if not review.get(field):
            raise AlNInputError(f"review.{field} is required.")

    actuator = config.get("actuator") or {}
    materials = config.get("material_tensors") or {}
    optical = config.get("optical_mode") or {}
    required_actuator = ("crystal_orientation_and_cut", "film_thickness_um",
                         "active_length_um", "electrode_gap_um", "applied_voltage_V",
                         "electric_field_axis_unit_vector", "actuation_axis_unit_vector", "maximum_field_V_per_m",
                         "mechanical_clamped_strain_components")
    required_material = ("piezoelectric_stress_tensor_C_per_m2_3x6",
                         "elastic_stiffness_C_E_Pa_6x6",
                         "relative_permittivity_at_constant_strain_3x3",
                         "photoelastic_tensor_6x6", "optical_principal_indices_xyz",
                         "piezoelectric_source", "elastic_source", "dielectric_source",
                         "photoelastic_source", "optical_index_source", "temperature_K")
    for name in required_actuator:
        if actuator.get(name) in (None, "", [], {}):
            raise AlNInputError(f"actuator.{name} is required.")
    for name in required_material:
        if materials.get(name) in (None, "", [], {}):
            raise AlNInputError(f"material_tensors.{name} is required.")

    e_field_axis = finite_array(actuator["electric_field_axis_unit_vector"], (3,), "electric field axis")
    axis_norm = np.linalg.norm(e_field_axis)
    if not math.isclose(float(axis_norm), 1.0, abs_tol=1e-8):
        raise AlNInputError("Electric-field axis must be a unit vector.")
    gap_m = float(actuator["electrode_gap_um"]) * 1e-6
    voltage = float(actuator["applied_voltage_V"])
    max_field = float(actuator["maximum_field_V_per_m"])
    length_m = float(actuator["active_length_um"]) * 1e-6
    thickness_m = float(actuator["film_thickness_um"]) * 1e-6
    if min(gap_m, length_m, thickness_m, max_field) <= 0:
        raise AlNInputError("Gap, length, thickness and maximum field must be positive.")
    electric_field = (voltage / gap_m) * e_field_axis
    field_magnitude = float(np.linalg.norm(electric_field))
    if field_magnitude > max_field:
        raise AlNInputError("The requested uniform electric field exceeds the supplied limit.")

    piezo = finite_array(materials["piezoelectric_stress_tensor_C_per_m2_3x6"], (3, 6), "piezoelectric tensor")
    stiffness = finite_array(materials["elastic_stiffness_C_E_Pa_6x6"], (6, 6), "elastic stiffness")
    dielectric = finite_array(materials["relative_permittivity_at_constant_strain_3x3"], (3, 3), "relative permittivity")
    photoelastic = finite_array(materials["photoelastic_tensor_6x6"], (6, 6), "photoelastic tensor")
    indices = finite_array(materials["optical_principal_indices_xyz"], (3,), "principal optical indices")
    symmetric_positive_definite(stiffness, "Elastic stiffness")
    symmetric_positive_definite(dielectric, "Relative permittivity tensor")
    if np.any(indices <= 1.0):
        raise AlNInputError("Optical principal indices must exceed 1.")
    clamped = actuator["mechanical_clamped_strain_components"]
    if not isinstance(clamped, list):
        raise AlNInputError("mechanical_clamped_strain_components must be a list of Voigt indices.")

    strain = solve_constitutive_response(stiffness, piezo, electric_field, clamped)
    strain_tensor = strain_voigt_to_tensor(strain)
    actuation_axis = finite_array(actuator.get("actuation_axis_unit_vector"), (3,), "actuation axis")
    if not math.isclose(float(np.linalg.norm(actuation_axis)), 1.0, abs_tol=1e-8):
        raise AlNInputError("Actuation axis must be a unit vector.")
    axial_strain = float(actuation_axis @ strain_tensor @ actuation_axis)
    displacement_nm = axial_strain * length_m * 1e9

    result: dict[str, Any] = {
        "status": "ALN_QUASISTATIC_TENSOR_SCREEN_COMPLETED",
        "model_scope": "uniform-field linear piezoelectric elasticity with prescribed zero-strain Voigt components; first-order photoelastic perturbation",
        "operating_point": {
            "wavelength_nm": wavelength_nm,
            "temperature_K": float(materials["temperature_K"]),
        },
        "material_provenance": {
            "orientation": actuator["crystal_orientation_and_cut"],
            "piezoelectric": materials["piezoelectric_source"],
            "elastic": materials["elastic_source"],
            "dielectric": materials["dielectric_source"],
            "photoelastic": materials["photoelastic_source"],
            "optical_index": materials["optical_index_source"],
        },
        "electric_field_V_per_m": electric_field.tolist(),
        "strain_voigt_engineering": strain.tolist(),
        "strain_tensor": strain_tensor.tolist(),
        "axial_strain": axial_strain,
        "free_or_constrained_displacement_nm": displacement_nm,
        "optical_perturbation": {
            "computed": False,
            "reason": "A reviewed optical polarization vector and cavity-mode overlap are required.",
        },
        "limitations": [
            "Uniform electric field V/gap; electrode fringing and dielectric interfaces are not solved.",
            "Linear constitutive law; no nonlinear response, hysteresis, resonance or mechanical dynamics.",
            "The zero-strain constraints are a reduced boundary approximation, not a finite-element substrate/clamp model.",
            "Photoelastic tensor inputs are validated but optical shift is emitted only when a reviewed mode polarization and overlap are supplied.",
        ],
    }

    polarization_raw = optical.get("polarization_unit_vector_xyz")
    overlap_raw = optical.get("actuator_mode_overlap_fraction")
    if polarization_raw is not None and overlap_raw is not None:
        polarization = finite_array(polarization_raw, (3,), "optical polarization")
        if not math.isclose(float(np.linalg.norm(polarization)), 1.0, abs_tol=1e-8):
            raise AlNInputError("Optical polarization vector must be a unit vector.")
        overlap = float(overlap_raw)
        if not 0 <= overlap <= 1:
            raise AlNInputError("Actuator optical-mode overlap must be in [0,1].")
        delta_impermeability_voigt = photoelastic @ strain
        delta_impermeability = inverse_index_voigt_to_tensor(delta_impermeability_voigt)
        baseline_impermeability = np.diag(1.0 / np.square(indices))
        b0 = float(polarization @ baseline_impermeability @ polarization)
        b1 = float(polarization @ (baseline_impermeability + delta_impermeability) @ polarization)
        if b0 <= 0 or b1 <= 0:
            raise AlNInputError("Perturbed optical impermeability must remain positive for the selected polarization.")
        n0 = 1.0 / math.sqrt(b0)
        n1 = 1.0 / math.sqrt(b1)
        delta_n = n1 - n0
        delta_lambda_nm = wavelength_nm * overlap * delta_n / n0
        result["optical_perturbation"] = {
            "computed": True,
            "baseline_effective_index": n0,
            "perturbed_effective_index": n1,
            "delta_index_material": delta_n,
            "mode_overlap_fraction": overlap,
            "first_order_resonance_wavelength_shift_nm": delta_lambda_nm,
            "first_order_frequency_shift_GHz": -299792458.0 / ((wavelength_nm * 1e-9) ** 2) * (delta_lambda_nm * 1e-9) / 1e9,
            "interpretation": "First-order perturbation using the supplied overlap; not a full optical eigenmode rerun.",
        }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shared-config", type=Path, default=DEFAULT_SHARED)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    cfg = json.loads(raw.decode("utf-8"))
    shared_raw = args.shared_config.read_bytes()
    shared = json.loads(shared_raw.decode("utf-8"))
    digest = hashlib.sha256(raw).hexdigest()
    shared_digest = hashlib.sha256(shared_raw).hexdigest()
    try:
        temperature = float((cfg.get("material_tensors") or {}).get("temperature_K"))
        temp_range = shared.get("temperature_K_range", [])
        if len(temp_range) != 2 or not float(temp_range[0]) <= temperature <= float(temp_range[1]):
            raise AlNInputError("AlN material temperature must lie within the shared configured temperature range.")
        result = simulate(cfg, float(shared["wavelength_nm"]))
    except (AlNInputError, TypeError, KeyError, ValueError, np.linalg.LinAlgError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_ALN_TEMPLATE",
                "configuration_sha256": digest,
                "simulation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_ALN_INPUT",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the AlN template to be blocked.")
    result["configuration_sha256"] = digest
    result["shared_configuration_sha256"] = shared_digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

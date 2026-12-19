#!/usr/bin/env python3
"""First-order AlN free-strain screen driven by shared and component configs.

The shared design wavelength and configuration provenance always come from
config/design_assumptions.json. AlN-only geometry/tensor data come from the
separate actuator parameter file. This is not a finite-element or optical-
resonance solver and it refuses to calculate with unspecified inputs.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "design_assumptions.json"
DEFAULT_PARAMETERS = ROOT / "config" / "aln_actuator_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "aln_actuator_screening.json"
REQUIRED = [
    "temperature_K", "crystal_cut_and_orientation", "electric_field_axis",
    "actuation_axis", "effective_piezoelectric_coefficient_pm_per_V",
    "piezoelectric_tensor_source", "elastic_tensor_source", "dielectric_tensor_source",
    "film_thickness_nm", "electrode_gap_um", "active_length_um",
    "applied_voltage_V", "mechanical_clamping_boundary",
    "substrate_and_bonding_stack", "maximum_electric_field_V_per_m"
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--parameters", type=Path, default=DEFAULT_PARAMETERS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    config_raw = args.config.read_bytes()
    shared = json.loads(config_raw.decode("utf-8"))
    config_hash = hashlib.sha256(config_raw).hexdigest()
    parameters = json.loads(args.parameters.read_text(encoding="utf-8"))
    missing = [key for key in REQUIRED if parameters.get(key) in (None, "", [], {})]

    if missing:
        result = {
            "status": "BLOCKED_MISSING_INPUTS",
            "shared_design_configuration": str(args.config),
            "shared_design_configuration_sha256": config_hash,
            "shared_design_wavelength_nm": float(shared["wavelength_nm"]),
            "component_parameter_file": str(args.parameters),
            "missing": missing,
            "message": "No AlN displacement or tuning result was calculated. Populate only with sourced, orientation-specific values.",
        }
        print(json.dumps(result, indent=2))
        return 2

    d_eff = float(parameters["effective_piezoelectric_coefficient_pm_per_V"]) * 1e-12
    gap_m = float(parameters["electrode_gap_um"]) * 1e-6
    length_m = float(parameters["active_length_um"]) * 1e-6
    voltage = float(parameters["applied_voltage_V"])
    if gap_m <= 0 or length_m <= 0:
        raise ValueError("Electrode gap and active length must be positive.")
    field = voltage / gap_m
    if abs(field) > float(parameters["maximum_electric_field_V_per_m"]):
        raise ValueError("Requested field exceeds the supplied maximum-field limit.")

    # Linear free-strain screen: S = d_eff * E, delta = S * active length.
    # This neglects clamping, anisotropic tensor coupling and structural dynamics.
    strain = d_eff * field
    displacement_m = strain * length_m
    result = {
        "status": "FIRST_ORDER_FREE_STRAIN_SCREEN_ONLY",
        "shared_design_configuration": str(args.config),
        "shared_design_configuration_sha256": config_hash,
        "shared_design_wavelength_nm": float(shared["wavelength_nm"]),
        "component_parameter_file": str(args.parameters),
        "provenance": {
            "orientation": parameters["crystal_cut_and_orientation"],
            "electric_field_axis": parameters["electric_field_axis"],
            "actuation_axis": parameters["actuation_axis"],
            "temperature_K": parameters["temperature_K"],
            "effective_coefficient_pm_per_V": parameters["effective_piezoelectric_coefficient_pm_per_V"],
            "coefficient_sources": {
                "piezoelectric": parameters["piezoelectric_tensor_source"],
                "elastic": parameters["elastic_tensor_source"],
                "dielectric": parameters["dielectric_tensor_source"],
            },
        },
        "inputs": {
            "electric_field_V_per_m": field,
            "active_length_um": parameters["active_length_um"],
            "effective_piezoelectric_coefficient_pm_per_V": parameters["effective_piezoelectric_coefficient_pm_per_V"],
        },
        "outputs": {
            "free_strain_dimensionless": strain,
            "free_displacement_nm": displacement_m * 1e9,
        },
        "limitations": [
            "Unclamped scalar d_eff approximation; not a tensor finite-element solution.",
            "Does not model actuator bending, substrate clamping, electrode fringing, stress, hysteresis or dynamics.",
            "Does not predict an optical frequency shift or emitter coherence.",
            "The coefficient, orientation and field/actuation axes require review before use.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

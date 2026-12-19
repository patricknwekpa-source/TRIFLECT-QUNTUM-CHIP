#!/usr/bin/env python3
"""First-order, unclamped linear piezoelectric screening for a sourced AlN d_eff.

This is NOT a finite-element electromechanical or optical-resonance solver.
It refuses to use unspecified coefficients or geometry.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "config" / "aln_actuator_template.json"
OUT = ROOT / "results" / "aln_actuator_screening.json"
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
    parser.add_argument("--parameters", type=Path, default=DEFAULT)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    p = json.loads(args.parameters.read_text(encoding="utf-8"))
    missing = [key for key in REQUIRED if p.get(key) in (None, "", [], {})]
    if missing:
        print(json.dumps({
            "status": "BLOCKED_MISSING_INPUTS",
            "missing": missing,
            "message": "No AlN displacement or tuning result was calculated. Populate only with sourced, orientation-specific values."
        }, indent=2))
        return 2

    d_eff = float(p["effective_piezoelectric_coefficient_pm_per_V"]) * 1e-12
    gap_m = float(p["electrode_gap_um"]) * 1e-6
    length_m = float(p["active_length_um"]) * 1e-6
    voltage = float(p["applied_voltage_V"])
    if gap_m <= 0 or length_m <= 0:
        raise ValueError("Electrode gap and active length must be positive.")
    field = voltage / gap_m
    if abs(field) > float(p["maximum_electric_field_V_per_m"]):
        raise ValueError("Requested field exceeds the supplied maximum-field limit.")

    # Linear free-strain screen: S = d_eff * E, delta = S * active length.
    # This neglects clamping, anisotropic tensor coupling and structural dynamics.
    strain = d_eff * field
    displacement_m = strain * length_m
    result = {
        "status": "FIRST_ORDER_FREE_STRAIN_SCREEN_ONLY",
        "provenance": {
            "source_configuration": str(args.parameters),
            "orientation": p["crystal_cut_and_orientation"],
            "electric_field_axis": p["electric_field_axis"],
            "actuation_axis": p["actuation_axis"],
            "temperature_K": p["temperature_K"],
            "effective_coefficient_pm_per_V": p["effective_piezoelectric_coefficient_pm_per_V"],
            "coefficient_sources": {
                "piezoelectric": p["piezoelectric_tensor_source"],
                "elastic": p["elastic_tensor_source"],
                "dielectric": p["dielectric_tensor_source"]
            }
        },
        "inputs": {
            "electric_field_V_per_m": field,
            "active_length_um": p["active_length_um"],
            "effective_piezoelectric_coefficient_pm_per_V": p["effective_piezoelectric_coefficient_pm_per_V"]
        },
        "outputs": {
            "free_strain_dimensionless": strain,
            "free_displacement_nm": displacement_m * 1e9
        },
        "limitations": [
            "Unclamped scalar d_eff approximation; not a tensor finite-element solution.",
            "Does not model actuator bending, substrate clamping, electrode fringing, stress, hysteresis or dynamics.",
            "Does not predict an optical frequency shift or emitter coherence.",
            "The coefficient, orientation and field/actuation axes require review before use."
        ]
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

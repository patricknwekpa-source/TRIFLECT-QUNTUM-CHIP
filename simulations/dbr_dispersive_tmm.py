#!/usr/bin/env python3
"""Dispersive complex-index planar DBR transfer-matrix solver.

Reads wavelength/temperature/sample-specific n,k data from a CSV and a reviewed
physical layer sequence. Calculates TE/TM R/T/A across wavelength. The default
template is intentionally blocked; no literature constants or layer thickness
values are inserted by this code.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "dbr_dispersive_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "dbr_dispersive_tmm"
REQUIRED_COLUMNS = {
    "wavelength_nm", "temperature_K", "material", "n_real", "k_imag",
    "source_id", "sample_id", "uncertainty_n", "uncertainty_k",
}


class DBRInputError(ValueError):
    """Raised when DBR stack or optical-constant provenance is incomplete."""


def load_optical_table(path: Path) -> tuple[dict[str, dict[str, np.ndarray]], str]:
    raw = path.read_bytes()
    import io
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    if not reader.fieldnames or not REQUIRED_COLUMNS.issubset(set(reader.fieldnames)):
        raise DBRInputError(f"Optical-constants CSV must contain columns: {sorted(REQUIRED_COLUMNS)}")
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row_number, row in enumerate(reader, start=2):
        material = str(row["material"]).strip()
        if not material:
            raise DBRInputError(f"CSV row {row_number} has a blank material identifier.")
        try:
            data = {
                "wavelength_nm": float(row["wavelength_nm"]),
                "temperature_K": float(row["temperature_K"]),
                "n_real": float(row["n_real"]),
                "k_imag": float(row["k_imag"]),
                "uncertainty_n": float(row["uncertainty_n"]),
                "uncertainty_k": float(row["uncertainty_k"]),
                "source_id": str(row["source_id"]).strip(),
                "sample_id": str(row["sample_id"]).strip(),
            }
        except (TypeError, ValueError) as exc:
            raise DBRInputError(f"CSV row {row_number} contains an invalid numeric entry.") from exc
        if not all(math.isfinite(data[key]) for key in (
            "wavelength_nm", "temperature_K", "n_real", "k_imag", "uncertainty_n", "uncertainty_k"
        )):
            raise DBRInputError(f"CSV row {row_number} contains a non-finite numeric entry.")
        if data["wavelength_nm"] <= 0 or data["temperature_K"] < 0 or data["n_real"] <= 0:
            raise DBRInputError(f"CSV row {row_number} has nonphysical wavelength, temperature or n.")
        if data["k_imag"] < 0 or data["uncertainty_n"] < 0 or data["uncertainty_k"] < 0:
            raise DBRInputError(f"CSV row {row_number} has negative k or uncertainty.")
        if not data["source_id"] or not data["sample_id"]:
            raise DBRInputError(f"CSV row {row_number} must include source_id and sample_id.")
        grouped.setdefault(material, []).append(data)
    if not grouped:
        raise DBRInputError("Optical-constants table contains no material data rows.")
    result = {}
    for material, rows in grouped.items():
        rows.sort(key=lambda item: item["wavelength_nm"])
        wavelengths = np.asarray([item["wavelength_nm"] for item in rows], dtype=float)
        if len(np.unique(wavelengths)) != len(wavelengths):
            raise DBRInputError(f"Duplicate wavelengths found for material {material}.")
        temperatures = np.asarray([item["temperature_K"] for item in rows])
        if np.ptp(temperatures) > 1e-9:
            raise DBRInputError(
                f"Material {material} must use one consistent temperature per CSV table; "
                "do not silently mix cryogenic and room-temperature measurements."
            )
        result[material] = {
            "wavelength_nm": wavelengths,
            "temperature_K": temperatures,
            "n_real": np.asarray([item["n_real"] for item in rows]),
            "k_imag": np.asarray([item["k_imag"] for item in rows]),
            "uncertainty_n": np.asarray([item["uncertainty_n"] for item in rows]),
            "uncertainty_k": np.asarray([item["uncertainty_k"] for item in rows]),
            "source_ids": sorted({item["source_id"] for item in rows}),
            "sample_ids": sorted({item["sample_id"] for item in rows}),
        }
    return result, hashlib.sha256(raw).hexdigest()


def validate_config(config: dict[str, Any], table: dict[str, dict[str, np.ndarray]]) -> None:
    if config.get("status") != "REVIEWED_DISPERSIVE_DBR_INPUT":
        raise DBRInputError("status must be REVIEWED_DISPERSIVE_DBR_INPUT.")
    if config.get("model_authorized") is not True:
        raise DBRInputError("model_authorized must be true after DBR stack review.")
    review = config.get("review") or {}
    for key in ("layer_sequence_reviewed", "thicknesses_reviewed", "optical_constants_reviewed"):
        if review.get(key) is not True:
            raise DBRInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise DBRInputError(f"review.{key} is required.")
    temperature = float(config.get("target_temperature_K"))
    tolerance = float(config.get("temperature_tolerance_K"))
    wavelengths = config.get("wavelength_sweep_nm")
    if temperature < 0 or tolerance < 0:
        raise DBRInputError("Target temperature and temperature tolerance must be nonnegative.")
    if not isinstance(wavelengths, list) or len(wavelengths) < 2:
        raise DBRInputError("wavelength_sweep_nm must contain at least two wavelength points.")
    wavelengths = np.asarray(wavelengths, dtype=float)
    if not np.all(np.isfinite(wavelengths)) or np.any(wavelengths <= 0) or np.any(np.diff(wavelengths) <= 0):
        raise DBRInputError("Wavelength sweep must be finite, positive and strictly increasing.")
    angles = config.get("incidence_angles_deg")
    if not isinstance(angles, list) or not angles:
        raise DBRInputError("incidence_angles_deg must be a non-empty list.")
    angles = [float(value) for value in angles]
    if any(not math.isfinite(value) or not 0 <= value < 89 for value in angles):
        raise DBRInputError("Each incidence angle must be between 0 and 89 degrees.")
    polarizations = config.get("polarizations")
    if not isinstance(polarizations, list) or not polarizations or any(p not in ("TE", "TM") for p in polarizations):
        raise DBRInputError("polarizations must be a non-empty list containing TE and/or TM.")
    incident = config.get("incident_material")
    substrate = config.get("substrate_material")
    layers = config.get("layers_from_incident_side")
    if not incident or not substrate or not isinstance(layers, list) or not layers:
        raise DBRInputError("Incident/substrate materials and the ordered layer list are required.")
    used = {incident, substrate}
    for index, layer in enumerate(layers):
        if not isinstance(layer, dict) or not layer.get("material"):
            raise DBRInputError(f"layers_from_incident_side[{index}] requires a material.")
        thickness = float(layer.get("thickness_nm"))
        thickness_sigma = float(layer.get("thickness_uncertainty_nm"))
        if not math.isfinite(thickness) or thickness <= 0:
            raise DBRInputError(f"Layer {index} thickness must be positive and finite.")
        if not math.isfinite(thickness_sigma) or thickness_sigma < 0:
            raise DBRInputError(f"Layer {index} thickness uncertainty must be finite and nonnegative.")
        used.add(layer["material"])
    uncertainty = config.get("uncertainty_analysis") or {}
    if int(uncertainty.get("sample_count", 0)) < 100:
        raise DBRInputError("uncertainty_analysis.sample_count must be at least 100.")
    if int(uncertainty.get("random_seed", -1)) < 0:
        raise DBRInputError("uncertainty_analysis.random_seed must be nonnegative.")
    for material in used:
        if material not in table:
            raise DBRInputError(f"No optical-constant data supplied for required material {material}.")
        data = table[material]
        if material == incident and float(np.max(np.abs(data["k_imag"]))) > 1e-10:
            raise DBRInputError("The incident half-space must be lossless for the current incident-flux normalization.")
        if abs(float(data["temperature_K"][0]) - temperature) > tolerance:
            raise DBRInputError(
                f"Optical data for {material} are at {data['temperature_K'][0]} K, "
                f"outside requested {temperature} +/- {tolerance} K."
            )
        if wavelengths.min() < data["wavelength_nm"].min() or wavelengths.max() > data["wavelength_nm"].max():
            raise DBRInputError(
                f"Optical data for {material} do not span the full wavelength sweep."
            )


def interpolate_material(table: dict[str, dict[str, np.ndarray]], material: str, wavelength: float) -> complex:
    data = table[material]
    n = float(np.interp(wavelength, data["wavelength_nm"], data["n_real"]))
    k = float(np.interp(wavelength, data["wavelength_nm"], data["k_imag"]))
    return complex(n, k)


def forward_cosine(index: complex, n_incident: complex, angle_incident: float) -> complex:
    sin_transmitted = n_incident * math.sin(angle_incident) / index
    cosine = complex(np.sqrt(1.0 - sin_transmitted * sin_transmitted))
    if cosine.real < 0 or (abs(cosine.real) < 1e-12 and cosine.imag < 0):
        cosine = -cosine
    return cosine


def layer_admittance(index: complex, cosine: complex, polarization: str) -> complex:
    return index * cosine if polarization == "TE" else index / cosine


def transfer_matrix_rt(
    wavelength_nm: float,
    angle_deg: float,
    polarization: str,
    n_incident: complex,
    n_substrate: complex,
    layers: list[tuple[complex, float]],
) -> tuple[float, float, float, complex, complex]:
    """Return R,T,A,r,t for a planar stack with exp(-i omega t) convention."""
    theta = math.radians(angle_deg)
    cos_incident = math.cos(theta)
    y_incident = layer_admittance(n_incident, complex(cos_incident), polarization)
    cos_substrate = forward_cosine(n_substrate, n_incident, theta)
    y_substrate = layer_admittance(n_substrate, cos_substrate, polarization)
    matrix = np.eye(2, dtype=complex)
    for index, thickness_nm in layers:
        cosine = forward_cosine(index, n_incident, theta)
        admittance = layer_admittance(index, cosine, polarization)
        delta = 2.0 * math.pi * index * cosine * thickness_nm / wavelength_nm
        # For the exp(-i omega t) convention and forward field exp(+i k z),
        # positive Im(n) attenuates propagation into the layer.
        layer_matrix = np.array([
            [np.cos(delta), -1j * np.sin(delta) / admittance],
            [-1j * admittance * np.sin(delta), np.cos(delta)],
        ], dtype=complex)
        matrix = matrix @ layer_matrix
    a = matrix[0, 0] + matrix[0, 1] * y_substrate
    b = matrix[1, 0] + matrix[1, 1] * y_substrate
    denominator = y_incident * a + b
    if abs(denominator) <= 1e-30:
        raise DBRInputError("Transfer-matrix denominator is singular.")
    reflection = (y_incident * a - b) / denominator
    transmission = 2.0 * y_incident / denominator
    reflectance = float(abs(reflection) ** 2)
    incident_flux = float(y_incident.real)
    transmitted_flux = float(y_substrate.real)
    if incident_flux <= 0 or transmitted_flux < 0:
        raise DBRInputError("Non-positive incident flux or invalid substrate admittance.")
    transmittance = float(transmitted_flux / incident_flux * abs(transmission) ** 2)
    absorptance = float(1.0 - reflectance - transmittance)
    return reflectance, transmittance, absorptance, reflection, transmission


def spectral_rows(
    config: dict[str, Any],
    table: dict[str, dict[str, np.ndarray]],
    layer_thicknesses: list[float],
) -> list[dict[str, Any]]:
    wavelengths = [float(value) for value in config["wavelength_sweep_nm"]]
    angles = [float(value) for value in config["incidence_angles_deg"]]
    rows = []
    for wavelength in wavelengths:
        n_incident = interpolate_material(table, config["incident_material"], wavelength)
        n_substrate = interpolate_material(table, config["substrate_material"], wavelength)
        layer_values = [
            (interpolate_material(table, layer["material"], wavelength), layer_thicknesses[index])
            for index, layer in enumerate(config["layers_from_incident_side"])
        ]
        for angle in angles:
            for polarization in config["polarizations"]:
                reflectance, transmittance, absorptance, reflection, transmission = transfer_matrix_rt(
                    wavelength, angle, polarization, n_incident, n_substrate, layer_values
                )
                rows.append({
                    "wavelength_nm": wavelength,
                    "incidence_angle_deg": angle,
                    "polarization": polarization,
                    "reflectance": reflectance,
                    "transmittance": transmittance,
                    "absorptance": absorptance,
                    "reflection_amplitude_real_imag": [float(reflection.real), float(reflection.imag)],
                    "transmission_amplitude_real_imag": [float(transmission.real), float(transmission.imag)],
                    "power_conservation_residual": 1.0 - reflectance - transmittance - absorptance,
                })
    return rows


def perturb_optical_table(
    table: dict[str, dict[str, np.ndarray]], rng: np.random.Generator
) -> dict[str, dict[str, np.ndarray]]:
    """Apply one common-mode n/k offset per material for a single uncertainty realisation."""
    perturbed = {}
    for material, data in table.items():
        copy = {key: (value.copy() if isinstance(value, np.ndarray) else value)
                for key, value in data.items()}
        sigma_n = float(np.max(data["uncertainty_n"]))
        sigma_k = float(np.max(data["uncertainty_k"]))
        delta_n = float(rng.normal(0.0, sigma_n)) if sigma_n else 0.0
        delta_k = float(rng.normal(0.0, sigma_k)) if sigma_k else 0.0
        copy["n_real"] = np.maximum(1e-6, data["n_real"] + delta_n)
        copy["k_imag"] = np.maximum(0.0, data["k_imag"] + delta_k)
        perturbed[material] = copy
    return perturbed


def simulate(config: dict[str, Any], table: dict[str, dict[str, np.ndarray]]) -> dict[str, Any]:
    validate_config(config, table)
    wavelengths = [float(value) for value in config["wavelength_sweep_nm"]]
    angles = [float(value) for value in config["incidence_angles_deg"]]
    base_thicknesses = [float(layer["thickness_nm"]) for layer in config["layers_from_incident_side"]]
    nominal_rows = spectral_rows(config, table, base_thicknesses)
    absorption_values = np.asarray([row["absorptance"] for row in nominal_rows])
    if np.any(absorption_values < -1e-6) or np.any(absorption_values > 1.0 + 1e-6):
        raise DBRInputError("Computed absorptance falls outside [0,1] beyond numerical tolerance.")

    uncertainty_cfg = config["uncertainty_analysis"]
    sample_count = int(uncertainty_cfg["sample_count"])
    rng = np.random.default_rng(int(uncertainty_cfg["random_seed"]))
    sampled_reflectance = {index: [] for index in range(len(nominal_rows))}
    for _ in range(sample_count):
        sample_table = perturb_optical_table(table, rng)
        sampled_thicknesses = []
        for layer in config["layers_from_incident_side"]:
            mean = float(layer["thickness_nm"])
            sigma = float(layer["thickness_uncertainty_nm"])
            thickness = float(rng.normal(mean, sigma)) if sigma else mean
            sampled_thicknesses.append(max(1e-9, thickness))
        sample_rows = spectral_rows(config, sample_table, sampled_thicknesses)
        for index, row in enumerate(sample_rows):
            sampled_reflectance[index].append(row["reflectance"])

    for index, row in enumerate(nominal_rows):
        samples = np.asarray(sampled_reflectance[index], dtype=float)
        row["reflectance_uncertainty"] = {
            "sample_count": sample_count,
            "mean": float(np.mean(samples)),
            "standard_deviation": float(np.std(samples, ddof=1)),
            "fifth_percentile": float(np.percentile(samples, 5)),
            "ninety_fifth_percentile": float(np.percentile(samples, 95)),
        }

    summaries = {}
    for polarization in config["polarizations"]:
        for angle in angles:
            rows = [row for row in nominal_rows
                    if row["polarization"] == polarization and row["incidence_angle_deg"] == angle]
            r_values = np.asarray([row["reflectance"] for row in rows])
            design_nm = float(config.get("design_wavelength_nm", wavelengths[len(wavelengths)//2]))
            summaries[f"{polarization}@{angle:g}deg"] = {
                "maximum_reflectance": float(r_values.max()),
                "minimum_reflectance": float(r_values.min()),
                "reflectance_at_nearest_design_wavelength": float(
                    rows[int(np.argmin(np.abs(np.asarray([row["wavelength_nm"] for row in rows]) - design_nm)))]["reflectance"]
                ),
            }
    material_provenance = {}
    used_materials = {config["incident_material"], config["substrate_material"]}
    used_materials.update(layer["material"] for layer in config["layers_from_incident_side"])
    for material in sorted(used_materials):
        data = table[material]
        material_provenance[material] = {
            "source_ids": data["source_ids"],
            "sample_ids": data["sample_ids"],
            "temperature_K": float(data["temperature_K"][0]),
            "wavelength_range_nm": [float(data["wavelength_nm"].min()), float(data["wavelength_nm"].max())],
            "maximum_uncertainty_n": float(data["uncertainty_n"].max()),
            "maximum_uncertainty_k": float(data["uncertainty_k"].max()),
        }
    return {
        "status": "DISPERSIVE_COMPLEX_INDEX_DBR_TMM_COMPLETED",
        "model_scope": "one-dimensional planar isotropic transfer matrix with interpolated complex n,k",
        "target_temperature_K": float(config["target_temperature_K"]),
        "wavelength_sweep_nm": wavelengths,
        "incidence_angles_deg": angles,
        "layers_from_incident_side": config["layers_from_incident_side"],
        "polarization_summaries": summaries,
        "spectral_results": nominal_rows,
        "uncertainty_analysis": {
            "sample_count": sample_count,
            "random_seed": int(uncertainty_cfg["random_seed"]),
            "sampling_assumption": (
                "Independent Gaussian layer-thickness errors and independent common-mode Gaussian n/k offsets per material. "
                "Each material offset uses the maximum supplied uncertainty across its table; k is clipped at zero."
            ),
        },
        "material_provenance": material_provenance,
        "limitations": [
            "The model is planar, one-dimensional, isotropic and coherent; it omits roughness, scattering, lateral patterning and finite-aperture effects.",
            "Optical constants are linearly interpolated within the supplied wavelength interval.",
            "Uncertainty sampling treats each layer thickness independently and each material n/k error as a common-mode offset; correlated between-material and wavelength-dependent errors are not represented.",
            "No optical constants or layer dimensions are inferred from the legacy assumed DBR configuration.",
            "Power balance is computed for the specified incident/substrate media; absorptance includes loss in finite layers and substrate flux normalization.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    config_raw = args.config.read_bytes()
    config = json.loads(config_raw.decode("utf-8"))
    config_hash = hashlib.sha256(config_raw).hexdigest()
    table_path = (ROOT / str(config.get("optical_constants_csv", ""))).resolve()
    try:
        table, table_hash = load_optical_table(table_path)
        report = simulate(config, table)
    except (DBRInputError, OSError, KeyError, TypeError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_DBR_TEMPLATE",
                "configuration_sha256": config_hash,
                "simulation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_DISPERSIVE_DBR_INPUT",
            "configuration_sha256": config_hash,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected dispersive DBR template to remain blocked.")
    report["configuration_sha256"] = config_hash
    report["optical_constants_csv_sha256"] = table_hash
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    with (args.output_dir / "spectrum.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(report["spectral_results"][0].keys()))
        writer.writeheader()
        writer.writerows(report["spectral_results"])
    (args.output_dir / "run_manifest.json").write_text(json.dumps({
        "script": "simulations/dbr_dispersive_tmm.py",
        "configuration_sha256": config_hash,
        "optical_constants_csv_sha256": table_hash,
        "outputs": ["summary.json", "spectrum.csv"],
    }, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""TRIFLECT v7 first-order models, driven by config/design_assumptions.json.

The configuration file is the single source of truth for wavelength, DBR stack,
waveguide cross-section/material assumptions, link-budget factors and sweep
settings. This script is a first-order model, not physical-device validation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy
from scipy.sparse import diags
from scipy.sparse.linalg import eigsh

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "design_assumptions.json"
DEFAULT_OUTPUT = ROOT / "results" / "v7_first_order"


def load_config(path: Path) -> tuple[dict, str]:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    config_path = args.config.resolve()
    cfg, config_sha256 = load_config(config_path)
    wavelength_nm = float(cfg["wavelength_nm"])
    dbr = cfg["dbr"]
    wg = cfg["waveguide"]
    link = cfg["link_budget_inputs"]
    settings = cfg["simulation_settings"]["v7"]

    pairs = int(dbr["pair_count"])
    materials = dbr["materials"]
    first_layer = str(dbr["first_layer_from_diamond"])
    if first_layer not in materials or len(materials) != 2:
        raise ValueError("DBR config must define exactly two materials and a valid first layer.")
    second_layer = next(name for name in materials if name != first_layer)
    layer_order = [name for _ in range(pairs) for name in (first_layer, second_layer)]
    layer_n = np.asarray([float(materials[name]["refractive_index_assumed"])
                          for name in layer_order], dtype=float)
    layer_d = np.asarray([float(materials[name]["quarter_wave_thickness_nm_calculated"])
                          for name in layer_order], dtype=float)
    incident_n = float(dbr["incident_index_assumed"])
    exit_n = float(dbr["exit_index_assumed"])

    def dbr_reflectance(lam_nm: float, thickness_scale: float = 1.0) -> float:
        matrix = np.eye(2, dtype=complex)
        for n, thickness in zip(layer_n, layer_d):
            delta = 2.0 * np.pi * n * thickness * thickness_scale / lam_nm
            layer = np.array([
                [np.cos(delta), 1j * np.sin(delta) / n],
                [1j * n * np.sin(delta), np.cos(delta)],
            ], dtype=complex)
            matrix = matrix @ layer
        b = matrix[0, 0] + matrix[0, 1] * exit_n
        c = matrix[1, 0] + matrix[1, 1] * exit_n
        reflection = (incident_n * b - c) / (incident_n * b + c)
        return float(abs(reflection) ** 2)

    spectrum = settings["dbr_spectrum"]
    wavelengths = np.linspace(
        float(spectrum["wavelength_min_nm"]),
        float(spectrum["wavelength_max_nm"]),
        int(spectrum["points"]),
    )
    reflectance = np.asarray([dbr_reflectance(float(w)) for w in wavelengths])
    reflectance_at_design = dbr_reflectance(wavelength_nm)

    def contiguous_band(threshold: float):
        indices = np.flatnonzero(reflectance >= threshold)
        center = int(np.argmin(np.abs(wavelengths - wavelength_nm)))
        if center not in indices:
            return None
        lo = hi = center
        index_set = set(int(x) for x in indices)
        while lo - 1 in index_set:
            lo -= 1
        while hi + 1 in index_set:
            hi += 1
        return [float(wavelengths[lo]), float(wavelengths[hi])]

    thickness_rows = []
    for error_fraction in settings["uniform_thickness_error_fraction"]:
        error_fraction = float(error_fraction)
        thickness_rows.append({
            "uniform_thickness_error_pct": error_fraction * 100.0,
            "reflectance_at_design_wavelength_pct":
                100.0 * dbr_reflectance(wavelength_nm, 1.0 + error_fraction),
        })

    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(8.0, 4.6))
    plt.plot(wavelengths, 100.0 * reflectance, linewidth=2)
    plt.axvline(wavelength_nm, linestyle="--", linewidth=1,
                label=f"Design wavelength {wavelength_nm:g} nm")
    for threshold in spectrum["thresholds"]:
        plt.axhline(100.0 * float(threshold), linestyle=":", linewidth=1,
                    label=f"{100*float(threshold):g}% reference")
    plt.xlabel("Wavelength (nm)")
    plt.ylabel("Reflectance (%)")
    plt.title(f"TRIFLECT v7: {pairs}-pair DBR — ideal planar TMM")
    plt.ylim(0, 100.2)
    plt.grid(alpha=0.22)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(out / "dbr_spectrum.png", dpi=220)
    plt.savefig(out / "dbr_spectrum.svg")
    plt.close()

    plt.figure(figsize=(7.2, 4.3))
    plt.plot([row["uniform_thickness_error_pct"] for row in thickness_rows],
             [row["reflectance_at_design_wavelength_pct"] for row in thickness_rows],
             marker="o")
    plt.xlabel("Uniform layer-thickness error (%)")
    plt.ylabel(f"Reflectance at {wavelength_nm:g} nm (%)")
    plt.title("DBR sensitivity to common thickness-scale error")
    plt.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(out / "dbr_thickness_sensitivity.png", dpi=220)
    plt.savefig(out / "dbr_thickness_sensitivity.svg")
    plt.close()

    core_n = float(wg["core_index_assumed"])
    cladding_n = float(wg["cladding_index_assumed"])
    core_height_nm = float(wg["core_height_nm"])
    core_width_nm = float(wg["core_width_nm"])
    if core_n <= cladding_n or cladding_n <= 1 or min(core_height_nm, core_width_nm) <= 0:
        raise ValueError("Invalid configured waveguide indices or cross-section.")

    slab_settings = settings["scalar_slab"]

    def slab_modes(core_index: float, cladding_index: float, width_nm: float,
                   domain_um: float, points: int) -> list[float]:
        k0 = 2.0 * np.pi / (wavelength_nm * 1e-9)
        x = np.linspace(-domain_um * 0.5e-6, domain_um * 0.5e-6, points)
        dx = x[1] - x[0]
        indices = np.full(points, cladding_index, dtype=float)
        indices[np.abs(x) <= width_nm * 0.5e-9] = core_index
        main = k0 * k0 * indices * indices - 2.0 / (dx * dx)
        off = np.full(points - 1, 1.0 / (dx * dx))
        operator = diags([off, main, off], [-1, 0, 1], format="csc")
        values = eigsh(
            operator,
            k=min(int(slab_settings["requested_eigenvalues"]), points - 2),
            which="LA",
            return_eigenvectors=False,
            tol=1e-9,
        )
        effective_indices = np.sqrt(np.maximum(np.sort(values)[::-1], 0.0)) / k0
        return [float(value) for value in effective_indices if value > cladding_index + 1e-6]

    vertical_modes = slab_modes(
        core_n, cladding_n, core_height_nm,
        float(slab_settings["vertical_domain_um"]),
        int(slab_settings["vertical_points"]),
    )
    if not vertical_modes:
        raise RuntimeError("No bound vertical scalar slab mode found for configured inputs.")
    vertical_fundamental = vertical_modes[0]

    def lateral_modes(width_nm: float) -> list[float]:
        return slab_modes(
            vertical_fundamental, cladding_n, width_nm,
            float(slab_settings["lateral_domain_um"]),
            int(slab_settings["lateral_points"]),
        )

    sweep = settings["waveguide_width_sweep_nm"]
    widths = np.arange(
        int(sweep["start"]), int(sweep["stop"]) + 1, int(sweep["step"])
    )
    width_rows = []
    for width in widths:
        modes = lateral_modes(float(width))
        width_rows.append({
            "waveguide_width_nm": int(width),
            "waveguide_height_nm": core_height_nm,
            "lateral_bound_mode_count_scalar_eim": len(modes),
            "fundamental_effective_index": modes[0] if modes else None,
            "higher_order_mode_neff": modes[1] if len(modes) > 1 else None,
        })
    selected_modes = lateral_modes(core_width_nm)
    waveguide_summary = {
        "wavelength_nm": wavelength_nm,
        "core_material": wg["core_material"],
        "core_index_assumed": core_n,
        "cladding_material": wg["cladding_material"],
        "cladding_index_assumed": cladding_n,
        "core_height_nm": core_height_nm,
        "core_width_nm": core_width_nm,
        "geometry_status": wg.get("geometry_status", "UNSPECIFIED"),
        "cross_section_model": wg.get("model_scope"),
        "vertical_scalar_slab_bound_modes": vertical_modes,
        "vertical_fundamental_neff": vertical_fundamental,
        "lateral_scalar_eim_bound_modes_at_configured_width": selected_modes,
        "lateral_mode_count_at_configured_width": len(selected_modes),
        "model_label": "scalar TE slab + effective-index approximation; not full-vector Maxwell",
    }
    plt.figure(figsize=(7.6, 4.4))
    plt.plot(widths, [
        np.nan if row["fundamental_effective_index"] is None else row["fundamental_effective_index"]
        for row in width_rows
    ], label="fundamental")
    plt.plot(widths, [
        np.nan if row["higher_order_mode_neff"] is None else row["higher_order_mode_neff"]
        for row in width_rows
    ], label="first higher-order mode")
    plt.axvline(core_width_nm, linestyle="--", linewidth=1,
                label=f"configured width: {core_width_nm:g} nm")
    plt.axhline(cladding_n, linestyle=":", linewidth=1,
                label=f"{wg['cladding_material']} index")
    plt.xlabel(f"{wg['core_material']} core width (nm)")
    plt.ylabel("Effective index")
    plt.title("TRIFLECT v7: lateral effective-index sweep")
    plt.grid(alpha=0.22)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(out / "waveguide_eim_width_sweep.png", dpi=220)
    plt.savefig(out / "waveguide_eim_width_sweep.svg")
    plt.close()

    emission = float(link["emission_collection_fraction_assumed"])
    source_transfer = float(link["source_to_waveguide_transfer_fraction_assumed"])
    path_loss_db = float(link["waveguide_path_loss_dB_assumed"])
    path_transmission = 10.0 ** (-path_loss_db / 10.0)
    receiver = float(link["receiver_return_or_port_coupling_fraction_assumed"])
    routing = float(link["routing_to_detector_fraction_assumed"])
    detector = float(link["detector_efficiency_fraction_assumed"])
    bell_projection = float(link["bell_projection_fraction_idealised"])
    option_a_factors = [emission, source_transfer, path_transmission, receiver, routing, detector]
    option_a_product = float(np.prod(option_a_factors))
    per_node_option_b = float(np.prod([emission, source_transfer, path_transmission, routing, detector]))
    option_b_product = bell_projection * per_node_option_b ** 2

    scenario_rows = []
    for loss_db in settings["link_budget_path_loss_sweep_dB"]:
        transmission = 10.0 ** (-float(loss_db) / 10.0)
        probability = emission * source_transfer * transmission * receiver * routing * detector
        scenario_rows.append({
            "waveguide_path_loss_db": float(loss_db),
            "product_only_optionA_probability_pct": 100.0 * probability,
            "caveat": "all other configured factors held fixed; not physical entanglement fidelity",
        })

    summary = {
        "document_version": cfg["document_version"],
        "configuration": str(config_path),
        "configuration_sha256": config_sha256,
        "data_status": cfg["data_status"],
        "dbr": {
            "pairs": pairs,
            "incident_medium": dbr["incident_medium"],
            "incident_index_assumed": incident_n,
            "exit_medium": dbr["exit_medium"],
            "exit_index_assumed": exit_n,
            "layer_order_from_incident_medium": layer_order,
            "refractive_indices_assumed": {
                name: float(data["refractive_index_assumed"])
                for name, data in materials.items()
            },
            "quarter_wave_thickness_nm": {
                name: float(data["quarter_wave_thickness_nm_calculated"])
                for name, data in materials.items()
            },
            "reflectance_at_design_wavelength_pct": 100.0 * reflectance_at_design,
            "bands_nm": {
                str(threshold): contiguous_band(float(threshold))
                for threshold in spectrum["thresholds"]
            },
            "uniform_thickness_sensitivity": thickness_rows,
            "model_label": dbr["model_scope"],
        },
        "waveguide": waveguide_summary,
        "link_budget": {
            "v6_optionA_product_pct": 7.56,
            "recomputed_from_configured_factors_pct": 100.0 * option_a_product,
            "per_node_optionB_detection_product_pct": 100.0 * per_node_option_b,
            "optionB_with_configured_idealised_bell_projection_pct": 100.0 * option_b_product,
            "configured_link_budget_inputs": link,
            "note": "Product-only arithmetic; not protocol-derived success probability or entanglement fidelity.",
            "optionA_path_loss_sweep": scenario_rows,
        },
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "matplotlib": matplotlib.__version__,
        },
        "interpretation": "Code reproducibility and first-order screening only; no physical validation is implied.",
    }

    (out / "simulation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (out / "dbr_thickness_sensitivity.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=thickness_rows[0].keys())
        writer.writeheader()
        writer.writerows(thickness_rows)
    with (out / "waveguide_width_sweep.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=width_rows[0].keys())
        writer.writeheader()
        writer.writerows(width_rows)
    with (out / "link_budget_path_loss_sweep.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=scenario_rows[0].keys())
        writer.writeheader()
        writer.writerows(scenario_rows)

    (out / "run_manifest.json").write_text(json.dumps({
        "script": "simulations/triflect_v7_simulations.py",
        "configuration": str(config_path),
        "configuration_sha256": config_sha256,
        "outputs": sorted(path.name for path in out.iterdir()),
        "runtime": summary["runtime"],
        "model_scope": "first-order scalar/planar model only",
    }, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

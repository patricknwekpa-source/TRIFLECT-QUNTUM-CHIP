#!/usr/bin/env python3
"""TRIFLECT v8 sensitivity studies driven by config/design_assumptions.json.

The shared configuration is the single source of truth for wavelength, material
indices, DBR stack, waveguide dimensions and all sweep/Monte Carlo settings.
All calculations remain idealised screening models, not measured device results.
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
from scipy.sparse import diags, eye, kron
from scipy.sparse.linalg import eigsh

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "design_assumptions.json"
DEFAULT_OUTPUT = ROOT / "results" / "v8_sensitivity"


def load_config(path: Path) -> tuple[dict, str]:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"Refusing to write empty result table: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--mc-samples", type=int, default=None,
                        help="override the config default; record override in run manifest")
    args = parser.parse_args()

    config_path = args.config.resolve()
    cfg, config_sha256 = load_config(config_path)
    wavelength_nm = float(cfg["wavelength_nm"])
    dbr = cfg["dbr"]
    wg = cfg["waveguide"]
    settings = cfg["simulation_settings"]["v8"]
    mc_settings = settings["monte_carlo"]
    sample_count = int(args.mc_samples if args.mc_samples is not None
                       else mc_settings["default_samples"])
    if sample_count < int(mc_settings["minimum_samples"]):
        raise SystemExit(
            f"--mc-samples must be at least {mc_settings['minimum_samples']} "
            "as configured in design_assumptions.json"
        )

    materials = dbr["materials"]
    pairs = int(dbr["pair_count"])
    first_layer = str(dbr["first_layer_from_diamond"])
    if first_layer not in materials or len(materials) != 2:
        raise ValueError("DBR config must define exactly two materials and a valid first layer.")
    second_layer = next(name for name in materials if name != first_layer)
    layer_order = [name for _ in range(pairs) for name in (first_layer, second_layer)]
    layer_n = np.asarray([
        float(materials[name]["refractive_index_assumed"]) for name in layer_order
    ], dtype=float)
    layer_d = np.asarray([
        float(materials[name]["quarter_wave_thickness_nm_calculated"]) for name in layer_order
    ], dtype=float)
    n_diamond = float(dbr["incident_index_assumed"])
    n_exit = float(dbr["exit_index_assumed"])
    n_cladding = float(wg["cladding_index_assumed"])
    n_core = float(wg["core_index_assumed"])
    core_width_nm = float(wg["core_width_nm"])
    core_height_nm = float(wg["core_height_nm"])

    def q_admittance(index: float, theta: float, polarization: str) -> float:
        cosine = float(np.cos(theta))
        return index * cosine if polarization == "TE" else index / cosine

    def dbrr(lam_nm: float, angle_deg: float = 0.0,
             polarization: str = "TE",
             thickness_nm: np.ndarray | None = None) -> float:
        if polarization not in ("TE", "TM"):
            raise ValueError("polarization must be TE or TM")
        thicknesses = layer_d if thickness_nm is None else np.asarray(thickness_nm, dtype=float)
        incident_angle = np.deg2rad(angle_deg)
        tangential_invariant = n_diamond * np.sin(incident_angle)
        layer_angles = np.arcsin(np.clip(tangential_invariant / layer_n, -1.0, 1.0))
        exit_angle = np.arcsin(np.clip(tangential_invariant / n_exit, -1.0, 1.0))
        q0 = q_admittance(n_diamond, float(incident_angle), polarization)
        qs = q_admittance(n_exit, float(exit_angle), polarization)
        matrix = np.eye(2, dtype=complex)
        for index, thickness, angle in zip(layer_n, thicknesses, layer_angles):
            q = q_admittance(float(index), float(angle), polarization)
            delta = 2.0 * np.pi * index * thickness * np.cos(angle) / lam_nm
            layer = np.array([
                [np.cos(delta), 1j * np.sin(delta) / q],
                [1j * q * np.sin(delta), np.cos(delta)],
            ], dtype=complex)
            matrix = matrix @ layer
        b = matrix[0, 0] + matrix[0, 1] * qs
        c = matrix[1, 0] + matrix[1, 1] * qs
        reflection = (q0 * b - c) / (q0 * b + c)
        return float(abs(reflection) ** 2)

    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    angle_rows = []
    for angle in settings["dbr_incidence_angle_sweep_deg"]:
        for polarization in ("TE", "TM"):
            angle_rows.append({
                "incidence_angle_deg": float(angle),
                "polarization": polarization,
                "reflectance_at_design_wavelength_pct":
                    100.0 * dbrr(wavelength_nm, float(angle), polarization),
                "model_scope": dbr["model_scope"] + "; incidence from diamond; fixed wavelength",
            })
    write_csv(out / "dbr_angle_polarization_sweep.csv", angle_rows)

    rng = np.random.default_rng(int(mc_settings["random_seed"]))
    monte_carlo_rows = []
    for sigma in mc_settings["layer_thickness_sigma_nm"]:
        sigma = float(sigma)
        values = np.asarray([
            100.0 * dbrr(
                wavelength_nm, 0.0, "TE",
                layer_d + rng.normal(0.0, sigma, size=layer_d.size),
            )
            for _ in range(sample_count)
        ])
        monte_carlo_rows.append({
            "independent_layer_thickness_sigma_nm": sigma,
            "samples": sample_count,
            "mean_reflectance_pct": float(np.mean(values)),
            "median_reflectance_pct": float(np.median(values)),
            "p05_reflectance_pct": float(np.percentile(values, 5)),
            "p95_reflectance_pct": float(np.percentile(values, 95)),
            "fraction_above_99_9_pct": float(100.0 * np.mean(values >= 99.9)),
            "random_seed": int(mc_settings["random_seed"]),
            "model_scope": "independent Gaussian layer errors; sigma is a scenario, not a process specification",
        })
    write_csv(out / "dbr_layer_error_monte_carlo.csv", monte_carlo_rows)

    scalar_settings = settings["scalar_waveguide_2d"]

    def scalar_2d_modes(width_nm: float, height_nm: float,
                        grid_step_nm: float) -> list[float]:
        domain_x_um = float(scalar_settings["domain_x_um"])
        domain_z_um = float(scalar_settings["domain_z_um"])
        max_modes = int(scalar_settings["max_modes"])
        nx = int(round(domain_x_um * 1000.0 / grid_step_nm)) + 1
        nz = int(round(domain_z_um * 1000.0 / grid_step_nm)) + 1
        x = np.linspace(-domain_x_um * 0.5e-6, domain_x_um * 0.5e-6, nx)
        z = np.linspace(-domain_z_um * 0.5e-6, domain_z_um * 0.5e-6, nz)
        dx, dz = x[1] - x[0], z[1] - z[0]
        xx, zz = np.meshgrid(x, z, indexing="xy")
        index_map = np.full((nz, nx), n_cladding, dtype=float)
        core = ((np.abs(xx) <= width_nm * 0.5e-9)
                & (np.abs(zz) <= height_nm * 0.5e-9))
        index_map[core] = n_core
        interior = index_map[1:-1, 1:-1]
        nzi, nxi = interior.shape
        k0 = 2.0 * np.pi / (wavelength_nm * 1e-9)
        tx, tz = 1.0 / (dx * dx), 1.0 / (dz * dz)
        lx = diags(
            [np.full(nxi - 1, tx), np.full(nxi, -2.0 * tx), np.full(nxi - 1, tx)],
            [-1, 0, 1], format="csr",
        )
        lz = diags(
            [np.full(nzi - 1, tz), np.full(nzi, -2.0 * tz), np.full(nzi - 1, tz)],
            [-1, 0, 1], format="csr",
        )
        laplacian = (
            kron(eye(nzi, format="csr"), lx, format="csr")
            + kron(lz, eye(nxi, format="csr"), format="csr")
        )
        operator = laplacian + diags(k0 * k0 * interior.ravel() ** 2, 0, format="csr")
        values = eigsh(
            operator, k=min(max_modes, operator.shape[0] - 1),
            which="LA", return_eigenvectors=False, tol=2e-7,
        )
        neffs = np.sqrt(np.maximum(np.sort(values)[::-1], 0.0)) / k0
        return [float(value) for value in neffs if value > n_cladding + 1e-5]

    mesh_rows = []
    for step in scalar_settings["mesh_step_nm"]:
        modes = scalar_2d_modes(core_width_nm, core_height_nm, float(step))
        mesh_rows.append({
            "grid_step_nm": float(step),
            "core_width_nm": core_width_nm,
            "core_height_nm": core_height_nm,
            "fundamental_neff": modes[0] if modes else None,
            "scalar_bound_mode_count": len(modes),
            "higher_order_neff": modes[1] if len(modes) > 1 else None,
            "model_scope": "scalar 2-D transverse Helmholtz; rectangular isotropic cross-section; Dirichlet boundary",
        })
    write_csv(out / "waveguide_2d_mesh_convergence.csv", mesh_rows)

    width_rows = []
    width_grid = float(scalar_settings["mesh_step_nm"][1])
    for width in scalar_settings["width_sweep_nm"]:
        modes = scalar_2d_modes(float(width), core_height_nm, width_grid)
        width_rows.append({
            "core_width_nm": float(width),
            "core_height_nm": core_height_nm,
            "fundamental_neff": modes[0] if modes else None,
            "scalar_bound_mode_count": len(modes),
            "higher_order_neff": modes[1] if len(modes) > 1 else None,
            "model_scope": "scalar 2-D transverse Helmholtz; not full-vector Maxwell",
        })
    write_csv(out / "waveguide_2d_cross_section_sweep.csv", width_rows)

    angles = np.asarray(settings["dbr_incidence_angle_sweep_deg"], dtype=float)
    plt.figure(figsize=(7.4, 4.5))
    for polarization in ("TE", "TM"):
        plt.plot(
            angles,
            [100.0 * dbrr(wavelength_nm, angle, polarization) for angle in angles],
            marker="o", label=polarization,
        )
    plt.xlabel("Incidence angle in diamond (degrees)")
    plt.ylabel(f"Reflectance at {wavelength_nm:g} nm (%)")
    plt.title("TRIFLECT DBR: angular and polarisation screening")
    plt.grid(alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out / "dbr_angle_polarization_sweep.png", dpi=200)
    plt.savefig(out / "dbr_angle_polarization_sweep.svg")
    plt.close()

    plt.figure(figsize=(7.4, 4.5))
    plt.errorbar(
        [row["independent_layer_thickness_sigma_nm"] for row in monte_carlo_rows],
        [row["mean_reflectance_pct"] for row in monte_carlo_rows],
        yerr=[
            [row["mean_reflectance_pct"] - row["p05_reflectance_pct"]
             for row in monte_carlo_rows],
            [row["p95_reflectance_pct"] - row["mean_reflectance_pct"]
             for row in monte_carlo_rows],
        ],
        marker="o", capsize=4,
    )
    plt.xlabel("Independent layer-thickness error sigma (nm)")
    plt.ylabel(f"Reflectance at {wavelength_nm:g} nm (%)")
    plt.title("DBR layer-error Monte Carlo: 5th–95th percentile")
    plt.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(out / "dbr_layer_error_monte_carlo.png", dpi=200)
    plt.savefig(out / "dbr_layer_error_monte_carlo.svg")
    plt.close()

    plt.figure(figsize=(7.4, 4.5))
    plt.plot(
        [row["grid_step_nm"] for row in mesh_rows],
        [row["fundamental_neff"] for row in mesh_rows],
        marker="o",
    )
    plt.gca().invert_xaxis()
    plt.xlabel("Grid step (nm; finer to right)")
    plt.ylabel("Fundamental effective index")
    plt.title("Scalar 2-D waveguide mesh convergence")
    plt.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(out / "waveguide_2d_mesh_convergence.png", dpi=200)
    plt.savefig(out / "waveguide_2d_mesh_convergence.svg")
    plt.close()

    summary = {
        "version": cfg["document_version"],
        "configuration": str(config_path),
        "configuration_sha256": config_sha256,
        "provenance": cfg["data_status"],
        "dbr_stack": {
            "pair_count": pairs,
            "layer_order_from_incident_medium": layer_order,
            "material_indices_assumed": {
                name: float(entry["refractive_index_assumed"])
                for name, entry in materials.items()
            },
            "quarter_wave_thickness_nm": {
                name: float(entry["quarter_wave_thickness_nm_calculated"])
                for name, entry in materials.items()
            },
            "angle_polarization_sweep": angle_rows,
            "layer_error_monte_carlo": monte_carlo_rows,
        },
        "waveguide_assumptions": {
            "core_material": wg["core_material"],
            "core_index_assumed": n_core,
            "cladding_material": wg["cladding_material"],
            "cladding_index_assumed": n_cladding,
            "core_width_nm": core_width_nm,
            "core_height_nm": core_height_nm,
            "geometry_status": wg.get("geometry_status", "UNSPECIFIED"),
            "cross_section_model": wg.get("model_scope"),
            "mesh_convergence": mesh_rows,
            "width_sweep": width_rows,
            "model_scope": "scalar 2-D transverse Helmholtz; not full-vector Maxwell",
        },
        "limitations": [
            "DBR uses constant real indices and ideal planar interfaces; no dispersion, absorption, roughness or coating stress.",
            "Layer-thickness standard deviations are analyst-selected sensitivity scenarios, not process statistics.",
            "Waveguide is a scalar isotropic Helmholtz model, not full-vector Maxwell.",
            "The configured 300 nm x 120 nm cross-section is a legacy assumption, not a confirmed device drawing.",
            "No SnV cavity, AlN electromechanics, diamond-to-SiN transfer or quantum-protocol fidelity is simulated.",
        ],
        "random_seed": int(mc_settings["random_seed"]),
        "mc_samples_per_sigma": sample_count,
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "matplotlib": matplotlib.__version__,
        },
    }
    (out / "v8_sensitivity_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    (out / "run_manifest.json").write_text(json.dumps({
        "script": "simulations/triflect_v8_sensitivity_studies.py",
        "configuration": str(config_path),
        "configuration_sha256": config_sha256,
        "mc_samples_override": args.mc_samples,
        "actual_mc_samples": sample_count,
        "random_seed": int(mc_settings["random_seed"]),
        "runtime": summary["runtime"],
        "outputs": sorted(path.name for path in out.iterdir()),
    }, indent=2), encoding="utf-8")
    print(json.dumps({
        "configuration_sha256": config_sha256,
        "dbr_mc": monte_carlo_rows,
        "waveguide_mesh": mesh_rows,
        "waveguide_width": width_rows,
        "output_dir": str(out),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

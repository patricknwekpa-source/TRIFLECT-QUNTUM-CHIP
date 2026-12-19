#!/usr/bin/env python3
"""Full-vector MPB eigenmode screen for the configured TRIFLECT SiN cross-section.

The cross-section, materials, wavelength and convergence settings are read from
config/design_assumptions.json. The current repository geometry is explicitly
a legacy assumption, not a confirmed device drawing.

MPB solves the full vector Maxwell eigenproblem for a straight, infinitely
extended waveguide. It requires real, wavelength-independent material
permittivities; this screen therefore uses the configured constant indices.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import meep as mp
from meep import mpb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "design_assumptions.json"
DEFAULT_OUTPUT = ROOT / "results" / "mpb_full_vector_waveguide"


def read_config(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def json_safe(value: Any) -> Any:
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (np.ndarray,)):
        return value.tolist()
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]
    return value


def run_one_case(
    wavelength_nm: float,
    core_n: float,
    cladding_n: float,
    core_width_nm: float,
    core_height_nm: float,
    supercell_y_um: float,
    supercell_z_um: float,
    resolution_px_per_um: int,
    num_bands: int,
    solver_tolerance: float,
    find_k_tolerance: float,
    capture_fields: bool,
) -> tuple[list[dict], dict[int, np.ndarray]]:
    wavelength_um = wavelength_nm * 1e-3
    target_frequency_per_um = 1.0 / wavelength_um
    # In MPB reciprocal-lattice units, k/f = n_eff for the 1-um x basis vector.
    k_guess = 0.5 * (core_n + cladding_n) * target_frequency_per_um
    k_min = cladding_n * target_frequency_per_um * 0.995
    k_max = core_n * target_frequency_per_um * 1.005

    core_object = mp.Block(
        size=mp.Vector3(mp.inf, core_width_nm * 1e-3, core_height_nm * 1e-3),
        center=mp.Vector3(),
        material=mp.Medium(index=core_n),
    )
    lattice = mp.Lattice(
        size=mp.Vector3(0, supercell_y_um, supercell_z_um),
        basis_size=mp.Vector3(1, 1, 1),
    )
    solver = mpb.ModeSolver(
        geometry_lattice=lattice,
        geometry=[core_object],
        default_material=mp.Medium(index=cladding_n),
        k_points=[],
        num_bands=num_bands,
        resolution=resolution_px_per_um,
        tolerance=solver_tolerance,
        deterministic=True,
        dimensions=3,
    )

    captured: dict[int, dict] = {}
    field_arrays: dict[int, np.ndarray] = {}

    def collect_band(ms, band: int) -> None:
        current_k = getattr(ms, "current_k", None)
        if current_k is None:
            current_k = getattr(mpb, "current_k", None)
        if current_k is None:
            raise RuntimeError("MPB did not expose the current k-point to the band callback.")
        k_magnitude = math.sqrt(
            float(current_k.x) ** 2
            + float(current_k.y) ** 2
            + float(current_k.z) ** 2
        )
        frequency = float(ms.freqs[band - 1])
        neff = k_magnitude / frequency if frequency > 0 else float("nan")

        # MPB energy fractions are computed from D = epsilon E.
        ms.get_dfield(band)
        component_energy = ms.compute_field_energy()
        component_fractions = {
            "x_longitudinal": float(component_energy[1] + component_energy[2]),
            "y_transverse": float(component_energy[3] + component_energy[4]),
            "z_transverse": float(component_energy[5] + component_energy[6]),
        }
        core_energy_fraction = float(ms.compute_energy_in_objects([core_object]))

        try:
            group_velocity = float(
                ms.compute_one_group_velocity_component(mp.Vector3(1, 0, 0), band)
            )
            group_index = 1.0 / group_velocity if group_velocity > 0 else None
        except Exception:
            group_velocity = None
            group_index = None

        record = {
            "band": int(band),
            "k_reciprocal_x": k_magnitude,
            "frequency_per_um": frequency,
            "wavelength_nm": (1.0 / frequency) * 1000.0 if frequency > 0 else None,
            "effective_index": neff,
            "group_velocity_over_c": group_velocity,
            "group_index_estimate": group_index,
            "core_electric_energy_fraction": core_energy_fraction,
            "displacement_field_energy_component_fractions": component_fractions,
            "guided_by_light_line": bool(
                math.isfinite(neff) and cladding_n < neff < core_n
            ),
        }
        captured[int(band)] = record

        if capture_fields and record["guided_by_light_line"]:
            efield = np.asarray(ms.get_efield(band))
            field_arrays[int(band)] = efield

    try:
        returned_k = solver.find_k(
            mp.NO_PARITY,
            target_frequency_per_um,
            1,
            num_bands,
            mp.Vector3(1, 0, 0),
            find_k_tolerance,
            k_guess,
            k_min,
            k_max,
            collect_band,
        )
    except Exception as exc:
        raise RuntimeError(
            "MPB find_k failed for "
            f"resolution={resolution_px_per_um}, "
            f"supercell=({supercell_y_um}, {supercell_z_um}) um: {exc}"
        ) from exc

    # Some MPB builds may return roots for bands without invoking callbacks for
    # all bands; preserve the returned roots separately for traceability.
    returned_roots = []
    if returned_k is not None:
        for band, root in enumerate(returned_k, start=1):
            try:
                root_value = float(root)
            except (TypeError, ValueError):
                continue
            if math.isfinite(root_value) and root_value > 0:
                returned_roots.append({"band": band, "k_reciprocal_x": root_value})

    mode_records = []
    for record in captured.values():
        if (
            record["guided_by_light_line"]
            and math.isfinite(float(record["effective_index"]))
            and record["core_electric_energy_fraction"] > 0
        ):
            mode_records.append(record)

    mode_records.sort(key=lambda item: item["effective_index"], reverse=True)
    for item in mode_records:
        item["core_confined_guided_candidate"] = bool(
            item["core_electric_energy_fraction"] > 0
        )
    metadata = {
        "returned_k_roots": returned_roots,
        "target_frequency_per_um": target_frequency_per_um,
        "kmag_guess": k_guess,
        "kmag_min": k_min,
        "kmag_max": k_max,
    }
    return mode_records, field_arrays


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--quick", action="store_true",
                        help="run a single medium-resolution/small-domain smoke test")
    args = parser.parse_args()

    config_path = args.config.resolve()
    cfg, config_sha256 = read_config(config_path)
    wg = cfg["waveguide"]
    settings = cfg["simulation_settings"]["mpb_full_vector_waveguide"]
    if not settings.get("enabled", False):
        raise SystemExit("MPB full-vector study is disabled in design_assumptions.json.")
    if wg.get("geometry_status") != "LEGACY_V6_ASSUMED_NOT_MEASURED":
        raise SystemExit(
            "This script's baseline expects the explicitly tagged legacy geometry. "
            "Review the geometry status before running a different cross-section."
        )
    if wg.get("cross_section_profile") != "rectangular":
        raise SystemExit("This initial MPB geometry supports a rectangular core only.")
    if wg.get("sidewall_angle_deg") is not None:
        raise SystemExit("The present MPB baseline does not yet model sloped sidewalls.")
    if wg.get("substrate") != "not represented; homogeneous symmetric SiO2 background assumed":
        raise SystemExit("The configured stack differs from the documented symmetric SiO2 baseline.")

    wavelength_nm = float(cfg["wavelength_nm"])
    core_n = float(wg["core_index_assumed"])
    cladding_n = float(wg["cladding_index_assumed"])
    core_width_nm = float(wg["core_width_nm"])
    core_height_nm = float(wg["core_height_nm"])
    if not (core_n > cladding_n > 1 and min(core_width_nm, core_height_nm) > 0):
        raise ValueError("Invalid central waveguide material or cross-section inputs.")

    resolutions = [int(v) for v in settings["resolution_pixels_per_um"]]
    supercells = [[float(x), float(z)] for x, z in settings["transverse_supercells_um"]]
    if args.quick:
        resolutions = [resolutions[len(resolutions) // 2]]
        supercells = [supercells[0]]
    if not resolutions or not supercells:
        raise ValueError("MPB resolution and supercell sweeps cannot be empty.")

    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    all_rows: list[dict] = []
    fields_for_plot: dict[int, np.ndarray] = {}
    target_resolution = max(resolutions)
    target_supercell = max(supercells, key=lambda dims: dims[0] * dims[1])
    run_metadata = []

    for super_y, super_z in supercells:
        for resolution in resolutions:
            save_fields = bool(
                settings.get("save_fields_for_largest_supercell_highest_resolution", False)
                and resolution == target_resolution
                and [super_y, super_z] == target_supercell
            )
            modes, field_arrays = run_one_case(
                wavelength_nm=wavelength_nm,
                core_n=core_n,
                cladding_n=cladding_n,
                core_width_nm=core_width_nm,
                core_height_nm=core_height_nm,
                supercell_y_um=super_y,
                supercell_z_um=super_z,
                resolution_px_per_um=resolution,
                num_bands=int(settings["num_bands"]),
                solver_tolerance=float(settings["solver_tolerance"]),
                find_k_tolerance=float(settings["find_k_tolerance"]),
                capture_fields=save_fields,
            )
            run_id = f"res{resolution}_y{super_y:g}_z{super_z:g}"
            for mode in modes:
                all_rows.append({
                    "run_id": run_id,
                    "resolution_pixels_per_um": resolution,
                    "supercell_y_um": super_y,
                    "supercell_z_um": super_z,
                    "wavelength_nm": wavelength_nm,
                    **mode,
                })
            run_metadata.append({
                "run_id": run_id,
                "resolution_pixels_per_um": resolution,
                "supercell_y_um": super_y,
                "supercell_z_um": super_z,
                "guided_mode_count": len(modes),
                "modes": modes,
            })
            if save_fields:
                fields_for_plot = field_arrays

    if not all_rows:
        raise RuntimeError(
            "MPB found no guided eigenmodes in the configured search interval. "
            "Check the solver log, band count, material indices and cross-section."
        )

    with (out / "mpb_waveguide_modes.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)

    fundamental_by_run = {}
    for run in run_metadata:
        eligible = [
            mode for mode in run["modes"]
            if mode["core_electric_energy_fraction"]
            >= float(settings["minimum_core_energy_fraction_for_guided_classification"])
        ]
        fundamental_by_run[run["run_id"]] = (
            max(eligible, key=lambda mode: mode["effective_index"])["effective_index"]
            if eligible else None
        )

    largest_domain_runs = [
        run for run in run_metadata
        if run["supercell_y_um"] == target_supercell[0]
        and run["supercell_z_um"] == target_supercell[1]
    ]
    largest_domain_runs.sort(key=lambda run: run["resolution_pixels_per_um"])
    mesh_delta = None
    if len(largest_domain_runs) >= 2:
        a = fundamental_by_run[largest_domain_runs[-2]["run_id"]]
        b = fundamental_by_run[largest_domain_runs[-1]["run_id"]]
        if a is not None and b is not None and b != 0:
            mesh_delta = abs(a - b) / abs(b)
    domain_delta = None
    smallest_domain = min(supercells, key=lambda dims: dims[0] * dims[1])
    if smallest_domain != target_supercell:
        small_id = f"res{target_resolution}_y{smallest_domain[0]:g}_z{smallest_domain[1]:g}"
        large_id = f"res{target_resolution}_y{target_supercell[0]:g}_z{target_supercell[1]:g}"
        a = fundamental_by_run.get(small_id)
        b = fundamental_by_run.get(large_id)
        if a is not None and b is not None and b != 0:
            domain_delta = abs(a - b) / abs(b)

    tolerance = float(settings["relative_neff_convergence_tolerance"])
    mesh_converged = mesh_delta is not None and mesh_delta <= tolerance
    domain_converged = (
        domain_delta is None or domain_delta <= tolerance
    )
    convergence_status = (
        "WITHIN_CONFIGURED_MESH_AND_DOMAIN_TOLERANCE"
        if mesh_converged and domain_converged
        else "NOT_YET_WITHIN_CONFIGURED_TOLERANCE_OR_INSUFFICIENT_SWEEP"
    )

    if fields_for_plot:
        np.savez_compressed(
            out / "mpb_waveguide_electric_fields.npz",
            **{f"band_{band}": field for band, field in fields_for_plot.items()},
        )
        best_band = max(
            fields_for_plot,
            key=lambda band: next(
                mode["core_electric_energy_fraction"]
                for run in run_metadata
                for mode in run["modes"]
                if mode["band"] == band
                and run["resolution_pixels_per_um"] == target_resolution
                and run["supercell_y_um"] == target_supercell[0]
                and run["supercell_z_um"] == target_supercell[1]
            ),
        )
        field = np.squeeze(fields_for_plot[best_band])
        if field.ndim == 3 and field.shape[-1] == 3:
            fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
            components = ("Ex (longitudinal)", "Ey (transverse)", "Ez (transverse)")
            extent = [
                -target_supercell[0] / 2, target_supercell[0] / 2,
                -target_supercell[1] / 2, target_supercell[1] / 2,
            ]
            for index, axis in enumerate(axes):
                image = axis.imshow(
                    np.abs(field[:, :, index]).T,
                    origin="lower",
                    extent=extent,
                    aspect="equal",
                )
                axis.set_title(components[index])
                axis.set_xlabel("y (um)")
                axis.set_ylabel("z (um)")
                fig.colorbar(image, ax=axis, shrink=0.8)
            fig.suptitle(
                f"MPB vector electric field — band {best_band}; "
                "legacy assumed cross-section"
            )
            fig.tight_layout()
            fig.savefig(out / "mpb_waveguide_vector_field.png", dpi=180)
            fig.savefig(out / "mpb_waveguide_vector_field.svg")
            plt.close(fig)

    summary = {
        "status": "FULL_VECTOR_EIGENMODE_SCREENING_COMPLETED",
        "solver": "MPB via PyMeep",
        "method": "fully-vectorial Maxwell eigenmodes; 2-D transverse supercell; propagation-invariant x direction",
        "configuration": str(config_path),
        "configuration_sha256": config_sha256,
        "data_status": cfg["data_status"],
        "cross_section_status": wg["geometry_status"],
        "inputs": {
            "wavelength_nm": wavelength_nm,
            "core_material": wg["core_material"],
            "core_index_assumed": core_n,
            "cladding_material": wg["cladding_material"],
            "cladding_index_assumed": cladding_n,
            "core_width_nm": core_width_nm,
            "core_height_nm": core_height_nm,
            "cross_section_profile": wg["cross_section_profile"],
            "top_cladding": wg["top_cladding"],
            "bottom_cladding": wg["bottom_cladding"],
            "substrate": wg["substrate"],
            "sidewall_angle_deg": wg["sidewall_angle_deg"],
            "resolutions_pixels_per_um": resolutions,
            "transverse_supercells_um": supercells,
            "num_bands": int(settings["num_bands"]),
            "solver_tolerance": float(settings["solver_tolerance"]),
            "find_k_tolerance": float(settings["find_k_tolerance"]),
        },
        "runs": run_metadata,
        "convergence": {
            "status": convergence_status,
            "configured_relative_neff_tolerance": tolerance,
            "largest_supercell_mesh_relative_change": mesh_delta,
            "largest_resolution_domain_relative_change": domain_delta,
            "mesh_converged_within_tolerance": mesh_converged,
            "domain_converged_within_tolerance": domain_converged,
            "note": "Numerical convergence for the assumed model only; not validation of actual device geometry or material parameters.",
        },
        "limitations": [
            "The 300 nm x 120 nm rectangular cross-section is a legacy assumption, not a confirmed device drawing.",
            "Homogeneous symmetric SiO2 background; no substrate asymmetry, top-air cladding, finite undercladding or sidewall angle.",
            "Constant real, isotropic indices; MPB does not model absorption or wavelength dispersion.",
            "Straight infinitely extended waveguide only; no bends, tapers, couplers, surface roughness or process variation.",
            "No measured propagation loss, fabrication tolerance, cavity coupling or quantum-device performance is calculated.",
        ],
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "meep": getattr(mp, "__version__", "unknown"),
            "mpb_module": "meep.mpb",
        },
        "not_physical_validation": True,
    }
    (out / "mpb_waveguide_summary.json").write_text(
        json.dumps(json_safe(summary), indent=2), encoding="utf-8"
    )
    (out / "run_manifest.json").write_text(json.dumps({
        "script": "simulations/mpb_sin_waveguide.py",
        "configuration": str(config_path),
        "configuration_sha256": config_sha256,
        "outputs": sorted(path.name for path in out.iterdir()),
        "python": platform.python_version(),
        "meep": getattr(mp, "__version__", "unknown"),
        "quick_mode": bool(args.quick),
    }, indent=2), encoding="utf-8")

    print(json.dumps({
        "status": summary["status"],
        "cross_section_status": wg["geometry_status"],
        "guided_mode_count_by_run": {
            run["run_id"]: run["guided_mode_count"] for run in run_metadata
        },
        "convergence": summary["convergence"],
        "configuration_sha256": config_sha256,
        "output_dir": str(out),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

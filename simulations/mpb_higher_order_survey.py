#!/usr/bin/env python3
"""Higher-order MPB mode screen using direct per-band frequency bracketing.

MPB's Python find_k helper uses a callback remapping that is ambiguous for
single-band requests above band 1 in the current PyMeep interface. This screen
therefore evaluates the ordinary eigenfrequency spectrum at sampled k values
and uses SciPy's brentq on each sorted frequency band independently.

The result is a provisional single-mesh/single-domain screen, not a converged
mode count or a device-specific simulation.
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
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "design_assumptions.json"
DEFAULT_OUTPUT = ROOT / "results" / "mpb_higher_order_survey"


def load_config(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def component_fractions(values: list[float]) -> dict[str, float]:
    return {
        "x": float(values[1] + values[2]),
        "y": float(values[3] + values[4]),
        "z": float(values[5] + values[6]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    config_path = args.config.resolve()
    cfg, config_sha = load_config(config_path)
    wg = cfg["waveguide"]
    settings = cfg["simulation_settings"]["mpb_full_vector_waveguide"]
    survey_settings = settings["higher_order_band_survey"]
    if wg.get("geometry_status") != "LEGACY_V6_ASSUMED_NOT_MEASURED":
        raise SystemExit("This survey is only for the explicitly tagged legacy baseline geometry.")

    wavelength_nm = float(cfg["wavelength_nm"])
    wavelength_um = wavelength_nm * 1e-3
    target_frequency = 1.0 / wavelength_um
    core_n = float(wg["core_index_assumed"])
    clad_n = float(wg["cladding_index_assumed"])
    width_nm = float(wg["core_width_nm"])
    height_nm = float(wg["core_height_nm"])
    resolution = int(survey_settings["resolution_pixels_per_um"])
    super_y_um, super_z_um = [float(x) for x in survey_settings["transverse_supercell_um"]]
    bands = [int(x) for x in survey_settings["band_indices"]]
    min_core_fraction = float(settings["minimum_core_energy_fraction_for_guided_classification"])
    samples = int(survey_settings["k_bracket_samples"])
    if samples < 3:
        raise ValueError("k_bracket_samples must be >= 3.")

    k_min = clad_n * target_frequency * 0.995
    k_max = core_n * target_frequency * 1.005
    k_samples = np.linspace(k_min, k_max, samples)

    core_object = mp.Block(
        size=mp.Vector3(mp.inf, width_nm * 1e-3, height_nm * 1e-3),
        center=mp.Vector3(),
        material=mp.Medium(index=core_n),
    )
    lattice = mp.Lattice(size=mp.Vector3(0, super_y_um, super_z_um))
    solver = mpb.ModeSolver(
        geometry_lattice=lattice,
        geometry=[core_object],
        default_material=mp.Medium(index=clad_n),
        k_points=[],
        num_bands=max(bands),
        resolution=resolution,
        tolerance=float(settings["solver_tolerance"]),
        deterministic=True,
        dimensions=3,
    )

    # One ordinary MPB solve provides all requested sorted bands for a k point.
    # Cache values by exact k so bracket endpoints shared across bands are reused.
    spectrum_cache: dict[float, list[float]] = {}

    def spectrum_at_k(k_value: float) -> list[float]:
        key = float(k_value)
        if key not in spectrum_cache:
            solver.k_points = [mp.Vector3(key, 0, 0)]
            solver.run()
            frequencies = [float(x) for x in solver.freqs]
            if len(frequencies) < max(bands):
                raise RuntimeError(
                    f"MPB returned {len(frequencies)} frequencies; "
                    f"{max(bands)} bands were requested."
                )
            spectrum_cache[key] = frequencies
        return spectrum_cache[key]

    # Sample the spectrum once, then bracket every sorted band independently.
    sampled_spectra = [spectrum_at_k(float(k)) for k in k_samples]
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    field_arrays: dict[str, np.ndarray] = {}

    for band in bands:
        residuals = [spectrum[band - 1] - target_frequency for spectrum in sampled_spectra]
        brackets: list[tuple[float, float]] = []
        exact_samples: list[float] = []
        for i, residual in enumerate(residuals):
            if abs(residual) <= max(1e-10, target_frequency * 1e-9):
                exact_samples.append(float(k_samples[i]))
            if i < len(residuals) - 1 and residual * residuals[i + 1] < 0:
                brackets.append((float(k_samples[i]), float(k_samples[i + 1])))

        if exact_samples:
            root_k = exact_samples[0]
        elif brackets:
            # Select the first bracket in ascending k. With no band crossing,
            # no arbitrary k is manufactured and the status remains explicit.
            lower, upper = brackets[0]

            def residual_at_k(k_value: float) -> float:
                return spectrum_at_k(k_value)[band - 1] - target_frequency

            root_k = float(brentq(
                residual_at_k,
                lower,
                upper,
                xtol=max(1e-12, float(settings["find_k_tolerance"]) * target_frequency),
                rtol=4.0 * np.finfo(float).eps,
                maxiter=100,
            ))
        else:
            rows.append({
                "band": band,
                "status": "NO_BRACKET_FOUND_IN_SAMPLED_K_RANGE",
                "k_search_min": k_min,
                "k_search_max": k_max,
                "k_samples": samples,
                "minimum_sampled_frequency_per_um": min(
                    spectrum[band - 1] for spectrum in sampled_spectra
                ),
                "maximum_sampled_frequency_per_um": max(
                    spectrum[band - 1] for spectrum in sampled_spectra
                ),
                "resolution_pixels_per_um": resolution,
                "supercell_y_um": super_y_um,
                "supercell_z_um": super_z_um,
            })
            continue

        # Re-solve at the root so all stored fields and observables correspond
        # to the same exact global band index and root wavevector.
        frequencies = spectrum_at_k(root_k)
        frequency = float(frequencies[band - 1])
        residual_fraction = abs(frequency - target_frequency) / target_frequency
        solver.current_k = mp.Vector3(root_k, 0, 0)

        solver.get_dfield(band)
        d_components = component_fractions(solver.compute_field_energy())
        core_fraction = float(solver.compute_energy_in_objects([core_object]))
        solver.get_hfield(band)
        h_components = component_fractions(solver.compute_field_energy())

        try:
            group_velocity = float(
                solver.compute_one_group_velocity_component(mp.Vector3(1, 0, 0), band)
            )
            group_index = 1.0 / group_velocity if abs(group_velocity) > 1e-12 else None
        except Exception:
            group_velocity = None
            group_index = None

        neff = root_k / frequency
        guided = bool(math.isfinite(neff) and clad_n < neff < core_n)
        core_overlap = core_fraction >= min_core_fraction
        guided_candidate = bool(guided and core_overlap)

        rows.append({
            "band": band,
            "status": "ROOT_FOUND",
            "frequency_per_um": frequency,
            "target_frequency_per_um": target_frequency,
            "relative_frequency_residual": residual_fraction,
            "wavelength_nm": (1.0 / frequency) * 1000.0,
            "k_reciprocal_x": root_k,
            "effective_index": neff,
            "group_velocity_over_c": group_velocity,
            "group_index_estimate": group_index,
            "core_electric_energy_fraction_from_D": core_fraction,
            "displacement_field_energy_component_fractions": d_components,
            "magnetic_field_energy_component_fractions": h_components,
            "dominant_displacement_component": max(d_components, key=d_components.get),
            "guided_by_cladding_light_line": guided,
            "core_overlap_passes_threshold": core_overlap,
            "resolution_pixels_per_um": resolution,
            "supercell_y_um": super_y_um,
            "supercell_z_um": super_z_um,
            "core_guided_candidate": guided_candidate,
        })

        if guided_candidate:
            field_arrays[f"E_band_{band}"] = np.asarray(solver.get_efield(band))
            field_arrays[f"H_band_{band}"] = np.asarray(solver.get_hfield(band))

    if not rows:
        raise RuntimeError("No band records were generated by the direct frequency sweep.")

    columns: list[str] = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    with (out / "mpb_higher_order_band_scan.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    if field_arrays:
        np.savez_compressed(out / "mpb_higher_order_EH_fields.npz", **field_arrays)
        for prefix, label in (("E", "Electric field E"), ("H", "Magnetic field H")):
            selected = sorted(
                int(name.split("_")[-1]) for name in field_arrays if name.startswith(prefix + "_band_")
            )
            if not selected:
                continue
            fig, axes = plt.subplots(
                len(selected), 3,
                figsize=(12, max(3.6, 3.2 * len(selected))),
                squeeze=False,
            )
            for i, band in enumerate(selected):
                values = np.squeeze(field_arrays[f"{prefix}_band_{band}"])
                for j, component in enumerate(("x", "y", "z")):
                    axis = axes[i][j]
                    if values.ndim == 3 and values.shape[-1] == 3:
                        image = axis.imshow(np.abs(values[:, :, j]).T, origin="lower", aspect="auto")
                        fig.colorbar(image, ax=axis, shrink=0.8)
                    axis.set_title(f"{label}, band {band}, {component}")
                    axis.set_xlabel("transverse grid index")
                    axis.set_ylabel("vertical grid index")
            fig.tight_layout()
            fig.savefig(out / f"mpb_higher_order_{prefix}_fields.png", dpi=180)
            plt.close(fig)

    found = [row for row in rows if row["status"] == "ROOT_FOUND"]
    guided = [row for row in found if row["core_guided_candidate"]]
    summary = {
        "status": "HIGHER_ORDER_BAND_SURVEY_COMPLETED",
        "solver": "MPB via PyMeep; direct per-band frequency-vs-k bracketing with scipy.optimize.brentq",
        "configuration": str(config_path),
        "configuration_sha256": config_sha,
        "data_status": cfg["data_status"],
        "geometry_status": wg["geometry_status"],
        "inputs": {
            "wavelength_nm": wavelength_nm,
            "target_frequency_per_um": target_frequency,
            "core_width_nm": width_nm,
            "core_height_nm": height_nm,
            "core_index_assumed": core_n,
            "cladding_index_assumed": clad_n,
            "resolution_pixels_per_um": resolution,
            "transverse_supercell_um": [super_y_um, super_z_um],
            "band_indices_scanned": bands,
            "k_search_interval_derived_from_cladding_and_core_light_lines": True,
            "k_bracket_samples": samples,
        },
        "bands_requested": len(rows),
        "roots_found": len(found),
        "core_guided_candidates": len(guided),
        "band_results": rows,
        "interpretation": "Direct per-band frequency root screening on one provisional mesh/supercell. This identifies candidate branches near the target wavelength, but does not establish mesh convergence or a complete device mode count.",
        "limitations": [
            "The cross-section is the legacy assumed 300 nm x 120 nm rectangular core.",
            "The background is homogeneous symmetric SiO2; substrate asymmetry, top-air cladding and sidewall angle are absent.",
            "Indices are constant, real, isotropic and lossless.",
            "The root search samples a finite k interval; a mode not bracketed by the samples is not proven absent.",
            "Higher-order branches require a separate mesh/domain convergence study before design decisions.",
            "Band indices are sorted-frequency indices at each k point; possible mode crossings require additional band-character tracking.",
            "This is not measured device performance or fabrication validation.",
        ],
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "meep": getattr(mp, "__version__", "unknown"),
        },
        "not_physical_validation": True,
    }
    (out / "mpb_higher_order_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    (out / "run_manifest.json").write_text(json.dumps({
        "script": "simulations/mpb_higher_order_survey.py",
        "configuration_sha256": config_sha,
        "outputs": sorted(path.name for path in out.iterdir()),
        "runtime": summary["runtime"],
        "not_physical_validation": True,
    }, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": summary["status"],
        "bands_requested": len(rows),
        "roots_found": len(found),
        "core_guided_candidates": len(guided),
        "band_statuses": [
            {"band": row["band"], "status": row["status"],
             "effective_index": row.get("effective_index"),
             "wavelength_nm": row.get("wavelength_nm")}
            for row in rows
        ],
        "configuration_sha256": config_sha,
        "output_dir": str(out),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

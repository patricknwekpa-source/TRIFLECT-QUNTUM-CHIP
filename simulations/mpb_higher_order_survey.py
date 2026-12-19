#!/usr/bin/env python3
"""Per-band higher-order MPB survey for the explicitly provisional baseline.

Each band is inverted independently with find_k. A band that does not bracket
the target frequency is recorded and skipped, rather than aborting the complete
survey. This is an eigenmode count screen for the legacy assumed cross-section,
not the physical device or a fabrication validation.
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


def survey_one_band(
    wavelength_nm: float,
    core_n: float,
    clad_n: float,
    width_nm: float,
    height_nm: float,
    super_y_um: float,
    super_z_um: float,
    resolution: int,
    band: int,
    solver_tolerance: float,
    find_k_tolerance: float,
    min_core_fraction: float,
    capture_fields: bool,
) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    wavelength_um = wavelength_nm * 1e-3
    frequency_target = 1.0 / wavelength_um
    k_guess = 0.5 * (core_n + clad_n) * frequency_target
    k_min = clad_n * frequency_target * 0.995
    k_max = core_n * frequency_target * 1.005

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
        num_bands=band,
        resolution=resolution,
        tolerance=solver_tolerance,
        deterministic=True,
        dimensions=3,
    )

    captured: dict[str, Any] = {}
    fields: dict[str, np.ndarray] = {}

    def collect_band(ms, which_band: int) -> None:
        # find_k solves a single requested global band but compresses the
        # eigensolver arrays to a local one-band slice (index 1). Use that local
        # index for MPB field/frequency APIs; preserve the configured global
        # band number separately in the result metadata.
        requested_band = int(band)
        current_k = getattr(ms, "current_k", None)
        if current_k is None:
            current_k = getattr(mpb, "current_k", None)
        if current_k is None:
            raise RuntimeError("MPB did not expose current_k during band callback.")
        k_magnitude = math.sqrt(
            float(current_k.x) ** 2 + float(current_k.y) ** 2 + float(current_k.z) ** 2
        )
        frequency = float(ms.freqs[which_band - 1])
        neff = k_magnitude / frequency if frequency > 0 else float("nan")

        ms.get_dfield(which_band)
        d_components = component_fractions(ms.compute_field_energy())
        core_fraction = float(ms.compute_energy_in_objects([core_object]))
        ms.get_hfield(which_band)
        h_components = component_fractions(ms.compute_field_energy())
        try:
            group_velocity = float(
                ms.compute_one_group_velocity_component(mp.Vector3(1, 0, 0), which_band)
            )
            group_index = 1.0 / group_velocity if abs(group_velocity) > 1e-12 else None
        except Exception:
            group_velocity = None
            group_index = None

        guided = bool(math.isfinite(neff) and clad_n < neff < core_n)
        core_overlap = core_fraction >= min_core_fraction
        dominant_d_component = max(d_components, key=d_components.get)
        captured.update({
            "band": requested_band,
            "local_eigensolver_band_index": int(which_band),
            "frequency_per_um": frequency,
            "wavelength_nm": (1.0 / frequency) * 1000.0 if frequency > 0 else None,
            "k_reciprocal_x": k_magnitude,
            "effective_index": neff,
            "group_velocity_over_c": group_velocity,
            "group_index_estimate": group_index,
            "core_electric_energy_fraction_from_D": core_fraction,
            "displacement_field_energy_component_fractions": d_components,
            "magnetic_field_energy_component_fractions": h_components,
            "dominant_displacement_component": dominant_d_component,
            "guided_by_cladding_light_line": guided,
            "core_overlap_passes_threshold": core_overlap,
        })
        if capture_fields and guided and core_overlap:
            fields[f"E_band_{requested_band}"] = np.asarray(ms.get_efield(which_band))
            fields[f"H_band_{requested_band}"] = np.asarray(ms.get_hfield(which_band))

    try:
        solver.find_k(
            mp.NO_PARITY,
            frequency_target,
            band,
            band,
            mp.Vector3(1, 0, 0),
            find_k_tolerance,
            k_guess,
            k_min,
            k_max,
            collect_band,
        )
    except ValueError as exc:
        message = str(exc)
        if "bracket" in message.lower() or "root" in message.lower():
            return {
                "band": band,
                "status": "NO_ROOT_BRACKETED_IN_SEARCH_INTERVAL",
                "reason": message,
                "k_search_min": k_min,
                "k_search_max": k_max,
                "resolution_pixels_per_um": resolution,
                "supercell_y_um": super_y_um,
                "supercell_z_um": super_z_um,
            }, fields
        raise

    if not captured:
        return {
            "band": band,
            "status": "ROOT_RETURNED_WITHOUT_MODE_RECORD",
            "resolution_pixels_per_um": resolution,
            "supercell_y_um": super_y_um,
            "supercell_z_um": super_z_um,
        }, fields

    captured.update({
        "status": "ROOT_FOUND",
        "resolution_pixels_per_um": resolution,
        "supercell_y_um": super_y_um,
        "supercell_z_um": super_z_um,
        "core_guided_candidate": bool(
            captured["guided_by_cladding_light_line"]
            and captured["core_overlap_passes_threshold"]
        ),
        "possible_substrate_radiation_not_modelled": False,
    })
    return captured, fields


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
    core_n = float(wg["core_index_assumed"])
    clad_n = float(wg["cladding_index_assumed"])
    width_nm = float(wg["core_width_nm"])
    height_nm = float(wg["core_height_nm"])
    resolution = int(survey_settings["resolution_pixels_per_um"])
    super_y_um, super_z_um = [float(x) for x in survey_settings["transverse_supercell_um"]]
    bands = [int(x) for x in survey_settings["band_indices"]]
    min_core_fraction = float(settings["minimum_core_energy_fraction_for_guided_classification"])

    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    field_arrays: dict[str, np.ndarray] = {}
    for band in bands:
        result, fields = survey_one_band(
            wavelength_nm=wavelength_nm,
            core_n=core_n,
            clad_n=clad_n,
            width_nm=width_nm,
            height_nm=height_nm,
            super_y_um=super_y_um,
            super_z_um=super_z_um,
            resolution=resolution,
            band=band,
            solver_tolerance=float(settings["solver_tolerance"]),
            find_k_tolerance=float(settings["find_k_tolerance"]),
            min_core_fraction=min_core_fraction,
            capture_fields=True,
        )
        rows.append(result)
        field_arrays.update(fields)

    columns = []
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
        "solver": "MPB via PyMeep",
        "configuration": str(config_path),
        "configuration_sha256": config_sha,
        "data_status": cfg["data_status"],
        "geometry_status": wg["geometry_status"],
        "inputs": {
            "wavelength_nm": wavelength_nm,
            "core_width_nm": width_nm,
            "core_height_nm": height_nm,
            "core_index_assumed": core_n,
            "cladding_index_assumed": clad_n,
            "resolution_pixels_per_um": resolution,
            "transverse_supercell_um": [super_y_um, super_z_um],
            "band_indices_scanned": bands,
            "k_search_interval_derived_from_cladding_and_core_light_lines": True,
        },
        "bands_requested": len(rows),
        "roots_found": len(found),
        "core_guided_candidates": len(guided),
        "band_results": rows,
        "interpretation": "Per-band root survey on one provisional mesh/supercell. This identifies candidate branches but does not establish mesh convergence of higher-order modes or a complete device mode count.",
        "limitations": [
            "The cross-section is the legacy assumed 300 nm x 120 nm rectangular core.",
            "The background is homogeneous symmetric SiO2; substrate asymmetry, top-air cladding and sidewall angle are absent.",
            "Indices are constant, real, isotropic and lossless.",
            "Only target-frequency roots inside the configured k interval are recorded.",
            "Higher-order branches from this one-case survey require mesh/domain convergence before any design decision.",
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
             "effective_index": row.get("effective_index")}
            for row in rows
        ],
        "configuration_sha256": config_sha,
        "output_dir": str(out),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

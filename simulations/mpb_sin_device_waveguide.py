#!/usr/bin/env python3
"""Full-vector MPB model driven by a reviewed, device-specific cross-section.

Unlike mpb_sin_waveguide.py, this script refuses the legacy default geometry.
It requires a reviewed drawing, sourced material values at the configured
wavelength/temperature, a substrate/cladding stack, measured core dimensions,
and numerical-domain buffers. Missing values are never inferred.

MPB is lossless and nondispersive here: all supplied k_imag values must be zero.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import meep as mp
from meep import mpb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.validate_device_cross_section import load_validated_device_config  # noqa: E402

SHARED_CONFIG = ROOT / "config" / "design_assumptions.json"
DEFAULT_DEVICE_CONFIG = ROOT / "config" / "device_cross_section_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "mpb_device_waveguide"


def read_json(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def medium_for(material: dict[str, Any]) -> mp.Medium:
    # Validator has already required a real, lossless n at the operating point.
    return mp.Medium(index=float(material["n_real"]))


def build_device_case(cfg: dict[str, Any], buffer_scale: float,
                      resolution: int, band: int,
                      solver_tolerance: float, find_k_tolerance: float,
                      capture_fields: bool) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    geometry_cfg = cfg["geometry"]
    materials = cfg["materials"]
    core_cfg = geometry_cfg["core"]
    core_material = materials[core_cfg["material_key"]]
    top_material = materials[geometry_cfg["top_cladding_material_key"]]
    bottom_material = materials[geometry_cfg["bottom_cladding_material_key"]]
    substrate_material = materials[geometry_cfg["substrate_material_key"]]

    wavelength_nm = float(cfg["operating_point"]["wavelength_nm"])
    wavelength_um = wavelength_nm * 1e-3
    target_frequency = 1.0 / wavelength_um

    width_top_um = float(core_cfg["width_top_nm"]) * 1e-3
    width_bottom_um = float(core_cfg["width_bottom_nm"]) * 1e-3
    height_um = float(core_cfg["height_nm"]) * 1e-3
    bottom_cladding_um = float(geometry_cfg["bottom_cladding_thickness_nm"]) * 1e-3
    buffers = geometry_cfg["numerical_buffers_nm"]
    lateral_buffer_um = float(buffers["lateral_each_side"]) * 1e-3 * buffer_scale
    top_buffer_um = float(buffers["top_cladding"]) * 1e-3 * buffer_scale
    substrate_buffer_um = float(buffers["substrate_below"]) * 1e-3 * buffer_scale

    core_bottom_z = -0.5 * height_um
    core_top_z = 0.5 * height_um
    substrate_top_z = core_bottom_z - bottom_cladding_um
    domain_bottom_z = substrate_top_z - substrate_buffer_um
    domain_top_z = core_top_z + top_buffer_um
    z_center = 0.5 * (domain_bottom_z + domain_top_z)
    domain_z_um = domain_top_z - domain_bottom_z
    domain_y_um = max(width_top_um, width_bottom_um) + 2.0 * lateral_buffer_um

    substrate = mp.Block(
        size=mp.Vector3(mp.inf, mp.inf, substrate_buffer_um),
        center=mp.Vector3(0, 0, 0.5 * (domain_bottom_z + substrate_top_z) - z_center),
        material=medium_for(substrate_material),
    )
    geometry = [substrate]

    core_object = None
    if bottom_cladding_um > 0:
        bottom_cladding = mp.Block(
            size=mp.Vector3(mp.inf, mp.inf, bottom_cladding_um),
            center=mp.Vector3(0, 0, 0.5 * (substrate_top_z + core_bottom_z) - z_center),
            material=medium_for(bottom_material),
        )
        geometry.append(bottom_cladding)

    # Polygon vertices are in the y-z plane; the prism is extruded along
    # propagation x. The separate top/bottom widths encode the drawn sidewall.
    vertices = [
        mp.Vector3(0, -0.5 * width_bottom_um, core_bottom_z),
        mp.Vector3(0, 0.5 * width_bottom_um, core_bottom_z),
        mp.Vector3(0, 0.5 * width_top_um, core_top_z),
        mp.Vector3(0, -0.5 * width_top_um, core_top_z),
    ]
    core_object = mp.Prism(
        vertices=vertices,
        height=mp.inf,
        axis=mp.Vector3(1, 0, 0),
        center=mp.Vector3(0, 0, -z_center),
        material=medium_for(core_material),
    )
    geometry.append(core_object)

    lattice = mp.Lattice(size=mp.Vector3(0, domain_y_um, domain_z_um))
    cladding_light_line_index = max(
        float(top_material["n_real"]),
        float(bottom_material["n_real"]),
    )
    core_index = float(core_material["n_real"])
    substrate_index = float(substrate_material["n_real"])
    k_guess = 0.5 * (core_index + cladding_light_line_index) * target_frequency
    k_min = cladding_light_line_index * target_frequency * 0.995
    k_max = core_index * target_frequency * 1.005

    solver = mpb.ModeSolver(
        geometry_lattice=lattice,
        geometry=geometry,
        default_material=medium_for(top_material),
        k_points=[],
        num_bands=band,
        resolution=resolution,
        tolerance=solver_tolerance,
        deterministic=True,
        dimensions=3,
    )

    captured: dict[str, Any] = {}
    field_arrays: dict[str, np.ndarray] = {}

    def collect_band(ms, which_band: int) -> None:
        current_k = getattr(ms, "current_k", None)
        if current_k is None:
            current_k = getattr(mpb, "current_k", None)
        if current_k is None:
            raise RuntimeError("MPB did not expose current_k during the per-band callback.")
        k_magnitude = math.sqrt(
            float(current_k.x) ** 2 + float(current_k.y) ** 2 + float(current_k.z) ** 2
        )
        frequency = float(ms.freqs[which_band - 1])
        neff = k_magnitude / frequency if frequency > 0 else float("nan")

        # compute_field_energy() is applied separately to D and H. Its component
        # fractions therefore describe displacement-field and magnetic-field
        # energy components, not raw E-field amplitude fractions.
        ms.get_dfield(which_band)
        d_energy = ms.compute_field_energy()
        d_components = {
            "x": float(d_energy[1] + d_energy[2]),
            "y": float(d_energy[3] + d_energy[4]),
            "z": float(d_energy[5] + d_energy[6]),
        }
        core_energy_fraction = float(ms.compute_energy_in_objects([core_object]))

        ms.get_hfield(which_band)
        h_energy = ms.compute_field_energy()
        h_components = {
            "x": float(h_energy[1] + h_energy[2]),
            "y": float(h_energy[3] + h_energy[4]),
            "z": float(h_energy[5] + h_energy[6]),
        }

        try:
            group_velocity = float(
                ms.compute_one_group_velocity_component(mp.Vector3(1, 0, 0), which_band)
            )
            group_index = 1.0 / group_velocity if abs(group_velocity) > 1e-12 else None
        except Exception:
            group_velocity = None
            group_index = None

        guided_by_claddings = bool(
            math.isfinite(neff) and cladding_light_line_index < neff < core_index
        )
        core_threshold = float(cfg["numerical_settings"]["minimum_core_energy_fraction"])
        core_overlap = core_energy_fraction >= core_threshold
        captured.update({
            "band": int(which_band),
            "k_reciprocal_x": k_magnitude,
            "frequency_per_um": frequency,
            "wavelength_nm": (1.0 / frequency) * 1000.0 if frequency > 0 else None,
            "effective_index": neff,
            "group_velocity_over_c": group_velocity,
            "group_index_estimate": group_index,
            "core_electric_energy_fraction_from_D": core_energy_fraction,
            "displacement_field_energy_component_fractions": d_components,
            "magnetic_field_energy_component_fractions": h_components,
            "guided_by_top_bottom_cladding_light_lines": guided_by_claddings,
            "core_overlap_passes_threshold": core_overlap,
            "substrate_radiation_channel_possible": bool(
                math.isfinite(neff) and neff <= substrate_index
            ),
        })

        if capture_fields and guided_by_claddings and core_overlap:
            field_arrays[f"E_band_{which_band}"] = np.asarray(ms.get_efield(which_band))
            field_arrays[f"H_band_{which_band}"] = np.asarray(ms.get_hfield(which_band))

    try:
        roots = solver.find_k(
            mp.NO_PARITY,
            target_frequency,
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
        # An individual band that does not cross the target frequency within
        # the requested search interval is a survey outcome, not a global crash.
        message = str(exc)
        if "bracket" in message.lower() or "root" in message.lower():
            return {
                "status": "NO_ROOT_BRACKETED_IN_SEARCH_INTERVAL",
                "band": band,
                "search_k_min": k_min,
                "search_k_max": k_max,
                "reason": message,
                "domain_y_um": domain_y_um,
                "domain_z_um": domain_z_um,
                "resolution_pixels_per_um": resolution,
                "buffer_scale_factor": buffer_scale,
            }, field_arrays
        raise

    if not captured:
        roots_list = []
        if roots is not None:
            for value in roots:
                try:
                    root = float(value)
                except (TypeError, ValueError):
                    continue
                if math.isfinite(root) and root > 0:
                    roots_list.append(root)
        return {
            "status": "ROOT_RETURNED_WITHOUT_FIELD_CALLBACK",
            "band": band,
            "returned_k_roots": roots_list,
            "domain_y_um": domain_y_um,
            "domain_z_um": domain_z_um,
            "resolution_pixels_per_um": resolution,
            "buffer_scale_factor": buffer_scale,
        }, field_arrays

    record = dict(captured)
    record.update({
        "status": "ROOT_FOUND",
        "search_k_min": k_min,
        "search_k_max": k_max,
        "domain_y_um": domain_y_um,
        "domain_z_um": domain_z_um,
        "resolution_pixels_per_um": resolution,
        "buffer_scale_factor": buffer_scale,
    })
    return record, field_arrays


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"Cannot write empty MPB result table: {path}")
    fields = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shared-config", type=Path, default=SHARED_CONFIG)
    parser.add_argument("--device-config", type=Path, default=DEFAULT_DEVICE_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    shared, shared_sha = read_json(args.shared_config.resolve())
    device, device_sha = load_validated_device_config(args.device_config.resolve(), shared)
    settings = device["numerical_settings"]
    geometry = device["geometry"]
    materials = device["materials"]
    derived = device["_derived"]
    wavelength_nm = float(device["operating_point"]["wavelength_nm"])

    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    all_rows: list[dict[str, Any]] = []
    field_arrays: dict[str, np.ndarray] = {}
    run_records: list[dict[str, Any]] = []
    highest_resolution = max(int(x) for x in settings["resolution_pixels_per_um"])
    largest_buffer = max(float(x) for x in settings["buffer_scale_factors"])
    target_band_ids = [int(x) for x in settings["band_indices_to_scan"]]

    for buffer_scale in settings["buffer_scale_factors"]:
        for resolution in settings["resolution_pixels_per_um"]:
            capture = (
                int(resolution) == highest_resolution
                and float(buffer_scale) == largest_buffer
            )
            run_id = f"res{int(resolution)}_buffer{float(buffer_scale):g}"
            modes_this_run = []
            statuses_this_run = []
            for band in target_band_ids:
                result, fields = build_device_case(
                    cfg=device,
                    buffer_scale=float(buffer_scale),
                    resolution=int(resolution),
                    band=int(band),
                    solver_tolerance=float(settings["solver_tolerance"]),
                    find_k_tolerance=float(settings["find_k_tolerance"]),
                    capture_fields=capture,
                )
                result = {"run_id": run_id, **result}
                statuses_this_run.append(result)
                if result.get("status") == "ROOT_FOUND":
                    all_rows.append(result)
                    if result.get("guided_by_top_bottom_cladding_light_lines") and result.get("core_overlap_passes_threshold"):
                        modes_this_run.append(result)
                if fields:
                    field_arrays.update(fields)
            for status_row in statuses_this_run:
                if status_row.get("status") != "ROOT_FOUND":
                    all_rows.append(status_row)
            run_records.append({
                "run_id": run_id,
                "resolution_pixels_per_um": int(resolution),
                "buffer_scale_factor": float(buffer_scale),
                "candidate_count": len(modes_this_run),
                "modes": modes_this_run,
                "band_statuses": [
                    {"band": row["band"], "status": row["status"]}
                    for row in statuses_this_run
                ],
            })

    if not all_rows:
        raise RuntimeError("MPB device solve produced no band records.")

    write_csv(out / "device_waveguide_band_scan.csv", all_rows)
    if field_arrays:
        np.savez_compressed(out / "device_waveguide_EH_fields.npz", **field_arrays)
        selected_bands = sorted({
            int(name.split("_")[-1])
            for name in field_arrays if name.startswith("E_band_")
        })
        for field_prefix, label in (("E", "Electric field E"), ("H", "Magnetic field H")):
            if not selected_bands:
                continue
            fig, axes = plt.subplots(
                len(selected_bands), 3,
                figsize=(12, max(3.6, 3.2 * len(selected_bands))),
                squeeze=False,
            )
            for row_index, band in enumerate(selected_bands):
                values = field_arrays[f"{field_prefix}_band_{band}"]
                values = np.squeeze(values)
                for component_index, component in enumerate(("x", "y", "z")):
                    axis = axes[row_index][component_index]
                    if values.ndim == 3 and values.shape[-1] == 3:
                        image = axis.imshow(
                            np.abs(values[:, :, component_index]).T,
                            origin="lower",
                            aspect="auto",
                        )
                        fig.colorbar(image, ax=axis, shrink=0.78)
                    axis.set_title(f"{label}: band {band}, component {component}")
                    axis.set_xlabel("transverse grid index")
                    axis.set_ylabel("vertical grid index")
            fig.tight_layout()
            fig.savefig(out / f"device_waveguide_{field_prefix}_fields.png", dpi=180)
            plt.close(fig)

    # Compare each same-index branch between the final two resolutions at the
    # largest domain, and between the two largest domains at the finest mesh.
    def mode_index(run_id: str, band: int):
        run = next((item for item in run_records if item["run_id"] == run_id), None)
        if not run:
            return None
        mode = next((item for item in run["modes"] if int(item["band"]) == band), None)
        return float(mode["effective_index"]) if mode else None

    scales = sorted(float(x) for x in settings["buffer_scale_factors"])
    resolutions = sorted(int(x) for x in settings["resolution_pixels_per_um"])
    convergence_by_band = {}
    for band in target_band_ids:
        mesh_delta = None
        if len(resolutions) >= 2 and scales:
            previous_id = f"res{resolutions[-2]}_buffer{scales[-1]:g}"
            latest_id = f"res{resolutions[-1]}_buffer{scales[-1]:g}"
            previous = mode_index(previous_id, band)
            latest = mode_index(latest_id, band)
            if previous is not None and latest not in (None, 0):
                mesh_delta = abs(previous - latest) / abs(latest)
        domain_delta = None
        if len(scales) >= 2 and resolutions:
            small_id = f"res{resolutions[-1]}_buffer{scales[-2]:g}"
            large_id = f"res{resolutions[-1]}_buffer{scales[-1]:g}"
            small = mode_index(small_id, band)
            large = mode_index(large_id, band)
            if small is not None and large not in (None, 0):
                domain_delta = abs(small - large) / abs(large)
        tolerance = float(settings["relative_neff_convergence_tolerance"])
        convergence_by_band[str(band)] = {
            "mesh_relative_change": mesh_delta,
            "domain_relative_change": domain_delta,
            "mesh_within_tolerance": mesh_delta is not None and mesh_delta <= tolerance,
            "domain_within_tolerance": domain_delta is not None and domain_delta <= tolerance,
        }

    core = geometry["core"]
    materials_map = {
        "core": materials[core["material_key"]],
        "top_cladding": materials[geometry["top_cladding_material_key"]],
        "bottom_cladding": materials[geometry["bottom_cladding_material_key"]],
        "substrate": materials[geometry["substrate_material_key"]],
    }
    summary = {
        "status": "DEVICE_SPECIFIC_FULL_VECTOR_MODE_SURVEY_COMPLETED",
        "shared_configuration": str(args.shared_config.resolve()),
        "shared_configuration_sha256": shared_sha,
        "device_configuration": str(args.device_config.resolve()),
        "device_configuration_sha256": device_sha,
        "device_id": device["device_id"],
        "source_drawing": device["source_drawing"],
        "review": device["review"],
        "operating_point": device["operating_point"],
        "materials": materials_map,
        "geometry": geometry,
        "derived": {
            "sidewall_angle_from_vertical_deg": derived["sidewall_angle_from_vertical_deg"],
            "max_core_width_nm": derived["max_core_width_nm"],
            "minimum_cladding_index": derived["minimum_cladding_index"],
        },
        "runs": run_records,
        "convergence_by_band": convergence_by_band,
        "numerical_model_limitations": [
            "MPB is fully vectorial but uses real, wavelength-independent, lossless isotropic refractive indices in this workflow.",
            "Nonzero k_imag is rejected; absorption, scattering loss and leaky-mode decay are not computed.",
            "The substrate is a finite computational buffer terminated by the periodic supercell boundary. Domain-buffer convergence is checked, but an open-boundary substrate-radiation loss is not solved.",
            "The core cross-section is represented by a trapezoidal prism defined by top and bottom widths; other nonvertical interfaces or multilayer sidewall profiles are not represented.",
            "Only the configured band indices are scanned. Bands that do not cross the target frequency within the k search interval are recorded as not bracketed.",
            "This model is not a bend, taper, coupler, cavity, full-chip, fabrication-tolerance or process-DRC simulation.",
        ],
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "meep": getattr(mp, "__version__", "unknown"),
        },
        "not_physical_validation": True,
    }
    (out / "device_waveguide_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    (out / "run_manifest.json").write_text(json.dumps({
        "script": "simulations/mpb_sin_device_waveguide.py",
        "shared_configuration_sha256": shared_sha,
        "device_configuration_sha256": device_sha,
        "outputs": sorted(path.name for path in out.iterdir()),
        "runtime": summary["runtime"],
        "not_physical_validation": True,
    }, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": summary["status"],
        "device_id": summary["device_id"],
        "band_statuses_by_run": {
            run["run_id"]: run["band_statuses"] for run in run_records
        },
        "convergence_by_band": convergence_by_band,
        "shared_configuration_sha256": shared_sha,
        "device_configuration_sha256": device_sha,
        "output_dir": str(out),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

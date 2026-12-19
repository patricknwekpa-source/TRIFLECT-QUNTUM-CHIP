#!/usr/bin/env python3
"""Fail-closed validation for a reviewed, dimensioned physical SiN cross-section.

The template is intentionally incomplete. This validator never fills missing
values, imports literature constants, or upgrades an assumption into a measured
value. MPB validation also requires lossless n+ik inputs because MPB does not
model dissipative complex refractive indices in this workflow.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
import math
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEMPLATE = ROOT / "config" / "device_cross_section_template.json"


class DeviceConfigError(ValueError):
    """Raised when device geometry/material provenance is incomplete."""


def load_validated_device_config(path: Path, shared_config: dict[str, Any]) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    cfg = json.loads(raw.decode("utf-8"))
    sha256 = hashlib.sha256(raw).hexdigest()

    def require(condition: bool, message: str) -> None:
        if not condition:
            raise DeviceConfigError(message)

    require(cfg.get("schema_version") == "TRIFLECT_DEVICE_CROSS_SECTION_V1",
            "Unsupported or missing device cross-section schema_version.")
    require(cfg.get("status") == "REVIEWED_PHYSICAL_INPUT",
            "status must be REVIEWED_PHYSICAL_INPUT; template/assumption inputs cannot drive a device-specific solve.")
    require(bool(cfg.get("device_id")), "device_id is required.")
    drawing = cfg.get("source_drawing") or {}
    require(bool(drawing.get("drawing_id")), "source_drawing.drawing_id is required.")
    require(bool(drawing.get("revision")), "source_drawing.revision is required.")
    require(bool(re.fullmatch(r"[0-9a-fA-F]{64}", str(drawing.get("sha256", "")))),
            "source_drawing.sha256 must be a 64-character SHA-256 checksum.")
    review = cfg.get("review") or {}
    require(review.get("status") == "REVIEWED", "review.status must be REVIEWED.")
    require(bool(review.get("reviewer_role")), "review.reviewer_role is required.")
    require(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(review.get("review_date", "")))),
            "review.review_date must use YYYY-MM-DD.")
    try:
        date.fromisoformat(str(review["review_date"]))
    except ValueError as exc:
        raise DeviceConfigError("review.review_date is not a valid calendar date.") from exc

    operating = cfg.get("operating_point") or {}
    wavelength = operating.get("wavelength_nm")
    temperature = operating.get("temperature_K")
    require(isinstance(wavelength, (int, float)) and math.isfinite(float(wavelength)) and float(wavelength) > 0,
            "operating_point.wavelength_nm must be a positive number.")
    require(abs(float(wavelength) - float(shared_config["wavelength_nm"])) <= 1e-9,
            "Device wavelength must match config/design_assumptions.json; update the shared config intentionally if the target changes.")
    temp_range = shared_config.get("temperature_K_range", [])
    require(isinstance(temperature, (int, float)) and math.isfinite(float(temperature)),
            "operating_point.temperature_K must be a finite number.")
    require(len(temp_range) == 2 and float(temp_range[0]) <= float(temperature) <= float(temp_range[1]),
            "Device temperature must be inside the shared configured temperature range.")

    materials = cfg.get("materials") or {}
    geometry = cfg.get("geometry") or {}
    core = geometry.get("core") or {}
    material_keys = {
        "core": core.get("material_key"),
        "top_cladding": geometry.get("top_cladding_material_key"),
        "bottom_cladding": geometry.get("bottom_cladding_material_key"),
        "substrate": geometry.get("substrate_material_key"),
    }
    required_material_fields = [
        "name", "n_real", "k_imag", "uncertainty_n",
        "data_wavelength_nm", "data_temperature_K", "source",
    ]
    for role, material_key in material_keys.items():
        require(isinstance(material_key, str) and material_key in materials,
                f"Geometry material mapping for {role} must reference an entry in materials.")
        material = materials[material_key]
        for field in required_material_fields:
            require(material.get(field) not in (None, "", []),
                    f"materials.{material_key}.{field} is required.")
        n_real = float(material["n_real"])
        k_imag = float(material["k_imag"])
        uncertainty_n = float(material["uncertainty_n"])
        require(math.isfinite(n_real) and n_real >= 1.0,
                f"materials.{material_key}.n_real must be finite and >= 1.")
        require(math.isfinite(k_imag) and abs(k_imag) <= 1e-12,
                f"materials.{material_key}.k_imag must be zero for this MPB workflow; nonzero absorption requires a different solver/model.")
        require(math.isfinite(uncertainty_n) and uncertainty_n >= 0,
                f"materials.{material_key}.uncertainty_n must be finite and nonnegative.")
        require(abs(float(material["data_wavelength_nm"]) - float(wavelength)) <= 1e-6,
                f"materials.{material_key} data wavelength must match the operating wavelength.")
        require(abs(float(material["data_temperature_K"]) - float(temperature)) <= 1e-6,
                f"materials.{material_key} data temperature must match the operating temperature.")
        source = str(material["source"]).strip()
        require(source.startswith("https://") or source.startswith("http://")
                or source.lower().startswith("doi:")
                or source.lower().startswith("measurement:"),
                f"materials.{material_key}.source must be a DOI, URL or traceable measurement: identifier.")

    width_top = float(core.get("width_top_nm"))
    width_bottom = float(core.get("width_bottom_nm"))
    height = float(core.get("height_nm"))
    require(all(math.isfinite(x) and x > 0 for x in (width_top, width_bottom, height)),
            "Core top width, bottom width and height must be positive finite dimensions.")
    bottom_cladding = geometry.get("bottom_cladding_thickness_nm")
    require(isinstance(bottom_cladding, (int, float)) and math.isfinite(float(bottom_cladding))
            and float(bottom_cladding) >= 0,
            "geometry.bottom_cladding_thickness_nm must be a nonnegative finite dimension.")
    buffers = geometry.get("numerical_buffers_nm") or {}
    for key in ("lateral_each_side", "top_cladding", "substrate_below"):
        value = buffers.get(key)
        require(isinstance(value, (int, float)) and math.isfinite(float(value)) and float(value) > 0,
                f"geometry.numerical_buffers_nm.{key} must be a positive finite distance.")

    numerical = cfg.get("numerical_settings") or {}
    resolutions = numerical.get("resolution_pixels_per_um")
    scales = numerical.get("buffer_scale_factors")
    bands = numerical.get("band_indices_to_scan")
    require(isinstance(resolutions, list) and len(resolutions) >= 2
            and all(isinstance(x, int) and x >= 20 for x in resolutions),
            "At least two MPB mesh resolutions (integer pixels/um >= 20) are required.")
    require(isinstance(scales, list) and len(scales) >= 2
            and all(isinstance(x, (int, float)) and float(x) >= 1.0 for x in scales)
            and len(set(float(x) for x in scales)) == len(scales)
            and sorted(float(x) for x in scales) == [float(x) for x in scales],
            "At least two unique, ordered buffer_scale_factors >= 1 are required for domain convergence.")
    require(isinstance(bands, list) and bands and all(isinstance(x, int) and x >= 1 for x in bands)
            and sorted(set(bands)) == bands,
            "band_indices_to_scan must be a sorted list of unique positive band indices.")
    for field in ("solver_tolerance", "find_k_tolerance", "minimum_core_energy_fraction",
                  "relative_neff_convergence_tolerance"):
        value = numerical.get(field)
        require(isinstance(value, (int, float)) and math.isfinite(float(value)) and float(value) > 0,
                f"numerical_settings.{field} must be positive and finite.")
    require(float(numerical["minimum_core_energy_fraction"]) <= 1.0,
            "minimum_core_energy_fraction must be <= 1.")
    require(float(numerical["relative_neff_convergence_tolerance"]) < 0.1,
            "relative_neff_convergence_tolerance must be < 0.1.")

    cfg["_derived"] = {
        "configuration_sha256": sha256,
        "sidewall_angle_from_vertical_deg": math.degrees(
            math.atan(abs(width_bottom - width_top) / (2.0 * height))
        ),
        "max_core_width_nm": max(width_top, width_bottom),
        "minimum_cladding_index": max(
            float(materials[material_keys["top_cladding"]]["n_real"]),
            float(materials[material_keys["bottom_cladding"]]["n_real"]),
        ),
    }
    require(float(materials[material_keys["core"]]["n_real"]) >
            cfg["_derived"]["minimum_cladding_index"],
            "Core index must exceed the top and bottom cladding indices for this bound-mode search.")
    return cfg, sha256


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--shared-config", type=Path, default=ROOT / "config" / "design_assumptions.json")
    parser.add_argument("--expect-blocked", action="store_true",
                        help="test that an intentionally incomplete template is rejected.")
    args = parser.parse_args()
    shared = json.loads(args.shared_config.read_text(encoding="utf-8"))
    try:
        cfg, sha = load_validated_device_config(args.config, shared)
    except (DeviceConfigError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_TEMPLATE_GATE",
                "input": str(args.config),
                "reason": str(exc),
                "note": "No dimensions or material constants were invented or inserted.",
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_OR_UNREVIEWED_DEVICE_INPUT",
            "input": str(args.config),
            "reason": str(exc),
        }, indent=2))
        return 2

    if args.expect_blocked:
        raise SystemExit("Expected this template to be blocked, but it passed validation.")
    print(json.dumps({
        "status": "PASS_REVIEWED_DEVICE_CROSS_SECTION_INPUT",
        "device_id": cfg["device_id"],
        "configuration_sha256": sha,
        "wavelength_nm": cfg["operating_point"]["wavelength_nm"],
        "temperature_K": cfg["operating_point"]["temperature_K"],
        "core_width_top_nm": cfg["geometry"]["core"]["width_top_nm"],
        "core_width_bottom_nm": cfg["geometry"]["core"]["width_bottom_nm"],
        "core_height_nm": cfg["geometry"]["core"]["height_nm"],
        "sidewall_angle_from_vertical_deg": cfg["_derived"]["sidewall_angle_from_vertical_deg"],
        "numerical_settings": cfg["numerical_settings"],
        "interpretation": "Input validation only; it is not an optical simulation or fabrication sign-off.",
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

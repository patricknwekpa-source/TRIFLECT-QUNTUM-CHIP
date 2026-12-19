#!/usr/bin/env python3
"""Validate the higher-order MPB per-band survey output and its provenance."""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "design_assumptions.json"
SUMMARY = ROOT / "results" / "mpb_higher_order_survey" / "mpb_higher_order_summary.json"
TABLE = ROOT / "results" / "mpb_higher_order_survey" / "mpb_higher_order_band_scan.csv"


def main() -> int:
    import csv

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    expected_hash = hashlib.sha256(CONFIG.read_bytes()).hexdigest()
    expected_bands = config["simulation_settings"]["mpb_full_vector_waveguide"][
        "higher_order_band_survey"
    ]["band_indices"]

    assert summary["configuration_sha256"] == expected_hash
    assert summary["status"] == "HIGHER_ORDER_BAND_SURVEY_COMPLETED"
    assert summary["not_physical_validation"] is True
    assert summary["geometry_status"] == "LEGACY_V6_ASSUMED_NOT_MEASURED"
    assert summary["bands_requested"] == len(expected_bands)
    assert len(summary["band_results"]) == len(expected_bands)
    target_frequency = float(cfg["wavelength_nm"]) ** -1 * 1000.0
    # frequency is in 1/um while the shared wavelength is in nm.
    target_frequency = 1000.0 / float(cfg["wavelength_nm"])


    rows = list(csv.DictReader(TABLE.open("r", newline="", encoding="utf-8")))
    assert len(rows) == len(expected_bands)
    assert [int(row["band"]) for row in rows] == expected_bands

    found = [row for row in summary["band_results"] if row["status"] == "ROOT_FOUND"]
    assert len(found) >= 2, "The known fundamental branches must remain bracketed."
    assert all(row["band"] in expected_bands for row in summary["band_results"])
    for row in found:
        assert abs(float(row["frequency_per_um"]) - target_frequency) / target_frequency < 2e-5
        assert abs(float(row["wavelength_nm"]) - float(cfg["wavelength_nm"])) < 0.02
        assert float(row["relative_frequency_residual"]) < 2e-5

    for row in found:
        neff = float(row["effective_index"])
        core_fraction = float(row["core_electric_energy_fraction_from_D"])
        assert math.isfinite(neff)
        assert 0.0 <= core_fraction <= 1.0
        d_sum = sum(row["displacement_field_energy_component_fractions"].values())
        h_sum = sum(row["magnetic_field_energy_component_fractions"].values())
        assert abs(d_sum - 1.0) < 1e-5
        assert abs(h_sum - 1.0) < 1e-5
        if row["core_guided_candidate"]:
            assert row["guided_by_cladding_light_line"] is True
            assert row["core_overlap_passes_threshold"] is True

    allowed_statuses = {
        "ROOT_FOUND",
        "NO_BRACKET_FOUND_IN_SAMPLED_K_RANGE",
        "ROOT_RETURNED_WITHOUT_MODE_RECORD",
    }
    assert all(row["status"] in allowed_statuses for row in summary["band_results"])

    print("MPB higher-order per-band survey output passed.")
    print(f"Bands requested: {len(expected_bands)}")
    print(f"Roots found: {summary['roots_found']}")
    print(f"Core-guided candidates: {summary['core_guided_candidates']}")
    print("Bands without a sampled sign change are reported individually.")
    print("Every accepted root is checked against the target optical frequency.")
    print("The geometry remains a legacy assumption, not a confirmed device cross-section.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

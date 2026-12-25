#!/usr/bin/env python3
"""Synthetic unit tests for uncertainty-aware single-node measurement diagnostics."""
from __future__ import annotations

import copy
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.analyze_single_node_measurements import (
    MeasurementAnalysisError,
    _check_handoff_spectroscopy_binding,
    sha256_file,
    analyse_complex_reflection,
    fit_cavity_sweep,
    fit_snv_spectrum,
    _plot_cavity,
    _plot_contrast,
    _plot_reflection,
    _plot_spectrum,
    _write_metrics_csv,
)


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / "snv_spectroscopy.csv"
        source.write_text("frequency_offset_MHz,signal_counts,signal_std_counts\n0,1,0.1\n", encoding="utf-8")
        source_hash = sha256_file(source)
        (root / "other.csv").write_text("not the analyzed source", encoding="utf-8")
        handoff_report = {
            "status": "PASS_HANDOFF_FOR_INDEPENDENT_REVIEW",
            "sample_custody": {"sample_id": "SYNTHETIC-SAMPLE-01"},
            "datasets": {"snv_spectroscopy": {
                "dataset_id": "SYNTHETIC-SNV-01",
                "source_path": "snv_spectroscopy.csv",
                "source_sha256": source_hash,
            }},
        }
        binding_args = {
            "root": root, "sample_id": "SYNTHETIC-SAMPLE-01",
            "dataset_id": "SYNTHETIC-SNV-01", "source_path": "snv_spectroscopy.csv",
            "source_sha256": source_hash,
        }
        _check_handoff_spectroscopy_binding(handoff_report, **binding_args)
        for mutate in (
            lambda report: report["sample_custody"].update(sample_id="OTHER-SAMPLE"),
            lambda report: report["datasets"]["snv_spectroscopy"].update(dataset_id="OTHER-DATASET"),
            lambda report: report["datasets"]["snv_spectroscopy"].update(source_sha256="0" * 64),
            lambda report: report["datasets"]["snv_spectroscopy"].update(source_path="other.csv"),
            lambda report: report.update(status="BLOCKED"),
        ):
            invalid = copy.deepcopy(handoff_report)
            mutate(invalid)
            try:
                _check_handoff_spectroscopy_binding(invalid, **binding_args)
            except MeasurementAnalysisError:
                pass
            else:
                raise AssertionError("Mismatched or blocked handoff binding must be rejected.")

    x = np.linspace(-30.0, 30.0, 61)
    centre, width, amplitude, baseline = 2.5, 11.0, 120.0, 400.0
    y = baseline + amplitude / (1.0 + 4.0 * ((x - centre) / width) ** 2)
    spectrum_rows = [
        {"frequency_offset_MHz": float(xx), "signal_counts": float(yy), "signal_std_counts": 1.5}
        for xx, yy in zip(x, y)
    ]
    spectrum = fit_snv_spectrum(spectrum_rows, monte_carlo_samples=2000, random_seed=51)
    assert abs(spectrum["fit_parameters"]["line_centre_offset_MHz"] - centre) < 0.05
    assert abs(spectrum["fit_parameters"]["linewidth_FWHM_MHz"] - width) < 0.1
    assert spectrum["monte_carlo"]["accepted_draws"] > 1000
    assert spectrum["parameter_standard_uncertainties"]["linewidth_FWHM_MHz"] > 0

    cavity_rows = [
        {"displacement_nm": float(d), "cavity_resonance_Hz": float(619e12 + 1.75e6 * d),
         "frequency_std_Hz": 1.0e4}
        for d in (-2, -1, 0, 1, 2, 3)
    ]
    cavity = fit_cavity_sweep(cavity_rows)
    assert math.isclose(cavity["frequency_shift_slope_Hz_per_nm"], 1.75e6, rel_tol=1e-8)
    assert cavity["frequency_shift_slope_standard_uncertainty_Hz_per_nm"] > 0
    assert len(cavity["parameter_covariance_intercept_slope"]) == 2

    reflection_rows = []
    for displacement in (-1.0, 0.0, 1.0):
        for spin, value in (("spin_0", 0.8 + 0.1j), ("spin_1", 0.2 - 0.1j)):
            reflection_rows.append({
                "displacement_nm": displacement, "probe_frequency_Hz": 619e12,
                "cavity_resonance_Hz": 619e12 - displacement * 1.0e6,
                "spin_state": spin, "reflection_real": value.real,
                "reflection_imag": value.imag, "amplitude_std": 0.01,
            })
    contrast = analyse_complex_reflection(reflection_rows, monte_carlo_samples=2000, random_seed=51)
    assert contrast["paired_spin_points"] == 3
    assert all(abs(p["complex_contrast_magnitude"] - math.sqrt(0.6**2 + 0.2**2)) < 1e-12
               for p in contrast["paired_points"])
    assert all(p["contrast_magnitude_95_percent_interval"][0] < p["complex_contrast_magnitude"]
               < p["contrast_magnitude_95_percent_interval"][1] for p in contrast["paired_points"])

    with tempfile.TemporaryDirectory() as directory:
        out = Path(directory)
        _plot_spectrum(spectrum, out / "spectrum.svg")
        _plot_cavity(cavity, out / "cavity.svg")
        predicted = []
        for row in reflection_rows:
            predicted.append({
                "displacement_nm": row["displacement_nm"],
                "probe_minus_cavity_detuning_Hz": row["probe_frequency_Hz"] - row["cavity_resonance_Hz"],
                "spin_state": row["spin_state"],
                "predicted_reflection_real_imag": [row["reflection_real"], row["reflection_imag"]],
            })
        fake_validation = {"measured_mechanism": {"spin_resolved_reflection": {
            "predicted_and_measured_reflection_rows": predicted
        }}}
        _plot_reflection(reflection_rows, fake_validation, out / "reflection.svg")
        _plot_contrast(contrast, out / "contrast.svg")
        report = {
            "snv_spectroscopy": spectrum,
            "cavity_resonance": cavity,
        }
        _write_metrics_csv(report, out / "metrics.csv")
        for name in ("spectrum.svg", "cavity.svg", "reflection.svg", "contrast.svg", "metrics.csv"):
            assert (out / name).is_file() and (out / name).stat().st_size > 100

    bad_spectrum = [dict(row, signal_std_counts=0.0) for row in spectrum_rows]
    try:
        fit_snv_spectrum(bad_spectrum, monte_carlo_samples=2000)
    except MeasurementAnalysisError:
        pass
    else:
        raise AssertionError("Zero spectral uncertainty must be rejected.")

    missing_branch = [row for row in reflection_rows if not (row["displacement_nm"] == 0.0 and row["spin_state"] == "spin_1")]
    try:
        analyse_complex_reflection(missing_branch, monte_carlo_samples=2000)
    except MeasurementAnalysisError:
        pass
    else:
        raise AssertionError("Unpaired spin-resolved reflection must be rejected.")

    print("PASS: sample-custody/calibration handoff must match the SnV sample, dataset ID, raw path and SHA-256.")
    print("PASS: blocked or mismatched handoff bindings are rejected.")
    print("PASS: SnV Lorentzian fit recovers synthetic centre and linewidth with covariance intervals.")
    print("PASS: cavity sensitivity fit returns weighted slope and full parameter covariance.")
    print("PASS: complex spin-branch contrast propagates quadrature uncertainty.")
    print("PASS: diagnostic SVG plots and derived-metrics CSV are generated.")
    print("PASS: zero uncertainties and missing spin pairs are rejected.")
    print("NOTE: all positive data are synthetic in-memory fixtures; no TRIFLECT measurement is asserted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

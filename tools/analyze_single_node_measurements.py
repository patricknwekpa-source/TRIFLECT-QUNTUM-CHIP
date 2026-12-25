#!/usr/bin/env python3
"""Create uncertainty-aware diagnostics from a fully linked TRIFLECT single-node package.

The tool is deliberately downstream of the physical-source linkage validator and
existing single-node evidence validator. It reads source files without modifying
them and never changes the physical-characterisation intake or authorises a solver.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DEFAULT_CONFIG = ROOT / "config" / "single_node_measurement_analysis_v0_1.json"
DEFAULT_LINKAGE = ROOT / "config" / "single_node_evidence_linkage_v0_1.json"
DEFAULT_HANDOFF = ROOT / "config" / "single_node_measurement_handoff_v0_1.json"
DEFAULT_OUTPUT = ROOT / "results" / "single_node_measurement_analysis"
SPECTRUM_COLUMNS = ("frequency_offset_MHz", "signal_counts", "signal_std_counts")


class MeasurementAnalysisError(ValueError):
    """Raised when linked measurement data cannot safely be analysed."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_json(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MeasurementAnalysisError(f"Could not read {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise MeasurementAnalysisError(f"{label} must contain a JSON object.")
    return value


def _safe_repo_path(root: Path, relative: Any, label: str) -> Path:
    if not isinstance(relative, str) or not relative.strip():
        raise MeasurementAnalysisError(f"{label} must be a non-empty repository-relative path.")
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts:
        raise MeasurementAnalysisError(f"{label} must remain inside the repository root.")
    target = (root / rel).resolve()
    if target != root.resolve() and root.resolve() not in target.parents:
        raise MeasurementAnalysisError(f"{label} escapes the repository root.")
    if not target.is_file():
        raise MeasurementAnalysisError(f"{label} file does not exist: {relative}")
    return target


def _check_handoff_spectroscopy_binding(
    handoff_report: dict[str, Any], *, root: Path, sample_id: str,
    dataset_id: str, source_path: str, source_sha256: str,
) -> None:
    """Require the handoff's SnV record to identify the exact analyzed raw file."""
    if handoff_report.get("status") != "PASS_HANDOFF_FOR_INDEPENDENT_REVIEW":
        raise MeasurementAnalysisError("Sample-custody/calibration handoff gate did not pass.")
    custody = handoff_report.get("sample_custody")
    if not isinstance(custody, dict) or custody.get("sample_id") != sample_id:
        raise MeasurementAnalysisError("Measurement handoff sample_id does not match the analysis sample.")
    datasets = handoff_report.get("datasets")
    if not isinstance(datasets, dict) or not isinstance(datasets.get("snv_spectroscopy"), dict):
        raise MeasurementAnalysisError("Measurement handoff is missing the SnV spectroscopy dataset record.")
    snv = datasets["snv_spectroscopy"]
    if snv.get("dataset_id") != dataset_id:
        raise MeasurementAnalysisError("Measurement handoff SnV dataset_id does not match the analysis dataset.")
    handoff_source = _safe_repo_path(root, snv.get("source_path"), "handoff SnV spectroscopy source_path")
    analysis_source = _safe_repo_path(root, source_path, "analysis SnV spectroscopy source_path")
    if handoff_source != analysis_source:
        raise MeasurementAnalysisError("Measurement handoff and analysis resolve to different SnV raw files.")
    handoff_hash = snv.get("source_sha256")
    if not isinstance(handoff_hash, str) or handoff_hash.lower() != source_sha256.lower():
        raise MeasurementAnalysisError("Measurement handoff SnV source SHA-256 does not match the analyzed raw file.")


def _read_numeric_csv(
    path: Path, required: tuple[str, ...], label: str, *, text_columns: tuple[str, ...] = ()
) -> list[dict[str, float | str]]:
    try:
        with path.open("r", newline="", encoding="utf-8-sig") as stream:
            reader = csv.DictReader(stream)
            fields = tuple(reader.fieldnames or ())
            missing = [column for column in required if column not in fields]
            if missing:
                raise MeasurementAnalysisError(f"{label} is missing columns: {', '.join(missing)}")
            rows: list[dict[str, float | str]] = []
            for line, source in enumerate(reader, start=2):
                row: dict[str, float | str] = {}
                for key in required:
                    if key in text_columns:
                        value = source.get(key, "")
                        if not isinstance(value, str) or not value.strip():
                            raise MeasurementAnalysisError(f"{label} line {line}: {key} must be non-empty text.")
                        row[key] = value.strip()
                        continue
                    try:
                        value = float(source[key])
                    except (TypeError, ValueError) as exc:
                        raise MeasurementAnalysisError(f"{label} line {line}: {key} must be numeric.") from exc
                    if not math.isfinite(value):
                        raise MeasurementAnalysisError(f"{label} line {line}: {key} must be finite.")
                    row[key] = value
                rows.append(row)
    except UnicodeDecodeError as exc:
        raise MeasurementAnalysisError(f"{label} must be UTF-8 encoded.") from exc
    if not rows:
        raise MeasurementAnalysisError(f"{label} contains no measurement rows.")
    return rows


def _lorentzian_linear_baseline(
    x: np.ndarray, baseline: float, slope: float, amplitude: float,
    centre: float, fwhm: float, x_mid: float,
) -> np.ndarray:
    return baseline + slope * (x - x_mid) + amplitude / (1.0 + 4.0 * ((x - centre) / fwhm) ** 2)


def fit_snv_spectrum(
    rows: list[dict[str, float | str]], *, monte_carlo_samples: int = 10000,
    random_seed: int = 20261225,
) -> dict[str, Any]:
    """Fit a Lorentzian line with a linear baseline using supplied point uncertainties."""
    x = np.asarray([float(row["frequency_offset_MHz"]) for row in rows], dtype=float)
    y = np.asarray([float(row["signal_counts"]) for row in rows], dtype=float)
    sigma = np.asarray([float(row["signal_std_counts"]) for row in rows], dtype=float)
    if np.any(sigma <= 0):
        raise MeasurementAnalysisError("SnV spectroscopy signal_std_counts must be strictly positive.")
    if len(x) < 9 or len(np.unique(x)) < 9:
        raise MeasurementAnalysisError("SnV spectroscopy requires at least nine distinct frequency samples.")
    span = float(np.max(x) - np.min(x))
    if span <= 0:
        raise MeasurementAnalysisError("SnV spectroscopy frequency sweep must have nonzero span.")
    x_mid = float(np.mean(x))
    baseline0 = float(np.median(y))
    peak_idx = int(np.argmax(np.abs(y - baseline0)))
    amplitude0 = float(y[peak_idx] - baseline0)
    if abs(amplitude0) < 1e-12:
        raise MeasurementAnalysisError("SnV spectroscopy signal has no resolvable line contrast.")
    p0 = [baseline0, 0.0, amplitude0, float(x[peak_idx]), span / 5.0]

    def model(frequency: np.ndarray, baseline: float, slope: float, amplitude: float,
              centre: float, fwhm: float) -> np.ndarray:
        return _lorentzian_linear_baseline(
            frequency, baseline, slope, amplitude, centre, fwhm, x_mid
        )

    try:
        parameters, covariance = curve_fit(
            model, x, y, p0=p0, sigma=sigma, absolute_sigma=True,
            bounds=([-np.inf, -np.inf, -np.inf, float(np.min(x)), 1e-9],
                    [np.inf, np.inf, np.inf, float(np.max(x)), span * 2.0]),
            maxfev=50000,
        )
    except (RuntimeError, ValueError, FloatingPointError) as exc:
        raise MeasurementAnalysisError(f"Weighted SnV Lorentzian fit failed: {exc}") from exc
    if covariance.shape != (5, 5) or not np.all(np.isfinite(covariance)):
        raise MeasurementAnalysisError("SnV fit covariance is singular or non-finite.")
    fitted = model(x, *parameters)
    residual = y - fitted
    dof = len(x) - len(parameters)
    if dof <= 0:
        raise MeasurementAnalysisError("SnV spectrum has insufficient degrees of freedom.")
    reduced_chi_square = float(np.sum((residual / sigma) ** 2) / dof)
    standard = np.sqrt(np.maximum(np.diag(covariance), 0.0))

    rng = np.random.default_rng(random_seed)
    try:
        draws = rng.multivariate_normal(parameters, covariance, size=monte_carlo_samples, check_valid="raise")
    except (ValueError, np.linalg.LinAlgError) as exc:
        raise MeasurementAnalysisError(f"Could not propagate SnV fit covariance: {exc}") from exc
    valid = draws[(draws[:, 4] > 0) & (draws[:, 3] >= np.min(x)) & (draws[:, 3] <= np.max(x))]
    if len(valid) < max(100, monte_carlo_samples // 2):
        raise MeasurementAnalysisError("Too few physically admissible SnV fit covariance draws.")
    centre_ci = np.quantile(valid[:, 3], [0.025, 0.975])
    width_ci = np.quantile(valid[:, 4], [0.025, 0.975])
    return {
        "model": "Lorentzian line with linear baseline; weighted nonlinear least squares",
        "frequency_offset_unit": "MHz",
        "signal_unit": "counts",
        "observation_count": int(len(x)),
        "fit_parameters": {
            "baseline_counts": float(parameters[0]),
            "baseline_slope_counts_per_MHz": float(parameters[1]),
            "line_contrast_counts": float(parameters[2]),
            "line_centre_offset_MHz": float(parameters[3]),
            "linewidth_FWHM_MHz": float(parameters[4]),
        },
        "parameter_standard_uncertainties": {
            "baseline_counts": float(standard[0]),
            "baseline_slope_counts_per_MHz": float(standard[1]),
            "line_contrast_counts": float(standard[2]),
            "line_centre_offset_MHz": float(standard[3]),
            "linewidth_FWHM_MHz": float(standard[4]),
        },
        "covariance_matrix": covariance.tolist(),
        "reduced_chi_square": reduced_chi_square,
        "degrees_of_freedom": int(dof),
        "monte_carlo": {
            "method": "multivariate-normal draws from weighted-fit parameter covariance",
            "requested_draws": int(monte_carlo_samples),
            "accepted_draws": int(len(valid)),
            "random_seed": int(random_seed),
            "confidence_level": 0.95,
            "line_centre_offset_MHz_interval": [float(centre_ci[0]), float(centre_ci[1])],
            "linewidth_FWHM_MHz_interval": [float(width_ci[0]), float(width_ci[1])],
        },
        "plot_data": {
            "frequency_offset_MHz": x.tolist(), "signal_counts": y.tolist(),
            "signal_std_counts": sigma.tolist(), "fitted_signal_counts": fitted.tolist(),
            "residual_counts": residual.tolist(), "x_mid_MHz": x_mid,
        },
        "limitations": [
            "A single Lorentzian with a linear baseline is a screening model; unresolved multiple sites, spectral diffusion, scan hysteresis or non-Lorentzian line shapes require a reviewed model extension.",
            "The fit covariance assumes the supplied point uncertainties are appropriate and the residual model is adequate.",
            "The fitted frequency offset is relative to the acquisition reference; it is not an absolute transition frequency without the calibrated frequency reference metadata.",
        ],
    }


def fit_cavity_sweep(rows: list[dict[str, float | str]]) -> dict[str, Any]:
    """Fit resonance sensitivity using centred weighted least squares.

    Centring the optical-frequency ordinate avoids loss of slope precision
    when a small measured shift is superimposed on a very large carrier.
    The covariance is the known-standard-uncertainty WLS covariance.
    """
    x = np.asarray([float(row["displacement_nm"]) for row in rows], dtype=float)
    y = np.asarray([float(row["cavity_resonance_Hz"]) for row in rows], dtype=float)
    sigma = np.asarray([float(row["frequency_std_Hz"]) for row in rows], dtype=float)
    if np.any(sigma <= 0):
        raise MeasurementAnalysisError("Cavity frequency_std_Hz must be strictly positive.")
    if len(np.unique(x)) < 5:
        raise MeasurementAnalysisError("Cavity resonance sweep requires at least five distinct displacements.")
    weights = 1.0 / np.square(sigma)
    weight_sum = float(np.sum(weights))
    if not math.isfinite(weight_sum) or weight_sum <= 0:
        raise MeasurementAnalysisError("Cavity resonance weights are invalid.")
    x_bar = float(np.sum(weights * x) / weight_sum)
    y_bar = float(np.sum(weights * y) / weight_sum)
    centred_x = x - x_bar
    sxx = float(np.sum(weights * np.square(centred_x)))
    if not math.isfinite(sxx) or sxx <= 0:
        raise MeasurementAnalysisError("Cavity resonance displacement span is singular.")
    slope = float(np.sum(weights * centred_x * (y - y_bar)) / sxx)
    intercept = float(y_bar - slope * x_bar)
    covariance = np.asarray([
        [1.0 / weight_sum + (x_bar * x_bar) / sxx, -x_bar / sxx],
        [-x_bar / sxx, 1.0 / sxx],
    ], dtype=float)
    parameters = np.asarray([intercept, slope], dtype=float)
    fitted = intercept + slope * x
    residual = y - fitted
    dof = len(x) - 2
    chi_square = float(np.sum(np.square(residual / sigma)))
    prediction_variance = 1.0 / weight_sum + np.square(x - x_bar) / sxx
    prediction_sigma = np.sqrt(np.maximum(prediction_variance, 0.0))
    slope_sigma = math.sqrt(1.0 / sxx)
    intercept_sigma = math.sqrt(float(covariance[0, 0]))
    return {
        "model": "centred weighted linear cavity resonance versus measured displacement",
        "observation_count": int(len(x)),
        "intercept_Hz": float(parameters[0]),
        "intercept_standard_uncertainty_Hz": intercept_sigma,
        "frequency_shift_slope_Hz_per_nm": float(parameters[1]),
        "frequency_shift_slope_standard_uncertainty_Hz_per_nm": slope_sigma,
        "frequency_shift_slope_95_percent_interval_Hz_per_nm": [
            float(parameters[1] - 1.96 * slope_sigma), float(parameters[1] + 1.96 * slope_sigma)
        ],
        "probe_minus_cavity_detuning_sensitivity_rad_per_s_per_nm": float(-2.0 * math.pi * parameters[1]),
        "probe_minus_cavity_detuning_sensitivity_standard_uncertainty_rad_per_s_per_nm": float(2.0 * math.pi * slope_sigma),
        "probe_minus_cavity_detuning_sensitivity_95_percent_interval_rad_per_s_per_nm": [
            float(-2.0 * math.pi * parameters[1] - 1.96 * 2.0 * math.pi * slope_sigma),
            float(-2.0 * math.pi * parameters[1] + 1.96 * 2.0 * math.pi * slope_sigma),
        ],
        "parameter_covariance_intercept_slope": covariance.tolist(),
        "reduced_chi_square": chi_square / dof if dof > 0 else None,
        "displacement_range_nm": [float(np.min(x)), float(np.max(x))],
        "plot_data": {
            "displacement_nm": x.tolist(), "cavity_resonance_Hz": y.tolist(),
            "frequency_std_Hz": sigma.tolist(), "fitted_frequency_Hz": fitted.tolist(),
            "prediction_standard_uncertainty_Hz": prediction_sigma.tolist(),
        },
        "limitations": [
            "The linear fit is a local sensitivity model and should not be extrapolated beyond the measured displacement range.",
            "The covariance treats the supplied frequency uncertainties as standard uncertainties and does not include unreported shared calibration covariance.",
        ],
    }


def analyse_complex_reflection(
    rows: list[dict[str, float | str]], *, monte_carlo_samples: int = 10000,
    random_seed: int = 20261225,
) -> dict[str, Any]:
    """Summarise paired spin branches and propagate quadrature uncertainty to contrast."""
    grouped: dict[tuple[float, float], dict[str, list[tuple[complex, float]]]] = {}
    for row in rows:
        displacement = float(row["displacement_nm"])
        probe = float(row["probe_frequency_Hz"])
        spin = str(row["spin_state"])
        if spin not in {"spin_0", "spin_1"}:
            raise MeasurementAnalysisError("Reflection spin_state must be spin_0 or spin_1.")
        sigma = float(row["amplitude_std"])
        if sigma <= 0:
            raise MeasurementAnalysisError("Reflection amplitude_std must be strictly positive.")
        measured = complex(float(row["reflection_real"]), float(row["reflection_imag"]))
        key = (round(displacement, 9), round(probe, 3))
        grouped.setdefault(key, {"spin_0": [], "spin_1": []})[spin].append((measured, sigma))
    paired = []
    rng = np.random.default_rng(random_seed)
    for (displacement, probe), branches in sorted(grouped.items()):
        if not branches["spin_0"] or not branches["spin_1"]:
            raise MeasurementAnalysisError("Every complex-reflection displacement/probe point must contain both spin branches.")
        mean: dict[str, complex] = {}
        se_quadrature: dict[str, float] = {}
        for spin in ("spin_0", "spin_1"):
            values = branches[spin]
            mean[spin] = sum((value for value, _ in values), 0j) / len(values)
            se_quadrature[spin] = math.sqrt(sum(sigma * sigma for _, sigma in values)) / len(values)
        difference = mean["spin_0"] - mean["spin_1"]
        sigma_difference = math.sqrt(se_quadrature["spin_0"] ** 2 + se_quadrature["spin_1"] ** 2)
        magnitude = abs(difference)
        draw_real = rng.normal(difference.real, sigma_difference, size=monte_carlo_samples)
        draw_imag = rng.normal(difference.imag, sigma_difference, size=monte_carlo_samples)
        draw_magnitude = np.hypot(draw_real, draw_imag)
        lo, hi = np.quantile(draw_magnitude, [0.025, 0.975])
        paired.append({
            "displacement_nm": displacement,
            "probe_frequency_Hz": probe,
            "spin_0_mean_real": float(mean["spin_0"].real),
            "spin_0_mean_imag": float(mean["spin_0"].imag),
            "spin_1_mean_real": float(mean["spin_1"].real),
            "spin_1_mean_imag": float(mean["spin_1"].imag),
            "spin_0_standard_error_per_quadrature": se_quadrature["spin_0"],
            "spin_1_standard_error_per_quadrature": se_quadrature["spin_1"],
            "contrast_real": float(difference.real),
            "contrast_imag": float(difference.imag),
            "complex_contrast_magnitude": float(magnitude),
            "contrast_standard_uncertainty_per_quadrature": sigma_difference,
            "contrast_magnitude_95_percent_interval": [float(lo), float(hi)],
            "repeat_count_spin_0": len(branches["spin_0"]),
            "repeat_count_spin_1": len(branches["spin_1"]),
        })
    if len(paired) < 3 or len({point["displacement_nm"] for point in paired}) < 3:
        raise MeasurementAnalysisError("Complex reflection needs at least three paired displacement points.")
    return {
        "observation_count": len(rows),
        "paired_spin_points": len(paired),
        "uncertainty_convention": "amplitude_std is the independent standard uncertainty of each real and imaginary field quadrature",
        "monte_carlo_samples_per_pair": int(monte_carlo_samples),
        "random_seed": int(random_seed),
        "paired_points": paired,
        "limitations": [
            "The uncertainty propagation assumes independent real/imaginary quadrature errors and independent observations; common phase-reference and calibration covariance are not inferred.",
            "The complex contrast is a diagnostic of spin-conditioned field separation, not a gate fidelity or entanglement metric.",
        ],
    }


def _plot_spectrum(report: dict[str, Any], output: Path) -> None:
    data = report["plot_data"]
    x = np.asarray(data["frequency_offset_MHz"])
    y = np.asarray(data["signal_counts"])
    sigma = np.asarray(data["signal_std_counts"])
    grid = np.linspace(float(np.min(x)), float(np.max(x)), 500)
    p = report["fit_parameters"]
    x_mid = float(data["x_mid_MHz"])
    fitted_grid = _lorentzian_linear_baseline(
        grid, p["baseline_counts"], p["baseline_slope_counts_per_MHz"],
        p["line_contrast_counts"], p["line_centre_offset_MHz"],
        p["linewidth_FWHM_MHz"], x_mid,
    )
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.errorbar(x, y, yerr=sigma, fmt="o", ms=4, capsize=2, label="Raw spectrum")
    ax.plot(grid, fitted_grid, label="Weighted Lorentzian fit")
    ax.set_xlabel("Frequency offset (MHz)")
    ax.set_ylabel("Signal (counts)")
    ax.set_title("SnV spectral-line diagnostic")
    ax.legend()
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(output, format="svg")
    plt.close(fig)


def _plot_cavity(report: dict[str, Any], output: Path) -> None:
    data = report["plot_data"]
    x = np.asarray(data["displacement_nm"])
    y = np.asarray(data["cavity_resonance_Hz"])
    sigma = np.asarray(data["frequency_std_Hz"])
    order = np.argsort(x)
    grid = np.linspace(float(np.min(x)), float(np.max(x)), 300)
    intercept = float(report["intercept_Hz"])
    slope = float(report["frequency_shift_slope_Hz_per_nm"])
    covariance = np.asarray(report["parameter_covariance_intercept_slope"], dtype=float)
    design = np.column_stack((np.ones_like(grid), grid))
    pred_sigma = np.sqrt(np.einsum("ij,jk,ik->i", design, covariance, design))
    fitted_grid = intercept + slope * grid
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.errorbar(x[order], y[order], yerr=sigma[order], fmt="o", ms=4, capsize=2, label="Measured resonance")
    ax.plot(grid, fitted_grid, label="Weighted linear fit")
    ax.fill_between(grid, fitted_grid - 1.96 * pred_sigma, fitted_grid + 1.96 * pred_sigma,
                    alpha=0.2, label="Approx. 95% fit interval")
    ax.set_xlabel("Measured displacement (nm)")
    ax.set_ylabel("Cavity resonance frequency (Hz)")
    ax.set_title("Cavity resonance versus displacement")
    ax.legend()
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(output, format="svg")
    plt.close(fig)


def _plot_reflection(reflection_rows: list[dict[str, float | str]], report: dict[str, Any], output: Path) -> None:
    predicted_rows = report["measured_mechanism"]["spin_resolved_reflection"]["predicted_and_measured_reflection_rows"]
    pred_lookup = {}
    for item in predicted_rows:
        key = (round(float(item["displacement_nm"]), 9),
               round(float(item["probe_minus_cavity_detuning_Hz"]), 3), str(item["spin_state"]))
        pred = item["predicted_reflection_real_imag"]
        pred_lookup.setdefault(key, []).append(complex(float(pred[0]), float(pred[1])))
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.4), sharex=True)
    for spin, marker in (("spin_0", "o"), ("spin_1", "s")):
        selected = [r for r in reflection_rows if str(r["spin_state"]) == spin]
        xs = np.asarray([float(r["displacement_nm"]) for r in selected])
        real = np.asarray([float(r["reflection_real"]) for r in selected])
        imag = np.asarray([float(r["reflection_imag"]) for r in selected])
        sigma = np.asarray([float(r["amplitude_std"]) for r in selected])
        model = np.asarray([
            np.mean(pred_lookup[(round(float(r["displacement_nm"]), 9),
                                 round(float(r["probe_frequency_Hz"]) - float(r["cavity_resonance_Hz"]), 3),
                                 spin)])
            for r in selected
        ])
        order = np.argsort(xs)
        axes[0].errorbar(xs[order], real[order], yerr=sigma[order], fmt=marker, capsize=2,
                         label=f"{spin} measured")
        axes[0].plot(xs[order], model.real[order], linestyle="--", label=f"{spin} model")
        axes[1].errorbar(xs[order], imag[order], yerr=sigma[order], fmt=marker, capsize=2,
                         label=f"{spin} measured")
        axes[1].plot(xs[order], model.imag[order], linestyle="--", label=f"{spin} model")
    axes[0].set_ylabel("Reflection real quadrature")
    axes[1].set_ylabel("Reflection imaginary quadrature")
    for ax in axes:
        ax.set_xlabel("Measured displacement (nm)")
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8)
    fig.suptitle("Spin-resolved complex reflection: measured and modelled fields")
    fig.tight_layout()
    fig.savefig(output, format="svg")
    plt.close(fig)


def _plot_contrast(report: dict[str, Any], output: Path) -> None:
    points = report["paired_points"]
    x = np.asarray([p["displacement_nm"] for p in points])
    y = np.asarray([p["complex_contrast_magnitude"] for p in points])
    lo = np.asarray([p["contrast_magnitude_95_percent_interval"][0] for p in points])
    hi = np.asarray([p["contrast_magnitude_95_percent_interval"][1] for p in points])
    order = np.argsort(x)
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.errorbar(x[order], y[order], yerr=np.vstack((y[order] - lo[order], hi[order] - y[order])),
                fmt="o", capsize=3, label="Spin-branch complex contrast")
    ax.set_xlabel("Measured displacement (nm)")
    ax.set_ylabel("Complex reflection contrast magnitude")
    ax.set_title("Spin-conditioned reflection contrast with propagated uncertainty")
    ax.legend()
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(output, format="svg")
    plt.close(fig)


def _write_metrics_csv(report: dict[str, Any], path: Path) -> None:
    spectrum = report["snv_spectroscopy"]
    cavity = report["cavity_resonance"]
    spectrum_mc = spectrum["monte_carlo"]
    rows = [
        ("snv_line_centre_offset", spectrum["fit_parameters"]["line_centre_offset_MHz"],
         spectrum["parameter_standard_uncertainties"]["line_centre_offset_MHz"], "MHz",
         *spectrum_mc["line_centre_offset_MHz_interval"]),
        ("snv_linewidth_fwhm", spectrum["fit_parameters"]["linewidth_FWHM_MHz"],
         spectrum["parameter_standard_uncertainties"]["linewidth_FWHM_MHz"], "MHz",
         *spectrum_mc["linewidth_FWHM_MHz_interval"]),
        ("cavity_frequency_shift_slope", cavity["frequency_shift_slope_Hz_per_nm"],
         cavity["frequency_shift_slope_standard_uncertainty_Hz_per_nm"], "Hz/nm",
         *cavity["frequency_shift_slope_95_percent_interval_Hz_per_nm"]),
        ("probe_minus_cavity_detuning_sensitivity", cavity["probe_minus_cavity_detuning_sensitivity_rad_per_s_per_nm"],
         cavity["probe_minus_cavity_detuning_sensitivity_standard_uncertainty_rad_per_s_per_nm"], "rad/s/nm",
         *cavity["probe_minus_cavity_detuning_sensitivity_95_percent_interval_rad_per_s_per_nm"]),
    ]
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("metric", "estimate", "standard_uncertainty", "unit", "ci95_lower", "ci95_upper"))
        writer.writerows(rows)


def run_analysis(
    config_path: Path = DEFAULT_CONFIG, linkage_path: Path = DEFAULT_LINKAGE,
    output_dir: Path = DEFAULT_OUTPUT, root: Path = ROOT,
    handoff_path: Path = DEFAULT_HANDOFF,
) -> dict[str, Any]:
    """Run only after source linkage, single-node evidence and custody/calibration gates pass."""
    root = root.resolve()
    config_path = config_path.resolve()
    linkage_path = linkage_path.resolve()
    handoff_path = handoff_path.resolve()
    config = _load_json(config_path, "analysis config")
    if config.get("schema_version") != "TRIFLECT_SINGLE_NODE_MEASUREMENT_ANALYSIS_V0_1":
        raise MeasurementAnalysisError("Unsupported measurement-analysis schema_version.")
    if config.get("status") != "READY_FOR_ANALYSIS":
        raise MeasurementAnalysisError("status must be READY_FOR_ANALYSIS; the blank template remains blocked.")
    sample_id = config.get("sample_id")
    dataset_id = config.get("snv_spectroscopy_dataset_id")
    if not isinstance(sample_id, str) or not sample_id.strip():
        raise MeasurementAnalysisError("sample_id is required.")
    if not isinstance(dataset_id, str) or not dataset_id.strip():
        raise MeasurementAnalysisError("snv_spectroscopy_dataset_id is required.")
    try:
        config_path.relative_to(root)
        linkage_path.relative_to(root)
        handoff_path.relative_to(root)
    except ValueError as exc:
        raise MeasurementAnalysisError("Analysis config, linkage manifest and handoff manifest must be inside the repository root.") from exc
    linkage = _load_json(linkage_path, "single-node linkage manifest")
    declared_linkage_hash = config.get("linkage_manifest_sha256")
    actual_linkage_hash = sha256_file(linkage_path)
    if not isinstance(declared_linkage_hash, str) or declared_linkage_hash.lower() != actual_linkage_hash:
        raise MeasurementAnalysisError("linkage_manifest_sha256 does not match the current linkage manifest.")

    try:
        from tools.validate_single_node_evidence_linkage import validate_source_links
        from tools.validate_single_node_package import validate_package
    except ImportError as exc:
        raise MeasurementAnalysisError(f"Could not import the existing evidence gates: {exc}") from exc
    linkage_report = validate_source_links(linkage, root)
    if linkage_report.get("status") != "PASS_SOURCE_LINKAGE":
        problems = linkage_report.get("errors") or ["source linkage did not pass"]
        raise MeasurementAnalysisError("Source-linkage gate is blocked: " + "; ".join(problems[:8]))
    if linkage_report.get("sample_id") != sample_id:
        raise MeasurementAnalysisError("Analysis sample_id does not match the linked physical sample.")
    single_node_path = _safe_repo_path(root, linkage.get("single_node_package_path"), "single_node_package_path")
    single_node = _load_json(single_node_path, "single-node validation package")
    try:
        validation_report = validate_package(single_node, root)
    except Exception as exc:
        raise MeasurementAnalysisError(f"Existing single-node evidence validator blocked analysis: {exc}") from exc
    if validation_report.get("status") != "SINGLE_NODE_EVIDENCE_PACKAGE_VALIDATED":
        raise MeasurementAnalysisError("Existing single-node evidence validator did not return a validated status.")

    intake_path = _safe_repo_path(root, linkage.get("intake_path"), "intake_path")
    intake = _load_json(intake_path, "physical-characterisation intake")
    spectroscopy_package = intake.get("packages", {}).get("cryogenic_snv_spectroscopy", {})
    if spectroscopy_package.get("status") != "MEASURED" or spectroscopy_package.get("sample_id") != sample_id:
        raise MeasurementAnalysisError("Cryogenic SnV spectroscopy package must be MEASURED for the same sample.")
    records = spectroscopy_package.get("raw_data_files")
    if not isinstance(records, list):
        raise MeasurementAnalysisError("SnV spectroscopy package raw_data_files must be a list.")
    matching = [r for r in records if isinstance(r, dict) and r.get("dataset_id") == dataset_id]
    if len(matching) != 1:
        raise MeasurementAnalysisError("The SnV spectroscopy dataset ID must resolve to exactly one intake raw-data record.")
    source = matching[0]
    spectrum_path = _safe_repo_path(root, source.get("path"), "SnV spectroscopy raw-data path")
    actual_spectrum_hash = sha256_file(spectrum_path)
    if str(source.get("sha256", "")).lower() != actual_spectrum_hash:
        raise MeasurementAnalysisError("SnV spectroscopy raw-data SHA-256 mismatch.")
    if config.get("snv_spectroscopy_sha256") != actual_spectrum_hash:
        raise MeasurementAnalysisError("snv_spectroscopy_sha256 does not match the linked raw dataset.")

    try:
        from tools.validate_single_node_measurement_handoff import validate_handoff
        handoff_manifest = _load_json(handoff_path, "sample-custody/calibration handoff manifest")
        handoff_report = validate_handoff(handoff_manifest, root)
    except ImportError as exc:
        raise MeasurementAnalysisError(f"Could not import the sample-custody/calibration handoff gate: {exc}") from exc
    except (KeyError, TypeError, ValueError, OSError) as exc:
        raise MeasurementAnalysisError(f"Sample-custody/calibration handoff gate is blocked: {exc}") from exc
    _check_handoff_spectroscopy_binding(
        handoff_report, root=root, sample_id=sample_id, dataset_id=dataset_id,
        source_path=source["path"], source_sha256=actual_spectrum_hash,
    )

    single_node_datasets = single_node.get("datasets", {})
    cavity_path = _safe_repo_path(root, single_node_datasets["cavity_resonance_sweep"]["path"], "cavity sweep path")
    reflection_path = _safe_repo_path(root, single_node_datasets["spin_resolved_reflection"]["path"], "complex-reflection path")
    spectrum_rows = _read_numeric_csv(spectrum_path, SPECTRUM_COLUMNS, "SnV spectroscopy")
    cavity_rows = _read_numeric_csv(cavity_path, ("displacement_nm", "cavity_resonance_Hz", "frequency_std_Hz"), "cavity resonance")
    reflection_rows = _read_numeric_csv(reflection_path, (
        "displacement_nm", "probe_frequency_Hz", "cavity_resonance_Hz",
        "cavity_resonance_std_Hz", "spin_state", "reflection_real",
        "reflection_imag", "amplitude_std"
    ), "spin-resolved complex reflection", text_columns=("spin_state",))

    mc_value = config.get("monte_carlo_samples", 10000)
    seed_value = config.get("random_seed", 20261225)
    if isinstance(mc_value, bool) or not isinstance(mc_value, int):
        raise MeasurementAnalysisError("monte_carlo_samples must be an integer.")
    if isinstance(seed_value, bool) or not isinstance(seed_value, int) or seed_value < 0:
        raise MeasurementAnalysisError("random_seed must be a nonnegative integer.")
    mc_samples = mc_value
    seed = seed_value
    if mc_samples < 1000 or mc_samples > 100000:
        raise MeasurementAnalysisError("monte_carlo_samples must be between 1,000 and 100,000.")
    spectrum_report = fit_snv_spectrum(spectrum_rows, monte_carlo_samples=mc_samples, random_seed=seed)
    cavity_report = fit_cavity_sweep(cavity_rows)
    reflection_report = analyse_complex_reflection(reflection_rows, monte_carlo_samples=mc_samples, random_seed=seed)

    established_fit = validation_report["measured_mechanism"]["motion_to_cavity_detuning_fit"]
    slope_delta = abs(cavity_report["frequency_shift_slope_Hz_per_nm"] - established_fit["frequency_shift_slope_Hz_per_nm"])
    slope_tolerance = 1e-8 * max(1.0, abs(established_fit["frequency_shift_slope_Hz_per_nm"]))
    if slope_delta > slope_tolerance:
        raise MeasurementAnalysisError("Diagnostic cavity fit disagrees with the established single-node validator fit.")

    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    _plot_spectrum(spectrum_report, output_dir / "snv_spectrum_fit.svg")
    _plot_cavity(cavity_report, output_dir / "cavity_resonance_sensitivity.svg")
    _plot_reflection(reflection_rows, validation_report, output_dir / "spin_resolved_complex_reflection.svg")
    _plot_contrast(reflection_report, output_dir / "spin_reflection_contrast.svg")
    analysis_report = {
        "schema_version": "TRIFLECT_SINGLE_NODE_MEASUREMENT_ANALYSIS_REPORT_V0_1",
        "status": "ANALYSIS_COMPLETE_PENDING_QUALIFIED_REVIEW",
        "sample_id": sample_id,
        "source_dataset_ids": {
            "snv_spectroscopy": dataset_id,
            "cavity_resonance_sweep_physical_characterisation_sources":
                linkage["dataset_source_map"]["cavity_resonance_sweep"]["package_sources"],
            "spin_resolved_reflection_physical_characterisation_sources":
                linkage["dataset_source_map"]["spin_resolved_reflection"]["package_sources"],
        },
        "snv_spectroscopy_provenance": {
            "measurement_date": spectroscopy_package.get("measurement_date"),
            "instrument_and_method": spectroscopy_package.get("instrument_and_method"),
            "uncertainty_and_calibration": spectroscopy_package.get("uncertainty_and_calibration"),
            "reviewer": spectroscopy_package.get("reviewer"),
            "reported_measurements": spectroscopy_package.get("measurements"),
        },
        "measurement_handoff": {
            "manifest_path": handoff_path.relative_to(root).as_posix(),
            "manifest_sha256": sha256_file(handoff_path),
            "validation_report": handoff_report,
        },
        "source_sha256": {
            "linkage_manifest": actual_linkage_hash,
            "measurement_handoff_manifest": sha256_file(handoff_path),
            "snv_spectroscopy": actual_spectrum_hash,
            "cavity_resonance_sweep": sha256_file(cavity_path),
            "spin_resolved_reflection": sha256_file(reflection_path),
        },
        "existing_single_node_validation_status": validation_report["status"],
        "snv_spectroscopy": spectrum_report,
        "cavity_resonance": cavity_report,
        "spin_resolved_complex_reflection": reflection_report,
        "derived_outputs": [
            "snv_spectrum_fit.svg", "cavity_resonance_sensitivity.svg",
            "spin_resolved_complex_reflection.svg", "spin_reflection_contrast.svg",
            "derived_metrics.csv",
        ],
        "limitations": [
            "This analysis is sample- and dataset-specific and remains pending qualified review.",
            "The source CSV files were read only and were not modified.",
            "The analysis does not change physical-characterisation intake statuses or the readiness report.",
            "It does not authorise device-specific solvers, layout release, mask generation, fabrication or two-node entanglement claims.",
            "The SnV spectral fit is a diagnostic single-line model and does not independently assign defect site class or dipole orientation.",
            "Unreported shared calibration covariance is not estimated by this analysis.",
            "The custody and calibration handoff is structurally and cryptographically checked but facility records and credentials are not independently authenticated.",
        ],
    }
    (output_dir / "summary.json").write_text(json.dumps(analysis_report, indent=2), encoding="utf-8")
    _write_metrics_csv(analysis_report, output_dir / "derived_metrics.csv")
    return analysis_report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--linkage", type=Path, default=DEFAULT_LINKAGE)
    parser.add_argument("--handoff", type=Path, default=DEFAULT_HANDOFF)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    try:
        report = run_analysis(args.config, args.linkage, args.output_dir, ROOT, args.handoff)
    except (MeasurementAnalysisError, KeyError, TypeError, ValueError, OSError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_MEASUREMENT_ANALYSIS_TEMPLATE",
                "analysis_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({"status": "BLOCKED_SINGLE_NODE_MEASUREMENT_ANALYSIS", "reason": str(exc)}, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected measurement-analysis template to remain blocked.")
    print(json.dumps({"status": report["status"], "sample_id": report["sample_id"],
                      "derived_outputs": report["derived_outputs"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

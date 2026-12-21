#!/usr/bin/env python3
"""Evidence-gated single-node motion -> detuning -> spin-reflection validation.

The validator consumes raw, sample-specific CSV evidence and an independently
reviewed outcome-resolved process reconstruction. It deliberately refuses
literature-only, synthetic, unhashed or cross-sample inputs.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "single_node_validation_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "single_node_validation" / "summary.json"

try:
    from simulations.triflect_heralded_gate_fidelity import analyze as analyze_heralded_process
except ModuleNotFoundError:
    import sys
    sys.path.insert(0, str(ROOT))
    from simulations.triflect_heralded_gate_fidelity import analyze as analyze_heralded_process


class SingleNodeValidationError(ValueError):
    """Raised when the single-node evidence package is incomplete or inconsistent."""


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SingleNodeValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise SingleNodeValidationError(f"{name} must be a finite number.")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise SingleNodeValidationError(f"{name} must be a finite number.") from exc
    if not math.isfinite(result):
        raise SingleNodeValidationError(f"{name} must be a finite number.")
    return result


def _read_csv(path: Path, required: tuple[str, ...], label: str) -> list[dict[str, str]]:
    if not path.is_file():
        raise SingleNodeValidationError(f"{label} file does not exist: {path}")
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = tuple(reader.fieldnames or ())
        missing = [field for field in required if field not in fields]
        if missing:
            raise SingleNodeValidationError(f"{label} is missing columns: {', '.join(missing)}")
        rows = list(reader)
    if not rows:
        raise SingleNodeValidationError(f"{label} contains no observations.")
    return rows


def _within_repo(root: Path, relative: str, name: str) -> Path:
    candidate = (root / relative).resolve()
    if candidate != root.resolve() and root.resolve() not in candidate.parents:
        raise SingleNodeValidationError(f"{name} path must remain inside the evidence-package root.")
    return candidate


def _validate_reviewers(config: dict[str, Any]) -> list[dict[str, str]]:
    reviewers = config.get("independent_reviewers")
    if not isinstance(reviewers, list) or len(reviewers) < 2:
        raise SingleNodeValidationError("At least two independent reviewers are required.")
    normalised = []
    for index, reviewer in enumerate(reviewers):
        if not isinstance(reviewer, dict):
            raise SingleNodeValidationError(f"independent_reviewers[{index}] must be an object.")
        item = {
            "reviewer_id": _text(reviewer.get("reviewer_id"), f"reviewer[{index}].reviewer_id"),
            "affiliation": _text(reviewer.get("affiliation"), f"reviewer[{index}].affiliation"),
            "expertise": _text(reviewer.get("expertise"), f"reviewer[{index}].expertise"),
            "review_date": _text(reviewer.get("review_date"), f"reviewer[{index}].review_date"),
            "review_record": _text(reviewer.get("review_record"), f"reviewer[{index}].review_record"),
        }
        if reviewer.get("independent_of_data_generation") is not True:
            raise SingleNodeValidationError(
                f"reviewer[{index}] must attest independent_of_data_generation=true."
            )
        scope = reviewer.get("reviewed_scope")
        if not isinstance(scope, list) or not {
            "physical_inputs", "mechanism_chain", "process_tomography", "uncertainty"
        }.issubset(set(scope)):
            raise SingleNodeValidationError(
                f"reviewer[{index}].reviewed_scope must cover physical_inputs, mechanism_chain, "
                "process_tomography and uncertainty."
            )
        normalised.append(item)
    ids = [item["reviewer_id"].casefold() for item in normalised]
    affiliations = [item["affiliation"].casefold() for item in normalised]
    if len(set(ids)) != len(ids):
        raise SingleNodeValidationError("Independent reviewer identities must be distinct.")
    if len(set(affiliations)) != len(affiliations):
        raise SingleNodeValidationError("Independent reviewers must have distinct affiliations.")
    return normalised


def _validate_manifest(
    config: dict[str, Any], root: Path, sample_id: str
) -> tuple[dict[str, Path], dict[str, str]]:
    manifest = config.get("datasets")
    required_names = (
        "motion_trace", "cavity_resonance_sweep", "spin_resolved_reflection",
        "process_tomography_counts", "process_tomography_bootstrap",
    )
    if not isinstance(manifest, dict):
        raise SingleNodeValidationError("datasets must be an object.")
    paths: dict[str, Path] = {}
    hashes: dict[str, str] = {}
    for name in required_names:
        record = manifest.get(name)
        if not isinstance(record, dict):
            raise SingleNodeValidationError(f"datasets.{name} is required.")
        path_text = _text(record.get("path"), f"datasets.{name}.path")
        path = _within_repo(root, path_text, f"datasets.{name}")
        expected = _text(record.get("sha256"), f"datasets.{name}.sha256").lower()
        if len(expected) != 64 or any(ch not in "0123456789abcdef" for ch in expected):
            raise SingleNodeValidationError(f"datasets.{name}.sha256 must be a 64-character SHA-256 hex digest.")
        is_bootstrap = name == "process_tomography_bootstrap"
        expected_class = ("DERIVED_FROM_MEASURED_TRIFLECT_SAMPLE" if is_bootstrap
                          else "MEASURED_TRIFLECT_SAMPLE")
        if record.get("raw_data") is not (not is_bootstrap):
            raise SingleNodeValidationError(
                f"datasets.{name}.raw_data must be {str(not is_bootstrap).lower()}."
            )
        if record.get("evidence_class") != expected_class:
            raise SingleNodeValidationError(
                f"datasets.{name} must be classified {expected_class}; "
                "literature, model and synthetic data are benchmark/test inputs only."
            )
        if _text(record.get("sample_id"), f"datasets.{name}.sample_id") != sample_id:
            raise SingleNodeValidationError(f"datasets.{name} sample identity does not match the package.")
        if not path.is_file():
            raise SingleNodeValidationError(f"datasets.{name} file not found: {path}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            raise SingleNodeValidationError(f"datasets.{name} SHA-256 mismatch.")
        paths[name] = path
        hashes[name] = actual
    bootstrap_record = manifest["process_tomography_bootstrap"]
    counts_digest = hashes["process_tomography_counts"]
    if bootstrap_record.get("source_count_dataset_sha256") != counts_digest:
        raise SingleNodeValidationError(
            "Bootstrap reconstruction must reference the exact process-tomography count dataset SHA-256."
        )
    return paths, hashes


def _weighted_linear_fit(rows: list[dict[str, str]]) -> dict[str, float]:
    x, y, sigma = [], [], []
    for index, row in enumerate(rows):
        x.append(_number(row["displacement_nm"], f"cavity row {index}.displacement_nm"))
        y.append(_number(row["cavity_resonance_Hz"], f"cavity row {index}.cavity_resonance_Hz"))
        s = _number(row["frequency_std_Hz"], f"cavity row {index}.frequency_std_Hz")
        if s <= 0:
            raise SingleNodeValidationError("frequency_std_Hz must be positive.")
        sigma.append(s)
    if len(set(x)) < 5:
        raise SingleNodeValidationError("Cavity resonance sweep must cover at least five distinct measured displacements.")
    weights = [1.0 / (s * s) for s in sigma]
    weight_sum = sum(weights)
    xbar = sum(w * value for w, value in zip(weights, x)) / weight_sum
    ybar = sum(w * value for w, value in zip(weights, y)) / weight_sum
    sxx = sum(w * (value - xbar) ** 2 for w, value in zip(weights, x))
    if sxx <= 0:
        raise SingleNodeValidationError("Cavity resonance displacement span is zero.")
    slope = sum(w * (xv - xbar) * (yv - ybar) for w, xv, yv in zip(weights, x, y)) / sxx
    intercept = ybar - slope * xbar
    residual = sum(w * (yv - (intercept + slope * xv)) ** 2 for w, xv, yv in zip(weights, x, y))
    total = sum(w * (yv - ybar) ** 2 for w, yv in zip(weights, y))
    r_squared = 1.0 - residual / total if total > 0 else 1.0
    return {
        "frequency_shift_slope_Hz_per_nm": slope,
        "frequency_shift_slope_standard_uncertainty_Hz_per_nm": math.sqrt(1.0 / sxx),
        "cavity_resonance_shift_rad_per_s_per_nm": 2.0 * math.pi * slope,
        "cavity_resonance_shift_standard_uncertainty_rad_per_s_per_nm": 2.0 * math.pi / math.sqrt(sxx),
        "probe_minus_cavity_detuning_sensitivity_rad_per_s_per_nm": -2.0 * math.pi * slope,
        "probe_minus_cavity_detuning_sensitivity_standard_uncertainty_rad_per_s_per_nm": 2.0 * math.pi / math.sqrt(sxx),
        "intercept_Hz": intercept,
        "weighted_r_squared": r_squared,
        "displacement_span_nm": max(x) - min(x),
        "observation_count": len(x),
    }


def _validate_motion(rows: list[dict[str, str]]) -> dict[str, float]:
    times, displacements = [], []
    for index, row in enumerate(rows):
        t = _number(row["time_s"], f"motion row {index}.time_s")
        drive = _number(row["actuator_drive_V"], f"motion row {index}.actuator_drive_V")
        x = _number(row["displacement_nm"], f"motion row {index}.displacement_nm")
        sx = _number(row["displacement_std_nm"], f"motion row {index}.displacement_std_nm")
        if sx <= 0:
            raise SingleNodeValidationError("displacement_std_nm must be positive.")
        times.append(t)
        displacements.append(x)
    if len(rows) < 5 or len(set(times)) < 5:
        raise SingleNodeValidationError("Motion trace requires at least five distinct time samples.")
    if max(times) <= min(times) or max(displacements) <= min(displacements):
        raise SingleNodeValidationError("Motion trace must span time and measured displacement.")
    return {
        "observation_count": len(rows),
        "time_span_s": max(times) - min(times),
        "measured_displacement_span_nm": max(displacements) - min(displacements),
    }


def _validate_spin_reflection(rows: list[dict[str, str]]) -> dict[str, float]:
    grouped: dict[float, dict[str, list[complex]]] = {}
    total_uncertainty: dict[str, list[float]] = {"spin_0": [], "spin_1": []}
    for index, row in enumerate(rows):
        detuning = _number(row["probe_detuning_Hz"], f"reflection row {index}.probe_detuning_Hz")
        spin = _text(row["spin_state"], f"reflection row {index}.spin_state")
        if spin not in ("spin_0", "spin_1"):
            raise SingleNodeValidationError("spin_state values must be spin_0 or spin_1.")
        real = _number(row["reflection_real"], f"reflection row {index}.reflection_real")
        imag = _number(row["reflection_imag"], f"reflection row {index}.reflection_imag")
        uncertainty = _number(row["amplitude_std"], f"reflection row {index}.amplitude_std")
        if uncertainty <= 0:
            raise SingleNodeValidationError("amplitude_std must be positive.")
        grouped.setdefault(detuning, {"spin_0": [], "spin_1": []})[spin].append(complex(real, imag))
        total_uncertainty[spin].append(uncertainty)
    paired = []
    for detuning, branches in grouped.items():
        if branches["spin_0"] and branches["spin_1"]:
            r0 = sum(branches["spin_0"]) / len(branches["spin_0"])
            r1 = sum(branches["spin_1"]) / len(branches["spin_1"])
            paired.append(abs(r0 - r1))
    if len(paired) < 3:
        raise SingleNodeValidationError(
            "Phase-referenced reflection data must contain at least three detunings with both spin branches."
        )
    return {
        "paired_detuning_count": len(paired),
        "mean_complex_amplitude_contrast": sum(paired) / len(paired),
        "mean_spin_0_amplitude_standard_uncertainty": sum(total_uncertainty["spin_0"]) / len(total_uncertainty["spin_0"]),
        "mean_spin_1_amplitude_standard_uncertainty": sum(total_uncertainty["spin_1"]) / len(total_uncertainty["spin_1"]),
    }


def _validate_process_counts(rows: list[dict[str, str]]) -> dict[str, int]:
    settings = set()
    total_counts = 0
    for index, row in enumerate(rows):
        input_state = _text(row["input_state"], f"process row {index}.input_state")
        basis = _text(row["measurement_basis"], f"process row {index}.measurement_basis")
        outcome = _text(row["detector_outcome"], f"process row {index}.detector_outcome")
        count_value = _number(row["counts"], f"process row {index}.counts")
        duration = _number(row["integration_time_s"], f"process row {index}.integration_time_s")
        if count_value < 0 or not count_value.is_integer():
            raise SingleNodeValidationError("process tomography counts must be nonnegative integers.")
        if duration <= 0:
            raise SingleNodeValidationError("process tomography integration_time_s must be positive.")
        settings.add((input_state, basis, outcome))
        total_counts += int(count_value)
    if len(settings) < 16:
        raise SingleNodeValidationError("Process tomography counts need at least 16 distinct preparation/measurement/outcome settings.")
    return {"row_count": len(rows), "distinct_settings": len(settings), "total_detected_counts": total_counts}


def _quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    low = math.floor(position)
    high = math.ceil(position)
    fraction = position - low
    return ordered[low] * (1.0 - fraction) + ordered[high] * fraction


def _validate_bootstrap(rows: list[dict[str, str]], point: dict[str, Any]) -> dict[str, Any]:
    metrics = {
        "conditional_choi_overlap": "conditional_choi_overlap_given_computational_output",
        "heralding_probability": "heralding_probability_per_attempt_maximally_mixed_input",
        "leakage_fraction_given_herald": "leakage_fraction_given_herald",
    }
    samples: dict[str, list[float]] = {key: [] for key in metrics}
    for index, row in enumerate(rows):
        for column in metrics:
            value = _number(row[column], f"bootstrap row {index}.{column}")
            if not 0.0 <= value <= 1.0:
                raise SingleNodeValidationError(f"bootstrap {column} values must lie in [0, 1].")
            samples[column].append(value)
    if len(rows) < 100:
        raise SingleNodeValidationError("At least 100 process-tomography bootstrap reconstructions are required.")
    result = {"replicate_count": len(rows), "confidence_level": 0.95, "intervals": {}}
    for column, point_key in metrics.items():
        values = samples[column]
        lo, hi = _quantile(values, 0.025), _quantile(values, 0.975)
        estimate = float(point["metrics"][point_key])
        result["intervals"][column] = {
            "lower_2_5_percent": lo,
            "upper_97_5_percent": hi,
            "bootstrap_mean": sum(values) / len(values),
            "bootstrap_standard_deviation": math.sqrt(
                sum((value - sum(values) / len(values)) ** 2 for value in values) / (len(values) - 1)
            ),
            "point_estimate_inside_percentile_interval": lo <= estimate <= hi,
        }
    return result


def validate_package(config: dict[str, Any], evidence_root: Path) -> dict[str, Any]:
    if config.get("status") != "REVIEWED_SINGLE_NODE_VALIDATION_PACKAGE":
        raise SingleNodeValidationError("status must be REVIEWED_SINGLE_NODE_VALIDATION_PACKAGE.")
    if config.get("model_authorized") is not True:
        raise SingleNodeValidationError("model_authorized must be true only after independent review.")
    sample_id = _text(config.get("sample_id"), "sample_id")
    operating = config.get("operating_point") or {}
    wavelength = _number(operating.get("wavelength_nm"), "operating_point.wavelength_nm")
    temperature = _number(operating.get("temperature_K"), "operating_point.temperature_K")
    if wavelength <= 0 or temperature <= 0:
        raise SingleNodeValidationError("Wavelength and cryogenic operating temperature must be positive.")
    reviewers = _validate_reviewers(config)
    provenance = config.get("provenance") or {}
    for key in (
        "sample_history_and_chain_of_custody", "calibration_register",
        "data_acquisition_software_and_version", "reconstruction_software_and_version",
        "analysis_environment", "uncertainty_budget_and_correlations",
    ):
        _text(provenance.get(key), f"provenance.{key}")
    paths, hashes = _validate_manifest(config, evidence_root, sample_id)

    motion = _read_csv(paths["motion_trace"], (
        "time_s", "actuator_drive_V", "displacement_nm", "displacement_std_nm"
    ), "motion_trace")
    cavity = _read_csv(paths["cavity_resonance_sweep"], (
        "displacement_nm", "cavity_resonance_Hz", "frequency_std_Hz"
    ), "cavity_resonance_sweep")
    reflection = _read_csv(paths["spin_resolved_reflection"], (
        "probe_detuning_Hz", "spin_state", "reflection_real", "reflection_imag", "amplitude_std"
    ), "spin_resolved_reflection")
    counts = _read_csv(paths["process_tomography_counts"], (
        "input_state", "measurement_basis", "detector_outcome", "counts", "integration_time_s"
    ), "process_tomography_counts")
    bootstrap = _read_csv(paths["process_tomography_bootstrap"], (
        "conditional_choi_overlap", "heralding_probability", "leakage_fraction_given_herald"
    ), "process_tomography_bootstrap")

    motion_summary = _validate_motion(motion)
    detuning_fit = _weighted_linear_fit(cavity)
    reflection_summary = _validate_spin_reflection(reflection)
    tomography_summary = _validate_process_counts(counts)

    process_config = config.get("heralded_process_reconstruction")
    if not isinstance(process_config, dict):
        raise SingleNodeValidationError("heralded_process_reconstruction must contain the reviewed 4-dimensional process.")
    process_provenance = process_config.get("provenance") or {}
    if process_provenance.get("sample_or_device_id") != sample_id:
        raise SingleNodeValidationError("Heralded process reconstruction sample identity must match the measured package.")
    process_operating = process_provenance.get("operating_point")
    if not isinstance(process_operating, str) or str(wavelength) not in process_operating:
        raise SingleNodeValidationError("Heralded process reconstruction operating_point must identify the measured wavelength.")
    try:
        process_report = analyze_heralded_process(process_config)
    except (ValueError, TypeError, KeyError) as exc:
        raise SingleNodeValidationError(f"Heralded process reconstruction failed review/physicality checks: {exc}") from exc

    bootstrap_summary = _validate_bootstrap(bootstrap, process_report)
    return {
        "status": "SINGLE_NODE_EVIDENCE_PACKAGE_VALIDATED",
        "validation_scope": "evidence integrity, measured motion/resonance/reflection linkage, and reviewed heralded process reconstruction",
        "sample_id": sample_id,
        "operating_point": {"wavelength_nm": wavelength, "temperature_K": temperature},
        "independent_reviewers": reviewers,
        "evidence_sha256": hashes,
        "measured_mechanism": {
            "motion_trace": motion_summary,
            "motion_to_cavity_detuning_fit": detuning_fit,
            "spin_resolved_reflection": reflection_summary,
            "mechanism_chain": "measured actuator displacement -> measured cavity resonance shift -> phase-referenced spin-conditioned complex reflection",
        },
        "process_tomography": {
            "raw_count_data": tomography_summary,
            "bootstrap_uncertainty": bootstrap_summary,
            "heralded_process_analysis": process_report,
        },
        "limitations": [
            "This report is valid only for the identified sample, operating point, calibrations and hashed raw evidence.",
            "The weighted linear fit is a local sensitivity estimate; inspect residuals and nonlinearity before using it outside the measured displacement range.",
            "The complex-reflection data require a phase reference and calibrated detection chain; intensity-only scans do not identify the full complex spin-conditioned response.",
            "The process bootstrap file must be generated by resampling the raw tomography counts and rerunning the documented physicality-constrained reconstruction; this validator checks hashes, schema and intervals but does not perform maximum-likelihood process reconstruction itself.",
            "The heralded process metrics are meaningful only for the supplied 4-dimensional spin-photon target operation and accepted detector outcomes. They are not two-node Bell-state fidelity.",
            "Literature benchmark values are not substituted for missing TRIFLECT sample data. Passing software validation does not establish fabrication readiness.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--evidence-root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        config = json.loads(raw.decode("utf-8"))
        report = validate_package(config, args.evidence_root.resolve())
    except (SingleNodeValidationError, json.JSONDecodeError, OSError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({
                "status": "PASS_FAIL_CLOSED_SINGLE_NODE_TEMPLATE",
                "configuration_sha256": digest,
                "validation_executed": False,
                "reason": str(exc),
            }, indent=2))
            return 0
        print(json.dumps({
            "status": "BLOCKED_INCOMPLETE_SINGLE_NODE_EVIDENCE",
            "configuration_sha256": digest,
            "reason": str(exc),
        }, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the blank single-node validation template to remain blocked.")
    report["configuration_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "sample_id": report["sample_id"],
        "motion_to_cavity_detuning_fit": report["measured_mechanism"]["motion_to_cavity_detuning_fit"],
        "spin_resolved_reflection": report["measured_mechanism"]["spin_resolved_reflection"],
        "heralded_process_metrics": report["process_tomography"]["heralded_process_analysis"]["metrics"],
        "bootstrap_uncertainty": report["process_tomography"]["bootstrap_uncertainty"],
        "output": str(args.output),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

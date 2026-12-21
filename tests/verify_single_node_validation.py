#!/usr/bin/env python3
"""Synthetic unit tests for the fail-closed single-node evidence validator."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulations.spin_photon_heralding import encode_complex_array
from tools.validate_single_node_package import (
    SingleNodeValidationError,
    validate_package,
)
from simulations.sn_v_cavity_qed_input_output import reflection_coefficient


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _process_config() -> dict:
    target = np.diag([1, 1, 1, -1]).astype(complex)
    kraus = [math.sqrt(0.4) * target]
    return {
        "status": "REVIEWED_TRIFLECT_HERALDED_GATE_INPUT",
        "model_authorized": True,
        "gate_name": "single-node-spin-photon-controlled-phase-fixture",
        "computational_dimension": 4,
        "target_unitary_4x4": encode_complex_array(target),
        "accepted_detector_outcomes": ["reflected_success"],
        "computational_kraus_by_outcome": {
            "reflected_success": [encode_complex_array(kraus[0])]
        },
        "leakage_effect_by_outcome": {
            "reflected_success": encode_complex_array(0.05 * np.eye(4))
        },
        "state_sampling": {"haar_state_count": 500, "random_seed": 17},
        "provenance": {
            "protocol_definition": "synthetic unit-test fixture",
            "process_tomography_or_model_source": "synthetic unit-test fixture",
            "detector_calibration_record": "synthetic unit-test fixture",
            "sample_or_device_id": "SNV-TEST-01",
            "operating_point": "619.0 nm; 3.0 K; synthetic fixture",
            "uncertainty_record": "synthetic unit-test fixture",
        },
        "review": {
            "target_gate_reviewed": True,
            "accepted_outcomes_reviewed": True,
            "process_data_reviewed": True,
            "leakage_model_reviewed": True,
            "feedforward_frame_reviewed": True,
            "reviewer_role": "unit-test-only",
            "review_date": "2026-12-21",
            "review_record": "No physical data; mathematical regression test only.",
        },
    }


def _reviewers() -> list[dict]:
    return [
        {
            "reviewer_id": "reviewer-A",
            "affiliation": "Independent Quantum Optics Lab",
            "expertise": "cavity QED",
            "independent_of_data_generation": True,
            "reviewed_scope": ["physical_inputs", "mechanism_chain", "process_tomography", "uncertainty"],
            "review_date": "2026-12-21",
            "review_record": "synthetic test fixture",
        },
        {
            "reviewer_id": "reviewer-B",
            "affiliation": "Independent Nanophotonics Institute",
            "expertise": "process tomography",
            "independent_of_data_generation": True,
            "reviewed_scope": ["physical_inputs", "mechanism_chain", "process_tomography", "uncertainty"],
            "review_date": "2026-12-21",
            "review_record": "synthetic test fixture",
        },
    ]


class SingleNodeValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.sample_id = "SNV-TEST-01"
        rates = {
            "cavity_external_energy_decay_rate_kappa_ex": 5.0e9,
            "cavity_internal_energy_decay_rate_kappa_i": 1.0e9,
            "emitter_cavity_coupling_g": 2.0e9,
            "emitter_population_decay_rate_gamma": 1.0e8,
            "emitter_pure_dephasing_rate_gamma_phi": 1.0e7,
        }
        self.config = {
            "status": "REVIEWED_SINGLE_NODE_VALIDATION_PACKAGE",
            "model_authorized": True,
            "sample_id": self.sample_id,
            "operating_point": {"wavelength_nm": 619.0, "temperature_K": 3.0, "magnetic_field_mT": 20.0},
            "independent_reviewers": _reviewers(),
            "provenance": {
                "sample_history_and_chain_of_custody": "synthetic test fixture",
                "calibration_register": "synthetic test fixture",
                "data_acquisition_software_and_version": "synthetic test fixture",
                "reconstruction_software_and_version": "synthetic test fixture",
                "analysis_environment": "synthetic test fixture",
                "uncertainty_budget_and_correlations": "synthetic test fixture",
            },
            "heralded_process_reconstruction": _process_config(),
            "cavity_qed_physical_inputs": {
                "rates_rad_per_s": rates,
                "standard_uncertainties_rad_per_s": {key: max(abs(value) * 0.05, 1.0) for key, value in rates.items()},
                "emitter_detuning_Hz": 0.0,
                "emitter_detuning_standard_uncertainty_Hz": 1.0e5,
                "spin_selectivity": {
                    "spin_0_transition_coupled": True,
                    "spin_1_transition_coupled": False
                },
                "provenance": {
                    "cavity_loss_measurement": "synthetic test fixture",
                    "emitter_coupling_fit": "synthetic test fixture",
                    "emitter_linewidth_measurement": "synthetic test fixture",
                    "dephasing_measurement": "synthetic test fixture",
                    "spin_selection_rule_source": "synthetic test fixture",
                    "reflection_port_calibration": "synthetic test fixture"
                }
            },
            "datasets": {},
        }

        base = self.root / "evidence"
        motion_rows = [
            {"time_s": i, "actuator_drive_V": i * 0.1, "displacement_nm": i * 0.5,
             "displacement_std_nm": 0.02}
            for i in range(6)
        ]
        cavity_rows = [
            {"displacement_nm": x, "cavity_resonance_Hz": 619e12 + 2.0e6 * x,
             "frequency_std_Hz": 1.0e4}
            for x in (-2, -1, 0, 1, 2, 3)
        ]
        reflection_rows = []
        for displacement in (-1.0, 0.0, 1.0):
            cavity_frequency = 619e12 + 2.0e6 * displacement
            probe_frequency = 619e12
            delta_c = 2.0 * math.pi * (probe_frequency - cavity_frequency)
            for spin, coupled in (("spin_0", True), ("spin_1", False)):
                amplitude = reflection_coefficient(
                    rates["cavity_external_energy_decay_rate_kappa_ex"],
                    rates["cavity_internal_energy_decay_rate_kappa_i"],
                    rates["emitter_cavity_coupling_g"],
                    rates["emitter_population_decay_rate_gamma"],
                    rates["emitter_pure_dephasing_rate_gamma_phi"],
                    delta_c, 0.0, coupled
                )
                reflection_rows.append({
                    "displacement_nm": displacement,
                    "probe_frequency_Hz": probe_frequency,
                    "cavity_resonance_Hz": cavity_frequency,
                    "cavity_resonance_std_Hz": 1.0e4,
                    "spin_state": spin,
                    "reflection_real": amplitude.real,
                    "reflection_imag": amplitude.imag,
                    "amplitude_std": 0.01,
                })
        count_rows = [
            {"input_state": f"in_{i}", "measurement_basis": f"basis_{i}",
             "detector_outcome": "reflected_success", "counts": 10, "integration_time_s": 1.0}
            for i in range(16)
        ]
        leakage_fraction = 0.05 / 0.45
        bootstrap_rows = [
            {"conditional_choi_overlap": 1.0, "heralding_probability": 0.45,
             "leakage_fraction_given_herald": leakage_fraction}
            for _ in range(100)
        ]
        files = {
            "motion_trace": ("motion.csv", ["time_s", "actuator_drive_V", "displacement_nm", "displacement_std_nm"], motion_rows),
            "cavity_resonance_sweep": ("cavity.csv", ["displacement_nm", "cavity_resonance_Hz", "frequency_std_Hz"], cavity_rows),
            "spin_resolved_reflection": ("reflection.csv", ["displacement_nm", "probe_frequency_Hz", "cavity_resonance_Hz", "cavity_resonance_std_Hz", "spin_state", "reflection_real", "reflection_imag", "amplitude_std"], reflection_rows),
            "process_tomography_counts": ("counts.csv", ["input_state", "measurement_basis", "detector_outcome", "counts", "integration_time_s"], count_rows),
            "process_tomography_bootstrap": ("bootstrap.csv", ["conditional_choi_overlap", "heralding_probability", "leakage_fraction_given_herald"], bootstrap_rows),
        }
        for name, (filename, columns, rows) in files.items():
            path = base / filename
            digest = _write_csv(path, columns, rows)
            is_bootstrap = name == "process_tomography_bootstrap"
            self.config["datasets"][name] = {
                "path": str(path.relative_to(self.root)),
                "sha256": digest,
                "sample_id": self.sample_id,
                "evidence_class": ("DERIVED_FROM_MEASURED_TRIFLECT_SAMPLE" if is_bootstrap
                                   else "MEASURED_TRIFLECT_SAMPLE"),
                "raw_data": not is_bootstrap,
            }
        self.config["datasets"]["process_tomography_bootstrap"]["source_count_dataset_sha256"] = (
            self.config["datasets"]["process_tomography_counts"]["sha256"]
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_measured_chain_and_heralded_process_are_analysed(self) -> None:
        report = validate_package(self.config, self.root)
        self.assertEqual(report["status"], "SINGLE_NODE_EVIDENCE_PACKAGE_VALIDATED")
        fit = report["measured_mechanism"]["motion_to_cavity_detuning_fit"]
        self.assertAlmostEqual(fit["frequency_shift_slope_Hz_per_nm"], 2.0e6, places=5)
        self.assertAlmostEqual(fit["probe_minus_cavity_detuning_sensitivity_rad_per_s_per_nm"], -2 * math.pi * 2e6, places=4)
        reflection = report["measured_mechanism"]["spin_resolved_reflection"]
        self.assertEqual(reflection["paired_spin_measurement_points"], 3)
        self.assertAlmostEqual(reflection["complex_reflection_reduced_chi_square"], 0.0, places=8)
        self.assertAlmostEqual(
            reflection["mean_measured_complex_amplitude_contrast"],
            reflection["mean_modelled_complex_amplitude_contrast"],
            places=12
        )
        metrics = report["process_tomography"]["heralded_process_analysis"]["metrics"]
        self.assertAlmostEqual(metrics["heralding_probability_per_attempt_maximally_mixed_input"], 0.45, places=12)
        self.assertAlmostEqual(metrics["conditional_choi_overlap_given_computational_output"], 1.0, places=12)
        self.assertEqual(report["process_tomography"]["bootstrap_uncertainty"]["replicate_count"], 100)

    def test_rejects_same_person_or_same_affiliation_review(self) -> None:
        self.config["independent_reviewers"][1]["affiliation"] = self.config["independent_reviewers"][0]["affiliation"]
        with self.assertRaises(SingleNodeValidationError):
            validate_package(self.config, self.root)

    def test_rejects_literature_data_as_device_measurement(self) -> None:
        self.config["datasets"]["cavity_resonance_sweep"]["evidence_class"] = "LITERATURE_BENCHMARK"
        with self.assertRaises(SingleNodeValidationError):
            validate_package(self.config, self.root)

    def test_rejects_changed_raw_data_after_hashing(self) -> None:
        path = self.root / self.config["datasets"]["motion_trace"]["path"]
        path.write_text(path.read_text() + "\n", encoding="utf-8")
        with self.assertRaises(SingleNodeValidationError):
            validate_package(self.config, self.root)

    def test_rejects_cross_sample_process_reconstruction(self) -> None:
        self.config["heralded_process_reconstruction"]["provenance"]["sample_or_device_id"] = "OTHER-SAMPLE"
        with self.assertRaises(SingleNodeValidationError):
            validate_package(self.config, self.root)

    def test_rejects_insufficient_process_bootstrap(self) -> None:
        path = self.root / self.config["datasets"]["process_tomography_bootstrap"]["path"]
        digest = _write_csv(
            path,
            ["conditional_choi_overlap", "heralding_probability", "leakage_fraction_given_herald"],
            [{"conditional_choi_overlap": 1.0, "heralding_probability": 0.45,
              "leakage_fraction_given_herald": 0.05 / 0.45}] * 20,
        )
        self.config["datasets"]["process_tomography_bootstrap"]["sha256"] = digest
        with self.assertRaises(SingleNodeValidationError):
            validate_package(self.config, self.root)

    def test_blank_template_is_blocked(self) -> None:
        template = json.loads((ROOT / "config" / "single_node_validation_template.json").read_text())
        with self.assertRaises(SingleNodeValidationError):
            validate_package(template, self.root)


if __name__ == "__main__":
    unittest.main(verbosity=2)

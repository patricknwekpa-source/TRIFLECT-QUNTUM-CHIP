#!/usr/bin/env python3
"""Synthetic verification for outcome-resolved heralded gate fidelity."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulations.triflect_heralded_gate_fidelity import (
    HeraldedGateInputError,
    analyze,
)
from simulations.spin_photon_heralding import encode_complex_array


def cz_unitary() -> np.ndarray:
    return np.diag([1.0, 1.0, 1.0, -1.0]).astype(complex)


def reviewed_config(
    target: np.ndarray | None = None,
    kraus: list[np.ndarray] | None = None,
    leakage: np.ndarray | None = None,
) -> dict:
    target = cz_unitary() if target is None else target
    kraus = [np.sqrt(0.4) * target] if kraus is None else kraus
    leakage = 0.1 * np.eye(4) if leakage is None else leakage
    return {
        "status": "REVIEWED_TRIFLECT_HERALDED_GATE_INPUT",
        "model_authorized": True,
        "gate_name": "synthetic-CZ-fixture",
        "computational_dimension": 4,
        "target_unitary_4x4": encode_complex_array(target),
        "accepted_detector_outcomes": ["coincidence_HV"],
        "computational_kraus_by_outcome": {
            "coincidence_HV": [encode_complex_array(k) for k in kraus]
        },
        "leakage_effect_by_outcome": {
            "coincidence_HV": encode_complex_array(leakage)
        },
        "state_sampling": {"haar_state_count": 5000, "random_seed": 73},
        "provenance": {
            "protocol_definition": "synthetic test only",
            "process_tomography_or_model_source": "synthetic test only",
            "detector_calibration_record": "synthetic test only",
            "sample_or_device_id": "synthetic test only",
            "operating_point": "synthetic test only",
            "uncertainty_record": "not applicable to synthetic test"
        },
        "review": {
            "target_gate_reviewed": True,
            "accepted_outcomes_reviewed": True,
            "process_data_reviewed": True,
            "leakage_model_reviewed": True,
            "feedforward_frame_reviewed": True,
            "reviewer_role": "synthetic-test-only",
            "review_date": "2026-12-19",
            "review_record": "No physical TRIFLECT data; mathematical invariant test."
        }
    }


class HeraldedGateFidelityTests(unittest.TestCase):
    def test_ideal_target_gate_with_constant_success_and_leakage(self) -> None:
        report = analyze(reviewed_config())
        metrics = report["metrics"]
        self.assertAlmostEqual(
            metrics["heralding_probability_per_attempt_maximally_mixed_input"], 0.5, places=12
        )
        self.assertAlmostEqual(metrics["no_herald_probability_per_attempt_maximally_mixed_input"], 0.5, places=12)
        self.assertAlmostEqual(metrics["computational_fraction_given_herald"], 0.8, places=12)
        self.assertAlmostEqual(metrics["leakage_fraction_given_herald"], 0.2, places=12)
        self.assertAlmostEqual(
            metrics["conditional_choi_overlap_given_computational_output"], 1.0, places=12
        )
        self.assertAlmostEqual(
            metrics["average_gate_fidelity_CPTP_if_success_is_state_independent"], 1.0, places=12
        )
        self.assertAlmostEqual(
            metrics["success_weighted_average_gate_fidelity_given_herald_including_leakage"], 0.8, places=12
        )
        self.assertTrue(metrics["computational_success_is_state_independent"])
        self.assertAlmostEqual(metrics["conditional_normalized_choi_trace"], 1.0, places=12)

    def test_input_dependent_success_does_not_claim_standard_CPTP_average(self) -> None:
        target = cz_unitary()
        effect = np.diag([0.2, 0.4, 0.6, 0.8]).astype(complex)
        root = np.diag(np.sqrt(np.diag(effect))).astype(complex)
        kraus = [target @ root]
        config = reviewed_config(target, kraus, np.zeros((4, 4), complex))
        report = analyze(config)
        metrics = report["metrics"]
        self.assertAlmostEqual(
            metrics["heralding_probability_per_attempt_maximally_mixed_input"], 0.5, places=12
        )
        self.assertAlmostEqual(metrics["accepted_event_effect_eigenvalue_range"][0], 0.2, places=12)
        self.assertAlmostEqual(metrics["accepted_event_effect_eigenvalue_range"][1], 0.8, places=12)
        self.assertFalse(metrics["computational_success_is_state_independent"])
        self.assertIsNone(metrics["average_gate_fidelity_CPTP_if_success_is_state_independent"])
        self.assertGreater(
            metrics["success_weighted_average_gate_fidelity_given_computational_output"], 0.0
        )
        sampled = report["haar_state_sampling"]
        self.assertAlmostEqual(
            sampled["conditional_fidelity_given_herald_success_weighted_mean"],
            metrics["success_weighted_average_gate_fidelity_given_herald_including_leakage"],
            delta=0.02
        )

    def test_two_detector_outcomes_are_summed_after_feedforward(self) -> None:
        target = cz_unitary()
        config = reviewed_config(target, [np.sqrt(0.2) * target], 0.05 * np.eye(4))
        k1 = np.sqrt(0.2) * target
        k2 = np.sqrt(0.2) * target
        config["accepted_detector_outcomes"] = ["pattern_A", "pattern_B"]
        config["computational_kraus_by_outcome"] = {
            "pattern_A": [encode_complex_array(k1)],
            "pattern_B": [encode_complex_array(k2)]
        }
        config["leakage_effect_by_outcome"] = {
            "pattern_A": encode_complex_array(0.025 * np.eye(4)),
            "pattern_B": encode_complex_array(0.025 * np.eye(4))
        }
        report = analyze(config)
        self.assertAlmostEqual(
            report["metrics"]["heralding_probability_per_attempt_maximally_mixed_input"],
            0.45, places=12
        )
        self.assertEqual(len(report["per_outcome"]), 2)
        self.assertAlmostEqual(
            report["metrics"]["conditional_choi_overlap_given_computational_output"], 1.0, places=12
        )

    def test_reject_accepted_effect_above_identity(self) -> None:
        config = reviewed_config(
            kraus=[np.sqrt(1.1) * cz_unitary()],
            leakage=np.zeros((4, 4), complex)
        )
        with self.assertRaises(HeraldedGateInputError):
            analyze(config)

    def test_reject_negative_or_inconsistent_leakage_effect(self) -> None:
        config = reviewed_config(
            kraus=[np.sqrt(0.4) * cz_unitary()],
            leakage=-0.01 * np.eye(4)
        )
        with self.assertRaises(HeraldedGateInputError):
            analyze(config)

    def test_reject_missing_outcome_or_feedforward_review(self) -> None:
        config = reviewed_config()
        config["accepted_detector_outcomes"] = ["outcome_without_kraus"]
        with self.assertRaises(HeraldedGateInputError):
            analyze(config)
        config = reviewed_config()
        config["review"]["feedforward_frame_reviewed"] = False
        with self.assertRaises(HeraldedGateInputError):
            analyze(config)

    def test_unreviewed_blank_template_is_blocked(self) -> None:
        template = json.loads(
            (ROOT / "config" / "triflect_heralded_gate_template.json")
            .read_text(encoding="utf-8")
        )
        with self.assertRaises(HeraldedGateInputError):
            analyze(template)


if __name__ == "__main__":
    unittest.main(verbosity=2)

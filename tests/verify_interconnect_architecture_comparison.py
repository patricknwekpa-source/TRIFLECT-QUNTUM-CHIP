#!/usr/bin/env python3
"""Synthetic tests for matched interconnect architecture comparison."""
from __future__ import annotations

import json
import sys
import unittest

import numpy as np

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulations.interconnect_architecture_comparison import (
    ComparisonInputError,
    analyze,
)


def architecture(name: str, probability: float, fidelity: float, rate: float) -> dict:
    return {
        "architecture_name": name,
        "model_version": "synthetic-fixture-v1",
        "result_source": "synthetic mathematical unit test",
        "provenance_record": "synthetic-test-only",
        "uncertainty_ensemble": [
            {
                "scenario_id": f"paired_{index}",
                "herald_probability_per_attempt": probability * factor,
                "conditional_bell_state_fidelity": min(1.0, fidelity + offset),
                "attempt_repetition_rate_hz": rate * rate_factor
            }
            for index, (factor, offset, rate_factor) in enumerate([
                (0.9, -0.01, 0.95),
                (1.0, 0.00, 1.00),
                (1.1, 0.01, 1.05),
            ])
        ]
    }


def config() -> dict:
    return {
        "status": "REVIEWED_INTERCONNECT_ARCHITECTURE_COMPARISON",
        "model_authorized": True,
        "common_conditions": {
            "spin_species": "synthetic SnV fixture",
            "host_material": "synthetic diamond fixture",
            "operating_wavelength_nm": 619.0,
            "operating_temperature_K": 0.05,
            "node_separation_m": 10.0,
            "source_quality_record": "synthetic-test-only",
            "detector_configuration_id": "synthetic-detector-config",
            "detector_calibration_record": "synthetic-test-only",
            "target_bell_state": "Phi-plus"
        },
        "architectures": {
            "triflect": architecture("TRIFLECT", 0.12, 0.96, 5000.0),
            "conventional": architecture("Conventional", 0.08, 0.94, 4000.0)
        },
        "review": {
            "conditions_matched": True,
            "baseline_reviewed": True,
            "models_reviewed": True,
            "uncertainty_method_reviewed": True,
            "reviewer_role": "synthetic-test-only",
            "review_date": "2026-12-19",
            "review_record": "Synthetic fixture only; no physical comparison."
        }
    }


class ArchitectureComparisonTests(unittest.TestCase):
    def test_generation_rate_is_calculated_from_success_and_attempt_rate(self) -> None:
        report = analyze(config())
        tri = report["architectures"]["triflect"]["entanglement_generation_rate_hz"]
        conventional = report["architectures"]["conventional"]["entanglement_generation_rate_hz"]
        self.assertAlmostEqual(tri["mean"], np.mean([0.108 * 4750.0, 0.12 * 5000.0, 0.132 * 5250.0]), places=12)
        self.assertAlmostEqual(conventional["mean"], np.mean([0.072 * 3800.0, 0.08 * 4000.0, 0.088 * 4200.0]), places=12)
        self.assertEqual(report["paired_scenario_verdict"],
                         "TRIFLECT_PARETO_DOMINATES_IN_ALL_PAIRED_SCENARIOS")

    def test_fidelity_and_heralding_probability_remain_separate(self) -> None:
        report = analyze(config())
        self.assertIn("herald_probability_per_attempt",
                      report["architectures"]["triflect"])
        self.assertIn("conditional_bell_state_fidelity",
                      report["architectures"]["triflect"])
        self.assertNotIn("gate_fidelity", report["architectures"]["triflect"])

    def test_requires_paired_uncertainty_scenario_ids(self) -> None:
        value = config()
        value["architectures"]["conventional"]["uncertainty_ensemble"][0]["scenario_id"] = "different"
        with self.assertRaises(ComparisonInputError):
            analyze(value)

    def test_requires_matched_operating_conditions(self) -> None:
        value = config()
        value["common_conditions"]["operating_temperature_K"] = None
        with self.assertRaises(ComparisonInputError):
            analyze(value)

    def test_rejects_out_of_range_fidelity_or_probability(self) -> None:
        value = config()
        value["architectures"]["triflect"]["uncertainty_ensemble"][0]["conditional_bell_state_fidelity"] = 1.02
        with self.assertRaises(ComparisonInputError):
            analyze(value)

    def test_unreviewed_template_is_blocked(self) -> None:
        template = json.loads(
            (ROOT / "config" / "interconnect_architecture_comparison_template.json")
            .read_text(encoding="utf-8")
        )
        with self.assertRaises(ComparisonInputError):
            analyze(template)


if __name__ == "__main__":
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""Synthetic tests for TRIFLECT system-level loss, polarization and cryogenic models."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simulations.bosonic_spin_photon_interference import (
    fock_basis,
    pair_to_counts,
    build_two_photon_isometry,
)
from simulations.triflect_system_performance import (
    ProtocolInputError,
    apply_cryogenic_spin_noise,
    effective_optical_unitary,
    pattern_spin_state,
    run_system_model,
    thermal_spin_channel,
)
from simulations.spin_photon_heralding import (
    encode_complex_array,
    reorder_node_pairs,
)


def balanced_beamsplitter() -> np.ndarray:
    matrix = np.zeros((4, 4), dtype=complex)
    for pol in range(2):
        matrix[pol, pol] = 1 / np.sqrt(2)
        matrix[pol, 2 + pol] = 1 / np.sqrt(2)
        matrix[2 + pol, pol] = 1 / np.sqrt(2)
        matrix[2 + pol, 2 + pol] = -1 / np.sqrt(2)
    return matrix


def synthetic_config() -> dict:
    bell_spin_photon = np.array([1, 0, 0, 1], dtype=complex) / np.sqrt(2)
    local_state = np.outer(bell_spin_photon, bell_spin_photon.conj())
    target = np.array([0, 1, 1, 0], dtype=complex) / np.sqrt(2)
    patterns = {}
    for index, pair in enumerate(fock_basis()):
        counts = pair_to_counts(pair)
        accepted = counts in ((1, 1, 0, 0), (0, 0, 1, 1))
        details = {"photon_counts": list(counts), "accepted": accepted}
        if accepted:
            details["spin_correction_4x4"] = encode_complex_array(np.eye(4))
        patterns[f"pattern_{index}"] = details
    identity_jones = np.stack([np.eye(2), np.eye(2)])
    return {
        "status": "REVIEWED_BOSONIC_PROTOCOL_SIMULATION_INPUT",
        "model_authorized": True,
        "review": {
            "protocol_reviewed": True,
            "physics_reviewed": True,
            "reviewer_role": "synthetic-test-only",
            "review_date": "2026-12-19",
            "review_record": "Synthetic mathematical fixture only; not physical TRIFLECT inputs."
        },
        "node_a_spin_photon_density_matrix": encode_complex_array(local_state),
        "node_b_spin_photon_density_matrix": encode_complex_array(local_state),
        "single_photon_mode_unitary_4x4": encode_complex_array(balanced_beamsplitter()),
        "detector_patterns": patterns,
        "target_bell_state_vector": encode_complex_array(target),
        "system_effects": {
            "photon_indistinguishability": 1.0,
            "photon_indistinguishability_evidence_record": "synthetic-test-only",
            "path_polarization_evidence_record": "synthetic-test-only",
            "spin_coherence_evidence_record": "synthetic-test-only",
            "path_polarization_unitaries_2x2": encode_complex_array(identity_jones),
            "upstream_efficiencies": {
                "node_a": {
                    "snv_cavity_collection": 0.8,
                    "diamond_to_sin_transfer": 0.9,
                    "input_link_transmission": 0.95,
                    "evidence_record": "synthetic-test-only"
                },
                "node_b": {
                    "snv_cavity_collection": 0.7,
                    "diamond_to_sin_transfer": 0.85,
                    "input_link_transmission": 0.9,
                    "evidence_record": "synthetic-test-only"
                }
            },
            "output_mode_path_transmission": [0.9, 0.9, 0.9, 0.9],
            "output_path_evidence_record": "synthetic-test-only",
            "detector_quantum_efficiency": [0.8, 0.8, 0.8, 0.8],
            "detector_evidence_record": "synthetic-test-only",
            "spin_coherence": {
                "temperature_K": 0.0,
                "storage_time_s": 0.0,
                "node_a": {"T1_s": 1.0, "T2_s": 1.0, "spin_splitting_hz": 10e9},
                "node_b": {"T1_s": 1.0, "T2_s": 1.0, "spin_splitting_hz": 10e9}
            }
        }
    }


class CryogenicChannelTests(unittest.TestCase):
    def test_T1_T2_channel_preserves_trace_and_expected_decay(self) -> None:
        t1, t2, duration = 1.0, 0.8, 0.2
        amplitude, dephasing, report = thermal_spin_channel(
            t1, t2, duration, 0.0, 10e9
        )
        excited = np.zeros((4, 4), dtype=complex)
        excited[2, 2] = 1.0  # |spin=1, photon=H>
        post, summary = apply_cryogenic_spin_noise(
            excited,
            {"T1_s": t1, "T2_s": t2, "spin_splitting_hz": 10e9},
            0.0,
            duration,
            "node_a"
        )
        excited_probability = float(post[2, 2] + post[3, 3])
        self.assertAlmostEqual(excited_probability, np.exp(-duration / t1), places=12)
        self.assertAlmostEqual(float(np.trace(post).real), 1.0, places=12)
        self.assertAlmostEqual(report["amplitude_damping_probability"], 1 - np.exp(-duration/t1), places=12)
        self.assertEqual(summary["node"], "node_a")

    def test_reject_unphysical_T2_greater_than_two_T1(self) -> None:
        with self.assertRaises(ProtocolInputError):
            thermal_spin_channel(1.0, 2.1, 0.1, 0.1, 10e9)

    def test_finite_temperature_equilibrium_population(self) -> None:
        _, _, cold = thermal_spin_channel(1.0, 1.0, 1.0, 0.001, 10e9)
        _, _, warm = thermal_spin_channel(1.0, 1.0, 1.0, 4.0, 10e9)
        self.assertLess(cold["thermal_equilibrium_excited_population"],
                        warm["thermal_equilibrium_excited_population"])


class PartialDistinguishabilityTests(unittest.TestCase):
    def test_hong_ou_mandel_interference_scales_with_overlap(self) -> None:
        # Each node supplies a fixed H-polarized photon and a spectator spin |0>.
        local = np.zeros((4, 4), dtype=complex)
        local[0, 0] = 1.0
        joint = reorder_node_pairs(np.kron(local, local))
        optical = balanced_beamsplitter()
        basis, isometry = build_two_photon_isometry(optical)
        split_pair = (0, 2)
        row = basis.index(split_pair)

        p_indist, _ = pattern_spin_state(joint, optical, row, split_pair, 1.0, isometry)
        p_dist, _ = pattern_spin_state(joint, optical, row, split_pair, 0.0, isometry)
        p_half, _ = pattern_spin_state(joint, optical, row, split_pair, 0.5, isometry)
        self.assertAlmostEqual(p_indist, 0.0, places=12)
        self.assertAlmostEqual(p_dist, 0.5, places=12)
        self.assertAlmostEqual(p_half, 0.25, places=12)

    def test_all_output_patterns_sum_to_one_at_all_overlaps(self) -> None:
        config = synthetic_config()
        for overlap in (0.0, 0.25, 0.5, 0.9, 1.0):
            config["system_effects"]["photon_indistinguishability"] = overlap
            result = run_system_model(config)
            self.assertAlmostEqual(result["total_optical_probability_before_losses"], 1.0, places=10)


class SystemLossAndPolarizationTests(unittest.TestCase):
    def test_stage_and_detector_losses_are_applied_once(self) -> None:
        config = synthetic_config()
        result = run_system_model(config)
        eta_a = 0.8 * 0.9 * 0.95
        eta_b = 0.7 * 0.85 * 0.9
        eta_out = 0.9 * 0.8
        expected_pair_detection = eta_a * eta_b * eta_out**2
        self.assertAlmostEqual(
            result["two_photon_detection_probability_per_attempt"],
            expected_pair_detection,
            places=12
        )
        self.assertAlmostEqual(
            result["herald_probability_per_attempt"],
            0.25 * expected_pair_detection,
            places=12
        )
        self.assertAlmostEqual(result["aggregate"]["trace"], 1.0, places=12)

    def test_static_jones_rotation_preserves_optical_probability(self) -> None:
        config = synthetic_config()
        theta = 0.31
        rotation = np.array([
            [np.cos(theta), -np.sin(theta)],
            [np.sin(theta), np.cos(theta)]
        ], dtype=complex)
        config["system_effects"]["path_polarization_unitaries_2x2"] = encode_complex_array(
            np.stack([rotation, rotation.conj().T])
        )
        optical, _ = effective_optical_unitary(config)
        basis, lifted = build_two_photon_isometry(optical)
        self.assertEqual(len(basis), 10)
        np.testing.assert_allclose(lifted.conj().T @ lifted, np.eye(4), atol=1e-10)
        result = run_system_model(config)
        self.assertAlmostEqual(result["total_optical_probability_before_losses"], 1.0, places=10)

    def test_unreviewed_or_blank_template_remains_blocked(self) -> None:
        template = json.loads(
            (ROOT / "config" / "bosonic_spin_photon_interference_template.json")
            .read_text(encoding="utf-8")
        )
        with self.assertRaises(ProtocolInputError):
            run_system_model(template)


if __name__ == "__main__":
    unittest.main(verbosity=2)

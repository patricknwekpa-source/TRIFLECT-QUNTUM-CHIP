#!/usr/bin/env python3
"""Synthetic mathematical checks for the bosonic two-photon model."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.bosonic_spin_photon_interference import (
    ProtocolInputError,
    build_two_photon_isometry,
    fock_basis,
    pair_to_counts,
    pattern_index,
    run_protocol,
)
from simulations.spin_photon_heralding import encode_complex_array


def balanced_polarization_preserving_beamsplitter() -> np.ndarray:
    """50:50 path beamsplitter, preserving H/V; modes are [L_H,L_V,R_H,R_V]."""
    matrix = np.zeros((4, 4), dtype=complex)
    for polarization in range(2):
        matrix[polarization, polarization] = 1 / np.sqrt(2)
        matrix[polarization, 2 + polarization] = 1 / np.sqrt(2)
        matrix[2 + polarization, polarization] = 1 / np.sqrt(2)
        matrix[2 + polarization, 2 + polarization] = -1 / np.sqrt(2)
    return matrix


def synthetic_protocol_config() -> dict:
    """An idealized algebra fixture; its values are not TRIFLECT device inputs."""
    bell_spin_photon = np.array([1, 0, 0, 1], dtype=complex) / np.sqrt(2)
    local_state = np.outer(bell_spin_photon, bell_spin_photon.conj())
    target_psi_plus = np.array([0, 1, 1, 0], dtype=complex) / np.sqrt(2)
    patterns = {}
    for index, pair in enumerate(fock_basis()):
        counts = pair_to_counts(pair)
        accepted = counts in ((1, 1, 0, 0), (0, 0, 1, 1))
        row = {
            "photon_counts": list(counts),
            "accepted": accepted,
        }
        if accepted:
            row["spin_correction_4x4"] = encode_complex_array(np.eye(4))
        patterns[f"pattern_{index}"] = row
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
        "single_photon_mode_unitary_4x4": encode_complex_array(
            balanced_polarization_preserving_beamsplitter()
        ),
        "detector_patterns": patterns,
        "target_bell_state_vector": encode_complex_array(target_psi_plus)
    }


class BosonicInterferenceTests(unittest.TestCase):
    def test_two_photon_lift_is_isometric(self) -> None:
        rng = np.random.default_rng(619)
        raw = rng.normal(size=(4, 4)) + 1j * rng.normal(size=(4, 4))
        unitary, _ = np.linalg.qr(raw)
        _, lifted = build_two_photon_isometry(unitary)
        np.testing.assert_allclose(lifted.conj().T @ lifted, np.eye(4), atol=1e-12)

    def test_hong_ou_mandel_bunching_for_identical_polarization(self) -> None:
        basis, lifted = build_two_photon_isometry(
            balanced_polarization_preserving_beamsplitter()
        )
        probabilities = np.abs(lifted[:, 0]) ** 2  # input |A_H,B_H>
        left_h_pair = pattern_index((2, 0, 0, 0))
        right_h_pair = pattern_index((0, 0, 2, 0))
        split_h_pair = pattern_index((1, 0, 1, 0))
        self.assertAlmostEqual(float(probabilities[left_h_pair]), 0.5, places=12)
        self.assertAlmostEqual(float(probabilities[right_h_pair]), 0.5, places=12)
        self.assertAlmostEqual(float(probabilities[split_h_pair]), 0.0, places=12)
        self.assertAlmostEqual(float(probabilities.sum()), 1.0, places=12)
        self.assertEqual(len(basis), 10)

    def test_orthogonal_polarizations_do_not_show_full_hom_bunching(self) -> None:
        _, lifted = build_two_photon_isometry(
            balanced_polarization_preserving_beamsplitter()
        )
        probabilities = np.abs(lifted[:, 1]) ** 2  # input |A_H,B_V>
        basis = fock_basis()
        split_probability = 0.0
        for row, (mode_a, mode_b) in enumerate(basis):
            one_left = mode_a in (0, 1) and mode_b in (2, 3)
            one_right = mode_a in (2, 3) and mode_b in (0, 1)
            if one_left or one_right:
                split_probability += float(probabilities[row])
        self.assertAlmostEqual(split_probability, 0.5, places=12)

    def test_idealized_two_node_heralding_fixture(self) -> None:
        result = run_protocol(synthetic_protocol_config())
        self.assertAlmostEqual(result["total_output_probability"], 1.0, places=12)
        self.assertAlmostEqual(result["herald_probability_per_attempt"], 0.25, places=12)
        self.assertAlmostEqual(result["aggregate"]["bell_state_fidelity"], 1.0, places=12)
        self.assertAlmostEqual(result["aggregate"]["concurrence"], 1.0, places=12)
        self.assertAlmostEqual(result["aggregate"]["negativity"], 0.5, places=12)
        self.assertAlmostEqual(result["aggregate"]["trace"], 1.0, places=12)

    def test_incomplete_detector_basis_is_rejected(self) -> None:
        config = synthetic_protocol_config()
        config["detector_patterns"].pop("pattern_9")
        with self.assertRaises(ProtocolInputError):
            run_protocol(config)

    def test_unreviewed_protocol_is_rejected(self) -> None:
        template_path = ROOT / "config" / "bosonic_spin_photon_interference_template.json"
        config = json.loads(template_path.read_text(encoding="utf-8"))
        with self.assertRaises(ProtocolInputError):
            run_protocol(config)


if __name__ == "__main__":
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""Synthetic software tests for the TRIFLECT pre-fabrication platform."""
from __future__ import annotations
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.virtual_nanobeam_design import generate
from simulations.tensor_frame_transforms import (
    euler_xyz_rotation, rotate_rank2, rotate_rank3, rotate_rank4, validate_rotation
)
from tools.prefab_readiness import check


class NanobeamTests(unittest.TestCase):
    def test_symmetric_ordered_design_intent(self):
        result = generate(230, 48, 500, 220, 5, 3, 0.8)
        xs = [row["x_nm"] for row in result["holes"]]
        self.assertEqual(xs, sorted(xs))
        self.assertAlmostEqual(xs[0], -xs[-1])
        self.assertEqual(result["status"], "DESIGN_INTENT_NOT_MEASURED_NOT_FABRICATION_READY")

    def test_reject_nonphysical_dimensions(self):
        with self.assertRaises(ValueError):
            generate(100, 60, 500, 200, 4, 2)


class TensorTransformTests(unittest.TestCase):
    def test_identity_rotation_preserves_ranks(self):
        rng = np.random.default_rng(619)
        identity = np.eye(3)
        for shape, rotate in [
            ((3, 3), rotate_rank2), ((3, 3, 3), rotate_rank3),
            ((3, 3, 3, 3), rotate_rank4)
        ]:
            tensor = rng.normal(size=shape)
            np.testing.assert_allclose(rotate(tensor, identity), tensor, atol=1e-12)

    def test_rank2_rotation_preserves_eigenvalues(self):
        tensor = np.diag([2.0, 3.0, 5.0])
        rotation = euler_xyz_rotation(0.2, -0.4, 0.7)
        rotated = rotate_rank2(tensor, rotation)
        np.testing.assert_allclose(np.linalg.eigvalsh(rotated), [2, 3, 5], atol=1e-12)

    def test_reject_reflection_and_nonorthogonal(self):
        with self.assertRaises(ValueError):
            validate_rotation(np.diag([-1.0, 1.0, 1.0]))
        with self.assertRaises(ValueError):
            validate_rotation(np.eye(3) * 2)


class ReadinessTests(unittest.TestCase):
    def test_template_remains_blocked_and_no_fabrication_authority(self):
        config = json.loads((ROOT / "config/prefabrication_device_template.json").read_text())
        report = check(config, ROOT)
        self.assertEqual(report["status"], "BLOCKED_INCOMPLETE_EVIDENCE")
        self.assertFalse(report["simulation_executed"])
        self.assertFalse(report["fabrication_authorized"])
        self.assertTrue(all(row["status"] == "BLOCKED" for row in report["workstreams"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)

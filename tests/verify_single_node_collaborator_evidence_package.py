#!/usr/bin/env python3
"""Regression tests for the TRIFLECT collaborator evidence-package inventory."""
from __future__ import annotations

import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.validate_single_node_collaborator_evidence_package import (
    DEFAULT_MANIFEST,
    CollaboratorPackageError,
    validate_package,
)


class CollaboratorEvidencePackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(DEFAULT_MANIFEST.read_text(encoding="utf-8"))

    def test_current_bundle_is_internally_consistent_and_template_only(self) -> None:
        report = validate_package(self.manifest, ROOT)
        self.assertEqual(report["status"], "PASS_PACKAGE_INVENTORY_FOR_REVIEW")
        self.assertFalse(report["physical_measurements_present"])
        self.assertFalse(report["authorizations"]["physical_solver_authorized"])
        self.assertFalse(report["authorizations"]["fabrication_authorized"])
        self.assertEqual(report["starter_csv_count"], 5)
        self.assertEqual(report["physical_characterization_package_count"], 7)

    def test_rejects_a_measurement_claim(self) -> None:
        bad = copy.deepcopy(self.manifest)
        bad["not_device_measurements"] = False
        with self.assertRaises(CollaboratorPackageError):
            validate_package(bad, ROOT)

    def test_rejects_remote_entanglement_claim(self) -> None:
        bad = copy.deepcopy(self.manifest)
        bad["scope"]["remote_entanglement_demonstrated"] = True
        with self.assertRaises(CollaboratorPackageError):
            validate_package(bad, ROOT)

    def test_rejects_missing_inventory_artifact(self) -> None:
        bad = copy.deepcopy(self.manifest)
        bad["required_artifacts"].append("docs/does_not_exist_for_test.md")
        with self.assertRaises(CollaboratorPackageError):
            validate_package(bad, ROOT)

    def test_rejects_duplicate_artifact_path(self) -> None:
        bad = copy.deepcopy(self.manifest)
        bad["required_artifacts"].append(bad["required_artifacts"][0])
        with self.assertRaises(CollaboratorPackageError):
            validate_package(bad, ROOT)

    def test_rejects_a_populated_starter_csv(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            temp_root = Path(temp)
            needed = set(self.manifest["required_artifacts"])
            needed.update(self.manifest["single_node_starter_templates"].values())
            needed.add("data/physical_characterization/intake_v0_1.json")
            needed.update(self.manifest["required_incomplete_configuration_statuses"].keys())
            for relative in needed:
                source = ROOT / relative
                destination = temp_root / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)

            starter_relative = self.manifest["single_node_starter_templates"]["motion_trace"]
            starter = temp_root / starter_relative
            with starter.open("a", encoding="utf-8") as stream:
                stream.write("0,1,2,0.1\n")

            with self.assertRaises(CollaboratorPackageError):
                validate_package(self.manifest, temp_root)


if __name__ == "__main__":
    unittest.main(verbosity=2)

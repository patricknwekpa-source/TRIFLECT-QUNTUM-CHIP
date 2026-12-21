#!/usr/bin/env python3
"""Temporary-file tests for experimental-data integrity and provenance intake."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate_experimental_dataset import DatasetInputError, validate_manifest


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        raw = b"wavelength_nm,intensity_arb,sigma_arb\n619.0,0.82,0.01\n619.5,0.84,0.02\n"
        data_path = base / "spectrum.csv"
        data_path.write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        manifest = {
            "schema_version": "TRIFLECT_EXPERIMENTAL_DATASET_V0_1",
            "status": "RAW_DATA_CAPTURED",
            "classification": "EXPERIMENTAL_RAW_DATA_PENDING_REVIEW",
            "dataset_id": "TEST-001", "package": "cryogenic_snv_spectroscopy",
            "sample_id": "SYNTHETIC-SAMPLE", "measurement_date": "2026-12-21",
            "instrument": "synthetic instrument", "method": "synthetic method",
            "calibration_record": "synthetic calibration record",
            "measurement_conditions": {"temperature_K": 3.0},
            "data_file": "spectrum.csv", "expected_sha256": digest,
            "required_numeric_columns": ["wavelength_nm", "intensity_arb", "sigma_arb"],
            "uncertainty_columns": ["sigma_arb"],
            "units": {"wavelength_nm": "nm", "intensity_arb": "normalised", "sigma_arb": "normalised"}
        }
        manifest_path = base / "manifest.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        report = validate_manifest(manifest_path)
        assert report["status"] == "DATASET_VALIDATED_PENDING_QUALIFIED_REVIEW"
        assert report["row_count"] == 2
        assert report["column_summary"]["sigma_arb"]["column_role"] == "uncertainty"
        assert data_path.read_bytes() == raw, "Raw data must remain unchanged."

        manifest["expected_sha256"] = "0"*64
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        try:
            validate_manifest(manifest_path)
        except DatasetInputError:
            pass
        else:
            raise AssertionError("Tampered or incorrect file digest should be rejected.")
    print("PASS: experimental CSV schema, SHA-256 integrity and read-only intake.")
    print("The synthetic test does not create a measured TRIFLECT dataset.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

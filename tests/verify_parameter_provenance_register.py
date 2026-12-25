#!/usr/bin/env python3
"""Regression tests for the TRIFLECT parameter provenance register."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate_parameter_provenance_register import (
    REGISTER_PATH,
    ProvenanceRegisterError,
    validate_register,
    validate_register_data,
)


def expect_rejected(label: str, register: dict) -> None:
    try:
        validate_register_data(register, ROOT)
    except ProvenanceRegisterError:
        return
    raise AssertionError(f"Invalid provenance case was accepted: {label}")


def main() -> int:
    summary = validate_register()
    if summary["entries"] < 35:
        raise AssertionError("The prioritized provenance register unexpectedly lost coverage.")
    if summary["literature_entries"] < 5 or summary["synthetic_entries"] < 5:
        raise AssertionError("Literature and synthetic assumptions must remain separately represented.")

    source = json.loads(REGISTER_PATH.read_text(encoding="utf-8"))

    drift = copy.deepcopy(source)
    drift["entries"][0]["value"] = 620
    expect_rejected("source value drift", drift)

    measured = copy.deepcopy(source)
    measured["entries"][0]["classification"] = "MEASURED"
    expect_rejected("unsupported measured classification", measured)

    duplicate = copy.deepcopy(source)
    duplicate["entries"][1]["id"] = duplicate["entries"][0]["id"]
    expect_rejected("duplicate entry identifier", duplicate)

    missing_pointer = copy.deepcopy(source)
    missing_pointer["entries"][0]["json_pointer"] = "/not_a_real_parameter"
    expect_rejected("unresolved source pointer", missing_pointer)

    print("PASS: provenance register positive and negative tests.")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

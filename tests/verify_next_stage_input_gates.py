#!/usr/bin/env python3
"""Verify that next-stage TRIFLECT templates do not unlock unsupported models."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    command = [
        sys.executable,
        "tools/validate_next_stage_inputs.py",
        "--expect-template",
    ]
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "Next-stage template gate failed.\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )

    report = json.loads(result.stdout)
    assert report["status"] == "PASS_TEMPLATE_INTEGRITY_ONLY"
    assert report["simulation_executed"] is False
    assert len(report["reports"]) == 2
    assert all(row["model_authorized"] is False for row in report["reports"])
    assert all(row["result"] == "BLOCKED_AS_DESIGNED" for row in report["reports"])

    print("Next-stage input gates passed: transfer and protocol templates remain blocked.")
    print("No coupling efficiency, back-reflection, heralding probability or fidelity was generated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

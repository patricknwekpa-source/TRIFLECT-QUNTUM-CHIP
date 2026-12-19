#!/usr/bin/env python3
"""Verify the repository cannot mark its conceptual GDS as fabrication-ready."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    result = subprocess.run(
        [sys.executable, "tools/validate_fabrication_release.py", "--expect-blocked"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Fabrication release gate failed.\n{result.stdout}\n{result.stderr}")
    payload = json.loads(result.stdout)
    assert payload["status"] == "PASS_FAIL_CLOSED_FABRICATION_RELEASE_TEMPLATE"
    assert payload["simulation_executed"] is False
    print("PASS: fabrication release template is blocked without official PDK/GDS/DRC/LVS/approval evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Verify the 3-D Meep solvers refuse the unreviewed project templates."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(script: str, template: str) -> None:
    result = subprocess.run(
        [sys.executable, script, "--config", template, "--expect-blocked"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0 or "PASS_FAIL_CLOSED" not in result.stdout:
        raise RuntimeError(
            f"{script} did not preserve its fail-closed template gate.\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )


def main() -> int:
    run("simulations/diamond_nanobeam_cavity_3d.py", "config/diamond_cavity_fdtd_template.json")
    run("simulations/diamond_sin_transfer_3d.py", "config/diamond_sin_transfer_fdtd_template.json")
    print("PASS: 3-D cavity and diamond-to-SiN transfer solvers reject unreviewed templates.")
    print("No cavity Q/Purcell factor or coupler S-parameter was calculated from guessed inputs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

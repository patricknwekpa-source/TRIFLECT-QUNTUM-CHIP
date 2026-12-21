#!/usr/bin/env python3
"""Run the v8.6 gate fidelity, system robustness, DBR and release-gate checks."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args: str) -> None:
    result = subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(args)}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )


def main() -> int:
    run("simulations/quantum_gate_fidelity.py", "--expect-blocked")
    run("tests/verify_quantum_gate_fidelity.py")
    run("simulations/gate_realism_scaling.py", "--expect-blocked")
    run("tests/verify_gate_realism_scaling.py")
    run("simulations/system_robustness.py", "--expect-blocked")
    run("tests/verify_system_robustness.py")
    run("tests/verify_correlated_system_robustness.py")
    run("simulations/dbr_dispersive_tmm.py", "--expect-blocked")
    run("tests/verify_dbr_dispersive_tmm.py")
    run("tools/validate_fabrication_release.py", "--expect-blocked")
    run("tests/verify_fabrication_release_gate.py")
    print("PASS: gate fidelity realism, T1/T2, crosstalk, scale, fabrication yield, system uncertainty, DBR and release gates.")
    print("Synthetic model tests are mathematical benchmarks; physical input templates remain blocked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

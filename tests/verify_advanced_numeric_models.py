#!/usr/bin/env python3
"""Run the numeric-only tests for the quantum and AlN reduced-order engines."""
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
    run("simulations/spin_photon_heralding.py", "--expect-blocked")
    run("tests/verify_spin_photon_heralding.py")
    run("simulations/bosonic_spin_photon_interference.py", "--expect-blocked")
    run("tests/verify_bosonic_spin_photon_interference.py")
    run("simulations/triflect_heralded_gate_fidelity.py", "--expect-blocked")
    run("tests/verify_triflect_heralded_gate_fidelity.py")
    run("simulations/interconnect_architecture_comparison.py", "--expect-blocked")
    run("tests/verify_interconnect_architecture_comparison.py")
    run("simulations/triflect_system_performance.py", "--expect-blocked")
    run("tests/verify_triflect_system_performance.py")
    run("simulations/aln_piezo_optical_model.py", "--expect-blocked")
    run("tests/verify_aln_piezo_optical_model.py")
    run("simulations/sn_v_cavity_qed_input_output.py", "--expect-blocked")
    run("tests/verify_cavity_qed_input_output.py")
    print("PASS: entanglement, system-performance, heralded-gate, architecture-comparison, AlN and cavity-QED gates remain closed; synthetic quantum and tensor benchmarks pass.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

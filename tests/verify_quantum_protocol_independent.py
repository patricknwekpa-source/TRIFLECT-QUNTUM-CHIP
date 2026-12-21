#!/usr/bin/env python3
"""Independent permanent-based cross-checks for the two-photon Fock lift."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.bosonic_spin_photon_interference import build_two_photon_isometry, fock_basis


def permanent_two_by_two(matrix: np.ndarray) -> complex:
    return matrix[0, 0]*matrix[1, 1] + matrix[0, 1]*matrix[1, 0]


def reference_amplitude(unitary: np.ndarray, output_modes: tuple[int, int],
                        input_a: int, input_b: int) -> complex:
    rows = [output_modes[0], output_modes[1]]
    columns = [input_a, input_b]
    submatrix = unitary[np.ix_(rows, columns)]
    return permanent_two_by_two(submatrix) / np.sqrt(2.0 if rows[0] == rows[1] else 1.0)


def main() -> int:
    rng = np.random.default_rng(20261221)
    for _ in range(12):
        raw = rng.normal(size=(4, 4)) + 1j*rng.normal(size=(4, 4))
        unitary, _ = np.linalg.qr(raw)
        basis, lifted = build_two_photon_isometry(unitary)
        independent = np.zeros_like(lifted)
        for row, modes in enumerate(basis):
            for pol_a in range(2):
                for pol_b in range(2):
                    col = 2*pol_a + pol_b
                    independent[row, col] = reference_amplitude(unitary, modes, pol_a, 2+pol_b)
        np.testing.assert_allclose(lifted, independent, atol=2e-12, rtol=2e-12)
        np.testing.assert_allclose(independent.conj().T @ independent, np.eye(4), atol=2e-12)
    print("PASS: production Fock lift agrees with an independently assembled 2x2-permanent reference.")
    print("This verifies the bosonic linear-optics map, not a physical TRIFLECT experiment.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

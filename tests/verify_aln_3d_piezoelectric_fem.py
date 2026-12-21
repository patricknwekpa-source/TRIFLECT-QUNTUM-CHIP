#!/usr/bin/env python3
"""Synthetic algebraic tests for the 3-D layered piezoelectric FEM."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulations.aln_3d_piezoelectric_fem import PiezoFEMInputError, simulate


def isotropic_stiffness(young: float, poisson: float) -> list[list[float]]:
    lam = young*poisson/((1+poisson)*(1-2*poisson))
    mu = young/(2*(1+poisson))
    c = np.zeros((6,6))
    c[:3,:3] = lam
    np.fill_diagonal(c[:3,:3], lam+2*mu)
    c[3:,3:] = np.eye(3)*mu
    return c.tolist()


def fixture(voltage: float = 0.05) -> dict:
    return {
        "schema_version": "TRIFLECT_ALN_3D_PIEZOELECTRIC_FEM_V0_1",
        "status": "REVIEWED_ALN_3D_PIEZOELECTRIC_INPUT",
        "model_authorized": True,
        "coordinate_frame": "DEVICE_XYZ_RIGHT_HANDED",
        "beam": {"length_um": 20.0, "width_um": 4.0,
                 "elements_x": 3, "elements_y": 2, "elements_per_layer": 1},
        "layers": [
            {"layer_id": "passive", "material_id": "passive_material",
             "thickness_um": 0.5, "geometry_source_id": "synthetic"},
            {"layer_id": "active", "material_id": "aln_material",
             "thickness_um": 0.5, "geometry_source_id": "synthetic"}
        ],
        "active_piezo_layer_id": "active",
        "materials": {
            "passive_material": {
                "elastic_stiffness_CE_Pa_6x6": isotropic_stiffness(120e9, 0.25),
                "piezoelectric_stress_C_per_m2_3x6": np.zeros((3,6)).tolist(),
                "relative_permittivity_S_3x3": (9*np.eye(3)).tolist(),
                "density_kg_m3": 3200.0, "elastic_source": "synthetic",
                "piezoelectric_source": "synthetic", "dielectric_source": "synthetic"
            },
            "aln_material": {
                "elastic_stiffness_CE_Pa_6x6": isotropic_stiffness(300e9, 0.24),
                "piezoelectric_stress_C_per_m2_3x6": np.array([
                    [0,0,0,0,0,0], [0,0,0,0,0,0], [2.0,2.0,0,0,0,0]
                ]).tolist(),
                "relative_permittivity_S_3x3": (9*np.eye(3)).tolist(),
                "density_kg_m3": 3260.0, "elastic_source": "synthetic",
                "piezoelectric_source": "synthetic", "dielectric_source": "synthetic"
            }
        },
        "electrodes": {"voltage_V": voltage, "maximum_field_V_per_m": 1e7,
                       "geometry_source_id": "synthetic", "ideal_boundary_approximation_reviewed": True},
        "review": {
            "geometry_reviewed": True, "tensor_frame_reviewed": True,
            "material_data_reviewed": True, "electrode_boundary_reviewed": True,
            "reviewer_role": "synthetic unit test", "review_date": "2026-12-21",
            "review_record": "All values synthetic; verifies numerical contract only."
        }
    }


def main() -> int:
    one = simulate(fixture(0.05))
    two = simulate(fixture(0.10))
    assert one["status"] == "ALN_3D_COUPLED_PIEZOELECTRIC_FEM_COMPLETED"
    assert one["mesh"]["element_type"] == "8-node trilinear hexahedron"
    assert one["mesh"]["elements"] == 3*2*2
    a = np.asarray(one["response"]["mean_tip_displacement_xyz_um"])
    b = np.asarray(two["response"]["mean_tip_displacement_xyz_um"])
    assert np.linalg.norm(a) > 0
    np.testing.assert_allclose(b, 2*a, rtol=3e-6, atol=1e-12)
    assert one["response"]["maximum_electric_field_V_per_m"] > 0
    assert one["response"]["maximum_von_mises_stress_Pa"] >= 0
    assert one["response"]["first_mechanical_mode_Hz_CE_approximation"] > 0

    invalid = fixture()
    invalid["model_authorized"] = False
    try:
        simulate(invalid)
    except PiezoFEMInputError:
        pass
    else:
        raise AssertionError("Unreviewed FEM inputs must be rejected.")
    overfield = fixture()
    overfield["electrodes"]["voltage_V"] = 20.0
    try:
        simulate(overfield)
    except PiezoFEMInputError:
        pass
    else:
        raise AssertionError("Over-limit electric field must be rejected.")
    print("PASS: 3-D Hex8 coupled piezoelectric FEM, layered mesh, voltage linearity and fail-closed gates.")
    print("All inputs are synthetic; no TRIFLECT actuator measurement or device prediction is asserted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

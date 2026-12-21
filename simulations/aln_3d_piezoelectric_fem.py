#!/usr/bin/env python3
"""3-D coupled linear piezoelectric FEM for a layered TRIFLECT cantilever.

Eight-node trilinear hexahedral elements solve the coupled static linear
elastic/electrostatic system for a multilayer rectangular cantilever. Material
Voigt order is [xx, yy, zz, yz, xz, xy]; shear strains are engineering shear.

This is a finite-element model, not a complete packaged-device multiphysics
simulation: electrodes are ideal equipotential boundary planes, material
interfaces are perfectly bonded, and thermal, nonlinear, hysteretic, fluid,
optical and ferroelectric effects are outside scope. All geometry and tensors
must be reviewed, sourced, and expressed in the device coordinate frame.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import eigsh, spsolve

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "aln_3d_piezoelectric_fem_template.json"
DEFAULT_OUTPUT = ROOT / "results" / "aln_3d_piezoelectric_fem" / "summary.json"
EPSILON_0 = 8.8541878128e-12
GAUSS = (-1.0 / math.sqrt(3.0), 1.0 / math.sqrt(3.0))
NODE_SIGNS = np.asarray([
    [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
    [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
], dtype=float)


class PiezoFEMInputError(ValueError):
    """Raised when the reviewed coupled FEM inputs are incomplete or invalid."""


def validate_tensor(material: dict[str, Any], material_id: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    required = (
        "elastic_stiffness_CE_Pa_6x6",
        "piezoelectric_stress_C_per_m2_3x6",
        "relative_permittivity_S_3x3",
        "density_kg_m3",
        "elastic_source",
        "piezoelectric_source",
        "dielectric_source",
    )
    for field in required:
        if material.get(field) in (None, "", [], {}):
            raise PiezoFEMInputError(f"materials.{material_id}.{field} is required.")
    c = np.asarray(material["elastic_stiffness_CE_Pa_6x6"], dtype=float)
    e = np.asarray(material["piezoelectric_stress_C_per_m2_3x6"], dtype=float)
    eps_r = np.asarray(material["relative_permittivity_S_3x3"], dtype=float)
    rho = float(material["density_kg_m3"])
    if c.shape != (6, 6) or e.shape != (3, 6) or eps_r.shape != (3, 3):
        raise PiezoFEMInputError(f"materials.{material_id} tensor dimensions must be C(6,6), e(3,6), eps_r(3,3).")
    if not np.all(np.isfinite(c)) or not np.all(np.isfinite(e)) or not np.all(np.isfinite(eps_r)):
        raise PiezoFEMInputError(f"materials.{material_id} tensors must be finite.")
    if not np.allclose(c, c.T, atol=1e-8, rtol=1e-10):
        raise PiezoFEMInputError(f"materials.{material_id}.elastic stiffness must be symmetric.")
    if not np.allclose(eps_r, eps_r.T, atol=1e-10, rtol=1e-10):
        raise PiezoFEMInputError(f"materials.{material_id}.relative permittivity must be symmetric.")
    if float(np.linalg.eigvalsh(c).min()) <= 0:
        raise PiezoFEMInputError(f"materials.{material_id}.elastic stiffness must be positive definite.")
    if float(np.linalg.eigvalsh(eps_r).min()) <= 0:
        raise PiezoFEMInputError(f"materials.{material_id}.relative permittivity must be positive definite.")
    if not math.isfinite(rho) or rho <= 0:
        raise PiezoFEMInputError(f"materials.{material_id}.density_kg_m3 must be finite and positive.")
    return c, e, eps_r * EPSILON_0, rho


def shape_derivatives(xi: float, eta: float, zeta: float) -> np.ndarray:
    """Return dN/d(local coordinate) with shape (8,3)."""
    return np.asarray([
        [
            NODE_SIGNS[a, 0] * (1 + NODE_SIGNS[a, 1]*eta) * (1 + NODE_SIGNS[a, 2]*zeta) / 8,
            NODE_SIGNS[a, 1] * (1 + NODE_SIGNS[a, 0]*xi) * (1 + NODE_SIGNS[a, 2]*zeta) / 8,
            NODE_SIGNS[a, 2] * (1 + NODE_SIGNS[a, 0]*xi) * (1 + NODE_SIGNS[a, 1]*eta) / 8,
        ]
        for a in range(8)
    ], dtype=float)


def shape_values(xi: float, eta: float, zeta: float) -> np.ndarray:
    return np.asarray([
        (1 + NODE_SIGNS[a, 0]*xi)
        * (1 + NODE_SIGNS[a, 1]*eta)
        * (1 + NODE_SIGNS[a, 2]*zeta) / 8
        for a in range(8)
    ], dtype=float)


def build_strain_matrix(grad: np.ndarray) -> np.ndarray:
    """Map nodal xyz displacements to [xx,yy,zz,yz,xz,xy] strain."""
    b = np.zeros((6, 24), dtype=float)
    for node in range(8):
        gx, gy, gz = grad[node]
        col = 3 * node
        b[0, col] = gx
        b[1, col + 1] = gy
        b[2, col + 2] = gz
        b[3, col + 1] = gz
        b[3, col + 2] = gy
        b[4, col] = gz
        b[4, col + 2] = gx
        b[5, col] = gy
        b[5, col + 1] = gx
    return b


def validate_config(config: dict[str, Any]) -> tuple[dict[str, tuple[np.ndarray, np.ndarray, np.ndarray, float]], list[dict[str, Any]]]:
    if config.get("status") != "REVIEWED_ALN_3D_PIEZOELECTRIC_INPUT":
        raise PiezoFEMInputError("status must be REVIEWED_ALN_3D_PIEZOELECTRIC_INPUT.")
    if config.get("model_authorized") is not True:
        raise PiezoFEMInputError("model_authorized must be true after independent review.")
    review = config.get("review") or {}
    for key in ("geometry_reviewed", "tensor_frame_reviewed", "material_data_reviewed", "electrode_boundary_reviewed"):
        if review.get(key) is not True:
            raise PiezoFEMInputError(f"review.{key} must be true.")
    for key in ("reviewer_role", "review_date", "review_record"):
        if not review.get(key):
            raise PiezoFEMInputError(f"review.{key} is required.")
    if config.get("coordinate_frame") != "DEVICE_XYZ_RIGHT_HANDED":
        raise PiezoFEMInputError("coordinate_frame must be DEVICE_XYZ_RIGHT_HANDED.")
    beam = config.get("beam") or {}
    for key in ("length_um", "width_um", "elements_x", "elements_y", "elements_per_layer"):
        if beam.get(key) in (None, "", [], {}):
            raise PiezoFEMInputError(f"beam.{key} is required.")
    for key in ("length_um", "width_um"):
        value = float(beam[key])
        if not math.isfinite(value) or value <= 0:
            raise PiezoFEMInputError(f"beam.{key} must be finite and positive.")
    for key in ("elements_x", "elements_y", "elements_per_layer"):
        value = beam[key]
        if isinstance(value, bool) or int(value) != value or int(value) < 1:
            raise PiezoFEMInputError(f"beam.{key} must be a positive integer.")
    if int(beam["elements_x"]) * int(beam["elements_y"]) * int(beam["elements_per_layer"]) * len(config.get("layers") or []) > 2000:
        raise PiezoFEMInputError("Requested mesh exceeds the 2000-element safety limit for this dense-output screening solver.")
    materials_raw = config.get("materials")
    if not isinstance(materials_raw, dict) or not materials_raw:
        raise PiezoFEMInputError("materials must be a non-empty object.")
    materials = {key: validate_tensor(value, key) for key, value in materials_raw.items()}
    layers = config.get("layers")
    if not isinstance(layers, list) or len(layers) < 2:
        raise PiezoFEMInputError("layers must contain at least two perfectly bonded material layers.")
    layer_ids: set[str] = set()
    for index, layer in enumerate(layers):
        if not isinstance(layer, dict) or not layer.get("layer_id") or not layer.get("material_id"):
            raise PiezoFEMInputError(f"layers[{index}] requires layer_id and material_id.")
        if layer["layer_id"] in layer_ids:
            raise PiezoFEMInputError("layer_id values must be unique.")
        layer_ids.add(layer["layer_id"])
        if layer["material_id"] not in materials:
            raise PiezoFEMInputError(f"layers[{index}] references unknown material_id.")
        thickness = float(layer.get("thickness_um", 0))
        if not math.isfinite(thickness) or thickness <= 0:
            raise PiezoFEMInputError(f"layers[{index}].thickness_um must be finite and positive.")
        if not layer.get("geometry_source_id"):
            raise PiezoFEMInputError(f"layers[{index}].geometry_source_id is required.")
    active = config.get("active_piezo_layer_id")
    if active not in layer_ids:
        raise PiezoFEMInputError("active_piezo_layer_id must name one supplied layer.")
    active_material = layers[[layer["layer_id"] for layer in layers].index(active)]["material_id"]
    if np.linalg.norm(materials[active_material][1]) <= 0:
        raise PiezoFEMInputError("The active piezo layer must have a nonzero piezoelectric tensor.")
    voltage = float(config.get("electrodes", {}).get("voltage_V", float("nan")))
    max_field = float(config.get("electrodes", {}).get("maximum_field_V_per_m", float("nan")))
    active_thickness = float(layers[[layer["layer_id"] for layer in layers].index(active)]["thickness_um"]) * 1e-6
    if not math.isfinite(voltage) or not math.isfinite(max_field) or max_field <= 0:
        raise PiezoFEMInputError("Electrodes require finite voltage_V and positive maximum_field_V_per_m.")
    if abs(voltage) / active_thickness > max_field:
        raise PiezoFEMInputError("Nominal field across the active layer exceeds maximum_field_V_per_m.")
    return materials, layers


def simulate(config: dict[str, Any]) -> dict[str, Any]:
    materials, layers = validate_config(config)
    beam = config["beam"]
    nx, ny = int(beam["elements_x"]), int(beam["elements_y"])
    per_layer = int(beam["elements_per_layer"])
    length = float(beam["length_um"]) * 1e-6
    width = float(beam["width_um"]) * 1e-6
    total_thickness = sum(float(layer["thickness_um"]) for layer in layers) * 1e-6
    z_edges = [-total_thickness / 2]
    for layer in layers:
        z_edges.append(z_edges[-1] + float(layer["thickness_um"]) * 1e-6)
    z_values: list[float] = []
    z_layer_ids: list[int] = []
    for layer_index in range(len(layers)):
        segment = np.linspace(z_edges[layer_index], z_edges[layer_index + 1], per_layer + 1)
        if layer_index:
            segment = segment[1:]
        z_values.extend(segment.tolist())
        z_layer_ids.extend([layer_index] * per_layer)
    nz = len(z_values) - 1
    x_values = np.linspace(0.0, length, nx + 1)
    y_values = np.linspace(-width / 2, width / 2, ny + 1)
    node_count = (nx + 1) * (ny + 1) * (nz + 1)

    def node_id(i: int, j: int, k: int) -> int:
        return (i * (ny + 1) + j) * (nz + 1) + k

    coordinates = np.zeros((node_count, 3), dtype=float)
    for i, x in enumerate(x_values):
        for j, y in enumerate(y_values):
            for k, z in enumerate(z_values):
                coordinates[node_id(i, j, k)] = (x, y, z)

    kuu_rows: list[int] = []
    kuu_cols: list[int] = []
    kuu_vals: list[float] = []
    mass_rows: list[int] = []
    mass_cols: list[int] = []
    mass_vals: list[float] = []
    k_rows: list[int] = []
    k_cols: list[int] = []
    k_vals: list[float] = []
    elem_data: list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, list[tuple[np.ndarray, np.ndarray, float]]]] = []

    # Each Hex8 element uses 2x2x2 full integration.
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                nodes = np.asarray([
                    node_id(i, j, k), node_id(i+1, j, k),
                    node_id(i+1, j+1, k), node_id(i, j+1, k),
                    node_id(i, j, k+1), node_id(i+1, j, k+1),
                    node_id(i+1, j+1, k+1), node_id(i, j+1, k+1)
                ], dtype=int)
                xyz = coordinates[nodes]
                layer_index = z_layer_ids[k]
                layer = layers[layer_index]
                material_id = layer["material_id"]
                c_mat, e_mat, eps_mat, rho = materials[material_id]
                ke = np.zeros((32, 32), dtype=float)
                me = np.zeros((24, 24), dtype=float)
                quadrature_records = []
                for xi in GAUSS:
                    for eta in GAUSS:
                        for zeta in GAUSS:
                            deriv = shape_derivatives(xi, eta, zeta)
                            jac = xyz.T @ deriv
                            det_j = float(np.linalg.det(jac))
                            if det_j <= 0 or not math.isfinite(det_j):
                                raise PiezoFEMInputError("Invalid/nonpositive Hex8 Jacobian; check node order and geometry.")
                            grad = deriv @ np.linalg.inv(jac)
                            bmat = build_strain_matrix(grad)
                            nvals = shape_values(xi, eta, zeta)
                            grad_phi = grad.T
                            weight = det_j
                            kuu = bmat.T @ c_mat @ bmat * weight
                            kup = bmat.T @ e_mat.T @ grad_phi * weight
                            kpp = -(grad @ eps_mat @ grad.T) * weight
                            ke[:24, :24] += kuu
                            ke[:24, 24:] += kup
                            ke[24:, :24] += kup.T
                            ke[24:, 24:] += kpp
                            local_mass_scalar = rho * np.outer(nvals, nvals) * weight
                            for a in range(8):
                                for b in range(8):
                                    for component in range(3):
                                        me[3*a+component, 3*b+component] += local_mass_scalar[a, b]
                            quadrature_records.append((bmat, grad, weight))
                u_dofs = np.asarray([3*int(n)+component for n in nodes for component in range(3)], dtype=int)
                p_dofs = 3*node_count + nodes
                dofs = np.concatenate((u_dofs, p_dofs))
                rr, cc = np.nonzero(ke)
                k_rows.extend(dofs[rr].tolist())
                k_cols.extend(dofs[cc].tolist())
                k_vals.extend(ke[rr, cc].tolist())
                rr, cc = np.nonzero(ke[:24, :24])
                kuu_rows.extend(u_dofs[rr].tolist())
                kuu_cols.extend(u_dofs[cc].tolist())
                kuu_vals.extend(ke[rr, cc].tolist())
                rr, cc = np.nonzero(me)
                mass_rows.extend(u_dofs[rr].tolist())
                mass_cols.extend(u_dofs[cc].tolist())
                mass_vals.extend(me[rr, cc].tolist())
                elem_data.append((nodes, u_dofs, p_dofs, c_mat, e_mat, eps_mat, quadrature_records))

    total_dofs = 4 * node_count
    stiffness = coo_matrix((k_vals, (k_rows, k_cols)), shape=(total_dofs, total_dofs)).tocsr()
    mechanical_stiffness = coo_matrix((kuu_vals, (kuu_rows, kuu_cols)), shape=(3*node_count, 3*node_count)).tocsr()
    mass = coo_matrix((mass_vals, (mass_rows, mass_cols)), shape=(3*node_count, 3*node_count)).tocsr()

    fixed: dict[int, float] = {}
    # Mechanical clamp: every displacement component on x=0 is fixed.
    for i in (0,):
        for j in range(ny + 1):
            for k in range(nz + 1):
                n = node_id(i, j, k)
                for component in range(3):
                    fixed[3*n + component] = 0.0

    active_index = [layer["layer_id"] for layer in layers].index(config["active_piezo_layer_id"])
    active_bottom, active_top = z_edges[active_index], z_edges[active_index + 1]
    applied_voltage = float(config["electrodes"]["voltage_V"])
    interface_tolerance = max(total_thickness * 1e-9, 1e-15)
    bottom_nodes: set[int] = set()
    top_nodes: set[int] = set()
    for n, xyz in enumerate(coordinates):
        if abs(float(xyz[2]) - active_bottom) <= interface_tolerance:
            bottom_nodes.add(n)
        if abs(float(xyz[2]) - active_top) <= interface_tolerance:
            top_nodes.add(n)
    if not bottom_nodes or not top_nodes:
        raise PiezoFEMInputError("Could not locate the active-layer electrode planes in the mesh.")
    for n in bottom_nodes:
        fixed[3*node_count + n] = 0.0
    for n in top_nodes:
        fixed[3*node_count + n] = applied_voltage

    fixed_ids = np.asarray(sorted(fixed), dtype=int)
    fixed_values = np.asarray([fixed[index] for index in fixed_ids], dtype=float)
    all_ids = np.arange(total_dofs, dtype=int)
    free_ids = np.setdiff1d(all_ids, fixed_ids, assume_unique=True)
    rhs = np.zeros(total_dofs, dtype=float)
    rhs_free = rhs[free_ids] - stiffness[free_ids][:, fixed_ids] @ fixed_values
    reduced = stiffness[free_ids][:, free_ids].tocsc()
    try:
        solution_free = spsolve(reduced, rhs_free)
    except Exception as exc:
        raise PiezoFEMInputError(f"Coupled electro-mechanical sparse solve failed: {exc}") from exc
    if not np.all(np.isfinite(solution_free)):
        raise PiezoFEMInputError("Coupled electro-mechanical solution contains non-finite values.")
    solution = np.zeros(total_dofs, dtype=float)
    solution[fixed_ids] = fixed_values
    solution[free_ids] = solution_free
    displacement = solution[:3*node_count].reshape(node_count, 3)
    potential = solution[3*node_count:]

    max_field = 0.0
    max_strain = 0.0
    max_von_mises = 0.0
    for nodes, u_dofs, p_dofs, c_mat, e_mat, eps_mat, qrecords in elem_data:
        local_u = solution[u_dofs]
        local_phi = solution[p_dofs]
        for bmat, grad, weight in qrecords:
            strain = bmat @ local_u
            grad_phi = grad.T @ local_phi
            field = -grad_phi
            stress = c_mat @ strain + e_mat.T @ grad_phi
            sx, sy, sz, tyz, txz, txy = stress
            von_mises = math.sqrt(max(
                0.0,
                0.5*((sx-sy)**2 + (sy-sz)**2 + (sz-sx)**2)
                + 3.0*(tyz**2 + txz**2 + txy**2)
            ))
            max_field = max(max_field, float(np.linalg.norm(field)))
            max_strain = max(max_strain, float(np.linalg.norm(strain)))
            max_von_mises = max(max_von_mises, von_mises)

    tip_nodes = np.asarray([
        node_id(nx, j, k) for j in range(ny + 1) for k in range(nz + 1)
    ], dtype=int)
    tip_mean = np.mean(displacement[tip_nodes], axis=0)
    max_displacement = np.linalg.norm(displacement, axis=1).max()

    # Linear mechanical modal estimate using C^E and fixed-root mechanics.
    # Piezoelectric dynamic feedback is not assembled into this eigenproblem.
    mechanical_fixed = np.asarray([
        3*node_id(0, j, k)+component
        for j in range(ny+1) for k in range(nz+1) for component in range(3)
    ], dtype=int)
    mechanical_free = np.setdiff1d(np.arange(3*node_count), mechanical_fixed)
    kff = mechanical_stiffness[mechanical_free][:, mechanical_free].tocsr()
    mff = mass[mechanical_free][:, mechanical_free].tocsr()
    first_mode_hz = None
    try:
        eigenvalue = float(eigsh(kff, k=1, M=mff, which="SM", return_eigenvectors=False, tol=1e-7)[0])
        if math.isfinite(eigenvalue) and eigenvalue > 0:
            first_mode_hz = math.sqrt(eigenvalue) / (2*math.pi)
    except Exception:
        first_mode_hz = None

    return {
        "status": "ALN_3D_COUPLED_PIEZOELECTRIC_FEM_COMPLETED",
        "model_scope": "3-D Hex8 coupled linear piezoelectric/electrostatic static FEM with perfectly bonded layered solids and ideal equipotential electrode planes",
        "mesh": {
            "element_type": "8-node trilinear hexahedron",
            "elements": nx*ny*nz,
            "nodes": node_count,
            "elements_x": nx,
            "elements_y": ny,
            "elements_z": nz,
            "layers": len(layers),
            "quadrature": "2x2x2 Gauss integration"
        },
        "operating_point": {
            "applied_voltage_V": applied_voltage,
            "nominal_active_layer_field_V_per_m": abs(applied_voltage)/(active_top-active_bottom),
            "total_stack_thickness_um": total_thickness*1e6
        },
        "response": {
            "mean_tip_displacement_xyz_um": (tip_mean*1e6).tolist(),
            "maximum_nodal_displacement_um": float(max_displacement*1e6),
            "maximum_electric_field_V_per_m": max_field,
            "maximum_engineering_strain_norm": max_strain,
            "maximum_von_mises_stress_Pa": max_von_mises,
            "first_mechanical_mode_Hz_CE_approximation": first_mode_hz
        },
        "material_sources": {
            material_id: {
                key: material[key] for key in
                ("elastic_source", "piezoelectric_source", "dielectric_source")
            } for material_id, material in config["materials"].items()
        },
        "limitations": [
            "Linear, small-strain, quasistatic piezoelectric coupling; no nonlinear response, hysteresis, dielectric breakdown or time-domain electromechanics.",
            "Electrodes are ideal potential boundary planes; their finite conductivity, thickness, stress, fringe fields and Joule heating are omitted.",
            "Layer interfaces are perfectly bonded; delamination, residual stress, roughness and fabrication defects are omitted.",
            "All tensors must already be rotated into the right-handed device XYZ frame; this solver does not infer crystal orientation transformations.",
            "The mechanical eigenfrequency uses the C^E elastic stiffness without piezoelectric dynamic feedback; it is a screening mode estimate.",
            "The model is a layered cantilever subsystem, not a complete 3-D wafer/chip optical-quantum simulation.",
            "A mesh convergence study and comparison against calibrated displacement/resonance measurements are required before device-specific claims."
        ]
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expect-blocked", action="store_true")
    args = parser.parse_args()
    raw = args.config.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        report = simulate(json.loads(raw.decode("utf-8")))
    except (PiezoFEMInputError, KeyError, TypeError, ValueError) as exc:
        if args.expect_blocked:
            print(json.dumps({"status": "PASS_FAIL_CLOSED_ALN_3D_FEM_TEMPLATE",
                              "configuration_sha256": digest, "simulation_executed": False,
                              "reason": str(exc)}, indent=2))
            return 0
        print(json.dumps({"status": "BLOCKED_INCOMPLETE_ALN_3D_FEM_INPUT",
                          "configuration_sha256": digest, "reason": str(exc)}, indent=2))
        return 2
    if args.expect_blocked:
        raise SystemExit("Expected the AlN 3-D coupled FEM template to remain blocked.")
    report["configuration_sha256"] = digest
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

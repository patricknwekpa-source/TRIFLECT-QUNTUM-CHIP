#!/usr/bin/env python3
"""Rotate second-, third- and fourth-rank Cartesian tensors between frames.

Rotation convention: R maps crystal-frame vector components to device-frame
components, v_device = R @ v_crystal. Inputs are full Cartesian tensors; callers
must expand contracted Voigt tensors using a documented convention first.
"""
from __future__ import annotations
import numpy as np


def validate_rotation(rotation: np.ndarray, atol: float = 1e-8) -> np.ndarray:
    r = np.asarray(rotation, dtype=float)
    if r.shape != (3, 3) or not np.all(np.isfinite(r)):
        raise ValueError("Rotation must be a finite 3x3 matrix.")
    if not np.allclose(r.T @ r, np.eye(3), atol=atol):
        raise ValueError("Rotation matrix must be orthonormal.")
    if not np.isclose(np.linalg.det(r), 1.0, atol=atol):
        raise ValueError("Rotation matrix must be proper (determinant +1).")
    return r


def rotate_rank2(tensor: np.ndarray, rotation: np.ndarray) -> np.ndarray:
    t = np.asarray(tensor, dtype=float)
    r = validate_rotation(rotation)
    if t.shape != (3, 3):
        raise ValueError("Rank-2 tensor must have shape (3,3).")
    return np.einsum("ia,jb,ab->ij", r, r, t)


def rotate_rank3(tensor: np.ndarray, rotation: np.ndarray) -> np.ndarray:
    t = np.asarray(tensor, dtype=float)
    r = validate_rotation(rotation)
    if t.shape != (3, 3, 3):
        raise ValueError("Rank-3 tensor must have shape (3,3,3).")
    return np.einsum("ia,jb,kc,abc->ijk", r, r, r, t)


def rotate_rank4(tensor: np.ndarray, rotation: np.ndarray) -> np.ndarray:
    t = np.asarray(tensor, dtype=float)
    r = validate_rotation(rotation)
    if t.shape != (3, 3, 3, 3):
        raise ValueError("Rank-4 tensor must have shape (3,3,3,3).")
    return np.einsum("ia,jb,kc,ld,abcd->ijkl", r, r, r, r, t)


def euler_xyz_rotation(alpha_rad: float, beta_rad: float, gamma_rad: float) -> np.ndarray:
    """Return active Rz(gamma) Ry(beta) Rx(alpha), mapping crystal to device."""
    ca, sa = np.cos(alpha_rad), np.sin(alpha_rad)
    cb, sb = np.cos(beta_rad), np.sin(beta_rad)
    cg, sg = np.cos(gamma_rad), np.sin(gamma_rad)
    rx = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
    ry = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    rz = np.array([[cg, -sg, 0], [sg, cg, 0], [0, 0, 1]])
    return validate_rotation(rz @ ry @ rx)

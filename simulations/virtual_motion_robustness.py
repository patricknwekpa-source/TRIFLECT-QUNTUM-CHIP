#!/usr/bin/env python3
"""Synthetic-only motion ablation and fixed-calibration CZ sensitivity.

Uses the existing one-port SnV reflection benchmark. This is not a physical
solver, device prediction, tolerance distribution or fabrication approval.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

try:
    from simulations.layer2_virtual_gate_benchmark import (
        DEFAULT_CONFIG, TARGET_CZ, Z_CONTROL, _reflection_pair,
        optimize_cz_detuning, validate_config,
    )
except ModuleNotFoundError:
    from layer2_virtual_gate_benchmark import (
        DEFAULT_CONFIG, TARGET_CZ, Z_CONTROL, _reflection_pair,
        optimize_cz_detuning, validate_config,
    )

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "results" / "virtual_motion_robustness"
STATUS = "SYNTHETIC_FIXED_CALIBRATION_SCREEN_NOT_DEVICE_PERFORMANCE"
VISIBILITIES = (0.90, 0.95, 0.98, 0.99, 0.995, 1.0)
DETUNING_ERRORS = (-0.10, -0.05, -0.025, 0.0, 0.025, 0.05, 0.10)
LOSS_RATIOS = (0.0, 0.02, 0.05, 0.10)


def local_correction(amplitudes: np.ndarray) -> np.ndarray:
    """Remove global and two local phases, never the entangling phase."""
    p = np.angle(amplitudes)
    return np.exp(1j * np.array([-p[0], -p[1], -p[2], p[0]-p[1]-p[2]]))


def amplitudes_at(rates: dict, detuning0: float, detuning1: float) -> np.ndarray:
    return np.array([*_reflection_pair(detuning0, rates),
                     *_reflection_pair(detuning1, rates)], dtype=complex)


def metrics(amplitudes: np.ndarray, correction: np.ndarray, visibility: float) -> dict:
    amplitudes = np.asarray(amplitudes, dtype=complex)
    correction = np.asarray(correction, dtype=complex)
    if (amplitudes.shape != (4,) or not np.isfinite(amplitudes).all()
            or np.any(np.abs(amplitudes) > 1+1e-10)
            or np.any(np.abs(amplitudes) < 1e-12)):
        raise ValueError("Expected four finite, nonzero, contractive reflection amplitudes.")
    if correction.shape != (4,) or not np.allclose(np.abs(correction), 1, atol=1e-12, rtol=0):
        raise ValueError("Expected unit-modulus phase correction.")
    if not np.isclose(correction[0]*correction[3], correction[1]*correction[2], atol=1e-12, rtol=0):
        raise ValueError("Correction must be local; an entangling correction is not permitted.")
    if not math.isfinite(visibility) or not 0 <= visibility <= 1:
        raise ValueError("Visibility must lie in [0, 1].")
    k = np.diag(amplitudes * correction)
    kraus = (math.sqrt((1+visibility)/2)*k,
             math.sqrt((1-visibility)/2)*(Z_CONTROL @ k))
    effect = sum(x.conj().T @ x for x in kraus)
    trace = float(np.trace(effect).real)
    overlap = float(sum(abs(np.trace(TARGET_CZ.conj().T @ x))**2 for x in kraus))
    basis = np.diag(effect).real
    independent = bool(np.ptp(basis) <= 1e-10)
    phase = float(np.angle(amplitudes[0]*amplitudes[3]*amplitudes[1].conjugate()*amplitudes[2].conjugate()))
    process = overlap/(4*trace)
    weighted = (trace+overlap)/(5*trace)
    return {
        "nonlocal_phase_deg": math.degrees(phase),
        "cz_phase_error_abs_deg": abs(math.degrees(np.angle(np.exp(1j*(phase-math.pi))))),
        "conditional_choi_process_fidelity": process,
        "success_weighted_average_gate_fidelity": weighted,
        "mean_accepted_reflection_probability": trace/4,
        "min_basis_accepted_reflection_probability": float(min(basis)),
        "max_basis_accepted_reflection_probability": float(max(basis)),
        "success_is_input_state_independent": independent,
        "conventional_cptp_average_gate_fidelity": weighted if independent else None,
    }


def build_report(config: dict, config_sha256: str) -> tuple[dict,list[dict]]:
    validated = validate_config(config)
    rates = dict(validated["rates"])
    visibility = validated["visibility"]
    nominal_detuning = optimize_cz_detuning(rates)
    nominal_amp = amplitudes_at(rates, -nominal_detuning, nominal_detuning)
    correction = local_correction(nominal_amp)
    nominal = metrics(nominal_amp, correction, visibility)
    # An ablation of this mechanism, not a competing interconnect design.
    # Recompute best branch-local phase correction to remove a trivial mismatch.
    static_amp = amplitudes_at(rates, 0.0, 0.0)
    static = metrics(static_amp, local_correction(static_amp), visibility)
    loss_nominal = rates["kappa_internal_rad_per_s"]/rates["kappa_external_rad_per_s"]
    grid = []
    for loss in sorted(set(LOSS_RATIOS + (loss_nominal,))):
        changed = dict(rates)
        changed["kappa_internal_rad_per_s"] = loss*rates["kappa_external_rad_per_s"]
        for drift in DETUNING_ERRORS:
            d = nominal_detuning*(1+drift)
            amp = amplitudes_at(changed, -d, d)
            for v in sorted(set(VISIBILITIES + (visibility,))):
                grid.append({"internal_external_loss_ratio":loss,
                             "detuning_scale_error_fraction":drift,
                             "structural_visibility":v,
                             **metrics(amp, correction, v)})
    report = {
        "schema_version":"TRIFLECT_VIRTUAL_MOTION_ROBUSTNESS_V1",
        "status":STATUS,
        "not_measured_device_data":True,
        "not_calibrated_device_data":True,
        "fabrication_authorized":False,
        "physical_solver_authorized":False,
        "source_configuration_sha256":config_sha256,
        "source_kernel_sha256":hashlib.sha256((ROOT/"simulations/sn_v_cavity_qed_input_output.py").read_bytes()).hexdigest(),
        "source_benchmark_sha256":hashlib.sha256((ROOT/"simulations/layer2_virtual_gate_benchmark.py").read_bytes()).hexdigest(),
        "nominal_detuning_rad_per_s":nominal_detuning,
        "nominal_visibility":visibility,
        "nominal_loss_ratio":loss_nominal,
        "fixed_local_correction_real_imag":[[float(z.real),float(z.imag)] for z in correction],
        "motion_enabled_nominal":nominal,
        "motion_removed_static_ablation":static,
        "grid_points":len(grid),
        "grid_summary":{
            "min_success_weighted_fidelity":min(r["success_weighted_average_gate_fidelity"] for r in grid),
            "max_success_weighted_fidelity":max(r["success_weighted_average_gate_fidelity"] for r in grid),
            "min_mean_accepted_reflection":min(r["mean_accepted_reflection_probability"] for r in grid),
            "max_mean_accepted_reflection":max(r["mean_accepted_reflection_probability"] for r in grid),
        },
        "interpretation": [
            "All rates, motion and branch coherence are synthetic; the nominal detuning is phase-matched, not mechanically calibrated.",
            "Moving scenarios reuse the same nominal detuning and local phase correction; only listed parameters vary.",
            "Static ablation gives both control branches the same zero detuning with its own local correction; it is not a full alternative architecture.",
            "Grid extrema are scenario bounds, not confidence intervals, fabrication yield, or a guaranteed gate specification.",
            "Mean accepted reflection is not end-to-end herald probability. State-dependent success invalidates an unconditional deterministic CPTP interpretation.",
            "No physical solver, measurement, fabrication or independent-review gates are changed."
        ],
    }
    return report,grid


def write_plot(rows: list[dict], path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    losses=sorted({r["internal_external_loss_ratio"] for r in rows})
    vis=sorted({r["structural_visibility"] for r in rows})
    drift=sorted({r["detuning_scale_error_fraction"] for r in rows})
    lookup={(r["internal_external_loss_ratio"],r["structural_visibility"],
             r["detuning_scale_error_fraction"]):r for r in rows}
    fig,axes=plt.subplots(2,len(losses),figsize=(15,6.8),layout="constrained",squeeze=False)
    for j,loss in enumerate(losses):
        for i,(metric,title,vmin,vmax) in enumerate([
            ("success_weighted_average_gate_fidelity","Success-weighted CZ fidelity (%)",95,100),
            ("mean_accepted_reflection_probability","Accepted reflection (%)",88,100)]):
            z=np.array([[100*lookup[loss,v,d][metric] for d in drift] for v in vis])
            ax=axes[i,j]
            vmin=min(vmin,math.floor(100*min(r[metric] for r in rows)))
            ax.imshow(z,origin="lower",aspect="auto",vmin=vmin,vmax=vmax,cmap="viridis")
            ax.set_xticks(range(len(drift)),[f"{100*d:g}" for d in drift],rotation=45)
            ax.set_yticks(range(len(vis)),[f"{100*v:g}" for v in vis] if j==0 else [])
            if i==0: ax.set_title(f"Internal/external loss = {loss:.2f}")
            if i==1: ax.set_xlabel("Detuning error (%)")
            if j==0: ax.set_ylabel("Visibility (%)")
            for a in range(len(vis)):
                for b in range(len(drift)):
                    color="black" if (z[a,b]-vmin)/(vmax-vmin)>.55 else "white"
                    ax.text(b,a,f"{z[a,b]:.1f}",ha="center",va="center",color=color,fontsize=7)
    # Shared row-scale legends, one per physical metric.
    fig.colorbar(axes[0,0].images[0],ax=list(axes[0,:]),label="Success-weighted CZ fidelity (%)",shrink=.8)
    fig.colorbar(axes[1,0].images[0],ax=list(axes[1,:]),label="Mean accepted reflection (%)",shrink=.8)
    fig.suptitle("TRIFLECT synthetic fixed-calibration robustness — NOT DEVICE PERFORMANCE",fontweight="bold")
    with matplotlib.rc_context({"svg.hashsalt":"triflect_virtual_motion_robustness_v1","svg.fonttype":"none"}):
        fig.savefig(path,metadata={"Date":None} if path.suffix==".svg" else None)
    plt.close(fig)


def main() -> int:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,default=DEFAULT_CONFIG)
    p.add_argument("--output-dir",type=Path,default=DEFAULT_OUTPUT)
    args=p.parse_args()
    raw=args.config.read_bytes()
    report,grid=build_report(json.loads(raw),hashlib.sha256(raw).hexdigest())
    args.output_dir.mkdir(parents=True,exist_ok=True)
    (args.output_dir/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    with (args.output_dir/"scenarios.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(grid[0]))
        writer.writeheader()
        writer.writerows(grid)
    write_plot(grid,args.output_dir/"robustness.svg")
    print(json.dumps(report,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())

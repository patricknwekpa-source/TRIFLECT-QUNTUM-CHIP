#!/usr/bin/env python3
"""TRIFLECT v8 first-priority sensitivity studies.

Includes ideal planar DBR angular/polarisation response, seeded independent
layer-thickness error screening, and a scalar 2-D transverse Helmholtz estimate.
These are simplified models, not full-vector Maxwell, a 3-D cavity, an AlN
electromechanical model, a quantum-protocol simulation, or measured data.
"""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
import numpy as np
from scipy.sparse import diags, eye, kron
from scipy.sparse.linalg import eigsh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def main() -> None:
    parser = argparse.ArgumentParser(description="Run TRIFLECT v8 sensitivity studies")
    parser.add_argument("--output-dir", default=str(Path(__file__).resolve().parents[1] / "results" / "v8_sensitivity"))
    parser.add_argument("--mc-samples", type=int, default=2000)
    args = parser.parse_args()
    if args.mc_samples < 100:
        raise SystemExit("--mc-samples must be at least 100")
    out = Path(args.output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    # v6/v7 starting assumptions; not material measurements.
    lam0 = 619.0
    n_diamond, n_sio2, n_ta2o5, n_sin = 2.41, 1.457, 2.12, 2.04
    pairs = 12
    quarter = [lam0 / (4*n_sio2), lam0 / (4*n_ta2o5)]
    layer_n = np.array([n_sio2, n_ta2o5] * pairs, dtype=float)
    layer_d = np.array(quarter * pairs, dtype=float)

    def q_admittance(n: float, theta: float, pol: str) -> float:
        c = float(np.cos(theta))
        return n*c if pol == "TE" else n/c

    def dbrr(lam_nm: float, angle_deg: float = 0.0, pol: str = "TE",
             thickness_nm: np.ndarray | None = None) -> float:
        if pol not in ("TE", "TM"):
            raise ValueError("pol must be TE or TM")
        ds = layer_d if thickness_nm is None else np.asarray(thickness_nm, dtype=float)
        theta0 = np.deg2rad(angle_deg)
        invariant = n_diamond * np.sin(theta0)
        theta_layers = np.arcsin(np.clip(invariant/layer_n, -1.0, 1.0))
        theta_exit = np.arcsin(np.clip(invariant/n_sio2, -1.0, 1.0))
        q0 = q_admittance(n_diamond, theta0, pol)
        qs = q_admittance(n_sio2, theta_exit, pol)
        M = np.eye(2, dtype=complex)
        for n, d, th in zip(layer_n, ds, theta_layers):
            q = q_admittance(float(n), float(th), pol)
            delta = 2*np.pi*n*d*np.cos(th)/lam_nm
            layer = np.array([[np.cos(delta), 1j*np.sin(delta)/q],
                              [1j*q*np.sin(delta), np.cos(delta)]], dtype=complex)
            M = M @ layer
        B = M[0,0] + M[0,1]*qs
        C = M[1,0] + M[1,1]*qs
        r = (q0*B-C)/(q0*B+C)
        return float(abs(r)**2)

    # Study 1: incidence angle and polarisation at 619 nm.
    angle_rows = []
    for angle in [0, 5, 10, 15, 20, 25, 30]:
        for pol in ["TE", "TM"]:
            angle_rows.append({
                "incidence_angle_deg": angle, "polarization": pol,
                "reflectance_at_619_pct": 100*dbrr(lam0, angle, pol),
                "model_scope": "lossless isotropic planar TMM; constant n; incidence from diamond"
            })
    with (out/"dbr_angle_polarization_sweep.csv").open("w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=angle_rows[0].keys()); w.writeheader(); w.writerows(angle_rows)

    # Study 2: independent layer errors. Sigma values are analyst-selected scenarios,
    # not coating-process statistics or claimed fabrication tolerances.
    rng=np.random.default_rng(20261219)
    mc_rows=[]
    for sigma in [0.5, 1.0, 2.0]:
        vals=np.array([100*dbrr(lam0,0,"TE",layer_d+rng.normal(0,sigma,size=layer_d.size))
                       for _ in range(args.mc_samples)])
        mc_rows.append({
            "independent_layer_thickness_sigma_nm": sigma,
            "samples": args.mc_samples,
            "mean_reflectance_pct": float(np.mean(vals)),
            "median_reflectance_pct": float(np.median(vals)),
            "p05_reflectance_pct": float(np.percentile(vals,5)),
            "p95_reflectance_pct": float(np.percentile(vals,95)),
            "fraction_above_99_9_pct": float(100*np.mean(vals>=99.9)),
            "random_seed": 20261219,
            "model_scope": "independent Gaussian layer errors; sigma is a scenario, not a process specification"
        })
    with (out/"dbr_layer_error_monte_carlo.csv").open("w", newline="", encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=mc_rows[0].keys()); w.writeheader(); w.writerows(mc_rows)

    # Study 3: scalar 2-D transverse Helmholtz eigenproblem. This is a scalar
    # approximation, not a full-vector anisotropic Maxwell eigenmode calculation.
    def scalar_2d_modes(width_nm: float, height_nm: float, step_nm: float,
                        domain_x_um: float=2.4, domain_z_um: float=1.8,
                        max_modes: int=6) -> list[float]:
        nx=int(round(domain_x_um*1000/step_nm))+1
        nz=int(round(domain_z_um*1000/step_nm))+1
        x=np.linspace(-domain_x_um*.5e-6, domain_x_um*.5e-6, nx)
        z=np.linspace(-domain_z_um*.5e-6, domain_z_um*.5e-6, nz)
        dx,dz=x[1]-x[0],z[1]-z[0]
        xx,zz=np.meshgrid(x,z,indexing="xy")
        n=np.full((nz,nx),n_sio2,dtype=float)
        core=(np.abs(xx)<=width_nm*.5e-9)&(np.abs(zz)<=height_nm*.5e-9)
        n[core]=n_sin
        ni=n[1:-1,1:-1]
        nzi,nxi=ni.shape
        k0=2*np.pi/(lam0*1e-9)
        tx,tz=1/dx**2,1/dz**2
        lx=diags([np.full(nxi-1,tx),np.full(nxi,-2*tx),np.full(nxi-1,tx)],[-1,0,1],format="csr")
        lz=diags([np.full(nzi-1,tz),np.full(nzi,-2*tz),np.full(nzi-1,tz)],[-1,0,1],format="csr")
        lap=kron(eye(nzi,format="csr"),lx,format="csr")+kron(lz,eye(nxi,format="csr"),format="csr")
        A=lap+diags(k0**2*ni.ravel()**2,0,format="csr")
        vals=eigsh(A,k=max_modes,which="LA",return_eigenvectors=False,tol=2e-7)
        vals=np.sort(vals)[::-1]
        neff=np.sqrt(np.maximum(vals,0))/k0
        return [float(v) for v in neff if v>n_sio2+1e-5]

    mesh_rows=[]
    for step in [30.0,20.0,15.0,10.0]:
        modes=scalar_2d_modes(300.0,120.0,step)
        mesh_rows.append({
            "grid_step_nm":step,"fundamental_neff":modes[0] if modes else None,
            "scalar_bound_mode_count":len(modes),
            "higher_order_neff":modes[1] if len(modes)>1 else None,
            "model_scope":"scalar 2-D transverse Helmholtz; rectangular isotropic cross-section; Dirichlet boundary"
        })
    with (out/"waveguide_2d_mesh_convergence.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=mesh_rows[0].keys()); w.writeheader(); w.writerows(mesh_rows)

    width_rows=[]
    for width in [220,260,300,340,380,420,460,500]:
        modes=scalar_2d_modes(float(width),120.0,20.0)
        width_rows.append({
            "core_width_nm":width,"core_height_nm":120.0,
            "fundamental_neff":modes[0] if modes else None,
            "scalar_bound_mode_count":len(modes),
            "higher_order_neff":modes[1] if len(modes)>1 else None,
            "model_scope":"scalar 2-D transverse Helmholtz at 20 nm grid; not full-vector Maxwell"
        })
    with (out/"waveguide_2d_cross_section_sweep.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=width_rows[0].keys()); w.writeheader(); w.writerows(width_rows)

    # SVG and PNG plots for review.
    angles=np.array([0,5,10,15,20,25,30],dtype=float)
    plt.figure(figsize=(7.4,4.5))
    for pol in ["TE","TM"]:
        plt.plot(angles,[100*dbrr(lam0,a,pol) for a in angles],marker="o",label=pol)
    plt.xlabel("Incidence angle in diamond (degrees)"); plt.ylabel("Reflectance at 619 nm (%)")
    plt.title("TRIFLECT DBR: angular and polarisation screening")
    plt.grid(alpha=.25); plt.legend(); plt.tight_layout()
    plt.savefig(out/"dbr_angle_polarization_sweep.png",dpi=200)
    plt.savefig(out/"dbr_angle_polarization_sweep.svg"); plt.close()

    plt.figure(figsize=(7.4,4.5))
    plt.errorbar([r["independent_layer_thickness_sigma_nm"] for r in mc_rows],
                 [r["mean_reflectance_pct"] for r in mc_rows],
                 yerr=[[r["mean_reflectance_pct"]-r["p05_reflectance_pct"] for r in mc_rows],
                       [r["p95_reflectance_pct"]-r["mean_reflectance_pct"] for r in mc_rows]],
                 marker="o",capsize=4)
    plt.xlabel("Independent layer thickness error sigma (nm)")
    plt.ylabel("Reflectance at 619 nm (%)")
    plt.title("DBR layer-error Monte Carlo: 5th–95th percentile")
    plt.grid(alpha=.25); plt.tight_layout()
    plt.savefig(out/"dbr_layer_error_monte_carlo.png",dpi=200)
    plt.savefig(out/"dbr_layer_error_monte_carlo.svg"); plt.close()

    plt.figure(figsize=(7.4,4.5))
    plt.plot([r["grid_step_nm"] for r in mesh_rows],
             [r["fundamental_neff"] for r in mesh_rows],marker="o")
    plt.gca().invert_xaxis()
    plt.xlabel("Grid step (nm; finer to right)"); plt.ylabel("Fundamental effective index")
    plt.title("Scalar 2-D waveguide mesh convergence")
    plt.grid(alpha=.25); plt.tight_layout()
    plt.savefig(out/"waveguide_2d_mesh_convergence.png",dpi=200)
    plt.savefig(out/"waveguide_2d_mesh_convergence.svg"); plt.close()

    summary={
        "version":"TRIFLECT v8 sensitivity studies",
        "provenance":"All model inputs are stated design assumptions; not project-device measurements.",
        "dbr_angle_polarization":angle_rows,
        "dbr_layer_error_monte_carlo":mc_rows,
        "waveguide_2d_mesh_convergence":mesh_rows,
        "waveguide_2d_cross_section_sweep":width_rows,
        "limitations":[
            "DBR model uses constant real refractive indices; no dispersion or absorption.",
            "DBR assumes flat, parallel interfaces; no roughness, coating stress or measured angle/polarisation distribution.",
            "Monte Carlo thickness sigmas are analyst-selected scenarios, not foundry process statistics.",
            "Waveguide solver is scalar 2-D Helmholtz, not full-vector anisotropic Maxwell.",
            "No SnV cavity, Purcell factor, AlN electromechanics, quantum trajectory or entanglement fidelity is simulated."
        ],
        "random_seed":20261219,
        "mc_samples_per_sigma":args.mc_samples
    }
    (out/"v8_sensitivity_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(json.dumps({"dbr_mc":mc_rows,"waveguide_mesh":mesh_rows,"waveguide_width":width_rows},indent=2))

if __name__=="__main__":
    main()

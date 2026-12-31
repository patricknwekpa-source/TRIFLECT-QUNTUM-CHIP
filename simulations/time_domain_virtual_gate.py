#!/usr/bin/env python3
"""Time-resolved, synthetic-only weak-excitation one-port CZ screen."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

try:
    from simulations.layer2_virtual_gate_benchmark import DEFAULT_CONFIG, validate_config, optimize_cz_detuning
    from simulations.virtual_motion_robustness import amplitudes_at, local_correction, metrics
except ModuleNotFoundError:
    from layer2_virtual_gate_benchmark import DEFAULT_CONFIG, validate_config, optimize_cz_detuning
    from virtual_motion_robustness import amplitudes_at, local_correction, metrics

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results/time_domain_virtual_gate"
STATUS = "SYNTHETIC_TIME_DOMAIN_SCREEN_NOT_DEVICE_PERFORMANCE"
TARGET = 0.99
WIDTHS_NS = (0.25, 0.5, 1., 2., 4., 8., 16., 32.)
COARSE = (0.04, 2e-8, 2e-10)
FINE = (0.02, 2e-10, 2e-12)
GUARD_LIMIT = 1e-5
TARGET_DIAG = np.array([1., 1., 1., -1.])


def solve_pulse(rates, detuning_rad_s, sigma_ns, trajectory="settled", controls=FINE):
    """Four reflected temporal envelopes (control then spin); t in ns.
    Coherent-amplitude relaxation includes gamma_phi as effective loss,
    not the full incoherent optical emission channel.
    """
    if not np.isfinite(sigma_ns) or sigma_ns <= 0 or not np.isfinite(detuning_rad_s):
        raise ValueError("Positive finite pulse width and finite detuning required.")
    if not callable(trajectory) and trajectory not in ("settled", "late_ramp", "ringing"):
        raise ValueError("Unknown prescribed trajectory.")
    dt, rtol, atol = controls
    kex = rates["kappa_external_rad_per_s"] * 1e-9
    ki = rates["kappa_internal_rad_per_s"] * 1e-9
    g = rates["emitter_cavity_coupling_g_rad_per_s"] * 1e-9 * np.array([1.,0.,1.,0.])
    gp = (rates["emitter_population_decay_gamma_rad_per_s"]/2
          + rates["emitter_pure_dephasing_gamma_phi_rad_per_s"]) * 1e-9
    da = rates["emitter_detuning_rad_per_s"] * 1e-9
    if not np.isfinite([kex,ki,gp,da,*g]).all() or min(kex,ki,gp,*g) < 0 or kex <= 0:
        raise ValueError("Nonfinite or nonpassive response parameters.")
    dc = detuning_rad_s*1e-9*np.array([-1.,-1.,1.,1.])
    norm = (2*np.pi*sigma_ns**2)**(-0.25)
    def drive(t):
        return norm*np.exp(-0.25*(t/sigma_ns)**2)
    def scale(t):
        if callable(trajectory):
            return trajectory(t)
        if trajectory == "late_ramp":
            return 0.5*(1+np.tanh((t+sigma_ns)/(0.5*sigma_ns)))
        if trajectory == "ringing":
            return 1+0.08*np.cos(2*np.pi*t/5)*np.exp(-((t+sigma_ns)/(4*sigma_ns))**2)
        return 1.
    def rhs(t, y):
        a,s = y[:4],y[4:]
        return np.r_[(1j*dc*scale(t)-(kex+ki)/2)*a-1j*g*s+np.sqrt(kex)*drive(t),
                     (1j*da-gp)*s-1j*g*a]
    start, stop = -8*sigma_ns, 8*sigma_ns+20
    t = np.linspace(start, stop, int(np.ceil((stop-start)/dt))+1)
    sol = solve_ivp(rhs, (start,stop), np.zeros(8,dtype=complex), t_eval=t,
                    method="DOP853", rtol=rtol, atol=atol, max_step=min(0.25, sigma_ns/4))
    if not sol.success or not np.isfinite(sol.y).all():
        raise ValueError("Pulse integration failed.")
    a,s=sol.y[:4],sol.y[4:]
    u=drive(t)
    reflected=u[None,:]-np.sqrt(kex)*a
    input_energy=float(np.trapezoid(abs(u)**2,t))
    p=np.trapezoid(abs(reflected)**2,t,axis=1)
    sink=np.trapezoid(ki*abs(a)**2+2*gp*abs(s)**2,t,axis=1)
    tail=abs(a[:,-1])**2+abs(s[:,-1])**2
    residual=float(np.max(abs(input_energy-p-sink-tail)))
    if abs(input_energy-1)>1e-8 or residual>5e-6 or np.max(tail)>1e-7:
        raise ValueError("Energy closure, normalization or integration-tail check failed.")
    return t,u,reflected,{"energy_balance_max_abs":residual,"terminal_energy_max":float(max(tail)),
                          "effective_coherent_loss_mean":float(np.mean(sink))}


def channel_metrics(t,reflected,correction,visibility):
    """Gram matrix of reflected optical modes, traced over the time coordinate."""
    r=np.asarray(reflected,complex)
    c=np.asarray(correction,complex)
    if (r.ndim != 2 or r.shape != (4,len(t)) or len(t)<2 or not np.isfinite(r).all()
        or not np.isfinite(t).all() or np.any(np.diff(t)<=0)):
        raise ValueError("Invalid temporal mode sample grid.")
    if not (c.shape==(4,) and np.allclose(abs(c),1,rtol=0,atol=1e-12)
            and np.isclose(c[0]*c[3],c[1]*c[2],rtol=0,atol=1e-12)):
        raise ValueError("Correction must be local and unit modulus.")
    if not np.isfinite(visibility) or not 0<=visibility<=1:
        raise ValueError("Invalid structural visibility.")
    gram=np.trapezoid(r[:,None,:]*r[None,:,:].conj(),t,axis=-1)
    mask=np.where(np.arange(4)[:,None]//2==np.arange(4)[None,:]//2,1.,visibility)
    channel=gram*mask*c[:,None]*c[None,:].conj()
    p=np.diag(channel).real
    tr=float(sum(p))
    eigen=np.linalg.eigvalsh(channel)
    if min(eigen)<-1e-8 or min(p)<-1e-8 or max(p)>1+1e-8 or tr<=0:
        raise ValueError("Non-CP, non-contractive or empty reflected channel.")
    overlap=float((TARGET_DIAG@channel@TARGET_DIAG).real)
    normalized=abs(gram)/np.sqrt(np.maximum(p[:,None]*p[None,:],1e-300))
    independent=bool(np.ptp(p)<=1e-10)
    return {
        "conditional_choi_process_fidelity":overlap/(4*tr),
        "success_weighted_average_gate_fidelity":(tr+overlap)/(5*tr),
        "mean_accepted_reflection_probability":tr/4,
        "min_basis_accepted_reflection_probability":float(min(p)),
        "max_basis_accepted_reflection_probability":float(max(p)),
        "min_temporal_mode_overlap_magnitude":float(min(normalized[np.triu_indices(4,1)])),
        "channel_min_eigenvalue":float(min(eigen)),
        "success_is_input_state_independent":independent,
        "conventional_cptp_average_gate_fidelity":(tr+overlap)/(5*tr) if independent and np.allclose(p,1,atol=1e-10,rtol=0) else None,
    }


def build_report(config, config_sha):
    v=validate_config(config)
    rates=v["rates"]
    visibility=v["visibility"]
    d=optimize_cz_detuning(rates)
    amp=amplitudes_at(rates,-d,d)
    correction=local_correction(amp)
    steady=metrics(amp,correction,visibility)
    cases=[("settled",w) for w in WIDTHS_NS]+[("late_ramp",w) for w in (2.,8.,16.)]+[("ringing",w) for w in (2.,8.,16.)]
    rows=[]
    for traj,sigma in cases:
        t,u,r,checks=solve_pulse(rates,d,sigma,traj,FINE)
        fine=channel_metrics(t,r,correction,visibility)
        tc,uc,rc,_=solve_pulse(rates,d,sigma,traj,COARSE)
        coarse=channel_metrics(tc,rc,correction,visibility)
        delta=abs(fine["success_weighted_average_gate_fidelity"]-coarse["success_weighted_average_gate_fidelity"])
        dp=abs(fine["mean_accepted_reflection_probability"]-coarse["mean_accepted_reflection_probability"])
        if max(delta,dp)>GUARD_LIMIT:
            raise ValueError("Numerical refinement did not converge.")
        guard=fine["success_weighted_average_gate_fidelity"]-delta
        rows.append({"trajectory":traj,"pulse_intensity_rms_width_ns":sigma,
                     **fine,**checks,"fidelity_refinement_abs":delta,
                     "accepted_reflection_refinement_abs":dp,
                     "fidelity_minus_refinement_delta":guard,
                     "synthetic_target_pass":bool(guard>=TARGET)})
    report={
        "schema_version":"TRIFLECT_TIME_DOMAIN_VIRTUAL_GATE_V1","status":STATUS,
        "not_measured_device_data":True,"not_calibrated_device_data":True,
        "physical_solver_authorized":False,"fabrication_authorized":False,
        "source_configuration_sha256":config_sha,
        "source_model_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "target_success_weighted_fidelity":TARGET,"target_classification":"Engineering target only; not device specification or acceptance of hardware.",
        "nominal_detuning_rad_per_s":d,"visibility":visibility,
        "fixed_local_correction_real_imag":[[float(z.real),float(z.imag)] for z in correction],
        "steady_state_reference":steady,"coarse_controls_dt_ns_rtol_atol":COARSE,
        "fine_controls_dt_ns_rtol_atol":FINE,"refinement_limit":GUARD_LIMIT,
        "scenario_count":len(rows),"scenario_target_pass_count":sum(r["synthetic_target_pass"] for r in rows),
        "scenarios":rows,
        "interpretation":[
            "Synthetic weak-excitation coherent amplitudes, not mechanical dynamics or quantum trajectories.",
            "Prescribed late ramp and damped ringing are illustrative stress tests, not an actuator response or noise distribution.",
            "Temporal modes are integrated into a trace-nonincreasing diagonal quantum channel; visibility is synthetic structural dephasing.",
            "Conditional figures exclude rejected photons, and mean accepted reflection is not end-to-end herald probability.",
            "Fidelity minus refinement delta is a numerical screening guard only, not a confidence bound or error guarantee.",
            "No multilevel SnV, incoherent scattered light, detector model, calibrated pulse energy, two-node gate, or physical measurement."
        ]}
    return report


def write_outputs(report,out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out.mkdir(parents=True,exist_ok=True)
    (out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    rows=report["scenarios"]
    with (out/"scenarios.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    fig,ax=plt.subplots(1,2,figsize=(12,4.5),layout="constrained")
    for traj in ("settled","late_ramp","ringing"):
        rr=[r for r in rows if r["trajectory"]==traj]
        x=[r["pulse_intensity_rms_width_ns"] for r in rr]
        for a,k in zip(ax,("success_weighted_average_gate_fidelity","mean_accepted_reflection_probability")):
            a.semilogx(x,[100*r[k] for r in rr],"o-",label=traj.replace("_"," "))
            a.set_xlabel("Pulse intensity RMS width (ns)"); a.grid(alpha=.2)
    ax[0].axhline(100*TARGET,color="black",ls="--",label="99% engineering target")
    ax[0].set_ylabel("Success-weighted CZ fidelity (%)")
    ax[1].set_ylabel("Mean accepted reflection (%)")
    ax[0].legend();fig.suptitle("TRIFLECT synthetic pulse screen — not measured device performance")
    with matplotlib.rc_context({"svg.hashsalt":"triflect_time_domain_v1","svg.fonttype":"none"}):
        fig.savefig(out/"pulse_screen.svg",metadata={"Date":None})
    plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,default=DEFAULT_CONFIG)
    p.add_argument("--output-dir",type=Path,default=OUTPUT)
    a=p.parse_args();raw=a.config.read_bytes()
    report=build_report(json.loads(raw),hashlib.sha256(raw).hexdigest())
    write_outputs(report,a.output_dir)
    print(f"{report['scenario_target_pass_count']}/{report['scenario_count']} synthetic scenarios met 99% numerical screen.")
    return 0

if __name__=="__main__":
    raise SystemExit(main())

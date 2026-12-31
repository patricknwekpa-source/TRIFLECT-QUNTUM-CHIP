"""Paired synthetic sampled feedback. Each pulse sees a frozen residual."""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.motion_compensation import step
from simulations.reflection_pair import (DEFAULT_CONFIG, herald, validate_config,
                                         optimize_cz_detuning)

OUT = ROOT / "results/feedback"
RATES = validate_config(json.loads(DEFAULT_CONFIG.read_text()))["rates"]
D = optimize_cz_detuning(RATES)
T = np.arange(-32.,52.,.04)
U = np.fft.fft(np.exp(-T**2/64)/(32*np.pi)**.25)
W = 2*np.pi*np.fft.fftfreq(len(T), .04)


def pulse(offset, coupling):
    ex, loss, g, gamma, phi, da = [RATES[key+"_rad_per_s"]*1e-9 for key in (
        "kappa_external","kappa_internal","emitter_cavity_coupling_g",
        "emitter_population_decay_gamma","emitter_pure_dephasing_gamma_phi",
        "emitter_detuning")]
    spin = np.array([[g*coupling],[0.]])
    den = (ex+loss)/2 + 1j*(W-offset*D*1e-9) + spin**2/(gamma/2+phi+1j*(W-da))
    return np.fft.ifft(U*(1-ex/den))


def trial(seed, gain, steps=64, noise=1., drift=1., calibration=.1):
    if not ((gain == -1 or 0 <= gain <= 1) and 0 <= calibration < 1 and noise >= 0 and drift >= 0):
        raise ValueError("Invalid controller parameters")
    rng = np.random.default_rng(seed)
    errors = rng.normal(size=(steps,3))*noise*[.008,.008,.012]
    walk = np.cumsum(rng.normal(size=(steps,3))*[.003,.003,.009],axis=0)
    actual_gain = 1+rng.uniform(-calibration,calibration,2)
    initial = np.array([.4,-.4,.16])
    command = initial+errors[0]
    changes = [command[:2].copy()]
    response = np.array([step(300*(i+1)) for i in range(steps)])
    for i in range(steps):
        thermal = np.sin(2*np.pi*i/48)
        disturbance = initial+drift*(walk[i]+thermal*np.array([.04,-.025,.12]))
        motion = response[:i+1][::-1] @ np.asarray(changes)
        residual = disturbance-np.r_[actual_gain*motion,command[2]]
        a = pulse(residual[0],.95)
        b = pulse(residual[1],1.05)*np.exp(1j*residual[2])
        result = herald(T,a,b,0,1,.75,.0001,.995)
        yield dict(seed=seed,gain=gain,cycle=i,offset_a=residual[0],offset_b=residual[1],
                   phase_rad=residual[2],fidelity=result["bell_fidelity"],click=result["one_click"])
        if i+1 < steps:
            observed = residual+errors[i+1]
            # -1 selects noise-normalized gain scheduling using sensor specifications.
            if gain == -1:
                magnitude = np.abs(observed)/np.maximum(noise*np.array([.008,.008,.012]),1e-12)
                k = np.clip(.2+.15*magnitude,.25,1.)
            else:
                k = gain
            updated = np.clip(command+k*observed,-.7,.7)
            changes.append(updated[:2]-command[:2])
            command = updated


def study():
    rows = []
    for label, params in [("nominal",{}),("poor_sensor",dict(noise=5.)),
                          ("large_drift",dict(drift=2.,calibration=.2))]:
        for gain in (0.,.25,.6,1.,-1.):
            for seed in range(8):
                data = list(trial(seed,gain,**params))
                f = np.array([x["fidelity"] for x in data])
                p = np.array([x["click"] for x in data])
                rows.append(dict(scenario=label,seed=seed,gain=gain,cycles=len(f),
                                 passing=int(sum(f>=.99)),minimum=float(f.min()),
                                 mean_click=float(p.mean()),conditional=float(f@p/p.sum()),
                                 phase_rms=float(np.sqrt(np.mean([x["phase_rad"]**2 for x in data])))))
    return rows


if __name__=="__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    rows = study()
    with (OUT/"synthetic.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for label in ("nominal","poor_sensor","large_drift"):
        for gain in (0.,.25,.6,1.,-1.):
            group = [r for r in rows if r["scenario"]==label and r["gain"]==gain]
            print(label,gain,sum(r["passing"] for r in group),min(r["minimum"] for r in group),
                  np.mean([r["mean_click"] for r in group]))

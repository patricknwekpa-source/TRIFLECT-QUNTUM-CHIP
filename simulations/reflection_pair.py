"""Single-photon dark-port heralding from two synthetic cavity responses."""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.time_domain_virtual_gate import (
    DEFAULT_CONFIG, optimize_cz_detuning, solve_pulse, validate_config,
)
from simulations.node_pair import select

OUT = ROOT / "results/reflection_pair"
BELL = np.array([0, 1, -1, 0])/np.sqrt(2)


def herald(t, a, b, delay, transmission, efficiency, dark, coherence):
    """Trace the photon time bin after recombination. Transmission is arm B power."""
    if not all(0 <= x <= 1 for x in (transmission, efficiency, dark, coherence)):
        raise ValueError("Invalid probability")
    dt = t[1]-t[0]
    if not np.isfinite(delay) or dt <= 0 or not np.allclose(np.diff(t), dt):
        raise ValueError("Expected finite delay and uniform time grid")
    if a.shape != (2,len(t)) or b.shape != a.shape or not np.isfinite([a,b]).all():
        raise ValueError("Invalid spin waveforms")
    for modes in (a,b):
        if np.max(np.sum(abs(modes)**2,axis=1)*dt) > 1+1e-7:
            raise ValueError("Nonpassive pulse")
    steps = round(delay/dt)
    if abs(steps*dt-delay)>1e-8 or abs(steps)>len(t):
        raise ValueError("Delay must be a supported integer bin shift")
    left = np.repeat(a,2,axis=0)/4
    right = np.tile(b,(2,1))*np.sqrt(transmission)/4
    left = np.pad(left, ((0,0),(max(-steps,0),max(steps,0))))
    right = np.pad(right, ((0,0),(max(steps,0),max(-steps,0))))
    minus, plus = left-right, left+right
    rho = dt*(minus@minus.conj().T)
    p = float(np.trace(rho).real)
    bright = float(dt*np.sum(abs(plus)**2))
    expected = dt*(np.sum(abs(a)**2)+transmission*np.sum(abs(b)**2))/4
    if abs(p+bright-expected)>1e-9 or np.linalg.eigvalsh(rho).min() < -1e-10:
        raise ValueError("Invalid optical channel")
    rho *= np.kron([[1,coherence],[coherence,1]],[[1,coherence],[coherence,1]])
    true = efficiency*p
    false = (1-true)*dark
    total = true+false
    overlap = float((BELL@rho@BELL).real)
    return dict(dark_port=p, bright_port=bright, one_click=total,
                bell_fidelity=(efficiency*overlap+false/4)/total if total>1e-14 else None)


def study():
    rates = validate_config(json.loads(DEFAULT_CONFIG.read_text()))["rates"]
    d = optimize_cz_detuning(rates)
    rows = []
    for width in (1,2,4,8):
        for trajectory in ("settled","late_ramp","ringing","zero_detuning"):
            zero = trajectory == "zero_detuning"
            cases = {}
            for dt in (.04,.02):
                t, _, reflected, _ = solve_pulse(rates,0 if zero else d,width,
                    "settled" if zero else trajectory,(dt,2e-10,2e-12))
                a = reflected[:2]
                for name, delay, power in (("matched",0,1),("delay",.8,1),
                                           ("loss",0,.64),("combined",.8,.64),
                                           ("balanced",.8,.64)):
                    result = herald(t,.8*a if name=="balanced" else a,a,delay,power,.75,.0001,.995)
                    if dt == .04:
                        cases[name] = result
                        continue
                    delta = max(abs(result[k]-cases[name][k]) for k in result)
                    if delta > 1e-6:
                        raise ValueError("Resolution check failed")
                    rows.append(dict(scenario=name,width_ns=width,trajectory=trajectory,
                                     **result,max_delta=delta))
    return rows


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    rows = study()
    with (OUT/"synthetic.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for name in sorted({r["scenario"] for r in rows}):
        group = [r for r in rows if r["scenario"]==name]
        print(name,select(group),max(r["bell_fidelity"] for r in group))

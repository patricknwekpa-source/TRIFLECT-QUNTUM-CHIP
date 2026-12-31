import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.motion_compensation import (
    OUT, DEFAULT_CONFIG, step, validate_config, optimize_cz_detuning,
    solve_pulse, herald, rank, POLICIES, PHASES,
)

assert step(-1)==step(0)==0 and step(50)>1 and abs(step(2000)-1)<1e-9
with (OUT/"synthetic.csv").open() as f:
    rows = [{k:v if k=="policy" else float(v) for k,v in row.items()}
            for row in csv.DictReader(f)]
assert len(rows)==240
scores,best = rank(rows)
assert best["policy"]=="settled" and best["passing"]==48
assert scores[0]["passing"]==24
assert all(0<=r["bell_fidelity"]<=1 and 0<=r["one_click"]<=1 for r in rows)
cases = [r for r in rows if r["policy"]=="settled"]
worst = min(cases,key=lambda r:r["bell_fidelity"])
rates = validate_config(json.loads(DEFAULT_CONFIG.read_text()))["rates"]
d = optimize_cz_detuning(rates)
modes = {}
for node in ("a","b"):
    changed = rates.copy()
    changed["emitter_cavity_coupling_g_rad_per_s"] *= worst["coupling_"+node]
    t,_,v,_ = solve_pulse(changed,-worst["offset_"+node]*d,4.,
                          lambda time:1-step(time+300),(.01,2e-11,2e-13))
    modes[node] = v[:2]
def check(phase):
    return herald(t,modes["a"],modes["b"]*np.exp(1j*phase),0,1,.75,.0001,.995)
fine = check(worst["phase_rad"])
for key in fine:
    assert abs(fine[key]-worst[key])<1e-7
stress = min(check(p)["bell_fidelity"] for p in (-.16,.16))
assert stress < .99
print("Refined worst case",fine,"larger phase stress",stress)

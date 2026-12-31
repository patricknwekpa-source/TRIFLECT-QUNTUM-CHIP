import csv
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.feedback import D, RATES, OUT, T, pulse, trial
from simulations.reflection_pair import solve_pulse

for offset, factor in ((-.4,.95),(.1,1.05)):
    rates = RATES.copy()
    rates["emitter_cavity_coupling_g_rad_per_s"] *= factor
    t,_,r,_ = solve_pulse(rates,-D*offset,4.,controls=(.04,2e-10,2e-12))
    np.testing.assert_allclose(pulse(offset,factor),r[:2,:len(T)],rtol=0,atol=2e-7)

for gain in (.25,.6,1.,-1.):
    a,b = [list(trial(3,k,steps=5)) for k in (0.,gain)]
    assert a[0]["fidelity"] == b[0]["fidelity"]
    assert a[-1]["phase_rad"] != b[-1]["phase_rad"]

with (OUT/"synthetic.csv").open() as f:
    rows = list(csv.DictReader(f))
assert len(rows)==len({(r["scenario"],r["gain"],r["seed"]) for r in rows})==120
for row in rows:
    assert 0 <= float(row["minimum"]) <= float(row["conditional"]) <= 1
    assert 0 < float(row["mean_click"]) <= 1
    assert 0 <= int(row["passing"]) <= int(row["cycles"]) == 64
for scenario in ("nominal","poor_sensor","large_drift"):
    def count(k):
        return sum(int(r["passing"]) for r in rows if r["scenario"]==scenario and float(r["gain"])==k)
    assert count(-1)>count(0)
print("Feedback and independent pulse checks passed")

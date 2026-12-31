import csv
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.predictive import OUT, CASES, SEEDS, run, kalman

state = np.zeros((3,2))
cov = np.tile(np.eye(2),(3,1,1))
for i in range(60):
    state,cov,forecast = kalman(state,cov,np.ones(3)*i,np.ones(3)*.0001,3)
    assert np.linalg.eigvalsh(cov).min() >= -1e-12
np.testing.assert_allclose(forecast,62,atol=.001)
policies = ("adaptive","slow_gain","kalman")
for case,(_,lag,_) in CASES.items():
    trials = [list(run(101,case,p,10)) for p in policies]
    for i in range(lag):
        assert len({trial[i]["phase"] for trial in trials})==1
    for trial in trials:
        previous = 0.
        for row in trial:
            assert row["live"] == 1-previous
            assert 0 <= row["click"] <= row["live"]
            previous = row["click"]
with (OUT/"synthetic.csv").open() as stream:
    rows = list(csv.DictReader(stream))
assert len(rows)==72 and {(r["case"],r["policy"],int(r["seed"])) for r in rows} == {
    (c,p,s) for c in CASES for p in policies for s in SEEDS}
assert all(0 <= float(r["minimum"]) <= float(r["fidelity"]) <= 1
           and 0 <= int(r["passing"]) <= 64 for r in rows)
print("Forecast, latency, recovery and grid checks passed")

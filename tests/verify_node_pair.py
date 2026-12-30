import sys
from pathlib import Path
from math import exp

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from simulations.node_pair import sweep, select

for eta in (0., .3, 1.):
    rows = sweep(eta=eta, dark=0)
    for row in rows:
        q = row["excitation"]*.98*eta*(1-exp(-12))
        assert abs(row["one_click"]-2*q*(1-q)) < 1e-10
        assert abs(row["multiple_clicks"]-q*q) < 1e-10
        if eta == 0:
            assert row["bell_fidelity"] is None
        else:
            assert 0 <= row["bell_fidelity"] <= 1
assert select(sweep()) is None
low = sweep(phi=.0001,mismatch=.01,stray=.001,dark=1e-6)
assert select(low)["excitation"] == .02
assert select(low, 1.) is None
assert sweep(phi=.03)[1]["bell_fidelity"] < sweep()[1]["bell_fidelity"]
try:
    sweep(eta=1.1)
except ValueError:
    pass
else:
    raise AssertionError("Invalid efficiency accepted")
print("Two-node checks passed")

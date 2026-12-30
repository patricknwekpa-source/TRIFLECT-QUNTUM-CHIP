import csv
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.reflection_pair import OUT, herald, select

t = np.arange(8)
a = np.zeros((2,8),complex)
a[:,2] = [1,-1]
ideal = herald(t,a,a,0,1,1,0,1)
assert abs(ideal["bell_fidelity"]-1)<1e-12 and ideal["one_click"]==.5
assert herald(t,a,a,1,1,1,0,1)["bell_fidelity"] < .51
assert herald(t,a,a,0,1,0,0,1)["bell_fidelity"] is None
assert herald(t,a,a,0,1,0,.01,1)["bell_fidelity"] == .25
assert herald(t,abs(a),abs(a),0,1,1,0,1)["one_click"]==0
for delay in (-2,2):
    r = herald(t,a,a,delay,.64,1,0,1)
    assert abs(r["dark_port"]+r["bright_port"]-.82)<1e-10
with (OUT/"synthetic.csv").open() as f:
    rows = [{k: v if k in ("scenario","trajectory") else float(v)
             for k,v in row.items()} for row in csv.DictReader(f)]
assert len({(r["scenario"],r["trajectory"],r["width_ns"]) for r in rows})==80
assert all(0 <= r["bell_fidelity"] <= 1 and r["max_delta"]<=1e-6 for r in rows)
best = {s:select([r for r in rows if r["scenario"]==s]) for s in
        ("matched","loss","delay","combined","balanced")}
assert best["matched"]["trajectory"]=="zero_detuning"
assert best["combined"] is None and best["loss"] is None
assert best["balanced"]["one_click"] < best["delay"]["one_click"]
print("Reflection-pair checks passed")

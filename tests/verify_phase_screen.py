import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from simulations.phase_screen import OUTPUT, click

assert click(1, 1, 0, 0) == (0, None)
assert click(1, 1, 0, .1) == (.1, .25)
assert click(.9, .5, .5, 0) == (.25, .9)
with (OUTPUT/"synthetic_phase.csv").open() as stream:
    rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(stream)]
assert len(rows) == 324
for r in rows:
    assert 0 < r["click_probability"] <= 1
    assert .25 <= r["click_conditioned_fidelity"] <= r["corrected"]+1e-12 <= 1.000000000001
    if r["phase_fraction"] == 0 and r["visibility"] == .99:
        assert abs(r["corrected"]-r["baseline_at_nominal_visibility"]) < 1e-10
for ratio in (.2, .5):
    group = [r["corrected"] for r in rows if r["ratio"] == ratio and
             r["phase_fraction"] == 1 and r["visibility"] == .99 and
             r["width_ns"] != 8 and r["efficiency"] == 1]
    assert len(group) == 6
    assert all((f >= .99) == (ratio == .5) for f in group)
print("Phase and click checks passed")
partial = [r for r in rows if r["phase_fraction"] == .55 and
           r["visibility"] == .99 and r["efficiency"] == 1]
assert len(partial) == 18 and sum(r["corrected"] >= .99 for r in partial) == 17
assert min(r["corrected"] for r in partial if r["lead_sigma"] >= 3) >= .99

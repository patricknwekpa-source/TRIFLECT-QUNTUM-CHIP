"""Check the complete grid against independent DOP853 reference runs."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.control_timing import OUTPUT, TARGET, scores
import numpy as np

with (OUTPUT/"synthetic_sweep.csv").open() as f:
    rows = list(csv.DictReader(f))
grid = {}
for row in rows:
    w, g, lead, ns, fidelity, acceptance, choi, delta = map(float, list(row.values())[:-1])
    assert ns == w*lead and 0 <= delta <= 1e-5
    assert 0 < acceptance <= 1 and 0 <= choi <= 1
    assert abs(fidelity-(1+4*choi)/5) < 1e-12
    assert row["synthetic_pass"] == str(fidelity-delta >= TARGET)
    grid[w, g, lead] = fidelity, acceptance, choi, fidelity-delta >= TARGET
assert len(rows) == len(grid) == 126
with (ROOT/"results/time_domain_virtual_gate/scenarios.csv").open() as f:
    reference = {float(r["pulse_intensity_rms_width_ns"]): r for r in csv.DictReader(f)
                 if r["trajectory"] == "late_ramp"}
for width in (2, 8, 16):
    r = reference[width]
    expected = [float(r[k]) for k in ("success_weighted_average_gate_fidelity",
                                      "mean_accepted_reflection_probability",
                                      "conditional_choi_process_fidelity")]
    np.testing.assert_allclose(grid[width, 0, 1][:3], expected, atol=1e-7, rtol=0)
    for ratio in (0, .2, .5):
        passing = [i/4 for i in range(5, 17)
                   if all(grid[width, ratio, j/4][3] for j in (i-1, i, i+1))]
        assert (min(passing) if passing else None) == (2.5 if ratio < .5 else None)
z = np.array([1, 1, 1, -1])
np.testing.assert_allclose(scores(np.outer(z,z), np.ones(4), 1), [1,1,1], atol=1e-12)
print("126 timing cases verified. Three DOP853 reference comparisons passed.")

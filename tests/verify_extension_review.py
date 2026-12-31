import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.extension_review import OUT, beam, L, H, C, N

f,c = beam("uniform",40)
h = H/1000
exact = 1.875104068711961**2*h/(12**.5*L**2)
assert abs(f/exact-1)<1e-6
assert abs(c*C["width_start_um"]*h**3/(4*L**3)-1)<1e-6
r = json.loads((OUT/"summary.json").read_text())
assert not r["physical_solver_authorized"] and not r["fabrication_authorized"]
assert r["simulated_port_transmission"] is None and r["measured_transmission"] is None
m = r["mechanical"]
assert [x["elements"] for x in m]==[40,80,160]
for key in ("frequency_ratio","compliance_ratio"):
    assert abs(m[-1][key]/m[-2][key]-1)<1e-4
assert 0 < m[-1]["frequency_ratio"] < 1 < m[-1]["compliance_ratio"]
s = r["sections"]
assert [x["x_um"] for x in s]==[-2,0,4,12,16.5,21]
assert abs(s[2]["neff"]-s[3]["neff"])<1e-8
for row in s:
    assert N["silica"]["n_real"]<row["neff"]<N["diamond"]["n_real"]
    assert 0<=row["diamond_field_fraction"]<=1
    assert row["mesh_delta"]<.003 and row["domain_delta"]<.0003
print("Beam analytic limit, refinement and local mode checks passed")

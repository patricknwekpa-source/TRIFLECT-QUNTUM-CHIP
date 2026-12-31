import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.stack_review import review, thermal_slope, sweep

r = review()
assert not r["calibration_verified"] and not r["fabrication_authorized"]
assert r["diamond_step_nm"]==13 and r["nominal"]["worst_edge_um"]==1.85
assert len(r["grid"])==16 and r["smallest_candidate"]["area_um2"]==156
for x in r["emission_diagnostics"]:
    p = x["one_click"]
    assert abs(x["odd_success"]+x["even_error"]+p*x["leakage_given_click"]-p)<1e-12
    assert 0 <= x["bell_fidelity"] <= x["ideal_parity_fidelity"] <= 1
    assert abs(p*x["bell_fidelity"]-x["odd_success"]*x["ideal_parity_fidelity"])<1e-12
assert sweep(eta=0,dark=0,diagnostics=True)[0]["leakage_given_click"] is None
assert abs(thermal_slope("synthetic",[2,3,4],[-2,0,2],[1,2,1])["slope_mhz_per_k"]-2)<1e-10
for t in ([2,2,2],[1,3,4]):
    try:
        thermal_slope("synthetic",t,[1,2,3],[1,1,1])
    except ValueError:
        continue
    raise AssertionError("Invalid calibration accepted")
print("Stack, thermal fit and parity checks passed")

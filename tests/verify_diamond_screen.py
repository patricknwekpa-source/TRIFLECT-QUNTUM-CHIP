import csv
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import brentq

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.diamond_screen import A,B,N,WL,OUT,mode,screen

assert (A,B,WL)==(188,201,619)
k = 2*np.pi/WL
n = N["diamond"]["n_real"]
for h in (A,193,B):
    # Symmetric air-clad TE0 dispersion, u tan u = sqrt(V^2-u^2).
    v = k*h*np.sqrt(n*n-1)/2
    u = brentq(lambda x:x*np.tan(x)-np.sqrt(v*v-x*x),0,min(v,np.pi/2-1e-9))
    exact = np.sqrt(n*n-(2*u/(k*h))**2)
    assert abs(mode(h,False,.5)[0]-exact)<5e-6
    for transfer in (False,True):
        assert abs(mode(h,transfer,.5)[0]-mode(h,transfer,.5,1200)[0])<1e-8

for dx in (1.,.5):
    rows = screen(dx)
    assert len(rows)==14
    for key in ("cavity","transfer"):
        assert np.all(np.diff([r[key+"_neff"] for r in rows])>0)
        assert all(0 < r[key+"_profile_overlap"] <= 1+1e-12 for r in rows)
    assert min(rows,key=lambda r:r["worst_shift"])["film_nm"]==193
    assert min(rows[2:-2],key=lambda r:r["worst_pm2"])["film_nm"]==193
with (OUT/"synthetic.csv").open() as f:
    saved=list(csv.DictReader(f))
assert len(saved)==len(rows)
for s,r in zip(saved,rows):
    for key,value in r.items():
        assert s[key]=="" if value is None else abs(float(s[key])-value)<1e-8
print("Analytic TE0, domain, mesh and ranking checks passed")
import json
from simulations.diamond_screen import ROOT,W
candidate = json.loads((ROOT/"design/shared_diamond_candidate.json").read_text())
assert candidate["diamond_transfer_nm"]==candidate["diamond_cavity_nm"]==193
assert candidate["sin_transfer_nm"]==W["sin_waveguide_thickness_nm"]
assert candidate["ideal_interface_gap_nm"]==W["vertical_surface_gap_nm"]
assert candidate["wavelength_nm"]==WL and candidate["assumed_variation_nm"]==2
assert all(candidate[k] is False for k in ("sample_verified","solver_authorized","fabrication_authorized"))

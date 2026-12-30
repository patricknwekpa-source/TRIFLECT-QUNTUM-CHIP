import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.shared_junction import OUT, widths, D

a = np.loadtxt(OUT/"profile.csv",delimiter=",",skiprows=1)
assert a.shape==(2301,4) and np.isfinite(a).all()
assert np.allclose(np.diff(a[:,:2],axis=0),.01)
assert np.all(np.diff(a[:,2])<=0) and np.all(np.diff(a[:,3])>=0)
np.testing.assert_allclose(a[[0,200,600,1400,-1],2:],[[261.25,0],[260,10],[260,1000],[260,1000],[50,1000]])
assert max(D["cavity"]["selected_cavity_hole_layout"]["hole_centres_x_um"])<a[0,1]
for x in [0,12]:
    assert abs(widths(x-1e-6)[0]-widths(x+1e-6)[0])<1e-9
assert np.max(abs(np.diff(a[:,2])))/.01 <= 35.001
r=json.loads((OUT/"summary.json").read_text())
assert r["beam_extension_um"]==14 and r["film_nm"]==193
assert r["optical_transmission"] is None
assert r["solver_authorized"] is False and r["fabrication_authorized"] is False
print("Shared junction geometry checks passed")

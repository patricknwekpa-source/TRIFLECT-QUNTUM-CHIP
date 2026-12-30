"""Reference-only vertical TE slab sensitivity. No device solver inputs are changed."""
import csv
import json
from pathlib import Path

import numpy as np
from scipy.linalg import eigh_tridiagonal

ROOT = Path(__file__).resolve().parents[1]
D = json.loads((ROOT/"design/nominal_integration_design_v0_2.json").read_text())
W = D["diamond_sin_transfer"]
A = D["cavity"]["geometry_nm"]["diamond_thickness"]
B = W["diamond_waveguide_height_nm"]
N = D["material_baseline"]
WL = D["operating_point"]["target_wavelength_nm"]
OUT = ROOT/"results/diamond_screen"


def mode(h, transfer, dx, pad=900):
    """Cell-centred scalar TE0, interfaces on cell boundaries, lengths in nm."""
    film = W["sin_waveguide_thickness_nm"]
    if h <= 0 or dx <= 0 or any(x % dx for x in (pad,film,h,300)):
        raise ValueError("Use positive dimensions aligned to the mesh")
    z = np.arange(-pad,300+pad,dx)+dx/2
    n = np.ones_like(z)
    if transfer:
        n[z < -film] = N["silica"]["n_real"]
        n[(z >= -film) & (z < 0)] = N["silicon_nitride"]["n_real"]
    n[(z >= 0) & (z < h)] = N["diamond"]["n_real"]
    k = 2*np.pi/WL
    coeff = (k*dx)**-2
    vals, vec = eigh_tridiagonal(n*n-2*coeff,np.full(len(z)-1,coeff),
                                 select="i",select_range=(len(z)-1,len(z)-1))
    if not max(n[0],n[-1])**2 < vals[0] < n.max()**2:
        raise ValueError("No bound fundamental mode")
    return float(np.sqrt(vals[0])),vec[:,0]


def screen(dx):
    refs = [mode(h,i,dx) for i,h in enumerate((A,B))]
    rows = []
    for h in range(A,B+1):
        row = {"film_nm":h}
        for i,key in enumerate(("cavity","transfer")):
            index, field = mode(h,i,dx)
            ref, original = refs[i]
            row[key+"_neff"] = index
            row[key+"_relative_shift"] = index/ref-1
            row[key+"_profile_overlap"] = float((field@original)**2)
        row["worst_shift"] = max(abs(row[k+"_relative_shift"]) for k in ("cavity","transfer"))
        rows.append(row)
    for i,row in enumerate(rows):
        if 2 <= i < len(rows)-2:
            row["worst_pm2"] = max(x["worst_shift"] for x in rows[i-2:i+3])
        else:
            row["worst_pm2"] = None
    return rows


def run():
    coarse, fine = screen(1.),screen(.5)
    for a,b in zip(coarse,fine):
        b["mesh_delta"] = max(abs(a[k]-b[k]) for k in a if a[k] is not None)
        if b["mesh_delta"] > 2e-5:
            raise ValueError("Mesh refinement failed")
    OUT.mkdir(parents=True,exist_ok=True)
    with (OUT/"synthetic.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(fine[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(fine)
    print(min((r for r in fine if r["worst_pm2"] is not None),key=lambda r:r["worst_pm2"]))

if __name__=="__main__":
    run()

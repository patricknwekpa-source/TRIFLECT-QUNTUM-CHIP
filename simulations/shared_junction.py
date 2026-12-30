"""Common-axis design candidate, geometry only."""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulations.diamond_screen import D, W

C = D["cavity"]["cavity_output_taper"]
T = W["diamond_taper"]
S = W["sin_taper"]
FILM = json.loads((ROOT/"design/shared_diamond_candidate.json").read_text())
OUT = ROOT/"results/shared_junction"


def blend(u):
    return u*u*(3-2*u)


def widths(x):
    """x in micrometres relative to the overlap entrance. Widths in nm."""
    if not -W["access_length_um"] <= x <= W["overlap_length_um"]:
        raise ValueError("Outside junction")
    start = T["start_x_um"]-S["start_x_um"]
    beam = 1000*C["width_start_um"]
    wide = T["input_width_nm"]
    if x < 0:
        return beam+(wide-beam)*blend(1+x/W["access_length_um"]),0.
    diamond = wide+(T["tip_width_nm"]-wide)*blend(max(0,x-start)/T["length_um"])
    nitride = S["finite_nominal_tip_nm"]+(S["wide_width_nm"]-S["finite_nominal_tip_nm"])*min(1,x/S["length_um"])
    return diamond,nitride


def generate():
    if C["length_um"] != T["length_um"] or C["width_end_um"]*1000 != T["tip_width_nm"]:
        raise ValueError("Reference taper endpoints disagree")
    if T["end_x_um"]-S["start_x_um"] != W["overlap_length_um"]:
        raise ValueError("Reference overlap changed")
    if FILM["diamond_cavity_nm"] != FILM["diamond_transfer_nm"]:
        raise ValueError("Shared film required")
    origin = C["x_start_um"]+W["access_length_um"]
    length = W["overlap_length_um"]+W["access_length_um"]
    points = np.linspace(-W["access_length_um"],W["overlap_length_um"],round(length*100)+1)
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/"profile.csv").open("w",newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(["x_overlap_um","x_beam_um","diamond_width_nm","sin_width_nm"])
        for x in points:
            writer.writerow([round(x,6),round(x+origin,6),*(round(v,6) for v in widths(x))])
    result = dict(status="GEOMETRY_ONLY",fabrication_authorized=False,solver_authorized=False,
                  film_nm=FILM["diamond_cavity_nm"],overlap_origin_beam_um=origin,
                  beam_extension_um=round(origin+W["overlap_length_um"]-C["x_end_um"],6),
                  blend_length_um=W["access_length_um"],taper_count=1,
                  peak_diamond_full_width_slope_nm_per_um=1.5*(T["input_width_nm"]-T["tip_width_nm"])/T["length_um"],
                  sin_tip_nm=S["finite_nominal_tip_nm"],optical_transmission=None)
    (OUT/"summary.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    generate()

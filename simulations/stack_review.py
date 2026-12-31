"""Read-only nominal geometry, calibration inventory and synthetic error audit."""
import csv
import json
import sys
from pathlib import Path
from itertools import product

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulations.node_pair import sweep

OUT = ROOT/"results/stack_review"


def window(w, length, width):
    # Protect full overlap and guide, leaving access outside the required footprint.
    margins = []
    for dx, dy, shrink in product((-.1,0,.1),(-.1,0,.1),(0,.05)):
        margins.append(min((length-w["overlap_length_um"])/2-abs(dx)-shrink,
                           (width-w["sin_taper"]["wide_width_nm"]/1000)/2-abs(dy)-shrink))
    return dict(length_um=length,width_um=width,area_um2=length*width,
                worst_edge_um=round(min(margins),6),cases=len(margins))


def review():
    d = json.loads((ROOT/"design/nominal_integration_design_v0_2.json").read_text())
    w = d["diamond_sin_transfer"]
    nominal = w["oxide_window"]
    grid = [window(w,x,y) for x,y in product((24,25,26,27),(6,7,8,9))]
    with (ROOT/"config/material_properties_template.csv").open() as f:
        unknown = [r["material"] for r in csv.DictReader(f) if r["status"]=="UNKNOWN"]
    with (ROOT/"experiments/measurement_metadata_template.csv").open() as f:
        records = len(list(csv.DictReader(f)))
    return dict(classification="SYNTHETIC_REVIEW_ONLY",fabrication_authorized=False,
                calibration_verified=False,unknown_template_materials=unknown,
                metadata_template_rows=records,
                diamond_step_nm=w["diamond_waveguide_height_nm"]-d["cavity"]["geometry_nm"]["diamond_thickness"],
                assumed_gap_nm=w["vertical_surface_gap_nm"],
                nominal=window(w,nominal["length_um"],nominal["width_um"]),
                smallest_candidate=min((r for r in grid if r["worst_edge_um"]>=2),
                                       key=lambda r:r["area_um2"],default=None),
                grid=grid,emission_diagnostics=sweep(diagnostics=True))


if __name__=="__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/"summary.json").write_text(json.dumps(review(),indent=2,allow_nan=False)+"\n")


def thermal_slope(sample, temperature, shift_mhz, uncertainty_mhz):
    """Weighted local resonance slope for one sample, known independent shift errors."""
    import numpy as np
    t, y, s = [np.asarray(x,float) for x in (temperature,shift_mhz,uncertainty_mhz)]
    if (not isinstance(sample,str) or not sample.strip() or t.ndim!=1 or
            t.shape!=y.shape or t.shape!=s.shape or not np.isfinite([t,y,s]).all()
            or len(np.unique(t))<3 or min(t)<2 or max(t)>4 or min(s)<=0):
        raise ValueError("Need identified sample, three temperatures in 2–4 K and positive errors")
    design = np.column_stack((np.ones(len(t)),t-3))/s[:,None]
    fit,_,rank,_ = np.linalg.lstsq(design,y/s,rcond=None)
    if rank!=2:
        raise ValueError("Degenerate temperature fit")
    cov = np.linalg.inv(design.T@design)
    return dict(sample=sample,slope_mhz_per_k=float(fit[1]),
                slope_standard_error=float(np.sqrt(cov[1,1])),
                reduced_chi_square=float(np.sum((design@fit-y/s)**2)/(len(t)-2)))

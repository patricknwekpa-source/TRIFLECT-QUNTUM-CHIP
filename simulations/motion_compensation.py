"""Paired synthetic actuator study with independent node offsets."""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.reflection_pair import (DEFAULT_CONFIG, validate_config, solve_pulse,
                                         optimize_cz_detuning, herald)

OUT = ROOT/"results/motion_compensation"
POLICIES = {"off": (0, 0), "early": (25, 1), "ringing": (50, 1),
            "settled": (300, 1), "underdrive": (300, .9)}
PHASES = (-.12, 0., .12)


def step(age, frequency=.01, damping=.2):
    """Unit step response, ns and cycles/ns."""
    if not 0 < damping < 1 or frequency <= 0:
        raise ValueError("Invalid oscillator")
    if age <= 0:
        return 0.
    x = 2*math.pi*frequency*age
    q = math.sqrt(1-damping**2)
    return 1-math.exp(-damping*x)*(math.cos(q*x)+damping/q*math.sin(q*x))


def study():
    rates = validate_config(json.loads(DEFAULT_CONFIG.read_text()))["rates"]
    d = optimize_cz_detuning(rates)
    rows = []
    for name, (lead, gain) in POLICIES.items():
        def scale(t):
            return 1-gain*step(t+lead)
        modes = {}
        for offset in (-.4, .4):
            for coupling in (.95, 1.05):
                changed = rates.copy()
                changed["emitter_cavity_coupling_g_rad_per_s"] *= coupling
                t, _, v, _ = solve_pulse(changed, -offset*d, 4., scale)
                modes[offset,coupling] = v[:2]
        for (oa,ga), a in modes.items():
            for (ob,gb), b in modes.items():
                for phase in PHASES:
                    result = herald(t,a,b*np.exp(1j*phase),0,1,.75,.0001,.995)
                    rows.append(dict(policy=name,lead_ns=lead,gain=gain,offset_a=oa,
                                     coupling_a=ga,offset_b=ob,coupling_b=gb,
                                     phase_rad=phase,**result))
    return rows


def rank(rows):
    scores = []
    for name in POLICIES:
        group = [r for r in rows if r["policy"]==name]
        if len(group)!=48:
            raise ValueError("Incomplete grid")
        scores.append(dict(policy=name, floor=min(r["bell_fidelity"] for r in group),
                           min_click=min(r["one_click"] for r in group),
                           passing=sum(r["bell_fidelity"]>=.99 for r in group)))
    return scores, max((s for s in scores if s["floor"]>=.99),
                       key=lambda s:s["min_click"],default=None)


if __name__=="__main__":
    rows = study()
    scores, best = rank(rows)
    OUT.mkdir(exist_ok=True,parents=True)
    with (OUT/"synthetic.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(scores,best)

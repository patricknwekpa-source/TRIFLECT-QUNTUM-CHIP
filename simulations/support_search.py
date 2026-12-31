"""Fixed total stiffness redistributed over a single interval. Research use only."""
import json
import sys
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy.linalg import solve

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulations.twin import SPAN, L, LAYOUT, matrices, FILM
from simulations.time_domain_virtual_gate import (
    DEFAULT_CONFIG, validate_config, optimize_cz_detuning, amplitudes_at,
    local_correction, solve_pulse, channel_metrics, FINE, COARSE)


@lru_cache(maxsize=3)
def green(n):
    k,_ = matrices('shared',n)
    # Condense rotations once. Columns give displacement per unit nodal force.
    flex = solve(k,np.eye(2*n)[:,::2],assume_a='pos')[::2]
    x = np.linspace(0,SPAN,n+1)[1:]
    return x,flex


def response(start,length,stiffness,bias=0,n=160):
    if (not np.isfinite([start,length,stiffness,bias]).all() or
            start<0 or length<=0 or start+length>21 or stiffness<0 or abs(bias)>20):
        raise ValueError('Invalid support geometry or material')
    x,G = green(n)
    edge = np.r_[0,(x[1:]+x[:-1])/2,SPAN]-(SPAN-21)
    w = np.diff(np.clip(edge,start,start+length))/length
    if abs(w.sum()-1)>1e-10:
        raise ValueError('Incomplete support')
    active = w>0
    springs = w[active]*stiffness/G[-1,-1]
    flex = G/(1+bias/FILM['diamond_cavity_nm'])**3
    u = np.linalg.solve(np.eye(len(springs))+flex[active][:,active]*springs,flex[active,-1])
    disp = flex[:,-1]-flex[:,active]@(springs*u)
    probe = L/2-LAYOUT['geometry_origin_shift_from_defect_centre_um']
    gain = np.interp(probe,x,disp)/np.interp(probe,x,G[:,-1])
    return float(gain),float(disp[-1]/G[-1,-1])


def score(start,length,n):
    cases = [response(start+offset,length,k,b,n)
             for k in (1,10,100) for b in (-2,0,2) for offset in (-.25,0,.25)]
    return dict(start_um=start,length_um=length,worst_error=max(abs(1-x) for x,y in cases),
                min_gain=min(x for x,y in cases),max_tip=max(y for x,y in cases))


def search(n):
    candidates = [score(start,length,n) for length in (1,3,6,9)
                  for start in range(1,21-length)]
    return sorted(candidates,key=lambda r:(r['worst_error'],-r['length_um'],r['start_um']))


def evaluate():
    ranked = search(160)
    top = ranked[0]
    placement = (top['start_um'],top['length_um'])
    cfg = validate_config(json.loads(DEFAULT_CONFIG.read_text()))
    rates = cfg['rates']
    d = optimize_cz_detuning(rates)
    phase = local_correction(amplitudes_at(rates,-d,d))
    comparisons = []
    for name,(x,w) in [('full',(0,21)),('selected',placement)]:
        for k in (1,3,30,100):
            for b in (-10,0,10):
                motion,tip = response(x,w,k,b,320)
                coarse = response(x,w,k,b,160)[0]
                scores = []
                for control in (COARSE,FINE):
                    t,_,r,_ = solve_pulse(rates,d*motion,2,'settled',control)
                    m = channel_metrics(t,r,phase,cfg['visibility'])
                    scores.append(m['success_weighted_average_gate_fidelity'])
                comparisons.append(dict(case=name,stiffness=k,bias_nm=b,motion=motion,
                     tip=tip,mesh_change=abs(coarse-motion),cz=scores[1],
                     time_change=abs(scores[1]-scores[0]),
                     acceptance=m['mean_accepted_reflection_probability']))
    return dict(status='SYNTHETIC_GEOMETRY_SCREEN',fabrication_authorized=False,
                selected_for_fabrication=False,physical_fidelity=None,
                ranking=ranked,refined=score(*placement,320),comparison=comparisons)


if __name__=='__main__':
    print(json.dumps(evaluate(),indent=2,allow_nan=False))

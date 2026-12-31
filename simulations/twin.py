"""Reduced-order TRIFLECT twin. Every operating point is hypothetical."""
import itertools
import json
import sys
from pathlib import Path
import numpy as np
from scipy.linalg import eigh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulations.extension_review import L, EXT, D, FILM, matrices, widths
from simulations.propagate import CASES, OUT
from simulations.reflection_pair import herald
from simulations.predictive import run
from simulations.time_domain_virtual_gate import (
    DEFAULT_CONFIG, validate_config, optimize_cz_detuning, amplitudes_at,
    local_correction, solve_pulse, channel_metrics, COARSE, FINE)

SPAN = L+EXT
LAYOUT = D['cavity']['selected_cavity_hole_layout']


def support(count, stiffness, bias, *, profile=False):
    """Dimensionless springs against a rigid guide. Common fixed tip load."""
    if count < 20 or not np.isfinite([stiffness,bias]).all() or stiffness<0 or abs(bias)>20:
        raise ValueError('Invalid support scenario')
    k,m = matrices('shared',count)
    load = np.eye(2*count)[:,-2]
    base = np.linalg.solve(k,load)
    x = np.linspace(0,SPAN,count+1)[1:]
    # Integrate tributary lengths on the 21 um overlap. Total stiffness
    # is expressed in units of nominal free tip stiffness.
    weights = np.diff(np.clip(np.r_[0,(x[1:]+x[:-1])/2,SPAN],SPAN-21,SPAN))/21
    scale = 1+bias/FILM['diamond_cavity_nm']
    # The smallest bending eigenvalue can lose relative accuracy against
    # high grid modes. Solve Mv = (1/omega^2) Kv for the largest eigenvalue.
    def lowest(stiffness_matrix, mass_matrix):
        last = len(mass_matrix)-1
        return 1/eigh(mass_matrix,stiffness_matrix,subset_by_index=[last,last],
                      eigvals_only=True)[0]
    free = lowest(k,m)
    k *= scale**3
    k[::2,::2] += np.diag(stiffness*weights/base[-2])
    disp = np.linalg.solve(k,load)
    mode = lowest(k,m*scale)
    if min(free,mode)<=0:
        raise ArithmeticError('unstable mode')
    # Displacement sampled at nominal defect, x=-origin shift on original beam.
    probe = L/2-LAYOUT['geometry_origin_shift_from_defect_centre_um']
    if profile:
        return np.interp(np.linspace(0,SPAN,81), np.r_[0,x], np.r_[0,disp[::2]]/base[-2]).tolist()
    response = np.interp(probe,x,disp[::2])/np.interp(probe,x,base[::2])
    return dict(motion=float(response),frequency=float(np.sqrt(mode/free)),
                tip=float(disp[-2]/base[-2]))


def sweep():
    config = validate_config(json.loads(DEFAULT_CONFIG.read_text()))
    rates = config['rates']
    d = optimize_cz_detuning(rates)
    correction = local_correction(amplitudes_at(rates,-d,d))
    rows = []
    for stiffness,bias in itertools.product([0,1,100],[-10,0,10]):
        mech = support(160,stiffness,bias)
        rough = support(80,stiffness,bias)
        mesh = max(abs(mech[k]-rough[k]) for k in mech)
        for drift in [-50,0,50]:
            # Stress a differential tuning gain. No temperature coefficient inferred.
            delta = d*mech['motion']+2*np.pi*drift*1e6
            metrics = []
            for ctl in (COARSE,FINE):
                t,_,r,_ = solve_pulse(rates,delta,2,'settled',ctl)
                ch = channel_metrics(t,r,correction,config['visibility'])
                metrics.append(ch['success_weighted_average_gate_fidelity'])
            change = abs(metrics[1]-metrics[0])
            for power in [.5,1.]:
                # Independent assumed arm loss, never inferred from net plane flux.
                pair = herald(t,r[:2],r[:2],0,power,.75,.0001,.995)
                rows.append(dict(stiffness=stiffness,bias_nm=bias,drift_MHz=drift,
                    arm_B=power,**mech,mesh_delta=mesh,cz=metrics[1],delta=change,
                    target=bool(metrics[1]-change>=.99),
                    accepted=ch['mean_accepted_reflection_probability'],
                    bell=pair['bell_fidelity'],click=pair['one_click']))
    return rows


def dynamic(rows):
    """Replay a fixed policy against independent random streams and heat."""
    results = []
    for r in rows:
        if r['drift_MHz'] != 0:
            continue
        trials = []
        for seed in range(801,809):
            samples = list(run(seed,'fast_noisy','slow_gain',motion_gain=r['motion'],
                               arm_power=r['arm_B']))
            p = np.array([s['click'] for s in samples])
            f = np.array([s['fidelity'] for s in samples])
            trials.append([float(p@f/p.sum()),float(p.mean()),int(np.sum(f>=.99))])
        results.append(dict(stiffness=r['stiffness'],bias_nm=r['bias_nm'],
                            arm_B=r['arm_B'],trials=trials))
    return results


def optical(rows):
    expected = [(CASES[0],True)]+[(c,False) for c in CASES]
    if len(rows)!=len(expected):
        raise ValueError('Incomplete optical run')
    for r,(case,control) in zip(rows,expected):
        params = tuple(r[k] for k in ('mesh_nm','pad_nm','gap_nm','offset_nm','bias_nm'))
        if (params!=case or r['straight'] is not control or
            not np.isfinite(list(r.values())).all() or r['input_flux']<=0 or
            r['window_delta']<0 or abs(r['output_flux']/r['input_flux']-r['ratio'])>1e-9):
            raise ValueError('Invalid flux record')
    q = [r['ratio'] for r in rows]
    return dict(mesh_steps=[abs(q[1]-q[2]),abs(q[2]-q[-1])],
                domain_step=abs(q[2]-q[3]),max_window_step=max(r['window_delta'] for r in rows),
                guided_transmission=None,convergence_verified=False)


def report(rows,flux,trials):
    leakage = json.loads((ROOT/'results/stack_review/summary.json').read_text())['emission_diagnostics']
    return dict(status='SYNTHETIC_ONLY',fabrication_authorized=False,physical_solver_authorized=False,
        measured_gate_fidelity=None,flux=flux,diagnostics=optical(flux),coupled=rows,dynamic=trials,
        emission=leakage,deflections=[
            dict(stiffness=k,bias_nm=b,curve=support(160,k,b,profile=True))
            for k,b in itertools.product([0,1,100],[-10,0,10])],
        holes=list(zip(LAYOUT['hole_centres_x_um'],LAYOUT['hole_radii_um'])),
        profile=[[round(float(x),5),*widths(x)] for x in np.linspace(-2,21,93)])


def publish(rows):
    result = report(rows,json.loads((OUT/'flux.json').read_text()),dynamic(rows))
    payload = json.dumps(result,separators=(',',':'),allow_nan=False)
    template = (ROOT/'tools/twin_template.html').read_text()
    (OUT/'screen.json').write_text(payload+'\n')
    (OUT/'index.html').write_text(template.replace('__DATA__',payload))
    print('Unique CZ conditions passing:',sum(r['target'] for r in rows if r['arm_B']==1),'/ 27')


if __name__=='__main__':
    publish(sweep())

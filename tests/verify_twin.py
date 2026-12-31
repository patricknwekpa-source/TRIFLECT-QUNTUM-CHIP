"""Validate the published snapshot and independently check mechanics limits."""
import copy
import json
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulations.twin import OUT, support, optical, report, sweep, dynamic
from simulations.predictive import run


def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('Unexpectedly accepted an invalid input')


def compare(a,b,path='root'):
    if isinstance(a,dict):
        assert a.keys()==b.keys(),path
        for key in a:
            compare(a[key],b[key],path+'.'+key)
    elif isinstance(a,(list,tuple)):
        assert len(a)==len(b),path
        for i,v in enumerate(a):
            compare(v,b[i],f'{path}[{i}]')
    elif type(a) is float:
        assert np.isclose(a,b,rtol=2e-6,atol=2e-7), (path,a,b)
    else:
        assert a==b and type(a) is type(b),path


def verify():
    r = json.loads((OUT/'screen.json').read_text())
    assert r['status']=='SYNTHETIC_ONLY'
    assert r['measured_gate_fidelity'] is None
    assert r['physical_solver_authorized'] is r['fabrication_authorized'] is False
    d = r['diagnostics']
    assert d['guided_transmission'] is None and d['convergence_verified'] is False
    f = json.loads((OUT/'flux.json').read_text())
    assert f==r['flux'] and optical(f)==d
    assert .9<f[0]['ratio']<1.1
    assert all(0<q['ratio']<1.05 for q in f)
    reject(lambda: optical(f[1:]))
    for key,value in [('input_flux',0),('ratio',float('nan')),('mesh_nm',5),('output_flux',-1)]:
        bad = copy.deepcopy(f)
        bad[1][key] = value
        reject(lambda: optical(bad))
    reject(lambda: support(80,-.1,0))
    reject(lambda: support(80,0,float('nan')))
    reject(lambda: list(run(1,'slow','slow_gain',motion_gain=np.nan)))
    for b in (-10,0,10):
        q = support(160,0,b)
        # Uniform thickness scaling: bending stiffness ~ h^3 and mass ~ h.
        scale = (193+b)/193
        assert abs(q['frequency']-scale)<1e-7
        assert abs(q['motion']*scale**3-1)<1e-5
        chain = [support(160,k,b) for k in (0,1,100)]
        assert chain[0]['frequency']<chain[1]['frequency']<chain[2]['frequency']
        assert chain[0]['tip']>chain[1]['tip']>chain[2]['tip']>0
    rows = r['coupled']
    assert len(rows)==54
    assert len({(x['stiffness'],x['bias_nm'],x['drift_MHz'],x['arm_B']) for x in rows})==54
    assert sum(x['target'] for x in rows if x['arm_B']==1)==5
    for x in rows:
        assert x['target']==(x['cz']-x['delta']>=.99)
        assert 0<=x['delta']<1e-6 and 0<=x['mesh_delta']<1e-3
        assert all(0<=x[k]<=1 for k in ('cz','accepted','click','bell'))
    for s in r['deflections']:
        assert len(s['curve'])==81 and s['curve'][0]==0
        ref = support(160,s['stiffness'],s['bias_nm'])
        assert abs(s['curve'][-1]-ref['tip'])<1e-6
    assert len(r['dynamic'])==18
    for q in r['dynamic']:
        assert len(q['trials'])==8
        assert all(0<=bell<=1 and 0<=click<=1 and 0<=passed<=64
                   for bell,click,passed in q['trials'])
    page = (OUT/'index.html').read_text()
    template = (ROOT/'tools/twin_template.html').read_text()
    assert page==template.replace('__DATA__',(OUT/'screen.json').read_text().strip())
    assert '<video' not in page and '.mp4' not in page
    if '--replay' in sys.argv:
        fresh = sweep()
        compare(r,report(fresh,f,dynamic(fresh)))
    print('Twin geometry, support, optical records, gates and dashboard verified')


if __name__=='__main__':
    verify()

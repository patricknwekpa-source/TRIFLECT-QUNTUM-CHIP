"""Synthetic support selection and vector projection regressions."""
import json
import sys
import tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from check_contact_integral import integral
from simulations.support_search import response, search, evaluate
from simulations.port_runs import JOBS, collect
from simulations.port_projection import fundamental, powers, project

DIR = ROOT/'results/compatibility'


def mechanics():
    data = json.loads((DIR/'support.json').read_text())
    assert data['physical_fidelity'] is None and data['fabrication_authorized'] is False
    assert data['selected_for_fabrication'] is False
    for n in (160,320):
        ranked = search(n)
        assert len(ranked)==61
        best = ranked[0]
        assert best['start_um']==best['length_um']==1
        ref = data['ranking'][0] if n==160 else data['refined']
        assert abs(best['worst_error']-ref['worst_error'])<1e-5
    for k in (1,3,30,100):
        for x,w in [(0,21),(1,1)]:
            expected = integral(0,k,start=x,length=w)
            np.testing.assert_allclose(response(x,w,k,n=320),expected,atol=2e-4,rtol=0)
    for params in [(-1,1,1),(1,0,1),(20,2,1),(1,2,-1),(0,1,np.nan)]:
        try:
            response(*params)
        except ValueError:
            continue
        raise AssertionError(params)
    rows = data['comparison']
    assert len(rows)==24 and max(q['mesh_change'] for q in rows)<.001
    for case,expected in [('full',0),('selected',3)]:
        group = [r for r in rows if r['case']==case]
        assert len(group)==12
        assert sum(r['cz']-r['time_change']>=.99 for r in group)==expected
    if '--replay' in sys.argv:
        fresh = evaluate()
        for a,b in zip(fresh['comparison'],rows,strict=True):
            for key in a:
                if isinstance(a[key],float):
                    assert abs(a[key]-b[key])<1e-5
                else:
                    assert a[key]==b[key]


def projections():
    eps = np.ones((40,40))
    eps[17:23,18:22] = 2.4**2
    e,g,index,residual = fundamental(eps,50)
    assert 1<index<2.6 and residual<1e-8
    for f,b in [(1,0),(0,1),(.3+.2j,.1j)]:
        np.testing.assert_allclose(powers((f+b)*e,(f-b)*g,e,g),[abs(f)**2,abs(b)**2],atol=1e-12)
    d = json.loads((DIR/'ports.json').read_text())
    assert d['guided_transmission_verified'] is d['fabrication_authorized'] is False
    assert d['measured_transmission'] is None and d['within_half_point'] is False
    runs = d['runs']
    assert abs(runs[0]['T']-1)<.005 and runs[0]['R']<.001
    for r,job in zip(runs,JOBS,strict=True):
        assert (r['mesh_nm'],r['pad_nm'],r['straight'])==job
        a,b = r['ports']
        assert 0<r['T']<=1 and 0<=r['R']<=1
        assert max(a['residual'],b['residual'])<1e-7
        assert abs(r['T']-b['forward']/a['forward'])<1e-10
        assert abs(r['R']-a['backward']/a['forward'])<1e-10
    if '--control' in sys.argv:
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            collect(folder,JOBS[:1])
            check = project(folder/'0.final',*JOBS[0])
            assert abs(check['T']-runs[0]['T'])<1e-4 and check['R']<.001


if __name__=='__main__':
    mechanics()
    projections()
    print('Contact search, integral comparison and directional port checks passed')

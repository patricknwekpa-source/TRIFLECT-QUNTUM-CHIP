"""Exploratory Yee port projection at 619 nm. No hardware authorization."""
import json
import sys
from pathlib import Path
import numpy as np
from scipy.sparse import diags, eye, hstack, kron, vstack
from scipy.sparse.linalg import eigs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulations.port_runs import JOBS
from simulations.propagate import N, WL


def fundamental(eps,dx,clad=1.):
    """Solve transverse E and G=(Hz,-Hy) with the longitudinal components eliminated."""
    if eps.ndim!=2 or min(eps.shape)<6 or not np.isfinite(eps).all() or eps.min()<1-1e-6:
        raise ValueError('Invalid port')
    ny,nz = np.array(eps.shape)-2
    ep = eps[1:-1,1:-1].ravel()
    def diff(n):
        return diags([-np.ones(n),np.ones(n-1)],[0,1])/dx
    dy = kron(diff(ny),eye(nz))
    dz = kron(eye(ny),diff(nz))
    grad = vstack([dy,dz])
    curl = hstack([-dz,dy])
    dt = .54*dx
    k0 = 2*np.pi/WL
    omega = 2*np.sin(k0*dt/2)/dt
    A = omega*eye(2*len(ep))-grad@diags(1/ep)@grad.T/omega
    B = omega*diags(np.tile(ep,2))-curl.T@curl/omega
    op = (A@B).tocsc()
    vals,vec = eigs(op,k=1,sigma=(omega*ep.max()**.5)**2*1.001,
                    tol=1e-11,v0=np.random.default_rng(11).normal(size=op.shape[0]))
    beta = np.sqrt(vals[0].real)
    e = vec[:,0].real
    g = B@e/beta
    err = np.linalg.norm(A@g-beta*e)/(beta*np.linalg.norm(e))
    if not (abs(vals[0].imag)<1e-10 and err<1e-7 and 0<beta*dx/2<1):
        raise ArithmeticError('Non-propagating mode or large residual')
    neff = 2*np.arcsin(beta*dx/2)/(dx*k0)
    # The monitor averages both adjacent x-half samples onto the E plane.
    g *= np.sqrt(1-(beta*dx/2)**2)
    norm = e@g
    if not (norm>0 and neff>clad):
        raise ArithmeticError('No forward confined candidate')
    return e/np.sqrt(norm),g/np.sqrt(norm),float(neff),float(err)


def powers(E,G,e,g):
    if E.shape!=e.shape or G.shape!=g.shape or not np.isfinite([E,G]).all():
        raise ValueError('Invalid transverse fields')
    a,b = E@g,G@e
    return float(abs((a+b)/2)**2),float(abs((a-b)/2)**2)


def project(path,dx,pad,straight):
    n = 2*int(np.ceil(pad/dx))
    data = np.loadtxt(path).reshape(2,n,n,9)
    ports = []
    for i,plane in enumerate(data):
        clad = N['silica']['n_real'] if i and not straight else 1.
        e,g,index,err = fundamental(plane[:,:,0],dx,clad)
        v = plane[1:-1,1:-1,1:].reshape(-1,8)
        ey,ez,hy,hz = (v[:,::2]+1j*v[:,1::2]).T
        E,G = np.r_[ey,ez],np.r_[hz,-hy]
        f,b = powers(E,G,e,g)
        ports.append(dict(neff=index,residual=err,forward=f,backward=b,
                          net=float(np.vdot(E,G).real)))
    left,right = ports
    if left['forward']<=0:
        raise ValueError('No launched mode')
    return dict(ports=ports,T=right['forward']/left['forward'],
                R=left['backward']/left['forward'],
                back_at_output=right['backward']/left['forward'])


def summarize(folder):
    rows = []
    for i,job in enumerate(JOBS):
        early,late = [project(folder/f'{i}.{suffix}',*job) for suffix in ('early','final')]
        rows.append(dict(mesh_nm=job[0],pad_nm=job[1],straight=job[2],
                         window_step=abs(early['T']-late['T']),**late))
    t = [r['T'] for r in rows]
    # Diagnostic thresholds only. These are not an authorization rule.
    steps = [abs(t[1]-t[2]),abs(t[2]-t[4])]
    domain = abs(t[2]-t[3])
    return dict(status='SYNTHETIC_UNQUALIFIED',runs=rows,
                mesh_steps=steps,
                domain_step=domain,
                within_half_point=max(*steps,domain,abs(1-t[0]),
                                      *(r['window_step'] for r in rows))<=.005,
                guided_transmission_verified=False,
                measured_transmission=None,fabrication_authorized=False)


if __name__=='__main__':
    print(json.dumps(summarize(Path(sys.argv[1])),indent=2,allow_nan=False))

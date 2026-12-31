"""Dimensionless free-beam and scalar cross-section screens for the candidate."""
import json
import sys
from pathlib import Path
import numpy as np
from scipy.linalg import eigh
from scipy.sparse import diags, kronsum
from scipy.sparse.linalg import eigsh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulations.shared_junction import D, C, FILM, widths, W
from simulations.diamond_screen import N, WL

OUT = ROOT/"results/extension_review"
L = D["cavity"]["selected_cavity_hole_layout"]["beam_length_um"]
H = D["cavity"]["geometry_nm"]["diamond_thickness"]
EXT = W["access_length_um"]+W["overlap_length_um"]-C["length_um"]


def matrices(kind, count):
    """Out-of-plane Euler-Bernoulli, common E and density set to one."""
    length = L + (EXT if kind=="shared" else 0)
    h = (FILM["diamond_cavity_nm"] if kind=="shared" else H)/1000
    dx = length/count
    K = np.zeros((2*count+2,)*2)
    M = np.zeros_like(K)
    for i in range(count):
        x = (i+.5)*dx-(L-C["length_um"])
        w = C["width_start_um"]
        if x>0 and kind=="shared":
            w = widths(x-W["access_length_um"])[0]/1000
        elif x>0 and kind=="original":
            w += (C["width_end_um"]-w)*x/C["length_um"]
        s = slice(2*i,2*i+4)
        # Rotational degree of freedom scaled by element length.
        K[s,s] += w*h**3/(12*dx**3)*np.array([
            [12,6,-12,6],[6,4,-6,2],[-12,-6,12,-6],[6,2,-6,4]])
        M[s,s] += w*h*dx/420*np.array([
            [156,22,54,-13],[22,4,13,-3],[54,13,156,-22],[-13,-3,-22,4]])
    return K[2:,2:], M[2:,2:]


def beam(kind, count):
    k,m = matrices(kind, count)
    frequency = np.sqrt(eigh(k,m,subset_by_index=[0,0],eigvals_only=True)[0])
    compliance = np.linalg.solve(k,np.eye(len(k))[:,-2])[-2]
    return float(frequency),float(compliance)


def section(x, dx, pad):
    """Scalar Helmholtz with fractional-cell permittivity, dimensions in nm."""
    wd, ws = widths(x)
    h = FILM["diamond_cavity_nm"]
    film = W["sin_waveguide_thickness_nm"]
    y = np.arange(-500-pad,500+pad,dx)+dx/2
    z = np.arange(-film-pad,200+pad,dx)+dx/2
    def fraction(a, lo, hi):
        return np.maximum(0,np.minimum(a+dx/2,hi)-np.maximum(a-dx/2,lo))/dx
    eps = np.ones((len(z),len(y)))
    if ws:
        eps[z < -film] = N["silica"]["n_real"]**2
        eps += (N["silicon_nitride"]["n_real"]**2-1)*np.outer(
            fraction(z,-film,0),fraction(y,-ws/2,ws/2))
    diamond = np.outer(fraction(z,0,h),fraction(y,-wd/2,wd/2))
    eps += (N["diamond"]["n_real"]**2-1)*diamond
    def lap(n):
        return diags([1.,-2.,1.],[-1,0,1],shape=(n,n))
    op = kronsum(lap(len(y)),lap(len(z)))/(2*np.pi*dx/WL)**2+diags(eps.ravel())
    val,vec = eigsh(op.tocsc(),k=1,sigma=N["diamond"]["n_real"]**2,
                    v0=np.ones(eps.size),tol=1e-9)
    return [float(np.sqrt(val[0])),float(diamond.ravel()@(vec[:,0]**2))]


def review():
    mechanical = []
    for count in (40,80,160):
        f,c = beam("original",count)
        g,b = beam("shared",count)
        mechanical.append(dict(elements=count,frequency_ratio=g/f,compliance_ratio=b/c))
    sections = []
    for x in (-2,0,4,12,16.5,21):
        coarse = section(x,20,600)
        fine = section(x,10,600)
        wide = section(x,10,800)
        sections.append(dict(x_um=x,neff=wide[0],diamond_field_fraction=wide[1],
                             mesh_delta=abs(coarse[0]-fine[0]),domain_delta=abs(wide[0]-fine[0])))
    return dict(status="REDUCED_MODELS_ONLY",fabrication_authorized=False,
                physical_solver_authorized=False,measured_transmission=None,
                simulated_port_transmission=None,mechanical=mechanical,sections=sections)


if __name__=="__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    result = json.dumps(review(),indent=2,allow_nan=False)
    (OUT/"summary.json").write_text(result+"\n")
    print(result)

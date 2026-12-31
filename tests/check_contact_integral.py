"""Static cross-check from cantilever flexibility, without FEM shape functions."""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.twin import SPAN, L, LAYOUT, widths, support


def integral(bias,k,n=400,*,start=0,length=21):
    # G(x,y) = integral_0^min(x,y) (x-u)(y-u) / EI(u) du
    # E and common section constants cancel in the displacement ratio.
    step = length/n
    nodes = SPAN-21+start+(np.arange(n)+.5)*step
    probe = L/2-LAYOUT['geometry_origin_shift_from_defect_centre_um']
    pts = np.r_[nodes,probe,SPAN]
    u = (np.arange(4096)+.5)*SPAN/4096
    inv_width = 1/np.array([widths(max(-2,x-SPAN+21))[0] for x in u])
    x = pts[:,None]
    y = pts[None,:]
    distance = np.minimum(x,y)
    a,b,c = [np.interp(distance,np.linspace(0,SPAN,len(u)+1),
                       np.r_[0,np.cumsum(inv_width*u**m)]*SPAN/len(u)) for m in range(3)]
    green = a*x*y-b*(x+y)+c
    free = green[:,-1].copy()
    foundation = k/(n*free[-1])
    green *= (193/(193+bias))**3
    responses = np.linalg.solve(np.eye(n)+foundation*green[:n,:n],green[:n,-1])
    return (green[-2:,-1]-foundation*green[-2:,:n]@responses)/free[-2:]


if __name__=='__main__':
    errors = []
    for b in (-10,0,10):
        for k in (0,1,100):
            m = support(160,k,b)
            target = integral(b,k)
            errors.extend(abs(target-[m['motion'],m['tip']]))
    print('Maximum FEM to integral displacement discrepancy',max(errors))
    assert max(errors)<2e-4

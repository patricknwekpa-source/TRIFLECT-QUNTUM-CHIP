"""Synthetic full-vector junction runs. No sample or mask inputs."""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.extension_review import N, WL, widths, FILM, W

OUT = ROOT/'results/twin'
# mesh, transverse half-domain, lift, registration error, diamond thickness bias (nm)
CASES = [(50,1000,0,0,0),(40,1000,0,0,0),(40,1200,0,0,0),
         (40,1000,40,0,0),(40,1000,0,100,0),(40,1000,0,0,-10),
         (40,1000,0,0,10),(100/3,1000,0,0,0)]


def run(exe, case, straight=False, *, planes=None, travel=110000):
    dx,pad,gap,offset,bias = case
    if W['sin_waveguide_thickness_nm'] != 100 or W['overlap_length_um'] != 21:
        raise ValueError('Revisit grid and monitor locations')
    n = math.ceil(27000/dx)
    indices = [N[k]['n_real'] for k in ('diamond','silicon_nitride','silica')]
    rows = [[dx,pad,travel,*indices,WL,n]]
    for i in range(n):
        x = (i+.5)*dx/1000-4
        wd,ws = widths(max(-2,min(x,21)))
        if x>21:
            wd = 0
        if straight:
            wd,ws = widths(-2)
        rows.append([wd,ws,FILM['diamond_cavity_nm']+bias,gap,offset])
    data = '\n'.join(' '.join(map(str,r)) for r in rows)
    raw = subprocess.check_output([exe] if planes is None else [exe,planes],input=data,text=True,
          env={**os.environ,'OMP_NUM_THREADS':os.getenv('OMP_NUM_THREADS','4')})
    early_in,early_out,fin,fout = map(float,raw.split())
    if not (fin>0 and early_in>0 and all(map(math.isfinite,[fin,fout,early_in,early_out]))):
        raise ArithmeticError(raw)
    return dict(mesh_nm=dx,pad_nm=pad,gap_nm=gap,offset_nm=offset,bias_nm=bias,
                straight=straight,input_flux=fin,output_flux=fout,ratio=fout/fin,
                window_delta=abs(fout/fin-early_out/early_in))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compare',action='store_true',help='Check committed results without overwriting')
    parser.add_argument('--control',action='store_true',help='Only run the straight control')
    args = parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'yee'
        subprocess.run(['g++','-std=c++17','-O3','-fopenmp',str(Path(__file__).with_name('junction_fdtd.cpp')),'-o',exe],check=True)
        results = []
        jobs = [(CASES[0],True)]
        if not args.control:
            jobs.extend((c,False) for c in CASES)
        for job in jobs:
            results.append(run(exe,*job))
            print(results[-1],flush=True)
        if args.compare or args.control:
            expected = json.loads((OUT/'flux.json').read_text())
            if len(expected)!=1+len(CASES):
                raise ValueError('Incomplete baseline')
            for a,b in zip(results,expected):
                for key,value in a.items():
                    if not math.isclose(value,b[key],rel_tol=2e-4,abs_tol=2e-5):
                        raise ValueError((key,value,b[key]))
            print('Matched',len(results),'saved flux cases')
            sys.exit(0)
        (OUT/'flux.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')

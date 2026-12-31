"""Save actual time-staggered Yee monitor data for uncalibrated projection."""
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.propagate import run

# nm, half width nm, control
JOBS = [(50,1000,True),(50,1000,False),(40,1000,False),(40,1200,False),
        (100/3,1000,False)]


def collect(folder, jobs=JOBS):
    folder.mkdir(parents=True,exist_ok=True)
    exe = folder.resolve()/'yee'
    subprocess.run(['g++','-std=c++17','-O3','-march=native','-fopenmp',
                    str(Path(__file__).with_name('junction_fdtd.cpp')),'-o',exe],check=True)
    for i,(dx,pad,straight) in enumerate(jobs):
        print(run(exe,(dx,pad,0,0,0),straight,planes=folder/str(i),travel=145000),flush=True)


if __name__=='__main__':
    collect(Path(sys.argv[1]))

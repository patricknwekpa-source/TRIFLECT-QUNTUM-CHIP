"""Paired held-out synthetic trials, delayed feedback and detector recovery."""
import csv
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.feedback import T, pulse, step, herald

OUT = ROOT/"results/predictive"
SEEDS = range(101,109)
CASES = {"slow": (67,1,1.), "delayed": (67,3,1.),
         "fast_noisy": (29,3,2.5)}
SIGMA = np.array([.008,.008,.012])


def kalman(state, cov, observed, variance, lag):
    # Independent level and slope filters. Each observation is processed once.
    F = np.array([[1.,1.],[0.,1.]])
    state = state@F.T
    pred = F@cov@F.T + np.diag([.004**2,.002**2])
    k = pred[:,:,0]/(pred[:,0,0]+variance)[:,None]
    state += k*(observed-state[:,0])[:,None]
    cov = pred-k[:,:,None]*pred[:,None,0,:]
    return state, cov, state[:,0]+lag*state[:,1]


def run(seed, case, policy, n=64, *, motion_gain=1., arm_power=1.):
    """Optional signed static gain and arm B transmission for support stress tests."""
    if not np.isfinite(motion_gain) or not 0 <= arm_power <= 1:
        raise ValueError("Invalid motion or power assumption")
    period, lag, noise = CASES[case]
    rng = np.random.default_rng(seed)
    sigma = noise*SIGMA
    errors = rng.normal(size=(n,3))*sigma
    drift = np.cumsum(rng.normal(size=(n,3))*[.003,.003,.009],axis=0)
    gains = 1+rng.uniform(-.15,.15,2)
    initial = np.array([.4,-.4,.16])
    command = initial+errors[0]
    changes = [command[:2].copy()]
    response = np.array([step(300*(i+1)) for i in range(n)])
    state = np.column_stack((command,np.zeros(3)))
    cov = np.tile(np.diag([.001,.0001]),(3,1,1))
    heat = np.zeros(2)
    history = []
    busy = 0.
    for i in range(n):
        if i >= lag:
            measured, applied = history[i-lag]
            old = command.copy()
            if policy == "slow_gain":
                command = old+.25*measured
            elif policy == "adaptive":
                k = np.clip(.2+.15*abs(measured)/sigma,.25,1.)
                command = old+k*measured
            elif policy == "kalman":
                state,cov,command = kalman(state,cov,measured+applied,sigma**2,lag)
            else:
                raise ValueError("Unknown policy")
            command = np.clip(command,-.7,.7)
            changes.append(command[:2]-old[:2])
        elif i:
            changes.append(np.zeros(2))
        # Lumped thermal relaxation, drive heating and cross-talk in normalized units.
        drive = command[:2]**2
        heat += .12*(np.sin(2*np.pi*i/period)+drive+.2*drive[::-1]-heat)
        motion = response[:i+1][::-1]@np.asarray(changes)
        applied = np.r_[motion,command[2]]
        detuning = initial[:2]+drift[i,:2]+heat*[.05,-.035]
        residual = np.r_[detuning-gains*(1-.04*heat)*motion*motion_gain,
                         initial[2]+drift[i,2]+.14*heat.mean()-command[2]]
        history.append((residual+errors[i+1] if i+1<n else residual,applied))
        a = pulse(residual[0],.95)
        b = pulse(residual[1],1.05)*np.exp(1j*residual[2])
        result = herald(T,a,b,0,arm_power,.75,.0001,.995)
        # One skipped cycle following a registered click, averaged over histories.
        live = 1-busy
        busy = live*result["one_click"]
        yield dict(seed=seed,case=case,policy=policy,cycle=i,phase=residual[2],
                   heat_a=heat[0],heat_b=heat[1],live=live,click=busy,
                   fidelity=result["bell_fidelity"])


def study():
    rows = []
    for case in CASES:
        for policy in ("adaptive","slow_gain","kalman"):
            for seed in SEEDS:
                trial = list(run(seed,case,policy))
                p = np.array([x["click"] for x in trial])
                f = np.array([x["fidelity"] for x in trial])
                rows.append(dict(case=case,policy=policy,seed=seed,
                                 passing=int(sum(f>=.99)),minimum=min(f),
                                 fidelity=p@f/p.sum(),click=p.mean()))
    return rows


if __name__=="__main__":
    OUT.mkdir(exist_ok=True,parents=True)
    rows = study()
    with (OUT/"synthetic.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for case in CASES:
        for policy in ("adaptive","slow_gain","kalman"):
            group = [r for r in rows if r["case"]==case and r["policy"]==policy]
            print(case,policy,sum(r["passing"] for r in group),min(r["minimum"] for r in group),
                  np.mean([r["click"] for r in group]))

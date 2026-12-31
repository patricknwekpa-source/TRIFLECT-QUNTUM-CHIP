"""Synthetic control timing sweep with an optional second optical transition."""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from simulations.time_domain_virtual_gate import (
    DEFAULT_CONFIG, TARGET, amplitudes_at, channel_metrics, local_correction,
    optimize_cz_detuning, validate_config,
)

OUTPUT = ROOT / "results/control_timing"
LEADS = np.arange(1., 4.26, .25)
STRENGTHS = (0., .2, .5)


def integrate(rates, d, width, dt, strengths=STRENGTHS):
    """Batch RK4. Time in ns, coupling ratios relative to the main transition."""
    if not np.isfinite([width, dt, d, *strengths]).all() or min(width, dt) <= 0 or min(strengths) < 0:
        raise ValueError("Invalid integration parameters")
    ex, loss, g, decay, phi, offset = [
        rates[key + "_rad_per_s"] * 1e-9 for key in (
            "kappa_external", "kappa_internal", "emitter_cavity_coupling_g",
            "emitter_population_decay_gamma", "emitter_pure_dephasing_gamma_phi",
            "emitter_detuning")]
    gamma = decay/2 + phi
    primary = -1j*g*np.array([1, 0, 1, 0])
    secondary = -1j*g*np.asarray(strengths)[:, None, None]
    branch = 1j*d*1e-9*np.array([-1, -1, 1, 1])
    grid = np.linspace(-8*width, 8*width+120, round((16*width+120)/dt)+1)
    h = grid[1]-grid[0]
    state = np.zeros((3, len(strengths), len(LEADS), 4), complex)
    gram = np.zeros(state.shape[1:]+(4,), complex)
    sink = np.zeros(state.shape[1:])
    root = np.sqrt(ex)

    def drive(t):
        return np.exp(-.25*(t/width)**2)/(2*np.pi*width**2)**.25

    def rhs(t, y):
        a, b, c = y
        ramp = .5*(1+np.tanh(2*(t/width+LEADS[:, None])))
        return np.array([(branch*ramp-(ex+loss)/2)*a + primary*b + secondary*c + root*drive(t),
                         (1j*offset-gamma)*b + primary*a,
                         (1j*(offset+2*g)-gamma)*c + secondary*a])

    for i, t in enumerate(grid):
        weight = h/2 if i in (0, len(grid)-1) else h
        v = drive(t)-root*state[0]
        gram += weight*v[..., :, None]*v[..., None, :].conj()
        sink += weight*(loss*abs(state[0])**2 + 2*gamma*(abs(state[1])**2+abs(state[2])**2))
        if i == len(grid)-1:
            break
        k1 = rhs(t, state)
        k2 = rhs(t+h/2, state+h*k1/2)
        k3 = rhs(t+h/2, state+h*k2/2)
        k4 = rhs(t+h, state+h*k3)
        state += h*(k1+2*k2+2*k3+k4)/6
    tail = np.sum(abs(state)**2, axis=0)
    residual = abs(1-gram.diagonal(axis1=-2, axis2=-1).real-sink-tail)
    if not np.isfinite(residual).all() or residual.max()>1e-5 or tail.max()>1e-6:
        raise ValueError((residual.max(), tail.max()))
    return gram


def scores(matrix, correction, visibility):
    # Represent the integrated Gram matrix by four discrete orthogonal modes.
    eigen, vectors = np.linalg.eigh(matrix)
    if eigen.min() < -1e-8:
        raise ValueError("Nonpositive channel")
    modes = vectors*np.sqrt(np.maximum(eigen, 0))
    modes[:, [0, -1]] *= np.sqrt(2)
    result = channel_metrics(np.arange(4), modes, correction, visibility)
    return np.array([result[k] for k in ("success_weighted_average_gate_fidelity",
                                          "mean_accepted_reflection_probability",
                                          "conditional_choi_process_fidelity")])


def run():
    cfg = validate_config(json.loads(DEFAULT_CONFIG.read_text()))
    rates = cfg["rates"]
    d = optimize_cz_detuning(rates)
    correction = local_correction(amplitudes_at(rates, -d, d))
    rows = []
    for width in (2, 8, 16):
        coarse, fine = [integrate(rates, d, width, dt) for dt in (.04, .02)]
        for j, ratio in enumerate(STRENGTHS):
            for k, lead in enumerate(LEADS):
                a, b = [scores(m[j, k], correction, cfg["visibility"]) for m in (coarse, fine)]
                delta = max(abs(a-b))
                if delta > 1e-5:
                    raise ValueError("Refinement failed")
                rows.append(dict(width_ns=width, secondary_ratio=ratio, lead_sigma=lead,
                                 lead_ns=lead*width, fidelity=b[0], acceptance=b[1], choi=b[2],
                                 max_delta=delta, synthetic_pass=bool(b[0]-delta >= TARGET)))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with (OUTPUT/"synthetic_sweep.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    print(len(run()), "synthetic timing scenarios")

"""Synthetic local phase calibration and false-click sensitivity."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from simulations.control_timing import (DEFAULT_CONFIG, OUTPUT, LEADS, integrate,
    validate_config, optimize_cz_detuning, amplitudes_at, local_correction, scores)


def click(f, p, efficiency, dark):
    """A missed signal followed by a false click gives a maximally mixed output."""
    if not all(0 <= x <= 1 for x in (f, p, efficiency, dark)):
        raise ValueError("Expected probabilities")
    signal = efficiency*p
    false = (1-signal)*dark
    total = signal+false
    return total, (signal*f+false/4)/total if total else None


def run():
    cfg = validate_config(json.loads(DEFAULT_CONFIG.read_text()))
    rates, vis = cfg["rates"], cfg["visibility"]
    d = optimize_cz_detuning(rates)
    base = local_correction(amplitudes_at(rates, -d, d))
    matrices = {w: integrate(rates, d, w, .02, (.2, .5)) for w in (8, 2, 16)}
    train = matrices[8][1, list(LEADS).index(3.)]

    def phases(x):
        return base*np.exp(1j*np.array([0, x[0], x[1], sum(x)]))

    fit = minimize(lambda x: -scores(train, phases(x), vis)[0], [0., 0.],
                   method="BFGS", options={"gtol": 1e-7})
    if not fit.success:
        raise RuntimeError(fit.message)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for w, batch in matrices.items():
        for i, ratio in enumerate((.2, .5)):
            for lead in (2.5, 3., 3.5):
                m = batch[i, list(LEADS).index(lead)]
                original, p, _ = scores(m, base, vis)
                for visibility in (vis, .97):
                    for fraction in (0., .55, 1.):
                        fixed = phases(fraction*fit.x)
                        f, accepted, _ = scores(m, fixed, visibility)
                        if abs(p-accepted)>1e-10:
                            raise ValueError("Phase changed acceptance")
                        for eta, dark in ((1., 0.), (.75, .001), (.75, .02)):
                            prob, conditional = click(f, p, eta, dark)
                            rows.append(dict(phase_fraction=fraction, width_ns=w, ratio=ratio, lead_sigma=lead,
                                spin_phase_rad=fraction*fit.x[0], control_phase_rad=fraction*fit.x[1],
                                baseline_at_nominal_visibility=original, acceptance=p,
                                visibility=visibility, corrected=f, efficiency=eta,
                                false_click_per_miss=dark, click_probability=prob,
                                click_conditioned_fidelity=conditional))
    with (OUTPUT/"synthetic_phase.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    run()

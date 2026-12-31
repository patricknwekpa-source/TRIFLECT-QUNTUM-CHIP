"""Regression checks for the synthetic temporal-mode channel, not device sign-off."""
import copy
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulations.time_domain_virtual_gate import (
    DEFAULT_CONFIG, STATUS, TARGET, TARGET_DIAG, channel_metrics, solve_pulse
)
from simulations.layer2_virtual_gate_benchmark import validate_config, optimize_cz_detuning
from simulations.virtual_motion_robustness import amplitudes_at, local_correction


def must_reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("Invalid case was accepted.")


def main():
    raw=DEFAULT_CONFIG.read_bytes();config=json.loads(raw)
    v=validate_config(config);rates=v["rates"]
    d=optimize_cz_detuning(rates)
    c=local_correction(amplitudes_at(rates,-d,d))
    t=np.linspace(-8,8,1601)
    u=np.exp(-t*t/4)/(2*np.pi)**.25
    identity=np.ones(4,complex)
    ideal=channel_metrics(t,TARGET_DIAG[:,None]*u,identity,1.)
    assert abs(ideal["success_weighted_average_gate_fidelity"]-1)<1e-10
    assert abs(ideal["mean_accepted_reflection_probability"]-1)<1e-10
    loss=channel_metrics(t,.5*TARGET_DIAG[:,None]*u,identity,1.)
    assert abs(loss["success_weighted_average_gate_fidelity"]-1)<1e-10
    assert abs(loss["mean_accepted_reflection_probability"]-.25)<1e-10
    assert loss["conventional_cptp_average_gate_fidelity"] is None
    # Time-tagged basis information reduces fidelity despite equal branch power.
    grid=np.linspace(0,4,401)
    r=np.array([np.sin((i+1)*np.pi*grid/4)/2 for i in range(4)])
    distinct=channel_metrics(grid,r,identity,1.)
    assert abs(distinct["success_weighted_average_gate_fidelity"]-.4)<1e-10
    assert abs(distinct["mean_accepted_reflection_probability"]-.5)<1e-10
    must_reject(lambda:channel_metrics(t,TARGET_DIAG[:,None]*u,TARGET_DIAG,1.))
    must_reject(lambda:channel_metrics(t,2*TARGET_DIAG[:,None]*u,identity,1.))
    must_reject(lambda:channel_metrics(t,TARGET_DIAG[:,None]*u,identity,1.1))
    must_reject(lambda:solve_pulse(rates,d,0))
    bad=copy.deepcopy(config);bad["not_measured_device_data"]=False
    must_reject(lambda:validate_config(bad))
    # Physical ablation: no branch-dependent motion; cannot produce CZ in this model.
    t,u,r,_=solve_pulse(rates,0.,2.)
    static=channel_metrics(t,r,local_correction(amplitudes_at(rates,0.,0.)),v["visibility"])
    assert static["success_weighted_average_gate_fidelity"]<.5
    report=json.loads((ROOT/"results/time_domain_virtual_gate/summary.json").read_text())
    assert report["status"]==STATUS and report["source_configuration_sha256"]==hashlib.sha256(raw).hexdigest()
    assert report["source_model_sha256"]==hashlib.sha256((ROOT/"simulations/time_domain_virtual_gate.py").read_bytes()).hexdigest()
    assert report["not_measured_device_data"] is True and report["not_calibrated_device_data"] is True
    assert report["physical_solver_authorized"] is False and report["fabrication_authorized"] is False
    rows=report["scenarios"];assert len(rows)==14 and 0<report["scenario_target_pass_count"]<14
    for row in rows:
        assert row["synthetic_target_pass"]==(row["fidelity_minus_refinement_delta"]>=TARGET)
        assert row["fidelity_refinement_abs"]<=report["refinement_limit"]
        assert row["accepted_reflection_refinement_abs"]<=report["refinement_limit"]
        assert row["energy_balance_max_abs"]<5e-6 and row["terminal_energy_max"]<1e-7
        assert row["conventional_cptp_average_gate_fidelity"] is None
    p={(r["trajectory"],r["pulse_intensity_rms_width_ns"]):r for r in rows}
    assert not p[("settled",.25)]["synthetic_target_pass"]
    assert p[("settled",2.)]["synthetic_target_pass"]
    assert not p[("late_ramp",8.)]["synthetic_target_pass"]
    assert abs(p[("settled",32.)]["success_weighted_average_gate_fidelity"]-report["steady_state_reference"]["success_weighted_average_gate_fidelity"])<5e-5
    print("Time-domain synthetic regression tests passed (including passivity and no-motion ablation).")

if __name__=="__main__":
    main()

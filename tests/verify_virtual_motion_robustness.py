#!/usr/bin/env python3
"""Validate the synthetic motion ablation, fixed correction and evidence limits."""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulations.virtual_motion_robustness import DEFAULT_CONFIG, STATUS, build_report, metrics
from simulations.layer2_virtual_gate_benchmark import evaluate_gate, validate_config

raw=DEFAULT_CONFIG.read_bytes()
config=json.loads(raw)
report,rows=build_report(config,hashlib.sha256(raw).hexdigest())
assert report["status"]==STATUS
assert report["not_measured_device_data"] and report["not_calibrated_device_data"]
assert not report["fabrication_authorized"] and not report["physical_solver_authorized"]
expected=evaluate_gate(validate_config(config)["rates"], config["structural_branch_coherence_visibility"])
nominal=report["motion_enabled_nominal"]
assert math.isclose(nominal["success_weighted_average_gate_fidelity"],expected["success_weighted_average_gate_fidelity"],abs_tol=1e-12)
assert math.isclose(nominal["mean_accepted_reflection_probability"],expected["accepted_reflection_probability_per_attempt_maximally_mixed_input"],abs_tol=1e-12)
assert nominal["conventional_cptp_average_gate_fidelity"] is None
assert nominal["cz_phase_error_abs_deg"]<1e-8
static=report["motion_removed_static_ablation"]
assert abs(static["nonlocal_phase_deg"])<1e-8
assert abs(static["cz_phase_error_abs_deg"]-180)<1e-8
assert static["success_weighted_average_gate_fidelity"]<nominal["success_weighted_average_gate_fidelity"]
assert len(rows)==report["grid_points"]==len({(r["internal_external_loss_ratio"],r["detuning_scale_error_fraction"],r["structural_visibility"]) for r in rows})
for row in rows:
    for name in ("conditional_choi_process_fidelity","success_weighted_average_gate_fidelity","mean_accepted_reflection_probability"):
        assert 0<=row[name]<=1+1e-12
    assert row["min_basis_accepted_reflection_probability"]<=row["mean_accepted_reflection_probability"]<=row["max_basis_accepted_reflection_probability"]+1e-12
match=next(r for r in rows if r["internal_external_loss_ratio"]==report["nominal_loss_ratio"]
           and r["detuning_scale_error_fraction"]==0 and r["structural_visibility"]==report["nominal_visibility"])
assert math.isclose(match["success_weighted_average_gate_fidelity"],nominal["success_weighted_average_gate_fidelity"],abs_tol=1e-12)
assert any(r["success_weighted_average_gate_fidelity"]<nominal["success_weighted_average_gate_fidelity"] for r in rows)
for bad in (np.array([1,1,1,-1]), np.array([1,1,1,2])):
    try:
        metrics(np.ones(4),bad,1)
    except ValueError: pass
    else: raise AssertionError("Nonlocal/nonunitary phase correction accepted")
promoted=copy.deepcopy(config)
promoted["not_measured_device_data"]=False
try:
    build_report(promoted,"bad")
except ValueError: pass
else: raise AssertionError("Promoted evidence flag accepted")
print("PASS: static ablation, nominal reproduction, fixed local phase, joint synthetic grid, no readiness promotion.")

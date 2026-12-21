# TRIFLECT v0.5 — Full-stack inputs, coupled multiphysics and optimisation

**Software engineering milestone. Physical measurements and fabrication are not claimed.**

## Remaining software work addressed

| Earlier gap | v0.5 contribution | What is still needed |
|---|---|---|
| As-built 3-D geometry contract | Sample/process/coordinate-registered 3-D region and optical-material evidence validator, emitter and port checks, overlap checks. | Actual metrology/CAD export and detailed holes, taper profiles, sidewalls, roughness and a solver-ready mesh. |
| 3-D coupled AlN multiphysics | Layered 3-D Hex8 finite-element formulation coupling mechanical displacement and electric potential in a piezoelectric stack. | Sample-specific device-frame tensors and geometry, electrode/substrate/thermal extensions, convergence and independent calibration. |
| Whole-chip optimisation | Source-hashed multi-component response-surface optimiser, leave-one-out validation, Pareto reporting and bounded robust score. | A complete traceable sweep dataset covering the chip's subsystem models; direct re-simulation of proposed candidates. |
| Experimental validation | Model/experiment uncertainty comparison pipeline with standardised residuals and coverage statistics. | Actual calibrated raw data and qualified subsystem review. |

## New entry points

- `simulations/aln_3d_piezoelectric_fem.py`
- `tools/validate_asbuilt_3d_stack.py`
- `simulations/multicomponent_design_optimisation.py`
- `tools/compare_model_to_experiment.py`

Each has an intentionally incomplete input template. The new CI job tests fail-closed behaviour and synthetic mathematical fixtures. Synthetic inputs are not physical evidence.

## Physical work that remains external

The repository cannot measure the actual chip's cryogenic SnV spectrum, fabricated geometry, optical constants, DBR coating, port losses or AlN properties. It also cannot fabricate the chip, inspect a fabricated device or obtain foundry DRC/LVS acceptance. These require a real sample, calibrated instruments, qualified laboratory personnel, a process/foundry PDK and documented approvals.

The v0.5 software does not authorise a physical solver run on assumed dimensions or a fabrication release. No device-specific optical performance, measured entanglement, fabrication yield or actuator response is claimed.

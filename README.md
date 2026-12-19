# TRIFLECT — Three-Layer Mirror-Inspired Spin–Photon Quantum Interconnect

[![Verify](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/workflows/verify.yml/badge.svg)](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/workflows/verify.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**What this is:** an independent early-stage research architecture exploring a three-functional-subsystem quantum-photonic interconnect for heralded spin-spin entanglement between tin-vacancy (SnV) centres in diamond.

**What it is not:** a fabricated chip, demonstrated quantum processor, foundry-qualified layout or experimentally validated entanglement system.

The three "layers" currently describe functional subsystems, not a signed-off vertical fabrication stack. The mirror is an architectural metaphor; entanglement is not cloning an arbitrary unknown quantum state.

## Current evidence and simulation status

| Area | Current result/status | Evidence boundary |
|---|---|---|
| 12-pair SiO2/Ta2O5 DBR | 99.9702% at 619 nm | Ideal planar, normal-incidence TMM with constant real indices |
| DBR angular response | TE/TM sweep from 0–30 degrees internal incidence | Fixed wavelength; ideal isotropic and lossless model |
| DBR layer errors | 2,000 Monte Carlo samples per assumed sigma of 0.5/1/2 nm | Analyst-selected scenarios, not measured coating tolerances |
| SiN waveguide | Scalar EIM and scalar 2-D Helmholtz screening | Not a full-vector Maxwell mode solution |
| Link budget | v6 stage-product arithmetic audit | Not a protocol-derived heralding probability or fidelity |
| SnV cavity/Purcell | Not simulated | Requires complete 3-D geometry and sourced optical constants |
| Diamond-to-SiN transfer | Not simulated | Requires taper/gap geometry and electromagnetic coupling analysis |
| AlN tuning | Not simulated | Requires orientation-specific tensors and actuator geometry |
| Two-node spin protocol | Not simulated | Conditional-state derivation and measurement protocol are outstanding |
| Fabrication layout | Not available | No selected process/PDK, mask layer map or DRC/LVS deck |

The model inputs are legacy design assumptions or sensitivity scenarios, not measurements of a TRIFLECT device.

## Reproduce and validate the current models

Use the repository's Python 3.12 Codespaces container.

```bash
python -m pip install -r requirements.txt
python tools/validate_project_inputs.py
python simulations/triflect_v7_simulations.py
python simulations/triflect_v8_sensitivity_studies.py --mc-samples 2000
python verify.py
```

The validator checks configuration structure and algebraic consistency. The simulation scripts perform first-order screening calculations. Passing tests checks software execution and selected invariants only.

## GDS and component layout

The GDS tools include both an original three-block diagram and a hierarchical conceptual integration map:

```bash
python gds/generate_concept_layout.py
python gds/validate_gds.py build/gds/TRIFLECT_CONCEPT_NOT_FOR_FABRICATION.gds

python gds/generate_integrated_concept.py
python gds/validate_integrated_concept.py build/gds/TRIFLECT_INTEGRATED_CONCEPT_NOT_FOR_FABRICATION.gds

python gds/check_fabrication_inputs.py
python tests/check_design_gates.py
```

The integrated GDS is a **schematic hierarchy**, not physical layout geometry. All its polygons and connectors are diagram annotations. It contains no process-specific waveguide routes, nanobeam holes, DBR coating masks, AlN electrodes or detector ports.

Parameterized SiN test-layout and nanobeam pattern generators are included behind input gates. They refuse to run until geometry and process inputs are supplied. Even when geometry is generated, it remains not for fabrication until a real process/PDK, layer map, DRC/LVS and engineering review exist.

See [GDS documentation](gds/README.md) and [Codespaces instructions](docs/CODESPACES_AND_GDS.md).

## Repository structure

- `01_mode_profile/` — SiN mode modelling and full-vector follow-up.
- `02_dbr_mirror/` — SiO2/Ta2O5 mirror model.
- `03_diamond_cavity/` — planned SnV nanobeam cavity modelling.
- `04_quantum_protocol/` — two-photon interference baseline and cavity-reflection stretch route.
- `.devcontainer/` — reproducible Codespaces environment.
- `config/` — design assumptions and material, geometry, fabrication and actuator templates.
- `simulations/` — v7 first-order and v8 sensitivity scripts.
- `results/` — generated CSV, JSON, SVG/PNG plots and run logs.
- `experiments/` — test plan and measurement metadata template.
- `gds/` — conceptual GDS generators, validators and gated component-layout tools.
- `docs/` — architecture, audit, simulation upgrade plan, literature feedback and evidence records.
- `tests/` and `tools/` — automated checks and input validation.

## Next research priorities

1. Make the JSON design assumptions the single source of truth for every model.
2. Run a full-vector SiN eigenmode analysis using the actual cross-section and sourced material data.
3. Rebuild the DBR model with wavelength-dependent complex refractive indices and measured thickness statistics.
4. Complete the SnV nanobeam geometry before starting a 3-D cavity simulation.
5. Model the diamond-to-SiN interface and AlN actuator as separate subsystems.
6. Specify the spin-photon protocol before calculating heralding probability or entanglement fidelity.
7. Select a process/PDK before preparing a physical mask layout.

The detailed status and priorities are recorded in [the repository audit](docs/REPOSITORY_AUDIT_2026-12-19.md) and [simulation upgrade plan](docs/SIMULATION_UPGRADE_PLAN.md).

## Evidence and publication rules

- Keep raw experimental data immutable and separate from processed data.
- Mark digitised literature figures as digitised, not raw measurement data.
- Label model-generated curves and hypothetical sensitivity scenarios.
- Record source, units, uncertainty and conditions for every physical parameter.
- Do not describe software checks as physical validation, a conceptual GDS as a mask, or an external publication as a TRIFLECT measurement.
- Do not claim fabrication readiness, foundry DRC/LVS approval, independent review or demonstrated quantum entanglement without supporting evidence.

## Relationship to the companion project

TRIFLECT is a separate research direction from [photonic-unit-cell-fusion-sim](https://github.com/patricknwekpa-source/photonic-unit-cell-fusion-sim). It has a different wavelength region, material system, device objective and quantum protocol. Keep the repositories independent.

## Author and research status

Independently developed early-stage research concept by Patrick Nwekpa. This repository is open for technical critique and independent reproduction.
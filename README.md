# TRIFLECT — Three-Layer Mirror-Inspired Spin–Photon Quantum Interconnect

[![Verify](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/workflows/verify.yml/badge.svg)](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/workflows/verify.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**What this is:** an independent early-stage research architecture exploring a three-functional-layer quantum-photonic interconnect for heralded spin-spin entanglement between tin-vacancy (SnV) centres in diamond.

**What it is not:** a fabricated chip, demonstrated quantum processor, foundry-qualified layout, or experimentally validated entanglement system.

**Operating wavelength region:** approximately 619 nm, corresponding to the SnV zero-phonon-line region. The precise cryogenic transition, polarisation and device conditions remain to be selected and characterised.

## Research objective

- **Layer 2 - Source spin node:** prepare/control an SnV spin qubit and generate a spin-correlated photon.
- **Layer 3 - Photonic interconnect:** route photons and support two-photon interference and detector readout.
- **Layer 1 - Partner spin node:** provide a second SnV spin interface and local readout for a heralded remote spin-spin entanglement protocol.

The three "layers" are functional subsystems, not a signed-off vertical fabrication stack. The mirror is a design metaphor. Entanglement does not copy an arbitrary unknown quantum state; the no-cloning theorem remains in force.

## Current simulation status

| Work | Result | Model boundary |
|---|---|---|
| DBR normal incidence | 99.9702% at 619 nm | Ideal planar TMM, constant real n |
| DBR angle/polarisation | TE/TM sweep to 30 degrees inside diamond | Isotropic, lossless planar TMM; no dispersion |
| DBR thickness error | 2,000 seeded samples at sigma 0.5/1/2 nm | Hypothetical independent errors, not process capability |
| SiN scalar EIM | n_eff about 1.6109 at nominal section | Scalar 1-D effective-index method |
| SiN scalar 2-D cross-section | n_eff about 1.5964 at 10 nm grid | Scalar Helmholtz, not full-vector Maxwell |
| Link budget | v6 multiplication audit | Product-only arithmetic, not entanglement fidelity |
| SnV cavity/Purcell | Not simulated | Requires full 3-D geometry and optical constants |
| Diamond-to-SiN transfer | Not simulated | Requires complete taper/gap geometry |
| AlN tuning | Not simulated | Requires piezoelectric/structural/optical properties |
| Two-node spin protocol | Not simulated | Conditional protocol not yet fully specified |

All inputs are design assumptions or idealisations, not measurements of a TRIFLECT device. The current models are screening calculations only.

## Reproduce scientific screening models

Use Python 3.12:

```bash
python -m pip install -r requirements.txt
python simulations/triflect_v7_simulations.py
python simulations/triflect_v8_sensitivity_studies.py --mc-samples 2000
python verify.py
```

Outputs go under `results/v7_first_order/` and `results/v8_sensitivity/`.

## Codespaces, GDS and layout

The repository now includes a Python 3.12 Codespaces container with GDSTK and the KLayout Python API. See [docs/CODESPACES_AND_GDS.md](docs/CODESPACES_AND_GDS.md).

The current GDS generator produces a **conceptual annotation-only diagram**, not a photonic mask. Generate and validate it with:

```bash
python gds/generate_concept_layout.py
python gds/validate_gds.py build/gds/TRIFLECT_CONCEPT_NOT_FOR_FABRICATION.gds
```

The GDS uses annotation layers 100-103 only. It contains no process-specific waveguide, cavity, DBR, electrode or mask geometry. A physical GDS requires the selected PDK/process, frozen dimensions and DRC/LVS sign-off.

## Repository structure

- `01_mode_profile/` - SiN mode modelling and full-vector follow-up.
- `02_dbr_mirror/` - SiO2/Ta2O5 mirror model.
- `03_diamond_cavity/` - planned SnV nanobeam cavity modelling.
- `04_quantum_protocol/` - two-photon interference baseline and cavity-reflection stretch route.
- `.devcontainer/` - reproducible Codespaces environment.
- `config/` - design assumptions and material/geometry input templates.
- `simulations/` - reproducible first-order and sensitivity scripts.
- `results/` - generated CSV, JSON, SVG/PNG plots and run logs.
- `experiments/test_devices/` - staged component test plan and measurement metadata template.
- `gds/` - conceptual GDS generator and future process-specific layout work.
- `docs/` - architecture, simulation upgrade plan, literature feedback, Codespaces setup and logs.
- `tests/` and `tools/` - software verification and repository utilities.

## What should be simulated next

The ordered campaign is in [docs/SIMULATION_UPGRADE_PLAN.md](docs/SIMULATION_UPGRADE_PLAN.md). The next highest-value step is a **full-vector SiN mode solution** using the actual stack and sourced material parameters. In parallel, freeze the exact SnV transition and complete diamond nanobeam geometry before starting a 3-D cavity model.

Use the blank input templates before adding missing data:
- [Material properties](config/material_properties_template.csv)
- [Geometry parameters](config/geometry_parameters_template.csv)
- [Measurement metadata](experiments/measurement_metadata_template.csv)

## Evidence and publication rules

1. Keep raw experimental data immutable and separate from processed data.
2. Label digitised literature figures as digitised, not raw measurements.
3. Mark synthetic data and model-generated curves explicitly.
4. Record transition, wavelength, temperature, polarisation, geometry, uncertainty and source provenance for future calibration datasets.
5. Do not describe software tests as physical validation, a planar DBR result as integrated cavity performance, or a design target as an achieved result.
6. Do not claim fabrication readiness, foundry DRC/LVS approval, independent review or demonstrated quantum entanglement without supporting evidence.

## Main documents

- [v7 architecture and initial component analysis](docs/TRIFLECT_Quantum_Chip_Project_v7.md)
- [v8 simulation upgrade programme](docs/SIMULATION_UPGRADE_PLAN.md)
- [Codespaces and GDS setup](docs/CODESPACES_AND_GDS.md)
- [v8 technical feedback](docs/TECHNICAL_FEEDBACK_v8.md)
- [Recent literature feedback](docs/RECENT_LITERATURE_FEEDBACK.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Research roadmap](docs/RESEARCH_ROADMAP.md)
- [Evidence register](docs/EVIDENCE_REGISTER.md)
- [Feedback log](docs/FEEDBACK_LOG.md)
- [Decision log](docs/DECISION_LOG.md)
- [References](docs/REFERENCES.md)

## Relationship to the companion project

TRIFLECT is a separate research direction from [photonic-unit-cell-fusion-sim](https://github.com/patricknwekpa-source/photonic-unit-cell-fusion-sim). It has a different wavelength region, material system, device objective and quantum protocol. Keep the repositories independent; do not merge their calibration targets or claim they describe one device.

## Author and research status

Independently developed research concept by Patrick Nwekpa. This repository records an early-stage computational design effort and its limitations. It is open for technical critique and independent reproduction.
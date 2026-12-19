# TRIFLECT — Three-Layer Mirror-Inspired Spin-Photon Quantum Interconnect

[![Verify](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/workflows/verify.yml/badge.svg)](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/workflows/verify.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**What this is:** an independent early-stage research architecture exploring a three-functional-layer quantum-photonic interconnect for heralded spin-spin entanglement between tin-vacancy (SnV) centres in diamond.

**What it is not:** a fabricated chip, demonstrated quantum processor, foundry-qualified layout, or experimentally validated entanglement system.

**Operating wavelength region:** approximately 619 nm, corresponding to the SnV zero-phonon-line region. The precise cryogenic transition, polarisation and device conditions remain to be selected and characterised.

## Research objective

- **Layer 2 - Source spin node:** prepare and control an SnV spin qubit and generate a spin-correlated photon.
- **Layer 3 - Photonic interconnect:** route photons, stabilise optical paths, and support two-photon interference and detector readout.
- **Layer 1 - Partner spin node:** provide a second SnV spin interface and local readout, participating in heralded remote spin-spin entanglement.

The mirror is a design metaphor. Entanglement does not copy an arbitrary unknown quantum state; the no-cloning theorem remains in force. Quantum-state transfer or teleportation would require a separate, fully specified protocol.

## Current evidence and status

| Area | Status |
|---|---|
| Three-layer functional architecture | Proposed and documented |
| 12-pair SiO2/Ta2O5 DBR | First-order planar transfer-matrix simulation |
| 120 nm x 300 nm SiN waveguide | Scalar slab + effective-index estimate |
| Link budget | Arithmetic consistency audit only |
| SnV nanobeam cavity and Purcell factor | Not simulated |
| Diamond-SiN transfer interface | Not simulated |
| Two-photon spin-entanglement protocol | Conceptual baseline; full conditional-state derivation outstanding |
| AlN tuning actuator and cryogenic performance | Not simulated or measured |
| Full-stack fabrication and testing | Not undertaken |

All numerical inputs are design assumptions or idealisations, not measurements of a TRIFLECT device. Read [EVIDENCE_ANCHORS.md](EVIDENCE_ANCHORS.md) and [docs/EVIDENCE_REGISTER.md](docs/EVIDENCE_REGISTER.md) before interpreting any result.

## Reproduce

Use Python 3.12:

```bash
python -m pip install -r requirements.txt
python simulations/triflect_v7_simulations.py
python verify.py
```

Generated outputs are written to `results/v7_first_order/`.

## Repository structure

- 01_mode_profile/ - SiN cross-section and mode-profile scope.
- 02_dbr_mirror/ - SiO2/Ta2O5 dielectric mirror model.
- 03_diamond_cavity/ - planned SnV nanobeam cavity modelling; no cavity simulation is claimed.
- 04_quantum_protocol/ - two-photon interference baseline and cavity-reflection stretch route.
- config/ - machine-readable design assumptions.
- simulations/ - reproducible first-order simulation code.
- results/ - generated CSV, JSON, SVG/PNG plots and run log.
- experiments/test_devices/ - staged component test plan; no fabricated test devices are claimed.
- gds/ and layouts/ - reserved for future process-specific layouts; no GDS mask is supplied.
- docs/ - architecture, evidence register, roadmap, references and versioned report.
- tests/ and tools/ - software verification and repository utilities.

## Main documents

- [TRIFLECT v7 full research report](docs/TRIFLECT_Quantum_Chip_Project_v7.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Research roadmap](docs/RESEARCH_ROADMAP.md)
- [Evidence register](docs/EVIDENCE_REGISTER.md)
- [References](docs/REFERENCES.md)
- [Change log](docs/CHANGELOG.md)

## Evidence and publication rules

1. Keep raw experimental data immutable and separate from processed data.
2. Label digitised figure data as digitised, not raw measurements.
3. Mark synthetic data and model-generated curves explicitly.
4. Record transition, wavelength, temperature, polarisation, geometry, uncertainty and provenance for future calibration data.
5. Do not describe software checks as physical validation, a planar DBR calculation as integrated cavity performance, or design targets as achieved results.
6. Do not claim fabrication readiness, foundry DRC/LVS approval or demonstrated quantum entanglement until supported by evidence.

## Relationship to the companion project

TRIFLECT is a separate research direction from [photonic-unit-cell-fusion-sim](https://github.com/patricknwekpa-source/photonic-unit-cell-fusion-sim). It has a different wavelength region, material system, device objective and quantum protocol. Keep the repositories independent; do not merge their calibration targets or claim they describe one device.

## Author and research status

Independently developed research concept by Patrick Nwekpa. This repository records an early-stage computational design effort and its limitations. It is open for technical critique and independent reproduction.
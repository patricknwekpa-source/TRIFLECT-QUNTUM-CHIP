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
| SiN scalar models | EIM and scalar 2-D Helmholtz screening | Approximate scalar models |
| SiN full-vector mode screen | Two guided vectorial branches; n_eff 1.562735 and 1.506490 in the highest-resolution/largest-domain run | Provisional legacy 300 x 120 nm rectangular core in symmetric SiO2; not actual device geometry |
| Higher-order band screen | 8 bands scanned; 4 target roots, 2 core-guided candidates on the legacy assumed geometry | Bands 3–4 below assumed SiO2 light line; 5–8 not bracketed in sampled range; single mesh/domain only |
| Material-source audit | Five material rows remain UNKNOWN; six literature references audited | No actual-device n/k data at 619 nm and 2–4 K; references remain literature-only |
| Link budget | v6 stage-product arithmetic audit | Not a protocol-derived heralding probability or fidelity |
| SnV cavity/Purcell | Not simulated | Requires complete 3-D geometry and sourced optical constants |
| Diamond-to-SiN transfer | Input contract added; solver not run | Reviewed taper/gap geometry, materials and alignment data are still required |
| AlN tuning | Not simulated | Requires orientation-specific tensors and actuator geometry |
| Two-node spin protocol | Input contract added; protocol not frozen | Spin/photon states, pulse sequence, detector outcomes and conditional-state derivation remain outstanding |
| Fabrication layout | Not available | No selected process/PDK, mask layer map or DRC/LVS deck |

The shared parameters are loaded from [config/design_assumptions.json](config/design_assumptions.json). The configured 300 nm x 120 nm cross-section and refractive indices are legacy assumptions, not measurements or confirmed drawings.

## Reproduce the scalar screening models

Use the repository's Python 3.12 Codespaces container:

```bash
python -m pip install -r requirements.txt
python tools/validate_project_inputs.py
python simulations/triflect_v7_simulations.py
python simulations/triflect_v8_sensitivity_studies.py --mc-samples 2000
python verify.py
```

Each v7/v8 result summary records the central configuration SHA-256.

## Run the full-vector SiN eigenmode screen

PyMeep 1.36.0 supplies the MPB Python API on Python 3.12 Linux. It is included in the Codespaces dev container and the full-vector CI job.

```bash
python -m pip install -r requirements-fullwave.txt
python simulations/mpb_sin_waveguide.py
python tests/verify_mpb_waveguide.py
python simulations/mpb_higher_order_survey.py
python tests/verify_mpb_higher_order.py
python simulations/analytic_slab_crosscheck.py
python tests/verify_analytic_slab_crosscheck.py
```

The baseline solver outputs the two lowest vectorial branches and mesh/domain convergence under `results/mpb_full_vector_waveguide/`. The higher-order screen found four target roots among eight requested bands, but only bands 1 and 2 meet the assumed core-guided tests; bands 3 and 4 lie below the assumed SiO2 light line, while bands 5–8 had no sign change in the sampled k-range. This remains a single-mesh/domain survey, not a complete mode count. The independent scalar slab calculation gives TE0 n_eff=1.709974 and passes its strip-mode plausibility bound; it is not a second full-vector solver. The successful complete verification run is [50503668427](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/50503668427).

**Model boundary:** MPB is fully vectorial but uses real, wavelength-independent material indices in this run. The initial cross-section is a rectangular Si3N4 core embedded in homogeneous SiO2, with no substrate asymmetry, top-air cladding, sidewall angle, dispersion or absorption. It is an assumed baseline to be replaced by the confirmed physical cross-section.

## Actual device cross-section: input gate and next solve

The repository now contains [a device cross-section input guide](docs/DEVICE_CROSS_SECTION_INPUT_GUIDE.md), a blank [dimensioned cross-section template](config/device_cross_section_template.json), a strict provenance/material validator, and a device-specific full-vector MPB entry point.

The current baseline geometry is **not** silently upgraded or replaced. The device solver requires a reviewed drawing checksum, top/bottom core widths, core height, substrate/cladding materials, numerical buffer distances, and optical constants sourced at the configured wavelength and temperature. It rejects nonzero `k_imag` because this MPB workflow is lossless.

Once the dimensioned drawing and data are entered into a copy of the template, run:

```bash
python tools/validate_device_cross_section.py --config config/device_cross_section_reviewed.json
python simulations/mpb_sin_device_waveguide.py --device-config config/device_cross_section_reviewed.json
```

The original blank template is expected to remain blocked. No fabricated geometry is created from guessed dimensions.

## Material-property sources and cryogenic limits

The repository includes a [material-reference register](config/material_reference_sources.csv), a [material-sourcing guide](docs/MATERIAL_PROPERTY_SOURCING.md), and a [material reference bibliography](docs/MATERIAL_REFERENCE_BIBLIOGRAPHY.md). A separate intake audit checks that UNKNOWN rows remain blank and populated rows carry sample/process, wavelength, temperature, uncertainty and source metadata:

```bash
python tools/audit_material_inputs.py --expect-template
```

The references show useful room-temperature dispersion and deposition-dependent SiN n,k data, but they do not substitute for the actual device films. The available fused-silica temperature data identified here extend down to 30 K or about 73 K, not 2–4 K; no project-specific 619 nm/2–4 K SiN/cladding material dataset has been supplied. Literature n values are not inserted into the device input template.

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

The integrated GDS is a **schematic hierarchy**, not physical layout geometry. Parameterised SiN test-layout and nanobeam pattern generators remain blocked until dimensioned inputs and process information exist. No current GDS is for fabrication.

## Next-stage input contracts

The repository now includes blocked, machine-readable input specifications for [diamond-to-SiN transfer](config/diamond_sin_transfer_template.json) and the [two-node spin-photon protocol](config/spin_photon_protocol_template.json). Their purpose is to identify required inputs without inventing geometry, optical constants or quantum-protocol settings. CI checks that unknown values and review flags remain fail-closed; these checks do not run an optical coupler or quantum-entanglement simulation. See [the input-contract guide](docs/NEXT_STAGE_INPUT_CONTRACTS.md).

Run the template checks with:

```bash
python tools/validate_next_stage_inputs.py --expect-template
python tests/verify_next_stage_input_gates.py
```

## Research priorities

1. Replace the provisional waveguide geometry with a reviewed, dimensioned cross-section and sourced optical material data.
2. Repeat MPB with the actual top/bottom claddings, substrate, sidewall profile and confirmed dimensions; compare with a second solver or benchmark.
3. Rebuild the DBR model with wavelength-dependent complex refractive indices and measured thickness statistics.
4. Complete SnV nanobeam geometry before starting a 3-D cavity calculation.
5. Model the diamond-to-SiN interface and AlN actuator independently.
6. Specify the spin-photon protocol before calculating heralding probability or entanglement fidelity.
7. Select a process/PDK before preparing a physical mask layout.

The detailed status is in [the repository audit](docs/REPOSITORY_AUDIT_2026-12-19.md), [simulation upgrade plan](docs/SIMULATION_UPGRADE_PLAN.md), and [evidence register](docs/EVIDENCE_REGISTER.md).

## Evidence and publication rules

- Keep raw experimental data immutable and separate from processed data.
- Label digitised literature figures as digitised, not raw measurement data.
- Mark model-generated curves and hypothetical sensitivity scenarios.
- Record source, units, uncertainty and conditions for every physical parameter.
- Do not describe software checks as physical validation, a conceptual GDS as a mask, or an external publication as a TRIFLECT measurement.
- Do not claim fabrication readiness, foundry DRC/LVS approval, independent review or demonstrated quantum entanglement without supporting evidence.

## Relationship to the companion project

TRIFLECT is a separate research direction from [photonic-unit-cell-fusion-sim](https://github.com/patricknwekpa-source/photonic-unit-cell-fusion-sim). It has a different wavelength region, material system, device objective and quantum protocol. Keep the repositories independent.

## Author and research status

Independently developed early-stage research concept by Patrick Nwekpa. This repository is open for technical critique and independent reproduction.
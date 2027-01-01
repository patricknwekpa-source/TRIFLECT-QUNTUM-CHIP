# TRIFLECT — Three-Layer Mirror-Inspired Spin–Photon Quantum Interconnect

[![Verify](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/workflows/verify.yml/badge.svg)](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/workflows/verify.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **A three-subsystem spin–photon interconnect architecture** exploring motion-controlled cavity reflection for heralded spin–spin entanglement with SnV centres in diamond.

![Research prototype](https://img.shields.io/badge/status-research%20prototype-blue) ![Synthetic benchmark](https://img.shields.io/badge/simulation-synthetic%20only-lightgrey) ![Physical validation](https://img.shields.io/badge/physical-validation%20pending-lightgrey)

The repository includes a [tracked-file and workflow hygiene audit](tools/repository_hygiene.py) and [hygiene policy](docs/REPOSITORY_HYGIENE_POLICY.md). CI checks local-artifact exclusions and immutable GitHub Action references while preserving text-based result provenance.

## BLUE HAWK — research introduction

TRIFLECT is the first research initiative of the proposed BLUE HAWK quantum-hardware venture. It explores motion-controlled cavity reflection as a spin–photon interconnect mechanism, not an experimentally validated chip.

### Does optical contact restrict motion?

[Download the interactive 3D study](results/twin/index.html) using GitHub’s download button and open the HTML locally. Rotate the junction, toggle components, inspect the deflection profile and compare the fixed-drive virtual CZ results with a separate Bell-state protocol.

**Five of 27 synthetic conditions cleared the 99% virtual CZ target.** Changing the assumed support at the same drive reduced the nominal score from 99.55% to 95.08%. The 3D field study measures net plane flux numerically. Guided transmission, physical gate fidelity and fabrication readiness remain unverified.

- [Support placement and directional optical transfer](docs/SUPPORT_AND_PORT_REVIEW.md) — 61 layouts screened. A localized footprint clears the virtual target in 3 of 12 stress cases. Optical convergence remains open.
- [Technical white paper and limitations](docs/TRIFLECT_CONTACT_STUDY.md)
- [Independent replay and checksums](docs/TWIN_REPRODUCTION.md)
- [Founder introduction and commercialization decisions](docs/BLUE_HAWK_TRANSLATION.md)

### Related studies

- [Original component dimensions and static views](docs/MATERIAL_REFERENCE_V0_2.md)
- [Beam extension and optical mode review](docs/EXTENSION_REVIEW.md) — reduced-model findings and remaining experimental dependencies.
- [Shared taper and engineering handoff](docs/SHARED_JUNCTION.md) — common coordinates, design changes and outstanding physical checks.
- [Shared diamond thickness study](docs/DIAMOND_SCREEN.md) — 193 nm candidate for review, with both original references preserved.
- [Stack compatibility, thermal fitting and leakage audit](docs/STACK_REVIEW.md)
- [Predictive control and latency](docs/PREDICTIVE.md) · [Interactive BLUE HAWK comparison (download and open locally)](media/predictive_demo.html)
- [Adaptive feedback and optical phase stabilization](docs/FEEDBACK.md) — paired control trials with sensor error, actuator mismatch and drift.
- [Motion compensation under mismatch](docs/MOTION_COMPENSATION.md) — damped actuator response, paired node variations and phase sensitivity.
- [Two-node cavity reflection](docs/REFLECTION_PAIR.md) — compare motion, zero detuning, delay and optical balancing.
- [Two-node photon counting](docs/NODE_PAIR.md) — four-level synthetic emission model and conditional Bell fidelity.
- [Control timing and second-transition study](docs/CONTROL_TIMING.md) — 126 synthetic cases with a fixed calibration and independent integration check.
- [Time-domain virtual CZ target screen](docs/TIME_DOMAIN_VIRTUAL_GATE_V0_1.md) — 9/14 synthetic scenarios meet the 99% success-weighted target; late settling and short pulses fail. No deterministic or measured 99% claim.
- [Motion ablation and fixed-calibration robustness screen](docs/VIRTUAL_MOTION_ROBUSTNESS_V0_1.md) — 168 paired-parameter scenarios; no measured performance.
- [90-day research and venture execution roadmap](docs/BLUE_HAWK_RESEARCH_EXECUTION_ROADMAP_V0_1.md) — proposed milestones, collaborator review and customer discovery.

## Controlled engineering baseline

The current engineering starting point is documented in the [TRIFLECT engineering baseline v0.1](engineering/TRIFLECT_ENGINEERING_BASELINE_V0_1.md), with its machine-readable [engineering manifest](engineering/triflect_engineering_manifest_v0_1.json). This records the hybrid quantum-photonic architecture, the existing simulation/layout toolchain, the first single-node validation work package and the evidence required before physical layout or fabrication. It does not authorize fabrication. The first dimensioned 2-D cavity component preview and the current repository audit are documented in [the layout note](docs/DIMENSIONED_COMPONENT_LAYOUT_V0_1.md) and [the engineering audit](engineering/REPOSITORY_ENGINEERING_AUDIT_2026-12-22.md); both retain the process and fabrication gates.

## Virtual Layer 2 gate snapshot

The architecture-specific synthetic CZ screen now connects Layer 2 logical motion to Layer 1 spin-dependent SnV cavity reflection.

| Metric | Virtual result |
|---|---:|
| **Success-weighted average gate fidelity** | **99.5987%** |
| Conditional Choi process fidelity | 99.4984% |
| Mean accepted-reflection probability | 96.8535% |
| Nonlocal controlled phase | 180° (CZ) |
| Structural branch visibility assumed | 99.0% |

<sub>Illustrative synthetic input point with ideal local phase feed-forward. The accepted channel is input-state-dependent, so this is a success-weighted heralded metric, not deterministic CPTP average gate fidelity and not measured hardware performance.</sub>

[Benchmark methodology](docs/LAYER2_VIRTUAL_GATE_BENCHMARK.md) · [Machine-readable report](results/layer2_virtual_gate/summary.json) · [Sensitivity data](results/layer2_virtual_gate/sensitivity.csv)

![TRIFLECT Layer 2 virtual CZ sensitivity](results/layer2_virtual_gate/sensitivity.svg)

## Integrated virtual system snapshot

The new integrated screen connects the available subsystem models into a candidate two-node spin-photon workflow. It imports the stored full-vector SiN mode result, re-runs the existing legacy DBR transfer-matrix point, evaluates the AlN constitutive/photoelastic kernels with a declared synthetic tensor set, derives a virtual SnV spin-photon source from the cavity-reflection model, and runs the bosonic two-photon conditional spin-state calculation.

| Metric | Integrated virtual result |
|---|---:|
| Layer 2 controlled-reflection success-weighted average gate fidelity | **99.5987%** |
| Conditional two-node Bell-state fidelity | **97.3480%** |
| Two-node accepted PNR probability before path/detector losses | 49.9949% |
| End-to-end pair herald probability per attempt | **0.26915%** |
| Illustrative entanglement generation rate at 100 kHz attempts | **269.15 pairs/s** |
| AlN virtual phase-matched actuator drive | 8.1017 V |
| Imported SiN fundamental effective index | 1.562735 |
| Recomputed legacy 12-pair DBR reflectance | 99.9702% |

<sub>These are integrated virtual-screen outputs, not device predictions. The AlN tensors, SnV rates, spin memory, polarization mismatch, detector/link efficiencies and repetition rate are explicit analyst-selected scenarios. The 70% diamond-to-SiN transfer is an inherited link-budget assumption, not an S-parameter result. The result is not an experimentally validated gate or Bell experiment.</sub>

[End-to-end methodology](docs/END_TO_END_VIRTUAL_SYSTEM_MODEL.md) · [Integrated result summary](results/integrated_virtual_system/summary.json) · [Sensitivity data](results/integrated_virtual_system/sensitivity.csv)

![Integrated TRIFLECT virtual-system sensitivity](results/integrated_virtual_system/sensitivity.svg)

## Research-benchmarked reference design v0.1

A new literature-backed 619 nm reference concept records a single-sided SnV photonic-crystal cavity, diamond-to-SiN inverse-taper interface, AlN strain-actuator architecture and a 12-pair DBR starting stack. The component benchmarks come from separate research devices; their combination is a new integration hypothesis, not an already demonstrated device.

The reference package keeps the 230 nm cavity design-table thickness versus approximately 180 nm post-etch thickness discrepancy visible, records the 7-cell/50 nm/8–15 µm/60 µm taper geometry from the cavity paper's Table II, leaves unreported AlN cantilever dimensions unassigned, and does not authorize the physical solvers or fabrication. All numbers have source IDs and data classifications.

[Reference design report](docs/RESEARCH_BENCHMARKED_REFERENCE_DESIGN_V0_1.md) · [Machine-readable reference data](design/reference_design_v0_1.json) · [Reference validation script](tools/validate_reference_design.py)

## Nominal integrated design v0.2

The follow-on nominal reference now fills the previous engineering input gaps with explicit, traceable starting values: a matched 95%-scale/188 nm SnV cavity candidate and emitter coordinate/dipole candidate; a positioned 21 µm diamond/SiN counter-taper with finite SiN tip; a 25 × 8 µm oxide-window baseline, direct-contact gap assumption and port planes; room-temperature optical-index proxies; 12-pair DBR layer thicknesses; and a first-mask AlN actuator geometry. Literature values, derived quantities and engineering choices are identified separately.

**Important:** v0.2 is a complete nominal design scenario, not as-built device data. The two solver configs remain unauthorized. In the v0.3 engineering update, the cavity solver accepts explicit taper segments and finite support solids; the nominal input contains an anchor neck, pad and finite diamond support-pedestal surrogate, not a full wafer/substrate stack. The transfer solver now accepts optional temperature- and wavelength-bounded Meep Lorentzian material fits; its nominal config remains constant-index/lossless until same-process fit data are supplied. No physical FDTD result is claimed.

[Nominal design report](docs/NOMINAL_INTEGRATION_DESIGN_V0_2.md) · [Canonical design JSON](design/nominal_integration_design_v0_2.json) · [Nominal cavity input](config/diamond_cavity_nominal_v0_2.json) · [Nominal transfer input](config/diamond_sin_transfer_nominal_v0_2.json) · [Nominal design validator](tools/validate_nominal_integration_design.py)

## Physical characterisation and full-stack solver update v0.3

The follow-on engineering update adds an explicit cavity output-taper and finite support-solid geometry builder, and a temperature/wavelength-bounded Meep Lorentzian dispersion input path for the diamond-to-SiN transfer solver. It also adds a seven-package physical-characterisation intake for cryogenic SnV spectroscopy, SEM/AFM/FIB metrology, stack/interface cross-section, same-process optical constants, DBR witness coupons, optical port calibration and AlN actuator characterisation.

All physical measurement packages intentionally start at `NOT_MEASURED`; no sample measurements are fabricated. The cavity and transfer configs remain blocked until actual data and independent review are available. The cavity mode-volume/Purcell implementation remains restricted to nondispersive material models.

The nominal-to-as-built transition is tracked in the [as-built stack gap register](docs/ASBUILT_STACK_GAP_REGISTER_V0_1.md) and its [machine-readable ledger](config/asbuilt_stack_gap_register_v0_1.json). The register distinguishes source reference geometry and engineering assumptions from measurements still required on an identified physical sample; its CI validator keeps model, mask and fabrication authorizations closed.

[Physical characterisation and calibration plan](docs/PHYSICAL_CHARACTERIZATION_AND_CALIBRATION_PLAN.md) · [Measurement intake JSON](data/physical_characterization/intake_v0_1.json) · [Intake validator](tools/validate_physical_characterization_intake.py)

The first experimental milestone is now specified in the [single-node experimental validation roadmap](docs/SINGLE_NODE_EXPERIMENTAL_VALIDATION_ROADMAP_V0_1.md). The [evidence-linkage template](config/single_node_evidence_linkage_v0_1.json) and [linkage validator](tools/validate_single_node_evidence_linkage.py) cross-check the sample identity and raw dataset IDs between the seven-package intake and the existing single-node package. The current blank templates remain blocked; no physical measurements or fabrication authorization are implied.

The companion [single-node measurement-analysis pipeline](docs/SINGLE_NODE_MEASUREMENT_ANALYSIS_V0_1.md) consumes a raw SnV spectral scan from the measured, same-sample intake and the existing validated cavity/reflection evidence. It performs a weighted Lorentzian spectroscopy fit, a covariance-aware cavity-resonance sensitivity fit and spin-resolved complex-reflection diagnostics, then writes uncertainty summaries and SVG plots. It now also requires the [sample-custody/calibration handoff](docs/SINGLE_NODE_MEASUREMENT_HANDOFF_V0_1.md) to pass, and cross-checks the SnV sample ID, dataset ID, raw-file path and SHA-256 before analysis. The report retains the custody, ingestion and calibration hashes. All templates remain incomplete until real facility records and independent review are supplied. The pipeline is a read-only analysis hand-off, not an instrument-control driver or physical-readiness authorization.

The [single-node measurement handoff gate](docs/SINGLE_NODE_MEASUREMENT_HANDOFF_V0_1.md) adds sample-custody record hashing, instrument model/serial/software metadata, calibration-record SHA-256 checks and calibration-date chronology around the CSV ingestion contract. It is a provenance preflight for independent review only; custody and calibration records are hashed but not independently authenticated, and all blank templates remain fail-closed.

**Original dimensioned reference redraws:**

![Single-sided SnV photonic-crystal cavity](docs/drawings/snv_single_sided_cavity_reference.svg)

![Diamond-to-SiN taper coupler](docs/drawings/diamond_sin_taper_reference.svg)

![Hybrid diamond-SiN-AlN integration concept](docs/drawings/triflect_hybrid_cross_section_reference.svg)

![12-pair DBR reference stack](docs/drawings/dbr_quarter_wave_reference.svg)

![AlN cantilever strain-control reference](docs/drawings/aln_cantilever_strain_control_reference.svg)

<sub>Drawings are original schematic redraws based on cited publications, not reproduced paper figures, measured TRIFLECT cross-sections, or fabrication masks. See the report for exact source context and unassigned dimensions.</sub>

## 3-D reference geometry ingestion (preview only)

The 3-D Meep solvers can now import the literature reference shapes separately from physical solver authorization. The SnV cavity preset preserves the six published weak-mirror variants and explicit hole-centre/radius arrays; the transfer preset preserves the reported diamond and SiN taper sections, while leaving their x-placement and the actual vertical stack unresolved.

Run geometry previews (these do **not** run FDTD):

```bash
python simulations/diamond_nanobeam_cavity_3d.py --config config/diamond_cavity_reference_geometry.json --geometry-only
python simulations/diamond_sin_transfer_3d.py --config config/diamond_sin_reference_geometry.json --geometry-only
python tests/verify_reference_solver_geometry.py
```

For a later reviewed cavity input, copy the selected explicit arrays into `geometry_um.hole_centres_x_um` and `geometry_um.hole_radii_um`; the solver retains each centre and radius. For a later reviewed transfer input, add a `geometry_um.taper_sections` list with explicit positive x coordinates and finite nonzero tip widths. These fields do not bypass any status, material, review, PML, port or convergence gate.

**Model boundary:** the reference-only preview intentionally leaves sample-specific vertical gap, taper placement, substrate, bond/contact layer and port planes unresolved. The nominal v0.2 config supplies explicit engineering placeholders. The v0.3 transfer solver supports either a homogeneous or finite-region dielectric background, with optional isotropic Lorentz fits tied to a wavelength range, temperature and source dataset. It does not infer fitted coefficients from a single n,k point, and does not yet include anisotropy, arbitrary etched-window profiles, roughness or graded materials. The cavity solver accepts explicit beam taper segments and finite support solids, but its nominal support pedestal is only a surrogate; the full substrate/wafer process stack and dispersive mode-volume energy treatment are not implemented. Both physical inputs remain fail-closed until reviewed as-built values are supplied.

## Architecture at a glance

```mermaid
flowchart LR
  A["Layer 2: coherent logical motion"] --> B["Layer 3: interlayer transfer"]
  B --> C["Layer 1: SnV cavity detuning"]
  C --> D["Spin-dependent optical reflection"]
  D --> E["Heralded two-qubit operation"]
```

**Project scope:** TRIFLECT is an early-stage research architecture for a three-functional-subsystem quantum-photonic interconnect. The proposed system uses tin-vacancy (SnV) centres in diamond and a motion-controlled cavity-reflection interaction.

**Evidence boundary:** this repository contains numerical models, synthetic virtual benchmarks and conceptual design tools. It is not a fabricated chip, demonstrated quantum processor, foundry-qualified layout or experimentally validated entanglement system. The three “layers” describe functional subsystems, not a signed-off vertical fabrication stack. The mirror is an architectural metaphor; quantum entanglement is not cloning an arbitrary unknown state.

## Robustness, data and optimisation update v0.4

The v0.4 engineering branch adds correlated Gaussian-copula uncertainty propagation, a dimensional geometry-tolerance Monte Carlo screen, a reduced-order AlN cantilever FEM, bounded robust DBR thickness optimisation, a traceable experimental CSV intake validator, and independent permanent-based checks of the two-photon Fock-space map.

These are software and mathematical-model upgrades. They do not establish actual fabrication tolerances, measured optical constants, a complete as-built 3-D stack, a fully coupled AlN device FEM, or experimental quantum performance. Input templates remain fail-closed until reviewed, traceable data are supplied.

[TRIFLECT v0.4 upgrade report](docs/TRIFLECT_V0_4_ROBUSTNESS_DATA_OPTIMISATION.md) · [Full-stack 3-D EM readiness](docs/FULL_STACK_3D_EM_READINESS.md) · [System robustness guide](docs/SYSTEM_ROBUSTNESS.md)

## Full-stack, multiphysics and optimisation update v0.5

The v0.5 engineering branch adds a layered 3-D coupled piezoelectric FEM, an as-built 3-D stack evidence validator, a source-hashed multi-component design optimiser with leave-one-out surrogate validation, and a model-to-experiment uncertainty comparison pipeline.

These features have intentionally incomplete input templates and synthetic unit tests. The 3-D FEM is a layered cantilever subsystem model, not the full wafer/chip. The as-built validator requires sample-specific geometry/material evidence. The optimiser requires a traceable multi-component sweep CSV and does not launch the underlying full-wave solvers for each candidate. The experiment comparison requires actual calibrated data and qualified review.

[v0.5 upgrade report](docs/TRIFLECT_V0_5_FULL_STACK_MULTIPHYSICS_OPTIMISATION.md) · [3-D AlN FEM](docs/ALN_3D_COUPLED_PIEZOELECTRIC_FEM.md) · [As-built stack guide](docs/ASBUILT_3D_STACK_INPUT_GUIDE.md) · [Multi-component optimisation](docs/MULTICOMPONENT_DESIGN_OPTIMISATION.md) · [Model/experiment comparison](docs/MODEL_EXPERIMENT_COMPARISON.md)

## Implementation and validation roadmap

The consolidated [implementation and validation status](docs/IMPLEMENTATION_AND_VALIDATION_STATUS.md) distinguishes implemented software from device-level work still requiring reviewed geometry, physical parameters, convergence studies and experimental validation. The [Layer 2 virtual CZ benchmark](docs/LAYER2_VIRTUAL_GATE_BENCHMARK.md) and [integrated virtual system screen](docs/END_TO_END_VIRTUAL_SYSTEM_MODEL.md) provide reproducible gate and two-node scenario results.

## Current evidence and simulation status

**Verified baseline before this documentation update (2026-12-25):** main commit `fc03375484190eda6bb1e50d04472db1290de3fd` passed all eight jobs in [post-merge GitHub Actions run 51801781076](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/51801781076). This is software verification, not experimental validation of a physical device. The [prioritized parameter provenance register](docs/PARAMETER_PROVENANCE_REGISTER_V0_1.md) distinguishes project targets, assumptions, derived values, synthetic scenarios and literature-only references.

| Area | Current result/status | Evidence boundary |
|---|---|---|
| 12-pair SiO2/Ta2O5 DBR | 99.9702% at 619 nm | Ideal planar, normal-incidence TMM with constant real indices |
| DBR angular response | TE/TM sweep from 0–30 degrees internal incidence | Fixed wavelength; ideal isotropic and lossless model |
| Dispersive DBR model | Complex-index TE/TM planar TMM implemented; physical run blocked | Requires reviewed layer thicknesses and actual sample/process n,k CSV at target temperature |
| DBR layer errors | 2,000 Monte Carlo samples per assumed sigma of 0.5/1/2 nm | Analyst-selected scenarios, not measured coating tolerances |
| SiN scalar models | EIM and scalar 2-D Helmholtz screening | Approximate scalar models |
| SiN full-vector mode screen | Two guided vectorial branches; n_eff 1.562735 and 1.506490 in the highest-resolution/largest-domain run | Provisional legacy 300 x 120 nm rectangular core in symmetric SiO2; not actual device geometry |
| Higher-order band screen | 8 bands scanned; 4 target roots, 2 core-guided candidates on the legacy assumed geometry | Bands 3–4 below assumed SiO2 light line; 5–8 not bracketed in sampled range; single mesh/domain only |
| Material-source audit | Five material rows remain UNKNOWN; six literature references audited | No actual-device n/k data at 619 nm and 2–4 K; references remain literature-only |
| Link budget | v6 stage-product arithmetic audit | Not a protocol-derived heralding probability or fidelity |
| SnV cavity/Purcell | 3-D Meep FDTD solver implemented; physical run blocked | Requires reviewed nanobeam geometry, emitter position/orientation and sourced optical indices; no TRIFLECT Q/Purcell result yet |
| SnV cavity-QED reflection | Single-sided input-output model implemented; physical run blocked | Requires sourced cavity/emitter rates and reviewed spin selection rules; no TRIFLECT spin-selective reflection result yet |
| Diamond-to-SiN transfer | 3-D Meep modal S-parameter solver implemented; physical run blocked | Current solver assumes stacked counter-tapers in a homogeneous lossless background; reviewed geometry/materials and stack-specific extension may be needed |
| AlN tuning | Tensor-based quasi-static/photoelastic model implemented; input blocked | Requires device-frame piezoelectric, elastic, dielectric and photoelastic tensors plus reviewed actuator/mode geometry; no TRIFLECT tuning result yet |
| Two-node spin protocol | Generic density-matrix heralding engine implemented; TRIFLECT protocol not frozen | Requires reviewed spin-photon states, optical unitary, detector POVM, click patterns, corrections and noise data |
| Bosonic two-photon interference | Four-mode linear-optics map lifted into the two-boson Fock space; synthetic HOM and heralding tests | Assumes indistinguishable photons, lossless optics and ideal number-resolving detectors; physical SnV inputs remain unprovided |
| Cryogenic/loss/polarization system model | Partial photon distinguishability, stage-resolved efficiency, static Jones drift and T1/T2 thermal spin channels implemented | Blank input remains blocked; requires reviewed stage efficiencies, polarization data and cryogenic spin measurements; no device prediction yet |
| Quantum gate fidelity | Kraus/Choi process and average gate-fidelity analysis implemented; physical run blocked | Requires a reviewed target unitary and complete process-characterized CPTP channel; Bell-state fidelity is not gate fidelity |
| Heralded two-qubit gate characterization | Outcome-resolved trace-nonincreasing process, input-dependent herald probability and leakage-effect analysis implemented | No logical TRIFLECT gate is currently specified or measured; target unitary and reviewed process data remain required |
| Layer-coupled reflected gate | Layer 2 structural motion mapped through a reviewed interlayer transfer to Layer 1 spin-conditioned reflection operators, composed into a logical operation | Reduced-order control-to-gate chain implemented; no physical transfer calibration or Layer 1 spin-conditioned reflection dataset supplied |
| Motion-controlled Layer 1 cavity response | Layer 2 motion maps to Layer 1 cavity detuning, then the SnV cavity-QED model calculates spin-branch complex reflection amplitudes | Single-spin 2x2 component model implemented; requires measured displacement transfer, cavity-detuning sensitivity, sample-specific cavity rates and selection rules |
| Two-qubit controlled-reflection gate | Layer 2 logical basis states drive distinct coherent structural trajectories; Layer 1 spin-dependent reflection builds the 4x4 controlled operation and nonlocal phase | Reduced-order coherent gate model implemented; requires measured branch coherence, motion transfer, cavity sensitivity and sample-specific SnV data |
| System robustness | Monte Carlo stage-success and gate-fidelity uncertainty engine implemented | Physical output requires sourced distributions; current tests use synthetic distributions |
| Fabrication release | Evidence validator implemented; release blocked | No selected process/PDK, physical mask GDS, official DRC/LVS/reliability reports or signed release approval |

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

## Gate fidelity, DBR and system robustness

The new [gate-fidelity analysis guide](docs/QUANTUM_GATE_FIDELITY.md) covers normalized-Choi process fidelity, average gate fidelity, sampled state fidelity and leakage adjustment. Run it only with a reviewed target unitary and process-channel Kraus operators:

```bash
python simulations/quantum_gate_fidelity.py --config config/gate_characterization_reviewed.json
```

The [complex-index DBR TMM](simulations/dbr_dispersive_tmm.py) requires a reviewed layer stack and the blank [n,k intake CSV](config/dbr_material_optical_constants_template.csv). The [system robustness model](docs/SYSTEM_ROBUSTNESS.md) propagates supplied stage-success and gate-fidelity distributions without conflating event success with gate fidelity.

```bash
python simulations/dbr_dispersive_tmm.py --config config/dbr_dispersive_reviewed.json
python simulations/system_robustness.py --config config/system_robustness_reviewed.json
python tests/verify_remaining_upgrades.py
```

The process-specific [fabrication release validator](tools/validate_fabrication_release.py) checks evidence-file hashes and declared sign-off fields; it does not run foundry DRC/LVS or authenticate a foundry report. See [the fabrication release input guide](docs/FABRICATION_RELEASE_INPUT_GUIDE.md).

### Gate realism, 10/50/100-qubit scaling and fabrication yield

The [gate realism and scale guide](docs/GATE_REALISM_SCALING.md) adds a review-gated channel model for T1/T2 decoherence, gate duration, control overrotation/detuning, spectator crosstalk and leakage. It reports a four-factor Shapley error budget, checks supplied 10-, 50- and 100-qubit frequency/connectivity/control-resource scenarios, and propagates reviewed fabrication sensitivities into Monte Carlo gate-yield estimates.

The model is deliberately reduced-order. It requires traceable gate, coherence, frequency, topology, process-distribution and parameter-sensitivity inputs. The default [gate-realism template](config/gate_realism_scaling_template.json) is incomplete and blocked. Synthetic CI tests are not measured gate fidelity, 80–90% foundry yield or proof of scalable hardware.

Run after preparing a separate reviewed input file:

```bash
python simulations/gate_realism_scaling.py --config config/gate_realism_scaling_reviewed.json
python tests/verify_gate_realism_scaling.py
```

## Advanced simulation methods

The next-stage solver implementations and their model boundaries are documented in [ADVANCED_SIMULATION_METHODS.md](docs/ADVANCED_SIMULATION_METHODS.md).

- **3-D SnV cavity:** `simulations/diamond_nanobeam_cavity_3d.py` uses Meep FDTD/Harminv for resonance and Q, then DFT fields for an emitter-position/orientation-dependent mode-volume and ideal Purcell estimate. The default template remains blocked.
- **SnV cavity-QED interface:** `simulations/sn_v_cavity_qed_input_output.py` computes one-port, weak-excitation spin-branch reflection amplitudes/phases and cooperativity from reviewed cavity/emitter rates and selection-rule flags. It does not derive those physical inputs.
- **3-D diamond-to-SiN transfer:** `simulations/diamond_sin_transfer_3d.py` uses eigenmode-source and eigenmode-monitor decomposition for complex S11/S21, modal power balance, wavelength/alignment sweeps and resolution/PML comparisons. Its first geometry is a vertically stacked counter-taper pair in a homogeneous background, not a general substrate/bonding-stack model.
- **AlN actuator:** `simulations/aln_piezo_optical_model.py` implements a uniform-field, linear tensor constitutive solve and optional first-order photoelastic resonance perturbation. It is not a finite-element actuator model.
- **Two-node protocol:** `simulations/spin_photon_heralding.py` computes conditional spin density matrices, accepted-outcome herald probability, Bell fidelity, concurrence and negativity from explicit reviewed states, a photon unitary, a detector POVM and corrections. It does not invent the TRIFLECT protocol.
- **Bosonic interference:** `simulations/bosonic_spin_photon_interference.py` models a four-mode single-photon optical network and the corresponding ten-dimensional two-photon Fock basis, including bosonic exchange amplitudes, exact output occupation patterns, conditional spin states and herald probability. Its assumptions and input contract are documented in [BOSONIC_SPIN_PHOTON_INTERFERENCE.md](docs/BOSONIC_SPIN_PHOTON_INTERFERENCE.md).
- **System-level two-node model:** `simulations/triflect_system_performance.py` extends the bosonic model with partial distinguishability, path polarization Jones matrices, stage-resolved cavity/diamond-to-SiN/link losses, output path/detector efficiencies, and temperature/T1/T2-dependent spin noise. The model and evidence requirements are documented in [TRIFLECT_SYSTEM_LEVEL_QUANTUM_MODEL.md](docs/TRIFLECT_SYSTEM_LEVEL_QUANTUM_MODEL.md).
- **Heralded logical-gate fidelity:** `simulations/triflect_heralded_gate_fidelity.py` analyses accepted detector outcomes, per-outcome computational Kraus maps, leakage effects, feed-forward into a common logical frame, input-dependent success probability and success-weighted conditional gate fidelity. It intentionally does not infer a logical gate from Bell-pair generation. See [TRIFLECT_HERALDED_GATE_FIDELITY.md](docs/TRIFLECT_HERALDED_GATE_FIDELITY.md).
- **Layer-coupled reflected gate:** `simulations/layer_coupled_gate.py` maps a Layer 2 structural/motional control sequence through a calibrated interlayer transfer to a Layer 1 spin-conditioned reflected-branch Kraus response, then composes the resulting logical operation in time order. This is the architecture-specific control path; its blank input remains blocked until calibrated displacement transfer, Layer 1 response operators and target-gate evidence are reviewed. See [LAYER_COUPLED_GATE_MODEL.md](docs/LAYER_COUPLED_GATE_MODEL.md).
- **Motion-controlled Layer 1 cavity response:** `simulations/layer2_motion_cavity_reflection.py` maps Layer 2 displacement onto Layer 1 cavity detuning and reuses the SnV cavity-QED input-output equation to calculate complex reflection amplitudes and spin-branch contrast. It emits a single-spin 2x2 response, not a two-spin gate. See [LAYER2_MOTION_CAVITY_REFLECTION.md](docs/LAYER2_MOTION_CAVITY_REFLECTION.md).
- **Coherent two-qubit controlled reflection gate:** `simulations/layer2_controlled_reflection_gate.py` maps the two Layer 2 logical basis states to distinct coherent displacement trajectories and combines the resulting Layer 1 spin-conditioned reflection amplitudes into a 4x4 controlled operator. It calculates the nonlocal controlled phase, accounts for measured structural-branch coherence visibility, and reports success-conditioned process metrics. The blank input remains blocked. See [LAYER2_CONTROLLED_REFLECTION_GATE.md](docs/LAYER2_CONTROLLED_REFLECTION_GATE.md).
- **Architecture benchmark:** `simulations/interconnect_architecture_comparison.py` compares TRIFLECT and a conventional spin-photon baseline using paired scenario IDs and matched source, detector, wavelength, temperature and node-separation conditions. It keeps herald probability, conditional Bell fidelity and entanglement generation rate separate. See [INTERCONNECT_ARCHITECTURE_COMPARISON.md](docs/INTERCONNECT_ARCHITECTURE_COMPARISON.md).
- **Device-specific SiN:** `simulations/mpb_sin_device_waveguide.py` remains the reviewed-cross-section MPB path and requires actual dimensioned geometry and traceable n/k data.

The default geometry/material/protocol templates intentionally remain unfilled. Therefore, the new physical device solvers are implemented but have not been run as a TRIFLECT device prediction. The numeric CI tests use synthetic mathematical inputs only.

Typical commands after the corresponding reviewed input copies exist:

```bash
python simulations/diamond_nanobeam_cavity_3d.py --config config/diamond_cavity_reviewed.json
python simulations/sn_v_cavity_qed_input_output.py --config config/sn_v_cavity_qed_reviewed.json
python simulations/diamond_sin_transfer_3d.py --config config/diamond_sin_transfer_reviewed.json
python simulations/aln_piezo_optical_model.py --config config/aln_piezo_optical_reviewed.json
python simulations/spin_photon_heralding.py --config config/spin_photon_protocol_reviewed.json
```

## Next-stage input contracts

The repository includes blocked machine-readable specifications for [cavity FDTD](config/diamond_cavity_fdtd_template.json), [diamond-to-SiN transfer FDTD](config/diamond_sin_transfer_fdtd_template.json), [AlN tensor modelling](config/aln_piezo_optical_template.json), and [spin-photon density-matrix modelling](config/spin_photon_density_matrix_template.json), in addition to the earlier [transfer](config/diamond_sin_transfer_template.json) and [protocol](config/spin_photon_protocol_template.json) input contracts. CI checks the incomplete templates remain blocked; it does not substitute guessed values for physical measurements or run an unreviewed device model.

The numeric checks and fail-closed tests are:

```bash
python tests/verify_advanced_numeric_models.py
python simulations/bosonic_spin_photon_interference.py --expect-blocked
python tests/verify_bosonic_spin_photon_interference.py
python simulations/triflect_system_performance.py --expect-blocked
python tests/verify_triflect_system_performance.py
python simulations/triflect_heralded_gate_fidelity.py --expect-blocked
python tests/verify_triflect_heralded_gate_fidelity.py
python simulations/layer_coupled_gate.py --expect-blocked
python tests/verify_layer_coupled_gate.py
python simulations/layer2_motion_cavity_reflection.py --expect-blocked
python tests/verify_layer2_motion_cavity_reflection.py
python simulations/layer2_controlled_reflection_gate.py --expect-blocked
python tests/verify_layer2_controlled_reflection_gate.py
python simulations/interconnect_architecture_comparison.py --expect-blocked
python tests/verify_interconnect_architecture_comparison.py
python tests/verify_3d_em_input_gates.py
python tests/verify_next_stage_input_gates.py
```

## Research priorities

1. Supply reviewed dimensioned geometry and sample/process-specific optical data for the SiN and diamond structures at the operating temperature.
2. Populate and run the 3-D cavity solver, including substrate/bonding effects and independent Q/mode-volume convergence when those stack inputs exist.
3. Populate and run the diamond-to-SiN transfer solver with the actual gap/bond stack, port reference planes and alignment tolerances.
4. Complete the AlN input tensor/geometry package and compare the reduced-order constitutive model against a device-specific finite-element model.
5. Freeze the SnV spin-photon protocol, derive physically valid detector POVMs and connect the cavity-QED parameters to the two-node density-matrix engine.
6. Replace ideal DBR constants with traceable dispersive complex optical data and measured coating thicknesses.
7. Select a process/PDK and complete a real mask layout, official DRC/LVS and packaging/cryogenic engineering review.

The detailed status is in the [implementation and validation register](docs/IMPLEMENTATION_AND_VALIDATION_STATUS.md), [research roadmap](docs/RESEARCH_ROADMAP.md), and [evidence register](docs/EVIDENCE_REGISTER.md). The [parameter provenance register](docs/PARAMETER_PROVENANCE_REGISTER_V0_1.md) tracks high-impact inputs and their evidence classes.

## Pre-fabrication virtual design platform

The pre-fabrication platform adds a shared [device configuration template](config/prefabrication_device_template.json), an evidence-aware [readiness report generator](tools/prefab_readiness.py), a parameterized [nanobeam design-intent generator](simulations/virtual_nanobeam_design.py), and crystal-to-device Cartesian tensor-frame transformations in [tensor_frame_transforms.py](simulations/tensor_frame_transforms.py).

The platform intentionally separates design-intent values, literature references, synthetic test fixtures, measured device data and foundry-approved evidence. The blank shared configuration is expected to report BLOCKED until its source records and review gates are populated. The readiness tool does not execute device solvers or authorize fabrication.

Run the software checks:

```bash
python tools/prefab_readiness.py --expect-blocked
python tests/verify_prefabrication_platform.py
python -m py_compile tools/prefab_readiness.py simulations/virtual_nanobeam_design.py simulations/tensor_frame_transforms.py
```

Generate a clearly labelled parameterized design-intent nanobeam only after choosing explicit dimensions:

```bash
python simulations/virtual_nanobeam_design.py \\
  --period-nm 230 --hole-radius-nm 48 --beam-width-nm 500 --beam-height-nm 220 \\
  --mirror-period-count 5 --taper-period-count 3 \\
  --output results/virtual_nanobeam_design/design_intent.json
```

The command-line values above are a **synthetic software-test example**, not a recommended or measured TRIFLECT geometry. The generated JSON is a 1-D hole-center design-intent manifest, not GDS or a validated optical design. Existing two-node, cavity, transfer, gate-fidelity and AlN solvers remain separate engines and retain their own reviewed-input gates; the shared configuration records their links rather than bypassing those gates.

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
### Reproducible virtual gate-fidelity reference

The repository includes an illustrative virtual two-qubit CNOT benchmark. Run `python simulations/virtual_gate_benchmark.py` to generate a SHA-256-tagged JSON report. The baseline assumptions currently produce **99.7982% normalized-Choi process fidelity**, **99.8386% computational average gate fidelity**, and **99.7188% leakage-adjusted average gate fidelity**. A four-source Shapley budget decomposes the 0.2812% total error under the stated assumed T1/T2, control, crosstalk and leakage values. Favourable and stress cases plus synthetic 10/50/100-node connectivity fixtures are included.

These are **virtual illustrative results, not measured TRIFLECT device performance**. The CNOT is a generic benchmark gate, the noise values are analyst-selected assumptions, and the frequency maps are synthetic. The comparison threshold is a demonstration setting, not an external acceptance standard. See [VIRTUAL_GATE_BENCHMARK.md](docs/VIRTUAL_GATE_BENCHMARK.md) and [the assumptions file](config/virtual_gate_benchmark_assumptions.json). CI uploads the report artifact.


## Latest repository verification — 25 December 2026

The dependency-upgrade baseline immediately before this documentation/provenance update is main commit `fc03375484190eda6bb1e50d04472db1290de3fd`. Its [post-merge GitHub Actions run 51801781076](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/51801781076) completed successfully with **8 of 8 jobs passed**. See the [workflow history](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/workflows/verify.yml) for newer runs associated with this update.

A successful workflow verifies the committed software checks, configured numerical screens and their declared legacy/reference inputs. It does not turn synthetic assumptions into measured device performance, validate a physical TRIFLECT stack, demonstrate remote spin entanglement or authorize fabrication.

The [parameter provenance register](docs/PARAMETER_PROVENANCE_REGISTER_V0_1.md) is the current index for high-impact targets, assumptions, synthetic scenario values, derived quantities and literature-only benchmarks. The accompanying validator checks source-value consistency and that unsupplied material inputs remain `UNKNOWN` and blank.

## Five priority development milestones

The following milestones define the next evidence-driven development phase. They are roadmap targets, not claims that physical work has been completed. The first priority is sample-specific single-node evidence; the two-node protocol and fabrication review remain downstream gates.

1. **Maintain a traceable scientific input baseline.** Keep every high-impact parameter linked to an authoritative source, evidence class, applicability limit and replacement requirement. The [parameter provenance register](docs/PARAMETER_PROVENANCE_REGISTER_V0_1.md) and its CI validator provide the starting contract.
2. **Complete sample-specific single-node mechanism validation.** For one identified sample, establish the evidence chain from measured motion and cavity-resonance response through phase-referenced spin-dependent reflection and heralded spin-photon process characterization. Use the [single-node execution plan](docs/TRIFLECT_SINGLE_NODE_EXPERIMENT_EXECUTION_PLAN_V0_1.md); qualified facility personnel and independent reviewers own physical acquisition and evidence sign-off.
3. **Freeze the two-node spin-photon protocol.** Define the spin basis, optical encoding/unitary, temporal modes, detector POVMs and accepted outcomes, feed-forward, timing and noise channels. Keep it separate from the local controlled-reflection gate benchmark.
4. **Validate the two-node model with reviewed inputs.** Replace synthetic source, indistinguishability, memory, transfer and detector assumptions with traceable inputs before making device-specific predictions. Report conditional state, herald probability, fidelity/witness and uncertainty as separate metrics.
5. **Evaluate fabrication readiness only after evidence review.** Select a process/PDK, establish reviewed physical geometry and materials, and obtain formal design-rule, verification and partner approvals. Conceptual GDS and software CI are not a fabrication release.

### Milestone exit criteria

A milestone is complete only when its reviewed input package, source provenance, executable run configuration, raw outputs, uncertainty/convergence checks, independent review and evidence-register entry are present. Missing inputs remain explicitly blocked; no placeholder or synthetic result may be represented as a measured TRIFLECT result. Fabrication release requires its own formal authorization.


## Priority 1 — single-node distinctive mechanism

The current priority is to validate the distinctive physical chain on one identified cryogenic sample:

**measured motion → measured cavity-resonance detuning → spin-dependent complex reflection → heralded spin-photon process.**

- [Single-node validation protocol and evidence contract](docs/SINGLE_NODE_DISTINCTIVE_MECHANISM_VALIDATION.md)
- [External research-partner brief](docs/SINGLE_NODE_EXTERNAL_RESEARCH_PARTNER_BRIEF.md)
- [Fail-closed input template](config/single_node_validation_template.json)
- [Staged single-node experiment execution plan](docs/TRIFLECT_SINGLE_NODE_EXPERIMENT_EXECUTION_PLAN_V0_1.md)
- [Machine-readable execution plan](config/single_node_experiment_plan_v0_1.json)
- [Header-only single-node CSV starter pack](data/physical_characterization/templates/single_node/README.md)
- [Raw-export ingestion and sample-custody/calibration handoff](docs/SINGLE_NODE_MEASUREMENT_HANDOFF_V0_1.md)
- [Uncertainty-aware single-node analysis](docs/SINGLE_NODE_MEASUREMENT_ANALYSIS_V0_1.md)
- [External SnV experimental benchmarks (not TRIFLECT measurements)](config/literature_benchmarks/snv_cavity_experimental_benchmarks.json)

The package checks raw-data SHA-256 hashes, same-sample provenance, two independent reviewers from distinct affiliations, measured motion/resonance/phase-referenced spin reflection, and bootstrap uncertainty for outcome-resolved process tomography. The current repository still has no TRIFLECT raw cryogenic dataset or independent review records, so its experimental validation status remains **BLOCKED — NOT MEASURED**. Synthetic CI fixtures validate software only. The execution plan sequences the seven measurement packages and distinguishes raw-export ingestion, custody/calibration handoff, source linkage, and downstream analysis. Its five CSV starters are header-only and match the single-node validation contract; the plan adds no sample data or authorization.

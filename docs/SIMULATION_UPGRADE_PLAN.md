# TRIFLECT simulation upgrade programme

**Version:** v8.7 programme, 19 December 2026  
**Purpose:** move the proposal from first-order component estimates toward defensible, reproducible component and system models.

## Current v8 work completed

The repository now has a second simulation layer in `simulations/triflect_v8_sensitivity_studies.py`. It runs:

1. Oblique-incidence TE/TM reflectance for the ideal 12-pair planar DBR.
2. A seeded Monte Carlo study of independent layer-thickness errors at analyst-selected standard deviations of 0.5, 1.0 and 2.0 nm.
3. A scalar 2-D transverse Helmholtz waveguide estimate, with a mesh sweep and a width sweep.

The outputs go under `results/v8_sensitivity/`. They are computational screening studies with assumed constant material indices, not measured device performance.

### First feedback from those runs

- **DBR angle dependence:** the ideal model gives 99.9702% at normal incidence and 619 nm. At an internal incidence angle of 20 degrees in diamond it gives about 99.87% for TE but only about 24.34% for TM at the same fixed wavelength. This is an angular/polarisation warning, not a finished coating design: the stopband shifts with angle, and the model omits material dispersion and absorption.
- **DBR thickness screening:** with the chosen independent Gaussian layer-error scenarios, the 5th-percentile reflectance is about 99.9701%, 99.9697% and 99.9684% at sigma = 0.5, 1.0 and 2.0 nm. These sigma values are hypothetical sensitivity inputs, not a measured deposition process capability.
- **Waveguide width screening:** the scalar 2-D model finds one bound mode for widths 220–420 nm and two for 460 and 500 nm, at 120 nm height. This is not a full-vector mode-count certification. The 300 nm result is an approximate effective index of about 1.5983 at a 20 nm mesh.
- **Mesh behaviour:** at 300 nm width, the scalar estimate changes from about 1.6016 (30 nm grid) to 1.5964 (10 nm grid). Mesh convergence needs a finer grid and boundary/domain checks before this is used as a design value.

## Priority order for the next simulations

| Priority | Work package | Tool class | Required output | Current status |
|---|---|---|---|---|
| P0 | Freeze architecture and inputs | Geometry/material register | A single signed-off stack and parameter set | **Required before more detailed runs** |
| P1 | Full-vector SiN mode solver | MPB via PyMeep | Vector E/H fields, n_eff, n_g estimate, core-energy fraction for the two lowest branches, mesh/supercell convergence | Completed in CI for provisional legacy geometry; actual geometry still required |
| P2 | Dispersive DBR | Complex-index dispersive planar TMM with source/temperature-gated n,k table | Spectral TE/TM reflectance/transmittance/absorptance and power conservation | Solver implemented; real layer thicknesses and optical-constant CSV still missing |
| P3 | SnV nanobeam cavity | Meep 3-D FDTD + Harminv + DFT fields | Resonance, Q, emitter-position/dipole-specific V_eff, ideal Purcell estimate and mesh/PML convergence | Solver implemented; physical run blocked by missing reviewed geometry/material inputs |
| P4 | Diamond-to-SiN transfer | Meep 3-D FDTD eigenmode decomposition | Complex S11/S21, modal power balance, wavelength/alignment sweeps and mesh/PML comparisons | Solver implemented for stacked counter-tapers in homogeneous lossless background; physical inputs missing |
| P5 | AlN actuator | Tensor quasi-static elasticity + photoelastic perturbation | Strain/displacement, first-order index and resonance shift under supplied tensors/overlap | Reduced-order model implemented; actual device tensors/geometry/review are missing |
| P6 | Spin-photon interface | Single-sided cavity-QED input-output model | Spin-branch reflection amplitude/phase, cooperativity and detuning response | Generic model implemented; actual SnV parameters and selection rules not supplied |
| P7 | Two-node protocol, gate fidelity and gate realism | Density-matrix/POVM heralding; normalized-Choi/Kraus; T1/T2/control/crosstalk/leakage channel construction | Conditional state, process/average gate fidelity, gate-time/coherence ratios and a non-double-counted error budget | Engines and synthetic tests implemented; real gate characterization, calibrated noise and control response missing |
| P8 | System and fabrication robustness | Monte Carlo stage uncertainty, gate-fidelity distributions and process-parameter sensitivity propagation | End-to-end success distribution, 10/50/100-qubit scaling screens, gate-fidelity yield and percentiles | Generic engines implemented; measured process distributions, sensitivity coefficients and device/network evidence missing |
| P9 | Layout and fabrication review | PDK/GDS/layer-map/DRC/LVS evidence hash validator and fail-closed release gate | Process-specific layout evidence and sign-off consistency checks | Validator implemented; no selected foundry PDK, actual physical GDS or official reports supplied |

## P1 — Full-vector waveguide model

### v8.1 baseline implementation

The repository now includes `simulations/mpb_sin_waveguide.py`, driven by the central `config/design_assumptions.json`. It runs MPB through the official PyMeep Python interface and performs a full-vector Maxwell eigenmode solve for the configured straight-waveguide cross-section at the shared design wavelength. It solves the two lowest vectorial band branches (the fundamental polarisation-family candidates in this baseline) and records their effective-index and group-index estimates, electric-energy confinement, vector-field components, and resolution/supercell sensitivity. This limited two-band run does not certify the full higher-order mode count. The output bundle is uploaded by the `full-vector-waveguide` GitHub Actions job.

**Important geometry boundary:** the current values (300 nm width, 120 nm height, assumed Si3N4/SiO2 indices) are tagged `LEGACY_V6_ASSUMED_NOT_MEASURED`. The solver therefore runs a provisional assumed cross-section, not the user's confirmed physical device cross-section. It uses a rectangular core surrounded by homogeneous symmetric SiO2; it does not represent a substrate, top-air cladding, sloped sidewalls or process-specific stack. Replace this only after a dimensioned cross-section is supplied and reviewed.

At the highest resolution (80 pixels/µm) and largest transverse supercell (3.2 × 2.4 µm), the two branch effective indices are 1.562735 (Ey-dominant) and 1.506490 (Ez-dominant); the corresponding group-index estimates are 1.919025 and 1.736350. The last-two-mesh relative change of the first branch was 0.01057%, and the largest-domain-size relative change was 0.000446%, both below the configured 0.5% tolerance.

MPB is fully vectorial, but its frequency-domain material model is real and wavelength-independent. This baseline does not include dispersion, absorption or lossy materials. See [MPB's documented scope](https://mpb.readthedocs.io/en/stable/) and [PyMeep installation details](https://meep.readthedocs.io/en/stable/Installation/).

Use the actual cross-section, not just nominal width and height. Required geometry: SiN width/height, sidewall angle, top and bottom cladding, substrate, undercladding thickness, roughness assumptions and bend radius. Required optical inputs: wavelength-dependent complex refractive index for each layer and the intended polarisation.

Outputs: vector E/H fields, effective index, group index, confinement fraction, polarisation fraction, higher-order modes, bend loss and parameter sweeps. Run at least three mesh resolutions and document convergence.

Suitable routes:
- Open-source MPB via PyMeep for fully vectorial eigenmodes and photonic-crystal problems. The initial repository run is implemented; it must be repeated with the confirmed device stack and then checked against independent solver/material data.
- Meep for FDTD, dispersive/anisotropic material modelling and transmission/reflection studies.
- A commercial FDE/EME package such as Ansys Lumerical MODE or an equivalent solver if accessible.

Do not treat the present scalar Helmholtz result as a substitute for P1.

## P2 — DBR with realistic materials

Replace single real refractive-index constants with sourced wavelength-dependent complex values n(lambda) + i k(lambda) for the actual SiO2 and Ta2O5 deposition processes. Include the substrate, real layer sequence, measured thicknesses, angle range inside the incident medium, TE/TM response, and any protective or bonding layers.

First run a deterministic design sweep. Then propagate measured or vendor-specified thickness/index uncertainty. Do not assign a standard deviation based on guesswork and call it a process tolerance.

## P3 — SnV nanobeam cavity

The current cavity geometry is incomplete. Before a 3-D solve, provide the complete unit cell: beam width/thickness, hole shape/radii, pitch, taper/apodisation, termination, membrane/support geometry, substrate and boundary conditions. Provide SnV position, crystallographic orientation and dipole axis.

Required outputs: resonance wavelength, Q (with radiative and absorptive contributions separated), mode volume, local field at the emitter, dipole/polarisation overlap, Purcell factor and tolerance sensitivity. Validate mesh and simulation-domain convergence. A published cavity Q or Purcell factor from another group's device is a benchmark, not a value to copy into TRIFLECT.

## P4 — Diamond-to-SiN optical transfer

Model the actual diamond membrane/nanobeam, taper or transfer region, bonding/air gap, SiN cross-section and alignment tolerances. Sweep wavelength, polarisation, lateral/vertical offset and gap. Report S-parameters and power balance, not just one coupling number.

## P5 — AlN tuning and switching

A credible AlN model needs crystal cut/orientation, piezoelectric tensor, dielectric and elastic tensors, electrode geometry, mechanical constraints, voltage limits, thermal boundary conditions and cryogenic material data. Couple the resulting strain/displacement to optical-frequency shifts using the appropriate strain-optic/photoelastic model. Record whether a predicted shift is accompanied by linewidth broadening, mode distortion or mechanical hysteresis.

The 100 GHz tuning target remains a stretch target, not an established capability of the proposed device. A 2026 remote-SnV study reports local Stark tuning up to 4 GHz while maintaining optical coherence; this is a relevant benchmark but uses a different mechanism and does not set a universal upper bound for AlN strain tuning.

## P6/P7 — Spin-photon and two-node quantum models

Do not write a quantum simulation until the exact protocol is frozen. Required inputs are spin basis and transition frequencies, optical selection rules, photon encoding, pulse sequence, cavity input-output parameters, photon temporal/spectral/polarisation envelopes, beamsplitter/detector model, accepted herald patterns, feed-forward/local corrections, dark counts and spin decoherence channels.

Then model the conditional two-spin density matrix. Report trace, positivity, success probability, Bell-state fidelity, an entanglement witness or concurrence, and sensitivity to imperfections. Include false-herald and detector-dark-count cases. A Hong-Ou-Mandel visibility value by itself is not a remote-spin-entanglement fidelity.

QuTiP's open-system solvers (for example `mesolve` and `mcsolve`) are suitable after the Hamiltonian, collapse operators and measurement protocol are explicitly defined.

## What to provide before the next modelling pass

Fill in the templates under `config/` and `experiments/`, or provide equivalent source documents:

1. **Architecture drawing:** identify whether "three layers" are vertically stacked physical layers or three functional subsystems connected optically. Mark the optical path and interfaces.
2. **Geometry:** dimensioned cross-section and plan view for the SiN guide, diamond cavity, DBR, AlN actuator/electrodes, taper/gap and detector port.
3. **Materials:** source DOI/URL or measured n, k, elastic, piezoelectric and photoelastic parameters at the target wavelength and temperature, including uncertainty.
4. **SnV specification:** selected optical transition, crystal orientation, dipole/polarisation, magnetic field, temperature, spin initialisation/readout assumptions.
5. **Process assumptions:** fabrication route, film deposition, etch geometry, alignment budget, bonding method, surface/sidewall roughness and available design rules.
6. **Protocol:** spin and photon states, pulse sequence, beamsplitter/detector outcomes, herald condition and target observable.

If a value is unknown, leave it blank and mark it unknown. Do not invent data to fill the table.

## Acceptance rules

A simulation is accepted into the repository only if it has: (a) source code and exact version/dependencies, (b) input file with provenance, (c) model equations and boundary conditions, (d) raw solver output or a reproducible export, (e) mesh/time/domain convergence, (f) validation against an analytic or published benchmark where possible, (g) uncertainty/sensitivity analysis, and (h) a feedback-log entry.

A passing software test means the script runs. It does not mean the physics or device is experimentally validated.


## v8.2 — higher-order survey and reviewed-device input gate

The next engineering pass adds two separate paths and deliberately keeps them separate:

1. **Legacy comparison path:** `simulations/mpb_higher_order_survey.py` scans bands 1–8 independently at the highest configured mesh and largest transverse supercell. A band whose root does not bracket the target frequency is logged as `NO_ROOT_BRACKETED_IN_SEARCH_INTERVAL`; it does not abort the complete survey. This is a screening snapshot, and any extra guided candidate must be repeated across mesh/domain settings before use.
2. **Actual-device path:** `config/device_cross_section_template.json` and `docs/DEVICE_CROSS_SECTION_INPUT_GUIDE.md` define the required reviewed drawing, trapezoidal core dimensions, top/bottom claddings, substrate, numerical buffers, material source records and operating point. `tools/validate_device_cross_section.py` blocks incomplete or unreviewed input. `simulations/mpb_sin_device_waveguide.py` consumes only a validated copy of that file and records both the shared-config and device-input hashes.

The device-specific geometry uses separate top and bottom core widths, allowing the sidewall angle to be calculated from the drawing instead of assumed. It models a finite computational substrate buffer and checks buffer-size sensitivity. Because the vertical MPB supercell is periodic, the substrate result is not an open-boundary radiation-loss calculation; a possible substrate light-line channel is explicitly flagged.

**Material gate:** the MPB input requires sourced real indices at the shared wavelength and operating temperature and rejects nonzero `k_imag`. Do not strip absorption from sourced data without documenting a separate loss-aware simulation plan. An anisotropic or lossy real stack requires an appropriate solver/model beyond this MPB baseline.

The field-fraction metadata has also been corrected: MPB `compute_field_energy()` was called after loading D = epsilon E, so the component fractions are now labelled as displacement-field energy fractions, not raw E-field amplitudes. A separate E/H field export is retained for vector inspection.

No physical device dimensions have been inserted because no dimensioned device drawing or cryogenic material dataset was supplied. The template is intentionally blocked in CI until reviewed data are supplied.


## v8.3 — material-source register and scalar analytical sanity check

- Added a literature-source register for fused silica and silicon nitride that records sample/process, wavelength range, temperature coverage and limitations.
- Added an intake auditor so UNKNOWN material rows remain blank and populated optical values require source, wavelength, temperature, process/sample and uncertainty metadata.
- Added a closed-form symmetric 1-D TE0 slab-dispersion calculation as a plausibility bound on the 2-D MPB strip-mode indices.
- Added a direct frequency-versus-k higher-order search with SciPy root refinement and target-wavelength assertions. The previous MPB `find_k` higher-band values are not used.
- Important material gap: the available fused-silica cryogenic references identified here reach only 30 K or approximately 73 K; the device's likely 2–4 K environment still needs sample-specific or suitably justified optical data. SiN literature data are deposition/stoichiometry dependent and cannot be substituted for the actual film.


## v8.3.2 — verified screening results

The latest full workflow run [50503668427](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/50503668427) passed all three jobs.

- Higher-order survey: eight bands requested; four target-frequency roots; two core-guided candidates. Bands 1–2 have n_eff 1.5627349633 and 1.5064899071. Bands 3–4 have roots at n_eff 1.4549652909 and 1.4543489217, both below the assumed SiO2 cladding light line 1.457. Bands 5–8 have no sign change in the finite sampled k range. This is one mesh/domain screen, not a complete mode count.
- Analytical vertical slab check: the scalar symmetric TE0 solution gives n_eff = 1.7099739013 for the legacy 120 nm film and assumed indices. The full-vector strip-mode values lie below this slab bound and above the cladding index. This is an analytical scalar plausibility check, not independent full-vector validation.
- Material-source audit: five project material rows remain UNKNOWN and numeric-free; six published reference rows carry sample/process, temperature and wavelength limits and remain reference-only.

Raw field arrays and full simulation summaries are retained in the workflow artifact. Compact checked tables and reports are committed under `results/mpb_higher_order_survey/` and `results/mpb_scalar_benchmark/`.

The device-specific solver remains intentionally blocked until the real dimensioned cross-section and sample-specific optical properties are supplied. The 2–4 K material-data gap is still unresolved.


## v8.4 — transfer and quantum-protocol input contracts

This pass adds `config/diamond_sin_transfer_template.json` and `config/spin_photon_protocol_template.json`, plus `tools/validate_next_stage_inputs.py` and `tests/verify_next_stage_input_gates.py`. The transfer contract records the geometry, material, alignment, port and convergence inputs needed before an electromagnetic coupling study. The protocol contract records the spin basis, optical transitions, photon states, pulse sequence, interferometer, detection/heralding rules, local corrections and noise model needed before deriving a conditional two-spin state.

Both source templates intentionally remain incomplete, with unknown inputs null and model/review authorisation false. The new CI step verifies that state. It does not execute a transfer solver, select a spin-photon protocol, or generate coupling, heralding, fidelity or entanglement metrics. A future modelling pass must use separate reviewed input copies with traceable provenance.


## v8.5 — advanced component and quantum simulation engines

This pass adds runnable solver implementations and CI checks for the previously identified next-stage physics. It does not claim a completed physical-device result because the repository still lacks the reviewed component geometry, actual sample-specific cryogenic material data, actuator tensors and frozen quantum protocol.

### Implemented in source

- **SnV cavity:** `simulations/diamond_nanobeam_cavity_3d.py` implements a 3-D Meep FDTD run with Harminv resonance/Q extraction and an on-resonance DFT field run for emitter-position/dipole-specific mode-volume and ideal Purcell estimates. It requires a reviewed finite nanobeam input and at least two mesh/PML cases. The present model is limited to a suspended circular-hole beam in a uniform lossless nondispersive background.
- **Diamond-to-SiN transfer:** `simulations/diamond_sin_transfer_3d.py` implements a vertically stacked counter-taper geometry, a straight-diamond reference run, eigenmode-decomposed complex S11/S21, residual uncollected power, alignment/wavelength cases and resolution/PML comparisons. The initial implementation does not include a substrate or bond-layer material model.
- **AlN actuator:** `simulations/aln_piezo_optical_model.py` implements a reduced-order, uniform-field tensor constitutive solve with prescribed zero-strain constraints and an optional first-order photoelastic resonance perturbation. It is not a 3-D finite-element or dynamic actuator solver.
- **Two-node protocol:** `simulations/spin_photon_heralding.py` implements a generic density-matrix engine accepting two spin-photon input states, a photon unitary, a complete detector POVM and outcome corrections. It calculates conditional spin states and herald/fidelity/entanglement metrics but does not infer TRIFLECT's spin selection rules, click patterns or a physically valid BSM.
- **Input protection:** blank templates remain unfilled and unauthorized. The 3-D Meep scripts are compiled and checked to refuse their default templates. Synthetic density-matrix and AlN constitutive tests are algebraic tests only.

### Automated checks

Run:
```bash
python tests/verify_advanced_numeric_models.py
python tests/verify_3d_em_input_gates.py
python tests/verify_next_stage_input_gates.py
```

CI runs these alongside the existing scientific-model, conceptual-GDS and full-vector MPB jobs.

### Still not completed as physical-device science

The cavity solver has not been run against a reviewed SnV geometry or verified material dataset. The diamond-to-SiN transfer solver has not been run against the real stack or bonding interface. No actual AlN crystal orientation/tensor set, electrode geometry or mechanical boundary condition has been supplied. The generic quantum engine has not been populated with a derived TRIFLECT spin-photon state, physical optical unitary, detector POVM or accepted outcomes. The existing MPB actual-device path remains blocked until a reviewed cross-section and matching material properties are supplied. A process-specific mask layout, PDK, DRC/LVS and fabrication approval remain unavailable.

Accordingly, **the software engines and their numerical test scaffolding are implemented; the end-to-end physical TRIFLECT simulations and fabrication release remain open engineering gates.**


The v8.5 cavity-QED addition is `simulations/sn_v_cavity_qed_input_output.py`, with a blank `config/sn_v_cavity_qed_template.json`. It calculates weak-excitation, single-sided cavity reflection for two spin branches when their transition-coupling flags and sample-specific rates are provided. Synthetic tests check the limiting one-port and cooperativity cases. It does not establish the actual SnV spin selection rules, cavity rates, optical linewidths or pulse response.


## v8.6 — gate fidelity, robust performance and release evidence

### Quantum gate fidelity

Added `simulations/quantum_gate_fidelity.py` and `config/quantum_gate_fidelity_template.json`. The engine accepts a reviewed target unitary and a complete computational-subspace CPTP Kraus representation. It checks trace preservation and Choi positivity, reports normalized-Choi process fidelity, exact average gate fidelity, sampled Haar-state fidelity, gate infidelity, and a separately supplied leakage-adjusted metric. It supports an ensemble of channel realizations to propagate process/tomography uncertainty.

A Bell-state fidelity from the remote-entanglement simulator is a **state fidelity**, not a universal gate fidelity. The process-fidelity engine requires a channel characterization over a complete input basis. No TRIFLECT gate fidelity is claimed until real process-tomography or independently reviewed model input is supplied.

### Dispersive DBR model

Added `simulations/dbr_dispersive_tmm.py`, a blank complex-index CSV intake table, a reviewed stack template and synthetic Fresnel/quarter-wave/absorption tests. The new planar TMM interpolates sourced (n(\lambda)+ik(\lambda)) at the requested temperature and computes TE/TM reflectance, transmittance and absorptance. Each optical-constant row carries source/sample IDs and uncertainty fields. The legacy assumed constant-index DBR remains unchanged; no actual material values or physical layer thicknesses were inferred.

The model is planar, coherent and isotropic. Roughness, scattering, finite aperture and lateral patterning remain outside this TMM.

### System robustness

Added `simulations/system_robustness.py` and a blank uncertainty contract. It samples user-supplied stage-success distributions and calculates the end-to-end product distribution, percentiles and first-pass Pearson sensitivity screening. Gate-fidelity factors are propagated and reported separately, not multiplied into the success probability. Independent sampling is a stated simplifying assumption. Correlated process, spectral and detector errors still need a reviewed covariance/error model.

### Fabrication release evidence

Added `config/fabrication_release_template.json`, `tools/validate_fabrication_release.py` and a fail-closed CI test. This validates local SHA-256 matches for a PDK archive, physical GDS, layer map and report files, and checks declared DRC/LVS/reliability and review fields. It does not run or authenticate foundry tools/reports. The conceptual GDS remains non-fabrication and the release gate remains blocked until a real PDK, physical layout, official reports and signed approvals exist.

### CI and evidence boundaries

The v8.6 checks use synthetic channels, distributions and optical constants only to test equations and code paths. The templates remain blank and unauthorized in CI. A passing synthetic test is not a physical performance value, foundry sign-off or measured gate fidelity.


## v8.7 — realistic gate noise, scale and fabrication tolerance

- Added a reduced-order Kraus-channel model combining T1/T2 amplitude damping and pure dephasing, gate-time exposure, coherent control overrotation/detuning, spectator-induced Z-phase crosstalk and external leakage.
- Added a four-factor Shapley error budget. Its contributions sum to the combined leakage-adjusted gate infidelity and allocate interaction terms rather than double-counting independent one-at-a-time error deltas.
- Added 10-, 50- and 100-qubit network screens using reviewed frequency assignments, coupling graphs, connected-pair frequency-separation thresholds, declared control-channel counts and coupler-degree capacity.
- Added fabrication Monte Carlo propagation through reviewed parameter-to-gate sensitivities, with gate-fidelity distributions, threshold yield, invalid-sample counts and an explicit independent-parameter assumption.
- Added a fail-closed input template, synthetic benchmarks, CI integration and a technical guide.

**Evidence boundary:** the new engine is not pulse-level many-body simulation or foundry process modelling. Its output is conditional on supplied calibrated coherence/control/noise data, the actual network topology/frequency plan, process distributions and validated sensitivity coefficients. The default template remains incomplete. No TRIFLECT gate-fidelity result, 80–90% yield, 10/50/100-qubit feasibility or foundry approval is claimed.


## v8.8 — reproducible virtual gate-fidelity reference

- Added a hash-tracked, explicitly illustrative two-qubit CNOT benchmark with assumed gate duration, T1/T2, coherent control distortion/detuning, spectator crosstalk and leakage.
- Added favourable, nominal and stress sensitivity profiles, a normalized-Choi/average/leakage-adjusted fidelity summary, and a four-source Shapley error budget.
- Added synthetic 10/50/100-node frequency/connectivity fixtures and a fixed illustrative threshold comparison.
- Added a standalone runner, numeric regression test, CI execution and a downloadable JSON result artifact.

**Evidence boundary:** the current nominal virtual result is 99.7982% process fidelity, 99.8386% computational average gate fidelity and 99.7188% leakage-adjusted average gate fidelity under the assumptions recorded in `config/virtual_gate_benchmark_assumptions.json`. These are reproducible virtual benchmark outputs, not measured or validated TRIFLECT device performance. The CNOT operation, coherence times, gate duration, errors, frequency maps and threshold are illustrative. No fabrication yield claim is generated by this demo.


## v8.9 — final repository polish and completed CI record

- Consolidated the README's duplicate gate-fidelity status entry and added a single latest-verification summary with links to workflow history and the review PR.
- Recorded the supplied GitHub Actions result: all three jobs (`scientific-models`, `conceptual-gds`, `full-vector-waveguide`) completed successfully; displayed duration 8m 10s; two artifacts reported.
- Clarified that this CI completion closes the outstanding higher-order MPB survey for that run, while physical device characterization and fabrication-release evidence remain separate gates.
- Preserved the virtual CNOT result as an assumption-driven software benchmark, not a measured TRIFLECT gate result or a yield claim.


## Next phase — five priority development milestones

The following five milestones define the next evidence-driven development phase. They are roadmap targets, not claims that the physical work has already been completed. Each milestone must use reviewed, traceable inputs and preserve the distinction between synthetic software tests and device-specific evidence.

1. **Complete the two-SnV-node conditional quantum-state calculation.** Freeze the physical protocol and provide reviewed spin/photon initial states, SnV optical selection rules, photon wavepackets, interferometer/optical unitary, detector POVMs, accepted herald patterns, feed-forward corrections, timing and calibrated noise. Report conditional density matrices, heralding probability, Bell-state fidelity, concurrence/negativity, uncertainty and numerical checks.
2. **Feed reviewed SnV device parameters into the v8.8 gate-fidelity engine.** Establish a traceable parameter package covering the target native gate/unitary, gate duration, measured T1/T2, control calibration, crosstalk, leakage and uncertainty/correlation. Validate the resulting CPTP channel and report process fidelity, average gate fidelity, leakage-adjusted metrics and a non-double-counted error budget. The illustrative virtual CNOT benchmark is not a substitute for these inputs.
3. **Run the 3-D diamond cavity and diamond-to-SiN transfer solvers with actual geometries and traceable material inputs.** Supply dimensioned, reviewed geometries, stack/bonding details, SnV position/orientation, wavelength- and temperature-appropriate optical constants, source/sample provenance, and convergence plans. Report cavity resonance/Q/mode volume/emitter overlap/Purcell estimate and transfer S-parameters/power balance/alignment sensitivity. Extend solver physics if the actual stack requires dispersion, absorption, substrate leakage or anisotropy.
4. **Validate the AlN actuator model with material-specific and cryogenic parameters.** Obtain crystal orientation and device-frame piezoelectric, elastic, dielectric and photoelastic tensors at the operating temperature, plus electrode geometry, mechanical constraints, drive conditions and thermal boundary conditions. Validate against independent material/device measurements and report strain, displacement, optical shift, uncertainty and model limitations.
5. **Produce a true physical GDS and complete fabrication-rule verification.** Select the foundry/process and obtain its authorized PDK, layer map, design rules and process constraints. Create layout from reviewed physical dimensions, run the foundry-approved DRC and LVS flows plus relevant reliability checks, resolve violations, and obtain documented design/foundry approval. Conceptual GDS and evidence-hash validation are not physical mask sign-off.

### Milestone exit criteria

A milestone is complete only when its reviewed input package, source provenance, executable run configuration, raw outputs, uncertainty/convergence checks, independent review and evidence-register entry are present. Missing inputs remain explicitly blocked; no placeholder or synthetic result may be represented as a measured TRIFLECT result. Fabrication release requires its own formal authorization.

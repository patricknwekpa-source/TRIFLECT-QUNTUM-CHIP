# Change log

## Engineering milestone v0.5 — 2026-12-21

- Added a layered 3-D Hex8 coupled piezoelectric finite-element solver for a bonded cantilever stack, including electric-potential/displacement coupling, ideal electrode-potential boundaries, stress/strain/field postprocessing, and an approximate mechanical first mode.
- Added an as-built 3-D stack evidence contract and validator for sample/process identity, operating-point material n,k and uncertainties, substrate/oxide/SiN/diamond/AlN/DBR/electrode regions, nanobeam holes, taper sections, oxide window, DBR layer sequence, emitter registration and port planes.
- Added a source-hashed multi-component response-surface optimiser with leave-one-out validation, bounded differential evolution and Pareto-front reporting.
- Added uncertainty-aware model-to-experiment comparison with raw-file SHA-256 verification, combined standard uncertainty, normalized residual, RMSE, coverage and chi-square screening.
- Added synthetic regression tests and fail-closed templates for all v0.5 inputs; documented model scope and external evidence requirements.
- Merged PR [#13](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/pull/13) into `main` at commit [e9069a7](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/commit/e9069a74762c239a3c38464e3be7d2972a722294).
- All five PR CI jobs passed, including engineering-v05, engineering-v04, scientific-models, conceptual-gds and full-vector-waveguide.
- Physical sample measurements, fully as-built wafer geometry, complete wafer/chip multiphysics, qualified experimental validation, foundry sign-off and fabrication remain outstanding. The v0.5 models are not fabrication authorization.

## Engineering milestone v0.4 — 2026-12-21

- Added Gaussian-copula correlated uncertainty propagation to the end-to-end success-factor Monte Carlo engine.
- Added geometric fabrication-tolerance Monte Carlo screening, a reduced-order AlN cantilever FEM, robust DBR thickness optimisation with a tolerance ensemble, experimental CSV integrity/provenance intake, and independent permanent-based validation of the two-photon Fock-space map.
- Documented full-stack 3-D EM readiness and missing sample-specific geometry/material inputs.
- Merged PR [#12](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/pull/12) at commit [3c8173e](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/commit/3c8173ebff72642fcb9e747044be79fe83053e9c); all four PR CI jobs passed.
- The measurements and fabrication gates remained closed; all synthetic scenario outputs remain non-measurement evidence.


## v8.4.3 — 2026-12-19

- Added an integrated virtual system screen connecting imported full-vector SiN mode data, a rerun legacy DBR TMM point, the AlN constitutive/photoelastic kernels, SnV cavity reflection, and two-node bosonic conditional spin-state simulation.
- Added virtual AlN-to-cavity phase matching for the Layer 2 controlled-reflection CZ scenario, plus explicit gate fidelity, conditional Bell-state fidelity, pair herald probability and rate accounting.
- Added sensitivity sweeps for photon indistinguishability, diamond-to-SiN transfer, spin storage time and actuator voltage calibration.
- Published a full model report, machine-readable baseline, sensitivity CSV/chart, and regression tests; added CI execution and artifact upload.
- Kept unavailable physical inputs visibly gated: sample-specific DBR complex n,k, 3-D Purcell geometry, 3-D diamond-to-SiN S-parameters, calibrated AlN tensors/geometry and a frozen experimental two-node protocol.

## v8.4.2 — 2026-12-19

- Added an architecture-specific Layer 2 motion-to-Layer 1 SnV cavity-reflection virtual CZ benchmark, reusing the repository cavity input-output equation and phase-damping model.
- Added numerical CZ phase matching, ideal local Z phase feed-forward, accepted-reflection probabilities, conditional Choi process fidelity and success-weighted average gate fidelity with input-dependence checks.
- Published a transparent synthetic parameter profile, machine-readable result, sensitivity CSV/chart, reproducibility test and full methodology note.
- Added visibility, internal-cavity-loss and detuning-calibration sensitivity sweeps; connected the benchmark to scientific-model CI and artifact upload.
- Explicitly labelled all inputs as synthetic and retained the fail-closed physical gate template. The virtual result is not measured/calibrated device performance or an end-to-end two-node entanglement rate.

## v8.4.1 — 2026-12-19

- Published a consolidated implementation and validation register covering full-vector SiN modes, dispersive DBR optics, 3-D SnV cavity/Purcell analysis, diamond-to-SiN transfer, AlN actuation, spin-photon modelling, two-node conditional simulation and end-to-end sensitivity analysis.
- Explicitly separated implemented software from physical-input completion, numerical convergence, subsystem calibration and experimental validation.
- Documented the evidence required for conditional heralded gate fidelity and prohibited conflating it with Bell-state fidelity, mirror reflectance or ideal virtual-gate benchmarks.

## v8.4.0 — 2026-12-19

- Added a direct Layer 2-to-Layer 1 controlled-reflection gate model: coherent Layer 2 logical trajectories are transferred through a calibrated interlayer response, then converted into spin-conditioned SnV cavity-reflection amplitudes and a two-qubit controlled operation.
- Added explicit structural-branch coherence visibility, nonlocal controlled-phase analysis, accepted-reflection probability, conditional process metrics and input-dependence checks. The physical input template remains fail-closed.
- Added a Layer 2 motion-to-Layer 1 cavity-response component model and retained the more general calibrated layer-coupled Kraus-operator composition path for higher-fidelity response data.
- Added outcome-resolved heralded gate characterization with accepted detector outcomes, feed-forward, leakage effects and rules for when standard CPTP average gate fidelity is valid.
- Added a matched TRIFLECT-versus-baseline architecture benchmark that keeps herald probability, conditional Bell-state fidelity and entanglement generation rate distinct.
- Updated architecture documentation, model guides, input templates, regression tests and CI verification.
- Merged as PR [#5](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/pull/5), commit [f25d443](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/commit/f25d443b1d02e3a2d0a05bd71faad57c40eda45b).
- Post-merge `main` workflow [50532581368](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/50532581368) completed successfully: full-vector-waveguide, scientific-models and conceptual-gds all passed.

**Evidence boundary:** these additions implement and test reduced-order models. Synthetic fixtures verify mathematical behavior only; they do not establish a fabricated device, measured coherence, calibrated interlayer transfer, experimental two-qubit gate operation or TRIFLECT hardware fidelity.


## v8.3.2 — 2026-12-19

- Completed the direct frequency-versus-k higher-order survey and committed a compact result table/report.
- Found four target-frequency roots in the provisional baseline; two satisfy the current core-guided criteria. Bands 3–4 fall below the assumed SiO2 cladding light line; bands 5–8 have no sign change in the finite sampled k interval.
- Added the CI-validated analytical symmetric-slab TE0 comparison (n_eff = 1.709974) as a scalar plausibility check, explicitly not a second full-vector solver.
- Completed the material intake/reference audit: five UNKNOWN material rows and six literature-only source rows passed.
- Verified full workflow success: scientific-models, conceptual-gds and full-vector-waveguide jobs all passed in run 50503668427.

## v8.3.1 — 2026-12-19

- Corrected the material intake template so UNKNOWN markers occupy the status column, with all numeric n/k/temperature/wavelength fields blank.
- Extended the material audit to parse the reference register and require every literature row to remain reference-only.

## v8.3 — 2026-12-19

- Added a source register and bibliography for fused-silica and silicon-nitride optical data, with deposition/sample and temperature limits.
- Added a material-input audit that prevents numeric values being entered in UNKNOWN rows and requires full source/condition/uncertainty metadata for project measurements.
- Added an analytical symmetric 1-D TE0 slab benchmark to sanity-check the MPB strip-mode effective-index range; clearly labelled as scalar and not a second full-vector solver.
- Replaced higher-order `find_k` calls with direct frequency-versus-k sampling and per-band brentq refinement; added target-wavelength residual checks.
- Fixed the higher-order result validator's configuration-variable typo.

## v8.2 — 2026-12-19

- Added a per-band MPB higher-order survey for bands 1–8; unbracketed roots are recorded individually.
- Added E/H vector-field export for the higher-order survey and distinct D/H energy-component reporting.
- Corrected the baseline result labels: MPB component energy fractions were computed from D = epsilon E, not raw E amplitudes.
- Added a fail-closed physical-device cross-section template and provenance/material validator.
- Added a device-specific MPB entry point with trapezoidal core, top/bottom cladding, substrate buffer and per-band search.
- Kept the actual-device run blocked until a reviewed dimensioned drawing and sourced optical data at the operating point are supplied.
- Added CI checks for higher-order survey output, device-input gating and static compilation.

## v8.1 — 2026-12-19

- Made `config/design_assumptions.json` the shared input source for the v7 and v8 simulation scripts.
- Added configuration SHA-256 provenance to v7/v8 result summaries and run manifests.
- Added a full-vector MPB SiN eigenmode study of the two lowest branches using the official PyMeep 1.36.0 package.
- Added mesh-resolution and transverse-supercell sweeps, vector electric-field output, effective/group-index estimates and core-energy confinement reporting.
- Added a separate GitHub Actions job for full-vector execution and artifact upload.
- Completed the first six-case mesh/supercell MPB baseline, committed its summary/mode table, and recorded the convergence metrics.
- Kept the current 300 nm x 120 nm waveguide cross-section explicitly labelled as a legacy assumption, not confirmed device geometry.
- Added automated checks for shared configuration provenance and MPB result bounds.

## v8 programme — 2026-12-19

- Added oblique-incidence TE/TM DBR sensitivity calculations.
- Added seeded independent-layer thickness-error Monte Carlo scenarios.
- Added a scalar 2-D transverse Helmholtz waveguide screen, a mesh sweep and a width sweep.
- Added simulation-upgrade plan, parameter templates, feedback log and architecture decision log.
- Updated the literature review to include recent 2026 SnV cavity-cooperativity and remote two-photon-interference results.
- Clarified that model sensitivity sigmas are scenarios, not coating-process statistics.
- Set the next high-priority gap as full-vector waveguide modelling and a device-specific 3-D SnV cavity model.

## v7 — 2026-12-19

- Reframed the physical objective as heralded spin-spin entanglement, not quantum-state copying.
- Retained the three-layer identity as functional subsystems rather than claiming a resolved vertical fabrication stack.
- Made two-photon interference the baseline research route; retained single-photon cavity reflection as a stretch route pending an input-output model.
- Added first-order ideal planar DBR and scalar effective-index waveguide calculations.
- Audited v6 link-budget arithmetic and identified the Option B per-photon input inconsistency.
- Explicitly listed unmodelled and unmeasured subsystems.

## v6 history

The original v6 proposal is retained in the supplied local project archive. It is historical design context; v7/v8 documentation is the current physics-qualified description.

## 2026-12-21 — Single-node distinctive-mechanism validation package

- Added a fail-closed evidence validator for the measured motion → cavity-resonance shift → spin-resolved complex reflection → heralded spin-photon process chain.
- Added same-sample raw-data SHA-256 checks, sample/provenance consistency, two independent reviewers from distinct affiliations, a weighted displacement-to-cavity-frequency fit with the correct probe-minus-cavity detuning sign, and complex reflection branch checks.
- Integrated the existing outcome-resolved heralded-process engine and added percentile intervals from at least 100 process-tomography count-bootstrap reconstructions, separately reporting conditional process overlap, heralding probability and leakage.
- Added current external SnV experimental benchmarks with explicit platform-transferability warnings and an external research-partner brief.
- Added a dedicated CI job. Synthetic fixtures are software tests only; no TRIFLECT experimental measurement or process fidelity is claimed.

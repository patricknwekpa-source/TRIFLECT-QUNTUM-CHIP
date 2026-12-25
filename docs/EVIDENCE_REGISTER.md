# Evidence register

| Item | Current evidence | Classification | Remaining validation |
|---|---|---|---|
| Three-layer system concept | v7/v8 architecture documents | Proposed functional architecture | Dimensioned physical stack and protocol review |
| DBR at normal incidence | 99.9702% at 619 nm | First-order ideal planar TMM | Dispersive/absorptive n,k, real stack and witness measurement |
| DBR angular/polarisation sweep | TE/TM calculation at 0–30 degrees internal incidence | Ideal isotropic planar TMM | Actual ray-angle distribution, material dispersion and measured coating |
| DBR thickness Monte Carlo | 2,000 samples per analyst-selected sigma of 0.5, 1.0 and 2.0 nm | Hypothetical independent-error sensitivity study | Replace sigma values with process data; include correlated/index errors |
| SiN EIM waveguide | n_eff about 1.6109 at nominal cross-section | Scalar 1-D effective-index estimate | Full-vector comparison and confirmed process cross-section |
| SiN scalar 2-D waveguide | n_eff about 1.5964 at 10 nm grid; one bound scalar mode at 300 nm width | Scalar 2-D transverse Helmholtz screening | Compare against MPB; retain scalar result as a separate approximate model |
| SiN MPB full-vector eigenmode screen | Two guided vectorial branches at 619 nm; n_eff = 1.562735 (D_y-dominant) and 1.506490 (D_z-dominant) in the highest-resolution/largest-domain run | MPB full-vector Maxwell solve on provisional legacy 300 x 120 nm rectangular core with constant real indices; six mesh/supercell cases pass the configured 0.5% numerical tolerance. Component energy fractions are D-field energy fractions, not raw E amplitudes. | Repeat with confirmed dimensioned physical cross-section, actual substrate/claddings, sidewall profile and sourced dispersive/complex material data; compare against an independent solver |
| MPB numerical convergence | Last-two-mesh relative n_eff change 0.01057%; largest-resolution domain-size change 0.000446% | Numerical convergence for the assumed symmetric SiO2 model | Re-run after replacing provisional model inputs; independently validate solver setup |
| MPB higher-order band survey | 619 nm direct-frequency screen: n_eff 1.562735 and 1.506490 for bands 1–2; bands 3–4 have roots below the assumed SiO2 light line; bands 5–8 have no sampled sign change | CI-validated, single-mesh/single-supercell screening on legacy assumed geometry; 2 core-guided candidates among 8 requested bands; not a complete mode count | Converge additional branches over mesh/domain; expand k sampling; track modal overlap near crossings; repeat on actual device geometry |
| Reviewed device cross-section input gate | Blank template, validator and trapezoidal/layered device MPB script added | Input schema and fail-closed software gate; no actual device geometry supplied | Populate a reviewed copy from a dimensioned cross-section and sourced cryogenic optical constants |
| Analytical symmetric-slab cross-check | Fundamental scalar TE0 n_eff ≈ 1.709974 for the legacy 120 nm vertical film | Independent 1-D analytical scalar slab bound; checks 2-D MPB strip indices are below the vertical slab n_eff | Does not replace an independent full-vector 2-D solver; rerun for confirmed geometry/materials |
| Material-source register | Malitson fused-silica dispersion; Waxler/Cleek and NASA CHARMS temperature data; Beliaev/Kluska/Bonneville SiN studies | Literature references with explicit sample, wavelength and temperature limits | Obtain actual SiN/cladding/substrate n,k at the operating wavelength and temperature; available silica low-temperature data identified here do not reach 2–4 K |
| Link budget | about 7.58% using rounded v6 factors | Product-only arithmetic | Protocol-specific photon and spin model with measured inputs |
| Option B link budget | about 0.80% using v6 factors and idealised 50% projection | Product-only arithmetic | Re-derive per-node chain and include indistinguishability/heralding |
| Hierarchical GDS integration map | Source node, cavity/DBR, transfer, SiN routing, AlN concept, partner node and detector block | Schematic annotation-only GDS | Replace schematic boxes only after physical geometry, stack and process are fixed |
| Parameterized SiN test geometry | Gated straight/S-bend/MMI generator | Geometry generator; no optical simulation | Sourced geometry, solver verification and process review |
| Parameterized nanobeam pattern | Gated 2-D hole-pattern generator | Geometry generator; no cavity solution | Complete dimensions, 3-D electromagnetic model and process review |
| SnV nanobeam cavity | 3-D Meep FDTD/Harminv/DFT solver implemented; default template blocked; no physical TRIFLECT run | Solver implementation only; no device-specific Q, mode volume or Purcell result | Supply reviewed nanobeam geometry, emitter position/dipole, substrate and traceable optical constants; run and converge the reviewed model |
| Diamond-SiN transfer interface | 3-D Meep eigenmode S-parameter solver implemented for a stacked counter-taper model; default template blocked | Generic solver implementation only; no physical TRIFLECT S11/S21 or transfer-efficiency result | Supply reviewed diamond/SiN geometries, bond/gap stack, material data and alignment tolerances; extend model for substrate/dispersion as required |
| AlN tuning | Tensor-based quasi-static piezoelectric/elastic solver with optional first-order photoelastic perturbation implemented; template blocked | Reduced-order mathematical model only; no TRIFLECT actuator displacement or optical-tuning result | Supply crystal orientation, device-frame tensors, electrode/actuator geometry, mechanical boundary conditions and cryogenic data; validate against FEM/measurement |
| SnV cavity-QED reflection | Single-sided input-output solver and synthetic limiting-case tests implemented; default parameter template blocked | Generic weak-excitation one-port model only; no TRIFLECT cavity/emitter rates or selection-rule result | Supply sample/device-specific g, external/internal cavity loss, emitter decay/dephasing, detunings and reviewed SnV selection rules |
| Complex-index dispersive DBR | Planar TMM using complex n,k CSV interpolation, TE/TM and R/T/A; synthetic validation only | Generic numerical model; no physical DBR result | Supply reviewed actual layer stack/thicknesses and measured or traceable n,k across wavelength and target temperature |
| Quantum gate fidelity | Normalized-Choi process fidelity, average gate fidelity, Haar-state sampling, leakage adjustment and uncertainty ensemble implemented | Generic CPTP/Kraus analysis; no TRIFLECT gate channel characterized | Supply target gate, complete process-tomography/Kraus channel, leakage data, calibration and independent review |
| System-level robustness | Monte Carlo propagation for stage-success distributions and separate gate-fidelity distributions | Generic uncertainty engine; current tests use synthetic distributions | Supply sourced distributions and covariance/correlation information for fabrication, spectral, detector and operating-point errors |
| Fabrication release gate | PDK/GDS/layer-map/report SHA-256 validator and fail-closed release template | Documentary consistency validator only; no foundry tools executed or reports authenticated | Select a foundry/PDK, generate physical layout, obtain official DRC/LVS/reliability reports and signed approvals |
| Spin-spin entanglement | Generic two-node density-matrix/POVM engine and synthetic Bell-projection test implemented; TRIFLECT protocol remains unspecified | Generic algebraic engine only; no protocol-derived TRIFLECT entanglement prediction or measurement | Derive spin basis/selection rules, photon states, optical unitary, accepted detector patterns, corrections and noise model; obtain independent review and experimental tomography/witness |
| Fabrication | no process-specific layout or DRC/LVS sign-off | Not fabrication ready | Select process and complete design-rule and packaging reviews |

**Baseline MPB run provenance:** [GitHub Actions run 50496544482](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/50496544482); [committed MPB outputs](../results/mpb_full_vector_waveguide/).

**Higher-order survey provenance:** [implementation](../simulations/mpb_higher_order_survey.py), [committed band summary](../results/mpb_higher_order_survey/README.md), and [successful CI run 50503668427](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/50503668427).

**Analytical scalar benchmark:** [slab cross-check report](../results/mpb_scalar_benchmark/README.md); CI run 50503668427.

**Material-source provenance:** [material reference register](../config/material_reference_sources.csv) and [sourcing guide](MATERIAL_PROPERTY_SOURCING.md).

## Current verification and parameter provenance — 25 December 2026

The dependency-upgrade baseline immediately before the current documentation/provenance update was main commit `fc03375484190eda6bb1e50d04472db1290de3fd`. [Post-merge Actions run 51801781076](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/51801781076) completed successfully with all eight jobs passed. This confirms software checks only; it does not establish physical device performance.

The prioritized [parameter provenance register](PARAMETER_PROVENANCE_REGISTER_V0_1.md) indexes 54 high-impact values across project targets, analyst assumptions, derived values, synthetic virtual scenarios and literature-only references. The source-pointer validator checks that registered values match their configuration fields and that the five material-property template rows remain `UNKNOWN` with measurement fields blank.

The project-level target (619 nm and 2–4 K), legacy waveguide/DBR inputs, product-only 70% diamond-to-SiN link-budget factor, integrated virtual AlN/SnV/quantum parameters and the external literature benchmarks retain separate evidence classifications. In particular, the 70% transfer factor is not a transfer-solver result; the integrated Bell-state and gate metrics remain virtual outputs from synthetic inputs.

No physical measurement or review status is promoted by this update. The seven physical-characterization packages remain `NOT_MEASURED`, and all physical solver and fabrication authorization gates remain closed.

## Status rules

- **Proposed:** documented concept without a corresponding model or measurement.
- **Modelled:** reproducible code, input provenance, methods, solver settings, convergence and outputs are recorded.
- **Measured:** traceable data from a physical sample/device, with calibration, uncertainty and raw files.
- **Independently reviewed:** a qualified reviewer completed a documented review and the permitted scope of that review is recorded.

A passing software test does not convert a modelled quantity into a measured one. An external paper is a literature benchmark, not a TRIFLECT measurement.

## v8.5 implementation note

The repository contains new source implementations for the SnV cavity FDTD screen, diamond-to-SiN modal transfer, AlN tensor/photoelastic screen and generic spin-photon density-matrix protocol engine. CI compiles and fail-closed checks the two 3-D Meep solvers; it also runs synthetic algebraic tests for the AlN and quantum-state routines. These software checks are not physical device simulations. The default physical inputs remain unreviewed and blank, so the actual TRIFLECT device metrics remain uncomputed.


**v8.6 implementation status:** the DBR complex-index TMM, process/average gate-fidelity engine, system robustness Monte Carlo and fabrication-release evidence validator are present on the review branch. Their templates remain incomplete. Synthetic tests do not constitute optical material data, a process-tomography result, actual system yield, or foundry approval.


**v8.7 gate realism status:** the T1/T2, gate-duration, coherent-control, spectator-crosstalk and leakage channel engine is implemented with Shapley error attribution. The 10/50/100 network screen and fabrication-sensitivity Monte Carlo are present with synthetic tests. The gate-realism template remains incomplete; no physical coherence/control data, reviewed qubit-frequency graph, process distributions or validated sensitivity coefficients have been entered. These software additions do not establish gate fidelity, chip scalability, 80–90% process yield or foundry acceptance.


**v8.8 virtual gate benchmark:** a deterministic synthetic CNOT benchmark now executes in CI and generates a SHA-256-tagged report. Nominal illustrative outputs: 99.7982% process fidelity, 99.8386% computational average gate fidelity and 99.7188% leakage-adjusted average gate fidelity. These values are generated from analyst-selected T1/T2, gate duration, coherent control, crosstalk and leakage assumptions. They are software/model demonstration outputs, not sample measurements or device-validated TRIFLECT performance.


**v8.9 final CI completion note (19 December 2026):** the latest supplied Actions screenshot shows overall Success for all three workflow jobs: scientific-models, conceptual-gds and full-vector-waveguide. The run displayed 8m 10s and two artifacts. This confirms the software checks completed for that run, including the higher-order waveguide survey. It does not alter the evidence classifications above: virtual gate fidelity is assumption-driven; physical device performance, measured yield and foundry approval remain unestablished.

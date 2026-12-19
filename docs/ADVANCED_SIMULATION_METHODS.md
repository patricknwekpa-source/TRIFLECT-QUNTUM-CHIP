# TRIFLECT advanced simulation methods

**Scope: reproducible model implementations and input contracts. These are not fabricated-device results or independent validation.**

This document records the next simulation layer added after the v8.4 input contracts. The default templates remain incomplete and model authorization remains false. Each solver refuses the template rather than inventing missing geometry, optical constants, material tensors or protocol choices.

## 1. SiN waveguide: device-specific full-vector path

The existing device-specific MPB entry point is `simulations/mpb_sin_device_waveguide.py`. It consumes a reviewed cross-section, traceable real lossless indices at the configured operating point, and at least two mesh resolutions and two substrate/cladding buffer scales. It reports mode branches, field arrays, and per-band effective-index mesh/domain changes.

The current solver still has a model boundary: MPB uses real, nondispersive, lossless indices in this project configuration, and the vertical substrate boundary is periodic rather than an open radiation boundary. It is therefore not a final substrate-leakage or absorption model. Nonzero extinction or relevant anisotropy requires a different material representation/solver.

Run only with a separate reviewed physical input file:

```bash
python tools/validate_device_cross_section.py --config config/device_cross_section_reviewed.json
python simulations/mpb_sin_device_waveguide.py --device-config config/device_cross_section_reviewed.json
```

## 2. SnV diamond nanobeam cavity: 3-D FDTD

Files:
- `config/diamond_cavity_fdtd_template.json`
- `simulations/diamond_nanobeam_cavity_3d.py`

The implementation uses a finite diamond nanobeam with either the legacy symmetric period-scaling sequence or explicit `hole_centres_x_um` / `hole_radii_um` arrays. This preserves nonuniform published defect pitches and a separately tapered hole-radius sequence. It uses a point dipole at the supplied SnV position/orientation, PML boundaries, and Meep's Harminv resonance analysis. A second on-resonance DFT run excites the resonator from a separately supplied mode-excitation point, spatially distinct from the SnV emitter location, to avoid placing the DFT excitation source at the evaluation point. The solver obtains the vector electric field and estimates the electric mode volume at the emitter position and dipole orientation by integrating `epsilon*|E|^2` over the non-PML volume and dividing by the local dipole-projected energy density. It then calculates an ideal on-resonance Purcell estimate from the simulated Q and local mode volume.

The input schema deliberately limits this first version to a suspended nanobeam in a homogeneous, lossless, nondispersive background. It does not include a substrate, bonding layer, absorption, dispersion, anisotropy, strain disorder or spectral diffusion. The reported Purcell value is an idealized cavity-emitter estimate, not measured emission enhancement. The user-supplied cavity and emitter geometry must be dimensioned and reviewed before a physical interpretation is possible.

Run a reference-only geometry preview (no FDTD and no Q/Purcell calculation) with:

```bash
python simulations/diamond_nanobeam_cavity_3d.py --config config/diamond_cavity_reference_geometry.json --geometry-only
```

The preset emits six weak-mirror variants, with explicit hole centres and radii. The 2N defect positions are reconstructed from the published pitch law; the tapered-mirror radius interpolation from the 71 nm mirror radius to the 25 nm minimum is an explicitly labelled engineering approximation. Beam length, support/anchor geometry, actual thickness, SnV coordinate/orientation and sample optical constants remain unassigned.

Run a physical model only with a separate reviewed input file:

```bash
python simulations/diamond_nanobeam_cavity_3d.py --config config/diamond_cavity_reviewed.json
```

At least two mesh/PML convergence cases are required. The summary compares the last two cases for resonance wavelength, Q and mode volume; it marks the convergence tolerance result explicitly.

## 3. Diamond-to-SiN transfer: 3-D modal S parameters

Files:
- `config/diamond_sin_transfer_fdtd_template.json`
- `simulations/diamond_sin_transfer_3d.py`

The legacy transfer geometry is a vertically stacked, counter-tapered diamond/SiN waveguide pair. The builder now accepts a `geometry_um.taper_sections` list, allowing separate diamond and SiN taper sections with independently placed x-start/x-end coordinates and finite start/end widths. A reviewed `background_stack_model` can be either `homogeneous_lossless` or `explicit_regions`; the latter adds provenance-tagged finite isotropic lossless dielectric blocks through `geometry_um.background_regions`, which can represent substrate, oxide or contact regions. A straight diamond reference simulation normalizes the incident guided mode. Meep's mode decomposition at the input and output planes yields complex S11/S21 coefficients; the solver reports modal reflection, modal transmission and residual uncollected/radiated fraction. Alignment and wavelength cases are swept across the provided input list, and resolution/PML comparisons are recorded.

The solver can now include finite explicit background regions, but it is still not a general dispersive or anisotropic substrate/bond-stack solver. All background-region indices are constant, real and lossless; the user must describe oxide-window cutouts and contact layers as reviewed geometry blocks and provide source/sample provenance. The required `review.background_stack_reviewed` gate prevents silently treating an unspecified stack as homogeneous. The chosen geometry must match an approved physical layout before S parameters are treated as predictions for TRIFLECT. Complex S parameters also depend on the documented port reference planes.

Run a literature-reference geometry preview (no FDTD and no S-parameters) with:

```bash
python simulations/diamond_sin_transfer_3d.py --config config/diamond_sin_reference_geometry.json --geometry-only
```

The preview imports the published 260-to-50 nm diamond taper over 9 µm, 1 µm-to-nominal-zero SiN taper over 4 µm, 100 nm SiN thickness, 201 nm diamond reference thickness and approximately 21 µm overlap. The x placement of the tapers, vertical surface gap, substrate/oxide window/bond stack and port planes remain null. A physical run rejects zero-width taper tips and requires finite, reviewed taper positions.

Run a physical model only with a separate reviewed input file:

```bash
python simulations/diamond_sin_transfer_3d.py --config config/diamond_sin_transfer_reviewed.json
```

## 4. AlN actuator: tensor-based quasi-static and photoelastic screen

Files:
- `config/aln_piezo_optical_template.json`
- `simulations/aln_piezo_optical_model.py`

The reduced-order constitutive solve uses the stress-form relation `T = C^E S - e^T E`. A uniform field is formed from the supplied voltage/electrode gap and direction. The strain solution supports an explicit list of zero-strain Voigt components, using a constrained linear solve. A supplied photoelastic tensor and optical polarization produce a first-order inverse-impermeability/index perturbation; a supplied optical-mode overlap converts that to a first-order resonance wavelength/frequency shift.

All tensor records must already be transformed to the device coordinate system. The documented Voigt order is xx, yy, zz, yz, xz, xy, with engineering shear strains. This is not a 3-D piezoelectric finite-element model: it omits electrode fringing, real substrate clamping, actuator bending, nonlinear response, hysteresis, thermal effects and mechanical dynamics. The uniform-field and prescribed constraints are assumptions, not extracted device mechanics.

Run with a separate reviewed tensor input file:

```bash
python simulations/aln_piezo_optical_model.py --config config/aln_piezo_optical_reviewed.json
```

## 5. SnV cavity-QED spin-dependent reflection

Files:
- `config/sn_v_cavity_qed_template.json`
- `simulations/sn_v_cavity_qed_input_output.py`

The model implements a single-sided, one-port, weak-excitation cavity input-output expression:

```text
r(Delta_c, Delta_a) = 1 - kappa_ex /
  [kappa/2 - i*Delta_c + g^2/(gamma_perp - i*Delta_a)]
```

where `kappa = kappa_ex + kappa_i` is the total cavity energy-decay rate and `gamma_perp = gamma/2 + gamma_phi` is the emitter optical-coherence half-width. The code accepts different user-supplied spin-branch transition-coupling flags, computes complex reflection for both branches, reflection probability/phase contrast and the cooperativity `C = 4*g^2/(kappa*gamma)` under the stated gamma convention.

This supplies a reusable cavity-QED screening layer for spin-dependent reflection, but it does not derive SnV optical selection rules or supply the physical values of g, kappa, gamma, pure dephasing or cavity detunings. It is not a multi-level SnV Hamiltonian, pulsed wavepacket simulation, optical Bloch model or detector-level quantum trajectory. The default template is blocked and the CI benchmark uses synthetic rates only.

Run only with reviewed sample/device inputs:

```bash
python simulations/sn_v_cavity_qed_input_output.py --config config/sn_v_cavity_qed_reviewed.json
```

## 6. Two-node spin-photon protocol: density-matrix engine

Files:
- `config/spin_photon_density_matrix_template.json`
- `simulations/spin_photon_heralding.py`

This general engine accepts two spin-photon pair density matrices, a 4x4 photon optical unitary, a complete detector POVM with an accepted flag per outcome, outcome-dependent two-spin corrections, a target Bell vector and explicitly supplied simple spin-noise/false-herald parameters. It tensors the pair states, applies the optical unitary and detector effects, traces out the photons, applies the corrections/noise, and calculates per-outcome/aggregate herald probability, Bell-state fidelity, concurrence and negativity. It checks Hermiticity, trace, positivity, unitarity and POVM completeness.

The simulator does **not** define the TRIFLECT SnV basis, optical selection rules, photon encoding, beamsplitter transformation, detector click patterns or feed-forward. Those entries must be derived from the selected experiment and written to a reviewed configuration. A mathematical input file that is merely normalized is not automatically a physically realizable photonic Bell measurement. A synthetic ideal Bell-projection test is included solely to verify the tensor algebra.

Run only after a complete protocol is reviewed:

```bash
python simulations/spin_photon_heralding.py --config config/spin_photon_protocol_reviewed.json
```

## 7. Automated checks and acceptance

Run the model-gate and algebraic checks:

```bash
python tests/verify_advanced_numeric_models.py
python tests/verify_3d_em_input_gates.py
python tests/verify_next_stage_input_gates.py
```

CI compiles the two Meep 3-D solvers, checks both reference-geometry preview modes and verifies their default templates are blocked; the expensive 3-D physical runs require reviewed input data and are not fabricated as CI fixtures. The numeric-only tests use synthetic coefficients to verify linear algebra and ideal quantum-state transformations. Those fixtures are labelled synthetic and are not AlN measurements or TRIFLECT performance claims.

The fabrication GDS remains conceptual/parameter-gated because the repository has no selected foundry/PDK, official layer map or DRC/LVS rule deck. No physical mask or fabrication release is produced by this simulation upgrade.


## 8. Quantum gate fidelity

The separate gate-channel analysis is in `simulations/quantum_gate_fidelity.py`, documented in [QUANTUM_GATE_FIDELITY.md](QUANTUM_GATE_FIDELITY.md). It uses a reviewed target unitary and a complete computational-space Kraus channel to compute normalized-Choi process fidelity and average gate fidelity. It also samples Haar-random input states and accepts separate leakage and channel-uncertainty inputs.

The remote spin-photon engine's Bell-state fidelity is a state-overlap metric; it must not be substituted for an average gate fidelity. The default gate-characterization template is intentionally blocked.

## 9. Complex-index DBR transfer matrix

`simulations/dbr_dispersive_tmm.py` accepts a reviewed physical layer sequence and a CSV of wavelength- and temperature-specific complex refractive indices. It computes planar TE/TM reflectance, transmittance and absorptance over a user-supplied incidence-angle and wavelength sweep. A Monte Carlo layer propagates independent Gaussian layer-thickness errors and common-mode Gaussian n/k offsets per material, using the maximum uncertainties entered for each material. The CSV and layer stack are blank by default, and CI checks synthetic Fresnel, quarter-wave, lossy-layer and uncertainty-sweep limits. The planar model does not include roughness, scattering, patterning, finite-size effects, or correlated wavelength-dependent material uncertainty.

## 10. System-level robustness

`simulations/system_robustness.py` propagates supplied probability distributions for stage success factors and separately reports gate-fidelity distributions. It does not multiply gate fidelities into event success probability. Its independent sampling assumption means correlated wafer/process/spectral errors remain an open model upgrade.

## 11. Fabrication release evidence gate

`tools/validate_fabrication_release.py` validates SHA-256 values for a supplied PDK archive, physical GDS, layer map and sign-off reports, together with declared DRC/LVS/reliability and review fields. It does not execute foundry DRC/LVS, authenticate report authorship or authorize tape-out. The default template must remain blocked until genuine process-specific evidence exists.


## 12. Gate realism, multi-qubit scaling and process yield

`simulations/gate_realism_scaling.py` constructs a local CPTP channel from reviewed gate duration, per-participant T1/T2, control overrotation/detuning, spectator count, crosstalk probability and external leakage. It reports gate-time/T1 and gate-time/T2, normalized-Choi process fidelity, average gate fidelity and Shapley-attributed error contributions for decoherence, control, crosstalk and leakage.

The same input package includes 10-, 50- and 100-qubit frequency arrays and coupling graphs. The code checks graph connectivity, connected-pair frequency crowding, declared control-channel capacity and maximum coupler degree, then evaluates the representative gate at the worst graph degree. This is a reduced-order risk screen, not a many-body or simultaneous-pulse calculation.

Fabrication Monte Carlo uses declared parameter distributions and explicit sensitivity coefficients to perturb gate duration, T1/T2, control error, detuning, leakage and crosstalk. Every coefficient must cite a reviewed model or calibration. Current sampling assumes independent parameters and clipped bounded-normal draws; process covariance and spatial wafer maps remain open extensions.

The input template is `config/gate_realism_scaling_template.json`; it is intentionally incomplete. Synthetic benchmarks validate algebra and software paths only. They do not establish TRIFLECT gate performance, foundry yield, or scalable-device capability. See [GATE_REALISM_SCALING.md](GATE_REALISM_SCALING.md) for the input contract and assumptions.


## 13. Reproducible virtual gate-fidelity reference

`simulations/virtual_gate_benchmark.py` reads the explicit assumption set in `config/virtual_gate_benchmark_assumptions.json` and evaluates a generic two-qubit CNOT channel with T1/T2, control distortion/detuning, spectator phase crosstalk and leakage. It produces favourable, nominal and stress profiles, a Shapley error budget and synthetic 10/50/100-node network screens. The JSON report is written to `results/virtual_gate_benchmark/summary.json` and uploaded from CI.

The current nominal values are 99.7982% normalized-Choi process fidelity, 99.8386% computational average gate fidelity and 99.7188% leakage-adjusted average gate fidelity. This is an **illustrative virtual benchmark only**: its gate, rates, duration, noise parameters, frequencies and threshold are analyst-selected. It is useful as a reproducible model demonstration and code-path benchmark, but it must not be reported as measured or validated TRIFLECT performance. See [VIRTUAL_GATE_BENCHMARK.md](VIRTUAL_GATE_BENCHMARK.md).

## 14. Literature reference geometry import and fail-closed execution

`config/diamond_cavity_reference_geometry.json` and `config/diamond_sin_reference_geometry.json` are geometry-reference presets, not physical solver inputs. Both carry `model_authorized=false`, `solver_authorized=false` and `fabrication_authorized=false`. Use `--geometry-only` to inspect imported geometry without running a Meep simulation. The cavity preview preserves explicit hole arrays for six weak-mirror variants. The transfer preview preserves published taper dimensions but leaves coordinate placement and stack separation unresolved.

The physical cavity validator accepts either the legacy uniform-hole pitch representation or explicit per-hole centre/radius arrays. The physical transfer validator accepts the legacy single counter-taper profile or explicit per-section taper coordinates and widths. Both still require the normal reviewed status, material provenance, emitter/port geometry, review record, and numerical convergence. The transfer solver remains a homogeneous-background approximation and is not yet an exact model of the source paper's oxide-window PIC stack.

Automated preview, Meep geometry-construction, explicit stack-region, invalid-tip and fail-closed tests are in `tests/verify_reference_solver_geometry.py`. These tests construct geometry objects only; they do not run physical FDTD, and test-fixture dimensions must not be copied into device configurations.

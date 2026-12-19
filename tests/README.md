# Tests

Run the standard checks:

```bash
python tools/validate_project_inputs.py
python tools/audit_material_inputs.py --expect-template
python verify.py
python tests/check_design_gates.py
```

If PyMeep/MPB is installed, run the full-vector solver and result checks:

```bash
python simulations/mpb_sin_waveguide.py
python tests/verify_mpb_waveguide.py
python simulations/mpb_higher_order_survey.py
python tests/verify_mpb_higher_order.py
python simulations/analytic_slab_crosscheck.py
python tests/verify_analytic_slab_crosscheck.py
python tests/verify_device_cross_section_gate.py
```

GitHub Actions runs the scientific/configuration checks, original and hierarchical conceptual GDS tests, blocked-design-gate tests, and a separate full-vector MPB job on Python 3.12.

The MPB test validates output schema, consistency with the shared configuration and physically bounded effective-index/confinement values for the two lowest band branches. It does not certify the complete higher-order mode count. The solver model still uses the legacy assumed 300 nm x 120 nm rectangular cross-section, constant real indices and symmetric SiO2 cladding.

Passing software/solver tests does not validate a fabricated device, actual material dispersion/loss, process DRC/LVS, cavity-QED performance or quantum entanglement.

The per-band MPB survey is a single-mesh/single-domain screen. In the 619 nm legacy baseline, bands 1–4 had target roots; only 1–2 passed the current core-guided criteria, while bands 3–4 fell below the assumed SiO2 cladding light line. Bands 5–8 had no sampled sign change, which does not prove that no mode exists outside the finite range. Extra candidate branches are not accepted without their own convergence study.

The reviewed-device cross-section gate checks the input drawing checksum, review status, core top/bottom widths, height, top/bottom claddings, substrate, numerical buffers, n/k data provenance, wavelength and temperature. The template intentionally remains blank and is expected to be blocked. The device solver is syntax-checked in CI, but it is not run against a fabricated or guessed geometry.

MPB component energy fractions obtained after loading D = epsilon E are documented as displacement-field energy fractions, not raw E-field amplitudes. E and H arrays are exported separately for field inspection.

The analytic slab cross-check independently solves the symmetric 1-D TE0 dispersion equation for the configured vertical film and checks that the 2-D strip MPB effective indices lie between the cladding index and the 1-D slab effective index. It is a scalar plausibility bound, not a second full-vector solver or device validation.

The material audit checks intake completeness and status discipline. It does not decide whether a cited paper matches the actual film or cryogenic operating point.
## Next-stage transfer and protocol gates

Run `python tools/validate_next_stage_inputs.py --expect-template` and `python tests/verify_next_stage_input_gates.py` to verify that the diamond-to-SiN transfer and two-node spin-photon protocol input templates remain incomplete and unauthorized for simulation. These are template-integrity checks only; they do not calculate coupling, back-reflection, heralding probability or entanglement fidelity.


## Advanced simulation engines

Run the numeric algebra benchmarks and fail-closed checks:

```bash
python tests/verify_advanced_numeric_models.py
python tests/verify_3d_em_input_gates.py
python tests/verify_next_stage_input_gates.py
```

The tests use synthetic density matrices, elastic/piezoelectric coefficients and cavity-QED rates solely to check mathematical implementation. They are not TRIFLECT material measurements or predicted chip performance. The 3-D cavity and transfer solvers are compiled and their incomplete templates are checked in CI; no physical 3-D run is claimed until separate reviewed inputs are supplied.


## v8.6 gate fidelity, DBR and robustness checks

Run:

```bash
python tests/verify_remaining_upgrades.py
```

The suite checks synthetic identity/amplitude-damping gate channels, leakage adjustment, uncertainty ensembles, independent Monte Carlo distributions, complex-index planar DBR Fresnel/quarter-wave/absorption limits, and the fail-closed fabrication release gate. It also verifies that the default gate, robustness, DBR and fabrication input templates remain blocked.

All numeric test data are synthetic mathematical fixtures. They do not provide TRIFLECT gate fidelity, measured DBR material constants, process yield or foundry sign-off.


## v8.7 gate realism, network scaling and fabrication yield

Run:

```bash
python simulations/gate_realism_scaling.py --expect-blocked
python tests/verify_gate_realism_scaling.py
python tests/verify_remaining_upgrades.py
```

The synthetic suite checks T1/T2 channel composition, gate-time/coherence ratios, coherent control error, spectator crosstalk, leakage, Shapley error-budget closure, connected frequency graphs at 10/50/100 nodes and Monte Carlo propagation through synthetic fabrication sensitivities. The blank template must remain blocked. No synthetic fixture is a device measurement, foundry yield or scalability certification.


## v8.8 reproducible virtual gate-fidelity benchmark

Run:

```bash
python simulations/virtual_gate_benchmark.py
python tests/verify_virtual_gate_benchmark.py
```

The runner creates `results/virtual_gate_benchmark/summary.json`, including normalized-Choi process fidelity, average gate fidelity, leakage-adjusted fidelity, Shapley error budget, favourable/nominal/stress sensitivity and synthetic 10/50/100-node network screens. CI executes the runner and uploads this JSON report. All input values are explicitly illustrative, not device characterization.


The integrated virtual system regression check runs:

```bash
python simulations/integrated_virtual_system_model.py
python tests/verify_integrated_virtual_system_model.py
```

It checks imported MPB/legacy DBR results, the synthetic AlN-to-cavity phase-matching run, virtual local gate metrics, two-node PNR conditioning, end-to-end probability/rate arithmetic and the continued blocked status of missing physical solvers.

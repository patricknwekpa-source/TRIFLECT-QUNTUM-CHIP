# Simulations

## Configuration source of truth

All shared model inputs, waveguide dimensions/material assumptions, DBR pair sequence/thicknesses, wavelengths and v7/v8 sweep settings are loaded from `config/design_assumptions.json`. v7/v8 result summaries and run manifests record the configuration SHA-256.

A component-specific input file may add parameters that do not yet belong in the shared baseline, but a simulation must identify both the shared configuration and the component input file, including checksums.

## Runnable models

- `triflect_v7_simulations.py`: ideal planar DBR transfer matrix, scalar 1-D slab/EIM waveguide approximation and link-budget arithmetic audit.
- `triflect_v8_sensitivity_studies.py`: DBR oblique-incidence TE/TM response, seeded independent layer-thickness Monte Carlo, scalar 2-D transverse Helmholtz mesh and width sweeps.
- `mpb_sin_waveguide.py`: full-vector Maxwell eigenmode screen for the provisional legacy straight SiN cross-section using MPB via PyMeep. Resolves the two lowest vectorial branches and includes mesh/domain convergence.
- `mpb_higher_order_survey.py`: direct MPB frequency-versus-k scan for configured bands 1–8, with SciPy brentq refinement at the target frequency. A band with no sampled sign change is recorded; this is not proof that no mode exists outside the sampled interval. Higher-order candidates are not design-accepted until converged.
- `analytic_slab_crosscheck.py`: independent scalar 1-D symmetric-slab TE0 solution used as an upper-bound plausibility check for the 2-D strip MPB indices (n_eff=1.709974). This is not a second full-vector solver.
- `audit_material_inputs.py`: fail-closed audit for the material n/k intake CSV; it enforces traceable source and operating-point metadata.
- `mpb_sin_device_waveguide.py`: full-vector MPB solve using a reviewed device-specific cross-section, trapezoidal core, distinct top/bottom claddings, finite substrate buffer and sourced n/k metadata. It refuses the blank template and nonzero k for this lossless MPB workflow.
- `aln_actuator_first_order.py`: parameter-gated linear piezoelectric free-strain/displacement screen; it refuses to run with unknown inputs and is not a finite-element or optical-tuning simulation.

## Model boundaries

The baseline MPB script currently uses the explicitly tagged legacy 300 nm x 120 nm rectangular cross-section and assumed constant indices from the shared config. It models a symmetric homogeneous SiO2 background; it does not represent a real substrate, top-air cladding, sidewall angle, dispersion or absorption. The reviewed-device script is the separate entry point for a measured/dimensioned stack.

A full-vector solver does not make assumed material properties or geometry experimentally correct. The actual physical cross-section and sourced optical data must replace these assumptions before a device-specific design decision.

## Gated/planned models

- DBR with dispersive/absorptive complex n,k and actual measured coating stack.
- Diamond cavity resonance/Q/Purcell model after full 3-D nanobeam geometry and SnV placement are supplied.
- Diamond-to-SiN coupling model after taper/gap/alignment geometry is supplied.
- AlN tensor electromechanical/optical model after orientation, tensor data, electrodes and constraints are supplied.
- Conditional spin-state model after the spin-photon protocol and accepted herald patterns are specified.

See the [device cross-section input guide](../docs/DEVICE_CROSS_SECTION_INPUT_GUIDE.md) before supplying physical geometry. Unknowns remain blank.

See the [material sourcing guide](../docs/MATERIAL_PROPERTY_SOURCING.md) and [source bibliography](../docs/MATERIAL_REFERENCE_BIBLIOGRAPHY.md). Literature constants are not automatically device inputs.

Never report software tests or conceptual GDS as physical validation.

## Layer 2 motion-controlled virtual CZ benchmark

The architecture-specific virtual benchmark connects Layer 2 logical displacement through an interlayer transfer to Layer 1 spin-dependent SnV cavity reflection. It phase-matches a symmetric detuning pair to a CZ nonlocal phase, assumes ideal local Z feed-forward, and evaluates the heralded reflected channel plus visibility/loss/detuning sensitivity.

```bash
python simulations/layer2_virtual_gate_benchmark.py
python tests/verify_layer2_virtual_gate_benchmark.py
```

See [the full benchmark methodology](../docs/LAYER2_VIRTUAL_GATE_BENCHMARK.md) and the tracked [summary](../results/layer2_virtual_gate/summary.json). All inputs are synthetic; the result is not device performance. The physical controlled-reflection input template remains fail-closed.

## Integrated virtual system screen

Run the full virtual coupling from MPB/DBR baselines through AlN tuning, SnV reflection, bosonic two-photon interference and conditional two-node spin analysis:

```bash
python simulations/integrated_virtual_system_model.py
python tests/verify_integrated_virtual_system_model.py
```

The runner writes `results/integrated_virtual_system/summary.json`, `sensitivity.csv` and `sensitivity.svg`. See [the methodology and evidence boundaries](../docs/END_TO_END_VIRTUAL_SYSTEM_MODEL.md). The physical transfer, dispersive DBR, 3-D Purcell and calibrated device inputs remain explicitly gated.

# Simulations

## Configuration source of truth

All shared model inputs, waveguide dimensions/material assumptions, DBR pair sequence/thicknesses, wavelengths and v7/v8 sweep settings are loaded from `config/design_assumptions.json`. v7/v8 result summaries and run manifests record the configuration SHA-256.

A component-specific input file may add parameters that do not yet belong in the shared baseline, but a simulation must identify both the shared configuration and the component input file, including checksums.

## Runnable models

- `triflect_v7_simulations.py`: ideal planar DBR transfer matrix, scalar 1-D slab/EIM waveguide approximation and link-budget arithmetic audit.
- `triflect_v8_sensitivity_studies.py`: DBR oblique-incidence TE/TM response, seeded independent layer-thickness Monte Carlo, scalar 2-D transverse Helmholtz mesh and width sweeps.
- `mpb_sin_waveguide.py`: full-vector Maxwell eigenmode screen for the provisional legacy straight SiN cross-section using MPB via PyMeep. Resolves the two lowest vectorial branches and includes mesh/domain convergence.
- `mpb_higher_order_survey.py`: independent per-band `find_k` survey of configured bands 1–8 on the provisional baseline. A band with no root in the target-frequency k interval is recorded and skipped instead of aborting the survey. Higher-order candidates are not design-accepted until converged.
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

Never report software tests or conceptual GDS as physical validation.

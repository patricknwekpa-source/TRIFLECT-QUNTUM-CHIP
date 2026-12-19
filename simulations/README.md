# Simulations

## Current runnable models

- `triflect_v7_simulations.py`: ideal planar DBR transfer matrix, scalar 1-D slab/EIM waveguide estimate and link-budget arithmetic audit.
- `triflect_v8_sensitivity_studies.py`: DBR oblique-incidence TE/TM response, seeded independent layer-thickness Monte Carlo, scalar 2-D transverse Helmholtz waveguide mesh convergence and width sweep.
- `aln_actuator_first_order.py`: parameter-gated linear piezoelectric strain/displacement screening; it refuses to run with unknown inputs.

## Planned/gated models

- Full-vector SiN mode analysis requires the actual stack, dispersive material tensors and a compatible FDE/MPB solver.
- Diamond cavity resonance, Q and Purcell modelling requires complete 3-D nanobeam geometry, SnV location/dipole and solver boundary configuration.
- Diamond-to-SiN coupling needs a dimensioned taper, gap, alignment and materials.
- AlN finite-element analysis needs crystal orientation, material tensors, electrode/film geometry and cryogenic conditions.
- The conditional spin-state model must wait for a fully defined spin-photon protocol.

Never report software tests or a schematic GDS as physical validation.

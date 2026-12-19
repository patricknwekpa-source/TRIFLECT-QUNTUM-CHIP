# Simulations

## Current scripts

- `triflect_v7_simulations.py`: ideal planar DBR transfer matrix, scalar 1-D slab/EIM waveguide estimate, and link-budget arithmetic audit.
- `triflect_v8_sensitivity_studies.py`: DBR oblique-incidence TE/TM response, seeded independent layer-thickness Monte Carlo, scalar 2-D transverse Helmholtz waveguide mesh convergence and width sweep.

Run them from the repository root:

```bash
python simulations/triflect_v7_simulations.py
python simulations/triflect_v8_sensitivity_studies.py --mc-samples 2000
python verify.py
```

## Model boundaries

The v8 solver is still scalar, isotropic and uses constant real refractive indices. It does not implement full-vector anisotropic Maxwell, dispersive/absorptive coatings, a 3-D SnV nanobeam cavity, Purcell-factor extraction, diamond-to-SiN interface coupling, AlN piezoelectric dynamics, cavity-QED input-output, or a two-node quantum protocol.

The v8 thickness Monte Carlo uses analyst-selected error sigmas. Replace those scenarios with measured process statistics before using the outputs as fabrication tolerance.

Software reproducibility checks do not validate a physical device.
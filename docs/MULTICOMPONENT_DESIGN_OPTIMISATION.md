# TRIFLECT multi-component design optimisation

**Status: framework implemented; no reviewed complete subsystem sweep dataset is available.**

Entry point: `simulations/multicomponent_design_optimisation.py`  
Template: `config/multicomponent_optimisation_template.json`

## What the optimiser does

The tool takes a CSV sweep table containing:
- multiple design variables (for example waveguide width, cavity period and diamond-to-SiN gap);
- two or more subsystem performance metrics (for example DBR reflectance, transfer efficiency, cavity loss, actuator power and Bell-state infidelity);
- a non-empty source ID for every candidate.

It verifies the source-file SHA-256, units/bounds metadata and provenance classification. It fits a quadratic response surface for each metric using linear, squared and pairwise interaction terms. Leave-one-out cross-validation is used to reject poorly supported surrogate models. The optimiser then uses bounded differential evolution to maximise a weighted multi-component score, penalised by the leave-one-out model error. It also reports the Pareto front of the observed sweep candidates.

## Run

```bash
python simulations/multicomponent_design_optimisation.py --config config/multicomponent_optimisation_reviewed.json
```

The blank template is blocked. The optimiser does not execute Meep, MPB or the quantum model for every trial point. It produces a candidate from a validated surrogate fit and must be followed by direct subsystem solver re-evaluation and uncertainty/convergence checks.

## Scientific limitations

- A low-dimensional quadratic surface can miss resonances, discontinuities and narrow optima.
- Leave-one-out R²/RMSE are data-support diagnostics, not guaranteed uncertainty intervals.
- The candidate is constrained to declared bounds; the optimiser does not extrapolate outside the supplied sweep.
- Solver and measured datasets must not be conflated. Scenario sweeps remain labelled as scenarios.
- A whole-chip candidate is only as credible as the input sweep coverage, model completeness, uncertainty and correlation treatment.

No best-design result is asserted until a traceable dataset spanning all relevant components and a reviewed objective/constraint policy are supplied.

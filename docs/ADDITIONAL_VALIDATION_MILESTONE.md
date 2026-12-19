# Additional recommended milestone: cross-stack cryogenic validation

**Status:** proposed roadmap addition; not completed.

## Objective

Validate that the coupled SnV, diamond cavity, diamond-to-SiN interface and AlN actuator assumptions are mutually consistent at the intended operating point. Individual models can each pass unit tests while still disagreeing because they use different temperatures, coordinate frames, material revisions or boundary conditions.

## Required inputs

- One frozen device/sample identity and geometry revision shared across workstreams.
- A common operating-point definition: temperature, magnetic field, optical band, drive conditions and packaging/boundary conditions.
- Cross-referenced material-property records with units, coordinate frames, uncertainty and sample applicability.
- Measured reference observables where available: resonance frequencies, linewidth/Q, transfer efficiency, actuator displacement or optical shift, and SnV optical/coherence observables.
- A declared uncertainty and parameter-correlation model.

## Work

1. Establish a single coordinate and units convention and document every transformation.
2. Build a parameter-dependency map so shared quantities (temperature, dimensions, refractive indices, alignment) are not independently re-entered with inconsistent values.
3. Propagate input uncertainty and relevant correlations through each model and the coupled summary.
4. Compare model predictions with independent measurements at matched conditions.
5. Perform sensitivity analysis to identify which measured parameters most strongly limit predicted system performance.
6. Record model discrepancy separately from measurement uncertainty; do not tune parameters to a validation dataset and then call that same dataset independent validation.

## Exit criteria

- All input records have provenance and review status.
- Cross-workstream parameters agree in units, coordinate frame, sample identity and operating point.
- Numerical convergence and uncertainty checks are recorded.
- At least one independent comparison is documented for each model that has a corresponding measurable observable.
- Discrepancies are explained, bounded or explicitly left open.
- A reviewer signs the evidence register with a pass, blocked or failed disposition.

## Why this milestone matters

It prevents a collection of individually plausible simulations from being mistaken for a validated end-to-end device model. It also creates a defensible bridge from measured device inputs to system-level performance estimates.

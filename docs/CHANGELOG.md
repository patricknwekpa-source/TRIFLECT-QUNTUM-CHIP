# Change log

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
# Change log

## Repository-audit hardening — 2026-12-19

- Added a repository-wide audit and an input/configuration structure validator.
- Added a hierarchical conceptual GDS map for all proposed functional blocks.
- Added read-back checks for hierarchy, layer IDs and the explicit not-for-fabrication manifest.
- Added gated parametric SiN test-layout and diamond nanobeam geometry generators.
- Added process, cavity and AlN parameter templates; incomplete inputs are expected to remain blocked.
- Expanded CI to check input templates, both conceptual GDS outputs and the design gates.
- Explicitly deferred Meep/MPB installation until the Python 3.12 Codespaces image has a reproducible native build.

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
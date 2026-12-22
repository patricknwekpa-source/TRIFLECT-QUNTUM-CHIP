# 03 — SnV diamond nanobeam cavity

**Status:** a nominal, literature-informed cavity geometry and 3-D FDTD solver now exist; no TRIFLECT sample-specific cavity measurement is present.

## Current engineering state

The repository now contains:
- a literature-informed nominal 619 nm nanobeam reference with explicit hole centres/radii, output taper, anchor assumptions and emitter candidate coordinates;
- a 3-D Meep cavity solver and input-validation path;
- a dimensioned 2-D research GDS preview generated from the canonical nominal cavity configuration;
- geometry, support-stack, material-provenance and solver-boundary checks.

The current source geometry is not an as-built device drawing. In particular, the anchor and support surrogate are engineering assumptions, the full wafer/substrate stack is absent, the optical constants are not measured on a TRIFLECT sample at the operating temperature, and the geometry-review gate remains false.

## Evidence boundary

The existence of a 3-D solver does not mean a physical cavity run has been validated. The 2-D GDS is a component geometry preview with logical placeholder layers—not a full 3-D device stack, foundry layer map, process DRC or mask release. No measured TRIFLECT resonance, Q, mode volume, Purcell factor or spin-dependent cavity response is asserted.

See:
- [Nominal integration design v0.2](../docs/NOMINAL_INTEGRATION_DESIGN_V0_2.md)
- [Dimensioned component layout v0.1](../docs/DIMENSIONED_COMPONENT_LAYOUT_V0_1.md)
- [Single-node mechanism validation](../docs/SINGLE_NODE_DISTINCTIVE_MECHANISM_VALIDATION.md)
- [Physical input closeout](../docs/PHYSICAL_INPUT_CLOSEOUT.md)

## Next work

Obtain independently reviewed as-built hole/cavity metrology, membrane/support/substrate geometry, emitter position/orientation and wavelength-/temperature-specific complex optical constants. Run the solver with documented mesh/PML/domain convergence, then compare the model against calibrated cavity spectroscopy and independent review. Keep fabrication release blocked until a real process, layer map, DRC deck and sign-off evidence are available.

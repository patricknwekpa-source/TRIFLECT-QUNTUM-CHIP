# 01 — SiN waveguide mode profile

## Current solver status

TRIFLECT now contains both scalar screening studies and a fully vectorial MPB waveguide solver path:

- The v7/v8 scalar EIM and transverse Helmholtz studies remain historical screening results.
- A six-case MPB mode study was recorded for the nominal 120 nm high × 300 nm wide SiN core at 619 nm, with 40/60/80 pixels per micrometre and two transverse supercells.
- A higher-order MPB band survey is available to probe additional guided branches.

The stored results remain tied to the legacy idealised 300 × 120 nm cross-section and assumed lossless real refractive indices. They are not evidence that this is the selected TRIFLECT process cross-section.

## Interpretation boundary

Full-vector Maxwell modelling improves the field solution but does not validate the physical stack. The existing studies do not establish the actual substrate/cladding geometry, cryogenic complex material constants, sidewall profile, propagation loss, bend loss, taper/coupler performance or fabrication tolerance.

The 300 × 120 nm straight-guide proposal must remain separate from the 100 nm-high diamond-to-SiN transfer taper until a dimensioned, reviewed interface definition connects them.

## Next work

Use process-supplied cross-sections and traceable wavelength/temperature-specific optical constants, then repeat mode-count, polarisation, mesh and domain convergence studies. Add bends, tapers and access/transition structures only after the straight cross-section is reviewed. Do not call the proposal fabrication-qualified or verified single-mode on the basis of the legacy studies.

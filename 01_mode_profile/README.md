# 01 — SiN waveguide mode profile

## Current v7/v8 calculations

The repository contains two scalar approximations at 619 nm for a nominal 120 nm high by 300 nm wide Si3N4 core in SiO2:

- 1-D slab + effective-index approximation (EIM): lateral n_eff about 1.6109.
- Scalar 2-D transverse Helmholtz eigenproblem: n_eff about 1.5964 at 10 nm grid spacing and about 1.5983 at 20 nm.

The v8 scalar 2-D width sweep finds one bound mode at 300 nm width and a second scalar bound mode at 460/500 nm. These are screening values only.

## Limitations

Neither calculation is a full-vector 2-D/3-D Maxwell eigenmode result. They do not certify polarisation families, sidewall-angle effects, bend loss, propagation loss, coupling, anisotropy, material dispersion, absorption, roughness or piezo-optic perturbations. The mesh sweep shows the scalar result changes with grid spacing.

## Next work

Use the actual process cross-section, dispersive complex optical constants, substrate and cladding stack, sidewall angle and both relevant polarisations in a full-vector eigenmode solver. Report mode profiles, effective/group indices, confinement, mode count, bend loss and mesh/domain convergence. Do not call the 300 nm width fabrication-qualified or verified single-mode until this is done.
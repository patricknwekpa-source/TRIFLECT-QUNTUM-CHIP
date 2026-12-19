# 01 - SiN waveguide mode profile

## Current implementation

The v7 reproducible calculation uses a scalar TE finite-difference slab model followed by an effective-index approximation (EIM). For the stated 619 nm wavelength, 120 nm Si3N4 film, 300 nm nominal width and constant refractive-index inputs, it estimates a lateral effective index of about 1.6109 and one lateral bound mode within the scalar approximation.

## Limitations

This is not a full-vector 2-D or 3-D Maxwell eigenmode result. It does not certify polarisation families, sidewall-angle effects, bend loss, propagation loss, coupler behaviour, anisotropy, material dispersion or piezo-optic perturbations.

## Next work

Use the actual process cross-section, dispersive optical constants, substrate and cladding stack, sidewall angle and both relevant polarisations in a full-vector eigenmode solver. Report mode profiles, confinement, mode count, bend loss and parameter sensitivity. Do not call the 300 nm width fabrication-qualified.
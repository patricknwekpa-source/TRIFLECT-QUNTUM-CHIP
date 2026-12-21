# TRIFLECT full-stack 3-D electromagnetic modelling readiness

**Status: 3-D solver infrastructure exists; a device-specific full-stack FDTD result is still blocked.**

The repository already contains Meep-based 3-D infrastructure for the diamond nanobeam cavity and diamond-to-SiN transfer structure. The transfer solver supports finite explicit dielectric regions and provenance-linked Lorentz-dispersive material fits. The cavity solver supports finite support/stack solids and tapered beam segments. Geometry-only previews and input gates are separate from physical FDTD execution.

## What is implemented

- 3-D Meep geometry and field-solver entry points for the cavity and transfer structures.
- Explicit finite stack-region inputs for the transfer model and additional finite solids for the cavity model.
- Port eigenmode decomposition for transfer S-parameters, with a straight-diamond reference configuration.
- Optional Meep Lorentz susceptibility models with source dataset, fit method, temperature and wavelength validity checks.
- Geometry-only reference ingestion and tests that do not claim physical field results.

## What is not yet established

A complete as-built device stack has not been entered. In particular, the current nominal model does not establish the sample-specific substrate/handle, buried oxide, oxide window, bonding or residue layer, diamond-to-SiN vertical gap and lateral offset, cladding, interface roughness, or calibrated port planes. The nominal support pedestal is a surrogate rather than a full wafer reconstruction.

The current transfer dispersion interface is isotropic. Spatially varying/graded media, arbitrary etched-window profiles and interface roughness are not fully represented. The cavity mode-volume/Purcell calculation remains restricted to the documented nondispersive approximation.

## Requirements before a physical run

1. Attach the actual sample's reviewed SEM/AFM/FIB geometry and stack/interface cross-section.
2. Supply same-process optical constants over the complete wavelength sweep and the operating temperature, including uncertainty and fit residuals.
3. Register SnV position/orientation, cavity geometry, port modes and port planes to one device coordinate system.
4. Define the simulation domain, symmetry, PML separation, mesh and time-window convergence plan.
5. Validate straight-reference power normalisation and energy balance; report S11/S21 and residual power consistently.
6. Compare model outputs to independent cavity/transfer measurements and preserve raw evidence, configuration hashes and uncertainty.

The repository's existing input gates must remain closed until those requirements are met. A synthetic or literature-reference geometry preview is not a physical device simulation, and this document does not authorise fabrication.

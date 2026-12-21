# TRIFLECT v0.4 — Robustness, data and design optimisation

**Engineering software milestone; no new physical measurements are asserted.**

This milestone strengthens the existing analysis foundation. It deliberately separates validated software behaviour, scenario calculations and missing sample-specific evidence.

## Upgrade coverage

| Requested area | v0.4 software contribution | Current evidence boundary |
|---|---|---|
| Uncertainty propagation | Existing system Monte Carlo now supports a Gaussian copula for correlated success-factor distributions. | Correlation/distribution inputs are still user-supplied; no process covariance is inferred. Gate-fidelity factors remain separate from event-success probabilities. |
| Fabrication tolerances | New dimensional Monte Carlo screen supports normal, uniform and constant distributions, optional correlation, dimensional acceptance windows and joint geometric conformance. Existing DBR layer-error Monte Carlo and 2-D waveguide sweeps remain available. | Geometric conformance is not manufacturing yield. Optical/quantum impact still requires the relevant physical models and real tolerance data. |
| Full-stack 3-D EM | Existing Meep solvers support finite dielectric regions, finite support solids, taper geometry and optional provenance-linked Lorentz dispersion. The readiness document consolidates the missing inputs and convergence gates. | Full as-built wafer/interface geometry and same-process material spectra remain missing; no new physical FDTD result is claimed. |
| AlN electromechanics | New reduced-order Euler-Bernoulli beam FEM estimates cantilever static deflection and first bending frequency from a reviewed effective piezo-curvature coefficient. | This is a 1-D reduced-order mechanical model, not a 3-D coupled-field AlN FEM. Coefficients must come from reviewed stack modelling or calibration. |
| Quantum-protocol validation | New independent permanent-based reference checks the production two-photon Fock-space lift over random unitary matrices. Existing HOM, isometry, CPTP and density-matrix checks remain. | It validates mathematical transformations, not a frozen physical protocol or experimental entanglement. |
| Experimental-data pipeline | New CSV intake validator checks dataset metadata, sample/package association, explicit units, numeric columns, nonnegative uncertainty columns and raw-file SHA-256. | It does not assess scientific validity or automatically change any physical package from NOT_MEASURED to MEASURED. |
| Automated design optimisation | New bounded DBR screening optimiser searches two layer-family thickness scales and linear pair chirps over a wavelength/angle/TE-TM grid, then performs a thickness-error ensemble. | Uses real, wavelength-independent refractive indices. Results are screening candidates, not a coating recipe or device prediction. |

## Reproducible entry points

\`\`\`bash
# Correlated end-to-end uncertainty (requires a reviewed config)
python simulations/system_robustness.py --config config/system_robustness_reviewed.json

# Geometric tolerance/conformance (requires reviewed process distributions)
python simulations/fabrication_tolerance.py --config config/fabrication_tolerance_reviewed.json

# Reduced AlN cantilever FEM (requires reviewed beam and effective-curvature inputs)
python simulations/aln_cantilever_reduced_fem.py --config config/aln_cantilever_reviewed.json

# Robust DBR design screening (requires reviewed optical inputs)
python simulations/dbr_robust_optimization.py --config config/dbr_optimization_reviewed.json

# Validate an experimental CSV manifest without modifying the raw data
python tools/validate_experimental_dataset.py --manifest data/experimental_datasets/your_manifest.json
\`\`\`

The accompanying \`*_template.json\` files are intentionally incomplete and fail closed. Synthetic test fixtures verify code paths only; do not copy synthetic values into a physical model.

## Next evidence needed

The physical-characterisation plan remains authoritative for the seven measurement packages: cryogenic SnV spectroscopy; SEM/AFM/FIB morphology; stack/interface cross-section; optical constants; DBR witness coupon; optical-port calibration; and AlN actuator characterisation.

A device-specific performance claim requires reviewed sample data, model-input provenance, numerical convergence, independent subsystem validation and uncertainty propagation. Software tests passing does not establish those physical conditions.

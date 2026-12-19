# Tests

Run the standard checks:

```bash
python tools/validate_project_inputs.py
python verify.py
python tests/check_design_gates.py
```

If PyMeep/MPB is installed, run the full-vector solver and result checks:

```bash
python simulations/mpb_sin_waveguide.py
python tests/verify_mpb_waveguide.py
```

GitHub Actions runs the scientific/configuration checks, original and hierarchical conceptual GDS tests, blocked-design-gate tests, and a separate full-vector MPB job on Python 3.12.

The MPB test validates output schema, consistency with the shared configuration and physically bounded effective-index/confinement values for the two lowest band branches. It does not certify the complete higher-order mode count. The solver model still uses the legacy assumed 300 nm x 120 nm rectangular cross-section, constant real indices and symmetric SiO2 cladding.

Passing software/solver tests does not validate a fabricated device, actual material dispersion/loss, process DRC/LVS, cavity-QED performance or quantum entanglement.

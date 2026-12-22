# 02 — SiO2/Ta2O5 DBR mirror

## Current model status

The repository contains several levels of DBR analysis:

- A historical normal-incidence, lossless quarter-wave transfer-matrix screen for 12 SiO2/Ta2O5 pairs at 619 nm.
- Angle- and polarisation-dependent screening, including a seeded layer-thickness-error Monte Carlo.
- A dispersive/absorptive transfer-matrix implementation and robust layer-thickness optimisation infrastructure that can accept traceable complex optical constants.

The historical 99.9702% normal-incidence and angle/polarisation values belong to the ideal constant-index model. They are not measurements or a prediction for a TRIFLECT coating lot.

## Limitations

The engineering input is still missing actual deposited layer thicknesses, same-run witness-coupon spectra, traceable cryogenic complex n,k data, substrate/interface details, roughness, stress and the real incidence-angle/polarisation distribution. Robust optimisation is only meaningful when its objective and material/uncertainty inputs are grounded in the intended coating process.

## Next work

Populate the dispersive DBR input from a selected coating process and reviewed witness-coupon/metrology data. Compare modelled reflection spectra against calibrated measurements and propagate layer-thickness and optical-constant uncertainty. Keep legacy quarter-wave arithmetic clearly labelled as a reference calculation.

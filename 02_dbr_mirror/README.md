# 02 — SiO2/Ta2O5 DBR mirror

## Current calculations

A normal-incidence, lossless, planar transfer-matrix model evaluates 12 alternating quarter-wave SiO2/Ta2O5 pairs at a 619 nm design wavelength. The assumed incident medium is diamond (n = 2.41), the exit medium is silica (n = 1.457), and the first layer adjacent to diamond is SiO2.

The normal-incidence calculation gives about 99.9702% reflectance at 619 nm. The v8 sensitivity study adds TE/TM response for internal incidence angles from 0 to 30 degrees and a seeded independent-layer thickness-error Monte Carlo.

At 20 degrees internal incidence, the ideal fixed-wavelength model gives about 99.87% TE reflectance and 24.34% TM reflectance. This is a warning about angle/polarisation sensitivity at the fixed 619 nm wavelength, not a final coating prediction.

## Limitations

The model uses constant real indices. It omits dispersion, absorption, roughness, interfacial layers, real substrate details, coating stress, measured angle distribution and coupling to the diamond nanobeam cavity. The Monte Carlo sigma values (0.5, 1 and 2 nm) are analyst-selected scenarios, not deposition-process capability.

## Next work

Use traceable dispersive n and k values for the actual SiO2/Ta2O5 deposition processes, the exact substrate and layer sequence, incidence-angle distribution, polarisation and measured layer-thickness statistics. Compare the predicted spectrum with a measured witness sample.
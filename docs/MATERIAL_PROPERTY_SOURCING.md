# Material-property sourcing and intake guide

## Purpose

This guide separates published reference data from optical constants measured on the actual device materials. The current shared model values are analyst assumptions, not selected or measured process materials.

## References identified for the 619 nm project

The accompanying `config/material_reference_sources.csv` records useful sources and their applicability limits.

### SiO2

- **Malitson (1965), fused silica:** the published Sellmeier equation covers 0.21–3.71 µm at 20 °C. Evaluating that equation at 619 nm gives n = 1.4574300243. The source does not establish the optical index of the actual deposited cladding or its 2–4 K value. DOI: 10.1364/JOSA.55.001205.
- **Waxler and Cleek (1971):** report visible fused-silica indices from 404.7 to 667.8 nm between −200 and +20 °C. The lowest temperature is approximately 73 K, so these measurements still do not reach the 2–4 K range.
- **NASA CHARMS / Leviton and Frey:** report temperature-dependent absolute indices for Corning 7980 fused silica from 30 to 310 K, 0.4–2.6 µm, with approximately 1×10⁻⁵ absolute index uncertainty. This provides cryogenic-adjacent data but not 2–4 K values or the actual project glass.

### Si3N4 / SiN

- **Beliaev et al. (2022):** compares reactive RF-sputtered, LPCVD and PECVD SiN films and makes process-dependent optical datasets available. This supports the need to identify the exact deposition route rather than assume a universal n.
- **Kluska et al. (2022):** measures n and k for non-stoichiometric hydrogenated PECVD SiNx:H layers with different nitrogen content and examines thermo-optic behaviour up to elevated temperatures. These are not automatically equivalent to stoichiometric LPCVD photonic Si3N4 and do not establish 2–4 K properties.
- **Bonneville et al. (2021):** reports ECR-PECVD SiN film indices ranging approximately from 1.8 to 2.1 at 638 nm, depending on film. This is near the target wavelength but still process-specific and not the user's film.

## Material-input rule

1. Identify the exact process and sample: LPCVD, PECVD, ECR-PECVD, sputtering, fused silica grade, thermal oxide, etc.
2. Prefer ellipsometry or transmission/reflection measurements on a witness coupon produced in the same run as the device.
3. Record n and k together versus wavelength, with measurement temperature and uncertainty.
4. For a cryogenic device, record whether data are measured at 2–4 K, interpolated from a supported range, or extrapolated. Do not silently extrapolate room-temperature n to cryogenic operation.
5. Keep literature datasets in the reference register. Do not copy them into `device_cross_section_reviewed.json` unless their film process, material identity, wavelength and temperature are justified as applicable.
6. MPB in this repository accepts real, lossless indices only. If measured k is nonzero or anisotropy is material, retain that evidence and plan an appropriate loss-aware solver instead of deleting k.

## Material template

Use `config/material_properties_template.csv` to record the values. A row with numerical n/k values must also include wavelength, temperature, film process/orientation, uncertainty, and source. `UNKNOWN` rows remain blank for numeric inputs.

The actual-device validator checks the JSON material records embedded in a reviewed cross-section. The CSV material audit is a separate intake/provenance check; passing it does not prove the source matches the device sample.

## Outstanding material data

The search identified useful room-temperature, above-cryogenic, and deposition-dependent references. It did **not** identify a verified n,k dataset for the actual TRIFLECT SiN film and cladding/substrate at 619 nm and 2–4 K. That remains an input gap.
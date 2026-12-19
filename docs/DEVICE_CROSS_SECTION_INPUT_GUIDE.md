# Device-specific SiN cross-section input

## Why this file exists

The current full-vector MPB result uses a legacy assumed 300 nm × 120 nm rectangular Si3N4 core in symmetric SiO2. It is a software/model baseline, not the actual TRIFLECT device cross-section.

`config/device_cross_section_template.json` is a deliberately blank input contract. It must be copied to a new reviewed file; do not fill the template with guessed dimensions. The device solver refuses to run unless the new file is marked `REVIEWED_PHYSICAL_INPUT`, references a checksummed drawing, has a review record, and contains sourced optical constants at the shared operating wavelength and temperature.

## Required physical information

The file describes the x-propagating guide in a y-z cross-section.

| Input | What to enter | Units / convention |
|---|---|---|
| Core top width | Width at the top SiN surface | nm |
| Core bottom width | Width at the bottom SiN surface | nm |
| Core height | Vertical SiN thickness | nm |
| Bottom cladding thickness | Actual material thickness between core and substrate | nm; enter 0 only when absent |
| Top cladding material | Actual material directly above and surrounding the core | Material key in the file |
| Bottom cladding material | Actual layer between core and substrate | Material key in the file |
| Substrate material | Actual substrate beneath the bottom cladding | Material key in the file |
| Lateral/top/substrate buffers | Numerical domain padding for the eigenmode calculation | nm; these are simulation padding, not fabricated device dimensions |
| Material n and k | Real and imaginary refractive index at the operating point | Dimensionless; sourced at the exact wavelength and temperature |
| Uncertainty and source | Index uncertainty and DOI/URL/measurement dataset ID | Traceable metadata |
| Drawing identity | Drawing ID, revision and SHA-256 of the source drawing | Provenance |
| Review record | Review role and ISO date | Human review record |

The sidewall angle is derived from the supplied top/bottom widths and height. Material entries are not copied from papers automatically.

## Loss and material model boundary

The MPB workflow uses real, nondispersive, lossless indices. This validator rejects nonzero `k_imag` so absorption is not silently discarded. If the actual material has non-negligible extinction or anisotropy, this MPB run is not the appropriate final loss model; use a solver configured for the relevant dispersive/anisotropic physics and document the approximation separately.

The substrate is represented as a finite computational buffer ending at a periodic cell boundary. The solver checks buffer-size sensitivity, but it does not compute open-boundary substrate-radiation loss. If the effective index lies below the substrate light line, the result flags a possible substrate radiation channel rather than claiming a bound, low-loss mode.

## How to supply the reviewed cross-section

1. Keep `device_cross_section_template.json` unchanged.
2. Copy it to `config/device_cross_section_reviewed.json`.
3. Enter dimensions from the dimensioned drawing and optical constants from traceable material data at the operating point.
4. Set the status and review fields only after the drawing and data have been checked.
5. Validate the new file:

```bash
python tools/validate_device_cross_section.py --config config/device_cross_section_reviewed.json
```

6. Run the device-specific full-vector solver:

```bash
python simulations/mpb_sin_device_waveguide.py --device-config config/device_cross_section_reviewed.json
```

The default template is expected to fail normal validation. That is intentional. CI checks this fail-closed behaviour with `--expect-blocked`.

## Outputs

A successful reviewed-device run writes `device_waveguide_band_scan.csv`, `device_waveguide_summary.json`, `run_manifest.json`, and E/H field exports under `results/mpb_device_waveguide/`. The manifest records hashes of both the shared design assumptions and reviewed device cross-section.

A successful input check or solver run does not constitute process DRC/LVS, optical-loss validation, independent scientific review or fabrication readiness.
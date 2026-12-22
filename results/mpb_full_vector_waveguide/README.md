# Historical MPB full-vector SiN waveguide baseline (stored reference snapshot)

**Workflow:** [GitHub Actions run 50496544482](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/50496544482)  
**Snapshot status:** committed historical reference output; newer CI runs regenerate the full-vector and higher-order study as workflow artifacts.  
**Commit:** `a28c457a576671a5dbd4071843c760d41bbf7772`  
**Input configuration SHA-256:** `ad54fe40af674d6024c157545043fb1cc52b8f91882077643f8008a69f0c0f97`  
**Status:** successful full-vector solver run; provisional legacy geometry only.

## Configured cross-section

A rectangular Si3N4 core, 300 nm wide by 120 nm high, with assumed n = 2.04, surrounded by homogeneous symmetric SiO2 with assumed n = 1.457. Target wavelength is 619 nm. These are legacy v6 assumptions marked `LEGACY_V6_ASSUMED_NOT_MEASURED`, not confirmed dimensions or measured optical constants for a TRIFLECT device.

## Highest-resolution, largest-supercell result

| Branch | Dominant displacement-field energy component | Effective index | Group-index estimate | Core electric-energy fraction (MPB D-field energy integration) |
|---|---|---:|---:|---:|
| 1 | Ey (quasi-TE-like) | 1.562735 | 1.919025 | 52.89% |
| 2 | Ez (quasi-TM-like) | 1.506490 | 1.736350 | 25.76% |

Both branches satisfy the configured cladding light-line classification in this model. Only the two lowest MPB branches were requested; this is not an exhaustive higher-order mode count.

## Numerical convergence

The solve used 40, 60 and 80 pixels/µm, across 2.4 × 1.8 µm and 3.2 × 2.4 µm transverse supercells.

- Fundamental-branch relative change between the last two mesh settings on the largest supercell: 0.01057%.
- Relative change between the smallest and largest domain at the highest resolution: 0.000446%.
- Both are below the configured 0.5% numerical tolerance.

This stored snapshot is numerical convergence for the assumed ideal model only; it is not necessarily the latest solver run. The workflow artifact linked above is the exact output for this historical snapshot. It does not establish that the assumed dimensions or refractive indices describe the eventual device.

## Files

- `mpb_waveguide_summary.json`: full configuration, method, per-run results and limitations.
- `mpb_waveguide_modes.csv`: mode metrics for all six mesh/supercell runs.
- `run_manifest.json`: commit, CI run, configuration hash and runtime provenance.

The field NPZ and vector-field plots are retained in the [workflow artifact](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/50496544482/artifacts/17312777759).

## Model limitations

MPB is fully vectorial, but this run uses constant real isotropic indices. It does not model material dispersion/absorption, substrate asymmetry, top-air cladding, finite undercladding, sidewall angle, roughness, bends, tapers, coupling or propagation loss. It is not a fabricated-device model, a process sign-off or independent experimental validation.

The next run must use the dimensioned physical cross-section and traceable n,k data supplied for the intended process/temperature.

**Field-component convention correction:** the component energy fractions are computed by loading the electric displacement field D = epsilon E before calling MPB's `compute_field_energy()`. The labels in the summary and CSV have been updated accordingly. The D_y/D_z dominant component labels are useful quasi-polarisation proxies for this isotropic model; they are not claimed as pure TE/TM modes.
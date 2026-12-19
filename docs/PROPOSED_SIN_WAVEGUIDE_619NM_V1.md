# TRIFLECT 619 nm SiN waveguide — Proposed Design v1

**Status: engineering proposal only; not measured, fabricated, or released.**

## Selected starting geometry

| Parameter | Proposed value |
|---|---:|
| Core | Si3N4 |
| Cross-section | Rectangular |
| Core width | 300 nm |
| Core height | 120 nm |
| Top width / bottom width | 300 nm / 300 nm |
| Sidewall angle | 90° from horizontal (vertical walls) |
| Top and bottom cladding model | SiO2 |
| Design wavelength | 619 nm |
| Core refractive index used in screening | 2.04 (assumed) |
| Cladding refractive index used in screening | 1.457 (assumed) |
| Extinction coefficient | 0 (lossless numerical assumption only) |

The 300 nm × 120 nm geometry is selected because it is already the exact geometry exercised by the repository's full-vector MPB workflow. It is a reproducible candidate, not a claim that these are the dimensions of a physical TRIFLECT chip. The machine-readable record is config/proposed_sin_waveguide_619nm_v1.json.

## What has been checked

The completed GitHub Actions run [50508095050](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/50508095050) passed the repository's scientific-model, conceptual-GDS, and full-vector-waveguide jobs.

For this cross-section, the higher-order survey reported:

- Band 1: effective index 1.5627349633 — core-guided candidate.
- Band 2: effective index 1.5064899071 — core-guided candidate.
- Bands 3 and 4: effective indices 1.4549652909 and 1.4543489217, below the assumed SiO2 light line of 1.457.
- Bands 5–8: no root bracket was found in the sampled k range. This is not proof that no further modes exist.

The separate scalar symmetric-slab cross-check also passed its repository test. It is a plausibility check, not an independent full-vector validation.

## Interpretation and limits

This is a **simulation-screened starting geometry**, not a fully validated physical design. The numerical model assumes an infinitely straight guide, a symmetric homogeneous SiO2 background, and real, lossless, wavelength-independent refractive indices. The assumed indices are not traceable measurements for the actual film stack at 619 nm and 2–4 K.

The current survey used one mesh/domain for higher-order screening, so mode count and effective indices still require convergence studies. The model does not yet establish the effects of a finite substrate, finite cladding thickness, absorption, anisotropy, roughness, fabrication bias, or sidewall variation. The two core-guided candidates also mean this result must not be described as single-mode operation.

## What is needed for a defensible device release

1. Confirm or replace the proposed dimensions against a reviewed fabrication drawing.
2. Identify the actual substrate and top/bottom cladding materials and thicknesses.
3. Supply traceable n and k data for the actual SiN film, cladding and substrate at the operating wavelength and temperature.
4. Run mesh and domain convergence and classify all relevant modes.
5. Use an appropriate solver for substrate radiation, absorption and anisotropy where applicable.
6. Complete process-specific fabrication design-rule review.

Until those gates are met, keep this file labelled as a proposal and do not promote it into the reviewed physical-input template.

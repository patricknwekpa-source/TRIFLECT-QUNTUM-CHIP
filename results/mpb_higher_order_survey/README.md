# Higher-order SiN band screen — provisional baseline

**CI run:** [50503668427](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/50503668427)  
**Branch commit tested:** `3044fb3b363a41fbe315b09943234242211ef460`  
**Configuration SHA-256:** `2f0822b0322d05466d5a0efed0ab5e62e3b77ba3742eb2b47b314b1da00e581c`  
**Target wavelength:** 619 nm  
**Requested bands:** 1–8  
**Result:** 4 target-frequency roots found; 2 core-guided candidates.

## Result table

| Band | Effective index | Root wavelength | Classification |
|---:|---:|---:|---|
| 1 | 1.5627349633 | 618.9999961 nm | Core-guided candidate |
| 2 | 1.5064899071 | 618.9999992 nm | Core-guided candidate |
| 3 | 1.4549652909 | 619.0008872 nm | Not core-guided; below assumed SiO2 light line |
| 4 | 1.4543489217 | 618.9994925 nm | Not core-guided; below assumed SiO2 light line |
| 5–8 | — | — | No sign change in sampled k range |

The solver performed direct MPB frequency-versus-wavevector sampling followed by SciPy root refinement. The automated test checked each returned root against 619 nm, verified D- and H-field component-energy fractions sum to unity, and checked classification bounds.

## Strict interpretation

This is a **single-mesh, single-supercell screening result** for the provisional legacy rectangular 300 nm × 120 nm Si3N4 core, constant real indices (`n_core=2.04`, `n_clad=1.457`) and homogeneous symmetric SiO2 background.

- Bands 1 and 2 are candidate guided branches under the present core-overlap and cladding-light-line criteria.
- Bands 3 and 4 have mathematical target-frequency roots but are below the assumed SiO2 cladding light line, so they are not classified as core-guided.
- Bands 5–8 were not bracketed by the finite k samples. This does **not** prove that no other mode exists outside the sampled range.
- Mode character can exchange near crossings. Track fields/overlaps between k points and repeat mesh/domain convergence before treating higher branches as identified physical modes.
- No substrate asymmetry, top-air boundary, actual sidewall profile, material dispersion/absorption, roughness or actual-device geometry is represented.

The raw E/H field arrays, plots, full CSV and JSON run summaries are in the workflow artifact attached to [run 50503668427](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP/actions/runs/50503668427). This summary CSV is a concise committed record of the verified console result, not a replacement for the raw artifact.

**Do not cite this as a complete higher-order mode count or measured device performance.**

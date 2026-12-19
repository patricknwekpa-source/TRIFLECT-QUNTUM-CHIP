# Repository audit — 19 December 2026

**Audited branch:** `main`  
**Audited commit:** `603daaeee2895a5cf3f5fcc7b4de5a1a9401f5fa`  
**Tree size:** 90 tracked paths  
**Audit scope:** repository structure, Python models, numerical assumptions, evidence records, GDS tooling, Codespaces configuration, automated verification and literature references.

## Executive assessment

TRIFLECT has a useful early-stage research-software foundation. It is organised, the evidence boundary is visible, the Python 3.12 GitHub Actions workflow is passing, and a reproducible Codespaces environment exists for the current scalar calculations and conceptual GDS tooling.

It is **not yet a photonic-chip design package**. There is no process-specific layout, no PDK, no full-vector waveguide result, no completed SnV cavity model, no diamond-to-SiN transfer model, no validated AlN actuator model and no specified/solved two-node quantum protocol.

The next improvements should prioritise input provenance, stronger automated tests, parameter-driven simulations and a clearer hierarchy of GDS deliverables. Do not add more unexplained numerical targets or fabricate geometry to make the repository look complete.

## Verified strengths

1. The directory organisation separates waveguide, DBR, diamond cavity, quantum protocol, configuration, simulations, results, experiments and GDS tooling.
2. The README and evidence register distinguish model outputs from measurements.
3. The Python 3.12 Actions workflow has passed for commit `603daaeee2895a5cf3f5fcc7b4de5a1a9401f5fa`, including the existing conceptual GDS generation/read-back job.
4. The Codespaces image installs Python 3.12, the numerical dependencies, GDSTK and the KLayout Python API.
5. GDS annotation layers 100–103 and the output filename clearly mark the current GDS as conceptual and not for fabrication.
6. The references for the 2026 SnV photonic-crystal cavity result, remote SnV two-photon interference, and SnV diamond-like microcavity result have been checked against APS publisher records. The 2019 cryogenic SiN/AlN and 2022 programmable photonic-circuit references have been checked against publisher records.

## Findings and recommended changes

| ID | Priority | Finding | Recommended action |
|---|---|---|---|
| AUD-01 | High | The same design assumptions are embedded in both simulation scripts and duplicated in `config/design_assumptions.json`. A config edit could silently fail to change the model. | Make the JSON configuration the source of truth; scripts should load it and record its hash in each result. |
| AUD-02 | High | Existing verification tests broad numerical ranges and output existence, but not configuration validity, unit consistency, or GDS design-gate behaviour. | Add config validation, analytic DBR invariants and tests that incomplete physical inputs correctly block component/fabrication outputs. |
| AUD-03 | High | The only GDS on `main` is an annotation diagram: one top cell, subsystem rectangles, schematic connectors and labels. | Add a hierarchical integration concept and gated parametric component-layout generators. Keep all schematic files explicitly not for fabrication. |
| AUD-04 | High | There is no selected foundry/process, PDK, approved layer map or DRC/LVS deck. | Keep physical-mask generation blocked until a process and controlled design rules are supplied. |
| AUD-05 | High | The 120 nm × 300 nm SiN results are scalar approximations. The mesh sweep still changes with grid spacing. | Obtain a full-vector eigenmode result from a compatible solver and demonstrate mesh/supercell convergence using the actual stack and sourced material inputs. |
| AUD-06 | High | The DBR uses constant real refractive indices and ideal flat interfaces. Its angle/polarisation sensitivity is substantial at the fixed 619 nm wavelength. | Use sourced dispersive complex n,k data, actual incidence distribution, substrate/stack and measured coating data. |
| AUD-07 | High | SnV cavity, AlN actuator, diamond-to-SiN transfer and quantum-protocol models are not complete. | Add parameter-gated model entry points; do not publish cavity Q, Purcell factor, actuator tuning or Bell fidelity until their required inputs exist. |
| AUD-08 | Medium | Runtime dependency ranges in `requirements.txt` are not fully locked. | Add a tested lock/constraints file or exact CI dependency versions and record versions in run logs. |
| AUD-09 | Medium | Committed result artefacts are not automatically compared against freshly generated results in CI. | Record source commit/config hash and add a reproducibility manifest; compare numerical summaries with documented tolerances. |
| AUD-10 | Medium | Literature review has key current references but is not yet a systematic novelty review. | Build a structured prior-art matrix of emitter, cavity, photonic material, tuning method, wavelength, temperature, integration boundary and measured system performance. |

## Model-specific observations

### DBR

The v7 transfer-matrix result is an ideal normal-incidence baseline. The v8 script extends it to fixed-wavelength TE/TM angular response and independent layer-thickness error scenarios. These are useful screening calculations, but the Monte Carlo standard deviations are analyst-selected scenarios, not foundry coating statistics. The fixed-wavelength angular response must not be interpreted as a complete angle-dependent stopband map.

### SiN waveguide

The v7 effective-index calculation and v8 scalar transverse Helmholtz calculation are two approximations. The v8 grid-spacing sweep changes the fundamental effective index from about 1.6016 at 30 nm spacing to about 1.5964 at 10 nm spacing. This is not evidence of full numerical convergence or a vectorial mode solution. The 300 nm nominal-width single-bound-mode finding is restricted to the scalar model.

### Link budget

The link budget is a multiplication audit using assumed stage efficiencies. It does not include a derived photon wavepacket, visibility, dark counts, excitation/reset, false heralds, spin decoherence or a conditional two-spin state. It must not be called entanglement fidelity or a demonstrated end-to-end success probability.

### GDS and layout

The existing generator creates a schematic diagram in annotation layers 100–103. It does not generate an optical waveguide, cavity hole pattern, DBR coating geometry, AlN electrode layout or foundry mask. The KLayout Python API check and generic GDS read-back do not constitute foundry DRC/LVS.

## Literature verification

The following publisher records were checked during this audit:

- Bushmakin et al., remote two-photon interference between SnV centres, *Physical Review Applied* (2026), DOI: [10.1103/cgf7-dd1b](https://doi.org/10.1103/cgf7-dd1b).
- Wienhoven et al., above-unity coherent cooperativity of SnV centres in photonic-crystal cavities, *Physical Review X* (2026), DOI: [10.1103/z514-v4n6](https://doi.org/10.1103/z514-v4n6).
- Köster et al., SnV coupling and spin-resolved extinction in a diamond-like microcavity, APS accepted paper (2026), DOI: [10.1103/jhhs-kls1](https://doi.org/10.1103/jhhs-kls1).
- Dong et al., cryogenically compatible SiN/AlN programmable photonic circuits, *Nature Photonics* (2022), DOI: [10.1038/s41566-021-00903-x](https://doi.org/10.1038/s41566-021-00903-x).
- Stanfield et al., cryogenic visible SiN/AlN piezo-optomechanics, *Optics Express* (2019), DOI: [10.1364/OE.27.028588](https://doi.org/10.1364/OE.27.028588).
- Brevoord et al., SnV strain tuning, Optica Quantum 2.0 (2025), DOI: [10.1364/QUANTUM.2025.QTu4B.7](https://doi.org/10.1364/QUANTUM.2025.QTu4B.7).

These publications are prior-art evidence only. Their device parameters are not TRIFLECT inputs unless an explicit model justification and applicability assessment is recorded.

## Recommended order of work

1. Validate and centralise the input configuration.
2. Add tests for analytic invariants, numerical output schemas, and fail-closed design gates.
3. Build a hierarchical conceptual GDS integration map and parameter-gated component geometry generators.
4. Freeze the actual SiN stack and run full-vector eigenmodes with convergence.
5. Rebuild the DBR model using traceable dispersive/absorptive data and measured thickness information.
6. Complete the SnV cavity geometry before attempting 3-D electromagnetic analysis.
7. Model the diamond-to-SiN interface and AlN actuator independently.
8. Freeze the spin-photon protocol before any density-matrix or quantum-trajectory fidelity result.
9. Select a process/PDK and perform actual process-specific DRC/LVS before claiming a fabrication layout.

## Acceptance standard

A model may be described as reproducible only when its source code, exact input file, input provenance, package/solver versions, equations, boundary conditions, convergence checks, output artefacts and known limitations are recorded. A passing CI check demonstrates code execution and selected invariants only. It is not physical validation or independent scientific review.

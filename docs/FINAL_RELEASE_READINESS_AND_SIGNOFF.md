# TRIFLECT final release readiness and sign-off register

**Current decision: NOT RELEASED FOR FABRICATION.**  
**Repository scope: engineering proposal and reproducible simulation study.**

This register closes the repository-side documentation task without inventing physical evidence or implying third-party approval. It distinguishes work that can be completed in source control from evidence that must originate from the actual wafer, material supplier, process owner, or receiving foundry.

## 1. Design candidate recorded in this repository

| Item | Current candidate | Evidence class |
|---|---:|---|
| Core | Si3N4 | Proposed material |
| Core width | 300 nm | Simulation-screened candidate, not measured |
| Core height | 120 nm | Simulation-screened candidate, not measured |
| Sidewall | 90° from horizontal | Idealized rectangular model |
| Design wavelength | 619 nm | Project target |
| Temperature | 2–4 K target | No project-specific cryogenic optical constants |
| Core index | 2.04, k = 0 | Assumed numerical input only |
| Cladding index | 1.457, k = 0 | Assumed numerical input only |
| Stack scenario | 500 µm fused-silica substrate; 2.0 µm bottom oxide; 1.0 µm top oxide | Provisional scenario only; not a wafer specification |

The candidate geometry was selected because the repository already exercised it in its full-vector MPB workflow. It is not a newly optimized geometry and must not be represented as a measured or fabricated cross-section.

## 2. Repository-verifiable work

The following can be checked from this branch and its CI history:

- Configuration, material-intake, and physical-input validation scripts are present.
- The physical-input gate is fail-closed until reviewed physical evidence is supplied.
- The symmetric, idealized full-vector model has previously completed its configured numerical checks.
- The reported fundamental-mode mesh and domain changes were within the configured 0.5% tolerance for that model.
- The higher-order survey is a finite sampled-k screen, not a complete mode-count proof.
- Conceptual GDS validation is automated, but explicitly does not claim foundry DRC/LVS approval.
- The proposed stack and fabrication-review assumptions are documented separately from the legacy baseline.

These results establish software/model reproducibility within the stated scope only. They do not validate an actual wafer or a fabricated device.

## 3. External evidence required to close physical release

| Gate | Required evidence | Acceptable origin | Current status |
|---|---|---|---|
| A. Actual geometry | Dimensioned cross-section, core width/height, sidewall profile, cladding and substrate thicknesses, tolerances | Approved device drawing, metrology, or process traveler | BLOCKED — not supplied |
| B. Material identity | SiN deposition method, composition/stoichiometry, density, hydrogen content; substrate and oxide grade | Process traveler, supplier certificate, or sample characterization | BLOCKED — not supplied |
| C. Optical constants | Traceable n and k with uncertainty at 619 nm and 2–4 K for each actual material | Sample-specific cryogenic ellipsometry/measurement or validated supplier data | BLOCKED — not supplied |
| D. Device-specific simulation | Asymmetric finite stack; suitable substrate/open-boundary and loss treatment; mesh/domain convergence for every relevant guided branch | Reproducible solver run using reviewed A–C inputs | BLOCKED — cannot be honestly finalized without A–C |
| E. Layout sign-off | Foundry layer map, grid, minimum feature/spacing, density/fill, keep-outs, process-specific DRC and LVS where applicable | Target foundry's PDK/rules and official sign-off report | BLOCKED — no foundry PDK or sign-off report |
| F. Process approval | Etch/deposition compatibility, stress, roughness, bend/spacing constraints, thermal budget, cryogenic reliability | Process owner/foundry engineering review | BLOCKED — no authorized process review |
| G. Release authorization | Signed design review and explicit release approval | Project owner and responsible engineering reviewers | BLOCKED — no signed approval record |

## 4. Why these gates cannot be self-certified

A simulation cannot reveal the actual composition, thickness, roughness, or cryogenic optical constants of a physical sample that has not been characterized. Generic literature values cannot be silently substituted for sample-specific measurements. Similarly, a generic layout checker cannot substitute for a foundry's process design kit, rule deck, DRC/LVS run, or written acceptance.

No values, certificates, measurements, reviewer identities, or foundry approvals are fabricated in this register. A gate changes to PASS only when its cited evidence is committed and independently checked.

## 5. Required release sequence

1. Add the approved dimensioned cross-section and source/provenance record.
2. Add sample/process-specific material identity and optical constants, including uncertainty and measurement conditions.
3. Validate the reviewed input file and run the device-specific asymmetric-stack model.
4. Demonstrate mesh/domain convergence for each relevant guided mode; use loss/open-boundary-capable modelling where required.
5. Generate the process-targeted layout and run the foundry's actual DRC/LVS and engineering review.
6. Archive reports, input hashes, solver outputs, and signed approvals.
7. Only then change the release decision and authorize a fabrication release.

## 6. Current release decision

**Engineering proposal: COMPLETE as a repository package.**  
**Physical device validation: NOT COMPLETE.**  
**Foundry sign-off: NOT COMPLETE.**  
**Fabrication release: NOT AUTHORIZED.**

This document does not alter the legacy baseline, does not claim experimental validation, and does not authorize fabrication. Keep this work on the review branch until the evidence gates above are closed.

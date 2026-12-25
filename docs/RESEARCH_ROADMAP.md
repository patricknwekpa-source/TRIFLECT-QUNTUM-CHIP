# Research roadmap and evidence gates

No future milestone below is claimed as complete. Each gate requires evidence before it is described as achieved.

| Gate | Focus | Required evidence | Exit condition |
|---|---|---|---|
| G0 | Freeze architecture | Dimensioned stack, definition of functional vs physical layers, optical path, materials, selected transitions | One version-controlled parameter set with provenance |
| G1 | Full-vector SiN mode solver | Vector fields, n_eff, n_g, polarisation, confinement, mode count and mesh convergence | Mode and cross-section criteria met in chosen process stack |
| G2 | Realistic DBR | Complex dispersive n,k, angle/polarisation, coating tolerances and measured witness sample | Model agrees with measured coating spectrum within uncertainty |
| G3 | SnV nanobeam cavity | 3-D resonance, Q, mode volume, emitter location/dipole overlap and Purcell estimate | Mesh/domain convergence and comparison to literature benchmark |
| G4 | Diamond-SiN transfer | 3-D geometry and alignment/gap sweep with S-parameters | Coupling target justified by system budget |
| G5 | AlN actuator | Piezoelectric strain/displacement, voltage response, optical shift, linewidth and cryogenic behaviour | Tuning target and coherence impact supported by model/measurement |
| G6 | Freeze spin-photon protocol | Spin basis, transitions, photon encoding, pulse sequence and detector/herald patterns | Conditional-state derivation independently reviewable |
| G7 | Two-photon quantum model | Conditional density matrix, heralding probability, Bell fidelity/witness, noise channels and uncertainty | Protocol outputs pass analytic and numerical tests |
| G8 | Component experiment | Traceable measurements of waveguide, DBR, tuning and photon interference | Model-to-measurement residuals and uncertainty documented |
| G9 | Remote spin correlation | Conditional-state tomography or entanglement witness, fidelity and uncertainty | Entanglement experimentally supported and independently reviewed |
| G10 | Integration review | Process-specific layout, DRC/LVS, thermal/magnetic packaging and reliability | Qualified process partner reviews the package |

## Current recommended milestone — single-node evidence preparation

The immediate scientific priority is the sample-specific single-node mechanism, not a larger integrated simulation. The software now has an ordered execution plan, blank CSV starters, raw-export ingestion, sample-custody/calibration handoff, source linkage and uncertainty-aware analysis. The next meaningful progress requires an appropriately equipped partner facility and qualified collaborators to provide and independently review traceable evidence for one identified sample.

The [parameter provenance register](PARAMETER_PROVENANCE_REGISTER_V0_1.md) should be used alongside the experiment plan to decide which inputs can be treated as project targets, external literature references, model assumptions or synthetic scenarios. Do not copy literature values into device-specific solver configurations without an applicability review.

## First evidence-driven sequence

1. **Maintain the parameter baseline.** Keep high-impact model inputs linked to their authoritative configuration fields, evidence class, units, operating context, limitations and replacement evidence. Run the provenance validator as part of CI.
2. **Establish sample and collaborator readiness.** A qualified facility and technical leads define sample identity, custody, data ownership, calibration records, and independent review responsibilities. The software plan does not provide instrument operating procedures.
3. **Review the single-node data contract.** Use the [single-node execution plan](TRIFLECT_SINGLE_NODE_EXPERIMENT_EXECUTION_PLAN_V0_1.md), blank starter files, ingestion manifest, custody/calibration handoff and analysis contract. Preserve original facility exports and their provenance.
4. **Obtain and review sample-specific evidence.** The single-node milestone concerns motion, cavity-resonance response, spin-dependent complex reflection and heralded spin-photon process characterization. Physical acquisition and instrument work belong to qualified personnel at an appropriately equipped facility.
5. **Only then freeze the two-node protocol.** Use reviewed single-node parameters to define spin/photon states, temporal modes, optical unitary, detector outcomes, feed-forward, timing and noise. Keep local gate metrics distinct from remote Bell-state metrics.
6. **Defer fabrication readiness.** Process selection, physical GDS, foundry DRC/LVS and sign-off remain separate gates after the geometry/material/evidence package is complete.

The CSV starters and material-property templates remain intentionally blank. A passing validator confirms schema/provenance consistency only; it does not certify a measurement, model completeness or process readiness.

## Data integrity

Keep raw experimental data immutable. Record sample, crystal orientation, selected transition, temperature, polarisation, wavelength calibration, excitation conditions, uncertainties and processing steps. Label digitised figure data as digitised. Label synthetic fixtures and model curves. Never present a simulation as an experimental result.
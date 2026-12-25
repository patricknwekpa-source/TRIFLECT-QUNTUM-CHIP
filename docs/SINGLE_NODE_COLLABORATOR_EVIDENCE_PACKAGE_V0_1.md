# TRIFLECT single-node collaborator evidence package v0.1

**Disposition:** PREPARED TEMPLATE ONLY — no sample-specific TRIFLECT measurements are present.  
**Audience:** qualified diamond/SnV nanophotonics, cryogenic spectroscopy, optical-metrology, materials, and quantum-process-tomography collaborators.  
**Purpose:** one consolidated index for assembling and independently reviewing a sample-linked single-node evidence package.

## 1. The question this package is designed to test

For one identified device, can a measured motion coordinate be connected to a reproducible cavity-resonance shift, then to spin-conditioned phase-referenced complex reflection, and finally to a properly reconstructed heralded spin-photon process?

The evidence chain is:

**measured structural displacement → measured cavity-frequency response → probe-minus-cavity detuning → spin-dependent complex reflection → heralded spin-photon process.**

This is a single-node mechanism-validation work package. It is not a demonstration of the architecture's system objective, which is heralded remote spin-spin entanglement between two SnV centres using two-photon interference. Even a successful single-node result would not, by itself, establish two-node entanglement.

The repository's 619 nm wavelength and 2–4 K temperature are project targets, not confirmed operating conditions for an identified TRIFLECT sample.

## 2. Current evidence disposition

The package is assembled from planning documents, schemas, validators, and empty starter files. At the present repository baseline:

- The seven physical-characterisation packages in the central intake are **NOT_MEASURED**.
- The five single-node CSV starter files contain headers only.
- The sample-specific single-node validation configuration is **INCOMPLETE_NOT_AUTHORIZED**, with **model_authorized** false.
- The ingestion, custody/calibration handoff, source-linkage, and measurement-analysis configurations remain incomplete.
- No physical TRIFLECT device measurements or independently reviewed single-node process reconstruction are supplied by this package.
- Physical-solver and fabrication-release authorization gates remain closed.

The synthetic fixtures used by automated tests are software test inputs. They are not sample measurements and must not be copied into a collaborator's measured dataset.

## 3. Package map

Use the existing files as the source of truth. Do not create a second set of column definitions or overwrite the tracked templates.

| Purpose | Authoritative artifact |
|---|---|
| Consolidated execution sequence and stop conditions | [Single-node experiment execution plan](TRIFLECT_SINGLE_NODE_EXPERIMENT_EXECUTION_PLAN_V0_1.md) |
| Requested partner capability and collaboration objective | [External research-partner brief](SINGLE_NODE_EXTERNAL_RESEARCH_PARTNER_BRIEF.md) |
| Physical mechanism, sign convention, and scientific review points | [Distinctive-mechanism validation specification](SINGLE_NODE_DISTINCTIVE_MECHANISM_VALIDATION.md) |
| Seven physical-characterisation source packages | [Physical-characterisation intake](../data/physical_characterization/intake_v0_1.json) |
| Sample identity and custody | [Sample-custody record template](../config/sample_custody_record_template_v0_1.json) |
| Raw-export dataset IDs, units, calibration metadata, and SHA-256 | [Single-node ingestion manifest](../config/single_node_data_ingestion_v0_1.json) and [ingestion QA specification](SINGLE_NODE_DATA_INGESTION_QA_V0_1.md) |
| Ingestion-to-sample provenance and calibration files | [Measurement handoff manifest](../config/single_node_measurement_handoff_v0_1.json) and [handoff specification](SINGLE_NODE_MEASUREMENT_HANDOFF_V0_1.md) |
| Physical-package to single-node dataset linkage | [Evidence-linkage manifest](../config/single_node_evidence_linkage_v0_1.json) |
| Five canonical single-node dataset starters | [Single-node CSV templates](../data/physical_characterization/templates/single_node/README.md) |
| Reviewed measurement-package schema | [Single-node validation template](../config/single_node_validation_template.json) |
| Uncertainty-aware diagnostic analysis | [Measurement-analysis configuration](../config/single_node_measurement_analysis_v0_1.json) and [analysis specification](SINGLE_NODE_MEASUREMENT_ANALYSIS_V0_1.md) |
| Parameter classifications and source traceability | [Parameter provenance register](PARAMETER_PROVENANCE_REGISTER_V0_1.md) |

The machine-readable index for this bundle is [single_node_collaborator_evidence_package_v0_1.json](../config/single_node_collaborator_evidence_package_v0_1.json). Its inventory validator checks that the linked files exist, templates remain blank, and the current evidence state has not silently been promoted.

## 4. Required source packages and datasets

### 4.1 Seven physical-characterisation packages

A collaborator should establish the applicable records for one identified sample and explicitly linked witness coupons:

1. **cryogenic_snv_spectroscopy** — transition/site assignment, linewidth, emitter position and dipole/polarisation basis, spectral diffusion, operating conditions, and uncertainty.
2. **sem_afm_fib_morphology** — as-built cavity/nanobeam morphology, dimensions, sidewalls, taper, support geometry, roughness, calibration, and registration uncertainty.
3. **stack_and_interface_cross_section** — substrate, oxide, cladding, window, interface/bond layers, diamond-to-SiN spacing, and coordinate registration.
4. **optical_constants_vs_wavelength_and_temperature** — applicable same-process complex optical constants and their fit range, uncertainty, and temperature/wavelength scope.
5. **dbr_witness_coupon** — witness identity and deposition-run linkage, layer sequence/thicknesses, roughness, reflectance, and uncertainties.
6. **optical_port_and_power_calibration** — calibrated reference planes, modes/polarisation, power/loss calibration, de-embedding, and uncertainty.
7. **aln_film_and_actuator_characterization** — same-process film/device characterisation and the traceable relationship between actuator input and measured displacement.

These records are not interchangeable with nominal geometry, literature benchmarks, room-temperature proxies, or synthetic scenario values. A witness coupon must retain its own identity and explicit process relationship to the device.

### 4.2 Raw-export ingestion set

The existing ingestion manifest tracks five source datasets: **snv_spectroscopy**, **cavity_resonance_sweep**, **spin_resolved_reflection**, **motion_trace**, and **process_tomography_counts**. It requires one sample identity, unique dataset IDs, immutable source paths and SHA-256 digests, timezone-aware acquisition timestamps, instrument/software/operator identifiers, calibration references, and explicit column/unit mappings.

The SnV spectroscopy source is a raw-export input to the downstream measurement-analysis workflow. It is separate from the five single-node CSV starter files.

### 4.3 Five single-node CSV starters

The canonical single-node package uses these header-only templates:

| Dataset | Starter file | Evidence role |
|---|---|---|
| **motion_trace** | **motion_trace_TEMPLATE.csv** | Raw measurement: time, actuator-drive metadata, displacement, and displacement uncertainty |
| **cavity_resonance_sweep** | **cavity_resonance_sweep_TEMPLATE.csv** | Raw measurement: displacement, cavity resonance, and frequency uncertainty |
| **spin_resolved_reflection** | **spin_resolved_reflection_TEMPLATE.csv** | Raw measurement: both spin branches, probe/cavity frequency, complex reflection quadratures, and uncertainty |
| **process_tomography_counts** | **process_tomography_counts_TEMPLATE.csv** | Raw measurement: input preparation, measurement basis, detector outcome, counts, and integration time |
| **process_tomography_bootstrap** | **process_tomography_bootstrap_TEMPLATE.csv** | Derived result: at least 100 count-resampled reconstructions linked to the exact raw-count SHA-256 |

All five files are under **data/physical_characterization/templates/single_node/**. Keep them unchanged. Create separately named sample-specific files only after the responsible qualified facility has acquired and released the corresponding data. The bootstrap is derived from raw tomography counts; it is not a raw acquisition file and must not be populated with arbitrary or synthetic metric values.

## 5. Handoff sequence and decision gates

The ordered technical stages are defined in the execution plan. The following is the collaborator-facing handoff order.

| Gate | Required handoff | Stop or hold condition |
|---|---|---|
| P0 — Sample and partner readiness | Stable sample ID, wafer/chip and process identifiers where available, custody history, facility roles, agreed data ownership/transfer, and reviewer responsibilities | Sample identity, custody, or qualified facility responsibility is unresolved |
| P1 — Emitter, geometry, and stack | Same-sample spectroscopy, morphology, interface/stack records, coordinate registration, raw-source provenance, and uncertainty | Emitter/site or as-built geometry cannot be registered to the model input |
| P2 — Optical materials and reference planes | Applicable material data, witness-coupon linkage, optical-port and phase/power calibration records | Optical data do not cover the applicable conditions, or reference conventions are unresolved |
| P3 — Motion-to-cavity response | Time-linked drive/displacement evidence, cavity-resonance data against measured displacement, fit residuals, repeatability/drift/hysteresis review, and signed slope with uncertainty | Motion is not resolved against uncertainty, the resonance response is not repeatable, or the sign/reference convention is ambiguous |
| P4 — Spin-resolved complex reflection | Phase-referenced complex reflection for both prepared spin branches, overlapping conditions, sample-linked cavity-QED inputs, and calibrated detector/reference records | Intensity-only data are supplied, spin branches do not share comparable conditions, or phase/calibration uncertainty is inadequate |
| P5 — Heralded process reconstruction | Frozen logical basis, target operation, accepted outcomes, feed-forward/output-frame convention, leakage treatment, detector calibration, raw counts, documented physicality-constrained reconstruction, and count-bootstrap ensemble | The process definition or accepted outcomes were not frozen/reviewed, raw counts are unavailable, or reconstruction/bootstrap provenance is incomplete |
| P6 — Independent review | Linked manifests and hashes, analysis outputs and limitations, uncertainty/covariance budget, and two independent signed technical reviews | Reviewers are not independent, have the same affiliation, or have not reviewed the full relevant evidence chain |

The motion-to-detuning convention is probe-minus-cavity. At fixed probe frequency, the detuning slope is the negative of the measured cavity-frequency slope. Preserve the sign, coordinate definition, fit range, and uncertainty. Do not extrapolate a fitted slope outside the measured range and call it validated.

## 6. Roles and data stewardship

The collaboration should assign the following roles in advance:

- **Qualified facility lead:** responsible for the physical acquisition and facility-approved measurement records.
- **Sample/data custodian:** maintains one-sample identity, custody chronology, original exports, source hashes, calibration references, and dataset IDs.
- **Analysis/reconstruction lead:** records software versions, reconstruction method, process definitions, residuals, uncertainty and covariance treatment, and all derived-file lineage.
- **Independent reviewers:** at least two people from different affiliations, independent of data generation. Their scopes must cover physical/cavity-QED inputs and the process reconstruction/uncertainty.

Use pseudonymous role identifiers in repository records. Do not add personal email addresses, phone numbers, signatures with unnecessary personal data, facility credentials, or private contact details to public files. Signed review records and restricted facility exports should remain in an approved access-controlled location; only explicitly approved shareable copies or redacted records should enter a public repository.

Preserve original facility exports unchanged. Any conversion or normalisation must be recorded as a separate derived file with an explicit mapping, tool/version, and source hash. A source hash proves byte-level consistency with the file that was hashed; it does not authenticate the person, facility, instrument, or scientific validity.

## 7. Validation sequence

Run the blank-template and synthetic regression checks before handing the schemas to collaborators:

~~~bash
python tools/validate_single_node_collaborator_evidence_package.py
python tests/verify_single_node_collaborator_evidence_package.py

python tools/validate_single_node_data_ingestion.py --expect-blocked
python tests/verify_single_node_data_ingestion.py

python tools/validate_single_node_measurement_handoff.py --expect-blocked
python tests/verify_single_node_measurement_handoff.py

python tools/validate_single_node_evidence_linkage.py --expect-blocked
python tests/verify_single_node_evidence_linkage.py

python tools/validate_single_node_package.py --expect-blocked
python tests/verify_single_node_validation.py

python tools/analyze_single_node_measurements.py --expect-blocked
python tests/verify_single_node_measurement_analysis.py
~~~

The inventory validator emits **PASS_PACKAGE_INVENTORY_FOR_REVIEW** only when the documented bundle is internally complete and the tracked templates are still in their expected blank state. It is not an evidence approval or physical-readiness result.

After a qualified facility has supplied data, work on separately named, sample-specific copies. Run the relevant validators in dependency order using the exact paths documented in their specifications. Do not change a default template to **READY** merely to make a check pass. A reviewed package must contain actual facility source records, matching hashes, calibration/custody records, and complete independent reviews before the existing single-node validator can accept it.

## 8. Meaning of software statuses

The following statuses have deliberately limited meanings:

- **PASS_QC_FOR_REVIEW** indicates that the ingestion schema, source-file hashes, declared metadata, and canonical mapping checks passed. It does not authenticate instruments, operators, or calibration certificates.
- **PASS_HANDOFF_FOR_INDEPENDENT_REVIEW** indicates that the custody/calibration/ingestion handoff is structurally consistent. It is not measurement approval.
- **PASS_SOURCE_LINKAGE** indicates that physical-intake source references and the single-node dataset manifest are consistently linked.
- **SINGLE_NODE_EVIDENCE_PACKAGE_VALIDATED** indicates that the supplied package passed the software's structural, consistency, and analysis checks. Independent scientific acceptance remains a separate responsibility.
- **ANALYSIS_COMPLETE_PENDING_QUALIFIED_REVIEW** indicates that analysis outputs were generated from the linked inputs and remain subject to qualified review.

None of these statuses authorizes a physical solver, mask/layout release, fabrication, or a two-node entanglement claim. CI and synthetic regression tests establish software behaviour only.

## 9. Required collaborator return package

The handoff is suitable for independent review when it contains:

1. One stable sample identity and custody record, with any witness-coupon relationship explicit.
2. The seven applicable physical-characterisation package records, each with source data, method, operating conditions, calibration, uncertainty, and reviewer traceability.
3. Immutable raw exports, source hashes, sample-matched dataset IDs, instrument/software metadata, and explicit units/column mappings.
4. Completed ingestion, handoff, evidence-linkage, and separately reviewed single-node configurations, without overwriting the repository templates.
5. The full single-node measurement package: motion trace, resonance sweep, complex reflection, raw tomography counts, derived count-bootstrap ensemble, and sample-specific physical inputs.
6. Reconstruction code/version, outcome definitions, calibration information, fit residuals, analysis environment, and uncertainty/covariance budget.
7. Two independent signed technical reviews from different affiliations, covering the full evidence chain and process reconstruction.

The final scientific report should separate measured quantities, derived quantities, literature benchmarks, design targets, analyst assumptions, and synthetic test results. Report conditional Choi/process overlap, heralding probability, leakage, uncertainty, and any state-independent CPTP average gate fidelity only under the validator's stated input-independence condition. Do not substitute a heralded-state fidelity for a process fidelity.

## 10. Boundaries and present stop conditions

This package is a documentation, schema, and evidence-handoff aid. It is not an equipment procedure. Cryogenic, laser, high-voltage, microscopy, ion-beam, destructive-characterisation, and other specialist facility work must be planned, performed, and signed off by appropriately qualified personnel under the facility's controls.

No physical measurements, device-specific solver approval, fabrication release, or independent scientific endorsement are created by preparing this package. The physical-characterisation intake remains **NOT_MEASURED**; the default single-node package remains incomplete; and the physical-solver and fabrication gates remain fail-closed until traceable sample-specific evidence and qualified review support a separate decision.

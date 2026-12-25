# TRIFLECT single-node experiment execution plan v0.1

**Status:** PLANNING ONLY — no sample-specific measurements are included.  
**Purpose:** turn the existing seven-package physical-characterisation intake and single-node validator into an ordered, collaborator-ready work plan.  
**Audience:** qualified diamond/SnV nanophotonics, cryogenic spectroscopy, optical metrology, materials, and quantum-process-tomography collaborators.

## 1. The first experimental question

The first physical milestone should be one identified SnV device for which the following chain can be measured and independently reviewed:

**actuator drive → measured structural displacement → cavity-resonance shift → probe-minus-cavity detuning → spin-dependent complex reflection → heralded spin-photon process.**

This is a single-node mechanism-validation path. It is not the same as the architecture's system objective: heralded remote spin-spin entanglement between two SnV centres using two-photon interference. A successful single-node result is a prerequisite for stronger device-specific claims; it does not by itself demonstrate remote entanglement.

The project targets 619 nm and 2–4 K. These are target conditions, not confirmed operating conditions for an identified TRIFLECT sample.

## 2. Execution sequence and decision gates

### P0 — Sample and partner readiness

Before interpreting any device data, establish a stable sample identifier, wafer/chip identity, available fabrication-run/process history, and chain-of-custody record. Use the role-based schema in `config/sample_custody_record_template_v0_1.json`; the linked handoff manifest is `config/single_node_measurement_handoff_v0_1.json`. Identify the host facility and qualified technical leads for the required measurements. Agree in advance on sample access, data ownership/transfer, calibration records, review responsibilities, and file formats.

**Gate:** every later device-specific dataset must be traceable to the selected sample. The sample-custody record must use timezone-aware chronological events and role identifiers, and its hash must be linked in the handoff manifest. If sample identity or provenance is unavailable, stop; do not combine unrelated samples into one validation package.

Cryogenic, laser, high-voltage, electron-beam, ion-beam, and destructive microscopy work belongs with appropriately equipped and qualified facility personnel. This document specifies evidence and data products, not instrument settings or an operating procedure.

### P1 — Emitter, geometry, and physical stack

Complete the relevant parts of the existing intake:

- `cryogenic_snv_spectroscopy`: transition, linewidth, site assignment, emitter position, dipole and polarisation basis, spectral diffusion, temperature, and uncertainties.
- `sem_afm_fib_morphology`: measured nanobeam/cavity dimensions, holes, sidewalls, taper, supports, and roughness.
- `stack_and_interface_cross_section`: substrate, oxide, cladding, window, diamond/SiN spacing, bond or residue layers, and registration uncertainty.

Keep the actual sample record separate from literature-scaled geometry and nominal design files. Any destructive cross-section must be confined to a facility-approved witness or designated sacrificial region; it must not be described as a measurement of an intact active device.

**Gate:** geometry, emitter coordinates, and stack must be registered well enough to define what the model represents. An unresolved interface or unreviewed coordinate transform remains a blocker.

### P2 — Optical material data and reference planes

Complete:

- `optical_constants_vs_wavelength_and_temperature`: same-process complex n,k over the relevant wavelength range and applicable temperature, with fit validity, uncertainty, and source data.
- `dbr_witness_coupon`: layer sequence, measured thicknesses, roughness and reflectance spectrum, linked to the deposition run and coupon identity.
- `optical_port_and_power_calibration`: input/output reference planes, mode and polarisation definitions, de-embedding, power standard, insertion loss, and uncertainty.

A room-temperature index, a literature value, or a nominal quarter-wave thickness is not a 2–4 K measurement of the TRIFLECT sample. A witness coupon may have its own coupon ID, but its process/deposition relationship to the device must be explicit.

**Gate:** material fits must cover the intended wavelength and temperature; reflection amplitude and phase must have traceable reference conventions before spin-dependent complex reflection is interpreted.

### P3 — Motion-to-cavity calibration

Complete `aln_film_and_actuator_characterization` and collect the two single-node datasets:

- `motion_trace`: time, actuator drive, independently measured displacement, and displacement standard uncertainty.
- `cavity_resonance_sweep`: measured displacement, fitted cavity resonance frequency, and frequency standard uncertainty.

Report the signed local slope (df_c/dx), fit residuals, measured displacement span, repeatability, drift, and hysteresis. With the model's probe-minus-cavity convention at fixed laser frequency, (Delta_c = 2pi(f_L-f_c)), so the detuning slope is the negative of the cavity-frequency slope.

**Gate:** the motion and resonance traces must describe the same sample and operating condition. Do not extrapolate beyond the measured displacement range or silently change the sign convention.

### P4 — Spin-resolved complex reflection

Collect `spin_resolved_reflection` after the sample's optical ports, phase reference, polarisation, and detector response have been calibrated. The dataset should retain, for both prepared spin branches, displacement, probe frequency, simultaneous cavity resonance and its uncertainty, real and imaginary reflection amplitude, and the standard uncertainty for each field quadrature.

Compare measured complex amplitudes with the sample-specific cavity-QED model using traceable cavity loss, external coupling, emitter coupling, linewidth, dephasing, detuning, and reviewed spin-selection-rule inputs.

**Gate:** both spin branches must cover overlapping probe-frequency and displacement conditions. Intensity-only reflectivity is insufficient to establish the phase response needed for coherent spin-photon process characterisation. A spin contrast that is not distinguishable from uncertainty or drift is not a successful mechanism demonstration.

### P5 — Heralded single-node process characterisation

Before collecting tomography data, freeze the logical basis, target operation, accepted detector outcomes, feed-forward convention, output frame, and leakage definition. Preserve the raw `process_tomography_counts` by preparation, measurement basis, detector outcome, counts, and integration time.

Generate `process_tomography_bootstrap` by resampling the raw counts and rerunning the same documented, physicality-constrained reconstruction. The current validator requires at least 100 bootstrap reconstructions and checks that the bootstrap file references the exact count-file SHA-256.

Report conditional Choi overlap, heralding probability, leakage, and uncertainty separately. Only report a state-independent CPTP average gate fidelity when the accepted-success effect satisfies the validator's input-independence condition. Do not substitute a heralded-state fidelity for a process fidelity.

**Gate:** reconstruction, accepted outcomes, leakage accounting, detector calibration, and uncertainty provenance must be reviewed before a process metric is presented as a TRIFLECT device result.

### P6 — Independent review and model comparison

Create a separate reviewed configuration based on `config/single_node_validation_template.json`; do not overwrite the template. Route original facility exports through `config/single_node_data_ingestion_v0_1.json` and `tools/validate_single_node_data_ingestion.py`. Complete the sample-custody/calibration handoff using `config/single_node_measurement_handoff_v0_1.json` and `tools/validate_single_node_measurement_handoff.py`. Attach raw data, checksums, acquisition and reconstruction software versions, calibration records, uncertainty/covariance budget, and sample history.

The existing single-node validator requires at least two independent reviewers from distinct affiliations. Review must cover sample identity, physical inputs, the motion/detuning sign convention, spin selection rules, phase calibration, process reconstruction, leakage, and uncertainty.

Run the existing model-to-experiment comparison only with traceable paired observations and explicit uncertainty assumptions. Its current first version treats rows and measurement/model uncertainties as independent; correlated calibration errors require separate treatment and review.

**Gate:** a passing software validator means the submitted package is internally consistent against its contract. It does not certify instrument calibration, completeness of the physical model, or fabrication readiness. The analysis runner `tools/analyze_single_node_measurements.py` additionally requires the sample-linkage, validated single-node package and custody/calibration handoff checks to pass; its report remains `ANALYSIS_COMPLETE_PENDING_QUALIFIED_REVIEW` until qualified reviewers assess it.

### P7 — Two-node extension

Only after the single-node evidence package has passed independent review should the project progress toward the system objective: two separately characterised spin-photon nodes, a frozen two-photon optical network, photon temporal/spectral/polarisation overlap, calibrated link and interferometer losses, detector POVMs and accepted herald patterns, spin-memory noise, and a measured remote-spin entanglement witness or state reconstruction with uncertainty.

A synthetic link budget or virtual two-node fidelity is not a substitute for this experiment.

## 3. Existing software contract and blank data templates

This upgrade adds five **header-only** CSV starters under `data/physical_characterization/templates/single_node/`. Their column names are taken directly from the downstream `measurement_contract` in `config/single_node_validation_template.json`. They are not a substitute for the separate raw-export ingestion contract in `config/single_node_data_ingestion_v0_1.json`, which also tracks raw SnV spectroscopy exports. The five downstream package fields are:

| Starter file | Used for |
|---|---|
| `motion_trace_TEMPLATE.csv` | Measured actuator drive and displacement trace |
| `cavity_resonance_sweep_TEMPLATE.csv` | Cavity resonance versus measured displacement |
| `spin_resolved_reflection_TEMPLATE.csv` | Phase-referenced complex reflection for both spin branches |
| `process_tomography_counts_TEMPLATE.csv` | Raw tomography counts and integration time |
| `process_tomography_bootstrap_TEMPLATE.csv` | Derived count-bootstrap metrics |

The files contain column headers only. They intentionally contain no measurements or example numbers. Copy the appropriate header into a new data file when preparing an actual evidence package; do not point a reviewed configuration at the empty starter files. Preserve native facility exports as the primary raw evidence, validate their provenance through the raw-ingestion gate, link the sample custody and calibration records through the handoff gate, and keep analysis/normalisation scripts with them. The bootstrap file is derived from the tomography counts and must retain the exact source-count SHA-256.

The structural minima currently enforced by the single-node validator are five distinct motion time samples, five distinct measured cavity displacements, three paired spin-reflection points, sixteen distinct tomography settings, one hundred bootstrap reconstructions, and two independent reviewers. These are parser/input-structure minima, **not** scientific performance thresholds. Effect-size, repeatability, uncertainty, and pass/fail thresholds must be agreed with qualified collaborators and documented before collecting data.

## 4. Files and reproduction

- Seven-package physical intake: `data/physical_characterization/intake_v0_1.json`
- Single-node input contract: `config/single_node_validation_template.json`
- Single-node evidence validator: `tools/validate_single_node_package.py`
- Technical mechanism protocol: `docs/SINGLE_NODE_DISTINCTIVE_MECHANISM_VALIDATION.md`
- External collaboration brief: `docs/SINGLE_NODE_EXTERNAL_RESEARCH_PARTNER_BRIEF.md`
- Model-to-experiment comparison: `tools/compare_model_to_experiment.py` and `config/model_experiment_comparison_template.json`
- Machine-readable execution plan: `config/single_node_experiment_plan_v0_1.json`
- Raw-export ingestion manifest and validator: `config/single_node_data_ingestion_v0_1.json` and `tools/validate_single_node_data_ingestion.py`
- Sample-custody/calibration handoff and validator: `config/single_node_measurement_handoff_v0_1.json` and `tools/validate_single_node_measurement_handoff.py`
- Cross-package evidence linkage: `config/single_node_evidence_linkage_v0_1.json` and `tools/validate_single_node_evidence_linkage.py`
- Uncertainty-aware analysis: `config/single_node_measurement_analysis_v0_1.json` and `tools/analyze_single_node_measurements.py`

Run the starter-pack consistency check with:

```bash
python tests/verify_single_node_experiment_plan.py
```

Run the existing blank-template gate and single-node regression tests with:

```bash
python tools/validate_single_node_package.py --expect-blocked
python tests/verify_single_node_validation.py
```

## 5. Current disposition

**PLANNING ONLY — NOT MEASURED — NOT A FABRICATION RELEASE.**

No sample identity, laboratory measurement, numeric performance threshold, or facility approval is created by this plan. The CSV starters are empty. The existing physical-characterisation intake remains authoritative for package status, and all physical/model/fabrication authorization gates remain closed until actual evidence is supplied and reviewed.

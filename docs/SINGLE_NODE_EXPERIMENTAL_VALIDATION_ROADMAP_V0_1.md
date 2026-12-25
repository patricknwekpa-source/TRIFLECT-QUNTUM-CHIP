# TRIFLECT single-node experimental validation roadmap v0.1

**Disposition:** planning and evidence-control document only. No physical TRIFLECT measurement is claimed by this roadmap.

## Objective

Establish one traceable SnV spin-photon node before treating a complete two-node interconnect as experimentally actionable. The first unit of progress is not a complete chip: it is one identified sample for which the emitter, cavity, optical stack, ports and (where pursued) actuator response have been characterised with calibrated, uncertainty-bearing evidence.

TRIFLECT's primary remote-entanglement objective remains a two-photon-interference protocol between two stationary SnV spins. The motion-mediated cavity-reflection mechanism is a separate architecture-specific control/gate hypothesis. The existing single-node validation package addresses that motion-to-reflection chain; it must not be mistaken for a complete two-node entanglement experiment.

## Staged evidence plan

### Stage 0 — Establish the sample

Record one stable sample ID, wafer/chip ID, fabrication run, controlled process revision, crystal cut/orientation and chain-of-custody record. All subsequent raw files and analysis products must refer to this same sample or explicitly identified witness coupon.

**Exit evidence:** complete sample identity and traceable sample history. A nominal design file or a literature specimen is not a sample identity.

### Stage 1 — Characterise the emitter and fabricated geometry

Use the existing physical-characterisation packages:

- Cryogenic SnV spectroscopy: transition/site assignment, linewidth, spectral diffusion, emitter location and dipole/polarisation basis at the stated operating point.
- SEM/AFM/FIB morphology: as-built beam, hole, taper, anchor and surface geometry with calibrated scale and uncertainty.
- Stack/interface cross-section: actual substrate, buried oxide, cladding, diamond/SiN gap, lateral offset, bond/residual layer and registration uncertainty.

The chosen transition and sample operating point must be established from the sample. The project target of 619 nm and 2–4 K must not be substituted for a measurement.

**Exit evidence:** reviewed, sample-registered geometry and emitter records sufficient to replace nominal geometry and transition assumptions.

### Stage 2 — Characterise the optical stack and reference planes

- Optical constants: traceable complex n(lambda,T) datasets for the actual films/materials, with validity range, polarisation/tensor axis, fit residual and covariance/uncertainty.
- DBR witness coupon: deposition-run-linked layer sequence, measured thicknesses, roughness and reflectance spectrum.
- Optical-port and power calibration: reference planes, mode definitions, polarisation, de-embedding, insertion loss and power-standard uncertainty.

Room-temperature literature indices are not cryogenic material data. A planar DBR reflectance is not by itself evidence of spin-dependent cavity reflection.

**Exit evidence:** the material stack and optical reference planes are identified well enough to build sample-specific optical models with uncertainty.

### Stage 3 — Measure the single-node optical response

Use the already defined single-node evidence datasets:

1. Cavity-resonance sweep linked to the measured geometry and optical-stack data.
2. Spin-resolved complex reflection linked to the SnV spectroscopy, optical constants, DBR and port calibration. Preserve amplitude and phase with a calibrated phase reference; intensity-only reflectivity is insufficient for a coherent reflection model.
3. Cavity-QED rates and spin-selection-rule evidence with uncertainty and traceable provenance.

The existing validator checks the motion-to-cavity-detuning relation, measured complex reflection against the supplied cavity-QED model, and the reviewed process-reconstruction package. Its report is specific to the sample and operating point supplied.

**Exit evidence:** sample-specific reflection data, rate inputs, calibration records, residual analysis and independent review. A passing code test using synthetic fixtures is not this evidence.

### Stage 4 — Validate the actuator-mediated extension separately

The AlN actuator is not silently assumed to be necessary for the base two-photon-interference route. If the motion-controlled reflection mechanism is pursued, characterise the same-process AlN film and device-frame tensors, actuator geometry, displacement/strain response, mechanical response and optical tuning response. Link the measured motion trace to the same sample and operating conditions as the cavity-resonance and reflection records.

No voltage, current, temperature or drive setting is prescribed here. Cryogenic, laser, electrical, microscopy and destructive-metrology work must be designed and performed by appropriately equipped and qualified laboratory personnel.

**Exit evidence:** a calibrated displacement-to-resonance relation, its uncertainty and validity range, together with sample-matched complex reflection.

### Stage 5 — Review the heralded single-node process

Preserve raw tomography counts and the exact accepted detector outcomes. The bootstrap ensemble must be produced by resampling those raw counts and re-running the documented physicality-constrained reconstruction. Report conditional process fidelity, heralding probability and leakage separately; do not collapse them into one unqualified headline number.

At least two independent reviewers from distinct affiliations must review sample identity, physical inputs, mechanism chain, detector outcomes, uncertainty and reconstruction provenance. A validator can check the records and mathematical constraints; it cannot certify instrument calibration or reviewer competence.

**Exit evidence:** the existing single-node validator returns a validated evidence-package status for the reviewed sample. This is still not a two-node entanglement result.

### Stage 6 — Separate two-node milestone

Only after a single-node interface is characterised should the project freeze a two-node protocol and separately measure photon wavepacket overlap, optical-network transfer, detector response and accepted two-photon herald outcomes. Remote spin-state reconstruction and uncertainty must be reported independently. The single-node readiness report does not authorize or establish this stage.

## Data linkage contract

The seven physical-characterisation packages remain the source of record. Each measured raw file must be entered in intake as an object containing:

- a stable unique dataset_id;
- a repository-relative path to the immutable raw file;
- the file's SHA-256 digest.

Every single-node dataset must then cite the dataset IDs from the packages that support it in config/single_node_evidence_linkage_v0_1.json. All source packages, raw files, the single-node dataset and process reconstruction must share one sample identity. Derived bootstrap data must reference the exact raw tomography-count file digest and remain classified as derived, not raw.

The linkage validator verifies these relationships and then calls the existing full single-node validator. It does not create measurement data, alter sample records, perform a physical simulation, authorise device-specific solver execution, generate masks or approve fabrication.

## Reproducible checks

From the repository root:

    python tools/validate_physical_characterization_intake.py
    python tools/validate_single_node_evidence_linkage.py --expect-blocked
    python tests/verify_physical_characterization_intake.py
    python tests/verify_single_node_evidence_linkage.py
    python tools/validate_single_node_package.py --expect-blocked
    python tests/verify_single_node_validation.py

The repository templates are expected to remain blocked until real, sample-matched measurements and reviewed dataset links are supplied. CI's positive fixtures are synthetic and are created in temporary test directories only.

## Release boundary

This roadmap is not an instrument operating procedure, laboratory safety approval, device-specific solver authorisation, foundry DRC sign-off, mask release or fabrication authorisation. It specifies the evidence contract for a staged experiment; qualified institutional teams must determine and approve all physical measurement methods.

# External research-partner brief — TRIFLECT single-node validation

**Start here:** [TRIFLECT single-node collaborator evidence package v0.1](SINGLE_NODE_COLLABORATOR_EVIDENCE_PACKAGE_V0_1.md) consolidates the handoff inventory, blank data templates, validation order, independent-review expectations and current evidence boundaries.

**Current status:** planning and schema package only. The tracked physical-characterisation intake remains NOT_MEASURED; no sample-specific TRIFLECT measurements are supplied.

## Collaboration objective

TRIFLECT proposes a motion-controlled, spin-selective SnV–cavity reflection interface. The priority question is not whether a numerical gate benchmark can be produced from assumed parameters. It is whether the complete physical chain can be measured on one identified cryogenic device:

**mechanical displacement -> optical cavity-frequency shift -> spin-conditioned complex reflection -> heralded spin-photon process.**

The repository has reduced-order models for each link and an evidence-gated package for the experimental data. The immediate gap is a research partner able to supply and independently review the device-specific optical, mechanical and process-tomography evidence.

## Requested partner capability

An ideal collaboration includes a diamond/SnV nanophotonics group with access to low-temperature confocal spectroscopy, cavity characterization and spin control, together with a quantum-optics/process-tomography lead. The partner should be able to review the actual sample and data rather than only provide generic published parameter values.

## Proposed work packages

### A. Sample and cryogenic optical characterization
- Identify the sample, fabrication run, SnV charge state, optical transitions, temperature, magnetic field and polarization basis.
- Measure the optical transition spectrum, homogeneous linewidth and spectral diffusion under the intended operating conditions.
- Measure cavity resonance, total and external loss, and emitter-cavity coupling using a documented fit model.
- Establish spin-selective transition strengths and selection rules for the chosen field/orientation.

### B. Motion-to-cavity calibration
- Measure actuator drive and actual displacement on the same sample, with traceable displacement calibration and standard uncertainties.
- Sweep cavity resonance against measured displacement and report the signed local slope (df_c/dx), residuals, linearity range, repeatability and hysteresis.
- State the conversion to probe-minus-cavity detuning explicitly. The sign is the negative of the cavity-frequency slope at fixed laser frequency.
- Compare the measured slope with an independently reviewed electromechanical/optomechanical calculation.

### C. Spin-conditioned optical reflection
- Measure phase-referenced complex reflected amplitudes for both prepared spin branches over the same probe-detuning range.
- Calibrate input/output ports, phase reference, polarization, detector response, background and drift.
- Report amplitude and phase uncertainty, raw data, calibration files and acquisition metadata.
- Compare with the single-sided cavity-QED model without treating literature cooperativity or extinction as a substitute for TRIFLECT data.

### D. Heralded single-node process tomography
- Freeze the single-node logical basis (spin (otimes) photon), target operation, accepted herald outcomes, feed-forward convention and leakage subspace before taking data.
- Acquire raw input-preparation / detector-outcome tomography counts and calibrated detector efficiencies.
- Reconstruct an outcome-resolved physical process, including computational Kraus operators and leakage effects.
- Bootstrap the raw counts and rerun the same physicality-constrained reconstruction for at least 100 replicates.
- Report conditional Choi/process overlap, state-independent CPTP average gate fidelity only if success is input independent, herald probability, leakage and uncertainty intervals separately.

## Data and review deliverables

A collaboration deliverable is complete when it includes:
1. Sample identity and chain-of-custody metadata.
2. Raw motion, cavity-sweep, complex-reflection and process-tomography files.
3. Calibration records and uncertainty/covariance budget.
4. Reconstruction code/version, fit residuals and at least 100 count-bootstrap process reconstructions.
5. SHA-256 hashes and the filled single-node validation configuration.
6. Two independent signed technical reviews from different affiliations—one covering cavity-QED/nanophotonics inputs and one covering the process reconstruction/uncertainty.

The repository validator is `tools/validate_single_node_package.py`; the input contract is `config/single_node_validation_template.json`; the technical protocol is `docs/SINGLE_NODE_DISTINCTIVE_MECHANISM_VALIDATION.md`.

## What this is not

Published SnV cavity and nanophotonic results provide external benchmarks only. They do not calibrate the TRIFLECT structure. Software passing CI is not a physical experiment, a measured TRIFLECT fidelity, fabrication authorization or evidence that a specific foundry process is ready.

## Suggested collaboration outcome

The first joint milestone should be a single-node, sample-specific dataset and process characterization—not a two-node entanglement demonstration. It should establish whether motion produces a resolvable and repeatable cavity shift, whether this shift creates reproducible spin-conditioned complex reflection, and whether the resulting heralded spin-photon channel has a process fidelity and success probability with defensible uncertainty.

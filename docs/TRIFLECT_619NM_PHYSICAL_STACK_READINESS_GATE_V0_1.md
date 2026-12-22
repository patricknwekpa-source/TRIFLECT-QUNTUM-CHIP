# TRIFLECT physical-stack and 619 nm optical-readiness gate v0.1

**Current disposition: BLOCKED — no sample-specific physical stack or 619 nm / 2–4 K material dataset has been supplied.**

This gate consolidates the existing physical-characterisation, nominal-versus-as-built stack, reviewed waveguide cross-section, material-property and process-PDK records. It is an evidence-status report, not an optical solver and not a fabrication release.

## Why a consolidated gate is needed

Several independent repository checks already exist:

- The physical-characterisation intake defines seven measurement packages and requires sample identity, raw data, instrument/method, calibration, uncertainty and reviewer provenance.
- The stack-gap register separates nominal design assumptions from as-built measurements.
- The as-built 3-D validator checks a reviewed sample stack, material values at the operating point, region geometry, emitter registration and port planes.
- The device cross-section validator checks a reviewed SiN cross-section and its optical input metadata.
- The material-property intake distinguishes unknown, reference-only and project-sample measurements.
- The process-PDK candidate register records candidates without silently selecting a process.

The new report evaluates those inputs together so a passing template-integrity check cannot be mistaken for a physically validated stack.

## Current 619 nm candidate — proposal only

The repository's existing waveguide starting point is a **300 nm wide × 120 nm high Si3N4 rectangle**. The MPB screening used assumed, lossless, wavelength-independent values of **n = 2.04 for Si3N4** and **n = 1.457 for SiO2**, in a symmetric SiO2 background.

That candidate is useful for reproducible numerical exploration. It is not a measured cross-section or a qualified process geometry. Its proposed substrate is unspecified, its cladding thicknesses are blank, and its optical-constant temperature is not established. The two core-guided candidates in the earlier survey also mean the result must not be called single-mode operation.

The readiness gate deliberately reports this file as PROPOSAL_ONLY_NOT_DEVICE_INPUT. It does not copy the proposal's n, k or geometry into the measured material table or as-built stack.

## What currently blocks readiness

The current repository state is expected to report:

| Evidence area | Current state |
|---|---|
| Physical-characterisation intake | Seven packages defined; none measured |
| P0 stack/interface, morphology and optical-constant packages | Not measured |
| As-built 3-D stack | Template incomplete; sample identity and measured regions absent |
| Reviewed SiN physical cross-section | Template only |
| Material-property rows | Five material entries remain UNKNOWN |
| DBR witness-coupon optical constants | No sample-linked rows |
| Physical stack topology | Not frozen |
| Process PDK | Candidate review only; no process selected |
| 619 nm waveguide | Simulation-screened proposal only |

The stack-gap register may pass its own integrity test while all physical modules remain unmeasured. That result means the unknowns are documented consistently; it does not mean the stack is complete.

## Acceptance rules

A material row counts toward the 619 nm optical-input gate only when it is explicitly marked MEASURED_PROJECT_SAMPLE and includes wavelength, temperature, film/process identity or crystal orientation, polarization/tensor basis, n, k, uncertainty and a traceable source. The sample measurement must be at 619 nm and within the project's 2–4 K target range. Literature and reference-only values are tracked separately and never satisfy this condition.

For the integrated material set, the initial gate expects data for Si3N4, SiO2, diamond, AlN and Ta2O5. The actual substrate material must be identified from the sample cross-section; the nominal silicon-handle assumption is not silently adopted as a measured substrate.

Every measured physical-characterisation package must retain the same sample identity and provenance. The as-built stack and reviewed cross-section are separate contracts; completing one does not imply the other is complete.

**MPB caveat:** the current reviewed-device MPB input contract requires lossless (k = 0) material inputs. A measured nonzero extinction coefficient must not be rounded to zero to satisfy that gate. Select a solver/model that supports the measured complex optical constants, or explicitly separate a lossless mode-screening approximation from an absorption-aware device model.

## Ordered evidence work

1. Record the physical sample, wafer/chip, fabrication run and controlled process revision.
2. Populate the stack/interface and SEM/AFM/FIB morphology packages from calibrated, sample-registered records. Resolve substrate/BOX, SiN core, oxide window, claddings, diamond membrane, diamond-to-SiN gap or bond layer, sidewalls and physical alignment.
3. Obtain same-process n and k data for the relevant films at 619 nm and the selected cryogenic operating temperature, with source data, calibration, uncertainty and validity range.
4. Populate device_cross_section_template.json and asbuilt_3d_stack_template.json only from those reviewed sample-specific datasets. Preserve the raw source files and dataset identifiers.
5. Complete the DBR witness-coupon, SnV spectroscopy, AlN/actuator and optical-port calibration records needed by the integrated stack.
6. After the input contracts pass, run mesh/domain-converged waveguide and full-stack electromagnetic models using boundary conditions and material models appropriate to the measured substrate, claddings, loss and anisotropy. Compare against independent measurements.
7. Resolve controlled process revision, layer semantics, mask polarity and process-owner DRC independently. These are later release gates, not a substitute for physical measurement.

## Run the gate

From the repository root:

    python tools/validate_619nm_device_readiness.py --output results/619nm_device_readiness/readiness.json
    python tests/verify_619nm_device_readiness.py

The validator returns exit code 2 when the project remains blocked. CI uses the --expect-blocked flag to assert that missing physical evidence continues to fail closed while still producing a machine-readable readiness report.

## Release boundary

This report never authorizes a device-specific solver run, foundry DRC sign-off, physical mask generation or fabrication. Passing this input-readiness gate would only establish that the reviewed inputs are ready for the next independent solver/review stage. Optical performance, fabrication readiness and physical-device operation remain separate claims requiring their own evidence.

# TRIFLECT parameter provenance register v0.1

**Status:** PROVENANCE INDEX ONLY — NOT MEASUREMENT DATA — NOT A PHYSICAL-SOLVER AUTHORIZATION.

## Purpose and scope

This register makes the evidence class and replacement requirements for the project's highest-impact numerical inputs explicit. It is a prioritized index, not an exhaustive inventory of every solver setting or every quantity appearing in a report.

The machine-readable register is `config/parameter_provenance_register_v0_1.json`. Each entry points to the authoritative field in its source configuration using a JSON Pointer. The validator compares the recorded value with that source field, so a configuration change that is not reflected in the register fails CI.

The current register covers 54 selected values from:

- `config/design_assumptions.json` — shared project targets, legacy DBR/waveguide inputs and link-budget assumptions.
- `config/integrated_virtual_system_assumptions.json` — synthetic AlN, SnV, two-node, detector and link-budget scenario inputs.
- `config/layer2_virtual_gate_benchmark_assumptions.json` — synthetic structural branches, transfer gain, coherence and ideal feed-forward.
- `config/virtual_gate_benchmark_assumptions.json` — generic illustrative CNOT/noise inputs, not a TRIFLECT native-gate specification.
- `config/literature_reference_benchmarks.json` — separately identified external reference values.

The register does not certify the scientific validity of an input, authenticate a paper, validate a sample, or infer that a number is applicable to a TRIFLECT device. It makes the declared source and limitations easier to inspect.

## Evidence classifications

| Classification | Meaning | Example |
|---|---|---|
| `PROJECT_DESIGN_TARGET` | A project operating target, not a verified sample condition. | 619 nm and 2–4 K target range. |
| `ANALYST_ASSUMPTION` | An explicit numerical assumption used in a baseline design or budget. | Legacy 300 nm × 120 nm SiN cross-section and 70% transfer factor. |
| `DERIVED_FROM_ASSUMED_INPUTS` | Arithmetic or a calculation whose upstream values are assumptions. | Quarter-wave layer thicknesses calculated from assumed indices. |
| `SYNTHETIC_SCENARIO` | Analyst-selected input used to exercise a virtual model. | SnV rates, AlN tensors/geometry, photon indistinguishability and spin-memory inputs in the integrated screen. |
| `LITERATURE_REFERENCE_ONLY` | A result or parameter reported by an external paper, retained with its source context. | Published diamond/SiN transfer estimates and an external SnV HOM visibility. |

No entry in this register is classified as MEASURED, DEVICE_VALIDATED or FABRICATION_APPROVED.

## Important distinctions in the current baseline

### Design targets are not operating records

The shared configuration uses 619 nm and a 2–4 K target range. Those values identify the intended operating region. They do not establish that a particular emitter, cavity, chip or sample has been operated or characterized there.

### The legacy waveguide and DBR inputs remain assumptions

The current baseline waveguide uses a rectangular 300 nm × 120 nm Si3N4 core, assumed real indices of 2.04 (core) and 1.457 (SiO2 cladding), and a homogeneous symmetric background. It is a reproducible screening geometry, not a confirmed device cross-section.

The 12-pair planar DBR scenario uses constant real indices of 1.457 (SiO2) and 2.12 (Ta2O5). The 106.2114 nm and 72.9953 nm quarter-wave thicknesses are calculated from the 619 nm target and those assumed indices. They are not measured coating thicknesses and do not include sample-specific dispersion, absorption, roughness or cryogenic material data.

### The 70% transfer value is a link-budget input

The 0.70 diamond-to-SiN transfer factor is inherited from a product-only link budget. It is not a Meep S-parameter result, not a measured insertion efficiency and not a validated prediction for the proposed TRIFLECT interface.

The literature register separately records the 94.4% zero-angle FDTD value and approximately 91% alignment estimate reported for the different Chen et al. diamond-QMC/SiN-PIC geometry. Those published values are not interchangeable with the project's 70% scenario or with a TRIFLECT device measurement. See [Chen et al. (2024)](https://arxiv.org/abs/2402.18057).

### Integrated quantum and AlN inputs are synthetic

The integrated virtual screen uses explicit scenario values for AlN actuator geometry/tensors, SnV cavity rates, spin-memory times, photon indistinguishability, transfer, detector efficiency and repetition rate. Those values exercise the model chain; they do not predict or establish the performance of an identified device.

Some virtual AlN tensor numbers are numerically similar to coefficients listed in the separate literature reference file. The integrated configuration still declares its tensor set and geometry to be synthetic. Numeric similarity does not establish adoption, film equivalence, a crystal-to-device coordinate transform, polarity, temperature applicability or calibration. The literature references are retained separately as references only.

The candidate two-node protocol also has synthetic source states, memory parameters, photon indistinguishability, accepted detector patterns and idealized feed-forward. Its virtual Bell-state fidelity and pair rate are not experimental tomography or a measured entanglement rate.

### Literature benchmarks preserve their own sample and method context

The external benchmark file intentionally distinguishes:

- Chen et al.'s design-simulated cavity Q from a representative fabricated-channel room-temperature Q measurement (and its stated uncertainty).
- Literature-reported transfer efficiency for the paper's particular diamond/SiN interface from the TRIFLECT link-budget assumption.
- AlN thin-film coefficient references from the synthetic integrated-model tensor set.
- A published remote SnV zero-delay HOM visibility (with uncertainty) from a fully specified TRIFLECT two-node protocol or a TRIFLECT Bell-state measurement.

The source metadata, original operating context and limitations live in `config/literature_reference_benchmarks.json`; source records for silica and process-dependent SiN optical-property literature live in `config/material_reference_sources.csv`. The latter references do not supply actual TRIFLECT film properties. In particular, the cited low-temperature silica data do not reach the project's 2–4 K target range, and the SiN sources describe process-dependent films.

## Inputs that remain unknown

The validator also checks `config/material_properties_template.csv`. Its five material rows (Si3N4, SiO2, AlN, diamond and Ta2O5) must remain `UNKNOWN`, with wavelength, temperature, film/crystal orientation, optical constants, tensor references, uncertainty and source fields blank until traceable, applicable device/process evidence is available.

This is an intentional fail-closed condition. Do not populate a template with a literature value merely to make a solver run. A literature value may be recorded separately as a benchmark after applicability review; it does not become a sample measurement.

## Updating the register

When a model input changes:

1. Update its authoritative configuration file.
2. Update the matching register entry's `value`, classification, applicability, limitations and replacement/review requirement.
3. For literature entries, preserve the reference identifier and URL and retain the original measurement/model context.
4. Do not change material-template rows from `UNKNOWN` unless traceable sample/process-specific evidence and qualified review are actually available.
5. Run the validator and regression tests.

Run from the repository root:

```bash
python tools/validate_parameter_provenance_register.py
python tests/verify_parameter_provenance_register.py
```

CI runs both checks in the `scientific-models` job. Negative tests confirm that stale values, unsupported MEASURED classifications, duplicate identifiers and unresolved source pointers are rejected.

## Evidence boundary

A matching JSON pointer proves only that the register accurately reflects the named repository configuration. It does not prove that the underlying parameter is correct, calibrated, applicable to the physical sample or independently reviewed.

All seven physical-characterization packages remain `NOT_MEASURED` in the current evidence baseline. The register creates no sample data, does not promote any analysis status, and does not authorize physical solvers, mask release or fabrication.

Related documents: [Evidence register](EVIDENCE_REGISTER.md) · [Material-property sourcing](MATERIAL_PROPERTY_SOURCING.md) · [Single-node experiment execution plan](TRIFLECT_SINGLE_NODE_EXPERIMENT_EXECUTION_PLAN_V0_1.md) · [Implementation and validation status](IMPLEMENTATION_AND_VALIDATION_STATUS.md).

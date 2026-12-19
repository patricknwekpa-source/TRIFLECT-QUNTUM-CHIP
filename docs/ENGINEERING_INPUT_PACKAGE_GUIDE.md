# TRIFLECT engineering input package guide

**Status:** intake specification; no device measurements or foundry approvals are implied.

This guide defines the evidence package needed to turn the five priority roadmap items into device-specific work. Keep original instrument exports and foundry files unchanged. Put derived or normalized copies in separate folders and record the transformation.

## Recommended folder structure

```text
engineering-input/
  README.md
  00_manifest/
    package_manifest.csv
    review_log.csv
  01_geometry/
    chip_drawing/
    nanobeam/
    cross_sections/
  02_snv_characterization/
    optical/
    spin_coherence/
    calibration/
  03_optical_materials/
    diamond/
    sin/
    interfaces/
  04_aln/
    material_certificates/
    tensor_data/
    device_measurements/
  05_foundry/
    pdk_reference/
    layer_map/
    process_rules/
    signoff_reports/
  06_validation/
    independent_comparisons/
    uncertainty/
```

Do not commit confidential foundry PDK files or restricted customer data to a public repository. Store them in an access-controlled location and commit only permitted metadata, hashes, and references.

## 1. Dimensioned chip and nanobeam drawings

Provide native CAD where permitted plus a neutral export (PDF/DXF/GDS/OASIS as appropriate). Include:
- units, coordinate origin, axis directions and revision;
- plan view and cross-sections with all critical dimensions and tolerances;
- layer/material stack, substrate, undercut, release, bonding and interfaces;
- nanobeam hole/slot geometry, taper, supports, thickness and intended emitter location;
- electrode, optical routing, alignment and packaging features;
- drawing owner, date, approval state and source revision.

A rendered image without scale, dimensions and revision is not sufficient for quantitative simulation.

## 2. SnV characterization and coherence

For each device/sample, provide a stable sample ID and measurement conditions:
- temperature, magnetic field vector, optical wavelength/frequency reference and calibration;
- optical spectra, linewidths, polarization/selection-rule characterization and collection configuration;
- T1, T2, echo/decoupling sequence details, fit model, raw traces and uncertainty;
- gate/control calibration, pulse shapes, duration, amplitude, detuning and calibration drift;
- leakage and crosstalk characterization where measured;
- instrument calibration records, acquisition dates, fit scripts and rejected-data policy.

Keep raw traces. A fitted scalar without its trace, fit method and uncertainty is not sufficient provenance.

## 3. Optical material measurements and source records

For diamond, SiN, oxide, bonding layers and other stack materials, provide wavelength- and temperature-dependent complex refractive index or permittivity, measurement method, sample identity, orientation, uncertainty and source files. Record whether each value is measured on the project sample, supplied by a vendor, or taken from literature. Literature values are references, not automatically project-device inputs.

## 4. AlN material characterization

Provide film/bulk identity, deposition/growth process, crystal orientation, thickness, composition/stoichiometry where available, residual stress and temperature. Supply device-frame piezoelectric, elastic, dielectric and photoelastic tensor data with units, coordinate conventions, provenance and uncertainty. Include electrode geometry, boundary conditions, drive waveform, thermal conditions and independent displacement/strain/optical-shift measurements for validation.

Do not rotate or substitute tensor values without documenting the coordinate transformation and its source.

## 5. Foundry PDK and process rules

Provide foundry/process name, PDK release/version, permitted layer map, design-rule documentation, supported GDS/OASIS version, required DRC/LVS decks and run instructions, waiver process and signoff authority. Respect license and confidentiality terms. If the PDK cannot be placed in this repository, provide an access-controlled reference and cryptographic hashes where allowed.

A home-built geometry check is not foundry DRC. A conceptual GDS is not mask-ready evidence. Do not describe a design as fabrication-ready until the authorized foundry flow and required approvals are complete.

## Manifest and provenance rules

For every file record:
- relative path or controlled-storage identifier;
- SHA-256 checksum, file size, format and units where applicable;
- sample/device/process ID and revision;
- source organization/instrument or publication;
- acquisition/issue date and operating temperature/wavelength where relevant;
- measured, vendor-supplied, literature-reference, simulated or derived classification;
- reviewer, review date and disposition.

Never overwrite raw source data. Version derived data and scripts separately. Keep uncertainty and calibration metadata attached to the values they qualify.

## Acceptance workflow

1. Intake and checksum the original files.
2. Check completeness, units, coordinate frames and applicability.
3. Have the relevant domain owner review the source and assumptions.
4. Convert only through versioned, tested import scripts.
5. Run schema validation and physics/numerical checks.
6. Execute the relevant simulation with recorded software revision and command.
7. Compare against an independent measurement or accepted reference where available.
8. Record pass, blocked or failed status with evidence links.

A missing input remains **BLOCKED**. A failed check remains **FAILED**. Neither may be silently replaced by a generic value.

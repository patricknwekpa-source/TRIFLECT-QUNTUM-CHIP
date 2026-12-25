# Configuration

## Shared source of truth

- `design_assumptions.json` is the shared source for the design wavelength, DBR stack/material assumptions, baseline SiN cross-section/material assumptions, link-budget factors, and v7/v8/MPB run settings.
- The v7 and v8 simulation scripts load this file directly and record its SHA-256 in each run summary and manifest.
- The MPB full-vector solver uses the shared wavelength, cross-section, core/cladding indices, mesh resolutions and transverse-supercell settings.
- The AlN first-order screen also loads the shared config and records its SHA-256, while its actuator-only geometry/tensor data remain in `aln_actuator_template.json`.

## Component-specific input templates

- `parameter_provenance_register_v0_1.json`: prioritized index of important design targets, analyst assumptions, derived values, synthetic scenarios and literature-only benchmarks. Run `python tools/validate_parameter_provenance_register.py` to check source-value consistency and ensure material-property rows remain UNKNOWN and blank. See [the provenance register guide](../docs/PARAMETER_PROVENANCE_REGISTER_V0_1.md).

- `material_properties_template.csv`: traceable n/k and material-tensor values, measurement conditions and uncertainty.
- `geometry_parameters_template.csv`: dimensioned device geometry and tolerance/provenance.
- `fabrication_parameters_template.json`: process/PDK, approved layer map and review gates.
- `diamond_cavity_template.json`: SnV nanobeam geometry input; deliberately incomplete.
- `aln_actuator_template.json`: orientation-specific AlN actuator input; deliberately incomplete.
- `sin_photonic_layout_template.json`: SiN test-layout geometry and layer mapping.
- `device_cross_section_template.json`: strict reviewed-device MPB input for top/bottom core widths, height, claddings, substrate, buffers, optical constants and provenance. It is intentionally blocked until a reviewed drawing and sourced values are supplied.
- `material_reference_sources.csv`: literature and standard reference datasets with their exact sample/process, wavelength and temperature scope. These are references only, not device inputs.

Component-specific inputs must not silently override shared wavelength or material assumptions. Any intentional override must be explicit, recorded in the run manifest and justified.

Run `python tools/validate_project_inputs.py` to check shared-config structure, sweep settings, arithmetic consistency and CSV template headers. Run `python tools/audit_material_inputs.py --expect-template` to confirm the measurement intake template does not contain invented optical values. Run `python tools/validate_device_cross_section.py --expect-blocked` to confirm the blank device template remains fail-closed. See [the device input guide](../docs/DEVICE_CROSS_SECTION_INPUT_GUIDE.md).

Unknown values should remain blank or null and be marked UNKNOWN. Do not invent values to make a simulation or geometry generator run.
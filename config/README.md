# Configuration

- `design_assumptions.json`: v7 legacy design inputs and model boundaries.
- `material_properties_template.csv`: traceable n/k and material-tensor values, measurement conditions and uncertainty.
- `geometry_parameters_template.csv`: dimensioned device geometry and tolerance/provenance.
- `fabrication_parameters_template.json`: process/PDK, approved layer map and review gates.
- `diamond_cavity_template.json`: SnV nanobeam geometry input; deliberately incomplete.
- `aln_actuator_template.json`: orientation-specific AlN actuator input; deliberately incomplete.
- `sin_photonic_layout_template.json`: SiN test-layout geometry and layer mapping.

Run `python tools/validate_project_inputs.py` to check the central assumptions file and template headers.

Unknown values should remain blank or null and be marked UNKNOWN. Do not invent values to make a simulation or geometry generator run.
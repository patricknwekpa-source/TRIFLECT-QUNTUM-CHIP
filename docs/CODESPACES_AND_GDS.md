# Running TRIFLECT in GitHub Codespaces

## Environment

The repository includes a Python 3.12 Codespaces container. It installs the scientific dependencies in `requirements.txt` and GDS/layout packages GDSTK and KLayout Python API from `requirements-codespace.txt`.

After a container rebuild, check the environment:

```bash
python --version
python -c "import numpy, scipy, matplotlib, gdstk, klayout.db; print('TRIFLECT environment OK')"
git status --short
```

Expected Python version: 3.12.x.

## Validate inputs and run simulations

```bash
python tools/validate_project_inputs.py
python simulations/triflect_v7_simulations.py
python simulations/triflect_v8_sensitivity_studies.py --mc-samples 2000
python verify.py
```

The input validator checks JSON/CSV structure and algebraic consistency. The v7/v8 simulations are simplified screening models; neither is a full-vector Maxwell solver or a quantum-entanglement simulation.

## Generate and inspect concept GDS

```bash
python gds/generate_concept_layout.py
python gds/validate_gds.py build/gds/TRIFLECT_CONCEPT_NOT_FOR_FABRICATION.gds

python gds/generate_integrated_concept.py
python gds/validate_integrated_concept.py build/gds/TRIFLECT_INTEGRATED_CONCEPT_NOT_FOR_FABRICATION.gds
```

The integrated layout contains a hierarchy for the source node, SnV cavity/DBR concept, diamond-to-SiN transfer block, SiN routing/beam-splitter concept, AlN tuning concept, partner node and detector interface. The shapes and links are annotation-only. The coordinates are not device dimensions and the connectors are not optical waveguides.

## Check the blocked design gates

```bash
python gds/check_fabrication_inputs.py
python tests/check_design_gates.py
```

The current templates intentionally contain unknown dimensions and no selected process. The checks should report that fabrication, AlN actuator calculation, nanobeam geometry generation and SiN component layout remain blocked. This is expected, not a test failure.

## Parameterized geometry tools

After you have actual, reviewed source geometry and process information, copy the relevant blank template to a new reviewed file and populate it:

- `config/sin_photonic_layout_template.json` for straight, S-bend and 2×2 MMI test geometry.
- `config/diamond_cavity_template.json` for a 2-D nanobeam plan-view hole pattern.
- `config/fabrication_parameters_template.json` for process/PDK, approved layer map and device review gates.
- `config/aln_actuator_template.json` for the first-order free-strain screening calculation.

Do not fill missing values by guesswork. The nanobeam geometry script is not a cavity solver. The AlN script is not a finite-element simulation and does not predict optical tuning.

## Physical mask requirements

Do not submit any current GDS to a foundry. A real mask requires:

- a named foundry or research fabrication process and PDK revision;
- an approved layer map and design-rule deck;
- physical cross-sections and dimensioned component geometry;
- sourced material optical and electromechanical properties;
- full-vector waveguide/cavity/interface analysis;
- process-specific DRC and connectivity/LVS review;
- packaging, alignment, thermal and cryogenic compatibility review.

A generic GDS read-back or geometry sanity check is not foundry sign-off.

## Returning run output for review

Include the exact command, terminal output, Python/package versions and repository commit SHA. Keep raw data separate from processed files. Run generated outputs under `build/` or a separate results directory; `build/` is excluded from Git.
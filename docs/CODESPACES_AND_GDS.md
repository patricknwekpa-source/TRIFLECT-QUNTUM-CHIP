# Running TRIFLECT in GitHub Codespaces

## What this environment is for

The repository includes a reproducible Python 3.12 Codespaces development container. It installs the existing numerical stack plus GDSTK and the KLayout Python API. Codespaces is a cloud-hosted development container; use its integrated terminal for commands. A larger Codespaces machine may be needed for heavier electromagnetic simulations, and compute/storage usage is subject to GitHub's quotas and billing.

## Create or rebuild your Codespace

1. Open [TRIFLECT-QUNTUM-CHIP](https://github.com/patricknwekpa-source/TRIFLECT-QUNTUM-CHIP).
2. Select **Code** → **Codespaces** → **Create codespace on main**.
3. The repository's `.devcontainer/devcontainer.json` selects Python 3.12 and installs `requirements.txt` plus `requirements-codespace.txt`.
4. If you already have a Codespace for this repository, use **Codespaces: Rebuild Container** from the VS Code Command Palette so the new configuration is applied.

## Check the environment

In the Codespaces integrated terminal run:

```bash
python --version
python -c "import numpy, scipy, matplotlib, gdstk, klayout.db; print('TRIFLECT environment OK')"
git status --short
```

Expected Python version: 3.12.x.

## Run the existing scientific screening models

```bash
python simulations/triflect_v7_simulations.py
python simulations/triflect_v8_sensitivity_studies.py --mc-samples 2000
python verify.py
```

The v7/v8 scripts are simplified first-order models, not a full-vector Maxwell solver or a quantum-entanglement simulation.

## Generate and inspect the conceptual GDS

```bash
python gds/generate_concept_layout.py
python gds/validate_gds.py build/gds/TRIFLECT_CONCEPT_NOT_FOR_FABRICATION.gds
```

The output is under `build/gds/`, which is ignored by Git. The GDS contains only annotation layers 100-103: subsystem boxes, schematic connectors and labels. The connectors are not optical waveguides. This file is explicitly **not for fabrication**.

For visual inspection, download the GDS from the Codespaces file explorer and open it in a local KLayout installation, or inspect its hierarchy/layers programmatically with the installed KLayout Python API.

## What is required for a real mask layout

Do not convert the conceptual diagram into a mask until the following are fixed:

- foundry/process or research-fab PDK and its design rules;
- actual SiN stack, thickness, width, sidewall angle, cladding and substrate;
- exact diamond nanobeam geometry and SnV position/orientation;
- diamond-to-SiN interface, gap and taper geometry;
- DBR coating stack and whether it is deposited/assembled separately;
- AlN film orientation, electrode layout, actuator geometry and clearances;
- alignment marks, keep-outs, die boundary, pads and packaging constraints.

Once those are supplied, a process-specific GDS can be generated, then checked with that PDK's DRC/LVS deck. A generic geometric sanity check is not foundry sign-off.

## Getting results back for review

After running commands, copy the terminal output here. If the run creates CSV/JSON/PNG/GDS files, upload the relevant outputs or commit them on a separate branch and share the branch link. Include the exact command, Python/package versions and the repository commit SHA so the run is reproducible.

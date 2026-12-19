# Running TRIFLECT in GitHub Codespaces

## Environment

The repository includes a Python 3.12 Codespaces container. It installs:
- scientific dependencies from `requirements.txt`;
- GDS/layout packages GDSTK and KLayout Python API from `requirements-codespace.txt`;
- the full-vector MPB solver through official PyMeep 1.36.0 from `requirements-fullwave.txt`.

After a container rebuild, check:

```bash
python --version
python -c "import numpy, scipy, matplotlib, gdstk, klayout.db, meep; from meep import mpb; print('TRIFLECT environment OK', meep.__version__, mpb.ModeSolver)"
git status --short
```

Expected Python version: 3.12.x.

## Validate inputs and run scalar models

```bash
python tools/validate_project_inputs.py
python simulations/triflect_v7_simulations.py
python simulations/triflect_v8_sensitivity_studies.py --mc-samples 2000
python verify.py
```

The v7/v8 scripts read shared parameters from `config/design_assumptions.json`. Each run records its SHA-256 hash in the result summary and manifest.

## Run the full-vector SiN eigenmode study

```bash
python simulations/mpb_sin_waveguide.py
python tests/verify_mpb_waveguide.py
```

The MPB script solves the two lowest fully-vectorial band branches at the configured design wavelength, repeats the solve across configured mesh resolutions and transverse supercell sizes, and writes mode CSV, summary JSON, run manifest, electric-field NPZ and vector-field plots. The initial two-band solve is not an exhaustive higher-order mode count to `results/mpb_full_vector_waveguide/`.

The current configuration deliberately labels the 300 nm x 120 nm rectangular core and constant Si3N4/SiO2 indices as legacy assumptions. The solver uses a symmetric homogeneous SiO2 background and does not include a real substrate, top-air interface, sidewall angle, material dispersion or absorption. This is a full-vector solution of that assumed cross-section, not a verified result for the eventual device.

## Generate and inspect conceptual GDS

```bash
python gds/generate_concept_layout.py
python gds/validate_gds.py build/gds/TRIFLECT_CONCEPT_NOT_FOR_FABRICATION.gds

python gds/generate_integrated_concept.py
python gds/validate_integrated_concept.py build/gds/TRIFLECT_INTEGRATED_CONCEPT_NOT_FOR_FABRICATION.gds

python gds/check_fabrication_inputs.py
python tests/check_design_gates.py
```

The integrated layout is an annotation-only hierarchy. Its blocks and links are not physical waveguides, cavities, electrodes or process masks.

## Parameterized component geometry and fabrication

Use the reviewed input templates for SiN test-layout, diamond nanobeam, AlN and fabrication settings. Do not fill missing values by guesswork. A real process mask requires a selected PDK, approved layer map/design rules, full device geometry and process-specific DRC/LVS review.

## Returning run output for review

Include the exact command, terminal output, Python/package versions and repository commit SHA. Keep raw data separate from processed files. GitHub Actions also uploads the full-vector result bundle as an artifact for each successful workflow run.

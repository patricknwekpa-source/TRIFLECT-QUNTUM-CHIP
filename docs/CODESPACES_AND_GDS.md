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
python tools/audit_material_inputs.py --expect-template
python simulations/triflect_v7_simulations.py
python simulations/triflect_v8_sensitivity_studies.py --mc-samples 2000
python verify.py
```

The v7/v8 scripts read shared parameters from `config/design_assumptions.json`. Each run records its SHA-256 hash in the result summary and manifest.

## Run the full-vector SiN eigenmode study

```bash
python simulations/mpb_sin_waveguide.py
python tests/verify_mpb_waveguide.py
python simulations/mpb_higher_order_survey.py
python tests/verify_mpb_higher_order.py
python simulations/analytic_slab_crosscheck.py
python tests/verify_analytic_slab_crosscheck.py
python tests/verify_device_cross_section_gate.py
```

The baseline MPB script solves the two lowest fully-vectorial branches and checks mesh/domain convergence. The higher-order survey evaluates sorted MPB frequency bands versus wavevector and refines roots at the target wavelength. Bands without a sampled sign change are recorded but are not proven absent outside the sampled range. The scalar slab cross-check separately computes the analytical symmetric 1-D TE0 bound and verifies the strip-mode indices lie below it. That is a plausibility check, not another full-vector solver.

The current configuration deliberately labels the 300 nm x 120 nm rectangular core and constant Si3N4/SiO2 indices as legacy assumptions. The solver uses a symmetric homogeneous SiO2 background and does not include a real substrate, top-air interface, sidewall angle, material dispersion or absorption. This is a full-vector solution of that assumed cross-section, not a verified result for the eventual device.

## Run the reviewed-device cross-section model

The blank template is supposed to fail normal validation. The test verifies this:

```bash
python tests/verify_device_cross_section_gate.py
```

Once a dimensioned drawing and material data at the actual operating point have been reviewed, copy `config/device_cross_section_template.json` to `config/device_cross_section_reviewed.json`, populate only sourced values, then run:

```bash
python tools/validate_device_cross_section.py --config config/device_cross_section_reviewed.json
python simulations/mpb_sin_device_waveguide.py --device-config config/device_cross_section_reviewed.json
```

The device solver supports a trapezoidal core described by top/bottom widths, a distinct bottom-cladding layer, top cladding, substrate and numerical buffers. It rejects nonzero `k_imag` because this MPB workflow is lossless. Its substrate is a finite computational region and possible substrate radiation channels are flagged; the calculation is not an open-boundary substrate-loss solution. See [the input guide](DEVICE_CROSS_SECTION_INPUT_GUIDE.md).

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

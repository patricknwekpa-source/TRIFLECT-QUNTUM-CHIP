# GDS and layout

## GDS generators

- `generate_concept_layout.py` — original three-block functional diagram.
- `generate_integrated_concept.py` — hierarchical subsystem map: source node, diamond cavity/DBR, diamond-to-SiN transfer, SiN routing/beam-splitter concept, AlN tuner concept, partner node and detector interface.
- `generate_dimensioned_cavity_layout.py` — dimensioned 2-D SnV cavity component preview sourced from the canonical nominal cavity configuration; logical layers only and NOT_FOR_FABRICATION.
- `validate_integrated_concept.py` — reads back hierarchy, references, layer IDs, bounding box and the not-for-fabrication manifest.

## Parameter-gated component geometry

- `generate_sin_photonic_test_layout.py` — generates straight, S-bend and 2×2 MMI plan-view geometry only after process and layout inputs are provided.
- `generate_sin200_candidate_test_fixture.py` — creates separate test-only LF (203/0) and DF (204/0) SiN200 geometry fixtures for independent source-rule screening; never use as a TRIFLECT production mask.
- `generate_nanobeam_pattern.py` — generates a 2-D nanobeam hole pattern only after a complete, reviewed geometry file is supplied.
- `check_fabrication_inputs.py` — fail-closed checker for process/PDK and engineering review inputs.

## Commands

```bash
python gds/generate_concept_layout.py
python gds/validate_gds.py build/gds/TRIFLECT_CONCEPT_NOT_FOR_FABRICATION.gds

python gds/generate_integrated_concept.py
python gds/validate_integrated_concept.py build/gds/TRIFLECT_INTEGRATED_CONCEPT_NOT_FOR_FABRICATION.gds

python gds/generate_dimensioned_cavity_layout.py
python tests/verify_dimensioned_cavity_layout.py

python gds/check_fabrication_inputs.py
python tests/check_design_gates.py
```

## Current fabrication status

The integrated diagram uses annotation layers 100–103 only. Its blocks and connectors are schematic, not physical component polygons. No foundry mask layout exists.

The new cavity component preview is dimensioned but still uses logical layer IDs and a nominal, unreviewed source config. It is not a physical mask or a foundry process layout. A real fabrication GDS requires a named process/PDK, approved layer map and DRC deck, complete physical cross-sections and dimensions, material data, reviewed photonic/cavity/interface designs and process-specific DRC/connectivity review. Do not submit any current GDS output to a fabrication facility. See `docs/DIMENSIONED_COMPONENT_LAYOUT_V0_1.md` and `config/photonic_process_binding_template_v0_1.json`.

## SiN200 candidate PDK test fixture

See `docs/SIN200_MINIMAL_TEST_LAYOUT_2026-12-22.md` for a reproducible, two-variant GDS fixture and independent source-rule screening. The LF and DF variants are mutually exclusive and remain test files only. They do not confirm the foundry field convention, run the proprietary DRC, or assign production layers. CI publishes the temporary binary GDSs as a 30-day artifact; the repository retains only the generator, test and manifest source.

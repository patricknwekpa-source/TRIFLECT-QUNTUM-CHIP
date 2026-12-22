# GDS and layout

## GDS generators

- `generate_concept_layout.py` — original three-block functional diagram.
- `generate_integrated_concept.py` — hierarchical subsystem map: source node, diamond cavity/DBR, diamond-to-SiN transfer, SiN routing/beam-splitter concept, AlN tuner concept, partner node and detector interface.
- `generate_dimensioned_cavity_layout.py` — dimensioned 2-D SnV cavity component preview sourced from the canonical nominal cavity configuration; logical layers only and NOT_FOR_FABRICATION.
- `validate_integrated_concept.py` — reads back hierarchy, references, layer IDs, bounding box and the not-for-fabrication manifest.

## Parameter-gated component geometry

- `generate_sin_photonic_test_layout.py` — generates straight, S-bend and 2×2 MMI plan-view geometry only after process and layout inputs are provided.
- `generate_sin200_candidate_test_fixture.py` — creates per-layer isolation fixtures for independent 203/0 and 204/0 source-rule checks.
- `generate_sin200_combined_layer_component.py` — reconstructs a published 638 nm SiN200 rectangular grating component with 203/0 core geometry and 204/0 etched trenches in one test-only GDS cell.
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

See `docs/SIN200_MINIMAL_TEST_LAYOUT_2026-12-22.md` for a reproducible, two-variant GDS fixture and independent source-rule screening. The LF and DF files are per-layer isolation fixtures, not mutually exclusive process choices. The combined-layer reference component is a separate 638 nm reconstruction using both layers in one cell. These tests do not confirm field polarity, run the proprietary DRC, or assign production layers. CI publishes the temporary binary GDSs as a 30-day artifact; the repository retains only the generator, test and manifest source.


## Combined-layer SiN200 reference component

See docs/SIN200_COMBINED_LAYER_REFERENCE_COMPONENT_2026-12-22.md for a reconstructed 638 nm rectangular grating-coupler component based on the public CORNERSTONE/cspdk source recipe. It combines the NITRIDE core/taper/slab (203/0) with 30 NITRIDE_ETCH trenches (204/0) in one cell. The regression checks GDS readback, numeric geometry, grid and the NITRIDE-minus-ETCH Boolean layer-stack semantics. The resulting file is a software test fixture only; no production process binding or fabrication authorization is implied.


## Pinned reference-GDS comparison

The CI regression downloads the 638 nm SiN200 reference GDS from a pinned gdsfactory/cspdk commit, verifies its Git blob SHA-1 and compares the merged regions on 203/0 and 204/0 against the reconstructed component. The upstream binary is used temporarily and is not copied into the TRIFLECT repository; CI retains only a machine-readable comparison report. See docs/SIN200_COMBINED_LAYER_REFERENCE_COMPONENT_2026-12-22.md.

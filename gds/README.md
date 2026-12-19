# GDS and layout

## GDS generators

- `generate_concept_layout.py` — original three-block functional diagram.
- `generate_integrated_concept.py` — hierarchical subsystem map: source node, diamond cavity/DBR, diamond-to-SiN transfer, SiN routing/beam-splitter concept, AlN tuner concept, partner node and detector interface.
- `validate_integrated_concept.py` — reads back hierarchy, references, layer IDs, bounding box and the not-for-fabrication manifest.

## Parameter-gated component geometry

- `generate_sin_photonic_test_layout.py` — generates straight, S-bend and 2×2 MMI plan-view geometry only after process and layout inputs are provided.
- `generate_nanobeam_pattern.py` — generates a 2-D nanobeam hole pattern only after a complete, reviewed geometry file is supplied.
- `check_fabrication_inputs.py` — fail-closed checker for process/PDK and engineering review inputs.

## Commands

```bash
python gds/generate_concept_layout.py
python gds/validate_gds.py build/gds/TRIFLECT_CONCEPT_NOT_FOR_FABRICATION.gds

python gds/generate_integrated_concept.py
python gds/validate_integrated_concept.py build/gds/TRIFLECT_INTEGRATED_CONCEPT_NOT_FOR_FABRICATION.gds

python gds/check_fabrication_inputs.py
python tests/check_design_gates.py
```

## Current fabrication status

The integrated diagram uses annotation layers 100–103 only. Its blocks and connectors are schematic, not physical component polygons. No foundry mask layout exists.

A real fabrication GDS requires a named process/PDK, approved layer map and DRC deck, complete physical cross-sections and dimensions, material data, reviewed photonic/cavity/interface designs and process-specific DRC/LVS. Do not submit any current GDS output to a fabrication facility.
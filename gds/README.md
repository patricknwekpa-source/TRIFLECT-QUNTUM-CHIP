# GDS and layout

## Current status

This directory now contains a **conceptual GDS generator**, not a fabrication layout.

- `layout_parameters_concept.json` places three functional subsystem blocks on a schematic die canvas.
- `layout_layers.json` reserves layers 100–103 for visual annotations only.
- `generate_concept_layout.py` generates a hierarchical GDSII diagram.
- `validate_gds.py` reads the GDS back and verifies cells, layers and bounding boxes.

The generated GDS uses only annotation layers 100–103. It deliberately does not encode foundry mask layers, waveguide widths, cavity hole patterns, DBR coating geometry, AlN electrodes or any process-specific features.

## Generate and validate in Codespaces

```bash
python gds/generate_concept_layout.py
python gds/validate_gds.py build/gds/TRIFLECT_CONCEPT_NOT_FOR_FABRICATION.gds
```

The output is placed in `build/gds/`, which is ignored by Git. This diagram is useful for checking repository CAD tooling and showing the functional architecture. It is not a layout for fabrication and must not be submitted to a foundry.

A physical mask layout requires a selected process/PDK, dimensioned geometry, material stack, layer map, design rules and DRC/LVS sign-off. The current unknown geometry must not be filled with guessed dimensions.
# TRIFLECT v0.2 design-intent package

**DESIGN INTENT ONLY — NOT FOR FABRICATION.**

This folder contains the reproducible builder and display-placement inputs for the nominal v0.2 design-intent export. The builder reads the canonical repository JSON files, checks their Git blob SHA-1 values against the recorded baseline, and produces the requested dossier, GDSII, plan-view SVG/PNG, parameter traceability CSV, JSON sidecar, export manifest, and ZIP bundle.

## Build locally

From the repository root:

```bash
python -m pip install gdstk matplotlib reportlab
python design_intent/v0_2/build_triflect_design_intent.py
```

The generated files are written beside this README. CI runs the same builder and publishes all nine requested deliverables as the artifact named `triflect-design-intent-v0.2`.

## Traceability and release boundary

Nominal parameter values are read from the source JSON files and tied to JSON pointers in the CSV. Source inputs are pinned by immutable Git blob SHA-1. New XY component placements and the DBR rim reservation are explicitly display-only assumptions.

The GDS logical layers are not a foundry layer map. The 188 nm cavity membrane and 201 nm diamond transfer-guide model remain separate. The SiN200 grating/loopback/MMI reference geometries are 638 nm references, not validation at the 619 nm project target.

No process PDK, mask polarity, foundry DRC, optical performance sign-off, physical mask generation, or fabrication authorization is provided.

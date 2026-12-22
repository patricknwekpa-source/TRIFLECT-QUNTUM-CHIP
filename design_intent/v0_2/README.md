# TRIFLECT v0.2 design-intent package

**DESIGN INTENT ONLY — NOT FOR FABRICATION.**

This folder contains the reproducible builder and display-placement inputs for the nominal v0.2 design-intent export. The builder reads the canonical repository JSON files, checks their Git blob SHA-1 values against the recorded baseline, and produces the dossier, GDSII, plan-view SVG/PNG, parameter traceability CSV, JSON sidecar, export manifest, and ZIP bundle.

## Build locally

From the repository root:

```bash
python -m pip install gdstk matplotlib reportlab
python design_intent/v0_2/build_triflect_design_intent.py
```

The generated files are written beside this README. CI runs the same builder and publishes all nine requested deliverables as the artifact named `triflect-design-intent-v0.2`.

## What the export checks

- Canonical source JSON inputs match their pinned Git blob IDs.
- The GDS is written and re-opened with gdstk; expected cells and source geometry inventories are checked.
- The plan-view drawing uses numbered component callouts and a separate component key. The builder checks that component-key text stays inside its panel and that the key labels do not overlap.
- The manifest records SHA-256 hashes for generated outputs and separates checks that passed from engineering evidence that this export does not establish.

The plan-view layout check is a presentation-layout check only. It does not validate geometry against a process, confirm physical component registration, or perform foundry DRC.

## Traceability and release boundary

Nominal parameter values are read from the source JSON files and tied to JSON pointers in the CSV. Source inputs are pinned by immutable Git blob SHA-1. New XY component placements and the DBR rim reservation are explicitly display-only assumptions.

The GDS logical layers are not a foundry layer map. The 188 nm cavity membrane and 201 nm diamond transfer-guide model remain separate. The SiN200 grating/loopback/MMI reference geometries are 638 nm references, not validation at the 619 nm project target.

This package does **not** establish a calibrated three-dimensional stack, sample-specific metrology, optical performance at 619 nm and 2–4 K, measured thermal or actuator response, experimental gate performance, foundry DRC, mask polarity, or fabrication authorization.

No process PDK, foundry layer map, mask polarity, process DRC, optical performance sign-off, physical mask generation, or fabrication authorization is provided.

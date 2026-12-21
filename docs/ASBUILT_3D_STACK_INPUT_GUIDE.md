# TRIFLECT as-built 3-D stack input guide

**Status: input schema and consistency validator implemented; no as-built sample geometry has been supplied.**

Entry point: `tools/validate_asbuilt_3d_stack.py`  
Template: `config/asbuilt_3d_stack_template.json`

## Purpose

The contract records a single sample's coordinate-registered stack regions, material optical constants at the operating wavelength/temperature, SnV emitter coordinate/dipole, optical port planes and provenance. It is separate from the nominal v0.2 engineering assumptions and is not populated by copying those assumptions.

Required component roles are substrate, buried oxide, SiN waveguide, diamond membrane, AlN actuator, DBR layer and electrode. Multiple regions may share a material ID. Every region is an axis-aligned bounding box with an evidence/source dataset ID. Optical n and k values include standard uncertainties and exact operating-point registration.

The validator checks sample/process identity, unique region IDs, positive dimensions, material references, finite n/k and uncertainties, wavelength/temperature match, required roles, unapproved region overlap, emitter inclusion in a diamond region, unit dipole and ordered port planes.

## Run

```bash
python tools/validate_asbuilt_3d_stack.py --config config/asbuilt_3d_stack_reviewed.json
```

The template is intentionally blocked. Synthetic unit tests check the validator only; they do not supply physical device values.

## Geometry boundary

The current contract records axis-aligned region envelopes. It does not yet create an unstructured mesh or encode every nanobeam hole, sidewall, roughness map, arbitrary etched-window profile, curved feature or electrode polygon. Such features must be retained in the originating metrology/CAD dataset and added to a reviewed mesh/geometry export before a full device-level solver run. The validator output is not a solver-convergence report.

Every optical constant must describe the actual sample/process at the exact model wavelength and temperature. A room-temperature material value cannot be relabelled as a cryogenic value. Source file hashes, measurement uncertainty, registration and qualified reviewer acceptance remain necessary.

## Release boundary

Passing validation does not establish scientific correctness, full-stack Meep accuracy, foundry rule compliance, DRC/LVS, fabrication readiness or permission to fabricate. The file is an as-built engineering evidence contract. `fabrication_authorized` must remain false in this workflow.

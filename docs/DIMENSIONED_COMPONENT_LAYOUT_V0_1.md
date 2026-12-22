# TRIFLECT dimensioned component layout v0.1

**Disposition:** research geometry preview — **NOT FOR FABRICATION**  
**Input:** `config/diamond_cavity_nominal_v0_2.json`  
**Generator:** `gds/generate_dimensioned_cavity_layout.py`  
**Independent layout read-back:** KLayout Python API

## What this increment delivers

The first GDS component is the nominal SnV diamond nanobeam cavity in a 2-D plan view. The generator reads the existing canonical cavity input directly; it does not retype dimensions or reconstruct the nonuniform hole array from a single approximate pitch.

The output includes:
- the perforated main nanobeam section;
- the finite-width output taper;
- the nominal diamond anchor neck and pad;
- the explicit per-hole centre/radius array;
- an annotation-only nominal SnV marker.

The source configuration provides the 188 nm membrane thickness as metadata. A 2-D GDS cannot represent that vertical dimension, the support pedestal, substrate, cladding, sidewall profile or the hybrid device stack.

## Geometry and evidence handling

The GDS is constructed in micrometres from `config/diamond_cavity_nominal_v0_2.json`. The sidecar manifest records the source file SHA-256, component dimensions, hole count and geometry limitations.

The current nominal cavity records:
- 619 nm target wavelength;
- 261.25 nm beam width;
- 188 nm membrane thickness;
- 16.61681 µm total beam length;
- 35 explicitly positioned holes, with individually specified radii;
- a single-sided output taper and nominal anchor geometry.

These are **nominal research-design values**, not measured device dimensions, an approved process specification or a complete fabrication design. The geometry source itself has `geometry_reviewed=false`; the generator preserves that state in its manifest.

## Logical layers are not process layers

The current GDS uses internal logical roles:
- `1/0`: hole/etch feature geometry;
- `2/0`: diamond plan-view material outline;
- `100/0`: labels and annotations.

These identifiers are placeholders for software organisation. They are not a foundry layer map. Mask polarity, process bias, minimum feature size, minimum space, grid, overlay, etch strategy and process-specific enclosures are not assigned.

The layout validator checks internal consistency only: positive finite dimensions, sorted and contained holes, non-overlapping hole features, beam/taper continuity, anchor geometry and the relationship to the nominal emitter projection. KLayout independently reopens the GDS and checks the expected cells and layer contents.

## What is deliberately not represented

This component layout is not the hybrid chip layout. It does not yet include a physical SiN routing network, the diamond-to-SiN transfer region, an AlN actuator/electrode layout, a DBR mask, optical ports, alignment marks, package geometry or two-node routing.

The repository contains two different SiN geometrical references that must stay separate until the interface design is resolved:
1. the 300 nm × 120 nm proposal in `config/proposed_sin_waveguide_619nm_v1.json`, based on a legacy straight-guide eigenmode screen with unmeasured lossless optical constants and incomplete substrate/cladding stack;
2. the diamond-to-SiN transfer model in `config/diamond_sin_transfer_nominal_v0_2.json`, which uses a 100 nm SiN thickness and a width varying from a 10 nm tip to a 1 µm access guide in an idealised coupler model.

They describe different model scopes. The existing files do not establish that both geometries can be fabricated together or that either is the selected process cross-section.

## Reproduction

From the repository root:

```bash
python gds/generate_dimensioned_cavity_layout.py
python tests/verify_dimensioned_cavity_layout.py
```

The CI test independently reads the GDS with both gdstk and KLayout. A passing test means the dimensioned research geometry is internally consistent and readable; it does not mean process DRC, optical verification, connectivity LVS or fabrication release has passed.

## Next process-aware gate

Before converting logical layers to real mask layers, add a controlled process/PDK binding that identifies:
- the fabrication facility, process name and revision;
- the official PDK release and its immutable source/hash;
- the approved layer map and mask polarity;
- the design-rule deck, database grid, minimum width/space/radius and enclosure rules;
- the material stack and etch/deposition definitions;
- process-owner and independent engineering review records.

Until those inputs exist, the output filename and manifest remain explicitly marked NOT_FOR_FABRICATION. No generic CMOS rule deck or arbitrary layer numbers may be substituted.

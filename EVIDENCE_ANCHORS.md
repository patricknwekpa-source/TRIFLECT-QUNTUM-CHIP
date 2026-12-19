# Evidence anchors: literature context vs TRIFLECT model outputs

This file separates external scientific context from calculations performed for TRIFLECT and matters not yet demonstrated.

## A. External literature context

The papers listed in docs/REFERENCES.md report results on their own platforms and samples. They are context and model inputs only, not measurements of a TRIFLECT device.

- SnV optical and spin properties have been studied in diamond at cryogenic temperatures.
- Remote two-photon interference between distinct SnV centres has been reported in the literature cited in v7.
- Piezo-optomechanical AlN actuators integrated with SiN photonics have published precedent.
- SiO2/Ta2O5 dielectric mirrors are an established multilayer optical design.

## B. Reproduced first-order calculations

| Calculation | Result | Model scope |
|---|---:|---|
| 12-pair DBR reflectance at 619 nm | 99.9702% | Normal-incidence, lossless, planar transfer matrix; constant indices |
| SiO2 quarter-wave thickness | 106.21 nm | Derived from 619 nm and n = 1.457 |
| Ta2O5 quarter-wave thickness | 73.00 nm | Derived from 619 nm and n = 2.12 |
| SiN scalar vertical effective index | 1.7101 | 1-D scalar TE slab approximation |
| SiN lateral EIM effective index at 300 nm width | 1.6109 | Scalar effective-index approximation |
| Lateral bound-mode count at 300 nm width | 1 | Scalar approximation only; not full-vector qualification |
| Option A stage-product audit | about 7.58% | Arithmetic using listed v6 assumptions |
| Option B product-only estimate | about 0.80% | Arithmetic using v6 factors and ideal 50% projection |

## C. Not yet simulated or measured

- SnV nanobeam resonance, Q, mode volume, Purcell factor and emitter-cavity coupling.
- Full-vector SiN modes, bend loss, propagation loss, polarisation families and coupling response.
- Diamond-to-SiN taper transfer efficiency.
- AlN tuning range, hysteresis, linewidth broadening and cryogenic performance on the proposed stack.
- Full photon-wavepacket overlap and detector/time-tag model.
- Conditional two-spin state, heralding probability, entanglement witness and fidelity.
- Thermal, magnetic, packaging, alignment, assembly and process-yield behaviour.
- Any fabricated TRIFLECT device or project-device measurement.

## D. Interpretation rule

A model output establishes only what follows from its equations and stated inputs. It does not establish that those assumptions match a physical device. Every future result must state provenance, model class, input values, uncertainty and validation status.
# Shared diamond film candidate

Carry [193 nm](../design/shared_diamond_candidate.json) into interface review. The [reference design](NOMINAL_INTEGRATION_DESIGN_V0_2.md) retains its distinct 188 nm cavity and 201 nm transfer thicknesses. A shared film removes the nominal 13 nm vertical step. It leaves a separate lateral transition between the 50 nm cavity output tip and 260 nm transfer input. The two taper descriptions need a common coordinate frame and a continuous width profile before treating them as a connected optical path.

## Optical screening at 619 nm

| Shared thickness | Cavity effective index change vs 188 nm | Transfer effective index change vs 201 nm |
|---|---:|---:|
| 188 nm | 0 | −0.8020% |
| 193 nm | +0.4358% | −0.4821% |
| 194 nm | +0.5203% | −0.4199% |
| 201 nm | +1.0870% | 0 |

For each integer thickness from 188 through 201 nm, minimize the larger absolute relative index change, weighting the two sections equally. The same choice wins after taking the worst value over a ±2 nm neighborhood (191–195 nm for this candidate). Worst change then reaches 0.6083%. Only candidates with a full neighborhood inside the sweep are eligible for that comparison. The perturbation is an exploratory assumption. No foundry tolerance or acceptable phase error has been established.

The scalar vertical TE equation uses a centered second difference for the transverse derivative plus k₀² n², selecting the largest eigenvalue β². The cavity surrogate is a uniform air-clad diamond slab. The transfer surrogate places diamond directly on 100 nm SiN over silica with air above. The calculation uses room-temperature proxy indices, a common lower diamond face, 900 nm exterior padding and cell-centered samples. The squared normalized field overlap compares each section with its own reference. It cannot establish transmission across the interface.

The 1 nm and 0.5 nm meshes agree on the ranking. Independent air-clad dispersion and increased padding checks cover 188, 193 and 201 nm. Run `python simulations/diamond_screen.py` then `python tests/verify_diamond_screen.py`. [All 14 comparisons](../results/diamond_screen/synthetic.csv).

## Unresolved physical checks

Define the lateral junction, support geometry, crystal orientation and emitter depth relative to the new surfaces. Obtain same-process cryogenic optical constants and measured interface gap. After input review, compare full-vector cavity resonance, Q, mode volume and taper transmission with converged boundaries and mesh. Revisit mechanical strain and fabrication rules before changing the nominal stack. This reduced screen supplies no gate fidelity, fabrication release or experimental validation.

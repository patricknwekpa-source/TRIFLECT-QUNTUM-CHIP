# Layer-coupled logical gate: Layer 2 motion reflected at Layer 1

## Relation to the direct controlled-reflection gate model

The direct physics-linked implementation is now [LAYER2_CONTROLLED_REFLECTION_GATE.md](LAYER2_CONTROLLED_REFLECTION_GATE.md), with code in `simulations/layer2_controlled_reflection_gate.py`. That module takes the two Layer 2 logical basis trajectories and computes the Layer 1 SnV spin-branch reflection amplitudes from the cavity-QED input-output equation, then builds the four entries of the 4x4 two-qubit controlled-reflection operation. It also includes measured structural-branch coherence visibility.

The more general model documented below remains useful when a full spin-conditioned 4x4 accepted-reflection Kraus response has already been obtained from a higher-fidelity multi-mode, multi-level, time-dependent simulation or experiment. It composes those supplied logical operators along a Layer 2 trajectory. The direct cavity-linked model is the reduced-order derivation path; the general matrix-input model is the extension point for more complete physics.

## Purpose

This model implements the control principle described for TRIFLECT: the gate is driven by the structural/motional state of **Layer 2**, and that controlled state changes the effective response of **Layer 1**. The logical operation is derived from the resulting sequence of Layer 1 reflected interactions; it is not inserted as an unrelated ideal gate.

The current architecture note identifies Layer 2 as the source SnV spin node, Layer 3 as the photonic interconnect, and Layer 1 as the partner SnV spin node with its DBR/cavity reflection interface. Layer 3 or another control path may mediate the response from Layer 2 to Layer 1. The model therefore requires a calibrated transfer relation instead of assuming that physically separated structures are mechanically joined.

## Implemented control chain

For each ordered interaction slot j:

1. **Layer 2 control:** supply the generalized structural/motional coordinate q2[j] (the current implementation uses one coordinate in nm).
2. **Interlayer transfer:** map that coordinate onto the Layer 1 deformation coordinate using the reviewed calibration:

   q1[j] = gain_21 * q2[j] + offset_1

3. **Layer 1 reflection:** interpolate the measured or independently validated spin-conditioned accepted-reflection Kraus operator K1(q1[j]) from the Layer 1 response table.
4. **Logical operation:** compose the accepted reflected interactions in their physical order:

   K_gate = K1(q1[N]) ... K1(q1[2]) K1(q1[1])

Because the matrices need not commute, changing the Layer 2 movement sequence can change the logical operation even when the same set of structural positions is visited in a different order.

## What the Layer 1 response matrix must mean

Each tabulated 4x4 complex matrix is the computational-spin Kraus operator for the selected accepted reflected optical branch. It must already include the chosen optical preparation, spin-conditioned Layer 1 scattering, output-mode selection or detector projection, and feed-forward into one common logical frame.

**A bare DBR reflectance, mirror phase, or scalar optical transmission is not enough.** Those are component responses; they do not by themselves establish a logical two-qubit operation. The matrix must describe how the selected optical interaction acts on the logical spin basis.

Each accepted-branch operator must be a contraction: K†K <= I. The residual effect I - K_gate†K_gate is the combined rejected/no-herald branch in this first reduced model.

## Fidelity and success metrics

For the composed operation K = K_gate, target logical unitary U, and computational dimension d = 4, the accepted-reflection effect is E = K†K. The report gives:

- accepted-reflection probability for a maximally mixed logical input: Tr(E)/4;
- exact eigenvalue range of E, which gives the minimum and maximum success probability over pure logical inputs;
- conditional normalized-Choi process overlap against the reviewed target;
- success-weighted average gate fidelity among accepted reflected events;
- standard CPTP average gate fidelity **only when** E = pI, so the success probability is input-state independent.

If success depends on the input state, the model leaves the standard CPTP average-gate-fidelity field null and reports the success-weighted metric instead. It does not disguise a postselected, input-dependent operation as a deterministic gate.

## Required physical inputs

The blank [layer-coupled gate template](../config/layer_coupled_gate_template.json) is intentionally blocked. A separate reviewed input package needs:

- the Layer 2 structural/motional coordinate sequence and its physical definition;
- the calibrated transfer from that Layer 2 coordinate to the Layer 1 deformation coordinate, including the actual mediating path (for example, an actuator/control path or Layer 3 photonic response);
- Layer 1 spin-conditioned reflected-branch 4x4 operators over a measured/simulated deformation grid;
- the logical target gate and common logical basis convention;
- optical preparation, accepted output/detection branch and feed-forward definition;
- device/sample identifiers, wavelength, temperature, magnetic/drive operating point, calibration provenance, uncertainty and independent review.

The Layer 1 response grid is interpolated only inside its supplied range. Extrapolation is rejected. Every interpolated operator is rechecked for K†K <= I.

## Scope and limitations of this first implementation

This is a reduced-order **control-to-gate composition model**, not a replacement for the underlying mechanical finite-element, piezoelectric, full-vector Maxwell, cavity-QED, or detector-level quantum simulation. The supplied interlayer transfer and Layer 1 operators must come from those reviewed calculations or measurements.

The first version supports one accepted reflection branch and a four-dimensional computational subspace. It does not separately model leakage levels, several accepted detector outcomes, spin decoherence during motion, photon distinguishability, time-dependent optical wavepackets, dark counts, or multiple unresolved environmental modes. When those effects matter, populate the existing outcome-resolved heralded-gate model with the full set of detector-conditioned computational Kraus operators and leakage effects.

Synthetic tests demonstrate only the control mapping, matrix composition, success-probability accounting and fail-closed validation. They are not TRIFLECT device predictions and do not produce a physical gate-fidelity percentage.

## Run

The default template is expected to remain blocked:

```bash
python simulations/layer_coupled_gate.py --expect-blocked
python tests/verify_layer_coupled_gate.py
```

After reviewed physical inputs are available, copy the template to a separate reviewed file, populate it with traceable data, complete its review fields and run:

```bash
python simulations/layer_coupled_gate.py --config config/layer_coupled_gate_reviewed.json
```

# 04 — Spin-photon quantum protocol

## Model and validation status

The current repository contains executable spin-photon and two-node modelling infrastructure, including:
- spin-photon state construction and outcome-resolved heralding;
- two-photon interference and conditional two-spin-state calculations;
- virtual integrated link-budget and sensitivity screens;
- a fail-closed single-node evidence package for motion-to-detuning, spin-conditioned complex reflection and heralded-process validation.

These are software and theoretical capabilities, not a completed experimental protocol. The precise SnV transition, optical encoding, pulse sequence, accepted detector patterns, calibrated optical transfer, detector POVMs and device-specific noise parameters still need to be frozen and independently reviewed.

## Primary research route: two-photon interference

The two-node route remains a candidate: two SnV spin nodes generate spin-correlated photons that interfere at a common beamsplitter, with selected detection outcomes intended to herald correlations between stationary spins.

Remote two-photon interference between separate SnV centres has already been reported in the literature cited in [docs/REFERENCES.md](../docs/REFERENCES.md). TRIFLECT must identify what its hybrid integration adds; it should not claim remote SnV interference itself as a new primitive.

Two-photon interference alone does not establish spin-spin entanglement. The project must derive the conditional two-spin state for each accepted pattern, specify local corrections, and define an entanglement witness or tomography procedure.

## Distinctive single-node route

The motion-controlled spin-dependent cavity-reflection mechanism is tracked as a separate hypothesis. It requires sample-specific calibrated motion, cavity-resonance shifts, spin-resolved complex reflection, cavity-QED rates and heralded process tomography. The validator enforces evidence provenance and independent review; it does not supply missing measurements or compute a device result from synthetic fixtures.

## Evidence boundary

Current virtual fidelity, probability and rate outputs remain scenario calculations. They must not be described as measured TRIFLECT process fidelity, demonstrated remote entanglement or fabricated-device performance.

## Next work

Freeze the exact physical protocol and operating point, validate the single-node spin-photon interface with measured data, then use the reviewed source/detector definitions and calibrated optical network to derive and test the two-node conditional-state model.

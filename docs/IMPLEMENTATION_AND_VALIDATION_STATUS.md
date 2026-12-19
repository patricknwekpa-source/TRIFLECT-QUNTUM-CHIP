# TRIFLECT v8.4 — Implementation and Validation Status

**Status date:** 2026-12-19  
**Branch:** `main`

This register separates software capability from device-level validation. A model being present and passing automated tests does not establish that its inputs describe a fabricated device or that its outputs are experimentally achieved.

## Executive status

TRIFLECT has a connected reduced-order simulation foundation for photonic modes, DBR optics, diamond cavities, interconnect transfer, AlN tuning, spin-photon heralding and controlled-reflection gate characterization. Several solvers are implemented but deliberately fail closed until reviewed device inputs are supplied. The complete physical two-node protocol and a calibrated end-to-end performance result remain open.

| Workstream | Software status on main | What remains before a physical claim |
|---|---|---|
| 1. Full-vector SiN mode solution | MPB full-vector solver and higher-order survey are implemented; a provisional legacy geometry has been screened. | Dimensioned device cross-section, verified material tensors/indices at operating wavelength and temperature, mesh/domain convergence, and comparison with measured modes. |
| 2. Dispersive DBR with complex refractive indices | Complex-index TE/TM transfer-matrix model and input templates are present. | Actual layer thicknesses and sample/process-specific complex n,k data at the operating wavelength and temperature; validate against measured spectrum and angle/polarization response. |
| 3. 3-D SnV nanobeam cavity and Purcell analysis | Meep 3-D FDTD/Harminv and field-analysis infrastructure is present. | Reviewed nanobeam geometry, SnV position/orientation, optical constants, boundary/mesh convergence, and independently checked Q/Purcell extraction. No device-specific TRIFLECT Purcell result is established. |
| 4. Diamond-to-SiN transfer efficiency | 3-D modal S-parameter transfer solver is present. | Actual interface geometry, material stack, mode definitions, port normalization and convergence; validate insertion loss and reflection. Existing homogeneous-background counter-taper assumptions may need extension for the real stack. |
| 5. AlN actuator modelling | Reduced-order tensor-based piezoelectric/photoelastic model and templates are present. | Device-frame piezoelectric, elastic, dielectric and photoelastic tensors; actuator/mode geometry; boundary conditions; calibration against displacement and optical tuning measurements. |
| 6. Spin-photon interface | SnV cavity-QED reflection and bosonic two-photon interference components are present. | Device-specific SnV transition/selection rules, spectral diffusion, wavepacket and temporal mode overlap, polarization, collection/detection response and independently validated parameters. |
| 7. Two-node conditional spin-state simulation | Generic density-matrix heralding engine and outcome-resolved gate-characterization framework are present. | Freeze the actual TRIFLECT protocol: initial states, optical unitary, temporal modes, detector POVMs/click patterns, feed-forward, loss and noise channels. Then validate each conditional branch. |
| 8. End-to-end fidelity and entanglement-rate sensitivity | Gate-fidelity, heralded-gate and architecture-comparison analysis frameworks are present. | Feed in validated component data and a complete process map. Report conditional gate fidelity, success probability, leakage, Bell-state fidelity and entanglement rate as distinct metrics, with uncertainty propagation. Compare against experiment. |

## Gate-fidelity reporting rule

No measured or physically validated TRIFLECT gate-fidelity percentage is currently established by the repository evidence.

An architecture-specific **virtual Layer 2 controlled-Z screen** is now published in [the virtual benchmark report](LAYER2_VIRTUAL_GATE_BENCHMARK.md). Its synthetic nominal case reports 99.5987% success-weighted average gate fidelity, 99.4984% conditional Choi process fidelity and 96.8535% mean accepted-reflection probability, assuming 99% structural branch visibility and ideal local phase feed-forward. These are reproducible virtual-model outputs, not calibrated device predictions.

A gate-fidelity result requires:
- a declared target two-qubit unitary and computational basis;
- a complete, trace-preserving process map for an unconditional CPTP metric, or explicitly outcome-resolved trace-nonincreasing Kraus maps for a heralded conditional metric;
- accepted outcomes, feed-forward and leakage treatment;
- physical parameters with provenance and uncertainty;
- clear reporting of success probability alongside conditional fidelity.

A conditional heralded fidelity must not be presented as an unconditional deterministic gate fidelity. Bell-state fidelity, mirror reflectance, ideal virtual-gate benchmarks and a conditional CZ proxy are not interchangeable with measured two-qubit gate fidelity.

## Validation sequence

1. Populate the engineering input register with source, provenance, units, operating point and uncertainty for every physical parameter.
2. Complete mesh, domain, timestep and solver-convergence studies for each numerical component.
3. Validate individual optical, mechanical and spin-photon subsystems against measurement or independently benchmarked references.
4. Freeze and test the complete two-node conditional protocol, including all detector outcomes and feed-forward.
5. Run uncertainty-aware end-to-end gate and entanglement-rate sweeps using only reviewed inputs.
6. Publish a device-level performance claim only after independent reproduction and experimental comparison.

## Evidence and release boundary

The automated workflow verifies software behavior, numerical regression tests and configured layout checks. It does not certify a fabricated device, foundry process, measured coherence, physical gate operation or experimental fidelity. Blank or unreviewed physical inputs remain blocked by design.

See also:
- [Architecture](ARCHITECTURE.md)
- [Controlled-reflection gate model](LAYER2_CONTROLLED_REFLECTION_GATE.md)
- [Heralded gate characterization](TRIFLECT_HERALDED_GATE_FIDELITY.md)
- [Decision log](DECISION_LOG.md)
- [Engineering input register](../config/engineering_input_register_template.csv)

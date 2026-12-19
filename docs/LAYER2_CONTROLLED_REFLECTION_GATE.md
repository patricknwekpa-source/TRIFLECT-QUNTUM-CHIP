# Two-qubit gate from coherent Layer 2 motion and Layer 1 spin reflection

## Gate mechanism

This is the direct two-qubit realization of TRIFLECT's motion/reflection control idea.

- **First qubit:** Layer 2 logical control state. Its logical basis states |0> and |1> must drive two distinct structural/motional trajectories.
- **Interlayer path:** a calibrated transfer maps each Layer 2 trajectory into the corresponding deformation of Layer 1.
- **Second qubit:** the Layer 1 SnV spin state.
- **Interaction:** the Layer 1 cavity reflects the optical probe with a spin-dependent complex amplitude. That amplitude also depends on the Layer 1 deformation, because the deformation shifts the cavity detuning.

For each Layer 2 basis branch c and Layer 1 spin branch s, the calibrated path determines q1(c), the cavity detuning, and the reflected amplitude r(c,s). In computational basis order |00>, |01>, |10>, |11>, these four complex amplitudes form the diagonal controlled-reflection operator:

    K_reflection = diag(r(0,0), r(0,1), r(1,0), r(1,1))

A sequence of structural interaction slots is supported; the reflected amplitudes for each logical branch are multiplied in physical time order.

## Nonlocal phase and entanglement

The local single-qubit phases can be separated from the two-qubit nonlocal controlled phase:

    phi_nonlocal = arg[r(0,0) * r(1,1) * conjugate(r(0,1)) * conjugate(r(1,0))]

A nonzero phase modulo 2*pi is an entangling interaction in the ideal diagonal model. A phase of pi is the controlled-Z nonlocal phase; other nonzero values correspond to a controlled-phase family. The reported gate fidelity is still compared with the reviewed target 4x4 unitary, including the declared local phase/feed-forward corrections.

The output is trace-decreasing because reflection is not guaranteed. The model reports accepted-reflection probability, conditional Choi process fidelity, success-weighted average gate fidelity and the exact accepted-effect eigenvalue range. It emits the standard CPTP average gate fidelity only if the accepted-reflection probability is independent of the logical input state.

## Why structural coherence is part of the gate

The two Layer 2 trajectories cannot merely be two classical actuator settings selected by an external controller. To act as the control qubit of a coherent two-qubit gate, the physical system must preserve the off-diagonal coherence between the two Layer 2 logical structural branches through the movement/transfer interaction.

The input therefore requires a measured or independently validated branch-coherence visibility. The model represents this as a phase-damping channel on the Layer 2 control qubit:

- visibility 1: ideal preservation of branch coherence;
- visibility 0: complete dephasing between the structural branches;
- intermediate values: partial coherence loss.

If the structure/control path records which Layer 2 logical branch occurred, the off-diagonal coherence is reduced and the entangling gate is degraded. This is why classical actuation alone is not accepted as evidence of a coherent quantum gate.

## Layer 1 cavity response

For each mapped Layer 1 deformation, the current code reuses the existing single-sided, one-port, weak-excitation SnV cavity input-output relation. It calculates the complex reflection amplitude for each spin branch from reviewed values of the external/internal cavity decay, emitter-cavity coupling, emitter decay, pure dephasing, detunings and spin-selective transition flags.

A device-specific cavity-detuning sensitivity converts Layer 1 deformation into detuning. This sensitivity must come from a validated mechanical/optomechanical calculation or a measurement on the relevant geometry and operating point. It is not inferred from nominal dimensions.

## Required physical inputs

The blank [input template](../config/layer2_controlled_reflection_gate_template.json) is deliberately fail-closed. A reviewed configuration requires:

- distinct Layer 2 structural-coordinate sequences for logical basis states 0 and 1, sampled at matching interaction slots;
- evidence that these basis-conditioned trajectories are a coherent mapping of the Layer 2 logical state;
- measured structural-branch coherence visibility after the motion/transfer path;
- calibrated Layer 2-to-Layer 1 deformation transfer;
- Layer 1 deformation-to-cavity-detuning sensitivity;
- sample-specific SnV cavity rates and spin-selective transition information;
- reviewed target 4x4 unitary and all local phase/feed-forward conventions;
- wavelength, temperature, sample/device identity, uncertainty and independent review records.

No values are populated in the shared template. Literature values are not substituted for sample-specific measurements.

## Model boundary

This is a reduced-order, quasi-static, single-port, weak-excitation cavity-QED model. It does not solve structural finite-element dynamics, mechanical back-action, nonlinearity, hysteresis, full vector fields of the deformed cavity, multilevel SnV dynamics, pulsed photon wavepackets, additional output ports, detector POVMs, dark counts, spectral diffusion or optical quantum trajectories. All rejected reflection/loss is treated as the failure branch.

A complete experimental gate characterization must extend this response to the real photon routing and detection sequence, include all accepted detector outcomes and feed-forward, account for leakage and other noise, and validate the resulting two-qubit process with tomography or an equivalent process-characterization method.

Synthetic tests establish algebraic consistency only. They are not a measured gate, a physical prediction or a TRIFLECT gate-fidelity percentage.

## Run

```bash
python simulations/layer2_controlled_reflection_gate.py --expect-blocked
python tests/verify_layer2_controlled_reflection_gate.py
```

After the physical data have been independently reviewed, create a separate reviewed copy and run:

```bash
python simulations/layer2_controlled_reflection_gate.py --config config/layer2_controlled_reflection_gate_reviewed.json
```

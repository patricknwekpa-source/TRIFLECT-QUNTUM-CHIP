# TRIFLECT architecture

## Layer 2 - Source spin node
A proposed isotopically enriched 12C diamond device containing a tin-vacancy (SnV) spin centre. Local spin initialisation/control, optical excitation, cavity-assisted photon collection and microwave access are proposed subsystems. The precise SnV transition, orientation, polarisation and magnetic operating point are not frozen.

## Layer 3 - Photonic interconnect
A proposed Si3N4 waveguide circuit in SiO2 cladding, with an AlN piezo-optomechanical tuning/switching concept, routing elements and detector access. The current 120 nm x 300 nm cross-section is only a scalar slab + effective-index starting estimate.

## Layer 1 - Partner spin node
A second proposed SnV diamond interface with local optical and spin readout. The DBR is a back-reflector concept; high planar reflectance alone does not prove useful spin-dependent cavity reflection.

## Quantum objective
The v7 baseline research objective is heralded remote spin-spin entanglement using two-photon interference. The two stationary spins each generate a spin-correlated photon; the optical fields interfere and selected detection patterns may herald non-classical spin correlations. The exact photonic encoding, conditional state and accepted detection patterns remain to be derived.

Single-photon spin-dependent cavity reflection is retained as a stretch route and requires a complete input-output and cavity-QED model. The word mirror describes the architecture metaphor only. Entanglement is not exact copying of an arbitrary unknown quantum state.

## Layer-coupled logical-gate control interpretation

The gate-control hypothesis is now represented as a **Layer 2 -> Layer 1 mediated response**, with Layer 3 or another documented control path providing the transfer between the functional subsystems:

1. A selected structural/motional coordinate in Layer 2 is driven through an ordered control trajectory.
2. A measured or independently validated interlayer transfer relation maps that trajectory to the corresponding deformation/response coordinate of Layer 1.
3. The Layer 1 SnV/cavity/DBR interface produces a spin-conditioned reflected optical response for each mapped structural state.
4. The accepted reflected branches, including the specified optical-mode selection and feed-forward frame, compose into the effective logical operation.

The implemented reduced-order mapping is q1 = gain_21 * q2 + offset_1, followed by interpolation of a calibrated 4x4 spin-conditioned accepted-reflection Kraus operator and time-ordered matrix composition. Because the operators may not commute, the order of Layer 2 structural states is part of the logical gate definition.

This control interpretation does **not** silently change the physical meaning of the three functional subsystems above. It also does not assume a direct mechanical connection between remote diamond nodes: the actual mechanism carrying the influence from Layer 2 to Layer 1 must be specified and calibrated, including any Layer 3 photonic, actuator or electrical path.

A bare Layer 1 DBR reflectance is not the required quantum response. The gate model needs a logical-spin operator that captures spin-conditioned scattering and the accepted optical output/detection branch with feed-forward. Until the displacement transfer and Layer 1 operator data are supplied, the gate model remains blocked and no physical gate-fidelity percentage is available. See [the Layer-coupled gate model](LAYER_COUPLED_GATE_MODEL.md).


The Layer 1 component bridge is also implemented in [LAYER2_MOTION_CAVITY_REFLECTION.md](LAYER2_MOTION_CAVITY_REFLECTION.md): the mapped Layer 1 deformation shifts the cavity detuning through a calibrated sensitivity, and the existing SnV cavity-QED input-output model calculates the complex reflection amplitudes for the two spin branches. This is a 2x2 single-spin interface response, not yet the 4x4 two-spin gate. The two-node optical routing, accepted detection branch and feed-forward are still needed to turn the component response into a logical gate process.


## Two-qubit controlled-reflection gate interpretation

The direct two-qubit gate hypothesis is now represented by [LAYER2_CONTROLLED_REFLECTION_GATE.md](LAYER2_CONTROLLED_REFLECTION_GATE.md). Layer 2 logical basis states |0> and |1> must drive distinct **coherent** structural/motional trajectories. The calibrated interlayer path maps those two trajectories to different Layer 1 deformation/cavity-detuning conditions. Layer 1's spin-selective SnV cavity reflection then produces four complex amplitudes for the basis states |00>, |01>, |10>, |11>, forming a 4x4 controlled-reflection operator.

The nonlocal phase is determined from the product of the four amplitudes and is the gate's entangling phase in the ideal diagonal model. The model also includes a measured structural-branch coherence visibility: classical actuator commands that reveal which Layer 2 logical branch occurred do not preserve the coherent control needed for a quantum two-qubit gate.

This is a stronger, architecture-specific statement than calculating an arbitrary unitary in isolation. It remains a reduced-order model: the physical Layer 2 motion map, coherence visibility, displacement transfer, Layer 1 cavity-detuning sensitivity and sample-specific SnV parameters must be measured or independently validated. The current code does not yet include the complete pulsed two-node photon-routing and detector POVM process, so it does not establish an experimental TRIFLECT gate fidelity.

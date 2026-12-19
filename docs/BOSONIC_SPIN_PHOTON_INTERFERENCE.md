# TRIFLECT bosonic spin–photon interference model

## Purpose

The existing two-node density-matrix engine accepts a general 4×4 unitary on a pair of photon qubits and detector POVMs. This extension provides a more explicit ideal-linear-optics layer: each source emits one polarization qubit into its own input path, a four-mode single-photon unitary mixes path and polarization, and the two photons are projected onto output Fock occupation patterns.

It is intended to close one modelling gap between independently prepared spin–photon nodes and a remote optical measurement. It does **not** freeze the physical TRIFLECT protocol or provide measured device performance.

## Mode and basis conventions

- Input single-photon modes: **[A_H, A_V, B_H, B_V]**.
- Output single-photon modes: **[L_H, L_V, R_H, R_V]**.
- Each node's local density matrix uses the **|spin, polarization>** basis [|0H>, |0V>, |1H>, |1V>].
- The joint input is first formed as the tensor product of node A and node B states, then reordered to **|spin_A, spin_B, pol_A, pol_B>**.
- The two-photon output basis contains all ten normalized occupation patterns of two bosons in four modes: pairs (m,n) with m ≤ n. Repeated modes represent two photons in one mode.

For distinct output modes m ≠ n, the two-photon amplitude includes both bosonic exchange paths. For a repeated output mode, the normalized two-photon Fock amplitude includes the square-root-of-two occupation factor. The lifted 10×4 map is checked to be an isometry whenever the supplied 4×4 single-photon transformation is unitary.

## Detector contract

The configuration must enumerate the complete set of ten exact photon-number-resolving output patterns. Each pattern gives four nonnegative integer occupancies summing to two and an accepted flag. Accepted patterns additionally require a 4×4 unitary spin feed-forward correction. Unaccepted patterns remain in the basis so that the total output probability can be checked to sum to one.

The model reports:
- probability per detector pattern and per attempted node-pair preparation;
- total accepted-pattern herald probability;
- each accepted pattern's conditional two-spin density matrix, Bell-state fidelity, concurrence and negativity;
- the aggregate herald-conditioned spin state and positivity/trace checks.

## Run

From the repository root:

\`\`\`bash
python simulations/bosonic_spin_photon_interference.py --expect-blocked
python tests/verify_bosonic_spin_photon_interference.py
python -m py_compile simulations/bosonic_spin_photon_interference.py tests/verify_bosonic_spin_photon_interference.py
\`\`\`

The blank template is expected to remain blocked. A reviewed working input must be created as a separate file from the configuration template. Do not edit the template to insert guessed device parameters.

## Explicit limitations

This first implementation assumes:
- perfectly indistinguishable photons across temporal, spectral, spatial and other unmodelled degrees of freedom;
- lossless passive four-mode linear optics;
- ideal photon-number-resolving detectors with no dark counts, dead time or inefficiency;
- an explicit, unitary 4×4 single-photon mode transformation;
- reviewed spin–photon states and corrections supplied by the user/reviewer.

It does not infer SnV optical selection rules, spin-dependent emission amplitudes, cavity-QED reflection, spectral diffusion, photon wavepacket overlap, detector response, feed-forward latency, spin decoherence or the physical beamsplitter/interferometer from the conceptual layout. Those must be derived and reviewed before a TRIFLECT-specific simulation is authorized.

## Synthetic verification boundary

The tests include:
- random-unitary isometry preservation;
- Hong–Ou–Mandel bunching for identical-polarization photons at a balanced beamsplitter;
- reduced bunching for orthogonal polarizations;
- an idealized two-node Bell-projection fixture.

The idealized fixture's numerical outputs are test invariants only. They are not target specifications, measured values, predicted TRIFLECT performance or evidence of experimental entanglement.

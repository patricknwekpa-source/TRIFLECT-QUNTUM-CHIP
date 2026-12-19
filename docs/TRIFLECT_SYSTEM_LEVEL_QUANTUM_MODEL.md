# TRIFLECT system-level two-node quantum model

## Purpose

This extension takes the ideal bosonic two-photon interference model one step closer to a system model by adding explicit, review-gated parameters for photon indistinguishability, path polarization transformations, stage-resolved photon losses, detector efficiency and cryogenic spin coherence.

It reports herald probability per attempted node-pair preparation after the entered losses, as well as the conditional two-spin density matrix and Bell-state/entanglement metrics. The model does not generate any device prediction from the blank template.

## Inputs

The working input is a separate copy of config/bosonic_spin_photon_interference_template.json. It requires all original reviewed protocol fields plus system_effects:

- photon_indistinguishability: scalar xi = |<phi_A|phi_B>|^2 between 0 and 1. The value is treated as spin- and polarization-independent.
- path_polarization_unitaries_2x2: one unitary Jones matrix for each output path (L and R). These model a static polarization transformation after the supplied four-mode optical network.
- upstream_efficiencies: separate factors for SnV cavity collection, diamond-to-SiN transfer and input-link transmission for each node. Their evidence records must describe non-overlapping losses.
- output_mode_path_transmission and detector_quantum_efficiency: four values each in mode order [L_H, L_V, R_H, R_V], with separate evidence records.
- spin_coherence: cryostat temperature, spin storage time, and measured T1, T2 and spin splitting for each node.

All probabilities must be in [0,1]. Every efficiency group requires a source/evidence record. Do not count the same loss in more than one stage.

## Model treatment

### Partial photon distinguishability

For two distinct detected output modes, the distinguishable-photon limit sums the two source-labelled assignments incoherently. The indistinguishable limit adds their amplitudes coherently. The configured overlap xi interpolates between these density-matrix contributions. The model assumes a single scalar internal-state overlap and does not resolve spectral or temporal wavepackets.

### Cryogenic spin coherence

For each node, the spin is propagated through a thermal generalized-amplitude-damping channel and a pure-dephasing channel. The bath excited-state population is calculated from the entered spin splitting and temperature assuming a two-level thermal equilibrium. The pure-dephasing rate is inferred from 1/T2 - 1/(2*T1). The model rejects T2 > 2*T1, which is inconsistent with this Markovian channel decomposition.

The channel is applied to the spin subsystem of the node's spin-photon density matrix before the optical herald measurement. The current implementation assumes a two-level spin and Markovian noise.

### Loss accounting

The per-node upstream probability is the product of the three entered stage efficiencies. The two photons must both survive to the optical network. For each output occupation pattern, the output path and detector efficiencies are multiplied once per detected photon, including repeated-mode occupations. The complete ideal optical pattern probabilities are checked to sum to one; the separately reported two-photon detection probability is reduced by the entered loss factors.

This is a linear, independent-loss model. It does not yet include dark counts, detector dead time, detector saturation, afterpulsing, spin-dependent collection, polarization-dependent source extraction or one-photon false-herald patterns.

### Polarization stability

The two 2x2 Jones matrices represent static unitary polarization transformations in the output paths. They can represent a measured static rotation/retardance at one operating point. A time-dependent drift distribution, polarization tracking controller and feedback dynamics are not included yet.

## Outputs

Run:

    python simulations/triflect_system_performance.py --expect-blocked
    python tests/verify_triflect_system_performance.py

With a separate, complete and reviewed input file:

    python simulations/triflect_system_performance.py --config config/triflect_system_performance_reviewed.json

The report includes:
- total ideal optical probability before losses;
- two-photon detection probability and accepted herald probability per attempt after losses;
- input-node and output-mode efficiency products;
- per-pattern event probabilities;
- conditional Bell-state fidelity, concurrence and negativity;
- the aggregate conditional spin density matrix, trace and minimum eigenvalue;
- the applied thermal spin-channel parameters and photon-indistinguishability value.

## Synthetic verification boundary

The tests exercise:
- Hong–Ou–Mandel interference as the scalar overlap varies from fully distinguishable to indistinguishable;
- trace preservation and the T1/T2 channel consistency condition;
- temperature-dependent thermal equilibrium population;
- multiplication of non-overlapping stage efficiencies;
- unitary Jones-matrix polarization transformations;
- continued blocking of the blank project template.

All fixtures use synthetic mathematical inputs. Their values are not measured TRIFLECT parameters, not a prediction of system-level heralding probability or Bell fidelity, and not evidence of experimental entanglement.

## Remaining physical work

To produce a TRIFLECT-specific result, the project still needs the reviewed SnV spin-photon states and selection rules; cavity-derived collection/extraction data; actual diamond-to-SiN transfer results; waveguide/interferometer optical transformation; measured photon overlap; detector calibration; cryogenic T1/T2 and spin splitting; and a traceable polarization-stability measurement. The 3-D cavity, transfer and MPB solvers remain distinct inputs and must be run with the actual geometry and material stack before their results are used here.

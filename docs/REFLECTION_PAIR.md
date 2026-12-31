# Two-node reflection study

Does the prescribed cavity motion improve heralding? The zero-detuning control gives the highest accepted probability above 99% conditional Bell fidelity in the matched case. This grid provides no evidence of a motion advantage.

The [pulse solver](TIME_DOMAIN_VIRTUAL_GATE_V0_1.md) supplies complex spin-dependent envelopes from the first structural branch of two identical nodes. A single incident photon splits equally between the arms, reflects once and recombines at a balanced splitter. Both spins start in equal superpositions. For basis ij the difference-port amplitude is (a_i − b_j)/4 including both splitters and spin preparation. The sum port uses a plus sign. We integrate outer products over time, retaining which-path information from pulse mismatch. A zero-padded time shift avoids wraparound. Each spin independently retains 0.995 of its coherence. We condition on the difference port and evaluate singlet overlap.

This alternative to the [emission study](NODE_PAIR.md) reuses its constrained selection rule. The four-level spontaneous-emission dynamics are separate. Combining their count probabilities with this incident-photon model would mix different protocols. The weak-excitation coherent response approximates single-photon scattering. Omitted effects include collected incoherent light, independent node disorder and phase drift. Prescribed detuning is classical.

## Synthetic comparison

Each row below uses 8 ns intensity RMS width and zero detuning. The detector efficiency is 75%. A false click with probability 0.0001 per miss gives a maximally mixed spin state. Click probabilities assume one launched photon and exclude source preparation and trial timing.

| Arm conditions | Conditional Bell fidelity | Click probability |
|---|---:|---:|
| Matched | 99.49% | 35.60% |
| 0.8 ns delay | 99.43% | 35.60% |
| Delay and 64% B power transmission | 98.21% | 29.20% |
| Same delay and both arms at 64% | 99.41% | 22.79% |

Balancing attenuates A by 20% in field amplitude. It recovers overlap at a cost in clicks. No asymmetric loss case reached the target. All values are synthetic. Measurements of both complex reflection waveforms and their relative phase, timing, loss and detector statistics are necessary before device interpretation.

Run `python simulations/reflection_pair.py` then `python tests/verify_reflection_pair.py`. The [80 cases](../results/reflection_pair/synthetic.csv) compare two time grids, 0.04 and 0.02 ns. Tests include opposite spin phases, identical spin responses, nonoverlapping modes, zero efficiency, false clicks and power balance.

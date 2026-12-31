# Two-node emission and photon counting

This independent synthetic protocol tests how noise affects a single-click entanglement proposal. It does not derive emission from TRIFLECT cavity motion. It cannot establish measured gate fidelity, a realistic SnV level assignment or a hardware rate.

The model propagates the complete 16-dimensional pair density matrix for two four-level emitters. Each begins in a coherent superposition of ground 0 and an excitation of probability p. A fraction s of excited population occupies e3, with the remainder in e2. Initial phases are aligned. Time uses inverse total decay rate units. Each node has a shared radiative jump sqrt(0.98)(|1><e2| + |0><e3|) and independent wrong-branch jumps of rate 0.02. The e3 offset is 3 and node B adds mismatch to both excited energies. Separate excited-state projector jumps have amplitude sqrt(2 phi). Ground-state Z noise has amplitude sqrt(memory/2).

A balanced beam splitter combines the radiative jumps into plus and minus ports. For each port the observed jump map J includes efficiency times the optical jump map plus a Poisson dark rate times identity. With L the full Lindblad generator, K = L − Jplus − Jminus. The zero-count block evolves under K. Each one-count block evolves under K with source Jport applied to the zero-count block. This counts exactly one registered event over 12 lifetimes, including false clicks and missed photons. Multiple registered events are rejected. Port-specific Bell overlaps with (|10> ± |01>)/sqrt(2) are summed and divided by total one-click probability. Residual excitation counts against fidelity. Ideal time resolution and port identification are assumed. Detector dead time, drive preparation dynamics and spectral diffusion remain outside this model.

## Synthetic assumptions and search

Reference efficiency 0.75, phi 0.001, memory 0.0001, mismatch 0.05, dark rate 0.00001 per port and s 0.01 are analyst choices. Individual stresses change phi to 0.03, mismatch to 0.5 or efficiency to 0.3. The exploratory low-noise case changes phi to 0.0001, mismatch to 0.01, s to 0.001 and dark rate to 0.000001 together. No individual improvement can be credited for the combined result.

Among seven excitation probabilities from 0.005 to 0.4, select the highest one-click probability meeting 99% conditional Bell fidelity. The reference peaks at 97.38%. Only the low-noise case qualifies, selecting p = 0.02 with 99.18% fidelity and 2.90% one-click probability per attempt. The grid gives no continuous optimum or confidence interval.

Run `python simulations/node_pair.py` then `python tests/verify_node_pair.py`. The checks cover positivity, trace, zero detection, infeasible targets and the independent binomial count law at zero dark rate. [All 35 cases](../results/node_pair/synthetic.csv).

A physical comparison needs measured branching ratios, coherence, excitation phases, spectral overlap, path transmission, detector response and trial duration. The 99% Bell-state target is separate from the controlled-Z gate target.

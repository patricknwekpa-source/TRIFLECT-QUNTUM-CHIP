# Layer 2 virtual gate benchmark

This directory contains the reproducible machine-readable result and parameter sweeps for the architecture-specific virtual CZ model.

- [Full methodology and interpretation](../../docs/LAYER2_VIRTUAL_GATE_BENCHMARK.md)
- [JSON report](summary.json)
- [Sensitivity CSV](sensitivity.csv)
- [Sensitivity chart](sensitivity.svg)

**Nominal illustrative result:** 99.5987% success-weighted average gate fidelity and 99.4984% conditional Choi process fidelity, at 96.8535% mean accepted-reflection probability.

All values use synthetic assumptions and ideal local phase feed-forward. The accepted operation is input-state-dependent; no conventional deterministic CPTP average gate fidelity is reported. This is not a measured or calibrated device result, and its reflection success probability is not an end-to-end two-node entanglement probability.

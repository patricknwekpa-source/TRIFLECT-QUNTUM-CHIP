# Sampled control of two synthetic cavity nodes

The table counts cycles reaching 99% conditional Bell fidelity out of 512 per setting. Each controller sees identical disturbances and sensor errors across eight seeds of 64 cycles. The first cycle is included. These correlated counts describe the chosen simulations only.

| Scenario | Initial calibration only | Gain 0.25 | Gain 0.6 | Gain 1 | Adaptive |
|---|---:|---:|---:|---:|---:|
| Nominal | 329 | 511 | 511 | 511 | 511 |
| Fivefold sensor noise | 228 | 509 | 488 | 416 | 492 |
| Double drift and ±20% gain error | 116 | 493 | 507 | 508 | 508 |

Adaptive control improved coverage relative to initial calibration in every group. Gain 0.25 worked better under poor sensing. The lowest adaptive fidelities were 98.996%, 98.218% and 98.060% respectively. Mean adaptive click probability stayed near 35.56% per launched photon. The adaptive rule was designed after inspecting fixed-gain trials and shares their seeds. Independent trials are needed for generalization.

## Assumptions and limits

Start with opposite offsets ±0.4 in benchmark detuning units and a 0.16 rad phase error. Couplings are 95% and 105% of nominal. A noisy initial measurement sets all commands. After each pulse the next command adds gain times the measured residual, clipped to ±0.7 in each coordinate. In the CSV gain −1 denotes adaptive operation. Each coordinate uses 0.2 plus 0.15 times absolute measured error divided by assumed sensor standard deviation, limited to [0.25,1]. The phase shifter acts immediately on the next pulse. Mechanical steps superpose using the [damped oscillator](MOTION_COMPENSATION.md) at 300 ns intervals, with independent uniform ±10% gain errors unless specified.

Thermal drift is represented by a 48-cycle sine with amplitudes 0.04, −0.025 and 0.12 plus independent random walks with step deviations 0.003, 0.003 and 0.009. Nominal sensor deviations are 0.008, 0.008 and 0.012. The third coordinate uses radians. The model assumes independent auxiliary measurements, known noise scales and no readout overhead. Actual thermal coefficients, feedback latency and sensor performance remain unknown.

Each 4 ns RMS pulse sees fixed residuals during scattering. A frequency-domain solution feeds the [reflection protocol](REFLECTION_PAIR.md) with 75% detection efficiency, 0.0001 false-click probability per miss and 0.995 single-spin coherence. Tests compare complex envelopes with the time-domain solver. Conditional Bell overlap, controlled-Z fidelity and click probability are distinct metrics.

Run `python simulations/feedback.py` then `python tests/verify_feedback.py`. [Per-seed results](../results/feedback/synthetic.csv).

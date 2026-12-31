# Can tuning restore interference between mismatched cavities?

In this synthetic study, giving the actuator time to settle improves the worst conditional singlet fidelity across a deliberately mismatched grid. The calculation assumes exact knowledge of each cavity offset and independent actuation. It does not establish an advantage over other tuning methods.

| Command | Cases reaching 99% out of 48 | Lowest Bell fidelity | Lowest click probability |
|---|---:|---:|---:|
| Off | 24 | 65.22% | 30.83% |
| 25 ns lead | 24 | 95.97% | 35.19% |
| 50 ns lead | 24 | 86.54% | 34.17% |
| 300 ns lead | 48 | 99.0235% | 35.52% |
| 300 ns, 90% drive | 32 | 97.97% | 35.45% |

Each minimum is calculated independently. Among policies reaching 99% in every case, maximize minimum click probability per launched photon. Only the full 300 ns command qualifies. The longer preparation time could reduce throughput. No repetition rate is assumed.

## Assumptions

Use the [two-node reflection protocol](REFLECTION_PAIR.md) with equal path transmission, 4 ns RMS pulses and zero delay. Each node independently takes a static offset of ±0.4 times the nominal benchmark detuning and coupling of 95% or 105% of nominal. These are proxies for process variation. The two nodes share the nominal phase calibration scale. Relative optical phase is fixed within each trial at −0.12, 0 or +0.12 radians. This discrete grid supplies neither a fabrication yield nor a stochastic phase spectrum.

The normalized displacement follows a second-order unit step with 10 MHz natural frequency and assumed damping ratio 0.2. The command starts one lead interval before the pulse peak. At each integration step the residual detuning equals the initial offset times (1 − gain × displacement). This linear model omits voltage limits, thermal drift, measurement error, strain-induced emitter shifts and actuator noise. The simulated mechanism is classical frequency trimming.

## Margin and reproduction

Halving the temporal sampling interval and tightening solver tolerances reproduced the lowest selected fidelity within 1e-7. On that same node pair the worse of ±0.16 rad gives 98.7160%. The small margin warrants measured phase stability and step-response data before selecting a physical controller.

Run `python simulations/motion_compensation.py` followed by `python tests/verify_motion_compensation.py`. [All 240 simulated outcomes](../results/motion_compensation/synthetic.csv). Bell fidelity is conditional on a click and distinct from controlled-Z gate fidelity.

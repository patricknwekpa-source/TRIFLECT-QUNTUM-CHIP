# Delayed two-node control

[Download the interactive comparison](../media/predictive_demo.html) and open it locally. Its embedded data are a snapshot of [these synthetic trials](../results/predictive/synthetic.csv). Keep the earlier narrated MP4 beside it for video playback.

| Cycles meeting 99% conditional singlet fidelity | Adaptive | Fixed 0.25 | Kalman |
|---|---:|---:|---:|
| Slow drift, 300 ns | 512 | 512 | 512 |
| Slow drift, 900 ns | 135 | 512 | 511 |
| Fast drift and noisy sensors, 900 ns | 164 | 507 | 492 |

This compares three policies over 4,608 correlated cycles. Seeds 101–108 and drift periods 67 and 29 cycles differ from the prior study. Each trial has 64 pulses. The fixed-gain comparator was added after seeing the other results. This is an internal robustness check. External validation and a new prospective comparison remain outstanding.

The [feedback model](FEEDBACK.md) supplies the field responses and noise scales. The noisy case multiplies sensor standard deviations by 2.5. Actuator gain errors are uniformly distributed within ±15%. Each 300 ns interval relaxes normalized temperature 12% toward sinusoidal forcing plus squared command and 20% of adjacent drive power. Temperature changes effective actuation gain by −4% per unit and shifts both optical detunings and relative phase. These illustrative coefficients require calibration. Each sampled pulse sees frozen residuals.

Each coordinate uses a separate constant-velocity Kalman model with process standard deviations 0.004 and 0.002 per update for level and slope. The delayed sensor residual plus nominal applied correction estimates the disturbance at observation time. Extrapolate one or three intervals, then clip at ±0.7. The adaptive and fixed alternatives add scaled delayed residuals to current commands. All share initial calibration.

Detection uses 75% efficiency, false probability 0.0001 per miss and one unavailable cycle after each click. Expected availability equals one minus previous unconditional click probability. Auxiliary measurements continue during recovery. This simple dead-time model omits afterpulsing, jitter and measured detector response. Coverage counts optical cycles, including those where detection may be unavailable. Mean registered click probability is about 26.3% per scheduled pulse. No experimental performance is inferred.

Run `python simulations/predictive.py` and `python tests/verify_predictive.py`. Tests check forecast accuracy on a ramp, covariance positivity, delay, recovery and trial completeness.

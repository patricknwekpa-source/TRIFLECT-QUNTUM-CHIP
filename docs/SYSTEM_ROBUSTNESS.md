# System-level uncertainty and robustness analysis

**Status: Monte Carlo engine implemented; no device distributions have been supplied.**

Run `simulations/system_robustness.py` with a separate reviewed copy of `config/system_robustness_template.json`.

Each success factor has one of four supported distributions:
- `uniform`: `low`, `high`;
- `normal_bounded`: `mean`, `standard_deviation`, `low`, `high` (values are clipped to the stated bounds);
- `beta_scaled`: `alpha`, `beta`, `low`, `high`;
- `constant`: `value`.

The tool independently samples all listed stage-success factors and multiplies them to form a per-attempt chain-success distribution. It reports its mean, standard deviation, median, 5th and 95th percentiles and sampled extremes. Pearson correlations are included as a first-pass sensitivity screen.

Gate-fidelity factors are sampled and reported **separately**. They are not multiplied into the chain-success probability, because average gate fidelities generally do not compose by scalar multiplication.

The present engine assumes independent factor distributions. It does not model correlations, shared process drifts, conditional dependencies, time dynamics or rare-event tails unless they are represented in a future explicit model. User-supplied distributions must have traceable sources or be clearly labelled as scenario assumptions. A synthetic Monte Carlo pass is not a device-yield prediction.

Run:

```bash
python simulations/system_robustness.py --config config/system_robustness_reviewed.json
```

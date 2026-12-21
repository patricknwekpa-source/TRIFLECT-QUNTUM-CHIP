# System-level uncertainty and robustness analysis

**Status: Monte Carlo engine implemented; physical distributions remain unsupplied.**

Run `simulations/system_robustness.py` with a separate reviewed copy of `config/system_robustness_template.json`.

Each success factor supports:
- `uniform`: `low`, `high`;
- `normal_bounded`: `mean`, `standard_deviation`, `low`, `high` (normal values are clipped to bounds);
- `beta_scaled`: `alpha`, `beta`, `low`, `high`;
- `constant`: `value`.

The tool samples stage-success factors and multiplies them to form a per-attempt chain-success distribution. It reports mean, standard deviation, median, 5th and 95th percentiles, sampled extremes and Pearson screening sensitivities.

## Correlated uncertainty

The optional `correlation_model` field supports a Gaussian copula for the **success factors**:

```json
{
  "method": "gaussian_copula",
  "factor_names": ["source_capture", "path_transmission"],
  "matrix": [[1.0, 0.65], [0.65, 1.0]]
}
```

The factor names and order must exactly match `success_factors`. The matrix must be finite, symmetric, unit-diagonal and positive semidefinite. Its entries describe latent Gaussian correlation; nonlinear marginal transforms need not preserve the same Pearson correlation. If the field is null or omitted, factors are sampled independently.

Gate-fidelity factors are sampled and reported **separately**. They are not multiplied into chain success, and they are not included in the success-factor copula. Average gate fidelities generally do not compose by scalar multiplication.

The engine does not infer distributions or correlation from data, or model shared process drift, conditional dependencies, time dynamics or rare-event tails. All source distributions and dependence assumptions need traceable evidence or must be labelled as scenario assumptions. A synthetic Monte Carlo pass is not a device-yield prediction.

Run:

```bash
python simulations/system_robustness.py --config config/system_robustness_reviewed.json
```

# TRIFLECT model-to-experiment comparison

**Status: comparison pipeline implemented; no experimental comparison dataset is supplied.**

Entry point: `tools/compare_model_to_experiment.py`  
Template: `config/model_experiment_comparison_template.json`

The pipeline reads a source-hashed CSV with observed values, predicted values, measurement standard uncertainties and model standard uncertainties. It verifies nonnegative finite uncertainties, computes combined uncertainty by quadrature, and reports bias, RMSE, normalised residuals, one/two-sigma coverage and a reduced-chi-square screening statistic.

The comparison requires explicit dataset/sample IDs, quantity/unit, measurement and model source IDs, and review records. The output can report whether the dataset meets user-declared screening thresholds, but its review state remains `PENDING_QUALIFIED_SUBSYSTEM_REVIEW`.

## Assumptions and limits

The first implementation assumes independent measurement/model uncertainties and independent rows. It does not support covariance between measurements or shared calibration errors, does not validate instrument calibration or sample registration, and does not automatically change any physical-characterisation intake status. A qualified reviewer must inspect the raw evidence and model scope.

Run with a completed reviewed file:

```bash
python tools/compare_model_to_experiment.py --config config/model_experiment_comparison_reviewed.json
```

A passing numerical consistency screen is not proof that a complete subsystem is physically validated.

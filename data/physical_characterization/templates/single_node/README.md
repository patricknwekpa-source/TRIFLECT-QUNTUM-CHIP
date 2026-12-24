# Single-node CSV starters

These five CSV files contain **headers only**. They are schema starters for the existing TRIFLECT single-node evidence validator, not data, example measurements, or laboratory instructions.

## How to use

1. Keep these files unchanged as templates.
2. After a qualified facility has acquired and reviewed the corresponding data, create a separate dataset file using the exact column names.
3. Preserve native instrument exports, acquisition metadata, calibration files, and the scripts used to create any normalized CSV.
4. Calculate SHA-256 hashes from the final, immutable files and enter those hashes in a separate reviewed configuration derived from `config/single_node_validation_template.json`.
5. Never label literature, nominal, simulated, or synthetic values as `MEASURED_TRIFLECT_SAMPLE`.

## Files

- `motion_trace_TEMPLATE.csv`: `time_s`, `actuator_drive_V`, `displacement_nm`, `displacement_std_nm`.
- `cavity_resonance_sweep_TEMPLATE.csv`: `displacement_nm`, `cavity_resonance_Hz`, `frequency_std_Hz`.
- `spin_resolved_reflection_TEMPLATE.csv`: displacement, probe and cavity frequencies, spin label, complex reflection quadratures, and per-quadrature uncertainty.
- `process_tomography_counts_TEMPLATE.csv`: input preparation, measurement basis, detector outcome, counts, and integration time.
- `process_tomography_bootstrap_TEMPLATE.csv`: derived conditional Choi overlap, heralding probability, and leakage fraction for each count-resampled reconstruction.

The exact contracts are maintained in `config/single_node_validation_template.json` and checked by `tests/verify_single_node_experiment_plan.py`. The current parser's minimum row counts are structural checks, not physical acceptance thresholds.

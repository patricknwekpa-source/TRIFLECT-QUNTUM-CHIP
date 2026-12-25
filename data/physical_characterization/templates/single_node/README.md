# Single-node CSV starters

These five CSV files contain **headers only**. They are schema starters for the downstream TRIFLECT single-node evidence-package validator, not data, example measurements, or laboratory instructions. They are separate from the raw-export ingestion manifest, which tracks source files including SnV spectroscopy.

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

The exact contracts are maintained in `config/single_node_validation_template.json` and checked by `tests/verify_single_node_experiment_plan.py`. The process-tomography bootstrap is derived from the raw count dataset; it must not be populated with invented values or detached from the count-file hash. The separate raw-export ingestion gate and sample-custody/calibration handoff are documented in `docs/SINGLE_NODE_DATA_INGESTION_QA_V0_1.md` and `docs/SINGLE_NODE_MEASUREMENT_HANDOFF_V0_1.md`. The current parser's minimum row counts are structural checks, not physical acceptance thresholds.

# Integrated virtual-system result bundle

This directory contains the baseline system-level virtual integration result, deterministic sensitivity table and chart.

- [Full model and methodology](../../docs/END_TO_END_VIRTUAL_SYSTEM_MODEL.md)
- [Machine-readable baseline summary](summary.json)
- [Sensitivity sweep data](sensitivity.csv)
- [Sensitivity chart](sensitivity.svg)

**Baseline scenario:** 99.5987% Layer 2 gate success-weighted average fidelity, 97.3480% conditional two-node Bell-state fidelity, 0.26915% end-to-end pair herald probability per attempt and 269.15 pairs/s at an assumed 100 kHz attempt rate.

The SiN result is imported from a full-vector MPB run on a legacy assumed geometry; the DBR point is a legacy real-index planar TMM result. The AlN tensors, SnV rates, transfer stage, spin memory, detection efficiency and repetition rate are scenario assumptions. See the methodology page for model boundaries.

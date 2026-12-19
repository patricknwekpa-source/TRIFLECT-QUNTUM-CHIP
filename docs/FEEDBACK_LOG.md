# Technical feedback log

Use one row per review comment, simulation result or correction. Keep feedback actionable and link it to a file, run or commit.

| ID | Date | Source | Component | Finding / concern | Action required | Status | Evidence link |
|---|---|---|---|---|---|---|---|
| FB-001 | 2026-12-19 | Internal v8 sensitivity run | DBR | TM reflectance at fixed 619 nm decreases sharply at high internal incidence angle in the ideal planar model | Re-run with sourced dispersive n,k, actual incidence distribution and coating/substrate stack | Open | [v8 results](../results/v8_sensitivity/) |
| FB-002 | 2026-12-19 | Internal v8 sensitivity run | DBR thickness | Independent Gaussian error scenarios show small reflectance change under present assumptions | Replace analyst-selected sigma with measured deposition statistics before using as process tolerance | Open | [Monte Carlo table](../results/v8_sensitivity/dbr_layer_error_monte_carlo.csv) |
| FB-003 | 2026-12-19 | Internal v8 sensitivity run | SiN waveguide | Scalar 2-D solver gives one bound mode at nominal 300 nm width; higher mode appears in the model at 460 and 500 nm | Confirm with full-vector solver, exact stack and mesh convergence | Open | [Waveguide sweep](../results/v8_sensitivity/waveguide_2d_cross_section_sweep.csv) |
| FB-004 | 2026-12-19 | Literature update | SnV cavity and networking | SnV cavity cooperativity and remote two-photon interference are already demonstrated in external systems | Reposition novelty around specific hybrid integration and measurable system-level benefit | Open | [Literature feedback](RECENT_LITERATURE_FEEDBACK.md) |
| FB-005 | 2026-12-19 | Internal review | Quantum protocol | Spin-photon encoding, accepted herald patterns and conditional two-spin state are not yet specified | Freeze protocol before calculating fidelity or heralding rate | Open | [Protocol scope](../04_quantum_protocol/README.md) |
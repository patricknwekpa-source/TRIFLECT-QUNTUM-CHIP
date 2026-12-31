# Synthetic motion ablation and fixed-calibration robustness v0.1

**Status: SYNTHETIC MODEL — NOT DEVICE PERFORMANCE.** This upgrade makes the existing [virtual CZ screen](LAYER2_VIRTUAL_GATE_BENCHMARK.md) easier to falsify, not more physically validated. It uses the same explicitly synthetic cavity-QED assumptions, one-port weak-excitation kernel and phase-matched detuning point.

## What changed

- Motion enabled: the two control branches see opposite cavity detunings. Reproduce the existing synthetic nominal CZ point.
- Motion removed: both branches see the identical zero detuning, with the same synthetic cavity rates and branch-visibility assumption. Give this static ablation its own local phase correction so its comparison is not penalized by a trivial phase offset. It is not a full conventional interconnect design.
- Joint robustness: hold both the nominal phase-matched setting and its local phase corrections fixed while varying visibility (0.90, 0.95, 0.98, 0.99, 0.995, 1.0), multiplicative detuning error (-10%, -5%, -2.5%, 0%, +2.5%, +5%, +10%) and internal/external cavity loss (0, 0.02, 0.05, 0.10). The 168 combinations are analyst-selected scenarios, not statistical draws. No scenario is re-optimized or allowed a nonlocal correction.

The inherited virtual displacement sensitivity is derived by phase matching, not established by a mechanical measurement or mechanical solver. The four diagonal reflection amplitudes are formed using the same input-output kernel; local phases cannot change their nonlocal phase invariant. A phase-damping Kraus pair on the control branch represents the assumed visibility. The report computes overlap with CZ for the accepted trace-nonincreasing map, and separates accepted-reflection probability from the success-weighted fidelity metric. Conventional deterministic CPTP fidelity is null whenever success depends on the computational basis input.

## Results at the tracked synthetic baseline

| Metric | Motion-enabled nominal | Static ablation |
|---|---:|---:|
| Nonlocal controlled phase | 180° | 0° |
| Success-weighted CZ fidelity | 99.5987% | 40.5544% |
| Conditional Choi overlap | 99.4984% | 25.6930% |
| Mean accepted reflection | 96.8535% | 94.9697% |

These are internally calculated scenario results. The ablation establishes that **this reduced-order model needs distinct control-dependent reflection responses** for the particular nonlocal phase mechanism. It establishes neither a hardware fidelity nor an advantage over all static or conventional gates.

Across the fixed-calibration grid, the success-weighted fidelity spans approximately 95.4671–99.9987% and mean accepted reflection spans 88.9119–98.8143%. Changes are conditional on the assumed rates, ideal nominal local correction and deterministic perturbations. Bounds are not confidence intervals, yield, measured performance, or minimum guaranteed device fidelity. Accepted reflection is not total two-node entanglement herald probability.

- [Machine-readable summary](../results/virtual_motion_robustness/summary.json)
- [All scenario rows](../results/virtual_motion_robustness/scenarios.csv)
- [Joint sensitivity heatmap](../results/virtual_motion_robustness/robustness.svg)

## Reproduce and review

From the repository root, install the numerical dependencies and run:

```bash
python simulations/virtual_motion_robustness.py
python tests/verify_virtual_motion_robustness.py
```

The regression checks nominal agreement with the pre-existing benchmark, local-only correction, zero static nonlocal phase, bounded metric values and evidence flags. The summary records the SHA-256 of the assumptions file, numerical kernel and benchmark. The physical configurations are unchanged.

## Reproduce the motion illustration locally

The [renderer](../media/render_triflect_demo.py) uses NumPy, Pillow and FFmpeg. The drawing is schematic and uses synthetic reflection amplitudes. Supply your own 32-second narration with `--audio` if desired.

```bash
mkdir -p build
python media/render_triflect_demo.py --output build/triflect_demo.mp4
```

See [the execution roadmap](BLUE_HAWK_RESEARCH_EXECUTION_ROADMAP_V0_1.md) for the next evidence milestones.

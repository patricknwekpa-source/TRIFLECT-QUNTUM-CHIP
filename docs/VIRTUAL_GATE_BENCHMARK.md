# Reproducible virtual gate-fidelity benchmark

**Status: virtual illustrative benchmark generated. It is not a TRIFLECT device measurement or validated device-specific prediction.**

The benchmark runner is \`simulations/virtual_gate_benchmark.py\`; its complete, hash-tracked assumptions are in \`config/virtual_gate_benchmark_assumptions.json\`. The generated JSON report is written to \`results/virtual_gate_benchmark/summary.json\` and uploaded by the scientific CI workflow.

## Nominal illustrative result

The current demonstration uses a generic two-qubit CNOT as a gate-channel exercise, with an explicitly hypothetical gate duration of 250 ns, per-qubit T1 values of 1.5 ms and 2.0 ms, T2 values of 150 μs and 180 μs, small coherent control/detuning terms, four active spectators, a per-spectator stochastic phase-flip probability of 0.005%, and an external leakage probability of 0.12%.

Under those assumptions, the reduced-order Kraus-channel calculation returns:

| Metric | Virtual result |
|---|---:|
| Normalized-Choi process fidelity | **99.7982%** |
| Computational-subspace average gate fidelity | **99.8386%** |
| Leakage-adjusted average gate fidelity | **99.7188%** |
| Leakage-adjusted total gate error | **0.2812%** |
| Gate duration / T1 | 0.0167% and 0.0125% |
| Gate duration / T2 | 0.1667% and 0.1389% |

The illustrative threshold is 99.5%, selected only to exercise the comparison logic. The nominal adjusted fidelity is 1.00220 times that hypothetical threshold (0.2188 percentage points above it). This is not an industry standard, funding criterion, customer requirement or foundry acceptance threshold.

## Virtual error budget

The four-factor Shapley attribution allocates the 0.2812% combined leakage-adjusted error as follows:

| Source | Contribution to total gate error |
|---|---:|
| T1/T2 decoherence | 0.1278 percentage points |
| Control distortion and detuning | 0.0016 percentage points |
| Spectator crosstalk | 0.0319 percentage points |
| Leakage | 0.1199 percentage points |
| **Combined error** | **0.2812 percentage points** |

These are model-attributed contributions within this particular synthetic channel. They are not experimental error-budget measurements. Shapley allocations include interaction terms and sum to the combined gate error.

## Sensitivity envelope

The runner also calculates three fully specified input variants. The favourable and stress cases scale the nominal gate duration, T1/T2, control errors, detuning, crosstalk and leakage by documented multipliers. They are sensitivity exercises, not probability bounds.

| Virtual profile | Leakage-adjusted average gate fidelity |
|---|---:|
| Favourable assumptions | 99.8918% |
| Nominal illustration | 99.7188% |
| Stress assumptions | 99.1750% |

## 10/50/100-qubit illustrative connectivity screen

The report includes synthetic nearest-neighbour chain graphs with an artificial 30 MHz spacing between adjacent qubit frequencies, one control channel per qubit and a declared degree capacity of two. Those fixtures demonstrate that the frequency-crowding, connectivity and control-capacity screens execute for 10, 50 and 100 nodes. They do not demonstrate that TRIFLECT can be built or operated at any of those sizes.

## Reproduce

\`\`\`bash
python simulations/virtual_gate_benchmark.py
python tests/verify_virtual_gate_benchmark.py
\`\`\`

The runner writes a SHA-256-tagged JSON report. CI runs this command and regression test and uploads the JSON report as an artifact.

## How to use this result responsibly

This benchmark is now a reproducible virtual reference point for internal engineering discussion and reviewer feedback. It should be introduced as **“illustrative virtual two-qubit gate-channel benchmark under stated assumptions”**, never as “measured TRIFLECT gate fidelity”, “validated device performance”, or “foundry yield”. To convert it into a TRIFLECT device-specific result, replace the assumptions with a frozen native-gate definition, measured/calibrated gate duration and T1/T2, experimentally supported control/crosstalk/leakage channels, and a reviewable characterization record. A CNOT model must not be treated as the chip's native gate unless the architecture confirms that gate.

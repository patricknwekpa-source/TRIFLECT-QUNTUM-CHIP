# When should the control switch?

The earlier [pulse study](TIME_DOMAIN_VIRTUAL_GATE_V0_1.md) found low fidelity when the ramp reached its midpoint one RMS pulse width before the optical peak. This synthetic follow-up changes one timing parameter while holding optical rates, structural visibility and local phase corrections fixed.

For an 8 ns intensity RMS pulse without a second transition, advancing the midpoint from 8 ns to 20 ns before the peak raises success-weighted conditional CZ fidelity from 92.6388% to 99.3330%. Mean accepted reflection changes from 96.4737% to 96.8279%. Optical acceptance excludes detector and link losses.

| Extra coupling relative to main | Earliest tested lead passing at all three timing samples | 8 ns pulse fidelity at 20 ns lead |
|---|---|---|
| 0 | 2.5 σ | 99.3330% |
| 0.2 | 2.5 σ | 99.2998% |
| 0.5 | None | 97.9811% |

The criterion requires 99% after subtracting the largest coarse-to-fine metric difference at the nominal lead and both offsets of ±0.25 σ. It only covers these three samples. The same earliest grid point works for 2, 8 and 16 ns RMS widths in the first two cases. This corresponds to 5, 20 and 40 ns lead respectively. Ramp duration scales with pulse width, so a fixed physical actuator could behave differently. Longer lead can also cost cycle time or coherence, both outside this model.

## Model and checks

The prescribed detuning multiplier is (1 + tanh(2(t/σ + lead_sigma)))/2. Four branches share an additional optical coherence c obeying dc/dt = [i(Δa + 2g) − γperp]c − iρga, with reciprocal cavity term −iρgc. Each branch has its own c amplitude. The coupling ratio ρ and detuning offset are illustrative stress inputs. This linear extension omits incoherent scattering, population transfer and actual SnV selection rules.

Fixed-step RK4 at 0.04 and 0.02 ns accumulates reflected temporal overlaps and checks energy closure and residual excitation. The ρ = 0, one-width lead limit is checked against the earlier adaptive DOP853 solver. Both use the same channel metric. The numerical differences describe discretization only.

Run from the repository root after installing the scientific dependencies.

```sh
python simulations/time_domain_virtual_gate.py
python simulations/control_timing.py
python tests/verify_control_timing.py
```

[All 126 scenarios](../results/control_timing/synthetic_sweep.csv)

Before selecting a hardware timing budget, obtain a sample-linked actuator step response, timing jitter and spin-resolved optical spectrum. Compare measured reflection with fixed-calibration predictions on held-out pulses. All experimental performance and fabrication decisions remain open.

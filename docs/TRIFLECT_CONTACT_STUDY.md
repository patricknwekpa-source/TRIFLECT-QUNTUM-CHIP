# Does the optical junction constrain the motion needed for tuning?

**TRIFLECT technical white paper · December 2026 · Computational research**

## Abstract

The proposed diamond beam serves two purposes. Its optical taper should transfer light into a silicon nitride guide, and its mechanical response should allow tuning. Contact at the overlap could improve confinement while restricting displacement. We examined this conflict with a three-dimensional electromagnetic calculation, two independent beam discretizations and a fixed-calibration pulse model.

Only **5 of 27** synthetic mechanical and tuning conditions met the 99% virtual CZ target. A stiffness change alone reduced the nominal score from 99.55% to 95.08%. The field calculation also changed with transverse domain size. These results support a contact characterization experiment. They do not establish a working gate, measured transmission, yield or readiness for fabrication.

## 1. Proposed device and evidence

The design combines a diamond nanobeam carrying a tin-vacancy spin interface, a silicon nitride guide to route light and a piezoelectric aluminium nitride actuator intended to transfer strain. The way these elements contact one another is unresolved. The interactive view separates them for inspection. It uses a 30 × 5 µm actuator footprint and illustrates the electrodes. Widths, thicknesses and separation use different display scales. The drawing sets no bonding or mask coordinates.

The candidate retains the previous cavity hole coordinates and extends the beam by 14 µm to 30.61681 µm. It uses a shared 193 nm diamond film in place of the two distinct 188 and 201 nm references. The nitride is 100 nm thick. The taper is specified by the [common profile](../simulations/shared_junction.py) and [candidate](../design/shared_diamond_candidate.json). Material sources and their limitations appear in the [nominal design](../design/nominal_integration_design_v0_2.json). The 619 nm wavelength and 2–4 K operating range are targets. The numerical indices are lossless room-temperature proxies.

## 2. Propagation calculation

The [solver](../simulations/junction_fdtd.cpp) advances all six components of Maxwell’s curl equations on a staggered 3D grid. It uses a normalized time step of 0.54 grid spacings at unit vacuum light speed. The drive is a y-polarized Gaussian sheet with 1.15 µm temporal width in distance units, centered 6 µm after launch. Its transverse Gaussian standard deviation is 90 nm. A 360 nm polynomial damping region precedes frozen boundaries. The absorber is approximate. All electric components share one area-averaged cell permittivity, which introduces interface error.

The 27 µm box spans x from −4 to +23 µm around the 21 µm overlap. A suspended diamond input leads into a joint section over silica, followed by a nitride output. Source and monitors lie near −3.15, −2.30 and +21.70 µm. The calculation includes the input blend and taper, excludes the cavity mirrors and actuator, and launches a localized field rather than an eigenmode. In the lift case the entire input diamond moves relative to the fixed source. The gap result can therefore include a launch change.

At 619 nm we sum the real part of Ey Hz* − Ez Hy* over each transverse monitor, averaging adjacent half-cell magnetic fields and using their half-time phase. The ratio divides output net flux by input net flux. Constant area and normalization factors cancel within each run. The time diagnostic is the absolute ratio change between 88 and 110 µm of vacuum propagation time, up to rounding. Flux sums include backward waves and radiation. A unit ratio need not imply lossless guided transfer.

| Case | Net plane ratio |
|---|---:|
| Straight diamond control, 50 nm grid | 0.98960 |
| Nominal, 50 nm | 0.91600 |
| Nominal, 40 nm | 0.92848 |
| Nominal, 33.33 nm | 0.92999 |
| Wider domain at 40 nm | 0.95699 |
| 40 nm lift at 40 nm | 0.85002 |
| 100 nm lateral offset at 40 nm | 0.93561 |
| 183 nm diamond at 40 nm | 0.92927 |
| 203 nm diamond at 40 nm | 0.92747 |

The transverse half-width change from 1 to 1.2 µm moved the ratio by 2.85 percentage points. That exceeds the changes from either thickness perturbation and the lateral offset. We cannot rank those variants. The straight control itself changed by 4.55 points when the time window changed. The 10 nm nitride tip remains smaller than every cell. See [all monitor readings](../results/twin/flux.json).

**Decision:** withhold a guided efficiency. Required checks include a longer control run, independent absorber and domain sweeps, finer tip resolution, source-mode normalization, reflected-field subtraction, guided output mode projection, radiation accounting, polarization and sample-specific dispersion. The field study tests the junction alone. Full-chip and cryogenic electromagnetic verification remain open.

## 3. Two mechanical calculations

A clamped Euler–Bernoulli beam under a fixed out-of-plane tip force represents a load sensitivity test. Uniformly distributed bilateral springs connect the last 21 µm to rigid ground. Their total stiffness is 0, 1 or 100 times the nominal free tip stiffness. These values span hypotheses. They do not measure adhesion. Both support and drive are surrogates. The model omits the holes, piezoelectric stress tensor, preload, friction, unilateral separation and actuator inertia.

A 160-element cubic beam model solves static equilibrium and the lowest generalized eigenpair. An 80-element calculation checks refinement. A second method integrates the cantilever flexibility kernel G(x,y) = ∫(x−u)(y−u)/EI(u) du from zero to the smaller of x and y. It solves the spring reactions at 400 midpoint stations with 4,096 beam integration intervals. Maximum absolute disagreement across normalized probe and tip motions was 0.00000978 or less. Both numerical methods share the physical assumptions.

The probe sits 4.597655 µm from the anchor. Signed displacement is normalized to its free 193 nm response. The model assumes tuning proportional to this displacement. The actual strain-to-frequency map must be measured independently. A negative value under strong restraint is possible for a bilateral foundation. It does not prove the real contact can sustain tension.

## 4. Pulse and protocol results

We froze the reference detuning and local phase correction from the [synthetic configuration](../config/layer2_virtual_gate_benchmark_assumptions.json). The detuning magnitude parameter is the signed mechanical gain times the reference plus a differential tuning perturbation of −50, 0 or +50 MHz converted to angular frequency. Three supports, three film thicknesses and three perturbations give 27 test conditions. These are one grid of stress cases without a manufacturing probability distribution.

For a settled 2 ns RMS pulse we trace temporal modes into a Gram matrix, include assumed structural visibility and apply the fixed local correction. For corrected matrix M and target diagonal v = (1,1,1,−1), the success-weighted score is (tr M + v† M v)/(5 tr M). Average reflection acceptance is tr M / 4. A pass requires the score minus the absolute coarse-to-fine difference to reach 0.99. This numerical guard does not account for model uncertainty. Coherent logical motion remains hypothetical.

| Support at 193 nm, zero tuning error | Signed motion | Frequency ratio | Virtual CZ | Mean accepted reflection |
|---|---:|---:|---:|---:|
| Free | 1.000 | 1.000 | 99.55% | 96.83% |
| 1× | 0.713 | 1.160 | 95.08% | 96.22% |
| 100× | −0.021 | 5.523 | 38.94% | 95.00% |

The separate paired-node calculation uses a balanced or half-power second arm. It combines two identical spin reflection waveforms at zero delay with assumed 75% detection efficiency, 0.0001 false-click probability and 0.995 coherence. This duplicates the gate grid for reporting only. It does not double the number of independent gate tests. Arm power is independent of net field flux. No unqualified propagation ratio enters the channel.

## 5. Thermal feedback, detection and leakage

A second branch replays the fast, noisy delayed controller with a fixed 0.25 gain. It scales the mechanical response by the signed static gain. The prior 300 ns cycle, oscillator, heat relaxation, cross-talk, readout noise, three-cycle delay and detector recovery assumptions remain fixed. The frequency ratio from the beam model is diagnostic only. No physical bandwidth is inferred. Each of 18 support, film and arm combinations uses the same eight seeds (801–808) with 64 cycles each. The resulting 9,216 cycles are correlated.

For 193 nm and equal arm powers, 504, 439 and 0 cycles out of 512 cleared 99% conditional Bell fidelity in support order. At half power none did for that thickness. The click-weighted fidelity range across seeds spans 98.73–99.22% for the moderate, balanced case. These ranges express simulation variability. They are neither measurement intervals nor independent Bernoulli trials.

The leakage panel reads the separate four-level emission calculation. At excitation 0.02 it gives approximately 1.26 × 10⁻⁷ leakage conditional on a click. Its ideal parity projection is hypothetical. That number cannot establish CZ leakage or detector performance.

## 6. Next falsifiable experiment

1. Identify one sample and record its support footprint, film thickness, interface gap, guide alignment and actual cryogenic optical constants with uncertainty.
2. Use calibrated displacement and frequency references. Record drive-off, forward and reverse sweeps, phase lag and hysteresis, then compare free and supported controls where available.
3. Record cavity shift, coherent spin-resolved reflection, input and output power and background on that same sample. Separate loss, dark counts, missed events and leakage.
4. Freeze acceptance, corrections and error budgets before examining held-out runs. If displacement does not predict the signed shift, or collection loss cancels the benefit, revise the support design before proposing a two-node test.

[Replay guide](TWIN_REPRODUCTION.md) · [Interactive viewer](../results/twin/index.html) · [Machine-readable results](../results/twin/screen.json)

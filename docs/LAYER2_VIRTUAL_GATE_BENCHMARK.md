# Layer 2 motion-controlled reflection CZ — virtual benchmark

<sub>TRIFLECT v8.4.2 · Architecture-specific numerical screen · 19 December 2026</sub>

## Headline result

This benchmark is the first virtual result in the repository that follows TRIFLECT's proposed gate mechanism directly: **Layer 2 logical motion → interlayer displacement transfer → Layer 1 cavity detuning → spin-dependent SnV reflection**.

The selected synthetic parameter point produces a CZ nonlocal phase after ideal local phase feed-forward. The resulting accepted-reflection channel gives:

| Metric | Virtual result |
|---|---:|
| **Success-weighted average gate fidelity, conditioned on accepted reflection** | **99.5987%** |
| Conditional normalized-Choi process fidelity | 99.4984% |
| Mean accepted-reflection probability per attempt, maximally mixed input | 96.8535% |
| Accepted-reflection probability across computational basis inputs | 96.0782%–97.6289% |
| Nonlocal controlled phase | 180.0000° |
| Structural branch-coherence visibility assumed | 99.0% |
| Target operation | Controlled-Z (CZ) |

<blockquote>
**Interpret this as a virtual architecture benchmark, not a measured or calibrated TRIFLECT device fidelity.** The input values are analyst-selected synthetic assumptions. The local phase feed-forward is ideal, and the accepted probability depends on input state. The benchmark therefore reports conditional process fidelity and success-weighted average fidelity; it does not invent a conventional deterministic CPTP average gate fidelity.
</blockquote>

The result demonstrates that the current reduced-order model can connect the intended Layer 2 control mechanism to a nonlocal two-qubit phase and evaluate a heralded gate channel. It does not yet demonstrate that the physical device can reach these values.

## Model path

```mermaid
flowchart LR
  A["Layer 2 logical |0> / |1>"] --> B["Distinct structural coordinates"]
  B --> C["Interlayer displacement transfer"]
  C --> D["Layer 1 cavity detuning"]
  D --> E["Spin-selective SnV reflection"]
  E --> F["Four complex amplitudes"]
  F --> G["CZ nonlocal phase + local Z feed-forward"]
  G --> H["Heralded process fidelity and success"]
```

The computational basis is `|Layer 2 control, Layer 1 SnV spin>` in the order `|00>, |01>, |10>, |11>`. For a single interaction, the reflected logical operator is diagonal:

[
K_{mathrm{refl}}=operatorname{diag}(r_{00},r_{01},r_{10},r_{11}).
]

The virtual CZ phase point is found by solving the spin-branch reflection phase at a positive detuning (d), then applying symmetric control detunings (-d,+d). The resulting nonlocal phase is

[
phi_{mathrm{nl}}=arg!left(r_{00}r_{11}r_{01}^{*}r_{10}^{*}ight)=pi.
]

The cavity response reuses the repository's single-sided weak-excitation SnV input-output model:

[
r(Delta_c,Delta_a)=1-rac{kappa_{mathrm{ex}}}
{kappa/2-iDelta_c+g^2/(gamma_perp-iDelta_a)},
qquad
gamma_perp=gamma/2+gamma_phi.
]

A phase-damping channel with visibility (V) models loss of coherence between the two Layer 2 structural branches. The benchmark then applies ideal virtual single-qubit Z corrections to remove branch-local phases. The nonlocal CZ phase is not corrected away.

## Synthetic operating point

| Input | Value | Evidence status |
|---|---:|---|
| Wavelength | 619 nm | Shared design reference; not a measured sample result |
| Temperature | 3 K | Inside the project's 2–4 K design range; not a measured sample result |
| Layer 2 coordinates | (-1) nm, (+1) nm | Synthetic logical trajectories |
| Interlayer transfer gain | 1.0 | Synthetic |
| Cavity detuning pair | (-2.4993200	imes10^9, +2.4993200	imes10^9) rad/s | Numerically phase-matched virtual setting |
| External cavity energy-decay rate, (kappa_{mathrm{ex}}) | (5.0	imes10^9) rad/s | Synthetic |
| Internal cavity energy-decay rate, (kappa_i) | (1.0	imes10^8) rad/s | Synthetic |
| Emitter-cavity coupling, (g) | (5.0	imes10^9) rad/s | Synthetic |
| Emitter population-decay rate, (gamma) | (1.0	imes10^8) rad/s | Synthetic |
| Pure-dephasing rate, (gamma_phi) | (1.0	imes10^7) rad/s | Synthetic |
| Structural branch visibility | 0.99 | Synthetic assumption |

The corresponding virtual displacement-to-detuning sensitivity is (2.4993200	imes10^9) rad s(^{-1}) nm(^{-1}). It is derived by phase matching, not taken from a mechanical simulation or measurement.

## Fidelity and heralding definitions

For a heralded map with accepted Kraus operators (K_j), the conditional process metric is computed from the target-unitary Choi overlap:

[
F_{mathrm{proc|acc}}=
rac{sum_j|operatorname{Tr}(U_{mathrm{CZ}}^dagger K_j)|^2}
{d,operatorname{Tr}(sum_j K_j^dagger K_j)},
qquad d=4.
]

The success-weighted average gate metric used by the existing repository convention is

[
F_{mathrm{sw,avg}}=
rac{operatorname{Tr}(E)+
sum_j|operatorname{Tr}(U_{mathrm{CZ}}^dagger K_j)|^2}
{(d+1)operatorname{Tr}(E)},
qquad E=sum_jK_j^dagger K_j.
]

Here (E) is not proportional to identity: accepted-reflection probability differs between computational basis inputs. Consequently, the standard deterministic CPTP average-gate-fidelity relation is not applicable and is returned as null. The success probability shown above is the average accepted-reflection probability over a maximally mixed two-qubit input, not an end-to-end two-node heralding probability.

## Sensitivity screen

The sweeps are deterministic what-if scenarios, not uncertainty distributions.

![Layer 2 virtual CZ sensitivity chart](../results/layer2_virtual_gate/sensitivity.svg)

### Structural branch visibility

| Visibility | Success-weighted average gate fidelity |
|---:|---:|
| 90.0% | 95.9988% |
| 95.0% | 97.9988% |
| 98.0% | 99.1987% |
| 99.0% | 99.5987% |
| 99.5% | 99.7987% |
| 100.0% | 99.9987% |

### Internal cavity loss

With the phase point re-optimized for each scenario, increasing (kappa_i/kappa_{mathrm{ex}}) from 0.00 to 0.10 reduces mean accepted reflection from 98.8143% to 89.7235%. The success-weighted average gate metric changes from 99.5971% to 99.4452%.

### Detuning calibration

A fixed nominal phase-matched setting is evaluated with a multiplicative detuning calibration error. At ±1% detuning error, the nonlocal phase error is approximately −1.15° / +1.14°, and the success-weighted average gate metric remains around 99.59%. At ±5%, the phase error grows to approximately −5.87° / +5.59° and the metric falls to roughly 99.44% / 99.46%.

Full sweep data are in [sensitivity.csv](../results/layer2_virtual_gate/sensitivity.csv); the complete machine-readable report is [summary.json](../results/layer2_virtual_gate/summary.json).

## Reproduce

From the repository root, with the standard Python numerical dependencies installed:

```bash
python simulations/layer2_virtual_gate_benchmark.py
python tests/verify_layer2_virtual_gate_benchmark.py
```

The runner writes:
- `results/layer2_virtual_gate/summary.json`
- `results/layer2_virtual_gate/sensitivity.csv`
- `results/layer2_virtual_gate/sensitivity.svg`

The configuration is [layer2_virtual_gate_benchmark_assumptions.json](../config/layer2_virtual_gate_benchmark_assumptions.json). It is deliberately separate from the fail-closed physical input template for the controlled-reflection gate.

## What this benchmark still omits

- Measured or mechanically simulated Layer 2 trajectories and a calibrated Layer 2-to-Layer 1 transfer map.
- A physical cavity-detuning sensitivity derived from the actual deformed nanobeam structure.
- Sample-specific SnV cavity rates, spin selection rules, spectral diffusion and multi-level dynamics.
- Pulsed optical wavepackets, temporal/spectral mode mismatch, other optical ports and photon collection paths.
- Detector POVMs, dark counts, detector inefficiency, click patterns and feed-forward errors.
- Full two-node conditional spin evolution, leakage and end-to-end entanglement generation rate.

**Engineering conclusion:** this is a useful virtual design point and a reproducible starting benchmark for optimization. It is not a prediction of fabricated TRIFLECT performance. The next upgrade should replace each synthetic input with a sourced or measured value while preserving the same regression and reporting pipeline.

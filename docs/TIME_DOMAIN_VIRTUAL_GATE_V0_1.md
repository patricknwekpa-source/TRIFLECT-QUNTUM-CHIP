# Time-domain virtual controlled-reflection gate — v0.1

**Status: synthetic research screen only.** This model extends the steady-state Layer 2 benchmark into pulsed coherent-amplitude dynamics. It does not verify a fabricated chip, coherent mechanical qubit, physical gate, detector, two-node entanglement or fabrication readiness.

## 99%+ gate-fidelity research target

The requested engineering target is **at least 99% success-weighted average fidelity** to the virtual controlled-Z operation. This is a *conditional* accepted-reflection metric, not deterministic CPTP fidelity. Accepted reflection probability, basis-dependent success, temporal overlap and conditional Choi fidelity must accompany it. No measurement claim follows from crossing the threshold.

For the frozen synthetic rates, steady-state phase-matched detuning and local phase correction used throughout the screen:

| Prescribed control trajectory | Intensity RMS pulse width | Success-weighted CZ | Mean accepted reflection | 99% screen |
|---|---:|---:|---:|---|
| Settled | 0.25 ns | 89.9962% | 95.7000% | FAIL |
| Settled | 0.5 ns | 98.1551% | 96.5422% | FAIL |
| Settled | 1 ns | 99.3505% | 96.7777% | PASS |
| Settled | 2 ns | 99.5456% | 96.8346% | PASS |
| Settled | 8 ns | 99.5956% | 96.8524% | PASS |
| Late ramp | 8 ns | 92.6388% | 96.4737% | FAIL |
| Ringing | 8 ns | 99.4863% | 96.8503% | PASS |

Nine of fourteen predeclared scenarios cross the synthetic numerical screen. The settled 32 ns case approaches the previous steady-state result. This is neither a yield nor a probability of achieving 99% in hardware. Very short pulses and late switching fail despite high accepted reflection. Do not remove failing cases or retune the local correction per case to inflate results.

## Coherent-amplitude dynamics

For control branch c and spin branch s, the single-sided weak-excitation cavity and emitter coherences obey (angular rates converted to ns⁻¹ internally):

```
 da/dt = (i Δc(t) − (κex + κi)/2) a − i g_s b + sqrt(κex) u(t)
 db/dt = (i Δa − γ_perp) b − i g_s a
 v(t) = u(t) − sqrt(κex) a(t)
 γ_perp = γpopulation/2 + γpure
```

The Gaussian amplitude u is normalized to unit integrated intensity; the specified width is the intensity RMS width, not FWHM. The coupled spin uses g; the uncoupled spin uses zero. Initial amplitudes are zero. The coherent input-output balance includes intrinsic cavity dissipation, effective emitter coherence loss and terminal stored excitation. Modeling pure dephasing as loss of coherent amplitude is **not** a master-equation treatment of all scattered photons. No multilevel SnV, spectral diffusion, drive saturation, incoherent emission collection or real detector event model is included.

The antisymmetric detuning magnitude and correction are fixed by the existing static synthetic benchmark. Settled motion is constant; the late-ramp stress case multiplies it by (1+tanh((t+σ)/(0.5σ)))/2; ringing adds an illustrative 8% cosine modulation with 5 ns period and Gaussian envelope centered at −σ, width parameter 4σ. These are prescribed curves, not mechanically solved trajectories. In particular, a classical AlN response does not establish two coherent structural quantum branches.

## Temporal-mode channel

For four branch output temporal modes indexed in control-spin basis order, integrate the Gram matrix G_ij = ∫ v_i(t) v_j(t)* dt. Trace over the outgoing mode; multiply off-control-block coherence by the declared structural visibility and apply only the same fixed local phase correction. The resulting C is a positive semidefinite Schur multiplier; its diagonal gives state-dependent acceptance. These amplitudes capture temporal-mode mismatch even if reflected powers agree.

For target Z = diag(1,1,1,−1), let p = Tr C and A = z† C z with z the target diagonal. The accepted normalized Choi overlap is A/(4p); success-weighted average fidelity is (p+A)/(5p); mean acceptance is p/4. A deterministic CPTP fidelity is returned as null for these lossy scenarios. Report the minimum pairwise normalized temporal-mode overlap independently. This accepted probability is not an end-to-end heralding probability or a two-node rate.

## Numerical validation

DOP853 integration starts eight pulse widths before the center and ends eight pulse widths plus 20 ns after it. A coarse/fine pair changes sampling from 0.04 to 0.02 ns and tightens tolerances. The solver checks passive energy balance, terminal excitation, input normalization, finite values and positive semidefinite channel/acceptance. Both fidelity and acceptance refinement deltas must stay below 1e-5. The screening guard is fine fidelity minus its observed refinement difference, **not** a rigorous uncertainty interval. CI verifies ideal CZ, uniform loss, orthogonal temporal modes, nonlocal correction rejection, no-motion ablation, long-pulse limit, evidence flags and the presence of failed target cases.

Run from repository root:

```bash
python simulations/time_domain_virtual_gate.py
python tests/verify_time_domain_virtual_gate.py
```

[Machine-readable summary](../results/time_domain_virtual_gate/summary.json) · [All scenarios](../results/time_domain_virtual_gate/scenarios.csv) · [Diagnostic plot](../results/time_domain_virtual_gate/pulse_screen.svg)

## Next technical decisions

1. Measure actual actuator settling and ringing, displacement-to-cavity response and phase noise; replace prescribed trajectories with a validated mechanical response.
2. Extend the optical model to a reviewed multilevel open-system treatment and detector outcomes; verify against independent numerical solutions.
3. Freeze the accepted event, leakage and feed-forward definitions and collect phase-referenced pulsed spin-dependent reflection at the chosen reference planes.
4. Reconstruct the accepted process from a qualified sample with uncertainty; report conditioning, acceptance and independent review. A true 99%+ claim requires appropriate evidence and uncertainty, not this screen.
5. Only then evaluate matched two-node Bell-state fidelity, accepted rate and performance against a baseline architecture. Physical solver and fabrication gates stay closed.

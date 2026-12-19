# Gate realism, scalability and fabrication-yield analysis

**Status: reduced-order analysis engine implemented; no reviewed TRIFLECT gate/noise/process dataset has been supplied.**

The entry point is \`simulations/gate_realism_scaling.py\`; the blank input contract is \`config/gate_realism_scaling_template.json\`. It complements rather than replaces \`simulations/quantum_gate_fidelity.py\`. The existing Kraus/Choi tool characterizes a supplied channel. This new engine constructs a limited local noise channel from reviewed coherence, control, crosstalk and leakage inputs, then evaluates network and manufacturing sensitivities.

## Noise realism and gate speed

For each qubit participating in the represented one- or two-qubit gate, provide \(T_1\), \(T_2\), gate duration, coherent control overrotation, detuning, control-error axis, active spectator count, per-spectator crosstalk probability and leakage probability.

The model decomposes pure dephasing using

\[
\frac{1}{T_\phi}=\frac{1}{T_2}-\frac{1}{2T_1},
\]

and requires \(T_2\leq 2T_1\). During gate duration \(t_g\), amplitude damping uses \(\gamma=1-e^{-t_g/T_1}\); pure dephasing applies the corresponding exponential coherence decay. The duration exposure ratios \(t_g/T_1\) and \(t_g/T_2\) are also reported per participant and at the worst participant.

Control distortion is a coherent local rotation applied after the target gate. The accumulated angle combines a supplied pulse/control overrotation with \(2\pi\Delta f\,t_g\) from the supplied detuning. Crosstalk is a reduced-order independent local Z-phase-flip channel, with effective odd-parity probability \(\tfrac{1}{2}[1-(1-2p_{\mathrm{xt}})^m]\) for \(m\) active spectators. Leakage is an externally supplied probability, assumed orthogonal to the computational target output for the adjusted metric.

The engine composes these channels as Kraus operators and calculates normalized-Choi process fidelity and average gate fidelity. It does not infer \(T_1\), \(T_2\), detuning, pulse distortion, leakage or crosstalk from a layout. The simplified channel is not a pulse-level Hamiltonian simulation, randomized-benchmarking measurement, full correlated-noise model or device-specific quantum process tomography.

## Error budget

The report uses four-factor Shapley attribution for T1/T2 decoherence, control distortion, crosstalk and leakage. It evaluates all 16 subsets of these factors and allocates interaction terms symmetrically. The four signed contributions sum to the combined leakage-adjusted gate infidelity. Contributions are displayed as fractions and percentage points.

This is preferable to subtracting four independent one-at-a-time estimates from a combined result, which can double-count interactions. A contribution can be negative when a coherent error partially cancels another error. The values remain model-attributed components, not separately measured percentages.

## 10-, 50- and 100-qubit scaling screen

Each reviewed network scenario must supply:
- one resonance/control frequency per qubit;
- the actual coupling-edge list;
- required and available control-channel counts;
- the maximum supported coupler degree;
- a reviewed minimum connected-pair frequency separation.

The report evaluates graph connectivity, mean and maximum degree, minimum frequency separation over connected pairs, crowded-edge count/fraction, channel shortfall and declared coupler-degree capacity. It then recalculates the representative gate at the scenario's maximum graph degree, using that degree as the active-spectator count.

This is a transparent first-pass screen. It does **not** diagonalize a 10/50/100-qubit interacting Hamiltonian, optimize frequency allocation, simulate simultaneous gates, extract microwave wiring parasitics, account for resonator modes or calculate a true crosstalk matrix. The supplied graph and thresholds are design inputs, not inferred physical facts.

## Fabrication Monte Carlo and yield

Each fabrication parameter declares its native unit, distribution and bounds, plus sensitivity coefficients mapping a unit deviation to:
- fractional gate-duration change;
- control rotation error;
- detuning shift;
- leakage probability change;
- crosstalk probability change;
- fractional T1 and T2 change.

Each parameter must cite a reviewed sensitivity source such as measured process splits, a calibrated device model or a validated multiphysics sweep. The model samples the declared distributions, recomputes gate fidelity for each scale scenario and reports the fraction of simulated gates meeting the requested average-gate-fidelity threshold, including distribution percentiles and invalid sample counts.

A ±5% junction-resistance range is relevant only if the frozen architecture actually contains that junction element. Lithographic drift bounds must be based on the selected process capability. The code does not assume that either example applies to TRIFLECT.

Normal-bounded draws are clipped to the declared bounds. Parameters are sampled independently; spatial wafer correlations, covariance and non-Gaussian process tails are not included unless a future extension adds them. The resulting percentage is conditional on the supplied probability distributions and sensitivity coefficients. It is not a measured foundry yield or a wafer-level qualification.

## Run

Keep the template incomplete. After cloning it to a separate reviewed file and filling all fields from traceable sources:

\`\`\`bash
python simulations/gate_realism_scaling.py --config config/gate_realism_scaling_reviewed.json
python tests/verify_gate_realism_scaling.py
\`\`\`

The standard CI checks include synthetic fixtures for amplitude damping/dephasing, gate duration, coherent rotation, crosstalk, leakage, Shapley-budget closure, frequency crowding, graph scaling and Monte Carlo propagation. Synthetic fixtures verify implementation only; they are not TRIFLECT device performance.

## Evidence required before a fundability or foundry claim

A defensible project result needs actual calibrated \(T_1/T_2\), gate duration and control response; a measured or independently validated crosstalk model; leakage characterization; the frozen qubit/resonator frequency plan and connectivity; wiring/control-channel and coupler capacity; selected process design rules; measured process distributions; and parameter-to-performance sensitivities verified against process splits or a validated physical model.

Do not claim 99.9%/99.99% gate fidelity, 80–90% manufacturing yield, 10/50/100-qubit viability, or foundry readiness from synthetic CI checks or the blank input template.

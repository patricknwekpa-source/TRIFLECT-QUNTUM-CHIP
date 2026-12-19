# TRIFLECT heralded two-qubit gate fidelity

## Why a separate gate model is needed

TRIFLECT's gate-control concept is now represented as Layer 2 structural/motional control mapped through a calibrated interlayer path to a spin-conditioned reflected response at Layer 1. The architecture-specific reduced-order chain is implemented in [LAYER_COUPLED_GATE_MODEL.md](LAYER_COUPLED_GATE_MODEL.md) and simulations/layer_coupled_gate.py. It derives a composite logical operation from the ordered Layer 2 movement sequence and the calibrated Layer 1 reflection operators.

A heralded Bell-pair generation event is a state-preparation primitive; it is not automatically a logical CZ, CNOT or other two-qubit gate. The existing two-node model reports conditional Bell-state fidelity and entanglement metrics. Those must not be relabelled as gate fidelity.

This module establishes the more general process-level characterization for reviewed detector-conditioned gate outcomes and leakage. The layer-coupled first version supports one accepted reflection branch; use this outcome-resolved model when several accepted detector outcomes, distinct feed-forward maps or leakage effects must be represented. Until the transfer response, target unitary and complete process data are physically reviewed, TRIFLECT has no defensible device gate-fidelity percentage.

## Input contract

Start from config/triflect_heralded_gate_template.json and create a separate reviewed input file. Do not fill the shared template with illustrative values.

Required inputs:
- A reviewed 4x4 target two-qubit unitary.
- The accepted detector outcomes used to declare the herald.
- Computational-output Kraus operators for every accepted outcome, after all outcome-dependent feed-forward/Pauli-frame corrections have mapped the states into the same logical output frame.
- A positive-semidefinite 4x4 leakage effect for every accepted outcome. This records heralded population outside the two-qubit computational output space.
- Protocol, process/tomography, detector calibration, sample/device, operating-point and uncertainty provenance.
- Independent review of the target gate, accepted outcomes, channel data, leakage treatment and feed-forward frame.

The computational Kraus operators and leakage effect for each outcome must add to an accepted-event input effect. The sum of all accepted-event effects must be positive and no larger than identity. The residual I minus E_herald is the no-herald effect. The solver rejects incomplete or nonphysical effects rather than silently renormalising them.

## Metrics and definitions

Let K_{o,j} be the computational-output Kraus operators for accepted outcome o, already corrected into a common logical frame. Define

\[
S_{\mathrm{comp}}=\sum_{o,j}K_{o,j}^{\dagger}K_{o,j},
\qquad
L=\sum_o L_o,
\qquad
E_{\mathrm{herald}}=S_{\mathrm{comp}}+L.
\]

The accepted-herald probability for a maximally mixed computational input is

\[
P_{\mathrm{herald}}=\frac{\mathrm{Tr}(E_{\mathrm{herald}})}{d},
\quad d=4.
\]

The conditional leakage fraction is

\[
p_{\mathrm{leak}|\mathrm{herald}}
=\frac{\mathrm{Tr}(L)}{\mathrm{Tr}(E_{\mathrm{herald}})}.
\]

For a target unitary U, let

\[
T=\sum_{o,j}\left|\mathrm{Tr}(U^{\dagger}K_{o,j})\right|^2.
\]

The normalized-Choi overlap conditioned on a computational output is

\[
F_{\mathrm{Choi}|\mathrm{comp}}
=\frac{T}{d\,\mathrm{Tr}(S_{\mathrm{comp}})}.
\]

The success-weighted Haar-average fidelity among heralded events, counting leakage as zero overlap with the ideal computational target, is

\[
F_{\mathrm{avg}|\mathrm{herald}}
=\frac{\mathrm{Tr}(S_{\mathrm{comp}})+T}
{(d+1)\,\mathrm{Tr}(E_{\mathrm{herald}})}.
\]

The success-weighted computational-output-only average is

\[
F_{\mathrm{avg}|\mathrm{comp}}
=\frac{\mathrm{Tr}(S_{\mathrm{comp}})+T}
{(d+1)\,\mathrm{Tr}(S_{\mathrm{comp}})}.
\]

If and only if S_comp equals p_comp times identity, the computational success probability is input-state independent and the conditioned computational map is CPTP after normalization. In that case the familiar CPTP average-gate-fidelity relation applies and the report supplies the standard CPTP average gate fidelity. If success depends on the input state, the report does not present this weighted metric as an ordinary CPTP average gate fidelity; it provides the explicit success-weighted quantity and the exact success-effect eigenvalue range instead.

The Haar sampler separately reports unweighted conditional means and success-weighted conditional means. They differ when the success probability depends on the input state. Sampled minima are not rigorous worst-case bounds.

## Interpretation boundary

- Bell-state fidelity evaluates a postselected two-spin state produced by a resource-generation protocol.
- Heralded gate fidelity evaluates a specified logical operation across a set of logical inputs, conditioned on accepted detector outcomes.
- Heralding probability is the probability of the accepted event per attempted operation.
- Leakage is the probability of accepted events whose output is outside the computational space.
- No-herald probability is separate from accepted-event leakage.
- DBR reflectance, optical transmission and detector efficiency are component/system efficiencies, not quantum gate fidelities.

The model does not infer a logical gate from the current Bell-pair protocol. It requires a concrete target two-qubit unitary and complete outcome-resolved process inputs. The leakage effect accounts for probabilities only; coherence between the computational and external leakage subspaces is not reconstructed.

## Run

The blank template should remain blocked:

    python simulations/triflect_heralded_gate_fidelity.py --expect-blocked
    python tests/verify_triflect_heralded_gate_fidelity.py

After a specific gate protocol and its process data have been reviewed, create a separate input file, for example:

    python simulations/triflect_heralded_gate_fidelity.py --config config/triflect_heralded_gate_reviewed.json

## Synthetic verification boundary

Synthetic tests check:
- a target ideal gate with constant herald probability and a separate leakage fraction;
- an input-dependent herald probability, for which the ordinary CPTP average gate fidelity is deliberately withheld;
- aggregation of multiple accepted detector outcomes after feed-forward;
- rejection of effects above identity, negative leakage effects and incomplete outcome records;
- continued blocking of the default template.

All synthetic numbers are algebraic test fixtures only. They are not TRIFLECT device results, targets or predictions.

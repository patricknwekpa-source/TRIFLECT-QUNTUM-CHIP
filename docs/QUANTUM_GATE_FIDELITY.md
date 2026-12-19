# Quantum gate-fidelity analysis

**Status: analysis engine implemented; no TRIFLECT gate process has been measured or supplied.**

The entry point is `simulations/quantum_gate_fidelity.py`. The blank input contract is `config/quantum_gate_fidelity_template.json`.

## Inputs

A reviewed input file must contain:
- the computational dimension and target unitary (U);
- a complete set of computational-subspace Kraus operators (K_i) representing a CPTP channel;
- a separately measured/modelled leakage probability;
- process-tomography or model provenance, calibration record, device/sample and operating point;
- review of the target gate, channel and leakage treatment.

Matrices use either real numeric arrays or trailing `[real, imaginary]` pairs. A square computational-space Kraus set must satisfy (sum_i K_i^dagger K_i=I). The solver rejects non-trace-preserving input rather than silently renormalising it.

## Reported metrics

For dimension (d), normalized-Choi process fidelity is

[
F_{mathrm{process}}=rac{1}{d^2}sum_i
left|operatorname{Tr}(U^dagger K_i)ight|^2.
]

For a trace-preserving channel, average gate fidelity is

[
F_{mathrm{avg}}=rac{dF_{mathrm{process}}+1}{d+1}.
]

The engine also samples Haar-random pure input states, applies the actual channel and compares the output with (U|psiangle). It reports mean, standard deviation, 5th percentile and minimum sampled fidelity. The minimum sampled value is not a certified worst-case bound.

Leakage is supplied separately. Under the explicit assumption that leaked output is orthogonal to the target computational output, the reported leakage-adjusted average fidelity is

[
F_{mathrm{avg,adjusted}}=(1-p_{mathrm{leak}})F_{mathrm{avg}}.
]

An uncertainty ensemble can contain multiple reviewed Kraus-channel realisations and leakage probabilities. The report gives mean, standard deviation and lower-percentile fidelity statistics across those realisations.

## Important distinction

The Bell-state fidelity emitted by `simulations/spin_photon_heralding.py` is a **state fidelity** for a postselected two-spin state. It is not automatically a gate fidelity. Gate fidelity requires a channel/process characterization over a set of inputs, represented here by Kraus operators or a reconstructed process matrix. Do not relabel one Bell-state overlap as a universal two-qubit gate fidelity.


## Heralded logical gates are a separate case

The engine above requires a complete computational-space CPTP channel. It is not the right calculation for a trace-decreasing heralded operation whose success probability can depend on the logical input. For a specifically defined TRIFLECT two-qubit gate, use [TRIFLECT_HERALDED_GATE_FIDELITY.md](TRIFLECT_HERALDED_GATE_FIDELITY.md) and `simulations/triflect_heralded_gate_fidelity.py`. That module accepts outcome-resolved computational Kraus operators and leakage effects, checks the aggregate accepted-event effect against identity, reports heralding probability and conditional leakage, and distinguishes a standard CPTP average gate fidelity from a success-weighted conditional fidelity. It still requires a reviewed logical target unitary and process inputs.

A remote Bell-pair generation protocol with no defined logical gate continues to be evaluated using conditional Bell-state fidelity, heralding probability and entanglement measures, not gate fidelity.

## Run

```bash
python simulations/quantum_gate_fidelity.py --config config/gate_characterization_reviewed.json
```

Synthetic unit tests check the identity channel, a qubit amplitude-damping channel, the leakage adjustment and a small uncertainty ensemble. Synthetic numbers are implementation tests only, not TRIFLECT performance data.

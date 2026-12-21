# TRIFLECT single-node distinctive-mechanism validation

## Purpose and status

This package turns the proposed distinctive mechanism into a falsifiable, sample-specific experiment:

**measured actuator motion -> measured cavity-resonance displacement -> probe-minus-cavity detuning -> spin-dependent complex optical reflection -> heralded spin-photon process.**

The package is implemented as an evidence validator around the existing reduced-order models:
- `simulations/layer2_motion_cavity_reflection.py` maps a reviewed structural coordinate through the interlayer transfer and cavity sensitivity to spin-conditioned reflection amplitudes.
- `simulations/sn_v_cavity_qed_input_output.py` supplies the single-sided, weak-excitation cavity-QED input-output relation.
- `simulations/triflect_heralded_gate_fidelity.py` analyzes the accepted-outcome Kraus maps, leakage and state-dependent heralding effects.

The new validator requires hashed raw measurements, two independent reviewers from distinct affiliations, a sample-matched process reconstruction, and a bootstrap ensemble. The default template is deliberately blocked. No TRIFLECT raw dataset has been added by this software change, so there is no measured TRIFLECT demonstration or numerical TRIFLECT fidelity to report yet.

## Physical chain and sign convention

Let (x) be the measured displacement coordinate of the cavity-bearing structure and (omega_c(x)) the measured cavity resonance. The local optomechanical response is estimated from the resonance sweep:

[
S_{omega x} = rac{domega_c}{dx}
= 2pi rac{df_c}{dx}.
]

The cavity-QED input-output model uses the probe-minus-cavity convention:

[
Delta_c(x)=omega_L-omega_c(x),qquad
rac{dDelta_c}{dx}=-S_{omega x}.
]

The sign is important. A positive measured cavity-frequency shift with displacement is a negative change in probe-minus-cavity detuning at fixed laser frequency. The validator therefore reports both signed slopes and their standard uncertainties. The measured (Delta_c(x)) sensitivity can be transferred into the existing motion/reflection model only after the coordinate, reference point and sign are reconciled.

For each spin branch, the existing model evaluates

[
r_s(Delta_c,Delta_a)=1-
rac{kappa_{m ex}}
{kappa/2-iDelta_c+
 g_s^2/(gamma_perp-iDelta_a)},
]

with (kappa=kappa_{m ex}+kappa_i) and
(gamma_perp=gamma/2+gamma_phi). The branch-specific coupling is selected using reviewed optical selection rules; this model does not infer those rules. The measured complex-reflection scan is a critical independent check: intensity-only reflectivity does not determine the phase response needed for coherent spin-photon process characterization.

The weighted local fit uses measured frequency standard uncertainties. Its slope, uncertainty, observation count, displacement span and weighted (R^2) are reported. Reviewers should additionally inspect residuals, nonlinearity, drift, hysteresis, and whether the observed range is appropriate for the proposed actuator trajectory. No extrapolation beyond the measured displacement range is authorized by this report.

## Required sample-specific evidence

Start from [`config/single_node_validation_template.json`](../config/single_node_validation_template.json). Create a separate reviewed file; do not overwrite the template.

| Dataset | Required content | Why it is needed |
|---|---|---|
| Motion trace | Time, actuator drive, measured displacement and displacement standard uncertainty | Establishes that commanded actuation produces the measured motion |
| Cavity-resonance sweep | Displacement, fitted cavity resonance frequency and frequency standard uncertainty | Measures the motion-to-resonance slope and its sign |
| Spin-resolved reflection | Displacement, probe frequency, simultaneously measured cavity resonance and its uncertainty, prepared spin branch, phase-referenced complex reflection and per-quadrature amplitude uncertainty | Tests whether the optical reflection is spin dependent, not merely whether intensity changes; compared row-by-row with the sample-specific cavity-QED model |
| Process-tomography counts | Input preparation, measurement basis, detector outcome, raw counts and integration time | Preserves the underlying data used for process reconstruction |
| Process bootstrap | At least 100 resampled tomography reconstructions expressed as conditional Choi overlap, heralding probability and leakage fraction | Quantifies uncertainty due to finite process data |

Every measured dataset must identify the same physical sample and have a raw-file SHA-256 digest. The bootstrap file is marked as a derived result, not raw data, and must identify the exact raw-count dataset digest from which it was generated. The validator rejects literature values, simulations, synthetic fixtures, unhashed data, cross-sample data and files outside the declared evidence root.

The `cavity_qed_physical_inputs` object must contain sample-specific `kappa_ex`, `kappa_i`, (g), emitter population decay and pure-dephasing rates, each with standard uncertainties and provenance. It also records emitter detuning and its uncertainty plus the sample's reviewed spin-selective transition flags. The complex-reflection validation computes (Delta_c=2pi(f_L-f_c)) from the per-row measured probe and cavity frequencies, predicts both spin-branch reflection amplitudes with the existing input-output model, and reports measured-versus-modelled complex contrasts and reduced (chi^2). The reflection fit is checked against the independently fitted resonance-versus-displacement calibration. The uncertainty reported for each measured reflection quadrature is used in its residual statistic; parameter covariance and common-mode calibration correlations must be included in the independent uncertainty budget and are not automatically propagated by this first version.

The process-reconstruction object uses the existing four-dimensional heralded-gate engine. Its basis is the two-qubit spin (otimes) photon computational space for a single node. Supply:
- the independently reviewed target spin-photon unitary;
- every accepted detector outcome;
- computational-output Kraus operators after documented corrections into a common logical output frame;
- a positive-semidefinite leakage effect for every accepted outcome;
- detector calibration, sample identity, operating point, reconstruction provenance and uncertainty record.

The process engine checks complete positivity/physicality, the accepted-event effect, the no-herald complement and leakage. It reports the conditional normalized-Choi overlap, state-independent CPTP average gate fidelity only when the success effect is proportional to identity, explicit success-weighted fidelity metrics, herald probability and leakage separately. Do not conflate a heralded Bell-state preparation fidelity with the process fidelity of a specified spin-photon operation.

The bootstrap CSV is produced by resampling the raw tomography counts and rerunning the same documented, physicality-constrained reconstruction—not by adding arbitrary noise to a final fidelity number. The validator reports percentile intervals for the conditional Choi overlap, heralding probability and leakage fraction. It checks that the samples are bounded and linked to the raw count file. It does not itself reconstruct the process from detector counts; the reconstruction method and bootstrap provenance must be independently reviewed.

## Independent review

At least two distinct reviewers are required, with different affiliations and no role in generating the data. Both reviewers must review:
- sample identity, chain of custody, operating point and raw data hashes;
- motion metrology and actuator calibration;
- cavity-resonance fit, detuning sign and uncertainty;
- cavity-QED rates and SnV transition selection rules;
- complex reflection phase reference and detector calibration;
- target process, accepted outcomes, feed-forward frame, leakage and bootstrap uncertainty.

One reviewer should bring quantum-optics/cavity-QED expertise; the other should bring nanophotonics or quantum-process-tomography expertise. A reviewer name or role in the JSON is not a substitute for a signed review record and an independently held source dataset.

## Literature context — not TRIFLECT device inputs

The repository includes [`config/literature_benchmarks/snv_cavity_experimental_benchmarks.json`](../config/literature_benchmarks/snv_cavity_experimental_benchmarks.json). Its selected current anchors include:
- A SnV/diamond-like open microcavity paper accepted by *PRX Quantum* on 2 November 2026: coherent cooperativity (C=4.0(1.3)), resonant extinction contrast 96%, and projected spin-resolved contrast 0.91.
- A separate fibre-packaged SnV nanophotonic waveguide report: waveguide-to-fibre extraction (57(6)%), spin-gated single-photon nonlinearity contrast (11(1)%), and (^{117}mathrm{Sn}) hyperfine splitting (452(7),mathrm{MHz}).
- An earlier SnV photonic-crystal cavity report with Purcell factor 25 and 90% channeling into the cavity mode.

These results establish that strong SnV optical interfaces and spin-sensitive optical response are experimentally relevant. They do not supply TRIFLECT's (kappa_{m ex}), (kappa_i), (g), emitter linewidth/dephasing, actual selection rules, displacement-to-cavity slope, optical phase reference, detector transfer or process matrix. The external open cavity, waveguide and photonic-crystal platforms have different geometry, sample, temperature, field and collection paths. No parameter is imported automatically into the sample-specific configuration.

## Run and acceptance

The blank template must fail closed:

```bash
python tools/validate_single_node_package.py --expect-blocked
python tests/verify_single_node_validation.py
```

After a cryogenic sample has been characterized and the input package has been independently reviewed:

```bash
python tools/validate_single_node_package.py \
  --config config/single_node_validation_reviewed.json \
  --evidence-root .
```

The output is written to `results/single_node_validation/summary.json`. It contains evidence hashes, measured motion and reflection summaries, the signed motion-to-detuning slope, point process metrics, bootstrap intervals and limitations.

A successful software run means that the submitted evidence is internally traceable and the supplied reconstruction passes the configured mathematical checks. It does not independently certify instrument calibration, infer SnV optical selection rules, prove a physical model is complete, or establish wafer/fabrication readiness.

## Test boundary

CI uses synthetic data only to verify file hashing, reviewer separation, data schemas, signed slope calculation, process-metric integration, bootstrap intervals and fail-closed behavior. Those fixtures are explicitly not experimental results. The physical package remains blocked until real same-sample evidence and independent reviews exist.

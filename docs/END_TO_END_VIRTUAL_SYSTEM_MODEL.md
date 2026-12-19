# Integrated virtual TRIFLECT system model

<sub>TRIFLECT v8.4.3 · Virtual integration screen · 19 December 2026</sub>

## Executive result

The integrated screen now connects the available photonic, actuator, cavity and quantum-network model kernels into one reproducible scenario:

```mermaid
flowchart LR
  A["MPB SiN mode result"] --> B["Waveguide group delay"]
  C["Legacy DBR TMM"] --> H["Per-node optical link budget"]
  D["AlN piezo/photoelastic response"] --> E["Layer 2 motion / cavity detuning"]
  E --> F["SnV spin-dependent reflection"]
  F --> G["Local virtual CZ gate"]
  F --> I["Spin–photon source state"]
  I --> J["Two-photon bosonic interference"]
  J --> K["Conditional two-spin Bell state"]
  B --> H
  K --> H
  H --> L["Pair herald probability and rate"]
```

The nominal scenario returns:

| Metric | Integrated virtual result |
|---|---:|
| Layer 2 controlled-reflection success-weighted average gate fidelity | **99.5987%** |
| Conditional normalized-Choi process fidelity | 99.4984% |
| Mean accepted gate reflection probability | 96.8535% |
| Conditional two-node Bell-state fidelity | **97.3480%** |
| Two-node concurrence | 0.94772 |
| Two-node negativity | 0.47350 |
| Accepted two-photon PNR probability before path/detector losses | 49.9949% |
| End-to-end pair herald probability per attempt | **0.26915%** |
| Illustrative pair generation rate at 100 kHz attempts | **269.15 pairs/s** |

The gate fidelity and Bell-state fidelity describe different operations. The first is the local Layer 2-controlled reflection gate; the second is the remote two-node spin state conditioned on accepted two-photon detector patterns. Neither value is a measured device result.

## What is connected

| Component | Model contribution in this run | Data classification |
|---|---|---|
| SiN photonic mode | Imports the existing full-vector MPB effective index, group index and core energy fraction; calculates group delay for an explicitly assumed 1 mm path. | Actual solver output for the legacy assumed 300 nm × 120 nm rectangular cross-section; mesh/domain converged for that geometry only. |
| DBR mirror | Re-runs the existing planar transfer-matrix kernel for the 12-pair quarter-wave stack and checks it against the stored v7 result. | Existing legacy constant-real-index, lossless design assumptions; no complex dispersive sample n,k data. |
| AlN actuator | Calls the repository's quasi-static piezoelectric constitutive and first-order photoelastic kernels. Finds the symmetric ± actuator drive that produces the virtual CZ detuning. | Synthetic tensors, geometry and optical-mode overlap. Not vendor-qualified, measured or FEM-validated inputs. |
| Diamond-to-SiN transfer | Adds a stage into the link budget. | 70% scenario inherited from the legacy link-budget assumption; not a 3-D Meep S-parameter result. |
| SnV cavity interface | Uses the repository one-port weak-excitation cavity input-output equation and spin-selective branch amplitudes. | Synthetic cavity rates and transition flags. The 3-D nanobeam/Purcell solver still lacks reviewed geometry and emitter position. |
| Two-node spin-photon protocol | Builds two local spin-photon density matrices from the cavity reflection amplitudes, applies branch-coherence visibility and cryogenic T1/T2 channels, then applies the bosonic two-photon isometry, partial distinguishability and accepted PNR patterns. | Candidate virtual protocol with synthetic source, memory, polarization, indistinguishability and detector assumptions; not a frozen or reviewed experiment. |

## AlN-to-gate coupling

The same AlN constitutive and photoelastic numerical kernels already used by the actuator model are called directly. For the synthetic AlN tensor/geometry scenario, a 1 V reference drive gives an axial actuator displacement of approximately 0.00707 nm and a first-order optical resonance shift of approximately −49.10 MHz.

The Layer 2 gate model's cavity-reflection phase-matching calculation requires a detuning magnitude of approximately (2.49932	imes10^9) rad/s. The integrated screen solves for the voltage magnitude that produces that first-order frequency shift:

- Virtual positive/negative actuator drive: **±8.1017 V**.
- Virtual displacement: approximately **∓0.05730 nm**.
- Virtual optical resonance shift: approximately **∓0.39778 GHz**.
- Resulting spin-branch nonlocal controlled phase: **180°**.

This is a numerical coupling between two models, not a validated actuator-to-cavity transfer measurement. The model assumes linear piezoelectric response, uniform field, ideal mechanical constraints and first-order optical perturbation.

## Local controlled-reflection gate

The gate metrics use the same one-port SnV cavity input-output equation as the Layer 2 virtual gate model. The nominal cavity rates in the profile are synthetic. The structural branch visibility is 99%, and local single-qubit Z phase feed-forward is ideal.

Because the accepted reflection probability depends on computational input state, the conventional deterministic CPTP average-gate-fidelity value is intentionally null. The reported 99.5987% is the repository's success-weighted average gate metric conditioned on accepted reflection.

## Two-node conditional spin-state screen

Each node starts from a virtual spin-photon state whose two branches are derived from the spin-dependent reflection amplitudes. The screen then:
1. Applies the assumed structural-branch coherence visibility.
2. Applies generalized-amplitude-damping and pure-dephasing channels using the scenario T1, T2, spin splitting, temperature and storage time.
3. Interferes the two photons on a polarization-preserving 50:50 beamsplitter with a small assumed receiver-path polarization rotation.
4. Applies the two-boson Fock-space isometry and the repository partial-distinguishability model.
5. Conditions on four declared two-photon PNR patterns and applies the specified local Z feed-forward for the two sign-reversed outcomes.

The nominal accepted pattern probability before propagation and detector losses is 49.9949%. The aggregate conditional spin state has Bell-state fidelity 97.3480%, concurrence 0.94772 and negativity 0.47350.

These results depend on the candidate encoding, click patterns, source state, feed-forward, T1/T2 and indistinguishability assumptions. They are not experimental Bell-state tomography.

## End-to-end pair probability and rate

The per-node efficiency is explicitly factorized:

| Stage | Scenario value |
|---|---:|
| Spin-dependent cavity reflection probability | 96.8535% |
| Source collection | 50% |
| Diamond-to-SiN transfer | 70% |
| SiN path loss | 3 dB (50.1187% transmission) |
| Legacy DBR reflectance | 99.9702% |
| Receiver return coupling | 60% |
| Routing to detector | 90% |
| Detector efficiency | 80% |
| **Total per-node detection probability** | **7.3373%** |

The pair probability is

[
P_{mathrm{pair}}=
P_{mathrm{PNR,accepted}},
eta_{mathrm{nodeA}}eta_{mathrm{nodeB}}.
]

For identical nodes in this scenario, (P_{mathrm{pair}}=0.00269154), or **0.26915% per attempted node-pair preparation**. At an assumed 100 kHz repetition rate, that corresponds to approximately **269.15 accepted pairs/s**.

This rate is a virtual link-budget scenario. It assumes polarization-independent losses and zero dark-count false herald probability; it does not include a fully characterized temporal/spectral wavepacket, false-click POVMs, source reset/dead time or validated hardware repetition constraints.

## Sensitivity screens

The reproducible scenario sweeps show the expected dependencies:

### Photon indistinguishability

| Indistinguishability | Conditional Bell-state fidelity |
|---:|---:|
| 90% | 93.4796% |
| 95% | 95.8973% |
| 98% | 97.3480% |
| 99% | 97.8316% |
| 100% | 98.3151% |

### Diamond-to-SiN transfer efficiency

| Transfer assumption | Pair probability per attempt | Rate at 100 kHz |
|---:|---:|---:|
| 40% | 0.08789% | 87.89 pairs/s |
| 55% | 0.16616% | 166.16 pairs/s |
| 70% | 0.26915% | 269.15 pairs/s |
| 85% | 0.39687% | 396.87 pairs/s |

### Spin storage time

| Storage time | Conditional Bell-state fidelity |
|---:|---:|
| 0.1 μs | 97.9500% |
| 1 μs | 97.3480% |
| 5 μs | 94.7541% |

### AlN drive calibration

The voltage-calibration sweep is propagated into cavity detuning and the local virtual gate model. The nominal 0% error gives 99.5987% success-weighted average gate fidelity; ±5% detuning error reduces it to approximately 99.44–99.46%.

The full sweep points are in [sensitivity.csv](../results/integrated_virtual_system/sensitivity.csv), and the chart is [sensitivity.svg](../results/integrated_virtual_system/sensitivity.svg).

## Reproduce

From the repository root with the standard scientific dependencies installed:

```bash
python simulations/integrated_virtual_system_model.py
python tests/verify_integrated_virtual_system_model.py
```

The runner writes:
- `results/integrated_virtual_system/summary.json`
- `results/integrated_virtual_system/sensitivity.csv`
- `results/integrated_virtual_system/sensitivity.svg`

The virtual profile is [integrated_virtual_system_assumptions.json](../config/integrated_virtual_system_assumptions.json). CI executes the model and uploads the complete report bundle.

## What remains physically blocked

This integrated virtual model makes the software chain executable, but it does not make missing physical inputs appear. The following remain required before a device-specific claim:

- Confirmed SiN device cross-section and cryogenic complex optical constants.
- Sample/process-specific dispersive complex DBR n,k and measured stack thicknesses.
- Actual 3-D nanobeam geometry, SnV position/orientation, full-vector field and independently checked Purcell/Q result.
- Reviewed diamond/SiN/bond-layer geometry and materials, alignment tolerances, and converged 3-D transfer S-parameters.
- Device-frame AlN piezoelectric, elastic, dielectric and photoelastic tensors; patterned actuator geometry and calibrated displacement-to-resonance response.
- SnV spin selection rules, measured cavity rates, spectral diffusion and pulse-resolved spin-photon wavepackets.
- Frozen two-node pulse/timing sequence, detector POVMs, dark counts, click acceptance, feed-forward and false-herald model.
- Measured T1/T2, source photon indistinguishability, detector efficiencies and optical link losses.

**Engineering conclusion:** the project now has an integrated, reproducible virtual chain from actuator tuning and cavity reflection through conditional two-node spin-state heralding, with fidelity, probability, rate and sensitivity metrics kept distinct. The numerical results are useful as a starting design scenario—not a calibrated TRIFLECT performance forecast.

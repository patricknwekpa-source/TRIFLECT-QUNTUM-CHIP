# TRIFLECT v7 — Three-Layer Mirror-Inspired Spin–Photon Quantum Interconnect

**Document status:** independent early-stage research proposal with reproducible first-order component models.  
**Version:** 7.0.0 · **Date:** 19 December 2026  
**Author:** Patrick Nwekpa

> **Evidence boundary:** TRIFLECT is not a fabricated chip or experimentally demonstrated quantum processor. The calculations in this report use stated design assumptions. The results are not project-device measurements, and they do not establish spin–spin entanglement.

## 1. Research objective

TRIFLECT explores a three-functional-layer quantum-photonic interconnect intended to support heralded remote spin–spin entanglement between two tin-vacancy (SnV) centres in diamond. The mirror analogy is retained as an architectural metaphor: one spin node emits spin-correlated light, a photonic interconnect transports it, and a partner node participates in a heralded non-classical correlation.

The word *mirror* must not be interpreted as exact copying of an arbitrary unknown quantum state. Entanglement is not cloning. The no-cloning theorem remains in force. Quantum-state transfer or teleportation would be a separate objective requiring a fully specified measurement and feed-forward protocol.

## 2. Three functional layers

### Layer 2 — Source spin node ("Object")

Proposed subsystem: isotopically enriched (^{12}C) diamond containing an SnV spin centre, with optical excitation, local spin control, a nanophotonic cavity concept for collection, and microwave access. The exact SnV transition, crystallographic orientation, dipole polarisation and magnetic operating point remain to be selected and characterised.

### Layer 3 — Photonic interconnect ("Light")

Proposed subsystem: Si3N4 waveguides in SiO2 cladding, with routing and detector access. AlN piezo-optomechanical actuation is retained as a tuning/switching concept; cryogenic behaviour, insertion loss, spectral response and actuator-induced broadening must be measured on the intended stack.

### Layer 1 — Partner spin node ("Mirror")

Proposed subsystem: a second SnV diamond interface with local optical and spin readout. A SiO2/Ta2O5 distributed Bragg reflector (DBR) is considered as a back-reflector under a diamond nanobeam cavity. A high planar DBR reflectance does not establish a useful spin-dependent cavity reflection.

## 3. Quantum protocol

### Baseline research route: two-photon interference

The proposed baseline is a two-node spin–photon protocol. Each SnV spin produces a photon correlated with its local spin. The photons are brought to a common beamsplitter and interfered; selected photodetection outcomes may herald non-classical correlations between the stationary spins.

This route is a **protocol direction**, not a completed quantum protocol. The following are still required:

- define the spin basis, transition and photonic encoding;
- specify optical pulse sequence, timing and polarisation;
- derive the accepted detector patterns and conditional two-spin density matrix;
- determine any local corrections and define the entanglement witness or tomography;
- model photon distinguishability, detector dark counts, false heralds and spin decoherence;
- calculate the heralding probability and fidelity from the derived conditional state.

Two-photon interference alone demonstrates photon indistinguishability, not spin–spin entanglement.

### Stretch route: single-photon cavity-mediated reflection

The cavity-reflection route remains a stretch objective because it requires a complete input-output/cavity-QED analysis. It must include cavity decay channels, external coupling, emitter linewidth, cooperativity, branching ratios, spin decoherence and optical loss. The planar DBR calculation below cannot substitute for this model.

## 4. Material and wavelength assumptions

The v6 design baseline uses an SnV emission region around 619 nm and a nominal cryogenic temperature range of 2–4 K. These values are starting assumptions, not a selected transition or measured operating point. The exact transition, polarisation, magnetic field and excitation conditions must be frozen before the optical interface is specified.

The earlier comparison that SnV necessarily operates at warmer temperatures than NV is removed. NV centres can operate at room temperature; SnV has different advantages and trade-offs, including reduced sensitivity to some sources of strain and electric-field noise under suitable conditions.

## 5. First-order component simulations

### 5.1 SiO2/Ta2O5 DBR — planar transfer matrix

Inputs transcribed from the v6 design assumptions:

| Parameter | Value |
|---|---:|
| Design wavelength | 619 nm |
| Assumed incident medium | Diamond, (n=2.41) |
| Assumed exit medium | Silica, (n=1.457) |
| SiO2 index / quarter-wave thickness | 1.457 / 106.21 nm |
| Ta2O5 index / quarter-wave thickness | 2.12 / 73.00 nm |
| Number of pairs | 12 |
| First layer adjacent to diamond | SiO2 |

The reproducible normal-incidence, lossless, isotropic planar transfer-matrix calculation gives **99.9702% reflectance at 619 nm** for these assumptions. The calculation is consistent with the idealised value reported in v6.

This calculation excludes refractive-index dispersion, absorption, roughness, interface layers, angle and polarisation spread, substrate details, coating stress and coupling to the diamond nanobeam cavity. It is not a measured witness sample or an integrated-cavity result.

### 5.2 Si3N4 waveguide — scalar slab plus effective-index approximation

Nominal v6 starting cross-section: 120 nm core thickness by 300 nm width; assumed (n_mathrm{core}=2.04), (n_mathrm{clad}=1.457), (lambda=619) nm.

The scalar TE slab and effective-index estimate gives a lateral effective index of approximately **1.6109** and one lateral bound mode at the nominal 300 nm width within this approximation. This is not a full-vector 2-D/3-D Maxwell eigenmode result. It does not qualify polarisation families, sidewall angle, anisotropy, dispersion, bend loss, propagation loss, coupler behaviour or piezo-optic perturbations.

The mode profile, effective index and mode count must be re-evaluated in a full-vector solver using the actual process stack and dispersive optical constants.

### 5.3 Link-budget arithmetic audit

Using the rounded v6 factors:

| Stage | Assumed factor |
|---|---:|
| Emission collection | 50% |
| Source-to-waveguide transfer | 70% |
| Waveguide path loss | 3 dB (50.1% transmission) |
| Receiver return/port coupling | 60% |
| Routing to detector | 90% |
| Detector efficiency | 80% |

The Option A product is approximately **7.58%**. This is product-only detection arithmetic with fixed assumed inputs; it is not entanglement probability or fidelity.

For Option B, the listed factors yield approximately **12.63% per node**, not the 17.8% per-photon efficiency stated in v6. With an idealised 50% Bell-projection factor, the simple product is approximately **0.80%**. This audit does not model protocol-specific wavepacket indistinguishability, detector patterns, excitation/reset probability, dark counts, spin memory decoherence, false heralds or conditional-state fidelity. The Option B rate must be re-derived from the actual protocol.

## 6. Not yet simulated or measured

- SnV nanobeam cavity resonance, Q, mode volume, Purcell factor and emitter-cavity coupling.
- Full-vector SiN modes, polarisation, propagation/bend loss and coupling response.
- Diamond-to-SiN taper transfer efficiency.
- AlN tuning range, hysteresis, linewidth broadening and cryogenic performance.
- Photon-wavepacket overlap and detector/time-tag model.
- Conditional two-spin state, heralding probability, entanglement witness and fidelity.
- Thermal, magnetic, packaging, alignment, assembly and process-yield behaviour.
- Any fabricated TRIFLECT device or project-device measurement.

## 7. Staged research roadmap

1. **Freeze the quantum protocol:** basis, transitions, photon encoding, detection patterns and conditional-state derivation.
2. **Validate the waveguide:** full-vector mode profile, polarisation, confinement, loss and bend analysis with process-specific parameters.
3. **Validate the DBR:** dispersive/absorptive model and measured witness sample with uncertainty.
4. **Characterise the SnV node:** resonance, Q, linewidth, charge stability, collection and coupling on a selected device.
5. **Test AlN tuning:** tuning versus voltage/strain, stability, hysteresis, linewidth and temperature.
6. **Measure two-photon overlap:** timing, spectral and polarisation metadata, with uncertainty.
7. **Test heralded spin correlation:** conditional-state tomography or an entanglement witness, with fidelity and uncertainty.
8. **Review integration:** process-specific layout, DRC/LVS, thermal/magnetic packaging and qualified process review.

## 8. Evidence and reporting rules

- Treat external publications as context or model inputs, never as TRIFLECT device measurements.
- Preserve raw experimental data and metadata; separate raw and processed data.
- Mark digitised literature plots as digitised, not raw measurements.
- Mark synthetic fixtures and simulated curves explicitly.
- Keep design targets, simulation predictions, measured data and independent review as distinct status categories.
- Do not claim fabrication readiness, foundry DRC/LVS approval, commercial adoption or demonstrated quantum entanglement without supporting evidence.

## 9. Reproducibility

Use Python 3.12 and install the dependencies:

```bash
python -m pip install -r requirements.txt
python simulations/triflect_v7_simulations.py
python verify.py
```

The model writes its output files under `results/v7_first_order/`. The verification script checks software execution and numerical invariants only; it does not validate a physical device or quantum protocol.

## 10. Conclusion

TRIFLECT v7 is an early-stage architecture and modelling programme. Its immediate technical value is a better-defined experimental objective, a staged validation roadmap, and transparent first-order component calculations. The next critical evidence gates are a fully specified spin-photon protocol, full-vector photonic modelling, cavity/interface characterisation and experimental two-photon interference.
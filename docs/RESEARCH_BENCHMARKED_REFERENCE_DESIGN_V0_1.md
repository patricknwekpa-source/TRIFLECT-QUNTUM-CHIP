# TRIFLECT research-benchmarked reference design v0.1

**Classification:** literature-benchmarked engineering concept.  
**Not:** a measured TRIFLECT device, a calibrated model input package, a released mask, or a fabrication-ready design.

This is the first geometry upgrade: replace the earlier purely synthetic size guesses with a traceable set of published dimensions and measurements. Because the research sources describe different devices and fabrication flows, this package keeps their component geometries separate and labels the combined integration as a new engineering hypothesis.

## 1. Reference basis and design choice

The working optical wavelength remains **619 nm**, the SnV zero-phonon-line region used by the existing TRIFLECT project assumptions.

For the cavity topology, the strongest recent system-level benchmark is Codreanu et al. (2026), who report a single-sided SnV photonic-crystal cavity with measured coherent cooperativity above one. Their reported geometry table gives:
- lattice constant (a_n=206) nm;
- circular hole radius (r=71) nm;
- cavity/waveguide width (w=275) nm;
- defect depth parameter (d=0.1), profile parameter (eta=1.05), and (N=7);
- 13 strong-mirror unit cells and 1–6 weak-mirror unit cells;
- seven tapered-mirror unit cells, reducing the hole radius toward approximately 25 nm;
- 50 nm coupling-taper end width, optional 200 nm holding-bar width, 3 µm centre-to-centre device spacing, 8–15 µm coupling-taper length, and 60 µm taper-end-to-substrate clearance (Table II).

Their results include a cavity (Q) up to (25.4(4)	imes10^3), lifetime-derived cooperativity (C=20.3(11)), coherent cooperativity (C_mathrm{coh}=8.3(12)), and on-resonance extinction contrast (98.8(4)%). These are reported research measurements, not TRIFLECT results. The cryogenic characterization was at 9 K, not the project's intended 2–4 K.

**Important geometry reconciliation:** the same paper's design table lists a 230 nm thickness parameter, while its fabrication description says that an upward etch thins the devices to approximately 180 nm. The reference package preserves both numbers and blocks final thickness selection until the source data/SEM/AFM profile is reconciled. It does not quietly choose whichever value produces the desired simulation.

An independent 2026 thin-film SnV study provides a useful second geometry reference: 180 nm diamond membrane, nominal 300 nm beam width and 115 nm hole diameter, with 10 mirror holes each side and 12 central cavity holes. For its angled device, SEM-derived dimensions are 325±2 nm beam width, 119±4 nm average hole diameter, and 197.5 nm lattice constant; reported sidewall angles are approximately 5–10°. At 4 K, the paper reports (Q) up to about 6000 and a targeted-transition Purcell factor (F_C=26.2±1.5). This cavity work intentionally omitted waveguide transmission access, so it is a cavity reference, not the demonstrated PIC coupler.

## 2. Diamond-to-SiN coupling dimensions

Chen et al. (2024) demonstrated a diamond quantum microchiplet coupled to a SiN PIC near 619 nm. Their reference stack uses oxide-clad SiN routing with a local oxide window that exposes a 100 nm-thick SiN waveguide beneath the diamond QMC.

The reported taper/coupling dimensions are:
- diamond taper: 260 nm to 50 nm width over 9 µm;
- SiN taper: 1 µm to a nominal zero-width tip over 4 µm;
- diamond/SiN overlap: approximately 21 µm;
- exposed SiN waveguide thickness: 100 nm.

Their FDTD simulation gives 94.4% transfer at zero angular offset; using SEM-estimated angular misalignment of approximately 0.5°, they estimate approximately 91%. These figures apply to their specific oxide-window, transfer-print and port geometry. They are not direct S-parameter predictions for the current TRIFLECT Meep model, nor are they TRIFLECT measurements.

The proposed upgrade therefore keeps these as the **reference coupler geometry**, and adds an explicit model-extension task for the actual oxide window, substrate, transfer/bond layer and port reference planes.

## 3. AlN actuator dimensions and measured response

Clark et al. (2024) demonstrated a piezoelectric AlN cantilever mechanically coupled to a diamond quantum microchiplet, with trenches to confine mechanical motion and SiN inverse-taper waveguides for optical connection. The main article and accessible supporting-information text describe the cantilever/QMC attachment and calibrated displacement/strain model, but do not provide a complete cantilever length/width/AlN-thickness/electrode-gap dimension set. Those values remain unassigned rather than guessed.

Their published device measurements include:
- more than 20 GHz DC tuning of SnV optical transitions;
- below 1 nW hold power at 60 V;
- approximately 1.9 GHz transition modulation at a 10 MHz mechanical resonance with 0.25 V AC drive, compared with approximately 0.1 GHz away from resonance at the same drive amplitude;
- approximately 1 pF device capacitance;
- axial SnV strain-susceptibility estimates of (-0.490±0.075) and (-0.436±0.071) PHz/strain for two high-strain emitters; the cited experiment estimates SnV depth as 75±5 nm.

The 1.9 GHz AC result is resonantly enhanced at 10 MHz; the approximately 0.1 GHz off-resonance comparison makes clear that it must not be interpreted as a static tuning coefficient. The reported values belong to the cited experimental actuator and are only reference targets for TRIFLECT.

For material modelling, the package records published c-axis AlN elastic/piezoelectric/dielectric reference coefficients and a review-derived photoelastic coefficient set. These are literature references, not a same-film 2–4 K tensor characterization.

## 4. DBR starting geometry

The existing legacy DBR baseline is preserved: 12 SiO₂/Ta₂O₅ quarter-wave pairs at 619 nm, with assumed real indices 1.457 and 2.12. The corresponding calculated layer thicknesses are:
- SiO₂: 106.211 nm;
- Ta₂O₅: 72.995 nm;
- total nominal 12-pair thickness: approximately 2.150 µm.

These are simple quarter-wave calculations from the old assumed indices. They are not measured coating thicknesses and do not include complex dispersion, absorption, roughness or cryogenic material data. The literature optical-constant paper is recorded as a source for later comparison; its curves are not inserted as if they were measured on the TRIFLECT coating.

## 5. Original drawings included

The following vector drawings are original redraws from the published dimensions and architecture descriptions; they are not copied paper figures and are not fabrication masks:

- [Single-sided SnV photonic-crystal cavity](drawings/snv_single_sided_cavity_reference.svg)
- [Diamond-to-SiN taper geometry](drawings/diamond_sin_taper_reference.svg)
- [Hybrid diamond/SiN/AlN cross-section concept](drawings/triflect_hybrid_cross_section_reference.svg)
- [12-pair DBR quarter-wave stack](drawings/dbr_quarter_wave_reference.svg)

## 6. How to use this package

The complete machine-readable record is [reference_design_v0_1.json](../design/reference_design_v0_1.json). Validate the literature references and derived calculations with:

```bash
python tools/validate_reference_design.py
```

The derived defect-pitch profile uses the equations published by Codreanu et al. with (a_n=206) nm, (d=0.1), (eta=1.05), and (N=7). It is a mathematical reconstruction of the published design profile, not a measured hole-by-hole SEM dataset.

**Do not copy this reference JSON into the physical solver templates.** The reference design intentionally lacks the actual QMC/SiN/oxide/bond stack, complete cavity thickness profile, taper endpoint geometry, AlN cantilever dimensions, electrode geometry, sample-specific material dispersion, actual SnV position/orientation and coating data. The existing physical solver input gates must remain closed until those are obtained and reviewed.

## Solver ingestion status

The reference geometry is now accepted by the repository's 3-D solver code as a geometry-only preset:

- `config/diamond_cavity_reference_geometry.json` contains six explicit per-hole profiles for weak-mirror counts 1–6. The preview does not run FDTD. The defect-hole indexing is reconstructed from the published 2N-cell description; the taper-hole radius interpolation from 71 nm to 25 nm is an engineering approximation, clearly separated from the reported minimum radius.
- `config/diamond_sin_reference_geometry.json` contains the published taper widths, lengths and waveguide thickness references. Taper x positions, vertical separation, oxide window, substrate, bond/contact layer and port planes remain null. The preview does not run FDTD.
- The cavity physical solver can consume explicit hole-centre/radius arrays. The transfer physical solver can consume separately positioned taper sections with finite, positive end widths.
- The usual reviewed-input gates remain required. Reference-only presets have solver and fabrication authorization set to false.

Reproduce the geometry previews:

```bash
python simulations/diamond_nanobeam_cavity_3d.py --config config/diamond_cavity_reference_geometry.json --geometry-only
python simulations/diamond_sin_transfer_3d.py --config config/diamond_sin_reference_geometry.json --geometry-only
python tests/verify_reference_solver_geometry.py
```

No cavity Q/Purcell factor, transfer S-parameter or device performance prediction is generated by these previews.

## 7. Next upgrade gates

1. Retrieve source supplementary data for the chosen cavity and actuator references; resolve the 230 nm versus approximately 180 nm cavity thickness note and capture exact taper/cantilever geometry where available.
2. Compare the generated explicit 2N hole-centre profile and tapered-hole interpolation with the paper's supplementary CAD/SEM; resolve beam thickness, output taper and support/anchor geometry before any physical 3-D cavity run.
3. Extend the diamond-to-SiN Meep model to the oxide-window and bond/transfer stack, populate the separately positioned taper sections from device CAD/SEM, then define correct port planes and power normalization.
4. Build an AlN cantilever FEM input package with crystal-to-device coordinate transforms and compare its displacement/strain against the published style of calibration measurement.
5. Add a dispersive complex-index DBR run using actual coating data; retain the 12-pair quarter-wave structure only as the starting hypothesis.
6. Freeze the exact two-node spin/photon states, optical unitary, detector POVMs, accepted patterns and feed-forward before computing protocol performance.

## References

1. Codreanu et al., *Physical Review X* 16, 021060 (2026), [doi:10.1103/z514-v4n6](https://doi.org/10.1103/z514-v4n6).
2. Lee et al., *Physical Review Applied* 25, 044074 (2026), [doi:10.1103/vwt7-b64x](https://doi.org/10.1103/vwt7-b64x).
3. Chen et al., *Optica Quantum* 2 (2024), [doi:10.1364/OPTICAQ.509233](https://doi.org/10.1364/OPTICAQ.509233).
4. Clark et al., *Nano Letters* 24, 1316–1323 (2024), [doi:10.1021/acs.nanolett.3c04301](https://doi.org/10.1021/acs.nanolett.3c04301).
5. Wang et al., *Micromachines* 13(4), 513 (2022), [doi:10.3390/mi13040513](https://doi.org/10.3390/mi13040513).
6. Liu, Bruch and Tang, *Advances in Optics and Photonics* 15, 236–317 (2023), [doi:10.1364/AOP.479017](https://doi.org/10.1364/AOP.479017).
7. Rodríguez-de Marcos et al., *Optical Materials Express* 6, 3622–3637 (2016), [doi:10.1364/OME.6.003622](https://doi.org/10.1364/OME.6.003622).

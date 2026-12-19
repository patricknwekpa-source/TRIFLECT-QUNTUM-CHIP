# TRIFLECT nominal integration design v0.2

**Classification:** complete nominal engineering reference for design and sensitivity studies.  
**Not:** measured TRIFLECT device data, a signed-off physical solver input, a released mask set, or fabrication authorization.

## Decision

This revision freezes one internally consistent 619 nm starting design rather than leaving the optical geometry as a list of null fields. Every value used in the nominal reference is populated and every non-literature value is labelled as an engineering decision. The earlier v0.1 benchmark package remains unchanged as the historical source record.

The design uses the single-sided SnV photonic-crystal nanobeam reported by Codreanu et al. and the diamond-to-SiN inverse-taper architecture reported by Chen et al. These are separate source devices; the combined TRIFLECT stack remains an integration proposal, not a device demonstrated in either paper. The cavity reference reported a 95%-scaled geometry and a measured 188 nm cross-section; using those matched values avoids pairing the 188 nm fabricated thickness with the paper's 100%-scale in-plane layout. The paper's 230 nm table thickness remains a distinct nominal design-table value. [Codreanu et al., PRX (2026)](https://doi.org/10.1103/z514-v4n6).

## 1. SnV cavity and emitter

The first candidate is the paper's 95% in-plane cavity design with the 188 nm cross-section measured in that scaled device:

| Parameter | Nominal value | Provenance |
|---|---:|---|
| Wavelength | 619 nm | SnV ZPL design target |
| Lattice period | 195.7 nm | 206 nm × 0.95 |
| Main hole radius | 67.45 nm | 71 nm × 0.95 |
| Beam width | 261.25 nm | 275 nm × 0.95 |
| Diamond thickness | 188 nm | Source-paper SEM cross-section for 95%-scaled design |
| Weak mirror | 1 cell | Engineering starting selection; sweep 1–6 |
| Output taper | 9 µm, 261.25 nm to 50 nm | Within source's 8–15 µm range; linear width profile is our design choice |
| Substrate clearance at output end | 60 µm | Source-paper reference |
| Holding-bar width / pitch | 200 nm / 3 µm | Source-paper optional support reference |

The six source weak-mirror variants remain available in `config/diamond_cavity_reference_geometry.json`. The selected first-pass layout in `config/diamond_cavity_nominal_v0_2.json` retains explicit hole-centre and hole-radius arrays. Taper-hole radii are still a linear engineering reconstruction between the published mirror radius and minimum radius; the paper does not publish a measured per-hole radius table in its main geometry table.

The coordinate frame is fixed as x along the nanobeam/crystal <110> axis, y transverse in-plane, and z normal to the (001) membrane. The cavity defect centre is x=y=0 before the beam-envelope origin shift. The nominal SnV implant depth is 88 ± 16 nm from the top face. In a 188 nm membrane this corresponds to z=+6 nm relative to the membrane mid-plane. The nominal transition candidate is the transversal dipole,
`(0, sqrt(2/3), 1/sqrt(3))`, with the axial candidate retained in the JSON. Codreanu et al. discuss both transition orientations for <110>-aligned devices and model a y-polarised dipole in their defined frame. This is a *candidate emitter class*, not a known property of the eventual implanted site; confirm by low-temperature polarisation-resolved spectroscopy. [Codreanu et al.](https://doi.org/10.1103/z514-v4n6).

The support concept is now dimensioned as a nominal mask starting point: strong-mirror-side attachment to bulk diamond; 0.85 µm anchor offset reference; 200 nm neck/holding-bar width; 3 µm pitch; a 2 µm × 2 µm nominal anchor pad; and 60 µm output-end clearance. The pad dimensions and neck layout are engineering assumptions, not values claimed by the source paper. They require mechanical FEA, stress review and mask-rule review. The v0.3 cavity Meep builder now accepts contiguous beam segments and explicit additional solids, and the nominal config includes the taper, neck, pad and a finite diamond support-pedestal surrogate. This is not a full wafer/substrate stack, and it is not as-built geometry.

## 2. Diamond-to-SiN coupler

The nominal transfer geometry follows the architecture of Chen et al. (2024): a 201 nm diamond taper and exposed 100 nm SiN guide with approximately 21 µm overlap. The counter-taper is explicitly positioned over x = −10.5 to +10.5 µm:

- Diamond: 260 nm constant width from −10.5 to +1.5 µm, then a 9 µm taper from 260 nm to 50 nm.
- SiN: a 4 µm taper from a finite 10 nm tip at −10.5 µm to 1,000 nm at −6.5 µm, then a 1,000 nm access guide to +10.5 µm.
- Access guides: 2 µm at each coupler end.
- Surface gap: 0 nm ideal direct contact.
- Alignment cases: lateral offset −100, −50, 0, +50, +100 nm crossed with vertical gap offsets 0, 25 and 50 nm.
- Wavelength sweep: 617, 619 and 621 nm.

Chen et al. describe a zero-width SiN taper tip as a design limit. It is not a physical cross-section; v0.2 chooses 10 nm as a finite numerical starting point and includes a 5–20 nm sensitivity sweep. The paper reports approximately 94.4% simulated transfer at zero angular offset and an approximately 91% alignment estimate at 0.5°; these are source-paper results, not TRIFLECT transfer predictions. [Chen et al., Optica Quantum (2024)](https://doi.org/10.1364/OPTICAQ.509233).

The oxide window is set to 25 µm × 8 µm, exposing the 100 nm SiN guide down to its top surface. This spans the 21 µm optical overlap plus 2 µm access on either end, with 3.5 µm transverse margins. A 3 µm buried-oxide block and top-cladding banks outside the window complete the first-pass stack. The exact window, BOX thickness and handle-wafer geometry are engineering assumptions because the source article does not dimension them completely.

The interface is modelled as direct contact after transfer printing: no permanent adhesive layer is included, and the temporary PDMS stamp is assumed removed. The nominal 0 nm gap and zero residue are idealisations. The sensitivity matrix includes 0–30 nm gap, and actual interfacial residue/standoff must be measured.

## 3. Ports and calibration

The nominal mode ports are explicit:

| Plane | Position | Mode |
|---|---:|---|
| Input | x = −11.0 µm | Fundamental TE-like diamond guide mode |
| Output | x = +11.5 µm | Fundamental TE-like SiN guide mode |
| Source | x = −11.9 µm | Fundamental diamond-guide eigenmode source |

The transverse eigenmode span is 2.5 µm in y and z. The numerical calibration is eigenmode decomposition against a straight-diamond reference run. Experimental fibre, grating, connector, polarisation and detector response must be calibrated/de-embedded separately; the port coordinates are nominal design locations, not the positions of a built chip.

## 4. Optical constants and DBR

A first-pass **room-temperature proxy** has been populated so that model inputs are no longer blank:

| Material | n at/near 619 nm | k | Basis |
|---|---:|---:|---|
| Diamond | 2.41187 | 0 | Turri dispersion equation evaluated at 619 nm |
| SiN | 1.91 | 0 | Thin-film SiNx reference near 633 nm; film-composition proxy |
| Fused silica | 1.45743 | 0 | Malitson Sellmeier equation evaluated at 619 nm |
| Ta₂O₅ | 2.12 | 0 | Legacy project assumption only |
| Air | 1.00000 | 0 | Ambient reference |

These numbers are not a same-process optical-constant dataset. In particular, the SiN film composition and Ta₂O₅ coating index are not established for TRIFLECT. No guessed cryogenic correction is applied: 2–4 K performance modelling needs measured or directly sourced `n(lambda,T)+i k(lambda,T)` for the actual films.

The DBR is fixed at 12 SiO₂/Ta₂O₅ pairs at 619 nm. With the room-temperature fused-silica reference and legacy Ta₂O₅ index, quarter-wave thicknesses are 106.180 nm and 72.995 nm, respectively, for a total ideal stack thickness of 2.15010 µm. This is a calculational starting stack, not measured coating data.

## 5. AlN actuator

The actuator architecture follows Clark et al. (2024), who report an AlN cantilever coupled to a diamond quantum microchiplet and demonstrate greater than 20 GHz DC transition tuning in their device. Their main article does not give a complete dimensioned cantilever/electrode CAD set. v0.2 therefore chooses a first-mask geometry to make the layout concrete: 30 µm × 5 µm cantilever, 0.5 µm c-axis AlN, Ti/Au electrodes (10 nm / 100 nm), 2 µm electrode gap, 2 µm side trenches and a 3 µm × 3 µm nominal anchor pad. Sweep dimensions are included in the JSON. These are engineering assumptions, not a reconstruction of Clark's device and not a predicted 10 MHz resonance. Run coupled piezoelectric/mechanical FEM and compare against a fabricated test structure before fixing the actuator mask. [Clark et al., Nano Letters (2024)](https://doi.org/10.1021/acs.nanolett.3c04301).

## 6. What is now specified, and what still needs a physical lab

There are no null-valued fields in the nominal optical configuration for cavity position/orientation, the diamond/SiN taper placement, nominal contact gap, oxide-window dimensions, material proxy baseline, DBR layer thickness, or nominal port planes. The remaining work is not "guessing the design"; it is replacing assumptions with as-built facts:

1. Cryogenic spectroscopy must identify the actual SnV emitter position/site class and dipole.
2. SEM/AFM/FIB metrology must confirm cavity thickness, etched profile, anchor/support, taper profile and diamond/SiN interface.
3. Process records and cross-sections must confirm oxide-window/BOX/handle stack, residue and standoff.
4. Ellipsometry/reflectometry on witness coupons must determine same-process complex optical constants and DBR layer thicknesses; cryogenic optical constants are needed for quantitative 2–4 K predictions.
5. Optical reference-plane and power calibration must be performed on the built PIC.
6. AlN test structures require film polarity/thickness/stress and actuator frequency/strain calibration.

Those facts cannot be recovered by reasoning from papers. They are measurements of the eventual sample. The two nominal solver configs deliberately retain false authorization flags. The transfer solver now supports provenance-linked Lorentzian material fits when real spectral datasets, wavelength validity and exact operating temperature are supplied; its nominal config remains constant-index/lossless. The cavity model still uses a nondispersive mode-volume/Purcell energy expression and a finite support-pedestal surrogate rather than a complete wafer stack. No physical FDTD run is claimed until the actual geometry and materials are independently reviewed.

## 7. Files and reproducibility

- `design/nominal_integration_design_v0_2.json`: canonical integrated design and provenance.
- `config/diamond_cavity_nominal_v0_2.json`: nominal candidate cavity layout and blocked input.
- `config/diamond_sin_transfer_nominal_v0_2.json`: fully populated nominal transfer geometry and blocked input.
- `tools/validate_nominal_integration_design.py`: arithmetic, geometry and authorization checks.
- `tests/verify_nominal_integration_design.py`: validates the nominal config against the Meep geometry builder without running an FDTD simulation.

Run:

```bash
python tools/validate_nominal_integration_design.py
python tests/verify_nominal_integration_design.py
```

The source-benchmark package in v0.1 is preserved. This v0.2 pack turns the former unassigned entries into explicit nominal decisions while keeping actual device characterisation and fabrication release separate.

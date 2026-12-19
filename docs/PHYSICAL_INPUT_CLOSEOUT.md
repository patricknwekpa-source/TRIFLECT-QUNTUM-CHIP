# Physical-input closeout and literature benchmarks

**Status:** evidence-based input audit; physical device validation remains blocked.  
**Wavelength context:** the current TRIFLECT design baseline is near 619 nm.  
**Operating-temperature context:** the virtual system profile uses 3 K, but the physical sample operating point has not been independently confirmed.

## Executive finding

The repository does not contain the sample-specific measurements, signed device geometry, or reviewed protocol needed to close the five physical gaps. Existing templates deliberately fail closed: the DBR n,k CSV has a header but no data rows; cavity, diamond-to-SiN transfer, AlN and spin-photon protocol templates contain null physical fields and are not authorized for device runs.

This update adds a source-traceable literature benchmark pack and a structured physical-input register. It does **not** turn literature values into TRIFLECT sample data, invent missing dimensions, or claim a calibrated physical simulation. That distinction is required for scientifically valid results.

## What public literature can anchor

### 1. DBR complex optical constants

A useful reference is Rodríguez-de Marcos et al., *Self-consistent optical constants of SiO2 and Ta2O5 films*, Optical Materials Express 6, 3622–3637 (2016), DOI [10.1364/OME.6.003622](https://doi.org/10.1364/OME.6.003622). The authors measured reactive electron-beam-evaporated films and derived self-consistent optical constants over a broad spectral range. Their paper explicitly notes that optical constants vary with deposition conditions.

**Permitted use:** compare a future TRIFLECT coating measurement with a published SiO2/Ta2O5 reference and build a separately labelled room-temperature literature-only sensitivity case.

**Not permitted:** load the paper's curves as if they were measured on the TRIFLECT coating, assume the same deposition recipe, infer 2–4 K n,k without evidence, or call the old ideal 12-pair real-index TMM a validated sample prediction.

**Required device package:** complete layer sequence and termination; measured thickness of every layer and uncertainty; coating process and lot; witness-coupon ellipsometry/transmission data giving n(lambda), k(lambda), measurement temperature and uncertainty; substrate identity; and measured DBR reflectance spectrum at the actual operating angle/polarization and cryogenic temperature. If cryogenic n,k cannot be directly measured, the room-temperature-to-cryogenic extrapolation must be independently justified and carried as uncertainty.

### 2. Three-dimensional diamond-to-SiN transfer

Chen et al., *A scalable cavity-based spin-photon interface in a photonic integrated circuit* (2024), [arXiv:2402.18057](https://arxiv.org/abs/2402.18057), is unusually relevant because it operates near 619 nm and describes a diamond/SiN heterogeneous interface. Its reported reference geometry includes a 260 nm diamond waveguide tapering to 50 nm over 9 micrometres, a SiN waveguide tapering from 1 micrometre to a nominal 0 nm tip over 4 micrometres, and about 21 micrometres of overlap. The authors report FDTD transfer of 94.4% at zero angular offset and about 91% for an estimated 0.5-degree offset.

These are **that paper's** geometry and simulation results, not TRIFLECT measurements. The paper's oxide-window / transfer-printed assembly is not identical to the current repository's first Meep solver, which assumes a vertically stacked counter-taper pair in a homogeneous lossless background. Reproducing the paper's number would require matching its actual stack, ports, and boundary conditions; using only its taper widths in the simplified TRIFLECT solver would not be a faithful replication.

**Required device package:** dimensioned CAD and cross-sectional SEM for diamond, SiN, oxide/substrate, air gap or bonding layer, taper profiles, overlap length, lateral/vertical offsets, and port reference planes; optical constants at the chosen temperature; source and monitor mode definitions; measured alignment tolerances; and independent insertion-loss/reflection data. Extend the model to include the actual substrate/bonding stack if it is present.

### 3. SnV nanobeam cavity and Purcell validation

The same Chen et al. 2024 study gives a useful starting benchmark. It reports representative fabricated diamond cavity dimensions of 260 nm width, 201 nm thickness and 64 nm hole radius, with resonances close to 619 nm. One representative fitted resonance is 618.45 +/- 0.02 nm with Q = (6.34 +/- 0.14) x 10^2 at room temperature; the paper reports that Q improves by about a factor of 2.4 on cooling to 4 K. Its idealized cavity design simulation reports Q = 3 x 10^6 and V = 0.8 (lambda/n)^3. Those design and measured values refer to different stages/definitions in that study and must not be substituted for one another.

Kuruma et al., *Coupling of a single tin-vacancy center to a photonic crystal cavity in diamond*, Applied Physics Letters 118, 230601 (2021), DOI [10.1063/5.0051675](https://doi.org/10.1063/5.0051675), separately reports Q up to about 11,000, an estimated Purcell factor of 37, and beta factor of 95% for its own devices.

**Why the 3-D TRIFLECT run is still blocked:** the current cavity template also requires the actual longitudinal hole pitch and chirp/period-scale sequence, beam length, emitter coordinates, dipole orientation, excitation point, and optical material inputs. The literature dimensions above do not supply all those fields, do not identify the user's SnV position, and do not establish the user's sample's Q or Purcell factor. The existing simplified cavity solver also assumes a suspended nanobeam in a uniform, lossless, nondispersive background; a different substrate/bond/etch geometry needs a solver extension.

**Required device package:** a signed cavity drawing or SEM-derived coordinate set, complete hole-by-hole pitch/radius profile, beam dimensions, SnV position and crystallographic/dipole orientation, diamond and cladding optical constants, cryogenic cavity spectra/linewidths, and at least two mesh/domain/PML convergence cases. Compare simulated Q and emitter-position mode volume with independent spectral and lifetime measurements before reporting a sample-specific Purcell estimate.

### 4. AlN tensor and actuator calibration

Wang et al., *A Strategy for Extracting Full Material Coefficients of AlN Thin Film Based on Resonance Method*, Micromachines 13(4), 513 (2022), DOI [10.3390/mi13040513](https://doi.org/10.3390/mi13040513), describes a c-axis-oriented AlN thin-film coefficient-extraction method. Its reference coefficient set is c11=345 GPa, c12=125 GPa, c13=120 GPa, c33=395 GPa, c44=118 GPa; e31=-0.58 C/m^2, e33=1.55 C/m^2, e15=-0.48 C/m^2; relative permittivities epsilon11^T=8.2 and epsilon33^T=10.8; and density 3260 kg/m^3. Importantly, the paper's comparison table labels the baseline as an assumed thin-film reference set used to test the extraction method; its illustrated sample iterations are simulated impedance data, not independent measurements of the TRIFLECT film.

Liu, Bruch and Tang, *Aluminum nitride photonic integrated circuits: from piezo-optomechanics to nonlinear optics*, Advances in Optics and Photonics 15, 236–317 (2023), DOI [10.1364/AOP.479017](https://doi.org/10.1364/AOP.479017), compiles AlN photoelastic reference coefficients p11=-0.100, p12=-0.027, p13=-0.019, p33=-0.107, p44=-0.032 and p66=-0.037. The review notes AlN's 6mm symmetry; values in a reference table are not a sample-specific, cryogenic tensor certificate.

**Required device package:** film growth/deposition process and sample ID; c-axis direction and wafer/device coordinate transform; same-film piezoelectric, elastic, dielectric and photoelastic tensors with units and uncertainties; temperature of each measurement; patterned actuator/electrode drawing; electrode gap and film thickness; supports/clamping and thermal boundaries; optical mode polarization and strain-overlap calculation; and measured displacement-versus-voltage and resonance-shift-versus-voltage curves at the operating temperature. Compare the current reduced-order model with a device-specific FEM calculation and calibration data. Literature tensors may be used only in a separately named reference scenario.

### 5. Frozen two-node SnV protocol

Bushmakin et al., *Spectrally reconfigurable tin-vacancy centers for remote two-photon interference*, Physical Review Applied 26, 044023 (published 7 October 2026), DOI [10.1103/cgf7-dd1b](https://doi.org/10.1103/cgf7-dd1b), demonstrates remote optical connectivity between separate cryogenic SnV nodes. The paper reports Stark tuning up to 4 GHz while maintaining optical coherence, remote Hong–Ou–Mandel visibility of 80(6)% without postprocessing, and dynamic spectral control with Floquet sidebands up to 1.5 GHz.

That result is an important benchmark for photon indistinguishability and frequency matching. It is not, by itself, a complete TRIFLECT spin-entanglement experiment or the full protocol definition required by the repository's density-matrix code. The Chen et al. PIC paper discusses a Duan–Kimble-style spin-dependent cavity-reflection interface, which is a candidate architecture, but the exact TRIFLECT qubit states, pulses, optical unitary, detector POVMs, accepted events and feed-forward must still be fixed from the intended experiment.

**Required protocol package:** explicit spin-qubit basis and initialization/readout; selected SnV optical transitions and selection-rule evidence; magnetic-field vector and calibration; pulse sequence and timing; photon polarization/temporal/spectral wavepacket definitions; two-photon interferometer unitary and phase reference; detector model including efficiency, dark counts and time resolution; coincidence window; accepted and rejected click patterns; outcome-dependent feed-forward; spin T1/T2 and spectral-diffusion data; measured single-photon wavepackets and two-node HOM data; and an uncertainty budget. A designated experimental reviewer must sign the protocol version before it is called frozen.

## Physical closure matrix

| Item | Literature benchmark located | Can the TRIFLECT device claim be closed from current repository data? | Missing evidence |
|---|---|---|---|
| DBR complex n,k and thickness | Published SiO2/Ta2O5 thin-film optical-constant study | **No** | Actual coating process/sample, per-layer thicknesses, n,k versus wavelength and temperature, cryogenic spectrum |
| Diamond-to-SiN 3-D transfer | 619 nm published heterogeneous taper geometry and FDTD efficiency | **No** | TRIFLECT stack/CAD/SEM, bonding gap, material stack, ports, alignment and measured validation |
| SnV nanobeam Q/Purcell | Published SnV cavity geometries and Q/Purcell benchmarks | **No** | Full chirped geometry, emitter position/orientation, actual optical constants, cryogenic spectra and convergence |
| AlN tensors and actuator | Published c-axis AlN film reference coefficients and compiled photoelastic coefficients | **No** | Actual film/orientation, same-sample tensors, patterned geometry, cryogenic calibration and FEM cross-check |
| Two-node protocol | Remote SnV HOM experiment and spin-dependent cavity-reflection architecture | **No** | TRIFLECT spin basis, transitions, controls, photons, interferometer, detector POVMs, click rules, feed-forward and measured noise |

## What is required to move from BLOCKED to RUNNABLE

Use [the physical-validation input register](../config/physical_validation_input_register_template.csv) as the intake checklist. For each populated parameter, include a source file or measurement record, acquisition date, units, operating temperature, uncertainty, sample/process identifier, coordinate frame and reviewer. Preserve raw data unmodified; put fitted/interpolated values in separate processed files with the fitting method and residuals recorded.

The input register does not authorize a solver. Each existing model-specific validator must still pass, the solver's scope must include the real stack, and the output must pass resolution/domain/PML convergence plus comparison against an independent measurement.

## Publication rule

Until the evidence listed above exists, keep the existing integrated result explicitly labelled **virtual / illustrative / synthetic**. Do not call the 8.1017 V actuator point calibrated, the 70% transfer a 3-D S-parameter result, the old cavity rates a measured SnV device, the ideal DBR reflectance a sample coating result, or the 97.3480% Bell-state number an experimental fidelity.

This closeout is intentionally conservative: the truthful result is that the literature benchmark phase can be completed now, while device-specific physical validation cannot be completed without the actual device and measurement package.

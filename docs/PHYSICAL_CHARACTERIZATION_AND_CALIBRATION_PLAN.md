# TRIFLECT physical characterisation and calibration plan

**Status:** planned laboratory data collection; no measurements are recorded in this package.  
**Audience:** qualified institutional photonics, microscopy, materials and cryogenic-characterisation teams.  
**Safety boundary:** this document specifies the data products and traceability needed by the engineering model. It is not an instrument operating procedure or permission for an untrained person to operate cryogenic, laser, ion-beam, electron-beam or high-voltage equipment.

## Purpose

The nominal v0.2 design gives a complete engineering starting point. This plan defines what must be measured on the actual sample before those assumptions can be promoted to device-specific model inputs. Each result must retain sample identity, date, instrument/method, calibration and uncertainty, raw data, and qualified review.

The blank intake is stored in `data/physical_characterization/intake_v0_1.json`. It intentionally marks all seven measurement packages `NOT_MEASURED`. Do not change a status to `MEASURED` until the corresponding records are attached and independently reviewed.

## Measurement packages

| Package | Required data product | Engineering inputs it replaces |
|---|---|---|
| Cryogenic SnV spectroscopy | Transition wavelength, linewidth, temperature, site-class assignment, registered emitter position and dipole/polarization basis | Nominal SnV coordinate, depth/site class and dipole candidate |
| SEM/AFM/FIB morphology | Diamond thickness, beam width, hole coordinates/radii, sidewall angle, output-taper profile, anchor/support dimensions and roughness | Literature-scaled cavity dimensions, reconstructed hole profile and support assumptions |
| Stack/interface cross-section | Si handle and buried-oxide thickness, oxide-window dimensions, cladding, diamond/SiN gap and offset, bond/residue thickness | Nominal BOX/window/direct-contact interface and substrate simplification |
| Optical constants | Complex n(lambda,T) data and fit with uncertainty for each actual material/process | Room-temperature diamond/SiN/silica/Ta2O5 proxy indices and lossless assumption |
| DBR witness coupon | Layer order, measured layer thicknesses, roughness and reflectance spectrum, tied to deposition run | Quarter-wave calculated thicknesses and assumed Ta2O5 index |
| Optical port calibration | Registered port planes, reference-mode definitions, insertion loss, polarization, de-embedding and power-standard uncertainty | Nominal port coordinates and assumed link/port losses |
| AlN actuator | Film thickness/polarity/orientation, stress, electrodes, capacitance, mechanical resonance/Q and calibrated displacement/strain/transition-shift response | Nominal cantilever/electrode dimensions and literature-only AlN tensors/response |

## Data acceptance requirements

Every measured package needs:
1. A stable sample and wafer/chip identifier, fabrication run and process revision.
2. Measurement date, instrument identifier, method and calibration record.
3. Raw native data and the analysis/fit scripts or report used to derive the tabulated values.
4. Units, uncertainty and spatial/temperature registration information.
5. A named qualified reviewer and a record of acceptance.

For optical constants, the fit must cover the complete wavelength sweep and the declared operating temperature. A fit taken at room temperature cannot be relabelled as a 2–4 K fit. The transfer solver can now create Meep Lorentzian-susceptibility media from supplied, provenance-linked fit data; its coefficients must use Meep frequency units (1/µm), and its validity range and temperature are enforced by the input validator. See the [Meep material documentation](https://meep.readthedocs.io/en/stable/Materials/) and [Python interface](https://meep.readthedocs.io/en/stable/Python_User_Interface/).

The Lorentz model is not a way to infer a full spectrum from a single refractive-index value. The fit must be produced from the actual sample's measured spectral data. It is isotropic in the current transfer solver; anisotropic or spatially varying material response needs further solver work. The cavity mode-volume/Purcell expression still uses a nondispersive energy-density approximation and must not be used with dispersive material fits.

## Solver model extensions completed in v0.3 branch

- The cavity geometry builder now supports contiguous beam segments, so the single-sided output taper is represented as a real changing-width prism rather than an overlapping full-width block.
- It accepts finite additional support/stack solids with explicit coordinates, material index and provenance identifier. The nominal cavity config now contains a neck, pad and finite diamond support-pedestal surrogate. These are modelling assumptions and are not a complete substrate/wafer reconstruction.
- The cavity solver's computational domain grows to contain the added finite support blocks.
- The transfer solver accepts temperature- and wavelength-bounded Meep Lorentzian material fits for diamond, SiN, the exterior background and explicit stack regions. The fit provenance and validity range are part of the model report.
- No physical FDTD run is asserted. Both cavity and transfer configs remain unauthorized until actual geometry and material data have passed independent review.

## Remaining work that cannot be completed from source code

The sample-specific measurements above must be performed by a suitably equipped and qualified laboratory or facility. Literature and reasoning do not reveal the actual emitter coordinate, actual cross-section, process window, interface residue, same-run coating thickness, or calibrated port loss. The GitHub repository cannot capture these as facts without the source measurement records.

After measured data are added, the validation and solver sequence is:
1. Update the intake package with the source dataset and uncertainty.
2. Have the relevant geometry/material/optical reviewer sign off the sample-specific records.
3. Import the same reviewed values into the device configuration; retain the source file and checksum.
4. Run geometry-only tests and solver-input validation.
5. Run mesh/PML/domain convergence and compare the result against independent measurements.
6. Release a device-specific prediction only when the relevant model scope and uncertainty are reviewed.

Until that process is complete, v0.2 nominal values remain useful design assumptions but are not measured device inputs.

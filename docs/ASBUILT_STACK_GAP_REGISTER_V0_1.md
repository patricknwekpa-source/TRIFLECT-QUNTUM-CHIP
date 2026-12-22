# TRIFLECT as-built stack gap register v0.1

**Status:** nominal references catalogued; physical measurements not supplied.  
**Scope:** controlled bridge between the nominal 619 nm reference design and a future sample-specific 3D stack.  
**Release boundary:** this document and its machine-readable register do not authorize a physical solver, mask generation, foundry submission or fabrication.

## 1. What this stage establishes

The repository already contains a seven-package physical-characterisation intake and an as-built 3D stack validator. The missing piece was a single, traceable view of what the nominal design currently says, what kind of evidence supports each value, and what must be measured before that value can be used as as-built device data.

The machine-readable source is `config/asbuilt_stack_gap_register_v0_1.json`. It deliberately keeps `asbuilt_dimensions` null and every module's physical measurement status at `NOT_MEASURED`.

## 2. Nominal functional stack map

This is a **functional module map**, not a claim that the modules already form one physical vertical stack in the listed order.

| Module | Current nominal/reference entry | Evidence class | What remains unverified |
|---|---|---|---|
| Silicon handle + buried oxide | Si handle approximation; 3.0 µm SiO2 BOX baseline | Engineering assumption | Actual substrate, handle thickness, BOX thickness and interface |
| SiN photonic core | 100 nm nominal film; 360 nm reference route width | 638 nm reference geometry / nominal cross-section | Actual 619 nm process applicability, film profile, roughness, sidewalls, n and k |
| Exposed oxide window | 25 × 8 µm nominal window | Engineering dimensions | Etch depth, endpoint, window edge profile, cladding and registration |
| Diamond SnV membrane | 188 nm benchmark thickness; 261.25 nm beam width; 35-hole reconstructed profile | Separate literature device + engineering reconstruction | TRIFLECT membrane, holes, sidewalls, anchor, support and registered emitter |
| Diamond–SiN interface | 21 µm overlap; ideal 0 nm gap and no permanent bond layer | Idealized optical-model assumption | Actual gap, lateral offset, residue/bond layer and alignment |
| AlN actuator | 30 × 5 µm cantilever; 0.5 µm thickness | Engineering starting geometry | Actual film, polarity, stress, attachment, resonance and strain transfer |
| Ti/Au electrodes | 10 nm adhesion layer, 100 nm metal, 2 µm nominal gap | Engineering starting geometry | Actual deposition stack, thickness, gap, contact and electrical response |
| DBR | 12 SiO2/Ta2O5 pairs; nominal quarter-wave layers | Ideal lossless calculation | Deposited sequence, thickness, optical constants, roughness, location and reflectance |

### Important wavelength distinction

The source-matched SiN grating/loopback/MMI reference work is at **638 nm**. The project operating target is **619 nm**. The reference geometry regression is valuable provenance and geometry evidence, but it does not qualify the process or prove the 619 nm device cross-section.

### Important integration distinction

The nominal diamond–SiN optical-transfer model uses ideal direct contact, zero lateral offset and zero residual interface thickness. Those are modelling simplifications—not measurements. Likewise, the AlN-to-diamond mechanical attachment and DBR placement are not yet frozen as a complete as-built stack.

## 3. First evidence packages

All seven packages in `data/physical_characterization/intake_v0_1.json` remain `NOT_MEASURED`.

| Priority | Package | Main purpose |
|---|---|---|
| P0 | Stack/interface cross-section | Substrate, BOX, SiN, window, cladding, diamond and interface dimensions |
| P0 | SEM/AFM/FIB morphology | Nanobeam holes, membrane, taper, sidewalls, anchor and surface roughness |
| P0 | Optical constants vs wavelength and temperature | Same-process complex n,k for 619 nm and 2–4 K modelling |
| P1 | Cryogenic SnV spectroscopy | Actual transition, site class, dipole and emitter registration |
| P1 | AlN film and actuator | Film orientation/stress and calibrated mechanical/electrical response |
| P1 | DBR witness coupon | Deposited layer sequence, thickness, n,k and measured reflectance |
| P1 | Optical port and power calibration | Reference planes, mode/polarization, insertion loss and uncertainty |

The required metadata for each package remains: sample ID, measurement date, instrument and method, calibration and uncertainty, raw-data files, and reviewer. Preserve native instrument exports and analysis scripts; a screenshot or manually transcribed value alone is insufficient provenance.

## 4. Execution order

1. **Identify the physical sample and process revision.** Without this, measurements cannot be joined into one device record.
2. **Characterise the cross-section and morphology.** Resolve the substrate/BOX/SiN/window/diamond/interface geometry and register all measurements in the device coordinate frame.
3. **Obtain same-process optical constants.** The current room-temperature proxies are not sufficient for 2–4 K performance claims.
4. **Characterise the functional materials and ports.** Complete SnV spectroscopy, AlN, DBR witness-coupon and optical-port calibration packages.
5. **Populate the as-built 3D stack.** Only copy values from reviewed, sample-linked datasets into `config/asbuilt_3d_stack_template.json`; do not fill it using nominal assumptions.

## 5. What can be done now versus what needs a sample

**Completed in this software stage:** traceable nominal-versus-measured ledger, explicit unresolved interfaces, prioritized evidence packages, and automated checks that keep all physical measurement states and release flags fail-closed.

**Requires a real sample or facility evidence:** the actual layer thicknesses, cross-section, emitter location and spectrum, film n,k at operating conditions, actuator response, deposited DBR structure and calibrated optical-port response. Software cannot manufacture those measurements.

## 6. Acceptance and release boundary

This register is accepted when its nominal classifications and measurement-package links validate against the canonical nominal design and physical-characterisation intake. That acceptance only validates the gap register.

The as-built 3D stack remains blocked until the sample identity, materials, regions, nanobeam holes, taper profiles, oxide window, DBR sequence, emitter, optical port planes and independent reviews are entered from actual evidence. The existing as-built validator's rule remains unchanged: its success is an input-contract and geometric-consistency check, not proof of physical truth or fabrication readiness.

**No process is selected. No proprietary foundry DRC is claimed. No physical mask or fabrication authorization is granted.**

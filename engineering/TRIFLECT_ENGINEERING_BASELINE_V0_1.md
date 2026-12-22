# TRIFLECT engineering baseline v0.1

**Status:** DESIGN-INTENT BASELINE — NOT A FABRICATION RELEASE  
**Baseline source:** `main` at commit `d1323e1c218edc243902c9a25b57cf2699d6a567` (21 December 2026)  
**Purpose:** establish the correct engineering workflow and controlled starting point for the TRIFLECT chip.

## 1. Correct technology classification

TRIFLECT is a proposed **hybrid quantum-photonic spin–photon interconnect**. Its core engineering work is photonic, optical, mechanical, materials and quantum-system design. It is not a conventional standard-cell digital ASIC.

Therefore:

- Do **not** start the optical core in LibreLane/OpenLane with the SkyWater SKY130 PDK. That flow is for a CMOS digital ASIC and does not define the diamond, SiN, DBR or AlN photonic process.
- Do **not** create placeholder Verilog/SystemVerilog and call it the chip design. HDL may become relevant later for a separate control/readout ASIC, but it is not the physical photonic mask.
- Use the existing TRIFLECT simulation and GDS toolchain as described below. Keep physical-mask generation blocked until a real fabrication process, controlled PDK/layer map and process rules are selected.

## 2. Functional architecture

The repository's architecture specification defines three functional subsystems:

| Functional layer | Proposed subsystem | Engineering role |
|---|---|---|
| Layer 2 | SnV spin node in isotopically enriched diamond | Local spin initialization/control, optical excitation, cavity-assisted photon generation/collection and microwave access |
| Layer 3 | SiN photonic interconnect with AlN piezo-optomechanical tuning/switching concept | Optical routing and transfer between nodes, with actuator-mediated tuning/control |
| Layer 1 | Partner SnV spin node in diamond | Second spin-photon interface and local optical/spin readout |

The primary quantum objective in the architecture document is remote spin–spin entanglement through two-photon interference. A motion-controlled, spin-dependent cavity-reflection route is an additional control/gate hypothesis and must be validated as a distinct mechanism. The three layers are functional subsystems; they are **not** a signed-off vertical fabrication stack.

## 3. Project operating targets

| Parameter | Current project target | Status |
|---|---:|---|
| Optical wavelength | 619 nm | Project target; not yet confirmed on a TRIFLECT sample |
| Cryogenic temperature | 2–4 K | Project target; not yet confirmed on a TRIFLECT sample |
| Emitter | Tin-vacancy (SnV) centre in diamond | Architecture choice; sample/transition/site not frozen |
| Photonic routing material | Si3N4 (SiN) | Architecture choice; actual process and cross-section not frozen |
| Actuator concept | AlN piezo-optomechanical | Architecture choice; device geometry and cryogenic tensor inputs not validated |
| Reflector concept | DBR / cavity-assisted reflection | Design concept; coating and spin-selective response not measured |

The nominal dimensions in `design/nominal_integration_design_v0_2.json` and related configuration files are engineering design assumptions or literature-derived starting points. They are not as-built measurements, process specifications or fabrication authorization.

## 4. Selected engineering toolchain

Use the capabilities already present in this repository:

| Work | Existing project entry point | Required boundary |
|---|---|---|
| SiN waveguide eigenmodes | `simulations/mpb_sin_device_waveguide.py` | Requires a reviewed device cross-section and material inputs; confirm mesh/domain convergence |
| SnV diamond cavity | `simulations/diamond_nanobeam_cavity_3d.py` | Requires reviewed cavity geometry, emitter position/orientation and applicable optical constants |
| Diamond-to-SiN transfer | `simulations/diamond_sin_transfer_3d.py` | Requires reviewed 3-D interface/stack, mode ports and material data |
| DBR optics | `simulations/dbr_dispersive_tmm.py` | Requires a measured/traceable layer stack and dispersive complex n,k data for device-specific predictions |
| AlN actuator | `simulations/aln_3d_piezoelectric_fem.py` | Requires reviewed device-frame tensors, layer/electrode geometry and validation data |
| Spin-photon / two-node protocol | `simulations/bosonic_spin_photon_interference.py` and `simulations/spin_photon_heralding.py` | Requires a frozen protocol, physical states, optical unitary, detector POVMs and calibrated noise |
| Layout and GDS | `gds/` generators and KLayout | Current conceptual GDS is not a mask; physical output remains gated on process and layout evidence |

The repository's documented software baseline is Python 3.12. Use the requirements files and the GitHub Actions workflow in the repository rather than introducing a separate generic RTL-to-GDS flow.

## 5. First engineering work package: validate one spin-photon node

The latest main-branch engineering addition establishes a fail-closed package for this sequence:

**measured actuator motion → measured cavity-resonance shift → probe/cavity detuning → spin-dependent complex reflection → heralded spin-photon process.**

Start with the single-node mechanism before claiming a complete two-node chip or logical gate.

The reviewed data package must include, at minimum:

1. A stable sample/chip identifier, process revision and operating point.
2. A calibrated motion trace with coordinate direction, units, uncertainty and raw-data hash.
3. A cavity-resonance sweep over the same sample and operating range.
4. Spin-resolved **complex** reflection data (amplitude and phase), not intensity-only reflectivity.
5. The cavity/emitter rates, detuning, spin-selection-rule evidence and port calibration required by the cavity-QED model.
6. Process-tomography counts and bootstrap/uncertainty outputs for the claimed heralded process.
7. Independent reviews from appropriately qualified reviewers.

Use `config/single_node_validation_template.json` as the schema and `docs/SINGLE_NODE_DISTINCTIVE_MECHANISM_VALIDATION.md` as the acceptance guide. Do not mark missing data as measured or change the template's authorization flags to make a run proceed.

## 6. Required physical engineering inputs

The following data are still needed for device-specific engineering. Literature values may guide design studies but must remain labelled as literature references.

- **Cavity geometry:** dimensioned nanobeam cross-section; each hole centre/radius; taper; anchors/supports; emitter position and dipole orientation.
- **Integrated stack:** diamond/SiN relative position; substrate, oxide window, cladding and bond/contact layers; actual gaps and alignment tolerances.
- **Materials:** wavelength- and temperature-applicable complex optical constants with source, uncertainty and sample/process identity.
- **DBR:** layer order, individual thicknesses, coating lot, witness-coupon data and measured reflection spectrum.
- **AlN actuator:** film orientation/thickness, electrode geometry, device-frame piezoelectric/elastic/dielectric/photoelastic tensors and calibrated motion response.
- **Quantum system:** SnV transition/selection rules, T1/T2, linewidth, cavity coupling/loss rates, photon wavepacket, interferometer transfer, detector response and accepted herald outcomes.
- **Fabrication process:** facility/foundry, process revision, authorized PDK or design rules, layer map, DRC deck and connectivity/LVS rules.

The existing intake is `data/physical_characterization/intake_v0_1.json`; it intentionally reports the physical packages as `NOT_MEASURED`. Keep raw files immutable and record SHA-256 hashes, units, conditions, calibration, uncertainty and reviewer disposition.

## 7. Layout and fabrication release gate

Do not produce or submit a fabrication mask until all of the following exist:

- named fabrication facility/process and controlled process revision;
- approved layer stack and layer map;
- process-specific design-rule and connectivity verification decks;
- reviewed physical CAD/geometry and material inputs;
- full-vector waveguide, cavity and interface analysis with convergence evidence;
- actuator/mechanical and cryogenic compatibility review;
- process-specific DRC/LVS or equivalent connectivity checks, reviewed reports and signed release authorization.

The current GDS tools can make explicitly labelled conceptual or parameter-gated layouts. A successful GDS read-back, a generic geometry check or a passing software CI workflow is not foundry sign-off.

## 8. Immediate sequence

1. Treat this specification and `engineering/triflect_engineering_manifest_v0_1.json` as the controlled engineering starting point.
2. Resolve the actual sample/device identity and establish which physical measurements or dimensioned source drawings already exist.
3. Attach source files and hashes to the physical-characterization intake; do not retype values without the raw record.
4. Complete and independently review the single-node input package.
5. Run the corresponding physics solvers and record configuration hashes, software versions, convergence and uncertainty.
6. Extend to the two-node optical protocol and integration only after the single-node interface is supported by evidence.
7. Select a fabrication process and create a physical mask only after the design and process gates above are closed.

**Current disposition:** engineering software and nominal design references exist; sample-specific physical inputs, process-specific mask layout and fabrication release remain blocked. This baseline does not claim a measured TRIFLECT device or authorize fabrication.


## 9. First dimensioned component-layout increment

The initial dimensioned GDS deliverable is the SnV diamond nanobeam cavity component generated by `gds/generate_dimensioned_cavity_layout.py`. It reads the canonical `config/diamond_cavity_nominal_v0_2.json` directly, preserves the individual 35-hole centre/radius array, the output taper and the nominal anchor geometry, and writes an explicit NOT_FOR_FABRICATION sidecar manifest.

The output is a 2-D research geometry preview. It uses logical layer roles (not foundry layer numbers), does not represent vertical thickness or the full hybrid stack, and records that the source geometry has not been independently reviewed. KLayout is used to reopen and inspect the generated GDS in CI.

The matching process contract is `config/photonic_process_binding_template_v0_1.json`. It intentionally leaves the selected process, PDK version, official layer mapping, mask polarity, design rules, substrate/cladding stack and review records blank. It must be populated only from process-owner-approved documentation.

See:
- [Dimensioned component layout v0.1](../docs/DIMENSIONED_COMPONENT_LAYOUT_V0_1.md)
- [Repository engineering audit, 22 December 2026](REPOSITORY_ENGINEERING_AUDIT_2026-12-22.md)

The 300 × 120 nm straight-guide proposal and the 100 nm-high diamond/SiN transfer model remain distinct candidates. A unified route/coupler cross-section is not selected. The AlN actuator geometry, electrodes, DBR process and physical optical routes remain unlaid out until their geometry and process inputs are reviewed.

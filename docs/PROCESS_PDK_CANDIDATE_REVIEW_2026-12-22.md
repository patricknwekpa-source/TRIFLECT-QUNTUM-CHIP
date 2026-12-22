# TRIFLECT PDK and process-integration review — 22 December 2026

**Disposition:** candidate review only. No fabrication process or PDK is selected, bound to the layout, or approved for mask generation. This report establishes the process-domain split and the first photonic-routing candidate to investigate.

## 1. Engineering rule: do not mix electronic and photonic PDKs

SKY130 and GF180MCU are open-source **CMOS/electronic** process kits. They can be evaluated for a separate controller, timing, readout or interface ASIC if that electronics scope is defined. They are not process kits for the TRIFLECT diamond nanobeam, SiN optical routing or AlN piezoelectric actuator.

The photonic core therefore needs a photonics-specific process definition. Any electronic ASIC, if later justified, remains a separate die/process with an explicitly designed electrical and packaging interface.

## 2. Functional process partition

| TRIFLECT function | Process family to review | Current disposition |
|---|---|---|
| SiN optical routing, splitters, tapers, bends and fibre I/O | Visible SiN photonics PDK | CORNERSTONE SiN200 is the first public candidate; not selected |
| SnV diamond cavity and membrane | Diamond nanofabrication / hybrid integration process | No PDK or approved process selected |
| AlN piezoelectric tuning/actuation film | AlN deposition, patterning and piezoelectric process | No PDK or approved process selected |
| Actuator electrodes and routing | Metal stack qualified for the chosen AlN process | No electrode stack selected; a SiN heater layer is not a substitute |
| DBR/coating | Optical thin-film coating process | Separate coating workstream; not assigned to a CMOS or SiN drawing layer |
| Optional controller/readout ASIC | CMOS PDK (SKY130 or GF180MCU may be candidates) | Not in the photonic core; no ASIC specification or selection yet |

The terms “Layer 1/2/3” in the architecture manifest describe functional device subsystems. They must not be confused with a foundry's GDS layer/datatype numbers or with the vertical physical layer stack.

## 3. First photonic candidate: CORNERSTONE SiN200 visible

CORNERSTONE publishes a visible-wavelength SiN platform with a 200 nm SiN core, 2 µm buried oxide (BOX) and a stated 200 nm SiN etch depth. Its platform documentation lists operation at 520, 638 and 780 nm. The PDK documentation gives the 638 nm TE strip cross-section as 0.36 µm core width and a 40 µm nominal bend radius. These are **candidate-process values**, not dimensions approved for TRIFLECT.

### Published SiN200 GDS layer-purpose entries

| PDK layer name | GDS layer/datatype | Published purpose |
|---|---:|---|
| NITRIDE | 203/0 | Silicon nitride core |
| NITRIDE_ETCH | 204/0 | Nitride etch, including grating trenches |
| FLOORPLAN | 99/0 | Design-area outline |
| HEATER | 39/0 | Heater filament |
| PAD | 41/0 | Metal traces and contact pads |
| CLAD_OPEN | 22/0 | Cladding opening |

These entries are transcribed from the public SiN200 PDK documentation. They are not yet the TRIFLECT process-binding layer map. The list is a key-layer summary, not an assertion that every mask, datatype, marker, polarity, exclusion or foundry-specific rule has been captured. The complete, versioned process source and current foundry design guide must be reviewed before mapping any TRIFLECT GDS feature.

### Wavelength and geometry compatibility

The project target is 619 nm. The public SiN200 PDK lists nominal bands at 520, 638 and 780 nm. For its 638 nm model family, the documentation lists a 618–658 nm sweep for straight guides, bends and tapers. 619 nm is only 1 nm above that listed lower edge (about 2.98% below 638 nm). This is a narrow model-domain margin, not foundry qualification at 619 nm.

The model documentation also distinguishes evidence classes: some guide/bend/taper loss values are assumptions or placeholders; the 638 nm grating model is identified as a fit/proxy rather than a measured spectral model; and the MMI model includes a placeholder assumption. Do not use these entries as measured TRIFLECT performance or as a complete optical-circuit validation.

The candidate 638 nm geometry (200 nm SiN thickness, 360 nm width, 40 µm nominal bend radius) is not the same as the repository's legacy idealised 619 nm 300 nm × 120 nm SiN guide. The existing MPB results cannot be relabelled as results for this candidate cross-section. A separate candidate geometry and full-vector simulation are required if the process advances.

### Material and cryogenic evidence

The current cspdk 2.3.0 package states that its Si/SiN/Ge material cards are lossless literature-based models and that CORNERSTONE film data are still needed. The project's 2–4 K target therefore remains unsupported by these generic material cards. Before model sign-off, obtain process-relevant complex refractive index data (including absorption), wavelength coverage and temperature provenance for the actual film and cladding stack. Verify sidewall angle, film thickness, roughness and tolerances against process-owner data.

### Heater and electrode distinction

The SiN200 PDK includes HEATER and PAD layers. Its parasitic-extraction documentation describes TiN heater filaments and Ti/Al heater contact pads. This describes a thermo-optic heater path. It does not establish an AlN piezoelectric actuator stack, piezoelectric orientation, electrode material compatibility, drive-voltage limits, cryogenic behaviour or actuator reliability. Do not map the TRIFLECT AlN actuator or its electrodes onto these layers without a separate process-owner-approved design.

### Hybrid integration boundary

CORNERSTONE describes bespoke options for custom layer stacks and hybrid photonic/electronic devices, and says an NDA is not required unless requested. It also states that a project receives a proposal and quote, and that fabrication submission requires a purchase order. “No PDK licensing fee” must therefore not be interpreted as “free wafer fabrication.” Public documentation does not establish that this specific service will accept TRIFLECT's diamond membrane, SnV cavity, AlN film, bonding sequence or 2–4 K operating environment. Those points require written foundry review.

## 4. PDK package provenance snapshot

The PyPI project page identifies **cspdk 2.3.0**, released 14 December 2026. The listed hashes are:

- Source archive SHA-256: `06755e9f01e2ef1b7f3a4fa6e8d2b45bcdb3b7aaa4915aedc82f958895de80b5`
- Wheel SHA-256: `49a08c9effd1f90fb206798d2361bf75f5d93111ce934ecb4c733223d7b465f3`

PyPI reports no provenance metadata for these files. The hashes identify the retrieved artifacts, but do not by themselves prove who built or published them. The package version is not the same thing as a foundry-controlled process revision. Do not add this package to the project's runtime dependencies or copy its process data into a fabrication flow until the source, license, release, relevant process files and their hashes have been independently reviewed.

## 5. CMOS candidate boundary: SKY130 and GF180MCU

The Google/SkyWater SKY130 PDK targets a 130 nm mixed-signal CMOS platform. Its public repository/documentation currently labels the open-source release an experimental preview. The Google/GlobalFoundries GF180MCU PDK targets a 180 nm 3.3 V/6 V MCU process and also labels its open-source release an experimental preview/alpha. These can be compared later for a separate electronics die, but there is no present reason to choose either for the photonic masks.

Tiny Tapeout's current documentation lists SKY130A, IHP SG13G2 and GF180MCU shuttle families. Efabless announced that it had shut down on 1 March 2025; do not list Efabless as a currently operating submission route. Shuttle availability, accepted design scope, dates, fees, packaging and electrical test access must be confirmed for the exact run before any ASIC decision.

## 6. Ordered process work packages

### WP-PDK-00 — Freeze the process boundary

**Goal:** preserve separate process tracks for diamond, SiN, AlN/electrodes, DBR coating and optional CMOS electronics.

**Acceptance:** each physical material/function has a named candidate process or remains explicitly unassigned; no CMOS PDK is used as a photonic process; process selection remains false until the process owner and design reviewers approve it.

### WP-PDK-01 — Audit CORNERSTONE SiN200 source data

**Goal:** review the exact SiN200 process files, not only summary pages.

**Required evidence:** exact PDK release/commit; archive hashes; full layer-purpose table; KLayout layer properties; KLayout DRC deck and its run instructions; mask polarity; physical cross-section and etch definition; floorplan; cross-section definitions; optical port conventions; materials provenance; component metadata; and a known-good example GDS plus its DRC report.

**Acceptance:** independently reproduce a minimal straight-waveguide and bend example from the frozen PDK release, check the geometry and layer assignments, run the provided batch DRC, and archive the input hashes and report. This is still candidate-PDK verification, not process selection.

### WP-PDK-02 — Confirm SiN optical compatibility

**Goal:** determine whether the candidate process is appropriate for 619 nm operation at 2–4 K.

**Required evidence:** written foundry confirmation of the target wavelength and operating temperature; measured or process-owner-approved complex (n,k) data for the actual SiN and cladding films; film and BOX thickness statistics; sidewall-angle and roughness data; validated TE/TM cross-sections; and process-specific bend/taper/coupler limits.

**Acceptance:** re-run converged full-vector eigenmode analysis for the actual candidate cross-section and temperature-relevant material inputs. Then verify bends, tapers, splitters and fibre interfaces. Keep every result separate from the legacy 300 nm × 120 nm study.

### WP-PDK-03 — Qualify diamond and AlN integration independently

**Goal:** obtain a process route for the diamond SnV cavity and AlN actuator.

**Required evidence:** approved diamond membrane/etch/anchor/support process; approved AlN deposition and etch sequence; crystal orientation and piezoelectric material data; compatible electrode stack; thermal budget; bonding/transfer sequence; overlay tolerance; surface/interface quality; and a written process-owner review of process ordering and compatibility.

**Acceptance:** a complete vertical stack, process sequence and separate layer map for each qualified material. No values are inferred from the SiN200 or CMOS PDK.

### WP-PDK-04 — Define the optional CMOS interface

**Goal:** only if an ASIC is required, create an electronics specification and compare SKY130 versus GF180MCU against I/O voltage, analogue performance, pad count, temperature/packaging, power, timing, reliability and the actual shuttle offering.

**Acceptance:** a separate ASIC requirements document, one selected electronic PDK revision, reproducible RTL/analog verification, DRC/LVS sign-off and a documented electrical interface to the photonic package.

### WP-PDK-05 — Integrate and close release gates

**Goal:** integrate the approved process-specific layouts, alignment, packaging, electrical/optical test access and cryogenic requirements.

**Acceptance:** process-owner-approved masks, completed process DRC and relevant LVS/connectivity checks, independent review, test structures, packaging approval and explicit release authorization.

## 7. Current gate status

| Gate | Status |
|---|---|
| Electronic vs photonic process boundary | Documented |
| CORNERSTONE SiN200 identified as a candidate | Candidate only |
| SiN200 exact source revision and full layer map frozen | Blocked |
| 619 nm and 2–4 K SiN suitability confirmed | Blocked |
| Diamond process selected and reviewed | Blocked |
| AlN process and electrode stack selected and reviewed | Blocked |
| CMOS ASIC requirements and PDK selection | Not started / not required by current photonic-core scope |
| Process-specific DRC and connectivity approval | Blocked |
| Physical mask generation and fabrication authorization | **Blocked** |

**Release rule:** no physical mask release or fabrication authorization follows from this report. The blank `config/photonic_process_binding_template_v0_1.json` remains intentionally blank until a process is selected and its source material is reviewed.

## 8. Primary references

- [Stony Brook: Using Process Design Kits (PDKs) in Research](https://www.stonybrook.edu/research-security/research_activities/pdk.html)
- [CORNERSTONE technology platforms](https://cornerstone.sotonfab.co.uk/mpw/technology-platforms/)
- [CORNERSTONE bespoke fabrication](https://cornerstone.sotonfab.co.uk/bespoke-fabrication/)
- [CORNERSTONE Open Platform](https://cornerstone.sotonfab.co.uk/mpw/process-design-kit/cornerstone-open-platform/)
- [CORNERSTONE SiN200 layer and cross-section documentation](https://gdsfactory.github.io/cspdk/cells_sin200/)
- [CORNERSTONE SiN200 model evidence and limitations](https://gdsfactory.github.io/cspdk/models_sin200/)
- [cspdk 2.3.0 package and release hashes](https://pypi.org/project/cspdk/2.3.0/)
- [SKY130 official open PDK repository](https://github.com/google/skywater-pdk)
- [GF180MCU official open PDK repository](https://github.com/google/gf180mcu-pdk)
- [Tiny Tapeout analog PDK and shuttle documentation](https://www.tinytapeout.com/specs/analog/)
- [Tiny Tapeout notice on Efabless shutdown, 1 March 2025](https://www.tinytapeout.com/news/efabless-shutsdown/)

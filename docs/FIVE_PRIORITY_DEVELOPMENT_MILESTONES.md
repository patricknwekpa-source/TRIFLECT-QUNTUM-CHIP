# TRIFLECT — five priority development milestones

**Status:** roadmap / not yet completed  
**Scope:** next evidence-driven development phase following the v8.8 software and CI upgrades.



## Five priority development milestones

The following five milestones define the next evidence-driven development phase. They are roadmap targets, not claims that the physical work has already been completed. Each milestone must use reviewed, traceable inputs and preserve the distinction between synthetic software tests and device-specific evidence.

1. **Complete the two-SnV-node conditional quantum-state calculation.** Freeze the physical protocol and provide reviewed spin/photon initial states, SnV optical selection rules, photon wavepackets, interferometer/optical unitary, detector POVMs, accepted herald patterns, feed-forward corrections, timing and calibrated noise. Report conditional density matrices, heralding probability, Bell-state fidelity, concurrence/negativity, uncertainty and numerical checks.
2. **Feed reviewed SnV device parameters into the v8.8 gate-fidelity engine.** Establish a traceable parameter package covering the target native gate/unitary, gate duration, measured T1/T2, control calibration, crosstalk, leakage and uncertainty/correlation. Validate the resulting CPTP channel and report process fidelity, average gate fidelity, leakage-adjusted metrics and a non-double-counted error budget. The illustrative virtual CNOT benchmark is not a substitute for these inputs.
3. **Run the 3-D diamond cavity and diamond-to-SiN transfer solvers with actual geometries and traceable material inputs.** Supply dimensioned, reviewed geometries, stack/bonding details, SnV position/orientation, wavelength- and temperature-appropriate optical constants, source/sample provenance, and convergence plans. Report cavity resonance/Q/mode volume/emitter overlap/Purcell estimate and transfer S-parameters/power balance/alignment sensitivity. Extend solver physics if the actual stack requires dispersion, absorption, substrate leakage or anisotropy.
4. **Validate the AlN actuator model with material-specific and cryogenic parameters.** Obtain crystal orientation and device-frame piezoelectric, elastic, dielectric and photoelastic tensors at the operating temperature, plus electrode geometry, mechanical constraints, drive conditions and thermal boundary conditions. Validate against independent material/device measurements and report strain, displacement, optical shift, uncertainty and model limitations.
5. **Produce a true physical GDS and complete fabrication-rule verification.** Select the foundry/process and obtain its authorized PDK, layer map, design rules and process constraints. Create layout from reviewed physical dimensions, run the foundry-approved DRC and LVS flows plus relevant reliability checks, resolve violations, and obtain documented design/foundry approval. Conceptual GDS and evidence-hash validation are not physical mask sign-off.

### Milestone exit criteria

A milestone is complete only when its reviewed input package, source provenance, executable run configuration, raw outputs, uncertainty/convergence checks, independent review and evidence-register entry are present. Missing inputs remain explicitly blocked; no placeholder or synthetic result may be represented as a measured TRIFLECT result. Fabrication release requires its own formal authorization.


## Ownership of evidence

For each milestone, retain:
- immutable reviewed input files and SHA-256 checksums;
- source citations and sample/process/temperature applicability;
- exact software revision, configuration and command line;
- raw numerical outputs and machine-readable summaries;
- uncertainty, convergence and validation records;
- reviewer identity/date and explicit pass, blocked or failed disposition.

Do not infer physical performance from synthetic fixtures, generic illustrative assumptions or conceptual layout files.

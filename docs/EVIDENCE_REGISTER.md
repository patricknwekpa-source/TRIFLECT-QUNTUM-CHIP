# Evidence register

| Item | Current evidence | Classification | Remaining validation |
|---|---|---|---|
| Three-layer system concept | v7/v8 architecture documents | Proposed functional architecture | Dimensioned physical stack and protocol review |
| DBR at normal incidence | 99.9702% at 619 nm | First-order ideal planar TMM | Dispersive/absorptive n,k, real stack and witness measurement |
| DBR angular/polarisation sweep | TE/TM calculation at 0–30 degrees internal incidence | Ideal isotropic planar TMM | Actual ray-angle distribution, material dispersion and measured coating |
| DBR thickness Monte Carlo | 2,000 samples per analyst-selected sigma of 0.5, 1.0 and 2.0 nm | Hypothetical independent-error sensitivity study | Replace sigma values with process data; include correlated/index errors |
| SiN EIM waveguide | n_eff about 1.6109 at nominal cross-section | Scalar 1-D effective-index estimate | Full-vector comparison and confirmed process cross-section |
| SiN MPB full-vector eigenmode screen | Implemented from the shared configuration; CI run and artifact provide vector fields, n_eff/n_g estimates and convergence | Fully-vectorial Maxwell eigensolver on the provisional legacy 300 x 120 nm rectangular cross-section with constant real indices | Re-run with the confirmed dimensioned cross-section, sourced dispersive/complex material data, actual substrate/claddings and independent comparison |
| SiN scalar 2-D waveguide | n_eff about 1.5964 at 10 nm grid; one bound scalar mode at 300 nm width | Scalar 2-D transverse Helmholtz screening | Compare against MPB; retain scalar result as a separate approximate model |
| Waveguide width sweep | Scalar model shows a second bound mode at 460 and 500 nm width | Design-screening result only | Full-vector TE/TM mode count and process geometry |
| Option A link budget | about 7.58% using rounded v6 factors | Product-only arithmetic | Protocol-specific photon and spin model with measured inputs |
| Option B link budget | about 0.80% using v6 factors and idealised 50% projection | Product-only arithmetic | Re-derive per-node chain and include indistinguishability/heralding |
| Hierarchical GDS integration map | Source node, cavity/DBR, transfer, SiN routing, AlN concept, partner node and detector block | Schematic annotation-only GDS | Replace schematic boxes only after physical geometry, stack and process are fixed |
| Parameterized SiN test geometry | Gated straight/S-bend/MMI generator | Geometry generator; no optical simulation | Sourced geometry, solver verification and process review |
| Parameterized nanobeam pattern | Gated 2-D hole-pattern generator | Geometry generator; no cavity solution | Complete dimensions, 3-D electromagnetic model and process review |
| SnV nanobeam cavity | no TRIFLECT cavity result | Not simulated | 3-D eigenmode/FDTD or FEM with complete geometry and material data |
| Diamond-SiN transfer interface | no TRIFLECT coupling result | Not simulated | 3-D FDTD/EME with alignment and gap sweeps |
| AlN tuning | design hypothesis | Not simulated | Piezoelectric/structural/optical model and cryogenic measurement |
| Spin-spin entanglement | intended research outcome | Not demonstrated | Protocol derivation, conditional-state model, tomography/witness and independent review |
| Fabrication | no process-specific layout or DRC/LVS sign-off | Not fabrication ready | Select process and complete design-rule and packaging reviews |

## Status rules

- **Proposed:** documented concept without a corresponding model or measurement.
- **Modelled:** reproducible code, input provenance, methods, solver settings, convergence and outputs are recorded.
- **Measured:** traceable data from a physical sample/device, with calibration, uncertainty and raw files.
- **Independently reviewed:** a qualified reviewer completed a documented review and the permitted scope of that review is recorded.

A passing software test does not convert a modelled quantity into a measured one. An external paper is a literature benchmark, not a TRIFLECT measurement.
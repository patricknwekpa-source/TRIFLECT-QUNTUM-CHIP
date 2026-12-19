# Research roadmap and evidence gates

No future milestone below is claimed as complete. Each gate requires evidence before it is described as achieved.

| Gate | Focus | Required evidence | Exit condition |
|---|---|---|---|
| G0 | Freeze architecture | Dimensioned stack, definition of functional vs physical layers, optical path, materials, selected transitions | One version-controlled parameter set with provenance |
| G1 | Full-vector SiN mode solver | Vector fields, n_eff, n_g, polarisation, confinement, mode count and mesh convergence | Mode and cross-section criteria met in chosen process stack |
| G2 | Realistic DBR | Complex dispersive n,k, angle/polarisation, coating tolerances and measured witness sample | Model agrees with measured coating spectrum within uncertainty |
| G3 | SnV nanobeam cavity | 3-D resonance, Q, mode volume, emitter location/dipole overlap and Purcell estimate | Mesh/domain convergence and comparison to literature benchmark |
| G4 | Diamond-SiN transfer | 3-D geometry and alignment/gap sweep with S-parameters | Coupling target justified by system budget |
| G5 | AlN actuator | Piezoelectric strain/displacement, voltage response, optical shift, linewidth and cryogenic behaviour | Tuning target and coherence impact supported by model/measurement |
| G6 | Freeze spin-photon protocol | Spin basis, transitions, photon encoding, pulse sequence and detector/herald patterns | Conditional-state derivation independently reviewable |
| G7 | Two-photon quantum model | Conditional density matrix, heralding probability, Bell fidelity/witness, noise channels and uncertainty | Protocol outputs pass analytic and numerical tests |
| G8 | Component experiment | Traceable measurements of waveguide, DBR, tuning and photon interference | Model-to-measurement residuals and uncertainty documented |
| G9 | Remote spin correlation | Conditional-state tomography or entanglement witness, fidelity and uncertainty | Entanglement experimentally supported and independently reviewed |
| G10 | Integration review | Process-specific layout, DRC/LVS, thermal/magnetic packaging and reliability | Qualified process partner reviews the package |

## Next recommended milestone

Do not attempt a single giant chip simulation. First obtain a reliable full-vector SiN waveguide solution and a realistic DBR spectrum. In parallel, freeze the SnV transition and nanobeam geometry needed for the cavity model. These establish credible optical inputs for the cavity and transfer simulations.

## First practical sequence

1. Complete the three configuration templates with sourced inputs and geometry.
2. Run full-vector waveguide mode analysis at 619 nm and relevant polarisations.
3. Replace constant-index DBR values with sourced complex dispersive n,k and rerun angle/polarisation sweeps.
4. Run the SnV nanobeam cavity only after the full geometry and emitter placement are available.
5. Model the diamond-to-SiN interface using the same frozen geometry and actual gap/taper.
6. Derive the spin-photon protocol before building a QuTiP state-evolution model.

## Data integrity

Keep raw experimental data immutable. Record sample, crystal orientation, selected transition, temperature, polarisation, wavelength calibration, excitation conditions, uncertainties and processing steps. Label digitised figure data as digitised. Label synthetic fixtures and model curves. Never present a simulation as an experimental result.
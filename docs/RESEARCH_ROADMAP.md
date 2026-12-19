# Research roadmap and evidence gates

No future milestone below is claimed as complete. Each gate requires evidence before the next stage is described as achieved.

| Gate | Focus | Required evidence | Exit condition |
|---|---|---|---|
| G0 | Freeze quantum protocol | Spin basis, photon encoding, optical transitions, detection patterns and conditional-state derivation | Protocol is unambiguous and independently reviewable |
| G1 | Validate SiN cross-section | Full-vector eigenmodes, polarisation, confinement, mode count, bend and propagation-loss analysis | Cross-section meets predeclared mode and loss requirements |
| G2 | Validate DBR witness | Measured reflectance spectrum, coating thickness, incidence angle, polarisation and uncertainty | Measured response meets optical specification |
| G3 | Characterise SnV node | Resonance, Q, linewidth, charge stability, coupling and collection measurements | Spin-photon model uses parameters from selected device |
| G4 | Test AlN tuning | Tuning versus voltage/strain, stability, hysteresis, linewidth and temperature | Tuning range acceptable without unacceptable coherence loss |
| G5 | Measure photon overlap | Two-photon interference visibility with timing, spectral and polarisation metadata | Predeclared indistinguishability criteria are met |
| G6 | Heralded spin correlation | Conditional-state tomography or entanglement witness, fidelity and uncertainty | Entanglement is experimentally supported and independently reviewed |
| G7 | Integration review | Process-specific layout, DRC/LVS, thermal/magnetic package and risk review | Qualified process partner reviews the package |

## Recommended first meaningful demonstration

A useful first demonstration is a pair of compatible SnV optical interfaces with an independently verified two-photon interference measurement. This demonstrates optical connectivity and photon indistinguishability only. It does not, by itself, demonstrate heralded spin-spin entanglement. The spin-correlated heralding sequence must be separately derived and tested.

## Data integrity

Keep raw experimental data immutable. Record sample, crystal orientation, selected transition, temperature, polarisation, wavelength calibration, excitation conditions, uncertainties and processing steps. Label digitised figure data as digitised. Label synthetic fixtures and model curves. Never present a simulation as an experimental result.
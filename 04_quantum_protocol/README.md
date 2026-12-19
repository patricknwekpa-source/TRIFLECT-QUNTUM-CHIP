# 04 — Spin-photon quantum protocol

## Baseline research route: two-photon interference

The v7/v8 baseline is a proposal: two SnV spin nodes each emit a photon correlated with their local spin; photons interfere at a common beamsplitter; selected detection outcomes may herald a non-classical correlation between stationary spins.

Remote two-photon interference between separate SnV centres has already been reported in the literature cited in [docs/REFERENCES.md](../docs/REFERENCES.md). TRIFLECT must therefore identify what its particular hybrid integration adds; it should not claim remote SnV interference as a new primitive.

This remains a protocol direction, not a completed derivation or simulation. The following are still required:

- define the spin basis, selected optical transition and photonic encoding;
- specify optical pulse sequence, timing and polarisation;
- derive accepted detector patterns and the conditional two-spin density matrix;
- determine local corrections and define the entanglement witness or tomography;
- model photon distinguishability, detector dark counts, false heralds and spin decoherence;
- calculate heralding probability and fidelity from the derived conditional state.

Two-photon interference alone demonstrates photon indistinguishability, not spin-spin entanglement.

## Stretch route: spin-dependent cavity reflection

The single-photon cavity-mediated reflection route remains a stretch option. A high DBR reflectance alone does not establish a useful spin-dependent reflection operation. A complete input-output model is required, including cavity decay channels, external coupling, emitter linewidth, cooperativity, branching, spin decoherence and optical loss.

## No-cloning boundary

Entanglement is correlation, not duplication of an unknown quantum state. A separate quantum-state-transfer or teleportation project would need a fully specified measurement and feed-forward protocol.

## Required next deliverable

Freeze a protocol specification and derive the conditional state for each accepted detection pattern before estimating heralding fidelity or a quantum-network rate.
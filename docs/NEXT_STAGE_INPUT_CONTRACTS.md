# TRIFLECT next-stage input contracts

**Status: specification scaffolding only. No new electromagnetic or quantum simulation is claimed.**

The 19 December 2026 engineering review identifies a gap between component-level screening and a complete integrated SnV spin-photon device. The repository already contains a provisional full-vector SiN model, a blank SnV nanobeam geometry input, a blank AlN actuator input, and conceptual GDS tools. Two additional contracts now make the missing integration and quantum-protocol inputs explicit.

## 1. Diamond-to-SiN optical transfer

Input file: `config/diamond_sin_transfer_template.json`

The transfer problem cannot be reduced to one assumed efficiency. Before an electromagnetic solve, a reviewed copy must identify:

- the actual diamond nanobeam or membrane geometry and its drawing checksum;
- the reviewed SiN cross-section configuration and its provenance;
- the selected coupling architecture, taper profiles, gap or bond layer, and interaction length;
- material identity and traceable optical data for diamond, SiN and the intervening medium at the operating point;
- lateral, vertical, longitudinal and angular alignment references and tolerance ranges;
- the solver, port normalisation, boundaries, mesh levels and domain checks.

The intended report includes complex S-parameters, power balance, back-reflection, mode-overlap definition and alignment sensitivity. A successful template-integrity test does not calculate any of these quantities.

## 2. Two-node spin-photon protocol

Input file: `config/spin_photon_protocol_template.json`

The candidate route remains two-photon interference, as already described in `04_quantum_protocol/README.md`. The route is not yet a fully specified protocol. A reviewed copy must define the actual spin basis and selected SnV transitions, photon encoding and wavepackets, excitation timing, beamsplitter transformation, detector model, accepted click patterns, feed-forward corrections, and decoherence/noise channels.

Only after those choices are derived should a quantum model calculate the conditional two-spin state. The report must state its conditioning convention and include density-matrix trace and positivity checks, heralding probability, target Bell-state fidelity, an entanglement witness where applicable, false-herald effects and an error budget. Photon interference visibility alone is not a spin-entanglement result.

## 3. What the new automated check does

Run:

```bash
python tools/validate_next_stage_inputs.py --expect-template
python tests/verify_next_stage_input_gates.py
```

The validator checks that the two canonical templates remain valid JSON, expose the specified input fields, retain null values for unknown physical/protocol inputs, and keep all review and model-authorisation flags false. This is an intentional fail-closed test. It is not a solver, proof of entanglement, or physical validation.

To work on either model later, make a separate reviewed input file and preserve the original template. Do not change an unknown field to a guessed value just to make an analysis run.

## 4. Recommended dependency order

1. Freeze the architecture and supply reviewed drawings, sample identities and material provenance.
2. Complete the actual-stack SiN eigenmode model and the SnV cavity geometry/material model.
3. Use those reviewed inputs to build and converge the diamond-to-SiN transfer model.
4. Freeze the spin-photon protocol and derive the conditional state before computing quantum performance metrics.
5. Develop the AlN electromechanical-optical model using orientation-specific tensors and a documented actuator geometry.
6. Select a fabrication process/PDK, create physical component layouts, and run its official DRC/LVS and engineering review.

The candidate values in existing screening studies remain assumptions unless their source and applicability are independently established. No new geometry, refractive index, actuator coefficient, cavity Q, Purcell factor, coupling efficiency, heralding rate or Bell fidelity has been invented by this upgrade.

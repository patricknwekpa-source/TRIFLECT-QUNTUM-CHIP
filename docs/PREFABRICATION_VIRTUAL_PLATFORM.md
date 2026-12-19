# Pre-fabrication virtual platform: implementation and use

## Scope

This phase builds the software and evidence-management layer that can be developed before a physical chip exists. It does not claim device-specific physical validation. The project already contains specialist numerical engines for two-node spin-photon heralding, gate fidelity, 3-D diamond cavity FDTD, diamond-to-SiN transfer, AlN tensor screening and full-vector SiN modes. This phase adds shared device metadata, a parameterized design-intent geometry generator, tensor frame transforms and an integrated readiness audit.

## Components

| Component | Implementation | Boundary |
|---|---|---|
| Shared virtual device record | `config/prefabrication_device_template.json` | Blank template; no fabricated values |
| Nanobeam design intent | `simulations/virtual_nanobeam_design.py` | Generates symmetric hole-center coordinates and JSON; not GDS or an optical optimization |
| Tensor coordinate transforms | `simulations/tensor_frame_transforms.py` | Full Cartesian rank-2/3/4 transforms; contracted Voigt conversion must be separately documented |
| Readiness audit | `tools/prefab_readiness.py` | Checks evidence references and review flags; does not validate the truth of source data |
| Synthetic verification | `tests/verify_prefabrication_platform.py` | Tests math/software invariants only |

## Run

From the repository root:

```bash
python tools/prefab_readiness.py --expect-blocked
python tests/verify_prefabrication_platform.py
python -m py_compile tools/prefab_readiness.py simulations/virtual_nanobeam_design.py simulations/tensor_frame_transforms.py
```

The blank template should remain blocked. A nonzero readiness result is expected until the evidence package has been supplied and reviewed.

To generate a design-intent geometry, provide explicit dimensions:

```bash
python simulations/virtual_nanobeam_design.py \
  --period-nm 230 --hole-radius-nm 48 --beam-width-nm 500 --beam-height-nm 220 \
  --mirror-period-count 5 --taper-period-count 3 \
  --output results/virtual_nanobeam_design/design_intent.json
```

The values in this example are synthetic test inputs chosen to exercise the generator. They are not proposed TRIFLECT dimensions. Do not use this example as a device design without an independent optical, mechanical and process review.

## Connecting the existing solvers

The shared device record links the existing input contracts. It intentionally does not bypass their individual validation gates:

- Spin-photon protocol: `simulations/spin_photon_heralding.py`
- Gate fidelity: `simulations/quantum_gate_fidelity.py`
- Diamond cavity: `simulations/diamond_nanobeam_cavity_3d.py`
- Diamond-to-SiN transfer: `simulations/diamond_sin_transfer_3d.py`
- AlN actuator: `simulations/aln_piezo_optical_model.py`
- Device-specific SiN mode solver: `simulations/mpb_sin_device_waveguide.py`

A solver may be run only when its own reviewed configuration is complete. A link in the shared record is not evidence that a solver ran successfully.

## Status vocabulary

- **DESIGN_INTENT:** a proposed geometry or architecture, not measured.
- **LITERATURE_REFERENCE:** externally published values with explicit scope and applicability limits.
- **SYNTHETIC_TEST:** values created only to test code paths.
- **MEASURED:** raw device/sample measurement with calibration, conditions and uncertainty.
- **REVIEWED:** a named reviewer has checked provenance and applicability.
- **FOUNDRY_APPROVED:** the authorized foundry flow has produced accepted evidence and approval.

Never relabel one category as another. In particular, literature values are not project-sample measurements and successful CI is not device validation.

## Exit criteria for this software phase

- Shared configuration and readiness audit parse and run.
- Nanobeam generator rejects invalid dimensions and preserves intended symmetry.
- Tensor transforms preserve rank and pass identity/rotation invariants.
- Blank configuration remains fail-closed.
- CI executes these tests.
- README and this guide describe model boundaries.

Passing these criteria establishes a reproducible pre-fabrication software platform only. Device-specific simulations, experimental validation and foundry release remain separate evidence gates.

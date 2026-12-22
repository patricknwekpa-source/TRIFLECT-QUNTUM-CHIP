# SiN200 minimal per-layer test-layout fixtures — 22 December 2026

**Status:** test-only source-rule geometry evaluation. These files are not a TRIFLECT production mask, not a selected process stack, and not foundry DRC sign-off.

## 1. Why there are two separate per-layer fixtures

The frozen CORNERSTONE SiN200 source defines:
- LF input layer 203/0: the light-field SiN waveguide/core definition, described as protected.
- DF input layer 204/0: the dark-field SiN etch definition, described as etched; the public PDK documentation uses this for etched features such as grating trenches.

**These are not mutually exclusive process choices.** Public CORNERSTONE/gdsfactory SiN200 component documentation shows the NITRIDE core/taper on 203/0 and NITRIDE_ETCH grating trenches on 204/0 within the same grating-coupler component. See [CORNERSTONE SiN200 component documentation](https://gdsfactory.github.io/cspdk/cells_sin200/).

The fixture generator deliberately writes one GDS file per layer to isolate and test the numeric width/spacing checks independently. This isolation is a testing method, not a proposed combined-mask rule and not a statement that a real device must choose either 203/0 or 204/0. A later integrated component layout may require both layers together, subject to confirmation of the foundry's exact layer semantics and mask/polarity handling.

The process overview writes the retained waveguide expression as `wg_lf OR NOT wg_df`. The exact field and polarity interpretation for a particular submission still requires process-owner confirmation. Therefore, these fixture files are not used as a TRIFLECT production layer map.

## 2. Test geometry

Each fixture contains:
- one information-only floorplan rectangle on 99/0, exactly 11,470 × 15,450 µm;
- two parallel straight rectangles, each 21.000 µm long;
- only the selected test layer (203/0 for the LF isolation fixture, or 204/0 for the DF isolation fixture);
- a 1 nm database grid.

Nominal feature width and edge-to-edge separation are derived from the frozen register's conditional long-feature limits plus a 10 nm margin:

| Per-layer test fixture | Layer | Width | Gap | Source conditional width / gap threshold |
|---|---:|---:|---:|---:|
| LF isolated test | 203/0 | 360 nm | 260 nm | 350 nm / 250 nm |
| DF isolated test | 204/0 | 260 nm | 360 nm | 250 nm / 350 nm |

These are simple test bars. They do not represent an optical design, bend, coupler, MMI, heater, cladding opening or full photonic circuit.

## 3. Checks

`gds/generate_sin200_candidate_test_fixture.py` generates the two per-layer GDS files and a manifest. The test independently:
- reads the output using both gdstk and KLayout;
- checks that each fixture contains only the target test layer and the floorplan, with the expected floorplan dimensions;
- verifies grid alignment and source width/spacing thresholds;
- generates temporary negative fixtures for conditional and absolute width/spacing failures and confirms that the source-rule evaluator rejects them.

This is an independent check of simple rectangle geometry against published numeric values. It is not the proprietary CORNERSTONE DRC macro. The official pre-DRC macro has not been run, and a successful fixture check is not a foundry pass.

## 4. Deliberately omitted

- 100/0 labels: omitted pending the source discrepancy between the process overview's “not checked” description and the DRC macro's label width/space checks.
- 39/0 heaters and 41/0 pads: not needed for a passive waveguide geometry test.
- 22/0 cladding openings: not needed for this test.

The isolated fixtures do not establish that these layers must be absent from any future combined SiN200 component. A future integrated component test should use the official component semantics and the confirmed submission layer conventions.

## 5. Reproducible commands

```bash
python gds/generate_sin200_candidate_test_fixture.py --output-dir build/gds/sin200_candidate_test_only
python tests/verify_sin200_candidate_test_fixture.py --fixture-dir build/gds/sin200_candidate_test_only
```

CI stores the GDS files and manifest as a short-lived review artifact; binaries are not committed to the repository.

## 6. Release boundary

These per-layer fixtures do not confirm mask polarity, process-owner acceptance, optical loss, wavelength performance, 2–4 K material behaviour, layout connectivity, full DRC, yield or fabrication readiness. The TRIFLECT process-binding template remains blank. Process selection, physical mask generation and fabrication authorization remain false.

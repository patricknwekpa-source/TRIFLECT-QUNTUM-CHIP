# SiN200 minimal test-layout fixtures — 22 December 2026

**Status:** test-only source-rule geometry evaluation. These files are not a TRIFLECT mask, not a selected process stack, and not foundry DRC sign-off.

## 1. Why there are two separate GDS variants

The frozen CORNERSTONE source defines separate SiN Etch 1 light-field and dark-field input layers:
- LF: 203/0, described as a protected light-field waveguide definition.
- DF: 204/0, described as an etched dark-field waveguide definition.

The process overview writes the retained waveguide expression as `wg_lf OR NOT wg_df`. The correct field/polarity interpretation for a particular submission still needs process-owner confirmation. Consequently, this work creates two mutually exclusive test cases. No GDS file contains both 203/0 and 204/0 feature shapes, and neither is used as a TRIFLECT production layer map.

## 2. Test geometry

Each fixture contains:
- one information-only floorplan rectangle on 99/0, exactly 11,470 × 15,450 µm;
- two parallel straight rectangles, each 21.000 µm long;
- only its selected candidate waveguide layer (203/0 for LF, or 204/0 for DF);
- a 1 nm database grid.

Nominal feature width and edge-to-edge separation are derived from the frozen register's conditional long-feature limits plus a 10 nm margin:

| Test variant | Layer | Width | Gap | Source conditional width / gap threshold |
|---|---:|---:|---:|---:|
| LF | 203/0 | 360 nm | 260 nm | 350 nm / 250 nm |
| DF | 204/0 | 260 nm | 360 nm | 250 nm / 350 nm |

These are simple test bars. They do not represent an optical design, bend, coupler, MMI, heater, cladding opening or full photonic circuit.

## 3. Checks

`gds/generate_sin200_candidate_test_fixture.py` generates the two positive GDS files and a manifest. The test independently:
- reads the output using both gdstk and KLayout;
- checks exact process-layer separation and floorplan size;
- verifies grid alignment and source width/spacing thresholds;
- generates temporary negative fixtures for conditional and absolute width/spacing failures and confirms that the source-rule evaluator rejects them.

This is an independent check of simple rectangle geometry against published numeric values. It is not the proprietary CORNERSTONE DRC macro. The official pre-DRC macro has not been run, and a successful fixture check is not a foundry pass.

## 4. Deliberately omitted

- 100/0 labels: omitted pending the source discrepancy between the process overview's “not checked” description and the DRC macro's label width/space checks.
- 39/0 heaters and 41/0 pads: not needed for a passive waveguide geometry test.
- 22/0 cladding openings: not needed for this test.

## 5. Reproducible commands

```bash
python gds/generate_sin200_candidate_test_fixture.py --output-dir build/gds/sin200_candidate_test_only
python tests/verify_sin200_candidate_test_fixture.py --fixture-dir build/gds/sin200_candidate_test_only
```

CI stores the GDS files and manifest as a short-lived review artifact; binaries are not committed to the repository.

## 6. Release boundary

This test fixture does not confirm mask polarity, process-owner acceptance, optical loss, wavelength performance, 2–4 K material behaviour, layout connectivity, full DRC, yield or fabrication readiness. The TRIFLECT process-binding template remains blank. Process selection, physical mask generation and fabrication authorization remain false.

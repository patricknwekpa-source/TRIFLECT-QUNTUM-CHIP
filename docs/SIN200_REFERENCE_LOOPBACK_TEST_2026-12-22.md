SiN200 two-grating 638 nm reference loopback — 22 December 2026

Status: software integration fixture using two source-verified rectangular grating couplers and a straight SiN bridge. Not a TRIFLECT production mask, foundry test die, optical performance result or fabrication submission.

1. Component inputs

The two grating cells reuse the exact 638 nm reference component whose 203/0 NITRIDE and 204/0 NITRIDE_ETCH geometries were compared with the pinned upstream cspdk reference GDS in CI run #409. The left grating is rotated 180 degrees at the origin; the right grating remains at 0 degrees and is positioned 500 µm away. Their 360 nm input waveguide ports are joined by a straight 203/0 bridge with 1 nm overlap at each endpoint.

2. Geometry

| Parameter | Value |
|---|---:|
| Grating couplers | 2 |
| Reference wavelength | 638 nm |
| Bridge length between input-port centres | 500 µm |
| Bridge width | 360 nm |
| Bridge endpoint overlap | 1 nm per end |
| Conditional 203/0 long-feature width limit | 350 nm |
| Width margin | 10 nm |
| GDS layers | 203/0 and 204/0 |
| Database grid | 1 nm |

3. Connectivity checks

The regression reads the hierarchical GDS using gdstk and KLayout. It verifies two instances of one reference component, the bridge polygon, a single connected drawn NITRIDE region before subtracting trenches, 60 total 204/0 etch trenches and 61 remaining nitride regions after NITRIDE-minus-NITRIDE_ETCH. It also checks geometry bounds, polygon areas and the 1 nm grid.

4. Design-rule screen and caveats

The 360 nm bridge is longer than 20 µm and only 10 nm above the 350 nm conditional long-feature width threshold on 203/0. The grating input neck has the same margin. This is a small margin requiring process-owner review. The 204/0 trenches retain the already checked 266 nm width and 238 nm inter-trench gap; their 6.5 µm transverse span does not reach the 20 µm condition for the stricter 204/0 long-feature rule.

This is an independent source-numeric geometry and connectivity regression, not CORNERSTONE's proprietary pre-DRC and not a full foundry DRC. No labels, heaters, pads, cladding openings, bends, crossings or hybrid-integration layers are included.

5. Reproducible commands

    python gds/generate_sin200_reference_loopback_test.py --output-dir build/gds/sin200_loopback_component_test_only
    python tests/verify_sin200_reference_loopback_test.py

CI uploads the GDS and manifest as a test-only artifact. The upstream reference binary is not copied into this repository.

6. Release boundary

This is a 638 nm reference layout, not a validated 619 nm device. It does not establish optical insertion loss, bandwidth, cryogenic behavior, actual process-film properties, yield, hybrid diamond/AlN integration, field polarity, process-owner acceptance, foundry sign-off or fabrication readiness. Process selection, production mask generation and fabrication authorization remain false.


## 7. CI validation

Run #412 completed successfully on 22 December 2026 at head d10bf2513ab2d6418868b64ca1bf5efe0c34d880. All six workflow jobs passed, including the full-vector higher-order MPB survey. The conceptual-GDS job completed the loopback geometry regression and uploaded the test-only artifact triflect-sin200-two-grating-loopback-test-only. This records a software geometry/connectivity regression pass only; process selection, proprietary foundry DRC, optical qualification and fabrication authorization remain false.

SiN200 combined-layer 638 nm reference component — 22 December 2026

Status: reconstructed software test fixture from the published CORNERSTONE/cspdk rectangular grating-coupler reference. Not a TRIFLECT production device, process binding, or foundry DRC sign-off.

1. Reference source

The public SiN200 component documentation defines the rectangular visible grating-coupler family. Its xs_n638 example specifies a 0.504 µm period, 30 trenches, a 0.528 fill factor in the rendered example, 200 µm taper, 5.5 µm slab, 6.5 µm etched span, 3.538 µm first-trench offset, 10 µm tail, 638 nm wavelength and 18° fibre angle.

The upstream open gdsfactory/cspdk source snapshot at commit 551db9b7802e3a2302d80ddda9d5ef1524f6119c stores the more precise technology-table fill factor 0.5278 for xs_n638. This reconstruction uses 0.5278 and records the rounded documentation example separately. The same source defines the input cross-section as 360 nm wide with a 40 µm default bend radius.

References:
- https://gdsfactory.github.io/cspdk/cells_sin200/
- https://github.com/gdsfactory/cspdk/blob/551db9b7802e3a2302d80ddda9d5ef1524f6119c/cspdk/sin200/cells.py
- https://github.com/gdsfactory/cspdk/blob/551db9b7802e3a2302d80ddda9d5ef1524f6119c/cspdk/sin200/tech.py
- https://github.com/gdsfactory/cspdk/blob/551db9b7802e3a2302d80ddda9d5ef1524f6119c/cspdk/_cells.py

2. Combined-layer geometry

The generated GDS contains one component cell with both layer families:
- 203/0 NITRIDE: one continuous taper-plus-slab core polygon, starting at 360 nm width and expanding to 5.5 µm.
- 204/0 NITRIDE_ETCH: 30 distinct rectangular trenches, each 6.5 µm across the slab and overhanging the slab by 0.5 µm on each side.

The public PDK layer stack defines the remaining nitride as NITRIDE minus NITRIDE_ETCH. This is why both drawn layer families coexist in the same component. They are not mutually exclusive layer choices.

Geometry summary:
| Geometry quantity | Reconstructed value |
|---|---:|
| Wavelength reference | 638 nm |
| Input core width | 0.360 µm |
| Taper length | 200.000 µm |
| Slab width | 5.500 µm |
| Trenches | 30 |
| Pitch | 0.504 µm |
| Source fill factor | 0.5278 |
| Snapped trench width | 0.266 µm |
| Snapped inter-trench ridge/gap | 0.238 µm |
| Trench span | 6.500 µm |
| Overhang per side | 0.500 µm |
| First trench start | x = 203.538 µm |
| Last trench end | x = 218.420 µm |
| Slab end | x = 228.420 µm |
| Fibre-port centre (reference coordinate) | x = 210.979 µm |

All geometry is snapped to the published 1 nm grid. The GDS contains only layers 203/0 and 204/0; there is no floorplan, label, heater, contact-pad or cladding-opening geometry in this component fixture.

3. Checks and numeric-rule screen

The regression test reads the GDS with both gdstk and KLayout. It checks the single core polygon, all 30 trenches, pitch, trench width, inter-trench gap, trench span, overhang, overall bounds and grid. KLayout also evaluates the Boolean layer-stack expression by subtracting the 204/0 trench shapes from 203/0: this yields 31 remaining nitride regions.

The independent rule arithmetic records:
- 203/0 narrowest taper neck: 0.360 µm, 0.010 µm above the 0.350 µm conditional long-feature width threshold. This is a small margin and merits explicit process review.
- 204/0 trench width: 0.266 µm, above the 0.200 µm absolute minimum.
- 204/0 gap: 0.238 µm, above the 0.200 µm absolute minimum.
- The trench transverse span is 6.5 µm, below the 20 µm condition for the stricter long-feature 204/0 limits.

This is a mathematical screen against published numeric rules plus a Boolean geometry check. It does not execute CORNERSTONE's proprietary pre-DRC macro. The foundry script identifies itself as pre-DRC; full DRC and foundry review remain outstanding.

4. Reproducible commands

    python gds/generate_sin200_combined_layer_component.py --output-dir build/gds/sin200_combined_layer_component_test_only
    python tests/verify_sin200_combined_layer_component.py

CI uploads the GDS and manifest as a 30-day test artifact. No binary layout is committed to the source repository.

5. What this does not establish

This is a 638 nm reference component reconstructed from the public cspdk source recipe. It does not establish performance at the project's 619 nm target, measured loss, cryogenic behaviour at 2–4 K, actual process-film properties, device connectivity, full DRC, mask polarity for a submission, yield, hybrid diamond/AlN integration, process-owner acceptance or fabrication readiness.

The production process-binding template remains blank. Process selection, physical mask generation and fabrication authorization remain false.


## 6. Pinned upstream reference-GDS comparison

A separate CI check now retrieves the reference file `tests/fixtures/foundry/sin200/SiN200nm_638nm_TE_STRIP_Grating_Coupler.gds` from `gdsfactory/cspdk` commit `551db9b7802e3a2302d80ddda9d5ef1524f6119c`. The frozen Git blob SHA-1 is `280572b586361727599abe4fd1813807da8a7e0d` (2,126 bytes). The source repository root licence at the same commit is MIT; the comparison uses the reference file temporarily and does not copy the upstream binary into this repository.

The comparison checks exact KLayout merged-region equality separately for 203/0 and 204/0, in the original coordinate system and without translation, rotation, scaling or a geometric tolerance. It writes `TRIFLECT_SIN200_REFERENCE_GDS_LAYER_COMPARISON.json` into the CI artifact directory. Both layers must have zero symmetric-difference area for the comparison to pass. A passing comparison would establish geometry reproduction of this published 638 nm component only; it would not establish process-owner acceptance, optical performance at 619 nm, execution of proprietary CORNERSTONE pre-DRC, foundry sign-off or fabrication readiness.


## 7. Exact reference-GDS comparison result

CI run #409 (head `b7bfa3becaaee2593e3dc1703a85520988d77a0b`) verified the pinned upstream file and found an exact in-place layer-geometry match. The generated GDS SHA-256 is `f9245944d364cfb6d5a74c24369fd270b5f66301ac6f9bd8f20ca030afc9685a`; the upstream fixture Git blob SHA-1 is `280572b586361727599abe4fd1813807da8a7e0d` and its SHA-256 is `f2a2f91b0f36d69f7fd29b19802d9f6165774374763aa433b8cc6acc8be688d5`.

| Layer | Reference regions | Generated regions | Symmetric-difference regions | Symmetric-difference area |
|---|---:|---:|---:|---:|
| 203/0 | 1 | 1 | 0 | 0.0 µm² |
| 204/0 | 30 | 30 | 0 | 0.0 µm² |

The comparison used original coordinates without translation, rotation, scaling or geometric tolerance. This verifies reproduction of the published 638 nm component only.

## 8. Two-grating loopback integration fixture

A software test connects two exact-reference 638 nm grating cells through a 500 µm straight 203/0 bridge with 360 nm width. The bridge overlaps each verified input neck by 1 nm to ensure continuity. The regression checks hierarchical GDS, one connected 203/0 core region before etch, 60 total 204/0 trenches and 61 remaining nitride regions after the source-defined subtraction. The bridge is 10 nm above the 350 nm conditional width threshold. See `docs/SIN200_REFERENCE_LOOPBACK_TEST_2026-12-22.md`.

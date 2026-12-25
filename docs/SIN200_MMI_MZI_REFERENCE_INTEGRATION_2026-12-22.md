# SiN200 638 nm 2×2 MMI and Mach–Zehnder reference integration test — 22 December 2026

**Status:** Source-pinned software regression passed in CI run #416 on 22 December 2026. The full six-job workflow completed successfully; test-only artifact uploaded. Not a production design or fabrication input. This is not a new TRIFLECT production layout, a foundry DRC result, optical-performance data or a fabrication submission.

## Scope

The test checks a public upstream SiN200 reference 2×2 multimode-interference (MMI) component and an upstream Mach–Zehnder interferometer (MZI) regression layout at 638 nm. The MZI source is a 1×2 splitter connected through upper and lower routed arms to a 2×2 combiner. This preserves the published source topology rather than inventing a replacement MZI geometry.

## Pinned source inputs

Repository: gdsfactory/cspdk  
Commit: 551db9b7802e3a2302d80ddda9d5ef1524f6119c  
Root repository licence: MIT.

| Input | Upstream path | Git blob SHA-1 |
|---|---|---|
| 2×2 MMI reference GDS | tests/gds_ref_sin200/mmi2x2_n638.gds | 742230760ca7f651dd4f545af0e1dbeda6938d5e |
| MZI reference GDS | tests/gds_ref_sin200/mzi_n638.gds | 1a2e4877faf173efac633cda65c6d8224fabc3013e |
| 2×2 MMI settings | tests/test_sin200/test_settings_mmi2x2_n638_.yml | cedb2e369dcc5f56469b91ea2d15c0cb938af16d |
| MZI settings | tests/test_sin200/test_settings_mzi_n638_.yml | c83dbc7d4b2ecae2b67ce78ee06b9900e435c447 |
| MZI netlist | tests/test_sin200/test_netlists_mzi_n638_.yml | ad92f1e4ea65a61e1b6c366c6c34fc265e64a853 |
| SiN200 component recipe | cspdk/sin200/cells.py | d635d2e026dadca1e8bda5fb385ed12e25241bab |

All references are downloaded temporarily from `raw.githubusercontent.com` using URLs pinned to the exact upstream commit. The verifier checks both the Git blob SHA-1 and exact byte size for every file; negative tests reject unpinned URLs, missing sizes and the rate-limited GitHub REST blob transport. The GDS binaries are not committed to TRIFLECT.

## Source-derived MMI checks

The 2×2 MMI uses the xs_n638 cross-section, 360 nm ports, a 73.2 µm MMI body, 3.5 µm body width, 40 µm tapers, 1.4 µm taper width and 0.35 µm MMI gap. Its four optical port centres are checked against the pinned upstream settings file.

The MZI settings and netlist are checked against the same unit-level MMI settings. The MZI reference netlist must contain a 1×2 splitter, a 2×2 combiner, eight Euler bends, six straight segments and the expected arm-to-combiner connectivity. Its documented differential arm length is 10 µm.

## Geometry and regression method

The new verifier checks file byte sizes where specified, Git blob SHA-1 values, SHA-256 report digests, the source recipe, YAML settings/netlist structure, KLayout GDS readability, one top cell per fixture, the 1 nm database unit and nonempty 203/0 NITRIDE geometry.

This is a source-reference consistency and connectivity regression. It does not independently measure MMI balance, insertion loss, extinction ratio, bandwidth, phase response, scattering loss, cryogenic behavior or performance at 619 nm.

## Release boundary

Process selection and production PDK binding remain false. Mask polarity is unconfirmed. CORNERSTONE's proprietary pre-DRC/full DRC has not been executed on this test. Foundry sign-off, optical qualification, cryogenic qualification, physical-mask generation and fabrication authorization remain false. The reference GDS files are test fixtures only.

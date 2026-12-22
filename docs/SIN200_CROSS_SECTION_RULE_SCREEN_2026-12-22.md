# SiN200 cross-section and design-rule source screen — 22 December 2026

**Status:** source-data screen only. This is not a KLayout DRC report and not foundry approval.

## Reference profiles

| Profile | Reference wavelength | Published width | Published minimum bend radius | Core layer |
|---|---:|---:|---:|---|
| strip_520nm | 520 nm | 270 nm | 30 µm | 203/0 |
| strip_638nm | 638 nm | 360 nm | 40 µm | 203/0 |
| strip_780nm | 780 nm | 500 nm | 60 µm | 203/0 |

The source DRC has a 200 nm absolute minimum width for layer 203/0. It also has a conditional 350 nm width check using polygon area/perimeter context at a 20 µm feature scale. Width alone cannot determine whether that conditional check applies.

For the 638 nm reference profile, the nominal 360 nm width is 160 nm above the absolute 200 nm minimum and only 10 nm above the 350 nm conditional width threshold. This is a narrow nominal margin, not a fabrication-tolerance result. Exact geometry and the authorised DRC version are required for evaluation.

For the 520 nm profile, the 270 nm width is above the absolute threshold but below 350 nm. The tool reports the conditional check as shape-context dependent instead of declaring the foundry's own profile invalid from width alone.

## 619 nm relationship

The candidate register records a 618–658 nm sweep for the 638 nm guide/bend/taper model family. The 619 nm target is inside that sweep but only 1 nm above its lower boundary. The frozen source contains no separately named 619 nm cross-section. The screen does not invent one.

## Automated source screen

`tools/sin200_candidate_design_rule_screen.py` emits profile widths, bend radii, margins to source thresholds, a conditional-rule caveat, the 619 nm model-sweep position, and explicit `NOT_RUN` statuses for KLayout pre-DRC and foundry full DRC.

## Not evaluated

No TRIFLECT routing layout has been mapped to SiN200 layers. Minimum gap, enclosure, density, overlay, labels, floorplan conformance, ports, optical connectivity and actual design-rule violations remain unassessed. The upstream macro is pre-DRC; full foundry DRC remains a separate review.

**Release status:** the process-binding template remains blank; mask generation and fabrication authorization remain false.

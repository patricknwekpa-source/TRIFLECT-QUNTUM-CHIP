# Physical integration review

The five material template entries are unknown and the metadata template contains no samples at this revision. The inventory only reads these two templates. No cryogenic material constants were inferred. The thermal_slope helper fits optical shift in MHz against temperature in K with independent known shift errors. It requires an identified sample and three distinct temperatures within 2–4 K. Its uncertainty excludes thermometer error, drift and correlation. Validate provenance, optical calibration and model residuals separately before use. Only synthetic fixtures were tested.

## Interface and window clearance

The 188 nm cavity and 201 nm transfer references differ by 13 nm. A shared film would require a reviewed transition or revised geometry. The assumed zero gap requires interface metrology. The AlN mechanical interface and reflector placement also need process review.

The screen protects only the 21 µm overlap and 1 µm guide width. It assumes ±100 nm independent placement offsets and up to 50 nm inward edge bias. Among 16 rectangles and 18 cases each, the smallest area retaining an exploratory 2 µm clearance on every edge was 26 × 6 µm (2.35 µm worst clearance). The 25 × 8 µm nominal window retains 1.85 µm. The candidate sacrifices transverse margin. Access coverage, coupling, anchors, etch rules and foundry approval remain separate checks. No mask was changed.

## Ideal error detection

For the [emission protocol](NODE_PAIR.md), the logical population occupies indices 0,1,4,5. Leakage counts residual excitation outside that space at 12 lifetimes. Even parity includes logical indices 0 and 5. A hypothetical nondestructive odd-parity projection retains indices 1 and 4 and their coherence. It cannot detect phase errors within this subspace.

At excitation 0.02 the reference gives 97.3825% conditional Bell fidelity at 2.9194% one-click probability. Ideal parity filtering gives 99.6354% at 2.8534% joint acceptance. Leakage among clicks is about 1.26e-7. Most rejected weight is even parity. No physical parity detector, latency or readout errors are modeled. This does not establish controlled-Z performance.

Run python simulations/stack_review.py followed by python tests/verify_stack_review.py. [Review data](../results/stack_review/summary.json).

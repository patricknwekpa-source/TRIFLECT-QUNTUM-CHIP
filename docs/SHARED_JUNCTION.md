# Shared diamond output and transfer junction

The 50 nm cavity tip and 260 nm transfer input belong to separate reference geometries. Their 210 nm difference would arise only if the complete tapers were concatenated. This candidate replaces the cavity output from its taper start with one transition into the transfer section. It preserves the upstream hole positions. The original references and masks remain unchanged.

## Common centerline

Take x = 0 at the overlap entrance, equivalent to beam x = 1.308405 µm or transfer x = −10.5 µm. Both guides are centered at y = 0. Use a 193 nm diamond film throughout, above 100 nm SiN in the overlap with an ideal zero gap.

| x (µm) | Diamond width (nm) | SiN width (nm) |
|---|---:|---:|
| −2 | 261.25 | absent |
| 0 | 260 | 10 |
| 4 | 260 | 1000 |
| 12 | 260 | 1000 |
| 21 | 50 | 1000 |

The 2 µm input access blends the 1.25 nm width difference. The 9 µm terminal taper uses cubic interpolation 3u² − 2u³ so both endpoint slopes vanish. This changes the linear reference profile and raises peak full-width slope from 23.33 to 35 nm/µm. The SiN tip begins abruptly at 10 nm. Its reference width ramp remains linear. Neither tip has process qualification.

The diamond endpoint moves 14 µm farther from the anchor. Recalculate support clearance, release, mechanical modes, actuator loading and alignment before accepting this extension. The 25 µm window leaves 2 µm at each overlap end before placement error. The earlier 26 × 6 µm clearance candidate would require separate transverse and access review.

## Verification boundary

Run python simulations/shared_junction.py then python tests/verify_shared_junction.py. The [profile](../results/shared_junction/profile.csv) uses 10 nm longitudinal sampling for inspection. The [summary](../results/shared_junction/summary.json) leaves transmission unset. Neither file is a lithography grid or mask.

Geometry checks cover width continuity, monotonicity, common coordinates, endpoints and slope. The slab analysis cannot resolve the hole pattern or coupling. Full-vector comparisons require approved geometry, sample-linked cryogenic material and interface data, mesh and boundary convergence, then cavity resonance, Q, reflection and port transfer checks. Existing synthetic fidelity studies use assumed optical parameters and cannot validate this layout. No fabrication release or performance claim follows.

# Support placement and directional transfer review

**Decision.** Compare a localized support against a continuous interface in an independent model and a future test coupon. Retain the current masks. The numerical search and optical projection do not authorize a physical design.

## Where should the contact be?

Use the common [junction axis](SHARED_JUNCTION.md), with x = 0 at overlap entry. The [search](../simulations/support_search.py) redistributes a fixed total spring stiffness across one footprint. Rotation degrees of freedom are condensed by solving the clamped beam flexibility matrix. The active nodal spring reaction is proportional to displacement and the supported fraction of that node's tributary interval. Defect displacement is normalized to the free 193 nm reference under identical load.

We ranked 61 intervals of length 1, 3, 6 or 9 µm at integer starts, retaining at least 1 µm on either side before perturbation. Each interval faces 27 combinations of stiffness (1, 10, 100 times free tip stiffness), film bias (−2, 0, +2 nm) and placement error (−0.25, 0, +0.25 µm). Minimize the worst absolute difference from unit motion gain. Ties favor the longer contact, then the earlier start. This is a bounded grid search, not a continuous optimum.

Both 160 and 320 elements select **x = 1–2 µm**. The worst gain error is about 1.006. In other words even the best candidate can lose essentially all the requested motion. The winning interval sits on the minimum width and earliest start boundaries, making the result sensitive to the search limits. Narrowing a contact can change stiffness, local stress and adhesion. Holding total stiffness fixed isolates position effects but cannot predict those changes.

### Separate evaluation with the original pulse calibration

The nominal, settled 2 ns pulse uses the same phase correction and drive as the [contact study](TRIFLECT_CONTACT_STUDY.md). No tuning error is added. Compare both geometries at stiffness 1, 3, 30 and 100 with 183, 193 and 203 nm films. Some points overlap selection conditions. This is a stress comparison, not an independent statistical estimate of yield.

| Stiffness | Full 21 µm virtual CZ | Localized 1 µm virtual CZ | Localized mean accepted reflection |
|---|---:|---:|---:|
| 1× | 95.08% | 99.39% | 96.73% |
| 3× | 79.41% | 98.42% | 96.53% |
| 30× | 41.48% | 67.49% | 95.28% |
| 100× | 38.94% | 41.44% | 95.00% |

Table values use the 193 nm film. Across all 12 cases the short contact reached the 99% success-weighted CZ target three times and full contact zero times, after subtracting time-refinement differences. The maximum 160-to-320 element gain change was below 0.00031. An independent flexibility-integral calculation checks both intervals. See [rankings and pulse results](../results/compatibility/support.json).

## Which optical mode received the power?

The [field solver](../simulations/junction_fdtd.cpp) now optionally records complex tangential fields and relative permittivity on both planes. We extended the Fourier window to 145 µm of vacuum propagation and compare with the first 80%. The [projection](../simulations/port_projection.py) solves a transverse eigenproblem on the same finite-difference grid at each port. For E = (Ey, Ez), G = (Hz, −Hy), transverse forward gradient D and transverse curl C, eliminate the longitudinal components. With normalized light speed, write

- ωd = 2 sin(ω Δt / 2) / Δt
- A = ωd I − D ε⁻¹ Dᵀ / ωd
- B = ωd ε − Cᵀ C / ωd
- AB e = βd² e, with g = B e / βd

We use the highest-index candidate near the dielectric upper bound and require the numerical propagation index to exceed the cladding index. The mode problem omits the lossy sponge and freezes the outer cells. Multiply g by the cosine of the longitudinal half-grid phase to match the interpolated H monitor. Normalize to eᵀg = 1 and project forward and backward amplitudes as (Eᵀg ± Gᵀe)/2. Divide the output forward power and input backward power by the input forward power to obtain the diagnostics T and R. A small eigensystem residual tests the discrete algebra only.

| Case | Forward fundamental ratio T | Backward ratio R |
|---|---:|---:|
| Straight control, 50.00 nm | 0.999974 | 0.000000 |
| Nominal, 50.00 nm | 0.658289 | 0.000185 |
| Nominal, 40.00 nm | 0.699918 | 0.001027 |
| Wide, 40.00 nm | 0.721956 | 0.001071 |
| Nominal, 33.33 nm | 0.688224 | 0.000772 |

The straight diamond control tests a uniform input guide. At 40 nm, changing the half-domain from 1 to 1.2 µm shifts T by 2.20 percentage points. The two grid steps changed T by 4.16 and 1.17 percentage points. The exploratory half-percentage-point consistency test fails. **Guided transmission remains unverified.** Raw plane power includes higher modes, radiation and backward flux. Unassigned power cannot be labeled absorption. [Numerical records](../results/compatibility/ports.json) include both ports, time-window changes and residuals.

The two studies share a nominal junction, but the optical runs do not include a fabricated support, strain-dependent indices, piezoelectric stack or modified gap outside a patch. No joint optical benefit is claimed. The source is a Gaussian sheet, not a pure input mode. A discontinuous 10 nm tip is unresolved on every grid. Before relying on transfer efficiency, resolve that feature, isolate the launched mode, compare a matched absorbing boundary and larger domains, check higher modes and energy closure, and use reviewed cryogenic material inputs. Do not feed these ratios into the virtual gate model.

## Independent laboratory handoff

- Obtain a sample ID, matched process and support metrology, signed custody record, calibration uncertainties and raw exports for the [existing intake](../data/physical_characterization/intake_v0_1.json). Record the actual bond footprint and gap over the full overlap.
- At the intended 2–4 K range, compare full and localized contact with a reference guide. Record actual temperatures, polarization, calibrated port powers, displacement, hysteresis, resonance and spin-resolved complex reflection on each identified sample. Repeat across thermal cycles with drive-off controls.
- Before fidelity testing, freeze the logical basis, coherent control mechanism, preparation and readout calibration, accepted outcomes, loss and leakage handling, correction map and statistical interval method. Report event counts, conditional process metrics and success separately. A classical tuning measurement cannot validate a coherent logical gate.
- Request an independent analysis of original data and a separate process-owner review of material compatibility, release, stress, mask rules and DRC/LVS. Keep approval absent until each responsible party provides evidence. Follow the [handoff gate](SINGLE_NODE_MEASUREMENT_HANDOFF_V0_1.md).

## Replay from the repository root

Use the [numerical environment](TWIN_REPRODUCTION.md) with the full repository checkout. No network or lab data are needed once dependencies are installed.

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
mkdir -p build
python simulations/support_search.py > build/support.json
python simulations/port_runs.py build/planes
python simulations/port_projection.py build/planes > build/ports.json
python tests/verify_compatibility.py --replay --control
```

The first three commands after directory creation generate independent results. Compare them with the saved JSON, allowing for floating-point differences. The final test replays the mechanical selection, the pulse comparison and the straight control, checks analytical mode superpositions, and verifies the recorded diagnostic flags. It does not rerun every optical grid.

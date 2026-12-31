# Engineering decision on the extended junction

Retain the 193 nm film and shared taper as a candidate. Hold the mask and physical performance claims. [Computed results](../results/extension_review/summary.json) and [junction dimensions](SHARED_JUNCTION.md).

## Mechanical sensitivity

A clamped-free, unperforated beam surrogate compares the 16.61681 µm reference with the 30.61681 µm candidate. The reference uses 188 nm thickness and its linear taper. The candidate uses 193 nm and the revised width profile. Consequently these ratios include shape and thickness changes as well as length. Common Young's modulus and density cancel. Cubic Euler–Bernoulli elements use midpoint width, consistent mass and out-of-plane bending. The uniform beam check uses the analytical first mode and tip compliance.

At 160 elements the frequency ratio is 0.26450 and static tip compliance ratio is 5.55178. Both change by less than 0.01% from 80 elements. This is a free-span sensitivity scenario. Direct contact intended for optical transfer could support the beam and restrict motion. Holes, adhesion, film stress, anchor geometry, actuator loading and cryogenic properties remain unresolved. Do not rescale the prior 10 MHz control assumption into a device prediction. Measure the actual contact footprint and mechanical response before selecting a controller.

## Optical sections

Six local sections use a scalar transverse Helmholtz eigenproblem at 619 nm with area-weighted dielectric cells, a centered five-point stencil and zero exterior field. The access section is suspended in air. Inside the overlap the nitride rests on silica, air surrounds its sides and the diamond touches the guide. Room-temperature index proxies are inherited from the nominal reference. The largest eigenvalue gives the local fundamental effective index. The diamond fraction is the fraction of the squared scalar field norm inside the diamond.

The index ranges from 2.026 in the wide overlap to 1.539 at the exit. Diamond fraction drops from about 80% to 5% over the final taper. This compares independently solved modes. No launched power was propagated. Radiation, reflection, polarization, mode conversion and output power remain unknown. A 20 to 10 nm mesh change shifts index by up to 0.00213. Increasing padding from 600 to 800 nm at 10 nm mesh shifts it by up to 0.000163. These are numerical comparisons only. The 10 nm tip needs finer meshes in any physical study.

## Evidence still required

Obtain sample-linked cryogenic indices, thicknesses, gap, stress and anchor/contact data. Use the reviewed stack for coupled mechanical and full-vector 3-D propagation with port calibration and mesh, boundary and domain sweeps. Compare against measured displacement, complex reflection, transfer and a detector-conditioned process on the same sample. Foundry checks and independent review remain outstanding.

Run OPENBLAS_NUM_THREADS=1 python simulations/extension_review.py and python tests/verify_extension_review.py.

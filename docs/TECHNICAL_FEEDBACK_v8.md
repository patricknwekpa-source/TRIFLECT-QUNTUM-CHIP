# TRIFLECT v8 technical feedback — first sensitivity campaign

**Run date:** 19 December 2026  
**Input provenance:** v6/v7 starting geometry and constant refractive-index assumptions. No project-device measurements.  
**Purpose:** record what the latest screening runs do and do not establish.

## 1. DBR angular and polarisation response

At normal incidence, the planar TMM baseline gives 99.9702% reflectance at 619 nm for the assumed 12-pair SiO2/Ta2O5 stack. With incidence measured inside the assumed diamond incident medium, the same fixed-wavelength model gives:

| Internal angle | TE reflectance | TM reflectance |
|---:|---:|---:|
| 0 deg | 99.9702% | 99.9702% |
| 5 deg | 99.9737% | 99.9651% |
| 10 deg | 99.9787% | 99.9300% |
| 15 deg | 99.9744% | 99.3901% |
| 20 deg | 99.8682% | 24.3374% |
| 25 deg | 61.5058% | 8.0591% |
| 30 deg | 54.8997% | 0.1680% |

**Feedback:** the 619 nm fixed-wavelength response is strongly angle/polarisation dependent in this idealised model. This is a meaningful warning if the intended DBR is not close to normal incidence. It is not a final coating prediction: constant real refractive indices, no absorption, no dispersion, no roughness and an ideal planar stack are assumed. The next step is a wavelength-angle-polarisation map using the actual complex material data and physical layer sequence.

## 2. Independent layer-thickness Monte Carlo

2,000 trials were run for each analyst-selected per-layer Gaussian standard deviation:

| Assumed independent sigma | Mean R at 619 nm | 5th percentile | 95th percentile |
|---:|---:|---:|---:|
| 0.5 nm | 99.97013% | 99.97008% | 99.97016% |
| 1.0 nm | 99.96996% | 99.96974% | 99.97009% |
| 2.0 nm | 99.96928% | 99.96843% | 99.96980% |

**Feedback:** within this ideal model, reflectance remains high under these particular independent-error scenarios. These are not manufacturing tolerances or evidence that the real coating process can achieve those errors. The next run must use the coating supplier's measured layer-thickness statistics, correlations, refractive-index uncertainty and actual substrate.

## 3. SiN scalar 2-D waveguide screen

For a 120 nm high, 300 nm wide rectangular Si3N4 core in SiO2 at 619 nm with assumed constant indices, the scalar 2-D transverse Helmholtz estimate gives:

| Grid spacing | Fundamental effective index |
|---:|---:|
| 30 nm | 1.60156 |
| 20 nm | 1.59835 |
| 15 nm | 1.59723 |
| 10 nm | 1.59643 |

At 300 nm width, the scalar model finds one bound mode. In the width sweep, it finds one bound mode up to 420 nm and two at 460 and 500 nm.

**Feedback:** the 300 nm starting point appears single-bound-mode in this scalar screening model. The estimate changes with mesh resolution, and the simplified model omits vector polarisation, anisotropy, sidewall angle, dispersion, material absorption, substrate asymmetry, bends and fabrication roughness. Do not freeze the width or claim single-mode operation until a full-vector solver confirms it.

## 4. External research changes the novelty discussion

Recent papers report coherent SnV cavity coupling and remote two-photon interference on other platforms. This means TRIFLECT should not claim that SnV cavities or remote SnV interference are new by themselves. The research gap should focus on the particular proposed co-integration of diamond spin nodes, visible SiN routing and AlN electromechanical control, and on whether that combination produces a measurable system-level improvement.

See [RECENT_LITERATURE_FEEDBACK.md](RECENT_LITERATURE_FEEDBACK.md).

## 5. Immediate next actions

1. Provide the actual physical stack drawing and clarify whether the three "layers" are vertical physical layers or functional subsystems.
2. Fill `config/material_properties_template.csv` using traceable sources or measured data.
3. Fill `config/geometry_parameters_template.csv` from the current drawing/CAD.
4. Run a full-vector mode solver on the actual SiN cross-section.
5. Freeze the exact SnV transition and full nanobeam geometry before starting a 3-D cavity solve.
6. Specify the two-node spin-photon protocol before reporting any heralding fidelity or entanglement rate.

All v8 runs are first-order software models. They are not a physical prototype, a fabrication-ready design or an experimentally validated quantum network.
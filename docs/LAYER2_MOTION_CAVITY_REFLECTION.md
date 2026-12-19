# Layer 2 motion to Layer 1 spin-dependent cavity reflection

## Purpose

This module makes the architecture's structural-control idea concrete at the Layer 1 optical-interface level. It maps a selected Layer 2 structural/motional coordinate through a calibrated interlayer transfer, converts the mapped Layer 1 deformation into a cavity-detuning shift, and calculates the complex spin-branch reflection amplitudes using the repository's existing single-sided SnV-cavity input-output model.

The control path implemented is:

**Layer 2 motion -> calibrated interlayer transfer -> Layer 1 deformation -> Layer 1 cavity-resonance shift -> spin-dependent reflected optical amplitudes.**

## Model

Layer 2 positions are q2[j]. The reviewed interlayer calibration maps them to Layer 1 deformation:

    q1[j] = gain_21 * q2[j] + offset_1

A device-specific mechanical/optomechanical sensitivity then maps Layer 1 deformation into a cavity detuning:

    Delta_c[j] = Delta_c_ref + S_cq * (q1[j] - q1_ref)

where S_cq is the cavity-detuning sensitivity in rad/s/nm. For each control slot and each spin branch, the existing cavity-QED model evaluates:

    r(Delta_c, Delta_a) = 1 - kappa_ex /
      [kappa/2 - i*Delta_c + g^2/(gamma_perp - i*Delta_a)]

The model reports the complex reflection amplitude, reflected probability and phase for each branch, plus the spin-conditioned amplitude and relative-phase contrast. It also emits the corresponding 2x2 single-spin diagonal reflection operator.

## Required physical inputs

The default [input template](../config/layer2_motion_cavity_reflection_template.json) is intentionally incomplete and blocked. A reviewed copy needs:

- the Layer 2 generalized structural/motional coordinate sequence;
- a calibrated transfer from that coordinate to the Layer 1 deformation coordinate, and a description of the mediating path;
- a reference cavity detuning and the measured or independently modelled cavity-detuning sensitivity to Layer 1 deformation;
- sample-specific external/internal cavity decay, SnV-cavity coupling, emitter decay and pure-dephasing rates;
- reviewed spin-selective transition flags and source documentation for the actual SnV operating transition;
- wavelength, cryogenic temperature, sample identity, uncertainty, calibration provenance and review.

The detuning sensitivity must come from the actual device geometry and operating point, for example a mechanical/optomechanical calculation checked against measurement. It must not be guessed from nominal geometry.

## What this result is and is not

This is a quasi-static reduced-order chain. It does not solve the mechanical dynamics, hysteresis, nonlinear mode coupling, full-vector deformed cavity fields, multi-level SnV structure, strong/pulsed excitation, spectral diffusion or detector quantum trajectories.

The output is a **single-spin Layer 1 cavity-reflection response (2x2)**. It is not yet a two-qubit logical-gate process. To obtain the four-dimensional logical-spin Kraus operators, the project must also specify the two-node optical routing, how the photon interacts with both spin nodes, the accepted output/detection branches and the feed-forward corrections. The resulting outcome-resolved operators can then be characterized by the layer-coupled and heralded gate-fidelity tools.

A high reflection probability or a large spin-branch contrast is not itself gate fidelity. The gate is determined by the full two-spin conditional process.

## Run

The blank template should remain blocked:

```bash
python simulations/layer2_motion_cavity_reflection.py --expect-blocked
python tests/verify_layer2_motion_cavity_reflection.py
```

After physical inputs are reviewed, run a separate configuration copy:

```bash
python simulations/layer2_motion_cavity_reflection.py --config config/layer2_motion_cavity_reflection_reviewed.json
```

Synthetic tests check mapping, the cavity-detuning shift, spin-branch reflection and fail-closed validation. They do not constitute TRIFLECT device data.

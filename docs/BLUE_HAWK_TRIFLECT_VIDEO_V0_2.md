# BLUE HAWK — TRIFLECT narrated materials and pulse-model demonstration v0.2

[Watch the 76-second HD film](../media/blue_hawk_triflect_investor_demo.mp4) · [Narration captions](../media/narration_v0_2.srt)

Purpose: communicate the research hypothesis, nominal materials and quantitative simulation milestone to research collaborators and prospective investors. The footage is original computer-generated design-intent illustration combined with the actual synthetic time-domain numerical result. It is not a laboratory recording, SEM, as-built CAD, FDTD field animation, qualified mechanical drawing or manufactured chip. Material colors are illustrative, geometry and interface spacing are exaggerated, and the support/actuator and optical transfer modules are shown separately. Their actual integrated layout is not validated.

## Physical references and functions shown

All displayed dimensions are linked to the repository's [nominal integration reference v0.2](NOMINAL_INTEGRATION_DESIGN_V0_2.md) and [machine-readable inputs](../design/nominal_integration_design_v0_2.json). These source devices, engineering choices and idealizations are not measurements on TRIFLECT.

| Component | Reference dimensions | Proposed function and status |
|---|---|---|
| Layer 1 diamond SnV cavity | 188 nm membrane reference; 261.25 nm beam width; 195.7 nm hole pitch; 9 µm output taper | SnV-dependent cavity reflection. Nominal scaled reference and candidate emitter position. |
| Layer 2 AlN cantilever | 30 × 5 µm footprint; 500 nm AlN; 10 nm Ti / 100 nm Au electrodes | Proposed strain control. Layout dimensions are engineering assumptions; coherent logical motion and actual actuator response not established. |
| Layer 3 interlayer transfer | No signed-off physical thickness or mechanical-transfer coefficient | Functional displacement/strain-transfer hypothesis, not an independently validated third deposited material layer. |
| Diamond-to-SiN optical transfer | 21 µm overlap; separate 201 nm transfer diamond and 100 nm SiN; 25 × 8 µm oxide window; 3 µm BOX baseline | Optical counter-taper concept. The 201 nm transfer template is distinct from the 188 nm cavity reference. Zero surface gap is an idealization; film stack/process and as-built interface need verification. |
| Standalone dielectric reflector | 12 SiO₂/Ta₂O₅ pairs, 106.18 / 73.00 nm ideal quarter-wave layers; 2.150 µm total | Reference reflector design, not integrated position or measured coating performance. |

The film states a 619 nm and 2–4 K design target, not a measured wavelength or operating temperature. The synthetic model uses a time-dependent weak-excitation coherent amplitude calculation, not a full optical/mechanical or multilevel open-system solver. The 99%+ objective is a conditional success-weighted CZ engineering target; the film includes failing cases, not just the best case.

## Reproduction

- `media/render_material_views.py`: Blender component visualization with explicitly exaggerated axes, x coordinates and radius profile from the nominal cavity design.
- `media/render_triflect_investor_demo.py`: HD 1280 × 720 animation compositor, animated temporal pulse cursor and scenario results from the numerical report.
- `media/narration_v0_2.srt`: intended narration script and approximate cue timings.
- `media/blue_hawk_emblem.png`: existing founder brand artwork.
- `results/time_domain_virtual_gate/summary.json`: computed numerical scenario data.

Run `python simulations/time_domain_virtual_gate.py`, then generate views using Blender 4.3+:

```bash
blender -b -t 4 --python media/render_material_views.py -- --out /tmp/triflect_views
python media/render_triflect_investor_demo.py --views /tmp/triflect_views --narration segment1.wav segment2.wav segment3.wav segment4.wav
```

Four 19-second original synthetic speech segments were generated in the established documentary voice and normalized in the compositor. The MP4 contains the original narration; separately provided source WAV files are required for reproduction (the private audio continuation state is not distributed). No backing music or laboratory recording is included.

Before external use, review the audio and captions, validate the claims against the numerical report, and seek scientific collaborator feedback. Investors should not interpret illustrations as physical validation, the 99% target as a achieved hardware specification, or research outreach as an endorsement.

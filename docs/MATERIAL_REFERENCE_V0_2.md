# Nominal component dimensions for the v0.2 reference

These dimensions describe the original reference geometries. For the later shared taper and thickness proposal, see the [junction study](SHARED_JUNCTION.md).

All displayed dimensions are linked to the repository's [nominal integration reference v0.2](NOMINAL_INTEGRATION_DESIGN_V0_2.md) and [machine-readable inputs](../design/nominal_integration_design_v0_2.json). These source devices, engineering choices and idealizations are not measurements on TRIFLECT.

| Component | Reference dimensions | Proposed function and status |
|---|---|---|
| Layer 1 diamond SnV cavity | 188 nm membrane reference; 261.25 nm beam width; 195.7 nm hole pitch; 9 µm output taper | SnV-dependent cavity reflection. Nominal scaled reference and candidate emitter position. |
| Layer 2 AlN cantilever | 30 × 5 µm footprint; 500 nm AlN; 10 nm Ti / 100 nm Au electrodes | Proposed strain control. Layout dimensions are engineering assumptions; coherent logical motion and actual actuator response not established. |
| Layer 3 interlayer transfer | No signed-off physical thickness or mechanical-transfer coefficient | Functional displacement/strain-transfer hypothesis, not an independently validated third deposited material layer. |
| Diamond-to-SiN optical transfer | 21 µm overlap; separate 201 nm transfer diamond and 100 nm SiN; 25 × 8 µm oxide window; 3 µm BOX baseline | Optical counter-taper concept. The 201 nm transfer template is distinct from the 188 nm cavity reference. Zero surface gap is an idealization; film stack/process and as-built interface need verification. |
| Standalone dielectric reflector | 12 SiO₂/Ta₂O₅ pairs, 106.18 / 73.00 nm ideal quarter-wave layers; 2.150 µm total | Reference reflector design, not integrated position or measured coating performance. |

The 619 nm wavelength and 2–4 K temperature range are design targets. The [synthetic pulse study](TIME_DOMAIN_VIRTUAL_GATE_V0_1.md) includes both passing and failing cases.

## Generate static illustrations

The Blender script exaggerates display axes to show component detail. It does not produce a fabrication drawing or an electromagnetic result.

```bash
blender -b -t 4 --python media/render_material_views.py -- --out /tmp/triflect_views
```

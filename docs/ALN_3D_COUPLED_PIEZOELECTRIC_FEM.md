# TRIFLECT layered 3-D coupled AlN piezoelectric FEM

**Status: 3-D coupled static piezoelectric FEM core implemented; sample-specific actuator inputs remain unavailable.**

Entry point: `simulations/aln_3d_piezoelectric_fem.py`  
Blank input contract: `config/aln_3d_piezoelectric_fem_template.json`

## Implemented formulation

The solver uses 8-node trilinear hexahedral elements with 2×2×2 Gauss integration. The mesh spans a rectangular cantilever length, width and a user-specified stack of perfectly bonded layers. Each layer references its own device-frame material tensors and density.

For each material, the engineering convention is:
- strain Voigt order: `[xx, yy, zz, yz, xz, xy]`;
- engineering shear strains in entries `yz, xz, xy`;
- linear constitutive law `sigma = C^E strain - e^T E`;
- electric displacement `D = e strain + epsilon^S E`;
- electric field `E = -grad(phi)`.

The global static solve couples all three mechanical displacement components and the electric potential. The x=0 face is clamped. The active piezo layer's top and bottom surfaces are prescribed as ideal equipotential electrode planes. Other electrical surfaces are natural insulation boundaries. Material interfaces are perfectly bonded by shared mesh nodes.

Reported quantities include mean tip displacement vector, maximum nodal displacement, maximum electric-field magnitude, maximum engineering-strain norm, maximum von Mises stress and a mechanical first-mode estimate.

## Model limits

This is a 3-D finite-element piezoelectric subsystem model, not a complete wafer or chip multiphysics model. It currently omits finite-conductivity electrode solids, detailed electrode fringe fields, thermal fields, residual stress, material nonlinearity, hysteresis, dielectric breakdown, damping, photoelastic/optical-field coupling, optical cavity perturbation and dynamic electromechanical feedback in the modal eigenproblem. The first-mode frequency uses the supplied `C^E` elastic stiffness as a short-circuit mechanical approximation.

All tensors must already be transformed into the right-handed device XYZ frame. The solver does not rotate crystal-frame AlN constants or infer them from literature. Tensor values, dimensions, layer order and electrode boundary planes must be sample-specific, sourced and reviewed.

## Run

Copy the template to a new reviewed config. Populate actual layer dimensions, material tensors/sources, and electrode voltage/boundaries from reviewed device records. Then mark the config reviewed and run:

```bash
python simulations/aln_3d_piezoelectric_fem.py --config config/aln_3d_piezoelectric_fem_reviewed.json
```

The default template remains blocked. The CI test uses synthetic tensors to check linear voltage scaling, finite-element assembly, displacement and modal response; it is not a TRIFLECT actuator measurement.

Before using the output as a device prediction, run element-count convergence in x/y/through-thickness, verify electrode boundary modelling, compare to an independent FEM package or analytic limiting case, and validate tip displacement/resonance against calibrated measurement.

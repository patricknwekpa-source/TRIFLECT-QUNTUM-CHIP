# References

The papers below provide context for component choices, modelling methods and the current research gap. They report results on their own platforms and samples; none reports measurements on a TRIFLECT device.

[R1] W. K. Wootters and W. H. Zurek, “A single quantum cannot be cloned,” *Nature* 299, 802–803 (1982). DOI: https://doi.org/10.1038/299802a0.

[R2] V. Bushmakin et al., “Spectrally reconfigurable tin-vacancy centers for remote two-photon interference,” *Physical Review Applied* 26, 044023 (published 7 October 2026). DOI: https://doi.org/10.1103/cgf7-dd1b. Reports remote optical connectivity between separate cryogenic SnV nodes, Stark tuning up to 4 GHz while maintaining optical coherence, and remote Hong-Ou-Mandel visibility of 80(6)% without postprocessing. This is not a TRIFLECT spin-entanglement result.

[R3] C. Wienhoven et al., “Above-Unity Coherent Cooperativity of Tin-Vacancy Centers in Diamond Photonic Crystal Cavities,” *Physical Review X* 16, 021060 (published 25 June 2026). DOI: https://doi.org/10.1103/z514-v4n6. Reports SnV photonic-crystal cavity coupling, with quality factors up to about 25,400 and coherent cooperativity up to 8.3 in that group's devices.

[R4] K. Köster et al., “High-cooperativity coupling and spin-resolved extinction of tin-vacancy centers in a diamond-like microcavity,” accepted by *PRX Quantum* (2 November 2026). DOI: https://doi.org/10.1103/jhhs-kls1. The accepted-paper record reports a diamond-like microcavity platform with effective Purcell factor C0 = 4.1(1), coherent cooperativity around 4.0, extinction contrast 96% and spin-resolved optical contrast 0.91 in that group's device. These are external benchmarks only.

[R5] M. E. Trusheim et al., “Transform-Limited Photons From a Coherent Tin-Vacancy Spin in Diamond,” *Physical Review Letters* 124, 023602 (2020). DOI: https://doi.org/10.1103/PhysRevLett.124.023602.

[R6] J. M. Brevoord et al., “Large-Range Optical Resonant Frequency Tuning and Stabilization of Diamond Tin-Vacancy Centers,” *Optica Quantum 2.0* (2025), QTu4B.7. DOI: https://doi.org/10.1364/QUANTUM.2025.QTu4B.7. This is mechanism-specific strain/electromechanical tuning precedent, not validation of the proposed AlN actuator.

[R7] M. Dong et al., “High-speed programmable photonic circuits in a cryogenically compatible, visible-near-infrared 200 mm CMOS architecture,” *Nature Photonics* 16, 59–65 (2022). DOI: https://doi.org/10.1038/s41566-021-00903-x. Relevant AlN/SiN piezo-optomechanical photonics precedent; not a TRIFLECT stack demonstration.

[R8] P. R. Stanfield et al., “CMOS-compatible, piezo-optomechanically tunable photonics for visible wavelengths and cryogenic temperatures,” *Optics Express* 27, 28588–28605 (2019). DOI: https://doi.org/10.1364/OE.27.028588.

[R9] T. Iwasaki et al., “Tin-Vacancy Quantum Emitters in Diamond,” *Physical Review Letters* 119, 253601 (2017). DOI: https://doi.org/10.1103/PhysRevLett.119.253601.

[R10] K.-H. Chen et al., “Using Software to Simulate Effect of Stacking Order of High- and Low-refractive-index Materials on Properties of Distributed Bragg Reflector,” *Sensors and Materials* 34 (2022). DOI: https://doi.org/10.18494/SAM3831.

## Modelling software references

- MPB documentation: https://mpb.readthedocs.io/en/stable/
- Meep documentation: https://meep.readthedocs.io/en/latest/
- Tidy3D mode solver documentation: https://tidy3d-help-center.simulation.cloud/tidy3d/study/mode_solver/index.html
- Ansys MODE overview: https://ansys.synopsys.com/products/optics/mode
- QuTiP solver documentation: https://qutip.readthedocs.io/en/latest/apidoc/solver.html

## Full-vector modelling software

[R11] S. G. Johnson and J. D. Joannopoulos, “Block-iterative frequency-domain methods for Maxwell's equations in a planewave basis,” *Optics Express* 8(3), 173–190 (2001). This is the frequency-domain eigensolver method used by MPB. See the [MPB documentation](https://mpb.readthedocs.io/en/stable/).

[R12] A. F. Oskooi et al., “MEEP: A flexible free-software package for electromagnetic simulations by the FDTD method,” *Computer Physics Communications* 181, 687–702 (2010). DOI: https://doi.org/10.1016/j.cpc.2009.11.008. See the [Meep documentation](https://meep.readthedocs.io/en/stable/).

[R13] NanoComp, “PyMeep” 1.36.0, PyPI release (19 November 2026). The official release publishes CPython 3.12 Linux wheels that bundle MPB and native dependencies. See [PyPI release files](https://pypi.org/project/pymeep/).

## Literature interpretation

External measurements establish the state of the art on their reported platforms. They are comparison points, not parameter values to copy into TRIFLECT. For each benchmark used in a model, document the sample, temperature, optical transition, geometry, measurement method and uncertainty.
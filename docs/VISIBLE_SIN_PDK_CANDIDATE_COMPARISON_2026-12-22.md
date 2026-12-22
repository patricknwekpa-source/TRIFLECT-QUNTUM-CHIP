# Visible SiN PDK candidate comparison — 22 December 2026

**Decision status:** candidate comparison only. No photonic process has been selected or authorized for TRIFLECT.

## 1. Requirements used for screening

TRIFLECT's current photonic target is approximately 619 nm and 2–4 K, with SiN routing between a diamond SnV cavity and the rest of the photonic system. A useful process candidate therefore needs:
- a silicon-nitride waveguide platform that covers or explicitly qualifies 619 nm;
- a controlled layer map, physical stack, DRC and optical component data;
- usable material data for the actual film, including complex refractive index and temperature provenance;
- written process-owner acceptance of the target wavelength, operating temperature and hybrid diamond/AlN integration;
- accessible and clearly stated rights/terms for the PDK and design-rule files.

An openly downloadable PDK is not by itself proof that the process stack is suitable for TRIFLECT.

## 2. Candidate comparison

| Candidate | Publicly documented band/platform | Access / licence status | TRIFLECT assessment |
|---|---|---|---|
| CORNERSTONE SiN200 Visible | 200 nm SiN / 2 µm BOX; 520, 638 and 780 nm; 619 nm is near lower edge of the published 638 nm component-model sweep | CORNERSTONE officially describes an open-source Open Platform with downloadable PDKs. The separate gdsfactory/cspdk code repository is MIT-licensed. However, the foundry source repository has no licence metadata and the SiN200 DRC macro says proprietary; precise terms for these files need confirmation. | **Leading candidate for evaluation**, not selected; process-owner sign-off, license scope, field convention, full DRC, and 2–4 K material data open. |
| AIM Photonics Visible SiN | Official PDK list labels Silicon Nitride (Visible) as “Coming Soon”. | PDK access requires applicable licence/agreement(s) to be executed before access. | Not presently available as a qualified candidate. Re-check only after visible PDK release and access terms are published. |
| AIM Photonics SiN Near-IR | Current PDK version 1.2; published component libraries cover 700–1625 nm or 700–1300 nm, depending on library. | Access via request and applicable agreements. | Does not cover the 619 nm project target; not a viable direct substitute without a process change and new architecture review. |
| SKY130 / GF180MCU | Open CMOS technologies; not optical waveguide processes | Public open-PDK repositories; separate foundry/shuttle access terms still apply to fabrication | Potential future controller/readout ASIC only. Not candidates for the diamond/SiN/AlN photonic core. |

## 3. CORNERSTONE access and licensing nuance

CORNERSTONE's official Open Platform page calls the programme an open-source initiative and says its standard PDKs and community components can be downloaded through its platform. This supports treating it as a legitimate open-access candidate, not as an NDA-only commercial PDK by default.

At the same time, the exact foundry source repository inspected for SiN200 has no GitHub licence declaration, and its DRC source contains a `CORNERSTONE Proprietary` header. The gdsfactory `cspdk` repository is MIT-licensed, but that code-package licence cannot be assumed to override or extend to every separate foundry file. The safest engineering classification is therefore:

**Public open-platform access is advertised; the precise licence/permission scope for each process file, the proprietary DRC and redistribution of derivatives is not explicit in the frozen source snapshot.**

Before committing to the PDK as a controlled project dependency, ask CORNERSTONE to confirm in writing:
1. that SiN200 process overview, layer properties, cross-section and materials files may be used in internal design and simulation;
2. whether the DRC macro may be used locally and whether modified copies may be retained;
3. whether process files or generated derivative layer maps may be redistributed with the TRIFLECT repository;
4. whether a separate licence, registration or terms apply to a commercial or academic tape-out;
5. whether no NDA is required for the precise SiN200 platform and service route selected.

The PDK access fee and the cost of fabrication are different. The open platform does not make wafers, MPW slots, packaging, testing or bespoke hybrid integration free.

## 4. Candidate decision

Continue with CORNERSTONE SiN200 as the first visible-SiN candidate for due diligence because it is the only currently documented candidate in this comparison with a nominal visible platform near 619 nm. Do not call it selected, qualified or open-source under a specific redistribution licence until the process owner confirms the outstanding points.

AIM Photonics Visible SiN should remain on the watch list rather than the active candidate list until its visible PDK is released. Its current near-IR library does not cover the TRIFLECT wavelength.

The CMOS PDKs must remain separate. If TRIFLECT later requires a controller/readout die, first create an ASIC requirements specification and compare SKY130/GF180MCU against that specification. Do not place CMOS layer numbers into the photonic mask map.

## 5. Primary references

- [CORNERSTONE Open Platform](https://cornerstone.sotonfab.co.uk/mpw/process-design-kit/cornerstone-open-platform/)
- [CORNERSTONE PDK repository and SiN200 variant](https://github.com/cornerstone-uos/cornerstone-pdk/tree/8ee990c9cfe779afababc51a16a87ba64b7daee1/SiN200)
- [gdsfactory/cspdk MIT-licensed code repository](https://github.com/gdsfactory/cspdk)
- [gdsfactory cspdk SiN200 variants and model evidence notes](https://gdsfactory.github.io/cspdk/)
- [AIM Photonics PDK availability](https://www.aimphotonics.com/pdk)
- [AIM Photonics SiN Near-IR PDK](https://www.aimphotonics.com/silicon-nitride-pdk)
- [AIM Photonics PDK agreements](https://www.aimphotonics.com/pdk-agreements)
- [SKY130 PDK repository](https://github.com/google/skywater-pdk)
- [GF180MCU PDK repository](https://github.com/google/gf180mcu-pdk)

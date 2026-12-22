# CORNERSTONE SiN200 upstream source audit — 22 December 2026

**Classification:** candidate PDK due-diligence record only. This document is not a selected TRIFLECT process, approved mask map, full DRC sign-off, hybrid stack qualification or fabrication authorization.

## 1. Upstream source identity

CORNERSTONE's public repository `cornerstone-uos/cornerstone-pdk` describes itself as its official PDK-release repository. SiN200 files were inspected at commit:

`8ee990c9cfe779afababc51a16a87ba64b7daee1`

Commit timestamp: 15 December 2026, 13:54:21 UTC. GitHub reports its commit signature as verified. This commit is the immutable review snapshot; do not silently substitute the branch's future `main` state.

The platform changelog says SiN200 PDK data version 1.1.0, last updated 29 July 2026. The DRC source header still says version 4.0 and released 29 May 2026, although the file itself was modified in the 15 December commit. CORNERSTONE must confirm the controlled DRC release corresponding to the current platform snapshot.

### Reviewed source files

The identifiers below are Git blob SHA-1 object IDs, not SHA-256 archive checksums. The frozen commit SHA binds the tree.

| Path | Git blob SHA-1 |
|---|---|
| `SiN200/process_overview.yaml` | `94a1bfc9e049b5a90bb80e29992dbea680bfedba` |
| `SiN200/drc_rules.lydrc` | `6c4a2eb33fe6556e4bc946dc1d2db8f785bd2dc3` |
| `SiN200/layers.lyp` | `c6c6f4159e94c4abfd713f480ef13ddce4fac315` |
| `SiN200/cross-sections/cross_sections.yaml` | `b135a256233f0386745f8fa7e5180fd75a35fd75` |
| `SiN200/materials/SiN.csv` | `99f02b428919abf1fdfaeb9e1e7cde0719307a98` |
| `SiN200/materials/SiO2.csv` | `24c8fb8ff27abc538b1b99c30ac9b8805fc02f78` |
| `SiN200/CHANGELOG.md` | `45f4d25463afc4372568360ae1b32ccc38ee237a` |

## 2. Full SiN200 process-layer definitions found in process_overview.yaml

| Name | GDS layer/datatype | Purpose and field semantics |
|---|---:|---|
| `SiN_Etch1_LF_200nm` | 203/0 | Full SiN etch to BOX, light-field waveguide definition; source describes drawn layer as protected. Alias `wg_lf`. |
| `SiN_Etch1_DF_200nm` | 204/0 | Full SiN etch to BOX, dark-field waveguide definition; source describes drawn layer as etched. Alias `wg_df`. |
| `Heat_Fil_LF` | 39/0 | Heater filament, light-field; stack says TiN. |
| `Heat_CP_LF` | 41/0 | Heater contact pads/electrical routing, light-field; stack says Al. |
| `Clad_Open_DF` | 22/0 | Dark-field oxide/cladding opening. |
| `Floorplan` | 99/0 | Information-only cell outline. |
| `Label_Etch_DF` | 100/0 | Dark-field label. Process overview says not checked by DRC, but DRC code loads 100/0 and checks 0.25 µm width and space. Clarification required. |

The source stack binds the waveguide to `wg_lf OR NOT wg_df`. This is an explicit light/dark-field process definition. Do not map both layer numbers as independent “core” masks, and do not assign TRIFLECT geometries until the process owner confirms which field convention is used for the selected offering.

The `layers.lyp` file is a KLayout display configuration, not the authoritative process or mask definition. The table above is the process overview's complete `gds_layers` list for this file; still ask the foundry about any auxiliary layers, exclusions, markers and submission-only metadata expected for the actual design service.

## 3. Source-defined physical stack

| Stack element | Material | Nominal thickness and tolerance | GDS relationship |
|---|---|---:|---|
| BOX | SiO2 | 2.0 µm; tolerance not stated in YAML | No GDS layer |
| Waveguide | SiN | 0.200 ± 0.015 µm | `wg_lf OR NOT wg_df` |
| TOX top cladding | SiO2 | 2.0 ± 0.2 µm | `NOT Clad_Open_DF` |
| Heater filament | TiN | 0.220 ± 0.010 µm | 39/0 |
| Contact pads | Al | 0.220 ± 0.010 µm | 41/0 |

This is only CORNERSTONE's SiN200 stack. It does not describe TRIFLECT's diamond membrane, diamond support/anchor, AlN actuator, complete substrate/bonding sequence or any hybrid interface.

## 4. DRC source audit — pre-DRC only

The supplied KLayout macro identifies itself as **pre-DRC** and says full DRC will be performed by CORNERSTONE's team. It is not a complete foundry sign-off deck.

Source values transcribed from the inspected script:

| Layer | Minimum width | Minimum space | Additional condition |
|---|---:|---:|---|
| 203/0 light-field SiN | 0.20 µm | 0.20 µm | For long features/gaps around 20 µm, additional 0.35 µm width and 0.25 µm gap checks. |
| 204/0 dark-field SiN | 0.20 µm | 0.20 µm | For long features/gaps around 20 µm, additional 0.25 µm width and 0.35 µm gap checks. |
| 39/0 heater filament | 0.60 µm | 5.0 µm | — |
| 41/0 pads | 2.0 µm | 5.0 µm | — |
| 22/0 cladding opening | 20.0 µm | 20.0 µm | — |
| 100/0 labels | 0.25 µm | 0.25 µm | Conflicts with the process-overview note that labels are not DRC checked. |

Other source checks include:
- 0.001 µm (1 nm) database grid;
- floorplan GDS 99/0 bounding box 11,470 µm × 15,450 µm;
- a 0.6 µm warning for overlap/undercut concerns where SiN geometry overlaps the cladding-opening layer.

These are source-deck checks, not approved TRIFLECT rules. The local pre-DRC has **not** been run on any candidate TRIFLECT layout. No DRC pass is claimed.

## 5. Cross-section and material data

The frozen cross-section YAML lists:
- `strip_520nm`: width 0.270 µm, minimum bend radius 30 µm;
- `strip_638nm`: width 0.360 µm, minimum bend radius 40 µm;
- `strip_780nm`: width 0.500 µm, minimum bend radius 60 µm.

All are defined on layer 203/0. There is no named 619 nm cross-section in this snapshot. The nominal optical reference is not automatically an accepted foundry band.

The SiN and SiO2 CSV material tables each contain 709 rows with only wavelength and real refractive index (n). They do not include extinction coefficient (k), uncertainty, sample/film lot, or temperature metadata. The cspdk package notes these are lossless literature-based material cards and that actual CORNERSTONE film data are still needed. Therefore these data do not validate TRIFLECT's 619 nm and 2–4 K target.

## 6. Licence and permission status

CORNERSTONE's official Open Platform page describes an open-source initiative and says standard PDKs and community components can be downloaded through the platform. This is important evidence of intended open access. However, the exact SiN200 foundry repository inspected here has no GitHub licence declaration, and the DRC macro includes the header `#CORNERSTONE Proprietary`. The separate `gdsfactory/cspdk` code repository is MIT-licensed, but that code-package licence cannot automatically be assumed to cover every distinct foundry process file or proprietary DRC macro.

Classify the candidate as **official open-platform access advertised; exact file-level licence and redistribution permissions not explicit in the frozen source snapshot**. Before copying, modifying or redistributing process data or derivative PDK content, obtain written confirmation of the applicable terms, especially for the DRC macro and design submission. Open PDK access or no PDK licence fee does not mean wafer fabrication, MPW slots, packaging or testing are free.

## 7. Findings that must be resolved with CORNERSTONE

1. Confirm the controlled SiN200 PDK release and current full DRC revision.
2. Confirm which light/dark-field layer convention applies to the actual service and what exact GDS polarity is expected.
3. Resolve the 100/0 label discrepancy between the YAML description and DRC script.
4. Supply the complete authoritative layer-purpose map, excluded/annotation/marker layers and submission checklist.
5. Confirm written use, modification, derivative-work and redistribution terms for the foundry files and DRC.
6. Confirm whether 619 nm and 2–4 K are supported by the process and whether actual film (n,k), sidewall, roughness and thickness statistics can be supplied.
7. Confirm the process owner's willingness and compatibility assessment for a separate diamond SnV membrane and AlN actuator hybrid stack.

## 8. Work-package disposition

**WP-PDK-01 status:** source snapshot and preliminary file-level audit complete; reproduction and foundry clarification still open.

Next acceptance actions:
- obtain the current controlled process package and written usage terms;
- pin KLayout version and install only the authorised, frozen candidate files;
- reproduce a minimal example straight and bend from the same PDK snapshot;
- run the supplied macro only as pre-DRC and save the exact command, environment and report;
- obtain full foundry DRC on a foundry-approved submission;
- preserve a blank TRIFLECT process-binding template until all relevant gates have been reviewed.

No process has been selected. No foundry-approved TRIFLECT layer map exists. Mask generation and fabrication remain blocked.

## 9. Primary source paths

- [Official CORNERSTONE SiN200 source at frozen commit](https://github.com/cornerstone-uos/cornerstone-pdk/tree/8ee990c9cfe779afababc51a16a87ba64b7daee1/SiN200)
- [Process overview](https://github.com/cornerstone-uos/cornerstone-pdk/blob/8ee990c9cfe779afababc51a16a87ba64b7daee1/SiN200/process_overview.yaml)
- [Pre-DRC source](https://github.com/cornerstone-uos/cornerstone-pdk/blob/8ee990c9cfe779afababc51a16a87ba64b7daee1/SiN200/drc_rules.lydrc)
- [KLayout layer properties](https://github.com/cornerstone-uos/cornerstone-pdk/blob/8ee990c9cfe779afababc51a16a87ba64b7daee1/SiN200/layers.lyp)
- [Cross-sections](https://github.com/cornerstone-uos/cornerstone-pdk/blob/8ee990c9cfe779afababc51a16a87ba64b7daee1/SiN200/cross-sections/cross_sections.yaml)
- [SiN material table](https://github.com/cornerstone-uos/cornerstone-pdk/blob/8ee990c9cfe779afababc51a16a87ba64b7daee1/SiN200/materials/SiN.csv)
- [SiO2 material table](https://github.com/cornerstone-uos/cornerstone-pdk/blob/8ee990c9cfe779afababc51a16a87ba64b7daee1/SiN200/materials/SiO2.csv)
- [Platform changelog](https://github.com/cornerstone-uos/cornerstone-pdk/blob/8ee990c9cfe779afababc51a16a87ba64b7daee1/SiN200/CHANGELOG.md)


## 10. Other visible-SiN candidate check

A current alternative check found AIM Photonics' Visible SiN PDK listed as "Coming Soon", while its available near-infrared SiN library covers 700–1625 nm or 700–1300 nm. The near-IR offering does not cover the 619 nm TRIFLECT target. AIM's PDK access process also requires applicable agreement(s) to be executed before access. CORNERSTONE therefore remains the first candidate to investigate, but no process selection follows from that comparison. See [Visible SiN PDK candidate comparison](VISIBLE_SIN_PDK_CANDIDATE_COMPARISON_2026-12-22.md).


## 11. Clarified public-access and licence scope

CORNERSTONE's published Terms of Use say its PDKs are publicly available free of cost without an NDA. The Open Platform page presents separate Core and Community platform links. The Community GitHub repository contains `LICENSE.txt` for TAPR Open Hardware License v1.0, and the Community Terms of Use explicitly apply that licence to the Community repository.

The SiN200 files audited here reside in the separate `cornerstone-uos/cornerstone-pdk` official Core PDK repository, whose GitHub metadata declares no repository licence. Its SiN200 DRC still carries the header `#CORNERSTONE Proprietary`. The Community TAPR licence must not automatically be extended to Core PDK repository files or this DRC. The separate gdsfactory/cspdk MIT code-package licence also does not automatically cover those Core foundry files.

This does **not** block internal evaluation: CORNERSTONE says PDKs are publicly available free of cost and without an NDA. The open point is the precise redistribution and derivative-work scope for Core repository files, particularly the proprietary DRC. Do not mirror or redistribute those files, or publish modified DRC derivatives, based only on the Community TAPR licence.

References: [CORNERSTONE Terms of Use](https://cornerstone-community.readthedocs.io/en/stable/guidelines/index.html), [Open Platform Core/Community split](https://cornerstone.sotonfab.co.uk/mpw/process-design-kit/cornerstone-open-platform/), [Core PDK repository](https://github.com/cornerstone-uos/cornerstone-pdk), [Community repository and TAPR licence](https://github.com/cornerstone-uos/cornerstone-community).

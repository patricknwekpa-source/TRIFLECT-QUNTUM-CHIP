# TRIFLECT repository engineering audit — 22 December 2026

**Scope:** repository source/config review focused on GDS generation, photonic geometry inputs, process gates and the open engineering baseline PR.  
**Disposition:** no evidence of malicious or unauthorized changes was found in the reviewed PR branch; several engineering-validation gaps were identified.

## Repository provenance checked

- The default branch was `main` at `d1323e1c218edc243902c9a25b57cf2699d6a567`.
- Draft PR #15, `engineering/triflect-engineering-baseline-v0-1`, contains three changes: a README link, an engineering baseline document and a JSON engineering manifest.
- The PR author is the repository owner. No review submissions or PR comments were present at the time of this audit.
- The latest PR workflow run inspected for this branch completed successfully. It validates the existing workflow; it does not validate all engineering geometry.
- The PR is still a draft and has not changed `main`.

These observations describe the reviewed snapshot only. They are not continuous monitoring or a security certification.

## Findings

### F-01 — S-bend radius field was not enforced

**File:** `gds/generate_sin_photonic_test_layout.py`  
**Severity:** engineering correctness

The generator required `bend_radius_um` and checked that it was larger than half the waveguide width, but the value was not used to build or measure the cubic Bezier S-bend. The generated curve could therefore violate the declared radius requirement while the input check passed.

**Correction:** compute the curve's minimum local radius from its analytic first and second derivatives; reject the input when the generated path violates the requested minimum. Record both requested and evaluated radii in the GDS manifest.

### F-02 — Nanobeam hole overlap was not checked

**File:** `gds/generate_nanobeam_pattern.py`  
**Severity:** engineering correctness

The generator verified that holes were within the beam outline and compared the nominal hole diameter against the unscaled pitch. It did not compare adjacent hole centres after applying the individual scale factors. A strongly reduced local pitch could generate overlapping or touching openings.

**Correction:** validate finite inputs, integral hole counts, actual sorted centre separations and the radius sum for each adjacent pair before writing GDS.

### F-03 — The 619 nm SiN references represent different geometries

**Files:** `config/proposed_sin_waveguide_619nm_v1.json` and `config/diamond_sin_transfer_nominal_v0_2.json`  
**Severity:** design integration risk

The separate straight-guide proposal uses a 300 nm × 120 nm SiN cross-section with assumed lossless room-temperature optical constants and incomplete substrate/cladding details. The diamond-to-SiN transfer model instead uses a 100 nm SiN height and a width taper from 10 nm to 1 µm. Those are not one frozen cross-section.

**Disposition:** preserve both as separate model scopes. Do not silently substitute one into the other; the transfer geometry and routing-guide cross-section need an explicit, reviewed interface definition.

### F-04 — Existing test coverage was weighted toward fail-closed templates

**File:** `.github/workflows/verify.yml`  
**Severity:** verification coverage

The GDS workflow checked the conceptual generators and confirmed that blank parameter templates remained blocked. It did not exercise a positive dimensioned cavity GDS output or independently reopen that output with KLayout. It also did not exercise positive S-bend curvature and reduced-pitch overlap cases.

**Correction:** add a dimensioned cavity GDS fixture, independent KLayout read-back and geometry-boundary tests to CI.

### F-05 — Process-specific sign-off is not available

**Files:** `gds/README_PROCESS_GATE.md`, `config/fabrication_parameters_template.json`, `config/fabrication_release_template.json`  
**Severity:** release blocker

No selected photonics foundry/process, controlled PDK, approved mask layer map or process-specific DRC/connectivity deck is present in the reviewed inputs. The existing fabrication-release validator verifies local hashes and declared metadata; it explicitly does not authenticate a foundry, execute DRC/LVS or grant process-owner approval.

**Disposition:** keep all physical mask and fabrication authorization flags false. The new dimensioned cavity output uses logical layers only and remains a research geometry preview.

## Corrected/added in this increment

- Added a dimensioned 2-D cavity component GDS generator based on the canonical nominal cavity config.
- Added gdstk and KLayout read-back tests and a deliberate overlapping-hole negative test.
- Added engineering audit and component-layout documentation.
- Corrected the existing SiN bend-radius and nanobeam adjacent-hole validation gaps.
- Added positive geometry-boundary tests to the CI workflow.

## What the audit does not establish

This was a static source/configuration review plus checks reported by the repository's GitHub Actions status. It did not perform an independent security penetration test, run physical-device measurements, validate the full photonic design, authenticate literature claims or verify a foundry process. It does not authorize fabrication.


## Additional static hygiene checks

### F-06 — Base scientific dependencies are range-pinned, not locked

**Files:** `requirements.txt`, `requirements-fullwave.txt`, `requirements-codespace.txt`  
**Severity:** reproducibility / supply-chain hygiene

The optional full-wave and GDS requirements are exact-version pinned, but the base scientific requirements use lower bounds (`numpy>=2.0`, `scipy>=1.11`, `matplotlib>=3.8`). A future resolver can therefore install newer versions without a source change, which may change numerical behaviour or break an old run.

**Disposition:** no malicious dependency was identified in the inspected files. Before publication or a formal reproducibility claim, capture a tested Python 3.12 lock/constraints set with hashes and update it through reviewed dependency changes. Do not guess package versions before a passing environment has been captured.

### F-07 — GitHub Actions dependencies use moving version tags

**File:** `.github/workflows/verify.yml`  
**Severity:** CI supply-chain hardening

The workflow uses `actions/checkout@v4`, `actions/setup-python@v5` and `actions/upload-artifact@v4`. These major-version tags are convenient but are not immutable commit references.

**Disposition:** the workflow declares `permissions: contents: read`, and the inspected workflow contains no secrets interpolation or credential export. For stronger supply-chain control, pin each action to its verified full commit SHA and configure Dependabot or another reviewed update process. The use of version tags is a hardening opportunity, not evidence of compromise.

### Static pattern scan

A read-only pattern scan of the 20 Python files under `gds/` and `tools/` checked for common network clients, `eval`/`exec`, shell execution, shell=True, credential environment access and deserialization helpers. No matches were found in that scan. It was not a scan of every test/simulation file, a dependency malware analysis, a secret-scanning service, or a penetration test.

## CI compatibility regression found during this increment

The first expanded CI run confirmed the new dimensioned GDS and KLayout read-back, but a legacy gate test rejected the changed refusal-message prefix from the refactored incomplete-input validators. The validators were updated to preserve the existing `BLOCKED - ...` contract. The subsequent run on the latest PR head is the authoritative validation run.


### F-08 — Fabrication input checker did not require every review flag

**File:** `gds/check_fabrication_inputs.py`  
**Severity:** release-gate correctness

The previous checker iterated only over the supplied `requirements` entries. If process and device fields were populated but one or more approval keys were omitted, the missing flags were not reported. Its `not_for_fabrication` output also became false when the checklist was complete, even though the script did not execute foundry checks or authorize release.

**Correction:** the checker now requires all six named review flags to exist and be the literal boolean `true`. It separately reports `process_review_ready`; `not_for_fabrication` remains true and `fabrication_authorized` remains false in every case. A populated checklist can only indicate readiness for process-owner review, not fabrication approval. Regression tests cover both omitted flags and a fully populated checklist that remains blocked from fabrication.


### F-09 — Repository hygiene and workflow supply-chain controls

**Files:** `tools/repository_hygiene.py`, `tests/verify_repository_hygiene.py`, `.github/workflows/verify.yml`, `.gitignore`  
**Severity:** maintainability / supply-chain hardening

The workflow previously referenced external GitHub actions by moving major-version tags and did not check whether local caches or build products had accidentally been committed.

**Correction:** the current workflow pins checkout, setup-python and upload-artifact to verified full commit SHAs. A standard-library hygiene audit and isolated-Git regression test now check required ignore patterns, tracked transient directories, bytecode/temp files, mutable action refs, read-only workflow permissions and the absence of `pull_request_target`. The root ignore file also covers coverage, tox/nox, hypothesis, generic cache and editor swap outputs.

The tree inventory contained no tracked local virtual environment, bytecode cache, build/distribution tree or editor temporary. Text-based historical result records were retained because they are documented reference data, not disposable cache. Older project landing pages were updated rather than deleted to preserve links while correcting stale status claims.

The hygiene script reports large or generated binary result files for human review; it does not automatically delete files or imply that every binary artifact is unsafe.


### F-10 — Dependency maintenance needed after immutable pinning

**File:** `.github/dependabot.yml`  
**Severity:** maintenance / supply-chain lifecycle

Immutable action SHAs and version-ranged Python requirements improve reviewability but need a maintained update process; otherwise pinned actions and numerical libraries can become stale.

**Correction:** Dependabot is configured to open weekly pull requests for pip requirements and GitHub Actions. These are proposed updates only; CI and human review remain necessary before adoption.


### F-11 — CMOS open PDKs were being considered without a separate photonic-process candidate review

**Files:** `config/photonic_process_binding_template_v0_1.json`, `docs/PROCESS_PDK_CANDIDATE_REVIEW_2026-12-22.md`, `config/process_pdk_candidate_register_v0_1.json`  
**Severity:** process-selection / integration risk

SKY130 and GF180MCU are CMOS process kits, not layer definitions for the SnV diamond cavity, SiN optical routing or AlN actuator. Treating their electronic layer maps as the photonic core would create a false process binding.

**Disposition:** documented separate process tracks and reviewed CORNERSTONE SiN200 visible as a first photonic-routing candidate. Its published SiN200 stack uses a 200 nm SiN core and 2 µm BOX, with a 638 nm example cross-section distinct from the repository's legacy 300 nm × 120 nm guide. The 619 nm target is near the low edge of the PDK's documented 638 nm guide/bend/taper model interval. The package notes that actual CORNERSTONE film data are still needed and PyPI provides no package provenance for cspdk 2.3.0. Diamond, AlN and actuator electrode processes remain unselected. The process-binding template remains blank; all mask/fabrication gates remain false.

**Correction:** add a controlled candidate register and stepwise acceptance procedure. No candidate layer numbers are written into the fabrication binding, and no physical mask generation is authorized.


### F-12 — Public access did not establish the SiN200 process-file licence or full DRC status

**Files:** `docs/SIN200_SOURCE_AUDIT_2026-12-22.md`, `config/process_pdk_candidate_register_v0_1.json`  
**Severity:** process-control and release-signoff blocker

The CORNERSTONE source is publicly readable, but the official repository has no declared GitHub licence and the SiN200 DRC file is marked `CORNERSTONE Proprietary`. The separate gdsfactory/cspdk package's MIT licence does not automatically cover these foundry files. The current process overview also conflicts with the DRC script on whether labels are checked. The script expressly describes itself as pre-DRC; full DRC remains a foundry task.

**Disposition:** classify SiN200 as publicly accessible with foundry-data licence/permission unresolved. Obtain written usage/redistribution terms and clarification of the controlled DRC revision, field convention, label checks and complete layer list before use. The local DRC has not been run.

**Correction:** captured the upstream commit and source file Git object IDs, layer definitions, stack, source checks, cross-sections and material-data limitations in the candidate record and source audit. Added an automated regression test to prevent the binding and fabrication gates from being opened by candidate metadata.


### F-13 — Visible-SiN alternatives and open-access scope were not compared against 619 nm

**Files:** `docs/VISIBLE_SIN_PDK_CANDIDATE_COMPARISON_2026-12-22.md`, `config/process_pdk_candidate_register_v0_1.json`

**Severity:** process-selection / licence due-diligence

CORNERSTONE's official Open Platform describes itself as an open-source initiative with downloadable standard PDKs, while the inspected foundry SiN200 repository has no file-level licence metadata and its DRC macro is marked proprietary. The separate gdsfactory/cspdk code repository is MIT-licensed, but that fact alone does not settle the terms for every foundry process file.

AIM Photonics lists its Visible SiN PDK as coming soon. Its currently available near-IR SiN libraries cover 700–1625 nm or 700–1300 nm, outside the current 619 nm target; its PDK access process also requires agreements to be executed.

**Disposition:** keep CORNERSTONE SiN200 as the first visible-process candidate for due diligence, not as a selected or fully qualified process. Keep AIM Visible SiN on a watch list; do not substitute its near-IR kit into a 619 nm design.

**Correction:** added a source-backed comparison and explicit file-level licensing questions. No process binding or fabrication release gate was opened.


### F-15 — Per-layer fixture isolation must not be mistaken for process-level layer exclusivity

**Files:** `gds/generate_sin200_candidate_test_fixture.py`, `tests/verify_sin200_candidate_test_fixture.py`, `docs/SIN200_MINIMAL_TEST_LAYOUT_2026-12-22.md`, `config/process_pdk_candidate_register_v0_1.json`

**Severity:** mask-layer interpretation / documentation risk

The first fixture version described its separate LF and DF files as "mutually exclusive test cases". That phrasing could be misread as claiming that GDS layers 203/0 and 204/0 are mutually exclusive in an actual SiN200 device. The public SiN200 component documentation shows a core/taper definition on 203/0 together with etched grating trenches on 204/0 in the same grating component.

**Correction:** reclassify the two GDS files as per-layer isolation fixtures used only to exercise numeric width/spacing tests independently. The generator manifest, regression test, process register and documentation now state that process-level exclusivity is not asserted and link to the published coexistence example. The exact foundry field/polarity convention remains a separate process-owner confirmation gate. No combined TRIFLECT mask map, process selection or fabrication authorization is implied.

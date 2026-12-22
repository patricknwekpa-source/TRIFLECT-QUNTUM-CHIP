# Repository hygiene policy — TRIFLECT

**Reviewed:** 22 December 2026  
**Scope:** tracked files, generated simulation outputs, local development artifacts and GitHub Actions dependencies.

## What stays tracked

The repository's source of truth is its Python simulation and validation code, machine-readable configuration/templates, engineering documentation, original SVG diagrams and reproducible text-based reports.

The existing CSV/JSON/SVG result records under `results/` are intentionally retained. They preserve reproducible historical reference outputs, their configuration/provenance, and the limitations under which they were generated. They are not raw TRIFLECT device measurements. Removing them would erase context needed to interpret earlier modelling work.

The older overview directories `01_mode_profile/`, `02_dbr_mirror/`, `03_diamond_cavity/` and `04_quantum_protocol/` are retained as short topic landing pages. Their descriptions have been refreshed to avoid contradicting the newer solver/model status. They are not duplicate solver implementations.

## What must not be committed

Local interpreter environments, bytecode, test caches, coverage output, editor swap files, build directories, distribution directories and generated transient files must remain untracked. The root `.gitignore` contains the required patterns and CI checks that no matching paths are already tracked.

Generated GDS/OAS, NumPy archives and mesh/field files should normally be uploaded as workflow artifacts or placed in a separately reviewed data store. Before any such binary is committed, document its purpose, source/configuration hash, size, owner and retention need. The hygiene audit reports these formats for review rather than deleting them automatically.

## GitHub Actions

External actions in `.github/workflows/` are pinned to full 40-character commit references. The commit references were resolved from the official action repositories' major-version tags during this review. The workflow explicitly grants only `contents: read`; untrusted pull requests do not use `pull_request_target`.

Dependabot is configured for weekly pip and GitHub Actions update pull requests. Action updates must still be reviewed: resolve the desired upstream tag to a commit, inspect its release/change notes, update the SHA, and let the complete workflow pass.

## Automated checks

Run:

```bash
python tools/repository_hygiene.py
python tests/verify_repository_hygiene.py
```

The audit inspects tracked Git index paths (not arbitrary untracked files), required ignore patterns, immutable action refs and workflow permissions. It preserves documented text-based results. A pass is a repository hygiene check, not a security certification.

## Removal decision for this review

No tracked interpreter cache, local virtual environment, build/distribution directory or temporary editor artifact was present in the inspected repository tree. No text-based result file was removed because each is documented and contributes provenance or historical comparison value. Stale overview pages were updated rather than deleted so existing navigation paths remain valid.

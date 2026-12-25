# TRIFLECT single-node measurement handoff v0.1

## Purpose

This is a provenance preflight around the existing CSV ingestion validator. It prepares a handoff package for independent review by linking one sample-custody record, the five-dataset ingestion manifest, instrument identification and calibration evidence. It does not replace the physical-characterisation intake, evidence-linkage gate, reviewed single-node package validator or uncertainty-aware analysis gate.

## Required handoff records

The handoff manifest is `config/single_node_measurement_handoff_v0_1.json`. Complete it only when the qualified facility's source records are available.

For the sample, provide a JSON custody record with:
- the same `sample_id` used throughout the project;
- wafer/chip identifier and process revision;
- chronologically ordered custody events, each with timezone-aware timestamp, event code, from/to role identifiers and a controlled record reference.

Use role identifiers rather than personal names, email addresses or contact details.

For each of the five measurement datasets, provide:
- instrument model and facility serial identifier;
- acquisition-software name/version (version string is mandatory);
- calibration record ID matching the ingestion manifest;
- repository-relative calibration certificate/report path and SHA-256.

The referenced calibration file may be a certificate or facility report in its native format. The validator hashes the file but does not parse or authenticate it. Keep access-controlled originals at the facility and include only approved handoff copies in the repository.

## Validation

Run:

```bash
python tools/validate_single_node_measurement_handoff.py --expect-blocked
python tests/verify_single_node_measurement_handoff.py
```

For a completed handoff, set the handoff status to `READY_FOR_REVIEW`, populate the manifest and hashes, then run:

```bash
python tools/validate_single_node_measurement_handoff.py
```

A successful report is `PASS_HANDOFF_FOR_INDEPENDENT_REVIEW`. It confirms structural consistency, sample identity, file hashes, calibration chronology and the existing ingestion QC result. It is not measurement approval, data authentication, evidence-status promotion or authorization to run a physical model.

## Preservation and scientific boundary

Raw CSV exports and calibration documents are read only. The handoff validator does not stage or rewrite canonical data, change physical-characterisation package status, or authorize a solver, mask, fabrication or two-node entanglement claim. Preserve original acquisition files, checksums, facility calibration records and the full custody chain.

All positive tests use temporary synthetic files only. No TRIFLECT sample measurements are created or implied. Physical measurements and sign-off must come from qualified facilities and responsible reviewers.

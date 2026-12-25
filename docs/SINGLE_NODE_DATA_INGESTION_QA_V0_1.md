# TRIFLECT single-node data ingestion and QC v0.1

This layer precedes uncertainty-aware fitting. It checks the documented data hand-off and writes canonical CSV copies. It does not replace the physical-characterisation linkage gate, reviewed single-node package validator, or measurement-analysis gate.

## Input contract

Version 0.1 accepts UTF-8 CSV exports only. Native instrument formats require a separately reviewed, versioned adapter; do not rename binary exports or replace raw exports with manually transcribed values.

Each dataset record must include immutable source path and SHA-256, unique dataset ID, same-sample ID, timezone-aware acquisition timestamp, instrument and operator IDs, calibration record ID/date/method, and explicit column mappings. Every dataset has a fixed canonical column contract and every mapping declares source and canonical units plus numeric scale and offset. Conversion is canonical = source * scale + offset. No unit guessing is performed. Uncertainty conversions require a positive scale and zero offset; uncertainties must remain positive, counts must be non-negative integers, and integration time must be positive. Dataset IDs must be unique across the batch.

## Quality checks

The validator checks sample identity, provenance, declared verified calibration metadata, source existence and hash, CSV headers, required fields, row completeness, finite numeric values, explicit mappings, and conversion validity. It rejects path traversal and never modifies raw exports.

A complete run writes canonical CSVs and a JSON report under build/single_node_ingestion/. The status PASS_QC_FOR_REVIEW is a preflight result only. Calibration status is declared, not independently authenticated; this tool cannot certify instrument operation or reviewer competence.

## Downstream sequence

1. A qualified facility retains raw exports and calibration records.
2. A data custodian completes the manifest and verifies hashes.
3. Run the blank-template check in CI.
4. For a complete hand-off, run the validator and independently review its report and canonical files.
5. Link original sample-specific datasets through the existing physical-characterisation and single-node evidence gates.
6. Populate the analysis configuration only after its own linkage and review requirements pass.

Do not silently substitute staged canonical CSVs for original files referenced by the physical evidence linkage manifest. Preserve both provenance layers.

## Scientific boundary

All positive tests use synthetic temporary files. No physical measurements are included. The tool does not alter intake statuses, authorize solvers, release masks, authorize fabrication, or establish a measured quantum gate or two-node entanglement. Physical characterisation remains the responsibility of qualified facilities and reviewers.

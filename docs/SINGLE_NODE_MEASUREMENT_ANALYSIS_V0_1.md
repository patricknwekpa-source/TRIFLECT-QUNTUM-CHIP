# TRIFLECT single-node measurement analysis v0.1

**Status:** analysis framework implemented; the project measurement templates remain blank and blocked. No TRIFLECT spectroscopy, cavity sweep or complex-reflection measurement is supplied by this change.

**Entry point:** \`tools/analyze_single_node_measurements.py\`  
**Configuration:** \`config/single_node_measurement_analysis_v0_1.json\`  
**Output directory:** \`results/single_node_measurement_analysis/\`

## Purpose and gate order

This is a read-only analysis stage downstream of the sample-linked evidence package. It does not replace the existing evidence validators. Before it analyses any source file, it requires:

1. The PR #27 physical-characterisation-to-single-node source linkage validator to return \`PASS_SOURCE_LINKAGE\`.
2. The existing \`validate_single_node_package.py\` validator to return \`SINGLE_NODE_EVIDENCE_PACKAGE_VALIDATED\`, including its raw-file hashes, same-sample checks, independent-review records, measured motion/resonance/reflection chain and heralded-process evidence.
3. A selected raw SnV spectral scan to appear as a unique \`dataset_id\` in the measured \`cryogenic_snv_spectroscopy\` package for that same sample, with a matching SHA-256.
4. The PR #30 sample-custody/calibration handoff validator to return `PASS_HANDOFF_FOR_INDEPENDENT_REVIEW`; its sample ID, SnV dataset ID, source path and SHA-256 must agree with the intake record used by analysis.

The analysis config must be explicitly changed from \`INCOMPLETE_NOT_AUTHORIZED\` to \`READY_FOR_ANALYSIS\`, and populated with the physical sample ID, SnV spectroscopy dataset ID, raw-file SHA-256 and current linkage-manifest SHA-256. This status only permits the analysis workflow to start after all upstream evidence and handoff gates pass; the resulting report still remains pending qualified review.

The analysis runner validates the handoff manifest at `config/single_node_measurement_handoff_v0_1.json` (or the path supplied with `--handoff`). It rejects a sample, dataset ID, raw path or digest mismatch between the handoff and the spectroscopy record. The resulting `summary.json` embeds the handoff validation report, including the sample-custody hash, ingestion-manifest hash, instrument/software metadata and calibration-record hashes. These checks establish structural consistency and file integrity only; facility records and operator credentials are not independently authenticated.

## SnV spectroscopy input

The selected raw CSV must contain these numeric columns:

| Column | Meaning | Unit |
|---|---|---|
| \`frequency_offset_MHz\` | Calibrated frequency offset from the scan reference | MHz |
| \`signal_counts\` | Recorded signal at each frequency point | counts |
| \`signal_std_counts\` | Standard uncertainty for the signal point | counts |

The fit is a weighted Lorentzian line with a linear baseline. The report records the fitted line centre and FWHM, the full fit covariance, standard uncertainties, reduced chi-square and 95% intervals from deterministic multivariate-normal draws of the fitted-parameter covariance. The fit is a diagnostic single-line model; multiple unresolved emitters, spectral diffusion, scan hysteresis or other line shapes require a separately reviewed model.

The frequency offset is relative to the acquisition reference. It is not converted into an absolute optical transition frequency unless the source metadata provide a calibrated reference. The spectral fit does not independently assign SnV site class, crystal orientation or dipole basis; those remain separate fields in the physical-characterisation intake.

## Cavity resonance and complex reflection

The cavity-resonance diagnostic uses the already-linked \`cavity_resonance_sweep\` CSV from the single-node package. It performs a weighted linear fit of measured cavity resonance versus displacement, returns the full two-parameter covariance and an approximate 95% interval for the local frequency-shift sensitivity. Its fitted slope is cross-checked against the existing single-node validator's fit before any report is written.

The complex-reflection diagnostic uses the already-validated spin-resolved reflection CSV and the predictions from the existing cavity-QED validator. It plots the measured and modelled real and imaginary quadratures for both spin branches. It also pairs spin-0 and spin-1 measurements at matching displacement/probe settings and propagates the existing \`amplitude_std\` convention to the complex-contrast magnitude using Monte Carlo draws.

For the contrast calculation, \`amplitude_std\` is treated as the independent standard uncertainty of each real and imaginary field quadrature, consistent with the established single-node validator. Shared phase-reference, detector-gain or calibration covariance is not inferred; those uncertainties must remain documented in the source calibration register and reviewed separately.

## Outputs

A successful analysis writes:

- \`summary.json\` — sample and dataset IDs, source SHA-256 values, fit parameters, covariance, uncertainty intervals, diagnostic statuses and limitations.
- \`derived_metrics.csv\` — line centre, linewidth, cavity sensitivity and detuning sensitivity with standard uncertainties and 95% intervals.
- \`snv_spectrum_fit.svg\` — raw SnV spectrum and weighted line fit.
- \`cavity_resonance_sensitivity.svg\` — measured cavity resonance, fitted sensitivity and fit interval.
- \`spin_resolved_complex_reflection.svg\` — measured and modelled complex-field quadratures by spin branch.
- \`spin_reflection_contrast.svg\` — paired complex spin-branch contrast with propagated intervals.

All raw data and provenance records are read only. The tool does not edit the physical-characterisation intake, promote any package to \`MEASURED\`, change the existing readiness report, launch device-specific solvers or authorize layout release, mask generation, fabrication or two-node entanglement claims.

## Running and testing

After qualified staff have populated and reviewed the underlying measurement package and hashes:

\`\`\`bash
python tools/analyze_single_node_measurements.py \\
  --config config/single_node_measurement_analysis_v0_1.json \\
  --linkage config/single_node_evidence_linkage_v0_1.json \\
  --handoff config/single_node_measurement_handoff_v0_1.json
\`\`\`

Run the fail-closed template and synthetic software tests with:

\`\`\`bash
python tools/analyze_single_node_measurements.py --expect-blocked
python tests/verify_single_node_measurement_analysis.py
\`\`\`

The positive tests use synthetic in-memory data only. They verify the line fit, cavity covariance, complex contrast uncertainty, plot generation and rejection of incomplete or inconsistent inputs. They do not constitute physical measurements or device validation.

## Acquisition interface boundary

This increment defines the raw-export schema and analysis hand-off, not vendor-specific instrument-control drivers. No instrument was specified, and the repository cannot infer one. Qualified facility software should preserve native raw exports, sample registration, calibration files, acquisition metadata and software versions before those exports are attached to the intake. Instrument operation is outside this script and this document.

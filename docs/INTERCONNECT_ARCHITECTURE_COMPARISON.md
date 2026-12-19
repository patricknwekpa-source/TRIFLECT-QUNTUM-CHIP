# TRIFLECT versus conventional interconnect comparison

## Objective

The architecture claim should be tested by asking whether TRIFLECT improves the rate, quality or robustness of remote spin-spin entanglement relative to a conventional spin-photon interconnect under matched conditions. The comparison is not a comparison of mirror reflectance against gate fidelity.

## Required matched conditions

The reviewed input records the same:
- spin species and host material;
- operating wavelength and temperature;
- separation between remote nodes;
- source-quality record;
- detector configuration and detector-calibration record;
- target Bell state.

The architecture-specific repetition rate may differ, but it must come from each model's actual attempt-cycle timing. A higher nominal repetition rate must not be assumed merely because an architecture has fewer stated operations.

## Paired scenarios

Each architecture supplies the same ordered scenario IDs. Each scenario contains:
- herald probability per attempted node-pair preparation;
- conditional Bell-state fidelity;
- attempt repetition rate in Hz.

The tool calculates entanglement generation rate as

\[
R_{\mathrm{ent}}=P_{\mathrm{herald}}\,f_{\mathrm{attempt}}.
\]

It reports the three quantities separately and compares paired differences and scenario percentiles. This prevents a high conditional fidelity at very low success probability from being mistaken for high throughput.

## Output and interpretation

The report includes means, standard deviations, 5th/50th/95th percentiles, paired differences, the fraction of scenarios where TRIFLECT has higher rate/fidelity, and a simple Pareto-dominance classification.

The supplied scenario percentiles are not confidence intervals unless the ensemble has a defensible probability model. Both models should use the same paired draws for common uncertainties such as source quality, temperature and detector calibration.

A fair comparison also requires the architecture model provenance to disclose omitted effects. A conventional baseline must not be made artificially weak, and TRIFLECT cannot claim an advantage by comparing its ideal internal model with a loss-inclusive baseline.

## Run

The blank template is deliberately blocked:

    python simulations/interconnect_architecture_comparison.py --expect-blocked
    python tests/verify_interconnect_architecture_comparison.py

After both architecture models have reviewed results, populate a separate file based on config/interconnect_architecture_comparison_template.json and run:

    python simulations/interconnect_architecture_comparison.py --config config/interconnect_architecture_comparison_reviewed.json

## Metric boundary

This tool compares a heralded remote-entanglement primitive. It reports conditional Bell-state fidelity and entanglement generation rate. It does not calculate logical average gate fidelity. A logical gate comparison requires a specified target unitary and outcome-resolved process characterization, using the separate TRIFLECT heralded gate analysis.

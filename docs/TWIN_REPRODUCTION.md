# Reproduce the junction study

Start with the commit containing this study. Record its SHA with `git rev-parse HEAD`. A standalone bundle can be created using `python tools/package_twin.py`. Extract `build/triflect-replay.zip` into an empty directory. Run commands from its root. The archive contains the required model inputs, source, tests and results. It omits other project studies, media and installed dependencies.

## Read first

Open `results/twin/index.html` directly in a modern browser after downloading it. No server, network or video is required. See [the research note](TRIFLECT_CONTACT_STUDY.md) for assumptions. All data are synthetic. No operating, fabrication or solver authorizations are granted.

## Verify an extracted bundle

The recorded development environment used Python 3.12, NumPy 2.3.5, SciPy 1.17.0 and GNU C++ 14.2 with OpenMP on Linux. Use Node.js for the lightweight UI checks. The full repository has its own dependencies. Use an isolated environment for this snapshot.

```bash
set -eu
sha256sum -c SHA256SUMS
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install numpy==2.3.5 scipy==1.17.0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
python tests/check_contact_integral.py
python tests/verify_twin.py --replay
node tests/twin_ui.cjs
python simulations/propagate.py --compare
```

Do not disable Python assertions. Checksums detect local changes and do not establish authorship. Skip the checksum line when working from Git. The integral test uses a separate discretization of the same elastic assumptions. The replay recalculates static, pulse and feedback rows and uses stored electromagnetic and emission data. It compares numbers with relative tolerance 2e-6 and absolute tolerance 2e-7. The Node test exercises the saved page logic with DOM doubles. Inspect layout separately in a browser.

The final command recompiles the 3D solver in a temporary directory, runs all nine jobs and compares flux records (relative tolerance 2e-4, absolute 2e-5). Allow several minutes or longer on a CPU. For just the straight control use `--control`. These tolerances test reproducibility, not convergence. Raw Fourier sums have arbitrary normalization and cannot be compared as powers across grids.

## Regenerate in a disposable copy

```bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
python simulations/stack_review.py
python simulations/propagate.py
python simulations/twin.py
python tests/verify_twin.py
node tests/twin_ui.cjs
```

This replaces the local result files. Inspect differences before accepting a changed baseline. Preserve negative results, flux residuals, mesh settings and compiler versions. The three files in `results/twin` provide the raw optical records, combined snapshot and self-contained viewer. Capture the compiler version and environment separately when reporting a reproduction.

In the full repository also run `python tests/verify_extension_review.py` and `python tests/verify_predictive.py` after generating their upstream reports. Physical measurements must enter the separate sample-linked ingestion workflow. Never relabel these synthetic rows as calibration.

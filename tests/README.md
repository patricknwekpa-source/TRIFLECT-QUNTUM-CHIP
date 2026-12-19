# Tests

Run `python verify.py` from the repository root. It reruns the v7 baseline models and the v8 sensitivity suite in temporary directories, then checks numerical invariants and required output files.

The GitHub Actions workflow runs these checks on Python 3.12 for pushes and pull requests.

The tests check software execution and selected model invariants only. They do not validate a fabricated device, certify full-vector electromagnetic behaviour, demonstrate spin-photon coupling or establish quantum entanglement.
# Tests

Run the complete software checks from the repository root:

```bash
python tools/validate_project_inputs.py
python verify.py
python tests/check_design_gates.py
```

GitHub Actions runs these on Python 3.12. The separate GDS job installs GDSTK and the KLayout Python API, generates both the simple and hierarchical concept GDS files, and reads them back.

The design-gate test deliberately confirms that missing physical inputs block AlN screening, nanobeam pattern generation, SiN test-layout generation and fabrication readiness. This is an expected PASS state, not a missing-test failure.

These checks validate configuration structure, code execution, numerical invariants and conceptual GDS structure only. They do not validate a fabricated device, certify full-vector electromagnetic behaviour, establish a quantum protocol or constitute foundry DRC/LVS.
#!/usr/bin/env python3
"""Confirm the blank physical cross-section template is rejected by default."""
from __future__ import annotations
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
command = [
    sys.executable,
    str(ROOT / "tools" / "validate_device_cross_section.py"),
    "--config", str(ROOT / "config" / "device_cross_section_template.json"),
    "--expect-blocked",
]
subprocess.run(command, cwd=ROOT, check=True)
print("Physical cross-section template fail-closed gate passed.")

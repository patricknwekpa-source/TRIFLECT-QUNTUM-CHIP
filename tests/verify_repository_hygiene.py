#!/usr/bin/env python3
"""Regression tests for tracked-file and workflow supply-chain hygiene."""
from __future__ import annotations

import importlib.util
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "repository_hygiene.py"
SPEC = importlib.util.spec_from_file_location("repository_hygiene", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load repository_hygiene module.")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def make_repo(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q")
    git(root, "config", "user.name", "TRIFLECT test")
    git(root, "config", "user.email", "triflect-test@example.invalid")
    (root / ".gitignore").write_text(
        "\n".join(sorted(MODULE.REQUIRED_GITIGNORE_PATTERNS)) + "\n",
        encoding="utf-8",
    )
    workflow_dir = root / ".github" / "workflows"
    workflow_dir.mkdir(parents=True)
    (workflow_dir / "verify.yml").write_text(
        "name: test\npermissions:\n  contents: read\njobs:\n"
        "  check:\n    steps:\n"
        "      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4\n",
        encoding="utf-8",
    )
    (root / "README.md").write_text("Tracked source documentation.\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "test fixture")


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="triflect-hygiene-") as tmp:
        clean = Path(tmp) / "clean"
        make_repo(clean)
        result = MODULE.audit(clean)
        assert result["status"] == "PASS", result["issues"]
        assert result["tracked_file_count"] == 3

        dirty = Path(tmp) / "dirty"
        make_repo(dirty)
        cache = dirty / "build" / "gds" / "stale.gds"
        cache.parent.mkdir(parents=True)
        cache.write_bytes(b"not a mask; generated fixture")
        pycache = dirty / "tests" / "__pycache__" / "old.pyc"
        pycache.parent.mkdir(parents=True)
        pycache.write_bytes(b"temporary bytecode")
        git(dirty, "add", "-f", "build/gds/stale.gds", "tests/__pycache__/old.pyc")
        git(dirty, "commit", "-qm", "intentionally dirty fixture")
        dirty_result = MODULE.audit(dirty)
        assert dirty_result["status"] == "FAIL"
        assert any("Tracked transient-directory content" in item for item in dirty_result["issues"])
        assert any("Tracked temporary/cache file" in item for item in dirty_result["issues"])

        mutable = Path(tmp) / "mutable"
        make_repo(mutable)
        workflow = mutable / ".github" / "workflows" / "verify.yml"
        workflow.write_text(
            "name: test\npermissions:\n  contents: read\njobs:\n"
            "  check:\n    steps:\n      - uses: actions/checkout@v4\n",
            encoding="utf-8",
        )
        git(mutable, "add", str(workflow.relative_to(mutable)))
        git(mutable, "commit", "-qm", "mutable action fixture")
        mutable_result = MODULE.audit(mutable)
        assert mutable_result["status"] == "FAIL"
        assert any("mutable action ref" in item for item in mutable_result["issues"])

    print("PASS: clean tracked source and text-based documentation are preserved.")
    print("PASS: tracked build/cache files and mutable GitHub Action refs are rejected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Audit tracked repository files and GitHub Actions workflow hygiene.

This tool intentionally preserves documented text-based simulation outputs.
It rejects tracked interpreter caches, build products, editor temporaries and
known transient directories, and requires immutable SHA references for actions.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any

REQUIRED_GITIGNORE_PATTERNS = {
    ".venv/",
    "venv/",
    "__pycache__/",
    ".pytest_cache/",
    ".mypy_cache/",
    ".ruff_cache/",
    "build/",
    "dist/",
    "*.py[cod]",
    "*.tmp",
    ".DS_Store",
    "Thumbs.db",
    ".coverage",
    ".coverage.*",
    "htmlcov/",
    ".tox/",
    ".nox/",
    ".hypothesis/",
    ".cache/",
    "*.swp",
    "*.swo",
}
EPHEMERAL_DIRS = {
    ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", "build", "dist", "htmlcov", ".tox", ".nox",
    ".hypothesis", ".cache",
}
EPHEMERAL_SUFFIXES = {
    ".pyc", ".pyo", ".tmp", ".swp", ".swo",
}
GENERATED_BINARY_SUFFIXES = {
    ".gds", ".oas", ".npz", ".npy", ".h5", ".hdf5",
    ".vtk", ".vtu", ".msh",
}
ACTION_USES = re.compile(r"(?m)^\s*(?:-\s*)?uses:\s*([^\s#]+)")
SHA_REF = re.compile(r"^[0-9a-f]{40}$")


def git_tracked_blobs(root: Path) -> list[tuple[str, str]]:
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--stage", "-z"],
        text=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "git ls-files failed; run this audit from a checked-out Git repository. "
            + result.stderr.decode("utf-8", errors="replace")
        )
    entries: list[tuple[str, str]] = []
    for raw_entry in result.stdout.split(b"\0"):
        if not raw_entry:
            continue
        metadata, separator, raw_path = raw_entry.partition(b"\t")
        if not separator:
            raise RuntimeError("Could not parse git ls-files --stage output.")
        fields = metadata.decode("ascii", errors="strict").split()
        if len(fields) != 3:
            raise RuntimeError("Unexpected git ls-files stage record.")
        mode, blob_sha, stage = fields
        if stage != "0":
            raise RuntimeError(f"Unmerged index entry detected for {raw_path!r}.")
        if mode == "160000":
            # Submodule gitlinks are references, not file blobs.
            continue
        path = raw_path.decode("utf-8", errors="surrogateescape")
        entries.append((path, blob_sha))
    return entries


def audit(root: Path) -> dict[str, Any]:
    root = root.resolve()
    issues: list[str] = []
    warnings: list[str] = []
    gitignore_path = root / ".gitignore"
    if not gitignore_path.is_file():
        issues.append(".gitignore is missing.")
        ignore_lines: set[str] = set()
    else:
        ignore_lines = {
            line.strip()
            for line in gitignore_path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        }
    for pattern in sorted(REQUIRED_GITIGNORE_PATTERNS - ignore_lines):
        issues.append(f".gitignore is missing required local-artifact pattern: {pattern}")

    tracked = git_tracked_blobs(root)
    generated_binary: list[str] = []
    largest: list[tuple[str, int]] = []
    for path, blob_sha in tracked:
        parts = set(Path(path).parts)
        basename = Path(path).name
        suffix = Path(path).suffix.lower()
        if parts & EPHEMERAL_DIRS:
            issues.append(f"Tracked transient-directory content: {path}")
        if suffix in EPHEMERAL_SUFFIXES or basename in {".coverage"}:
            issues.append(f"Tracked temporary/cache file: {path}")
        if suffix in GENERATED_BINARY_SUFFIXES:
            generated_binary.append(path)
        size_result = subprocess.run(
            ["git", "-C", str(root), "cat-file", "-s", blob_sha],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if size_result.returncode != 0:
            issues.append(f"Could not inspect tracked blob size for {path}.")
            continue
        try:
            size = int(size_result.stdout.strip())
        except ValueError:
            issues.append(f"Invalid tracked blob size for {path}.")
            continue
        if size >= 5 * 1024 * 1024:
            largest.append((path, size))

    workflow_dir = root / ".github" / "workflows"
    workflow_files = sorted(
        list(workflow_dir.glob("*.yml")) + list(workflow_dir.glob("*.yaml"))
    ) if workflow_dir.is_dir() else []
    if not workflow_files:
        warnings.append("No GitHub Actions workflow files were found.")
    for workflow in workflow_files:
        content = workflow.read_text(encoding="utf-8")
        for action_ref in ACTION_USES.findall(content):
            if action_ref.startswith("./") or action_ref.startswith("docker://"):
                continue
            if "@" not in action_ref:
                issues.append(f"{workflow.relative_to(root)} uses an action without a ref: {action_ref}")
                continue
            action_name, ref = action_ref.rsplit("@", 1)
            if not SHA_REF.fullmatch(ref):
                issues.append(
                    f"{workflow.relative_to(root)} uses mutable action ref {action_name}@{ref}; "
                    "pin a verified full 40-character commit SHA."
                )
        if not re.search(r"(?m)^permissions:\s*\n(?:[ \t]+contents:\s*read\s*\n)", content):
            issues.append(
                f"{workflow.relative_to(root)} must declare explicit read-only contents permission."
            )
        if re.search(r"(?m)^\s*pull_request_target\s*:", content):
            issues.append(
                f"{workflow.relative_to(root)} uses pull_request_target; review before allowing untrusted PR code."
            )
        if re.search(r"(?m)^\s*permissions:\s*write-all\s*$", content):
            issues.append(f"{workflow.relative_to(root)} grants broad write-all workflow permissions.")

    if generated_binary:
        warnings.append(
            "Generated binary simulation/layout files are tracked; review whether they belong in CI artifacts instead: "
            + ", ".join(sorted(generated_binary))
        )
    if largest:
        warnings.append(
            "Tracked files >=5 MiB require explicit review: "
            + ", ".join(f"{p} ({n} bytes)" for p, n in sorted(largest, key=lambda item: item[1], reverse=True))
        )

    return {
        "status": "PASS" if not issues else "FAIL",
        "tracked_file_count": len(tracked),
        "workflow_file_count": len(workflow_files),
        "generated_binary_paths": sorted(generated_binary),
        "large_tracked_files": [
            {"path": p, "bytes": n}
            for p, n in sorted(largest, key=lambda item: item[1], reverse=True)
        ],
        "issues": issues,
        "warnings": warnings,
        "policy": {
            "preserve_text_based_results": True,
            "ignore_local_caches_and_build_outputs": True,
            "require_immutable_action_refs": True,
            "require_read_only_contents_permission": True,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        report = audit(args.root)
    except (OSError, RuntimeError, UnicodeError) as exc:
        print(json.dumps({"status": "ERROR", "reason": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

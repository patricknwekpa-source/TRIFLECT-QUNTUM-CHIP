#!/usr/bin/env python3
"""Compare reconstructed SiN200 638 nm GDS geometry with a pinned upstream reference.

The upstream GDS is downloaded temporarily, verified against its Git blob SHA-1,
and deleted with the temporary directory. Only a comparison report is retained.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "sin200_reference_grating_638_test_v0_1.json"
DEFAULT_GENERATED = (
    ROOT
    / "build"
    / "gds"
    / "sin200_combined_layer_component_test_only"
    / "TRIFLECT_SIN200_N638_COMBINED_LAYER_REFERENCE_COMPONENT_TEST_ONLY_NOT_FOR_FABRICATION.gds"
)
DEFAULT_REPORT = (
    ROOT
    / "build"
    / "gds"
    / "sin200_combined_layer_component_test_only"
    / "TRIFLECT_SIN200_REFERENCE_GDS_LAYER_COMPARISON.json"
)
MAX_REFERENCE_BYTES = 10 * 1024 * 1024


class ReferenceComparisonError(RuntimeError):
    """Raised when the pinned reference cannot be verified or geometry differs."""


def git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def fetch_reference(reference: dict, destination: Path) -> bytes:
    url = str(reference["raw_url"])
    request = Request(
        url,
        headers={
            "User-Agent": "TRIFLECT-SiN200-reference-geometry-verifier",
            "Accept": "application/octet-stream",
        },
    )
    try:
        with urlopen(request, timeout=45) as response:
            data = response.read(MAX_REFERENCE_BYTES + 1)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise ReferenceComparisonError(
            f"Could not retrieve the pinned upstream reference GDS: {exc}"
        ) from exc

    if len(data) > MAX_REFERENCE_BYTES:
        raise ReferenceComparisonError("Reference GDS exceeds the 10 MiB safety limit.")
    actual_blob = git_blob_sha1(data)
    expected_blob = str(reference["git_blob_sha1"])
    if actual_blob != expected_blob:
        raise ReferenceComparisonError(
            f"Reference Git blob SHA-1 mismatch: expected {expected_blob}, got {actual_blob}."
        )
    expected_size = int(reference["byte_size"])
    if len(data) != expected_size:
        raise ReferenceComparisonError(
            f"Reference byte-size mismatch: expected {expected_size}, got {len(data)}."
        )
    destination.write_bytes(data)
    return data


def load_region(path: Path, layer_number: int, datatype: int):
    import klayout.db as kdb

    layout = kdb.Layout()
    layout.read(str(path))
    layer_index = layout.find_layer(layer_number, datatype)
    if layer_index is None:
        raise ReferenceComparisonError(
            f"{path.name} does not contain GDS layer {layer_number}/{datatype}."
        )
    top = layout.top_cell()
    if top is None:
        raise ReferenceComparisonError(f"{path.name} has no top cell.")
    region = kdb.Region(top.begin_shapes_rec(layer_index)).merged()
    if region.is_empty():
        raise ReferenceComparisonError(
            f"{path.name} has an empty geometry region on {layer_number}/{datatype}."
        )
    return float(layout.dbu), region


def bbox_um(region, dbu: float) -> dict[str, float]:
    box = region.bbox()
    return {
        "left": box.left * dbu,
        "bottom": box.bottom * dbu,
        "right": box.right * dbu,
        "top": box.top * dbu,
        "width": box.width() * dbu,
        "height": box.height() * dbu,
    }


def compare_layer(reference_path: Path, generated_path: Path, layer: str) -> dict:
    import klayout.db as kdb

    layer_number_text, datatype_text = layer.split("/", 1)
    layer_number, datatype = int(layer_number_text), int(datatype_text)
    reference_dbu, reference_region = load_region(reference_path, layer_number, datatype)
    generated_dbu, generated_region = load_region(generated_path, layer_number, datatype)
    if abs(reference_dbu - generated_dbu) > 1e-15:
        raise ReferenceComparisonError(
            f"Database-unit mismatch on {layer}: reference={reference_dbu}, generated={generated_dbu}."
        )
    difference = (reference_region ^ generated_region).merged()
    difference_area = difference.area() * reference_dbu * reference_dbu
    exact = difference.is_empty()
    result = {
        "layer": layer,
        "exact_geometry_match": exact,
        "reference_merged_region_count": reference_region.count(),
        "generated_merged_region_count": generated_region.count(),
        "symmetric_difference_region_count": difference.count(),
        "symmetric_difference_area_um2": difference_area,
        "reference_bbox_um": bbox_um(reference_region, reference_dbu),
        "generated_bbox_um": bbox_um(generated_region, generated_dbu),
        "comparison_coordinates": "Original source coordinates; no translation, rotation, scaling or snapping allowance.",
    }
    if not exact:
        box = difference.bbox()
        result["difference_bbox_um"] = {
            "left": box.left * reference_dbu,
            "bottom": box.bottom * reference_dbu,
            "right": box.right * reference_dbu,
            "top": box.top * reference_dbu,
        }
    return result


def compare(config_path: Path, generated_path: Path, report_path: Path) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    reference = config["reference_gds_validation"]
    if reference.get("status") not in {"PINNED_REFERENCE_COMPARISON_CI_PENDING", "EXACT_LAYER_GEOMETRY_MATCH_CI_PASS"}:
        raise ReferenceComparisonError("Reference comparison config has an unsupported review status.")
    if not generated_path.is_file():
        raise ReferenceComparisonError(f"Generated GDS does not exist: {generated_path}")

    generated_sha256 = hashlib.sha256(generated_path.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix="triflect-sin200-reference-") as temp_dir:
        reference_path = Path(temp_dir) / "upstream_reference.gds"
        reference_bytes = fetch_reference(reference, reference_path)
        layer_results = [
            compare_layer(reference_path, generated_path, layer)
            for layer in reference["compared_layers"]
        ]
        all_exact = all(item["exact_geometry_match"] for item in layer_results)
        report = {
            "schema_version": "TRIFLECT_SIN200_REFERENCE_GDS_LAYER_COMPARISON_V0_1",
            "status": "EXACT_LAYER_GEOMETRY_MATCH" if all_exact else "LAYER_GEOMETRY_MISMATCH",
            "generated_gds": generated_path.name,
            "generated_gds_sha256": generated_sha256,
            "reference": {
                "repository": reference["repository"],
                "commit_sha": reference["source_commit_sha"],
                "path": reference["path"],
                "git_blob_sha1": git_blob_sha1(reference_bytes),
                "sha256": hashlib.sha256(reference_bytes).hexdigest(),
                "byte_size": len(reference_bytes),
                "root_repository_license": reference["root_repository_license"],
                "reference_binary_retained": False,
            },
            "database_unit_um": 0.001,
            "layers": layer_results,
            "method": "KLayout merged-region symmetric difference on the source layers, without geometric alignment.",
            "release_boundary": {
                "process_selected": False,
                "production_process_binding_applied": False,
                "field_polarity_confirmed": False,
                "proprietary_foundry_drc_executed": False,
                "foundry_signoff": False,
                "619nm_performance_validated": False,
                "fabrication_authorized": False,
                "not_for_fabrication": True,
            },
        }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if not all_exact:
        raise ReferenceComparisonError(
            "Layer-by-layer geometry mismatch: "
            + ", ".join(item["layer"] for item in layer_results if not item["exact_geometry_match"])
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--generated", type=Path, default=DEFAULT_GENERATED)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    try:
        result = compare(args.config, args.generated, args.report)
    except (ReferenceComparisonError, KeyError, TypeError, ValueError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    print("PASS: generated SiN200 GDS matches the pinned upstream 638 nm reference on every compared layer.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

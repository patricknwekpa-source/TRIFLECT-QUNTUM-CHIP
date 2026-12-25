#!/usr/bin/env python3
"""Verify pinned SiN200 638 nm 2x2 MMI and MZI source references."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import klayout.db as kdb
import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "sin200_mmi_mzi_reference_test_v0_1.json"
DEFAULT_REPORT = (
    ROOT / "build" / "gds" / "sin200_mmi_mzi_reference_test_only"
    / "TRIFLECT_SIN200_MMI_MZI_REFERENCE_TEST_REPORT.json"
)
MAX_REFERENCE_BYTES = 10 * 1024 * 1024
TOL = 1e-9


class ReferenceTestError(RuntimeError):
    """Raised when a pinned source reference or integration assertion fails."""


def git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def fetch_reference(name: str, entry: dict, directory: Path) -> tuple[Path, dict]:
    request = Request(
        str(entry["raw_url"]),
        headers={
            "User-Agent": "TRIFLECT-SiN200-MMI-MZI-reference-verifier",
            "Accept": "application/octet-stream",
        },
    )
    try:
        with urlopen(request, timeout=45) as response:
            payload = response.read(MAX_REFERENCE_BYTES + 1)
    except (HTTPError, URLError, TimeoutError) as exc:
        raise ReferenceTestError(f"Could not retrieve pinned {name} reference: {exc}") from exc

    data = payload

    if len(data) > MAX_REFERENCE_BYTES:
        raise ReferenceTestError(f"Pinned {name} reference exceeds the 10 MiB limit.")

    actual_blob = git_blob_sha1(data)
    expected_blob = str(entry["git_blob_sha1"])
    if actual_blob != expected_blob:
        raise ReferenceTestError(
            f"{name} Git blob mismatch: expected {expected_blob}, received {actual_blob}."
        )
    expected_size = entry.get("byte_size")
    if isinstance(expected_size, bool) or not isinstance(expected_size, int) or expected_size <= 0:
        raise ReferenceTestError(f"{name} must declare a positive pinned byte_size.")
    if len(data) != expected_size:
        raise ReferenceTestError(
            f"{name} byte-size mismatch: expected {expected_size}, received {len(data)}."
        )

    destination = directory / f"{name}__{Path(str(entry['path'])).name}"
    destination.write_bytes(data)
    return destination, {
        "path": entry["path"],
        "git_blob_sha1": actual_blob,
        "sha256": hashlib.sha256(data).hexdigest(),
        "byte_size": len(data),
        "temporary_download_only": True,
    }


def number_close(actual, expected: float, label: str) -> None:
    if not math.isclose(float(actual), float(expected), rel_tol=0.0, abs_tol=TOL):
        raise ReferenceTestError(f"{label}: expected {expected}, received {actual}.")


def validate_source_recipe(source_text: str) -> None:
    required = (
        "mmi2x2_n638 = partial(",
        "length_mmi=73.2",
        "width_mmi=3.5",
        "width_taper=1.4",
        "gap_mmi=0.35",
        'cross_section="xs_n638"',
        'splitter="mmi1x2_n638"',
        'combiner="mmi2x2_n638"',
    )
    missing = [item for item in required if item not in source_text]
    if missing:
        raise ReferenceTestError(
            "Pinned SiN200 source is missing expected MMI/MZI recipe tokens: "
            + ", ".join(missing)
        )


def validate_mmi_settings(data: dict, expected: dict) -> dict:
    settings = data["settings"]
    expected_settings = {
        "cross_section": expected["cross_section"],
        "gap_mmi": expected["gap_mmi_um"],
        "length_mmi": expected["length_mmi_um"],
        "length_taper": expected["length_taper_um"],
        "width_mmi": expected["width_mmi_um"],
        "width_taper": expected["width_taper_um"],
    }
    for key, expected_value in expected_settings.items():
        actual = settings[key]
        if isinstance(expected_value, str):
            if actual != expected_value:
                raise ReferenceTestError(f"MMI setting {key} differs from pinned source.")
        else:
            number_close(actual, expected_value, f"MMI setting {key}")

    port_centres = expected["port_centres_um"]
    ports = data["ports"]
    if set(ports) != set(port_centres):
        raise ReferenceTestError("The 2x2 MMI must expose exactly ports o1, o2, o3 and o4.")
    for name, centre in port_centres.items():
        port = ports[name]
        if port["layer"] != "NITRIDE" or port["port_type"] != "optical":
            raise ReferenceTestError(f"MMI port {name} is not a NITRIDE optical port.")
        number_close(port["width"], expected["waveguide_port_width_um"], f"MMI port {name} width")
        number_close(port["center"][0], centre[0], f"MMI port {name} x")
        number_close(port["center"][1], centre[1], f"MMI port {name} y")

    return {
        "cross_section": settings["cross_section"],
        "length_mmi_um": float(settings["length_mmi"]),
        "width_mmi_um": float(settings["width_mmi"]),
        "length_taper_um": float(settings["length_taper"]),
        "width_taper_um": float(settings["width_taper"]),
        "gap_mmi_um": float(settings["gap_mmi"]),
        "port_width_um": float(expected["waveguide_port_width_um"]),
        "port_centres_um": port_centres,
    }


def validate_mzi_settings(data: dict, expected: dict) -> dict:
    settings = data["settings"]
    expected_settings = {
        "splitter": expected["splitter_component"] + "_n638",
        "combiner": expected["combiner_component"] + "_n638",
        "cross_section": expected["cross_section"],
    }
    for key, expected_value in expected_settings.items():
        if settings[key] != expected_value:
            raise ReferenceTestError(f"MZI setting {key} differs from pinned source.")
    number_close(settings["delta_length"], expected["delta_length_um"], "MZI delta_length")

    ports = data["ports"]
    for name, port in ports.items():
        if port["layer"] != "NITRIDE" or port["port_type"] != "optical":
            raise ReferenceTestError(f"MZI port {name} is not a NITRIDE optical port.")
        number_close(port["width"], expected["waveguide_port_width_um"], f"MZI port {name} width")
    return {
        "splitter": settings["splitter"],
        "combiner": settings["combiner"],
        "cross_section": settings["cross_section"],
        "delta_length_um": float(settings["delta_length"]),
        "ports": {
            name: {
                "center_um": [float(value) for value in port["center"]],
                "width_um": float(port["width"]),
                "orientation_deg": int(port["orientation"]),
            }
            for name, port in ports.items()
        },
    }


def validate_mzi_netlist(data: dict, expected: dict, mmi_settings: dict) -> dict:
    instances = data["instances"]
    if instances["cp1"]["component"] != "mmi1x2":
        raise ReferenceTestError("MZI splitter cp1 is not an mmi1x2.")
    if instances["cp2"]["component"] != "mmi2x2":
        raise ReferenceTestError("MZI combiner cp2 is not an mmi2x2.")

    cp2_settings = instances["cp2"]["settings"]
    keys = {
        "cross_section": "cross_section",
        "length_mmi": "length_mmi_um",
        "width_mmi": "width_mmi_um",
        "length_taper": "length_taper_um",
        "width_taper": "width_taper_um",
        "gap_mmi": "gap_mmi_um",
    }
    for net_key, mmi_key in keys.items():
        expected_value = mmi_settings[mmi_key]
        actual = cp2_settings[net_key]
        if isinstance(expected_value, str):
            if actual != expected_value:
                raise ReferenceTestError(f"MZI cp2 setting {net_key} differs from MMI unit reference.")
        else:
            number_close(actual, expected_value, f"MZI cp2 setting {net_key}")

    components = [item["component"] for item in instances.values()]
    bend_count = components.count("bend_euler")
    straight_count = components.count("straight")
    if bend_count != int(expected["euler_bend_instances"]):
        raise ReferenceTestError(f"Unexpected MZI Euler bend count: {bend_count}.")
    if straight_count != int(expected["straight_instances"]):
        raise ReferenceTestError(f"Unexpected MZI straight segment count: {straight_count}.")
    if len(data["nets"]) != int(expected["net_count"]):
        raise ReferenceTestError(f"Unexpected MZI connection count: {len(data['nets'])}.")

    pairs = {frozenset((str(net["p1"]), str(net["p2"]))) for net in data["nets"]}
    required_connections = (
        ("b1,o1", "cp1,o2"),
        ("b5,o1", "cp1,o3"),
        ("b4,o2", "cp2,o3"),
        ("b8,o1", "cp2,o4"),
    )
    for first, second in required_connections:
        if frozenset((first, second)) not in pairs:
            raise ReferenceTestError(f"Missing MZI arm connection {first} <-> {second}.")

    if data["ports"] != expected["output_port_mapping"]:
        raise ReferenceTestError("MZI external port mapping differs from pinned source.")
    placements = data["placements"]
    number_close(placements["cp1"]["x"], 0.0, "MZI splitter x placement")
    number_close(placements["cp2"]["x"], 331.7, "MZI combiner x placement")
    number_close(placements["cp2"]["y"], 0.0, "MZI combiner y placement")

    return {
        "splitter_instance": "cp1 (mmi1x2)",
        "combiner_instance": "cp2 (mmi2x2)",
        "euler_bend_instances": bend_count,
        "straight_instances": straight_count,
        "net_count": len(data["nets"]),
        "external_port_mapping": data["ports"],
        "selected_arm_connections": [list(item) for item in required_connections],
        "mmi2x2_combiner_settings_match_unit_reference": True,
        "delta_length_um": float(expected["delta_length_um"]),
    }


def inspect_layout(path: Path, expected: dict, label: str) -> dict:
    layout = kdb.Layout()
    try:
        layout.read(str(path))
    except Exception as exc:
        raise ReferenceTestError(f"KLayout could not read {label} GDS: {exc}") from exc

    number_close(layout.dbu, expected["database_unit_um"], f"{label} GDS database unit")
    top_cells = layout.top_cells()
    if len(top_cells) != 1:
        raise ReferenceTestError(f"{label} GDS must have one top cell; found {len(top_cells)}.")
    core_index = layout.find_layer(203, 0)
    if core_index is None:
        raise ReferenceTestError(f"{label} GDS has no NITRIDE layer 203/0.")
    region = kdb.Region(top_cells[0].begin_shapes_rec(core_index)).merged()
    if region.is_empty():
        raise ReferenceTestError(f"{label} GDS contains no NITRIDE geometry on 203/0.")

    dbu = float(layout.dbu)
    box = region.bbox()
    return {
        "top_cell": top_cells[0].name,
        "cell_count": sum(1 for _ in layout.each_cell()),
        "database_unit_um": dbu,
        "core_layer": "203/0",
        "merged_core_region_count": region.count(),
        "core_area_um2": region.area() * dbu * dbu,
        "core_bbox_um": {
            "left": box.left * dbu,
            "bottom": box.bottom * dbu,
            "right": box.right * dbu,
            "top": box.top * dbu,
            "width": box.width() * dbu,
            "height": box.height() * dbu,
        },
    }


def validate_pinned_reference_manifest(config: dict) -> None:
    """Require commit-addressed raw-content URLs and explicit integrity pins."""
    upstream = config.get("upstream")
    if not isinstance(upstream, dict):
        raise ReferenceTestError("Upstream repository metadata is required.")
    repository = upstream.get("repository")
    commit = upstream.get("commit_sha")
    if not isinstance(repository, str) or not repository.strip():
        raise ReferenceTestError("Upstream repository must be declared.")
    if (not isinstance(commit, str) or len(commit) != 40
            or any(char not in "0123456789abcdef" for char in commit.lower())):
        raise ReferenceTestError("Upstream commit_sha must be a 40-character Git commit ID.")
    raw_prefix = f"https://raw.githubusercontent.com/{repository}/{commit}/"
    references = config.get("references")
    if not isinstance(references, dict) or not references:
        raise ReferenceTestError("Pinned reference manifest must contain references.")
    for name, entry in references.items():
        if not isinstance(entry, dict):
            raise ReferenceTestError(f"{name} reference entry must be an object.")
        path = entry.get("path")
        if not isinstance(path, str) or not path.strip() or path.startswith("/") or ".." in Path(path).parts:
            raise ReferenceTestError(f"{name} must declare a safe repository-relative path.")
        if entry.get("raw_url") != raw_prefix + path:
            raise ReferenceTestError(
                f"{name} must use the raw-content URL for its exact path at the pinned commit."
            )
        if "transport" in entry:
            raise ReferenceTestError(
                f"{name} must not use a GitHub REST blob transport; raw-content fetches are required."
            )
        blob = entry.get("git_blob_sha1")
        if (not isinstance(blob, str) or len(blob) != 40
                or any(char not in "0123456789abcdef" for char in blob.lower())):
            raise ReferenceTestError(f"{name} must declare a 40-character Git blob SHA-1.")
        size = entry.get("byte_size")
        if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
            raise ReferenceTestError(f"{name} must declare a positive pinned byte_size.")


def verify_reference_manifest_guards(config: dict) -> None:
    """Exercise negative cases so rate-limited API URLs cannot be reintroduced."""
    validate_pinned_reference_manifest(config)
    invalid_url = json.loads(json.dumps(config))
    invalid_url["references"]["mmi2x2_settings_yaml"]["raw_url"] += "?mutable=1"
    invalid_transport = json.loads(json.dumps(config))
    invalid_transport["references"]["mzi_settings_yaml"]["transport"] = "github_git_blob_api_json_base64"
    invalid_size = json.loads(json.dumps(config))
    invalid_size["references"]["mzi_netlist_yaml"].pop("byte_size")
    for label, invalid in (
        ("non-pinned raw URL", invalid_url),
        ("REST blob API transport", invalid_transport),
        ("missing source byte size", invalid_size),
    ):
        try:
            validate_pinned_reference_manifest(invalid)
        except ReferenceTestError:
            continue
        raise ReferenceTestError(f"Reference manifest guard accepted invalid case: {label}.")


def run(config_path: Path, report_path: Path) -> dict:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config.get("status") != "SOURCE_PINNED_MMI_MZI_REFERENCE_TEST_ONLY_NOT_FOR_FABRICATION":
        raise ReferenceTestError("MMI/MZI reference config must remain test-only.")
    verify_reference_manifest_guards(config)
    boundary = config["release_boundary"]
    required_false = (
        "process_selected",
        "process_binding_applied_to_triflect_production_layouts",
        "field_polarity_confirmed",
        "proprietary_foundry_drc_executed",
        "foundry_signoff",
        "optical_performance_validated",
        "619nm_design_validated",
        "cryogenic_performance_validated",
        "physical_mask_generation_authorized",
        "fabrication_authorized",
    )
    if any(boundary.get(key) is not False for key in required_false):
        raise ReferenceTestError("A process, mask, DRC, optical or fabrication gate was opened.")
    if boundary.get("not_for_fabrication") is not True:
        raise ReferenceTestError("The source MMI/MZI test must remain not-for-fabrication.")

    local_records = {}
    with tempfile.TemporaryDirectory(prefix="triflect-sin200-mmi-mzi-") as temporary:
        directory = Path(temporary)
        local = {}
        for name, entry in config["references"].items():
            local[name], local_records[name] = fetch_reference(name, entry, directory)

        source_text = local["sin200_cells_source"].read_text(encoding="utf-8")
        validate_source_recipe(source_text)
        mmi_yaml = yaml.safe_load(local["mmi2x2_settings_yaml"].read_text(encoding="utf-8"))
        mzi_yaml = yaml.safe_load(local["mzi_settings_yaml"].read_text(encoding="utf-8"))
        netlist_yaml = yaml.safe_load(local["mzi_netlist_yaml"].read_text(encoding="utf-8"))

        mmi_settings = validate_mmi_settings(mmi_yaml, config["expected_mmi2x2"])
        mzi_settings = validate_mzi_settings(mzi_yaml, config["expected_mzi"])
        topology = validate_mzi_netlist(netlist_yaml, config["expected_mzi"], mmi_settings)
        mmi_geometry = inspect_layout(local["mmi2x2_gds"], config["expected_layout"], "2x2 MMI")
        mzi_geometry = inspect_layout(local["mzi_gds"], config["expected_layout"], "MZI")

    report = {
        "schema_version": "TRIFLECT_SIN200_MMI_MZI_REFERENCE_REPORT_V0_1",
        "status": "SOURCE_PROVENANCE_GEOMETRY_AND_NETLIST_PASS",
        "classification": "Pinned upstream reference regression only; not a TRIFLECT production layout or optical performance validation.",
        "upstream": config["upstream"],
        "source_files": local_records,
        "mmi2x2": {"settings": mmi_settings, "geometry": mmi_geometry},
        "mzi": {"settings": mzi_settings, "topology": topology, "geometry": mzi_geometry},
        "method": [
            "Require raw-content URLs to use the exact upstream commit and repository-relative path; reject REST blob API transports.",
            "Verify each downloaded file against its pinned Git blob SHA-1 and exact byte size.",
            "Verify the SiN200 source recipe and parse upstream MMI settings, MZI settings and MZI netlist.",
            "Check all four MMI optical port locations and widths; ensure the MZI combiner settings match the MMI unit reference.",
            "Read both GDS fixtures with KLayout and verify a single top cell, 1 nm database unit and nonempty NITRIDE 203/0 geometry.",
            "Verify the MZI splitter and combiner, selected arm connections, bend and straight inventory, and external port map.",
            "Download references into a temporary directory and discard them after the test."
        ],
        "release_boundary": boundary,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()
    try:
        report = run(args.config, args.report)
    except (ReferenceTestError, KeyError, TypeError, ValueError, OSError, yaml.YAMLError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    print("PASS: pinned 638 nm 2x2 MMI and MZI reference geometry is valid.")
    print("PASS: MZI netlist connects its 1x2 splitter through routed arms to the 2x2 MMI combiner.")
    print("PASS: process, foundry DRC, optical validation and fabrication gates remain closed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

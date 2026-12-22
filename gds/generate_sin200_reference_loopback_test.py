#!/usr/bin/env python3
"""Build a test-only SiN200 638 nm two-grating loopback geometry."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import tempfile
import sys
from pathlib import Path
from typing import Any
import gdstk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from gds.generate_sin200_combined_layer_component import (
    DEFAULT_CONFIG as COMPONENT_CONFIG, DEFAULT_REGISTER,
    build_gds as build_reference_component, derive_geometry, load_inputs,
)

DEFAULT_CONFIG=ROOT/"config"/"sin200_reference_loopback_638_test_v0_1.json"
DEFAULT_OUTPUT=ROOT/"build"/"gds"/"sin200_loopback_component_test_only"
TOP_CELL="TRIFLECT_SIN200_N638_TWO_GRATING_LOOPBACK_TEST_ONLY"
GRID_TOLERANCE=1e-9


class LoopbackInputError(ValueError):
    """Raised when test-only loopback inputs are inconsistent."""


def derive_loopback(config:dict[str,Any],component:dict[str,Any])->dict[str,Any]:
    p=config["loopback"]
    grid=float(config["derived_expectations"]["database_grid_um"])
    length=float(p["bridge_length_um"])
    width=float(p["bridge_width_um"])
    overlap=float(p["bridge_overlap_each_end_um"])
    input_width=float(component["waveguide_input_width_um"])
    if not all(math.isfinite(x) for x in (grid,length,width,overlap)):
        raise LoopbackInputError("Grid and bridge dimensions must be finite.")
    if grid<=0 or length<=20.0 or width<=0 or overlap<=0:
        raise LoopbackInputError("Bridge must be positive, longer than 20 um, and include a positive endpoint overlap.")
    if abs(width-input_width)>GRID_TOLERANCE:
        raise LoopbackInputError("Bridge width must equal the verified grating input-port width.")
    for value in (length,width,overlap):
        if abs(round(value/grid)*grid-value)>GRID_TOLERANCE:
            raise LoopbackInputError("Bridge dimensions must lie on the 1 nm database grid.")
    if tuple(component["core_layer_gds_pair"])!=(203,0) or tuple(component["etch_layer_gds_pair"])!=(204,0):
        raise LoopbackInputError("Expected NITRIDE 203/0 and NITRIDE_ETCH 204/0 source layers.")
    if width<0.35-GRID_TOLERANCE:
        raise LoopbackInputError("The greater-than-20-um 203/0 bridge is below the conditional 350 nm width limit.")
    if int(p["grating_count"])!=2:
        raise LoopbackInputError("Exactly two grating couplers are required.")
    if p["left_grating"]["origin_um"]!=[0.0,0.0] or float(p["left_grating"]["rotation_deg"])!=180.0:
        raise LoopbackInputError("Left grating pose does not match the test arrangement.")
    if p["right_grating"]["origin_um"]!=[length,0.0] or float(p["right_grating"]["rotation_deg"])!=0.0:
        raise LoopbackInputError("Right grating pose does not match the test arrangement.")
    return {
        "bridge_length_um":length,"bridge_width_um":width,"bridge_overlap_each_end_um":overlap,
        "bridge_input_port_spacing_um":length,"core_layer_gds_pair":(203,0),"etch_layer_gds_pair":(204,0),
        "grid_um":grid,"coupler_count":2,"conditional_core_width_um":0.35,
        "bridge_width_margin_um":width-0.35,"expected_core_regions_before_etch":1,
        "expected_etch_regions":60,"expected_remaining_nitride_regions_after_etch":61,
        "overall_bbox_um":config["derived_expectations"]["overall_bbox_um"]
    }


def build_loopback(path:Path,component_gds:Path,model:dict[str,Any])->None:
    library=gdstk.read_gds(component_gds)
    candidates=[cell for cell in library.cells if cell.name=="TRIFLECT_SIN200_N638_COMBINED_LAYER_REFERENCE_TEST_ONLY"]
    if len(candidates)!=1:
        raise LoopbackInputError("Expected exactly one generated source-reference grating cell.")
    component=candidates[0]
    if len(component.polygons)!=31:
        raise LoopbackInputError("Reference grating must contain one core polygon and 30 etch trenches.")
    top=library.new_cell(TOP_CELL)
    left=gdstk.Reference(component,origin=(0.0,0.0),rotation=math.pi)
    right=gdstk.Reference(component,origin=(model["bridge_length_um"],0.0),rotation=0.0)
    bridge=gdstk.rectangle(
        (-model["bridge_overlap_each_end_um"],-model["bridge_width_um"]/2),
        (model["bridge_length_um"]+model["bridge_overlap_each_end_um"],model["bridge_width_um"]/2),
        layer=203,datatype=0
    )
    top.add(left,right,bridge)
    path.parent.mkdir(parents=True,exist_ok=True)
    library.write_gds(path)


def generate(config_path:Path,component_config_path:Path,register_path:Path,output_dir:Path)->dict[str,Any]:
    config=json.loads(config_path.read_text(encoding="utf-8"))
    if config.get("status")!="REFERENCE_LOOPBACK_TEST_ONLY_NOT_FOR_FABRICATION":
        raise LoopbackInputError("Loopback config must remain test-only.")
    component_config,register=load_inputs(component_config_path,register_path)
    component=derive_geometry(component_config,register)
    model=derive_loopback(config,component)
    output_dir.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="sin200-loopback-component-") as tmp:
        component_gds=Path(tmp)/"reference_component.gds"
        build_reference_component(component_gds,component)
        component_sha=hashlib.sha256(component_gds.read_bytes()).hexdigest()
        gds_path=output_dir/"TRIFLECT_SIN200_N638_TWO_GRATING_LOOPBACK_TEST_ONLY_NOT_FOR_FABRICATION.gds"
        build_loopback(gds_path,component_gds,model)
    manifest={
        "schema_version":"TRIFLECT_SIN200_REFERENCE_LOOPBACK_TEST_V0_1",
        "status":"GENERATED_PENDING_GEOMETRY_REGRESSION_NOT_FOUNDRY_DRC",
        "component":"Two source-reference 638 nm grating couplers connected by a 360 nm SiN bridge.",
        "reference_component_gds_sha256":component_sha,"gds_file":str(gds_path),
        "gds_sha256":hashlib.sha256(gds_path.read_bytes()).hexdigest(),"geometry":model,
        "connectivity":{
            "two_reference_gratings":True,"one_connected_203_core_before_etch_expected":True,
            "sixty_204_etch_trenches_expected":True,"sixty_one_remaining_nitride_regions_after_etch_expected":True,
            "bridge_overlaps_each_input_neck_by_nm":1
        },
        "release_boundary":{
            "process_selected":False,"process_binding_applied_to_triflect_production_layouts":False,
            "field_polarity_confirmed":False,"official_proprietary_drc_executed":False,"foundry_signoff":False,
            "optical_performance_validated":False,"619nm_design_validated":False,
            "physical_mask_generation_authorized":False,"fabrication_authorized":False,"not_for_fabrication":True
        }
    }
    (output_dir/"TRIFLECT_SIN200_N638_TWO_GRATING_LOOPBACK_TEST_MANIFEST.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    return manifest


def main()->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,default=DEFAULT_CONFIG)
    parser.add_argument("--component-config",type=Path,default=COMPONENT_CONFIG)
    parser.add_argument("--register",type=Path,default=DEFAULT_REGISTER)
    parser.add_argument("--output-dir",type=Path,default=DEFAULT_OUTPUT)
    args=parser.parse_args()
    try:
        result=generate(args.config,args.component_config,args.register,args.output_dir)
    except (LoopbackInputError,KeyError,TypeError,ValueError,OSError) as exc:
        raise SystemExit(f"BLOCKED - invalid reference loopback input: {exc}") from exc
    print(json.dumps({k:result[k] for k in ("status","gds_file","gds_sha256","geometry","release_boundary")},indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Verify a two-grating SiN200 638 nm reference loopback integration fixture."""
from __future__ import annotations
import json
import math
import sys
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import gdstk
import klayout.db as kdb
from gds.generate_sin200_combined_layer_component import DEFAULT_CONFIG as COMPONENT_CONFIG,DEFAULT_REGISTER,derive_geometry,load_inputs
from gds.generate_sin200_reference_loopback_test import DEFAULT_CONFIG,LoopbackInputError,derive_loopback,generate


def verify_gdstk(path:Path,model:dict)->None:
    lib=gdstk.read_gds(path)
    tops=lib.top_level()
    assert len(tops)==1
    top=tops[0]
    assert top.name=="TRIFLECT_SIN200_N638_TWO_GRATING_LOOPBACK_TEST_ONLY"
    assert len(top.references)==2 and len(top.polygons)==1 and len(lib.cells)==2
    assert top.references[0].cell.name==top.references[1].cell.name
    origins=[tuple(round(float(v),6) for v in ref.origin) for ref in top.references]
    assert sorted(origins)==[(0.0,0.0),(500.0,0.0)]
    rotations=sorted(round(float(ref.rotation or 0.0),6) for ref in top.references)
    assert rotations==[0.0,round(math.pi,6)]
    bridge,=top.polygons
    assert (bridge.layer,bridge.datatype)==(203,0)
    pts=bridge.points
    assert abs(float(pts[:,0].min())+0.001)<1e-9
    assert abs(float(pts[:,0].max())-500.001)<1e-9
    assert abs(float(pts[:,1].min())+0.18)<1e-9
    assert abs(float(pts[:,1].max())-0.18)<1e-9


def verify_klayout(path:Path,model:dict)->None:
    layout=kdb.Layout()
    layout.read(str(path))
    assert abs(float(layout.dbu)-0.001)<1e-12
    assert len(layout.top_cells())==1 and len(layout.layer_indexes())==2
    top=layout.top_cell()
    core_index=layout.find_layer(203,0)
    etch_index=layout.find_layer(204,0)
    assert core_index is not None and etch_index is not None
    core=kdb.Region(top.begin_shapes_rec(core_index)).merged()
    etch=kdb.Region(top.begin_shapes_rec(etch_index)).merged()
    remaining=(core-etch).merged()
    assert core.count()==model["expected_core_regions_before_etch"]==1
    assert etch.count()==model["expected_etch_regions"]==60
    assert remaining.count()==model["expected_remaining_nitride_regions_after_etch"]==61
    dbu=float(layout.dbu)
    box=core.bbox()
    assert abs(box.left*dbu+228.420)<1e-9 and abs(box.right*dbu-728.420)<1e-9
    assert abs(box.bottom*dbu+2.75)<1e-9 and abs(box.top*dbu-2.75)<1e-9
    ebox=etch.bbox()
    assert abs(ebox.left*dbu+218.420)<1e-9 and abs(ebox.right*dbu-718.420)<1e-9
    assert abs(ebox.bottom*dbu+3.25)<1e-9 and abs(ebox.top*dbu-3.25)<1e-9
    component_cell=layout.cell("TRIFLECT_SIN200_N638_COMBINED_LAYER_REFERENCE_TEST_ONLY")
    assert component_cell is not None
    component_region=kdb.Region(component_cell.shapes(core_index)).merged()
    bridge_region=kdb.Region(top.shapes(core_index)).merged()
    component_area=component_region.area()*dbu*dbu
    bridge_area=bridge_region.area()*dbu*dbu
    connected_area=core.area()*dbu*dbu
    # The bridge overlaps each component input neck by 1 nm. Bound its union
    # area using the actual child-cell geometry, not a duplicated polygon formula.
    assert 2*component_area < connected_area < 2*component_area+bridge_area
    assert abs(bridge_area-500.002*0.36)<1e-5
    assert abs(etch.area()*dbu*dbu-103.74)<1e-5


def verify_rejections(config:dict,component:dict)->None:
    invalid=json.loads(json.dumps(config))
    invalid["loopback"]["bridge_width_um"]=0.34
    try:
        derive_loopback(invalid,component)
    except LoopbackInputError as exc:
        assert "must equal the verified grating input-port width" in str(exc)
    else:
        raise AssertionError("Mismatched bridge/core widths were accepted.")
    invalid=json.loads(json.dumps(config))
    invalid["loopback"]["bridge_length_um"]=10.0
    try:
        derive_loopback(invalid,component)
    except LoopbackInputError as exc:
        assert "longer than 20 um" in str(exc)
    else:
        raise AssertionError("Short bridge was accepted.")


def main()->int:
    component_config,register=load_inputs(COMPONENT_CONFIG,DEFAULT_REGISTER)
    component=derive_geometry(component_config,register)
    config=json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    model=derive_loopback(config,component)
    assert abs(model["bridge_width_margin_um"]-0.01)<1e-12
    with tempfile.TemporaryDirectory(prefix="sin200-loopback-") as tmp:
        output=Path(tmp)
        manifest=generate(DEFAULT_CONFIG,COMPONENT_CONFIG,DEFAULT_REGISTER,output)
        path=Path(manifest["gds_file"])
        assert path.is_file()
        stored=json.loads((output/"TRIFLECT_SIN200_N638_TWO_GRATING_LOOPBACK_TEST_MANIFEST.json").read_text(encoding="utf-8"))
        assert stored["release_boundary"]["not_for_fabrication"] is True
        verify_gdstk(path,model)
        verify_klayout(path,model)
    verify_rejections(config,component)
    print("PASS: two exact-reference grating cells are joined by a 360 nm SiN bridge.")
    print("PASS: 203/0 drawn core is one continuous region; KLayout confirms 60 etch trenches and 61 remaining nitride regions.")
    print("PASS: geometry bounds, grid, areas, 10 nm source-rule margin and fail-closed cases are verified.")
    print("PASS: no process selection, foundry DRC, optical 619 nm validation or fabrication authorization.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())

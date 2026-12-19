#!/usr/bin/env python3
"""Generate a parametric SiN test-layout GDS after physical inputs are supplied.

Creates straight, S-bend and 2x2 MMI geometry. Geometry is research-only and
remains NOT_FOR_FABRICATION until a PDK and process DRC/LVS review exist.
"""
from __future__ import annotations
import argparse, json, math
from pathlib import Path
import gdstk

REQUIRED = [
    "waveguide_width_nm", "bend_radius_um", "straight_length_um",
    "sbend_offset_um", "mmi_length_um", "mmi_width_um", "port_separation_um"
]

def cubic(p0, p1, p2, p3, n=80):
    pts=[]
    for t in [i/(n-1) for i in range(n)]:
        u=1-t
        x=u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0]
        y=u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]
        pts.append((x,y))
    return pts

def main()->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parameters",type=Path,required=True)
    parser.add_argument("--output",type=Path,default=Path("build/gds/TRIFLECT_SIN_TEST_GEOMETRY_NOT_FOR_FABRICATION.gds"))
    args=parser.parse_args()
    p=json.loads(args.parameters.read_text(encoding="utf-8"))
    g=p.get("geometry",{})
    layers=p.get("layer_map",{})
    missing=[f"geometry.{k}" for k in REQUIRED if g.get(k) in (None,"",[],{})]
    missing += [f"layer_map.{k}" for k in ("waveguide_layer","annotation_layer") if layers.get(k) is None]
    if not p.get("process_or_pdk"):
        missing.append("process_or_pdk")
    if missing:
        raise SystemExit("BLOCKED - complete sourced geometry and process layer mapping: "+", ".join(missing))
    w=float(g["waveguide_width_nm"])*1e-3
    bend=float(g["bend_radius_um"])
    straight=float(g["straight_length_um"])
    offset=float(g["sbend_offset_um"])
    mmi_l=float(g["mmi_length_um"]); mmi_w=float(g["mmi_width_um"])
    sep=float(g["port_separation_um"])
    if min(w,bend,straight,mmi_l,mmi_w,sep)<=0 or offset==0:
        raise ValueError("Widths, radii, lengths and port separation must be positive; S-bend offset cannot be zero.")
    if bend <= w/2 or sep <= w:
        raise ValueError("Bend radius or port separation is incompatible with the supplied waveguide width.")
    if mmi_w <= sep + 2*w:
        raise ValueError("MMI width must exceed port separation plus two waveguide widths.")
    wg_layer=int(layers["waveguide_layer"]); text_layer=int(layers["annotation_layer"])
    if wg_layer==text_layer or min(wg_layer,text_layer)<0:
        raise ValueError("Layer IDs must be non-negative and distinct.")

    lib=gdstk.Library(name="TRIFLECT_SIN_TEST_LAYOUT",unit=1e-6,precision=1e-9)
    top=lib.new_cell("TRIFLECT_SIN_TEST_TOP")
    straight_cell=lib.new_cell("TEST_STRAIGHT")
    straight_cell.add(gdstk.FlexPath([(0,0),(straight,0)],w,layer=wg_layer))
    straight_cell.add(gdstk.Label("STRAIGHT TEST", (0,w), layer=text_layer))
    sbend_cell=lib.new_cell("TEST_S_BEND")
    p0=(0,0); p3=(straight,offset)
    p1=(straight*.30,0); p2=(straight*.70,offset)
    sbend_cell.add(gdstk.FlexPath(cubic(p0,p1,p2,p3),w,layer=wg_layer))
    sbend_cell.add(gdstk.Label("S-BEND TEST", (0,w), layer=text_layer))
    mmi_cell=lib.new_cell("TEST_MMI_2X2")
    mmi_cell.add(gdstk.rectangle((0,-mmi_w/2),(mmi_l,mmi_w/2),layer=wg_layer))
    for y0 in (-sep/2,sep/2):
        mmi_cell.add(gdstk.FlexPath([(-straight/4,y0),(0,y0)],w,layer=wg_layer))
        mmi_cell.add(gdstk.FlexPath([(mmi_l,y0),(mmi_l+straight/4,y0)],w,layer=wg_layer))
    mmi_cell.add(gdstk.Label("2x2 MMI - RESEARCH GEOMETRY", (0,mmi_w/2+0.2), layer=text_layer))
    top.add(
        gdstk.Reference(straight_cell,origin=(0,20)),
        gdstk.Reference(sbend_cell,origin=(0,10+offset)),
        gdstk.Reference(mmi_cell,origin=(straight+20,0))
    )
    top.add(gdstk.Label("TRIFLECT SiN TEST GEOMETRY - NOT FOR FABRICATION", (0,-mmi_w), layer=text_layer))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    lib.write_gds(args.output)
    report={
        "status":"RESEARCH_GEOMETRY_GENERATED_NOT_FOR_FABRICATION",
        "output":str(args.output),
        "process_or_pdk":p["process_or_pdk"],
        "geometry":g,
        "layer_map":layers,
        "structures":["straight waveguide","cubic S-bend","2x2 MMI envelope"],
        "optical_simulation_performed":False,
        "process_DRC_performed":False,
        "not_for_fabrication":True
    }
    args.output.with_suffix(".manifest.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())

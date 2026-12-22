#!/usr/bin/env python3
"""Generate TRIFLECT nominal-v0.2 design-intent exports. NOT FOR FABRICATION."""
from __future__ import annotations
import csv, hashlib, json, math, zipfile
from pathlib import Path
import gdstk
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon as MplPolygon
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SOURCE_COMMIT = "13ab45608114daf4c99b4703d04e2c53efac68be"
SOURCE_BLOBS = {
 "design/nominal_integration_design_v0_2.json":"38644c39420fa77f6c391fafa2f93c028486c635",
 "config/diamond_cavity_nominal_v0_2.json":"8bbea1d3fcece88071f46079cb9eb56d74c20423",
 "config/diamond_sin_transfer_nominal_v0_2.json":"37d19291f34c5c278c492570181c499b719f56f6",
 "config/sin200_reference_grating_638_test_v0_1.json":"580b2859c8c6f3c6e280de38d6ff764301970464",
 "config/sin200_reference_loopback_638_test_v0_1.json":"57fa68ba5986fb20132109a783bd695cc2826975",
 "config/sin200_mmi_mzi_reference_test_v0_1.json":"77b30cd765ec551056a73b1f17e3a7ebe4b19993",
 "config/asbuilt_stack_gap_register_v0_1.json":"f77b980b7726099f196be21f0f0fa2d36a7c0060",
}
LAYERS = {
 "DIAMOND_HOLES":(1,0), "DIAMOND_CAVITY_CORE_188NM":(2,0),
 "SIN_TRANSFER_CORE_100NM_MODEL":(3,0), "ALN_CANTILEVER_500NM_MODEL":(4,0),
 "ELECTRODE_GUIDES_ONLY":(5,0), "OXIDE_WINDOW":(6,0), "DBR_RIM_PLACEHOLDER":(7,0),
 "SIN200_ETCH_TRENCHES_638NM_REFERENCE":(8,0), "PORTS_AND_CENTRELINES":(9,0),
 "SIN200_CORE_638NM_REFERENCE":(10,0), "DIAMOND_TRANSFER_CORE_201NM_MODEL":(12,0),
 "MZI_SPLITTER_PLACEHOLDER":(13,0), "ACTUATOR_TRENCH_GUIDES_ONLY":(14,0),
 "ANNOTATIONS":(100,0)
}
CONFIG_PATH = OUT/"config_triflect_design_intent_layout_v0_1.json"

def git_blob_sha(data: bytes) -> str:
 return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def load_sources():
 docs={}
 for path, expected in SOURCE_BLOBS.items():
  raw=(ROOT/path).read_bytes()
  actual=git_blob_sha(raw)
  if actual != expected:
   raise RuntimeError(f"Source provenance mismatch for {path}: expected {expected}, got {actual}")
  docs[path]=json.loads(raw.decode("utf-8"))
 return docs

def rect(cell,x0,y0,x1,y1,layer):
 if x1<=x0 or y1<=y0: raise ValueError("non-positive rectangle")
 cell.add(gdstk.rectangle((x0,y0),(x1,y1),layer=layer[0],datatype=layer[1]))

def taper_poly(cell,x0,x1,w0,w1,y,layer):
 cell.add(gdstk.Polygon([(x0,y-w0/2),(x1,y-w1/2),(x1,y+w1/2),(x0,y+w0/2)],layer=layer[0],datatype=layer[1]))

def line(cell,points,width,layer):
 cell.add(gdstk.FlexPath(points,width,layer=layer[0],datatype=layer[1]))

def build_gds(src, placements, path):
 design=src["design/nominal_integration_design_v0_2.json"]
 cav=src["config/diamond_cavity_nominal_v0_2.json"]["geometry_um"]
 transfer=src["config/diamond_sin_transfer_nominal_v0_2.json"]["geometry_um"]
 grsrc=src["config/sin200_reference_grating_638_test_v0_1.json"]
 gr=grsrc["geometry"]; gd=grsrc["derived_geometry"]
 loop=src["config/sin200_reference_loopback_638_test_v0_1.json"]["loopback"]
 mmi=src["config/sin200_mmi_mzi_reference_test_v0_1.json"]["expected_mmi2x2"]
 aln=design["aln_strain_actuator"]["nominal_mask_starting_geometry"]
 lib=gdstk.Library(name="TRIFLECT_DESIGN_INTENT_V02",unit=1e-6,precision=1e-9)
 top=lib.new_cell("TRIFLECT_DESIGN_INTENT_V02")

 cx,cy=placements["cavity_origin_um"]
 for seg in cav["beam_segments"]:
  taper_poly(top,cx+seg["x_start_um"],cx+seg["x_end_um"],seg["width_start_um"],seg["width_end_um"],cy,LAYERS["DIAMOND_CAVITY_CORE_188NM"])
 for x,r in zip(cav["hole_centres_x_um"],cav["hole_radii_um"]):
  top.add(gdstk.ellipse((cx+x,cy),r,layer=LAYERS["DIAMOND_HOLES"][0],datatype=0))
 for block in cav.get("additional_blocks",[]):
  if block["label"] not in ("diamond anchor neck","diamond anchor pad"): continue
  bx,by,_=block["center_xyz_um"]; sx,sy,_=block["size_xyz_um"]
  rect(top,cx+bx-sx/2,cy+by-sy/2,cx+bx+sx/2,cy+by+sy/2,LAYERS["DIAMOND_CAVITY_CORE_188NM"])
 ex,ey,ez=cav["emitter_position_xyz_um"]
 top.add(gdstk.Label("SnV nominal XY projection; z metadata only",(cx+ex,cy+ey),layer=100,texttype=0))

 tx,ty=placements["diamond_sin_coupler_origin_um"]
 for sec in transfer["taper_sections"]:
  lay=LAYERS["DIAMOND_TRANSFER_CORE_201NM_MODEL"] if sec["material"]=="diamond" else LAYERS["SIN_TRANSFER_CORE_100NM_MODEL"]
  taper_poly(top,tx+sec["x_start_um"],tx+sec["x_end_um"],sec["width_start_um"],sec["width_end_um"],ty,lay)
 win=transfer["oxide_window"]
 rect(top,tx-win["length_um"]/2,ty-win["width_um"]/2,tx+win["length_um"]/2,ty+win["width_um"]/2,LAYERS["OXIDE_WINDOW"])
 top.add(gdstk.Label("Ideal 0 nm gap is model assumption only",(tx-12,ty+5),layer=100,texttype=0))

 ax,ay=placements["aln_actuator_origin_um"]
 al,aw=aln["cantilever_length_um"],aln["cantilever_width_um"]
 rect(top,ax,ay-aw/2,ax+al,ay+aw/2,LAYERS["ALN_CANTILEVER_500NM_MODEL"])
 ap=aln["anchor_pad_xy_um"]
 rect(top,ax-ap[0],ay-ap[1]/2,ax,ay+ap[1]/2,LAYERS["ALN_CANTILEVER_500NM_MODEL"])
 tw=aln["side_trench_width_um"]
 for yy in (ay-aw/2-tw,ay+aw/2):
  line(top,[(ax,yy),(ax+al,yy)],0.02,LAYERS["ACTUATOR_TRENCH_GUIDES_ONLY"])
 gap=aln["electrode_gap_um"]
 for yy in (ay-gap/2,ay+gap/2):
  line(top,[(ax+3,yy),(ax+al-2,yy)],0.02,LAYERS["ELECTRODE_GUIDES_ONLY"])
 top.add(gdstk.Label("AlN/electrode guides only; exact electrode polygons unspecified",(ax,ay+aw/2+tw+1),layer=100,texttype=0))

 dx,dy=placements["dbr_rim_origin_um"]; rw,rh=placements["dbr_rim_footprint_um"]
 line(top,[(dx-rw/2,dy-rh/2),(dx+rw/2,dy-rh/2),(dx+rw/2,dy+rh/2),(dx-rw/2,dy+rh/2),(dx-rw/2,dy-rh/2)],0.025,LAYERS["DBR_RIM_PLACEHOLDER"])
 top.add(gdstk.Label("DBR rim reservation only",(dx-rw/2,dy+rh/2+1),layer=100,texttype=0))

 gc=lib.new_cell("SIN200_GRATING_638NM_REFERENCE")
 taper_poly(gc,0,gr["taper_length_um"],gr["waveguide_input_width_um"],gr["slab_width_um"],0,LAYERS["SIN200_CORE_638NM_REFERENCE"])
 rect(gc,gd["first_trench_start_x_um"]-0.5,-gr["slab_width_um"]/2,gd["slab_end_x_um"],gr["slab_width_um"]/2,LAYERS["SIN200_CORE_638NM_REFERENCE"])
 for i in range(gr["n_periods"]):
  x=gd["first_trench_start_x_um"]+i*gr["period_um"]
  rect(gc,x,-gr["etched_trench_span_um"]/2,x+gd["trench_width_snapped_um"],gr["etched_trench_span_um"]/2,LAYERS["SIN200_ETCH_TRENCHES_638NM_REFERENCE"])
 lx,ly=placements["loopback_left_grating_origin_um"]; gx=float(loop["bridge_length_um"])
 top.add(gdstk.Reference(gc,origin=(lx,ly),rotation=math.pi))
 top.add(gdstk.Reference(gc,origin=(lx+gx,ly),rotation=0))
 line(top,[(lx,ly),(lx+gx,ly)],float(loop["bridge_width_um"]),LAYERS["SIN200_CORE_638NM_REFERENCE"])
 top.add(gdstk.Label("SiN200 source-reference loopback: 638 nm, not 619 nm qualification",(lx,ly-7),layer=100,texttype=0))

 sx,sy=placements["mzi_splitter_origin_um"]; mx,my=placements["mzi_combiner_origin_um"]
 rect(top,sx-6,sy-2,sx+6,sy+2,LAYERS["MZI_SPLITTER_PLACEHOLDER"])
 line(top,[(sx-12,sy),(sx-6,sy)],mmi["waveguide_port_width_um"],LAYERS["SIN200_CORE_638NM_REFERENCE"])
 detour=placements["mzi_route_vertical_detour_um"]
 line(top,[(sx+6,sy-1),(sx+20,sy-1),(mx-mmi["length_taper_um"]-8,sy-1),(mx-mmi["length_taper_um"],my-mmi["width_mmi_um"]/4)],mmi["waveguide_port_width_um"],LAYERS["SIN200_CORE_638NM_REFERENCE"])
 line(top,[(sx+6,sy+1),(sx+20,sy+detour),(mx-mmi["length_taper_um"]-8,sy+detour),(mx-mmi["length_taper_um"],my+mmi["width_mmi_um"]/4)],mmi["waveguide_port_width_um"],LAYERS["SIN200_CORE_638NM_REFERENCE"])
 rect(top,mx,my-mmi["width_mmi_um"]/2,mx+mmi["length_mmi_um"],my+mmi["width_mmi_um"]/2,LAYERS["SIN200_CORE_638NM_REFERENCE"])
 top.add(gdstk.Label("1x2 splitter is schematic placeholder; arms are illustrative",(sx-10,sy+8),layer=100,texttype=0))
 top.add(gdstk.Label("2x2 MMI source dimensions: 638 nm reference",(mx,my+5),layer=100,texttype=0))
 top.add(gdstk.Label("TRIFLECT v0.2 DESIGN INTENT ONLY - NOT FOR FABRICATION",(0,0),layer=100,texttype=0))
 top.add(gdstk.Label("XY placements are display assumptions; physical vertical stack is not frozen",(0,-18),layer=100,texttype=0))
 lib.write_gds(path)
 reopened=gdstk.read_gds(path)
 names={c.name for c in reopened.cells}
 if "TRIFLECT_DESIGN_INTENT_V02" not in names or "SIN200_GRATING_638NM_REFERENCE" not in names:
  raise RuntimeError("GDS readback did not find the expected top/reference cells.")
 if len(cav["hole_centres_x_um"]) != 35 or len(cav["hole_radii_um"]) != 35:
  raise RuntimeError("The nominal cavity hole inventory must contain exactly 35 positions/radii.")
 if gr["n_periods"] != 30 or loop["grating_count"] != 2:
  raise RuntimeError("Unexpected SiN200 reference grating/loopback inventory.")
 return {"status":"PASS_GDSTK_GDS_WRITE_READBACK_AND_SOURCE_INVENTORY","top_cell":"TRIFLECT_DESIGN_INTENT_V02",
  "cell_count":len(reopened.cells),"nominal_cavity_hole_count":35,"grating_trench_count":2*gr["n_periods"],
  "logical_layer_map":{f"{v[0]}/{v[1]}":k for k,v in LAYERS.items()},"database_unit_um":0.001,
  "precision_um":0.000001,"foundry_drc_performed":False,"fabrication_authorized":False}

def build_plan(src,placements,svg,png):
 design=src["design/nominal_integration_design_v0_2.json"]; cav=src["config/diamond_cavity_nominal_v0_2.json"]["geometry_um"]
 fig=plt.figure(figsize=(16,9),constrained_layout=True)
 gs=fig.add_gridspec(1,2,width_ratios=[3.25,1.45],wspace=0.08)
 ax=fig.add_subplot(gs[0,0]); key=fig.add_subplot(gs[0,1])
 ax.set_facecolor("#f6f8fb")
 cx,cy=placements["cavity_origin_um"]
 for seg in cav["beam_segments"]:
  ax.add_patch(Rectangle((cx+seg["x_start_um"],cy-seg["width_start_um"]/2),seg["x_end_um"]-seg["x_start_um"],seg["width_start_um"],facecolor="#9aa9ba",edgecolor="#30445a",lw=1.4))
 for x,r in zip(cav["hole_centres_x_um"],cav["hole_radii_um"]):
  ax.add_patch(Circle((cx+x,cy),r,facecolor="#f6f8fb",edgecolor="#19334b",lw=.35))
 tx,ty=placements["diamond_sin_coupler_origin_um"]
 ax.add_patch(Rectangle((tx-12.5,ty-4),25,8,facecolor="#e9edf2",edgecolor="#8a9bad",lw=1))
 ax.add_patch(Rectangle((tx-10.5,ty-.13),21,.26,facecolor="#95a7ba",edgecolor="#34495e",lw=1))
 ax.add_patch(MplPolygon([(tx-10.5,ty-.005),(tx+10.5,ty-.025),(tx+10.5,ty+.025),(tx-10.5,ty+.005)],closed=True,facecolor="#3e88b7",edgecolor="#205574",lw=1))
 axx,ayy=placements["aln_actuator_origin_um"]; aln=design["aln_strain_actuator"]["nominal_mask_starting_geometry"]
 ax.add_patch(Rectangle((axx,ayy-aln["cantilever_width_um"]/2),aln["cantilever_length_um"],aln["cantilever_width_um"],facecolor="#e7bd79",edgecolor="#81591e",lw=1.2))
 ax.plot([axx+3,axx+aln["cantilever_length_um"]-2],[ayy-aln["electrode_gap_um"]/2]*2,color="#555b65",lw=1)
 ax.plot([axx+3,axx+aln["cantilever_length_um"]-2],[ayy+aln["electrode_gap_um"]/2]*2,color="#555b65",lw=1)
 dx,dy=placements["dbr_rim_origin_um"]; rw,rh=placements["dbr_rim_footprint_um"]
 ax.add_patch(Rectangle((dx-rw/2,dy-rh/2),rw,rh,fill=False,edgecolor="#b77725",lw=1.2,linestyle="--"))
 lx,ly=placements["loopback_left_grating_origin_um"]
 ax.plot([lx,lx+500],[ly,ly],color="#3286b8",lw=2)
 for gx in (lx,lx+500):
  ax.add_patch(Rectangle((gx-4,ly-3.25),8,6.5,facecolor="#cfe2ef",edgecolor="#28759f",lw=1))
 sx,sy=placements["mzi_splitter_origin_um"]; mx,my=placements["mzi_combiner_origin_um"]
 ax.add_patch(Rectangle((sx-6,sy-2),12,4,facecolor="#d9e8f0",edgecolor="#28759f"))
 ax.add_patch(Rectangle((mx,my-1.75),73.2,3.5,facecolor="#d9e8f0",edgecolor="#28759f"))
 ax.plot([sx+6,mx-40],[sy-1,my-.875],color="#3286b8",lw=1.6)
 ax.plot([sx+6,sx+25,mx-48,mx-40],[sy+1,sy+5,sy+5,my+.875],color="#3286b8",lw=1.6)

 def marker(number,x,y):
  ax.text(x,y,str(number),ha="center",va="center",fontsize=8,weight="bold",color="white",zorder=50,
   bbox={"boxstyle":"circle,pad=0.30","facecolor":"#183b56","edgecolor":"white","linewidth":1.2})
 marker(1,cx+10,cy+1.5)
 marker(2,tx,ty+2.4)
 marker(3,axx+aln["cantilever_length_um"]/2,ayy)
 marker(4,dx-rw/2-10,dy+rh/2+7)
 ax.annotate("",xy=(dx-rw/2,dy+rh/2),xytext=(dx-rw/2-7,dy+rh/2+4),
  arrowprops={"arrowstyle":"-","color":"#8d5c19","lw":0.9})
 marker(5,lx+250,ly+6)
 marker(6,sx+100,sy+12)

 ax.set_xlim(-20,1520); ax.set_ylim(275,910); ax.set_aspect("equal",adjustable="box")
 ax.set_xlabel("Plan-view X (um; component placements are display assumptions)")
 ax.set_ylabel("Plan-view Y (um; not a physical die floorplan)")
 ax.set_title("Conceptual component placement (not a physical die floorplan)",loc="left",fontsize=9)
 ax.grid(True,alpha=.18)
 fig.suptitle("TRIFLECT nominal v0.2 — PLAN VIEW / DESIGN INTENT ONLY",x=0.04,ha="left",fontsize=17,weight="bold")

 key.set_xlim(0,1); key.set_ylim(0,1); key.axis("off")
 key.text(0.02,0.965,"COMPONENT KEY",fontsize=11,weight="bold",color="#183b56",va="top")
 key.text(0.02,0.91,"Numbered markers identify the modules shown at left.",fontsize=7.7,color="#465766",va="top")
 entries=[
  ("Diamond SnV cavity","188 nm membrane; 35-hole nominal research pattern."),
  ("Diamond / SiN counter-taper","Separate 201 nm diamond / 100 nm SiN transfer model."),
  ("AlN actuator","30 x 5 um starting geometry; electrode lines are guides only."),
  ("DBR rim reservation","Footprint placeholder; vertical placement and stack are not frozen."),
  ("SiN200 loopback","638 nm source reference; not qualification at the 619 nm target."),
  ("MZI schematic","Splitter and routes are illustrative; MMI is a 638 nm reference.")
 ]
 legend_texts=[]
 ys=[0.83,0.70,0.57,0.44,0.31,0.18]
 for i,((heading,description),y) in enumerate(zip(entries,ys),start=1):
  key.text(0.03,y,str(i),ha="center",va="center",fontsize=7.5,weight="bold",color="white",
   bbox={"boxstyle":"circle,pad=0.28","facecolor":"#183b56","edgecolor":"white","linewidth":0.8})
  heading_artist=key.text(0.10,y,heading,fontsize=8.3,weight="bold",color="#243746",va="center")
  description_artist=key.text(0.10,y-0.045,description,fontsize=7.2,color="#465766",va="center")
  legend_texts.extend([heading_artist,description_artist])
 key.text(0.02,0.075,"XY positions are display assumptions. No physical co-registration,\nprocess DRC, or fabrication release is implied.",
  fontsize=7.2,color="#8d4d20",va="top")
 key.text(0.02,0.015,"DESIGN INTENT ONLY — NOT FOR FABRICATION",fontsize=7.2,weight="bold",color="#9b3b25",va="bottom")

 fig.canvas.draw()
 renderer=fig.canvas.get_renderer()
 panel_bbox=key.get_window_extent(renderer)
 boxes=[artist.get_window_extent(renderer) for artist in legend_texts]
 for i,bbox in enumerate(boxes):
  if bbox.x0 < panel_bbox.x0 or bbox.x1 > panel_bbox.x1 or bbox.y0 < panel_bbox.y0 or bbox.y1 > panel_bbox.y1:
   plt.close(fig)
   raise RuntimeError("Plan-view component-key text extends outside its panel.")
  for other in boxes[i+1:]:
   if bbox.overlaps(other):
    plt.close(fig)
    raise RuntimeError("Plan-view component-key labels overlap.")
 fig.savefig(svg,format="svg",bbox_inches="tight")
 fig.savefig(png,dpi=180,bbox_inches="tight")
 plt.close(fig)
 return {"status":"PASS_NUMBERED_PLAN_VIEW_LEGEND","legend_entry_count":len(entries),
  "legend_text_overlap_count":0,"label_collision_check":"PASS_COMPONENT_KEY_TEXT_BOUNDS_AND_OVERLAP"}

def write_csv(src,path,placements):
 d=src["design/nominal_integration_design_v0_2.json"]; c=src["config/diamond_cavity_nominal_v0_2.json"]["geometry_um"]
 t=src["config/diamond_sin_transfer_nominal_v0_2.json"]["geometry_um"]
 grsrc=src["config/sin200_reference_grating_638_test_v0_1.json"]; g=grsrc["geometry"]; gd=grsrc["derived_geometry"]
 l=src["config/sin200_reference_loopback_638_test_v0_1.json"]["loopback"]
 m=src["config/sin200_mmi_mzi_reference_test_v0_1.json"]["expected_mmi2x2"]
 aln=d["aln_strain_actuator"]["nominal_mask_starting_geometry"]; dbr=d["dbr"]
 rows=[]
 def add(name,value,source,pointer,classification,note=""):
  rows.append({"parameter":name,"value":value,"source_json":source,"json_pointer":pointer,"classification":classification,"note":note})
 add("Target wavelength (nm)",d["operating_point"]["target_wavelength_nm"],"design/nominal_integration_design_v0_2.json","/operating_point/target_wavelength_nm","PROJECT_TARGET_NOT_SAMPLE_MEASURED")
 add("Target temperature (K)",str(d["operating_point"]["target_temperature_K"]),"design/nominal_integration_design_v0_2.json","/operating_point/target_temperature_K","PROJECT_TARGET_NOT_SAMPLE_MEASURED")
 add("Cavity beam width (um)",c["beam_width_um"],"config/diamond_cavity_nominal_v0_2.json","/geometry_um/beam_width_um","NOMINAL_RESEARCH_INPUT")
 add("Cavity membrane thickness (um)",c["beam_thickness_um"],"config/diamond_cavity_nominal_v0_2.json","/geometry_um/beam_thickness_um","NOMINAL_RESEARCH_INPUT")
 add("Cavity length (um)",c["beam_length_um"],"config/diamond_cavity_nominal_v0_2.json","/geometry_um/beam_length_um","NOMINAL_RESEARCH_INPUT")
 add("Nanobeam hole count",len(c["hole_centres_x_um"]),"config/diamond_cavity_nominal_v0_2.json","/geometry_um/hole_centres_x_um","EXPLICIT_NOMINAL_ARRAY")
 add("Nanobeam hole radii (um)",json.dumps(c["hole_radii_um"]),"config/diamond_cavity_nominal_v0_2.json","/geometry_um/hole_radii_um","EXPLICIT_NOMINAL_ARRAY")
 add("Cavity output taper",json.dumps(c["output_taper"]),"config/diamond_cavity_nominal_v0_2.json","/geometry_um/output_taper","NOMINAL_LINEAR_TAPER")
 add("Diamond transfer guide height (nm)",t["diamond_height_um"]*1000,"config/diamond_sin_transfer_nominal_v0_2.json","/geometry_um/diamond_height_um","SEPARATE_TRANSFER_MODEL","Converted from source micrometres to nanometres.")
 add("SiN transfer guide height (nm)",t["sin_height_um"]*1000,"config/diamond_sin_transfer_nominal_v0_2.json","/geometry_um/sin_height_um","SEPARATE_TRANSFER_MODEL","Converted from source micrometres to nanometres.")
 add("Transfer coupler length (um)",t["coupler_length_um"],"config/diamond_sin_transfer_nominal_v0_2.json","/geometry_um/coupler_length_um","NOMINAL_MODEL")
 add("Oxide window (um)",f'{t["oxide_window"]["length_um"]} x {t["oxide_window"]["width_um"]}',"config/diamond_sin_transfer_nominal_v0_2.json","/geometry_um/oxide_window","ENGINEERING_WINDOW_ASSUMPTION")
 add("Nominal transfer gap (nm)",t["vertical_surface_gap_nm"],"config/diamond_sin_transfer_nominal_v0_2.json","/geometry_um/vertical_surface_gap_nm","IDEALIZED_MODEL_ASSUMPTION","Zero gap is not measured.")
 add("SiN200 grating wavelength (nm)",g["wavelength_um"]*1000,"config/sin200_reference_grating_638_test_v0_1.json","/geometry/wavelength_um","SOURCE_REFERENCE_ONLY")
 add("SiN200 input width (um)",g["waveguide_input_width_um"],"config/sin200_reference_grating_638_test_v0_1.json","/geometry/waveguide_input_width_um","SOURCE_REFERENCE_ONLY")
 add("SiN200 grating period (um)",g["period_um"],"config/sin200_reference_grating_638_test_v0_1.json","/geometry/period_um","SOURCE_REFERENCE_ONLY")
 add("SiN200 grating periods",g["n_periods"],"config/sin200_reference_grating_638_test_v0_1.json","/geometry/n_periods","SOURCE_REFERENCE_ONLY")
 add("SiN200 trench width (um)",gd["trench_width_snapped_um"],"config/sin200_reference_grating_638_test_v0_1.json","/derived_geometry/trench_width_snapped_um","SOURCE_REFERENCE_ONLY")
 add("Loopback bridge (um)",l["bridge_length_um"],"config/sin200_reference_loopback_638_test_v0_1.json","/loopback/bridge_length_um","REFERENCE_LOOPBACK_ONLY")
 add("Loopback width (um)",l["bridge_width_um"],"config/sin200_reference_loopback_638_test_v0_1.json","/loopback/bridge_width_um","REFERENCE_LOOPBACK_ONLY")
 add("2x2 MMI body (um)",f'{m["length_mmi_um"]} x {m["width_mmi_um"]}',"config/sin200_mmi_mzi_reference_test_v0_1.json","/expected_mmi2x2","SOURCE_REFERENCE_ONLY")
 add("MZI differential length (um)",src["config/sin200_mmi_mzi_reference_test_v0_1.json"]["expected_mzi"]["delta_length_um"],"config/sin200_mmi_mzi_reference_test_v0_1.json","/expected_mzi/delta_length_um","SCHEMATIC_ROUTE_REFERENCE")
 add("AlN cantilever (um)",f'{aln["cantilever_length_um"]} x {aln["cantilever_width_um"]}',"design/nominal_integration_design_v0_2.json","/aln_strain_actuator/nominal_mask_starting_geometry","ENGINEERING_STARTING_ASSUMPTION")
 add("AlN thickness (um)",aln["aln_thickness_um"],"design/nominal_integration_design_v0_2.json","/aln_strain_actuator/nominal_mask_starting_geometry/aln_thickness_um","ENGINEERING_STARTING_ASSUMPTION")
 add("Electrode gap (um)",aln["electrode_gap_um"],"design/nominal_integration_design_v0_2.json","/aln_strain_actuator/nominal_mask_starting_geometry/electrode_gap_um","GUIDE_ONLY")
 add("DBR wavelength/pairs",f'{dbr["wavelength_nm"]} nm / {dbr["pair_count"]} pairs',"design/nominal_integration_design_v0_2.json","/dbr","IDEAL_LOSSLESS_REFERENCE")
 add("DBR quarter-wave thicknesses (nm)",json.dumps(dbr["quarter_wave_layer_thickness_nm"]),"design/nominal_integration_design_v0_2.json","/dbr/quarter_wave_layer_thickness_nm","IDEAL_LOSSLESS_REFERENCE")
 for key,value in placements.items():
  add("Display placement: "+key,json.dumps(value),"design_intent/v0_2/config_triflect_design_intent_layout_v0_1.json","/component_placement_um/"+key,"NEW_DISPLAY_ONLY_LAYOUT_ASSUMPTION")
 with path.open("w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def write_pdf(path,png,src,validation):
 d=src["design/nominal_integration_design_v0_2.json"]; styles=getSampleStyleSheet()
 styles.add(ParagraphStyle(name="Small",parent=styles["BodyText"],fontSize=8,leading=11))
 styles.add(ParagraphStyle(name="Warn",parent=styles["BodyText"],fontSize=9,leading=12,textColor=colors.HexColor("#9b3b25")))
 story=[Paragraph("TRIFLECT nominal v0.2 — design-intent dossier",styles["Title"]),
  Paragraph("DESIGN INTENT ONLY — NOT FOR FABRICATION",styles["Warn"]),Spacer(1,5*mm),
  Paragraph("This dossier combines nominal SnV diamond cavity geometry, a separate diamond-to-SiN counter-taper model, an AlN actuator starting concept, a DBR quarter-wave reference, and source-verified 638 nm SiN200 reference components. It is a 2-D plan-view design-intent export; it is not a complete or approved 3-D physical stack.",styles["BodyText"]),
  Spacer(1,4*mm),Image(str(png),width=250*mm,height=140.625*mm),PageBreak(),
  Paragraph("1. Operating target and physical-stack distinctions",styles["Heading1"]),
  Paragraph(f"Project operating target: {d['operating_point']['target_wavelength_nm']} nm and {d['operating_point']['target_temperature_K']} K. These are project targets, not measured device conditions.",styles["BodyText"]),
  Paragraph("Diamond cavity geometry uses the 188 nm membrane reference. The separate diamond-to-SiN transfer model uses a 201 nm diamond guide and 100 nm SiN guide. The SiN200 gratings, loopback and MMI/MZI references are at 638 nm; they are not validated at the 619 nm project target.",styles["Small"]),
  Paragraph("The nominal transfer model assumes zero vertical gap and zero lateral offset. Those are idealized numerical assumptions, not measured interface dimensions. The AlN-to-diamond mechanical attachment and DBR vertical placement are not frozen.",styles["Warn"]),PageBreak(),
  Paragraph("2. Component parameter summary",styles["Heading1"])]
 data=[["Module","Nominal/reference parameters","Evidence class"],
  ["Diamond cavity","35 holes; 261.25 nm beam width; 188 nm thickness; 9 um taper to 50 nm","Literature-informed nominal research geometry"],
  ["Diamond/SiN transfer","21 um coupling length; 201 nm diamond guide; 100 nm SiN guide; 25 x 8 um window","Separate idealized transfer model"],
  ["AlN actuator","30 x 5 um cantilever; 0.5 um thickness; Ti/Au stack and 2 um electrode gap assumption","Engineering starting geometry"],
  ["DBR","12 SiO2/Ta2O5 quarter-wave pairs at 619 nm","Ideal lossless calculation"],
  ["SiN200 routing","638 nm grating, loopback and MMI/MZI reference fixtures","Public source-reference geometry only"]]
 t=Table(data,colWidths=[35*mm,125*mm,95*mm],repeatRows=1)
 t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#183b56")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.4,colors.grey),("VALIGN",(0,0),(-1,-1),"TOP"),("FONTSIZE",(0,0),(-1,-1),8),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#eef3f7")])]))
 story += [t,Spacer(1,5*mm),Paragraph("3. Logical GDS layer map",styles["Heading1"]),
  Paragraph("All GDS identifiers are internal logical roles only. They are not foundry layer numbers or mask-polarity instructions. Annotation and placeholder layers must not be interpreted as mask data.",styles["Small"]),
  Paragraph(json.dumps({f"{v[0]}/{v[1]}":k for k,v in LAYERS.items()},indent=2).replace("\n","<br/>"),styles["Small"]),PageBreak(),
  Paragraph("4. Layout assumptions and export validation",styles["Heading1"]),
  Paragraph("Component XY coordinates and the DBR rim footprint are display-only placements. The DBR rim is a reservation placeholder. The MZI 1x2 splitter and arms are schematic because the source parameter files do not provide the complete routed geometry. Electrode shapes are guide lines only because electrode widths and exact XY edges are not specified.",styles["Small"]),
  Paragraph(f"GDS validation: {validation['status']}. GDSII re-opened using gdstk; {validation['cell_count']} cells, 35 cavity holes in source inventory, and {validation['grating_trench_count']} reference trenches across the two-grating loopback. This is not process DRC or a foundry sign-off.",styles["Small"]),
  Paragraph(f"Plan-view presentation check: {validation.get('plan_view',{}).get('status','NOT_REPORTED')}; {validation.get('plan_view',{}).get('legend_entry_count',0)} numbered component-key entries; overlapping key labels: {validation.get('plan_view',{}).get('legend_text_overlap_count','NOT_CHECKED')}.",styles["Small"]),PageBreak(),
  Paragraph("5. Source traceability",styles["Heading1"]),
  Paragraph("The companion CSV maps numeric parameters to source JSON paths and JSON pointers. The immutable Git blob IDs are recorded in the export manifest and input-sidecar JSON.",styles["Small"]),
  Paragraph("6. Remaining engineering work and release boundary",styles["Heading1"]),
  Paragraph("Still required: actual sample identity and process revision; calibrated cross-section and morphology metrology; same-process complex n,k at 619 nm and 2–4 K; measured SnV location and spectrum; actual diamond/SiN interface and alignment; AlN film orientation/stress and calibrated actuator response; deposited DBR witness-coupon data; exact electrode and mechanical attachment geometry; selected process/PDK and approved layer map/polarity; process-owner and foundry DRC/connectivity sign-off; independent optical and cryogenic validation.",styles["Small"]),
  Paragraph("Disposition: DESIGN INTENT ONLY — NOT FOR FABRICATION. No process PDK is selected, no foundry layer map or mask polarity is applied, and no physical mask generation or fabrication is authorized.",styles["Warn"])]
 doc=SimpleDocTemplate(str(path),pagesize=landscape(A4),rightMargin=12*mm,leftMargin=12*mm,topMargin=12*mm,bottomMargin=12*mm,title="TRIFLECT nominal v0.2 design-intent dossier")
 doc.build(story)

def main():
 placements=json.loads(CONFIG_PATH.read_text(encoding="utf-8"))["component_placement_um"]
 src=load_sources()
 config={"schema_version":"TRIFLECT_DESIGN_INTENT_LAYOUT_V0_1","project":"TRIFLECT-QUNTUM-CHIP",
  "status":"DESIGN_INTENT_ONLY_NOT_FOR_FABRICATION","source_repository":"patricknwekpa-source/TRIFLECT-QUNTUM-CHIP",
  "source_main_commit":SOURCE_COMMIT,"source_blob_ids":SOURCE_BLOBS,
  "operating_point":src["design/nominal_integration_design_v0_2.json"]["operating_point"],
  "component_placement_um":placements,"placement_classification":"New display-only XY placement assumptions; not physical co-registration coordinates.",
  "physical_stack":"NOT_FROZEN; see config/asbuilt_stack_gap_register_v0_1.json",
  "gds_logical_layers_only":{f"{v[0]}/{v[1]}":k for k,v in LAYERS.items()},
  "foundry_layer_map_applied":False,"mask_polarity_assigned":False,"process_drc_performed":False,"fabrication_authorized":False,
  "source_paths":list(SOURCE_BLOBS)}
 CONFIG_PATH.write_text(json.dumps(config,indent=2)+"\n",encoding="utf-8")
 gds=OUT/"TRIFLECT_v0_2_DESIGN_INTENT_NOT_FOR_FABRICATION.gds"
 svg=OUT/"TRIFLECT_v0_2_PLAN_VIEW_DESIGN_INTENT.svg"; png=OUT/"TRIFLECT_v0_2_PLAN_VIEW_DESIGN_INTENT.png"
 pdf=OUT/"TRIFLECT_v0_2_DESIGN_DOSSIER.pdf"; csvpath=OUT/"TRIFLECT_v0_2_PARAMETER_TRACEABILITY.csv"
 validation=build_gds(src,placements,gds); validation["plan_view"]=build_plan(src,placements,svg,png); write_csv(src,csvpath,placements); write_pdf(pdf,png,src,validation)
 outputs=[gds,svg,png,pdf,csvpath,CONFIG_PATH]
 manifest={"schema_version":"TRIFLECT_DESIGN_INTENT_EXPORT_MANIFEST_V0_1","status":"EXPORTED_GDS_READBACK_PASSED_NOT_FOR_FABRICATION",
  "source_repository":"patricknwekpa-source/TRIFLECT-QUNTUM-CHIP","source_main_commit":SOURCE_COMMIT,"source_blob_ids":SOURCE_BLOBS,
  "layout_validation":validation,"outputs":{p.name:{"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()} for p in outputs},
  "release_boundary":{"pdk_selected":False,"foundry_layer_map_applied":False,"mask_polarity_assigned":False,"process_drc_performed":False,"foundry_signoff":False,"optical_performance_validated":False,"physical_mask_generation_authorized":False,"fabrication_authorized":False,"not_for_fabrication":True},
  "validation_scope":{"passed":["Canonical source JSON Git blob IDs verified before export.","GDS written and re-opened with gdstk; expected cells and source geometry inventories checked.","Plan-view component key rendered with numbered callouts and a zero-overlap text-layout check."],"not_established_by_this_export":["Foundry process DRC, foundry layer mapping, and mask polarity.","A calibrated three-dimensional as-built physical stack or physical component co-registration.","Sample-specific morphology, interface metrology, and process revision.","Cryogenic optical performance at the 619 nm project target and 2-4 K.","Measured thermal or actuator response.","Physical gate-performance measurements or experimental fidelity."]},
  "release_boundary_detail":{"three_dimensional_stack_frozen":false,"sample_specific_metrology_available":false,"physically_validated_at_619nm_and_2to4K":false,"thermal_response_measured":false,"gate_performance_measured":false},
  "visual_review":{"component_descriptions_moved_to_numbered_side_key":true,"automated_component_key_collision_check":"PASS","note":"The key-text collision check does not validate physical geometry, component registration, or drawing suitability for fabrication."},
  "limitations":["XY component placements and DBR rim footprint are display assumptions.","188 nm cavity and 201 nm transfer-guide models are intentionally separate.","638 nm SiN reference cells do not validate the 619 nm operating target.","MZI splitter/arms and actuator electrodes are schematic guides.","Physical vertical stack remains unfrozen."]}}
 mp=OUT/"TRIFLECT_v0_2_EXPORT_MANIFEST.json"; mp.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
 bundle=OUT/"TRIFLECT_v0_2_DESIGN_INTENT_PACKAGE.zip"
 included=[OUT/"README.md",pdf,gds,svg,png,csvpath,CONFIG_PATH,mp,Path(__file__)]
 with zipfile.ZipFile(bundle,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for p in included: z.write(p,p.name)
 print(json.dumps({"status":"PASS_DESIGN_INTENT_EXPORT","gds_validation":validation,
  "outputs":[p.name for p in outputs+[mp,Path(__file__),bundle]]},indent=2))

if __name__=="__main__": main()

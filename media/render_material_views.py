"""Blender material illustrations; component geometry is nominal, display axes exaggerated.
Run: blender -b -t 4 --python media/render_material_views.py -- --out /tmp/triflect_views
No physical FEA, electromagnetic field or as-built micrograph is depicted.
"""
import bpy
import json
import math
from pathlib import Path
from mathutils import Vector
import sys

ROOT=Path(__file__).resolve().parents[1]
D=json.loads((ROOT/"design/nominal_integration_design_v0_2.json").read_text())
out=Path(sys.argv[sys.argv.index("--out")+1]) if "--out" in sys.argv else ROOT/"media/views"
out.mkdir(parents=True,exist_ok=True)


def material(name,color,metal=0.0,rough=.3):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=rough
    return m

def setup():
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine="CYCLES";s.cycles.samples=64;s.cycles.use_denoising=False
    s.render.resolution_x=1200;s.render.resolution_y=780;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.film_transparent=False
    s.world.color=(.07,.09,.14)
    s.view_settings.view_transform="AgX"
    return {
        "diamond":material("Diamond – optical nanobeam",(.32,.72,.94),.12,.16),
        "aln":material("AlN piezoelectric",(.13,.33,.64),.22,.3),
        "gold":material("Ti/Au electrode",(.83,.52,.15),.78,.21),
        "oxide":material("SiO2",(.29,.43,.57),.1,.31),
        "silicon":material("Si handle (illustrative)",(.075,.12,.19),.47,.34),
        "sin":material("SiN",(.03,.68,.56),.15,.22),
        "ta":material("Ta2O5",(.47,.26,.69),.22,.22),
        "stage":material("Background",(.013,.025,.055),.18,.4),
        "snv":material("SnV location marker",(.88,.19,.32),.3,.2)
    }

def box(name,center,dim,mat,bevel=.03):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    o=bpy.context.object;o.name=name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat)
    if bevel:
        m=o.modifiers.new("Display edge highlights","BEVEL");m.width=bevel;m.segments=3
        m=o.modifiers.new("Normals","WEIGHTED_NORMAL")
    return o

def prism(name,xy,z,h,mat):
    n=len(xy); vs=[(x,y,z) for x,y in xy]+[(x,y,z+h) for x,y in xy]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(mat)
    return o

def point_at(obj,pos): obj.rotation_euler=(Vector(pos)-obj.location).to_track_quat("-Z","Y").to_euler()
def light(name,pos,power,size,color):
    bpy.ops.object.light_add(type="AREA",location=pos)
    o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape="DISK";o.data.size=size;o.data.color=color
    point_at(o,(0,0,0))
def render(name,scale,target=(0,0,0),camera=(13,-26,21)):
    bpy.ops.object.camera_add(location=camera);cam=bpy.context.object;point_at(cam,target);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    s=bpy.context.scene;s.camera=cam
    light("Key",(-9,-12,17),4200,12,(.76,.87,1))
    light("Fill",(10,5,11),3000,10,(.65,.83,1))
    light("Edge",(-8,12,8),2200,9,(.35,.62,1))
    s.render.filepath=str(out/(name+".png"));bpy.ops.render.render(write_still=True)

# Scene 1: optical nanobeam and actuator shown as separated candidate modules.
m=setup()
g=D["cavity"]["geometry_nm"];holes=D["cavity"]["selected_cavity_hole_layout"]
beam=box("Diamond perforated beam",(-4.5,0,2.4),(7.61681,1.20,.6),m["diamond"],0)
# Retain all 35 x coordinates and scaled radius profile, exaggerate y and z.
cutters=[]
for x,r in zip(holes["hole_centres_x_um"],holes["hole_radii_um"]):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=1.6,location=(x,0,2.4))
    o=bpy.context.object;o.scale.y=4;o.name="Hole";bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);cutters.append(o)
bpy.ops.object.select_all(action="DESELECT")
for o in cutters:o.select_set(True)
bpy.context.view_layer.objects.active=cutters[0];bpy.ops.object.join();cut=cutters[0]
bpy.context.view_layer.objects.active=beam
mod=beam.modifiers.new("Nominal perforations","BOOLEAN");mod.operation="DIFFERENCE";mod.object=cut;mod.solver="EXACT"
bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cut,do_unlink=True)
t=D["cavity"]["cavity_output_taper"];prism("Output taper",[(-.691595,-.6),(8.308405,-.115),(8.308405,.115),(-.691595,.6)],2.1,.6,m["diamond"])
box("Strong mirror anchor",(-9,0,2.4),(1.6,2,.6),m["diamond"])
bpy.ops.mesh.primitive_uv_sphere_add(radius=.20,location=(D["snv_emitter"]["nominal_position_xyz_um"][0],0,2.8))
bpy.context.object.data.materials.append(m["snv"])
# Lower functional module: exaggerated vertical separation and width.
a=D["aln_strain_actuator"]["nominal_mask_starting_geometry"]
box("AlN cantilever",(-.1,0,.38),(a["cantilever_length_um"]*.5,a["cantilever_width_um"]*.52,.46),m["aln"])
box("Anchor",(-8.7,0,.3),(2.2,3.5,.6),m["aln"])
for y in (-.8,.8): box("Ti/Au",(-.9,y,.68),(13,.54,.13),m["gold"])
box("Si handle",(-.5,0,-1.75),(22,8.5,.8),m["silicon"])
box("SiO2 platform",(-.5,0,-1.15),(21.7,8.2,.35),m["oxide"])
box("Stage",(0,0,-2.4),(200,200,.4),m["stage"],0)
render("cavity_actuator",25,(-.6,0,.45),(10,-28,21))
if "--cavity-only" in sys.argv: sys.exit(0)

# Scene 2: oxide window, exposed SiN, diamond taper. The optical gap is
# exploded for clarity; the design assumes zero contact gap.
m=setup()
w=D["diamond_sin_transfer"];hw=w["oxide_window"]["width_um"]/2
box("Si handle", (0,0,-1.6),(27,11,.9),m["silicon"])
box("3 um BOX (vertical exaggerated)",(0,0,-.75),(26.5,10.6,.8),m["oxide"])
for y in (-hw-.6,hw+.6):
    box("Oxide bank",(0,y,.1),(25,1.1,.9),m["oxide"])
prism("SiN inverse taper",[(-10.5,-.045),(-6.5,-.9),(10.5,-.9),(10.5,.9),(-6.5,.9),(-10.5,.045)],-.33,.34,m["sin"])
prism("Diamond counter taper",[(-10.5,-.5),(1.5,-.5),(10.5,-.096),(10.5,.096),(1.5,.5),(-10.5,.5)],1.0,.50,m["diamond"])
box("Left diamond access",(-11.5,0,1.25),(2,.98,.5),m["diamond"])
box("Right SiN access",(11.5,0,-.16),(2,1.8,.34),m["sin"])
box("Stage",(0,0,-2.25),(200,200,.4),m["stage"],0)
render("transfer",33,(0,0,0),(9,-31,23))

# Scene 3: standalone 12-pair DBR reference; correct sequence and thickness ratio.
m=setup()
d=D["dbr"];z=-1.8
for i in range(d["pair_count"]):
    for key,mat in [("Ta2O5",m["ta"]),("SiO2",m["oxide"])]:
        h=d["quarter_wave_layer_thickness_nm"][key]/106.18005490259583*.23
        box(f"Pair {i+1} {key}",(0,0,z+h/2),(7,5.4,h-.012),mat,.025);z+=h
box("Reflector support",(0,0,-2.15),(8,6.4,.55),m["silicon"])
box("Stage",(0,0,-2.6),(200,200,.4),m["stage"],0)
render("reflector",13,(0,0,.5),(11,-17,12))

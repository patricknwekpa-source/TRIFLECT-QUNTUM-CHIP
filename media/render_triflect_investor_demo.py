"""Assemble a narrated nominal-design and time-domain model illustration.

First render 3D component views with Blender (render_material_views.py).
Then run with four authorized 19-s narration WAVs, in script order:
python media/render_triflect_investor_demo.py --views /tmp/triflect_views --narration a.wav b.wav c.wav d.wav
Requires Pillow, NumPy, SciPy and FFmpeg; no physical-device rendering is implied.
"""
from pathlib import Path
import argparse, json, math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulations.layer2_virtual_gate_benchmark import DEFAULT_CONFIG, validate_config, optimize_cz_detuning
from simulations.time_domain_virtual_gate import solve_pulse

W,H,FPS,DURATION=1280,720,24,76
BG="#091421";WHITE="#EAF5FF";MUTED="#ACBDCF";BLUE="#79C7FF";MINT="#52DCCE";GOLD="#EAC17C";LINE="#2B4055";PANEL="#102337";RED="#FF9F98"
FONTDIR=Path("/usr/share/fonts/truetype/dejavu")
if not FONTDIR.is_dir():
    import matplotlib
    FONTDIR=Path(matplotlib.get_data_path())/"fonts"/"ttf"
fonts={}
def font(size,bold=False):
    k=(size,bold)
    if k not in fonts:fonts[k]=ImageFont.truetype(str(FONTDIR/("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")),size)
    return fonts[k]
def txt(d,xy,s,size=24,color=WHITE,bold=False,anchor=None):
    d.text(xy,s,font=font(size,bold),fill=color,anchor=anchor)
def rect(d,xy,fill=PANEL,outline=LINE,r=13):
    d.rounded_rectangle(xy,r,fill=fill,outline=outline,width=1)
def wrap(d,s,size,maxw):
    result=[];line=""
    for word in s.split():
        a=(line+" "+word).strip()
        if d.textlength(a,font=font(size))>maxw and line:result.append(line);line=word
        else:line=a
    result.append(line);return result
def para(d,xy,s,size=21,color=MUTED,maxw=380):
    x,y=xy
    for line in wrap(d,s,size,maxw):
        txt(d,(x,y),line,size,color);y+=size+10
    return y
def line(d,pts,color=LINE,w=2):d.line(pts,fill=color,width=w,joint="curve")
def arrow(d,p,q,color=BLUE):
    line(d,[p,q],color,3)
    a=math.atan2(q[1]-p[1],q[0]-p[0])
    d.polygon([q,(q[0]-10*math.cos(a-.5),q[1]-10*math.sin(a-.5)),(q[0]-10*math.cos(a+.5),q[1]-10*math.sin(a+.5))],fill=color)
def base(title,kicker,classification="PROPOSED COMPONENTS  •  3-D ILLUSTRATION  •  NOT TO SCALE"):
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im)
    txt(d,(48,30),"BLUE HAWK",21,BLUE,True)
    txt(d,(1232,33),"TRIFLECT  /  RESEARCH INITIATIVE",16,MUTED,anchor="ra")
    line(d,[(48,67),(1232,67)])
    txt(d,(48,87),kicker.upper(),18,MINT,True)
    txt(d,(48,120),title,39,WHITE,True)
    line(d,[(48,663),(1232,663)])
    txt(d,(48,681),classification,16,GOLD,True)
    return im
def panel(im,path,coords):
    x,y,w,h=coords;img=Image.open(path).convert("RGB")
    if Path(path).name=="reflector.png":
        fitted=ImageOps.contain(img,(w,h),method=Image.Resampling.LANCZOS)
        img=Image.new("RGB",(w,h),"#102437");img.paste(fitted,((w-fitted.width)//2,(h-fitted.height)//2))
    else:img=ImageOps.fit(img,(w,h),method=Image.Resampling.LANCZOS)
    im.paste(img,(x,y));d=ImageDraw.Draw(im);d.rectangle((x,y,x+w-1,y+h-1),outline=LINE,width=1)
def stat(d,x,y,value,label,col=BLUE):
    txt(d,(x,y),value,32,col,True)
    txt(d,(x,y+43),label,18,MUTED)
def logo(im,xy=(48,185),target=(300,190)):
    mark=Image.open(ROOT/"media/blue_hawk_emblem.png").convert("RGBA")
    mark.thumbnail(target);im.paste(mark,xy,mark)

def scenes(views):
    design=json.loads((ROOT/"design/nominal_integration_design_v0_2.json").read_text())
    r=json.loads((ROOT/"results/time_domain_virtual_gate/summary.json").read_text())
    rows={(s["trajectory"],s["pulse_intensity_rms_width_ns"]):s for s in r["scenarios"]}
    scenes=[]
    im=base("A new research pathway for quantum hardware","Founder vision");d=ImageDraw.Draw(im)
    panel(im,views/"cavity_actuator.png",(472,178,760,457))
    logo(im,(51,179),(320,213));d=ImageDraw.Draw(im)
    txt(d,(48,402),"TRIFLECT",49,WHITE,True)
    para(d,(50,470),"Motion-controlled cavity reflection for future spin–photon interconnects.",24,MUTED,385)
    txt(d,(50,607),"619 nm  /  2–4 K design targets",17,MINT,True)
    scenes.append((0,im))
    im=base("From structural motion to optical reflection","The proposed mechanism");d=ImageDraw.Draw(im)
    panel(im,views/"cavity_actuator.png",(48,183,754,454));d=ImageDraw.Draw(im)
    # Explicitly functional stages, not a signed-off vertical assembly.
    for y,c,title,detail in [(190,BLUE,"L2  Structural control","Prescribed logical detuning branches"),(329,MINT,"L3  Interlayer transfer","Hypothesized strain / displacement transfer"),(468,GOLD,"L1  Optical response","Spin-dependent complex reflection")]:
        rect(d,(826,y,1232,y+107));txt(d,(846,y+17),title,21,c,True);para(d,(846,y+52),detail,17,MUTED,360)
        if y<468:arrow(d,(1028,y+109),(1028,y+135),BLUE)
    scenes.append((4.6,im))
    g=design["cavity"]["geometry_nm"]
    im=base("Diamond nanobeam and SnV spin","Optical subsystem  /  layer 1");d=ImageDraw.Draw(im)
    panel(im,views/"cavity_actuator.png",(48,183,754,454));d=ImageDraw.Draw(im)
    rect(d,(826,183,1232,637))
    txt(d,(849,205),"Diamond cavity",27,BLUE,True)
    stat(d,849,256,f"{g['diamond_thickness']} nm","Reference membrane thickness")
    stat(d,849,337,f"{g['beam_width']:g} nm","Nominal beam width")
    stat(d,849,418,f"{g['lattice_constant']:g} nm","Lattice period")
    para(d,(849,509),"Red marker: candidate SnV location. Patterned holes confine and shape optical response.",20,MUTED,354)
    txt(d,(76,195),"Diamond and optical taper • above actuator",17,WHITE,True)
    scenes.append((19,im))
    a=design["aln_strain_actuator"]["nominal_mask_starting_geometry"]
    im=base("Piezoelectric control of strain","Structural-control subsystem  /  layer 2");d=ImageDraw.Draw(im)
    panel(im,views/"cavity_actuator.png",(48,183,754,454));d=ImageDraw.Draw(im)
    rect(d,(826,183,1232,637));txt(d,(849,205),"Aluminum nitride",27,BLUE,True)
    stat(d,849,258,f"{a['cantilever_length_um']} × {a['cantilever_width_um']} µm","Nominal cantilever footprint")
    stat(d,849,339,f"{a['aln_thickness_um']*1000:g} nm","AlN film thickness")
    stat(d,849,420,"Ti / Au","10 / 100 nm nominal electrodes",GOLD)
    para(d,(849,510),"Proposed actuator changes strain and cavity detuning. Quantum-coherent control remains unproven.",20,MUTED,354)
    txt(d,(76,195),"Gold: electrodes  •  blue: AlN  •  optical beam above",17,WHITE,True)
    scenes.append((30.8,im))
    w=design["diamond_sin_transfer"]
    im=base("Routing photons across materials","Interlayer interface  /  transfer concept");d=ImageDraw.Draw(im)
    panel(im,views/"transfer.png",(48,183,754,454));d=ImageDraw.Draw(im)
    rect(d,(826,183,1232,637));txt(d,(849,205),"Diamond → SiN",27,MINT,True)
    stat(d,849,257,f"{w['coupler_length_um']} µm","Counter-taper overlap",MINT)
    stat(d,849,338,f"{w['sin_waveguide_thickness_nm']} nm","Exposed SiN film")
    stat(d,849,419,"25 × 8 µm","Nominal oxide window")
    para(d,(849,510),"201 nm transfer-diamond reference; 3 µm buried oxide. Gap exaggerated; ideal direct contact assumed.",20,MUTED,354)
    txt(d,(76,195),"Cyan: diamond  •  green: SiN  •  gray: oxide",17,WHITE,True)
    scenes.append((38,im))
    db=design["dbr"]
    im=base("A dielectric reflector reference","Complementary optical design");d=ImageDraw.Draw(im)
    panel(im,views/"reflector.png",(48,183,754,454));d=ImageDraw.Draw(im)
    rect(d,(826,183,1232,637));txt(d,(849,205),"Reflector stack",27,BLUE,True)
    stat(d,849,257,f"{db['pair_count']} pairs","Alternating SiO₂ / Ta₂O₅")
    stat(d,849,338,f"{db['quarter_wave_layer_thickness_nm']['SiO2']:.1f} / {db['quarter_wave_layer_thickness_nm']['Ta2O5']:.1f} nm","Ideal quarter-wave thicknesses")
    stat(d,849,419,f"{db['total_thickness_um']:.2f} µm","Calculated total thickness")
    para(d,(849,510),"Standalone nominal coating concept. Exact placement, film properties and reflectance require review.",20,MUTED,354)
    scenes.append((46.9,im))
    im=base("Follow the photon through time","Time-domain calculation","SYNTHETIC COHERENT-AMPLITUDE MODEL  •  NOT MEASURED DEVICE PERFORMANCE");d=ImageDraw.Draw(im)
    rect(d,(48,183,812,637));rect(d,(835,183,1232,637))
    txt(d,(74,205),"Reflected pulse envelopes",25,WHITE,True)
    txt(d,(74,242),"Intensity (1/ns); 0.25 ns RMS width, settled-control case",17,MUTED)
    v=validate_config(json.loads(DEFAULT_CONFIG.read_text()));rates=v["rates"];det=optimize_cz_detuning(rates)
    t,u,out,_=solve_pulse(rates,det,.25)
    mask=(t>=-1.25)&(t<=2.5);t=t[mask];u=u[mask];out=out[:,mask]
    colors=[WHITE,BLUE,MINT];data=[abs(u)**2,abs(out[0])**2,abs(out[1])**2]
    x0,x1,y0,y1=103,776,542,289
    ymax=max(float(np.max(yy)) for yy in data)*1.12
    for f in [0,.25,.5,.75,1]:
        y=y0-(y0-y1)*f;line(d,[(x0,y),(x1,y)],LINE,1)
        txt(d,(x0-8,y),f"{ymax*f:.1f}",14,MUTED,anchor="rm")
    for T in [-1,0,1,2]:
        x=x0+(T-t[0])/(t[-1]-t[0])*(x1-x0)
        txt(d,(x,y0+22),str(T),15,MUTED,anchor="ma")
    for arr,col in zip(data,colors):
        pts=[(x0+(tt-t[0])/(t[-1]-t[0])*(x1-x0),y0-(y0-y1)*yy/ymax) for tt,yy in zip(t,arr)]
        line(d,pts,col,3)
    for i,(name,col) in enumerate(zip(["Input","Spin 0 reflection","Spin 1 reflection"],colors)):
        x=74+i*230;line(d,[(x,604),(x+25,604)],col,3);txt(d,(x+35,604),name,15,MUTED,anchor="lm")
    txt(d,(x1,y0+22),"ns",15,MUTED,anchor="ra")
    txt(d,(859,205),"Short pulse",27,BLUE,True)
    p=rows["settled",.25]
    stat(d,859,258,f"{100*p['success_weighted_average_gate_fidelity']:.2f}%","Success-weighted CZ fidelity",RED)
    stat(d,859,339,f"{100*p['mean_accepted_reflection_probability']:.2f}%","Mean accepted reflection",MINT)
    para(d,(859,442),"Finite bandwidth separates temporal modes and reduces coherence. Power alone cannot establish gate fidelity.",20,MUTED,340)
    scenes.append((57,im))
    im=base("99%+ is the target — test it, don't assume it","Quantitative virtual scenarios","SYNTHETIC MODEL  •  CONDITIONAL ON ACCEPTED REFLECTION  •  NOT HARDWARE FIDELITY");d=ImageDraw.Draw(im)
    rect(d,(48,183,805,637));rect(d,(829,183,1232,637))
    txt(d,(73,205),"Success-weighted CZ fidelity",25,WHITE,True)
    # Full displayed axis 90–100 with visible threshold; below-axis values are not clipped.
    rr=[("0.25 ns settled",rows["settled",.25]),("1 ns settled",rows["settled",1.]),("8 ns settled",rows["settled",8.]),("8 ns late ramp",rows["late_ramp",8.]),("8 ns ringing",rows["ringing",8.])]
    bx0,bx1=285,770;lo,hi=88.0,100.0
    xx=lambda v:bx0+(v-lo)/(hi-lo)*(bx1-bx0)
    for x in (88,90,92,94,96,98,100):
        px=xx(x);line(d,[(px,276),(px,556)],LINE,1);txt(d,(px,575),f"{x}%",14,MUTED,anchor="ma")
    target=xx(99);line(d,[(target,260),(target,560)],GOLD,2);txt(d,(target-5,245),"99% target",15,GOLD,True,anchor="ra")
    for i,(name,z) in enumerate(rr):
        y=292+i*57;f=100*z["success_weighted_average_gate_fidelity"];col=MINT if z["synthetic_target_pass"] else RED
        txt(d,(72,y+15),name,17,WHITE,anchor="lm");d.rounded_rectangle((bx0,y,xx(f),y+31),radius=6,fill=col)
        txt(d,(xx(f)-8,y+15),f"{f:.2f}",15,BG,True,anchor="rm")
    txt(d,(851,205),"Screen results",27,BLUE,True)
    stat(d,851,256,f"{r['scenario_target_pass_count']} / {r['scenario_count']}","Synthetic scenarios ≥99%",MINT)
    stat(d,851,345,f"{100*rows['settled',8.]['mean_accepted_reflection_probability']:.2f}%","8 ns settled mean acceptance")
    para(d,(851,438),"The response uses synthetic rates and ideal local correction. No physical gate or end-to-end heralding claim follows.",20,MUTED,350)
    scenes.append((63.5,im))
    im=base("Build toward independent evidence","The next milestone","RESEARCH ROADMAP  •  NO PHYSICAL MEASUREMENT OR FABRICATION AUTHORIZATION");d=ImageDraw.Draw(im)
    logo(im,(50,205),(312,205));d=ImageDraw.Draw(im)
    txt(d,(48,437),"BLUE HAWK",40,BLUE,True)
    para(d,(50,490),"A global quantum hardware ambition, starting with one testable hypothesis.",22,MUTED,380)
    for y,n,title,detail in [(185,"01","Independent review","Review modeled mechanism and real sample feasibility."),(334,"02","Cryogenic validation","Measure displacement, cavity shift and spin-resolved reflection."),(483,"03","Gate characterization","Measure conditional fidelity, leakage and accepted event rate.")]:
        rect(d,(472,y,1232,y+137));txt(d,(496,y+25),n,29,MINT,True);txt(d,(563,y+19),title,26,WHITE,True);para(d,(563,y+66),detail,20,MUTED,620)
    scenes.append((68.4,im))
    # Pulse plot cursor coordinates and scenario frame index.
    return scenes,(x0,x1,y0,y1)

def render(views,narration,out):
    scene,axes=scenes(views);out.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","pipe:0"]
    for p in narration:cmd+=["-i",str(p)]
    cmd+=["-i",str(ROOT/"media/narration_v0_2.srt")]
    cmd+=["-filter_complex","[1:a][2:a][3:a][4:a]concat=n=4:v=0:a=1,loudnorm=I=-17:LRA=7:TP=-1.5[a]","-map","0:v","-map","[a]","-map","5:0","-c:s","mov_text","-metadata:s:s:0","language=eng","-c:v","libx264","-preset","fast","-crf","26","-pix_fmt","yuv420p","-c:a","aac","-b:a","112k","-ar","48000","-movflags","+faststart","-t",str(DURATION),str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        i=0
        for n in range(FPS*DURATION):
            t=n/FPS
            while i+1<len(scene) and t>=scene[i+1][0]:i+=1
            start,img=scene[i]
            if i>0 and t-start<.33:
                im=Image.blend(scene[i-1][1],img,(t-start)/.33)
            else:im=img.copy()
            d=ImageDraw.Draw(im)
            if i==6:
                x0,x1,y0,y1=axes;pos=x0+(x1-x0)*min(1,max(0,(t-57)/5.8))
                line(d,[(pos,y1),(pos,y0)],GOLD,2)
            d.rectangle((48,715,48+1184*t/DURATION,719),fill=BLUE)
            p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait()!=0:raise RuntimeError("FFmpeg render failed.")
    return scene

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--views",type=Path,required=True)
    p.add_argument("--narration",type=Path,nargs=4,required=True)
    p.add_argument("--out",type=Path,default=ROOT/"media/blue_hawk_triflect_investor_demo.mp4")
    a=p.parse_args();render(a.views,a.narration,a.out)

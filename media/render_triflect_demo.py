#!/usr/bin/env python3
"""Render an illustrative video driven by the synthetic one-port reflection model.

Requires NumPy, Pillow, FFmpeg and optionally an authorized 32-second narration
WAV. Not FDTD, FEM, process tomography or a fabricated-device visualization.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from simulations.virtual_motion_robustness import build_report, amplitudes_at
from simulations.layer2_virtual_gate_benchmark import DEFAULT_CONFIG, validate_config

W,H,FPS,DURATION=1280,720,24,32
NAVY="#071325"; PANEL="#11243D"; LINE="#254462"; WHITE="#F1F7FF"
MUTED="#ACBED0"; BLUE="#49B4FF"; CYAN="#55E5E2"; AMBER="#FFC57D"
FONT_PATH=Path("/usr/share/fonts/truetype/dejavu")
if not FONT_PATH.is_dir():
    import matplotlib
    FONT_PATH=Path(matplotlib.get_data_path())/"fonts"/"ttf"
def font(size,bold=False):
    return ImageFont.truetype(str(FONT_PATH/("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")),size)
F={s:font(s) for s in (16,18,20,22,24,28,32,36,44,60)}
B={s:font(s,True) for s in (16,18,20,22,24,28,32,36,44,60)}

def txt(d,xy,label,size=24,color=WHITE,bold=False,anchor=None):
    d.text(xy,label,font=(B if bold else F)[size],fill=color,anchor=anchor)
def box(d,coords,fill=PANEL,outline=LINE,r=18):
    d.rounded_rectangle(coords,radius=r,fill=fill,outline=outline,width=2)
def line(d,pts,color=LINE,width=3):
    d.line(pts,fill=color,width=width,joint="curve")
def arrow(d,p,q,color=BLUE,width=4):
    line(d,[p,q],color,width)
    dx,dy=q[0]-p[0],q[1]-p[1]; a=math.atan2(dy,dx)
    d.polygon([q,(q[0]-14*math.cos(a-.45),q[1]-14*math.sin(a-.45)),
                 (q[0]-14*math.cos(a+.45),q[1]-14*math.sin(a+.45))],fill=color)
def label(d,x,y,title,body):
    txt(d,(x,y),title,24,WHITE,True)
    txt(d,(x,y+39),body,20,MUTED)
def header(d,title,sub):
    txt(d,(55,35),"BLUE HAWK",22,BLUE,True)
    txt(d,(1225,38),"TRIFLECT  /  RESEARCH CONCEPT",16,MUTED,anchor="ra")
    line(d,[(55,75),(1225,75)],LINE,2)
    txt(d,(55,99),title,44,WHITE,True)
    txt(d,(55,157),sub,20,MUTED)
def footer(d,t):
    line(d,[(55,655),(1225,655)],LINE,2)
    txt(d,(55,679),"SYNTHETIC MODEL  •  NOT EXPERIMENTALLY VALIDATED",16,AMBER,True)
    txt(d,(1225,678),f"{t:04.1f} s / 32 s",16,MUTED,anchor="ra")
    d.rectangle([55,709,55+1170*t/DURATION,714],fill=BLUE)
def subtitle(d,lines):
    # High-contrast stable subtitle bar, with two lines when required.
    d.rounded_rectangle((55,579,1225,644),12,fill="#091827",outline=LINE,width=1)
    for j,s in enumerate(lines):
        txt(d,(W//2,592+j*26),s,18,WHITE,anchor="ma")
def dot(d,x,y,r,color):
    d.ellipse((x-r,y-r,x+r,y+r),fill=color)
def chip(d,x,y,scale=1.0):
    # Geometric schematic, not physical dimensions.
    w=int(230*scale); h=int(105*scale)
    box(d,(x,y,x+w,y+h),fill="#183650",outline=BLUE,r=12)
    for j in range(5):
        yy=y+16+j*(h-32)/4
        line(d,[(x+15,yy),(x+w*.35,yy),(x+w*.50,y+h/2),(x+w*.85,yy)],"#3694D3",2)
    dot(d,x+w*.5,y+h/2,8,CYAN)

def frame(t,report,grid,rates,logo):
    im=Image.new("RGB",(W,H),NAVY); d=ImageDraw.Draw(im)
    if t<6.5:
        header(d,"Connecting future quantum systems","A proposed solid-state spin–photon interconnect")
        if logo:
            mark=logo.copy(); mark.thumbnail((310,205)); im.paste(mark,(60,207),mark)
        else:
            txt(d,(60,260),"BLUE HAWK",36,BLUE,True)
        txt(d,(60,430),"TRIFLECT",60,WHITE,True)
        txt(d,(63,500),"First research initiative",24,MUTED)
        box(d,(465,217,1225,542))
        chip(d,505,310,1.0); chip(d,955,310,1.0)
        line(d,[(735,362),(955,362)],BLUE,6)
        for shift in (0,.5):
            px=735+220*((t*.5+shift)%1)
            dot(d,px,362,7,CYAN)
        txt(d,(620,263),"Spin node A",24,WHITE,True,anchor="ma")
        txt(d,(1070,263),"Spin node B",24,WHITE,True,anchor="ma")
        txt(d,(845,438),"Photonic link",24,BLUE,True,anchor="ma")
        txt(d,(845,484),"Conceptual network — no device shown",18,MUTED,anchor="ma")
        subtitle(d,["Blue Hawk's first research initiative, Triflect,","explores a spin-photon quantum interconnect."])
    elif t<12.6:
        header(d,"Motion → cavity detuning","Functional subsystems — schematic motion exaggerated")
        box(d,(55,218,755,550)); box(d,(780,218,1225,550))
        # A smoothly swept illustrative coordinate between the two virtual branch endpoints.
        x=-math.cos(2*math.pi*(t-6.5)/6.1)
        dx=x*46
        for yy,c,name in [(268,"#174D79","Layer 2  /  structural control"),(365,"#254F63","Layer 3  /  transfer"),(456,"#203F70","Layer 1  /  SnV cavity")]:
            d.rounded_rectangle((92,yy,710,yy+61),9,fill=c,outline=LINE,width=2)
            txt(d,(113,yy+19),name,20,WHITE,True)
        d.rounded_rectangle((455+dx,281,600+dx,316),7,fill=BLUE)
        arrow(d,(528+dx,331),(528+dx,363),CYAN)
        arrow(d,(528+dx,424),(528+dx,455),CYAN)
        # Holes denote a conceptual nanobeam.
        for k in range(7): dot(d,455+k*31,486,7,NAVY)
        dot(d,548,486,5,AMBER)
        delta=x*report["nominal_detuning_rad_per_s"]/1e9
        label(d,810,248,"Virtual coordinate",f"{x:+.2f} nm")
        label(d,810,338,"Cavity detuning",f"{delta:+.2f} × 10⁹ rad/s")
        txt(d,(810,435),"Probe frequency fixed",20,MUTED)
        txt(d,(810,468),"Detuning = probe − cavity",20,CYAN,True)
        txt(d,(810,507),"Sensitivity chosen by phase matching",16,AMBER)
        subtitle(d,["Structural motion is proposed to shift","the cavity resonance."])
    elif t<18.6:
        header(d,"Spin-dependent complex reflection","Calculated from the repository's single-sided weak-excitation model")
        x=-math.cos(2*math.pi*(t-12.6)/6.0)
        delta=x*report["nominal_detuning_rad_per_s"]
        a=amplitudes_at(rates,delta,delta)[:2]
        box(d,(55,214,733,554)); box(d,(758,214,1225,554))
        cx,cy,scale=390,385,132
        d.ellipse((cx-scale,cy-scale,cx+scale,cy+scale),outline=LINE,width=2)
        line(d,[(cx-154,cy),(cx+154,cy)],MUTED,2)
        line(d,[(cx,cy-145),(cx,cy+145)],MUTED,2)
        txt(d,(cx+168,cy-11),"Re",18,MUTED)
        txt(d,(cx+12,cy-146),"Im",18,MUTED)
        for z,c in zip(a,(CYAN,BLUE)):
            q=(cx+z.real*scale,cy-z.imag*scale)
            arrow(d,(cx,cy),q,c,5); dot(d,*q,7,c)
        txt(d,(90,234),"Complex amplitude  r",22,WHITE,True)
        dot(d,92,530,6,CYAN); txt(d,(107,516),"Coupled spin",18,MUTED)
        dot(d,295,530,6,BLUE); txt(d,(310,516),"Uncoupled spin",18,MUTED)
        label(d,788,247,"Detuning",f"{delta/1e9:+.2f} × 10⁹ rad/s")
        txt(d,(788,331),"Coupled  |r|²",20,CYAN,True); txt(d,(1190,331),f"{abs(a[0])**2:.3f}",24,WHITE,True,anchor="ra")
        txt(d,(788,378),"Uncoupled  |r|²",20,BLUE,True); txt(d,(1190,378),f"{abs(a[1])**2:.3f}",24,WHITE,True,anchor="ra")
        phase=np.degrees(np.angle(a[0]/a[1]))
        txt(d,(788,438),"Spin phase contrast",20,WHITE,True)
        txt(d,(1190,438),f"{phase:+.1f}°",28,WHITE,True,anchor="ra")
        txt(d,(788,505),"Not a measured reflection trace",18,AMBER)
        subtitle(d,["The resulting detuning changes","the complex reflection for each spin state."])
    elif t<23.3:
        header(d,"Testing the mechanism virtually","Matched one-port model; static control is an ablation, not a rival architecture")
        box(d,(55,217,620,550)); box(d,(645,217,1225,550))
        for x0,ttl,key,color in [(84,"Motion enabled","motion_enabled_nominal",CYAN),(674,"Motion removed","motion_removed_static_ablation",BLUE)]:
            r=report[key]
            txt(d,(x0,242),ttl,28,WHITE,True)
            txt(d,(x0,299),f"{abs(r['nonlocal_phase_deg']):.0f}°",60,color,True)
            txt(d,(x0,367),"Nonlocal controlled phase",20,MUTED)
            txt(d,(x0,423),f"{100*r['success_weighted_average_gate_fidelity']:.1f}%",44,WHITE,True)
            txt(d,(x0,480),"Success-weighted CZ fidelity",20,MUTED)
        subtitle(d,["This animation shows a synthetic model,","not a measured device."])
    else:
        header(d,"The next evidence milestone","From model to a qualified single-node study")
        stages=[("01","Identify a sample","Diamond SnV device","Qualified facility"),
                ("02","Calibrate and measure","Motion, resonance,","complex reflection"),
                ("03","Independent review","Process reconstruction","Uncertainty and limitations")]
        for j,(number,ttl,l1,l2) in enumerate(stages):
            x0=55+j*398
            box(d,(x0,240,x0+374,540),outline=BLUE if j==0 else LINE)
            txt(d,(x0+24,263),number,24,BLUE,True)
            txt(d,(x0+24,325),ttl,24,WHITE,True)
            txt(d,(x0+24,388),l1,20,MUTED);txt(d,(x0+24,420),l2,20,MUTED)
            txt(d,(x0+24,486),"PENDING",18,AMBER,True)
            if j<2: arrow(d,(x0+374,387),(x0+398,387),BLUE,3)
        subtitle(d,["The next milestone is to test this mechanism on an identified","diamond sample, with calibrated measurements and independent review."])
    footer(d,t)
    return im

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--audio",type=Path)
    p.add_argument("--logo",type=Path,default=ROOT/"media/blue_hawk_emblem.png")
    args=p.parse_args()
    raw=DEFAULT_CONFIG.read_bytes(); cfg=json.loads(raw)
    report,grid=build_report(cfg,hashlib.sha256(raw).hexdigest())
    rates=validate_config(cfg)["rates"]
    logo=Image.open(args.logo).convert("RGBA") if args.logo.is_file() else None
    args.output.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-"]
    if args.audio:
        cmd+=["-i",str(args.audio),"-af","loudnorm=I=-19:TP=-2:LRA=8","-c:a","aac","-b:a","80k","-ar","48000"]
    else: cmd+=["-an"]
    cmd+=["-c:v","libx264","-pix_fmt","yuv420p","-crf","26","-preset","fast","-t",str(DURATION),"-movflags","+faststart",str(args.output)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(FPS*DURATION):
            proc.stdin.write(frame(i/FPS,report,grid,rates,logo).tobytes())
    finally:
        proc.stdin.close()
    if proc.wait(): raise RuntimeError("FFmpeg render failed.")
    return 0

if __name__=="__main__":
    raise SystemExit(main())

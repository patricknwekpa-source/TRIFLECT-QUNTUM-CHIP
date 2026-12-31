"""Render the 60 second research cut, then mux three authorized 20s speech tracks."""
import csv,json,math,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache

M=Path(__file__).resolve().parent
R=M.parent/"results"
blue="#82ccff"; mint="#63e1cb"; gold="#ffcb83"; white="#f3f7fe"; gray="#acc2d9"; bg="#071525"
profile=list(csv.DictReader((R/"shared_junction/profile.csv").open()))[::10]
trials=list(csv.DictReader((R/"predictive/synthetic.csv").open()))
mech=json.loads((R/"extension_review/summary.json").read_text())["mechanical"][-1]
logo=Image.open(M/"blue_hawk_emblem.png").convert("RGBA")
logo.thumbnail((315,200))
@lru_cache(None)
def font(s,b):
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf",s)
def shot(t):
    im=Image.new("RGB",(1280,720),bg)
    d=ImageDraw.Draw(im)
    def label(x,y,v,s=24,c=white,b=False):
        assert x+d.textlength(v,font=font(s,b))<1270,v
        d.text((x,y),v,font=font(s,b),fill=c)
    label(64,40,"BLUE HAWK",23,blue,True)
    label(944,43,"TRIFLECT   /   RESEARCH",18,gray,True)
    d.line((64,88,1216,88),fill="#29455d",width=2)
    if t<13:
        label(64,135,"Keeping quantum nodes in tune",51,white,True)
        for x,name in [(95,"Node A"),(925,"Node B")]:
            d.rounded_rectangle((x,312,x+255,446),22,fill="#143755",outline=blue,width=2)
            label(x+68,357,name,28,white,True)
        for i,c in enumerate([blue,mint]):
            d.line([(350+j,379+40*math.sin(j*.047-t*3+i*(1.6-min(1.6,t/6)))) for j in range(576)],fill=c,width=4)
        label(64,542,"A proposed spin–photon link",34,mint,True)
        label(64,598,"Can a mechanical adjustment compensate for optical drift?",25,gray)
    elif t<20:
        label(64,135,"How motion could change reflection",45,white,True)
        for i,(a,b,c) in enumerate([("AlN actuator","Applies strain",gold),("Diamond cavity","Shifts resonance",blue),("Reflected light","Carries spin information",mint)]):
            x=65+393*i
            d.rounded_rectangle((x,300,x+350,473),16,fill="#112e47",outline=c,width=2)
            label(x+22,337,a,30,c,True);label(x+22,400,b,23)
            if i<2:label(x+354,359,"→",35,gray)
        label(65,554,"Proposed operating point    619 nm    /    2–4 K",27,gray)
    elif t<33:
        label(64,131,"One diamond film. One shared taper.",45,white,True)
        label(65,214,"193 nm diamond candidate",27,blue,True)
        label(741,214,"100 nm silicon nitride",27,mint,True)
        for key,col in [("sin_width_nm","#1c9688"),("diamond_width_nm","#76bffc")]:
            pts=[(70+1130*i/(len(profile)-1),float(row[key])*.117) for i,row in enumerate(profile)]
            d.polygon([(x,404-y) for x,y in pts]+[(x,404+y) for x,y in pts[::-1]],fill=col)
        x=70+1130*min(1,(t-20)/12)
        d.line((x,274,x,534),fill=gold,width=2)
        label(65,552,"261.25 nm entrance",22,blue);label(498,552,"21 µm overlap",22,mint);label(1040,552,"50 nm tip",22,blue)
        label(65,603,"Plan view from the candidate profile   •   Widths exaggerated",20,gray)
    elif t<40:
        label(64,130,"The mechanical cost of a longer beam",44,white,True)
        for i,(name,value) in enumerate([("Reference",1),("Extended",mech["compliance_ratio"])]):
            y=295+i*130
            label(65,y,name,26,gray)
            d.rounded_rectangle((270,y,270+135*value,y+40),8,fill=[blue,gold][i])
            label(290+135*value,y-3,f"{value:.2f}×",30,white,True)
        label(64,548,"Tip deflection under equal load   /   Free-beam simulation",27)
        label(64,601,"Contact with the guide could change the response.",22,gray)
    elif t<53:
        fast=t>=46.5
        label(64,125,"Fast drift and higher sensor noise" if fast else "Delayed feedback under slow drift",44,white,True)
        label(65,208,"Cycles reaching 99% conditional Bell fidelity   /   900 ns delay",26,gray)
        for i,(k,name) in enumerate([("adaptive","Adaptive"),("slow_gain","Fixed gain 0.25"),("kalman","Kalman")]):
            n=sum(int(r["passing"]) for r in trials if r["case"]==("fast_noisy" if fast else "delayed") and r["policy"]==k)
            y=292+i*94
            label(65,y,name,25)
            d.rounded_rectangle((310,y,310+685*n/512,y+35),7,fill=mint if i==1 else blue)
            label(1020,y,f"{n} / 512",26,white,True)
        label(64,590,"Eight synthetic trials per controller   •   Hardware fidelity unknown",22,gold)
    else:
        im.paste(logo,(65,208),logo)
        label(65,445,"TRIFLECT",45,blue,True)
        label(482,156,"Seeking a laboratory partner",40,white,True)
        for i,v in enumerate(["Measure motion at cryogenic temperatures","Record spin-dependent optical reflection","Compare both on the same sample"]):
            label(482,280+86*i,"•  "+v,26,mint if i==2 else white)
        label(482,555,"Independent review and fabrication approval pending",22,gray)
    label(65,662,"DESIGN STUDY    /    SIMULATED RESULTS    /    NO DEVICE MEASUREMENTS",17,gold,True)
    d.rectangle((0,715,1280*t/60,719),fill=mint)
    return im

if __name__=="__main__":
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","20","-i","-","-c:v","libx264","-crf","24","-pix_fmt","yuv420p","/tmp/cut.mp4"],stdin=subprocess.PIPE)
    for i in range(1200):
        p.stdin.write(shot(i/20).tobytes())
    p.stdin.close()
    if p.wait(): raise RuntimeError("Encoding failed")

#!/usr/bin/env python3
"""Paint 6 worlds x 2 layers (far opaque sky+silhouette, mid transparent decor), 1920x720.
Supersampled 2x then downscaled. Deterministic seeds. Original artwork."""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BG = os.path.join(ROOT, "assets", "bg"); os.makedirs(BG, exist_ok=True)
W, H, SS = 1920, 720, 2
w, h = W*SS, H*SS

def hexc(s, a=255):
    s = s.lstrip('#'); return tuple(int(s[i:i+2],16) for i in (0,2,4)) + (a,)
def lerp(c1, c2, t): return tuple(int(c1[i]+(c2[i]-c1[i])*t) for i in range(3)) + (255,)
def gradient(top, mid, bot):
    img = Image.new("RGBA", (w,h))
    d = ImageDraw.Draw(img)
    ct, cm, cb = hexc(top), hexc(mid), hexc(bot)
    for y in range(h):
        t = y/h
        c = lerp(ct, cm, t*2) if t < 0.5 else lerp(cm, cb, (t-0.5)*2)
        d.line([(0,y),(w,y)], fill=c)
    return img
def glow(img, cx, cy, r, color, alpha=160):
    layer = Image.new("RGBA", (w,h), (0,0,0,0))
    d = ImageDraw.Draw(layer)
    d.ellipse([cx-r,cy-r,cx+r,cy+r], fill=hexc(color, alpha))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(r*0.55)))
def clouds(d, rng, color, alpha, n=9, ymax=0.42):
    for _ in range(n):
        cx, cy = rng.uniform(0,w), rng.uniform(h*0.05, h*ymax)
        s = rng.uniform(90,260)
        for dx,dy,r in [(-0.9,0.15,0.55),(-0.35,-0.1,0.8),(0.25,-0.18,1.0),(0.85,0.12,0.6)]:
            d.ellipse([cx+(dx-r)*s, cy+(dy-r*0.42)*s, cx+(dx+r)*s, cy+(dy+r*0.42)*s], fill=hexc(color,alpha))
def ridge(d, rng, base_y, amp, color, alpha=255, peaks=9, snow=None):
    pts = [(0,h)]
    xs = [i*w/(peaks) for i in range(peaks+1)]
    tops = []
    for i,x in enumerate(xs):
        y = base_y - (amp*(0.45+0.55*abs(math.sin(i*2.3+rng.uniform(0,1)))) if 0<i<peaks else amp*0.35)
        pts.append((x,y)); tops.append((x,y))
    pts.append((w,h))
    d.polygon(pts, fill=hexc(color,alpha))
    if snow:
        for x,y in tops[1:-1]:
            s = amp*0.1
            d.polygon([(x-s,y+s*1.15),(x,y),(x+s,y+s*1.15),(x+s*0.4,y+s*0.8),(x,y+s*1.05),(x-s*0.4,y+s*0.8)], fill=hexc(snow,alpha))
def stars(d, rng, n=140, ymax=0.6):
    for _ in range(n):
        x,y = rng.uniform(0,w), rng.uniform(0,h*ymax); r = rng.uniform(1.5,4)
        d.ellipse([x-r,y-r,x+r,y+r], fill=(255,255,255,rng.randint(90,230)))
def finish(img, name):
    if name.endswith('_far.png'):
        base = Image.new('RGBA', img.size, (135,206,235,255)); base.alpha_composite(img); img = base
    img = img.resize((W,H), Image.LANCZOS)
    img.save(os.path.join(BG,name)); print(name, img.size)

# ---------- mid-layer prop painters (draw on transparent, bottom-aligned) ----------
def ground_band(d, rng, color, top=0.86, alpha=255):
    pts=[(0,h)]
    for i in range(13):
        x=i*w/12; y=h*top+math.sin(i*1.7)*h*0.018+rng.uniform(-6,6)
        pts.append((x,y))
    pts.append((w,h)); d.polygon(pts, fill=hexc(color,alpha))
    return h*top
def tree(d,x,base,s,leaf,trunk="#5d3a1a",snow=False):
    d.polygon([(x-0.05*s,base),(x+0.05*s,base),(x+0.03*s,base-0.55*s),(x-0.03*s,base-0.55*s)],fill=hexc(trunk))
    for dx,dy,r in [(-0.32,-0.72,0.34),(0.3,-0.78,0.36),(0,-1.05,0.46),(-0.12,-0.62,0.36),(0.16,-0.6,0.32)]:
        d.ellipse([x+(dx-r)*s,base+(dy-r)*s,x+(dx+r)*s,base+(dy+r)*s],fill=hexc(leaf))
    d.ellipse([x-0.34*s,base-1.3*s,x-0.02*s,base-1.02*s],fill=hexc("#ffffff" if snow else "#57b06e"))
def pine(d,x,base,s,color,snow=True):
    d.rectangle([x-0.04*s,base-0.25*s,x+0.04*s,base],fill=hexc("#4a2f18"))
    for i in range(3):
        ww=s*(0.52-0.13*i); yy=base-s*(0.2+0.34*i)
        d.polygon([(x-ww,yy),(x+ww,yy),(x,yy-s*0.52)],fill=hexc(color))
        if snow: d.polygon([(x-ww*0.45,yy-s*0.3),(x+ww*0.45,yy-s*0.3),(x,yy-s*0.52)],fill=hexc("#ffffff",190))
def palm(d,x,base,s,leaf="#1e9e6a"):
    pts=[(x+math.sin(t*1.2)*0.22*s, base-t*0.95*s) for t in [i/12 for i in range(13)]]
    d.line(pts,fill=hexc("#8a5a33"),width=int(0.07*s))
    tx,ty=pts[-1]
    for a in [-2.7,-2.0,-1.25,-0.45,0.35]:
        ex,ey=tx+math.cos(a)*0.72*s,ty+math.sin(a)*0.42*s+0.22*s
        mx,my=tx+math.cos(a)*0.42*s,ty+math.sin(a)*0.42*s-0.18*s
        d.line([(tx,ty),(mx,my),(ex,ey)],fill=hexc(leaf),width=int(0.1*s))
        d.ellipse([ex-0.16*s,ey-0.06*s,ex+0.16*s,ey+0.08*s],fill=hexc(leaf))
    for dx in (-0.09,0.09): d.ellipse([tx+dx*s-0.07*s,ty+0.02*s,tx+dx*s+0.07*s,ty+0.16*s],fill=hexc("#6f4525"))
def cactus(d,x,base,s,color="#2e8b57"):
    d.rounded_rectangle([x-0.13*s,base-s,x+0.13*s,base],radius=0.13*s,fill=hexc(color))
    for side,hh in [(-1,0.62),(1,0.45)]:
        ax=x+side*0.3*s
        d.line([(x+side*0.1*s,base-hh*s),(ax,base-hh*s),(ax,base-(hh+0.34)*s)],fill=hexc(color),width=int(0.17*s))
        d.ellipse([ax-0.085*s,base-(hh+0.43)*s,ax+0.085*s,base-(hh+0.25)*s],fill=hexc(color))
    d.ellipse([x-0.07*s,base-1.1*s,x+0.07*s,base-0.96*s],fill=hexc("#ff8fab"))
def column(d,x,base,s,color="#d9c39a",broken=False):
    hh=s*(0.55 if broken else 1.0)
    d.rectangle([x-0.16*s,base-hh,x+0.16*s,base],fill=hexc(color))
    for dx in (-0.09,0,0.09): d.line([(x+dx*s,base-hh+8),(x+dx*s,base-8)],fill=hexc("#b89a6e"),width=5)
    d.rectangle([x-0.22*s,base-hh-0.09*s,x+0.22*s,base-hh],fill=hexc(color))
    d.rectangle([x-0.22*s,base-0.09*s,x+0.22*s,base],fill=hexc(color))
def ice_pillar(d,x,base,s):
    d.polygon([(x-0.24*s,base),(x-0.1*s,base-0.8*s),(x,base-s),(x+0.14*s,base-0.7*s),(x+0.26*s,base)],fill=hexc("#9fdcf5",235))
    d.polygon([(x-0.05*s,base),(x,base-s),(x+0.14*s,base-0.7*s),(x+0.1*s,base)],fill=hexc("#e6f8ff",220))
def rock(d,x,base,s,color="#4a3b3b",lava=False,rng=None,shade="#2e2226"):
    pts=[(x-0.5*s,base),(x-0.36*s,base-0.42*s),(x-0.05*s,base-0.62*s),(x+0.34*s,base-0.45*s),(x+0.52*s,base)]
    d.polygon(pts,fill=hexc(color))
    d.polygon([(x-0.05*s,base-0.62*s),(x+0.34*s,base-0.45*s),(x+0.2*s,base),(x-0.08*s,base)],fill=hexc(shade))
    if lava:
        d.line([(x-0.2*s,base-0.4*s),(x-0.02*s,base-0.22*s),(x+0.14*s,base-0.3*s)],fill=hexc("#ff7b00"),width=int(0.035*s))
def tower(d,x,base,s,wall="#8d99ae",roof="#a4133c",lit=True):
    d.rectangle([x-0.3*s,base-s,x+0.3*s,base],fill=hexc(wall))
    for dx in (-0.3,-0.1,0.1):
        d.rectangle([x+dx*s,base-1.12*s,x+(dx+0.14)*s,base-s],fill=hexc(wall))
    d.polygon([(x-0.42*s,base-1.1*s),(x+0.42*s,base-1.1*s),(x,base-1.62*s)],fill=hexc(roof))
    d.line([(x,base-1.62*s),(x,base-1.85*s)],fill=hexc("#333333"),width=6)
    d.polygon([(x,base-1.85*s),(x+0.34*s,base-1.76*s),(x,base-1.67*s)],fill=hexc("#f7b731"))
    if lit: d.rounded_rectangle([x-0.09*s,base-0.72*s,x+0.09*s,base-0.42*s],radius=0.09*s,fill=hexc("#ffd166"))
    d.rounded_rectangle([x-0.13*s,base-0.34*s,x+0.13*s,base],radius=0.13*s,fill=hexc("#3d2b1f"))
def bush(d,x,base,s,color):
    for dx,dy,r in [(-0.35,-0.2,0.3),(0,-0.34,0.38),(0.35,-0.2,0.3)]:
        d.ellipse([x+(dx-r)*s,base+(dy-r)*s,x+(dx+r)*s,base+(dy+r)*s],fill=hexc(color))
def flowers(d,rng,n,cols,ytop=0.9):
    for _ in range(n):
        x,y=rng.uniform(0,w),rng.uniform(h*ytop,h*0.995); r=rng.uniform(6,13)
        d.ellipse([x-r,y-r,x+r,y+r],fill=hexc(rng.choice(cols)))
        d.ellipse([x-r*0.35,y-r*0.35,x+r*0.35,y+r*0.35],fill=hexc("#fff3b0"))

WORLDS = {}
# ---------------- grass ----------------
def grass_far(rng):
    img=gradient("#3a9bdc","#8fd8f2","#dff6d8"); glow(img,w*0.8,h*0.2,190,"#fff3b0",170)
    d=ImageDraw.Draw(img); d.ellipse([w*0.8-95,h*0.2-95,w*0.8+95,h*0.2+95],fill=hexc("#fff7cc"))
    clouds(d,rng,"#ffffff",215,8)
    ridge(d,rng,h*0.78,h*0.34,"#6db784",200,9)
    ridge(d,rng,h*0.92,h*0.3,"#3e9e5f",255,7)
    return img
def grass_mid(rng):
    img=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(img)
    base=ground_band(d,rng,"#2f8f4e",0.88)
    for x,s in [(0.06,340),(0.2,250),(0.86,370),(0.97,270)]:
        tree(d,w*x,h*0.94,s*SS/2*1.6,"#2e8b47")
    for x in (0.33,0.55,0.7): bush(d,w*x,h*0.96,150,"#37a35a")
    for x in (0.42,0.63): pine(d,w*x,h*0.95,300,"#1f7a43",snow=False)
    flowers(d,rng,90,["#ff8fab","#ffe74c","#ffffff","#c77dff"])
    return img
# ---------------- ice ----------------
def ice_far(rng):
    img=gradient("#2b5ea7","#7fc4ea","#eaf9ff"); glow(img,w*0.16,h*0.18,170,"#ffffff",150)
    d=ImageDraw.Draw(img); d.ellipse([w*0.16-80,h*0.18-80,w*0.16+80,h*0.18+80],fill=hexc("#ffffff"))
    clouds(d,rng,"#ffffff",170,7)
    ridge(d,rng,h*0.8,h*0.44,"#7fb6d9",220,8,snow="#ffffff")
    ridge(d,rng,h*0.95,h*0.32,"#cfeefb",255,7,snow="#ffffff")
    stars(d,rng,60,0.4)
    return img
def ice_mid(rng):
    img=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(img)
    ground_band(d,rng,"#eaf9ff",0.88)
    ground_band(d,rng,"#bfe6f7",0.94)
    for x,s in [(0.05,430),(0.16,300),(0.88,460),(0.97,320)]: ice_pillar(d,w*x,h*0.96,s)
    for x,s in [(0.3,340),(0.68,380),(0.5,270)]: pine(d,w*x,h*0.96,s,"#1d6f77")
    for x in (0.4,0.6,0.78): bush(d,w*x,h*0.97,130,"#dff6ff")
    for _ in range(70):
        x,y=rng.uniform(0,w),rng.uniform(h*0.55,h*0.98); r=rng.uniform(3,8)
        d.ellipse([x-r,y-r,x+r,y+r],fill=(255,255,255,200))
    return img
# ---------------- desert ----------------
def desert_far(rng):
    img=gradient("#e8875a","#f7c873","#fdeec9"); glow(img,w*0.5,h*0.34,260,"#ffdf8e",180)
    d=ImageDraw.Draw(img); d.ellipse([w*0.5-120,h*0.34-120,w*0.5+120,h*0.34+120],fill=hexc("#fff3b0"))
    clouds(d,rng,"#fff1d6",150,6,0.3)
    # pyramids / mesas
    for cx,ww,hh,col in [(0.16,0.3,0.42,"#d9a05b"),(0.82,0.36,0.5,"#cf9450"),(0.62,0.2,0.3,"#e2b06e")]:
        d.polygon([(w*(cx-ww/2),h*0.92),(w*cx,h*(0.92-hh)),(w*(cx+ww/2),h*0.92)],fill=hexc(col))
        d.polygon([(w*cx,h*(0.92-hh)),(w*(cx+ww/2),h*0.92),(w*cx,h*0.92)],fill=hexc("#b57f3e"))
    ridge(d,rng,h*0.98,h*0.2,"#e8bc7d",255,6)
    return img
def desert_mid(rng):
    img=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(img)
    ground_band(d,rng,"#e0aa63",0.89); ground_band(d,rng,"#c98f4e",0.95)
    for x,s in [(0.07,380),(0.9,420)]: cactus(d,w*x,h*0.96,s)
    cactus(d,w*0.24,h*0.97,250,"#37a35a")
    for x,s,b in [(0.42,430,False),(0.52,430,True),(0.62,430,False)]: column(d,w*x,h*0.96,s,broken=b)
    d.rectangle([w*0.42-120,h*0.96-500,w*0.62+120,h*0.96-455],fill=hexc("#d9c39a"))
    for x in (0.33,0.74): rock(d,w*x,h*0.97,240,"#b08968",shade="#8a6a4a")
    palm(d,w*0.8,h*0.97,330,"#3e9e4f")
    return img
# ---------------- volcano ----------------
def volcano_far(rng):
    img=gradient("#2b1a2e","#6e2b3a","#c75b39"); glow(img,w*0.5,h*0.62,300,"#ff7b00",150)
    d=ImageDraw.Draw(img); stars(d,rng,120,0.5)
    d.ellipse([w*0.84-70,h*0.16-70,w*0.84+70,h*0.16+70],fill=hexc("#f4e3c1"))
    d.ellipse([w*0.84-105,h*0.16-85,w*0.84+35,h*0.16+55],fill=hexc("#3a2233"))
    # main volcano
    d.polygon([(w*0.28,h*0.95),(w*0.44,h*0.3),(w*0.56,h*0.3),(w*0.74,h*0.95)],fill=hexc("#4a2f35"))
    d.polygon([(w*0.5,h*0.3),(w*0.56,h*0.3),(w*0.74,h*0.95),(w*0.52,h*0.95)],fill=hexc("#382228"))
    d.ellipse([w*0.46,h*0.29,w*0.54,h*0.33],fill=hexc("#ff6b00"))
    d.ellipse([w*0.465,h*0.295,w*0.535,h*0.325],fill=hexc("#ffcf3f"))
    for x0 in (0.47,0.52):
        d.line([(w*x0,h*0.34),(w*(x0-0.02),h*0.55),(w*(x0+0.03),h*0.8),(w*(x0+0.01),h*0.95)],fill=hexc("#ff7b00"),width=10)
    clouds(d,rng,"#4a2f3a",190,7,0.28)
    ridge(d,rng,h*0.97,h*0.26,"#33202a",255,8)
    for _ in range(60):  # embers
        x,y=rng.uniform(0,w),rng.uniform(h*0.25,h*0.9); r=rng.uniform(2,6)
        d.ellipse([x-r,y-r,x+r,y+r],fill=hexc("#ffb703",rng.randint(120,240)))
    return img
def volcano_mid(rng):
    img=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(img)
    ground_band(d,rng,"#33272a",0.89)
    # lava river strip
    pts=[(0,h)]
    for i in range(13): pts.append((i*w/12,h*0.965+math.sin(i*2.2)*10))
    pts.append((w,h)); d.polygon(pts,fill=hexc("#ff6b00"))
    pts=[(0,h)]
    for i in range(13): pts.append((i*w/12,h*0.982+math.sin(i*2.2+0.6)*7))
    pts.append((w,h)); d.polygon(pts,fill=hexc("#ffcf3f"))
    for x,s in [(0.06,430),(0.2,280),(0.88,460),(0.74,300),(0.45,240)]:
        rock(d,w*x,h*0.95,s,"#3d2b30",lava=True)
    for x in (0.33,0.6):  # dead trees
        bx,by=w*x,h*0.95
        d.line([(bx,by),(bx+10,by-260)],fill=hexc("#1f1518"),width=20)
        for dx,dy in [(-110,-360),(90,-390),(-60,-300),(130,-320)]:
            d.line([(bx+10,by-250),(bx+dx,by+dy)],fill=hexc("#1f1518"),width=11)
    return img
# ---------------- island ----------------
def island_far(rng):
    img=gradient("#2a9dD8".lower(),"#8fe3f0","#e8fbff"); glow(img,w*0.78,h*0.2,190,"#fff3b0",170)
    d=ImageDraw.Draw(img); d.ellipse([w*0.78-95,h*0.2-95,w*0.78+95,h*0.2+95],fill=hexc("#fff7cc"))
    clouds(d,rng,"#ffffff",220,9)
    # sea band + distant islands
    d.rectangle([0,h*0.72,w,h],fill=hexc("#1b8fb8"))
    for i in range(40):
        y=rng.uniform(h*0.75,h*0.97); x=rng.uniform(0,w); ln=rng.uniform(40,150)
        d.line([(x,y),(x+ln,y)],fill=hexc("#bfefff"),width=5)
    for cx,ww in [(0.15,0.26),(0.85,0.3)]:
        d.polygon([(w*(cx-ww/2),h*0.76),(w*cx,h*0.58),(w*(cx+ww/2),h*0.76)],fill=hexc("#2e8b6e"))
        d.ellipse([w*(cx-ww/2),h*0.72,w*(cx+ww/2),h*0.8],fill=hexc("#f7e3ac"))
    # sailboat
    bx,by=w*0.52,h*0.8
    d.polygon([(bx-90,by),(bx+90,by),(bx+55,by+42),(bx-55,by+42)],fill=hexc("#8a5a33"))
    d.line([(bx,by),(bx,by-190)],fill=hexc("#5d3a1a"),width=8)
    d.polygon([(bx+8,by-185),(bx+8,by-15),(bx+105,by-15)],fill=hexc("#ffffff"))
    d.polygon([(bx-8,by-160),(bx-8,by-15),(bx-80,by-15)],fill=hexc("#ff8fab"))
    return img
def island_mid(rng):
    img=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(img)
    ground_band(d,rng,"#f2d492",0.9); ground_band(d,rng,"#e5c078",0.955)
    for x,s in [(0.07,460),(0.18,340),(0.9,480),(0.79,330)]: palm(d,w*x,h*0.97,s)
    for x in (0.34,0.64): rock(d,w*x,h*0.97,230,"#9aa5b1",shade="#6b7a90")
    for x in (0.45,0.55): bush(d,w*x,h*0.97,140,"#2e9e6a")
    flowers(d,rng,40,["#ff8fab","#ff5964","#ffffff"],0.93)
    # starfish + shells
    for x in (0.28,0.7):
        cx,cy=w*x,h*0.965
        pts=[]
        for i in range(10):
            r=34 if i%2==0 else 15; a=-math.pi/2+i*math.pi/5
            pts.append((cx+r*math.cos(a),cy+r*math.sin(a)*0.7))
        d.polygon(pts,fill=hexc("#ff9f1c"))
    return img
# ---------------- castle ----------------
def castle_far(rng):
    img=gradient("#3b4a7a","#8fa8d8","#f2d8c9"); glow(img,w*0.14,h*0.2,180,"#ffe9c9",150)
    d=ImageDraw.Draw(img); stars(d,rng,90,0.45)
    d.ellipse([w*0.14-78,h*0.2-78,w*0.14+78,h*0.2+78],fill=hexc("#fdf6e3"))
    clouds(d,rng,"#e8eefc",170,7,0.35)
    ridge(d,rng,h*0.82,h*0.36,"#5b6b9e",215,8)
    # far castle silhouette centre
    cx=w*0.5
    d.rectangle([cx-330,h*0.52,cx+330,h*0.95],fill=hexc("#46538a"))
    for dx,hh in [(-330,0.34),(-110,0.48),(110,0.4),(330,0.3)]:
        x=cx+dx
        d.rectangle([x-70,h*(0.95-hh),x+70,h*0.95],fill=hexc("#3d4a7d"))
        d.polygon([(x-92,h*(0.95-hh)),(x+92,h*(0.95-hh)),(x,h*(0.82-hh))],fill=hexc("#7a2e4d"))
        d.rounded_rectangle([x-20,h*(1.02-hh),x+20,h*(1.1-hh)],radius=20,fill=hexc("#ffd166"))
    for i in range(9):
        x=cx-280+i*70
        d.rounded_rectangle([x-14,h*0.66,x+14,h*0.74],radius=14,fill=hexc("#ffd166"))
    ridge(d,rng,h*0.99,h*0.18,"#33406e",255,7)
    return img
def castle_mid(rng):
    img=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(img)
    ground_band(d,rng,"#4a5a4a",0.9); ground_band(d,rng,"#3a4a3e",0.955)
    tower(d,w*0.08,h*0.97,430); tower(d,w*0.92,h*0.97,460)
    tower(d,w*0.24,h*0.97,300,wall="#7d8aa0",roof="#5b3a8a")
    tower(d,w*0.76,h*0.97,300,wall="#7d8aa0",roof="#5b3a8a")
    # wall segments with battlements + torches
    for x0,x1 in [(0.3,0.46),(0.54,0.7)]:
        d.rectangle([w*x0,h*0.8,w*x1,h*0.97],fill=hexc("#6b7a90"))
        for i in range(6):
            x=w*x0+i*(w*(x1-x0)/6)
            d.rectangle([x,h*0.765,x+34,h*0.8],fill=hexc("#6b7a90"))
        for fx in (x0+0.03,x1-0.03):
            tx=w*fx
            d.line([(tx,h*0.88),(tx,h*0.82)],fill=hexc("#5d3a1a"),width=9)
            d.ellipse([tx-17,h*0.775,tx+17,h*0.83],fill=hexc("#ff9f1c"))
            d.ellipse([tx-8,h*0.79,tx+8,h*0.825],fill=hexc("#ffe74c"))
    for x in (0.4,0.6): pine(d,w*x,h*0.97,280,"#234d33",snow=False)
    flowers(d,rng,35,["#c77dff","#ffffff"],0.94)
    return img

WORLDS = {
 'grass':(grass_far,grass_mid),'ice':(ice_far,ice_mid),'desert':(desert_far,desert_mid),
 'volcano':(volcano_far,volcano_mid),'island':(island_far,island_mid),'castle':(castle_far,castle_mid),
}
if __name__ == "__main__":
    for i,(name,(far,mid)) in enumerate(WORLDS.items()):
        finish(far(random.Random(100+i)), f"world_{name}_far.png")
        finish(mid(random.Random(200+i)), f"world_{name}_mid.png")
    print("BG_DONE")

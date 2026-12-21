#!/usr/bin/env python3
"""Original procedural sprite generation with PIL. No copyrighted assets."""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
SPR = os.path.join(ROOT, "assets", "sprites")
BG = os.path.join(ROOT, "assets", "bg")
os.makedirs(SPR, exist_ok=True); os.makedirs(BG, exist_ok=True)
random.seed(42)

def save(img, name, folder=SPR):
    img.save(os.path.join(folder, name)); print(name, img.size)

def ellipse(d, box, fill, outline=None, w=3):
    d.ellipse(box, fill=fill, outline=outline, width=w)

def bird(name, body, belly, crest, beak=(255,170,30), shape="round", cheek=(255,120,120)):
    S=256; img=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(img)
    cx,cy=128,140
    if shape=="triangle":  # yellow
        d.polygon([(cx,28),(218,205),(38,205)], fill=body, outline=(60,40,20), width=5)
        d.polygon([(cx,120),(185,205),(71,205)], fill=belly)
    elif shape=="big":  # black
        ellipse(d,[28,48,228,238],body,(40,40,50),5)
        ellipse(d,[78,150,178,232],belly)
    else:
        ellipse(d,[30,52,226,240],body,(70,45,25),5)
        ellipse(d,[72,148,184,236],belly)
    # tail
    d.polygon([(34,150),(2,128),(8,168),(2,196),(40,182)], fill=(45,45,55))
    # crest
    for i,ang in enumerate([-0.5,-0.15,0.2]):
        x=cx+math.sin(ang)*36; y=58-math.cos(ang)*8
        d.line([(cx,66),(x,y-34)], fill=crest, width=13)
        ellipse(d,[x-11,y-48,x+11,y-26],crest)
    # angry brows
    d.line([(78,104),(118,120)], fill=(35,25,20), width=11)
    d.line([(178,104),(138,120)], fill=(35,25,20), width=11)
    # eyes
    for ex in (102,154):
        ellipse(d,[ex-19,112,ex+19,152],(255,255,255),(60,45,35),3)
        ellipse(d,[ex-6,126,ex+8,144],(25,20,20))
        ellipse(d,[ex+1,128,ex+7,135],(255,255,255))
    # beak
    d.polygon([(108,148),(150,148),(129,178)], fill=beak, outline=(150,90,10), width=3)
    d.line([(110,150),(148,150)], fill=(150,90,10), width=3)
    # cheeks
    for ex in (66,190):
        ellipse(d,[ex-15,152,ex+15,176],cheek+(170,))
    # wing
    d.arc([52,140,128,220], start=300, end=110, fill=(0,0,0,90), width=7)
    save(img, name)

bird("bird_red.png",(228,48,42),(250,225,190),(190,30,30))
bird("bird_blue.png",(60,150,235),(215,240,255),(30,90,200))
bird("bird_yellow.png",(250,200,40),(255,240,200),(240,130,20),shape="triangle")
bird("bird_black.png",(52,52,62),(200,200,210),(250,210,60),shape="big")
bird("bird_green.png",(70,190,90),(225,250,215),(30,140,60),beak=(255,190,60))
bird("bird_white.png",(245,245,248),(255,235,225),(250,160,180))
bird("bird_pink.png",(250,150,200),(255,230,242),(230,90,160))

def pig(name, size=256, helmet=False, crown=False, moustache=False):
    S=256; img=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(img)
    g=(110,205,80); gd=(70,160,55)
    ellipse(d,[26,40,230,242],g,(45,110,40),5)
    # ears
    for ex in (62,194):
        ellipse(d,[ex-22,26,ex+22,66],g,(45,110,40),4)
        ellipse(d,[ex-11,36,ex+11,58],(160,230,140))
    # eyes (worried)
    for ex in (88,168):
        ellipse(d,[ex-21,92,ex+21,136],(255,255,255),(60,90,50),3)
        ellipse(d,[ex-7,108,ex+7,126],(25,30,25))
    d.line([(66,86),(104,98)],fill=(45,90,40),width=8)
    d.line([(190,86),(152,98)],fill=(45,90,40),width=8)
    # snout
    ellipse(d,[88,128,168,192],(150,225,115),(60,140,55),4)
    for ex in (112,144):
        ellipse(d,[ex-9,146,ex+9,174],(70,150,60))
    # mouth
    d.arc([98,182,158,222],start=15,end=165,fill=(60,120,50),width=6)
    if moustache:
        d.arc([58,158,128,202],start=0,end=160,fill=(90,60,40),width=13)
        d.arc([128,158,198,202],start=20,end=180,fill=(90,60,40),width=13)
    if helmet:
        d.pieslice([22,18,234,170],start=180,end=360,fill=(170,180,195),outline=(100,110,130),width=5)
        d.rectangle([22,92,234,112],fill=(140,150,170),outline=(100,110,130),width=4)
        for x in range(48,220,34):
            ellipse(d,[x-6,96,x+6,108],(220,228,240))
    if crown:
        d.polygon([(66,64),(66,14),(98,44),(128,6),(158,44),(190,14),(190,64)],fill=(255,205,50),outline=(180,130,10),width=5)
        for x,c in [(92,(235,60,80)),(128,(60,160,255)),(164,(80,220,120))]:
            ellipse(d,[x-10,36,x+10,56],c)
    save(img,name)

pig("pig_small.png")
pig("pig_medium.png",moustache=True)
pig("pig_helmet.png",helmet=True)
pig("pig_king.png",crown=True,moustache=True)

def material(name, base, dark, light, style):
    S=256; img=Image.new("RGBA",(S,S),base+(255,)); d=ImageDraw.Draw(img)
    if style=="wood":
        for y in range(0,S,42):
            d.line([(0,y),(S,y)],fill=dark,width=5)
            for _ in range(7):
                yy=y+random.randint(6,36); x=random.randint(0,180)
                d.arc([x,yy,x+random.randint(40,90),yy+12],0,180,fill=dark,width=2)
        for x,y in [(24,24),(232,24),(24,232),(232,232)]:
            ellipse(d,[x-7,y-7,x+7,y+7],(90,90,100))
    elif style=="glass":
        d.polygon([(0,256),(110,0),(190,0),(60,256)],fill=light+(120,))
        d.polygon([(150,256),(235,60),(256,60),(200,256)],fill=light+(90,))
        d.line([(0,0),(256,256)],fill=dark,width=3)
    elif style=="stone":
        for _ in range(46):
            x,y=random.randint(0,240),random.randint(0,240); r=random.randint(8,30)
            ellipse(d,[x,y,x+r,y+r*2//3],light)
        d.line([(0,128),(256,128)],fill=dark,width=6)
        d.line([(128,0),(128,128)],fill=dark,width=6)
        d.line([(64,128),(64,256)],fill=dark,width=6)
        d.line([(192,128),(192,256)],fill=dark,width=6)
    elif style=="ice":
        for _ in range(26):
            x,y=random.randint(0,256),random.randint(0,256)
            d.line([(x,y),(x+random.randint(-60,60),y+random.randint(20,80))],fill=light,width=3)
        d.polygon([(0,256),(90,0),(150,0),(50,256)],fill=(255,255,255,90))
    elif style=="metal":
        for x in range(0,S,64):
            d.line([(x,0),(x,S)],fill=dark,width=5)
        for x in range(32,S,64):
            for y in range(32,S,64):
                ellipse(d,[x-8,y-8,x+8,y+8],light,(70,80,95),2)
        d.polygon([(0,256),(80,0),(130,0),(40,256)],fill=(255,255,255,60))
    d.rectangle([3,3,S-4,S-4],outline=dark,width=7)
    save(img,name)

material("mat_wood.png",(176,116,62),(120,72,34),(205,150,92),"wood")
material("mat_glass.png",(168,226,242),(96,170,205),(235,252,255),"glass")
material("mat_stone.png",(150,152,160),(96,98,108),(185,188,196),"stone")
material("mat_ice.png",(190,232,250),(120,190,230),(245,253,255),"ice")
material("mat_metal.png",(150,162,180),(92,104,124),(205,216,232),"metal")

def simple(name, draw_fn, S=256):
    img=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(img); draw_fn(d,S); save(img,name)

def tnt(d,S):
    d.rounded_rectangle([28,28,228,228],18,fill=(205,45,40),outline=(120,20,18),width=6)
    d.rectangle([28,96,228,160],fill=(245,240,230))
    # letters TNT as blocks
    for i,x in enumerate([52,104,156]):
        d.rectangle([x,108,x+44,118],fill=(180,35,30))
        d.rectangle([x+17,108,x+27,150],fill=(180,35,30)) if i!=1 else None
        if i==1:
            d.line([(x,148),(x+44,108)],fill=(180,35,30),width=11)
            d.rectangle([x,108,x+10,148],fill=(180,35,30)); d.rectangle([x+34,108,x+44,148],fill=(180,35,30))
    d.line([(128,28),(150,4)],fill=(90,60,30),width=7)
    for ang in range(0,360,45):
        x=156+math.cos(math.radians(ang))*20; y=10+math.sin(math.radians(ang))*12
        d.line([(156,10),(x,y)],fill=(255,190,40),width=5)
simple("tnt.png",tnt)

def egg(d,S):
    d.ellipse([58,18,198,238],fill=(255,246,220),outline=(190,160,110),width=5)
    for x,y,r in [(100,90,14),(150,140,18),(110,180,11),(160,70,9)]:
        ellipse(d,[x-r,y-r,x+r,y+r],(250,215,150))
simple("egg.png",egg)

def golden_egg(d,S):
    d.ellipse([58,18,198,238],fill=(255,205,60),outline=(190,140,20),width=6)
    d.ellipse([86,44,128,110],fill=(255,240,170))
    d.polygon([(128,96),(138,124),(168,124),(144,142),(153,170),(128,152),(103,170),(112,142),(88,124),(118,124)],fill=(255,250,220),outline=(200,150,30),width=3)
simple("golden_egg.png",golden_egg)

def spring(d,S):
    d.rounded_rectangle([18,196,238,238],12,fill=(230,60,70),outline=(140,25,35),width=5)
    for x in range(38,230,38):
        d.polygon([(x,232),(x+18,204),(x+36,232)],fill=(255,220,90))
    pts=[]
    for i in range(41):
        t=i/40; pts.append((128+math.sin(t*math.pi*6)*62, 196-t*120))
    d.line(pts,fill=(120,130,150),width=13)
    d.rounded_rectangle([28,44,228,82],14,fill=(255,190,50),outline=(170,110,15),width=5)
simple("spring.png",spring)

def portal(d,S):
    for r,c,w in [(112,(90,60,220),20),(88,(150,110,255),16),(62,(90,220,255),13),(38,(230,250,255),10)]:
        d.ellipse([128-r,128-r,128+r,128+r],outline=c+(235,),width=w)
    for ang in range(0,360,30):
        x=128+math.cos(math.radians(ang))*104; y=128+math.sin(math.radians(ang))*104
        ellipse(d,[x-8,y-8,x+8,y+8],(190,240,255))
simple("portal.png",portal)

def fan(d,S):
    ellipse(d,[18,18,238,238],(200,215,230),(100,120,145),8)
    for i in range(3):
        a=math.radians(i*120)
        x=128+math.cos(a)*78; y=128+math.sin(a)*78
        d.ellipse([min(128,x)-34,min(128,y)-34,max(128,x)+34,max(128,y)+34],fill=(120,190,245),outline=(70,130,190),width=4)
    ellipse(d,[104,104,152,152],(90,110,135),(60,75,95),4)
simple("fan.png",fan)

def slingshot(d,S):
    # fork
    d.line([(128,250),(128,150)],fill=(110,70,38),width=34)
    d.line([(128,160),(78,52)],fill=(130,84,44),width=30)
    d.line([(128,160),(180,52)],fill=(130,84,44),width=30)
    ellipse(d,[60,34,96,70],(90,55,28)); ellipse(d,[162,34,198,70],(90,55,28))
    d.line([(128,250),(128,150)],fill=(160,105,58),width=14)
simple("slingshot.png",slingshot)

def boulder(d,S):
    ellipse(d,[24,34,232,232],(140,142,150),(88,90,100),6)
    for x,y,r in [(80,90,26),(160,80,18),(120,160,32),(185,150,20),(70,175,16)]:
        ellipse(d,[x-r,y-r*2//3,x+r,y+r*2//3],(172,175,184))
simple("boulder.png",boulder)

def star(d,S):
    pts=[]
    for i in range(10):
        r=112 if i%2==0 else 48; a=-math.pi/2+i*math.pi/5
        pts.append((128+math.cos(a)*r,128+math.sin(a)*r))
    d.polygon(pts,fill=(255,205,50),outline=(190,140,15),width=7)
simple("star.png",star)
def star_off(d,S):
    pts=[]
    for i in range(10):
        r=112 if i%2==0 else 48; a=-math.pi/2+i*math.pi/5
        pts.append((128+math.cos(a)*r,128+math.sin(a)*r))
    d.polygon(pts,fill=(120,125,140,200),outline=(85,90,105),width=7)
simple("star_off.png",star_off)

# backgrounds: 4 worlds, 1920x720, layered hills
WORLDS=[
 ("bg_grass.png",(110,200,250),(205,242,255),(120,205,110),(80,175,85),(95,190,80)),
 ("bg_ice.png",(140,190,240),(230,248,255),(210,238,250),(170,215,240),(240,250,255)),
 ("bg_desert.png",(250,190,110),(255,236,190),(240,200,130),(225,175,100),(245,215,150)),
 ("bg_castle.png",(70,70,130),(150,130,190),(90,95,120),(65,70,95),(80,85,110)),
]
for name,sky_top,sky_bot,far,mid,ground in WORLDS:
    W,H=1920,720; img=Image.new("RGB",(W,H),sky_top); d=ImageDraw.Draw(img,"RGBA")
    for y in range(H):
        t=y/H
        c=tuple(int(sky_top[i]+(sky_bot[i]-sky_top[i])*t) for i in range(3))
        d.line([(0,y),(W,y)],fill=c)
    # sun/moon
    ellipse(d,[1620,60,1760,200],(255,240,180) if "castle" not in name else (240,242,255))
    # clouds
    for _ in range(14):
        x,y=random.randint(0,W-260),random.randint(30,230); s=random.randint(50,110)
        for dx in (0,s//2,s):
            ellipse(d,[x+dx,y,x+dx+s,y+s*2//3],(255,255,255,190))
    # far hills
    pts=[(0,H)]
    for x in range(0,W+120,120):
        pts.append((x,430+int(math.sin(x/310.0)*70)+random.randint(-18,18)))
    pts.append((W,H)); d.polygon(pts,fill=far)
    # mid hills
    pts=[(0,H)]
    for x in range(0,W+120,120):
        pts.append((x,540+int(math.cos(x/260.0)*55)+random.randint(-14,14)))
    pts.append((W,H)); d.polygon(pts,fill=mid)
    # decorations per world
    if "grass" in name:
        for _ in range(26):
            x=random.randint(20,W-20); y=random.randint(560,690)
            d.line([(x,y),(x,y-26)],fill=(60,140,60),width=5)
            ellipse(d,[x-11,y-46,x+11,y-24],random.choice([(255,120,150),(255,220,90),(255,255,255)]))
    elif "ice" in name:
        for _ in range(20):
            x=random.randint(20,W-60); h=random.randint(60,170)
            d.polygon([(x,700),(x+28,700-h),(x+56,700)],fill=(225,246,255))
    elif "desert" in name:
        for _ in range(12):
            x=random.randint(30,W-30); y=random.randint(580,690)
            d.line([(x,y),(x,y-70)],fill=(70,160,90),width=15)
            d.line([(x,y-40),(x-26,y-40),(x-26,y-66)],fill=(70,160,90),width=11)
            d.line([(x,y-52),(x+26,y-52),(x+26,y-80)],fill=(70,160,90),width=11)
    else:
        for x in range(80,W,340):
            d.rectangle([x,330,x+130,700],fill=(58,62,88))
            d.polygon([(x-14,330),(x+65,240),(x+144,330)],fill=(42,45,70))
            for wy in (390,470,550):
                d.rectangle([x+46,wy,x+84,wy+52],fill=(255,214,110))
    save(img,name,BG)

# icon 512: red bird on sky
icon=Image.new("RGBA",(512,512),(0,0,0,0)); d=ImageDraw.Draw(icon)
d.rounded_rectangle([0,0,512,512],90,fill=(105,195,250))
ellipse(d,[40,360,472,540],(110,205,100))
b=Image.open(os.path.join(SPR,"bird_red.png")).resize((400,400))
icon.alpha_composite(b,(56,40))
p=Image.open(os.path.join(SPR,"pig_small.png")).resize((170,170))
icon.alpha_composite(p,(320,310))
save(icon,"icon.png",ROOT)
print("ALL ASSETS DONE")

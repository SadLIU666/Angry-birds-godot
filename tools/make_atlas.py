#!/usr/bin/env python3
"""Character atlas: 15 birds + 15 pigs grid with Chinese names."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SPR = os.path.join(ROOT, "assets", "sprites")
OUT = os.path.expanduser("~/workspace/your_files/angry-birds-godot/角色图鉴.png")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

BIRDS = [('flame','火焰鸟'),('frost','寒冰鸟'),('volt','闪电鸟'),('magnet','磁力鸟'),('drill','钻地鸟'),
         ('bubble','泡泡鸟'),('boomerang','回旋鸟'),('split','分裂鸟'),('dash','俯冲鸟'),('bomb','炸弹鸟'),
         ('boulder','巨石鸟'),('shield','护盾鸟'),('portal','传送鸟'),('tornado','龙卷鸟'),('rainbow','彩虹鸟')]
PIGS = [('normal','普通猪'),('helmet','钢盔猪'),('king','猪王'),('balloon','气球猪'),('spring','弹簧猪'),
        ('shieldpig','盾牌猪'),('icepig','冰猪'),('bombpig','炸弹猪'),('doctor','医生猪'),('builder','建筑工猪'),
        ('ghost','幽灵猪'),('giant','巨猪'),('piglet','小猪崽'),('flypig','飞行猪'),('ninja','忍者猪')]

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def font(size): return ImageFont.truetype(FONT, size)

COLS, CELL_W, CELL_H = 5, 400, 430
TITLE_H, SEC_H = 150, 90
W = COLS*CELL_W + 80
H = TITLE_H + 2*(SEC_H + 3*CELL_H) + 60
img = Image.new("RGB", (W, H), (24, 34, 56))
d = ImageDraw.Draw(img)
# subtle vertical gradient
for y in range(H):
    t = y/H
    d.line([(0,y),(W,y)], fill=(int(24+30*t), int(34+26*t), int(56+40*t)))
d.text((W//2, 72), "愤怒小鸟大作战 · 角色图鉴", font=font(64), fill=(255, 214, 90), anchor="mm")
d.text((W//2, 122), "15 只小鸟 × 15 只小猪 · Blender 程序化建模预渲染", font=font(30), fill=(200, 220, 245), anchor="mm")

def section(y0, title, items, kind, accent):
    d.rounded_rectangle([40, y0+8, W-40, y0+SEC_H-14], radius=22, fill=accent)
    d.text((W//2, y0+SEC_H//2-3), title, font=font(44), fill=(255,255,255), anchor="mm")
    for i, (cid, name) in enumerate(items):
        cx = 40 + (i % COLS)*CELL_W; cy = y0 + SEC_H + (i//COLS)*CELL_H
        d.rounded_rectangle([cx+12, cy+10, cx+CELL_W-12, cy+CELL_H-12], radius=26, fill=(245, 248, 255))
        sp = Image.open(os.path.join(SPR, f"{kind}_{cid}.png")).convert("RGBA")
        sp.thumbnail((330, 330), Image.LANCZOS)
        img.paste(sp, (cx + (CELL_W-sp.width)//2, cy + 18 + (330-sp.height)//2), sp)
        d.text((cx+CELL_W//2, cy+372), name, font=font(40), fill=(30, 40, 60), anchor="mm")
        d.text((cx+CELL_W//2, cy+406), cid, font=font(24), fill=(130, 140, 160), anchor="mm")
    return y0 + SEC_H + 3*CELL_H

y = section(TITLE_H, "小鸟军团 BIRDS", BIRDS, "bird", (214, 84, 40))
section(y+10, "小猪军团 PIGS", PIGS, "pig", (62, 140, 62))
img.save(OUT)
print("saved", OUT, img.size)

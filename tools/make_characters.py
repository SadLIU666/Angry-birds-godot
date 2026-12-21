#!/usr/bin/env python3
"""Procedural original bird/pig characters for Angry Birds Godot fan game.
Run: blender -b --python make_characters.py
Renders 512x512 transparent sprites + exports GLB per character + all_characters.blend
+ worlds.blend (simple dioramas; final bg layers are PIL-painted for polish).
All designs are original: proportions/palettes/accessories invented for this project.
"""
import bpy, math, os, sys
from mathutils import Vector, Quaternion

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SPRITES = os.path.join(ROOT, "assets", "sprites")
MODELS = os.path.join(ROOT, "assets", "models")
os.makedirs(SPRITES, exist_ok=True); os.makedirs(MODELS, exist_ok=True)

# ---------- scene reset ----------
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for item in list(coll):
            if item.users == 0:
                coll.remove(item)

clear_scene()
scene = bpy.context.scene
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except Exception:
    scene.render.engine = 'BLENDER_EEVEE'
try:
    scene.eevee.taa_render_samples = 16
    scene.eevee.use_shadows = False
    scene.eevee.use_raytracing = False
except Exception:
    pass
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
world = bpy.data.worlds.new("World") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.85, 0.92, 1.0, 1.0)
bg.inputs[1].default_value = 0.35

# ---------- materials ----------
_mats = {}
def mat(name, color, rough=0.55, metal=0.0, alpha=1.0, emission=0.0):
    key = (name, color, rough, metal, alpha, emission)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        for attr, val in (("surface_render_method", 'BLENDED'), ("blend_method", 'BLEND')):
            try: setattr(m, attr, val)
            except Exception: pass
    if emission > 0:
        for inp in ("Emission Color", "Emission"):
            if inp in bsdf.inputs:
                bsdf.inputs[inp].default_value = (*color, 1.0); break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission
    m.diffuse_color = (*color, alpha)
    _mats[key] = m
    return m

# palette helpers (linear-ish sRGB values fed directly; Standard view keeps them punchy)
def C(hexs):
    h = hexs.lstrip('#')
    def lin(v):
        v = v/255.0
        return v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4
    return tuple(lin(int(h[i:i+2], 16)) for i in (0, 2, 4))

WHITE = mat("white", C("#ffffff"), 0.35)
BLACK = mat("black", C("#1a1a22"), 0.4)
CREAM = mat("cream", C("#fff3d6"), 0.6)
GOLD  = mat("gold", C("#f7b731"), 0.3, 0.75)
SILVER= mat("silver", C("#c9d2dc"), 0.28, 0.85)
DARKMETAL = mat("darkmetal", C("#4a5568"), 0.35, 0.8)

CURRENT = []
def _finish(obj, material, name, smooth=True):
    obj.name = name
    if material and obj.data and hasattr(obj.data, "materials"):
        obj.data.materials.append(material)
    if smooth and obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True
    CURRENT.append(obj)
    return obj

def sphere(name, loc, scale, material, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(8, seg*2//3), radius=1.0, location=loc)
    o = bpy.context.active_object; o.scale = scale
    return _finish(o, material, name)

def ico(name, loc, scale, material, subdiv=2, smooth=False):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1.0, location=loc)
    o = bpy.context.active_object; o.scale = scale
    return _finish(o, material, name, smooth=smooth)

def box(name, loc, dims, material, rot=(0,0,0), bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object; o.scale = dims
    if bevel > 0:
        mod = o.modifiers.new("bev", 'BEVEL'); mod.width = bevel; mod.segments = 2
    return _finish(o, material, name, smooth=False)

def cone(name, loc, r1, depth, material, rot=(0,0,0), scale=(1,1,1), r2=0.0, verts=20):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.scale = scale
    return _finish(o, material, name)

def cyl(name, loc, r, depth, material, rot=(0,0,0), scale=(1,1,1), verts=20):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.scale = scale
    return _finish(o, material, name)

def torus(name, loc, major, minor, material, rot=(0,0,0), scale=(1,1,1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
        major_segments=36, minor_segments=12, location=loc, rotation=rot)
    o = bpy.context.active_object; o.scale = scale
    return _finish(o, material, name)

def _quat_from_z(direction):
    d = Vector(direction).normalized()
    return Vector((0,0,1)).rotation_difference(d)

def tube(name, p1, p2, r, material, verts=12):
    p1, p2 = Vector(p1), Vector(p2)
    mid = (p1+p2)/2; length = (p2-p1).length
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=length, location=mid)
    o = bpy.context.active_object
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = _quat_from_z(p2-p1)
    return _finish(o, material, name)

def spike(name, base, direction, length, r, material, flat=1.0):
    base = Vector(base); d = Vector(direction).normalized()
    bpy.ops.mesh.primitive_cone_add(vertices=18, radius1=r, radius2=0.0, depth=length, location=base + d*length/2)
    o = bpy.context.active_object
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = _quat_from_z(d)
    o.scale = (1.0, flat, 1.0)
    return _finish(o, material, name)

def prism(name, pts_xz, y_center, depth, material, loc=(0,0,0), rot_z=0.0, scale=1.0):
    """Extruded flat polygon in XZ plane (facing camera at -Y)."""
    cs, sn = math.cos(rot_z), math.sin(rot_z)
    pts = [((x*cs - z*sn)*scale + loc[0], (x*sn + z*cs)*scale + loc[2]) for x, z in pts_xz]
    n = len(pts); y0, y1 = y_center - depth/2 + loc[1], y_center + depth/2 + loc[1]
    verts = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    faces = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, n+j, n+i))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    return _finish(o, material, name, smooth=False)

def star_pts(r_out=0.16, r_in=0.07, n=5, phase=math.pi/2):
    pts = []
    for i in range(2*n):
        r = r_out if i % 2 == 0 else r_in
        a = phase + i*math.pi/n
        pts.append((r*math.cos(a), r*math.sin(a)))
    return pts

def star(name, loc, material, scale=1.0, rot_z=0.0):
    return prism(name, star_pts(), 0, 0.06, material, loc=loc, rot_z=rot_z, scale=scale)

def bolt(name, loc, material, scale=1.0, rot_z=0.0):
    pts = [(0.06,0.30),(-0.14,-0.02),(-0.02,-0.02),(-0.08,-0.32),(0.16,0.04),(0.03,0.04)]
    return prism(name, pts, 0, 0.07, material, loc=loc, rot_z=rot_z, scale=scale)

def shield_shape(name, loc, material, scale=1.0, trim=None):
    pts = [(-0.34,0.34),(0.34,0.34),(0.34,-0.05),(0.18,-0.34),(0,-0.46),(-0.18,-0.34),(-0.34,-0.05)]
    prism(name+"_back", [(x*1.14, z*1.1) for x,z in pts], 0.015, 0.07, trim or GOLD, loc=loc, scale=scale)
    return prism(name, pts, -0.02, 0.08, material, loc=loc, scale=scale)

def snowflake(name, loc, material, scale=1.0):
    for i in range(3):
        a = i*math.pi/3
        d = (math.cos(a)*0.30*scale, 0, math.sin(a)*0.30*scale)
        tube(name+f"_{i}", (loc[0]-d[0], loc[1], loc[2]-d[2]), (loc[0]+d[0], loc[1], loc[2]+d[2]), 0.035*scale, material, verts=8)
        for s in (-1, 1):
            tip = (loc[0]+s*d[0], loc[1], loc[2]+s*d[2])
            sphere(name+f"_t{i}{s}", tip, (0.055*scale,)*3, material, seg=10)
    sphere(name+"_c", loc, (0.07*scale,)*3, material, seg=10)

# ---------- shared face parts ----------
def eyes(prefix, cx, cy, cz, spread, size, brow_mat, angry=True, pupil_dx=0.03):
    for s in (-1, 1):
        ex = cx + s*spread
        sphere(f"{prefix}_eye{s}", (ex, cy, cz), (size, size*0.45, size*1.12), WHITE, seg=20)
        sphere(f"{prefix}_pupil{s}", (ex+pupil_dx, cy-size*0.42, cz+size*0.08),
               (size*0.5, size*0.32, size*0.58), BLACK, seg=14)
        sphere(f"{prefix}_glint{s}", (ex+pupil_dx-size*0.14, cy-size*0.66, cz+size*0.3),
               (size*0.13,)*3, WHITE, seg=8)
        if angry:
            # brow sloping down toward centre
            box(f"{prefix}_brow{s}", (ex, cy-size*0.25, cz+size*1.05),
                (size*1.7, size*0.35, size*0.42), brow_mat, rot=(0, 0, s*0.55), bevel=0.02)

def beak(prefix, loc, material, length=0.68, r=0.31, tilt=-0.1):
    # upper + lower beak pointing -Y (toward camera), tipped slightly right/down
    spike(prefix+"_beak_up", (loc[0]-0.04, loc[1]+0.02, loc[2]+0.08), (0.55, -1, tilt), length, r, material, flat=0.62)
    spike(prefix+"_beak_lo", (loc[0]-0.02, loc[1]+0.0, loc[2]-0.12), (0.48, -1, tilt-0.28), length*0.72, r*0.72,
          mat("beak_lo", C("#e8871e"), 0.5), flat=0.55)

def wing(prefix, side, loc, scale, material, rot_z=0.5):
    sphere(f"{prefix}_wing{side}", loc, scale, material, seg=20).rotation_euler = (0.15, side*0.25, side*rot_z)

def feet(prefix, y, z, spread, material):
    for s in (-1, 1):
        sphere(f"{prefix}_foot{s}", (s*spread, y-0.12, z), (0.2, 0.3, 0.1), material, seg=12)

# ============================================================ BIRDS
BIRDS = {
 # id: body, belly, wing, beak, brow, scale(x,y,z)
 'flame':    ("#e8490f", "#ffd9a0", "#c22e06", "#f7b731", "#7a1a00", (0.95,0.88,1.02)),
 'frost':    ("#5fb8e6", "#eaf7ff", "#2e7fc2", "#f28c28", "#144a73", (0.95,0.88,1.0)),
 'volt':     ("#f5c518", "#fff6c9", "#23232e", "#f28c28", "#23232e", (0.92,0.86,1.0)),
 'magnet':   ("#8d99ae", "#e8edf2", "#5b6779", "#f28c28", "#333d4d", (0.98,0.9,0.98)),
 'drill':    ("#9c6642", "#eed9b7", "#6f4525", "#f2a541", "#4a2c14", (0.95,0.88,1.0)),
 'bubble':   ("#f78fb8", "#ffe3ef", "#e55d96", "#f28c28", "#7a1040", (0.95,0.9,0.95)),
 'boomerang':("#43aa4e", "#e2f5c8", "#2b7a35", "#f2a541", "#17541f", (0.92,0.86,0.98)),
 'split':    ("#3a86ff", "#d6e9ff", "#1d5fd1", "#f7b731", "#0f3d85", (0.8,0.74,0.84)),
 'dash':     ("#ffc300", "#fff3b0", "#f08c00", "#e85d04", "#8a4b00", (1.08,0.88,0.92)),
 'bomb':     ("#2b2d42", "#8d99ae", "#17182b", "#f7b731", "#000000", (1.02,0.95,1.0)),
 'boulder':  ("#8a8d91", "#b8babd", "#5f6266", "#d98e32", "#3c3f42", (1.14,1.0,1.08)),
 'shield':   ("#f4f6f8", "#ffffff", "#d3dae2", "#f2a541", "#5b6779", (0.98,0.9,1.0)),
 'portal':   ("#7b2fbf", "#e3c8ff", "#4c1d95", "#f7b731", "#2e1065", (0.95,0.88,1.0)),
 'tornado':  ("#6fa8a0", "#dff2ee", "#487a72", "#f2a541", "#274e48", (0.95,0.88,0.95)),
 'rainbow':  ("#ff5964", "#ffffff", "#6a4c93", "#f7b731", "#333333", (0.95,0.88,1.0)),
}

def build_bird(bid):
    body_c, belly_c, wing_c, beak_c, brow_c, (sx, sy, sz) = BIRDS[bid]
    m_body = mat(bid+"_body", C(body_c), 0.5, 0.35 if bid=='magnet' else 0.0)
    m_belly = mat(bid+"_belly", C(belly_c), 0.6)
    m_wing = mat(bid+"_wing", C(wing_c), 0.55)
    m_beak = mat(bid+"_beak", C(beak_c), 0.45)
    m_brow = mat(bid+"_brow", C(brow_c), 0.55)
    cz = 0.18 if bid == 'tornado' else 0.0
    if bid == 'boulder':
        ico("body", (0,0,0), (sx,sy,sz), mat("rock", C("#83868a"), 0.95), subdiv=2)
        for i,(x,y,z,r) in enumerate([(-0.75,-0.35,0.55,0.34),(0.8,-0.3,-0.5,0.4),(-0.55,-0.55,-0.72,0.3),(0.62,0.35,0.72,0.36)]):
            ico(f"rock{i}", (x,y,z), (r,r*0.85,r), mat("rock2", C("#6e7175"), 0.95), subdiv=1)
        # moss patches
        m_moss = mat("moss", C("#5a9e3d"), 0.9)
        for i,(x,y,z) in enumerate([(-0.55,-0.72,0.78),(0.15,-0.95,0.95),(0.78,-0.55,0.35)]):
            sphere(f"moss{i}", (x,y,z), (0.34,0.16,0.22), m_moss, seg=14)
    elif bid == 'dash':
        # triangular teardrop: stretched cone body + head sphere
        cone("body", (-0.1,0,0.05), 0.92, 2.0, m_body, rot=(0,0,math.radians(96)), scale=(1,0.88,1), verts=24)
        sphere("head", (0.42,-0.05,0.28), (0.66,0.6,0.62), m_body)
    else:
        sphere("body", (0,0,cz), (sx,sy,sz), m_body, seg=28)
    if bid == 'rainbow':
        cols = ["#ff5964","#ff9f1c","#ffe74c","#6bf178","#35a7ff","#6a4c93"]
        for i, col in enumerate(cols):
            z = 0.72 - i*0.27
            r = sx*math.sqrt(max(0.05, 1-(z/sz)**2)) + 0.015
            torus(f"stripe{i}", (0,0,z), r, 0.085, mat("rb"+str(i), C(col), 0.5), scale=(1, sy/sx, 1))
    if bid == 'volt':
        torus("bellyband", (0,0,-0.62), 0.72, 0.09, mat("voltblack", C("#23232e"), 0.5), scale=(1,0.92,1))
    # belly
    if bid not in ('tornado',):
        bx = 0.35 if bid == 'dash' else 0.05
        sphere("belly", (bx, -sy*0.66, cz-0.52), (sx*0.47, sy*0.38, sz*0.42), m_belly, seg=22)
    # tail (peeking left/back for silhouette)
    tail_y, tail_z = 0.35, cz-0.35
    if bid == 'flame':
        for i,(dx,dz,col) in enumerate([(-0.15,0.25,"#ffcf3f"),(-0.4,0.0,"#ff7b00"),(-0.25,-0.35,"#e8490f")]):
            spike(f"tailflame{i}", (-sx*0.8, tail_y, tail_z+dz*0.4), (-1, 0.25, dz),
                  0.85, 0.24, mat("fl"+str(i), C(col), 0.45, emission=0.35), flat=0.55)
    elif bid == 'boomerang':
        # banana tail: chain of spheres along an arc
        m_ban = mat("banana", C("#ffe74c"), 0.5)
        for i in range(9):
            t = i/8.0
            sphere(f"banana{i}", (-sx-0.05-0.55*math.sin(t*1.9), 0.3, -0.55+1.15*t),
                   (0.2-0.06*t,)*3, m_ban, seg=12)
        spike("banana_tip", (-sx-0.32, 0.3, 0.62), (-0.4,0.1,1), 0.3, 0.09, mat("bananatip", C("#6f4525"), 0.6))
    else:
        for i, dz in enumerate((0.32, 0.0, -0.32)):
            spike(f"tail{i}", (-sx*0.82, tail_y, tail_z), (-1, 0.3, dz), 0.62, 0.17, m_wing, flat=0.45)
    # wings
    for s in (-1, 1):
        wing(bid, s, (s*sx*0.98, -0.28, cz-0.3), (0.26, 0.14, 0.56), m_wing, rot_z=0.7)
    if bid == 'frost':
        m_snow = mat("snow", C("#ffffff"), 0.35, emission=0.15)
        for s in (-1, 1):
            snowflake(f"snowwing{s}", (s*sx*1.02, -0.34, cz-0.05), m_snow, scale=1.15)
    if bid == 'volt':
        m_bolt = mat("bolt", C("#ffe74c"), 0.35, emission=0.7)
        for s in (-1, 1):
            bolt(f"wingbolt{s}", (s*sx*0.95, -0.34, cz-0.05), m_bolt, scale=1.1, rot_z=s*0.25)
    # face
    face_x = 0.45 if bid == 'dash' else 0.08
    face_y = -(sy*0.80)
    eye_size = 0.30 if bid == 'bubble' else (0.17 if bid == 'boulder' else 0.21)
    eyes(bid, face_x, face_y, cz+0.30, 0.30 if bid!='bubble' else 0.34, eye_size, m_brow)
    if bid == 'boomerang':
        # long curved beak: two segments drooping down
        spike("beak1", (0.05, face_y+0.1, 0.05), (0.9,-0.75,-0.3), 0.85, 0.24, m_beak, flat=0.6)
        spike("beak2", (0.62, face_y-0.42, -0.16), (0.25,-0.3,-1), 0.55, 0.15, m_beak, flat=0.6)
    elif bid == 'dash':
        beak(bid, (face_x+0.05, face_y-0.05, cz+0.02), m_beak, length=0.8, r=0.24)
    else:
        beak(bid, (face_x, face_y-0.04, cz+0.04), m_beak)
    # cheeks for cute ones
    if bid in ('bubble', 'rainbow', 'frost'):
        m_cheek = mat("cheek", C("#ff9fb2"), 0.6)
        for s in (-1, 1):
            sphere(f"cheek{s}", (face_x+s*0.52, face_y+0.06, cz-0.08), (0.15,0.07,0.11), m_cheek, seg=12)
    feet(bid, -0.25, cz-sz*0.92, 0.34, mat("feet", C("#f28c28"), 0.55))
    top = cz + sz  # approx head top
    # ---- themed accessories ----
    if bid == 'flame':
        for i,(dx,h,col) in enumerate([(-0.42,0.62,"#e8490f"),(-0.14,0.95,"#ff7b00"),(0.16,1.1,"#ffcf3f"),(0.44,0.7,"#ff7b00")]):
            spike(f"crownflame{i}", (dx, 0.05, top-0.18), (dx*0.7, 0.05, 1), h, 0.21,
                  mat("cf"+str(i), C(col), 0.4, emission=0.5), flat=0.6)
    elif bid == 'frost':
        m_ice = mat("icecrystal", C("#bfeaff"), 0.15, alpha=0.88, emission=0.2)
        for i,(dx,h,tilt) in enumerate([(-0.45,0.55,-0.4),(-0.15,0.9,-0.12),(0.18,1.05,0.1),(0.48,0.6,0.42)]):
            spike(f"icecrown{i}", (dx, 0.02, top-0.15), (tilt, 0, 1), h, 0.2, m_ice, flat=0.7)
        snowflake("browsnow", (0.08, face_y-0.12, top-0.05), mat("snow2", C("#ffffff"), 0.3, emission=0.2), scale=0.55)
    elif bid == 'volt':
        bolt("crownbolt", (0.05, -0.05, top+0.28), mat("bolt2", C("#23232e"), 0.4), scale=2.0, rot_z=0.15)
        bolt("crownbolt_in", (0.05, -0.14, top+0.28), mat("bolt3", C("#ffe74c"), 0.3, emission=0.6), scale=1.55, rot_z=0.15)
    elif bid == 'magnet':
        m_red = mat("magnetred", C("#e63946"), 0.35, 0.2)
        for s in (-1, 1):
            cyl(f"magleg{s}", (s*0.34, 0, top+0.18), 0.17, 0.72, m_red)
            cyl(f"magtip{s}", (s*0.34, 0, top+0.52), 0.175, 0.22, WHITE)
        cyl("magbar", (0, 0, top-0.16), 0.17, 0.85, m_red, rot=(0, math.pi/2, 0))
        for s in (-1, 1):  # rivets on body
            sphere(f"rivet{s}", (s*0.62, -sy*0.72, 0.45), (0.08,)*3, SILVER, seg=10)
    elif bid == 'drill':
        cyl("drillbase", (0, 0, top+0.02), 0.34, 0.2, DARKMETAL)
        cone("drillcone", (0, 0, top+0.55), 0.34, 0.95, SILVER, verts=24)
        for i in range(3):
            torus(f"drillring{i}", (0,0,top+0.28+i*0.26), 0.30-i*0.085, 0.045, mat("drillorange", C("#f28c28"), 0.4, 0.4))
        # goggles on forehead
        m_lens = mat("lens", C("#9be7ff"), 0.1, alpha=0.75)
        for s in (-1, 1):
            cyl(f"goggle{s}", (0.08+s*0.3, face_y-0.08, 0.72), 0.21, 0.1, m_lens, rot=(math.pi/2,0,0))
            torus(f"gogrim{s}", (0.08+s*0.3, face_y-0.14, 0.72), 0.21, 0.045, mat("leather", C("#6f4525"), 0.7), rot=(0,0,0))
        box("gogstrap", (0.08, -sy*0.55, 0.78), (1.15, 0.5, 0.14), mat("leather2", C("#6f4525"), 0.7), rot=(0.5,0,0))
    elif bid == 'bubble':
        m_bub = mat("bubble", C("#cdefff"), 0.05, alpha=0.22)
        sphere("helmet", (0.05, -0.05, 0.28), (1.02, 0.98, 1.02), m_bub, seg=28)
        sphere("helmet_glint", (-0.58, -0.8, 0.92), (0.11,0.05,0.24), mat("bubglint", C("#ffffff"), 0.1, alpha=0.75), seg=12).rotation_euler=(0,0,0.5)
        torus("helmet_rim", (0.05,-0.02,-0.62), 0.82, 0.07, mat("bubrim", C("#e55d96"), 0.4), scale=(1,0.95,1))
        for i,(x,y,z,r) in enumerate([(0.95,-0.5,0.85,0.17),(-1.0,-0.4,0.45,0.13),(0.8,-0.6,-0.55,0.11)]):
            sphere(f"sidebubble{i}", (x,y,z), (r,)*3, m_bub, seg=16)
    elif bid == 'boomerang':
        # leaf sprout
        for s in (-1, 1):
            sphere(f"leaf{s}", (s*0.22, 0, top+0.16), (0.3,0.07,0.16), mat("leaf", C("#7bc950"), 0.55), seg=14).rotation_euler=(0, s*0.3, s*0.55)
        cyl("stem", (0,0,top+0.02), 0.045, 0.28, mat("stem", C("#2b7a35"), 0.6))
    elif bid == 'split':
        for i, dx in enumerate((-0.36, 0.0, 0.36)):
            tube(f"antenna{i}", (dx*0.7, 0, top-0.1), (dx, -0.05, top+0.42), 0.04, m_wing)
            sphere(f"antball{i}", (dx, -0.05, top+0.5), (0.13,)*3,
                   mat("ant"+str(i), C(["#ff5964","#ffe74c","#6bf178"][i]), 0.4, emission=0.25), seg=14)
    elif bid == 'dash':
        # aviator scarf + goggles
        torus("scarf", (0.3, -0.32, -0.42), 0.52, 0.17, mat("scarf", C("#e63946"), 0.65), rot=(0.35,0.15,0), scale=(1,0.9,1))
        box("scarftail", (-0.55, 0.15, -0.18), (0.95, 0.09, 0.3), mat("scarf2", C("#e63946"), 0.65), rot=(0,0,0.28))
        box("scarftail2", (-0.72, 0.2, -0.42), (0.8, 0.09, 0.26), mat("scarf3", C("#c1121f"), 0.65), rot=(0,0,0.05))
        m_lens = mat("lens2", C("#9be7ff"), 0.1, alpha=0.8)
        for s in (-1, 1):
            cyl(f"goggle{s}", (face_x+s*0.3, face_y-0.06, 0.86), 0.2, 0.1, m_lens, rot=(math.pi/2,0,0))
            torus(f"gogrim{s}", (face_x+s*0.3, face_y-0.12, 0.86), 0.2, 0.04, mat("leather3", C("#6f4525"), 0.7))
    elif bid == 'bomb':
        cyl("fusebase", (0, 0, top-0.02), 0.16, 0.18, DARKMETAL)
        pts = [(0,0,top+0.05),(0.1,0,top+0.32),(0.3,0,top+0.45),(0.52,0,top+0.42)]
        for i in range(len(pts)-1):
            tube(f"fuse{i}", pts[i], pts[i+1], 0.045, mat("fuse", C("#c9a227"), 0.7))
        star("spark", (0.62, -0.05, top+0.42), mat("spark", C("#ffcf3f"), 0.3, emission=1.4), scale=1.5)
        star("spark2", (0.62, -0.12, top+0.42), mat("sparkb", C("#ff7b00"), 0.3, emission=1.2), scale=1.0, rot_z=0.4)
        sphere("bellypatch", (0.05, -sy*0.78, -0.42), (0.34,0.18,0.34), mat("bombpatch", C("#e63946"), 0.5), seg=16)
    elif bid == 'boulder':
        # tiny sprout on top for charm + cracks (dark thin boxes)
        cyl("stem", (0.1, 0, top+0.08), 0.04, 0.3, mat("stem2", C("#2b7a35"), 0.6))
        sphere("sprout", (0.28, 0, top+0.28), (0.26,0.06,0.14), mat("leaf2", C("#7bc950"), 0.55), seg=12).rotation_euler=(0,0,0.5)
        for i,(x,z,rz) in enumerate([(-0.6,0.15,0.6),(0.72,-0.15,-0.5)]):
            box(f"crack{i}", (x, -sy*0.88, z), (0.05, 0.06, 0.5), mat("crack", C("#3c3f42"), 0.9), rot=(0,0,rz), bevel=0)
    elif bid == 'shield':
        # knight helmet cap + plume
        sphere("helmet", (0, 0.08, top-0.28), (0.78, 0.72, 0.55), SILVER, seg=24)
        box("helmet_brim", (0.05, -0.55, top-0.28), (1.15, 0.45, 0.1), SILVER, rot=(0.25,0,0))
        for i in range(5):
            spike(f"plume{i}", (-0.45+i*0.22, 0.1, top+0.18), (-0.35+i*0.16, 0.15, 1), 0.5, 0.11,
                  mat("plume", C("#e63946"), 0.6), flat=0.5)
        shield_shape("chestshield", (0.05, -sy*0.92, -0.38), mat("shieldblue", C("#1d5fd1"), 0.35, 0.3), scale=1.15)
        star("shieldstar", (0.05, -sy*0.92-0.09, -0.34), GOLD, scale=1.15)
    elif bid == 'portal':
        torus("portalring", (0.05, -0.1, top+0.42), 0.46, 0.1,
              mat("portalring", C("#c77dff"), 0.25, emission=0.9), rot=(math.pi/2-0.35,0,0))
        torus("portalring2", (0.05, -0.1, top+0.42), 0.34, 0.05,
              mat("portalring2", C("#7df9ff"), 0.25, emission=1.1), rot=(math.pi/2-0.35,0,0))
        m_star = mat("bodystar", C("#ffe74c"), 0.35, emission=0.5)
        for i,(x,y,z,s) in enumerate([(-0.62,-0.62,0.55,0.8),(0.68,-0.6,0.15,0.65),(-0.45,-0.78,-0.5,0.6),(0.35,-0.82,-0.72,0.75)]):
            star(f"spot{i}", (x,y,z), m_star, scale=s, rot_z=i*0.5)
    elif bid == 'tornado':
        # swirling cone lower body
        cols = ["#487a72", "#6fa8a0", "#9fd4cb", "#487a72", "#6fa8a0"]
        for i in range(5):
            z = -0.28 - i*0.24
            r = 0.78 - i*0.15
            torus(f"swirl{i}", (0.06*math.sin(i*1.7), 0, z), r, 0.17, mat("sw"+str(i), C(cols[i]), 0.55),
                  rot=(0.12*math.sin(i*2.1), 0.1*math.cos(i*1.6), 0), scale=(1, 0.9, 1))
        cone("twistertip", (0, 0, -1.55), 0.3, 0.55, mat("swtip", C("#487a72"), 0.55), rot=(math.pi,0,0))
        # wind streaks
        m_wind = mat("wind", C("#e8fffb"), 0.4, alpha=0.85, emission=0.3)
        for i,(x,z) in enumerate([(-1.05,0.35),(1.08,-0.15),(-0.95,-0.75)]):
            torus(f"wind{i}", (x, -0.25, z), 0.22, 0.045, m_wind, rot=(math.pi/2,0,0.4))
        # leaf debris
        for i,(x,y,z) in enumerate([(0.85,-0.4,-0.85),(-0.8,-0.35,-1.1)]):
            sphere(f"debris{i}", (x,y,z), (0.2,0.05,0.11), mat("leaf3", C("#7bc950"), 0.55), seg=10).rotation_euler=(0.4,0.3,i)
    elif bid == 'rainbow':
        cols = ["#ff5964","#ff9f1c","#ffe74c","#6bf178","#35a7ff","#6a4c93"]
        for i, col in enumerate(cols):
            dx = -0.5 + i*0.2
            spike(f"rbcrown{i}", (dx, 0.05, top-0.2), (dx*0.9, 0, 1), 0.72-abs(i-2.5)*0.07, 0.13,
                  mat("rbc"+str(i), C(col), 0.45), flat=0.55)
        star("rb_star", (0.05, -sy*0.95, -0.4), mat("rbstar", C("#ffe74c"), 0.3, emission=0.6), scale=1.2)

# ============================================================ PIGS
PIGS = {
 'normal':    ("#7bc950", (0.95,0.88,0.92)),
 'helmet':    ("#7bc950", (0.95,0.88,0.92)),
 'king':      ("#6ab04c", (1.05,0.95,1.0)),
 'balloon':   ("#8fd45e", (0.9,0.84,0.88)),
 'spring':    ("#7bc950", (0.92,0.86,0.9)),
 'shieldpig': ("#74bd4a", (0.98,0.9,0.95)),
 'icepig':    ("#a8dcf0", (0.95,0.88,0.92)),
 'bombpig':   ("#5da244", (0.98,0.9,0.95)),
 'doctor':    ("#8fd45e", (0.95,0.88,0.92)),
 'builder':   ("#7bc950", (0.98,0.9,0.95)),
 'ghost':     ("#cdeedd", (0.92,0.84,0.95)),
 'giant':     ("#5da244", (1.18,1.02,1.12)),
 'piglet':    ("#a9e07f", (0.72,0.66,0.7)),
 'flypig':    ("#8fd45e", (0.92,0.86,0.9)),
 'ninja':     ("#6ab04c", (0.92,0.86,0.9)),
}

def build_pig(pid):
    body_c, (sx, sy, sz) = PIGS[pid]
    alpha = 0.62 if pid == 'ghost' else (0.9 if pid == 'icepig' else 1.0)
    m_body = mat(pid+"_body", C(body_c), 0.5, alpha=alpha)
    m_dark = mat(pid+"_darkgreen", C("#3e7d2a") if pid!='icepig' else C("#5fb8e6"), 0.55)
    m_snout = mat(pid+"_snout", C("#a9e07f") if pid not in ('icepig','ghost') else C("#d8f4ff"), 0.5, alpha=alpha)
    cz = 0.25 if pid in ('spring', 'ghost') else 0.0
    sphere("body", (0,0,cz), (sx,sy,sz), m_body, seg=28)
    if pid == 'icepig':
        m_ice = mat("pigice", C("#dff6ff"), 0.15, alpha=0.9, emission=0.15)
        for i,(x,z,h,tilt) in enumerate([(-0.5,0.72,0.5,-0.4),(-0.12,0.9,0.75,-0.1),(0.3,0.85,0.6,0.25),(0.62,0.55,0.42,0.5)]):
            spike(f"ice{i}", (x, 0.15, z), (tilt, 0.1, 1), h, 0.17, m_ice, flat=0.7)
        snowflake("pigsnow", (-0.55, -sy*0.8, -0.35), mat("snow3", C("#ffffff"), 0.3, emission=0.2), scale=0.7)
    if pid == 'bombpig':
        for i, z in enumerate((0.45, -0.05, -0.55)):
            r = sx*math.sqrt(max(0.05, 1-(z/sz)**2)) + 0.012
            torus(f"stripe{i}", (0,0,z), r, 0.1, mat("bombstripe", C("#23232e"), 0.5), scale=(1, sy/sx, 1))
    if pid == 'king':
        # cape behind
        box("cape", (0, sy*0.78, -0.15), (1.9, 0.14, 1.9), mat("cape", C("#a4133c"), 0.7), rot=(0.18,0,0), bevel=0.06)
        sphere("beardmass", (0, -sy*0.58, -0.66), (0.58, 0.32, 0.42), mat("fur", C("#e8ecf0"), 0.85), seg=18)
    # ears
    for s in (-1, 1):
        if pid in ('helmet','builder','doctor','ninja','flypig') and s == 1:
            pass
        spike(f"ear{s}", (s*sx*0.62, 0.05, cz+sz*0.78), (s*0.45, 0, 1), 0.42, 0.2, m_dark, flat=0.55)
        spike(f"earin{s}", (s*sx*0.62, -0.1, cz+sz*0.8), (s*0.45, -0.15, 1), 0.28, 0.11,
              mat("earpink", C("#ffb3c1"), 0.6), flat=0.4)
    # eyes (pigs: worried/angry mix)
    eye_size = 0.26 if pid == 'piglet' else 0.19
    eyes(pid, 0.05, -sy*0.82, cz+0.34, 0.36, eye_size,
         mat(pid+"_brow", C("#2c5a1c"), 0.55), angry=(pid not in ('piglet','balloon','ghost')))
    # snout
    cyl("snout", (0.05, -sy*0.92, cz-0.05), 0.34, 0.26, m_snout, rot=(math.pi/2,0,0), scale=(1.15,1,0.9))
    for s in (-1, 1):
        sphere(f"nostril{s}", (0.05+s*0.15, -sy*0.92-0.14, cz-0.05), (0.065,0.05,0.1),
               mat("nostril", C("#2c5a1c"), 0.6), seg=10)
    # cheeks / freckles
    m_cheek = mat("pigcheek", C("#ffb3c1"), 0.6, alpha=alpha)
    for s in (-1, 1):
        sphere(f"cheek{s}", (s*sx*0.68, -sy*0.72, cz-0.18), (0.17,0.08,0.13), m_cheek, seg=12)
    # little arms/feet
    for s in (-1, 1):
        sphere(f"arm{s}", (s*sx*0.95, -0.15, cz-0.25), (0.18,0.14,0.3), m_body, seg=14).rotation_euler=(0,0,s*0.5)
    if pid not in ('spring','ghost','balloon'):
        for s in (-1, 1):
            sphere(f"foot{s}", (s*0.4, -0.3, cz-sz*0.95), (0.22,0.3,0.13), m_dark, seg=12)
    top = cz + sz
    # ---- themed accessories ----
    if pid == 'normal':
        # tuft of hair + bowtie for originality
        for i, dx in enumerate((-0.15, 0.05, 0.25)):
            spike(f"tuft{i}", (dx, 0, top-0.08), (dx, 0, 1), 0.34, 0.09, m_dark, flat=0.6)
        for s in (-1, 1):
            cone(f"bow{s}", (s*0.2, -sy*0.8, -0.62), 0.16, 0.34, mat("bowtie", C("#e63946"), 0.55),
                 rot=(0, s*math.pi/2, 0), scale=(1,0.55,1))
        sphere("bowknot", (0, -sy*0.85, -0.62), (0.1,)*3, mat("bowtie2", C("#c1121f"), 0.55), seg=10)
    elif pid == 'helmet':
        sphere("helmet", (0, 0.1, top-0.3), (0.85, 0.78, 0.6), SILVER, seg=24)
        cyl("helmet_brim", (0, 0, top-0.42), 0.92, 0.09, DARKMETAL, scale=(1,0.92,1))
        box("helmet_ridge", (0, 0.05, top+0.22), (0.16, 1.0, 0.22), DARKMETAL, bevel=0.04)
        for i in range(6):
            a = i*math.pi/3
            sphere(f"rivet{i}", (0.88*math.cos(a), 0.8*math.sin(a), top-0.42), (0.06,)*3, GOLD, seg=8)
    elif pid == 'king':
        cyl("crownband", (0, 0, top+0.08), 0.55, 0.3, GOLD, scale=(1,0.9,1))
        for i in range(6):
            a = i*math.pi/3 + 0.26
            spike(f"crownpt{i}", (0.52*math.cos(a), 0.47*math.sin(a), top+0.2), (0.25*math.cos(a), 0.25*math.sin(a), 1),
                  0.42, 0.13, GOLD)
            sphere(f"crownball{i}", (0.62*math.cos(a), 0.56*math.sin(a), top+0.62), (0.08,)*3, GOLD, seg=10)
        for i, col in enumerate(["#e63946","#35a7ff","#6bf178"]):
            sphere(f"gem{i}", (-0.3+i*0.3, -0.52, top+0.08), (0.09,0.06,0.11),
                   mat("gem"+str(i), C(col), 0.2, emission=0.4), seg=10)
        # beard
        for i in range(7):
            x = -0.48 + i*0.16
            spike(f"beard{i}", (x*1.25, -sy*0.6, -0.62), (x*0.5, -0.2, -1), 0.42-abs(i-3)*0.04, 0.14,
                  mat("beard", C("#cfd4da"), 0.85), flat=0.6)
        star("medal", (0, -sy*1.0, -0.58), GOLD, scale=0.9)
    elif pid == 'balloon':
        tube("string", (0.25, -0.1, top-0.05), (0.42, -0.15, top+0.6), 0.022, mat("string", C("#555555"), 0.7), verts=6)
        sphere("balloon", (0.48, -0.15, top+1.18), (0.58, 0.54, 0.68), mat("balloon", C("#e63946"), 0.25), seg=24)
        sphere("balloon_glint", (0.22, -0.6, top+1.45), (0.14,0.05,0.26), mat("bglint", C("#ffffff"), 0.2, alpha=0.8), seg=10).rotation_euler=(0,0,0.5)
        cone("balloon_knot", (0.45, -0.15, top+0.52), 0.09, 0.16, mat("bknot", C("#c1121f"), 0.4), rot=(math.pi,0,0))
        star("balloon_star", (0.48, -0.7, top+1.18), mat("bstar", C("#ffe74c"), 0.35, emission=0.3), scale=1.1)
    elif pid == 'spring':
        pts = []
        turns, n = 3.2, 40
        for i in range(n+1):
            t = i/n; a = t*turns*2*math.pi
            pts.append((0.42*math.cos(a), 0.38*math.sin(a), cz-sz+0.12 - t*0.95))
        for i in range(n):
            tube(f"coil{i}", pts[i], pts[i+1], 0.055, mat("springmetal", C("#f28c28"), 0.35, 0.6), verts=8)
        cyl("springbase", (0, 0, cz-sz-0.88), 0.55, 0.1, DARKMETAL, scale=(1,0.9,1))
    elif pid == 'shieldpig':
        shield_shape("bigshield", (0.48, -sy*0.98, -0.48), mat("pigshield", C("#8d6e63"), 0.6, 0.25), scale=1.65, trim=SILVER)
        cyl("shieldboss", (0.48, -sy*0.98-0.14, -0.36), 0.2, 0.12, GOLD, rot=(math.pi/2,0,0))
        for i,(x,z) in enumerate([(0.02,0.0),(0.94,0.0),(0.1,-0.82),(0.86,-0.82)]):
            sphere(f"shieldrivet{i}", (x, -sy*0.98-0.1, z), (0.07,)*3, SILVER, seg=8)
        sphere("helmetcap", (0, 0.08, top-0.25), (0.7,0.64,0.45), mat("pighelm", C("#6d4c41"), 0.6), seg=20)
    elif pid == 'bombpig':
        cyl("fusebase", (0, 0, top-0.02), 0.15, 0.16, DARKMETAL)
        pts = [(0,0,top+0.04),(-0.12,0,top+0.3),(-0.34,0,top+0.42),(-0.55,0,top+0.36)]
        for i in range(len(pts)-1):
            tube(f"fuse{i}", pts[i], pts[i+1], 0.042, mat("fuse2", C("#c9a227"), 0.7))
        star("spark", (-0.65, -0.05, top+0.36), mat("spark3", C("#ffcf3f"), 0.3, emission=1.4), scale=1.4)
    elif pid == 'doctor':
        cyl("hat", (0, 0, top+0.02), 0.58, 0.34, WHITE, scale=(1,0.9,1))
        cyl("hatbrim", (0, 0, top-0.16), 0.66, 0.08, WHITE, scale=(1,0.9,1))
        m_red = mat("crossred", C("#e63946"), 0.45)
        box("cross_v", (0, -0.55, top+0.02), (0.13, 0.06, 0.4), m_red, bevel=0.01)
        box("cross_h", (0, -0.55, top+0.02), (0.4, 0.06, 0.13), m_red, bevel=0.01)
        # stethoscope: torus arc approximated by full thin torus tilted + chest piece
        torus("stetho", (0, -sy*0.72, -0.28), 0.42, 0.045, mat("stetho", C("#343a40"), 0.5), rot=(0.5,0,0), scale=(1,0.75,1))
        cyl("stetho_head", (0.38, -sy*0.95, -0.55), 0.13, 0.07, SILVER, rot=(math.pi/2,0,0))
        box("coat", (0, -sy*0.68, -0.68), (0.85, 0.35, 0.5), WHITE, rot=(0.35,0,0), bevel=0.05)
    elif pid == 'builder':
        sphere("hardhat", (0, 0.05, top-0.22), (0.82, 0.76, 0.52), mat("hardhat", C("#ffc300"), 0.4), seg=24)
        cyl("hardhat_brim", (0, 0, top-0.36), 0.94, 0.08, mat("hardhat2", C("#f5a623"), 0.4), scale=(1,0.92,1))
        box("hardhat_ridge", (0, 0, top+0.24), (0.2, 0.95, 0.18), mat("hardhat3", C("#f5a623"), 0.4), bevel=0.04)
        torus("toolbelt", (0, 0, -0.58), 0.86, 0.11, mat("belt", C("#6f4525"), 0.7), scale=(1, sy/sx, 1))
        box("buckle", (0, -sy*0.95, -0.58), (0.3, 0.08, 0.2), GOLD, bevel=0.02)
        # hammer at side
        tube("hammer_handle", (0.95, -0.35, -0.35), (1.08, -0.4, -0.85), 0.05, mat("wood", C("#b08968"), 0.7))
        box("hammer_head", (0.93, -0.35, -0.3), (0.34, 0.16, 0.18), DARKMETAL, rot=(0,0,0.25), bevel=0.02)
        box("pouch", (-0.72, -0.62, -0.62), (0.34, 0.2, 0.36), mat("pouch", C("#9c6642"), 0.7), rot=(0,0.4,0), bevel=0.04)
    elif pid == 'ghost':
        # wavy飘尾 instead of feet
        for i, x in enumerate((-0.55, -0.18, 0.2, 0.58)):
            spike(f"ghosttail{i}", (x, 0, cz-sz+0.25), (x*0.3, 0, -1), 0.62-abs(i-1.5)*0.1, 0.24, m_body, flat=0.8)
        m_glow = mat("ghostglow", C("#b8ffd9"), 0.4, alpha=0.5, emission=0.5)
        sphere("ghosthalo", (0, 0.25, cz), (1.08, 0.7, 1.1), m_glow, seg=20)
        star("ghoststar", (0.75, -0.5, top+0.25), mat("gstar", C("#ffe74c"), 0.3, emission=0.8), scale=0.9)
    elif pid == 'giant':
        for s in (-1, 1):  # tusks
            spike(f"tusk{s}", (s*0.42, -sy*0.85, -0.42), (s*0.3, -0.35, 1), 0.55, 0.13,
                  mat("tusk", C("#fff8e7"), 0.4), flat=0.8)
        torus("nose_ring", (0.05, -sy*1.02, -0.38), 0.17, 0.04, GOLD, rot=(0.3,0,0))
        for i, dx in enumerate((-0.3, 0.0, 0.3)):  # mohawk
            spike(f"mohawk{i}", (dx, 0.05, top-0.12), (dx*0.5, 0, 1), 0.5, 0.14,
                  mat("mohawk", C("#23232e"), 0.6), flat=0.45)
        torus("armband", (-sx*0.98, -0.15, -0.05), 0.24, 0.07, mat("armband", C("#e63946"), 0.55), rot=(0,0,0.5))
    elif pid == 'piglet':
        # pacifier
        cyl("pacifier_shield", (0.05, -sy*1.12, -0.28), 0.2, 0.07, mat("pacifier", C("#ff8fab"), 0.4),
            rot=(math.pi/2,0,0), scale=(1.25,1,0.85))
        torus("pacifier_ring", (0.05, -sy*1.22, -0.42), 0.13, 0.035, mat("pacifier2", C("#ffc2d1"), 0.4), rot=(0.5,0,0))
        # single curl hair
        torus("curl", (0.05, -0.05, top+0.12), 0.14, 0.045, m_dark, rot=(0.4,0.3,0))
        star("diaper_star", (0, -sy*0.85, -0.52), mat("pstar", C("#ffe74c"), 0.4), scale=0.8)
    elif pid == 'flypig':
        cyl("prop_mast", (0, 0, top+0.22), 0.06, 0.5, DARKMETAL)
        sphere("prop_hub", (0, 0, top+0.5), (0.13,)*3, mat("prophub", C("#e63946"), 0.4), seg=12)
        for i in range(3):
            a = i*2*math.pi/3 + 0.4
            bx, by = 0.52*math.cos(a), 0.52*math.sin(a)
            box(f"blade{i}", (bx, by, top+0.5), (0.85, 0.24, 0.05), mat("blade", C("#f7b731"), 0.4),
                rot=(0.18, 0, a), bevel=0.03)
        # goggles + scarf
        m_lens = mat("lens3", C("#9be7ff"), 0.1, alpha=0.8)
        for s in (-1, 1):
            cyl(f"goggle{s}", (0.05+s*0.36, -sy*0.86, 0.72), 0.2, 0.09, m_lens, rot=(math.pi/2,0,0))
            torus(f"gogrim{s}", (0.05+s*0.36, -sy*0.92, 0.72), 0.2, 0.04, mat("leather4", C("#6f4525"), 0.7))
        torus("scarf", (0, -0.1, -0.42), 0.66, 0.14, mat("flyscarf", C("#35a7ff"), 0.65), rot=(0.3,0,0), scale=(1,0.85,1))
        box("scarftail", (-0.85, 0.1, -0.35), (0.8, 0.08, 0.26), mat("flyscarf2", C("#35a7ff"), 0.65), rot=(0,0,0.2))
    elif pid == 'ninja':
        # mask covering lower face + headband with tails
        sphere("mask", (0.05, -sy*0.52, -0.52), (0.8, 0.52, 0.44), mat("mask", C("#23232e"), 0.65), seg=22)
        # re-draw snout hint through mask slit
        box("mask_stripe", (0.05, -sy*1.02, -0.52), (0.7, 0.06, 0.1), mat("maskstripe", C("#e63946"), 0.55), bevel=0.02)
        torus("headband", (0, 0, 0.66), 0.74, 0.1, mat("headband", C("#e63946"), 0.6),
              rot=(0.22,0,0), scale=(1, sy/sx, 1))
        cyl("headband_plate", (0.05, -sy*0.92, 0.72), 0.2, 0.06, SILVER, rot=(math.pi/2-0.2,0,0), scale=(1.5,1,0.8))
        star("plate_star", (0.05, -sy*0.98, 0.72), mat("ninjastar", C("#23232e"), 0.4), scale=0.65)
        for s in (-1, 1):
            box(f"bandtail{s}", (s*0.95, 0.3, 0.35), (0.55, 0.07, 0.2), mat("headband2", C("#e63946"), 0.6),
                rot=(0, s*0.3, s*-0.55))
        # katana handle behind shoulder
        tube("katana", (0.75, 0.45, 0.15), (1.15, 0.5, 0.85), 0.055, mat("katana", C("#23232e"), 0.5))
        cyl("katana_guard", (0.72, 0.44, 0.1), 0.13, 0.04, GOLD, rot=(0.5,0.5,0))

# ---------- rig: camera + lights ----------
def setup_rig():
    cam_data = bpy.data.cameras.new("Cam"); cam_data.type = 'ORTHO'; cam_data.ortho_scale = 3.4
    cam = bpy.data.objects.new("Cam", cam_data); bpy.context.collection.objects.link(cam)
    scene.camera = cam
    sun_data = bpy.data.lights.new("Sun", 'SUN'); sun_data.energy = 2.7; sun_data.angle = 0.4
    sun = bpy.data.objects.new("Sun", sun_data); bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52), math.radians(18), math.radians(-38))
    fill_data = bpy.data.lights.new("Fill", 'AREA'); fill_data.energy = 130; fill_data.shape = 'DISK'; fill_data.size = 5
    fill = bpy.data.objects.new("Fill", fill_data); bpy.context.collection.objects.link(fill)
    fill.location = (-3.5, -6, 3.5)
    fill.rotation_euler = (Vector((0,0,0)) - fill.location).to_track_quat('-Z','Y').to_euler()
    rim_data = bpy.data.lights.new("Rim", 'AREA'); rim_data.energy = 110; rim_data.size = 4
    rim = bpy.data.objects.new("Rim", rim_data); bpy.context.collection.objects.link(rim)
    rim.location = (4.5, 3.5, 4)
    rim.rotation_euler = (Vector((0,0,0)) - rim.location).to_track_quat('-Z','Y').to_euler()
    return cam

def bbox(objs):
    mins = Vector((1e9,)*3); maxs = Vector((-1e9,)*3)
    for o in objs:
        if o.type != 'MESH':
            continue
        for corner in o.bound_box:
            w = o.matrix_world @ Vector(corner)
            mins = Vector(map(min, mins, w)); maxs = Vector(map(max, maxs, w))
    return mins, maxs

def frame_camera(cam, objs):
    bpy.context.view_layer.update()
    mins, maxs = bbox(objs)
    center = (mins + maxs) / 2
    w, h = maxs.x - mins.x, maxs.z - mins.z
    cam.data.ortho_scale = max(w, h) * 1.26
    cam.location = center + Vector((3.0, -8.6, 1.2))
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z','Y').to_euler()

def make_root(name):
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    for o in CURRENT:
        o.parent = root
    return root

def delete_objs(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)

# ---------- main: render + export each ----------
BIRD_IDS = list(BIRDS.keys()); PIG_IDS = list(PIGS.keys())
only = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
cam = setup_rig()
done = []
for kind, ids, builder in (("bird", BIRD_IDS, build_bird), ("pig", PIG_IDS, build_pig)):
    for cid in ids:
        if only and cid not in only:
            continue
        CURRENT.clear()
        builder(cid)
        objs = list(CURRENT)
        root = make_root(f"{kind}_{cid}")
        frame_camera(cam, objs)
        scene.render.filepath = os.path.join(SPRITES, f"{kind}_{cid}.png")
        bpy.ops.render.render(write_still=True)
        bpy.ops.object.select_all(action='DESELECT')
        root.select_set(True)
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = root
        glb = os.path.join(MODELS, f"{kind}_{cid}.glb")
        try:
            bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_apply=True)
        except TypeError:
            bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True)
        print(f"DONE {kind}_{cid} objs={len(objs)}", flush=True)
        done.append(f"{kind}_{cid}")
        delete_objs(objs + [root])

if not only or 'gridonly' in only:
    # ---- all_characters.blend: grid 6x5 ----
    roots = []
    all_ids = [("bird", i, build_bird) for i in BIRD_IDS] + [("pig", i, build_pig) for i in PIG_IDS]
    for idx, (kind, cid, builder) in enumerate(all_ids):
        CURRENT.clear(); builder(cid)
        root = make_root(f"{kind}_{cid}")
        col, row = idx % 6, idx // 6
        root.location = (col*3.4 - 8.5, row*3.4 - 6.8, 0)
        roots.append(root)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS, "all_characters.blend"))
    print("SAVED all_characters.blend", flush=True)

    # ---- worlds.blend: 6 simple dioramas in a row ----
    clear_scene(); _mats.clear(); CURRENT.clear()
    setup_rig()
    worlds = [
        ("grass",   "#7bc950", "#3e7d2a", "#87ceeb"),
        ("ice",     "#dff6ff", "#5fb8e6", "#bfeaff"),
        ("desert",  "#f2d492", "#c98f4e", "#ffe3b3"),
        ("volcano", "#4a3b3b", "#e8490f", "#5c2e2e"),
        ("island",  "#f7e3ac", "#2a9d8f", "#aee9ff"),
        ("castle",  "#9aa5b1", "#5b6779", "#c9d6e8"),
    ]
    import random
    for wi, (wname, ground_c, accent_c, sky_c) in enumerate(worlds):
        rng = random.Random(wi*7+3)
        ox = wi*16 - 40
        m_g = mat(wname+"_ground", C(ground_c), 0.9)
        m_a = mat(wname+"_accent", C(accent_c), 0.8)
        box(wname+"_ground", (ox, 0, -0.5), (14, 9, 1), m_g, bevel=0)
        for i in range(5):  # backdrop hills/mountains
            x = ox - 6 + i*3 + rng.uniform(-0.6, 0.6)
            cone(f"{wname}_hill{i}", (x, 3.6, 1.2), rng.uniform(1.8,2.8), rng.uniform(2.6,4.4), m_a, verts=9)
        for i in range(7):  # props
            x = ox + rng.uniform(-6, 6); y = rng.uniform(-2.5, 1.5)
            if wname in ("grass", "island"):
                cyl(f"{wname}_trunk{i}", (x, y, 0.7), 0.16, 1.4, mat("trunk", C("#6f4525"), 0.85))
                sphere(f"{wname}_canopy{i}", (x, y, 1.9), (0.85,0.8,0.85), m_a, seg=14)
            elif wname == "ice":
                spike(f"{wname}_ice{i}", (x, y, 0), (rng.uniform(-0.2,0.2), 0, 1), rng.uniform(1.4,2.6), 0.42,
                      mat("worldice", C("#bfeaff"), 0.2, alpha=0.9), flat=0.8)
            elif wname == "desert":
                cyl(f"{wname}_cactus{i}", (x, y, 0.8), 0.26, 1.6, mat("cactus", C("#3e9e4f"), 0.7))
                sphere(f"{wname}_cactustop{i}", (x, y, 1.6), (0.26,)*3, mat("cactus2", C("#3e9e4f"), 0.7), seg=12)
            elif wname == "volcano":
                ico(f"{wname}_rock{i}", (x, y, 0.4), (0.6,0.55,0.6), mat("vrock", C("#33272a"), 0.95), subdiv=1)
                sphere(f"{wname}_lava{i}", (x+0.3, y-0.4, 0.12), (0.45,0.4,0.1),
                       mat("lava", C("#ff6b00"), 0.4, emission=0.9), seg=12)
            else:  # castle towers
                cyl(f"{wname}_tower{i}", (x, y+1.5, 1.4), 0.65, 2.8, m_g)
                cone(f"{wname}_roof{i}", (x, y+1.5, 3.4), 0.85, 1.3, mat("roof", C("#a4133c"), 0.7), verts=16)
        if wname == "volcano":
            cone("volcano_cone", (ox, 3.2, 2.2), 3.4, 4.6, mat("vcone", C("#4a3b3b"), 0.95), verts=12)
            cyl("volcano_lava_top", (ox, 3.2, 4.45), 0.85, 0.25, mat("lava2", C("#ff6b00"), 0.4, emission=1.2))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(MODELS, "worlds.blend"))
    print("SAVED worlds.blend", flush=True)

print("ALL_DONE", done, flush=True)

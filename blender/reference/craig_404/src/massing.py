# 404-406 S. Craig St. (OSM way/324870286, building=retail; private, NOT a CMU building): Ali Baba (404) and the
# white two-storey house at 406 (Phantom of the Attic Games, Blood Eagle Tattoo upstairs, What's Good? in the basement).
# Massing for CMU Sim. Re-runnable; rebuilds CRAIG_404 > CRAIG_404_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_404.blend \
#       --python blender/reference/craig_404/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_404/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 6.30; src/map.py prints height maps;
# src/scan.py, scan2.py and hipfit.py find the edges and fit the hipped roofs; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = the craig_400 grid (shared on purpose, the two buildings share a party wall): origin O = (-314.244, 8.835)
#       (the OSM NW corner of this building), rotated TH = 4.875 deg (the OSM north wall). u = dx cos + dy sin
#       (+u = E, toward S Craig St), v = -dx sin + dy cos (+v = N, toward Filmore St / craig_400).
#   All heights below are h = Z - 6.30; Z = 6.30 + h.
# Building (W to E, N to S):
#   STRIP (Ali Baba, 404): a one-storey flat-roofed strip along the north party wall (craig_400's south wall at
#     v -0.60) from the west wall (u 0.85) to the S Craig front (u 29.35). The roof falls from h 3.30 at the west wall
#     to 2.90 at u 14 and is level (2.92) east of that. It is 3.6 m deep (to the house's north wall, v -4.25) along
#     the house, 5.9 m deep at the rear wing (to v -6.65) and 6.0 m deep at the street, where it runs in front of
#     the house's north bay to v -6.60. A 0.4 m front parapet (top 3.72) carries the Ali Baba front.
#   HOUSE (406): a white-painted brick house of two storeys over a stone basement, hipped roofs with ~0.25 m boxed
#     eaves. FRONT block u 15.0..27.2, v -12.2..-4.25, eave 8.45, hip pitch 0.51 (27 deg), ridge clipped at 10.42.
#     REAR hip wing u 10.15..15.0, v -12.2..-6.65, eave 7.85, ridge 9.35 (its east hip end is buried in the front
#     roof). REAR flat block u 5.85..10.15, v -12.3..-6.65, flat roof 7.75. Chimneys on the north wall of the front
#     block (tops 11.10, 10.80), one on the rear wing (10.50) and a stack on the flat roof (9.00).
#   REAR low parts: a lean-to roof (h 2.28 -> 2.00) at u 1.35..5.85, v -7.6..-10.6; a 0.5 m west wall (top 3.10) at
#     u 0.85..1.35 down to v -12.4; the yard u 1.35..5.85, v -10.6..-12.4 is open (no lidar returns above 1.5 m).
#   PORCH: the red steel canopy over the raised entry landing in front of the house (u 27.2..28.8, v -11.0..-8.3,
#     h 3.85..4.15). The red stair (v -11..-12.4) and the basement-entry well (v -6.6..-8.3) have no returns above
#     1.5 m and are left to the facade pass.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_404", "CRAIG_404", "CRAIG_404_MASSING"

OX, OY, TH = -314.244, 8.835, 4.875
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 6.30


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 6.30) ----------------
# Outer faces (src/scan.py, scan2.py):
#   N  -0.60  the craig_400 south wall (its coping 5.0 at v -0.6..-0.4; our strip roof 2.98 from v -0.75 south)
#   E  29.35  the Ali Baba front (max u 29.1-29.4 per 0.5 m band for v -0.5..-6.5; parapet h 3.6-3.8)
#   W   0.85  min u 0.76-0.99 for the strip, 0.78-1.18 for the west wall; the lot beyond is at h ~2.2 (cars, sheds)
#   S -12.20  house walls under the 0.25 m eave at v -12.45 (min v of h > 6 is -12.30..-12.59 per 1 m band);
#             the neighbour way/324870284 roof (h 2.2-2.4) starts at v -12.5
N_FACE, E_FACE, W_FACE = -0.60, 29.35, 0.85
EAVE = 0.25
# House north eaves: front block max v of h > 6 is -3.85..-4.12 for u 15..27 (eave -4.0, wall -4.25);
#   rear wing -6.32..-6.61 for u 9..14.5 (eave -6.40, wall -6.65; the flat block's own face is at -6.63..-6.95).
# House east eave: max u of h > 1.5 is 27.31-27.71 for v -7..-12 (eave 27.45, wall 27.20).
# Rear flat block west face: min u of h > 6.5 is 5.75-6.10 (5.85); its south edge -12.3 (lidar 7.6-7.8 to v -12.4).
FRONT_U0, FRONT_U1, FRONT_V0, FRONT_V1 = 15.00, 27.20, -12.20, -4.25
REAR_U0, REAR_V1 = 10.15, -6.65
FLAT_U0, FLAT_V0 = 5.85, -12.30
# Roofs (src/hipfit.py): front hip eave rect u 14.75..27.45, v -12.45..-4.00, eave h 8.45, slope 0.51 (median |r|
#   0.037 m), ridge band at 10.2-10.4 over u 19..23.5 -> clip 10.42.
FRONT_EAVE_H, FRONT_K, FRONT_CLIP = 8.45, 0.51, 10.42
#   rear hip: eave 7.8-8.0 on v -6.4 (u 9..14.5), west hip from 8.1 at u 10.25 to 9.35 at u 13.3, ridge p50 9.30-9.40
#   along v -9.4 for u 13..17 -> eave rect u 9.90..20.0 (east end inside the front roof), v -12.45..-6.40.
REAR_EAVE_H, REAR_RIDGE = 7.85, 9.35
#   flat block roof p50 7.6-7.9 (u 5.9..10) -> 7.75
FLAT_TOP = 7.75
# Strip roof: p50 3.29 (u 0-2), 3.18, 3.13, 3.08, 3.03, 2.98, 2.96, 2.90 (u 14), then 2.88-2.97 to the front.
STRIP_W_H, STRIP_E_H, STRIP_SLOPE_END = 3.30, 2.92, 14.0
FRONT_PARA = (28.95, E_FACE, -6.60, N_FACE, 3.72)                 # Ali Baba front parapet (lidar 3.6-3.8)
# Chimneys / stacks (points above the fitted roofs):
CHIMNEYS = {
    "M_Chimney_N1": (18.50, 19.60, -5.35, -4.75, 7.9, 11.10),    # front block, north wall (11.0-11.16)
    "M_Chimney_N2": (23.40, 24.35, -5.20, -4.65, 7.9, 10.80),    # front block, north wall (10.6-10.8)
    "M_Chimney_R": (10.50, 11.40, -10.00, -9.00, 7.6, 10.50),    # rear wing (10.4-10.5)
    "M_Stack_Flat": (6.60, 7.40, -10.10, -9.20, 7.6, 9.00),      # on the flat block (8.6-9.1)
}
# Strip rooftop units (cells > 0.45 m above the strip roof):
UNITS = {
    "M_RTU_1": (4.00, 5.50, -6.50, -3.50, 4.57),   # 4.46-4.61
    "M_RTU_2": (7.50, 9.00, -5.00, -3.00, 4.05),   # 3.94-4.11
    "M_Vent_1": (1.60, 2.50, -4.90, -2.90, 4.45),  # sparse 4.2-4.67 (exhaust fan / ducts)
}
# Lean-to against the rear wing's north wall at u 13..15 (h 4.1 at v -5.0 rising to 5.2 at v -6.5).
LEANTO = (13.0, 15.0, -6.65, -5.00, 5.25, 4.05)
# Rear low parts.
LOW_ROOF = (1.50, FLAT_U0, -10.60, -7.60, 2.28, 2.00)   # (u0,u1,v0,v1,h at v1, h at v0): p50 2.27 (v -8) .. 2.06 (v -10.5)
WEST_WALL = (W_FACE, 1.50, -12.40, -7.60, 3.10)          # lidar 3.0-3.3 at u 0.85-1.4 (+ DSM: the wall top fills the cell at u 1.5)
# Porch canopy (lidar 4.0-4.2 at u 27.5..28.75, v -8.4..-11.0).
CANOPY = (FRONT_U1, 28.80, -11.00, -8.30, 3.85, 4.15)

# Not modelled (NOTES.md): the red steel stair (v -11..-12.4) and the entry landing / basement well (facade pass);
#   the cars and sheds in the lot west of u 0.85 (h ~2.2); the south neighbour way/324870284.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


# Base: 0.3 m below the lowest bare-earth cell 1 m outside the east (S Craig) and west (lot) faces.
_g = [dem_at(*G(E_FACE + 1.0, v)) for v in (-0.6, -3, -6, -9, -12.2)] + \
     [dem_at(*G(W_FACE - 1.0, v)) for v in (-0.6, -3, -6, -9, -12.2)]
Z_GROUND_MIN = min(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)
hb = Z_BASE - H0

parent = bpy.data.collections.get(TOP)
if parent is None:
    parent = bpy.data.collections.new(TOP)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)

MATS = {
    "MAT_PaintWhite": ((0.80, 0.80, 0.78, 1), 0.7, 0.0),          # the house: white-painted brick
    "MAT_StoneBeige": ((0.62, 0.55, 0.44, 1), 0.85, 0.0),         # Ali Baba front: beige stone tiles
    "MAT_RoofShingleDark": ((0.16, 0.17, 0.18, 1), 0.9, 0.0),     # hipped roofs: dark grey asphalt shingle
    "MAT_RoofMembraneLight": ((0.62, 0.62, 0.60, 1), 0.85, 0.0),  # flat roofs (light grey / white membrane)
    "MAT_RoofMembraneDark": ((0.20, 0.20, 0.21, 1), 0.9, 0.0),    # rear flat block roof (dark)
    "MAT_BrickRed": ((0.36, 0.13, 0.09, 1), 0.9, 0.0),            # chimneys
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),           # rooftop units, vents
    "MAT_PaintRed": ((0.55, 0.08, 0.07, 1), 0.5, 0.2),            # porch canopy (red steel)
}
for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met

built = []


def finish(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [v.co.z for v in me.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def prism(name, poly, h0, top_fn, mats, side_mat=0, top_mat=0, bot_mat=0):
    """Closed solid over a CCW polygon (u, v); bottom at h0, top vertex heights top_fn(u, v) (planar if linear)."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v), Z(h0))) for u, v in poly]
    b = [bm.verts.new((*G(u, v), Z(top_fn(u, v)))) for u, v in poly]
    n = len(poly)
    f = bm.faces.new(a[::-1])
    f.material_index = bot_mat
    f = bm.faces.new(b)
    f.material_index = top_mat
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = side_mat
    return finish(name, bm, mats)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, h0, h1, mats, side_mat=0, top_mat=0):
    return prism(name, rect(u0, u1, v0, v1), h0, lambda u, v: h1, mats, side_mat, top_mat, side_mat)


def hip_roof(name, u0, u1, v0, v1, he, k, clip, mats, fascia=0.20):
    """Closed hipped-roof solid over the eave rectangle: soffit at he - fascia, fascia up to he, then four planes of
    slope k meeting in a ridge (along the longer axis), clipped flat at `clip` if lower than the ridge."""
    bm = bmesh.new()
    du, dv = u1 - u0, v1 - v0
    half = min(du, dv) / 2
    rise = min(k * half, clip - he)
    d = rise / k                                       # horizontal run from eave to the ridge / top
    corners = rect(u0, u1, v0, v1)
    s = [bm.verts.new((*G(u, v), Z(he - fascia))) for u, v in corners]
    e = [bm.verts.new((*G(u, v), Z(he))) for u, v in corners]
    t_rect = rect(u0 + d, u1 - d, v0 + d, v1 - d)
    if d >= half - 1e-6:                               # true ridge (no flat top)
        if du >= dv:
            vm = (v0 + v1) / 2
            r = [bm.verts.new((*G(u0 + half, vm), Z(he + rise))), bm.verts.new((*G(u1 - half, vm), Z(he + rise)))]
            tops = [r[0], r[1], r[1], r[0]]
        else:
            um = (u0 + u1) / 2
            r = [bm.verts.new((*G(um, v0 + half), Z(he + rise))), bm.verts.new((*G(um, v1 - half), Z(he + rise)))]
            tops = [r[0], r[0], r[1], r[1]]
        f = bm.faces.new(s[::-1]); f.material_index = 0
        for i in range(4):
            j = (i + 1) % 4
            f = bm.faces.new([s[i], s[j], e[j], e[i]]); f.material_index = 0
            q = [e[i], e[j], tops[j], tops[i]]
            uniq = []
            for vv in q:
                if vv not in uniq:
                    uniq.append(vv)
            f = bm.faces.new(uniq); f.material_index = 0
    else:
        t = [bm.verts.new((*G(u, v), Z(he + rise))) for u, v in t_rect]
        f = bm.faces.new(s[::-1]); f.material_index = 0
        for i in range(4):
            j = (i + 1) % 4
            f = bm.faces.new([s[i], s[j], e[j], e[i]]); f.material_index = 0
            f = bm.faces.new([e[i], e[j], t[j], t[i]]); f.material_index = 0
        f = bm.faces.new(t); f.material_index = 0
    return finish(name, bm, mats)


# ---- STRIP (Ali Baba): one closed prism, roof sloping W -> E to u 14 then level ----
def strip_top(u, v):
    if u >= STRIP_SLOPE_END:
        return STRIP_E_H
    return STRIP_W_H + (STRIP_E_H - STRIP_W_H) * (u - W_FACE) / (STRIP_SLOPE_END - W_FACE)


# Split at u 14 so each roof face is planar: west part (sloped) and east part (level).
STRIP_W_POLY = [(W_FACE, -7.60), (FLAT_U0, -7.60), (FLAT_U0, REAR_V1), (STRIP_SLOPE_END, REAR_V1),
                (STRIP_SLOPE_END, N_FACE), (W_FACE, N_FACE)]
STRIP_E_POLY = [(STRIP_SLOPE_END, REAR_V1), (FRONT_U0, REAR_V1), (FRONT_U0, FRONT_V1), (FRONT_U1, FRONT_V1),
                (FRONT_U1, -6.60), (E_FACE, -6.60), (E_FACE, N_FACE), (STRIP_SLOPE_END, N_FACE)]
prism("M_Strip_W", STRIP_W_POLY, hb, strip_top, ["MAT_PaintWhite", "MAT_RoofMembraneLight"], 0, 1, 0)
prism("M_Strip_E", STRIP_E_POLY, hb, strip_top, ["MAT_PaintWhite", "MAT_RoofMembraneLight"], 0, 1, 0)
box("M_FrontParapet", *FRONT_PARA[:4], STRIP_E_H - 0.1, FRONT_PARA[4], ["MAT_StoneBeige"])

# ---- HOUSE ----
box("M_House_Front", FRONT_U0, FRONT_U1, FRONT_V0, FRONT_V1, hb, FRONT_EAVE_H - 0.15, ["MAT_PaintWhite"])
box("M_House_RearWing", REAR_U0, FRONT_U0, FRONT_V0, REAR_V1, hb, REAR_EAVE_H - 0.15, ["MAT_PaintWhite"])
box("M_House_RearFlat", FLAT_U0, REAR_U0, FLAT_V0, REAR_V1, hb, FLAT_TOP,
    ["MAT_PaintWhite", "MAT_RoofMembraneDark"], 0, 1)
hip_roof("M_Roof_Front", FRONT_U0 - EAVE, FRONT_U1 + EAVE, FRONT_V0 - EAVE, FRONT_V1 + EAVE,
         FRONT_EAVE_H, FRONT_K, FRONT_CLIP, ["MAT_RoofShingleDark"])
_rear_half = ((REAR_V1 + EAVE) - (FRONT_V0 - EAVE)) / 2


def rear_roof(name, mats, u0, u_step, u1, v0, v_step, v1, he, k, fascia=0.20):
    """The rear wing's hipped roof as one closed solid, L-shaped in plan (review fix, Dec 2026): the full eave
    rectangle u0..u_step, v0..v1 (west hip, south / north slopes, 0.25 m eaves) and, east of u_step, a narrower
    part whose south eave is pulled in to v_step (inside the front block's south wall, under its roof) so it no
    longer shows as a ledge across the front block's frieze. The ridge (v mid, height he + k * half) runs on east to
    u1, where the roof ends in a vertical gable buried inside the front block / under the front roof. Soffit flat at
    he - fascia."""
    half = (v1 - v0) / 2
    vm = (v0 + v1) / 2
    hr = he + k * half
    hs = lambda v: he + k * (v - v0)                     # south slope plane
    zb = he - fascia
    bm = bmesh.new()
    V = lambda u, v, h: bm.verts.new((*G(u, v), Z(h)))
    outline = [(u0, v0), (u_step, v0), (u_step, v_step), (u1, v_step), (u1, v1), (u0, v1)]   # CCW from above
    top_h = [he, he, hs(v_step), hs(v_step), he, he]
    b = [V(u, v, zb) for u, v in outline]
    t = [V(u, v, h) for (u, v), h in zip(outline, top_h)]
    rw, re_ = V(u0 + half, vm, hr), V(u1, vm, hr)      # ridge ends (west hip apex, east gable apex)
    faces = [b[::-1]]                                    # soffit
    for i in range(6):
        j = (i + 1) % 6
        if i == 3:                                       # east gable: u1 from v_step to v1, through the ridge end
            faces.append([b[3], b[4], t[4], re_, t[3]])
        else:
            faces.append([b[i], b[j], t[j], t[i]])
    faces.append([t[0], t[1], t[2], t[3], re_, rw])      # south slope (stepped eave)
    faces.append([t[4], t[5], rw, re_])                  # north slope
    faces.append([t[5], t[0], rw])                       # west hip
    for f in faces:
        bm.faces.new(f).material_index = 0
    return finish(name, bm, mats)


# M_Roof_Rear: eave rectangle u 9.90..15.0, v -12.45..-6.40; east of the front block's west wall (u 15) its south eave
# steps in to v -12.0 (0.2 m inside the front wall); ridge h 9.35 along v -9.425 to the gable at u 20.
rear_roof("M_Roof_Rear", ["MAT_RoofShingleDark"], REAR_U0 - EAVE, FRONT_U0, 20.0, FRONT_V0 - EAVE, FRONT_V0 + 0.20,
          REAR_V1 + EAVE, REAR_EAVE_H, (REAR_RIDGE - REAR_EAVE_H) / _rear_half)
for nm, (u0, u1, v0, v1, h0, h1) in CHIMNEYS.items():
    box(nm, u0, u1, v0, v1, h0, h1, ["MAT_BrickRed"])

# ---- strip rooftop units, lean-to ----
for nm, (u0, u1, v0, v1, top) in UNITS.items():
    box(nm, u0, u1, v0, v1, strip_top(u0, v0) - 0.1, top, ["MAT_MetalGrey"])
lu0, lu1, lv0, lv1, lh_s, lh_n = LEANTO
prism("M_LeanTo", rect(lu0, lu1, lv0, lv1), strip_top(lu0, lv1) - 0.1,
      lambda u, v: lh_s + (lh_n - lh_s) * (v - lv0) / (lv1 - lv0), ["MAT_PaintWhite", "MAT_MetalGrey"], 0, 1, 0)

# ---- rear low parts ----
ru0, ru1, rv0, rv1, rh_n, rh_s = LOW_ROOF
prism("M_RearLowRoof", rect(ru0, ru1, rv0, rv1), hb,
      lambda u, v: rh_s + (rh_n - rh_s) * (v - rv0) / (rv1 - rv0), ["MAT_PaintWhite", "MAT_RoofMembraneLight"], 0, 1, 0)
box("M_WestWall", *WEST_WALL[:4], hb, WEST_WALL[4], ["MAT_PaintWhite"])

# ---- porch canopy ----
box("M_PorchCanopy", *CANOPY, ["MAT_PaintRed"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()

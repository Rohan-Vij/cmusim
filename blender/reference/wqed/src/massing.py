# WQED (4802 Fifth Ave / OSM way/544174673) massing for CMU Sim. Not CMU property (cmu:false): WQED owns the
# building on CMU land. Re-runnable; rebuilds WQED > WQED_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/wqed.blend \
#       --python blender/reference/wqed/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/wqed/ref.json with
# src/fit.py (roof grids, edge fits), src/box.py (window stats), src/dish.py (dish plane fits); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +1.30 deg (CCW) from world: u = x cos + y sin, v = -x sin + y cos,
#       so x = u cos - v sin, y = u sin + v cos. u runs east, v north (toward Fifth Ave). Every OSM edge is
#       axis-aligned in G to < 0.1 deg.
# Building: WQED studios, Paul Schweikher & Associates, built 1968-70. Tan precast-panel flat-roofed block on a
# slope (grade ~0 on the W parking lot, ~4 on Fifth Ave and the E drive, 3-7 along the S edge). One flat roof at
# 14.30 (parapet 14.65) over everything except two lower E blocks (10.95 and 12.78). The W elevation is four
# window-banded office pavilions split by three full-height open notches; the NE is the blank studio box with the
# Q / WQED logo; a narrow two-storey entrance slot on Fifth Ave between the studio box and the NW pavilion.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "wqed", "WQED", "WQED_MASSING"

TH = 1.30
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# Outer roof edges (fit.py edge, roof points z 13.5-16, per-1 m slice extremes, p50 [p10..p90]):
#   S face v 154.65 [154.53..155.92 (dish gap)]; N face v 225.20 [224.96..225.26]
#   W faces (one per pavilion, S->N): u 48.29, 48.25, 48.11, 48.06 (the lidar W face leans 0.2 m over 60 m; kept per pavilion)
#   E faces: u 96.14 [95.81..96.28] for v 154.65-169.9 (SE block); u 92.68 for v 169.9-173.9; u 89.89 for v 173.9-179.45;
#            u 89.80 [89.70..89.86] for v 200.1-225.2 (NE studio box).
# W notches (open to grade, nothing in the lidar below the roof but wall returns):
#   N1 v 166.71 .. 174.05, back wall u 60.13;  N2 v 186.21 .. 193.44, back wall u 60.06;
#   N3 v 205.70 .. 213.00, back wall u 54.00 (shallower; a low vestibule roof z 3-4.8 sits in it, see M_NotchVestibule).
# E side lower blocks (roof grids): block E11 roof 10.95 (p50, 920 pts), u 73.0 .. 85.35, v 179.45 .. 188.1;
#   block E13 roof 12.78 (p50, 1978 pts), u 69.5 .. 87.57, v 188.1 .. 200.1. The main roof wall rises to 14.7 on
#   their W and N/S sides (u 72.84, v 179.52, v 200.30 band tops 14.5-14.7).
# S face recess (open to the sky: no returns at all, DSM at grade 3.4): u 61.0 .. 64.6, v 154.65 .. 157.4, under
#   the S penthouse's S end (stair / service court in the S elevation).
# E shaft on the E13 block's E face (roof grid 'p' cells z 14.5): u 87.0 .. 88.6, v 190.4 .. 193.3, top 14.55.
# N entrance slot (Fifth Ave): roof z 10.21 (p50) at u 60.5 .. 64.5, v 222.3 .. 225.2 plus u 60.5 .. 62.0, v 220.2 .. 222.3.
U_W = [48.29, 48.25, 48.11, 48.06]
V_S, V_N = 154.65, 225.20
N1, N2, N3 = (166.71, 174.05, 60.13), (186.21, 193.44, 60.06), (205.70, 213.00, 54.00)
U_E_SE, V_SE_N = 96.14, 169.90
U_E_2, V_E_2 = 92.68, 173.90
U_E_3, V_E_3 = 89.89, 179.45
U_E11_W, U_E11_E, V_E11_N = 73.00, 85.35, 188.10
U_E13_W, U_E13_E, V_E13_N = 69.50, 87.57, 200.10
U_E_NE = 89.80
SLOT = (60.50, 64.50, 222.30, 62.00, 220.20)     # u0, u1, v0 (wide part), u_narrow, v_narrow
S_RECESS = (61.00, 64.60, 157.40)
E_SHAFT = (87.00, 88.60, 190.40, 193.30, 14.55)
Z_ROOF, Z_PARAPET, PARAPET_W = 14.30, 14.65, 0.35
Z_E11, Z_E13, Z_SLOT = 10.95, 12.78, 10.21

MAIN_RING = [
    (U_W[0], V_S), (S_RECESS[0], V_S), (S_RECESS[0], S_RECESS[2]), (S_RECESS[1], S_RECESS[2]), (S_RECESS[1], V_S),
    (U_E_SE, V_S), (U_E_SE, V_SE_N), (U_E_2, V_SE_N), (U_E_2, V_E_2), (U_E_3, V_E_2),
    (U_E_3, V_E_3), (U_E11_W, V_E_3), (U_E11_W, V_E11_N), (U_E13_W, V_E11_N), (U_E13_W, V_E13_N),
    (U_E_NE, V_E13_N), (U_E_NE, V_N), (SLOT[1], V_N), (SLOT[1], SLOT[2]), (SLOT[3], SLOT[2]), (SLOT[3], SLOT[4]),
    (SLOT[0], SLOT[4]), (SLOT[0], V_N), (U_W[3], V_N), (U_W[3], N3[1]), (N3[2], N3[1]), (N3[2], N3[0]),
    (U_W[2], N3[0]), (U_W[2], N2[1]), (N2[2], N2[1]), (N2[2], N2[0]), (U_W[1], N2[0]), (U_W[1], N1[1]),
    (N1[2], N1[1]), (N1[2], N1[0]), (U_W[0], N1[0]),
]
SLOT_RING = [(SLOT[0], SLOT[4]), (SLOT[3], SLOT[4]), (SLOT[3], SLOT[2]), (SLOT[1], SLOT[2]), (SLOT[1], V_N),
             (SLOT[0], V_N)]

# Rooftop (box.py on z bands above the roof, p1..p99 extents; tops p50):
#   P1 S penthouse        u 62.0..65.5, v 157.4..162.9, top 18.29 (two stubs to ~19.9 on its N edge, not modelled)
#   P2 mid penthouse      u 62.1..65.5, v 195.7..201.6, top 18.19
#   P3 mid penthouse E    u 65.5..68.7, v 195.6..206.0, top 17.58
#   P4 N stair tower      u 62.2..65.2, v 216.9..222.2, top 18.21 (seen above the Fifth Ave entrance slot)
#   P5 unit               u 61.1..63.6, v 183.0..188.0, top 16.73
#   P6 unit               u 65.7..69.2, v 189.8..195.5, top 16.82
#   B7 unit               u 72.2..75.6, v 175.1..177.6, top 16.21
#   B8 unit               u 63.0..67.7, v 203.4..205.0, top 15.42
#   B9 raised roof part   u 55.0..57.8, v 207.1..213.0, top 15.62 (NW pavilion, beside notch N3)
ROOF_BOXES = [
    ("M_PenthouseS", 62.0, 65.5, 157.4, 162.9, 18.29),
    ("M_PenthouseMid", 62.1, 65.5, 195.7, 201.6, 18.19),
    ("M_PenthouseMidE", 65.5, 68.7, 195.6, 206.0, 17.58),
    ("M_StairTowerN", 62.2, 65.2, 216.9, 222.2, 18.21),
    ("M_UnitP5", 61.1, 63.6, 183.0, 188.0, 16.73),
    ("M_UnitP6", 65.7, 69.2, 189.8, 195.5, 16.82),
    ("M_UnitB7", 72.2, 75.6, 175.1, 177.6, 16.21),
    ("M_UnitB8", 63.0, 67.7, 203.4, 205.0, 15.42),
    ("M_RaisedRoofNW", 55.0, 57.8, 207.1, 213.0, 15.62),
]
# Satellite dishes (dish.py: plane fit to the dish returns; all face SW at ~38 deg elevation, i.e. the geostationary arc):
#   D1 centre (56.48, 156.42, 18.79) normal (-0.422, -0.657, 0.625) r 3.22 (z max 21.53; overhangs the S parapet)
#   D2 centre (55.40, 177.65, 17.42) normal (-0.477, -0.654, 0.587) r 2.88 (z max 19.81)
#   D3 centre (76.97, 166.72, 17.46) normal (-0.447, -0.641, 0.624) r 2.76 (z max 19.70)
DISHES = [
    ("M_DishS", (56.48, 156.42, 18.79), (-0.422, -0.657, 0.625), 3.05),
    ("M_DishW", (55.40, 177.65, 17.42), (-0.477, -0.654, 0.587), 2.75),
    ("M_DishE", (76.97, 166.72, 17.46), (-0.447, -0.641, 0.624), 2.65),
]
# Notch N3 low vestibule (points z 3.1-4.8, p50 3.84): u 50.3 .. 54.0, v 205.7 .. 210.7.
VESTIBULE = (50.30, N3[2], N3[0], 210.70, 3.85)

# Not modelled (NOTES.md): tree crowns over the S and E edges (z to 32 at u 94-100, v < 159); the small skylight
# boxes on the SE roof; the Fifth Ave front-garden planting and the WQED monument sign; the sloped grade itself.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(ring, buf=1.5):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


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
    "MAT_PrecastTan": ((0.74, 0.66, 0.50, 1), 0.85, 0.0),       # tan precast wall panels (Street View 2016/2026)
    "MAT_RoofMembraneDark": ((0.17, 0.17, 0.18, 1), 0.85, 0.0),  # dark membrane with tan patches (imagery)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),         # rooftop units
    "MAT_WhiteMetal": ((0.85, 0.85, 0.83, 1), 0.5, 0.3),         # satellite dishes (white)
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


def add_mesh(name, verts, faces, mats, face_mats=None):
    """verts in world xyz; faces = vertex index loops; face_mats = material slot per face (default 0)."""
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in verts]
    for k, f in enumerate(faces):
        face = bm.faces.new([bv[i] for i in f])
        face.material_index = face_mats[k] if face_mats else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [p[2] for p in verts]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def prism(name, ring_uv, z0, z1, wall, top, bottom=None):
    """closed vertical prism over a (possibly concave) CCW ring in grid G; slot 0 walls, 1 top, 2 bottom."""
    n = len(ring_uv)
    verts = [(*G(u, v), z0) for u, v in ring_uv] + [(*G(u, v), z1) for u, v in ring_uv]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, top, bottom or wall], fm)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall="MAT_MetalPanel", top="MAT_MetalPanel"):
    return prism(name, rect(u0, u1, v0, v1), z0, z1, wall, top)


def inset(ring, d):
    """offset a CCW orthogonal ring inward by d (edge lines shifted left of travel, re-intersected)."""
    n = len(ring)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L          # left normal = inward for CCW
        lines.append(((x1 + nx * d, y1 + ny * d), (x2 - x1, y2 - y1)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        if abs(den) < 1e-9:                              # collinear neighbours: keep the shifted point
            out.append((q[0], q[1]))
            continue
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


def ring_wall(name, outer, d, z0, z1, mat):
    """closed parapet ring: outer ring, inward offset by d, from z0 to z1."""
    inner = inset(outer, d)
    n = len(outer)
    V = ([(*G(u, v), z0) for u, v in outer] + [(*G(u, v), z1) for u, v in outer] +
         [(*G(u, v), z0) for u, v in inner] + [(*G(u, v), z1) for u, v in inner])
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append([o0 + i, o0 + j, o1 + j, o1 + i])      # outer face
        F.append([i0 + j, i0 + i, i1 + i, i1 + j])      # inner face
        F.append([o1 + i, o1 + j, i1 + j, i1 + i])      # top
        F.append([o0 + j, o0 + i, i0 + i, i0 + j])      # bottom
    return add_mesh(name, V, F, [mat])


def dish(name, centre_uvz, normal_uvz, r, z_roof, seg=16, thick=0.35):
    """closed tilted disc (dish face) on a square post down to the roof; normal given in grid G."""
    cu, cv, cz = centre_uvz
    nu, nv, nz = normal_uvz
    L = math.sqrt(nu * nu + nv * nv + nz * nz)
    nu, nv, nz = nu / L, nv / L, nz / L
    # in-plane basis: a = horizontal, b = n x a
    au, av = -nv, nu
    la = math.hypot(au, av)
    au, av, az_ = au / la, av / la, 0.0
    bu, bv, bz = nv * az_ - nz * av, nz * au - nu * az_, nu * av - nv * au
    front, back = [], []
    for k in range(seg):
        t = 2 * math.pi * k / seg
        pu = cu + r * (math.cos(t) * au + math.sin(t) * bu)
        pv = cv + r * (math.cos(t) * av + math.sin(t) * bv)
        pz = cz + r * (math.cos(t) * az_ + math.sin(t) * bz)
        front.append((pu, pv, pz))
        back.append((pu - nu * thick, pv - nv * thick, pz - nz * thick))
    V = [(*G(u, v), z) for u, v, z in front] + [(*G(u, v), z) for u, v, z in back]
    F = [list(range(seg)), list(range(2 * seg - 1, seg - 1, -1))]
    for k in range(seg):
        j = (k + 1) % seg
        F.append([k, seg + k, seg + j, j])
    add_mesh(name, V, F, ["MAT_WhiteMetal"])
    # post: 0.5 m square from the roof up to just behind the dish centre
    pu, pv, pz = cu - nu * thick * 2, cv - nv * thick * 2, cz - nz * thick * 2
    box(name + "Post", pu - 0.25, pu + 0.25, pv - 0.25, pv + 0.25, z_roof - 0.1, pz, "MAT_MetalPanel", "MAT_MetalPanel")


z_ground = ground_min([G(u, v) for u, v in MAIN_RING]) - 1.0

prism("M_Main", MAIN_RING, z_ground, Z_ROOF, "MAT_PrecastTan", "MAT_RoofMembraneDark")
ring_wall("M_Parapet", MAIN_RING, PARAPET_W, Z_ROOF - 0.10, Z_PARAPET, "MAT_PrecastTan")
prism("M_EastLow11", rect(U_E11_W, U_E11_E, V_E_3, V_E11_N), z_ground, Z_E11, "MAT_PrecastTan", "MAT_RoofMembraneDark")
prism("M_EastLow13", rect(U_E13_W, U_E13_E, V_E11_N, V_E13_N), z_ground, Z_E13, "MAT_PrecastTan",
      "MAT_RoofMembraneDark")
prism("M_EntrySlotN", SLOT_RING, z_ground, Z_SLOT, "MAT_PrecastTan", "MAT_RoofMembraneDark")
eu0, eu1, ev0, ev1, ez = E_SHAFT
prism("M_EastShaft", rect(eu0, eu1, ev0, ev1), z_ground, ez, "MAT_PrecastTan", "MAT_RoofMembraneDark")
vu0, vu1, vv0, vv1, vz = VESTIBULE
prism("M_NotchVestibule", rect(vu0, vu1, vv0, vv1), z_ground, vz, "MAT_PrecastTan", "MAT_RoofMembraneDark")

for nm, u0, u1, v0, v1, zt in ROOF_BOXES:
    wall = "MAT_PrecastTan" if nm.startswith(("M_Penthouse", "M_Stair", "M_Raised")) else "MAT_MetalPanel"
    top = "MAT_RoofMembraneDark" if wall == "MAT_PrecastTan" else "MAT_MetalPanel"
    box(nm, u0, u1, v0, v1, Z_ROOF - 0.1, zt, wall, top)
for nm, cen, nrm, r in DISHES:
    dish(nm, cen, nrm, r, Z_ROOF)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()

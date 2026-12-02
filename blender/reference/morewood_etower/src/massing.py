"""Morewood E-Tower massing (PASS 1). Re-runnable; run in background Blender:

    blender -b blender/morewood_etower.blend --python blender/reference/morewood_etower/src/massing.py

Rebuilds collection MOREWOOD_ETOWER > MOREWOOD_ETOWER_MASSING from the numbers below and saves the .blend.
Plan numbers are in the building grid frame G: u along TH = -24.0 deg (CCW from east, i.e. ESE, parallel to
the long bar), v = 90 deg further (NNE, towards Morewood Gardens):
    x = u cos TH - v sin TH,   y = u sin TH + v cos TH.
Every number comes from the 2024 USGS lidar (src/lidar_probe.py, src/edges.py, src/edgefit.py: raw points
rotated into G, outermost roof returns per 1 m strip, roof levels from point medians). The OSM outline sits
~0.3-0.6 m west (-u) and ~0.7-0.9 m north (+v) of the lidar edges; the lidar wins.

Building: 7-storey red-brick slab (cream window bays) on flat grade (DEM 10.5-10.75), an L in plan:
  * M_Bar       - the long bar (u 139.7-188.25), roof deck 30.93, 0.9 m parapet (top 31.87; facade detail).
                  The middle/east stretch u 163.8-183.1 is 0.4-0.6 m deeper on both long faces (lidar edges
                  73.85 / 87.62 vs 74.45 / 87.30) -> M_BarMid; the east end bay is v 74.3-87.1 -> M_BarEast.
  * M_Leg       - wing running SSW toward Forbes Ave from the west half of the bar (u 147.35-160.65, to v 62.4;
                  walls per the fix pass, the 31.0 cornice reaches 147.0 / 160.95 in facades.py).
  * M_LegBay    - narrower projecting bay on the leg's Forbes face (u 152.6-159.9, v 60.1-62.4), deck 30.7-31.0
                  with no parapet (top 31.05).
  * M_Penthouse - brick mechanical/elevator penthouse flush with the north wall over the west half
                  (u 149.9-160.4, v 78.0-87.3), deck 35.65, rim 36.0; elevator overrun box to 36.5.
  * two small roof vents.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/morewood_etower/ref.json"
TH = -24.0
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL, MCOLL = "MOREWOOD_ETOWER", "MOREWOOD_ETOWER_MASSING"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rect(u0, u1, v0, v1):
    return [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]


def poly(pts):
    return [W(u, v) for u, v in pts]


Z_DECK = 30.95      # main roof deck (lidar median 30.93); parapet top 31.87 is facade detail
Z_BAY = 31.05       # leg's Forbes bay: flat top 30.7-31.1, no parapet
Z_PH = 35.75        # penthouse deck 35.65, rim 36.0

# main body: bar west part + leg as one L-shaped prism (G frame, CCW)
U_W, U_E = 139.7, 188.25
V_S, V_N = 74.45, 87.30
# Leg side walls: wall returns peak at u 147.25-147.50 / 160.50-160.75 in every height band (REVIEW #6); the
# 147.0 / 160.95 edge is the 31.0 cornice/ledge, built by facades.py.
LEG_W, LEG_E, LEG_S = 147.35, 160.65, 62.4
MAIN = [(U_W, V_S), (LEG_W, V_S), (LEG_W, LEG_S), (LEG_E, LEG_S), (LEG_E, V_S), (163.8, V_S),
        (163.8, V_N), (U_W, V_N)]

BOXES = [
    # name, (u0, u1, v0, v1), top, wall, roof
    ("M_BarMid", (163.8, 183.1, 74.05, 87.45), Z_DECK, "MAT_BrickRed", "MAT_RoofMembrane"),
    ("M_BarEast", (183.1, U_E, 74.30, 87.10), Z_DECK, "MAT_BrickRed", "MAT_RoofMembrane"),
    ("M_LegBay", (152.6, 159.9, 60.1, LEG_S + 0.05), Z_BAY, "MAT_BrickRed", "MAT_RoofMembrane"),
]

# rooftop: name, (u0, u1, v0, v1), base, top, wall
ROOFTOP = [
    ("M_Penthouse", (149.9, 160.4, 78.0, 87.3), Z_DECK, Z_PH, "MAT_BrickRed"),
    ("M_ElevOverrun", (154.7, 158.4, 78.0, 80.0), Z_PH, 36.45, "MAT_BrickRed"),   # lidar u 154.7-158.4 (REVIEW #5)
    ("M_VentBar", (172.0, 173.0, 80.0, 81.0), Z_DECK, 32.10, "MAT_MetalPanel"),
    ("M_VentLeg", (153.4, 154.8, 70.8, 71.95), Z_DECK, 32.05, "MAT_MetalPanel"),   # REVIEW #10
]

MATS = {
    "MAT_BrickRed": (0.45, 0.20, 0.15, 1),       # dark red-brown brick (imagery)
    "MAT_Trim": (0.86, 0.84, 0.78, 1),           # cream window-bay panels (facade pass)
    "MAT_RoofMembrane": (0.62, 0.62, 0.60, 1),   # grey membrane roofs
    "MAT_MetalPanel": (0.62, 0.64, 0.66, 1),
}

# ---------------------------------------------------------------------------------------------
ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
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
    for j in range(int((min(ys) - buf - Y0) / CELL), int((max(ys) + buf - Y0) / CELL) + 2):
        for i in range(int((min(xs) - buf - X0) / CELL), int((max(xs) + buf - X0) / CELL) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * CELL, Y0 + j * CELL
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


parent = bpy.data.collections.get(COLL)
if parent is None:
    parent = bpy.data.collections.new(COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(MCOLL)
if coll is None:
    coll = bpy.data.collections.new(MCOLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85
        if n == "MAT_MetalPanel":
            bsdf.inputs["Metallic"].default_value = 0.5


def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def make_obj(name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def prism(name, ring, z0, z1, wall, roof=None):
    ring = list(ring)
    if signed_area(ring) < 0:
        ring = ring[::-1]
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    top = [bm.verts.new((x, y, z1)) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    mats = [wall] + ([roof] if roof and roof != wall else [])
    if roof and roof != wall:
        ft.material_index = 1
    ob = make_obj(name, bm, mats)
    ob["ground"] = round(z0 + 1.0, 2)
    return ob


built = []
ring = poly(MAIN)
z0 = ground_min(ring) - 1.0
prism("M_Main", ring, z0, Z_DECK, "MAT_BrickRed", "MAT_RoofMembrane")
built.append(("M_Main", round(z0, 2), Z_DECK))
for name, (u0, u1, v0, v1), top, wall, roof in BOXES:
    r = rect(u0, u1, v0, v1)
    z0 = ground_min(r) - 1.0
    prism(name, r, z0, top, wall, roof)
    built.append((name, round(z0, 2), top))
for name, (u0, u1, v0, v1), zb, zt, wall in ROOFTOP:
    prism(name, rect(u0, u1, v0, v1), zb - 0.05, zt, wall, "MAT_RoofMembrane" if wall == "MAT_BrickRed" else None)
    built.append((name, zb, zt))

# Breezeway to Morewood Gardens (REVIEW #8, fix pass). ref.json holds only returns > 1.5 m above bare earth, so
# the return-free strips along the N wall (u 138-151 and 157-163, v 87.5-90) are open ground, not a glazed roof.
# The one structure that bridges the gap is a smooth (std 0.1) roof at u 152.3-156.0 that slopes from 19.2 at
# the N wall (v 87.5) to 18.25 at v 89.5 and runs on into Gardens' Podium_South (17.6-17.8 from v 90). It ends
# at v 89.6 here; Gardens' massing starts at about v 88.4 in this frame (its v 89.2, TH -24.3), so the two overlap.
BZ_U0, BZ_U1, BZ_V0, BZ_V1 = 152.3, 156.0, V_N - 0.05, 89.6
BZ_ZN, BZ_ZS = 19.30, 18.20          # roof at the E-Tower wall / at the far end


def sloped_prism(name, u0, u1, v0, v1, z0, zt0, zt1, wall, roof):
    bm = bmesh.new()
    pts = [(u0, v0, zt0), (u1, v0, zt0), (u1, v1, zt1), (u0, v1, zt1)]
    bot = [bm.verts.new((*W(u, v), z0)) for u, v, _ in pts]
    top = [bm.verts.new((*W(u, v), z)) for u, v, z in pts]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(top)
    ft.material_index = 1
    for i in range(4):
        bm.faces.new((bot[i], bot[(i + 1) % 4], top[(i + 1) % 4], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = make_obj(name, bm, [wall, roof])
    ob["ground"] = round(z0 + 1.0, 2)
    return ob


z0 = ground_min(rect(BZ_U0, BZ_U1, BZ_V0, BZ_V1)) - 1.0
sloped_prism("M_Breezeway", BZ_U0, BZ_U1, BZ_V0, BZ_V1, z0, BZ_ZN, BZ_ZS, "MAT_BrickRed", "MAT_RoofMembrane")
built.append(("M_Breezeway", round(z0, 2), (BZ_ZN, BZ_ZS)))


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (object space; massing objects sit at the identity transform)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


for o in coll.objects:
    box_uv(o.data)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print("MASSING built", len(coll.objects), "objects", tris, "tris")
for b in built:
    print("  ", b)
bpy.ops.wm.save_mainfile()

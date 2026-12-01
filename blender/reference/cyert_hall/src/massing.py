"""Cyert Hall massing (PASS 1). Re-runnable; run in background Blender:

    blender -b blender/cyert_hall.blend --python blender/reference/cyert_hall/src/massing.py

Rebuilds collection CYERT_HALL > CYERT_HALL_MASSING from the numbers below and saves the .blend.
All plan numbers are in the building grid frame G: u along TH = -15.06 deg (CCW from east, i.e. ESE),
v = 90 deg further (NNE, towards Forbes Ave):  x = u cos TH - v sin TH,  y = u sin TH + v cos TH.
Every number comes from the 2024 USGS lidar (src/lidar_probe.py, raw points rotated into G): wall lines from
roof-edge point profiles at 0.5 m, roof levels from point medians. The OSM outline is ~0.8 m east (+u) and,
on the stepped north front, ~1 m south (-v) of the lidar edges; the lidar wins.

Building (1983, ex University Computing Center): a dark-glass curtain-wall box on a sloping site (grade
16.5 at the east end, 8.5 at the west end).
  * M_Main      - the two-level core, flat roof deck 24.85 (parapet 25.1). Stepped plan (steps at u 131.6, ~150).
  * low ring    - roof deck 20.75 (outer parapet / curved glass eave 21.0-21.7): the stepped (sawtooth) glass bays
                  on the Forbes front, the west wing over the service base, two south bays.
  * M_EastStrip - east edge strip, deck 20.45 (parapet 21.0), with a 2.3 m rooftop monitor.
  * rooftop     - two long skylight monitors, two square stair/equipment boxes, one HVAC unit.
  * M_SWEnclosure - dark louvred service box (2.5 m) on the west wing's south end (Street View).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/cyert_hall/ref.json"
TH = -15.06
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
COLL, MCOLL = "CYERT_HALL", "CYERT_HALL_MASSING"


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rect(u0, u1, v0, v1):
    return [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]


def poly(pts):
    return [W(u, v) for u, v in pts]


Z_MAIN = 24.90      # main deck 24.85, parapet 25.1 -> massing top
Z_LOW = 20.78       # low ring deck 20.75 (parapet / glass eave 21.0+ is facade detail)
Z_EAST = 20.50      # east strip deck 20.45

# ---------------------------------------------------------------------------------------------
# main core: stepped plan (G frame, CCW).  West wall u 122.3; north v -33.8 / -31.2 / -25.0;
# south v -53.6 / -56.4 / -62.6; east wall u 169.3.
MAIN = [(122.3, -53.6), (131.6, -53.6), (131.6, -56.4), (149.5, -56.4), (149.5, -62.6), (169.3, -62.6),
        (169.3, -25.0), (150.0, -25.0), (150.0, -31.2), (131.6, -31.2), (131.6, -33.8), (122.3, -33.8)]

# low volumes: name, (u0, u1, v0, v1), top
LOW = [
    # west wing over the service base (glass box with rounded corners on a split-face block plinth)
    ("M_WestWing", (113.3, 122.3, -53.6, -34.3), 20.85),
    # Forbes-front sawtooth glass bays, west -> east (each steps ~3 m north of the previous one)
    ("M_NorthBay1", (122.3, 131.6, -33.8, -30.7), Z_LOW),
    ("M_NorthBay2", (131.6, 140.8, -31.2, -27.6), Z_LOW),
    ("M_NorthBay3", (140.8, 150.0, -31.2, -24.3), Z_LOW),
    ("M_NorthBay4", (150.0, 158.8, -25.0, -21.8), Z_LOW),
    ("M_NorthBay5", (158.8, 169.3, -25.0, -18.8), Z_LOW),
    # south side low bays (glass with curved top edge, 2017 Street View)
    ("M_SouthBayW", (122.3, 131.6, -56.7, -53.6), Z_LOW),
    ("M_SouthBayE", (140.3, 149.5, -62.6, -56.4), Z_LOW),
    # east strip along the Purnell/Warner side, slightly lower deck
    ("M_EastStrip", (169.3, 173.9, -65.5, -24.8), Z_EAST),
]

# service enclosure at the SW (lidar flat top 13.25, u 115.5-122, v -56.3..-53.9)
ENCL = ("M_SWEnclosure", (115.5, 122.3, -56.4, -53.6), 13.25)

# NE entrance canopy over the Forbes-side entry at the east strip's north end (flat lidar surface 16.3, std < 0.1,
# u 169.4-174.4, v -23.3..-19.6; Street View 2024 shows steps + ramp up from Forbes into a recessed entry here).
# Built as a 0.5 m slab, not a solid: grade under it is ~12.4-13.5 (Forbes sidewalk + steps).
CANOPY = ("M_NECanopy", (169.3, 174.3, -24.8, -19.8), 15.85, 16.35)

# rooftop elements: name, (u0, u1, v0, v1), base, top, material
ROOFTOP = [
    ("M_RoofBoxW", (134.3, 138.8, -46.2, -41.6), Z_MAIN, 27.20, "MAT_MetalPanel"),
    ("M_SkylightMonitorW", (142.3, 145.9, -50.2, -40.8), Z_MAIN, 26.95, "MAT_MetalPanel"),
    ("M_SkylightMonitorE", (149.8, 153.3, -50.2, -37.8), Z_MAIN, 27.15, "MAT_MetalPanel"),
    ("M_RoofBoxE", (157.3, 161.3, -46.2, -41.6), Z_MAIN, 27.20, "MAT_MetalPanel"),
    ("M_HVAC", (154.3, 159.3, -56.3, -53.3), Z_MAIN, 27.95, "MAT_MetalPanel"),
    ("M_EastMonitor", (171.3, 172.8, -50.2, -37.7), Z_EAST, 22.75, "MAT_MetalPanel"),
]

MATS = {
    "MAT_GlassDark": (0.10, 0.13, 0.16, 1),      # dark reflective curtain wall (the whole envelope above the plinth)
    "MAT_RoofMembrane": (0.62, 0.62, 0.60, 1),   # grey ballasted / membrane roofs (imagery)
    "MAT_MetalPanel": (0.62, 0.64, 0.66, 1),
    "MAT_SplitFaceBlock": (0.62, 0.55, 0.45, 1), # tan split-face block base (west / service side)
    "MAT_MetalLouvre": (0.20, 0.21, 0.22, 1),    # dark grey louvred enclosure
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
        bsdf.inputs["Roughness"].default_value = 0.08 if "Glass" in n else 0.85
        if n in ("MAT_GlassDark", "MAT_MetalPanel", "MAT_MetalLouvre"):
            bsdf.inputs["Metallic"].default_value = 0.6 if "Glass" in n else 0.5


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
prism("M_Main", ring, z0, Z_MAIN, "MAT_GlassDark", "MAT_RoofMembrane")
built.append(("M_Main", round(z0, 2), Z_MAIN))
for name, (u0, u1, v0, v1), top in LOW:
    r = rect(u0, u1, v0, v1)
    z0 = ground_min(r) - 1.0
    prism(name, r, z0, top, "MAT_GlassDark", "MAT_RoofMembrane")
    built.append((name, round(z0, 2), top))
name, (u0, u1, v0, v1), top = ENCL
r = rect(u0, u1, v0, v1)
z0 = ground_min(r) - 1.0
prism(name, r, z0, top, "MAT_MetalLouvre", "MAT_RoofMembrane")
built.append((name, round(z0, 2), top))
name, (u0, u1, v0, v1), zb, zt = CANOPY
prism(name, rect(u0, u1, v0, v1), zb, zt, "MAT_MetalPanel")
built.append((name, zb, zt))
for name, (u0, u1, v0, v1), zb, zt, mat in ROOFTOP:
    prism(name, rect(u0, u1, v0, v1), zb - 0.05, zt, mat)
    built.append((name, zb, zt))

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print("MASSING built", len(coll.objects), "objects", tris, "tris")
for b in built:
    print("  ", b)
bpy.ops.wm.save_mainfile()

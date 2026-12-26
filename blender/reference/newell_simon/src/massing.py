"""Newell-Simon Hall massing (PASS 1). Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/newell_simon.blend \
        --python blender/reference/newell_simon/src/massing.py

Rebuilds collection NEWELL_SIMON > NEWELL_SIMON_MASSING from the numbers below and saves the .blend.

Plan numbers are in the building grid frame G: u along TH = -15.6 deg (i.e. 15.6 deg clockwise from east),
v = 90 deg further (x = u cos TH - v sin TH, y = u sin TH + v cos TH). Every number comes from the 2024 USGS
3DEP lidar points in ref.json (see NOTES.md and src/lidar_check.py):
  * roof planes: robust plane fits to the raw points (MAD ~0.02 m); every hip slope is 0.50 (6:12, 26.6 deg)
  * eave edges: where those planes cross the eave height (13.90 north bar / 13.85 south bar)
  * wall faces: vertical-wall point clusters; the eaves overhang the walls by 1.65 m on every measured face
The plan is two parallel hipped bars (the former Bureau of Mines Buildings C and D, north and south), joined by a
hipped N-S cross wing and by two flat-roofed infills, plus the enclosed bridge to Wean Hall (south) and the
skybridge to the Gates Center (east).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(__file__).resolve().parents[4]        # the checkout this script lives in
REF = ROOT / "blender/reference/newell_simon/ref.json"
TOP, COLL = "NEWELL_SIMON", "NEWELL_SIMON_MASSING"
TH = -15.6
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
K = 0.50           # roof pitch (rise / run) of every hipped roof
OVH = 1.65         # eave overhang beyond the wall face
FASCIA = 0.35      # eave fascia depth: roof solids start this far below the eave edge


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rect(u0, u1, v0, v1):
    return [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]


# ---------------------------------------------------------------------------------------------
# Hipped blocks: eave rectangle (u0,u1,v0,v1) at eave height ze, walls = eave rect inset by OVH unless given.
#   North bar (Bureau of Mines Building C): ridge 18.95-19.0 along u at v -164.0, hips to u 2.55 / 73.35.
#   N pavilions: the bar's two ends project 3.95 m north (eave -149.85); their ridges run N-S at u 12.65 / 63.25
#   and meet the bar ridge at the same height, so from the north they read as two hipped end pavilions.
#   South bar (Building D): wider (eave span 23.37 m) and taller, ridge 19.69 along u at v -191.94.
HIPS = [
    dict(name="M_NorthBar", eave=(2.55, 73.35, -174.20, -153.80), ze=13.90),
    dict(name="M_NorthPavilionW", eave=(2.55, 22.75, -174.20, -149.85), ze=13.90),
    dict(name="M_NorthPavilionE", eave=(53.15, 73.35, -174.20, -149.85), ze=13.90),
    dict(name="M_SouthBar", eave=(8.65, 73.40, -203.62, -180.25), ze=13.85),
]
# N-S cross wing between the bars: one ridge along v at u 29.6 (z 18.97, = the north bar ridge), slopes 0.5 each
# side; its roof is cut by the lower infill roofs at u 23.9 (W, z 16.1) and u 37.9 (E, z 14.8). The ridge runs from
# the north bar ridge into the south bar's north slope. Built ground -> roof (no overhang: both sides are infill).
CROSS = dict(name="M_CrossWing", u=(23.9, 37.9), v=(-191.0, -164.0), ur=29.6, zr=18.97)
# Flat-roofed infills between the bars (new construction of the 1999-2001 Newell-Simon project)
FLAT = [
    # west infill: red-brown membrane roof 13.85 behind a glass west wall at u 11.0; a 2.6 m strip at 12.95 along the
    # cross wing's west wall (lower roof / gutter walk; lidar points p90 12.94)
    dict(name="M_InfillWest", poly=rect(11.0, 21.3, -181.9, -172.55), top=13.85, wall="MAT_BuffBrick",
         roofmat="MAT_RoofMembraneRed"),
    dict(name="M_InfillWest_Strip", poly=rect(21.3, 23.9, -181.9, -172.55), top=12.95,
         wall="MAT_BuffBrick", roofmat="MAT_RoofMembrane"),
    # east infill: roof 14.25 with a glazed barrel skylight (facade pass); roof slab overhangs to the eave line u 73.3
    dict(name="M_InfillEast", poly=rect(37.9, 71.70, -181.9, -172.55), top=13.90, wall="MAT_BuffBrick"),
    dict(name="M_InfillEast_Roof", poly=rect(37.9, 73.30, -179.6, -174.6), top=14.25, base=13.55,
         wall="MAT_MetalPanel", roofmat="MAT_RoofMembrane"),
]
# Barrel-roofed elements (half-width a in u, spring zs -> crown zr, elliptical section), built from z0:
BARRELS = [
    # lunette dormer over the north entrance (green copper, glazed half-round end facing north)
    dict(name="M_DormerNorth", u=(33.8, 41.4), v=(-159.7, -153.6), zs=15.6, zr=16.85, z0=13.4),
    # where the Wean bridge meets the south bar: the bridge vault continues up the south roof as a dormer
    dict(name="M_DormerBridge", u=(39.2, 47.6), v=(-204.3, -196.2), zs=15.9, zr=17.55, z0=13.4),
    # enclosed pedestrian bridge to Wean Hall (2001): barrel roof crown 13.45, 5.2 m wide; ends at Wean's north face.
    # Underside not visible in the lidar: 8.95 assumed (one storey, ~4.5 m outside height)
    dict(name="M_BridgeWean", u=(40.8, 46.0), v=(-228.6, -201.95), zs=12.70, zr=13.45, z0=8.95,
         wall="MAT_Glass", roof="MAT_CopperRoof"),
]
# Gates Center skybridge (east): flat roof 14.05, underside ~9.0 (lidar), 4.2 m wide, from the NSH east wall to the
# Gates lower roof at u 85.8 (x 34.6). Glass + white frame in imagery.
LINK = dict(name="M_SkybridgeGates", poly=rect(71.70, 85.8, -171.2, -167.0), z0=9.0, top=14.05)
# North entrance canopy (lidar flat at 8.6 in front of the glazed entrance bay)
CANOPY = dict(name="M_CanopyNorth", poly=rect(35.5, 43.5, -155.45, -152.3), z0=8.15, top=8.6)
# Rooftop exhaust stacks (silver cylinders, ~2 m dia) auto-extracted from lidar points > 1 m above the roof planes
STACKS = [((38.0, -169.85), 18.71), ((41.3, -169.85), 18.70),
          ((39.0, -185.0), 18.80), ((42.6, -185.0), 18.80), ((46.35, -185.0), 18.80), ((50.0, -185.0), 18.80)]
STACK_R = 1.0
VENTS = [dict(name="M_RoofVent_PavW", r=(19.5, 20.5, -159.6, -158.5), z0=16.3, top=17.87)]

MATS = {
    "MAT_BuffBrick": ((0.80, 0.72, 0.56, 1), 0.85, 0.0),        # same buff brick as Hamburg Hall (Bureau of Mines)
    "MAT_CopperRoof": ((0.30, 0.55, 0.47, 1), 0.45, 0.5),       # green standing-seam metal roofs
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.8, 0.0),
    "MAT_RoofMembraneRed": ((0.55, 0.30, 0.24, 1), 0.8, 0.0),   # west infill roof (red-brown in imagery)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),
    "MAT_Glass": ((0.10, 0.14, 0.18, 1), 0.08, 0.25),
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
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met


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
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    return ob


def hull(name, pts, mats, top_mat_index=None, zcut=None):
    """Convex hull of pts; faces whose normal points up get top_mat_index (roof), the rest index 0."""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.001, verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if top_mat_index is not None:
        for f in bm.faces:
            f.normal_update()
            if f.normal.z > 0.2:
                f.material_index = top_mat_index
    return make_obj(name, bm, mats)


def hip_roof(name, u0, u1, v0, v1, ze):
    """Convex hipped roof solid over the eave rectangle: fascia ze-FASCIA..ze, then pitch K to the ridge."""
    zb = ze - FASCIA
    pts = []
    for u in (u0, u1):
        for v in (v0, v1):
            pts += [(*W(u, v), zb), (*W(u, v), ze)]
    hu, hv = (u1 - u0) / 2, (v1 - v0) / 2
    vm, um = (v0 + v1) / 2, (u0 + u1) / 2
    if hu >= hv:
        zr = ze + K * hv
        pts += [(*W(u0 + hv, vm), zr), (*W(u1 - hv, vm), zr)]
    else:
        zr = ze + K * hu
        pts += [(*W(um, v0 + hu), zr), (*W(um, v1 - hu), zr)]
    ob = hull(name, pts, ["MAT_CopperRoof"])
    ob["z_base"], ob["z_top"] = round(zb, 2), round(zr, 2)
    return zr


built = []
for b in HIPS:
    u0, u1, v0, v1 = b["eave"]
    wall = b.get("wall", (u0 + OVH, u1 - OVH, v0 + OVH, v1 - OVH))
    ring = rect(*wall)
    z0 = ground_min(ring) - 1.0
    prism(b["name"], ring, z0, b["ze"] - FASCIA + 0.01, "MAT_BuffBrick")
    zr = hip_roof(b["name"] + "_Roof", u0, u1, v0, v1, b["ze"])
    built.append((b["name"], "walls u %.2f..%.2f v %.2f..%.2f" % wall, round(z0, 2), b["ze"], round(zr, 2)))

# cross wing: one convex solid, ground -> roof
c = CROSS
z0 = ground_min(rect(c["u"][0], c["u"][1], c["v"][0], c["v"][1])) - 1.0
pts = []
for u in c["u"]:
    zt = c["zr"] - K * abs(u - c["ur"])
    for v in c["v"]:
        pts += [(*W(u, v), z0), (*W(u, v), zt)]
for v in c["v"]:
    pts.append((*W(c["ur"], v), c["zr"]))
hull(c["name"], pts, ["MAT_BuffBrick", "MAT_CopperRoof"], top_mat_index=1)
built.append((c["name"], round(z0, 2), c["zr"]))

for f in FLAT:
    z0 = f.get("base", None)
    z0 = ground_min(f["poly"]) - 1.0 if z0 is None else z0
    prism(f["name"], f["poly"], z0, f["top"], f["wall"], f.get("roofmat"))
    built.append((f["name"], round(z0, 2), f["top"]))

# barrels: prism z0 -> spring, plus an elliptical vault (10 segments) along v
SEG = 10
for b in BARRELS:
    u0, u1 = b["u"]
    v0, v1 = b["v"]
    a, um = (u1 - u0) / 2, (u0 + u1) / 2
    prof = [(u1, b["z0"])] + [(um + a * math.cos(math.pi * i / SEG), b["zs"] + (b["zr"] - b["zs"]) * math.sin(math.pi * i / SEG))
                              for i in range(SEG + 1)] + [(u0, b["z0"])]
    bm = bmesh.new()
    va = [bm.verts.new((*W(u, v0), z)) for u, z in prof]
    vb = [bm.verts.new((*W(u, v1), z)) for u, z in prof]
    n = len(prof)
    bm.faces.new(va)
    bm.faces.new(vb[::-1])
    for i in range(n):
        f = bm.faces.new((va[i], va[(i + 1) % n], vb[(i + 1) % n], vb[i]))
        # vault faces (between profile points 1..SEG+1) are roof, the rest walls/floor
        f.material_index = 1 if 1 <= i <= SEG else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = make_obj(b["name"], bm, [b.get("wall", "MAT_Glass"), b.get("roof", "MAT_CopperRoof")])
    ob["z_base"], ob["z_top"] = b["z0"], b["zr"]
    built.append((b["name"], b["z0"], b["zr"]))

prism(LINK["name"], LINK["poly"], LINK["z0"], LINK["top"], "MAT_Glass", "MAT_RoofMembrane")
prism(CANOPY["name"], CANOPY["poly"], CANOPY["z0"], CANOPY["top"], "MAT_MetalPanel")
for i, ((u, v), top) in enumerate(STACKS):
    ring = [W(u + STACK_R * math.cos(2 * math.pi * k / 10), v + STACK_R * math.sin(2 * math.pi * k / 10)) for k in range(10)]
    prism("M_RoofStack_%02d" % (i + 1), ring, 15.0, top, "MAT_MetalPanel")
for vt in VENTS:
    prism(vt["name"], rect(*vt["r"]), vt["z0"], vt["top"], "MAT_MetalPanel")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print("MASSING built", len(coll.objects), "objects", tris, "tris")
for b in built:
    print("  ", b)
bpy.ops.wm.save_mainfile()

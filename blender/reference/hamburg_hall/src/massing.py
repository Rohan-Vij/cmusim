"""Hamburg Hall massing (PASS 1). Re-runnable; run in background Blender:

    blender -b blender/hamburg_hall.blend --python blender/reference/hamburg_hall/src/massing.py

Rebuilds collection HAMBURG_HALL > HAMBURG_HALL_MASSING from the numbers below and saves the .blend.
All plan numbers are in the building grid frame G: u along TH = 2.07 deg CCW from east, v = 90 deg further
(x = u cos TH - v sin TH, y = u sin TH + v cos TH). Every number comes from the 2024 USGS lidar
(src/lidar_probe.py): wall lines from vertical-wall point clusters, eave edges / ridge heights from roof points.
Eaves overhang the walls by ~1.7 m all round (measured at every end wall), so each block is
WALLS (prism, ground -> soffit) + ROOF (convex hip/gable solid over the eave rectangle).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/hamburg_hall/ref.json"
TH = 2.07
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
OVH = 1.7          # eave overhang beyond the wall face (m)
FASCIA = 0.35      # eave fascia depth: roof solid starts this far below the eave edge


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rect(u0, u1, v0, v1):
    return [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]


# ---------------------------------------------------------------------------------------------
# Plan (G frame).  name: wall rect (u0,u1,v0,v1), eave z, roof slope k (rise/run), roof type
#   hip   = hipped all round (ridge along the long axis)
#   gable = ridge along u (used for the two low connectors whose ends are buried in other roofs)
BLOCKS = [
    # west wing (runs N-S, south from Forbes). Wall points: N end v=-59.75, S end v=-124.1.
    # Eave edges u -60.4 / -42.9 (ridge u -51.6, z 19.09), v -58.1 / -125.85.
    dict(name="M_WestWing", wall=(-58.7, -44.6, -124.1, -59.75), eave=16.25, k=0.325, roof="hip"),
    # east wing. Wall points: N end v=-59.25, S end v=-123.5. Eave edges u 26.8 / 44.3 (ridge u 35.55, z 19.19).
    dict(name="M_EastWing", wall=(28.5, 42.6, -123.5, -59.25), eave=16.30, k=0.330, roof="hip"),
    # central bar (Forbes front). Wall points: N v=-69.0, S v=-87.1. Eave edges v -67.3 / -88.95,
    # u -41.2 / 24.2 (hip ends). Ridge z 23.55 at v -78.1.
    dict(name="M_CentralBar", wall=(-39.5, 22.5, -87.1, -69.0), eave=20.12, k=0.319, roof="hip",
         ovh=dict(n=1.7, s=1.85, w=1.7, e=1.7)),
    # low links between the wings and the taller central bar: E-W ridge at v -77.85, z 19.15,
    # eaves v -86.7 / -69.0 at z 16.2. Their roof ends are buried in the wing roof (west) and the
    # central bar's hip (east), so they are built as gables reaching into those roofs.
    dict(name="M_LinkWest", wall=(-44.6, -39.5, -85.2, -70.5), eave=16.20, k=0.333, roof="gable",
         roof_u=(-51.6, -36.0)),
    dict(name="M_LinkEast", wall=(22.5, 28.5, -85.2, -70.5), eave=16.20, k=0.333, roof="gable",
         roof_u=(20.0, 35.55)),
]
# north entrance frontispiece on the Forbes front: projects 2.7 m, flat top at 16.5 (under the main eave)
FLAT = [
    dict(name="M_NorthEntrance", poly=rect(-14.5, -2.5, -69.3, -66.3), top=16.50, mat="MAT_BuffBrick",
         roofmat="MAT_Stone"),
]
# West-side entrance canopy (lidar-only flat surface outside the west wing eave, x -59.2..-56.7, y -111.4..-102.5,
# top sloping 6.98 (N) -> 7.46 (S), ~3.5 m above grade). Built as a slab from the wall out; purpose unconfirmed.
CANOPY_W = dict(name="M_WestCanopy", u=(-63.0, -58.65), v=(-109.2, -100.3), z_n=6.98, z_s=7.46, t=0.45)
# NOT built: a flat surface south of the auditorium terrace, west of Smith Hall (lidar z 6.4-6.9, x -37.2..-30.2,
# y -113.4..-105.0) is only ~2.5 m above the DEM there (DSM-DEM < 2.5 on most cells) -- reads as a raised
# courtyard terrace / planter, left to landscaping. See NOTES.md.
# Teresa Heinz Rotunda: half-cylinder on the central bar's south wall. Lidar circle fit:
# centre (u -8.0, v -87.5), outer (cornice) radius 11.55, flat roof 15.6 with a rim at ~15.8.
ROT = dict(cu=-8.0, cv=-87.5, r_wall=11.0, r_cornice=11.55, wall_top=14.9, roof=15.58, rim=15.78, n=32)
# Heinz College auditorium (2014-16 renovation phase 2): sunk into the former parking court between the west wing,
# the rotunda and Smith Hall; its roof is a two-level terrace (lidar: 6.4 south part, 7.2 north part, planters
# and rails to ~8.3). OSM maps it as a separate building way/1569847701 -- see NOTES.md (Integrate must suppress
# that OSM way if this object is kept).
AUD_RING = [(-15.619, -89.856), (-26.317, -90.389), (-36.0, -91.6), (-36.0, -95.5), (-38.2, -95.5), (-38.143, -104.369), (-26.877, -104.669),
            (-11.75, -102.659), (-10.198, -97.74), (-12.302, -96.397), (-14.55, -93.387)]
AUD = dict(lower=6.40, upper=7.20, upper_ring=[(-38.2, -96.8), (-12.5, -96.8), (-12.5, -88.0), (-36.0, -88.3), (-36.0, -95.5), (-38.2, -95.5)])

MATS = {
    "MAT_BuffBrick": (0.80, 0.72, 0.56, 1),     # cream/buff brick + terra cotta trim (imagery)
    "MAT_Stone": (0.78, 0.75, 0.68, 1),         # cornices, entrance surround
    "MAT_CopperRoof": (0.30, 0.55, 0.47, 1),    # green standing-seam metal roofs
    "MAT_RoofMembrane": (0.82, 0.82, 0.80, 1),  # rotunda flat roof
    "MAT_MetalPanel": (0.62, 0.64, 0.66, 1),
    "MAT_Concrete": (0.62, 0.61, 0.58, 1),      # auditorium terrace deck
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


parent = bpy.data.collections.get("HAMBURG_HALL")
if parent is None:
    parent = bpy.data.collections.new("HAMBURG_HALL")
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get("HAMBURG_HALL_MASSING")
if coll is None:
    coll = bpy.data.collections.new("HAMBURG_HALL_MASSING")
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
        bsdf.inputs["Roughness"].default_value = 0.45 if n == "MAT_CopperRoof" else 0.85
        if n in ("MAT_CopperRoof", "MAT_MetalPanel"):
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
    return make_obj(name, bm, mats)


def hull(name, pts, mat):
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.dissolve_limit(bm, angle_limit=0.001, verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return make_obj(name, bm, [mat])


def roof_solid(name, u0, u1, v0, v1, ze, k, kind):
    """Convex roof solid over the eave rectangle: fascia from ze-FASCIA to ze, then hip / u-gable."""
    zb = ze - FASCIA
    pts = []
    for u in (u0, u1):
        for v in (v0, v1):
            pts += [(*W(u, v), zb), (*W(u, v), ze)]
    hu, hv = (u1 - u0) / 2, (v1 - v0) / 2
    vm, um = (v0 + v1) / 2, (u0 + u1) / 2
    if kind == "gable":
        zr = ze + k * hv
        pts += [(*W(u0, vm), zr), (*W(u1, vm), zr)]
    elif hu >= hv:   # hip, ridge along u
        zr = ze + k * hv
        pts += [(*W(u0 + hv, vm), zr), (*W(u1 - hv, vm), zr)]
    else:            # hip, ridge along v
        zr = ze + k * hu
        pts += [(*W(um, v0 + hu), zr), (*W(um, v1 - hu), zr)]
    return hull(name, pts, "MAT_CopperRoof"), zr


built = []
for b in BLOCKS:
    u0, u1, v0, v1 = b["wall"]
    ring = rect(u0, u1, v0, v1)
    z0 = ground_min(ring) - 1.0
    ze = b["eave"]
    prism(b["name"], ring, z0, ze - FASCIA + 0.01, "MAT_BuffBrick")
    o = b.get("ovh", {})
    ru0, ru1 = b.get("roof_u", (u0 - o.get("w", OVH), u1 + o.get("e", OVH)))
    _, zr = roof_solid(b["name"] + "_Roof", ru0, ru1, v0 - o.get("s", OVH), v1 + o.get("n", OVH), ze, b["k"], b["roof"])
    built.append((b["name"], round(z0, 2), ze, round(zr, 2)))

for f in FLAT:
    z0 = ground_min(f["poly"]) - 1.0
    prism(f["name"], f["poly"], z0, f["top"], f["mat"], f.get("roofmat"))
    built.append((f["name"], round(z0, 2), f["top"]))

# rotunda: polygon = semicircle south of the centre line, closed 1.2 m inside the central bar
R = ROT


def half_disc(r, n):
    pts = [W(R["cu"] + r * math.cos(math.pi + math.pi * i / n), R["cv"] + r * math.sin(math.pi + math.pi * i / n))
           for i in range(n + 1)]
    return pts + [W(R["cu"] + r, R["cv"] + 1.2), W(R["cu"] - r, R["cv"] + 1.2)]


rw = half_disc(R["r_wall"], R["n"])
z0 = ground_min(rw) - 1.0
prism("M_Rotunda", rw, z0, R["wall_top"], "MAT_BuffBrick")
prism("M_Rotunda_Roof", half_disc(R["r_cornice"] - 0.45, R["n"]), R["wall_top"], R["roof"], "MAT_Stone", "MAT_RoofMembrane")
# cornice + low parapet ring (outer arc out, inner arc back)
_o = half_disc(R["r_cornice"], R["n"])[:R["n"] + 1]
_i = half_disc(R["r_cornice"] - 0.45, R["n"])[:R["n"] + 1]
prism("M_Rotunda_Cornice", _o + _i[::-1], R["wall_top"], R["rim"], "MAT_Stone")
z0a = ground_min(AUD_RING) - 1.0
prism("M_Auditorium", AUD_RING, z0a, AUD["lower"], "MAT_BuffBrick", "MAT_Concrete")
prism("M_Auditorium_UpperDeck", AUD["upper_ring"], AUD["lower"] - 0.2, AUD["upper"], "MAT_Concrete")
built.append(("M_Auditorium", round(z0a, 2), AUD["lower"], AUD["upper"]))
built.append(("M_Rotunda", round(z0, 2), R["rim"]))

# west canopy: slab whose top slopes along v
_c = CANOPY_W
_ring = rect(_c["u"][0], _c["u"][1], _c["v"][0], _c["v"][1])
_ob = prism(_c["name"], _ring, _c["z_s"] - _c["t"], _c["z_s"], "MAT_Stone")
for _v in _ob.data.vertices:
    _vv = -_v.co.x * S_ + _v.co.y * C_
    _zt = _c["z_s"] + (_c["z_n"] - _c["z_s"]) * (_vv - _c["v"][0]) / (_c["v"][1] - _c["v"][0])
    _v.co.z = _zt if _v.co.z > _c["z_s"] - _c["t"] + 0.01 else _zt - _c["t"]

# optional rooftop ventilators (auto-extracted from lidar by vents.py -> vents.json)
vf = Path(__file__).resolve().parent / "vents.json" if "__file__" in globals() else ROOT / "blender/reference/hamburg_hall/src/vents.json"
if vf.exists():
    for i, vt in enumerate(json.load(open(vf))):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=vt["r"], radius2=vt["r"], depth=vt["h"])
        for v_ in bm.verts:
            v_.co.x += vt["x"]
            v_.co.y += vt["y"]
            v_.co.z += vt["z0"] + vt["h"] / 2
        make_obj("M_RoofVent_%02d" % (i + 1), bm, ["MAT_MetalPanel"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print("MASSING built", len(coll.objects), "objects", tris, "tris")
for b in built:
    print("  ", b)
bpy.ops.wm.save_mainfile()

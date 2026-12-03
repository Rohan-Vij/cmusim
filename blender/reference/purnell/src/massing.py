"""Purnell Center for the Arts massing (PASS 1). Re-runnable; run in background Blender:

    blender -b blender/purnell.blend --python blender/reference/purnell/src/massing.py

Rebuilds collection PURNELL > PURNELL_MASSING from the numbers below and saves the .blend.
All plan numbers are in the building grid frame G: u along TH = -15.6 deg (CCW from east, i.e. ESE),
v = 90 deg further (NNE, toward Forbes Ave):  x = u cos TH - v sin TH,  y = u sin TH + v cos TH.
Every number comes from the 2024 USGS lidar (src/lidar_probe.py, prof.py, band_edges.py, rotunda_fit.py):
wall lines from roof-band edges, roof levels from point percentiles. See ../NOTES.md.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy

ROOT = Path(bpy.data.filepath).resolve().parents[1]     # the checkout that holds blender/purnell.blend
REF = ROOT / "blender/reference/purnell/ref.json"
TH = -15.6
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def rect(u0, u1, v0, v1):
    return [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]


def ring_g(pts):
    return [W(u, v) for u, v in pts]


# ---------------------------------------------------------------------------------------------
# Key lines (G frame, lidar)
UW = 177.5        # west wall (Gates side), roof edge 178.2 + parapet smear
UE = 227.8        # east wall (the Cut), 31.45 roof band ends 227.6-227.8
U_MAIN_E = 220.75  # east edge of the 33.2 main roof (step down to the 31.45 east range)
V_MAIN_N = -85.25  # north edge of the 33.2 main roof
V_N = -62.2       # north face of the north block (Forbes side)
U_NB_W = 208.9    # west face of the north block's low part
U_S0 = 195.1      # SW pavilion east edge / south bar west edge
FT = dict(u0=192.3, u1=221.25, v0=-121.75, v1=-106.3, roof=42.65, parapet=43.40,
          pw=dict(w=2.2, e=1.4, s=2.2, n=2.0))  # lidar band widths per side (PASS 4 re-probe: W 2.2, S 2.2, N 2.0, E 1.4)
ROT_C = (206.65, -146.7)   # rotunda centre (lidar circle fit; upper and lower drum concentric)
ROT_UP = dict(r=8.8, top=36.08)
ROT_LO = dict(r=14.95, top=31.50)

MAIN_TOP = 33.20
LOW_TOP = 31.47
FLAT = [
    # name, ring (G), top, wall mat, roof mat, base ("ground" or z)
    ("M_MainBlock", [(UW, V_MAIN_N), (U_MAIN_E, V_MAIN_N), (U_MAIN_E, FT["v0"]), (U_S0, FT["v0"]),
                     (U_S0, -136.75), (UW, -136.75)], MAIN_TOP, "MAT_Stone", "MAT_RoofMembrane", "ground"),
    # 31.45 level: east range along the Cut (whole length), the low roof south of the fly tower and the
    # north block (Forbes end) low part. One closed L/U-shaped prism.
    ("M_EastRange", [(U_NB_W, V_N), (UE, V_N), (UE, -140.3), (U_S0, -140.3), (U_S0, FT["v0"]),
                     (U_MAIN_E, FT["v0"]), (U_MAIN_E, V_MAIN_N), (U_NB_W, V_MAIN_N)],
     LOW_TOP, "MAT_Stone", "MAT_RoofMembrane", "ground"),
    # north block: raised box (reaches grade on its west side, where it projects past the low part)
    ("M_NorthBox", [(203.25, -80.75), (214.75, -80.75), (214.75, -67.7), (203.25, -67.7)], 33.17,
     "MAT_Stone", "MAT_RoofMembrane", "ground"),
    # mechanical penthouse on the north block
    ("M_NorthPenthouse", [(214.75, -80.75), (220.75, -80.75), (220.75, -67.7), (214.75, -67.7)], 36.73,
     "MAT_MetalPanel", "MAT_RoofMembrane", 31.0),
    # flat "attic" bar between the two south pavilions, behind the rotunda drum
    ("M_SouthBar", [(U_S0, -145.5), (215.1, -145.5), (215.1, -138.75), (U_S0, -138.75)], 35.92,
     "MAT_Stone", "MAT_RoofMembrane", 31.0),
    ("M_SouthBar_Ridge", [(U_S0, -142.6), (215.1, -142.6), (215.1, -141.2), (U_S0, -141.2)], 36.95,
     "MAT_MetalRoof", "MAT_MetalRoof", 35.5),
    ("M_SouthBar_SWStep", [(U_S0, -149.0), (199.5, -149.0), (199.5, -145.5), (U_S0, -145.5)], 34.85,
     "MAT_Stone", "MAT_RoofMembrane", 31.0),
    # small flat projection on the SE pavilion's east gable end (balcony / bay; base uncertain)
    ("M_SEPav_EastBay", [(232.2, -146.5), (234.5, -146.5), (234.5, -142.5), (232.2, -142.5)], 27.97,
     "MAT_Stone", "MAT_RoofMembrane", 24.6),
]
GABLES = [
    # name, u0,u1 (ridge along u, gable ends at u0/u1), v0,v1, eave z, ridge z, ridge v
    dict(name="M_SWPavilion", u0=UW, u1=U_S0, v0=-148.8, v1=-136.75, eave=35.40, ridge=36.95, rv=-142.75),
    dict(name="M_SEPavilion", u0=215.1, u1=232.3, v0=-148.75, v1=-140.3, eave=31.47, ridge=32.95, rv=-144.5),
]

MATS = {
    "MAT_Stone": (0.80, 0.74, 0.62, 1),        # buff cast stone / limestone-coloured cladding (imagery)
    "MAT_RoofMembrane": (0.55, 0.53, 0.50, 1),  # weathered grey flat roofs
    "MAT_MetalRoof": (0.72, 0.74, 0.74, 1),    # light grey standing-seam gable roofs on the south pavilions
    "MAT_MetalPanel": (0.62, 0.64, 0.66, 1),
    "MAT_SkylightGlass": (0.20, 0.26, 0.30, 1),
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


parent = bpy.data.collections.get("PURNELL")
if parent is None:
    parent = bpy.data.collections.new("PURNELL")
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get("PURNELL_MASSING")
if coll is None:
    coll = bpy.data.collections.new("PURNELL_MASSING")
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
        bsdf.inputs["Roughness"].default_value = 0.1 if "Glass" in n else (0.45 if "Metal" in n else 0.85)
        if "Metal" in n:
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


def prism(name, ring, z0, z1, wall, roof=None, holes=None):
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


def ring_prism(name, outer, inner, z0, z1, mat):
    """Closed prism with a hole (parapet ring): outer and inner rings of equal vertex count."""
    if signed_area(outer) < 0:
        outer, inner = outer[::-1], inner[::-1]
    bm = bmesh.new()
    n = len(outer)
    ob_ = [bm.verts.new((x, y, z0)) for x, y in outer]
    ot = [bm.verts.new((x, y, z1)) for x, y in outer]
    ib = [bm.verts.new((x, y, z0)) for x, y in inner]
    it = [bm.verts.new((x, y, z1)) for x, y in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ob_[i], ob_[j], ot[j], ot[i]))      # outer wall
        bm.faces.new((ib[j], ib[i], it[i], it[j]))        # inner wall
        bm.faces.new((ot[i], ot[j], it[j], it[i]))        # top
        bm.faces.new((ob_[j], ob_[i], ib[i], ib[j]))      # bottom
    return make_obj(name, bm, [mat])


def gable(name, u0, u1, v0, v1, z0, ze, zr, rv, wall, roofm):
    """Walls to eave ze, gable roof with ridge along u at v=rv (height zr), gable ends at u0 / u1."""
    pts = lambda u: [W(u, v0), W(u, v1)]
    bm = bmesh.new()
    # 5-gon profile per end (in v): v0 bottom, v1 bottom, v1 eave, ridge, v0 eave
    prof = [(v0, z0), (v1, z0), (v1, ze), (rv, zr), (v0, ze)]
    e0 = [bm.verts.new((*W(u0, v), z)) for v, z in prof]
    e1 = [bm.verts.new((*W(u1, v), z)) for v, z in prof]
    f0 = bm.faces.new(e0)
    f1 = bm.faces.new(e1[::-1])
    sides = []
    for i in range(5):
        j = (i + 1) % 5
        sides.append(bm.faces.new((e0[j], e0[i], e1[i], e1[j])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # roof planes = the two sloped quads (profile edges 2->3 and 3->4)
    sides[2].material_index = 1
    sides[3].material_index = 1
    return make_obj(name, bm, [wall, roofm])


def circle(c, r, n, a0=0.0, a1=360.0):
    return [W(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
              c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n)]


built = []
for name, ring_uv, top, wm, rm, base in FLAT:
    ring = ring_g(ring_uv)
    z0 = ground_min(ring) - 1.0 if base == "ground" else base
    prism(name, ring, z0, top, wm, rm)
    built.append((name, round(z0, 2), top))

for g in GABLES:
    ring = rect(g["u0"], g["u1"], g["v0"], g["v1"])
    z0 = ground_min(ring) - 1.0
    gable(g["name"], g["u0"], g["u1"], g["v0"], g["v1"], z0, g["eave"], g["ridge"], g["rv"], "MAT_Stone", "MAT_MetalRoof")
    built.append((g["name"], round(z0, 2), g["eave"], g["ridge"]))

# fly tower: walls to the roof deck, parapet ring above
ft = FT
fring = rect(ft["u0"], ft["u1"], ft["v0"], ft["v1"])
prism("M_FlyTower", fring, 31.0, ft["roof"], "MAT_Stone", "MAT_RoofMembrane")
p = ft["pw"]
ring_prism("M_FlyTower_Parapet", fring, rect(ft["u0"] + p["w"], ft["u1"] - p["e"], ft["v0"] + p["s"], ft["v1"] - p["n"]),
           ft["roof"] - 0.05, ft["parapet"], "MAT_Stone")
built.append(("M_FlyTower", 31.0, ft["roof"], ft["parapet"]))

# north-light monitor (sloped skylight): vertical face north at v=-96.75 (35.44), slopes down to 33.3 at v=-101.5
bm = bmesh.new()
mon = []
for u in (194.1, 219.75):
    mon.append([bm.verts.new((*W(u, v), z)) for v, z in ((-101.5, 33.0), (-96.75, 33.0), (-96.75, 35.44), (-101.5, 33.3))])
bm.faces.new(mon[0])
bm.faces.new(mon[1][::-1])
side = []
for i in range(4):
    j = (i + 1) % 4
    side.append(bm.faces.new((mon[0][j], mon[0][i], mon[1][i], mon[1][j])))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
side[1].material_index = 1   # north vertical face (clerestory glazing)
side[2].material_index = 1   # sloped glazed roof
make_obj("M_Clerestory", bm, ["MAT_MetalPanel", "MAT_SkylightGlass"])
built.append(("M_Clerestory", 33.0, 35.44))

# rotunda: lower drum (grade -> 31.5, ring roof) and upper drum (lantern, flat roof 36.08)
lo = circle(ROT_C, ROT_LO["r"], 48)
z0 = ground_min(lo) - 1.0
prism("M_RotundaLower", lo, z0, ROT_LO["top"], "MAT_Stone", "MAT_RoofMembrane")
prism("M_RotundaUpper", circle(ROT_C, ROT_UP["r"], 40), 31.0, ROT_UP["top"], "MAT_Stone", "MAT_RoofMembrane")
built.append(("M_RotundaLower", round(z0, 2), ROT_LO["top"]))
built.append(("M_RotundaUpper", 31.0, ROT_UP["top"]))

for o in coll.objects:
    o["cm_part"] = "massing"
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print("PURNELL massing built:", len(coll.objects), "objects,", tris, "tris")
for b in built:
    print("  ", b)
bpy.ops.wm.save_mainfile()

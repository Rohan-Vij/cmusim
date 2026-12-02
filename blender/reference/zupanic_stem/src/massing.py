"""Zupancic Family STEM Center massing (PASS 1). Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/zupanic_stem.blend \
        --python blender/reference/zupanic_stem/src/massing.py

Rebuilds ZUPANIC_STEM > ZUPANIC_STEM_MASSING and saves the .blend.

Central Catholic High School's four-storey STEM building (Stantec, 2016; OSM spells it "Zupanic").  Two plan frames:
  G19  TH = 19.0 deg: the main block and both towers' south / west walls (every OSM edge of the main block is
       within 0.6 deg of it).  u runs ENE (along the south front), v runs NNW (along the long west face).
  G5   TH = 5.5 deg: the north-east annex (one-storey upper-campus wing, the NE tower's east / north walls and
       the block north of it) follows the older campus grid of the Brothers' House / CCHS main building.
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH   (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)

All numbers are from the 2024 USGS 3DEP lidar in ref.json (raw-point wall lines from src/edges.py, roofs from
plane / median fits in src/probe.py).  The OSM outline sits about 1.1 m too far NNW (along +v19); the lidar wins.

  M_Main        main block, 4 storeys (lower campus grade ~-3 on the SW, upper campus ~+2.5 on the NE),
                G19 u -52.45..-38.55 x v 153.5..198.4.  Flat roof z = 15.535 + 0.016 (u + 45) (med |r| 0.03).
  M_Parapet*    1.0 m wide perimeter parapet on the main block, top 16.76.
  M_BayW1/2     two shallow (0.7 m) projecting bays on the west face, v 166.1..170.3 and 181.6..185.8, top 15.55.
  M_TowerSE     SE stair / mechanical tower, L-shaped: u -43.2..-34.5 x v 155.9..161.0 plus u -40.0..-34.5 x
                v 153.55..155.9; the two east corners are rounded (r ~1.2, OSM + lidar).  Top 19.72.
  M_RoofUnit    rooftop mechanical unit on the main roof, u -44.3..-40.9 x v 184.7..193.0, top 18.43.
  M_RTU1..3     low (0.9 m) rooftop units: u -47.35..-44.65 x v 159.0..161.1, u -47.55..-44.65 x v 162.85..165.0,
                u -48.4..-44.3 x v 188.6..190.9 (the last abuts M_RoofUnit).  Five ~3 m lab exhaust stacks along
                u ~-47 are left to the facade pass (NOTES.md).
  M_TowerNE     NE elevator tower (connects lower and upper campus): south wall v19 182.0, west wall u19 -39.55,
                east wall u5 -76.65, north wall v5 177.5; SE corner rounded r 1.2 (review).  Top 19.72.
  M_NorthAnnex  block north of the NE tower: u19 -39.55 .. u5 -76.65 x v5 177.5..182.3, top 15.72.
  M_LowWing     one-storey upper-campus wing, top 6.60: south wall v19 175.45, east wall u5 -68.75, north wall
                v5 183.1, west = the main block east wall up to v19 178.3, then a diagonal to the NE tower's SE
                corner (the triangle between is open: no lidar returns, DSM reads grade), then the tower / annex
                east wall u5 -76.65.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/zupanic_stem/ref.json"
SLUG_COLL = "ZUPANIC_STEM"


class Frame:
    def __init__(self, th):
        self.c, self.s = math.cos(math.radians(th)), math.sin(math.radians(th))

    def w(self, u, v):
        return (u * self.c - v * self.s, u * self.s + v * self.c)

    def uv(self, x, y):
        return (x * self.c + y * self.s, -x * self.s + y * self.c)

    def line_u(self, u):
        """world line {p : u(p) = u} as (n, d) with n . p = d"""
        return ((self.c, self.s), u)

    def line_v(self, v):
        return ((-self.s, self.c), v)


G19, G5 = Frame(19.0), Frame(5.5)


def meet(l1, l2):
    (a1, b1), d1 = l1
    (a2, b2), d2 = l2
    det = a1 * b2 - a2 * b1
    return ((d1 * b2 - d2 * b1) / det, (a1 * d2 - a2 * d1) / det)


def rect19(u0, u1, v0, v1):
    return [G19.w(u0, v0), G19.w(u1, v0), G19.w(u1, v1), G19.w(u0, v1)]


def arc19(cu, cv, r, a0, a1, n=3):
    """G19 arc points (degrees, a0 -> a1), endpoints included."""
    return [G19.w(cu + r * math.cos(math.radians(a)), cv + r * math.sin(math.radians(a)))
            for a in np.linspace(a0, a1, n + 1)]


# ---------------------------------------------------------------------------------------------
# Wall lines
M_U0, M_U1, M_V0, M_V1 = -52.45, -38.55, 153.5, 198.4
PAR_W, Z_PAR = 1.0, 16.76
ROOF_MAIN = (15.535, 0.016, 0.0, -45.0, 0.0)          # z = z0 + a (u19 - u_ref) + b (v19 - v_ref)
Z_TOWER = 19.72
Z_ANNEX = 15.72
Z_LOW = 6.60
Z_UNIT = 18.43
Z_BAY = 15.55

NE_W = G19.line_u(-39.55)        # NE tower / annex west wall (inside the main block's east parapet)
NE_S = G19.line_v(182.0)         # NE tower south wall
NE_E = G5.line_u(-76.65)         # NE tower / annex / low-wing shared wall
NE_N = G5.line_v(177.5)          # NE tower north wall
AN_N = G5.line_v(182.3)          # annex north wall
LW_S = G19.line_v(175.45)        # low wing south wall
LW_E = G5.line_u(-68.75)         # low wing east wall
LW_N = G5.line_v(183.1)          # low wing north wall
MAIN_E = G19.line_u(M_U1)

TNE_C = [meet(NE_W, NE_S), meet(NE_S, NE_E), meet(NE_E, NE_N), meet(NE_N, NE_W)]


def fillet(prev, p, nxt, r, n=3):
    """Points of a CCW-polygon corner p (between edges prev->p and p->nxt) rounded with radius r, endpoints included."""
    a = np.array(p) - np.array(prev)
    b = np.array(nxt) - np.array(p)
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    turn = math.acos(max(-1.0, min(1.0, float(a @ b))))
    t = r * math.tan(turn / 2)
    t1 = np.array(p) - a * t
    c = t1 + np.array((-a[1], a[0])) * r
    a0 = math.atan2(t1[1] - c[1], t1[0] - c[0])
    return [(float(c[0] + r * math.cos(a0 + turn * k / n)), float(c[1] + r * math.sin(a0 + turn * k / n)))
            for k in range(n + 1)]


# The NE tower's SE corner is rounded (r ~1.2) like the SE tower's (Google 3D top-down / obliques; review defect 7).
ARC_NE = fillet(TNE_C[0], TNE_C[1], TNE_C[2], 1.2)
TNE = [TNE_C[0]] + ARC_NE + [TNE_C[2], TNE_C[3]]
ANX = [meet(NE_W, NE_N), meet(NE_N, NE_E), meet(NE_E, AN_N), meet(AN_N, NE_W)]
LOW = ([meet(MAIN_E, LW_S), meet(LW_S, LW_E), meet(LW_E, LW_N), meet(LW_N, NE_E)] + ARC_NE[::-1]   # wraps the round
       + [G19.w(M_U1, 178.3)])

SE_R = 1.2
TSE = ([G19.w(-43.2, 155.9), G19.w(-40.0, 155.9), G19.w(-40.0, 153.55)]
       + arc19(-34.5 - SE_R, 153.55 + SE_R, SE_R, -90, 0)
       + arc19(-34.5 - SE_R, 161.0 - SE_R, SE_R, 0, 90)
       + [G19.w(-43.2, 161.0)])


def flat(z):
    return (z, 0.0, 0.0, 0.0, 0.0)


# name, polygon (world xy, CCW), roof plane (in G19), wall material, roof material
BLOCKS = [
    ("M_Main", rect19(M_U0, M_U1, M_V0, M_V1), ROOF_MAIN, "MAT_BrickRed", "MAT_RoofMembraneDark"),
    ("M_ParapetS", rect19(M_U0, M_U1, M_V0, M_V0 + PAR_W), flat(Z_PAR), "MAT_BrickRed", "MAT_CastStone"),
    ("M_ParapetN", rect19(M_U0, M_U1, M_V1 - PAR_W, M_V1), flat(Z_PAR), "MAT_BrickRed", "MAT_CastStone"),
    ("M_ParapetW", rect19(M_U0, M_U0 + PAR_W, M_V0 + PAR_W, M_V1 - PAR_W), flat(Z_PAR), "MAT_BrickRed", "MAT_CastStone"),
    ("M_ParapetE", rect19(M_U1 - PAR_W, M_U1, M_V0 + PAR_W, M_V1 - PAR_W), flat(Z_PAR), "MAT_BrickRed", "MAT_CastStone"),
    ("M_BayW1", rect19(-53.15, M_U0 + 0.2, 166.1, 170.3), flat(Z_BAY), "MAT_BrickRed", "MAT_CastStone"),
    ("M_BayW2", rect19(-53.15, M_U0 + 0.2, 181.6, 185.8), flat(Z_BAY), "MAT_BrickRed", "MAT_CastStone"),
    ("M_TowerSE", TSE, flat(Z_TOWER), "MAT_BrickRed", "MAT_RoofMembraneDark"),
    ("M_RoofUnit", rect19(-44.3, -40.9, 184.7, 193.0), flat(Z_UNIT), "MAT_MetalPanel", "MAT_MetalPanel"),
    ("M_RTU1", rect19(-47.35, -44.65, 159.0, 161.1), flat(16.40), "MAT_MetalPanel", "MAT_Louvre"),
    ("M_RTU2", rect19(-47.55, -44.65, 162.85, 165.0), flat(16.35), "MAT_MetalPanel", "MAT_Louvre"),
    ("M_RTU3", rect19(-48.4, -44.3, 188.6, 190.9), flat(16.40), "MAT_MetalPanel", "MAT_Louvre"),
    ("M_TowerNE", TNE, flat(Z_TOWER), "MAT_BrickRed", "MAT_RoofMembraneDark"),
    ("M_NorthAnnex", ANX, flat(Z_ANNEX), "MAT_BrickRed", "MAT_RoofMembraneDark"),
    ("M_LowWing", LOW, flat(Z_LOW), "MAT_BrickRed", "MAT_RoofMembraneDark"),
]

# Blocks that start inside the roof body they rise from.
ZBOT = {"M_ParapetS": 15.0, "M_ParapetN": 15.0, "M_ParapetW": 15.0, "M_ParapetE": 15.0, "M_RoofUnit": 15.0,
        "M_RTU1": 15.3, "M_RTU2": 15.3, "M_RTU3": 15.3}

MATS = {                                          # shared names / colours with the other Central Catholic heroes
    "MAT_BrickRed": (0.45, 0.20, 0.15, 1),        # red-brown face brick (Alumni Hall, Morewood E-Tower)
    "MAT_RoofMembraneDark": (0.17, 0.17, 0.18, 1),  # dark grey membrane (3D top-down)
    "MAT_CastStone": (0.80, 0.77, 0.69, 1),       # light cast-stone coping
    "MAT_MetalPanel": (0.72, 0.73, 0.72, 1),
    "MAT_Louvre": (0.30, 0.31, 0.31, 1),          # dark fan decks of the RTUs (3D top-down; review defect 9)
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min(poly, buf=1.5):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    best = 1e9
    for x in np.linspace(min(xs) - buf, max(xs) + buf, 16):
        for y in np.linspace(min(ys) - buf, max(ys) + buf, 16):
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return best


parent = bpy.data.collections.get(SLUG_COLL)
if parent is None:
    parent = bpy.data.collections.new(SLUG_COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUG_COLL + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUG_COLL + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True                 # single-sided in glTF (review defect 3)
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85


def prism(name, poly, plane, z_bot, wall_mat, roof_mat):
    """Closed prism over a simple polygon (world xy); top = plane in G19, bottom = z_bot.  Caps triangulated."""
    pts = list(poly)
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts)))
    if area < 0:
        pts.reverse()
    z0, a, b, ur, vr = plane

    def ztop(x, y):
        u, v = G19.uv(x, y)
        return z0 + a * (u - ur) + b * (v - vr)

    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z_bot)) for x, y in pts]
    top = [bm.verts.new((x, y, ztop(x, y))) for x, y in pts]
    n = len(pts)
    caps = [bm.faces.new(list(reversed(bot))), bm.faces.new(top)]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.triangulate(bm, faces=caps, quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.3 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


tris = 0
for name, poly, plane, wm, rm in BLOCKS:
    zb = ZBOT.get(name, ground_min(poly) - 1.0)
    ob = prism(name, poly, plane, zb, wm, rm)
    t = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris += t
    print("  %-14s z_bot %6.2f  top %6.2f  tris %d" % (name, zb, max(v.co.z for v in ob.data.vertices), t))
print("massing objects", len(BLOCKS), "triangles", tris)
for nm, poly in (("TowerNE", TNE), ("NorthAnnex", ANX), ("LowWing", LOW)):
    print(nm, " ".join("(%.2f,%.2f | G19 %.2f,%.2f)" % (x, y, *G19.uv(x, y)) for x, y in poly))
bpy.ops.wm.save_mainfile()

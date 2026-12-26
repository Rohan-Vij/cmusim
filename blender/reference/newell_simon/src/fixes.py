"""Newell-Simon Hall PASS 4: fixes after the independent review (REVIEW.md, "Fixes after review").
Re-runnable; run in background Blender after massing.py and facades.py:

    blender -b blender/newell_simon.blend --python blender/reference/newell_simon/src/massing.py
    blender -b blender/newell_simon.blend --python blender/reference/newell_simon/src/facades.py
    blender -b blender/newell_simon.blend --python blender/reference/newell_simon/src/fixes.py

The collection NEWELL_SIMON_FIXES is cleared and rebuilt. Edits to massing objects are idempotent (material slot
swaps, deleting faces that are coplanar-covered, adding UVs only where missing).
Review defect numbers in brackets (fixes that live in facades.py are listed there):
  [1]  FIX_NorthEntrance_Deck: the walled entrance deck over the sunken areaway in front of the north doors
       (slab top 4.0 from the lidar DSM, parapets, retaining walls down to the ground)
  [3]  Wean bridge barrel -> MAT_BridgeMetal (grey/silver in all four Google 3D obliques); dormer stays copper
  [6]  FIX_WestEnd_Arch: the round-arched recess at yard level on the north bar's west end (see ARCH below)
  [8]  north-bar roof faces lying coplanar under the pavilion roofs (end hips, fascias) deleted
  [10] roof pinhole fillers between the east-infill roof slab and the bar eaves (G u 71.6..73.3)
  [12] one UV layer "UVMap", box-projected in world metres, on every mesh (massing had none)
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

_HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(_HERE, "facades.py"), encoding="utf-8").read()
exec(_src[:_src.index("# ================================================================== build")], globals())
# -> W, G, gz, mat, MB, box_uv, Wall, coll, emit, NB, PW, PE, NEND, ... (no geometry is built by the header)

FIXC = PFX + "FIXES"
c = bpy.data.collections.get(FIXC)
if c is not None:
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0 and not me.use_fake_user:
        bpy.data.meshes.remove(me)
LOG = []

mat("MAT_Concrete", (0.60, 0.59, 0.56), 0.9)                       # deck slab, retaining walls (shared name)
mat("MAT_BridgeMetal", (0.72, 0.74, 0.74), 0.4, 0.6)                # Wean bridge barrel (light grey / silver)


def gmb():
    return MB(lambda u, v, z: Vector((*W(u, v), z)))


def gmin(u0, u1, v0, v1, step=0.5):
    """Lowest DEM cell over a G-rect (sampled every step)."""
    zs = []
    nu, nv = max(int((u1 - u0) / step), 1), max(int((v1 - v0) / step), 1)
    for i in range(nu + 1):
        for j in range(nv + 1):
            zs.append(gz(*W(u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv)))
    return min(zs)


# ------------------------------------------------------------------ [1] north entrance deck
# DSM: a flat 3.9-4.1 strip x -8..-1 from the plaza (y ~ -153, DEM 3.9-4.0 = terrain) to the north wall (y -159.5),
# over a DEM that falls to -3.7..-4.4 at the wall (the areaway along the north face). The Google north oblique shows a
# walled walkway. Doors and threshold are at 4.20 (facades.py). Deck in G: u 33.6..41.2 (the DSM strip's edges),
# v from the wall line -155.45 to -150.0 where it lands on the plaza terrain.
DK = dict(u0=33.6, u1=41.2, v0=-155.45, v1=-150.0, top=4.00, slab=0.50, par=1.07, t=0.30)
mb = gmb()
zg = gmin(DK["u0"] - 0.5, DK["u1"] + 0.5, DK["v0"], DK["v1"])
zb = zg - 1.0
u0, u1, v0, v1, top, t = DK["u0"], DK["u1"], DK["v0"], DK["v1"], DK["top"], DK["t"]
# walking slab (between the parapet walls), underside, front edge down to the plaza
mb.box(u0 + t, u1 - t, v0, v1, top - DK["slab"], top, "MAT_Concrete", "TD")
mb.box(u0 + t, u1 - t, v1 - 0.01, v1, gmin(u0, u1, v1 - 0.5, v1) - 0.5, top, "MAT_Concrete", "F")
# side walls: retaining walls from below grade up to the deck (the areaway is closed off under the deck by them);
# the parapets above are separate objects so the collider kit (which boxes small objects) keeps the deck walkable
for a, b in ((u0, u0 + t), (u1 - t, u1)):
    mb.box(a, b, v0, v1, zb, top, "MAT_SplitFaceBlock", "FLR")
ob = emit("FIX_NorthEntrance_Deck", mb, Matrix.Identity(4), "FIXES")
for nm, (a, b) in (("W", (u0, u0 + t)), ("E", (u1 - t, u1))):
    mb = gmb()
    mb.box(a, b, v0, v1, top, top + DK["par"], "MAT_SplitFaceBlock", "FLR")
    mb.box(a - 0.04, b + 0.04, v0, v1 + 0.04, top + DK["par"], top + DK["par"] + 0.12, "MAT_CastStone", "FTDLR")
    emit("FIX_NorthEntrance_Parapet" + nm, mb, Matrix.Identity(4), "FIXES")
LOG.append(("deck", round(zb, 2), top))

# ------------------------------------------------------------------ [6] west-end arch (north bar, yard level)
# Google 3D west oblique (pass 4 check): a round-arched opening at yard level on the north bar's west end, in the
# window column next to the west infill. facades.py (ARCH_NW) drops the base windows there; built here as a glazed
# arch (dark glass, green radial frame) in a cast-stone voussoir ring, laid on the uncut skin. ARCH = None drops it.
ARCH = ARCH_NW
arch_wall = "NorthEndW"

# ------------------------------------------------------------------ [3] Wean bridge barrel material
o = bpy.data.objects.get("M_BridgeWean")
if o is not None:
    mats = o.data.materials
    for k, m in enumerate(mats):
        if m is not None and m.name == "MAT_CopperRoof":
            mats[k] = bpy.data.materials["MAT_BridgeMetal"]
            LOG.append(("bridge metal", k))

# ------------------------------------------------------------------ [8] coplanar duplicate roof faces
def remove_covered(target, covers, tol=0.004):
    """Delete faces of `target` whose centre lies on a same-facing face of one of `covers` (within tol)."""
    o = bpy.data.objects.get(target)
    if o is None:
        return 0
    trees = []
    for cn in covers:
        co = bpy.data.objects.get(cn)
        if co is None:
            continue
        mw = co.matrix_world
        verts = [mw @ v.co for v in co.data.vertices]
        trees.append(BVHTree.FromPolygons(verts, [p.vertices[:] for p in co.data.polygons]))
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    mw = o.matrix_world
    dead = []
    for f in bm.faces:
        cen = mw @ f.calc_center_median()
        n = (mw.to_3x3() @ f.normal).normalized()
        for tr in trees:
            loc, nrm, idx, d = tr.find_nearest(cen, tol)
            if loc is not None and nrm.normalized().dot(n) > 0.999:
                dead.append(f)
                break
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    return len(dead)


LOG.append(("roof dup faces removed", remove_covered("M_NorthBar_Roof", ["M_NorthPavilionW_Roof", "M_NorthPavilionE_Roof"])))

# ------------------------------------------------------------------ [10] roof pinholes at the east-infill / eave seams
# M_InfillEast (top 13.90) stops at the east wall u 71.7; the roof slab M_InfillEast_Roof spans v -179.6..-174.6 out to
# the eave line u 73.3; the bar eaves start at v -174.2 (north) and -180.25 (south). Two 0.4-0.65 m strips were open.
mb = gmb()
# The strips lie 3 cm under the infill top / glass-wall head (13.90), and the south one's underside 3 cm above the
# south bar's soffit (13.50), so no two materials share a plane.
for va, vb, zu in ((-174.70, -174.10, 13.50), (-180.35, -179.50, 13.53)):
    mb.box(71.5, 73.30, va, vb, zu, 13.87, "MAT_RoofMembrane", "T")
    mb.box(71.5, 73.30, va, vb, zu, 13.87, "MAT_MetalPanel", "RD")
emit("FIX_Roof_EastSeamFill", mb, Matrix.Identity(4), "FIXES", nocollide=True)

# ------------------------------------------------------------------ arch geometry
if ARCH:
    w = Wall(arch_wall, NEND, "W")
    uc = w.u(ARCH["vc"])
    R = ARCH["half"]
    a0, a1 = uc - R, uc + R
    zg_a = w.grade_at(uc, 0.5)
    zs = zg_a + ARCH["height"] - R
    mb = MB()
    N = 12
    P = [(uc + R * math.cos(math.pi * i / N), zs + R * math.sin(math.pi * i / N)) for i in range(N + 1)]
    Q = [(uc + (R + 0.30) * math.cos(math.pi * i / N), zs + (R + 0.30) * math.sin(math.pi * i / N)) for i in range(N + 1)]
    zlo = zg_a - 0.6
    mb.face([(a1, 0.03, zlo)] + [(p[0], 0.03, p[1]) for p in P] + [(a0, 0.03, zlo)], (0, 1, 0), "MAT_Glass")
    for i in range(N):                                                     # voussoir ring (cast stone)
        mb.face([(P[i][0], 0.06, P[i][1]), (P[i + 1][0], 0.06, P[i + 1][1]), (Q[i + 1][0], 0.06, Q[i + 1][1]),
                 (Q[i][0], 0.06, Q[i][1])], (0, 1, 0), "MAT_CastStone")
    mb.box(a0 - 0.30, a0, 0, 0.06, zlo, zs, "MAT_CastStone", "FLR")       # jamb piers
    mb.box(a1, a1 + 0.30, 0, 0.06, zlo, zs, "MAT_CastStone", "FLR")
    for k in (1, 2, 3):                                                    # radial glazing bars in the lunette
        ang = math.pi * k / 4
        cc, ss = math.cos(ang), math.sin(ang)
        tt = 0.04
        pts = [(uc - ss * tt, zs + cc * tt), (uc + cc * (R - 0.02) - ss * tt, zs + ss * (R - 0.02) + cc * tt),
               (uc + cc * (R - 0.02) + ss * tt, zs + ss * (R - 0.02) - cc * tt), (uc + ss * tt, zs - cc * tt)]
        mb.face([(p[0], 0.055, p[1]) for p in pts], (0, 1, 0), "MAT_WindowFrameGreen")
    mb.box(a0, a1, 0, 0.07, zs - 0.06, zs + 0.06, "MAT_WindowFrameGreen", "FTD")
    for f in (1 / 3, 2 / 3):
        uu = a0 + (a1 - a0) * f
        mb.box(uu - 0.04, uu + 0.04, 0, 0.07, zlo, zs - 0.06, "MAT_WindowFrameGreen", "FLR")
    emit("FIX_WestEnd_Arch", mb, w.M, "FIXES", nocollide=True)
    LOG.append(("arch", round(uc, 2), round(zg_a, 2), round(zs + R, 2)))

# ------------------------------------------------------------------ [12] UVs: one "UVMap", box-projected (world metres)
def all_objs(cn):
    cc = bpy.data.collections[cn]
    out = list(cc.objects)
    for ch in cc.children:
        out += all_objs(ch.name)
    return out


nuv = 0
for o in all_objs(PARENT):
    if o.type != "MESH":
        continue
    me = o.data
    if len(me.uv_layers) == 1 and me.uv_layers[0].name == "UVMap":
        continue
    while len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[-1])
    if len(me.uv_layers) == 1:
        me.uv_layers[0].name = "UVMap"
        continue
    bm = bmesh.new()
    bm.from_mesh(me)
    box_uv(bm)              # object space; massing objects are built in place (identity transform)
    bm.to_mesh(me)
    bm.free()
    me.update()
    nuv += 1
LOG.append(("uv added", nuv))

for l in LOG:
    print("FIX", l)
bpy.ops.wm.save_mainfile()

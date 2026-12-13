# Starbucks, 425-428 South Craig Street / 4601 Forbes Ave (OSM way/1306720931, NOT CMU): facades + roofs for CMU Sim.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_428_starbucks.blend \
#       --python blender/reference/craig_428_starbucks/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_428_STARBUCKS_MASSING, no verify / save);
# 2. rebuilds every other child collection of CRAIG_428_STARBUCKS (FACADE_W, FACADE_S, ROOFS, TRIM_DETAIL,
#    SIGN_DETAIL); 3. box UVs; 4. lidar check; save.
#
# The building is the south 11 m of one white-painted block whose north part is craig_417 (way/172661493). The facade
# continues craig_417's sections (blender/reference/craig_417/src/facades.py): the same floor levels, rusticated stone
# piers, leaded transom band, entablature (fascia 8.45..9.45, ledge to 9.90 at u 0.87), painted-brick skin 0.12 m
# proud, window trim, stone sills, grey recessed panels under the 3rd-floor windows, quoins and modillion cornice, and
# the same material names.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Google Street View, one render-lock session.
#   FORBES pano -J9wPAfC0... (Nov 2024) on the south side of Forbes Ave, resected at G (3.42, -53.90) from the SW pier
#     corner and the SE end (heading exact): two pitch-0, vertical-fov-60 views (headings 355 and 35, f = 601.9 px on
#     the 695 px screenshot). Every bay edge and window edge seen in both views agrees to <= 0.07 m.
#   CRAIG pano uVCRK_Pw... (Sep 2026) on the west kerb of S Craig St, about G (-7.9, -39.3): headings 85 (pitch 0 and
#     30) and 40. Positions here are +-0.3 m (the resection is weaker: no frontal view of a known pair of edges).
#   Heights from the pitch-0 views (camera Z ~6.1 Forbes / ~6.3 Craig from the transom band, 7.55..8.45 as on 417).
# Frames: G = building grid (massing.py): u east (away from S Craig St), v north, TH 5.0 deg; Z = world.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_428_starbucks", "CRAIG_428_STARBUCKS"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
FRONT, SPLIT, NORTH, REAR = MS["FRONT"], MS["SPLIT"], MS["NORTH"], MS["REAR"]
s_face = MS["s_face"]
roof = MS["roof"]                                   # h above H0
Z_BASE = MS["Z_BASE"]
dem_at = MS["dem_at"]
Z_CORN0, Z_CORN1 = Z(MS["CORN_BOT"]), Z(MS["CORN_TOP"])     # 17.14 / 17.82
CORN_P = MS["CORN_P"]                                        # 0.85
Z_PARA_W, Z_PARA_S, Z_PARA_E = Z(MS["PARA_W_TOP"]), Z(MS["PARA_S_TOP"]), Z(MS["PARA_E_TOP"])
PARA_W_U1, PARA_S_D, PARA_E_U0 = MS["PARA_W_U1"], MS["PARA_S_D"], MS["PARA_E_U0"]

OFF, GW = 0.12, 0.04                   # upper skin plane / glass plane (w, metres outward of the massing wall)

MASON, MEMB, WHITE = "MAT_PaintedMasonry", "MAT_RoofMembraneLight", "MAT_TrimWhite"
STONE, GLASS, LEAD, DARK = "MAT_CastStone", "MAT_GlassDark", "MAT_GlassLeaded", "MAT_MullionDark"
OAK, PANEL, METAL = "MAT_DoorOak", "MAT_StonePanelGrey", "MAT_MetalGrey"

top = bpy.data.collections[TOP]


# ------------------------------------------------------------------ materials (craig_417's names / values)
def mat(name, rgb, rough, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness, m.metallic = rough, metal
    m.use_backface_culling = cull
    return m


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark glazing (shared)
mat(LEAD, (0.44, 0.40, 0.24), 0.25, 0.1, cull=False)     # leaded / stained-glass transoms (as 417)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                 # dark sashes, storefront frames, sign band (shared)
mat(STONE, (0.80, 0.77, 0.69), 0.8)                      # painted stone storefront piers / entablature (shared)
mat(OAK, (0.50, 0.29, 0.14), 0.45)                       # the red-brown wood Starbucks door
mat(PANEL, (0.62, 0.62, 0.60), 0.85)                     # grey recessed panels under the 3rd-floor windows
mat(METAL, (0.55, 0.56, 0.57), 0.5, 0.6)                 # metal coping / flashing (as 417's MAT_MetalGrey)
for n in (MASON, MEMB, WHITE):
    assert n in bpy.data.materials, n                    # from massing.py

# ------------------------------------------------------------------ terrain sampler (REF_terrain, what the sim walks on)
from mathutils.bvhtree import BVHTree

_TER = bpy.data.objects["REF_terrain"]
_TB = BVHTree.FromPolygons([_TER.matrix_world @ v.co for v in _TER.data.vertices],
                           [tuple(p.vertices) for p in _TER.data.polygons])


def ter_xy(x, y):
    h = _TB.ray_cast(Vector((x, y, 200.0)), Vector((0, 0, -1)))
    return h[0].z if h[0] is not None else dem_at(x, y)


# ------------------------------------------------------------------ clean the previous facade pass
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ mesh builder (world coordinates)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        Q = []
        for p in P:
            p = Vector(p)
            if not Q or (p - Q[-1]).length > 1e-5:
                Q.append(p)
        if len(Q) > 2 and (Q[0] - Q[-1]).length < 1e-5:
            Q.pop()
        if len(Q) < 3:
            return
        c = Vector((0, 0, 0))
        for i in range(1, len(Q) - 1):
            c += (Q[i] - Q[0]).cross(Q[i + 1] - Q[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            Q = Q[::-1]
        i = len(s.v)
        s.v += Q
        s.f.append(tuple(range(i, i + len(Q))))
        s.m.append(s._mi(m))

    def mesh(s, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in s.v], [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


def emit(mb, name, cname, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


DETAIL = "TRIM_DETAIL"


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above.
    Local coordinates (s, w, z): s along a->b, w outward, z world Z."""

    def __init__(s, name, a, b, side):
        s.name, s.side = name, side
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def P(s, sc, w, z):
        return s.p0 + s.t * sc + s.n * w + Vector((0, 0, z))

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

    def quad(s, mb, pts, nrm, m):
        mb.face([s.P(*p) for p in pts], s.N(*nrm), m)

    def rect_w(s, mb, a, b, z0, z1, w, m, sign=1):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, sign, 0), m)

    def rect_s(s, mb, sc, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(sc, w0, z0), (sc, w1, z0), (sc, w1, z1), (sc, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, mb, a, b, w0, w1, z, sign, m):
        if b - a > 1e-4 and w1 - w0 > 1e-4:
            s.quad(mb, [(a, w0, z), (b, w0, z), (b, w1, z), (a, w1, z)], (0, 0, sign), m)

    def box(s, mb, a, b, w0, w1, z0, z1, m, sides="FBTDLR"):
        if b - a < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(mb, a, b, z0, z1, w1, m, 1)
        if "B" in sides: s.rect_w(mb, a, b, z0, z1, w0, m, -1)
        if "T" in sides: s.rect_z(mb, a, b, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(mb, a, b, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(mb, a, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(mb, b, w0, w1, z0, z1, 1, m)

    def ground(s, a, b, w=0.45):
        """highest REF_terrain across s a..b, w out from the massing wall"""
        return max(ter_xy(*s.P(a + (b - a) * k / 6, w, 0.0).xy) for k in range(7))


# ------------------------------------------------------------------ skin with rectangular holes
def skin(W, z0, z1, m, s0=None, s1=None, w_out=OFF):
    """Flat skin at w_out from s0..s1, z0..z1, cut by W.holes (a, b, za, zt, rev, depth); reveals (material rev) run
    back to w = depth (0 = the massing face)."""
    s0 = 0.0 if s0 is None else s0
    s1 = W.L if s1 is None else s1
    H = []
    for h in W.holes:
        a, b, za, zt = h[0], h[1], max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b > s0 and a < s1:
            H.append((a, b, za, zt, h[4] or m, h[5]))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m)
    for a, b, za, zt, rev, dep in H:
        W.rect_z(W.mb, a, b, dep, w_out, zt, -1, rev)
        W.rect_s(W.mb, a, dep, w_out, za, zt, 1, rev)
        W.rect_s(W.mb, b, dep, w_out, za, zt, -1, rev)
        W.rect_z(W.mb, a, b, dep, w_out, za, 1, rev)


def hole(W, a, b, za, zt, rev=None, depth=0.0):
    W.holes.append((a, b, za, zt, rev, depth))


def frame(W, a, b, za, zt, m=DARK, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=()):
    """window / door frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    W.box(W.db, a, b, w, w + d, za, za + fw, m, "FT")
    W.box(W.db, a, a + fw, w, w + d, za, zt, m, "FR")
    W.box(W.db, b - fw, b, w, w + d, za, zt, m, "FL")
    W.box(W.db, a, b, w, w + d, zt - fw, zt, m, "FD")
    for z in bars_z:
        W.box(W.db, a + fw, b - fw, w, w + d * 0.8, z - 0.035, z + 0.035, m, "FTD")
    for x in bars_s:
        W.box(W.db, x - 0.035, x + 0.035, w, w + d * 0.8, za + fw, zt - fw, m, "FLR")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


def sign(W, name, a, b, z0, z1, text, m, w0, d=0.03):
    sg = MB()
    W.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


def gprism(mb, poly, z0, z1, m, sides=True, bottom=True):
    """closed prism over a CCW (u, v) polygon; z0 / z1 world Z numbers or f(u, v)"""
    zf = lambda z, u, v: z(u, v) if callable(z) else z
    b = [Vector((*G(u, v), zf(z0, u, v))) for u, v in poly]
    t = [Vector((*G(u, v), zf(z1, u, v))) for u, v in poly]
    mb.face(t, (0, 0, 1), m)
    if bottom:
        mb.face(b[::-1], (0, 0, -1), m)
    if sides:
        cx = sum(p.x for p in b) / len(b)
        cy = sum(p.y for p in b) / len(b)
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            mid = (b[i] + b[j]) / 2
            mb.face([b[i], b[j], t[j], t[i]], (mid.x - cx, mid.y - cy, 0), m)


ZR = lambda u, v: Z(roof(u, v))                         # world Z of the roof surface

# ================================================================== shared ground-floor sections (as craig_417)
Z_TR0 = 7.55                      # leaded transom band bottom (stone head band 7.40..7.55 under it)
Z_HEAD = 7.40                     # head band bottom
Z_ENT0, Z_ENT1, Z_ENT2 = 8.45, 9.45, 9.90   # entablature fascia bottom / cornice ledge / top
PIER_D, ENT_D, ENT_LEDGE = 0.30, 0.36, 0.53  # pier face / fascia face / cornice ledge (u 0.87, lidar) in w
FLOORS = [(10.10, 12.15), (13.65, 15.90)]    # upper windows (sill, head), shared with 417
TRIM = 0.08
Q_J = 0.04                                   # quoin joint


def piers(W, PIERS, zg_fixed=None):
    """stone piers, rusticated (courses 0.36 m, every other block set back 0.025), plinth at the foot.
    PIERS: (a, b, sides) with the box sides to draw (L / R left off where the pier runs into a corner)."""
    for k, (a, b, sides) in enumerate(PIERS):
        zg = zg_fixed.get(k, None) if zg_fixed else None
        zg = W.ground(max(a, 0.0), min(b, W.L)) if zg is None else zg
        W.box(W.mb, a, b, 0.0, PIER_D + 0.03, Z_BASE, zg + 0.35, STONE, "FT" + sides)     # plinth
        z, n = zg + 0.35, 0
        while z < Z_ENT0 - 0.05:
            z1 = min(z + 0.36, Z_ENT0)
            d = PIER_D if n % 2 == 0 else PIER_D - 0.025
            W.box(W.mb, a, b, 0.0, d, z, z1, STONE, ("FT" if z1 < Z_ENT0 else "F") + sides)
            z, n = z1, n + 1


def entablature(W, s0, s1, ends):
    """fascia, the step under the ledge, the cornice ledge (lidar u 0.87) and the fascia bead, s0..s1; ends = L/R
    faces to draw. Each box runs past a corner end by its own depth, so the two fronts close the corner."""
    W.box(W.mb, s0, s1 + (ENT_D if "X" in ends else 0), 0.0, ENT_D, Z_ENT0, Z_ENT1, STONE, "FD" + ends.replace("X", ""))
    W.box(W.mb, s0, s1 + (ENT_D + 0.08 if "X" in ends else 0), 0.0, ENT_D + 0.08, Z_ENT1, Z_ENT1 + 0.15, STONE,
          "FD" + ends.replace("X", ""))
    W.box(W.mb, s0, s1 + (ENT_LEDGE if "X" in ends else 0), 0.0, ENT_LEDGE, Z_ENT1 + 0.15, Z_ENT2, STONE,
          "FTD" + ends.replace("X", ""))
    W.box(W.db, s0, s1 + (ENT_D + 0.02 if "X" in ends else 0), ENT_D, ENT_D + 0.02, Z_ENT0 + 0.06, Z_ENT0 + 0.10,
          WHITE, "FTD")


def transoms(W, bays):
    """stone head band + leaded transom lights over each bay (a, b) between the piers"""
    for a, b in bays:
        W.box(W.mb, a, b, 0.0, 0.22, Z_HEAD, Z_TR0, STONE, "FTD")                        # head band
        W.rect_w(W.mb, a, b, Z_TR0, Z_ENT0, GW, LEAD)                                    # transom glass
        # (the recess soffit is the fascia box's bottom face and the head band box closes its own top: no duplicate
        #  cap faces here, review defect 4)
        n = max(2, round((b - a) / 0.55))
        frame(W, a, b, Z_TR0, Z_ENT0, fw=0.05, d=0.04, bars_s=[a + (b - a) * k / n for k in range(1, n)])
        for k in range(1, 3):                                                            # lead came lines
            zc = Z_TR0 + (Z_ENT0 - Z_TR0) * k / 3
            W.box(W.db, a + 0.05, b - 0.05, GW, GW + 0.015, zc - 0.012, zc + 0.012, DARK, "FTD")


def storefront(W, a, b, zs, zt, mull=()):
    """Starbucks window: stone bulkhead (cream, as in Street View), dark sill, dark-framed glass up to zt, stone band
    from zt up to the head band. The bulkhead top is left to the sill box (no coplanar faces)."""
    W.rect_w(W.mb, a, b, Z_BASE, zs - 0.05, GW + 0.06, STONE)                            # bulkhead
    W.box(W.mb, a, b, GW, GW + 0.10, zs - 0.05, zs, DARK, "FT")                          # sill
    W.rect_w(W.mb, a, b, zs, zt, GW, GLASS)
    frame(W, a, b, zs, zt, fw=0.07, bars_s=mull)
    if Z_HEAD - zt > 0.01:
        W.box(W.mb, a, b, GW, 0.20, zt, Z_HEAD, STONE, "FD")                             # stone band over the glass


def threshold(W, a, b, zs):
    lo = min(ter_xy(*W.P(x, 0.25, 0.0).xy) for x in (a, b))
    W.box(W.mb, a, b, 0.0, 0.22, min(lo, zs) - 0.06, zs, STONE, "FTLR")


def upper_windows(W, cols, mull=True):
    """floors 2 and 3: dark sashes in light trim, stone sill, grey recessed panel under each 3rd-floor window"""
    for a, b in cols:
        for fl, (zs, zt) in enumerate(FLOORS):
            ga, gb, gs, gt = a + TRIM, b - TRIM, zs + 0.02, zt - TRIM
            hole(W, ga, gb, gs, gt, rev=WHITE)
            W.rect_w(W.mb, ga, gb, gs, gt, GW, GLASS)
            mr = gs + (gt - gs) * 0.62                                                   # meeting rail / transom
            frame(W, ga, gb, gs, gt, fw=0.07, bars_z=[mr, gs + (gt - gs) * 0.31],
                  bars_s=[(ga + gb) / 2] if mull else ())
            W.box(W.db, a, b, OFF, OFF + 0.03, gt, zt, WHITE, "FTDLR")                    # trim head
            W.box(W.db, a, ga, OFF, OFF + 0.03, gs, gt, WHITE, "FLR")                     # trim jambs
            W.box(W.db, gb, b, OFF, OFF + 0.03, gs, gt, WHITE, "FLR")
            # stone sill; its top sits 4 mm under the reveal bottom (no coplanar faces, 417 review defect 5)
            W.box(W.mb, a - 0.06, b + 0.06, 0.0, OFF + 0.07, zs - 0.08, gs - 0.004, STONE, "FTDLR")
            if fl == 1:
                pa, pb = a + 0.06, b - 0.06
                hole(W, pa, pb, 12.85, 13.40, rev=MASON, depth=OFF - 0.04)
                W.rect_w(W.mb, pa, pb, 12.85, 13.40, OFF - 0.04, PANEL)


def quoins(W, a, b, short, keep, ext=False, phase=0):
    """rusticated corner quoins (alternating long / short blocks, 0.04 proud of the skin, 0.04 joints) from the
    entablature top to the cornice soffit. Long blocks span a..b, short ones keep the corner end (keep = 'a' / 'b').
    ext: the blocks run 0.16 m past the corner so they wrap onto the other front; phase 1 swaps long / short (the
    other front of the same corner)."""
    z, n = Z_ENT2, 0
    while z < Z_CORN0 - 0.1:
        z1 = min(z + 0.30 - Q_J, Z_CORN0)
        aa, bb = a, b
        if (n + phase) % 2:
            if keep == "b":
                aa = b - short
            else:
                bb = a + short
        if ext and keep == "b":
            bb = b + OFF + 0.04
        elif ext and keep == "a":
            aa = a - OFF - 0.04
        W.box(W.mb, aa, bb, OFF, OFF + 0.04, z, z1, MASON, "FTDLR")
        z, n = z + 0.30, n + 1


def cornice_detail(W, s0, s1, lip0, lip1):
    """bed moulding / frieze band, modillions under the soffit, corona bead and crown lip (as 417). The crown lip
    runs lip0..lip1 (out to the cornice corner on a corner end)."""
    CW = CORN_P                                          # cornice outer face in w
    W.box(W.db, s0, s1, OFF, OFF + 0.10, Z_CORN0 - 0.30, Z_CORN0, WHITE, "FDLR")          # bed moulding
    W.box(W.db, s0, s1, OFF + 0.10, OFF + 0.16, Z_CORN0 - 0.10, Z_CORN0, WHITE, "FDLR")
    n_mod = max(2, int((s1 - s0) / 0.45))
    for k in range(n_mod):
        sc = s0 + 0.25 + (s1 - s0 - 0.5) * k / (n_mod - 1)
        W.box(W.db, sc - 0.06, sc + 0.06, OFF + 0.16, CW - 0.06, Z_CORN0 - 0.20, Z_CORN0, WHITE, "FDLR")
    W.box(W.db, lip0, lip1, CW, CW + 0.05, Z_CORN1 - 0.12, Z_CORN1, WHITE, "FTDLR")       # crown lip
    W.box(W.db, lip0, lip1, CW, CW + 0.02, Z_CORN0 + 0.18, Z_CORN0 + 0.24, WHITE, "FTD")  # corona bead


# ================================================================== WEST: the S Craig St front (425 S Craig)
SW_V = s_face(FRONT)                                    # -42.72, the SW corner on the wall plane
W = Wall("W", (FRONT, NORTH), (FRONT, SW_V), "W")       # s from the split, outward = west
LW_ = W.L                                               # 10.41
sv = lambda v: NORTH - v                                # v -> s on the Craig front
S0 = -0.011          # continuous W parts run 1 mm into craig_417's open-ended skin at the split (v -32.30): no seam
                     # hairline (review defect 5); same material, same plane, so nothing can flicker

# ground-floor bays, north to south (Street View Sep 2026, +-0.3 m; see the header)
WP_SPLIT = (S0, sv(-33.80))           # wide pier at the split (417 measured its north face at -32.29; ~1.5 m wide)
W1 = (sv(-33.80), sv(-36.05))          # Starbucks window 1
WPOST1 = (sv(-36.05), sv(-36.30))      # stone mullion post between the two windows
W2 = (sv(-36.30), sv(-38.35))          # Starbucks window 2
WP_MID = (sv(-38.35), sv(-39.55))      # pier
WN = (sv(-39.55), sv(-40.25))          # narrow dark window (posters behind the glass)
WPOST2 = (sv(-40.25), sv(-40.35))      # slim post
DR = (sv(-40.35), sv(-41.45))          # the Starbucks door: red-brown wood, glazed, transom over
WP_CORNER = (sv(-41.45), LW_)          # SW corner pier (wraps onto Forbes)

# split pier: start its rustication on 417's course line (417 starts its last pier from the walk at v -31.95..-32.30)
_zg417 = max(ter_xy(*G(FRONT - 0.45, -31.95 - 0.35 * k / 6)) for k in range(7))
# SW corner pier: one course line for both fronts (the higher walk of the two)
_zgc = round(max(W.ground(WP_CORNER[0], LW_), max(ter_xy(*G(FRONT + du, s_face(FRONT + du, -0.45))) for du in
                                                  (0.0, 0.25, 0.5, 0.76))), 3)
piers(W, [(WP_SPLIT[0], WP_SPLIT[1], "R"), (WP_MID[0], WP_MID[1], "LR"),
          (WP_CORNER[0], LW_ + PIER_D, "LR")], zg_fixed={0: _zg417, 2: _zgc})
for a, b in (WPOST1, WPOST2):
    W.box(W.mb, a, b, 0.0, 0.20, Z_BASE, Z_ENT0, STONE, "FLR")
entablature(W, S0, LW_, "XR")
transoms(W, [(W1[0], W2[1]), (WN[0], DR[1])])

Z_SFW = 4.80                                            # window sill (bulkhead ~0.8 m over the walk, pano)
Z_SFH = 6.75                                            # window / door head, stone band above to 7.40
storefront(W, *W1, Z_SFW, Z_SFH)
storefront(W, *W2, Z_SFW, Z_SFH)
storefront(W, *WN, Z_SFW, Z_SFH)

# the Starbucks door (single leaf, red-brown wood frame, big glass panel, glass transom), flush with the walk
Z_DR = round(W.ground(*DR, 0.30) + 0.02, 3)
W.rect_w(W.mb, DR[0], DR[1], Z_DR, Z_SFH, GW, OAK)                                       # leaf (collides)
W.rect_w(W.mb, DR[0], DR[1], Z_SFH, Z_HEAD, GW, GLASS)                                   # transom
frame(W, DR[0], DR[1], Z_DR, Z_HEAD, m=OAK, fw=0.10, d=0.06, bars_z=[Z_SFH])
_da, _db = DR[0] + 0.10, DR[1] - 0.10
W.rect_w(W.db, _da + 0.12, _db - 0.12, Z_DR + 0.45, Z_SFH - 0.30, GW + 0.012, GLASS)     # door glass
frame(W, _da + 0.08, _db - 0.08, Z_DR + 0.42, Z_SFH - 0.27, m=OAK, fw=0.04, d=0.03, w=GW + 0.01)
W.box(W.db, _da + 0.12, _db - 0.12, GW, GW + 0.025, Z_DR + 0.10, Z_DR + 0.38, OAK, "FTDLR")   # kick panel
W.box(W.db, _da + 0.06, _da + 0.10, GW + 0.05, GW + 0.11, Z_DR + 0.85, Z_DR + 1.45, METAL, "FTDLR")   # pull (N)
threshold(W, *DR, Z_DR)
print("SILL starbucks door", Z_DR, "walk at split / corner", round(W.ground(0, 0.3), 3),
      round(W.ground(LW_ - 0.3, LW_), 3), "417 course base", round(_zg417, 3))

# STARBUCKS COFFEE: white letters on a dark band high on the fascia, from over the split pier to the door
sign(W, "SIGN_1", sv(-32.90), sv(-41.40), 8.92, 9.58, "STARBUCKS COFFEE", DARK, ENT_D, 0.10)

# floors 2 and 3: a pair of windows over the Starbucks windows; SW corner quoins
upper_windows(W, [(sv(-35.25), sv(-37.25)), (sv(-38.20), sv(-40.20))])
QL, QS = 0.95, 0.70
quoins(W, LW_ - QL, LW_, QS, "b", ext=True)
skin(W, Z_ENT2, Z_CORN0, MASON, S0, LW_ + OFF)
W.rect_s(W.mb, LW_ + OFF, 0.0, OFF, Z_ENT2, Z_CORN0, 1, MASON)                            # corner return (S)
cornice_detail(W, S0, LW_ + OFF + 0.16, S0, LW_ + CORN_P + 0.05)
emit_wall(W)

# ================================================================== SOUTH: the Forbes Ave front (4601 Forbes)
S = Wall("S", (FRONT, SW_V), (REAR, s_face(REAR)), "S")   # s from the SW corner, outward = south (skewed 2.8 deg)
LS_ = S.L                                                 # 14.67
su = lambda u: (u - FRONT) * LS_ / (REAR - FRONT)         # u -> s on the Forbes front

# ground-floor bays, west to east (resected pano, both views agree to <= 0.07 m)
SP = [(-PIER_D, su(2.16), "R"),     # SW corner pier (the W pier box covers the corner itself)
      (su(3.90), su(4.86), "LR"),
      (su(7.28), su(9.00), "LR"),   # wide pier (sign pole in front of it)
      (su(11.79), su(12.65), "LR"),
      (su(14.50), LS_, "L")]        # east end pier against the Joseph Stern Building
piers(S, [(max(a, 0.0), b, sd) for a, b, sd in SP], zg_fixed={0: _zgc})
S_BAYS = [(SP[i][1], SP[i + 1][0]) for i in range(len(SP) - 1)]
entablature(S, 0.0, LS_, "R")
transoms(S, S_BAYS)
Z_SFS, Z_SFSH = 5.10, 7.25                               # Forbes windows (tall cream bulkheads: the walk falls east)
for k, (a, b) in enumerate(S_BAYS):
    storefront(S, a, b, Z_SFS, Z_SFSH, mull=[(a + b) / 2] if k in (1, 2) else ())

sign(S, "SIGN_2", su(2.31), su(10.62), 8.92, 9.58, "STARBUCKS COFFEE", DARK, ENT_D, 0.10)

# floors 2 and 3: four windows per floor, evenly spaced; quoins at both corners
upper_windows(S, [(su(2.72), su(4.61)), (su(5.61), su(7.35)), (su(9.21), su(11.10)), (su(12.28), su(14.23))])
quoins(S, 0.0, QL, QS, "a", ext=True, phase=1)            # SW: long / short alternate with the Craig face
quoins(S, LS_ - QL, LS_, QS, "b")                         # SE, against Stern


def mid_quoins(W, a, b, inset):
    """a free-standing rusticated strip between windows (craig_417's QUOINS 'mid'): long blocks a..b alternating
    with short ones inset on both ends, 0.04 proud of the skin, 0.04 joints, entablature top to cornice soffit"""
    z, n = Z_ENT2, 0
    while z < Z_CORN0 - 0.1:
        z1 = min(z + 0.30 - Q_J, Z_CORN0)
        aa, bb = (a + inset, b - inset) if n % 2 else (a, b)
        W.box(W.mb, aa, bb, OFF, OFF + 0.04, z, z1, MASON, "FTDLR")
        z, n = z + 0.30, n + 1


# mid strip over the wide pier, splitting the four upper windows 2 + 2 (Sep 2026 corner pano; review defect 1)
mid_quoins(S, su(7.66), su(8.62), su(7.79) - su(7.66))
skin(S, Z_ENT2, Z_CORN0, MASON, 0.0, LS_)
S.rect_s(S.mb, LS_, 0.0, OFF, Z_ENT2, Z_CORN0, 1, MASON)                                  # east end return
cornice_detail(S, -(OFF + 0.16), LS_, -CORN_P - 0.05, LS_)
emit_wall(S)

# ================================================================== ROOFS: copings, flashing (no rooftop units)
CP = MB()
_fv = lambda u, d: s_face(u, d)
# south parapet stone coping (overhangs the street face by 0.06)
gprism(CP, [(FRONT - 0.06, _fv(FRONT - 0.06, -0.06)), (REAR, _fv(REAR, -0.06)), (REAR, _fv(REAR, PARA_S_D + 0.06)),
            (FRONT - 0.06, _fv(FRONT - 0.06, PARA_S_D + 0.06))], Z_PARA_S, Z_PARA_S + 0.06, STONE)
# west parapet stone coping, as 417's (it stops 5 mm short of our north face; 417's ends 5 mm north of the split)
gprism(CP, [(FRONT - 0.06, _fv(FRONT - 0.06, PARA_S_D + 0.06)), (PARA_W_U1 + 0.06, _fv(PARA_W_U1 + 0.06, PARA_S_D + 0.06)),
            (PARA_W_U1 + 0.06, NORTH - 0.005), (FRONT - 0.06, NORTH - 0.005)], Z_PARA_W, Z_PARA_W + 0.06, STONE)
emit(CP, "F_Copings", "FACADE_S")

RM = MB()
# metal coping on the rear parapet (over the Joseph Stern Building)
gprism(RM, [(PARA_E_U0 - 0.04, _fv(PARA_E_U0 - 0.04, PARA_S_D)), (REAR + 0.04, _fv(REAR + 0.04, PARA_S_D)),
            (REAR + 0.04, NORTH - 0.005), (PARA_E_U0 - 0.04, NORTH - 0.005)], Z_PARA_E, Z_PARA_E + 0.05, METAL)
# base flashing turned up the inside of the three parapets
FL_W, FL_H = 0.15, 0.30
zlo, zhi = (lambda u, v: ZR(u, v) - 0.03), (lambda u, v: ZR(u, v) + FL_H)
vin = lambda u: _fv(u, PARA_S_D)                          # inner face of the south parapet
gprism(RM, [(PARA_W_U1, vin(PARA_W_U1)), (PARA_E_U0, vin(PARA_E_U0)), (PARA_E_U0, vin(PARA_E_U0) + FL_W),
            (PARA_W_U1, vin(PARA_W_U1) + FL_W)], zlo, zhi, METAL)
gprism(RM, [(PARA_W_U1, vin(PARA_W_U1) + FL_W), (PARA_W_U1 + FL_W, vin(PARA_W_U1 + FL_W) + FL_W),
            (PARA_W_U1 + FL_W, NORTH - 0.02), (PARA_W_U1, NORTH - 0.02)], zlo, zhi, METAL)
gprism(RM, [(PARA_E_U0 - FL_W, vin(PARA_E_U0 - FL_W) + FL_W), (PARA_E_U0, vin(PARA_E_U0) + FL_W),
            (PARA_E_U0, NORTH - 0.02), (PARA_E_U0 - FL_W, NORTH - 0.02)], zlo, zhi, METAL)
emit(RM, "F_Roofs", "ROOFS")


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += _all_objs(ch)
    return out


def box_uvs():
    done = set()
    for o in _all_objs(top):
        if o.type != "MESH" or o.data.name in done:
            continue
        me = o.data
        done.add(me.name)
        uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        uv = uvl.data
        R3m = o.matrix_world.to_3x3()
        for p in me.polygons:
            n = R3m @ p.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    uv[li].uv = (c.x, c.y if n.z > 0 else -c.y)
                elif ax == 0:
                    uv[li].uv = (c.y if n.x > 0 else -c.y, c.z)
                else:
                    uv[li].uv = (-c.x if n.y > 0 else c.x, c.z)
    return len(done)


print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify, save
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
mats_used = set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        mats_used |= {m.name for m in o.data.materials if m}
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats_used), sorted(mats_used))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

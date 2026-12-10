# 407 S. Craig St. (OSM way/44157443, CMU map code 4SC): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_407.blend \
#       --python blender/reference/craig_407/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_407_MASSING, no verify / save) and opens the solar rack: the closed wedge
#    M_SolarArray becomes a thin panel slab on the measured plane + the white north skirt (both still massing, so
#    they stay the shadow source), with rack legs as detail underneath;
# 2. rebuilds every other child collection of CRAIG_407 (FACADE_W/E/N, ROOFS, ROOF_DETAIL, TRIM_DETAIL, SOLAR_DETAIL, SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
# Every wall gets a skin OFF proud of its massing face with recessed openings, so the massing stays the shadow /
# collider source and the lidar fit is unchanged.
#
# Evidence (Street View Sep 2026 from 404 S Craig, heading 85 (frontal) and 130, and from 411 S Craig heading 60;
# reference only, nothing saved or traced; NOTES.md "Facades"). Positions were read off the frontal pano (the facade
# fills 755 px for the lidar's 15.70 m, 48 px/m both ways) and cross-checked in the two oblique ones.
#   - WEST (S Craig St): smooth white-painted panels. North end: a white pier, then the entrance bay: a glazed double
#     door with transom ("407" on the glass), a black box canopy over it with downlights, and a tall narrow window
#     above that (the "dark vertical panel" of the massing notes is canopy + window). A dark "407 S. Craig St." plaque
#     with a red tab right of the door.
#   - Ground floor south of the door: one long ribbon window (dark frames, 4 lights, white vertical blinds in the
#     south three) whose north end is cut by a 45-degree slanted jamb running from the head down to the sill; a white
#     base under it carries a red "Carnegie Mellon" wordmark at the north end and a long red rail on stand-offs.
#   - Upper floor: four large windows (about 2.1 x 1.75 m, blinds) over the ribbon and one tall narrow window over
#     the entrance; plain parapet with a thin light coping.
#   - EAST (rear) and the NE wall on the N passage: dark red brick (Google 3D, NOTES.md). Not seen at street level
#     (hedges on Filmore St, no pano in the yard): the upper window row and the ground openings are estimates, and the
#     garage door is placed from the 2001 FMS listing ("with garage") where the yard is level with the floor. Marked as
#     such in NOTES.md.
# Frames: G = building grid (massing.py): u east (away from S Craig St), v north, TH 5.0 deg; Z = world.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_407", "CRAIG_407"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
W_, E_, S_, N_ = MS["W_"], MS["E_"], MS["S_"], MS["N_"]
roof = MS["roof"]
Z_BASE = MS["Z_BASE"]
Z_COPE = Z(MS["PARA_TOP"])                          # 13.77 parapet coping
PARA_W = MS["PARA_W"]
U0, U1 = MS["ARR_U0"], MS["ARR_U1"]
VLO, HLO, VHI, HHI, VN = MS["ARR_V_LO"], MS["ARR_H_LO"], MS["ARR_V_HI"], MS["ARR_H_HI"], MS["ARR_V_N"]

OFF, GW = 0.12, 0.02                   # skin / glass plane (w, metres outward of the massing wall)
BL = 0.006                             # blinds plane, just behind the glass

PAINT, BRICK, MEMB, PV = "MAT_PaintedMasonry", "MAT_BrickRed", "MAT_RoofMembraneLight", "MAT_SolarPanel"
WHITE, GLASS, DARK, RED = "MAT_WhiteMetal", "MAT_GlassDark", "MAT_MullionDark", "MAT_PaintRed"

top = bpy.data.collections[TOP]
mcoll = bpy.data.collections[TOP + "_MASSING"]

# ------------------------------------------------------------------ 1. open the solar rack (massing)
old = bpy.data.objects.get("M_SolarArray")
if old is not None:
    me = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
SLAB = 0.08                                        # panel + frame thickness under the measured plane
MS["prism_u"]("M_SolarArray", U0, U1,
              [(VLO, HLO - SLAB), (VHI, HHI - SLAB), (VN, HHI - SLAB), (VN, HHI), (VHI, HHI), (VLO, HLO)],
              [WHITE, PV], cap_mat=0, mat_of_edge=lambda i: 1 if i == 4 else 0)       # edge 4 = the panel plane
h_sk = roof(U0, VN) - 0.15
MS["box"]("M_SolarSkirt", U0 + 0.02, U1 - 0.02, VN - 0.06, VN, h_sk, HHI - 0.01, [WHITE])   # white sheet skirt (north);
#   ends inset 0.02 so they don't share the array's end faces (review)

# ------------------------------------------------------------------ 2. clean the previous facade pass
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ materials (shared names / colours)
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


mat(BRICK, (0.36, 0.15, 0.11), 0.9)                       # dark red rear brick (shared name)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark glazing (shared)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                 # black frames, door, canopy, plaque (shared)
mat(RED, (0.55, 0.07, 0.09), 0.6)                        # the red rail on the base (CMU red)
for n in (PAINT, MEMB, PV, WHITE):
    assert n in bpy.data.materials, n                    # from massing.py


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
        s.a, s.b = a, b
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


# ------------------------------------------------------------------ skin with rectangular holes
def skin(W, z0, z1, m, s0=None, s1=None, w_out=OFF):
    """Flat skin at w_out from s0..s1 (default -OFF..L+OFF), z0..z1, cut by W.holes (a, b, za, zt, nobot);
    reveals run back to the massing face (w 0)."""
    s0 = -OFF if s0 is None else s0
    s1 = W.L + OFF if s1 is None else s1
    H = []
    for h in W.holes:
        a, b, za, zt = h[0], h[1], max(h[2], z0), min(h[3], z1)
        if zt - za > 1e-3 and b > s0 and a < s1:
            H.append((a, b, za, zt, h[4]))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        ends = [s0] + [x for ab in cut for x in ab] + [s1]
        for k in range(0, len(ends), 2):
            if ends[k + 1] - ends[k] > 1e-4:
                W.rect_w(W.mb, ends[k], ends[k + 1], za, zb, w_out, m)
    for a, b, za, zt, nobot in H:
        W.rect_z(W.mb, a, b, 0.0, w_out, zt, -1, m)
        W.rect_s(W.mb, a, 0.0, w_out, za, zt, 1, m)
        W.rect_s(W.mb, b, 0.0, w_out, za, zt, -1, m)
        if not nobot:
            W.rect_z(W.mb, a, b, 0.0, w_out, za, 1, m)


def hole(W, a, b, za, zt, nobot=False):
    W.holes.append((a, b, za, zt, nobot))


def frame(W, a, b, za, zt, fw=0.06, d=0.05, w=GW, bars_z=(), bars_s=()):
    """dark window frame on the glass: sill / head / jambs, optional transoms (z) and mullions (s)"""
    W.box(W.db, a, b, w, w + d, za, za + fw, DARK, "FT")
    W.box(W.db, a, a + fw, w, w + d, za, zt, DARK, "FR")
    W.box(W.db, b - fw, b, w, w + d, za, zt, DARK, "FL")
    W.box(W.db, a, b, w, w + d, zt - fw, zt, DARK, "FD")
    for z in bars_z:
        W.box(W.db, a + fw, b - fw, w, w + d * 0.8, z - 0.03, z + 0.03, DARK, "FTD")
    for x in bars_s:
        W.box(W.db, x - 0.03, x + 0.03, w, w + d * 0.8, za + fw, zt - fw, DARK, "FLR")


def window(W, a, b, za, zt, bars_s=(), bars_z=(), blinds=0.0, sill=None):
    """punched window a..b: hole through the skin, dark glass at GW, black frame; blinds = drop of white vertical
    blinds from the head (fraction of the height) on a plane just behind the glass; sill = material of a sill ledge"""
    hole(W, a, b, za, zt)
    W.rect_w(W.mb, a, b, za, zt, GW, GLASS)
    frame(W, a, b, za, zt, bars_s=bars_s, bars_z=bars_z)
    if blinds > 0:
        W.rect_w(W.db, a + 0.04, b - 0.04, zt - (zt - za) * blinds, zt - 0.04, BL, WHITE)
    if sill:
        W.box(W.db, a - 0.05, b + 0.05, OFF - 0.02, OFF + 0.05, za - 0.08, za + 0.005, sill, "FTDLR")


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


def sign(W, name, a, b, z0, z1, text, m=DARK, w0=OFF, d=0.03):
    sg = MB()
    W.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


# ================================================================== WEST: the S Craig St front (white paint)
# s = distance from the north corner (v = N_ - s). Sidewalk (DEM 0.3 m out): 5.49 at the north corner, 5.45 at the
#   door, 5.26 at mid-ribbon, 5.12 at the south corner.
W = Wall("W", (W_, N_), (W_, S_), "W")
Z_DOOR = 5.48                                   # door sill (sidewalk 5.45-5.46 at s 1.3-3.3)
DOOR = (1.35, 3.25, Z_DOOR, 8.10)               # glazed double door + transom (frontal pano)
CAN = (1.12, 3.48, 8.10, 9.58, 0.50)            # black box canopy over the door (s0, s1, z0, z1, projection)
WIN_E = (1.60, 3.00, 9.85, 12.42)               # tall window over the entrance
UPPER = [(4.10, 6.25), (6.77, 8.85), (9.48, 11.67), (12.08, 14.38)]
UP_Z = (10.67, 12.42)                           # upper-floor sills / heads (frontal pano, 48 px/m)
RIB = (6.10, 14.45, 6.55, 8.09)                 # ribbon window: head s0..s1, sill / head z
RIB_FOOT = 7.50                                 # the slanted north jamb runs from (6.10, head) to (7.50, sill)
RIB_MULL = (8.65, 11.46, 13.13)

# entrance: opening to the sidewalk, glass + frame, threshold, push bars
a, b, zs, zt = DOOR
hole(W, a, b, zs, zt, nobot=True)
W.rect_w(W.mb, a, b, zs, zt, GW, GLASS)
frame(W, a, b, zs, zt, fw=0.08, bars_z=[zs + 2.25], bars_s=[(a + b) / 2])
for x0, x1 in ((a + 0.15, (a + b) / 2 - 0.15), ((a + b) / 2 + 0.15, b - 0.15)):
    W.box(W.db, x0, x1, GW + 0.06, GW + 0.10, zs + 0.98, zs + 1.03, DARK, "FTD")
W.box(W.mb, a, b, 0.0, OFF + 0.02, zs - 0.10, zs, DARK, "FTLR")                    # threshold
# canopy box with two downlights in its soffit
c0, c1, cz0, cz1, cp = CAN
W.box(W.mb, c0, c1, OFF, cp, cz0, cz1, DARK, "FTDLR")
for x in (c0 + 0.6, c1 - 0.6):
    W.box(W.db, x - 0.08, x + 0.08, cp - 0.30, cp - 0.14, cz0 - 0.02, cz0, WHITE, "DLRFB")
window(W, *WIN_E, blinds=0.0)
for a, b in UPPER:
    window(W, a, b, *UP_Z, blinds=0.85)
# ribbon window: rectangular hole, then the slanted north end: a white triangle in the skin plane + the sloped reveal
s0r, s1r, zr0, zr1 = RIB
hole(W, s0r, s1r, zr0, zr1)
W.quad(W.mb, [(s0r, OFF, zr0), (RIB_FOOT, OFF, zr0), (s0r, OFF, zr1)], (0, 1, 0), PAINT)
dn = (zr1 - zr0, RIB_FOOT - s0r)                                                   # normal of the slant (s, z)
W.quad(W.mb, [(s0r, OFF, zr1), (RIB_FOOT, OFF, zr0), (RIB_FOOT, GW, zr0), (s0r, GW, zr1)], (dn[0], 0, dn[1]), PAINT)
W.quad(W.mb, [(RIB_FOOT, GW, zr0), (s1r, GW, zr0), (s1r, GW, zr1), (s0r, GW, zr1)], (0, 1, 0), GLASS)
fw, fd = 0.07, 0.05
W.box(W.db, RIB_FOOT, s1r, GW, GW + fd, zr0, zr0 + fw, DARK, "FT")                    # sill
W.box(W.db, s0r, s1r, GW, GW + fd, zr1 - fw, zr1, DARK, "FD")                         # head
W.box(W.db, s1r - fw, s1r, GW, GW + fd, zr0, zr1, DARK, "FL")                         # south jamb
W.quad(W.db, [(s0r, GW + fd, zr1), (RIB_FOOT, GW + fd, zr0), (RIB_FOOT + fw * 1.4, GW + fd, zr0),
              (s0r + fw * 1.4, GW + fd, zr1)], (0, 1, 0), DARK)                       # slanted jamb
for x in RIB_MULL:
    W.box(W.db, x - 0.035, x + 0.035, GW, GW + fd, zr0 + fw, zr1 - fw, DARK, "FLR")
W.rect_w(W.db, RIB_MULL[0] + 0.04, s1r - 0.08, zr0 + 0.10, zr1 - 0.08, BL, WHITE)     # blinds, south three lights
W.box(W.db, RIB_FOOT, s1r, OFF - 0.02, OFF + 0.04, zr0 - 0.06, zr0 + 0.005, PAINT, "FTD")   # white sill ledge
# skin, parapet edge
skin(W, Z_BASE, Z_COPE, PAINT, s0=0.0, s1=W.L)
# red rail on stand-offs along the base, the wordmark sitting on its north end
RAIL_Z = (5.60, 5.66)
W.box(W.db, RIB_FOOT + 0.05, s1r - 0.10, OFF + 0.10, OFF + 0.16, *RAIL_Z, RED, "FTDBLR")
n_post = 8
for k in range(n_post + 1):
    x = RIB_FOOT + 0.15 + (s1r - 0.20 - RIB_FOOT - 0.15) * k / n_post
    W.box(W.db, x - 0.025, x + 0.025, OFF, OFF + 0.10, RAIL_Z[0] - 0.02, RAIL_Z[1] - 0.01, RED, "FTDLR")
emit_wall(W)
# panel joints of the white cladding (review; Street View Sep 2026): vertical joints ~1.3 m apart, a horizontal joint at
#   the floor line (Z 9.6) and one under the coping; thin strips 0.005 m proud in the membrane grey, skipping openings
JT = MB()
JW, JP = 0.02, 0.005
Z_J0, Z_J1 = Z_BASE + 0.2, 13.40
OPEN = [(DOOR[0], DOOR[1], DOOR[2], DOOR[3]), (CAN[0], CAN[1], CAN[2], CAN[3]),
        (WIN_E[0], WIN_E[1], WIN_E[2], WIN_E[3]), (RIB[0], RIB[1], RIB[2], RIB[3])] +        [(a_, b_, UP_Z[0], UP_Z[1]) for a_, b_ in UPPER]
for k in range(1, 12):
    x = W.L * k / 12
    zs_ = [Z_J0, Z_J1]
    for a_, b_, z0_, z1_ in OPEN:
        if a_ - 0.12 < x < b_ + 0.12:
            zs_.append((z0_ - 0.1, z1_ + 0.1))
    cuts = sorted(c for c in zs_[2:])
    z = Z_J0
    for z0_, z1_ in cuts + [(Z_J1, Z_J1)]:
        if z0_ - z > 0.3:
            W.box(JT, x - JW / 2, x + JW / 2, OFF, OFF + JP, z, z0_, MEMB, "FLR")
        z = max(z, z1_)
for zj in (9.60, Z_J1):
    W.box(JT, 0.0, W.L, OFF, OFF + JP, zj - JW / 2, zj + JW / 2, MEMB, "FTD")
emit(JT, "F_W_joints", DETAIL, collide=False)
sign(W, "SIGN_1", RIB_FOOT + 0.10, RIB_FOOT + 2.60, 5.67, 5.95, "Carnegie Mellon", m=PAINT, d=0.015)
sign(W, "SIGN_2", 3.55, 4.43, 6.96, 7.48, "407 S. Craig St.")
sign(W, "SIGN_3", 2.02, 2.58, 7.80, 8.00, "407", m=DARK, w0=GW + 0.055, d=0.01)

# ================================================================== EAST: the rear on the service yard (brick)
# Yard grade (DEM 0.75 m out): 5.96 at the S corner, 6.15-6.22 from v 3 north. s = v - S_.
E = Wall("E", (E_, S_), (E_, N_), "E")
sv = lambda v: v - S_
Z_YARD = 6.22
Z_GAR, Z_SVC = 6.11, 6.16                                               # door sills from the DEM 0.75 m out (review)
E_UP = (10.70, 12.30)
# upper floor (review, Google 3D from the east): one window near the S end, a group of three across v 5.0..9.2,
#   a light square panel at v 11.7..13.1, plain brick between
window(E, sv(1.4), sv(2.9), *E_UP, bars_z=[E_UP[0] + 0.75], sill=PAINT)
for v0, v1 in ((5.00, 6.30), (6.45, 7.75), (7.90, 9.20)):
    window(E, sv(v0), sv(v1), *E_UP, bars_z=[E_UP[0] + 0.75], sill=PAINT)
E.box(E.db, sv(11.7), sv(13.1), OFF, OFF + 0.012, E_UP[0], E_UP[1], WHITE, "FTDLR")     # flush light panel
# ground floor (estimates, NOTES.md): garage door (2001 FMS listing "with garage"), a service door, two windows
ga, gb = sv(2.2), sv(5.2)
hole(E, ga, gb, Z_GAR, Z_YARD + 2.66, nobot=True)
E.rect_w(E.mb, ga, gb, Z_GAR, Z_YARD + 2.66, 0.04, WHITE)
for k in range(1, 12):
    z = Z_GAR + k * 0.23
    E.box(E.db, ga + 0.02, gb - 0.02, 0.04, 0.06, z - 0.012, z + 0.012, WHITE, "FTD")
da, db_ = sv(7.6), sv(8.6)
hole(E, da, db_, Z_SVC, Z_YARD + 2.15, nobot=True)
E.rect_w(E.mb, da, db_, Z_SVC, Z_YARD + 2.15, 0.04, DARK)
E.box(E.mb, da - 0.25, db_ + 0.25, OFF, OFF + 0.80, Z_YARD + 2.40, Z_YARD + 2.48, WHITE)   # door hood
for v in (11.0, 13.0):
    window(E, sv(v) - 0.6, sv(v) + 0.6, 7.30, 8.70, sill=PAINT)
skin(E, Z_BASE, Z_COPE, BRICK)
emit_wall(E)

# ================================================================== NORTH: east part on the N passage (brick)
# The west ~24 m is the party wall with 317-319 S Craig (left as the massing's paint); u 24.5 .. 39.65 faces the
#   passage (Google 3D: brick). s = E_ - u.
NWALL_U0 = 24.5
Nw = Wall("N", (E_, N_), (W_, N_), "N")
su = lambda u: E_ - u
for u in (28.0, 33.0, 37.4):                                             # upper windows (estimate)
    window(Nw, su(u) - 0.6, su(u) + 0.6, *E_UP, bars_z=[E_UP[0] + 0.75], sill=PAINT)
skin(Nw, Z_BASE, Z_COPE, BRICK, s0=-OFF, s1=su(NWALL_U0))
Nw.rect_s(Nw.mb, su(NWALL_U0), 0.0, OFF, Z_BASE, Z_COPE, 1, BRICK)        # skin end return
emit_wall(Nw)


# ================================================================== ROOFS: coping, roof pavers, hatch, unit louvres
def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="TDNESW"):
    P = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
    b = [Vector((x, y, z0)) for x, y in P]
    t = [Vector((x, y, z1)) for x, y in P]
    if "T" in sides:
        mb.face(t, (0, 0, 1), m)
    if "D" in sides:
        mb.face(b[::-1], (0, 0, -1), m)
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        j = (i + 1) % 4
        c = (b[i] + b[j]) / 2 - (b[0] + b[2]) / 2
        mb.face([b[i], b[j], t[j], t[i]], c, m)


RM = MB()
co, ci = OFF + 0.04, PARA_W + 0.03                                        # coping: out over the skin, in over the parapet
zc0, zc1 = Z_COPE - 0.04, Z_COPE + 0.05
gbox(RM, W_ - co, W_ + ci, S_ - 0.03, N_ + 0.03, zc0, zc1, WHITE)        # W
gbox(RM, E_ - ci, E_ + co, S_ - 0.03, N_ + co, zc0, zc1, WHITE)          # E
gbox(RM, W_ + ci, E_ - ci, S_ - 0.03, S_ + ci, zc0, zc1, WHITE)          # S (party wall)
gbox(RM, W_ + ci, E_ - ci, N_ - ci, N_ + 0.03, zc0, zc1, WHITE)          # N, party-wall part
gbox(RM, NWALL_U0, E_ - ci, N_ + 0.03, N_ + co, zc0, zc1, WHITE)         # N, over the brick skin
# dark squares round the array (review, Google 3D top-down): a dense ring of ~0.5 m squares at ~0.7 m pitch on the N, S
#   and E sides, flush with the roof (ballast blocks / pavers, not skylights): 0.05 m high, no curbs, opaque dark,
#   non-colliding detail. The E column sits between the array (u 31.2) and M_RTU_3 (u 32.1).
PV_ = MB()
PAV, PIT = 0.5, 0.7


def paver(u, v):
    hz = Z(roof(u + PAV / 2, v + PAV / 2))
    gbox(PV_, u, u + PAV, v, v + PAV, hz - 0.02, hz + 0.05, DARK, "TSENW")


npu = int((31.2 - 9.6 - PAV) / PIT) + 1
u_first = 9.6 + (31.2 - 9.6 - PAV - (npu - 1) * PIT) / 2
for k in range(npu):
    paver(u_first + k * PIT, 9.05)                                          # N row
    paver(u_first + k * PIT, 0.55)                                          # S row
npv = int((9.0 - 1.0 - PAV) / PIT) + 1
for k in range(npv):
    paver(31.45, 1.0 + k * PIT)                                             # E column
emit(PV_, "F_Roof_pavers", "ROOF_DETAIL", collide=False)
# roof hatch by the NW unit
hz = Z(roof(9.5, 12.0))
gbox(RM, 9.3, 10.3, 11.6, 12.6, hz - 0.05, hz + 0.55, WHITE)
emit(RM, "F_Roofs", "ROOFS")

# rooftop unit louvres / fan grilles (detail on the massing units)
RD = MB()
UNITS = {n: (u0, u1, v0, v1, top_) for n, u0, u1, v0, v1, top_ in MS["UNITS"]}
for n in ("M_RTU_1", "M_RTU_2", "M_RTU_3"):
    u0, u1, v0, v1, top_ = UNITS[n]
    zt = Z(top_)
    zb = Z(roof(u0, v0)) + 0.15
    # louvre band on the south face
    P0, P1 = Vector((*G(u0 + 0.3, v0 - 0.012), 0)), Vector((*G(u1 - 0.3, v0 - 0.012), 0))
    RD.face([P0 + Vector((0, 0, zb + 0.15)), P1 + Vector((0, 0, zb + 0.15)), P1 + Vector((0, 0, zt - 0.25)),
             P0 + Vector((0, 0, zt - 0.25))], Vector((*G(0, -1), 0)) - Vector((*G(0, 0), 0)), DARK)
    # fan grilles on top
    for k in range(2):
        fu = u0 + (u1 - u0) * (0.3 + 0.4 * k)
        fv = (v0 + v1) / 2
        gbox(RD, fu - 0.45, fu + 0.45, fv - 0.45, fv + 0.45, zt, zt + 0.02, DARK, "T")
emit(RD, "F_Units_detail", DETAIL, collide=False)

# ================================================================== SOLAR: rack legs + module frames (detail)
SD = MB()


def panel_h(v):
    return HLO + (HHI - HLO) * (v - VLO) / (VHI - VLO)


nfr = 9
for k in range(nfr):
    u = U0 + 0.35 + (U1 - U0 - 0.70) * k / (nfr - 1)
    for v in (VLO + 0.25, 4.6, VHI - 0.35):
        zt = Z(panel_h(v) - SLAB)
        zb = Z(roof(u, v)) - 0.02
        gbox(SD, u - 0.04, u + 0.04, v - 0.04, v + 0.04, zb, zt, WHITE, "SENW")
    # rafter under the panels along the slope
    va, vb = VLO + 0.1, VHI
    za, zb_ = Z(panel_h(va) - SLAB) - 0.10, Z(panel_h(vb) - SLAB) - 0.10
    pa, pb = Vector((*G(u - 0.03, va), 0)), Vector((*G(u - 0.03, vb), 0))
    qa, qb = Vector((*G(u + 0.03, va), 0)), Vector((*G(u + 0.03, vb), 0))
    SD.face([pa + Vector((0, 0, za)), pb + Vector((0, 0, zb_)), qb + Vector((0, 0, zb_)), qa + Vector((0, 0, za))],
            (0, 0, -1), WHITE)
    for side, (p, q) in (("w", (pa, pb)), ("e", (qa, qb))):
        SD.face([p + Vector((0, 0, za)), q + Vector((0, 0, zb_)), q + Vector((0, 0, zb_ + 0.10)),
                 p + Vector((0, 0, za + 0.10))], Vector((*G(-1 if side == "w" else 1, 0), 0)) - Vector((*G(0, 0), 0)),
                WHITE)
# ballast rails on the roof under the legs
for v in (VLO + 0.25, 4.6, VHI - 0.35):
    zr = Z(roof(U0, v)) - 0.02
    gbox(SD, U0 + 0.2, U1 - 0.2, v - 0.10, v + 0.10, zr, zr + 0.08, WHITE, "TSN")
# module frames on the panel face: 4 rows along the slope (3 seams, ~1.6 m modules) and 27 portrait columns
EPS = 0.012
for f in (0.25, 0.5, 0.75):
    v = VLO + (VHI - VLO) * f
    hz = Z(panel_h(v)) + EPS
    dv = 0.02
    P = [G(U0 + 0.05, v - dv), G(U1 - 0.05, v - dv), G(U1 - 0.05, v + dv), G(U0 + 0.05, v + dv)]
    SD.face([Vector((x, y, Z(panel_h(vv)) + EPS)) for (x, y), vv in zip(P, (v - dv, v - dv, v + dv, v + dv))],
            (0, 0, 1), WHITE)
ncol = 27                                    # portrait modules, ~0.8 m (review, Google 3D top-down)
for k in range(1, ncol):
    u = U0 + (U1 - U0) * k / ncol
    P = [G(u - 0.015, VLO + 0.03), G(u + 0.015, VLO + 0.03), G(u + 0.015, VHI - 0.03), G(u - 0.015, VHI - 0.03)]
    hs = (VLO + 0.03, VLO + 0.03, VHI - 0.03, VHI - 0.03)
    SD.face([Vector((x, y, Z(panel_h(vv)) + EPS)) for (x, y), vv in zip(P, hs)], (0, 0, 1), WHITE)
emit(SD, "F_Solar_detail", "SOLAR_DETAIL", collide=False)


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

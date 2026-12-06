"""Carnegie Library of Pittsburgh - Main (Oakland), facades and roofs (PASS 2).  Not a CMU building.  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/carnegie_library_oakland.blend \
        --python blender/reference/carnegie_library_oakland/src/facades.py

1. re-execs massing.py (rebuilds CARNEGIE_LIBRARY_OAKLAND_MASSING, no save), then opens the entrance loggia: M_Loggia
   becomes a rusticated base (to 9.0), a back wall 1.6 m behind the front, two corner piers and the entablature
   (15.0-16.75).  Seen from above nothing changes, so the lidar fit does not move.
2. rebuilds every other child collection of CARNEGIE_LIBRARY_OAKLAND:
     _FACADE_S / _FACADE_W / _FACADE_N   balconies, entrance stair + terrace, loggia columns, doors
     _WINDOW_DETAIL      glass, sash bars, door leaves (no collide)
     _STONE_DETAIL       window surrounds, archivolts, roundels, courses, rustication channels, frieze panels,
                         modillion cornice, turret cornice (no collide)
     _COURT_DETAIL       light-well and stack windows (no collide)
     _ROOFS              chimney caps
     SIGN_1..SIGN_18     carved names (Schenley Dr frieze), FREE TO THE PEOPLE and the 8 court-front author tablets
3. box UVs (1 unit = 1 m), report, lidar check, save.  Evidence and numbers: NOTES.md "Facades".

Elevation (Street View: David Sadd photospheres Dec 2019 at the west stair and on the Schenley Dr lawn, Daniel Klein
Apr 2024 on the Schenley Dr walk; reference only): a smooth plinth with basement windows up to the water table (3.3),
a rusticated main storey with channel joints every ~0.55 m and rectangular windows with eared surrounds and hoods,
a band course (8.35-8.7), an ashlar upper storey with biforate round-arched windows (two lancets, a colonnette and an
oculus under one archivolt) on a sill course, roundels between the arches, a string course (~16), a plain band carrying
the carved names, a frieze of sunk panels, a modillion cornice under the corona (the massing roof solid's overhang).
"""
import json
import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "carnegie_library_oakland", "CARNEGIE_LIBRARY_OAKLAND"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__", "__file__": SRC + "massing.py"}
exec(open(SRC + "massing.py").read(), MS)            # fresh massing (no save: __name__ == "__v__")
W = MS["W"]
U_W, U_E, U_SPLIT = MS["U_W"], MS["U_E"], MS["U_SPLIT"]
NR_N_W, NR_N_E, NR_S, SR_N, SR_S = MS["NR_N_W"], MS["NR_N_E"], MS["NR_S"], MS["SR_N"], MS["SR_S"]
CR_W, CR_E = MS["CR_W"], MS["CR_E"]
MW_N, MW_S = MS["MW_N"], MS["MW_S"]
ST_U0, ST_U1, ST_V0, ST_V1, ST_TOP = MS["ST_U0"], MS["ST_U1"], MS["ST_V0"], MS["ST_V1"], MS["ST_TOP"]
LOG_U0, LOG_V0, LOG_V1, LOG_TOP = MS["LOG_U0"], MS["LOG_V0"], MS["LOG_V1"], MS["LOG_TOP"]
TUR_C, TUR_R, TUR_EAVE = MS["TUR_C"], MS["TUR_R"], MS["TUR_EAVE"]
WN_DECK, WS_BASE = MS["WN_DECK"], MS["WS_BASE"]
MASS = bpy.data.collections[TOP + "_MASSING"]

# ------------------------------------------------------------------------------------------------ materials
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


mat("MAT_GlassDark", (0.09, 0.11, 0.13), 0.06, 0.3)          # shared: punched windows read dark (Street View)
mat("MAT_DarkBronze", (0.12, 0.10, 0.08), 0.5, 0.4)          # shared: sash bars, door leaves, grilles
mat("MAT_SandstoneDark", (0.36, 0.33, 0.27), 0.9)            # channel joints, sunk roundel discs (shadowed sandstone)
STONE, DARK, GLASS, BRONZE = "MAT_Sandstone", "MAT_SandstoneDark", "MAT_GlassDark", "MAT_DarkBronze"
ROOFM, MEMB = "MAT_MetalRoof", "MAT_RoofMembrane"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


# ------------------------------------------------------------------------------------------------ clean previous pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(top.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for o in list(bpy.data.objects):
    if o.name.startswith(("SIGN_", "F_")) and not o.users_collection:
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------------------------------------ mesh builder
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def face(s, P, N, m):
        P = [Vector(p) for p in P]
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if N is not None and c.dot(N) < 0:
            P = P[::-1]
        if m not in s.mats:
            s.mats.append(m)
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s.mats.index(m))

    def obj(s, name, cname, collide=True, target=None):
        if not s.f:
            return None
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
        ob = bpy.data.objects.new(name, me)
        (target or coll(cname)).objects.link(ob)
        if not collide:
            ob["cm_collide"] = 0
        return ob


def frame_box(mb, P, ex, ey, ez, a0, a1, b0, b1, c0, c1, m, sides="xXyYzZ"):
    if a1 - a0 < 1e-4 or b1 - b0 < 1e-4 or c1 - c0 < 1e-4:
        return
    Q = lambda a, b, c: P + ex * a + ey * b + ez * c
    F = {
        "x": ([Q(a0, b0, c0), Q(a0, b1, c0), Q(a0, b1, c1), Q(a0, b0, c1)], -ex),
        "X": ([Q(a1, b0, c0), Q(a1, b1, c0), Q(a1, b1, c1), Q(a1, b0, c1)], ex),
        "y": ([Q(a0, b0, c0), Q(a1, b0, c0), Q(a1, b0, c1), Q(a0, b0, c1)], -ey),
        "Y": ([Q(a0, b1, c0), Q(a1, b1, c0), Q(a1, b1, c1), Q(a0, b1, c1)], ey),
        "z": ([Q(a0, b0, c0), Q(a1, b0, c0), Q(a1, b1, c0), Q(a0, b1, c0)], -ez),
        "Z": ([Q(a0, b0, c1), Q(a1, b0, c1), Q(a1, b1, c1), Q(a0, b1, c1)], ez),
    }
    for k in sides:
        mb.face(*F[k], m)


EZ = Vector((0, 0, 1))


def wv(u, v, z=0.0):
    return Vector((*W(u, v), z))


O2 = wv(0, 0)


class Face:
    """Vertical plane from plan point a to b (u, v); n = outward direction nuv (u, v).  s along the face, w outward."""

    def __init__(s, a, b, nuv):
        s.a, s.b = a, b
        s.p0 = wv(*a)
        d = wv(*b) - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = (wv(*nuv) - O2).normalized()

    def P(s, sv, w, z):
        return s.p0 + s.t * sv + s.n * w + EZ * z

    def box(s, mb, a0, a1, w0, w1, z0, z1, m, sides="xXyYzZ"):
        frame_box(mb, s.p0, s.t, s.n, EZ, a0, a1, w0, w1, z0, z1, m, sides)

    def rect(s, mb, a0, a1, z0, z1, w, m):
        if a1 - a0 > 1e-4 and z1 - z0 > 1e-4:
            mb.face([s.P(a0, w, z0), s.P(a1, w, z0), s.P(a1, w, z1), s.P(a0, w, z1)], s.n, m)

    def poly(s, mb, pts, w, m):
        mb.face([s.P(a, w, z) for a, z in pts], s.n, m)

    def ground(s, sv, w=1.0):
        q = s.P(sv, w, 0)
        return gz(q.x, q.y)

    def yaw(s):
        return math.atan2(s.t.y, s.t.x)


# ------------------------------------------------------------------------------------------------ 1. open the loggia
ob = bpy.data.objects.get("M_Loggia")
if ob is not None:
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
MS["PLAN"].pop("M_Loggia", None)
LOG_BACK = LOG_U0 + 1.6            # back (window) wall of the colonnade
Z_LOG_BASE, Z_LOG_ENT = 9.0, 15.0  # podium top (column bases) / entablature soffit
PIER = 0.8
lg_ring = MS["rect"](LOG_U0, CR_W + 0.3, LOG_V0, LOG_V1)
box = MS["box"]
box("M_Loggia_Base", LOG_U0, CR_W + 0.3, LOG_V0, LOG_V1, MS["gz"](lg_ring), Z_LOG_BASE)
box("M_Loggia_Back", LOG_BACK, CR_W + 0.3, LOG_V0 + PIER, LOG_V1 - PIER, Z_LOG_BASE - 0.05, Z_LOG_ENT + 0.05)
box("M_Loggia_PierS", LOG_U0, CR_W + 0.3, LOG_V0, LOG_V0 + PIER, Z_LOG_BASE - 0.05, Z_LOG_ENT + 0.05)
box("M_Loggia_PierN", LOG_U0, CR_W + 0.3, LOG_V1 - PIER, LOG_V1, Z_LOG_BASE - 0.05, Z_LOG_ENT + 0.05)
box("M_Loggia_Top", LOG_U0, CR_W + 0.3, LOG_V0, LOG_V1, Z_LOG_ENT, LOG_TOP)
(MS["Path"](SRC) / "_plan.json").write_text(json.dumps(MS["PLAN"]))

# ------------------------------------------------------------------------------------------------ occlusion test
mobjs = [o for o in MASS.objects if o.type == "MESH"]
BVH = {o.name: BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],
                                    [tuple(p.vertices) for p in o.data.polygons]) for o in mobjs}


def inside_mass(p):
    for name, bv in BVH.items():
        loc, nrm, idx, dist = bv.find_nearest(p)
        if loc is not None and (p - loc).dot(nrm) < -1e-3:
            return True
    return False


def clear(f, s0, s1, z0, z1, w=0.35):
    """True when the wall area s0..s1 x z0..z1 is open (not covered by another massing volume)"""
    for a in (s0, (s0 + s1) / 2, s1):
        for z in (z0, (z0 + z1) / 2, z1):
            if inside_mass(f.P(a, w, z)):
                return False
    return True


# ------------------------------------------------------------------------------------------------ section levels
Z_WT = 3.3                  # water table (main-floor level 3.3-3.6; entrance terrace 3.2)
Z_BAND = (8.35, 8.7)        # band course between the rusticated main storey and the ashlar upper storey
Z_SILL = (10.45, 10.6)      # sill course of the arched windows
Z_RW = (4.7, 7.3)           # main-storey rectangular windows
Z_AW_SILL, Z_AW_SPRING = 10.6, 13.15
Z_ROUNDEL = 15.2
Z_STRING = (15.85, 16.05)
Z_NAMES = (16.3, 16.9)      # carved names in the plain band above the string course
Z_FRIEZE = (17.2, 18.5)     # sunk frieze panels
Z_BED = (18.6, 18.8)        # bed mould under the modillions
JOINT_P = 0.55              # channel-joint pitch of the rusticated storey

st = MB()      # stone detail (no collide)
wd = MB()      # glass + bronze (no collide)
cd = MB()      # court / well windows (no collide)
OPEN = {}      # face id -> [(s0, s1, z0, z1)] openings (for the channel joints and courses)


def opening(fid, s0, s1, z0, z1):
    OPEN.setdefault(fid, []).append((s0, s1, z0, z1))


def arc_pts(sc, zp, r, n=8, a0=math.pi, a1=0.0):
    return [(sc + r * math.cos(a0 + (a1 - a0) * k / n), zp + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]


def arch_band(f, mb, sc, zp, r_in, r_out, w0, w1, m, n=8):
    """semicircular moulding (archivolt) between radii r_in and r_out, from w0 to w1 off the wall"""
    A = arc_pts(sc, zp, r_in, n)
    B = arc_pts(sc, zp, r_out, n)
    for k in range(n):
        th = math.pi * (1 - (k + 0.5) / n)
        rad = f.t * math.cos(th) + EZ * math.sin(th)
        mb.face([f.P(A[k][0], w1, A[k][1]), f.P(A[k + 1][0], w1, A[k + 1][1]), f.P(B[k + 1][0], w1, B[k + 1][1]),
                 f.P(B[k][0], w1, B[k][1])], f.n, m)
        mb.face([f.P(B[k][0], w0, B[k][1]), f.P(B[k + 1][0], w0, B[k + 1][1]), f.P(B[k + 1][0], w1, B[k + 1][1]),
                 f.P(B[k][0], w1, B[k][1])], rad, m)
        mb.face([f.P(A[k][0], w0, A[k][1]), f.P(A[k + 1][0], w0, A[k + 1][1]), f.P(A[k + 1][0], w1, A[k + 1][1]),
                 f.P(A[k][0], w1, A[k][1])], -rad, m)


def disc(f, mb, sc, zc, r, w, m, n=10):
    f.poly(mb, [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)], w, m)


def roundel(f, sc, zc, r_out=0.45, r_in=0.31, proud=0.08, n=12):
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        pi0 = (sc + r_in * math.cos(a0), zc + r_in * math.sin(a0))
        pi1 = (sc + r_in * math.cos(a1), zc + r_in * math.sin(a1))
        po0 = (sc + r_out * math.cos(a0), zc + r_out * math.sin(a0))
        po1 = (sc + r_out * math.cos(a1), zc + r_out * math.sin(a1))
        st.face([f.P(pi0[0], proud, pi0[1]), f.P(pi1[0], proud, pi1[1]), f.P(po1[0], proud, po1[1]),
                 f.P(po0[0], proud, po0[1])], f.n, STONE)
        am = (a0 + a1) / 2
        st.face([f.P(po0[0], 0, po0[1]), f.P(po1[0], 0, po1[1]), f.P(po1[0], proud, po1[1]), f.P(po0[0], proud, po0[1])],
                f.t * math.cos(am) + EZ * math.sin(am), STONE)
    disc(f, st, sc, zc, r_in + 0.01, 0.012, DARK, n)


def rect_window(f, fid, sc, hw, z0, z1, hood=True, grid=True):
    """main-storey window: glass, eared stone surround, sill, hood moulding; sash bars"""
    f.rect(wd, sc - hw, sc + hw, z0, z1, 0.012, GLASS)
    S = 0.2
    f.box(st, sc - hw - S, sc - hw, 0, 0.12, z0, z1 + S, STONE, "YxX")
    f.box(st, sc + hw, sc + hw + S, 0, 0.12, z0, z1 + S, STONE, "YxX")
    f.box(st, sc - hw, sc + hw, 0, 0.12, z1, z1 + S, STONE, "Yz")
    f.box(st, sc - hw - 0.32, sc + hw + 0.32, 0, 0.17, z0 - 0.16, z0, STONE, "YZzxX")       # sill
    if hood:
        f.box(st, sc - hw - 0.35, sc + hw + 0.35, 0, 0.24, z1 + S, z1 + S + 0.2, STONE, "YZzxX")
    if grid:
        f.box(wd, sc - 0.03, sc + 0.03, 0.012, 0.05, z0, z1, BRONZE, "YxX")
        zt = z0 + (z1 - z0) * 0.68
        f.box(wd, sc - hw, sc + hw, 0.012, 0.05, zt - 0.03, zt + 0.03, BRONZE, "YzZ")
    opening(fid, sc - hw - S, sc + hw + S, z0 - 0.16, z1 + S + 0.2)


def arch_window(f, fid, sc, a, zs, zp, biforate=True, glass_mb=None):
    """upper-storey round-arched window of half-width a: archivolt + jambs, sill; two lancets under one arch with a
    colonnette and an oculus (biforate), else one light with a transom"""
    gm = glass_mb or wd
    S = 0.24
    f.box(st, sc - a - S, sc - a, 0, 0.12, zs, zp, STONE, "YxX")
    f.box(st, sc + a, sc + a + S, 0, 0.12, zs, zp, STONE, "YxX")
    arch_band(f, st, sc, zp, a, a + S, 0, 0.12, STONE)
    f.box(st, sc - a - 0.3, sc + a + 0.3, 0, 0.16, zs - 0.15, zs, STONE, "YZzxX")
    if biforate:
        cw = 0.08
        b = (a - cw) / 2
        for sl in (sc - cw - b, sc + cw + b):
            pts = [(sl - b, zs), (sl + b, zs)] + arc_pts(sl, zp, b, 6, 0.0, math.pi)
            f.poly(gm, pts, 0.012, GLASS)
            arch_band(f, st, sl, zp, b, b + 0.07, 0, 0.05, STONE, 6)
            f.box(gm, sl - b, sl + b, 0.012, 0.045, zp - 0.03, zp + 0.03, BRONZE, "YzZ")
        f.box(st, sc - cw, sc + cw, 0, 0.07, zs, zp + 0.08, STONE, "YxXZ")              # colonnette
        disc(f, gm, sc, zp + b + 0.5 * (a - b), min(0.2, 0.45 * (a - b)), 0.012, GLASS, 8)   # oculus
    else:
        pts = [(sc - a, zs), (sc + a, zs)] + arc_pts(sc, zp, a, 8, 0.0, math.pi)
        f.poly(gm, pts, 0.012, GLASS)
        f.box(gm, sc - a, sc + a, 0.012, 0.045, zp - 0.03, zp + 0.03, BRONZE, "YzZ")
        f.box(gm, sc - 0.03, sc + 0.03, 0.012, 0.045, zs, zp + a, BRONZE, "YxX")
    opening(fid, sc - a - S, sc + a + S, zs - 0.15, zp + a + S)


def basement_window(f, fid, sc, hw=0.6, z0=2.05, z1=2.85):
    if f.ground(sc, 1.0) > z0 - 0.15:
        return
    f.rect(wd, sc - hw, sc + hw, z0, z1, 0.072, GLASS)
    for k in (-1, 0, 1):
        x = sc + k * hw / 2
        f.box(wd, x - 0.02, x + 0.02, 0.072, 0.1, z0, z1, BRONZE, "YxX")
    f.box(st, sc - hw - 0.12, sc + hw + 0.12, 0.06, 0.14, z0 - 0.1, z0, STONE, "YZxX")


def cut(iv, holes):
    out = [iv]
    for h0, h1 in holes:
        nxt = []
        for a, b in out:
            if h1 <= a or h0 >= b:
                nxt.append((a, b))
                continue
            if h0 > a:
                nxt.append((a, h0))
            if h1 < b:
                nxt.append((h1, b))
        out = nxt
    return [(a, b) for a, b in out if b - a > 0.08]


def course(f, fid, s0, s1, z0, z1, proud, m=STONE, mb=None, ends=True):
    """horizontal moulding s0..s1 (cut where an opening crosses it)"""
    mb = mb or st
    holes = [(a, b) for a, b, oz0, oz1 in OPEN.get(fid, []) if oz0 < z1 and oz1 > z0]
    for a, b in cut((s0, s1), holes):
        f.box(mb, a, b, 0, proud, z0, z1, m, "YZz" + ("xX" if ends else ""))


def channels(f, fid, s0, s1, z_lo, z_hi):
    """rusticated storey: horizontal channel joints every JOINT_P from the water table up"""
    z = Z_WT + JOINT_P
    while z < z_hi - 0.1:
        if z > z_lo + 0.1:
            holes = [(a, b) for a, b, oz0, oz1 in OPEN.get(fid, []) if oz0 < z < oz1]
            for a, b in cut((s0, s1), holes):
                f.rect(st, a, b, z - 0.025, z + 0.025, 0.006, DARK)
        z += JOINT_P


def plinth(f, s0, s1):
    """smooth plinth to the water table, a water-table moulding on top"""
    g = min(f.ground(s0 + 0.2), f.ground((s0 + s1) / 2), f.ground(s1 - 0.2))
    f.box(st, s0, s1, 0, 0.06, g - 0.4, Z_WT - 0.2, STONE, "YxX")
    f.box(st, s0 - 0.06, s1 + 0.06, 0, 0.14, Z_WT - 0.2, Z_WT, STONE, "YZzxX")


def cornice_main(f, s0, s1, zb):
    """frieze panels, bed mould and modillions under a roof solid whose band bottom is zb"""
    f.box(st, s0, s1, 0, 0.2, Z_BED[0], zb - 0.26, STONE, "YZz")
    s = s0 + 0.45
    while s < s1 - 0.3:
        f.box(st, s - 0.08, s + 0.08, 0, 0.5, zb - 0.26, zb - 0.005, STONE, "YxXz")
        s += 0.9


def frieze_panels(f, centres, half):
    z0, z1 = Z_FRIEZE
    for sc in centres:
        a, b = sc - half, sc + half
        f.box(st, a, b, 0, 0.05, z1 - 0.08, z1, STONE, "YZz")
        f.box(st, a, b, 0, 0.05, z0, z0 + 0.08, STONE, "YZz")
        f.box(st, a, a + 0.08, 0, 0.05, z0 + 0.08, z1 - 0.08, STONE, "YxX")
        f.box(st, b - 0.08, b, 0, 0.05, z0 + 0.08, z1 - 0.08, STONE, "YxX")


# roof band bottoms (the cornice corona of the roof solids)
ZB_N = MS["RIDGE"] - MS["SL"] * (MS["NR_RV"] - (NR_S - MS["OH"])) - MS["BAND"]
ZB_S = MS["RIDGE"] - MS["SL"] * (MS["SR_RV"] - (SR_S - MS["OH"])) - MS["BAND"]
ZB_C = MS["CR_CREST"] - MS["CR_SW"] * (MS["CR_CW"] - (CR_W - 0.3)) - MS["BAND"]
AW = 0.95                   # half-width of the arched windows on the main fronts


def elevation(fid, f, bays, upper_bays=None, s0=0.0, s1=None, zb=ZB_S, names=False, low=False, a=AW,
              rects=True, roundels=True, frieze=True, rect_hw=0.75):
    """one main-front wall: plinth, basement + main-storey windows, band, arched upper windows, roundels, courses,
    frieze, cornice.  bays: centres of the main-storey windows; upper_bays: of the arched windows (default: bays)"""
    s1 = f.L if s1 is None else s1
    ub = bays if upper_bays is None else upper_bays
    for sc in bays:
        if rects:
            rect_window(f, fid, sc, rect_hw, *Z_RW)
            basement_window(f, fid, sc)
    for sc in ub:
        arch_window(f, fid, sc, a, Z_AW_SILL, Z_AW_SPRING)
    plinth(f, s0, s1)
    channels(f, fid, s0, s1, Z_WT, Z_BAND[0])
    course(f, fid, s0, s1, *Z_BAND, 0.2)
    course(f, fid, s0, s1, *Z_SILL, 0.1)
    course(f, fid, s0, s1, Z_AW_SPRING - 0.06, Z_AW_SPRING + 0.08, 0.06)              # impost course
    if roundels:
        pts = sorted(ub)
        mids = [(p + q) / 2 for p, q in zip(pts, pts[1:])]
        if pts:
            mids += [pts[0] - (pts[1] - pts[0]) / 2 if len(pts) > 1 else pts[0] - 2.1,
                     pts[-1] + (pts[-1] - pts[-2]) / 2 if len(pts) > 1 else pts[-1] + 2.1]
        for m in mids:
            if s0 + 0.6 < m < s1 - 0.6:
                roundel(f, m, Z_ROUNDEL if not low else Z_ROUNDEL - 0.1)
    if low:                  # the court front: its corona is lower (band bottom ~16.7)
        f.box(st, s0, s1, 0, 0.2, zb - 0.42, zb - 0.26, STONE, "YZz")
        s = s0 + 0.45
        while s < s1 - 0.3:
            f.box(st, s - 0.08, s + 0.08, 0, 0.45, zb - 0.26, zb - 0.005, STONE, "YxXz")
            s += 0.9
        course(f, fid, s0, s1, 15.75, 15.92, 0.1)
        return
    course(f, fid, s0, s1, *Z_STRING, 0.14)
    if frieze:
        pts = sorted(ub)
        if len(pts) > 1:
            half = (pts[1] - pts[0]) / 2 - 0.2
        else:
            half = 1.6
        frieze_panels(f, pts, half)
    cornice_main(f, s0, s1, zb)


# ------------------------------------------------------------------------------------------------ 2a. south front
fS = Face((U_W, SR_S), (U_E, SR_S), (0, -1))
TUR_S0 = TUR_C[0] - TUR_R - U_W            # turret span on the south face (s)
TUR_S1 = TUR_C[0] + TUR_R - U_W
S_END = -464.85 - U_W                      # the Natural History south wing abuts east of u -464.85
west_bays = [3.85, 8.05, 12.25]
n_e = 7                                    # 7 bays between the turret and the NH wing (Apr 2024 pano)
pitch_e = (S_END - TUR_S1) / n_e
east_bays = [TUR_S1 + pitch_e * (k + 0.5) for k in range(n_e)]
elevation("S", fS, west_bays, s0=0.0, s1=TUR_S0, zb=ZB_S)
elevation("S", fS, east_bays, s0=TUR_S1, s1=S_END, zb=ZB_S)
# the courses, frieze and cornice run on behind the turret's top (the turret cornice is lower, 17.2)
fS.box(st, TUR_S0, TUR_S1, 0, 0.14, TUR_EAVE + 0.05, TUR_EAVE + 0.25, STONE, "YZz")
cornice_main(fS, TUR_S0, TUR_S1, ZB_S)

# ------------------------------------------------------------------------------------------------ 2b. turret
cu, cv = TUR_C
NSEG = 12
arc = [(cu + TUR_R * math.cos(math.pi + math.pi * k / NSEG), cv + TUR_R * math.sin(math.pi + math.pi * k / NSEG))
       for k in range(NSEG + 1)]
TSEG = []
for k in range(NSEG):
    th = math.pi + math.pi * (k + 0.5) / NSEG
    TSEG.append(Face(arc[k], arc[k + 1], (math.cos(th), math.sin(th))))
T_WIN = (1, 4, 7, 10)                       # window segments (4 windows on two levels, Street View Dec 2019 / Apr 2024)
T_DOOR = 10                                 # the door at grade on the turret's east flank (Apr 2024 pano)
for k, f in enumerate(TSEG):
    fid = f"T{k}"
    sc = f.L / 2
    if k in T_WIN:
        if k == T_DOOR:
            g = f.ground(sc, 1.0)
            f.rect(wd, sc - 0.55, sc + 0.55, g, g + 2.5, 0.015, BRONZE)
            f.box(st, sc - 0.71, sc - 0.55, 0, 0.12, g, g + 2.66, STONE, "YxX")
            f.box(st, sc + 0.55, sc + 0.71, 0, 0.12, g, g + 2.66, STONE, "YxX")
            f.box(st, sc - 0.71, sc + 0.71, 0, 0.16, g + 2.5, g + 2.75, STONE, "YZzxX")
            opening(fid, sc - 0.71, sc + 0.71, g - 1, g + 2.75)
        else:
            basement_window(f, fid, sc, 0.45)
        rect_window(f, fid, sc, 0.5, *Z_RW, hood=False)
        arch_window(f, fid, sc, 0.55, Z_AW_SILL, Z_AW_SPRING)
    plinth(f, 0, f.L)
    channels(f, fid, 0, f.L, Z_WT, Z_BAND[0])
    course(f, fid, -0.02, f.L + 0.02, *Z_BAND, 0.2, ends=False)
    course(f, fid, -0.02, f.L + 0.02, *Z_SILL, 0.1, ends=False)
    course(f, fid, -0.02, f.L + 0.02, Z_AW_SPRING - 0.06, Z_AW_SPRING + 0.08, 0.06, ends=False)
    course(f, fid, -0.02, f.L + 0.02, *Z_STRING, 0.14, ends=False)
    f.box(st, -0.03, f.L + 0.03, 0, 0.18, 16.45, 16.75, STONE, "YZz")                    # turret bed mould
    f.box(st, -0.05, f.L + 0.05, 0, 0.42, 16.75, TUR_EAVE - 0.04, STONE, "YZz")          # turret corona
for k in (2.5, 5.5, 8.5):                  # roundels between the upper windows (on the chord at that angle)
    th0 = math.pi + math.pi * (k - 0.5) / NSEG
    th1 = math.pi + math.pi * (k + 0.5) / NSEG
    a_ = (cu + TUR_R * math.cos(th0), cv + TUR_R * math.sin(th0))
    b_ = (cu + TUR_R * math.cos(th1), cv + TUR_R * math.sin(th1))
    thm = (th0 + th1) / 2
    fr = Face(a_, b_, (math.cos(thm), math.sin(thm)))
    roundel(fr, fr.L / 2, Z_ROUNDEL - 0.3, 0.36, 0.25, 0.12)

# ------------------------------------------------------------------------------------------------ 2c. west pavilions
fWS = Face((U_W, SR_S), (U_W, SR_N), (-1, 0))
fWN = Face((U_W, NR_S), (U_W, NR_N_W), (-1, 0))
pav_bays = {"WS": [3.85, 8.05, 12.25], "WN": [3.9, 8.1, 12.3]}
elevation("WS", fWS, pav_bays["WS"], zb=ZB_S)
elevation("WN", fWN, pav_bays["WN"], zb=ZB_N)
FW = MB()      # balconies, stair, loggia (collide)
for fid, f in (("WS", fWS), ("WN", fWN)):
    bs = pav_bays[fid]
    a, b = bs[0] - 1.9, bs[-1] + 1.9
    f.box(FW, a, b, 0, 0.9, 9.55, 9.85, STONE)                                    # slab
    f.box(FW, a - 0.05, b + 0.05, 0, 0.95, 9.85, 9.95, STONE, "yYzZxX")
    f.box(FW, a, b, 0.7, 0.9, 9.95, 10.75, STONE, "yYxXz")                         # solid balustrade (carved panels)
    f.box(FW, a, a + 0.2, 0, 0.7, 9.95, 10.75, STONE, "xXZ")
    f.box(FW, b - 0.2, b, 0, 0.7, 9.95, 10.75, STONE, "xXZ")
    f.box(FW, a - 0.05, b + 0.05, 0, 0.98, 10.75, 10.9, STONE, "yYzZxX")            # rail
    for x in [a + 0.3] + [(p + q) / 2 for p, q in zip(bs, bs[1:])] + [b - 0.3]:     # brackets
        f.box(FW, x - 0.15, x + 0.15, 0, 0.75, 9.1, 9.55, STONE, "yYxXz")
        f.box(FW, x - 0.12, x + 0.12, 0, 0.4, 8.7, 9.1, STONE, "yYxXz")
    for sc in [(p + q) / 2 for p, q in zip(bs, bs[1:])]:                            # sunk balustrade panels
        f.rect(st, sc - 1.0, sc + 1.0, 10.1, 10.6, 0.905, DARK)
    for sc in bs:
        f.rect(st, sc - 1.2, sc + 1.2, 10.1, 10.6, 0.905, DARK)
# carved names on the pavilions' frieze band: not legible in the Dec 2019 pano -> one note panel each
SIGNS = []


def sign(f, sc, half, text, z0=Z_NAMES[0], z1=Z_NAMES[1]):
    mb = MB()
    f.box(mb, sc - half, sc + half, 0.0, 0.025, z0, z1, STONE)
    o = mb.obj(f"SIGN_{len(SIGNS) + 1}", "SIGN_DETAIL", collide=False)
    o["text"] = text
    SIGNS.append((o.name, text))
    return o


# ------------------------------------------------------------------------------------------------ 2d. pavilion returns, court
fRS = Face((U_W, SR_N), (CR_W, SR_N), (0, 1))          # SW pavilion's north return (faces the court)
fRN = Face((CR_W, NR_S), (U_W, NR_S), (0, -1))         # NW pavilion's south return
elevation("RS", fRS, [3.1, 7.2], zb=ZB_S)
elevation("RN", fRN, [3.1, 7.2], zb=ZB_N)
fC = Face((CR_W, SR_N), (CR_W, NR_S), (-1, 0))         # court front (runs north)
L0, L1 = LOG_V0 - SR_N, LOG_V1 - SR_N                  # loggia span on the court front
AC = 0.8
up_s = [1.8, 4.6, 7.4, 10.2]
up_n = [fC.L - x for x in up_s]
# export pass (review defect 4): four main-storey (and basement) windows a side, one under each arched window
elevation("C", fC, up_s, up_s, s0=0.0, s1=L0, zb=ZB_C, low=True, a=AC, rect_hw=0.65)
elevation("C", fC, up_n, up_n, s0=L1, s1=fC.L, zb=ZB_C, low=True, a=AC, rect_hw=0.65)

# NW pavilion: the 3.6 m of its north face west of the Music Hall auditorium (u -518.9): courses only
fN = Face((-518.9, NR_N_W), (U_W, NR_N_W), (0, 1))
plinth(fN, 0, fN.L)
channels(fN, "N", 0, fN.L, Z_WT, Z_BAND[0])
for zz, p in ((Z_BAND, 0.2), (Z_SILL, 0.1), (Z_STRING, 0.14)):
    course(fN, "N", 0, fN.L, *zz, p)
cornice_main(fN, 0, fN.L, ZB_N)
roundel(fN, fN.L / 2, Z_ROUNDEL)

# ------------------------------------------------------------------------------------------------ 2e. entrance loggia
fL = Face((LOG_U0, LOG_V0), (LOG_U0, LOG_V1), (-1, 0))
Z_TER = 3.2                     # terrace at the top of the stair (lidar 3.22-3.26)
DOORS = [fL.L / 2 - 2.9, fL.L / 2, fL.L / 2 + 2.9]
for sc in DOORS:                # three arched doorways: dark double doors, a glazed fanlight
    a, zp = 0.95, 6.15
    fL.rect(wd, sc - a, sc + a, Z_TER, zp, 0.015, BRONZE)
    fL.box(wd, sc - 0.02, sc + 0.02, 0.015, 0.05, Z_TER, zp, BRONZE, "YxX")
    fL.poly(wd, [(sc - a, zp), (sc + a, zp)] + arc_pts(sc, zp, a, 8, 0.0, math.pi), 0.015, GLASS)
    fL.box(wd, sc - a, sc + a, 0.015, 0.06, zp - 0.05, zp + 0.05, BRONZE, "YzZ")
    fL.box(st, sc - a - 0.3, sc - a, 0, 0.14, Z_TER, zp, STONE, "YxX")
    fL.box(st, sc + a, sc + a + 0.3, 0, 0.14, Z_TER, zp, STONE, "YxX")
    arch_band(fL, st, sc, zp, a, a + 0.3, 0, 0.14, STONE)
    fL.box(st, sc - 0.12, sc + 0.12, 0, 0.18, zp + a - 0.05, zp + a + 0.35, STONE, "YxXZz")   # keystone
    opening("L", sc - a - 0.3, sc + a + 0.3, Z_TER - 1, zp + a + 0.35)
for x in (DOORS[0] - 1.5, DOORS[-1] + 1.5):                     # bronze lanterns beside the outer doors
    fL.box(wd, x - 0.1, x + 0.1, 0.14, 0.4, 4.9, 5.4, BRONZE)
INSCR = (fL.L / 2 - 4.2, fL.L / 2 + 4.2, 7.6, 8.2)          # "FREE TO THE PEOPLE" band over the doors (defect 1)
opening("L", INSCR[0] - 0.1, INSCR[1] + 0.1, INSCR[2] - 0.08, INSCR[3] + 0.08)
channels(fL, "L", 0, fL.L, Z_TER, Z_BAND[0])
course(fL, "L", -0.1, fL.L + 0.1, *Z_BAND, 0.2)
fL.box(st, -0.1, fL.L + 0.1, 0, 0.12, Z_LOG_BASE - 0.3, Z_LOG_BASE, STONE, "YZz")      # podium cap
# colonnade: coupled columns at each pier and four single ones (8 shafts) between the corner piers, windows in the back wall behind them
c0, c1 = PIER, fL.L - PIER
_pair = [c0 + 0.45, c0 + 1.35]                    # coupled columns against each pier (Jun 2014 pano: 8 shafts)
_a, _b = c0 + 1.35, c1 - 1.35
cols = _pair + [_a + (_b - _a) * k / 5 for k in range(1, 5)] + [c1 - 1.35, c1 - 0.45]
NCOL = len(cols)
COL_W = -0.75                    # column axis behind the loggia front (w)


def column_mesh(H, r0=0.3, r1=0.26, n=12):
    bm = bmesh.new()
    rings = []
    for z, r in ((0.32, r0 + 0.02), (0.42, r0), (H - 0.55, r1), (H - 0.45, r1 + 0.04)):
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * (k + 0.5) / n), r * math.sin(2 * math.pi * (k + 0.5) / n), z))
                      for k in range(n)])
    for A_, B_ in zip(rings, rings[1:]):
        for k in range(n):
            l = (k + 1) % n
            bm.faces.new((A_[k], A_[l], B_[l], B_[k]))

    def bx(x0, x1, y0, y1, z0, z1):
        v = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in q])

    bx(-0.42, 0.42, -0.42, 0.42, 0.0, 0.32)          # plinth
    bx(-0.36, 0.36, -0.36, 0.36, H - 0.45, H - 0.2)  # capital (Ionic cushion, simplified)
    bx(-0.45, 0.45, -0.45, 0.45, H - 0.2, H)         # abacus
    # no recalc_face_normals: it flipped the open shaft tube (review defect 3).  The quads (A[k], A[l], B[l], B[k]) of
    # the CCW rings already face out, and the boxes are wound outward.
    bad = 0
    for f in bm.faces:
        f.normal_update()
        c = f.calc_center_median()
        if math.hypot(c.x, c.y) > 0.2 and abs(f.normal.z) < 0.9 and abs(c.x) < 0.35 and abs(c.y) < 0.35:
            bad += (f.normal.x * c.x + f.normal.y * c.y) <= 0
    print("COLUMN shaft faces facing in:", bad)
    me = bpy.data.meshes.new("F_LoggiaColumn")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[STONE])
    return me


COL_ME = column_mesh(Z_LOG_ENT - Z_LOG_BASE)
for i, sc in enumerate(cols):
    o = bpy.data.objects.new(f"F_LoggiaColumn_{i + 1}", COL_ME)
    o.matrix_world = Matrix.Translation(fL.P(sc, COL_W, Z_LOG_BASE)) @ Matrix.Rotation(fL.yaw(), 4, "Z")
    coll("FACADE_W").objects.link(o)
fLB = Face((LOG_BACK, LOG_V0 + PIER), (LOG_BACK, LOG_V1 - PIER), (-1, 0))   # back wall of the colonnade
for k in range(1, NCOL - 2):                       # a window in each bay between the coupled pairs
    sc = (cols[k] + cols[k + 1]) / 2 - PIER
    fLB.rect(wd, sc - 0.6, sc + 0.6, 9.7, 14.0, 0.012, GLASS)
    fLB.box(wd, sc - 0.03, sc + 0.03, 0.012, 0.05, 9.7, 14.0, BRONZE, "YxX")
    for zt in (11.9, 13.2):
        fLB.box(wd, sc - 0.6, sc + 0.6, 0.012, 0.05, zt - 0.03, zt + 0.03, BRONZE, "YzZ")
    fLB.box(st, sc - 0.78, sc + 0.78, 0, 0.1, 14.0, 14.2, STONE, "YZz")
# entablature mouldings + cornice cap on the loggia (front and both returns)
for f_, s0_, s1_ in ((fL, -0.02, fL.L + 0.02),):
    f_.box(st, s0_, s1_, 0, 0.08, Z_LOG_ENT + 0.55, Z_LOG_ENT + 0.65, STONE, "YZz")
    f_.box(st, s0_, s1_, 0, 0.18, LOG_TOP - 0.55, LOG_TOP - 0.35, STONE, "YZz")
    f_.box(FW, s0_ - 0.3, s1_ + 0.3, 0, 0.45, LOG_TOP - 0.35, LOG_TOP, STONE, "yYZzxX")
for fside in (Face((LOG_U0, LOG_V0), (CR_W, LOG_V0), (0, -1)), Face((CR_W, LOG_V1), (LOG_U0, LOG_V1), (0, 1))):
    fside.box(FW, 0, fside.L, 0, 0.45, LOG_TOP - 0.35, LOG_TOP, STONE, "yYZzxX")
    fside.box(st, 0, fside.L, 0, 0.2, Z_BAND[0], Z_BAND[1], STONE, "YZzxX")
    fside.box(st, 0, fside.L, 0, 0.12, Z_LOG_BASE - 0.3, Z_LOG_BASE, STONE, "YZz")

# entrance stair (Street View Dec 2019: ten risers between low cheek blocks, a landing at the doors)
fst = Face((LOG_U0, LOG_V1 - 1.0), (LOG_U0, LOG_V0 + 1.0), (-1, 0))     # runs south, outward = west
g_foot = fst.ground(fst.L / 2, 6.5)
NR = 10
rise = (Z_TER - g_foot) / NR
prof = [(-0.05, g_foot - 0.4), (-0.05, Z_TER), (2.2, Z_TER)]
for k in range(1, NR):
    prof += [(2.2 + 0.4 * (k - 1), Z_TER - rise * k), (2.2 + 0.4 * k, Z_TER - rise * k)]
prof += [(2.2 + 0.4 * (NR - 1), g_foot - 0.4)]
SB = MB()


def extrude(f, mb, s0, s1, prof, m):
    pa = [f.P(s0, w, z) for w, z in prof]
    pb = [f.P(s1, w, z) for w, z in prof]
    mb.face(pa, -f.t, m)
    mb.face(pb[::-1], f.t, m)
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        mb.face([pa[i], pa[j], pb[j], pb[i]], None, m)


extrude(fst, SB, 0.0, fst.L, prof, STONE)
STAIR_LEN = 2.2 + 0.4 * (NR - 1)
cheek = [(-0.05, g_foot - 0.4), (-0.05, Z_TER + 0.45), (2.0, Z_TER + 0.45), (STAIR_LEN - 0.9, g_foot + 0.75),
         (STAIR_LEN - 0.9, g_foot - 0.4)]
for s_a, s_b in ((-0.8, 0.0), (fst.L, fst.L + 0.8)):                     # sloped cheek walls, a block at the foot
    extrude(fst, SB, s_a, s_b, cheek, STONE)
    fst.box(SB, s_a - 0.1, s_b + 0.1, STAIR_LEN - 1.1, STAIR_LEN + 0.1, g_foot - 0.4, g_foot + 1.0, STONE)
o = SB.obj("F_EntranceStair", "FACADE_W")
_bm = bmesh.new(); _bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(_bm, faces=_bm.faces); _bm.to_mesh(o.data); _bm.free()
FW.obj("F_Balconies_Loggia", "FACADE_W")

# ------------------------------------------------------------------------------------------------ 2f. names (SIGN panels)
# Schenley Dr frieze band, one name per bay east of the turret (Dec 2019 pano, 16-25 deg FOV): RVMFORD, FVLTON, WATT
# legible (V for U); the fourth starts STEP...; the three bays toward the Natural History wing were behind a tree or
# too blurred to read.  No names on the band west of / over the turret (blank there).
NAMES = ["RVMFORD", "FVLTON", "WATT",
         "(fourth name on the Schenley Dr frieze: only STEP... legible in the Dec 2019 pano, probably STEPHENSON)",
         "(carved name on the Schenley Dr frieze, not legible in the Dec 2019 / Apr 2024 imagery)",
         "(carved name on the Schenley Dr frieze, not legible in the Dec 2019 / Apr 2024 imagery)",
         "(carved name on the Schenley Dr frieze, not legible in the Dec 2019 / Apr 2024 imagery)"]
for sc, t in zip(east_bays, NAMES):
    sign(fS, sc, 1.5, t)
sign(fWS, fWS.L / 2, 6.0, "(carved band on the SW pavilion's west frieze; lettering not legible in the Dec 2019 pano)")
sign(fWN, fWN.L / 2, 6.0, "(carved band on the NW pavilion's west frieze; lettering not legible in the Dec 2019 pano)")
# Main entrance (export pass, review defect 1; Jun 2014 west-stair pano read at 15-20 deg FOV by the reviewer):
# the inscription over the three doors and the eight three-name author tablets under the court front's arched windows.
sign(fL, fL.L / 2, (INSCR[1] - INSCR[0]) / 2, "FREE TO THE PEOPLE", INSCR[2], INSCR[3])
TABLETS = [  # (s on fC, wording): north half from the outer bay inward, south half from the loggia outward
    (up_n[0], "\n".join(["HOMER", "HERODOTUS", "CICERO"])),
    (up_n[1], "\n".join(["VIRGIL", "CHAUCER", "TASSO"])),
    (up_n[2], "\n".join(["SHAKESPEARE", "JONSON", "MILTON"])),
    (up_n[3], "\n".join(["MOLIERE", "POPE", "VOLTAIRE"])),
    (up_s[3], "\n".join(["GOLDSMITH", "GOETHE", "SCOTT"])),
    (up_s[2], "\n".join(["IRVING", "MACAULAY", "LONGFELLOW"])),
    (up_s[1], "(court-front tablet, south half, 3rd from the loggia: three carved names, the first starts TH..., "
              "the rest hidden by a tree in the Jun 2014 pano)"),
    (up_s[0], "(court-front tablet, south half, outer bay: three carved names, hidden by a tree in the Jun 2014 pano)"),
]
Z_TAB = (9.0, 9.95)
for sc, t in TABLETS:
    fC.rect(st, sc - 1.25, sc + 1.25, Z_TAB[0] - 0.1, Z_TAB[1] + 0.1, 0.006, DARK)      # sunk frame (shadowed joint)
    sign(fC, sc, 1.15, t, *Z_TAB)

# ------------------------------------------------------------------------------------------------ 2g. light wells, stack
def well_windows(f, s_list, rows, hw=0.7):
    n = 0
    for sc in s_list:
        for z0, z1, arched in rows:
            if not clear(f, sc - hw - 0.2, sc + hw + 0.2, z0 - 0.2, z1 + (hw if arched else 0) + 0.2):
                continue
            if arched:
                f.poly(cd, [(sc - hw, z0), (sc + hw, z0)] + arc_pts(sc, z1, hw, 6, 0.0, math.pi), 0.012, GLASS)
                arch_band(f, cd, sc, z1, hw, hw + 0.18, 0, 0.08, STONE, 6)
            else:
                f.rect(cd, sc - hw, sc + hw, z0, z1, 0.012, GLASS)
            f.box(cd, sc - hw - 0.15, sc + hw + 0.15, 0, 0.12, z0 - 0.12, z0, STONE, "YZzxX")
            n += 1
    return n


def spaced(L, pitch, margin=1.2):
    n = max(1, int((L - 2 * margin) / pitch) + 1)
    if n == 1:
        return [L / 2]
    return [margin + (L - 2 * margin) * k / (n - 1) for k in range(n)]


ROWS = [(4.7, 7.3, False), (10.6, 13.0, True)]
nw = 0
for a, b, nrm in (((CR_E, NR_S), (ST_U0, NR_S), (0, -1)),          # north well: north range's south wall
                  ((ST_U0, MW_N), (CR_E, MW_N), (0, 1)),            # middle wing's north wall
                  ((CR_E, MW_N), (CR_E, NR_S), (1, 0)),             # central range's east wall
                  ((CR_E, SR_N), (ST_U0, SR_N), (0, 1)),            # south well: south range's north wall
                  ((ST_U0, MW_S), (CR_E, MW_S), (0, -1)),           # middle wing's south wall
                  ((CR_E, MW_S), (CR_E, SR_N), (1, 0))):            # central range's east wall
    f = Face(a, b, nrm)
    nw += well_windows(f, spaced(f.L, 3.4), ROWS)
# stack block: a grid of tall dark windows on its west face (Google 3D obliques), steel spandrels every 2.3 m
fSt = Face((ST_U0, ST_V0), (ST_U0, ST_V1), (-1, 0))
for sc in spaced(fSt.L, 2.1, 0.9):
    z = 4.2
    while z + 2.0 < ST_TOP - 0.8:
        if clear(fSt, sc - 0.6, sc + 0.6, z, z + 2.0, 0.3):
            fSt.rect(cd, sc - 0.55, sc + 0.55, z, z + 2.0, 0.012, GLASS)
            fSt.box(cd, sc - 0.55, sc + 0.55, 0.012, 0.05, z + 2.0, z + 2.3, BRONZE, "YzZ")
            nw += 1
        z += 2.3
fSt.box(cd, -0.1, fSt.L + 0.1, 0, 0.2, ST_TOP - 0.35, ST_TOP + 0.05, STONE, "YZzxX")   # stack coping
print("COURT windows", nw)

# ------------------------------------------------------------------------------------------------ 2h. roofs: chimney caps
RF = MB()
for nm, a, b, c, d, topz in MS["ROOF_BITS"]:
    if nm.startswith("M_Chimney"):
        fc = Face((a, c), (b, c), (0, -1))
        frame_box(RF, wv(a, c), fc.t, (wv(0, 1) - O2).normalized(), EZ, -0.12, (b - a) + 0.12, -0.12, (d - c) + 0.12,
                  topz, topz + 0.22, STONE, "xXyYzZ")
RF.obj("F_ChimneyCaps", "ROOFS")

st.obj("F_StoneDetail", "STONE_DETAIL", collide=False)
wd.obj("F_Windows", "WINDOW_DETAIL", collide=False)
cd.obj("F_CourtWindows", "COURT_DETAIL", collide=False)


# ------------------------------------------------------------------------------------------------ 3. UVs, report, verify, save
def _all_objs(c):
    out = list(c.objects)
    for chl in c.children:
        out += _all_objs(chl)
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
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
mats = sorted({s.material.name for o in _all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("MATS", len(mats), mats)
print("SIGNS", json.dumps(SIGNS))
print("GRADES south", round(fS.ground(fS.L / 3, 2.0), 2), "west", round(fWS.ground(8, 2.0), 2),
      "stair foot", round(g_foot, 2), "rise", round(rise, 3))
gl = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), gl)
r = dict(gl["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

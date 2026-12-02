"""Morewood E-Tower PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    blender -b blender/morewood_etower.blend --python blender/reference/morewood_etower/src/facades.py

Rebuilds MOREWOOD_ETOWER > MOREWOOD_ETOWER_FACADE_{S,N,W,E}, MOREWOOD_ETOWER_ROOFS and
MOREWOOD_ETOWER_WINDOW_DETAIL, then saves the .blend. It never edits MOREWOOD_ETOWER_MASSING: every wall line,
roof level and the leg/bay/penthouse outlines are READ from the massing objects (in the building grid G, the
same frame as massing.py), so after a massing fix (REVIEW.md #5-#7) a re-run puts the skin back on the new walls.

Frame G: u along TH = -24.0 deg (ESE, the long bar), v 90 deg further (NNE, toward Morewood Gardens).
Each wall is a local frame (u along the wall, left to right seen from outside; w outward; z up); w = 0 is the
massing face. The skin is built ON the massing (w >= 0): window bays project, glass sits in their reveals.

Street-level evidence (Google Street View, viewed only and never saved): Forbes Ave Nov 2024 (panos at local
(162, -45), (153, -45), (195, -45)) and Morewood Ave Sep 2023 (pano at (147, 17)). See NOTES.md "Facades".
  - 7 storeys: ground floor and floor 2 (UHS/CaPS), floors 3-7 residential at ~2.85 m.
  - Residential windows: projecting cream cast-stone bays, a PAIR of white-framed sash windows per floor with
    cream spandrels, from a ledge at floor 3 up to just under the coping. Many window AC units.
  - Floor 2: a projecting cream box window (3 lights) under every second bay, small window pairs elsewhere.
  - Ground floor: light concrete base course to ~13.9 with large aluminium windows.
  - Forbes leg bay: plain brick with one vertical strip (grey panels + window per floor, floors 2-7) at its
    WEST edge, and the glazed UHS/Forbes door under it.
  - W end (Morewood Ave): one central cream bay, two framed floor-2 windows, base with two window groups and a
    brown door.  Leg W and E faces: 3 bays each.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
PARENT = "MOREWOOD_ETOWER"
TH = -24.0
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


# ------------------------------------------------------------------ DEM
_dem = json.load(open(ROOT / "blender/reference/morewood_etower/ref.json"))["dem"]


def gz(x, y):
    i = min(max(int(round((x - _dem["x0"]) / _dem["cell"])), 0), _dem["nx"] - 1)
    j = min(max(int(round((y - _dem["y0"]) / _dem["cell"])), 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


# ------------------------------------------------------------------ massing (read, never written)
def gpts(name):
    o = bpy.data.objects[name]
    out = []
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        u, vv = G(p.x, p.y)
        out.append((u, vv, p.z))
    return out


def bounds(name):
    p = gpts(name)
    return (min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p),
            min(q[2] for q in p), max(q[2] for q in p))


EPS = 1e-3
_mp = gpts("M_Main")
U_W = min(q[0] for q in _mp)
V_N = max(q[1] for q in _mp)
LEG_S = min(q[1] for q in _mp)
LEG_W = min(q[0] for q in _mp if abs(q[1] - LEG_S) < EPS)
LEG_E = max(q[0] for q in _mp if abs(q[1] - LEG_S) < EPS)
V_S = min(q[1] for q in _mp if abs(q[0] - U_W) < EPS)
U_MAIN = max(q[0] for q in _mp)
Z_DECK = max(q[2] for q in _mp)
MID = bounds("M_BarMid")        # u0 u1 v0 v1 z0 z1
EAST = bounds("M_BarEast")
BAY = bounds("M_LegBay")
PH = bounds("M_Penthouse")

# ------------------------------------------------------------------ storeys (Street View: 7 storeys)
GRADE = 10.6
F = [10.6, 13.6, 16.6, 19.45, 22.3, 25.15, 28.0]   # floor levels (2.85 typical; deck 30.95)
RES = F[2:]                                       # floors 3-7: residential
SILL, WH = 0.85, 1.65                             # residential window sill above floor, window height
Z_BAND = 13.9                                     # top of the concrete base course
PARA_TOP, COPE = 31.90, 0.12                      # parapet top (lidar 31.85-31.93), coping thickness
PARA_T = 0.30
# Leg side walls (massing u 147.35 / 160.65, REVIEW #6): a concrete cornice/ledge at their top reaches out to the
# lidar roof edge at u 147.0 / 160.95 (31.0), and the parapet sits 0.4 m inboard (lidar band 147.75-148.25 and
# 159.75-160.25).
LEDGE_W, LEDGE_E = 147.0, 160.95
CORN_Z0 = 30.50


# ------------------------------------------------------------------ materials (shared hero vocabulary)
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


BRICK = "MAT_BrickRed"            # massing's brick (0.45, 0.20, 0.15)
CS = "MAT_CastStone"              # cream window bays, sills, bay ledge
CONC = "MAT_Concrete"             # base course, copings, canopy
GLASS = "MAT_Glass"
WHITE = "MAT_WhiteSteel"          # white window frames, AC units
DOOR = "MAT_DarkBronze"           # doors, door frames
PANEL = "MAT_MetalPanel"          # grey spandrel panels of the Forbes strip
mat(CS, (0.80, 0.77, 0.69), 0.75)
mat(CONC, (0.66, 0.65, 0.62), 0.85)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)
mat(WHITE, (0.86, 0.86, 0.84), 0.4, 0.1)
mat(DOOR, (0.20, 0.15, 0.11), 0.5, 0.3)
for _n in (BRICK, PANEL, "MAT_RoofMembrane"):
    assert bpy.data.materials.get(_n), f"massing material {_n} missing: run massing.py first"


# ------------------------------------------------------------------ mesh builder
def V(u, w, z):
    """wall-local (u along, w outward, z) -> object space; the wall matrix maps local -y to outward."""
    return Vector((u, -w, z))


def VG(u, v, z):
    """grid G -> world (for roof parts)."""
    x, y = W(u, v)
    return Vector((x, y, z))


class MB:
    def __init__(s, mapf=V):
        s.v, s.f, s.m, s.mats = [], [], [], []
        s.mapf = mapf

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        P = [s.mapf(*p) for p in pts]
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        N = s.mapf(c[0] + 0.01 * nrm[0], c[1] + 0.01 * nrm[1], c[2] + 0.01 * nrm[2]) - s.mapf(*c)
        cr = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            cr += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if cr.length < 1e-10:
            return
        if cr.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and abs(w1 - w0) > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def rect_u(s, u, w0, w1, z0, z1, sign, m):
        if abs(w1 - w0) > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u, w0, z0), (u, w1, z0), (u, w1, z1), (u, w0, z1)], (sign, 0, 0), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_u(u0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_u(u1, w0, w1, z0, z1, 1, m)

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
        box_uv(me)
        me.update()
        return me


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m, in the mesh's local frame."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


# ------------------------------------------------------------------ collections
KEYS = {k: f"{PARENT}_{k}" for k in ("FACADE_S", "FACADE_N", "FACADE_W", "FACADE_E", "ROOFS", "WINDOW_DETAIL")}


def coll(key):
    name = KEYS[key]
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.data.collections[PARENT].children.link(c)
    return c


def clear_colls():
    for name in KEYS.values():
        c = bpy.data.collections.get(name)
        if c is not None:
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def emit(name, mb, M, key, collide=False):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


def place(name, me, M, u, w, key):
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = M @ Matrix.Translation(V(u, w, 0))
    ob["cm_collide"] = 0
    return ob


# ------------------------------------------------------------------ walls
class Wall:
    """A planar wall segment. p0 -> p1 in G with the outside on the right; side in S/N/W/E."""

    def __init__(s, name, side, p0, p1):
        s.name, s.side, s.p0, s.p1 = name, side, p0, p1
        a, b = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = b - a
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        zz = [s.g_at(min(k + 0.5, s.L)) for k in range(int(s.L) + 1)]
        s.zmin = min(zz)
        s.zbot = s.zmin - 0.3
        s.fac, s.det = MB(), MB()          # colliding facade parts / non-colliding detail

    def g_at(s, u, out=1.2):
        p = s.M @ V(u, out, 0)
        return gz(p.x, p.y)

    def loc(s, g):
        """G along-coordinate (u for S/N walls, v for W/E walls) -> wall-local u."""
        return {"S": g - s.p0[0], "N": s.p0[0] - g, "W": s.p0[1] - g, "E": g - s.p0[1]}[s.side]

    def key(s):
        return f"FACADE_{s.side}"


# ------------------------------------------------------------------ window parts
FW = 0.05     # white frame bar width


def sash(mb, u0, u1, s, h, wg, ac=False):
    """White-framed sash window: glass at w = wg, perimeter frame + meeting rail, optional AC unit."""
    mb.rect_w(u0, u1, s, h, wg, 1, GLASS)
    wf = wg + 0.05
    mb.box(u0, u1, wg, wf, s, s + FW, WHITE, "FT")
    mb.box(u0, u1, wg, wf, h - FW, h, WHITE, "FD")
    mb.box(u0, u0 + FW, wg, wf, s + FW, h - FW, WHITE, "FR")
    mb.box(u1 - FW, u1, wg, wf, s + FW, h - FW, WHITE, "FL")
    zm = s + (h - s) * 0.52
    mb.box(u0 + FW, u1 - FW, wg, wf - 0.01, zm - 0.03, zm + 0.03, WHITE, "FTD")
    if ac:
        mb.box(u0 + 0.08, u1 - 0.08, wg, wg + 0.38, s + 0.06, s + 0.44, WHITE, "FTLR")


# Residential bay module: 2.45 m wide, two 0.70 m windows, 0.40 m jambs, 0.25 m mullion, projects 0.25 m.
BW, JW, WW = 2.45, 0.40, 0.70
MW = BW - 2 * JW - 2 * WW
P_BAY = 0.25
BACK = 0.70           # frame boxes start 0.7 m behind the reference plane so steps in the massing stay closed
GW_BAY = 0.07         # glass plane inside the bay (0.18 m reveal)
Z_BAY0, Z_BAY1_DEF = F[2] - 0.20, PARA_TOP - 0.40
MODS = {}


def ac_at(variant, floor, k):
    return ((floor * 7 + k * 3 + variant * 5) % 4) == 0


def bay_module(variant, z_top=None):
    """z_top: top of the bay (default just under the coping; the leg sides stop under the 31.0 cornice)."""
    Z_BAY1 = z_top if z_top is not None else Z_BAY1_DEF
    key = f"FAC_Bay_v{variant}" + ("" if z_top is None else f"_{z_top:.2f}")
    if key in MODS:
        return MODS[key]
    mb = MB()
    mb.box(0, JW, -BACK, P_BAY, Z_BAY0, Z_BAY1, CS, "FTDLR")
    mb.box(BW - JW, BW, -BACK, P_BAY, Z_BAY0, Z_BAY1, CS, "FTDLR")
    rows = [(f + SILL, f + SILL + WH) for f in RES]
    zs = [Z_BAY0] + [z for r in rows for z in r] + [Z_BAY1]
    for a, b in zip(zs[0::2], zs[1::2]):
        mb.box(JW, BW - JW, -BACK, P_BAY, a, b, CS, "FTD")
    mb.box(JW - 0.04, BW - JW + 0.04, -BACK, P_BAY + 0.05, Z_BAY0, Z_BAY0 + 0.12, CS, "FTDLR")   # ledge at floor 3
    um = JW + WW
    for fi, (s, h) in enumerate(rows):
        mb.box(um, um + MW, -BACK, P_BAY - 0.03, s, h, CS, "FLR")
        for k, u0 in enumerate((JW, um + MW)):
            sash(mb, u0, u0 + WW, s, h, GW_BAY, ac_at(variant, fi, k))
    MODS[key] = mb.mesh(key)
    return MODS[key]


def boxwin_module(width=3.0, proj=0.45):
    """Floor-2 projecting cream box window: three lights, white mullions."""
    key = f"FAC_BoxWin_{width:.2f}_{proj:.2f}"
    if key in MODS:
        return MODS[key]
    mb = MB()
    z0, z1 = F[1] + 0.15, F[2] - 0.35
    gu0, gu1, gz0, gz1 = 0.22, width - 0.22, z0 + 0.35, z1 - 0.30
    wg = proj - 0.10
    mb.box(0, width, -BACK, proj, z0, z1, CS, "TDLR")
    mb.rect_w(0, width, z0, gz0, proj, 1, CS)
    mb.rect_w(0, width, gz1, z1, proj, 1, CS)
    mb.rect_w(0, gu0, gz0, gz1, proj, 1, CS)
    mb.rect_w(gu1, width, gz0, gz1, proj, 1, CS)
    mb.rect_u(gu0, wg, proj, gz0, gz1, 1, CS)
    mb.rect_u(gu1, wg, proj, gz0, gz1, -1, CS)
    mb.rect_z(gu0, gu1, wg, proj, gz0, 1, CS)
    mb.rect_z(gu0, gu1, wg, proj, gz1, -1, CS)
    mb.rect_w(gu0, gu1, gz0, gz1, wg, 1, GLASS)
    n = 3
    lw = (gu1 - gu0) / n
    for k in range(1, n):
        u = gu0 + k * lw
        mb.box(u - 0.04, u + 0.04, wg, wg + 0.05, gz0, gz1, WHITE, "FLR")
    zm = gz0 + (gz1 - gz0) * 0.45
    mb.box(gu0, gu1, wg, wg + 0.04, zm - 0.03, zm + 0.03, WHITE, "FTD")
    mb.box(gu0 + 0.1, gu0 + lw - 0.1, wg, wg + 0.35, gz0 + 0.02, gz0 + 0.40, WHITE, "FTLR")   # AC unit
    MODS[key] = mb.mesh(key)
    return MODS[key]


def small_pair(mb, uc, s, h, ww=0.72, gap=0.25):
    """Floor-2 window pair punched in brick: flat sash on the wall + cast-stone sill."""
    for u0 in (uc - gap / 2 - ww, uc + gap / 2):
        sash(mb, u0, u0 + ww, s, h, 0.015)
    mb.box(uc - gap / 2 - ww - 0.06, uc + gap / 2 + ww + 0.06, 0.0, 0.07, s - 0.09, s, CS, "FTDLR")


def single(mb, uc, s, h, ww):
    sash(mb, uc - ww / 2, uc + ww / 2, s, h, 0.015)
    mb.box(uc - ww / 2 - 0.05, uc + ww / 2 + 0.05, 0.0, 0.06, s - 0.08, s, CS, "FTDLR")


# ------------------------------------------------------------------ base course with openings
BD = 0.10      # base-course depth (proud of the brick)


def band(w, ua, ub, openings, z1=Z_BAND):
    """Concrete base course on wall w from local ua..ub, grade to z1, with openings
    (u0, u1, za, zb, kind): kind 'win' (aluminium window), 'door' (solid door), 'gdoor' (glazed door)."""
    mb = w.fac
    z0 = w.zbot
    ops = [(max(a, ua), min(b, ub), za, zb, k) for a, b, za, zb, k in openings if min(b, ub) - max(a, ua) > 0.2]
    zs = sorted({z0, z1} | {o[2] for o in ops} | {o[3] for o in ops})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((o[0], o[1]) for o in ops if o[2] <= zm <= o[3])
        u = ua
        for a, b in cut + [(ub, ub)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, BD, 1, CONC)
            u = max(u, b)
    mb.rect_z(ua, ub, 0, BD, z1, 1, CONC)
    mb.rect_u(ua, 0, BD, z0, z1, -1, CONC)
    mb.rect_u(ub, 0, BD, z0, z1, 1, CONC)
    for a, b, za, zb, kind in ops:
        wg = 0.02
        mb.rect_u(a, wg, BD, za, zb, 1, CONC)
        mb.rect_u(b, wg, BD, za, zb, -1, CONC)
        mb.rect_z(a, b, wg, BD, zb, -1, CONC)
        if kind == "win":
            mb.rect_z(a, b, wg, BD, za, 1, CONC)
            w.det.rect_w(a, b, za, zb, wg, 1, GLASS)
            n = max(1, round((b - a) / 1.3))
            for k in range(n + 1):
                u = a + (b - a) * k / n
                w.det.box(max(a, u - 0.04), min(b, u + 0.04), wg, wg + 0.05, za, zb, WHITE, "FLR")
            w.det.box(a, b, wg, wg + 0.05, za, za + 0.06, WHITE, "FT")
            w.det.box(a, b, wg, wg + 0.05, zb - 0.06, zb, WHITE, "FD")
        else:
            zt = min(zb, za + 2.3)
            if kind == "door":
                mb.rect_w(a, b, za, zt, wg, 1, DOOR)
            else:
                mb.rect_w(a, b, za, zt, wg, 1, GLASS)
                for u in (a, (a + b) / 2, b):
                    w.det.box(max(a, u - 0.05), min(b, u + 0.05), wg, wg + 0.06, za, zt, DOOR, "FLR")
                w.det.box(a, b, wg, wg + 0.06, za, za + 0.12, DOOR, "FT")
            w.det.box(a, b, wg, wg + 0.06, zt - 0.06, zt, DOOR, "FTD")
            if zb - zt > 0.2:
                mb.rect_w(a, b, zt, zb, wg, 1, GLASS)          # transom


# ------------------------------------------------------------------ build
clear_colls()

S, N, Wd, E = "S", "N", "W", "E"
mu0, mu1, mv0, mv1 = MID[:4]
eu0, eu1, ev0, ev1 = EAST[:4]
bu0, bu1, bv0, bv1 = BAY[:4]

walls = {
    # south (Forbes): outside = -v
    "S_barW": Wall("S_barW", S, (U_W, V_S), (LEG_W, V_S)),
    "S_legW": Wall("S_legW", S, (LEG_W, LEG_S), (bu0, LEG_S)),
    "S_bay": Wall("S_bay", S, (bu0, bv0), (bu1, bv0)),
    "S_legE": Wall("S_legE", S, (bu1, LEG_S), (LEG_E, LEG_S)),
    "S_bar1": Wall("S_bar1", S, (LEG_E, V_S), (mu0, V_S)),
    "S_mid": Wall("S_mid", S, (mu0, mv0), (mu1, mv0)),
    "S_east": Wall("S_east", S, (eu0, ev0), (eu1, ev0)),
    # north (courtyard / Morewood Gardens): outside = +v
    "N_main": Wall("N_main", N, (U_MAIN, V_N), (U_W, V_N)),
    "N_mid": Wall("N_mid", N, (mu1, mv1), (mu0, mv1)),
    "N_east": Wall("N_east", N, (eu1, ev1), (eu0, ev1)),
    # west (Morewood Ave): outside = -u
    "W_end": Wall("W_end", Wd, (U_W, V_N), (U_W, V_S)),
    "W_leg": Wall("W_leg", Wd, (LEG_W, V_S), (LEG_W, LEG_S)),
    "W_bay": Wall("W_bay", Wd, (bu0, LEG_S), (bu0, bv0)),
    # east: outside = +u
    "E_end": Wall("E_end", E, (eu1, ev0), (eu1, ev1)),
    "E_leg": Wall("E_leg", E, (LEG_E, LEG_S), (LEG_E, V_S)),
    "E_bay": Wall("E_bay", E, (bu1, bv0), (bu1, LEG_S)),
}


def wall_for(side, g, names):
    """The wall of `names` whose along-range holds G along-coordinate g."""
    for n in names:
        w = walls[n]
        lu = w.loc(g)
        if -1e-3 <= lu <= w.L + 1e-3:
            return w
    raise ValueError(f"no {side} wall at {g}")


S_BAR = ["S_barW", "S_bar1", "S_mid", "S_east"]
N_BAR = ["N_main", "N_mid", "N_east"]

# --- residential bays: (wall group, G centre). Pitch 3.8 m (Street View: 7 bays on the Forbes bar).
PITCH = 3.8
bays = [("S", S_BAR, (U_W + LEG_W) / 2)]                                        # bar W of the leg: 1 bay
s0 = LEG_E + 0.45 + BW / 2
bays += [("S", S_BAR, s0 + PITCH * k) for k in range(7)]                        # Forbes bar: 7 bays
nmid = (U_W + max(eu1, U_MAIN)) / 2
bays += [("N", N_BAR, nmid + PITCH * (k - 5)) for k in range(11)]               # courtyard: 11 bays (unverified)
bays += [("W", ["W_end"], (V_S + V_N) / 2)]                                     # Morewood Ave end: 1 bay
legmid = (LEG_S + V_S) / 2
bays += [("W", ["W_leg"], legmid + PITCH * k) for k in (-1, 0, 1)]              # leg W face: 3 bays
bays += [("E", ["E_leg"], legmid + PITCH * k) for k in (-1, 0, 1)]              # leg E face: 3 bays

for i, (side, names, g) in enumerate(bays):
    w = wall_for(side, g, names)
    zt = CORN_Z0 + 0.03 if w.name in ("W_leg", "E_leg") else None      # leg bays end inside the cornice
    place(f"FAC_Bay_{side}{i:02d}", bay_module(i % 3, zt), w.M, w.loc(g) - BW / 2, 0.0, w.key())

# --- floor 2: box windows under every second Forbes bay, window pairs elsewhere
s2, h2 = F[1] + 0.85, F[1] + 0.85 + 1.5
for k in range(7):
    g = s0 + PITCH * k
    w = wall_for("S", g, S_BAR)
    if k % 2 == 1:
        place(f"FAC_BoxWin_S{k}", boxwin_module(), w.M, w.loc(g) - 1.5, 0.0, w.key())
    else:
        small_pair(w.det, w.loc(g), s2, h2)
w = walls["S_barW"]
small_pair(w.det, w.loc((U_W + LEG_W) / 2), s2, h2)
for k in range(11):
    g = nmid + PITCH * (k - 5)
    w = wall_for("N", g, N_BAR)
    small_pair(w.det, w.loc(g), s2, h2)
for side, wn in (("W", "W_leg"), ("E", "E_leg")):
    w = walls[wn]
    for k in (-1, 0, 1):
        g = legmid + PITCH * k
        if k == 0:
            place(f"FAC_BoxWin_{wn}", boxwin_module(), w.M, w.loc(g) - 1.5, 0.0, w.key())
        else:
            small_pair(w.det, w.loc(g), s2, h2)
w = walls["W_end"]                           # two cream-framed floor-2 windows (Morewood Ave pano)
for lu in (2.8, w.L - 2.75):
    place(f"FAC_BoxWin_Wend_{lu:.0f}", boxwin_module(3.0, 0.15), w.M, lu - 1.5, 0.0, w.key())

# --- E end: one central column of single windows, floors 2-7 (NOTES; SE pano shows a narrow column)
w = walls["E_end"]
for f in F[1:]:
    single(w.det, w.L / 2, f + SILL, f + SILL + WH, 1.0)

# --- Forbes leg bay: vertical strip at its WEST edge (grey panels + one window per floor 2-7)
w = walls["S_bay"]
su0, su1 = 0.35, 2.20
zs0, zs1 = Z_BAND + 0.15, Z_DECK - 0.35
w.det.box(su0, su1, 0.0, 0.03, zs0, zs1, PANEL, "FTDLR")
for f in F[1:]:
    sash(w.det, su0 + 0.18, su1 - 0.18, f + SILL, f + SILL + WH, 0.035)
# bay roof cap (no parapet, lidar 31.05)
w.fac.box(-0.03, w.L + 0.03, -0.30, 0.03, BAY[5] - 0.08, BAY[5] + 0.05, CONC, "FTDLR")
for wn in ("W_bay", "E_bay"):
    ww_ = walls[wn]
    ww_.fac.box(-0.03, ww_.L, -0.30, 0.03, BAY[5] - 0.08, BAY[5] + 0.05, CONC, "FTDLR")
# bay E return: one small window per floor 2-7
w = walls["E_bay"]
for f in F[1:]:
    single(w.det, w.L / 2, f + SILL + 0.2, f + SILL + 1.45, 0.60)

# --- base course + ground-floor openings (sill 11.25, head 13.45)
GS, GH = GRADE + 0.65, GRADE + 2.85


def win(lu, width):
    return (lu - width / 2, lu + width / 2, GS, GH, "win")


# Forbes bar: a 2.8 m window under every bay
for wn in S_BAR:
    w = walls[wn]
    ops = []
    for side, names, g in bays:
        if side == "S" and w.loc(g) is not None and -1.5 < w.loc(g) < w.L + 1.5 and wall_for("S", g, S_BAR) is w:
            ops.append(win(w.loc(g), 2.8))
    band(w, 0.0, w.L, ops)
# Forbes leg bay: glazed UHS door under the strip, one window east of it
w = walls["S_bay"]
band(w, 0.0, w.L, [(su0 + 0.1, su1 - 0.1, w.g_at((su0 + su1) / 2, 1.0), GH, "gdoor"), win(w.L - 2.2, 2.6)])
band(walls["W_bay"], 0.0, walls["W_bay"].L, [])
band(walls["E_bay"], 0.0, walls["E_bay"].L, [])
# Morewood Ave end: two window groups and a brown door (Sep 2023 pano)
w = walls["W_end"]
band(w, 0.0, w.L, [(0.35, 4.6, GS - 0.25, GH, "win"), (w.L - 5.2, w.L - 4.2, w.g_at(w.L - 4.7, 1.0), GH, "door"),
                   (w.L - 3.95, w.L - 0.35, GS - 0.25, GH, "win")])
# leg side faces: a window under every bay
for wn in ("W_leg", "E_leg"):
    w = walls[wn]
    band(w, 0.0, w.L, [win(w.loc(legmid + PITCH * k), 2.6) for k in (-1, 0, 1)])
# courtyard: a window under every bay, the residential entrance (glazed double door + canopy) under bay 7
N_DOOR_K = 6
for wn in N_BAR:
    w = walls[wn]
    ops = []
    for k in range(11):
        g = nmid + PITCH * (k - 5)
        if wall_for("N", g, N_BAR) is not w:
            continue
        lu = w.loc(g)
        if k == N_DOOR_K:
            ops.append((lu - 1.1, lu + 1.1, w.g_at(lu, 1.0), GH, "gdoor"))
            w.fac.box(lu - 1.8, lu + 1.8, 0.0, 1.6, GH + 0.1, GH + 0.3, CONC, "FBTDLR")
        else:
            ops.append(win(lu, 2.6))
    band(w, 0.0, w.L, ops)
# E end: two windows
w = walls["E_end"]
band(w, 0.0, w.L, [win(w.L / 2 - 3.0, 2.4), win(w.L / 2 + 3.0, 2.4)])

# Breezeway to Morewood Gardens (massing M_Breezeway, lidar roof u 152.3-156.0): a glazed storefront at grade on
# its W and E faces on a concrete base course (glazing pattern unverified: the courtyard faces are not visible from
# any street pano; NOTES.md "Fixes after review").
if bpy.data.objects.get("M_Breezeway"):
    zu0, zu1, zv0, zv1 = bounds("M_Breezeway")[:4]
    walls["W_bz"] = Wall("W_bz", Wd, (zu0, zv1), (zu0, V_N))
    walls["E_bz"] = Wall("E_bz", E, (zu1, V_N), (zu1, zv1))
    for wn in ("W_bz", "E_bz"):
        w = walls[wn]
        band(w, 0.0, w.L, [(0.25, w.L - 0.25, w.g_at(w.L / 2, 1.0), GH, "gdoor")], z1=GH + 0.45)

for n, w in walls.items():
    emit(f"FAC_{n}", w.fac, w.M, w.key(), collide=True)
    emit(f"FAC_{n}_detail", w.det, w.M, "WINDOW_DETAIL")


# ------------------------------------------------------------------ roofs: parapet ring, penthouse rim, door
def ring_boxes(mb, pts, insets, t, z0, z1, m, out=0.0):
    """Per-edge boxes along an orthogonal CCW outline in G. insets[i] moves edge i's box inward; out > 0 lets
    the box overhang outward (copings). Convex ends retract to the neighbour's inset, reflex ends extend past it."""
    n = len(pts)
    d = []
    for i in range(n):
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % n])
        d.append((b - a).normalized())
    for i in range(n):
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % n])
        di, dp, dn = d[i], d[i - 1], d[(i + 1) % n]
        inside = Vector((-di.y, di.x))
        ip, inn = insets[i - 1], insets[(i + 1) % n]
        conv_s = dp.x * di.y - dp.y * di.x > 0
        conv_e = di.x * dn.y - di.y * dn.x > 0
        sa = a + di * ((ip - out) if conv_s else -(ip + t + out))
        sb = b - di * ((inn - out) if conv_e else -(inn + t + out))
        c0 = insets[i] - out
        c1 = insets[i] + t + out
        q = [sa + inside * c0, sb + inside * c0, sb + inside * c1, sa + inside * c1]
        us, vs = [p.x for p in q], [p.y for p in q]
        mb.box(min(us), max(us), min(vs), max(vs), z0, z1, m, "FBTLR")


def clean(pts):
    out = []
    for p in pts:
        if not out or (abs(p[0] - out[-1][0]) > EPS or abs(p[1] - out[-1][1]) > EPS):
            out.append(p)
    if abs(out[0][0] - out[-1][0]) < EPS and abs(out[0][1] - out[-1][1]) < EPS:
        out.pop()
    keep = []
    for i, p in enumerate(out):
        a, b = out[i - 1], out[(i + 1) % len(out)]
        if abs((p[0] - a[0]) * (b[1] - p[1]) - (p[1] - a[1]) * (b[0] - p[0])) > 1e-6:
            keep.append(p)
    return keep


OUTLINE = [(U_W, V_S), (LEG_W, V_S), (LEG_W, LEG_S), (LEG_E, LEG_S), (LEG_E, V_S), (mu0, V_S), (mu0, mv0),
           (mu1, mv0), (mu1, ev0), (eu1, ev0), (eu1, ev1), (mu1, ev1), (mu1, mv1), (mu0, mv1), (mu0, V_N), (U_W, V_N)]
OUTLINE = clean(OUTLINE)
LEG_INSET = 0.40     # lidar: on the leg's W and E sides the parapet band is at 147.75-148.25 / 159.75-160.25
insets = []
for i, p in enumerate(OUTLINE):
    q = OUTLINE[(i + 1) % len(OUTLINE)]
    leg_side = abs(p[0] - q[0]) < EPS and abs(p[0] - LEG_W) < EPS or abs(p[0] - q[0]) < EPS and abs(p[0] - LEG_E) < EPS
    leg_side = leg_side and min(p[1], q[1]) < V_S - 1.0
    insets.append(LEG_INSET if leg_side else 0.0)

roof = MB(VG)
ring_boxes(roof, OUTLINE, insets, PARA_T, Z_DECK - 0.05, PARA_TOP - COPE, BRICK)
ring_boxes(roof, OUTLINE, insets, PARA_T, PARA_TOP - COPE, PARA_TOP, CONC, out=0.04)
# leg-side ledge: a concrete cornice band at the top of the leg's W and E walls
for u, edge in ((LEG_W, LEDGE_W), (LEG_E, LEDGE_E)):
    uu = sorted((u, edge))
    if uu[1] - uu[0] < 0.06:
        uu = sorted((u, u + (0.06 if edge > u else -0.06)))
    roof.box(uu[0], uu[1], LEG_S, V_S, CORN_Z0, Z_DECK + 0.05, CONC, "FBTDLR")
# penthouse rim (lidar rim ~36.0 over a 35.65 deck)
pu0, pu1, pv0, pv1, _, pz1 = PH
PRECT = [(pu0, pv0), (pu1, pv0), (pu1, pv1), (pu0, pv1)]
ring_boxes(roof, PRECT, [0.0] * 4, 0.25, pz1 - 0.05, 35.94, BRICK)
ring_boxes(roof, PRECT, [0.0] * 4, 0.25, 35.94, 36.02, CONC, out=0.03)
# roof-access door on the penthouse's south face
dc = pu0 + 2.0
roof.box(dc - 0.5, dc + 0.5, pv0 - 0.04, pv0, Z_DECK, Z_DECK + 2.15, DOOR, "FTLR")
roof.box(dc - 0.6, dc + 0.6, pv0 - 0.06, pv0, Z_DECK + 2.15, Z_DECK + 2.25, CONC, "FTDLR")
emit("ROOF_Parapets", roof, Matrix.Identity(4), "ROOFS")

# ------------------------------------------------------------------ report + save
objs = [o for k in KEYS.values() for o in bpy.data.collections[k].objects]
deps = bpy.context.evaluated_depsgraph_get()
tris = 0
for o in objs:
    me = o.evaluated_get(deps).to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    o.evaluated_get(deps).to_mesh_clear()
print("FACADES built", len(objs), "objects,", tris, "tris (facade+roof+detail)")
print("  outline", [(round(a, 2), round(b, 2)) for a, b in OUTLINE])
print("  insets", insets)
print("  walls", {n: round(w.L, 2) for n, w in walls.items()})
bpy.ops.wm.save_mainfile()

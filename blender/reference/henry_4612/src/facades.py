# 4612 Henry St. (CMU, map code UT; OSM way/173059417): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/henry_4612.blend \
#       --python blender/reference/henry_4612/src/facades.py
# 1. re-execs massing.py (rebuilds HENRY_4612_MASSING; no verify / save), 2. rebuilds every other child collection of
# HENRY_4612 (FACADE_N / E / S / W, ENTRY, PORCH, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a clapboard skin 0.08 m proud of its massing face with the openings recessed back to the glass, so the
# massing stays the shadow / collider source and the lidar fit is unchanged. Lap lines, casings, sashes, brackets, rails
# and the roof overhangs are cm_collide = 0 detail.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   SV Nov 2024, pano 6Hh7qyQp7shX-WnJcf_mdw (Henry St, G ~(9.0, 25.9)), heading 185, pitch 0: the N front head-on.
#     src/sv_front.py: camera fitted on the wall corners; u read off the fit, heights by an affine fix on the wall plane
#     anchored on the door sill (h 0.85 = landing + 4 steps to the sidewalk at -0.10) and the soffit (h 6.75).
#   SV Nov 2024, pano near 40.44641,-79.94820 (Henry St at Zebina Way), heading 225: the E gable (blank on both floors,
#     one attic window under the apex, Italianate brackets under the rakes and at the eave corners, black base band).
#   SV Nov 2024, pano oNHbHq2-uvP1mKDS43s1xw (Henry St W), headings 140 / 125: the W gable (two tall upper windows,
#     src/sv_west.py: v ~9.9 and ~7.8), the NW downspout, and the open wooden rear porch with its exterior stair.
#   SV Nov 2020, panos on Zebina Way S of the house, headings 290 / 310: the rear wing's E wall (windows), its S face (cross
#     gable with one small upper window, teal panelled door, a tall white "BOOKS" panel, downspout, black base) and the
#     porch posts / upper rail at the SW. Blue-grey corner boards; cream window casings with thick sills.
#   Not seen (ASSUMED, marked below): the S yard face W of the car, the porch's ground floor, the W ground floor.
# Frames: G = building grid (massing.py): u east, v north (the front faces +v), h = Z - 6.60.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "henry_4612", "HENRY_4612"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
UW, UE, VS, VN = MS["MAIN_W"], MS["MAIN_E"], MS["MAIN_S"], MS["MAIN_N"]          # walls 1.26 / 9.57 / 4.45 / 14.87
RS, RW, RE, RN = MS["REAR_S"], MS["REAR_W"], MS["REAR_E"], MS["REAR_N"]          # walls -0.15 / -0.70 / 9.53 / 5.20
PROF = MS["REAR_PROFILE"]
H_LT, PORCH_T = MS["H_LT"], MS["PORCH_T"]
roof_s, roof_n, ridge_v = MS["roof_s"], MS["roof_n"], MS["ridge_v"]
Z_BASE = MS["Z_BASE"]
DEM = MS["dem"]
CHIMNEYS = MS["CHIMNEYS"]
H0 = 6.60


def Z(h):
    return H0 + h


def H(z):
    return z - H0


def main_roof(u, v):
    return min(roof_s(u, v), roof_n(u, v))


def rear_roof(u):
    """rear wing + porch roof profile across u (massing REAR_PROFILE), extrapolated past both ends"""
    P = PROF
    if u <= P[0][0]:
        k = 0
    elif u >= P[-1][0]:
        k = len(P) - 2
    else:
        k = max(i for i in range(len(P) - 1) if P[i][0] <= u)
    (u0, h0), (u1, h1) = P[k], P[k + 1]
    return h0 + (h1 - h0) * (u - u0) / (u1 - u0)


OFF, GW = 0.08, 0.02            # skin / glass plane (w, m outward of the massing wall)
T_OH = 0.10                     # roof overhang slab thickness
# overhangs: main N eave, main rakes, main S eave, rear wing. Export pass (REVIEW.md defect 1): the N, rake and rear-wing
# edges end ON the lidar roof edge (massing ROOF_*), the walls stand inside them.
OH_N = MS["ROOF_N"] - VN                                  # 0.48 (0.40 past the siding): the Henry St box cornice
OH_R = UW - MS["ROOF_W"]                                  # 0.28 (0.20 past the siding; = ROOF_E - UE)
OH_S = 0.22
OH_RR = RS - MS["ROOF_S_R"]                               # 0.15 (= ROOF_E_R - RE)
assert abs(OH_R - (MS["ROOF_E"] - UE)) < 1e-6 and abs(OH_RR - (MS["ROOF_E_R"] - RE)) < 1e-6
SOFFIT_DROP = 0.18              # N box cornice: flat cream soffit at the fascia bottom (head-on soffit h ~6.75)


def soffit_n(u):
    """h of the flat N cornice soffit at u (the fascia bottom; the lidar eave rises 0.15 m W -> E)"""
    return roof_n(u, VN + OH_N) - SOFFIT_DROP


# N front (Street View fit re-run on the corrected corners, src/sv_front2.py): the features sit 0.16 m W of the
# facade pass's values (door surround centre 8.30, upper E 8.28, mid 5.65, W 3.18)
DU_ENT = -0.16
H_BAND = 0.45                   # top of the black base band (main block; E view: ~0.5 m over the alley grade)
H_BAND_R = 0.40                 # rear wing (S view)
FF = 0.85                       # front door sill (landing + 4 risers of 0.19 to the sidewalk at -0.10)
FRIEZE = 6.45                   # bottom of the cream frieze band under the N eave (head-on: just over the upper casings)
# front windows (sv_front.py; casings 1.06 m outside -> glass 0.84; glass heights inside the casing / sill / cap)
GR = (1.78, 3.48)               # ground floor
UP = (4.65, 6.20)               # upper floor
GLW = 0.84

SIDING, SHINGLE, MEMB, BRICK = "MAT_SidingBlueGrey", "MAT_RoofShingle", "MAT_RoofMembraneGrey", "MAT_Brick"
CREAM, WHITE, GLASS, DARK = "MAT_TrimCream", "MAT_TrimWhite", "MAT_Glass", "MAT_TrimDark"
RED, CONC, TEAL = "MAT_DoorRed", "MAT_Concrete", "MAT_DoorGreen"


def dem_at(x, y):
    nx, ny, x0, y0, c, z = DEM["nx"], DEM["ny"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
    fx, fy = (x - x0) / c, (y - y0) / c
    i, j = max(0, min(nx - 2, int(fx))), max(0, min(ny - 2, int(fy)))
    tx, ty = min(1, max(0, fx - i)), min(1, max(0, fy - j))
    a, b = z[j * nx + i], z[j * nx + i + 1]
    cc, d = z[(j + 1) * nx + i], z[(j + 1) * nx + i + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (cc * (1 - tx) + d * tx) * ty


def gz(u, v):
    return dem_at(*G(u, v))


# ------------------------------------------------------------------ clean the previous facade pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ materials (shared names / values)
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


mat(CREAM, (0.66, 0.55, 0.30), 0.7)                       # cream / buff trim: casings, frieze, rakes, brackets, door
mat(WHITE, (0.86, 0.86, 0.83), 0.7)                       # sashes, porch posts + rails, rear downspout (shared value)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(DARK, (0.12, 0.10, 0.09), 0.8)                        # black base band, iron rails, awning frame (shared value)
mat(RED, (0.55, 0.20, 0.17), 0.5)                         # the coral-red front door (shared value)
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # stoop, porch deck + treads, chimney caps (shared value)
mat(TEAL, (0.12, 0.24, 0.19), 0.5)                        # the teal panelled rear door (shared value)
assert all(n in bpy.data.materials for n in (SIDING, SHINGLE, MEMB, BRICK))       # massing.py


# ------------------------------------------------------------------ mesh builder (wall-local coords)
def V(s, w, z):
    return Vector((s, -w, z))


class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face_xyz(s, P, N, m):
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

    def face(s, pts, nrm, m):
        s.face_xyz([V(*p) for p in pts], V(*nrm), m)

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_s(s, u, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u, w0, z0), (u, w1, z0), (u, w1, z1), (u, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and w1 - w0 > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if u1 - u0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(u0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(u1, w0, w1, z0, z1, 1, m)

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
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above."""

    def __init__(s, name, a, b, off=OFF):
        s.name = name
        s.a, s.b = a, b
        s.off = off
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []
        s.keep_out = []                  # (s0, s1, z0, z1) where no lap lines go (casings, fixtures)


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


DETAIL = "TRIM_DETAIL"


def emit(wall, side):
    for mb, cname, suf in ((wall.mb, f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


def as_fn(t):
    if isinstance(t, (int, float)):
        zt = float(t)
        return lambda s: zt
    return t


# ------------------------------------------------------------------ skin with holes under an arbitrary top line
def skin(W, s0, s1, z0, top_fn, m, breaks=(), w_out=None, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; give its kinks in `breaks`), with the
    wall's rectangular holes (a, b, za, zb[, "stepped"]) cut out and revealed back to w_in. A "stepped" hole (a door)
    gets no bottom reveal."""
    w_out = W.off if w_out is None else w_out
    top_fn = as_fn(top_fn)
    Hs = []
    for h in (W.holes if holes is None else holes):
        a, b, za, zb = h[:4]
        if b <= s0 + 1e-4 or a >= s1 - 1e-4:
            continue
        ztop = min(top_fn(max(a, s0)), top_fn(min(b, s1)))
        if zb <= z0 + 1e-4 or za >= ztop - 1e-4:
            continue
        Hs.append((max(a, s0), min(b, s1), max(za, z0), min(zb, ztop),
                   [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or (len(h) > 4 and h[4] == "stepped"),
                    zb > ztop - 1e-6]))
    xs = sorted({s0, s1} | {h[0] for h in Hs} | {h[1] for h in Hs} | {x for x in breaks if s0 < x < s1})
    mb = W.mb
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h[2], h[3]) for h in Hs if h[0] <= sm <= h[1])
        z = z0
        for za, zb in cuts:
            if za - z > 1e-4:
                mb.rect_w(sa, sb, z, za, w_out, 1, m)
            z = max(z, zb)
        ta, tb = top_fn(sa), top_fn(sb)
        if max(ta, tb) - z > 1e-4:
            P = [(sa, w_out, z), (sb, w_out, z), (sb, w_out, max(tb, z)), (sa, w_out, max(ta, z))]
            mb.face(P, (0, 1, 0), m)
    for (a, b, za, zb, clip) in Hs:
        if not clip[0]:
            mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        if not clip[1]:
            mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3]:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)


def base_band(W, s0, s1, z1):
    """black-painted foundation band (E / S views), a little proud of the clapboard"""
    w = W.off + 0.015
    skin(W, s0, s1, Z_BASE, z1, DARK, w_out=w)
    W.mb.rect_z(s0, s1, W.off, w, z1, 1, DARK)


def clapboard(W, s0, s1, z0, top_fn, step=0.13, gap=0.04, w=None):
    """lap lines: a thin board lip (front + shadowed underside) every `step` m, clipped under top_fn(s) - gap and
    broken round the wall's holes and keep-out boxes. Non-colliding detail."""
    w = W.off if w is None else w
    top_fn = as_fn(top_fn)
    N = 160
    S_ = [s0 + (s1 - s0) * i / N for i in range(N + 1)]
    T_ = [top_fn(s) for s in S_]
    zmax = max(T_)
    blocks = [(h[0] - 0.02, h[1] + 0.02, h[2] - 0.03, h[3] + 0.03) for h in W.holes + W.keep_out]
    z = z0 + step * 0.6
    while z + 0.02 < zmax - gap:
        runs, cur = [], None
        for s, t in zip(S_, T_):
            if t - gap > z + 0.02:
                cur = [s, s] if cur is None else [cur[0], s]
            elif cur is not None:
                runs.append(cur)
                cur = None
        if cur is not None:
            runs.append(cur)
        for a, b in runs:
            cuts = sorted((ba, bb) for ba, bb, bz0, bz1 in blocks if bz0 < z + 0.02 and bz1 > z and bb > a and ba < b)
            x = a
            for ca, cb in cuts + [(b, b)]:
                if ca - x > 0.08:
                    W.db.box(x, ca, w, w + 0.012, z, z + 0.018, SIDING, "FD")
                x = max(x, cb)
        z += step


def corner_board(W, s, side, z0, z1, width=0.11):
    """flat board on a wall corner, painted the siding colour (Zebina Way close-up). side -1: board runs to s from
    the inside (s - width .. s); +1: s .. s + width"""
    a, b = (s - width, s) if side < 0 else (s, s + width)
    W.db.box(a, b, W.off, W.off + 0.022, z0, z1, SIDING, "FTDLR")
    W.keep_out.append((a, b, z0, z1))


# ------------------------------------------------------------------ openings
def window(W, sc, gw, za, zh, cw=0.11, rail=True, sash=WHITE):
    """1-over-1 sash window: dark glass recessed to GW, white sash frame + meeting rail, cream casing (sides, head
    casing + cap) and a thick cream sill (Zebina Way close-up)"""
    a, b = sc - gw / 2, sc + gw / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    fw, d0, d1 = 0.045, GW, GW + 0.04
    W.db.box(a, b, d0, d1, zh - fw, zh, sash, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, sash, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, sash, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, sash, "FL")
    if rail:
        zm = (za + zh) / 2
        W.db.box(a + fw, b - fw, d0, d1 + 0.015, zm - 0.03, zm + 0.03, sash, "FTD")
    w0, w1 = W.off, W.off + 0.025
    hc = 0.15 if cw > 0.1 else 0.10
    W.db.box(a - cw, a, w0, w1, za, zh, CREAM, "FLR")
    W.db.box(b, b + cw, w0, w1, za, zh, CREAM, "FLR")
    W.db.box(a - cw, b + cw, w0, w1, zh, zh + hc, CREAM, "FTLR")                            # head casing
    W.db.box(a - cw - 0.03, b + cw + 0.03, w0, w1 + 0.04, zh + hc, zh + hc + 0.05, CREAM, "FTDLR")   # cap
    W.db.box(a - cw - 0.02, b + cw + 0.02, w0 - 0.02, w1 + 0.05, za - 0.06, za + 0.01, CREAM, "FTDLR")   # sill (top
    # 10 mm over the reveal, REVIEW.md defect 5)
    W.keep_out.append((a - cw - 0.03, b + cw + 0.03, za - 0.06, zh + hc + 0.05))


def door(W, a, b, zs, zt, leaf, casing=CREAM, panels=2):
    """panelled door leaf recessed to GW with a flat casing"""
    W.holes.append((a, b, zs, zt, "stepped"))
    W.mb.rect_w(a, b, zs, zt, GW, 1, leaf)
    rows = ((zs + 0.15, zs + 0.85), (zs + 1.00, zt - 0.15)) if panels == 2 else ((zs + 0.15, zt - 0.15),)
    for z0, z1 in rows:
        for x0, x1 in ((a + 0.10, (a + b) / 2 - 0.05), ((a + b) / 2 + 0.05, b - 0.10)):
            W.db.box(x0, x1, GW, GW + 0.02, z0, z1, leaf, "FTDLR")
    W.db.box(b - 0.14, b - 0.08, GW, GW + 0.07, zs + 0.95, zs + 1.02, DARK, "FTDLR")         # knob
    W.db.box(a - 0.09, a, W.off, W.off + 0.025, zs, zt, casing, "FLR")
    W.db.box(b, b + 0.09, W.off, W.off + 0.025, zs, zt, casing, "FLR")
    W.db.box(a - 0.09, b + 0.09, W.off, W.off + 0.025, zt, zt + 0.12, casing, "FTLR")
    W.keep_out.append((a - 0.09, b + 0.09, zs, zt + 0.12))


def downspout(W, sc, z0, z1, m=DARK):
    W.db.box(sc - 0.04, sc + 0.04, W.off + 0.02, W.off + 0.10, z0, z1, m, "FTLR")
    W.keep_out.append((sc - 0.04, sc + 0.04, z0, z1))


def bracket(W, sc, z_top, w0=None, depth=0.26, height=0.48, width=0.09):
    """Italianate eave / rake bracket (E and W views: carved cream brackets at the eave corners and under the rakes):
    a scrolled profile, deep under the soffit, tapering down the wall"""
    w0 = W.off if w0 is None else w0
    prof = [(w0, z_top), (w0 + depth, z_top), (w0 + depth, z_top - 0.08), (w0 + depth * 0.55, z_top - 0.16),
            (w0 + 0.10, z_top - height * 0.75), (w0 + 0.05, z_top - height), (w0, z_top - height)]
    a, b = sc - width / 2, sc + width / 2
    W.db.face([(a, w, z) for w, z in prof], (-1, 0, 0), CREAM)
    W.db.face([(b, w, z) for w, z in prof], (1, 0, 0), CREAM)
    n = len(prof)
    for i in range(n):
        (wa, za), (wb, zb) = prof[i], prof[(i + 1) % n]
        if abs(wa - w0) < 1e-6 and abs(wb - w0) < 1e-6:
            continue                                         # against the wall
        nw, nz = (zb - za), -(wb - wa)
        cw_, cz_ = sum(p[0] for p in prof) / n, sum(p[1] for p in prof) / n
        if (wa - cw_) * nw + (za - cz_) * nz < 0:
            nw, nz = -nw, -nz
        W.db.face([(a, wa, za), (b, wa, za), (b, wb, zb), (a, wb, zb)], (0, nw, nz), CREAM)
    W.keep_out.append((a, b, z_top - height, z_top))


def sloped_band(W, pts, depth, w0, w1, m, sides="F"):
    """band under a polyline top [(s, z), ...] (a rake frieze board), from z - depth to z, between w0 and w1"""
    for (sa, za), (sb, zb) in zip(pts, pts[1:]):
        W.db.face([(sa, w1, za - depth), (sb, w1, zb - depth), (sb, w1, zb), (sa, w1, za)], (0, 1, 0), m)
        if "D" in sides:
            W.db.face([(sa, w0, za - depth), (sb, w0, zb - depth), (sb, w1, zb - depth), (sa, w1, za - depth)],
                      (0, 0, -1), m)
    for s, z, sg in ((pts[0][0], pts[0][1], -1), (pts[-1][0], pts[-1][1], 1)):
        W.db.face([(s, w0, z - depth), (s, w1, z - depth), (s, w1, z), (s, w0, z)], (sg, 0, 0), m)


RET = 0.45                      # box-cornice return along each gable from the N corner (soffit at soffit_n)


def gable_top(u_face):
    """wall-plane top line of a main-block gable at u = u_face, as a function of v (under the rake slab)"""
    return lambda v: Z(main_roof(u_face, v)) - T_OH


# ================================================================== N FRONT (Henry St, outward +v): s = UE - u
def facade_n():
    w = Wall("N", (UE, VN), (UW, VN))
    S = lambda u: UE - u
    top = lambda s: Z(soffit_n(UE - s))                                  # flat soffit of the box cornice
    # upper floor: three bays (head-on; centres u 8.28 / 5.65 / 3.18); ground floor: the two W bays, the door in the E bay
    for u in (8.28, 5.65, 3.18):
        window(w, S(u), GLW, Z(UP[0]), Z(UP[1]))
    for u in (5.65, 3.18):
        window(w, S(u), GLW, Z(GR[0]), Z(GR[1]))
    S_ = S
    S = lambda u: S_(u + DU_ENT)                                         # entrance u below: facade-pass values
    # entrance (head-on, sv_front.py): opening u 7.66 .. 9.26 from the sill 0.85 to 3.35; cream background with dark
    # sidelights over cream panels, the coral-red leaf (big glass panel), the transom and the "4612" number board
    ea, eb = S(9.26), S(7.66)
    w.holes.append((ea, eb, Z(FF), Z(3.35), "stepped"))
    w.mb.rect_w(ea, eb, Z(FF), Z(3.35), GW, 1, CREAM)
    d1 = GW + 0.01
    # full-light leaf (REVIEW.md defects 3 + 4): red frame round a glass panel h 1.20-2.72, the glass in a hole cut in
    # the leaf (no stacked faces), no kick panel
    la, lb, ga, gb = S(8.90), S(8.00), S(8.80), S(8.10)
    for a_, b_, z0_, z1_ in ((la, lb, FF, 1.20), (la, lb, 2.72, 2.85), (la, ga, 1.20, 2.72), (gb, lb, 1.20, 2.72)):
        w.mb.rect_w(a_, b_, Z(z0_), Z(z1_), d1, 1, RED)
    w.mb.rect_w(ga, gb, Z(1.20), Z(2.72), d1, 1, GLASS)                                      # door glass
    w.db.box(S(8.07), S(8.03), d1, d1 + 0.07, Z(1.85), Z(1.95), DARK, "FTDLR")               # knob (W stile)
    for ua, ub in ((9.19, 8.97), (7.93, 7.73)):                                               # sidelights
        w.mb.rect_w(S(ua), S(ub), Z(1.30), Z(2.85), d1, 1, GLASS)
    w.mb.rect_w(S(9.19), S(7.73), Z(3.10), Z(3.30), d1, 1, GLASS)                            # transom (top of opening)
    sg = MB()                                                       # house number board between the leaf and the transom
    sg.box(S(8.70), S(8.20), GW, GW + 0.03, Z(2.88), Z(3.06), CREAM, "FTDLR")
    ob_ = bpy.data.objects.new("SIGN_2", sg.mesh("SIGN_2"))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = w.M
    ob_["text"] = "4612"
    ob_["cm_collide"] = 0
    # pilasters, entablature and cornice cap (head-on: cream surround u 7.16 .. 9.76 at the outside of the cap)
    for ua, ub in ((9.48, 9.26), (7.66, 7.44)):
        w.mb.box(S(ua), S(ub), OFF, OFF + 0.07, Z(FF), Z(3.38), CREAM, "FLR")
        w.mb.box(S(ua) - 0.02, S(ub) + 0.02, OFF, OFF + 0.09, Z(FF), Z(FF + 0.18), CREAM, "FTLR")   # plinth
    w.mb.box(S(9.54), S(7.38), OFF, OFF + 0.09, Z(3.38), Z(3.72), CREAM, "FDLR")
    w.mb.box(S(9.60), S(7.32), OFF, OFF + 0.15, Z(3.72), Z(3.80), CREAM, "FTDLR")
    w.keep_out.append((S(9.60), S(7.32), Z(FF), Z(3.80)))
    S = S_
    # skin: black base band, clapboard to the eave soffit, cream frieze band, blue-grey corner boards
    base_band(w, -OFF, w.L + OFF, Z(H_BAND))
    skin(w, -OFF, w.L + OFF, Z(H_BAND), top, SIDING)
    fa, fb, fw = -OFF, w.L + OFF, OFF + 0.025                                                # frieze up to the soffit
    w.db.face([(fa, fw, Z(FRIEZE)), (fb, fw, Z(FRIEZE)), (fb, fw, top(fb)), (fa, fw, top(fa))], (0, 1, 0), CREAM)
    w.db.rect_z(fa, fb, OFF, fw, Z(FRIEZE), -1, CREAM)
    w.db.face([(fa, OFF, Z(FRIEZE)), (fa, fw, Z(FRIEZE)), (fa, fw, top(fa)), (fa, OFF, top(fa))], (-1, 0, 0), CREAM)
    w.db.face([(fb, OFF, Z(FRIEZE)), (fb, fw, Z(FRIEZE)), (fb, fw, top(fb)), (fb, OFF, top(fb))], (1, 0, 0), CREAM)
    w.keep_out.append((-OFF, w.L + OFF, Z(FRIEZE), 99))
    corner_board(w, -OFF, 1, Z(H_BAND), Z(FRIEZE))
    corner_board(w, w.L + OFF, -1, Z(H_BAND), Z(FRIEZE))
    clapboard(w, -OFF, w.L + OFF, Z(H_BAND), Z(FRIEZE))
    # corner brackets under the eave (E / W views: one at each front corner)
    for sc in (0.12, w.L - 0.12):
        bracket(w, sc, top(sc), w0=OFF + 0.025)
    emit(w, "N")


# ================================================================== E (Zebina Way, outward +u)
def facade_e():
    # main block gable (s = v - VS): blank on both floors (E view), one attic window under the apex
    w = Wall("E", (UE, VS), (UE, VN))
    S = lambda v: v - VS
    tf = lambda s: gable_top(UE + OFF)(VS + s)
    rv = ridge_v(UE)
    window(w, S(rv), 0.50, Z(7.55), Z(8.35), cw=0.09, rail=False)
    base_band(w, 0.0, w.L + OFF, Z(H_BAND))
    skin(w, 0.0, w.L + OFF, Z(H_BAND), tf, SIDING, breaks=(S(rv),))
    corner_board(w, w.L + OFF, -1, Z(H_BAND), tf(w.L) - 0.25)
    clapboard(w, 0.0, w.L + OFF, Z(H_BAND), lambda s: tf(s) - 0.24)
    rake = [(0.0, tf(0.0)), (S(rv), tf(S(rv))), (w.L + OFF, tf(w.L + OFF))]
    sloped_band(w, rake, 0.24, OFF, OFF + 0.025, CREAM, "FD")                                  # rake frieze board
    for v in (VN - 0.15, 12.85, 7.25, VS + 0.15):          # brackets: eave corners + mid-rake (E view)
        zt_ = Z(soffit_n(UE + OFF)) if v > VN - RET else tf(S(v))    # NE corner: under the cornice return
        bracket(w, S(v), zt_, w0=OFF + 0.025, depth=0.18, height=0.42)
    emit(w, "E")
    # rear wing E wall (s = v - RS, top under the shed overhang): upper window near the SE corner, a stacked pair near
    # the junction with the main block (SE + Zebina Way views); the junction board covers the 0.10 m step
    w = Wall("RE", (RE, RS), (RE, VS))
    S = lambda v: v - RS
    zt = Z(rear_roof(RE + OFF)) - T_OH
    window(w, S(0.75), 0.78, Z(4.00), Z(5.35))
    window(w, S(3.70), 0.78, Z(4.00), Z(5.35))
    window(w, S(3.70), 0.78, Z(1.00), Z(2.45))
    base_band(w, -OFF, w.L, Z(H_BAND_R))
    skin(w, -OFF, w.L, Z(H_BAND_R), zt, SIDING)
    corner_board(w, -OFF, 1, Z(H_BAND_R), zt)
    w.db.box(w.L - 0.12, w.L + 0.06, OFF, OFF + 0.125, Z(H_BAND_R), zt, SIDING, "FTDLR")      # junction board
    w.keep_out.append((w.L - 0.12, w.L + 0.06, Z(H_BAND_R), zt))
    clapboard(w, -OFF, w.L, Z(H_BAND_R), zt)
    emit(w, "E")


# ================================================================== S (rear yard / Zebina Way lot, outward -v)
def facade_s():
    # rear wing S face (s = u - UW): cross gable W with one small upper window; E part with the teal panelled door, the
    # "BOOKS" panel near the SE corner and a white downspout (SE view, Nov 2020). Export pass (REVIEW.md defect 2, panos
    # O7RUa_1Z6vzTMUImc-D7-Q h320 / tRit7Db_rArY_82psVxFDQ h300): the group is packed against the SE corner: the panel
    # 0.15 m inside the corner board, the door's E casing against the panel frame, the downspout ~0.2 m W of the door
    w = Wall("RS", (UW, RS), (RE, RS))
    S = lambda u: u - UW
    tf = lambda s: Z(rear_roof(UW + s)) - T_OH
    brk = [S(u) for u, _ in PROF if UW < u < RE]
    window(w, S(3.00), 0.45, Z(4.15), Z(4.85), cw=0.09, rail=False)
    g_d = H(gz(8.4, RS - 0.6))
    P_E = RE + OFF - 0.11 - 0.15                     # panel E edge: 0.15 m inside the SE corner board (u 9.35)
    P_W = P_E - 0.65                                 # panel 0.65 wide (u 8.70)
    D_E = P_W - 0.04 - 0.09                          # door leaf E edge: casing (0.09) against the frame (0.04)
    door(w, S(D_E - 0.90), S(D_E), Z(H_BAND_R), Z(H_BAND_R + 2.05), TEAL, casing=SIDING, panels=1)  # sill on the band
    U_DS = D_E - 0.90 - 0.09 - 0.25
    downspout(w, S(U_DS), Z(H(gz(U_DS, RS - 0.3)) - 0.05), Z(rear_roof(U_DS)) - 0.17, m=WHITE)   # up to the fascia
    print("REAR S door u", round(D_E - 0.90, 2), round(D_E, 2), "panel u", round(P_W, 2), round(P_E, 2), "downspout u",
          round(U_DS, 2))
    # BOOKS: white panel with a black frame, black stacked letters (sign node; the wording via text)
    sa, sb, z0, z1 = S(P_W), S(P_E), Z(g_d + 1.95), Z(g_d + 4.05)
    sg = MB()
    sg.box(sa, sb, OFF, OFF + 0.05, z0, z1, WHITE, "FTDLR")
    ob_ = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = w.M
    ob_["text"] = "B\nO\nO\nK\nS"
    ob_["cm_collide"] = 0
    for a, b, za, zb in ((sa - 0.04, sb + 0.04, z1, z1 + 0.04), (sa - 0.04, sb + 0.04, z0 - 0.04, z0),
                         (sa - 0.04, sa, z0, z1), (sb, sb + 0.04, z0, z1)):
        w.db.box(a, b, OFF, OFF + 0.055, za, zb, DARK, "FTDLR")
    w.keep_out.append((sa - 0.04, sb + 0.04, z0 - 0.04, z1 + 0.04))
    base_band(w, -OFF, w.L + OFF, Z(H_BAND_R))
    skin(w, -OFF, w.L + OFF, Z(H_BAND_R), tf, SIDING, breaks=brk)
    corner_board(w, -OFF, 1, Z(H_BAND_R), tf(0.0) - 0.02)
    corner_board(w, w.L + OFF, -1, Z(H_BAND_R), tf(w.L) - 0.02)
    clapboard(w, -OFF, w.L + OFF, Z(H_BAND_R), tf)
    # cross-gable rake frieze (S view: cream rake boards on the gable)
    rk = [(S(1.40), tf(S(1.40))), (S(4.15), tf(S(4.15))), (S(5.45), tf(S(5.45)))]
    sloped_band(w, rk, 0.20, OFF, OFF + 0.025, CREAM, "FD")
    emit(w, "S")
    # main block S wall above the rear roofs (s = u - UW): clapboard strips between the rear roof and the S eave soffit
    w = Wall("S", (UW, VS), (UE, VS))
    S = lambda u: u - UW
    zt = lambda s: Z(roof_s(UW + s, VS - OFF)) - T_OH
    zb = lambda s: Z(rear_roof(UW + s))
    N = 60
    for i in range(N):
        sa, sb = w.L * i / N, w.L * (i + 1) / N
        if zt(sa) - zb(sa) > 0.02 and zt(sb) - zb(sb) > 0.02:
            w.mb.face([(sa, OFF, zb(sa)), (sb, OFF, zb(sb)), (sb, OFF, zt(sb)), (sa, OFF, zt(sa))], (0, 1, 0), SIDING)
    emit(w, "S")


# ================================================================== W (side yard, outward -u): s = VN - v
def facade_w():
    # one plane from the NW corner to the rear wing's SW corner: main gable (v >= VS), then the wing under the porch roof
    w = Wall("W", (UW, VN), (UW, RS))
    S = lambda v: VN - v
    gt = gable_top(UW - OFF)
    z_pr = Z(H_LT - PORCH_T) - 0.01
    tf = lambda s: gt(VN - s) if VN - s >= VS - 1e-6 else z_pr
    rv = ridge_v(UW)
    window(w, S(rv), 0.50, Z(7.55), Z(8.35), cw=0.09, rail=False)                       # attic (W view, top right)
    for v in (9.90, 7.80):                                                                   # sv_west.py
        window(w, S(v), GLW, Z(UP[0]), Z(UP[1]))
    # porch doors onto the wing (ASSUMED: the porch is open on both levels, so the wing must be entered from it)
    door(w, S(1.60) - 0.45, S(1.60) + 0.45, Z(0.25), Z(2.30), WHITE, casing=CREAM)
    door(w, S(3.60) - 0.45, S(3.60) + 0.45, Z(3.30), Z(5.35), WHITE, casing=CREAM)
    downspout(w, S(VN - 0.30), Z(0.15), gt(VN - 0.30) - 0.02)                               # NW downspout (W view)
    base_band(w, -OFF, w.L + OFF, Z(H_BAND))
    skin(w, -OFF, w.L + OFF, Z(H_BAND), tf, SIDING, breaks=(S(rv), S(VS) - 1e-4, S(VS) + 1e-4))
    corner_board(w, -OFF, 1, Z(H_BAND), tf(0.0) - 0.25)
    corner_board(w, w.L + OFF, -1, Z(H_BAND), z_pr)
    clapboard(w, -OFF, w.L + OFF, Z(H_BAND), lambda s: tf(s) - (0.24 if VN - s >= VS else 0.0))
    rake = [(-OFF, gt(VN + OFF)), (S(rv), gt(rv)), (S(VS), gt(VS))]
    sloped_band(w, rake, 0.24, OFF, OFF + 0.025, CREAM, "FD")
    for v in (VN - 0.15, 12.85, 7.25):                    # brackets (W view: NW eave corner + under the rakes)
        zt_ = Z(soffit_n(UW - OFF)) if v > VN - RET else gt(v)       # NW corner: under the cornice return
        bracket(w, S(v), zt_, w0=OFF + 0.025, depth=0.18, height=0.42)
    emit(w, "W")


facade_n()
facade_e()
facade_s()
facade_w()


# ================================================================== world-space builders (grid G)
def W3(p):
    x, y = G(p[0], p[1])
    return Vector((x, y, p[2]))


def NRM(d):
    return tuple(W3(d) - W3((0, 0, 0)))


def fxyz(mb, P, N, m):
    mb.face_xyz([W3(p) for p in P], NRM(N), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """box aligned with grid G; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
    if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
        return
    if "S" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], (0, -1, 0), m)
    if "N" in sides: fxyz(mb, [(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)], (0, 1, 0), m)
    if "E" in sides: fxyz(mb, [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], (1, 0, 0), m)
    if "W" in sides: fxyz(mb, [(u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)], (-1, 0, 0), m)
    if "T" in sides: fxyz(mb, [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], (0, 0, 1), m)
    if "D" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)], (0, 0, -1), m)


def bar(mb, p0, p1, r, m):
    """square bar of half-width r between two grid points (u, v, z)"""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized() * r
    e2 = d.cross(e1).normalized() * r
    C = [e1 + e2, e1 - e2, -e1 - e2, -e1 + e2]
    for k in range(4):
        c0, c1 = C[k], C[(k + 1) % 4]
        fxyz(mb, [tuple(a + c0), tuple(b + c0), tuple(b + c1), tuple(a + c1)], tuple((c0 + c1)), m)
    fxyz(mb, [tuple(b + c) for c in C], tuple(d), m)
    fxyz(mb, [tuple(a + c) for c in C], tuple(-d), m)


def slab(mb, corners, fn, t, top_m, bot_m, edge_m, edges="SNEW"):
    """overhang slab over the grid rectangle corners = (u0, u1, v0, v1): top on the roof plane fn(u, v) (in h), bottom
    t lower (the soffit), and the listed edge faces"""
    u0, u1, v0, v1 = corners
    P = {k: (u, v) for k, (u, v) in {"a": (u0, v0), "b": (u1, v0), "c": (u1, v1), "d": (u0, v1)}.items()}
    tp = {k: (u, v, Z(fn(u, v))) for k, (u, v) in P.items()}
    bt = {k: (u, v, Z(fn(u, v)) - t) for k, (u, v) in P.items()}
    fxyz(mb, [tp["a"], tp["b"], tp["c"], tp["d"]], (0, 0, 1), top_m)
    fxyz(mb, [bt["a"], bt["b"], bt["c"], bt["d"]], (0, 0, -1), bot_m)
    for e, (k0, k1, n) in {"S": ("a", "b", (0, -1, 0)), "E": ("b", "c", (1, 0, 0)), "N": ("c", "d", (0, 1, 0)),
                           "W": ("d", "a", (-1, 0, 0))}.items():
        if e in edges:
            fxyz(mb, [bt[k0], bt[k1], tp[k1], tp[k0]], n, edge_m)


def fascia(mb, p0, p1, nrm, drop=0.18, th=0.03, rise=0.01, m=CREAM):
    """fascia board along a roof edge p0 -> p1 (grid points (u, v, h) on the slab's outer top edge), on the outside
    nrm = (du, dv)"""
    n = Vector((nrm[0], nrm[1], 0)).normalized() * th
    A = [(p0[0], p0[1], Z(p0[2]) + rise), (p1[0], p1[1], Z(p1[2]) + rise),
         (p1[0], p1[1], Z(p1[2]) - drop), (p0[0], p0[1], Z(p0[2]) - drop)]
    B = [(x + n.x, y + n.y, z) for x, y, z in A]
    fxyz(mb, B, (nrm[0], nrm[1], 0), m)
    fxyz(mb, [A[0], A[1], B[1], B[0]], (0, 0, 1), m)
    fxyz(mb, [A[3], A[2], B[2], B[3]], (0, 0, -1), m)
    d = Vector(p1) - Vector(p0)
    fxyz(mb, [A[0], B[0], B[3], A[3]], (-d.x, -d.y, 0), m)
    fxyz(mb, [A[1], B[1], B[2], A[2]], (d.x, d.y, 0), m)


ent, ent_d, rf, rd, po, pod = MB(), MB(), MB(), MB(), MB(), MB()   # entry, roofs, porch (+ non-colliding detail)

# ================================================================== ENTRY: concrete stoop + iron rails + awning frame
# head-on: a landing in front of the door at the sill, 4 steps down N to the sidewalk (-0.10), black iron rails with
# balusters on both sides (landing + stair), and an empty metal awning frame over the door.
LU0, LU1 = 7.50 + DU_ENT, 9.45 + DU_ENT
LV0, LV1 = VN + OFF, 16.60
ZL = Z(FF - 0.02)
g_s = H(gz(8.5 + DU_ENT, 17.8))
n_r = 5
rise = (FF - 0.02 - g_s) / n_r
gbox(ent, LU0, LU1, LV0, LV1, Z(g_s - 0.30), ZL, CONC, "NEWT")
for k in range(1, n_r):
    gbox(ent, LU0, LU1, LV1 + 0.28 * (k - 1), LV1 + 0.28 * k, Z(g_s - 0.30), ZL - rise * k, CONC, "NEWT")
V_FOOT = LV1 + 0.28 * (n_r - 1)
print("ENTRY landing h", round(FF - 0.02, 2), "rise", round(rise, 3), "sidewalk h", round(g_s, 2), "foot v", round(V_FOOT, 2))


def walk_h(v):
    """walking surface (h) of the stoop at v"""
    if v <= LV1:
        return FF - 0.02
    k = min(n_r - 1, int((v - LV1) / 0.28) + 1)
    return FF - 0.02 - rise * k


def nose_h(v):
    """nosing line (h) of the stair at v (linear from the landing edge to the foot)"""
    if v <= LV1:
        return FF - 0.02
    return FF - 0.02 - (v - LV1) / 0.28 * rise


for ur in (LU0 + 0.05, LU1 - 0.05):
    path = [(LV0 + 0.05, FF - 0.02), (LV1 - 0.03, FF - 0.02), (V_FOOT - 0.05, nose_h(V_FOOT - 0.05))]
    for vv, hh in path:
        bar(ent_d, (ur, vv, Z(walk_h(vv))), (ur, vv, Z(hh + 0.92)), 0.022, DARK)               # posts
    for dz, r in ((0.92, 0.02), (0.12, 0.012)):
        for (va, ha), (vb, hb_) in zip(path, path[1:]):
            bar(ent_d, (ur, va, Z(ha + dz)), (ur, vb, Z(hb_ + dz)), r, DARK)                    # top + bottom rails
    vv = LV0 + 0.17
    while vv < V_FOOT - 0.12:                                                                    # balusters
        hh = nose_h(vv)
        bar(ent_d, (ur, vv, Z(hh + 0.12)), (ur, vv, Z(hh + 0.92)), 0.007, DARK)
        vv += 0.12
# awning frame (head-on: no fabric; side bars, a front bar and two tension rods back to the wall)
VA = VN + 1.05
for ua in (7.45 + DU_ENT, 9.50 + DU_ENT):
    bar(ent_d, (ua, VN + OFF, Z(3.95)), (ua, VA, Z(3.72)), 0.015, DARK)
bar(ent_d, (7.45 + DU_ENT, VA, Z(3.72)), (9.50 + DU_ENT, VA, Z(3.72)), 0.015, DARK)
for ua in (7.80 + DU_ENT, 9.15 + DU_ENT):
    bar(ent_d, (ua, VN + OFF, Z(4.45)), (ua, VA, Z(3.72)), 0.008, DARK)

# ================================================================== PORCH (rear W): open two-level wooden porch
# S view: posts at the outer corners and an upper rail; W view: the upper deck, its rail and an exterior stair along the
# main W wall; lidar: the landing N of the porch roof at h ~3.3 (u -0.5 .. 1, v 5 .. 6.5). The deck runs the full depth
# under the roof (ASSUMED) and on to v 6.50; the stair descends N along the wall to grade (ASSUMED geometry).
PD, PD_T = 3.30, 0.25                   # deck top (h), thickness
U_IN = UW - OFF                         # W wall skin face
DV0, DV1 = RS + 0.02, 6.50
gbox(po, RW + 0.12, U_IN, DV0, DV1, Z(PD - PD_T), Z(PD), CONC, "SNWTD")   # deck edge 0.12 inside the roof edge
P_U = RW + 0.16
z_pr = lambda u: Z(rear_roof(u) - PORCH_T)
for pv in (RS + 0.07, 2.45, RN - 0.07, DV1 - 0.08):     # (the N post's face 0.02 inside the deck edge)
    gz0 = H(gz(P_U, pv)) - 0.1
    ztop = z_pr(P_U) if pv < RN else Z(PD + 1.0)
    gbox(po, P_U - 0.06, P_U + 0.06, pv - 0.06, pv + 0.06, Z(gz0), ztop, WHITE, "SNEWT")
# deck rail (W, S and the N end W of the stair): top + bottom rails, balusters every 0.15
ST_U0, ST_U1 = U_IN - 0.90, U_IN - 0.02  # stair width 0.88 (against the wall)
rails = [((P_U, RS + 0.07), (P_U, DV1 - 0.06)), ((P_U, RS + 0.07), (U_IN - 0.02, RS + 0.07)),
         ((P_U, DV1 - 0.06), (ST_U0 - 0.03, DV1 - 0.06))]
for (ua, va), (ub, vb) in rails:
    for dz, r in ((0.95, 0.035), (0.10, 0.025)):
        bar(pod, (ua, va, Z(PD + dz)), (ub, vb, Z(PD + dz)), r, WHITE)
    L_ = math.hypot(ub - ua, vb - va)
    n_b = int(L_ / 0.15)
    for k in range(1, n_b):
        f = k / n_b
        bar(pod, (ua + (ub - ua) * f, va + (vb - va) * f, Z(PD + 0.10)),
            (ua + (ub - ua) * f, va + (vb - va) * f, Z(PD + 0.95)), 0.018, WHITE)
# stair: 17 risers from the deck (3.30) down N to grade along the wall, two stringers, treads, an outer handrail
g_st = H(gz(0.5, 10.6))
n_st = max(2, round((PD - g_st) / 0.185))
r_st = (PD - g_st) / n_st
for k in range(1, n_st):
    v0 = DV1 + 0.25 * (k - 1)
    gbox(po, ST_U0, ST_U1, v0, v0 + 0.27, Z(PD - r_st * k - 0.04), Z(PD - r_st * k), CONC, "SNEWTD")
V_ST = DV1 + 0.25 * (n_st - 1)
# stringer feet 0.05 below the lowest DEM under them (REVIEW.md defect 7)
g_ft = min([g_st] + [H(gz(uu, vv)) for uu in (ST_U0 - 0.05, ST_U1 + 0.04) for vv in (V_ST - 0.3, V_ST)]) - 0.05
for us in (ST_U0 - 0.05, ST_U1 - 0.01):
    us1 = us + 0.05
    fxyz(po, [(us, DV1, Z(PD - 0.30)), (us, V_ST, Z(g_ft)), (us, V_ST, Z(g_st + 0.30)), (us, DV1, Z(PD))], (-1, 0, 0), WHITE)
    fxyz(po, [(us1, DV1, Z(PD - 0.30)), (us1, V_ST, Z(g_ft)), (us1, V_ST, Z(g_st + 0.30)), (us1, DV1, Z(PD))], (1, 0, 0), WHITE)
    fxyz(po, [(us, DV1, Z(PD)), (us, V_ST, Z(g_st + 0.30)), (us1, V_ST, Z(g_st + 0.30)), (us1, DV1, Z(PD))], (0, 0.6, 1), WHITE)
    fxyz(po, [(us, DV1, Z(PD - 0.30)), (us, V_ST, Z(g_ft)), (us1, V_ST, Z(g_ft)), (us1, DV1, Z(PD - 0.30))], (0, -0.6, -1), WHITE)
    fxyz(po, [(us, V_ST, Z(g_ft)), (us1, V_ST, Z(g_ft)), (us1, V_ST, Z(g_st + 0.30)), (us, V_ST, Z(g_st + 0.30))], (0, 1, 0), WHITE)
ur_ = ST_U0 - 0.03
bar(pod, (ur_, DV1 - 0.06, Z(PD + 0.95)), (ur_, V_ST, Z(g_st + 0.95)), 0.03, WHITE)
bar(pod, (ur_, V_ST, Z(g_ft)), (ur_, V_ST, Z(g_st + 0.95)), 0.04, WHITE)
n_b = int((V_ST - DV1) / 0.15)
for k in range(1, n_b):
    vv = DV1 + (V_ST - DV1) * k / n_b
    hh = PD + (g_st - PD) * k / n_b
    bar(pod, (ur_, vv, Z(hh + 0.05)), (ur_, vv, Z(hh + 0.95)), 0.016, WHITE)
print("PORCH stringer foot h", round(g_ft, 2), "deck h", PD, "stair risers", n_st, round(r_st, 3), "foot v", round(V_ST, 2), "grade h", round(g_st, 2))

# ================================================================== ROOFS
# main roof overhangs (head-on + E / W views: a shallow eave with a wide cream frieze and a cream fascia; rake boards
# on both gables). Slabs continue the lidar-fitted planes past the massing edge; their underside is the soffit.
rv_e, rv_w = ridge_v(UE + OH_R), ridge_v(UW - OH_R)
# Export pass: the N eave is a 0.40 m box cornice (the wall moved back to the lidar wall line, REVIEW.md defect 1) with a
# flat cream soffit at the fascia bottom, and it returns RET along both gables (cream blocks under the rake slabs).
def cornice(mb, u0, u1, v0, v1):
    """box cornice over grid u0..u1, v0..v1: top on roof_n, flat soffit at soffit_n(u), N face + both end faces"""
    tp = lambda u, v: (u, v, Z(roof_n(u, v)))
    bt = lambda u, v: (u, v, Z(soffit_n(u)))
    fxyz(mb, [tp(u0, v0), tp(u1, v0), tp(u1, v1), tp(u0, v1)], (0, 0, 1), SHINGLE)
    fxyz(mb, [bt(u0, v0), bt(u1, v0), bt(u1, v1), bt(u0, v1)], (0, 0, -1), CREAM)
    fxyz(mb, [bt(u0, v1), bt(u1, v1), tp(u1, v1), tp(u0, v1)], (0, 1, 0), CREAM)
    fxyz(mb, [bt(u1, v0), bt(u1, v1), tp(u1, v1), tp(u1, v0)], (1, 0, 0), CREAM)
    fxyz(mb, [bt(u0, v0), bt(u0, v1), tp(u0, v1), tp(u0, v0)], (-1, 0, 0), CREAM)


cornice(rd, UW - OH_R, UE + OH_R, VN, VN + OH_N)
for u0, u1, sg_ in ((UE, UE + OH_R, 1), (UW - OH_R, UW, -1)):
    rv = ridge_v((u0 + u1) / 2)
    slab(rd, (u0, u1, VS, rv), roof_s, T_OH, SHINGLE, CREAM, CREAM, "EW")
    slab(rd, (u0, u1, rv, VN), roof_n, T_OH, SHINGLE, CREAM, CREAM, "EW")
    # cornice return: from the flat soffit up to the rake slab's underside, v VN - RET .. VN
    uo, ui = (u1, u0) if sg_ > 0 else (u0, u1)
    va = VN - RET
    b_ = lambda v: Z(soffit_n(uo))
    t_ = lambda u, v: Z(roof_n(u, v)) - T_OH
    fxyz(rd, [(u0, va, b_(va)), (u1, va, b_(va)), (u1, VN, b_(VN)), (u0, VN, b_(VN))], (0, 0, -1), CREAM)
    fxyz(rd, [(uo, va, b_(va)), (uo, VN, b_(VN)), (uo, VN, t_(uo, VN)), (uo, va, t_(uo, va))], (sg_, 0, 0), CREAM)
    fxyz(rd, [(ui, va, b_(va)), (uo, va, b_(va)), (uo, va, t_(uo, va)), (ui, va, t_(ui, va))], (0, -1, 0), CREAM)
S_SEG = ((UW - OH_R, 2.45), (6.45, UE + OH_R))           # S eave, clear of the rear wing's cross gable + chimney
for u0, u1 in S_SEG:
    slab(rd, (u0, u1, VS - OH_S, VS), roof_s, T_OH, SHINGLE, CREAM, CREAM, "SEW")
    fascia(rd, (u0, VS - OH_S, roof_s(u0, VS - OH_S)), (u1, VS - OH_S, roof_s(u1, VS - OH_S)), (0, -1))
fascia(rd, (UW - OH_R, VN + OH_N, roof_n(UW - OH_R, VN + OH_N)), (UE + OH_R, VN + OH_N, roof_n(UE + OH_R, VN + OH_N)),
       (0, 1))
for uf, sg_ in ((UE + OH_R, 1), (UW - OH_R, -1)):
    rv = ridge_v(uf)
    pts = [(uf, VS - OH_S), (uf, rv), (uf, VN + OH_N)]
    hv = [roof_s(uf, pts[0][1]), roof_s(uf, rv), roof_n(uf, VN + OH_N)]
    for k in range(2):
        fascia(rd, (*pts[k], hv[k]), (*pts[k + 1], hv[k + 1]), (sg_, 0), drop=0.20)
# ridge cap (dark shingle) along the main ridge
for k in range(8):
    u0 = UW - OH_R + (UE - UW + 2 * OH_R) * k / 8
    u1 = UW - OH_R + (UE - UW + 2 * OH_R) * (k + 1) / 8
    r0, r1 = ridge_v(u0), ridge_v(u1)
    h0, h1 = roof_s(u0, r0), roof_s(u1, r1)
    fxyz(rd, [(u0, r0 - 0.15, Z(h0 - 0.093)), (u1, r1 - 0.15, Z(h1 - 0.093)), (u1, r1, Z(h1 + 0.03)), (u0, r0, Z(h0 + 0.03))],
         (0, -0.6, 1), SHINGLE)
    fxyz(rd, [(u0, r0 + 0.15, Z(h0 - 0.091)), (u1, r1 + 0.15, Z(h1 - 0.091)), (u1, r1, Z(h1 + 0.03)), (u0, r0, Z(h0 + 0.03))],
         (0, 0.6, 1), SHINGLE)

# rear wing + porch roof overhangs: S edge along the whole profile, E edge of the shed, W edge of the porch roof
ubr = [RW] + [u for u, _ in PROF] + [RE + OH_RR]
ubr = sorted(set(ubr))
rr = lambda u, v: rear_roof(u)
for u0, u1 in zip(ubr, ubr[1:]):
    slab(rd, (u0, u1, RS - OH_RR, RS), rr, T_OH, MEMB, CREAM, CREAM, "S")
    fascia(rd, (u0, RS - OH_RR, rear_roof(u0)), (u1, RS - OH_RR, rear_roof(u1)), (0, -1), drop=0.16)
slab(rd, (RE, RE + OH_RR, RS, VS), rr, T_OH, MEMB, CREAM, CREAM, "E")
fascia(rd, (RE + OH_RR, RS - OH_RR, rear_roof(RE + OH_RR)), (RE + OH_RR, VS, rear_roof(RE + OH_RR)), (1, 0), drop=0.16)
# porch roof: its W edge is the lidar edge REAR_W (the posts stand 0.16 m inside it), no extra slab
fascia(rd, (RW, RS - OH_RR, rear_roof(RW)), (RW, RN, rear_roof(RW)), (-1, 0), drop=0.16)
fascia(rd, (RW, RN, rear_roof(RW)), (UW, RN, rear_roof(UW)), (0, 1), drop=0.16)

# plumbing vents (REVIEW.md defect 6; close satellite top-down: two small white pipes ~1.5 m from the W gable and ~1 m
# from the E gable). The slope is not legible: put on the rear (S) slope, mid-way up. cm_collide = 0 detail.
for uvt in (MS["ROOF_W"] + 1.5, MS["ROOF_E"] - 1.0):
    hv_ = roof_s(uvt, 7.6)
    bar(rd, (uvt, 7.6, Z(hv_ - 0.10)), (uvt, 7.6, Z(hv_ + 0.40)), 0.05, WHITE)

# chimneys (E / W views: plain red-brick stacks): a corbel course and a concrete cap
for nm, u0, u1, v0, v1, top_h in CHIMNEYS:
    z1 = Z(top_h)
    gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, z1 - 0.30, z1 - 0.22, BRICK, "SNEWTD")
    gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, z1, z1 + 0.05, CONC, "SNEWT")

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
                         (po, "F_Porch", "PORCH", 1), (pod, "F_Porch_detail", DETAIL, 0),
                         (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0)):
    if mb.f:
        ob = bpy.data.objects.new(name, mb.mesh(name))
        coll(cn).objects.link(ob)
        if not cm:
            ob["cm_collide"] = 0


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
tris, total, mats = {}, 0, set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        mats |= {s.material.name for s in o.material_slots if s.material}
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), sorted(mats))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

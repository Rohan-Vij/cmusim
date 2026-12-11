# 99 Gladstone Road (CMU-owned house, 1938; OSM way/27643470): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/gladstone_99.blend \
#       --python blender/reference/gladstone_99/src/facades.py
# 1. re-execs massing.py (rebuilds GLADSTONE_99_MASSING; no verify / save) and turns the eave slabs' soffit + fascia
#    faces white (boxed aluminium eave, SV); 2. rebuilds every other child collection of GLADSTONE_99 (FACADE_SE / NE /
#    NW / SW, FACADE_ANNEX, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL); 3. box UVs; 4. lidar check; save.
# Every wall gets a brick skin OFF m proud of its massing face with the openings recessed back to the glass (GW), so the
# massing stays the shadow / collider source and the lidar fit is unchanged. Sashes, sills, gutters, downspouts, rails,
# vents and the meter are cm_collide = 0 detail.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   SV Jul 2011, pano UBfbk9Em3T1StNiq7bPbIg (Gladstone Rd, G ~(8.2, -6)), heading 331: the SE front head-on. Fitted on the
#     two front corners (u -0.64 / 14.60; 0.01675 m/px at the wall) and on the soffit (40.27) + the patio at the SW ground
#     window (35.85) vertically (0.0157 m/px). All front u / Z below come from this fit (+-0.1 m).
#   SV Jul 2011, pano jae62VTt0rKYTL3WhFDkkg (road bend, G ~(-2.3, -6)), headings 20 / 340: the front from the SW, the
#     exterior SW chimney with a clay flue pot, the fenced SW side yard.
#   SV Jun 2019, pano bsTXse0evSxzZJjZS41uTA (Gladstone Rd NE, G ~(19, -11.5)), headings 292 / 322: the front from the
#     NE and the NE end: a white corner window at the front NE corner (wide pane on the front, narrow one returning on the
#     NE wall), two upper windows and a ground pair on the NE wall, a downspout, the rock-faced stone foundation with a
#     white basement door and a lamp near the front, two box vents + a vent stack on the SE slope, the hood with "99".
#   Not seen (ASSUMED, marked below): the SW end's windows, the whole rear (NW) and its porch / addition, the annex.
# Frames: G = house grid (massing.py): +u NE along Gladstone Rd, +v NW (the front faces -v). Heights are absolute Z.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "gladstone_99", "GLADSTONE_99"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, rp_z, main_roof_z = MS["G"], MS["rp_z"], MS["main_roof_z"]
W_SW, W_NE, W_SE, W_NW = MS["W_SW"], MS["W_NE"], MS["W_SE"], MS["W_NW"]
R_SW, R_NE, R_SE, R_NW = MS["R_SW"], MS["R_NE"], MS["R_SE"], MS["R_NW"]
WW_NE, WW_NW, WR_NE, WR_NW = MS["WW_NE"], MS["WW_NW"], MS["WR_NE"], MS["WR_NW"]
EAVE_Z, WING_EAVE, SOFFIT_T = MS["EAVE_Z"], MS["WING_EAVE"], MS["SOFFIT_T"]
RP_U0, RP_U1, RP_V0, RP_V1 = MS["RP_U0"], MS["RP_U1"], MS["RP_V0"], MS["RP_V1"]
FP_U0, FP_U1, FP_V1, FP_TOP, FP_T = MS["FP_U0"], MS["FP_U1"], MS["FP_V1"], MS["FP_TOP"], MS["FP_T"]
Z_BASE, RP_BASE, ANNEX_BASE, ANNEX = MS["Z_BASE"], MS["RP_BASE"], MS["ANNEX_BASE"], MS["ANNEX"]
CHIMNEYS = MS["CHIMNEYS"]
DEM = MS["dem"]

SOF_M = EAVE_Z - SOFFIT_T        # 40.27: main eave soffit = top of the main walls' skin
SOF_W = WING_EAVE - SOFFIT_T     # 40.30: wing eave soffit


def dem_at(x, y):
    nx, ny, x0, y0, c, z = DEM["nx"], DEM["ny"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
    fx, fy = (x - x0) / c, (y - y0) / c
    i, j = max(0, min(nx - 2, int(fx))), max(0, min(ny - 2, int(fy)))
    tx, ty = min(1, max(0, fx - i)), min(1, max(0, fy - j))
    a, b = z[j * nx + i], z[j * nx + i + 1]
    cc, d = z[(j + 1) * nx + i], z[(j + 1) * nx + i + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (cc * (1 - tx) + d * tx) * ty


def gz(u, v):
    """bare-earth Z at grid point u, v"""
    return dem_at(*G(u, v))


OFF, GW = 0.06, 0.015           # skin / glass plane (w, m outward of the massing wall)
STONE_W = OFF + 0.03            # rock-faced stone foundation face (proud of the brick)
Z_STONE = 36.20                 # top of the exposed stone foundation (front u > 10.05, NE end, rear): SV 2011 / 2019
# window rows (SV 2011 fit): ground floor heads 37.65; the upper floor's windows sit high, just under the soffit
GH = 37.65                      # ground-floor window head
UP = (39.05, 40.02)             # upper-floor windows (front SW pair, NE end, ASSUMED elsewhere)
FL_G = 36.25                    # ground-floor window sill (NE corner window, NE pair, ASSUMED elsewhere)
DOOR_Z = 36.15                  # front door sill = stoop landing (DEM 35.97-36.1 at the door)

BRICK, SHINGLE, MEMB, WHITE = "MAT_BrickRed", "MAT_RoofShingle", "MAT_RoofMembraneDark", "MAT_TrimWhite"
GLASS, CONC, STEEL, STONE = "MAT_Glass", "MAT_Concrete", "MAT_RailSteel", "MAT_Fieldstone"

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


mat(WHITE, (0.86, 0.86, 0.83), 0.7)                       # white sashes, casings, boxed eaves, gutters (shared value)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # stoop, steps, round step, chimney caps (shared value)
mat(STEEL, (0.16, 0.17, 0.18), 0.5, 0.6)                  # black iron rails, meter, lamp, conduit, vents (shared value)
mat(STONE, (0.47, 0.45, 0.42), 0.95)                      # rock-faced stone foundation (shared with boss_house)
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE, MEMB))                       # massing.py

# boxed aluminium eaves: the massing eave slabs' soffit + fascia faces (slot 0) read white, the shingle tops stay
for nm in ("M_RoofMain", "M_RoofWing"):
    bpy.data.objects[nm].data.materials[0] = bpy.data.materials[WHITE]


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
def skin(W, s0, s1, z0, top_fn, m=BRICK, breaks=(), w_out=None, w_in=GW, holes=None):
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
                    zb > ztop - 1e-6], h[5] if len(h) > 5 else w_in))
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
        ta, tb = top_fn(sa + 1e-6), top_fn(sb - 1e-6)
        if max(ta, tb) - z > 1e-4:
            P = [(sa, w_out, z), (sb, w_out, z), (sb, w_out, max(tb, z)), (sa, w_out, max(ta, z))]
            mb.face(P, (0, 1, 0), m)
    for (a, b, za, zb, clip, wi) in Hs:
        if not clip[0]:
            mb.rect_s(a, wi, w_out, za, zb, 1, m)
        if not clip[1]:
            mb.rect_s(b, wi, w_out, za, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, wi, w_out, za, 1, m)
        if not clip[3]:
            mb.rect_z(a, b, wi, w_out, zb, -1, m)


def strip(W, s0, s1, bot_fn, top_fn, m=BRICK, w=None):
    """hole-free skin face between two straight lines bot_fn(s) .. top_fn(s) (sloped porch-roof abutments)"""
    w = W.off if w is None else w
    bot_fn, top_fn = as_fn(bot_fn), as_fn(top_fn)
    W.mb.face([(s0, w, bot_fn(s0)), (s1, w, bot_fn(s1)), (s1, w, top_fn(s1)), (s0, w, top_fn(s0))], (0, 1, 0), m)


def stone_base(W, s0, s1, z0, z_top=Z_STONE, end_l=True, end_r=True):
    """rock-faced stone foundation: face at STONE_W from z0 to z_top (with the wall's holes), its top ledge and ends"""
    skin(W, s0, s1, z0, z_top, m=STONE, w_out=STONE_W)
    W.mb.rect_z(s0, s1, W.off, STONE_W, z_top, 1, STONE)
    if end_l:
        W.mb.rect_s(s0, W.off, STONE_W, z0, z_top, -1, STONE)
    if end_r:
        W.mb.rect_s(s1, W.off, STONE_W, z0, z_top, 1, STONE)


def window(W, sc, gw, za, zh, n=1, sill=True, meet=True):
    """white 1-over-1 double-hung window (n sashes side by side, white mullions): glass recessed to GW, white frame +
    meeting rails, brick rowlock sill"""
    a, b = sc - gw / 2, sc + gw / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    fw, d0, d1 = 0.06, GW, GW + 0.04
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    cw = (gw - 2 * fw) / n
    for k in range(1, n):
        x = a + fw + cw * k
        W.db.box(x - 0.045, x + 0.045, d0, d1, za + fw, zh - fw, WHITE, "FLR")
    if meet:
        zm = (za + zh) / 2
        W.db.box(a + fw, b - fw, d0, d1 + 0.012, zm - 0.03, zm + 0.03, WHITE, "FTD")
    if sill:
        W.db.box(a - 0.06, b + 0.06, W.off, W.off + 0.06, za - 0.09, za, BRICK, "FTDLR")


def door(W, sc, dw, z0, zh, leaf=WHITE, glass_top=True, casing=True, w0=None):
    """door leaf set back to GW in a stepped hole; optional glazed upper half and white casing (on the wall face w0:
    W.off for brick, STONE_W for a door set in the stone foundation)"""
    w0 = W.off if w0 is None else w0
    a, b = sc - dw / 2, sc + dw / 2
    W.holes.append((a, b, z0, zh, "stepped"))
    W.mb.rect_w(a, b, z0, zh, GW, 1, leaf)
    if glass_top:
        W.db.rect_w(a + 0.14, b - 0.14, zh - 0.95, zh - 0.18, GW + 0.006, 1, GLASS)
    W.db.box(b - 0.13, b - 0.07, GW, GW + 0.07, z0 + 0.95, z0 + 1.02, STEEL, "FTDLR")             # knob
    if casing:
        for a_, b_ in ((a - 0.08, a), (b, b + 0.08)):
            W.db.box(a_, b_, w0, w0 + 0.025, z0, zh, WHITE, "FLR")
        W.db.box(a - 0.08, b + 0.08, w0, w0 + 0.025, zh, zh + 0.10, WHITE, "FTLR")


def surround(W, sc, gw, za, zh, t=0.08):
    """broad flat white surround (sides + head) on the skin face round a window opening (SV 2011: front SW pairs and
    the NE corner window); the brick sill stays underneath"""
    a, b = sc - gw / 2, sc + gw / 2
    W.db.box(a - t, a, W.off, W.off + 0.03, za, zh + t, WHITE, "FL")
    W.db.box(b, b + t, W.off, W.off + 0.03, za, zh + t, WHITE, "FR")
    W.db.box(a - t, b + t, W.off, W.off + 0.03, zh, zh + t, WHITE, "FTLR")


def downspout(W, sc, z0, z1, m=WHITE):
    W.db.box(sc - 0.04, sc + 0.04, W.off + 0.02, W.off + 0.10, z0, z1, m, "FTLR")


def sign(W, name, text, a, b, z0, z1, m=WHITE, w0=None):
    w0 = W.off if w0 is None else w0
    sg = MB()
    sg.box(a, b, w0, w0 + 0.02, z0, z1, m, "FTDLR")
    ob_ = bpy.data.objects.new(name, sg.mesh(name))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = W.M
    ob_["text"] = text
    ob_["cm_collide"] = 0


# ================================================================== SE FRONT (Gladstone Rd, outward -v): s = u - W_SW
U_STONE = 10.05                 # SV 2011: the stone foundation shows from just NE of the stoop steps to the NE corner
DOOR_U, DOOR_W = 8.37, 0.90     # SV 2011 fit: door u 7.94..8.79 (+ casing); NOTES estimate u 7.5-8.5
HOOD = (7.52, 9.22)             # gabled door hood u extent (SV 2011 / 2019), centred on the door
CW_U = (13.42, 14.50)           # front leg of the NE corner window (SV 2011: u 13.46..14.5 incl. casing)
CW_V = (W_SE + 0.12, 0.12)      # NE leg of the corner window (SV 2019 292 / 322: narrow sash returning round the corner)


def facade_se():
    w = Wall("SE", (W_SW, W_SE), (W_NE, W_SE))
    S = lambda u: u - W_SW
    # upper floor: a short wide pair right under the eave at the SW end, one taller single left of the door (stair
    # landing?), plain brick over the NE half (SV 2011 / 2019)
    window(w, S(0.50), 1.62, UP[0], UP[1], n=2)
    surround(w, S(0.50), 1.62, UP[0], UP[1])
    window(w, S(5.91), 0.88, 38.12, 39.42)
    # ground floor: tall pair at the SW end (sill just over the sloping patio), the door, a short pair right of the
    # door, the wide pane of the NE corner window
    window(w, S(1.95), 1.58, 36.00, GH, n=2)
    surround(w, S(1.95), 1.58, 36.00, GH)
    door(w, S(DOOR_U), DOOR_W, DOOR_Z, DOOR_Z + 2.00)
    window(w, S(10.65), 1.48, 36.71, GH, n=2)
    window(w, S((CW_U[0] + CW_U[1]) / 2), CW_U[1] - CW_U[0], FL_G, GH)
    surround(w, S((CW_U[0] + CW_U[1]) / 2), CW_U[1] - CW_U[0], FL_G, GH)
    # basement glass-block window low in the stone near the NE corner (SV 2011: u 13.0..13.9, Z 34.64..35.08)
    a, b, za, zb = S(13.00), S(13.90), 34.62, 35.10
    w.holes.append((a, b, za, zb))
    w.mb.rect_w(a, b, za, zb, STONE_W - 0.03, 1, CONC)
    for k in range(1, 4):
        x = a + (b - a) * k / 4
        w.db.box(x - 0.012, x + 0.012, STONE_W - 0.03, STONE_W - 0.02, za, zb, WHITE, "F")
    w.db.box(a, b, STONE_W - 0.03, STONE_W - 0.02, (za + zb) / 2 - 0.012, (za + zb) / 2 + 0.012, WHITE, "F")
    # electric meter on the brick right of the short pair, with its conduit up to the lamp bracket under the eave
    # (SV 2011: meter u 11.48..11.75 Z 36.2..36.62; bracket at u ~10.35, Z ~40.0)
    w.db.box(S(11.48), S(11.75), OFF, OFF + 0.14, Z_STONE + 0.05, 36.66, STEEL, "FTDLR")
    # conduit, run and bracket are a pale painted pipe (SV 2011 heading 331, 2019 heading 300); only the meter is dark
    w.db.box(S(11.59), S(11.64), OFF, OFF + 0.05, 36.66, 39.98, WHITE, "FLR")
    w.db.box(S(10.35), S(11.64), OFF, OFF + 0.05, 39.93, 39.98, WHITE, "FTDLR")
    w.db.box(S(10.30), S(10.42), OFF, OFF + 0.22, 39.88, 40.02, WHITE, "FTDLR")             # lamp bracket
    # white wall vent right of the short pair (SV 2011: u 12.15..12.49, Z 37.09..37.25)
    w.db.box(S(12.15), S(12.49), OFF, OFF + 0.06, 37.09, 37.25, WHITE, "FTDLR")
    # downspout between the SW pairs (SV: u ~3.85), from the gutter to the patio
    downspout(w, S(3.85), gz(3.85, W_SE - 0.2) - 0.05, SOF_M + 0.03)
    s_st = S(U_STONE)
    skin(w, -OFF, s_st, Z_BASE, SOF_M)
    skin(w, s_st, w.L + STONE_W, Z_STONE, SOF_M)
    stone_base(w, s_st, w.L + STONE_W, Z_BASE, end_r=False)
    emit(w, "SE")
    return w


# ================================================================== NE END (driveway side, outward +u): s = v - W_SE
def facade_ne():
    w = Wall("NE", (W_NE, W_SE), (W_NE, W_NW))
    S = lambda v: v - W_SE
    # corner-window return, a ground pair, two upper windows (SV 2019 NE views; v +-0.3)
    window(w, S((CW_V[0] + CW_V[1]) / 2), CW_V[1] - CW_V[0], FL_G, GH)
    window(w, S(2.85), 1.50, FL_G, GH, n=2)
    window(w, S(0.35), 0.86, UP[0], UP[1])
    window(w, S(3.90), 0.86, UP[0], UP[1])
    # white basement door in the stone near the front, a lamp over it (SV 2019 322)
    g_d = gz(W_NE + 0.5, 0.6)
    door(w, S(0.60), 0.86, g_d + 0.05, g_d + 2.05, glass_top=False, casing=False)
    w.db.box(S(0.60) - 0.07, S(0.60) + 0.07, STONE_W, STONE_W + 0.16, g_d + 2.20, g_d + 2.42, STEEL, "FTDLR")
    # downspouts: front third (SV 2019) and the back corner (ASSUMED)
    downspout(w, S(1.60), gz(W_NE + 0.3, 1.6) - 0.05, SOF_M + 0.03)
    downspout(w, S(W_NW - 0.15), gz(W_NE + 0.3, W_NW) - 0.05, SOF_M + 0.03)
    skin(w, -STONE_W, w.L + STONE_W, Z_STONE, SOF_M)
    stone_base(w, -STONE_W, w.L + STONE_W, Z_BASE, end_l=False, end_r=False)
    emit(w, "NE")


# ================================================================== NW REAR (wooded slope, outward +v): ALL ASSUMED
def facade_nw():
    # main block's rear NE of the porch (u RP_U1..W_NE, s = W_NE - u): a window per floor + a walk-out basement door
    w = Wall("NW", (W_NE, W_NW), (RP_U1, W_NW))
    S = lambda u: W_NE - u
    window(w, S(13.00), 0.86, UP[0], UP[1])                                              # ASSUMED
    window(w, S(13.00), 0.86, FL_G, GH)                                                  # ASSUMED
    g_d = gz(12.30, W_NW + 0.5)
    door(w, S(12.30), 0.86, g_d + 0.05, g_d + 2.05, glass_top=True, casing=True, w0=STONE_W)  # ASSUMED; casing on the stone
    skin(w, -STONE_W, w.L - OFF, Z_STONE, SOF_M)
    stone_base(w, -STONE_W, w.L - OFF, Z_BASE, end_l=False)
    # the strip of main rear wall over the porch roof (u WW_NE..RP_U1): plain brick from the porch roof to the soffit
    s0, s1 = S(RP_U1) - OFF, S(WW_NE) - OFF
    strip(w, s0, s1, lambda s: rp_z(W_NE - s, W_NW + OFF) - 0.03, SOF_M)
    emit(w, "NW")
    # rear porch / addition (massing M_RearPorch; roof rising NE 38.7 -> 39.7): ASSUMED a glazed sun porch at the
    # ground-floor level over a walk-out basement (the lidar sees only its roof under 44-46 m canopy)
    w = Wall("PNE", (RP_U1, W_NW), (RP_U1, RP_V1))                                      # NE face, s = v - W_NW
    S = lambda v: v - W_NW
    window(w, S(7.25), 1.50, 36.55, 38.10, n=2)                                          # ASSUMED
    skin(w, OFF, w.L + OFF, RP_BASE, lambda s: rp_z(RP_U1 + OFF, W_NW + s))
    emit(w, "NW")
    w = Wall("PNW", (RP_U1, RP_V1), (RP_U0, RP_V1))                                     # NW face, s = RP_U1 - u
    S = lambda u: RP_U1 - u
    for uc in (10.05, 7.85, 5.65):
        window(w, S(uc), 1.50, 36.55, 38.10, n=2)                                        # ASSUMED
    g_d = gz(9.0, RP_V1 + 0.5)
    door(w, S(9.00), 0.86, g_d + 0.05, g_d + 2.05)                                       # ASSUMED basement door
    window(w, S(6.40), 0.86, max(34.05, gz(6.4, RP_V1 + 0.5) + 0.6), 35.05)              # ASSUMED basement window
    downspout(w, S(RP_U1 - 0.12), gz(RP_U1, RP_V1 + 0.3) - 0.05, rp_z(RP_U1, RP_V1) - 0.05)
    skin(w, -OFF, w.L + OFF, RP_BASE, lambda s: rp_z(RP_U1 - s, RP_V1 + OFF))
    emit(w, "NW")
    w = Wall("PSW", (RP_U0, RP_V1), (RP_U0, WW_NW))                                     # SW stub beyond the wing
    skin(w, -OFF, w.L - OFF, RP_BASE, lambda s: rp_z(RP_U0 - OFF, RP_V1 - s))
    emit(w, "NW")
    # wing NE face over the porch roof (u WW_NE, v W_NW..WW_NW): plain brick strip
    w = Wall("WNE", (WW_NE, W_NW), (WW_NE, WW_NW))
    strip(w, OFF, w.L - OFF, lambda s: rp_z(WW_NE + OFF, W_NW + s) - 0.03, SOF_W)
    emit(w, "NW")
    # wing NW face (u WW_NE..W_SW, s = WW_NE - u) under the flat porch roof: walk-out door, a window per floor (ASSUMED)
    w = Wall("WNW", (WW_NE, WW_NW), (W_SW, WW_NW))
    S = lambda u: WW_NE - u
    g_d = max(gz(u_, WW_NW + 0.05) for u_ in (1.80, 2.25, 2.70))                         # grade at the wall face
    door(w, S(2.25), 0.90, g_d + 0.05, g_d + 2.05)                                       # ASSUMED
    window(w, S(2.25), 0.86, FL_G, GH)                                                   # ASSUMED
    window(w, S(2.25), 0.86, UP[0], UP[1])                                               # ASSUMED
    downspout(w, S(W_SW + 0.12), gz(W_SW, WW_NW + 0.3) - 0.05, SOF_W + 0.03)
    skin(w, OFF, w.L + OFF, Z_BASE, SOF_W)
    emit(w, "NW")


# ================================================================== SW END (side yard, outward -u): s = WW_NW - v
def facade_sw():
    w = Wall("SW", (W_SW, WW_NW), (W_SW, W_SE))
    S = lambda v: WW_NW - v
    # exterior chimney at v 1.95..3.45 (massing). Windows each side of it and on the wing: ASSUMED (no usable view)
    for v in (0.75, 4.65, 7.00):
        window(w, S(v), 0.86, UP[0], UP[1])                                              # ASSUMED
        window(w, S(v), 0.86, FL_G, GH)                                                  # ASSUMED
    tp = lambda s: SOF_W if WW_NW - s > W_NW else SOF_M
    skin(w, -OFF, w.L + OFF, Z_BASE, tp, breaks=(S(W_NW) - 1e-4, S(W_NW) + 1e-4))
    emit(w, "SW")


facade_se()
facade_ne()
facade_nw()
facade_sw()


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


rf, rd = MB(), MB()              # roofs (collide), roof / trim detail (no collide)
ent = MB()                       # stoop, steps (collide)

# ================================================================== ENTRY
# stoop landing in front of the door (SV 2011 / 2019: a concrete landing as wide as the hood, iron rails both sides,
# steps down to the NE where the front walk falls with the grade)
VF = W_SE + OFF                   # skin face
L_U0, L_U1, L_V0 = HOOD[0], HOOD[1], W_SE - 1.45
g_lo = min(gz(u, v) for u in (L_U0, L_U1) for v in (L_V0, W_SE)) - 0.25
gbox(ent, L_U0, L_U1, L_V0, VF, g_lo, DOOR_Z, CONC, "SEWT")
STEPS = []
z_t, u_t = DOOR_Z, L_U1
while True:
    z_n = z_t - 0.17
    if z_n < gz(u_t + 0.3, (L_V0 + W_SE) / 2) + 0.02:
        break
    zb_ = min(gz(u_t + du, v_) for du in (0.0, 0.3) for v_ in (L_V0, W_SE)) - 0.25     # follow the falling walk
    gbox(ent, u_t, u_t + 0.30, L_V0, VF, zb_, z_n, CONC, "SEWT")
    STEPS.append((u_t, z_n))
    u_t, z_t = u_t + 0.30, z_n
U_FOOT, Z_FOOT = u_t, z_t
# rails (black iron): SW end of the landing, NE side down the steps (open at the landing front)
for uu, zz0, zz1, ua, ub in ((L_U0 + 0.03, DOOR_Z, DOOR_Z, L_U0 + 0.03, L_U0 + 0.03),
                             (L_U1 - 0.03, DOOR_Z, Z_FOOT, L_U1 - 0.03, U_FOOT - 0.03)):
    vr = L_V0 + 0.04
    bar(rd, (ua, VF, zz0 + 0.90), (ua, vr, zz0 + 0.90), 0.015, STEEL)
    bar(rd, (ua, vr, zz0 + 0.90), (ua, vr, zz0), 0.015, STEEL)
    bar(rd, (ua, VF, zz0 + 0.90), (ua, VF, zz0), 0.015, STEEL)
    for k in range(1, 6):
        vv = VF + (vr - VF) * k / 6
        bar(rd, (ua, vv, zz0 + 0.10), (ua, vv, zz0 + 0.88), 0.008, STEEL)
    if ub > ua + 0.05:                                    # stair rail along the steps' front edge
        bar(rd, (ua, vr, zz0 + 0.90), (ub, vr, zz1 + 0.90), 0.015, STEEL)
        bar(rd, (ub, vr, zz1 + 0.90), (ub, vr, zz1), 0.015, STEEL)
# the round concrete step left of the door (SV 2011: u 4.65..6.83, a half-disc on the patio)
RS_C, RS_R = 5.74, 1.05
rs_top = gz(RS_C, W_SE - 0.6) + 0.22
rs_bot = min(gz(RS_C + d_, W_SE - 0.6) for d_ in (-1, 0, 1)) - 0.20
n_seg = 10
v_back = W_SE - 0.25
P_top, P_bot = [], []
for k in range(n_seg + 1):
    t = math.pi * k / n_seg
    P_top.append((RS_C + RS_R * math.cos(t), v_back - RS_R * 0.75 * math.sin(t), rs_top))
    P_bot.append((RS_C + RS_R * math.cos(t), v_back - RS_R * 0.75 * math.sin(t), rs_bot))
fxyz(ent, P_top, (0, 0, 1), CONC)
for k in range(n_seg):
    a0, a1 = P_top[k], P_top[k + 1]
    b0, b1 = P_bot[k], P_bot[k + 1]
    mx, my = (a0[0] + a1[0]) / 2 - RS_C, (a0[1] + a1[1]) / 2 - v_back
    fxyz(ent, [b0, b1, a1, a0], (mx, my, 0), CONC)
fxyz(ent, [P_bot[0], P_bot[-1], P_top[-1], P_top[0]], (0, 1, 0), CONC)
print("ENTRY sill", DOOR_Z, "steps", [(round(u, 2), round(z, 2)) for u, z in STEPS], "round step top", round(rs_top, 2))

# ================================================================== DOOR HOOD (gabled, shingled, white pediment "99")
HV0, HV1 = W_SE - 0.80, VF        # front edge, wall
H_EAVE, H_APEX = DOOR_Z + 2.12, DOOR_Z + 2.62
hu0, hu1 = HOOD
hc = (hu0 + hu1) / 2
RT = 0.07                         # roof board + shingles
for (ua, ub) in ((hu0 - 0.05, hc), (hc, hu1 + 0.05)):
    # sloped plane from eave at the outer u to apex at hc
    outer, inner = (ua, hc) if ua < hc - 1e-6 else (ub, hc)
    zo = H_EAVE - 0.03
    T = [(outer, HV0 - 0.06, zo + RT), (inner, HV0 - 0.06, H_APEX + RT), (inner, HV1, H_APEX + RT), (outer, HV1, zo + RT)]
    B = [(x, y, z - RT) for x, y, z in T]
    sg_ = -1 if outer < hc else 1
    fxyz(rf, T, (sg_ * 0.6, 0, 1), SHINGLE)
    fxyz(rf, B, (-sg_ * 0.6, 0, -1), WHITE)
    fxyz(rf, [B[0], B[3], T[3], T[0]], (sg_, 0, 0), WHITE)                              # fascia
    fxyz(rf, [B[0], B[1], T[1], T[0]], (0, -1, 0), WHITE)                               # front rake board
# pediment (tympanum) set back 0.10 behind the rake, closed with a white horizontal cornice board
PV = HV0 + 0.04
fxyz(rf, [(hu0 + 0.05, PV, H_EAVE - 0.06), (hu1 - 0.05, PV, H_EAVE - 0.06), (hc, PV, H_APEX - 0.06)], (0, -1, 0), WHITE)
gbox(rf, hu0 + 0.02, hu1 - 0.02, HV0 - 0.02, HV1, H_EAVE - 0.18, H_EAVE - 0.06, WHITE, "SEWDT")
# two white brackets (diagonal braces from the wall to the cornice ends)
for ub in (hu0 + 0.10, hu1 - 0.10):
    bar(rd, (ub, VF + 0.01, H_EAVE - 0.75), (ub, HV0 + 0.10, H_EAVE - 0.18), 0.035, WHITE)
    bar(rd, (ub, VF + 0.01, H_EAVE - 0.80), (ub, VF + 0.01, H_EAVE - 0.18), 0.04, WHITE)
# house number on the pediment (SV 2011 / 2019: "99")
w_ped = Wall("HOOD", (hu0, PV), (hu1, PV), off=0.0)
sign(w_ped, "SIGN_1", "99", hc - 0.17 - hu0, hc + 0.17 - hu0, H_EAVE + 0.02, H_EAVE + 0.20, WHITE, w0=0.005)
print("HOOD eave", round(H_EAVE, 2), "apex", round(H_APEX, 2))

# ================================================================== ROOFS
# white K-style gutters on every eave edge (SV: gutter all round), hung on the white fascia


def gutter(u0, u1, v0, v1, z_edge):
    gbox(rd, u0, u1, v0, v1, z_edge - 0.15, z_edge - 0.02, WHITE, "SNEWTD")


GT = 0.13
gutter(R_SW - GT, R_NE + GT, R_SE - GT, R_SE, EAVE_Z)                                 # SE (front)
gutter(R_NE, R_NE + GT, R_SE, R_NW + GT, EAVE_Z)                                      # NE end
gutter(WR_NE, R_NE + GT, R_NW, R_NW + GT, EAVE_Z)                                     # NW main, NE of the wing
gutter(R_SW - GT, R_SW, R_SE, WR_NW + GT, EAVE_Z)                                     # SW (main hip + wing, coplanar)
gutter(R_SW - GT, WR_NE + GT, WR_NW, WR_NW + GT, WING_EAVE)                            # wing NW
gutter(WR_NE, WR_NE + GT, R_NW + GT, WR_NW, WING_EAVE)                                # wing NE (over the porch roof)

# rear porch / addition roof edge: white fascia board along its NW and NE edges (ASSUMED trim)
for (pa, pb) in (((RP_U0, RP_V1 + OFF), (RP_U1 + OFF, RP_V1 + OFF)), ((RP_U1 + OFF, RP_V0), (RP_U1 + OFF, RP_V1 + OFF))):
    za, zb = rp_z(*pa), rp_z(*pb)
    if abs(pa[1] - pb[1]) < 1e-6:                     # along u
        fxyz(rd, [(pa[0], pa[1] + 0.03, za - 0.22), (pb[0], pb[1] + 0.03, zb - 0.22),
                  (pb[0], pb[1] + 0.03, zb + 0.03), (pa[0], pa[1] + 0.03, za + 0.03)], (0, 1, 0), WHITE)
    else:
        fxyz(rd, [(pa[0] + 0.03, pa[1], za - 0.22), (pb[0] + 0.03, pb[1], zb - 0.22),
                  (pb[0] + 0.03, pb[1], zb + 0.03), (pa[0] + 0.03, pa[1], za + 0.03)], (1, 0, 0), WHITE)

# flat porch roof NW of the wing (massing slab 37.95..38.25): white fascia + two white posts to the slope (ASSUMED
# posts: the slab is ~4.4 m over the rear grade and the lidar cannot see under it)
gbox(rd, FP_U0 - 0.03, FP_U1 + 0.03, FP_V1, FP_V1 + 0.03, FP_TOP - FP_T - 0.02, FP_TOP + 0.03, WHITE, "SNEWTD")
for uu in (FP_U0 + 0.15, FP_U1 - 0.15):
    gp = gz(uu, FP_V1 - 0.15)
    gbox(rf, uu - 0.07, uu + 0.07, FP_V1 - 0.22, FP_V1 - 0.08, gp - 0.1, FP_TOP - FP_T, WHITE, "SNEWT")

# chimneys: concrete cap on each; a clay flue pot on the SW one (SV 2011 from the SW)
for nm, u0, u1, v0, v1, ztop, foot in CHIMNEYS:
    gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, ztop - 0.06, ztop + 0.02, CONC, "SNEWTD")
    if nm.endswith("SW"):
        uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
        gbox(rf, uc - 0.12, uc + 0.12, vc - 0.12, vc + 0.12, ztop + 0.02, ztop + 0.24, CONC, "SNEWT")

# roof vents (SV 2011 / 2019): a vent stack on the SE slope left of centre, two box vents near the ridge right of the
# centre chimney
uv_, vv_ = 5.80, 1.90
zr = main_roof_z(uv_, vv_)
gbox(rd, uv_ - 0.05, uv_ + 0.05, vv_ - 0.05, vv_ + 0.05, zr - 0.05, zr + 0.40, STEEL, "SNEWT")
for uv_ in (10.60, 12.50):
    vv_ = 2.05
    zr = main_roof_z(uv_, vv_ - 0.2)
    gbox(rd, uv_ - 0.18, uv_ + 0.18, vv_ - 0.2, vv_ + 0.15, zr - 0.05, zr + 0.18, STEEL, "SNEWT")

# ================================================================== ANNEX way/544174033 (plain; low confidence)
# a white metal coping round its flat roof only (NOTES: keep it plain; nothing about it is visible)
au0, au1, av0, av1, atop = ANNEX
an = MB()
for (a_u0, a_u1, a_v0, a_v1) in ((au0 - 0.04, au1 + 0.04, av0 - 0.04, av0 + 0.20), (au0 - 0.04, au1 + 0.04, av1 - 0.20, av1 + 0.04),
                                 (au0 - 0.04, au0 + 0.20, av0 + 0.20, av1 - 0.20), (au1 - 0.20, au1 + 0.04, av0 + 0.20, av1 - 0.20)):
    gbox(an, a_u0, a_u1, a_v0, a_v1, atop - 0.15, atop + 0.08, WHITE, "SNEWTD")

# plain white door at grade on the annex's downhill NW face (review defect 6: ASSUMED, so it reads as a shed / garage)
AD_U = (au0 + au1) / 2
ad_g = max(gz(AD_U + du, av1 + 0.05) for du in (-0.45, 0.0, 0.45))
ad_top = min(ad_g + 2.0, atop - 0.35)
gbox(rd, AD_U - 0.45, AD_U + 0.45, av1, av1 + 0.03, ad_g - 0.05, ad_top, WHITE, "NEWT")
print("ANNEX_DOOR grade", round(ad_g, 2), "top", round(ad_top, 2))

# ================================================================== SW CHIMNEY BREAST (review defect 7)
# SV 2011 heading 20: below about eave height the exterior SW chimney is wider than the stack and steps in with sloped
# brick shoulders. The stack (M_Chimney_SW, v 1.95..3.45) stays as measured; the breast adds 0.15 m each side in v,
# from its foot to a shoulder that rises from 39.95 (outer edge) to 40.20 (stack face), under the 40.27 soffit.
cb = MB()
_ch = [c for c in CHIMNEYS if c[0] == "M_Chimney_SW"][0]
CB_U0, CB_U1 = _ch[1], W_SW - OFF                 # chimney face .. brick skin face
_cho = bpy.data.objects["M_Chimney_SW"]
CB_Z0 = min((_cho.matrix_world @ v_.co).z for v_ in _cho.data.vertices)
CB_LO, CB_HI = 39.95, 40.20
for vo, vi in ((_ch[3] - 0.15, _ch[3]), (_ch[4] + 0.15, _ch[4])):
    sg_ = 1 if vo > vi else -1
    fxyz(cb, [(CB_U0, vo, CB_Z0), (CB_U1, vo, CB_Z0), (CB_U1, vo, CB_LO), (CB_U0, vo, CB_LO)], (0, sg_, 0), BRICK)
    fxyz(cb, [(CB_U0, vo, CB_Z0), (CB_U0, vi, CB_Z0), (CB_U0, vi, CB_HI), (CB_U0, vo, CB_LO)], (-1, 0, 0), BRICK)
    fxyz(cb, [(CB_U0, vo, CB_LO), (CB_U1, vo, CB_LO), (CB_U1, vi, CB_HI), (CB_U0, vi, CB_HI)],
         (0, sg_ * (CB_HI - CB_LO), 0.15), BRICK)
print("CHIMNEY_BREAST z0", round(CB_Z0, 2))

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (rf, "F_Roofs", "ROOFS", 1), (rd, "F_Roof_detail", DETAIL, 0),
                         (an, "F_Annex_coping", "FACADE_ANNEX", 1), (cb, "F_ChimneyBreast_SW", "FACADE_SW", 1)):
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

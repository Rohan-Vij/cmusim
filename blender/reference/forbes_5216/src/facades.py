# 5216 Forbes Avenue (CMU-owned house, 1930, red brick; OSM way/544174416): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_5216.blend \
#       --python blender/reference/forbes_5216/src/facades.py
# 1. re-execs massing.py (rebuilds FORBES_5216_MASSING; no verify / save); 2. rebuilds every other child collection of
#    FORBES_5216 (FACADE_E / N / S / W, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL); 3. box UVs; 4. lidar check; save.
# Every wall gets a skin OFF m proud of its massing face (red brick, or white siding on the upper storey of the E and W
# eave walls) with the openings recessed back to the glass (GW), so the massing stays the shadow / collider source and
# the lidar fit is unchanged. Sashes, sills, gutters, downspouts, meters and lamps are cm_collide = 0 detail.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   SV Nov 2024, pano Kvb2eamxpuOesZNKtoicgg (Forbes Ave, G (29.7, 2.1)), heading ~240: the wing gable head-on.
#     src/svfit.py fits the camera on the wing's eave corners + gable apex (rms 4 px; view "E30" in src/sv_views.json)
#     and maps the picture window, attic window, number plaque, the small window under the hood and the downpipe.
#   SV Nov 2024, pano z1ghJ7Hj0GbOMMCjrzXdTQ (Forbes Ave N, G (29.0, 12.6)), heading 225: the whole N (drive) side;
#     fitted on the wing's N eave fascia ends + the main NW corner (rms 3 px; view "N22"): three rows of windows on the
#     main N gable (basement / ground / second floor), the basement door + lamp, a basement window and a high ground-
#     floor window on the wing's N wall, the meters and the downpipe at the wing's NE corner.
#   SV Nov 2024, pano 8mIFbtbK5kZGCuzsFVlYpA (in front of 5220), heading 275: the entrance corner from the SE: shed hood,
#     white siding with one window above it, the post lantern at the top of the front steps, "5216" plaque.
#   Not seen (ASSUMED, marked below): the S gable's windows, the whole rear (W) wall's openings, the wing's S wall, the
#   entrance door itself (a conifer hides it; it sits in the corner against the wing, out of sight from Forbes).
# Frames: G = house grid (massing.py): +u ENE toward Forbes, +v NNW toward 5210. Heights h above 19.76 (Z = 19.76 + h).
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_5216", "FORBES_5216"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, H0 = MS["G"], MS["H0"]
wslope, eslope, ridge_u, main_top = MS["wslope"], MS["eslope"], MS["ridge_u"], MS["main_top"]
wing_top, pent_h, hood_h = MS["wing_top"], MS["pent_h"], MS["hood_h"]
MAIN_W, MAIN_E, MAIN_S, MAIN_N = MS["MAIN_W"], MS["MAIN_E"], MS["MAIN_S"], MS["MAIN_N"]
EAVE_W, EAVE_E, RAKE_S, RAKE_N = MS["EAVE_W"], MS["EAVE_E"], MS["RAKE_S"], MS["RAKE_N"]
WING_W, WING_E, WING_S, WING_N = MS["WING_W"], MS["WING_E"], MS["WING_S"], MS["WING_N"]
WING_EAVE_S, WING_EAVE_N, WING_RAKE_E, WING_RV = MS["WING_EAVE_S"], MS["WING_EAVE_N"], MS["WING_RAKE_E"], MS["WING_RV"]
PENT_U0, HOOD_U1, HOOD_V0, HOOD_T, ROOF_T = MS["PENT_U0"], MS["HOOD_U1"], MS["HOOD_V0"], MS["HOOD_T"], MS["ROOF_T"]
CHIMNEY, Z_BASE = MS["CHIMNEY"], MS["Z_BASE"]
DEM = MS["dem"]


def Zh(h):
    return H0 + h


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
# Floor levels (h): ground floor 0.95 (stoop grade h 0.52-0.74 under the hood -> one riser; N-side ground-floor sills
#   1.58-2.32 and the front window sill 1.56 sit 0.6-1.4 above it); second floor ~3.95 (the W pent line); basement
#   floor at the drive (N basement door sill h -1.62, drive grade -1.47 at the door).
FLOOR, FLOOR2, BSMT = 0.95, 3.95, -1.60

BRICK, SHINGLE, WHITE = "MAT_BrickRed", "MAT_RoofShingle", "MAT_TrimWhite"
SIDING, GLASS, CONC, STEEL = "MAT_SidingWhite", "MAT_Glass", "MAT_Concrete", "MAT_RailSteel"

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


mat(SIDING, (0.80, 0.80, 0.77), 0.8)                      # white lap siding, upper E / W storey (shared value)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # stoop, stone sills, chimney cap (shared value)
mat(STEEL, (0.16, 0.17, 0.18), 0.5, 0.6)                  # black lanterns, meters, lamp post (shared value)
assert all(n in bpy.data.materials for n in (BRICK, SHINGLE, WHITE))                     # massing.py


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


# ------------------------------------------------------------------ skin with holes between two arbitrary lines
def skin(W, s0, s1, bot_fn, top_fn, m=BRICK, breaks=(), w_out=None, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 between bot_fn(s) and top_fn(s) (piecewise linear; give their kinks in `breaks`),
    with the wall's rectangular holes (a, b, za, zb[, "stepped"]) that fall inside cut out and revealed back to w_in.
    A "stepped" hole (a door) gets no bottom reveal."""
    w_out = W.off if w_out is None else w_out
    bot_fn, top_fn = as_fn(bot_fn), as_fn(top_fn)
    Hs = []
    for h in (W.holes if holes is None else holes):
        a, b, za, zb = h[:4]
        if b <= s0 + 1e-4 or a >= s1 - 1e-4:
            continue
        a_, b_ = max(a, s0), min(b, s1)
        zlo = max(bot_fn(a_), bot_fn(b_))
        zhi = min(top_fn(a_), top_fn(b_))
        if za < zlo - 1e-4 or zb > zhi + 1e-4:
            continue                       # the hole belongs to another band of this wall
        Hs.append((a_, b_, za, zb, [a < s0 - 1e-6, b > s1 + 1e-6, len(h) > 4 and h[4] == "stepped", False]))
    xs = sorted({s0, s1} | {h[0] for h in Hs} | {h[1] for h in Hs} | {x for x in breaks if s0 < x < s1})
    mb = W.mb
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h[2], h[3]) for h in Hs if h[0] <= sm <= h[1])
        ba, bb = bot_fn(sa + 1e-6), bot_fn(sb - 1e-6)
        ta, tb = top_fn(sa + 1e-6), top_fn(sb - 1e-6)
        ta, tb = max(ta, ba), max(tb, bb)
        lo_a, lo_b = ba, bb
        for za, zb in cuts:
            if za - max(lo_a, lo_b) > -1e-4 and (za - lo_a > 1e-4 or za - lo_b > 1e-4):
                mb.face([(sa, w_out, lo_a), (sb, w_out, lo_b), (sb, w_out, za), (sa, w_out, za)], (0, 1, 0), m)
            lo_a, lo_b = max(lo_a, zb), max(lo_b, zb)
        if ta - lo_a > 1e-4 or tb - lo_b > 1e-4:
            mb.face([(sa, w_out, lo_a), (sb, w_out, lo_b), (sb, w_out, max(tb, lo_b)), (sa, w_out, max(ta, lo_a))],
                    (0, 1, 0), m)
    for (a, b, za, zb, clip) in Hs:
        if not clip[0]:
            mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        if not clip[1]:
            mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        mb.rect_z(a, b, w_in, w_out, zb, -1, m)


def window(W, sc, gw, za, zh, n=1, sill=CONC, meet=True, casing=False):
    """white 1-over-1 double-hung window (n sashes side by side, white mullions): glass recessed to GW, white frame +
    meeting rails, a sill (stone on brick, white on siding), optional flat white casing (siding walls)"""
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
        W.db.box(a - 0.06, b + 0.06, W.off, W.off + 0.05, za - 0.07, za, sill, "FTDLR")
    if casing:
        t = 0.09
        W.db.box(a - t, a, W.off, W.off + 0.025, za, zh + t, WHITE, "FTL")
        W.db.box(b, b + t, W.off, W.off + 0.025, za, zh + t, WHITE, "FTR")
        W.db.box(a - t, b + t, W.off, W.off + 0.025, zh, zh + t, WHITE, "FTLR")


def picture_window(W, sc, gw, za, zh, n=4, z_tr=None):
    """the wing's wide front window: n white casement lights side by side under a transom bar, a projecting white
    head (drip cap) and a stone sill (SV Nov 2024, E30 / N22)"""
    a, b = sc - gw / 2, sc + gw / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    fw, d0, d1 = 0.07, GW, GW + 0.045
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    cw = (gw - 2 * fw) / n
    for k in range(1, n):
        x = a + fw + cw * k
        W.db.box(x - 0.05, x + 0.05, d0, d1, za + fw, zh - fw, WHITE, "FLR")
    if z_tr:
        W.db.box(a + fw, b - fw, d0, d1, z_tr - 0.035, z_tr + 0.035, WHITE, "FTD")
    W.db.box(a - 0.10, b + 0.10, W.off, W.off + 0.09, zh, zh + 0.12, WHITE, "FTDLR")      # head / drip cap
    W.db.box(a - 0.08, b + 0.08, W.off, W.off + 0.07, za - 0.09, za, CONC, "FTDLR")      # stone sill


def door(W, sc, dw, z0, zh, leaf=WHITE, glass=True, casing=True):
    """door leaf set back to GW in a stepped hole; optional glazed upper part, white casing"""
    a, b = sc - dw / 2, sc + dw / 2
    W.holes.append((a, b, z0, zh, "stepped"))
    W.mb.rect_w(a, b, z0, zh, GW, 1, leaf)
    if glass:
        W.db.rect_w(a + 0.14, b - 0.14, zh - 1.05, zh - 0.18, GW + 0.006, 1, GLASS)
    W.db.box(b - 0.13, b - 0.07, GW, GW + 0.07, z0 + 0.95, z0 + 1.02, STEEL, "FTDLR")             # knob
    if casing:
        for a_, b_ in ((a - 0.08, a), (b, b + 0.08)):
            W.db.box(a_, b_, W.off, W.off + 0.025, z0, zh, WHITE, "FLR")
        W.db.box(a - 0.08, b + 0.08, W.off, W.off + 0.025, zh, zh + 0.10, WHITE, "FTLR")


def downspout(W, sc, z0, z1, m=WHITE):
    W.db.box(sc - 0.04, sc + 0.04, W.off + 0.02, W.off + 0.10, z0, z1, m, "FTLR")


def wall_lantern(W, sc, zc):
    """small black wall lantern on a bracket"""
    W.db.box(sc - 0.03, sc + 0.03, W.off, W.off + 0.12, zc + 0.12, zc + 0.16, STEEL, "FTDLR")
    W.db.box(sc - 0.08, sc + 0.08, W.off + 0.08, W.off + 0.24, zc - 0.14, zc + 0.14, STEEL, "FTDLR")


def sign(W, name, text, a, b, z0, z1, m=WHITE):
    sg = MB()
    sg.box(a, b, W.off, W.off + 0.02, z0, z1, m, "FTDLR")
    ob_ = bpy.data.objects.new(name, sg.mesh(name))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = W.M
    ob_["text"] = text
    ob_["cm_collide"] = 0


# soffit / underside lines (h) the skins run up to
def main_under(u, v):
    return main_top(u, v) - ROOF_T


def wing_under(u, v):
    return wing_top(u, v) - ROOF_T


# ================================================================== E: WING FRONT GABLE (Forbes Ave, outward +u)
def facade_e_wing():
    w = Wall("E_wing", (WING_E, WING_S), (WING_E, WING_N))      # s = v - WING_S
    S = lambda v: v - WING_S
    u_sk = WING_E + OFF
    # picture window (E30 fit: v 2.31..4.64, h 1.56..3.36): centred on the ridge within 0.1 m -> v 3.48, 2.30 wide;
    # four lights with a transom bar (NOTES imagery survey; the N22 view shows the four lights)
    picture_window(w, S(3.48), 2.30, Zh(1.56), Zh(3.36), n=4, z_tr=Zh(2.88))
    # small square attic window under the apex (E30: v 3.09..3.69, h 4.98..5.62), on the ridge line
    window(w, S(WING_RV), 0.58, Zh(5.00), Zh(5.60), meet=False)
    # "5216" plaque just N of the S corner (E30: v -0.15..0.29 -> kept on the wall, h 1.87..2.07)
    sign(w, "SIGN_1", "5216", S(0.10), S(0.44), Zh(1.87), Zh(2.07))
    # electric + gas meters low near the NE corner, downpipe at the corner (N22: v 6.24 / 5.86, h 0.27 / -0.21)
    w.db.box(S(6.10), S(6.38), OFF, OFF + 0.16, Zh(0.05), Zh(0.48), STEEL, "FTDLR")
    w.db.box(S(5.72), S(6.00), OFF, OFF + 0.22, Zh(-0.45), Zh(-0.10), STEEL, "FTDLR")
    w.db.box(S(5.84), S(5.88), OFF, OFF + 0.05, gz(u_sk + 0.2, 5.86) - 0.05, Zh(-0.45), STEEL, "FLR")
    z_dt = Zh(wing_top(WING_E, WING_EAVE_N) - 0.12)
    downspout(w, S(6.52), gz(u_sk + 0.2, 6.52) - 0.05, z_dt)
    w.db.box(S(6.48), S(WING_EAVE_N + 0.06), OFF + 0.02, OFF + 0.10, z_dt - 0.08, z_dt, WHITE, "FTDLR")   # elbow to the gutter
    tp = lambda s: Zh(wing_under(u_sk, WING_S + s))
    skin(w, -OFF, w.L + OFF, Z_BASE, tp, breaks=(S(WING_RV),))
    emit(w, "E")


# ================================================================== S: WING S WALL (outward -v), behind the conifer
def facade_s_wing():
    w = Wall("S_wing", (MAIN_E, WING_S), (WING_E, WING_S))      # s = u - MAIN_E
    S = lambda u: u - MAIN_E
    window(w, S(11.30), 0.86, Zh(1.75), Zh(3.25))                                        # ASSUMED (hidden)
    tp = lambda s: Zh(wing_under(MAIN_E + s, WING_S - OFF))
    skin(w, OFF, w.L + OFF, Z_BASE, tp)
    emit(w, "S")


# ================================================================== E: MAIN E WALL (behind the wing, outward +u)
ENT_DOOR = (-0.42, 0.76)        # entrance door centre v, width: in the corner against the wing (hidden from Forbes)
ENT_WIN = (-1.06, 0.38)         # the small window S of it (E30: v -1.45..-0.91, h 1.99..3.17; kept on the wall)


def facade_e_main():
    u_sk = MAIN_E + OFF
    eave = lambda v: Zh(main_under(u_sk, v))
    # S of the wing: brick under the entrance hood, white siding from the hood to the eave
    w = Wall("E_main_S", (MAIN_E, MAIN_S), (MAIN_E, WING_S))
    S = lambda v: v - MAIN_S
    door(w, S(ENT_DOOR[0]), ENT_DOOR[1], Zh(FLOOR), Zh(FLOOR + 2.05))                    # ASSUMED position
    window(w, S(ENT_WIN[0]), ENT_WIN[1], Zh(2.00), Zh(3.15), meet=False)
    window(w, S(-0.62), 0.66, Zh(4.80), Zh(5.85), sill=WHITE, casing=True)              # SV 275: one window above the hood
    hood_lo = lambda s: Zh(hood_h(u_sk, MAIN_S + s) - HOOD_T)
    hood_hi = lambda s: Zh(hood_h(u_sk, MAIN_S + s))
    skin(w, -OFF, w.L - OFF, Z_BASE, hood_lo)
    skin(w, -OFF, w.L - OFF, hood_hi, lambda s: eave(MAIN_S + s), m=SIDING)
    emit(w, "E")
    # over the wing roof: white siding between the wing roof and the main eave, one window N of the chimney (N45 view)
    w = Wall("E_main_over", (MAIN_E, WING_S), (MAIN_E, WING_N))
    S = lambda v: v - WING_S
    window(w, S(5.95), 0.66, Zh(5.05), Zh(5.90), sill=WHITE, casing=True)
    bot = lambda s: Zh(wing_top(u_sk, WING_S + s))
    skin(w, -OFF, w.L + OFF, bot, lambda s: eave(WING_S + s), m=SIDING, breaks=(S(WING_RV),))
    emit(w, "E")
    # the 0.18 m return N of the wing (v 6.64..6.82): brick up to the wing eave line, siding above
    w = Wall("E_main_N", (MAIN_E, WING_N), (MAIN_E, MAIN_N))
    zt = Zh(wing_top(u_sk, WING_N))
    skin(w, OFF, w.L + OFF, Z_BASE, zt)
    skin(w, OFF, w.L + OFF, zt, lambda s: eave(WING_N + s), m=SIDING)
    emit(w, "E")


# ================================================================== N: WING N WALL (drive side, outward +v)
def facade_n_wing():
    w = Wall("N_wing", (WING_E, WING_N), (MAIN_E, WING_N))      # s = WING_E - u
    S = lambda u: WING_E - u
    # N22 fit: basement door u 10.71..11.61 at the drive (sill h -1.62), lamp over it; basement window u 8.53..9.84
    # (h -0.67..0.54); one high ground-floor window u 10.0..10.89 (h 2.32..3.27)
    door(w, S(11.16), 0.88, Zh(BSMT), Zh(BSMT + 2.03))
    wall_lantern(w, S(10.55), Zh(0.62))
    window(w, S(9.20), 1.05, Zh(-0.62), Zh(0.50), n=2, meet=False)
    window(w, S(10.45), 0.86, Zh(2.32), Zh(3.27))
    tp = lambda s: Zh(wing_under(WING_E - s, WING_N + OFF))
    skin(w, -OFF, w.L - OFF, Z_BASE, tp)
    emit(w, "N")


# ================================================================== N: MAIN N GABLE (drive side, outward +v)
def facade_n_main():
    w = Wall("N_main", (MAIN_E, MAIN_N), (MAIN_W, MAIN_N))      # s = MAIN_E - u
    S = lambda u: MAIN_E - u
    # N22 fit, two columns of windows on three floors:
    #   ground floor  u 5.33..7.06 (h 1.58..2.77) -> a pair; u 2.44..3.24 (h 2.00..3.01)
    #   second floor  u 5.23..6.36 (h 5.05..5.90); u 2.88..3.68 (h 4.91..5.91), in the gable under the rakes
    #   basement      u 5.51..6.90 (h -0.42..0.38); u 2.41..3.49 (h -0.50..0.34), just over the falling drive
    window(w, S(6.18), 1.60, Zh(1.60), Zh(2.85), n=2)
    window(w, S(2.85), 0.80, Zh(2.00), Zh(3.00))
    window(w, S(5.80), 0.95, Zh(5.05), Zh(5.90))
    window(w, S(3.28), 0.80, Zh(4.95), Zh(5.90))
    window(w, S(6.20), 1.20, Zh(-0.40), Zh(0.36), n=2, meet=False)
    window(w, S(2.95), 1.00, Zh(-0.30), Zh(0.34), n=2, meet=False)
    ur = ridge_u(MAIN_N)
    tp = lambda s: Zh(main_under(MAIN_E - s, MAIN_N + OFF))
    skin(w, -OFF, w.L + OFF, Z_BASE, tp, breaks=(S(ur),))
    emit(w, "N")


# ================================================================== W: REAR (outward -u): openings ASSUMED
def facade_w():
    w = Wall("W", (MAIN_W, MAIN_N), (MAIN_W, MAIN_S))           # s = MAIN_N - v
    S = lambda v: MAIN_N - v
    u_sk = MAIN_W - OFF
    # NOTES imagery survey (3D obliques): siding upper storey with two small windows, the pent at the floor line, a
    # brick ground floor with a rear door (centre-S) and windows onto the round patio. Positions ASSUMED.
    window(w, S(0.75), 0.70, Zh(5.00), Zh(5.85), sill=WHITE, casing=True)
    window(w, S(4.70), 0.70, Zh(5.00), Zh(5.85), sill=WHITE, casing=True)
    g_d = max(gz(u_sk - 0.3, v_) for v_ in (0.6, 1.0, 1.4)) - H0
    d_sill = max(FLOOR, g_d + 0.05)
    door(w, S(1.00), 0.86, Zh(d_sill), Zh(d_sill + 2.03))
    window(w, S(3.10), 1.50, Zh(1.85), Zh(3.25), n=2)
    window(w, S(5.55), 0.86, Zh(1.85), Zh(3.25))
    pent_lo = Zh(pent_h(u_sk) - 0.15)
    skin(w, -OFF, w.L + OFF, Z_BASE, pent_lo)
    skin(w, -OFF, w.L + OFF, Zh(pent_h(u_sk)), lambda s: Zh(main_under(u_sk, MAIN_N - s)), m=SIDING)
    emit(w, "W")


# ================================================================== S: MAIN S GABLE (toward 5220, outward -v)
def facade_s_main():
    w = Wall("S_main", (MAIN_W, MAIN_S), (MAIN_E, MAIN_S))      # s = u - MAIN_W
    S = lambda u: u - MAIN_W
    # 5220 view + obliques: brick, windows on both floors, partly hidden by the trees. Positions ASSUMED (mirroring the
    # N gable's two columns); the grade here is h 0.8-1.2, so no basement windows.
    window(w, S(2.85), 0.86, Zh(1.80), Zh(3.10))
    window(w, S(6.10), 0.86, Zh(1.80), Zh(3.10))
    window(w, S(3.20), 0.80, Zh(4.95), Zh(5.90))
    window(w, S(5.80), 0.80, Zh(4.95), Zh(5.90))
    ur = ridge_u(MAIN_S)
    tp = lambda s: Zh(main_under(MAIN_W + s, MAIN_S - OFF))
    skin(w, -OFF, w.L + OFF, Z_BASE, tp, breaks=(S(ur),))
    emit(w, "S")


facade_e_wing()
facade_s_wing()
facade_e_main()
facade_n_wing()
facade_n_main()
facade_w()
facade_s_main()


# ================================================================== world-space builders (grid G, absolute Z)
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


rf, rd = MB(), MB()              # roofs (collide), roof / trim detail (no collide)
ent, entd = MB(), MB()           # stoop (collides), entry detail (no collide)


# ------------------------------------------------------------------ gutters (white K-style on every eave, SV)
def gbox_slope(mb, u0, u1, v0, v1, za, zb, dz, m, along):
    """grid box whose top runs from za (at the run's start) to zb (at its end), dz deep; along = "v" or "u" """
    def z(u, v, top):
        t = ((v - v0) / (v1 - v0)) if along == "v" else ((u - u0) / (u1 - u0))
        zt = za + (zb - za) * t
        return zt if top else zt - dz
    def P(u, v, top):
        return (u, v, z(u, v, top))
    fxyz(mb, [P(u0, v0, 0), P(u1, v0, 0), P(u1, v0, 1), P(u0, v0, 1)], (0, -1, 0), m)
    fxyz(mb, [P(u0, v1, 0), P(u1, v1, 0), P(u1, v1, 1), P(u0, v1, 1)], (0, 1, 0), m)
    fxyz(mb, [P(u1, v0, 0), P(u1, v1, 0), P(u1, v1, 1), P(u1, v0, 1)], (1, 0, 0), m)
    fxyz(mb, [P(u0, v0, 0), P(u0, v1, 0), P(u0, v1, 1), P(u0, v0, 1)], (-1, 0, 0), m)
    fxyz(mb, [P(u0, v0, 1), P(u1, v0, 1), P(u1, v1, 1), P(u0, v1, 1)], (0, 0, 1), m)
    fxyz(mb, [P(u0, v0, 0), P(u1, v0, 0), P(u1, v1, 0), P(u0, v1, 0)], (0, 0, -1), m)


def gutter_v(u_edge, out, v0, v1, h_fn):
    """one gutter prism along v hung on the eave edge at u_edge, `out` = +1 / -1 outward in u; its top follows the
    eave 0.02 under it at both ends (REVIEW defect 3: the old 2 m flat segments stepped 3-4 cm at every joint)"""
    ua, ub = (u_edge, u_edge + 0.13) if out > 0 else (u_edge - 0.13, u_edge)
    gbox_slope(rd, ua, ub, v0, v1, Zh(h_fn(v0)) - 0.02, Zh(h_fn(v1)) - 0.02, 0.15, WHITE, "v")


def gutter_u(v_edge, out, u0, u1, h_fn):
    va, vb = (v_edge, v_edge + 0.13) if out > 0 else (v_edge - 0.13, v_edge)
    gbox_slope(rd, u0, u1, va, vb, Zh(h_fn(u0)) - 0.02, Zh(h_fn(u1)) - 0.02, 0.15, WHITE, "u")


# main E eave: broken where the wing ridge and the chimney rise through it (v 2.85..4.07)
gutter_v(EAVE_E, 1, RAKE_S, 2.85, lambda v: eslope(EAVE_E, v))
gutter_v(EAVE_E, 1, 4.07, RAKE_N, lambda v: eslope(EAVE_E, v))
gutter_v(EAVE_W, -1, RAKE_S, RAKE_N, lambda v: wslope(EAVE_W, v))
# wing eaves, from the main E eave line (N) / the entrance hood's drip edge (S) to the front rake
gutter_u(WING_EAVE_N, 1, EAVE_E, WING_RAKE_E, lambda u: wing_top(u, WING_EAVE_N))
gutter_u(WING_EAVE_S, -1, HOOD_U1 + 0.05, WING_RAKE_E, lambda u: wing_top(u, WING_EAVE_S))
# W pent drip edge
gutter_v(PENT_U0, -1, MAIN_S, MAIN_N, lambda v: pent_h(PENT_U0))

# chimney: concrete cap (the stack's top is the lidar-fitted 7.52)
cu0, cu1, cv0, cv1, ctop = CHIMNEY
gbox(rf, cu0 - 0.04, cu1 + 0.04, cv0 - 0.04, cv1 + 0.04, Zh(ctop) - 0.06, Zh(ctop) + 0.03, CONC, "SNEWTD")

# ================================================================== ENTRY (stoop under the hood, post lantern)
# The hood covers u 8.06..9.75, v -1.55..0.05 in the corner S of the wing. The stoop landing fills it at the floor level
# (grade h 0.52-0.74 there) with one step down to the E; the front steps up from Forbes Ave arrive at its SE corner
# (SV Nov 2024), where a black post lantern stands (SV 240 / 275).
L_U0, L_U1, L_V0, L_V1 = MAIN_E + OFF, 9.45, HOOD_V0 + 0.15, WING_S - OFF
g_lo = min(gz(u, v) for u in (L_U0, L_U1 + 0.3) for v in (L_V0, L_V1)) - 0.25
gbox(ent, L_U0, L_U1, L_V0, L_V1, g_lo, Zh(FLOOR), CONC, "SEWT")
STEPS = []
z_t, u_t = Zh(FLOOR), L_U1
while True:                                       # risers of ~0.17 down to the grade E of the landing
    z_n = z_t - 0.17
    if z_n < gz(u_t + 0.15, (L_V0 + L_V1) / 2) + 0.05:
        break
    gbox(ent, u_t, u_t + 0.30, L_V0, L_V1, g_lo, z_n, CONC, "SNEWT")
    STEPS.append((round(u_t, 2), round(z_n - H0, 2)))
    u_t, z_t = u_t + 0.30, z_n
print("STEPS", STEPS)
# post lantern at the top of the front steps, ~2.1 m E of the wing gable near its S corner (REVIEW defect 1: bearings
# from SV panos E30 heading 245 and 8mIF heading 285 cross at G (15.4, 0.3) +- 0.5 m)
pu, pv = 15.4, 0.3
pg = gz(pu, pv)
gbox(entd, pu - 0.04, pu + 0.04, pv - 0.04, pv + 0.04, pg - 0.05, pg + 1.85, STEEL, "SNEWT")
gbox(entd, pu - 0.13, pu + 0.13, pv - 0.13, pv + 0.13, pg + 1.85, pg + 2.25, STEEL, "SNEWTD")
gbox(entd, pu - 0.16, pu + 0.16, pv - 0.16, pv + 0.16, pg + 2.25, pg + 2.31, STEEL, "SNEWTD")
print("ENTRY floor", round(Zh(FLOOR), 2), "landing grade", round(g_lo + 0.25, 2), "lantern grade", round(pg, 2))

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (entd, "F_Entry_detail", DETAIL, 0),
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

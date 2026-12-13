# 214 S Craig St (former KBox; OSM way/543159677): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_west_annex.blend \
#       --python blender/reference/craig_west_annex/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_WEST_ANNEX_MASSING, no verify / save), 2. rebuilds every other child collection
# of CRAIG_WEST_ANNEX (FACADE_E / S / W / N, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a skin (cedar shakes over a grey fieldstone foundation) proud of its massing face, with the openings
# recessed back to the glass, so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"). Positions were scaled off the views on
# lidar-measured edges (eaves 13.0, gable feet, wall corners, deck 7.5); +-0.15 m.
#   A  Street View Sep 2026, pano at 40.4459835,-79.9488494 (S Craig St, ~7 m N of the house axis), headings 258-265,
#      fov 35 / 80: the whole E front (gable bay, S part, KBOX sign, door, windows, deck, ivy, chimney, NE window).
#   B  Street View Sep 2026, pano at 40.4458427,-79.9488307 (Craig / Winthrop corner), heading 250: the SE corner, the
#      S part's stack window rising into a shed wall dormer, tan corner boards, the stone foundation, the deck stair.
#   C  Street View May 2008, pano at 40.4458334,-79.9489299, heading 300: the deck stair descending S along the front.
#   D  User photosphere Mar-Apr 2024 at 40.4458025,-79.9490992 (Winthrop St, SW), headings 355 / 40: the rear wing S
#      wall with its boarded window, the S face (attic window, stack window, stone base with a dark basement opening).
#   E  Street View Sep 2026, pano at 40.446074,-79.9488602 (N of the house), heading 225: the ivy on the NE corner,
#      the N face windows E of the tree.
#   ASSUMED (not seen): the W gable end of the rear wing and the W part of the N face (tree + Craig Hall gap).
# Frames: G = building grid (massing.py): u east (S Craig St front, +u), v north (-v = Winthrop St), TH = +5.3 deg.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the wall line given.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_west_annex", "CRAIG_WEST_ANNEX"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
MH, MW, FG, SG, RW, RWW, CHIM, CHIM_S, PORCH = (MS[k] for k in ("MH", "MW", "FG", "SG", "RW", "RWW", "CHIM", "CHIM_S", "PORCH"))
FASCIA, Z_BASE, DEM = MS["FASCIA"], MS["z_base"], MS["dem"]

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the wall line)
OFF_S, GW_S = 0.15, 0.10        # S face + front gable bay: glass in front of the gable caps (S -5.70, E 6.00)
FF = PORCH["z1"]                # 7.50 main floor = deck top = door sill (lidar deck 7.45-7.6)
Z_STONE = 7.25                  # top of the rusticated grey fieldstone foundation (D: ~1.25 m over the Winthrop walk)
Z_SOF = MH["ze"] - FASCIA       # 12.82 main soffit
Z_RSOF = RW["ze"] - FASCIA      # 10.52 rear wing soffit
U_E = MW["u1"]                  # 5.85 main E wall
U_BAY = 5.93                    # front gable bay wall line: skin at 6.03, just proud of the gable face (lidar rake 6.0-6.1)
V_S = MW["v0"]                  # -5.65 S wall (main and rear wing)

SHAKE, ROOF, WHITE, BRICK = "MAT_WoodShingleBrown", "MAT_RoofShingleDark", "MAT_TrimWhite", "MAT_BrickRed"
WOOD, GLASS, STONE, IVY = "MAT_WoodDeck", "MAT_Glass", "MAT_Fieldstone", "MAT_Ivy"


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


def z_fg(v):                    # front gable roof (outer surface) over v
    k = (FG["zr"] - FG["ze"]) / (FG["vr"] - FG["vs"])
    return FG["ze"] + (v - FG["vs"]) * k if v <= FG["vr"] else FG["ze"] + (FG["vn"] - v) * (FG["zr"] - FG["ze"]) / (FG["vn"] - FG["vr"])


def z_sg(u):                    # S gable roof over u
    if u <= SG["ur"]:
        return SG["ze"] + (u - SG["uw"]) * (SG["zr"] - SG["ze"]) / (SG["ur"] - SG["uw"])
    return SG["ze"] + (SG["ue"] - u) * (SG["zr"] - SG["ze"]) / (SG["ue"] - SG["ur"])


def z_rw(v):                    # rear wing roof over v
    if v <= RW["vr"]:
        return RW["ze"] + (v - RW["vs"]) * (RW["zr"] - RW["ze"]) / (RW["vr"] - RW["vs"])
    return RW["ze"] + (RW["vn"] - v) * (RW["zr"] - RW["ze"]) / (RW["vn"] - RW["vr"])


def z_hipE(u):                  # main E slope (massing ring 13.0 at u 6.24 -> deck 16.0 at u 2.82)
    return MH["ze"] + (MH["u1"] - u) * (MH["zd"] - MH["ze"]) / (MH["u1"] - MH["du1"])


def z_hipS(v):                  # main S slope
    return MH["ze"] + (v - MH["v0"]) * (MH["zd"] - MH["ze"]) / (MH["dv0"] - MH["v0"])


# S gable dormer (lidar: 14.1-14.6 at u 3.40-4.36, v -5.0..-5.5; B / D: tall stack window under it)
SD = dict(ua=3.30, ub=4.45, ur=3.875, ze=14.02, zr=14.60, fa=3.35, fb=4.40)
# front shed dormer (lidar +0.45 m at u 5.62-6.18, v -4.02..-2.74, top 13.97; B: white header over the stack window)
FD = dict(va=-4.05, vb=-2.75, z_head=13.70, u_f=6.17, z_f=13.80, u_b=5.00)
FD["k"] = (z_hipE(FD["u_b"]) + 0.01 - FD["z_f"]) / (FD["u_f"] - FD["u_b"])     # roof rise per m going back


def z_sd(u):
    if u <= SD["ur"]:
        return SD["ze"] + (u - SD["ua"]) * (SD["zr"] - SD["ze"]) / (SD["ur"] - SD["ua"])
    return SD["ze"] + (SD["ub"] - u) * (SD["zr"] - SD["ze"]) / (SD["ub"] - SD["ur"])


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
m_old = bpy.data.materials.get("MAT_RoofMembraneDark")          # dropped (8-material budget): deck top = ROOF
if m_old is not None and m_old.users == 0:
    bpy.data.materials.remove(m_old)


# ------------------------------------------------------------------ materials (8 in all, shared names)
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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(STONE, (0.47, 0.45, 0.42), 0.95)                      # grey rusticated fieldstone foundation (shared, boss_house)
mat(IVY, (0.15, 0.19, 0.07), 0.95)                        # ivy on the NE corner (shared, winthrop_aux)
assert all(n in bpy.data.materials for n in (SHAKE, ROOF, WHITE, BRICK, WOOD))     # massing.py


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
    """A facade plane along the line a=(u,v) -> b=(u,v); outward = right of a->b seen from above."""

    def __init__(s, name, a, b, off=OFF, gw=GW):
        s.name, s.a, s.b, s.off, s.gw = name, a, b, off, gw
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def uv(s, sc, w=0.0):
        a, b = s.a, s.b
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        tu, tv = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        return a[0] + tu * sc + tv * w, a[1] + tv * sc - tu * w

    def ground(s, sc, w=0.6):
        return gz(*s.uv(sc, w))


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


def sign(wall, n, s0, s1, z0, z1, text, m, d=0.04):
    sg = MB()
    o = wall.off
    sg.box(s0, s1, o, o + d, z0, z1, m, "FTDLR")
    ob = bpy.data.objects.new(f"SIGN_{n}", sg.mesh(f"SIGN_{n}"))
    coll("SIGN_DETAIL").objects.link(ob)
    ob.matrix_world = wall.M
    ob["text"] = text
    ob["cm_collide"] = 0


# ------------------------------------------------------------------ skin with holes under an arbitrary top line
def skin(W, s0, s1, z0, top_fn, m, breaks=(), w_out=None, w_in=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; kinks in `breaks`), with the wall's
    rectangular holes (a, b, za, zb[, "stepped"]) cut out and revealed back to w_in. A "stepped" hole (a door) gets
    no bottom reveal."""
    w_out = W.off if w_out is None else w_out
    w_in = W.gw if w_in is None else w_in
    if isinstance(top_fn, (int, float)):
        zt = float(top_fn)
        top_fn = lambda s: zt
    H = []
    for h in W.holes:
        a, b, za, zb = h[:4]
        if b <= s0 + 1e-4 or a >= s1 - 1e-4:
            continue
        ztop = min(top_fn(max(a, s0)), top_fn(min(b, s1)))
        if zb <= z0 + 1e-4 or za >= ztop - 1e-4:
            continue
        H.append((max(a, s0), min(b, s1), max(za, z0), min(zb, ztop),
                  [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or (len(h) > 4 and h[4] == "stepped"),
                   zb > ztop + 1e-6]))
    xs = sorted({s0, s1} | {h[0] for h in H} | {h[1] for h in H} | {x for x in breaks if s0 < x < s1})
    mb = W.mb
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h[2], h[3]) for h in H if h[0] <= sm <= h[1])
        z = z0
        for za, zb in cuts:
            if za - z > 1e-4:
                mb.rect_w(sa, sb, z, za, w_out, 1, m)
            z = max(z, zb)
        ta, tb = top_fn(sa), top_fn(sb)
        if max(ta, tb) - z > 1e-4:
            mb.face([(sa, w_out, z), (sb, w_out, z), (sb, w_out, max(tb, z)), (sa, w_out, max(ta, z))], (0, 1, 0), m)
    for (a, b, za, zb, clip) in H:
        if not clip[0]:
            mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        if not clip[1]:
            mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3]:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)


def walls(W, s0, s1, top_fn, breaks=(), z_stone=Z_STONE):
    """stone foundation to z_stone, cedar shakes above it, and a thin white-grey drip board on the joint"""
    skin(W, s0, s1, Z_BASE, z_stone, STONE)
    skin(W, s0, s1, z_stone, top_fn, SHAKE, breaks)
    W.db.box(s0, s1, W.off, W.off + 0.03, z_stone - 0.02, z_stone + 0.05, WOOD, "FTD")


# ------------------------------------------------------------------ openings
def sash(W, a, b, za, zh, lights, rail=False, d0=None):
    """white window frame with `lights` side-by-side lights and an optional meeting rail"""
    d0 = W.gw if d0 is None else d0
    d1 = d0 + 0.05
    fw = 0.06
    W.db.box(a, b, d0, d1, zh - fw, zh, WHITE, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, WHITE, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, WHITE, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, WHITE, "FL")
    for k in range(1, lights):
        x = a + (b - a) * k / lights
        W.db.box(x - 0.035, x + 0.035, d0, d1, za + fw, zh - fw, WHITE, "FLR")
    if rail:
        zm = (za + zh) / 2 + 0.03
        W.db.box(a + fw, b - fw, d0, d1 + 0.02, zm - 0.03, zm + 0.03, WHITE, "FTD")


def casing(W, a, b, za, zh, cw=0.09, sill=True):
    """flat white casing round an opening (every window and door is white-trimmed in A / B / D)"""
    o = W.off
    W.db.box(a - cw, b + cw, o, o + 0.025, zh, zh + cw, WHITE, "FTLR")
    W.db.box(a - cw, a, o, o + 0.025, za, zh, WHITE, "FL")
    W.db.box(b, b + cw, o, o + 0.025, za, zh, WHITE, "FR")
    if sill:
        W.mb.box(a - cw - 0.02, b + cw + 0.02, W.gw, o + 0.05, za - 0.06, za + 0.01, WHITE, "FTDLR")


def window(W, sc, width, za, zh, lights=1, rail=True, case=True):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, W.gw, 1, GLASS)
    sash(W, a, b, za, zh, lights, rail)
    if case:
        casing(W, a, b, za, zh)


def stack(W, sc, width, lo, hi, cw=0.10, lights=None):
    """the house's tall white-framed window stacks (A / B / D): a ground-floor window, a white-painted panel and a tall
    2nd-floor window in one continuous white surround"""
    a, b = sc - width / 2, sc + width / 2
    for (za, zh) in (lo, hi):
        W.holes.append((a, b, za, zh))
        W.mb.rect_w(a, b, za, zh, W.gw, 1, GLASS)
        sash(W, a, b, za, zh, lights or (1 if width < 0.8 else 2), rail=True)
    o = W.off
    W.db.box(a, b, o, o + 0.02, lo[1], hi[0], WHITE, "FTD")                       # white panel between
    W.db.box(a - cw, b + cw, o, o + 0.025, hi[1], hi[1] + cw, WHITE, "FTLR")       # head
    W.db.box(a - cw, a, o, o + 0.025, lo[0] - 0.06, hi[1], WHITE, "FL")            # jambs
    W.db.box(b, b + cw, o, o + 0.025, lo[0] - 0.06, hi[1], WHITE, "FR")
    W.mb.box(a - cw - 0.02, b + cw + 0.02, W.gw, o + 0.05, lo[0] - 0.06, lo[0] + 0.01, WHITE, "FTDLR")   # sill


def board(W, s0, s1, z0, z1, m=WOOD, d=0.03):
    """flat board on the skin (tan corner boards, B)"""
    W.db.box(s0, s1, W.off, W.off + d, z0, z1, m, "FTDLR")


def jag(pts, step=0.35, amp=0.14, seed=3):
    """irregular outline (ivy): subdivide the polygon edges and jitter the new points across the edge"""
    rnd = (seed * 7919) % 1000 / 1000.0
    out = []
    n = len(pts)
    for i in range(n):
        (s0, z0), (s1, z1) = pts[i], pts[(i + 1) % n]
        L = math.hypot(s1 - s0, z1 - z0)
        k = max(1, int(L / step))
        ns, nz = (z1 - z0) / L, -(s1 - s0) / L
        for j in range(k):
            t = j / k
            rnd = (rnd * 9301 + 0.49297) % 1.0
            d = 0.0 if j == 0 else amp * (2 * rnd - 1)
            out.append((s0 + (s1 - s0) * t + ns * d, z0 + (z1 - z0) * t + nz * d))
    return out


def ivy(W, pts, w=None, seed=3):
    w = W.off + 0.05 if w is None else w
    W.db.face([(s, w, z) for s, z in jag(pts, seed=seed)], (0, 1, 0), IVY)


# ================================================================== E FRONT (S Craig St, outward +u)
def facade_e():
    # --- S part (s = v + 5.65), v -5.65..-1.64, under the hip eave: the tall white stack window (ground-floor window,
    #     white panel, 2nd-floor window) rising into a shed wall dormer (A, B; lidar dormer v -4.02..-2.74)
    w = Wall("E_S", (U_E, V_S), (U_E, FG["vs"]))
    S = lambda v: v - V_S
    stack(w, S(-3.35), 1.00, (8.25, 10.00), (11.50, 13.50), lights=1)        # A: glass v -3.85..-2.85, single panes
    s_da, s_db = S(FD["va"]), S(FD["vb"])
    top_fn = lambda s: FD["z_head"] if s_da - 1e-6 <= s <= s_db + 1e-6 else Z_SOF
    walls(w, -OFF_S, w.L, top_fn, breaks=(s_da, s_db))
    w.db.box(s_da - 0.02, s_db + 0.02, w.off, w.off + 0.04, FD["z_head"] - 0.16, FD["z_head"] + 0.02, WHITE, "FTDLR")
    board(w, -OFF_S, -OFF_S + 0.14, Z_STONE + 0.05, Z_SOF)                    # B: tan corner board, SE corner
    board(w, w.L - 0.14, w.L, Z_STONE + 0.05, Z_SOF)                          # A: tan board at the gable bay
    emit(w, "E")
    # bay S return (outward -v), u 5.95 -> 6.03, up to the gable eave
    w = Wall("E_R", (U_E + OFF, FG["vs"]), (U_BAY + OFF_S, FG["vs"]), off=0.0)
    w.mb.rect_w(0, w.L, Z_BASE, Z_STONE, 0.0, 1, STONE)
    w.mb.rect_w(0, w.L, Z_STONE, FG["ze"], 0.0, 1, SHAKE)
    emit(w, "E")

    # --- front gable bay (s = v + 1.64), v -1.64..4.22, skin at u 6.03: KBOX sign, the door, a big ground window, a
    #     white-painted panel and the 2nd-floor double window; ivy over the N third (A, E)
    w = Wall("E_B", (U_BAY, FG["vs"]), (U_BAY, MW["v1"]), off=OFF_S, gw=GW_S)
    S = lambda v: v - FG["vs"]
    o = w.off
    # door: a narrow red leaf + a white glazed leaf in a white frame, sill on the deck (A: v -1.52..-0.09)
    da, db_, dt = S(-1.50), S(-0.12), 9.80
    w.holes.append((da, db_, FF, dt, "stepped"))
    xm = S(-1.12)
    g_ = w.gw
    w.mb.rect_w(da, xm, FF, dt, g_, 1, BRICK)
    w.mb.rect_w(xm, db_, FF, dt, g_, 1, WHITE)
    w.db.box(xm + 0.14, db_ - 0.14, g_, g_ + 0.01, FF + 0.95, dt - 0.30, GLASS, "F")
    w.db.box(xm - 0.03, xm + 0.03, g_, g_ + 0.03, FF, dt, WHITE, "FLR")
    w.db.box(db_ - 0.18, db_ - 0.12, g_, g_ + 0.07, FF + 0.95, FF + 1.05, WHITE, "FTDLR")      # handle
    casing(w, da, db_, FF, dt, cw=0.11, sill=False)
    window(w, S(1.19), 1.58, 8.10, 10.10, lights=1, rail=False)                 # A: v 0.40..1.98
    window(w, S(1.23), 1.66, 11.55, 13.45, lights=2, rail=True)                 # A: v 0.39..2.07, curtained
    w.db.box(S(0.40), S(2.06), o, o + 0.02, 10.25, 11.45, WHITE, "FTDLR")       # A: white-painted panel
    walls(w, 0.0, w.L + OFF, lambda s: max(Z_SOF, z_fg(s + FG["vs"]) - 0.20), breaks=(S(FG["vr"]),))
    board(w, 0.0, 0.14, Z_STONE + 0.05, FG["ze"] - 0.05)                         # A: tan corner board
    sign(w, 1, S(-1.58), S(0.30), 10.35, 11.25, "KBOX", ROOF, d=0.06)            # A: red letters on a dark box
    sign(w, 2, S(-0.02), S(0.26), 8.92, 9.14, "214", WHITE, d=0.015)            # A: house number by the door
    w.db.box(S(-0.02), S(0.26), o, o + 0.015, 9.16, 9.36, BRICK, "FTDLR")       # A: small red plate above it
    # ivy (A, E): N third of the bay, round the NE corner, the bottom of the ground window's N side
    ivy(w, [(S(2.05), FF - 1.4), (S(4.22) + 0.12, FF - 1.4), (S(4.22) + 0.12, 13.55), (S(3.70), 13.75),
            (S(3.10), 13.30), (S(2.55), 11.40), (S(2.10), 10.20), (S(1.85), 8.70)], seed=5)
    emit(w, "E")


# ================================================================== S (Winthrop St, outward -v; s = u + 4.25)
def facade_s():
    w = Wall("S_M", (MW["u0"], V_S), (U_E, V_S), off=OFF_S, gw=GW_S)
    S = lambda u: u - MW["u0"]
    window(w, S(-3.45), 0.62, 11.75, 12.65, lights=1)                           # D: small window W of the gable
    # D: small louvred vent near the S gable peak (was modelled as an attic window; review). Dark panel, white slats,
    # casing; kept under the rake board (skin top z_sg - 0.20 >= 15.10 over u -0.49..0.09)
    va_, vb_, vz0, vz1 = S(-0.40), S(0.00), 14.40, 14.85
    w.holes.append((va_, vb_, vz0, vz1))
    w.mb.rect_w(va_, vb_, vz0, vz1, w.gw, 1, ROOF)
    for k in range(4):
        zk = vz0 + (vz1 - vz0) * (k + 0.5) / 4
        w.db.box(va_, vb_, w.gw, w.gw + 0.05, zk - 0.025, zk + 0.025, WHITE, "FTD")
    casing(w, va_, vb_, vz0, vz1, cw=0.07)
    stack(w, S(0.70), 0.80, (8.30, 10.00), (11.50, 13.40), lights=1)             # D: stack, E of the ridge, single panes
    stack(w, S(3.875), 0.62, (8.30, 10.00), (11.50, 13.80))                      # B / D: stack under the S dormer
    # dark basement opening in the stone base (D), at the Winthrop walk
    ba, bb = S(0.35), S(1.00)
    g_b = w.ground(S(0.68), 0.8)
    w.holes.append((ba, bb, g_b, 7.05, "stepped"))
    w.mb.rect_w(ba, bb, g_b - 0.1, 7.05, w.gw, 1, ROOF)

    def top_fn(s):
        u = s + MW["u0"]
        if SG["uw"] <= u <= SG["ue"]:
            return max(Z_SOF, z_sg(u) - 0.20)
        if SD["fa"] <= u <= SD["fb"]:
            return z_sd(u) - 0.10
        return Z_SOF
    br = [S(SG["uw"]), S(SG["ur"]), S(SG["ue"]), S(SD["fa"]), S(SD["ur"]), S(SD["fb"])]
    # stone runs under the basement opening's sides only (the hole cuts it)
    skin(w, 0.0, w.L + OFF, Z_BASE, Z_STONE, STONE)
    skin(w, 0.0, w.L + OFF, Z_STONE, top_fn, SHAKE, br)
    w.db.box(0.0, w.L + OFF, w.off, w.off + 0.03, Z_STONE - 0.02, Z_STONE + 0.05, WOOD, "FTD")
    w.mb.rect_w(-OFF, 0.0, Z_RSOF - 0.02, Z_SOF, w.off, 1, SHAKE)              # SW corner above the rear wing
    board(w, w.L + OFF - 0.14, w.L + OFF, Z_STONE + 0.05, Z_SOF)                # B: tan corner board, SE corner
    emit(w, "S")

    # rear wing S wall (s = u + 8.15): shakes nearly to the ground over a low base, a boarded window (D)
    w = Wall("S_R", (RWW["u0"], V_S), (MW["u0"], V_S), off=OFF_S, gw=GW_S)
    S = lambda u: u - RWW["u0"]
    a, b, za, zh = S(-6.05), S(-5.15), 8.45, 10.15                              # D: u -6.04..-5.18
    w.holes.append((a, b, za, zh))
    w.mb.rect_w(a, b, za, zh, w.gw, 1, WOOD)                                    # plywood board-up
    w.db.box(a, b, w.off, w.off + 0.05, za - 0.12, za, WHITE, "FTDLR")          # D: white sill under it
    z_st = max(w.ground(0.3), w.ground(w.L - 0.3)) + 0.40
    walls(w, -0.28, w.L, Z_RSOF, z_stone=z_st)
    emit(w, "S")


# ================================================================== W (side yard, outward -u)
def facade_w():
    # rear wing W gable end (s = 3.75 - v), skin at u -8.38 (the gable cap / lidar rake is at -8.35): ASSUMED openings
    w = Wall("W_R", (RWW["u0"] - 0.18, RWW["v1"]), (RWW["u0"] - 0.18, V_S))     # skin -8.43, glass -8.36 (review)
    S = lambda v: RWW["v1"] - v
    window(w, S(-0.95), 0.80, 8.20, 9.70, lights=1)                              # ASSUMED (tree hides it)
    window(w, S(-0.95), 0.60, 11.10, 11.95, lights=1)                            # ASSUMED attic window
    z_st = max(w.ground(0.3), w.ground(w.L - 0.3)) + 0.40
    walls(w, -OFF, w.L + OFF_S, lambda s: max(Z_RSOF, z_rw(RWW["v1"] - s) - 0.20),
          breaks=(S(RW["vr"]),), z_stone=z_st)
    emit(w, "W")
    # main W wall above the rear wing roof (s = 4.22 - v): NW strip down to the ground N of the rear wing
    w = Wall("W_M", (MW["u0"], MW["v1"]), (MW["u0"], V_S))
    S = lambda v: MW["v1"] - v
    s_n = S(RWW["v1"])
    walls(w, -OFF, s_n, Z_SOF)
    o = w.off
    n = 24
    for k in range(n):                                                           # strips above the rear roof line
        va = RWW["v1"] - (RWW["v1"] - V_S) * k / n
        vb = RWW["v1"] - (RWW["v1"] - V_S) * (k + 1) / n
        za, zb = z_rw(va) - 0.05, z_rw(vb) - 0.05
        if min(za, zb) < Z_SOF:
            w.mb.face([(S(va), o, min(za, Z_SOF)), (S(vb), o, min(zb, Z_SOF)), (S(vb), o, Z_SOF), (S(va), o, Z_SOF)],
                      (0, 1, 0), SHAKE)
    emit(w, "W")


# ================================================================== N (gap to Craig Hall, outward +v; s = 6.03 - u)
def facade_n():
    w = Wall("N_M", (U_BAY + OFF_S, MW["v1"]), (MW["u0"], MW["v1"]))
    S = lambda u: U_BAY + OFF_S - u
    window(w, S(1.95), 0.70, 11.60, 12.60, lights=1)                            # E: 2nd floor, W of the chimney
    window(w, S(1.90), 0.80, 8.20, 9.50, lights=1, rail=False)                  # E: ground floor, white hood
    w.db.box(S(2.40), S(1.40), w.off, w.off + 0.22, 9.62, 9.72, WHITE, "FTDLR")
    window(w, S(-1.70), 0.70, 11.60, 12.60, lights=1)                           # ASSUMED (tree)
    window(w, S(-1.70), 0.80, 8.20, 9.70, lights=1)                             # ASSUMED (tree)
    walls(w, 0.0, w.L + OFF, Z_SOF)
    ivy(w, [(-0.12, 6.0), (S(3.30), 6.0), (S(3.40), 9.0), (S(3.70), 11.5), (S(3.55), 12.70), (-0.12, 12.70)], seed=9)
    emit(w, "N")
    # rear wing N wall (s = -4.25 - u), and the 0.47 m return of the main W wall N of it is in W_M
    w = Wall("N_R", (MW["u0"], RWW["v1"]), (RWW["u0"], RWW["v1"]))
    S = lambda u: MW["u0"] - u
    window(w, S(-6.15), 0.80, 8.20, 9.70, lights=1)                             # ASSUMED (tree)
    z_st = max(w.ground(0.3), w.ground(w.L - 0.3)) + 0.40
    walls(w, 0.0, w.L + 0.18 + OFF, Z_RSOF, z_stone=z_st)
    emit(w, "N")


facade_e()
facade_s()
facade_w()
facade_n()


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


def gprism(mb, top_pts, t, a0, a1, axis, m):
    """slab of vertical thickness t under the polyline top_pts [(s, z), ...] (s = v for axis 'u', u for axis 'v'),
    extruded along `axis` from a0 to a1"""
    P = (lambda a, s, z: (a, s, z)) if axis == "u" else (lambda a, s, z: (s, a, z))
    ax = (1, 0, 0) if axis == "u" else (0, 1, 0)
    for k in range(len(top_pts) - 1):
        (s0, z0), (s1, z1) = top_pts[k], top_pts[k + 1]
        ns, nzz = -(z1 - z0), s1 - s0
        if nzz < 0:
            ns, nzz = -ns, -nzz
        n3 = (0, ns, nzz) if axis == "u" else (ns, 0, nzz)
        fxyz(mb, [P(a0, s0, z0), P(a0, s1, z1), P(a1, s1, z1), P(a1, s0, z0)], n3, m)
        n3b = (0, -ns, -nzz) if axis == "u" else (-ns, 0, -nzz)
        fxyz(mb, [P(a0, s0, z0 - t), P(a0, s1, z1 - t), P(a1, s1, z1 - t), P(a1, s0, z0 - t)], n3b, m)
    for s, z, sg in ((top_pts[0][0], top_pts[0][1], -1), (top_pts[-1][0], top_pts[-1][1], 1)):
        n3 = (0, sg, 0) if axis == "u" else (sg, 0, 0)
        fxyz(mb, [P(a0, s, z - t), P(a1, s, z - t), P(a1, s, z), P(a0, s, z)], n3, m)
    for k in range(len(top_pts) - 1):
        (s0, z0), (s1, z1) = top_pts[k], top_pts[k + 1]
        q = [(s0, z0), (s1, z1), (s1, z1 - t), (s0, z0 - t)]
        fxyz(mb, [P(a0, s, z) for s, z in q], tuple(-c for c in ax), m)
        fxyz(mb, [P(a1, s, z) for s, z in q], ax, m)


def bar(mb, p0, p1, r, m):
    """square bar of half-width r between two grid points (u, v, z)"""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized() * r
    e2 = d.cross(e1).normalized() * r
    Cn = [e1 + e2, e1 - e2, -e1 - e2, -e1 + e2]
    for k in range(4):
        c0, c1 = Cn[k], Cn[(k + 1) % 4]
        fxyz(mb, [tuple(a + c0), tuple(b + c0), tuple(b + c1), tuple(a + c1)], tuple((c0 + c1)), m)
    fxyz(mb, [tuple(b + c) for c in Cn], tuple(d), m)
    fxyz(mb, [tuple(a + c) for c in Cn], tuple(-d), m)


ent, ent_d, rf, rd = MB(), MB(), MB(), MB()     # entry (collides), entry detail, roofs (collide), roof detail

# ================================================================== ENTRY: front deck stair, railing, menu board
# A / B / C: the raised wooden deck (massing, top 7.50) spans the front; its stair runs S along the S part's wall from
# the deck's S edge down to the S Craig St walk near the Winthrop corner; a weathered wood railing (posts, top + bottom
# rails, close square balusters) on the deck's E and N edges and the stair's E side.
SU0, SU1 = U_E + OFF + 0.02, 7.30               # stair between the S part skin (5.95) and u 7.30 (C: ~1.3 m wide)
SV_TOP = PORCH["v0"]                            # -3.10 deck S edge
g_st = gz(6.7, -5.2)
n_r = max(2, round((FF - g_st) / 0.18))
rise = (FF - g_st) / n_r
RUN = 0.27
for k in range(1, n_r):
    gbox(ent, SU0, SU1, SV_TOP - RUN * k, SV_TOP - RUN * (k - 1), g_st - 0.30, FF - rise * k, WOOD, "SNEWT")
v_low = SV_TOP - RUN * (n_r - 1)
print("STAIR top", FF, "walk", round(g_st, 2), "risers", n_r, round(rise, 3), "foot v", round(v_low, 2))

UR = PORCH["u1"] - 0.06                          # railing line on the deck's E edge
VN = PORCH["v1"] - 0.06
RT = 0.95                                        # top rail above the deck (A: ~0.95-1.0)


def rail_run(p0, p1, z0, z1, posts=True):
    """railing from p0 to p1 (u, v) with deck level z0 at p0 and z1 at p1 (a stair rail slopes)"""
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    lerp = lambda t: (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, z0 + (z1 - z0) * t)
    a, b = lerp(0), lerp(1)
    bar(ent_d, (a[0], a[1], a[2] + RT), (b[0], b[1], b[2] + RT), 0.04, WOOD)            # cap rail
    bar(ent_d, (a[0], a[1], a[2] + 0.10), (b[0], b[1], b[2] + 0.10), 0.025, WOOD)       # bottom rail
    if posts:
        npst = max(1, round(L / 1.5))
        for k in range(npst + 1):
            p = lerp(k / npst)
            bar(ent_d, (p[0], p[1], p[2] - 0.02), (p[0], p[1], p[2] + RT + 0.10), 0.045, WOOD)
    nb_ = max(1, int(L / 0.13))
    for k in range(1, nb_):
        p = lerp(k / nb_)
        bar(ent_d, (p[0], p[1], p[2] + 0.12), (p[0], p[1], p[2] + RT - 0.04), 0.018, WOOD)


rail_run((UR, PORCH["v0"] + 0.06), (UR, VN), FF, FF)                                   # E edge
rail_run((UR, VN), (U_BAY + OFF_S + 0.05, VN), FF, FF)                                    # N edge to the bay
rail_run((SU1, PORCH["v0"] + 0.06), (UR, PORCH["v0"] + 0.06), FF, FF)                  # S edge E of the stair
rail_run((SU1 - 0.04, SV_TOP), (SU1 - 0.04, v_low + 0.10), FF, FF - rise * (n_r - 1))  # stair rail
# menu board + flyers on the E rail (A: white board, v -0.45..1.30) and the white cabinet under it (A)
gbox(ent_d, UR + 0.05, UR + 0.08, -0.45, 1.30, FF + 0.35, FF + 1.25, WHITE, "SNEWTD")
g_c = gz(7.8, 0.6)
gbox(ent, PORCH["u1"], PORCH["u1"] + 0.30, 0.25, 1.00, g_c - 0.10, FF - 0.05, WHITE, "SNEWT")

# ================================================================== ROOFS
# chimney (red brick, A / E): a corbelled cap course
u0, u1, v0, v1, z1 = CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], CHIM["z1"]
gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, z1 - 0.30, z1 - 0.20, BRICK, "SNEWTD")
gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, z1 - 0.06, z1, BRICK, "SNEWTD")
# S chimney just W of the S gable peak (review; Apr 2024 Winthrop photosphere, lidar 16.04-16.49): same cap courses
u0, u1, v0, v1, z1 = CHIM_S["u0"], CHIM_S["u1"], CHIM_S["v0"], CHIM_S["v1"], CHIM_S["z1"]
gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, z1 - 0.30, z1 - 0.20, BRICK, "SNEWTD")
gbox(rf, u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, z1 - 0.06, z1, BRICK, "SNEWTD")

# front gable: white rake boards over the bay skin's top edge + a shingle overhang (A)
FGp = [(FG["vs"], FG["ze"] + 0.02), (FG["vr"], FG["zr"] + 0.02), (FG["vn"], FG["ze"] + 0.02)]
gprism(rd, FGp, 0.24, FG["ub"] + 0.04, FG["ub"] + 0.14, "u", WHITE)
kf = (FG["zr"] - FG["ze"]) / (FG["vr"] - FG["vs"])
gprism(rf, [(FG["vs"] - 0.06, FG["ze"] + 0.04 - 0.06 * kf), (FG["vr"], FG["zr"] + 0.05),
            (FG["vn"] + 0.06, FG["ze"] + 0.04 - 0.06 * kf)], 0.07, FG["ub"] - 0.02, FG["ub"] + 0.19, "u", ROOF)
# S gable (D)
SGp = [(SG["uw"], SG["ze"] + 0.02), (SG["ur"], SG["zr"] + 0.02), (SG["ue"], SG["ze"] + 0.02)]
gprism(rd, SGp, 0.24, SG["va"] - 0.14, SG["va"] - 0.04, "v", WHITE)
ks = (SG["zr"] - SG["ze"]) / (SG["ur"] - SG["uw"])
gprism(rf, [(SG["uw"] - 0.06, SG["ze"] + 0.04 - 0.06 * ks), (SG["ur"], SG["zr"] + 0.05),
            (SG["ue"] + 0.06, SG["ze"] + 0.04 - 0.06 * ks)], 0.07, SG["va"] - 0.19, SG["va"] + 0.02, "v", ROOF)
# rear wing W gable end (ASSUMED trim, as on the other gables)
RWp = [(RW["vs"], RW["ze"] + 0.02), (RW["vr"], RW["zr"] + 0.02), (RW["vn"], RW["ze"] + 0.02)]
gprism(rd, RWp, 0.24, RW["u0"] - 0.09, RW["u0"], "u", WHITE)
kr = (RW["zr"] - RW["ze"]) / (RW["vr"] - RW["vs"])
gprism(rf, [(RW["vs"] - 0.06, RW["ze"] + 0.04 - 0.06 * kr), (RW["vr"], RW["zr"] + 0.05),
            (RW["vn"] + 0.06, RW["ze"] + 0.04 - 0.06 * kr)], 0.07, RW["u0"] - 0.14, RW["u0"] + 0.02, "u", ROOF)

# front shed dormer over the S stack window (B; lidar +0.45 m over the hip at u 5.62-6.18, v -4.02..-2.74, top 13.97):
# shingle roof from the front fascia (u 6.17, z 13.80) back up into the E slope, shake cheeks, white fascia
zfd = lambda u: FD["z_f"] + (FD["u_f"] - u) * FD["k"]
gprism(rf, [(FD["u_b"], zfd(FD["u_b"])), (FD["u_f"], FD["z_f"])], 0.12, FD["va"] - 0.08, FD["vb"] + 0.08, "v", ROOF)
U_FS = U_E + OFF                                                     # dormer face = the S part skin (5.95)
zt = FD["z_head"]
u_m = (zfd(0) - 0.12 - z_hipE(0)) / ((zfd(0) - zfd(1)) - (z_hipE(0) - z_hipE(1)))   # roof underside meets the hip
for v_c, sg_ in ((FD["va"], -1), (FD["vb"], 1)):
    fxyz(rf, [(U_FS, v_c, z_hipE(U_FS) - 0.05), (U_FS, v_c, zfd(U_FS) - 0.12), (u_m, v_c, zfd(u_m) - 0.12)],
         (0, sg_, 0), SHAKE)
gbox(rd, FD["u_f"], FD["u_f"] + 0.03, FD["va"] - 0.08, FD["vb"] + 0.08, FD["z_f"] - 0.18, FD["z_f"] + 0.01, WHITE,
     "SNEWD")
# S gable dormer over the SE stack window (lidar 14.1-14.6; D: red-brown patch / white trim, see NOTES)
V_SS = V_S - OFF_S                                                   # dormer face = the S skin (-5.80)
SDp = [(SD["ua"], SD["ze"]), (SD["ur"], SD["zr"]), (SD["ub"], SD["ze"])]
v_back = (SD["zr"] - MH["ze"]) / ((MH["zd"] - MH["ze"]) / (MH["dv0"] - MH["v0"])) + MH["v0"]   # ridge meets the hip
gprism(rf, SDp, 0.12, V_SS - 0.12, v_back + 0.05, "v", ROOF)
gprism(rd, [(SD["ua"], SD["ze"] + 0.02), (SD["ur"], SD["zr"] + 0.02), (SD["ub"], SD["ze"] + 0.02)], 0.20,
       V_SS - 0.10, V_SS - 0.02, "v", WHITE)
v_eave = (SD["ze"] - 0.12 - MH["ze"]) / ((MH["zd"] - MH["ze"]) / (MH["dv0"] - MH["v0"])) + MH["v0"]
for u_c, sg_ in ((SD["fa"], -1), (SD["fb"], 1)):
    fxyz(rf, [(u_c, V_SS, z_hipS(V_SS) - 0.05), (u_c, V_SS, SD["ze"] - 0.12 + 0.05 * 0), (u_c, v_eave, SD["ze"] - 0.12)],
         (sg_, 0, 0), SHAKE)

for mb, name, cn, cm in ((ent, "F_Entry", "ENTRY", 1), (ent_d, "F_Entry_detail", DETAIL, 0),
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
        if not o.name.startswith("SIGN_"):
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

# 1004 Devonshire Road (CMU; OSM way/544174669): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devonshire_1004.blend \
#       --python blender/reference/devonshire_1004/src/facades.py
# 1. re-execs massing.py (rebuilds DEVONSHIRE_1004_MASSING; no verify / save), 2. rebuilds every other child collection
# of DEVONSHIRE_1004 (FACADE_E / N / S / W, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a skin (white-painted brick or white lap siding) proud of its massing face, with the openings recessed
# back to the glass, so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"). Each view was solved as a pinhole camera
# (heading, pitch, focal, eye height, pano xy within ~1 m) on lidar-measured massing corners (eaves, apexes, wall edges;
# residuals 2-12 px), and every feature below is a pixel ray cast onto its wall plane (+-0.1 m):
#   A  Street View Sep 2023, pano 40.4471391,-79.9438335 (local 141.38, 237.53), straight in front: the whole E front;
#      zooms heading 268 (entry, garage projection, N wing E wall) and 252 (S block gable, entry, garage).
#   B  Street View Sep 2023, pano 40.447044,-79.9438304 (local 141.64, 226.97), heading 288 (and a 15 deg zoom): the SE
#      oblique; the "1004" oval plaque (legible), the trellis + downspout on the entry's S side wall.
#   C  Street View Sep 2023, pano 40.4472394,-79.9438363 (local 141.14, 248.67), heading 232: the NE corner, the
#      stoop + railing, the garage door, the N face windows, the S block's N wall above the shed roof.
#   D  Street View Sep 2026, pano 40.4472982,-79.9440837 (local 120.15, 255.2), heading 180: the N gable (white lap
#      siding, shuttered attic window, louvred apex vent), the E window of the N face; the rest is behind arborvitae.
#   E  Street View Sep 2023, pano 40.4469499,-79.9438281 (local 141.83, 216.52), heading 300: the S (eave) side,
#      painted brick, two shuttered 2nd-floor windows and a trellis; the ground floor is behind shrubs.
#   Not seen at street level (ASSUMED, marked below): the W side (chimney side), the S ground floor, the N face W of
#   the attic window centre at ground level.
# Frames: G = building grid (massing.py): u east (toward the street; the front faces +u), v north, TH = +0.9 deg.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devonshire_1004", "DEVONSHIRE_1004"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
SB, SBW, NWR, NWW, EN, ENW, GA = MS["SB"], MS["SBW"], MS["NW_"], MS["NWW"], MS["EN"], MS["ENW"], MS["GA"]
GAW_U1, CHIM, FASCIA, shed_z = MS["GAW_U1"], MS["CHIM"], MS["FASCIA"], MS["shed_z"]
Z_BASE = MS["z_base"]
DEM = MS["dem"]

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
OFF_N = 0.18                    # N face: flush with the N wing's gable triangle (rake v 237.70, wall 237.52)
FF = 8.90                       # main floor = door sill / stoop top (A: stoop 8.96, rail top 9.82; C)
Z_SIDE_E = 8.62                 # garage E face: painted masonry base up to 8.62, lap siding above (A: 8.60 / 8.66)
Z_SIDE_N = 8.25                 # N face: siding down to 8.25 (D: siding foot 8.18 over the bank at ~8.0)
LAP = 0.21                      # lap siding exposure (A zoom: ~18 px at 87 px/m)
Z_SB_SOF = SB["zs"] - FASCIA    # 13.99: S block soffit (eave sides) / fascia foot (gable ends)
Z_NW_SOF = NWR["ze"] - FASCIA   # 13.95
Z_EN_SOF = EN["ze"] - FASCIA    # 11.17

PAINT, SIDING, SHINGLE = "MAT_PaintedMasonry", "MAT_SidingWhite", "MAT_RoofShingle"
WHITE, GLASS, DARK, DOOR = "MAT_TrimWhite", "MAT_Glass", "MAT_MullionDark", "MAT_DoorSeafoam"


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


def z_sb(v):                    # S block roof (outer surface) over v
    if v <= SB["vr"]:
        return SB["zs"] + (v - SB["v0"]) * (SB["zr"] - SB["zs"]) / (SB["vr"] - SB["v0"])
    return SB["zn"] + (SB["v1"] - v) * (SB["zr"] - SB["zn"]) / (SB["v1"] - SB["vr"])


def z_en(v):                    # entry gable roof over v
    if v <= EN["vr"]:
        return EN["ze"] + (v - EN["v0"]) * (EN["zr"] - EN["ze"]) / (EN["vr"] - EN["v0"])
    return EN["ze"] + (EN["v1"] - v) * (EN["zr"] - EN["ze"]) / (EN["v1"] - EN["vr"])


def z_nw(u):                    # N wing roof over u
    if u <= NWR["ur"]:
        return NWR["ze"] + (u - NWR["u0"]) * (NWR["zr"] - NWR["ze"]) / (NWR["ur"] - NWR["u0"])
    return NWR["ze"] + (NWR["u1"] - u) * (NWR["zr"] - NWR["ze"]) / (NWR["u1"] - NWR["ur"])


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


# ------------------------------------------------------------------ materials (shared names / values; 7 in all)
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


mat(WHITE, (0.86, 0.85, 0.81), 0.8)                       # window sashes, casings, fascias, gutters, garage door
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark residential windows (shared value)
mat(DARK, (0.15, 0.16, 0.17), 0.5)                        # black shutters, awning, quoins, railing, mailbox, plaque
mat(DOOR, (0.55, 0.70, 0.64), 0.45)                       # the pale sea-green front door (A, B)
assert all(n in bpy.data.materials for n in (PAINT, SIDING, SHINGLE))       # massing.py


# ------------------------------------------------------------------ mesh builder (wall-local coords)
def V(s, w, z):
    return Vector((s, -w, z))


class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats, s.sm = [], [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face_xyz(s, P, N, m, smooth=False):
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
        s.sm.append(smooth)

    def face(s, pts, nrm, m, smooth=False):
        s.face_xyz([V(*p) for p in pts], V(*nrm), m, smooth)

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
        for p, mi, sm in zip(me.polygons, s.m, s.sm):
            p.material_index = mi
            p.use_smooth = sm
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


# ------------------------------------------------------------------ skin with holes under an arbitrary top line
def skin(W, s0, s1, z0, top_fn, m, breaks=(), w_out=None, w_in=GW, holes=None):
    """Skin face at w_out over s0..s1 from z0 up to top_fn(s) (piecewise linear; give its kinks in `breaks`), with the
    wall's rectangular holes (a, b, za, zb[, "stepped"]) cut out and revealed back to w_in. A "stepped" hole (a door)
    gets no bottom reveal. Holes outside z0..top are ignored for this skin piece."""
    w_out = W.off if w_out is None else w_out
    if isinstance(top_fn, (int, float)):
        zt = float(top_fn)
        top_fn = lambda s: zt
    H = []
    for h in (W.holes if holes is None else holes):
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
            P = [(sa, w_out, z), (sb, w_out, z), (sb, w_out, max(tb, z)), (sa, w_out, max(ta, z))]
            mb.face(P, (0, 1, 0), m)
    for (a, b, za, zb, clip) in H:
        if not clip[0]:
            mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        if not clip[1]:
            mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not clip[2]:
            mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3]:
            mb.rect_z(a, b, w_in, w_out, zb, -1, m)


def lap(W, s0, s1, z0, top_fn, exp=LAP, margin=0.07):
    """white lap-siding shadow lines (A zoom: ~0.21 m exposure) on a siding skin, broken at openings and shutters"""
    if isinstance(top_fn, (int, float)):
        zt = float(top_fn)
        top_fn = lambda s: zt
    keep = W.holes + getattr(W, "keep_out", [])
    z = z0 + exp
    zmax = max(top_fn(s0 + (s1 - s0) * k / 40) for k in range(41))
    while z < zmax - 0.04:
        ss = [s0 + 0.02 * k for k in range(int((s1 - s0) / 0.02) + 1)]
        segs, cur = [], None
        for s in ss:
            ok = top_fn(s) > z + 0.03 and not any(h[0] - margin < s < h[1] + margin and h[2] - margin < z < h[3] + margin
                                                    for h in keep)
            if ok and cur is None:
                cur = s
            elif not ok and cur is not None:
                segs.append((cur, s - 0.02))
                cur = None
        if cur is not None:
            segs.append((cur, ss[-1]))
        for a, b in segs:
            if b - a > 0.06:
                W.db.box(a, b, W.off, W.off + 0.014, z - 0.018, z, SIDING, "FD")
        z += exp


# ------------------------------------------------------------------ openings
def sash(W, a, b, za, zh, lights, rail=False, d0=GW):
    """white window frame with `lights` side-by-side lights (vertical mullions) and an optional meeting rail"""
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


def shutters(W, a, b, za, zh, sw, gap=0.03):
    """black louvred shutters either side (all photos: full sash height); panel + stiles + rails"""
    o = W.off
    W.keep_out = getattr(W, "keep_out", [])
    for x0, x1 in ((a - gap - sw, a - gap), (b + gap, b + gap + sw)):
        W.db.box(x0, x1, o, o + 0.03, za - 0.03, zh + 0.03, DARK, "FTDLR")
        zz = (za + zh) / 2
        W.db.box(x0 + 0.04, x1 - 0.04, o + 0.03, o + 0.045, zz - 0.04, zz + 0.04, DARK, "FTD")
        for xs in (x0, x1 - 0.05):
            W.db.box(xs, xs + 0.05, o + 0.03, o + 0.045, za - 0.03, zh + 0.03, DARK, "FLR")
        W.keep_out.append((x0, x1, za - 0.03, zh + 0.03))


def window(W, sc, width, za, zh, lights=2, shut=0.0, siding=False, rail=False):
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    sash(W, a, b, za, zh, lights, rail)
    o = W.off
    if siding:                                                                                    # white casing + sill
        W.db.box(a - 0.08, b + 0.08, o, o + 0.025, zh, zh + 0.08, WHITE, "FTLR")
        W.db.box(a - 0.08, a, o, o + 0.025, za - 0.03, zh, WHITE, "FL")
        W.db.box(b, b + 0.08, o, o + 0.025, za - 0.03, zh, WHITE, "FR")
        W.mb.box(a - 0.10, b + 0.10, GW, o + 0.05, za - 0.06, za, WHITE, "FTDLR")
        gap = 0.09
    else:                                                                                         # painted rowlock sill
        W.mb.box(a - 0.05, b + 0.05, GW, o + 0.05, za - 0.09, za, PAINT, "FTDLR")
        gap = 0.02
    if shut:
        shutters(W, a, b, za, zh, shut, gap)


def downspout(W, sc, z0, z1, m=WHITE):
    W.db.box(sc - 0.04, sc + 0.04, W.off + 0.02, W.off + 0.10, z0, z1, m, "FTLR")
    W.keep_out = getattr(W, "keep_out", []) + [(sc - 0.04, sc + 0.04, z0, z1)]


def trellis(W, s0, s1, z0, z1, d=0.03):
    """dark diamond-lattice trellis (B, E): two families of 45 deg slats inside a thin frame"""
    o = W.off
    for x in (s0, s1 - 0.025):
        W.db.box(x, x + 0.025, o, o + d, z0, z1, DARK, "FLR")
    wdt = s1 - s0
    k = 0
    while True:
        zb = z0 - wdt + k * (wdt / 1.5)
        if zb > z1:
            break
        for sgn in (1, -1):
            # slat from the left to the right edge, rising (sgn 1) or falling (sgn -1), clipped to z0..z1
            za_, zb_ = (zb, zb + wdt) if sgn > 0 else (zb + wdt, zb)
            pa, pb = (s0, za_), (s1, zb_)
            lo, hi = 0.0, 1.0
            for zz, lim in ((z0, "lo"), (z1, "hi")):
                dz = pb[1] - pa[1]
                t = (zz - pa[1]) / dz
                if lim == "lo":
                    if dz > 0: lo = max(lo, t)
                    else: hi = min(hi, t)
                else:
                    if dz > 0: hi = min(hi, t)
                    else: lo = max(lo, t)
            if hi - lo > 0.05:
                q0 = (pa[0] + (pb[0] - pa[0]) * lo, pa[1] + (pb[1] - pa[1]) * lo)
                q1 = (pa[0] + (pb[0] - pa[0]) * hi, pa[1] + (pb[1] - pa[1]) * hi)
                h = 0.018
                wl = o + 0.01 + (d - 0.01) * (0.5 + 0.5 * sgn)      # 0.01 m off the wall (no z-fight with the skin)
                W.db.face([(q0[0], wl, q0[1] - h), (q1[0], wl, q1[1] - h),
                           (q1[0], wl, q1[1] + h), (q0[0], wl, q0[1] + h)],
                          (0, 1, 0), DARK)
        k += 1
    W.keep_out = getattr(W, "keep_out", []) + [(s0, s1, z0, z1)]


# ================================================================== E FRONT (Devonshire Rd, outward +u)
U_SBE, U_ENE, U_GAE = SBW["u1"], ENW["u1"], GAW_U1           # 126.90 / 128.85 / 127.30
V_EN0, V_EN1 = ENW["v0"], ENW["v1"]                          # 230.25 / 234.23


def facade_e():
    # --- S block E gable wall (s = v - 226.25), S of the entry: A/B, painted brick
    w = Wall("E_S", (U_SBE, SBW["v0"]), (U_SBE, SBW["v1"]))
    S = lambda v: v - SBW["v0"]
    window(w, S(228.10), 1.34, 12.38, 13.68, lights=2, shut=0.40)      # A 252: v 227.43-228.77, 12.37-13.68
    window(w, S(228.08), 2.44, 9.80, 10.98, lights=3, shut=0.40)       # A 252 / B: 226.86-229.30, 9.80-10.98
    s_en = V_EN0 - OFF - SBW["v0"]                                     # the entry's S side skin (v 230.15)
    skin(w, -OFF, s_en, Z_BASE, Z_SB_SOF, PAINT)
    downspout(w, S(230.09), gz(127.1, 230.0) - 0.05, EN["ze"] - 0.05)  # B: white pipe in the inner corner
    # above the entry roof: the S block's E face between the entry slopes and the S block soffit
    s_top = SBW["v1"] + OFF - SBW["v0"]                                # N wall skin (v 234.27)
    o = w.off
    n = 12
    for va, vb in ((V_EN0 - OFF, EN["vr"]), (EN["vr"], SBW["v1"] + OFF)):
        pts = []
        for k in range(n + 1):
            v = va + (vb - va) * k / n
            pts.append((S(v), o, min(z_en(v) - 0.06, Z_SB_SOF)))
        pts += [(S(vb), o, Z_SB_SOF), (S(va), o, Z_SB_SOF)]
        # strips from the roof line up to the soffit (face_xyz drops the zero-height ones)
        for k in range(n):
            p0, p1 = pts[k], pts[k + 1]
            w.mb.face([p0, p1, (p1[0], o, Z_SB_SOF), (p0[0], o, Z_SB_SOF)], (0, 1, 0), PAINT)
    # louvred vent under the apex (A 252 / B: ~0.25 x 0.50, white frame, dark louvres)
    sc = S(SB["vr"])
    w.db.box(sc - 0.14, sc + 0.14, 0.10, 0.13, 15.40, 15.92, WHITE, "FTDLR")
    w.db.box(sc - 0.10, sc + 0.10, 0.10, 0.125, 15.46, 15.86, DARK, "F")
    for k in range(6):
        z = 15.50 + 0.065 * k
        w.db.box(sc - 0.10, sc + 0.10, 0.125, 0.15, z - 0.012, z + 0.012, WHITE, "FTD")
    emit(w, "E")

    # --- entry gable front (s = v - 230.25): arched sea-green door with black quoins under a black dome awning, a
    #     small single window, the "1004" oval plaque, a black mailbox (A, B)
    w = Wall("E_P", (U_ENE, V_EN0), (U_ENE, V_EN1))
    S = lambda v: v - V_EN0
    o = w.off
    window(w, S(231.175), 0.45, 10.18, 10.82, lights=1)               # A: v 230.94-231.40, 10.17-10.83
    da, db_, dt = S(232.20), S(233.05), 10.95                        # A: door 232.20-233.07, arch crown 10.79-11.00
    w.holes.append((da, db_, FF, dt, "stepped"))
    r = (db_ - da) / 2
    sc, zsp = (da + db_) / 2, dt - r
    arc = [(sc + r * math.cos(math.pi * k / 10), zsp + r * math.sin(math.pi * k / 10)) for k in range(11)]
    w.mb.face([(da, GW, FF), (db_, GW, FF)] + [(s, GW, z) for s, z in arc], (0, 1, 0), DOOR)
    for k in range(10):                                              # intrados of the arch (recess soffit)
        (s0, z0), (s1, z1) = arc[k], arc[k + 1]
        nm = ((sc - (s0 + s1) / 2), 0, (zsp - (z0 + z1) / 2))
        w.mb.face([(s0, GW, z0), (s1, GW, z1), (s1, o, z1), (s0, o, z0)], nm, PAINT)
    for corner, pts in (((db_, dt), arc[:6]), ((da, dt), arc[5:])):  # spandrels flush with the skin
        for k in range(len(pts) - 1):
            w.mb.face([(corner[0], o, corner[1]), (pts[k][0], o, pts[k][1]), (pts[k + 1][0], o, pts[k + 1][1])],
                      (0, 1, 0), PAINT)
    w.db.box(da + 0.08, db_ - 0.08, GW, GW + 0.02, FF + 0.12, FF + 0.80, DOOR, "FTDLR")   # lower panel
    w.db.box(db_ - 0.14, db_ - 0.08, GW, GW + 0.07, FF + 0.95, FF + 1.02, WHITE, "FTDLR")  # knob
    # black quoins either side of the door (A, B: alternating long / short blocks up to the awning)
    for k in range(7):
        z0 = FF + 0.06 + 0.285 * k
        z1 = z0 + 0.255
        ln = 0.44 if k % 2 == 0 else 0.30
        w.db.box(da - ln, da, o, o + 0.02, z0, z1, DARK, "FTDLR")
        w.db.box(db_, db_ + ln - 0.04, o, o + 0.02, z0, z1, DARK, "FTDLR")
    # house number: oval plaque "1004" (B 15 deg zoom: legible), 0.30 x 0.23, centred v 230.60, z 10.50
    sg = MB()
    sg.box(S(230.45), S(230.75), o, o + 0.015, 10.385, 10.615, WHITE, "FTDLR")   # cream plaque, dark numerals
    ob_ = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
    coll("SIGN_DETAIL").objects.link(ob_)
    ob_.matrix_world = w.M
    ob_["text"] = "1004"
    ob_["cm_collide"] = 0
    w.db.box(S(231.43), S(231.61), o, o + 0.12, 10.08, 10.37, DARK, "FTDLR")   # mailbox (A: 231.43-231.61)
    skin(w, -OFF, w.L + OFF, Z_BASE, Z_EN_SOF, PAINT)
    awning(w, S(232.50), 10.95, 0.96, 1.05, 0.72)
    emit(w, "E")

    # entry S side (outward -v; s = u - 126.90): trellis + the inner-corner downspout (B)
    w = Wall("S_P", (U_SBE, V_EN0), (U_ENE, V_EN0))
    trellis(w, 128.05 - U_SBE, 128.45 - U_SBE, 9.30, 11.00)
    skin(w, OFF, w.L + OFF, Z_BASE, Z_EN_SOF, PAINT)
    emit(w, "S")
    # entry N side (outward +v; s = 128.85 - u), E of the garage projection (C: plain painted wall)
    w = Wall("N_P", (U_ENE, V_EN1), (U_SBE, V_EN1))
    skin(w, -OFF, U_ENE - (U_GAE + OFF), Z_BASE, Z_EN_SOF, PAINT)
    emit(w, "N")

    # --- garage projection E face (s = v - 234.23): white sectional garage door at the apron in a painted masonry
    #     base to 8.62, lap siding above with a shuttered 3-light window (A 268 / 252, C)
    w = Wall("E_G", (U_GAE, V_EN1), (U_GAE, NWW["v1"]))
    S = lambda v: v - V_EN1
    o = w.off
    zt = shed_z(U_GAE + OFF) - FASCIA                                # shed soffit at the skin (11.43)
    ga, gb = S(234.50), S(236.85)                                    # A: 234.44-236.80 / 234.47-236.85, head 8.43-8.49
    g_ap = gz(128.0, 235.7)
    gt = 8.46
    w.holes.append((ga, gb, g_ap - 0.05, gt, "stepped"))
    w.mb.rect_w(ga, gb, g_ap - 0.05, gt, GW, 1, WHITE)
    for k in range(4):                                               # 4 sections x 4 raised panels
        z0 = g_ap + (gt - g_ap) * k / 4 + 0.07
        z1 = g_ap + (gt - g_ap) * (k + 1) / 4 - 0.07
        for j in range(4):
            x0 = ga + 0.10 + (gb - ga - 0.20) * j / 4 + 0.04
            x1 = ga + 0.10 + (gb - ga - 0.20) * (j + 1) / 4 - 0.04
            w.db.box(x0, x1, GW, GW + 0.02, z0, z1, WHITE, "FTDLR")
    w.db.box(ga - 0.08, gb + 0.08, o, o + 0.025, gt, gt + 0.09, WHITE, "FTLR")        # head casing
    window(w, S(235.79), 1.67, 9.85, 11.03, lights=3, shut=0.36, siding=True)          # A: 234.95-236.62, 9.85-11.03
    skin(w, OFF, w.L + OFF_N, Z_BASE, Z_SIDE_E, PAINT)
    skin(w, OFF, w.L + OFF_N, Z_SIDE_E, zt, SIDING)
    w.db.box(OFF, w.L + OFF_N, o, o + 0.03, Z_SIDE_E - 0.04, Z_SIDE_E + 0.06, WHITE, "FTD")   # water table
    w.db.box(w.L + OFF_N - 0.10, w.L + OFF_N, o, o + 0.03, Z_SIDE_E + 0.06, zt, WHITE, "FLR")  # corner board
    w.keep_out = getattr(w, "keep_out", []) + [(w.L + OFF_N - 0.12, w.L + OFF_N, Z_SIDE_E, zt)]
    downspout(w, S(234.40), g_ap - 0.05, zt + 0.05)                  # A: pipe in the corner by the garage door
    lap(w, OFF + 0.02, w.L + OFF_N - 0.10, Z_SIDE_E + 0.06, zt)
    emit(w, "E")

    # --- N wing E wall above the shed roof (s = v - 234.17): shuttered 3-light window (A 268 / 252, C)
    w = Wall("E_NW", (NWW["u1"], SBW["v1"]), (NWW["u1"], NWW["v1"]))
    S = lambda v: v - SBW["v1"]
    z0 = shed_z(NWW["u1"] + OFF) - 0.06
    window(w, S(235.70), 1.40, 12.68, 13.80, lights=3, shut=0.35, siding=True)        # A: 235.00-236.40; 3-light (review2 low 1, pano C)
    skin(w, OFF, w.L + OFF_N, z0, Z_NW_SOF, SIDING)
    w.db.box(w.L + OFF_N - 0.10, w.L + OFF_N, w.off, w.off + 0.03, z0, Z_NW_SOF, WHITE, "FLR")
    lap(w, OFF + 0.02, w.L + OFF_N - 0.10, z0 + 0.06, Z_NW_SOF)
    emit(w, "E")

    # --- S block N wall above the shed roof (outward +v; s = 126.90 - u): a 2-light window, no shutters (C zoom,
    #     scaled on the garage projection's 3-light window: ~0.75 x 1.3 m, z 12.6-13.9; review defect 1)
    w = Wall("N_SB", (U_SBE, SBW["v1"]), (NWW["u1"], SBW["v1"]))
    S = lambda u: U_SBE - u
    window(w, S(126.00), 0.76, 12.62, 13.85, lights=2)
    skin(w, -OFF, S(NWW["u1"] + OFF), shed_z(U_SBE + OFF) - 0.08, Z_SB_SOF, PAINT)
    emit(w, "N")


def awning(W, sc, zc, R, Rz, D, nphi=12, nth=6):
    """black fabric dome awning over the door (A, B: half-round, v 231.55-233.46, crown 12.0, valance ~10.9):
    a quarter ellipsoid on the wall, double-sided, with a valance band round its front edge"""
    o = W.off
    C = (sc, o, zc)

    def P(th, ph, e=0.0):
        return (sc + (R - e) * math.sin(th) * math.cos(ph), o + (D - e) * math.sin(th) * math.sin(ph),
                zc + (Rz - e) * math.cos(th))

    # smooth-shaded fabric dome (review defect 6): the outer shell and an inner shell 6 mm inside it, so the two
    # sides don't share vertices (shared ones would make every edge non-manifold, i.e. sharp)
    for i in range(nth):
        t0, t1 = (math.pi / 2) * i / nth, (math.pi / 2) * (i + 1) / nth
        for j in range(nphi):
            p0, p1 = math.pi * j / nphi, math.pi * (j + 1) / nphi
            q = [P(t0, p0), P(t1, p0), P(t1, p1), P(t0, p1)]
            m = [sum(c) / 4 for c in zip(*q)]
            nrm = ((m[0] - C[0]) / R ** 2, (m[1] - C[1]) / D ** 2, (m[2] - C[2]) / Rz ** 2)
            W.db.face(q, nrm, DARK, smooth=True)
            qi = [P(t0, p0, 0.006), P(t1, p0, 0.006), P(t1, p1, 0.006), P(t0, p1, 0.006)]
            W.db.face(qi, tuple(-c for c in nrm), DARK, smooth=True)
    for j in range(nphi):                                             # valance (0.12 m skirt)
        p0, p1 = math.pi * j / nphi, math.pi * (j + 1) / nphi
        a, b = P(math.pi / 2, p0), P(math.pi / 2, p1)
        q = [a, b, (b[0], b[1], b[2] - 0.12), (a[0], a[1], a[2] - 0.12)]
        nrm = ((a[0] + b[0]) / 2 - sc, (a[1] + b[1]) / 2 - o, 0)
        W.db.face(q, nrm, DARK)
        W.db.face(q, tuple(-c for c in nrm), DARK)


# ================================================================== N (Fifth Ave side; outward +v; s = 127.30 - u)
def facade_n():
    w = Wall("N", (U_GAE, NWW["v1"]), (NWW["u0"], NWW["v1"]), off=OFF_N)
    S = lambda u: U_GAE - u
    s_wing = S(NWW["u1"] + OFF)                                      # N wing E skin (u 125.22)
    # D (Sep 2026): centred 2-light attic window with shutters (u 121.19-122.23, 12.33-13.66); E window of the main
    # floor, 3-light (u 124.19-126.08, 9.39-10.90; C sees shutter / 3 lights / shutter at the E end)
    window(w, S(121.71), 1.04, 12.33, 13.66, lights=2, shut=0.42, siding=True)
    window(w, S(125.14), 1.89, 9.39, 10.90, lights=3, shut=0.40, siding=True)
    # second main-floor window: only its E jamb shows (u 121.40-121.43, D); the C zoom shows shutter / 3 lights /
    # shutter about as wide as the E window -> ASSUMED 3 lights, 1.60 m, E jamb at u 121.40 (review defect 3)
    window(w, S(120.60), 1.60, 9.39, 10.90, lights=3, shut=0.40, siding=True)
    zt_g = lambda s: shed_z(U_GAE - s)                               # garage part: up to the shed roof surface
    skin(w, -OFF, s_wing, Z_BASE, Z_SIDE_N, PAINT)
    skin(w, -OFF, s_wing, Z_SIDE_N, zt_g, SIDING)
    skin(w, s_wing, w.L + OFF, Z_BASE, Z_SIDE_N, PAINT)
    skin(w, s_wing, w.L + OFF, Z_SIDE_N, Z_NW_SOF, SIDING)
    o = w.off
    w.db.box(-OFF, w.L + OFF, o, o + 0.03, Z_SIDE_N - 0.04, Z_SIDE_N + 0.06, WHITE, "FTD")   # water table
    w.db.box(w.L + OFF - 0.10, w.L + OFF, o, o + 0.03, Z_SIDE_N + 0.06, Z_NW_SOF, WHITE, "FLR")  # NW corner board
    w.db.box(-OFF, -OFF + 0.10, o, o + 0.03, Z_SIDE_N + 0.06, zt_g(-OFF) - 0.02, WHITE, "FLR")   # NE corner board
    w.keep_out = getattr(w, "keep_out", []) + [(w.L + OFF - 0.12, w.L + OFF, 0, 99), (-OFF, -OFF + 0.12, 0, 99)]
    lap(w, -OFF, s_wing, Z_SIDE_N + 0.06, lambda s: zt_g(s) - 0.03)
    lap(w, s_wing, w.L + OFF, Z_SIDE_N + 0.06, Z_NW_SOF)
    # triangular louvred vent at the apex of the N gable (D: u 121.29-121.99, 15.48-15.85), on the gable cap face
    sc = S(NWR["ur"])
    for d0, m, sh in ((0.0, WHITE, 0.40), (0.02, DARK, 0.30)):
        zb = 15.45 + (0.40 - sh) / 2
        w.db.face([(sc - sh, NWR["v1"] - NWW["v1"] + 0.005 + d0, zb), (sc + sh, NWR["v1"] - NWW["v1"] + 0.005 + d0, zb),
                   (sc, NWR["v1"] - NWW["v1"] + 0.005 + d0, zb + sh * 0.95)], (0, 1, 0), m)
    emit(w, "N")


# ================================================================== S (eave side; outward -v; s = u - 118.40)
def facade_s():
    w = Wall("S", (SBW["u0"], SBW["v0"]), (SBW["u1"], SBW["v0"]))
    S = lambda u: u - SBW["u0"]
    # E: two shuttered 2-light 2nd-floor windows, heads just under the soffit (u 120.97-121.88, 123.61-124.34)
    window(w, S(121.43), 0.85, 12.45, 13.80, lights=2, shut=0.42)
    window(w, S(123.98), 0.85, 12.45, 13.80, lights=2, shut=0.42)
    # ground floor: E shows plain painted wall at u ~120.9-122.4, z 9.5-11 (between the fence and the hydrangea) and
    # nothing above z ~10.9 anywhere; the rest is behind the shrubs -> no ground-floor opening is modelled
    trellis(w, S(122.42), S(123.13), 9.46, 11.03)                    # E: dark lattice, u 122.42-123.13
    downspout(w, S(126.78), gz(126.8, 225.6) - 0.05, Z_SB_SOF)       # E: white pipe at the SE corner
    skin(w, -OFF, w.L + OFF, Z_BASE, Z_SB_SOF, PAINT)
    emit(w, "S")


# ================================================================== W (rear, chimney side: never seen, ASSUMED)
def facade_w():
    # S block W gable wall (outward -u; s = 231.15 - v), S of the chimney
    w = Wall("W_SB", (SBW["u0"], CHIM["v0"]), (SBW["u0"], SBW["v0"]))
    S = lambda v: CHIM["v0"] - v
    window(w, S(228.40), 1.00, 12.38, 13.68, lights=2, shut=0.40)    # ASSUMED, like the E gable
    window(w, S(228.30), 1.60, 9.80, 10.98, lights=2, shut=0.40)     # ASSUMED
    skin(w, 0.0, w.L + OFF, Z_BASE, Z_SB_SOF, PAINT)
    sc = S(SB["vr"])
    w.db.box(sc - 0.14, sc + 0.14, 0.10, 0.13, 15.40, 15.92, WHITE, "FTDLR")         # gable vent, as on the E gable
    w.db.box(sc - 0.10, sc + 0.10, 0.10, 0.125, 15.46, 15.86, DARK, "F")
    emit(w, "W")
    # N wing W wall (outward -u; s = 237.52 - v), N of the chimney: back door + one window a floor (ASSUMED)
    w = Wall("W_NW", (NWW["u0"], NWW["v1"]), (NWW["u0"], CHIM["v1"]))
    S = lambda v: NWW["v1"] - v
    window(w, S(235.80), 1.20, 9.39, 10.90, lights=2, shut=0.40, siding=True)
    window(w, S(234.90), 0.90, 12.45, 13.65, lights=2, shut=0.36, siding=True)
    da, db_ = S(233.62), S(232.78)
    w.holes.append((da, db_, FF, FF + 2.03, "stepped"))
    w.mb.rect_w(da, db_, FF, FF + 2.03, GW, 1, WHITE)
    w.db.box(da + 0.12, db_ - 0.12, GW, GW + 0.01, FF + 1.05, FF + 1.90, GLASS, "F")
    w.db.box(da - 0.08, db_ + 0.08, w.off, w.off + 0.025, FF + 2.03, FF + 2.11, WHITE, "FTLR")
    w.db.box(da - 0.08, da, w.off, w.off + 0.025, FF, FF + 2.03, WHITE, "FL")
    w.db.box(db_, db_ + 0.08, w.off, w.off + 0.025, FF, FF + 2.03, WHITE, "FR")
    w.keep_out = getattr(w, "keep_out", []) + [(da - 0.08, db_ + 0.08, FF, FF + 2.11), (-OFF_N, -OFF_N + 0.12, 0, 99)]
    skin(w, -OFF_N, w.L, Z_BASE, Z_SIDE_N, PAINT)
    skin(w, -OFF_N, w.L, Z_SIDE_N, Z_NW_SOF, SIDING)
    w.db.box(-OFF_N, w.L, w.off, w.off + 0.03, Z_SIDE_N - 0.04, Z_SIDE_N + 0.06, WHITE, "FTD")
    w.db.box(-OFF_N, -OFF_N + 0.10, w.off, w.off + 0.03, Z_SIDE_N + 0.06, Z_NW_SOF, WHITE, "FLR")
    downspout(w, -OFF_N + 0.20, w.ground(0.2) - 0.05, Z_NW_SOF)
    lap(w, -OFF_N + 0.10, w.L, Z_SIDE_N + 0.06, Z_NW_SOF)
    emit(w, "W")


facade_e()
facade_n()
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


def gprism(mb, top_pts, t, a0, a1, axis, m):
    """slab of vertical thickness t under the polyline top_pts [(s, z), ...] (s = v for axis 'u', u for axis 'v'),
    extruded along `axis` from a0 to a1"""
    P = (lambda a, s, z: (a, s, z)) if axis == "u" else (lambda a, s, z: (s, a, z))
    ax = (1, 0, 0) if axis == "u" else (0, 1, 0)
    poly = list(top_pts) + [(s, z - t) for s, z in reversed(top_pts)]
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
    # end caps: triangulate as a strip (the rake polylines are not convex as one polygon)
    n = len(top_pts)
    for k in range(n - 1):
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

# ================================================================== ENTRY: front stoop, steps down to the S, railing
# A / C: a white-painted stoop in front of the door (top 8.90), black iron railing (posts, top + bottom rails, close
# pickets) on its E and N edges, steps falling S along the front to the walk (C: the stair rail descends S).
U_P = U_ENE + OFF                                              # entry skin face (128.95)
SU1, SV0, SV1 = 130.10, 231.50, 233.75
g_st = min(gz(SU1, SV0), gz(SU1, SV1), gz(U_P, SV1))
gbox(ent, U_P, SU1, SV0, SV1, g_st - 0.30, FF - 0.06, PAINT, "SNET")
gbox(ent, U_P, SU1 + 0.03, SV0 - 0.03, SV1 + 0.03, FF - 0.06, FF, PAINT, "SNETD")               # cap
g_walk = gz(129.6, 230.6)
n_r = max(2, round((FF - g_walk) / 0.18))
rise = (FF - g_walk) / n_r
for k in range(1, n_r):
    gbox(ent, U_P, SU1, SV0 - 0.28 * k, SV0 - 0.28 * (k - 1), g_walk - 0.30, FF - rise * k, PAINT, "SNET")
v_low = SV0 - 0.28 * (n_r - 1)
print("STOOP top", FF, "walk", round(g_walk, 2), "risers", n_r, round(rise, 3), "stoop grade", round(g_st, 2))
ur = SU1 - 0.06
zr_ = 0.88
for (u, v, z) in ((ur, SV1 - 0.06, FF), (ur, SV0 + 0.04, FF), (U_P + 0.05, SV1 - 0.06, FF),
                  (ur, v_low + 0.08, FF - rise * (n_r - 1))):
    bar(ent_d, (u, v, z), (u, v, z + zr_ + 0.04), 0.022, DARK)                                  # posts
for dz, rr in ((zr_, 0.02), (0.10, 0.012)):                                                     # top / bottom rails
    bar(ent_d, (ur, SV1 - 0.06, FF + dz), (ur, SV0 + 0.04, FF + dz), rr, DARK)
    bar(ent_d, (ur, SV1 - 0.06, FF + dz), (U_P + 0.05, SV1 - 0.06, FF + dz), rr, DARK)
    bar(ent_d, (ur, SV0 + 0.04, FF + dz), (ur, v_low + 0.08, FF - rise * (n_r - 1) + dz), rr, DARK)
L1 = SV1 - SV0 - 0.10
for k in range(1, int(L1 / 0.12)):                                                              # pickets, E edge
    v = SV0 + 0.04 + L1 * k / int(L1 / 0.12)
    bar(ent_d, (ur, v, FF + 0.10), (ur, v, FF + zr_), 0.008, DARK)
L2 = ur - U_P - 0.05
for k in range(1, int(L2 / 0.12)):                                                              # pickets, N edge
    u = U_P + 0.05 + L2 * k / int(L2 / 0.12)
    bar(ent_d, (u, SV1 - 0.06, FF + 0.10), (u, SV1 - 0.06, FF + zr_), 0.008, DARK)
L3 = SV0 + 0.04 - (v_low + 0.08)
nk = max(1, int(L3 / 0.12))
for k in range(1, nk):                                                                          # pickets, stair
    t = k / nk
    v = SV0 + 0.04 - L3 * t
    zb = FF - rise * (n_r - 1) * t
    bar(ent_d, (ur, v, zb + 0.10), (ur, v, zb + zr_), 0.008, DARK)

# back door stoop on the W side (ASSUMED): concrete-coloured painted stoop + risers falling W
g_b = gz(117.0, 233.2)
n_b = max(1, round((FF - 0.05 - g_b) / 0.18))
r_b = (FF - 0.05 - g_b) / n_b
UW_S = NWW["u0"] - OFF
gbox(ent, UW_S - 0.95, UW_S, 232.60, 233.80, g_b - 0.25, FF - 0.05, PAINT, "SNWT")
for k in range(1, n_b):
    gbox(ent, UW_S - 0.95 - 0.28 * k, UW_S - 0.95 - 0.28 * (k - 1), 232.70, 233.70, g_b - 0.25, FF - 0.05 - r_b * k,
         PAINT, "SNWT")
print("BACK STOOP yard", round(g_b, 2), "risers", n_b, round(r_b, 3))

# ================================================================== ROOFS
# chimney (W side, painted like the walls): a corbel course and a cap
u0, u1, v0, v1, z1 = CHIM["u0"], CHIM["u1"], CHIM["v0"], CHIM["v1"], CHIM["z1"]
gbox(rf, u0 - 0.05, u1 + 0.05, v0 - 0.05, v1 + 0.05, z1 - 0.32, z1 - 0.22, PAINT, "SNEWTD")
gbox(rf, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, z1 - 0.02, z1 + 0.04, PAINT, "SNEWTD")


def eave_u(u_e, z_e, v0, v1, sgn, gutter=True):
    """white fascia at an eave edge running along v (sgn = outward u direction) and a K-style gutter"""
    a, b = sorted((u_e, u_e + sgn * 0.03))
    gbox(rd, a, b, v0, v1, z_e - 0.18, z_e + 0.01, WHITE, "SNEWD")
    if gutter:
        a, b = sorted((u_e + sgn * 0.03, u_e + sgn * 0.15))
        gbox(rd, a, b, v0, v1, z_e - 0.17, z_e - 0.02, WHITE, "SNEWTD")


def eave_v(v_e, z_e, u0, u1, sgn, gutter=True):
    """same for an eave edge running along u (sgn = outward v direction)"""
    a, b = sorted((v_e, v_e + sgn * 0.03))
    gbox(rd, u0, u1, a, b, z_e - 0.18, z_e + 0.01, WHITE, "SNEWD")
    if gutter:
        a, b = sorted((v_e + sgn * 0.03, v_e + sgn * 0.15))
        gbox(rd, u0, u1, a, b, z_e - 0.17, z_e - 0.02, WHITE, "SNEWTD")


eave_v(SB["v0"], SB["zs"], SB["u0"], SB["u1"], -1)                     # S block S eave (E: white gutter)
eave_v(SB["v1"], SB["zn"], NWR["u1"], SB["u1"], 1)                     # S block N eave, E of the N wing (C)
eave_u(NWR["u1"], NWR["ze"], SB["v1"], NWR["v1"], 1)                   # N wing E eave (A)
eave_u(NWR["u0"], NWR["ze"], CHIM["v1"] + 0.03, NWR["v1"], -1)         # N wing W eave (ASSUMED)
eave_v(EN["v0"], EN["ze"], SB["u1"], EN["u1"], -1)                     # entry eaves (A)
eave_v(EN["v1"], EN["ze"], GA["u1"], EN["u1"], 1)
eave_u(GA["u1"], shed_z(GA["u1"]), GA["v0"] + 0.30, NWW["v1"] + OFF_N + 0.04, 1)    # shed roof front (A)

# white rake boards on the gable ends (A, D: thin white rakes) and the shed's N end (covers the N skin top)
gprism(rd, [(SB["v0"], SB["zs"] + 0.02), (SB["vr"], SB["zr"] + 0.02), (SB["v1"], SB["zn"] + 0.02)], 0.20,
       SB["u1"], SB["u1"] + 0.03, "u", WHITE)
gprism(rd, [(SB["v0"], SB["zs"] + 0.02), (SB["vr"], SB["zr"] + 0.02), (SB["v1"], SB["zn"] + 0.02)], 0.20,
       SB["u0"] - 0.03, SB["u0"], "u", WHITE)
gprism(rd, [(NWR["u0"], NWR["ze"] + 0.02), (NWR["ur"], NWR["zr"] + 0.02), (NWR["u1"], NWR["ze"] + 0.02)], 0.20,
       NWR["v1"], NWR["v1"] + 0.03, "v", WHITE)
gprism(rd, [(EN["v0"], EN["ze"] + 0.02), (EN["vr"], EN["zr"] + 0.02), (EN["v1"], EN["ze"] + 0.02)], 0.20,
       EN["u1"], EN["u1"] + 0.03, "u", WHITE)
gprism(rf, [(GA["u0"], shed_z(GA["u0"]) + 0.03), (GA["u1"] + 0.03, shed_z(GA["u1"] + 0.03) + 0.03)], 0.24,
       GA["v1"] - 0.02, NWW["v1"] + OFF_N + 0.04, "v", WHITE)

# cornice returns at the gable eave corners (A, B, D: short boxed returns)
for (ua, ub, va, vb, zb, zt_) in (
        (SB["u1"] + 0.01, SB["u1"] + 0.16, SB["v0"] - 0.01, SB["v0"] + 0.45, Z_SB_SOF - 0.04, SB["zs"] + 0.03),
        (SB["u1"] + 0.01, SB["u1"] + 0.16, SB["v1"] - 0.45, SB["v1"] + 0.01, Z_SB_SOF - 0.04, SB["zn"] + 0.03),
        (SB["u0"] - 0.16, SB["u0"] - 0.01, SB["v0"] - 0.01, SB["v0"] + 0.45, Z_SB_SOF - 0.04, SB["zs"] + 0.03),
        (EN["u1"] + 0.01, EN["u1"] + 0.14, EN["v0"] - 0.01, EN["v0"] + 0.32, Z_EN_SOF - 0.04, EN["ze"] + 0.03),
        (EN["u1"] + 0.01, EN["u1"] + 0.14, EN["v1"] - 0.32, EN["v1"] + 0.01, Z_EN_SOF - 0.04, EN["ze"] + 0.03)):
    gbox(rd, ua, ub, va, vb, zb, zt_, WHITE, "SNEWTD")
for (ua, ub) in ((NWR["u0"] - 0.01, NWR["u0"] + 0.45), (NWR["u1"] - 0.45, NWR["u1"] + 0.01)):
    gbox(rd, ua, ub, NWR["v1"] + 0.01, NWR["v1"] + 0.16, Z_NW_SOF - 0.04, NWR["ze"] + 0.03, WHITE, "SNEWTD")

# roof fixtures (top-down imagery scaled on the N wing eaves / ridge; review defect 2)
# small white vent on the N wing's E slope at ~(122.2, 233.6)
uv_, vv_ = 122.20, 233.60
gbox(rd, uv_ - 0.14, uv_ + 0.14, vv_ - 0.14, vv_ + 0.14, z_nw(uv_ + 0.14) - 0.05, z_nw(uv_ - 0.14) + 0.16, WHITE,
     "SNEWT")


def slope_box(mb, u0, u1, v0, v1, zf, d0, d1, m, sides="SNEWT"):
    """box seated on a roof plane: its bottom / top follow zf(u, v) + d0 / + d1 (zf linear -> planar faces)"""
    c = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    lo = [(u, v, zf(u, v) + d0) for u, v in c]
    hi = [(u, v, zf(u, v) + d1) for u, v in c]
    if "T" in sides:
        fxyz(mb, hi, (0, 0, 1), m)
    for k, sd, nn in ((0, "S", (0, -1, 0)), (1, "E", (1, 0, 0)), (2, "N", (0, 1, 0)), (3, "W", (-1, 0, 0))):
        if sd in sides:
            k2 = (k + 1) % 4
            fxyz(mb, [lo[k], lo[k2], hi[k2], hi[k]], nn, m)


# flush skylight on the N wing's E slope, just N of the valley (light-blue square, no lidar bump): a white curb
# 0.04 m proud of the shingles and a glass top 0.03 m above them, 0.75 m square at (122.62, 232.72)
ZN = lambda u, v: z_nw(u)
ku0, ku1, kv0, kv1 = 122.62 - 0.375, 122.62 + 0.375, 232.72 - 0.375, 232.72 + 0.375
slope_box(rd, ku0, ku1, kv0, kv1, ZN, -0.05, 0.04, WHITE, "SNEW")
for (a0, a1, b0, b1) in ((ku0, ku1, kv0, kv0 + 0.06), (ku0, ku1, kv1 - 0.06, kv1),
                         (ku0, ku0 + 0.06, kv0 + 0.06, kv1 - 0.06), (ku1 - 0.06, ku1, kv0 + 0.06, kv1 - 0.06)):
    slope_box(rd, a0, a1, b0, b1, ZN, -0.05, 0.04, WHITE, "T")
slope_box(rd, ku0 + 0.06, ku1 - 0.06, kv0 + 0.06, kv1 - 0.06, ZN, 0.0, 0.03, GLASS, "T")
# white box vent on the S block's S slope just under the ridge (lidar: 5 returns 0.15-0.24 m above the plane at
# u 122.0-122.6, v 229.5-230.0)
slope_box(rd, 122.00, 122.60, 229.50, 230.00, lambda u, v: z_sb(v), -0.05, 0.22, WHITE)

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

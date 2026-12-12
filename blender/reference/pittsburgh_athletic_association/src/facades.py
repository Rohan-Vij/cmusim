"""Pittsburgh Athletic Association (4215 Fifth Ave, Benno Janssen, 1909-1911) PASS 2: facades + roofs.
Not a CMU building (cmu:false). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/pittsburgh_athletic_association.blend \
        --python blender/reference/pittsburgh_athletic_association/src/facades.py

1. re-runs massing.py in-process (no save, no verify) with M_Body inset WT = 0.3 m on the three street faces, so the
   facade skins built here (w 0..WT) restore the lidar wall line exactly and every opening is a real 0.3 m reveal;
2. rebuilds PITTSBURGH_ATHLETIC_ASSOCIATION_FACADE_{SE,SW,NE}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _ROOF_DETAIL
   and the inscription panel SIGN_1;
3. box UVs (1 unit = 1 m), saves.

Plan frame G from massing.py (TH 43.45 deg; u along Fifth Ave toward Lytton, v toward the back / Oaklander Hotel).
Each street wall has a local frame: s along the wall from its Fifth Ave end (SE: from the Bigelow corner), w outward
from the inset massing plane (w = WT is the measured wall line), z up.

Imagery (reference only, nothing saved or traced): Google Street View Oct 2024 (Fifth Ave head-on at the main door,
two obliques from the Lytton end, the frieze inscription at the NE corner), Nov 2024 (Bigelow Blvd head-on and the
Fifth x Bigelow corner), Sep 2022 (Lytton Ave head-on). Heights are scaled from those views between the lidar
anchors (belt top 19.25, cornice 28.4-30.0, landing 7.65 = 8 risers above the Fifth Ave sidewalk).
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/pittsburgh_athletic_association/src"
PARENT = "PITTSBURGH_ATHLETIC_ASSOCIATION"
WT = 0.30                                        # skin depth = reveal depth

# ---- fresh massing, body inset by WT on SE / SW / NE (the NW back, against the Oaklander, stays as measured)
_ms = (SRC / "massing.py").read_text(encoding="utf-8")
_old = "W_SW, W_NE, W_SE, W_NW = -593.00, -534.55, 510.55, 539.90"
assert _old in _ms, "massing.py wall line changed: update facades.py"
_ms = _ms.replace(_old, f"W_SW, W_NE, W_SE, W_NW = {-593.00 + WT:.2f}, {-534.55 - WT:.2f}, {510.55 + WT:.2f}, 539.90")
_ms = _ms.replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = math.radians(NS["TH"])
C_, S_ = math.cos(TH), math.sin(TH)
DEM = NS["dem"]
NX, X0, Y0, CELL, DZ = DEM["nx"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
E_SW, E_NE, E_SE, E_NW = NS["E_SW"], NS["E_NE"], NS["E_SE"], NS["E_NW"]
CORNICE_IN, HIP_IN, Z_RIDGE, Z_CTOP = NS["CORNICE_IN"], NS["HIP_IN"], NS["Z_RIDGE"], NS["Z_CORNICE_TOP"]


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def grade(u, v):
    """bilinear lidar ground (the REF_terrain source) at plan point (u, v)"""
    x, y = W(u, v)
    fi, fj = (x - X0) / CELL, (y - Y0) / CELL
    i0, j0 = int(math.floor(fi)), int(math.floor(fj))
    a, b = fi - i0, fj - j0
    z = lambda i, j: DZ[j * NX + i]
    return float(z(i0, j0) * (1 - a) * (1 - b) + z(i0 + 1, j0) * a * (1 - b) + z(i0, j0 + 1) * (1 - a) * b
                 + z(i0 + 1, j0 + 1) * a * b)


# ------------------------------------------------------------------ materials (shared names and values)
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


STONE = "MAT_Limestone"                                    # massing value (pale grey-white stone / terracotta)
GLASS, BRONZE, MULCH = "MAT_Glass", "MAT_DarkBronze", "MAT_Mulch"
WHITE = "MAT_PaintedMasonry"                               # lamp globes / lanterns: the massing cream (review: 9th material dropped)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)      # dark sash glass (shared values)
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                  # window frames, doors, balconettes, lamps (shared values)
_tw = bpy.data.materials.get("MAT_TrimWhite")              # retired: globes reuse MAT_PaintedMasonry (8 draws)
if _tw is not None and _tw.users == 0:
    bpy.data.materials.remove(_tw)
mat(MULCH, (0.20, 0.14, 0.10), 0.95)                       # planter soil along Fifth Ave (hedges: landscape layer)


# ------------------------------------------------------------------ geometry builder
class Fr:
    """wall frame in plan G: origin o, unit direction d along the wall, outward normal n (both explicit)"""

    def __init__(s, o, d, n):
        s.o, s.d, s.n = o, d, n

    def uv(s, ss, w):
        return (s.o[0] + ss * s.d[0] + w * s.n[0], s.o[1] + ss * s.d[1] + w * s.n[1])

    def P(s, ss, w, z):
        return (*W(*s.uv(ss, w)), z)


class MB:
    """one output object; faces of convex solids, each face oriented away from its solid's centroid"""

    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def solid(s, pts, faces, m):
        P = [np.array(p, float) for p in pts]
        cen = sum(P) / len(P)
        mi = s._mi(m)
        for f in faces:
            fp = [P[i] for i in f]
            nrm = np.zeros(3)
            for i in range(1, len(fp) - 1):
                nrm += np.cross(fp[i] - fp[0], fp[i + 1] - fp[0])
            if np.linalg.norm(nrm) < 1e-10:
                continue
            fc = sum(fp) / len(fp)
            if nrm @ (fc - cen) < 0:
                f = f[::-1]
            base = len(s.v)
            s.v += [tuple(P[i]) for i in f]
            s.f.append(tuple(range(base, base + len(f))))
            s.m.append(mi)

    def mesh(s, name, coll, props=None):
        if not s.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
        bm.to_mesh(me)
        bm.free()
        me.update()
        box_uv(me)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        for k, v in (props or {}).items():
            ob[k] = v
        return ob


def box_uv(me):
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def prism_faces(n):
    return [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]


def ext(mb, fr, poly_sz, w0, w1, m):
    """convex polygon in (s, z) extruded from w0 to w1"""
    if len(poly_sz) < 3 or w1 - w0 < 1e-5:
        return
    pts = [fr.P(a, w0, z) for a, z in poly_sz] + [fr.P(a, w1, z) for a, z in poly_sz]
    mb.solid(pts, prism_faces(len(poly_sz)), m)


def ext_sw(mb, fr, poly_sw, z0, z1, m):
    """convex polygon in plan (s, w) extruded from z0 to z1"""
    pts = [fr.P(a, w, z0) for a, w in poly_sw] + [fr.P(a, w, z1) for a, w in poly_sw]
    mb.solid(pts, prism_faces(len(poly_sw)), m)


def box(mb, fr, s0, s1, w0, w1, z0, z1, m):
    if s1 - s0 > 1e-4 and w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
        ext(mb, fr, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], w0, w1, m)


def semi(sc, r, zs, n):
    return [(sc - r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def arch_poly(sc, r, z0, zs, n):
    return [(sc - r, z0), (sc + r, z0)] + list(reversed(semi(sc, r, zs, n)))


def ring(mb, fr, sc, r0, r1, zs, w0, w1, m, n=10, a0=0.0, a1=math.pi):
    for k in range(n):
        t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        ext(mb, fr, [(sc + r0 * math.cos(t0), zs + r0 * math.sin(t0)), (sc + r1 * math.cos(t0), zs + r1 * math.sin(t0)),
                     (sc + r1 * math.cos(t1), zs + r1 * math.sin(t1)), (sc + r0 * math.cos(t1), zs + r0 * math.sin(t1))],
            w0, w1, m)


def disc(mb, fr, sc, zc, r, w0, w1, m, n=10):
    ext(mb, fr, [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)],
        w0, w1, m)


def beam(mb, p0, p1, wd, ht, m, up=(0.0, 0.0, 1.0)):
    a, b = np.array(p0, float), np.array(p1, float)
    t = (b - a) / np.linalg.norm(b - a)
    side = np.cross(t, np.array(up))
    if np.linalg.norm(side) < 1e-6:
        side = np.cross(t, np.array((1.0, 0.0, 0.0)))
    side /= np.linalg.norm(side)
    upv = np.cross(side, t)
    pts = []
    for e in (a, b):
        for ss, uu in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append(tuple(e + side * ss * wd / 2 + upv * uu * ht / 2))
    mb.solid(pts, [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], m)


def P3(u, v, z):
    return (*W(u, v), z)


# ------------------------------------------------------------------ convex clipping + skin with holes
def area2(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly)))


def ccw(poly):
    return poly if area2(poly) > 0 else list(reversed(poly))


def clip(poly, outline):
    out = list(poly)
    n = len(outline)
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        inp, out = out, []
        if not inp:
            break

        def inside(p):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9

        def inter(p, q):
            x1, y1 = p
            x2, y2 = q
            x3, y3 = a
            x4, y4 = b
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
            return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            if inside(q):
                if not inside(p):
                    out.append(inter(p, q))
                out.append(q)
            elif inside(p):
                out.append(inter(p, q))
    ded = []
    for p in out:
        if not ded or abs(p[0] - ded[-1][0]) + abs(p[1] - ded[-1][1]) > 1e-6:
            ded.append(p)
    if len(ded) > 1 and abs(ded[0][0] - ded[-1][0]) + abs(ded[0][1] - ded[-1][1]) < 1e-6:
        ded.pop()
    return ded


def H(s0, s1, z0, z1, kind=None, w_in=0.0):
    return (s0, s1, z0, z1, kind, w_in)


def skin(fr, outline, holes, wt, m, mb):
    """wall skin w 0..wt over the convex outline [(s, z)], minus the holes (round heads get spandrel infill)"""
    outline = ccw(outline)
    smin, smax = min(p[0] for p in outline), max(p[0] for p in outline)
    zmin, zmax = min(p[1] for p in outline), max(p[1] for p in outline)
    rects = []
    for s0, s1, z0, z1, kind, w_in in holes:
        a, b, c, d = max(s0, smin), min(s1, smax), max(z0, zmin), min(z1, zmax)
        if b > a and d > c:
            rects.append((a, b, c, d))
    ss = sorted({smin, smax} | {v for r in rects for v in (r[0], r[1]) if smin < v < smax})
    zz = sorted({zmin, zmax} | {v for r in rects for v in (r[2], r[3]) if zmin < v < zmax})
    for j in range(len(zz) - 1):
        z0, z1 = zz[j], zz[j + 1]
        zm = (z0 + z1) / 2
        run, cells = None, []
        for k in range(len(ss) - 1):
            sm = (ss[k] + ss[k + 1]) / 2
            if not any(r[0] < sm < r[1] and r[2] < zm < r[3] for r in rects):
                run = (run[0], k + 1) if run is not None else (k, k + 1)
            elif run is not None:
                cells.append(run)
                run = None
        if run is not None:
            cells.append(run)
        for k0, k1 in cells:
            poly = clip([(ss[k0], z0), (ss[k1], z0), (ss[k1], z1), (ss[k0], z1)], outline)
            if len(poly) >= 3 and abs(area2(poly)) > 1e-5:
                ext(mb, fr, poly, 0.0, wt, m)
    for s0, s1, z0, z1, kind, w_in in holes:
        if not kind:
            continue
        r = kind[1]
        sc, zs, n = (s0 + s1) / 2, z1 - r, 12
        pts = semi(sc, r, zs, n)
        for k in range(n):
            (sa, za), (sb, zb_) = pts[k], pts[k + 1]
            poly = clip([(sa, za), (sb, zb_), (sb, z1), (sa, z1)], outline)
            if len(poly) >= 3 and abs(area2(poly)) > 1e-6:
                ext(mb, fr, poly, w_in, wt, m)


# ------------------------------------------------------------------ collections
def coll_of(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.data.collections[PARENT].children.link(c)
    for o in list(c.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    return c


KEYS = ("FACADE_SE", "FACADE_SW", "FACADE_NE", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL", "ROOF_DETAIL")
COLLS = {k: coll_of(f"{PARENT}_{k}") for k in KEYS}
B = {k: MB() for k in KEYS}
WD, TD, RD, RF = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["ROOF_DETAIL"], B["ROOFS"]


# ================================================================== levels (z, NAVD88 - 272 frame)
FL = 7.65            # terrace / main-door landing: 8 risers of ~0.17 above the Fifth Ave sidewalk (6.28 at the stair)
PED = 8.90           # lower pedestal top = arched-window sills = sill course (SV Oct 2024, 1.25 m over the landing)
SPRING, AR = 11.90, 1.30                 # ground-floor arches: springing, radius (crown 13.2; 2.6 m wide)
F2 = (14.45, 16.75)  # 2nd-floor windows over the arches (iron balconettes)
CAP_L = (16.90, 17.60)                   # lower-order capitals
ARCH_L, FRIEZE_L, BELT_TOP = 17.95, 18.75, 19.25   # belt entablature: architrave top, frieze top, cornice top (lidar)
PED_U = 19.85        # upper pedestal / stylobate band top
F3, F4 = (20.00, 21.70), (22.60, 24.30)  # 3rd- and 4th-floor windows (upper order)
CAP_U = (25.20, 25.85)
ARCH_U = 26.20       # upper architrave top; attic frieze 26.2-28.0 with square windows and garland panels
ATTIC = (26.55, 27.65)
Z_CB = NS["Z_CORNICE_BOT"]               # 28.4: massing cornice slab bottom

# bay systems: a plain corner pier, then 6 (short sides) / 12 (Fifth) pairs of engaged Corinthian columns
A_END = 2.00                             # pair centre from the corner
L_SE, L_SIDE = 58.45, 29.35              # measured wall lengths (u -593.0..-534.55; v 510.55..539.90)
P_SE, P_SIDE = (L_SE - 2 * A_END) / 11, (L_SIDE - 2 * A_END) / 5      # 4.95 / 5.07 m pitch
R_L, D_L = 0.36, 0.48                    # lower columns: radius, half spacing of the pair
R_U, D_U = 0.30, 0.42                    # upper columns

FR = {
    "SE": Fr((-593.00, 510.55 + WT), (1.0, 0.0), (0.0, -1.0)),
    "SW": Fr((-593.00 + WT, 510.55), (0.0, 1.0), (-1.0, 0.0)),
    "NE": Fr((-534.55 - WT, 510.55), (0.0, 1.0), (1.0, 0.0)),
}
LEN = {"SE": L_SE, "SW": L_SIDE, "NE": L_SIDE}
PITCH = {"SE": P_SE, "SW": P_SIDE, "NE": P_SIDE}
S0 = {"SE": 0.0, "SW": WT, "NE": WT}     # the side skins start behind the Fifth Ave skin (no doubled corner)
# doors: (bay index, sill). Main door = centre bay on Fifth; Lytton side door = 2nd bay from Fifth (landing with a
# balustrade, metal canopy); Bigelow side door = 2nd bay from the back (on the Bigelow terrace)
LYT_SILL = 8.62      # Lytton landing: flush with the sidewalk at its north end (DEM 8.6 at v 522)
BIG_SILL = None      # Bigelow side door: set below from the DEM under its landing (was FL, 0.04-0.14 m buried)
DOORS = {"SE": {5: FL}, "NE": {1: LYT_SILL}, "SW": {3: FL}}


def pairs(side):
    return [A_END + k * PITCH[side] for k in range(int(round((LEN[side] - 2 * A_END) / PITCH[side])) + 1)]


def bays(side):
    p = pairs(side)
    return [(p[k] + p[k + 1]) / 2 for k in range(len(p) - 1)]


def gmin_along(fr, s0, s1, w=WT + 0.3):
    return min(grade(*fr.uv(s, w)) for s in np.linspace(s0, s1, 40))


# Bigelow side door + landing: sill 0.03 over the highest DEM under the 5.2 x 3.0 m landing (review fix)
BIG_HW, BIG_D = 2.6, 3.0
_bcd = bays("SW")[3]
BIG_GRID = [grade(*FR["SW"].uv(_bcd + t, WT + w)) for t in np.linspace(-BIG_HW, BIG_HW, 11)
            for w in np.linspace(0.0, BIG_D, 7)]
BIG_SILL = round(max(BIG_GRID) + 0.03, 3)
DOORS["SW"] = {3: BIG_SILL}


# ------------------------------------------------------------------ openings
def arched_window(fr, mb, bc, sill):
    """ground-floor arched window: glass on the massing plane, bronze frame, 3 lights, transoms, radial fanlight"""
    a = AR
    ext(mb, fr, arch_poly(bc, a, sill, SPRING, 14), 0.0, 0.03, GLASS)
    ring(WD, fr, bc, a - 0.1, a, SPRING, 0.03, 0.1, BRONZE, 12)
    box(WD, fr, bc - a, bc - a + 0.1, 0.03, 0.1, sill, SPRING, BRONZE)
    box(WD, fr, bc + a - 0.1, bc + a, 0.03, 0.1, sill, SPRING, BRONZE)
    box(WD, fr, bc - a, bc + a, 0.03, 0.1, sill, sill + 0.12, BRONZE)
    for zt in (SPRING - 0.06, sill + 1.5):                                  # transoms
        box(WD, fr, bc - a, bc + a, 0.03, 0.1, zt, zt + 0.1, BRONZE)
    for t in (-0.43, 0.43):                                                 # mullions (3 lights)
        box(WD, fr, bc + t - 0.05, bc + t + 0.05, 0.03, 0.1, sill, SPRING, BRONZE)
    for ang in (math.pi / 4, math.pi / 2, 3 * math.pi / 4):                 # fanlight radials
        beam(WD, fr.P(bc + 0.25 * math.cos(ang), 0.065, SPRING + 0.25 * math.sin(ang)),
             fr.P(bc + (a - 0.08) * math.cos(ang), 0.065, SPRING + (a - 0.08) * math.sin(ang)), 0.06, 0.06, BRONZE,
             up=tuple(np.array(fr.P(1, 1, 0)) - np.array(fr.P(1, 0, 0))))
    ring(WD, fr, bc, 0.18, 0.28, SPRING, 0.03, 0.1, BRONZE, 6)             # hub


def door(fr, mb, bc, sill, glazed_leaves=True):
    """arched doorway filled to the springing: double door, side panels, transom bar, glazed fanlight"""
    a = AR
    zt = min(sill + 2.75, SPRING - 0.5)                                     # door head / transom bar
    ext(mb, fr, arch_poly(bc, a, zt + 0.15, SPRING, 14), 0.0, 0.03, GLASS)  # fanlight + transom light
    ring(WD, fr, bc, a - 0.12, a, SPRING, 0.03, 0.1, BRONZE, 12)
    box(WD, fr, bc - a, bc + a, 0.0, 0.12, zt, zt + 0.15, BRONZE)           # transom bar
    for ang in (math.pi / 6, math.pi / 3, math.pi / 2, 2 * math.pi / 3, 5 * math.pi / 6):
        beam(WD, fr.P(bc + 0.2 * math.cos(ang), 0.065, SPRING + 0.2 * math.sin(ang)),
             fr.P(bc + (a - 0.1) * math.cos(ang), 0.065, SPRING + (a - 0.1) * math.sin(ang)), 0.05, 0.05, BRONZE,
             up=tuple(np.array(fr.P(1, 1, 0)) - np.array(fr.P(1, 0, 0))))
    box(mb, fr, bc - a, bc - 1.0, 0.0, 0.08, sill, SPRING, BRONZE)          # side panels
    box(mb, fr, bc + 1.0, bc + a, 0.0, 0.08, sill, SPRING, BRONZE)
    box(mb, fr, bc - a, bc + a, 0.0, 0.08, zt + 0.15, zt + 0.35, BRONZE)    # frame bar over the transom light
    for s0, s1 in ((bc - 1.0, bc - 0.01), (bc + 0.01, bc + 1.0)):           # leaves
        box(mb, fr, s0, s1, 0.0, 0.06, sill, zt, BRONZE)
        if glazed_leaves:
            box(mb, fr, s0 + 0.16, s1 - 0.16, 0.06, 0.07, sill + 1.0, zt - 0.2, GLASS)
        box(WD, fr, s0 + 0.16, s1 - 0.16, 0.06, 0.09, sill + 0.2, sill + 0.85, BRONZE)    # kick panels
    for sg in (-1, 1):                                                      # pull handles
        box(WD, fr, bc + sg * 0.12 - 0.02, bc + sg * 0.12 + 0.02, 0.07, 0.13, sill + 0.85, sill + 1.45, BRONZE)


def sash(fr, sc, wd, z0, z1, mbg, transom=True):
    """rectangular casement window on the massing plane: glass, bronze frame, centre mullion, top transom"""
    a = wd / 2
    ext(mbg, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], 0.0, 0.03, GLASS)
    box(WD, fr, sc - a, sc - a + 0.08, 0.03, 0.1, z0, z1, BRONZE)
    box(WD, fr, sc + a - 0.08, sc + a, 0.03, 0.1, z0, z1, BRONZE)
    box(WD, fr, sc - a, sc + a, 0.03, 0.1, z0, z0 + 0.08, BRONZE)
    box(WD, fr, sc - a, sc + a, 0.03, 0.1, z1 - 0.08, z1, BRONZE)
    box(WD, fr, sc - 0.035, sc + 0.035, 0.03, 0.09, z0, z1, BRONZE)
    if transom:
        zt = z0 + 0.7 * (z1 - z0)
        box(WD, fr, sc - a, sc + a, 0.03, 0.09, zt - 0.035, zt + 0.035, BRONZE)


def surround(fr, sc, wd, z0, z1, fw=0.18, proj=0.08, ears=True):
    """moulded stone architrave round a window (eared at the top corners)"""
    a = wd / 2
    box(TD, fr, sc - a - fw, sc - a, WT, WT + proj, z0 - 0.02, z1, STONE)
    box(TD, fr, sc + a, sc + a + fw, WT, WT + proj, z0 - 0.02, z1, STONE)
    e = 0.1 if ears else 0.0
    box(TD, fr, sc - a - fw - e, sc + a + fw + e, WT, WT + proj, z1, z1 + fw, STONE)


def balconette(fr, bc, z0, wd=1.9, dep=0.32, ht=0.9):
    """iron balconette on a stone slab under a 2nd-floor window"""
    a = wd / 2
    box(TD, fr, bc - a - 0.1, bc + a + 0.1, WT, WT + dep + 0.06, z0 - 0.14, z0, STONE)
    wf = WT + dep
    beam(TD, fr.P(bc - a, wf, z0 + ht), fr.P(bc + a, wf, z0 + ht), 0.05, 0.05, BRONZE)
    beam(TD, fr.P(bc - a, wf, z0 + 0.08), fr.P(bc + a, wf, z0 + 0.08), 0.04, 0.04, BRONZE)
    for sg in (-1, 1):
        beam(TD, fr.P(bc + sg * a, WT, z0 + ht), fr.P(bc + sg * a, wf, z0 + ht), 0.05, 0.05, BRONZE)
    for k in range(9):
        s_ = bc - a + wd * k / 8
        box(TD, fr, s_ - 0.015, s_ + 0.015, wf - 0.015, wf + 0.015, z0, z0 + ht, BRONZE)


def column(mb, fr, sc, r, z0, z1, n=8):
    """engaged half column standing on the skin face (w = WT)"""
    ext_sw(mb, fr, [(sc + r * math.cos(math.pi * k / n), WT - 0.02 + r * math.sin(math.pi * k / n))
                    for k in range(n + 1)], z0, z1, STONE)


def capital(fr, sc, r, z0, z1):
    zm = z0 + 0.6 * (z1 - z0)
    box(TD, fr, sc - r - 0.06, sc + r + 0.06, WT, WT + r + 0.08, z0, zm, STONE)        # bell / acanthus
    box(TD, fr, sc - r - 0.16, sc + r + 0.16, WT, WT + r + 0.16, zm, z1, STONE)        # volutes + abacus


def base(fr, sc, r, z0):
    box(TD, fr, sc - r - 0.08, sc + r + 0.08, WT, WT + r + 0.1, z0, z0 + 0.25, STONE)


# ================================================================== the three street elevations
door_at = {}
for side, fr in FR.items():
    mb = B[f"FACADE_{side}"]
    L, s_start = LEN[side], S0[side]
    g_face = gmin_along(fr, 0.0, L)
    holes = []
    P = pairs(side)
    BC = bays(side)
    doors = DOORS[side]
    # ---- bays
    for k, bc in enumerate(BC):
        if k in doors:
            sill = doors[k]
            holes.append(H(bc - AR, bc + AR, sill, SPRING + AR, ("arch", AR)))
            door(fr, mb, bc, sill)
            door_at[side] = (bc, sill)
        else:
            holes.append(H(bc - AR, bc + AR, PED, SPRING + AR, ("arch", AR)))
            arched_window(fr, mb, bc, PED)
        # archivolt, keystone, imposts
        ring(TD, fr, bc, AR, AR + 0.2, SPRING, WT, WT + 0.08, STONE, 10)
        box(TD, fr, bc - 0.22, bc + 0.22, WT, WT + 0.16, SPRING + AR - 0.1, SPRING + AR + 0.5, STONE)
        for sg in (-1, 1):
            box(TD, fr, bc + sg * (AR + 0.1) - 0.12, bc + sg * (AR + 0.1) + 0.12, WT, WT + 0.1, SPRING - 0.25,
                SPRING, STONE)
        if k in doors and side == "SE":
            # carved cartouche over the main door with two reclining figures in the spandrels
            box(TD, fr, bc - 0.55, bc + 0.55, WT, WT + 0.3, 13.15, 14.25, STONE)
            box(TD, fr, bc - 0.35, bc + 0.35, WT + 0.3, WT + 0.4, 13.3, 14.1, STONE)
            for sg in (-1, 1):
                ext(TD, fr, [(bc + sg * 0.6, 13.3), (bc + sg * 1.62, 12.75), (bc + sg * 1.62, 13.5),
                             (bc + sg * 0.6, 14.25)], WT, WT + 0.22, STONE)
        else:
            for sg in (-1, 1):                                              # roundels in the spandrels
                disc(TD, fr, bc + sg * 1.2, 13.75, 0.32, WT, WT + 0.06, STONE)
                disc(TD, fr, bc + sg * 1.2, 13.75, 0.22, WT + 0.06, WT + 0.1, STONE, 8)
        # 2nd floor
        holes.append(H(bc - 0.8, bc + 0.8, *F2))
        sash(fr, bc, 1.6, *F2, mb)
        surround(fr, bc, 1.6, *F2, fw=0.14, proj=0.06, ears=False)
        balconette(fr, bc, F2[0])
        for sg in (-1, 1):                                                  # carved candelabra panels
            box(TD, fr, bc + sg * 1.15 - 0.2, bc + sg * 1.15 + 0.2, WT, WT + 0.05, F2[0] + 0.1, F2[1] - 0.05, STONE)
        # 3rd / 4th floors
        holes.append(H(bc - 0.75, bc + 0.75, *F3))
        sash(fr, bc, 1.5, *F3, mb)
        surround(fr, bc, 1.5, *F3)
        box(TD, fr, bc - 1.1, bc + 1.1, WT, WT + 0.26, F3[1] + 0.18, F3[1] + 0.42, STONE)     # hood cornice
        box(TD, fr, bc - 0.95, bc + 0.95, WT, WT + 0.14, F3[0] - 0.15, F3[0], STONE)          # sill
        holes.append(H(bc - 0.75, bc + 0.75, *F4))
        sash(fr, bc, 1.5, *F4, mb)
        surround(fr, bc, 1.5, *F4, ears=False)
        box(TD, fr, bc - 0.95, bc + 0.95, WT, WT + 0.16, F4[0] - 0.15, F4[0], STONE)
        # attic window
        holes.append(H(bc - 0.55, bc + 0.55, *ATTIC))
        sash(fr, bc, 1.1, *ATTIC, mb, transom=False)
        surround(fr, bc, 1.1, *ATTIC, fw=0.12, proj=0.05, ears=False)
    # ---- column pairs (lower order on pedestals, upper order on the stylobate band)
    for pc in P:
        box(mb, fr, pc - 0.95, pc + 0.95, WT - 0.02, WT + 0.48, min(g_face - 0.3, FL - 0.4), PED - 0.15, STONE)
        box(TD, fr, pc - 1.0, pc + 1.0, WT, WT + 0.56, PED - 0.15, PED, STONE)                 # pedestal cap
        box(mb, fr, pc - 0.84, pc + 0.84, WT - 0.02, WT + 0.4, BELT_TOP, PED_U, STONE)         # upper pedestal
        for sg in (-1, 1):
            c_l, c_u = pc + sg * D_L, pc + sg * D_U
            column(mb, fr, c_l, R_L, PED, CAP_L[0])
            base(fr, c_l, R_L, PED)
            capital(fr, c_l, R_L, *CAP_L)
            column(mb, fr, c_u, R_U, PED_U, CAP_U[0])
            base(fr, c_u, R_U, PED_U)
            capital(fr, c_u, R_U, *CAP_U)
        # garland panel in the attic frieze over each pair
        box(TD, fr, pc - 0.75, pc + 0.75, WT, WT + 0.07, ATTIC[0] - 0.05, ATTIC[1] + 0.1, STONE)
        ring(TD, fr, pc, 0.28, 0.4, (ATTIC[0] + ATTIC[1]) / 2 - 0.2, WT + 0.07, WT + 0.13, STONE, 6,
             math.pi, 2 * math.pi)                                                             # swag
    # corner piers: a flat pilaster strip on each face (SE wraps the corner)
    for s0, s1 in ((s_start - (0.1 if side == "SE" else 0.0), 1.05), (L - 1.05, L + (0.1 if side == "SE" else 0.0))):
        box(mb, fr, s0, s1, WT - 0.02, WT + 0.1, min(g_face - 0.3, FL - 0.4), CAP_L[1], STONE)
        box(mb, fr, s0, s1, WT - 0.02, WT + 0.1, BELT_TOP, CAP_U[1], STONE)
    # ---- skin
    skin(fr, [(s_start, g_face - 0.3), (L, g_face - 0.3), (L, Z_CB), (s_start, Z_CB)], holes, WT, STONE, mb)
    # ---- horizontal courses (side faces run from the corner, s = 0: the corner squares overlap the Fifth runs)
    e0, e1 = 0.0, L                                          # SE runs wrap the corners by their projection (run())
    door_spans = [(door_at[side][0] - AR - 0.2, door_at[side][0] + AR + 0.2)] if side in door_at else []

    def run(z0, z1, w1, mbx=mb, gaps=()):
        cuts = sorted(gaps)
        a = e0 - (w1 - WT if side == "SE" else 0.0)
        b = e1 + (w1 - WT if side == "SE" else 0.0)
        for g0, g1 in cuts:
            box(mbx, fr, a, g0, WT - 0.02, w1, z0, z1, STONE)
            a = g1
        box(mbx, fr, a, b, WT - 0.02, w1, z0, z1, STONE)

    run(PED - 0.15, PED, WT + 0.1, gaps=door_spans if door_at.get(side, (0, 99))[1] < PED else ())   # sill course
    run(CAP_L[1], ARCH_L, WT + 0.44)                         # lower architrave
    run(ARCH_L, FRIEZE_L, WT + 0.40)                         # frieze (inscription on Fifth)
    run(FRIEZE_L + 0.2, BELT_TOP, WT + 0.75)                 # belt cornice crown (lidar edge v 509.8)
    run(FRIEZE_L, FRIEZE_L + 0.2, WT + 0.55)                 # bed moulding
    run(BELT_TOP, BELT_TOP + 0.1, WT + 0.12)                 # stylobate band under the upper order
    run(CAP_U[1], ARCH_U, WT + 0.36)                         # upper architrave
    run(28.25, Z_CB, WT + 0.4, mbx=TD)                       # bed fillet under the main cornice
    # dentils (belt and main cornice) and modillions under the main cornice slab
    for k in range(int((e1 - e0) / 0.34)):
        s_ = e0 + 0.1 + k * 0.34
        box(TD, fr, s_, s_ + 0.17, WT + 0.4, WT + 0.62, FRIEZE_L - 0.12, FRIEZE_L + 0.02, STONE)
    for k in range(int((e1 - e0) / 0.3)):
        s_ = e0 + 0.08 + k * 0.3
        box(TD, fr, s_, s_ + 0.15, WT, WT + 0.3, 28.03, 28.25, STONE)
    for k in range(int((e1 - e0 + 1.2) / 0.62)):
        s_ = e0 - 0.6 + 0.2 + k * 0.62
        box(TD, fr, s_, s_ + 0.2, WT + 0.4, WT + 1.02, 28.12, Z_CB, STONE)
    door_at.setdefault(side, None)
    print(f"{side}: L {L} pitch {PITCH[side]:.3f} bays {len(BC)} grade min {g_face:.2f} door {door_at[side]}")


# ================================================================== the inscription (belt frieze, Fifth Ave)
fse = FR["SE"]
sb = MB()
box(sb, fse, 1.2, L_SE - 1.2, WT + 0.40, WT + 0.42, ARCH_L + 0.06, FRIEZE_L - 0.14, STONE)
sign = sb.mesh("SIGN_1", COLLS["TRIM_DETAIL"], {
    "text": "PITTSBVRGH ATHLETIC ASSOCIATION FOVNDED ANNO DOMINI MCMVIII",
    "cm_collide": 0})


# ================================================================== Fifth Ave: landing, stair, cheek blocks, planters
SE_ = B["FACADE_SE"]
DC, _ = door_at["SE"]                        # s of the main door (u -563.775)
N_R = 8
WIDE = 8.5                                   # half width of the three wide bottom steps (SV Oct 2024: about +-8-9 m)
NARROW = 1.65                                # half width of the upper flight between the cheek blocks (about 3.3 m)
CHEEK = 4.95                                 # cheek blocks run NARROW..CHEEK (about 3.3 m long)
G_FOOT = min(grade(*fse.uv(DC + t, WT + 3.6)) for t in (-WIDE + 0.3, -6.5, -3, 0, 3, 6.5, WIDE - 0.3))
RISE = (FL - G_FOOT) / N_R
TREAD = 0.33
LAND = 1.20
ZB = G_FOOT - 0.4
box(SE_, fse, DC - NARROW, DC + NARROW, WT - 0.02, WT + LAND, ZB, FL, STONE)                       # landing
for k in range(1, N_R):
    hw = NARROW if k <= 4 else WIDE
    box(SE_, fse, DC - hw, DC + hw, WT - 0.02, WT + LAND + k * TREAD, ZB, FL - k * RISE, STONE)   # treads
W_FOOT = WT + LAND + (N_R - 1) * TREAD       # stair foot (riser 8 drops to the sidewalk)
W_CHEEK = WT + LAND + 4 * TREAD
Z_W5 = FL - 5 * RISE                         # top tread of the wide flight
W_PL = W_FOOT


def lamp(s_, w_, z0):
    """lamp standard: iron base and post, cream globe"""
    box(TD, fse, s_ - 0.2, s_ + 0.2, w_ - 0.2, w_ + 0.2, z0, z0 + 0.33, BRONZE)
    box(TD, fse, s_ - 0.06, s_ + 0.06, w_ - 0.06, w_ + 0.06, z0 + 0.33, z0 + 2.48, BRONZE)
    disc(TD, Fr(fse.uv(s_, w_), fse.d, fse.n), 0.0, z0 + 2.68, 0.22, -0.2, 0.2, WHITE, 8)
    box(TD, fse, s_ - 0.15, s_ + 0.15, w_ - 0.15, w_ + 0.15, z0 + 2.48, z0 + 2.88, WHITE)


for sg in (-1, 1):
    # cheek blocks carrying the inner lamp standards
    box(SE_, fse, *sorted((DC + sg * NARROW, DC + sg * CHEEK)), WT - 0.02, W_CHEEK, ZB, FL + 0.12, STONE)
    box(TD, fse, *sorted((DC + sg * (NARROW - 0.05), DC + sg * (CHEEK + 0.05))), W_CHEEK - 0.05, W_CHEEK + 0.05,
        FL + 0.02, FL + 0.17, STONE)
    lamp(DC + sg * (NARROW + 0.45), W_CHEEK - 0.4, FL + 0.12)
    # planter between the cheek block and the end of the wide flight, its low front wall on the top wide tread
    a, b = sorted((DC + sg * CHEEK, DC + sg * WIDE))
    top = Z_W5 + 0.45
    box(SE_, fse, a, b, W_CHEEK - 0.3, W_CHEEK, ZB, top, STONE)
    box(TD, fse, a, b, W_CHEEK - 0.34, W_CHEEK + 0.04, top, top + 0.08, STONE)
    box(SE_, fse, a, b, WT - 0.02, W_CHEEK - 0.3, ZB, top - 0.12, MULCH)
# handrails (cm_collide 0): one down the centre, one at each outer end of the wide flight
s_r = DC
pa, pb = fse.P(s_r, WT + LAND, FL + 0.9), fse.P(s_r, W_FOOT, G_FOOT + RISE + 0.9)
beam(TD, pa, pb, 0.05, 0.05, BRONZE)
for w_ in (WT + LAND, W_FOOT - 0.1):
    zt = FL if w_ <= WT + LAND else G_FOOT + RISE
    box(TD, fse, s_r - 0.025, s_r + 0.025, w_ - 0.025, w_ + 0.025, zt, zt + 0.9, BRONZE)
for sg in (-1, 1):
    s_r = DC + sg * (WIDE - 0.3)
    w_a, w_b = W_CHEEK + 0.1, W_FOOT - 0.1
    beam(TD, fse.P(s_r, w_a, Z_W5 + 0.9), fse.P(s_r, w_b, G_FOOT + RISE + 0.9), 0.05, 0.05, BRONZE)
    for w_, zt in ((w_a, Z_W5), (w_b, G_FOOT + RISE)):
        box(TD, fse, s_r - 0.025, s_r + 0.025, w_ - 0.025, w_ + 0.025, zt, zt + 0.9, BRONZE)
# planters either side of the stair: stone front wall following the sidewalk, soil 0.12 under its coping;
# the outer lamp standards stand on the planter ends next to the stair (about +-9.5 m from the door)
for s0, s1 in ((0.0, DC - WIDE), (DC + WIDE, L_SE)):
    n_seg = max(1, int(round((s1 - s0) / 6.0)))
    for j in range(n_seg):
        a, b = s0 + (s1 - s0) * j / n_seg, s0 + (s1 - s0) * (j + 1) / n_seg
        g_ = max(grade(*fse.uv((a + b) / 2, W_PL + 0.3)), grade(*fse.uv(a, W_PL + 0.3)), grade(*fse.uv(b, W_PL + 0.3)))
        top = g_ + 0.75
        box(SE_, fse, a, b, W_PL - 0.3, W_PL, g_ - 0.4, top, STONE)
        box(TD, fse, a, b, W_PL - 0.34, W_PL + 0.04, top, top + 0.08, STONE)
        box(SE_, fse, a, b, WT - 0.02, W_PL - 0.3, g_ - 0.4, top - 0.12, MULCH)
        for s_l in (DC - WIDE - 1.0, DC + WIDE + 1.0):
            if a <= s_l <= b:
                lamp(s_l, W_PL - 0.15, top + 0.08)
for s_e in (-0.3, L_SE):                     # end walls at the building corners
    g_ = grade(*fse.uv(s_e + 0.15, W_PL))
    box(SE_, fse, s_e, s_e + 0.3, WT - 0.02, W_PL, g_ - 0.4, g_ + 0.75, STONE)


# ================================================================== Lytton Ave: side-door landing + balustrade, canopy
fne = FR["NE"]
NE_ = B["FACADE_NE"]
LC, _ = door_at["NE"]
LW = 2.0
g_l = min(grade(*fne.uv(LC + t, WT + w)) for t in (-2, 0, 2) for w in (0.2, LW))
box(NE_, fne, LC - 2.0, LC + 2.0, WT - 0.02, WT + LW, g_l - 0.4, LYT_SILL, STONE)                # landing
BAL = 0.95
# the balustrade lives in FACADE_NE (collides): balusters at 0.28 m leave 0.14 m gaps, narrower than the player,
# so the rail stops a walk without hiding the balusters behind a solid collider box (review fix)
for (sa, wa), (sb_, wb) in (((LC - 2.0, WT + LW), (LC + 1.2, WT + LW)), ((LC - 2.0, WT), (LC - 2.0, WT + LW))):
    beam(NE_, fne.P(sa, wa - 0.12, LYT_SILL + BAL - 0.08), fne.P(sb_, wb - 0.12, LYT_SILL + BAL - 0.08), 0.26, 0.16, STONE)
    beam(NE_, fne.P(sa, wa - 0.12, LYT_SILL + 0.08), fne.P(sb_, wb - 0.12, LYT_SILL + 0.08), 0.26, 0.16, STONE)
    nb = int(math.hypot(sb_ - sa, wb - wa) / 0.28)
    for k in range(nb + 1):
        t = k / max(nb, 1)
        s_, w_ = sa + (sb_ - sa) * t, wa - 0.12 + (wb - wa) * t
        box(NE_, fne, s_ - 0.07, s_ + 0.07, w_ - 0.07, w_ + 0.07, LYT_SILL + 0.16, LYT_SILL + BAL - 0.16, STONE)
for sg in (-1, 1):                           # balustrade end posts
    s_ = LC - 2.0 if sg < 0 else LC + 1.2
    box(NE_, fne, s_ - 0.17, s_ + 0.17, WT + LW - 0.29, WT + LW + 0.05, LYT_SILL, LYT_SILL + BAL + 0.05, STONE)
box(NE_, fne, LC - 2.17, LC - 1.83, WT, WT + 0.3, LYT_SILL, LYT_SILL + BAL + 0.05, STONE)
# dark metal canopy over the door on two tie rods, wall lanterns either side
zc = LYT_SILL + 2.75 + 0.3
box(TD, fne, LC - 1.45, LC + 1.45, WT, WT + 1.25, zc, zc + 0.22, BRONZE)
for sg in (-1, 1):
    beam(TD, fne.P(LC + sg * 1.3, WT + 1.15, zc + 0.2), fne.P(LC + sg * 1.3, WT, zc + 1.2), 0.04, 0.04, BRONZE)
    s_ = LC + sg * 1.85
    box(TD, fne, s_ - 0.04, s_ + 0.04, WT, WT + 0.3, LYT_SILL + 2.4, LYT_SILL + 2.46, BRONZE)
    box(TD, fne, s_ - 0.13, s_ + 0.13, WT + 0.18, WT + 0.44, LYT_SILL + 2.2, LYT_SILL + 2.6, WHITE)


# ================================================================== Bigelow Blvd: landing at the side door
fsw = FR["SW"]
SW_ = B["FACADE_SW"]
BCD, _ = door_at["SW"]
g_b = min(BIG_GRID)
box(SW_, fsw, BCD - BIG_HW, BCD + BIG_HW, WT - 0.02, WT + BIG_D, g_b - 0.4, BIG_SILL, STONE)
BIG_CLEAR = (round(BIG_SILL - max(BIG_GRID), 3), round(BIG_SILL - min(BIG_GRID), 3))   # landing top over the DEM


# ================================================================== roofs: hip caps, ridge-curb coping, penthouse windows
def G3(u, v, z):
    return P3(u, v, z)


bq = (E_SW + CORNICE_IN, E_NE - CORNICE_IN, E_SE + CORNICE_IN, E_NW - CORNICE_IN)
rq = (E_SW + HIP_IN, E_NE - HIP_IN, E_SE + HIP_IN, E_NW - HIP_IN)
for (ub, vb), (ur, vr) in (((bq[0], bq[2]), (rq[0], rq[2])), ((bq[1], bq[2]), (rq[1], rq[2])),
                           ((bq[1], bq[3]), (rq[1], rq[3])), ((bq[0], bq[3]), (rq[0], rq[3]))):
    beam(RD, G3(ub, vb, Z_CTOP + 0.08), G3(ur, vr, Z_RIDGE + 0.08), 0.3, 0.16, STONE)       # hip rolls
for (u0, v0), (u1, v1) in (((rq[0], rq[2]), (rq[1], rq[2])), ((rq[1], rq[2]), (rq[1], rq[3])),
                           ((rq[1], rq[3]), (rq[0], rq[3])), ((rq[0], rq[3]), (rq[0], rq[2]))):
    beam(RD, G3(u0, v0, Z_RIDGE + 0.06), G3(u1, v1, Z_RIDGE + 0.06), 0.34, 0.14, STONE)     # ridge-curb coping
# gutter / crown moulding lip on the cornice top edge
for (u0, v0), (u1, v1) in (((E_SW, E_SE), (E_NE, E_SE)), ((E_NE, E_SE), (E_NE, E_NW)), ((E_SW, E_NW), (E_SW, E_SE))):
    du, dv = u1 - u0, v1 - v0
    Ln = math.hypot(du, dv)
    nu, nv = dv / Ln, -du / Ln                # outward (CCW ring SE -> NE -> NW, and SW reversed below)
    if (u0, v0) == (E_SW, E_NW):
        nu, nv = -1.0, 0.0
    beam(RD, G3(u0 - 0.15 * nu + 0.1 * du / Ln, v0 - 0.15 * nv + 0.1 * dv / Ln, Z_CTOP + 0.08),
         G3(u1 - 0.15 * nu - 0.1 * du / Ln, v1 - 0.15 * nv - 0.1 * dv / Ln, Z_CTOP + 0.08), 0.3, 0.16, STONE)
# penthouse + stair heads: punched windows (glass + frame panels on the massing faces)
PH = NS["PH"]
fph = Fr((PH[0], PH[2]), (1.0, 0.0), (0.0, -1.0))          # penthouse SE face, s = u - u0
for u in (-575.2, -572.6, -570.0, -553.6):
    s_ = u - PH[0]
    box(RF, fph, s_ - 0.55, s_ + 0.55, 0.0, 0.04, 37.6, 39.3, GLASS)
    box(RF, fph, s_ - 0.65, s_ + 0.65, 0.0, 0.08, 37.45, 37.6, STONE)
fpn = Fr((PH[1], PH[3]), (-1.0, 0.0), (0.0, 1.0))          # penthouse NW face (above the rear wing at 36.1)
for k in range(8):
    s_ = 1.6 + k * 3.2
    box(RF, fpn, s_ - 0.55, s_ + 0.55, 0.0, 0.04, 37.6, 39.3, GLASS)

# roof-deck skylights (Google 3D heading 316, review fix): glazed ridge tops on the two west units, and a low
# glazed hip at the east end of the deck where the lidar has glass-like gaps and frame returns at 34.1-34.8
def ridge_glass(u0, u1, v0, v1, z0, rise, inset=0.08):
    u0, u1, v0, v1 = u0 + inset, u1 - inset, v0 + inset, v1 - inset
    if (u1 - u0) >= (v1 - v0):
        h = (v1 - v0) / 2
        r0, r1 = (u0 + h, (v0 + v1) / 2), (u1 - h, (v0 + v1) / 2)
    else:
        h = (u1 - u0) / 2
        r0, r1 = ((u0 + u1) / 2, v0 + h), ((u0 + u1) / 2, v1 - h)
    pts = [P3(u0, v0, z0), P3(u1, v0, z0), P3(u1, v1, z0), P3(u0, v1, z0), P3(*r0, z0 + rise), P3(*r1, z0 + rise)]
    if (u1 - u0) >= (v1 - v0):
        faces = [[0, 1, 2, 3], [0, 1, 5, 4], [3, 2, 5, 4], [0, 3, 4], [1, 2, 5]]
    else:
        faces = [[0, 1, 2, 3], [0, 3, 5, 4], [1, 2, 5, 4], [0, 1, 4], [3, 2, 5]]
    RF.solid(pts, faces, GLASS)


ridge_glass(-575.60, -570.40, 519.40, 524.30, 35.90 - 0.01, 0.35)          # over M_RoofUnit_C
ridge_glass(-570.20, -567.40, 522.70, 526.20, 35.80 - 0.01, 0.35)          # over M_RoofUnit_D
Z_DECK = NS["Z_DECK"]
fsk = Fr((-545.0, 519.0), (1.0, 0.0), (0.0, 1.0))                          # east skylight: metal curb + glass hip
box(RF, fsk, 0.0, 2.0, 0.0, 6.5, Z_DECK - 0.05, Z_DECK + 0.3, "MAT_MetalPanel")
ridge_glass(-545.0, -543.0, 519.0, 525.5, Z_DECK + 0.3 - 0.01, 0.5, inset=0.06)

for (u0, u1, v0, top) in ((-562.10, -555.90, 520.80, 40.90),):                             # front stair head
    fh = Fr((u0, v0), (1.0, 0.0), (0.0, -1.0))
    for s_ in (1.6, 4.6):
        box(RF, fh, s_ - 0.5, s_ + 0.5, 0.0, 0.04, 37.3, 38.9, GLASS)


# ================================================================== build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "ROOF_DETAIL"}
for k, mb in B.items():
    mb.mesh(f"{PARENT}_{k}", COLLS[k])
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0
    for o in COLLS[k].objects:
        o["cm_collide"] = 0

# box UVs (1 unit = 1 m, world axes) on the massing volumes too: massing.py builds them without a UV layer
for o in bpy.data.collections[f"{PARENT}_MASSING"].all_objects:
    if o.type != "MESH":
        continue
    me, M = o.data, o.matrix_world
    uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    R = M.to_3x3()
    for p in me.polygons:
        n = R @ p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = M @ me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print(f"FACADES: model triangles {tris}; main stair {N_R} risers of {RISE:.3f} from {FL} to foot grade {G_FOOT:.2f} "
      f"(foot v {510.55 - (W_FOOT - WT):.2f}); doors {door_at}; Lytton landing grade min {g_l:.2f}; "
      f"Bigelow landing grade {g_b:.2f}..{max(BIG_GRID):.2f}, sill {BIG_SILL}, landing over DEM {BIG_CLEAR}; "
      f"deck ridge quad u {rq[0]:.2f}..{rq[1]:.2f} v {rq[2]:.2f}..{rq[3]:.2f}")
bpy.ops.wm.save_mainfile()

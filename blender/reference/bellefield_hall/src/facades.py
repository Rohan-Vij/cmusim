"""Bellefield Hall (Pitt, 315 S Bellefield Ave) PASS 2: facades + roofs. Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/bellefield_hall.blend \
        --python blender/reference/bellefield_hall/src/facades.py

1. re-runs massing.py in-process (no save), so the massing is always fresh (the massing walls are the wall planes),
2. rebuilds BELLEFIELD_HALL_FACADE_{W,S,E,N}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL,
3. box UVs (1 unit = 1 m), saves.

Plan frame from massing.py (TH = 5.7 deg; u E along Filmore St, v N; the west front is skewed 13 deg to follow
S Bellefield Ave).  Every wall is a local frame (s along the wall, w outward from the massing wall plane, z up).

The elevations are a skin built proud of the massing walls, so every opening is a real reveal:
  - limestone base (high basement) w 0..0.25 from below grade to the water table (9.8), basement windows;
  - Flemish-bond brick skin w 0..0.2 from 9.8 to the architrave (20.35) with the window holes;
  - stone water-table cap, string course (18.1-18.35) and the cornice (architrave, dentils, bed mould, cove)
    are mitred rings round the plan, the cove meeting the massing's 1.2 m eave at the 21.4 soffit;
  - top floor: an attic frieze of small windows alternating with brick panels framed in stone with diamond inlays.
West (main) front: 3 bays each side of the great round-arched rusticated limestone portal (the cartouche on the
keystone reaches the string course), glazed arch with bronze frames over 4 glass doors, Yellin lanterns,
landing + 2 steps and the level approach walk with its rail along the facade to the north.
East (S Dithridge St): the concert-hall front: 5 two-storey round-arched windows in arched brick recesses,
rectangular end-bay windows with oculi above.  South (Filmore St): 10 bays, the stair bay with its arched
recess, the wide east bay and the service door.  North (Winthrop St): 12 regular bays (not seen; assumed).

Imagery (reference only, nothing saved or traced): Google Street View Dec 2024 (W front head-on and from the
SW corner), Nov 2024 (S front, S front east end, E front head-on) and Nov 2020 (SE corner); scaled with the
lidar heights (gutter 22.1, grade per the DEM).  No Street View on Winthrop St.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/bellefield_hall/src"
PARENT = "BELLEFIELD_HALL"

# ---- fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
W_WALL = NS["W_WALL"]
S_WALL, N_WALL, E_WALL = NS["S_WALL"], NS["N_WALL"], NS["E_WALL"]
SOFFIT, GUTTER, CAP, LIFT = NS["SOFFIT"], NS["GUTTER"], NS["CAP"], NS["LIFT"]
OUTER = NS["OUTER"]
TOPS = NS["TOPS"]
dem = NS["dem"]
DZ = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def grade(u, v):
    """bilinear lidar ground (REF_terrain source) at plan point (u, v)"""
    x, y = W(u, v)
    fi, fj = (x - dem["x0"]) / dem["cell"], (y - dem["y0"]) / dem["cell"]
    i0, j0 = int(math.floor(fi)), int(math.floor(fj))
    a, b = fi - i0, fj - j0
    return float(DZ[j0, i0] * (1 - a) * (1 - b) + DZ[j0, i0 + 1] * a * (1 - b) + DZ[j0 + 1, i0] * (1 - a) * b
                 + DZ[j0 + 1, i0 + 1] * a * b)


# ------------------------------------------------------------------ materials (8 max: the pack's mesh budget)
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


BRICK, TILE = "MAT_BrickRed", "MAT_RoofTileRed"
LIME, GLASS, WHITE, BRONZE = "MAT_Limestone", "MAT_Glass", "MAT_TrimWhite", "MAT_DarkBronze"
mat(LIME, (0.76, 0.72, 0.63), 0.8)                          # limestone base, portal, trim (shared values)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)       # dark sash glass (shared values)
mat(WHITE, (0.86, 0.85, 0.81), 0.6)                         # white painted window frames, louvre panels
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                   # portal frames + doors, lanterns, railings (shared)


# ------------------------------------------------------------------ geometry builder
class Fr:
    """wall frame: origin (u, v), unit direction d along the wall, outward normal n = (dv, -du)"""

    def __init__(s, p0, p1=None, d=None):
        if d is None:
            du, dv = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(du, dv)
            d = (du / L, dv / L)
            s.L = L
        s.o, s.d, s.n = p0, d, (d[1], -d[0])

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
    pts = [fr.P(a, w0, z) for a, z in poly_sz] + [fr.P(a, w1, z) for a, z in poly_sz]
    mb.solid(pts, prism_faces(len(poly_sz)), m)


def ext_wz(mb, fr, poly_wz, s0, s1, m):
    """convex polygon in (w, z) extruded along the wall from s0 to s1"""
    pts = [fr.P(s0, w, z) for w, z in poly_wz] + [fr.P(s1, w, z) for w, z in poly_wz]
    mb.solid(pts, prism_faces(len(poly_wz)), m)


def box(mb, fr, s0, s1, w0, w1, z0, z1, m):
    if s1 - s0 > 1e-4 and w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
        ext(mb, fr, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], w0, w1, m)


def cellbox(mb, fr, sa0, sa1, sb0, sb1, w0, w1, z0, z1, m):
    """box whose s ends may differ at w0 (sa0, sb0) and w1 (sa1, sb1): mitred skin ends"""
    if z1 - z0 < 1e-4 or w1 - w0 < 1e-4:
        return
    pts = [fr.P(sa0, w0, z0), fr.P(sb0, w0, z0), fr.P(sb0, w0, z1), fr.P(sa0, w0, z1),
           fr.P(sa1, w1, z0), fr.P(sb1, w1, z0), fr.P(sb1, w1, z1), fr.P(sa1, w1, z1)]
    mb.solid(pts, prism_faces(4), m)


def semi(sc, r, zs, n):
    """semicircle from (sc - r, zs) over (sc, zs + r) to (sc + r, zs): n + 1 points"""
    return [(sc - r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def arch_poly(sc, r, z0, zs, n):
    return [(sc - r, z0), (sc + r, z0)] + list(reversed(semi(sc, r, zs, n)))


def ring(mb, fr, sc, r0, r1, zs, w0, w1, m, n=10, a0=0.0, a1=math.pi):
    """annular arch segment(s) between radii r0 and r1 (angles a0..a1, measured from +s)"""
    for k in range(n):
        t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        ext(mb, fr, [(sc + r0 * math.cos(t0), zs + r0 * math.sin(t0)), (sc + r1 * math.cos(t0), zs + r1 * math.sin(t0)),
                     (sc + r1 * math.cos(t1), zs + r1 * math.sin(t1)), (sc + r0 * math.cos(t1), zs + r0 * math.sin(t1))],
            w0, w1, m)


def disc(mb, fr, sc, zc, r, w0, w1, m, n=12):
    ext(mb, fr, [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)],
        w0, w1, m)


def beam(mb, p0, p1, wd, ht, m, up=(0.0, 0.0, 1.0)):
    """box of section wd x ht along the world segment p0 -> p1 (centred on it)"""
    a, b = np.array(p0, float), np.array(p1, float)
    t = (b - a) / np.linalg.norm(b - a)
    side = np.cross(t, np.array(up))
    side /= np.linalg.norm(side)
    upv = np.cross(side, t)
    pts = []
    for e in (a, b):
        for ss, uu in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append(tuple(e + side * ss * wd / 2 + upv * uu * ht / 2))
    mb.solid(pts, [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], m)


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


COLLS = {k: coll_of(f"{PARENT}_{k}") for k in
         ("FACADE_W", "FACADE_S", "FACADE_E", "FACADE_N", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL")}
B = {k: MB() for k in COLLS}
WD, TD = B["WINDOW_DETAIL"], B["TRIM_DETAIL"]

# ------------------------------------------------------------------ plan + wall frames
CORN = [(W_WALL(S_WALL), S_WALL), (E_WALL, S_WALL), (E_WALL, N_WALL), (W_WALL(N_WALL), N_WALL)]   # SW SE NE NW (CCW)
FR = [Fr(CORN[i], CORN[(i + 1) % 4]) for i in range(4)]       # 0 S (from SW), 1 E (from SE), 2 N (from NE), 3 W (from NW)
SIDE = {"S": 0, "E": 1, "N": 2, "W": 3}


def off_corner(k, w):
    """corner k of the wall polygon pushed out by w along both adjacent walls (mitre)"""
    n1, n2 = FR[(k - 1) % 4].n, FR[k].n
    dot = n1[0] * n2[0] + n1[1] * n2[1]
    f = w / (1.0 + dot)
    return (CORN[k][0] + f * (n1[0] + n2[0]), CORN[k][1] + f * (n1[1] + n2[1]))


def s_on(i, p):
    fr = FR[i]
    return (p[0] - fr.o[0]) * fr.d[0] + (p[1] - fr.o[1]) * fr.d[1]


def s_ends(i, w):
    """s of the mitred wall ends at offset w"""
    return s_on(i, off_corner(i, w)), s_on(i, off_corner((i + 1) % 4, w))


def grade_s(i, s, w=0.5):
    return grade(*FR[i].uv(s, w))


def band(profile_wz, m, mb_of, gaps=None):
    """mitred ring round the plan: the convex (w, z) profile swept along every wall; gaps {wall: [(s0, s1)]}"""
    gaps = gaps or {}
    for i in range(4):
        fr = FR[i]
        segs = [(None, None)]
        for g0, g1 in sorted(gaps.get(i, [])):
            segs[-1] = (segs[-1][0], g0)
            segs.append((g1, None))
        for sa, sb in segs:
            pts = []
            for end, sfix in ((0, sa), (1, sb)):
                for w, z in profile_wz:
                    if sfix is None:
                        s = s_ends(i, w)[end]
                    else:
                        s = sfix
                    pts.append(fr.P(s, w, z))
            mb_of(i).solid(pts, prism_faces(len(profile_wz)), m)


def fac(i):
    return B["FACADE_" + "SENW"[i]]


# ------------------------------------------------------------------ levels (z, NAVD88 - 272 frame)
WT = 9.80            # water table: top of the limestone base (level all round; E front base 2.5 m, SW corner 4.7 m)
STR0, STR1 = 18.10, 18.35        # string course under the attic frieze
ARC = 20.35          # architrave / bottom of the cornice
F1 = (10.10, 13.55)  # first-floor windows (W front, scaled from the head-on view)
F2 = (15.30, 17.00)  # second-floor windows
F3 = (18.65, 19.95)  # attic frieze windows and panels
BW1 = 8.65           # basement window heads
SKIN_B, SKIN_S = 0.20, 0.25      # brick skin and stone base depth (w)


# ------------------------------------------------------------------ skin with openings
def skin(i, zb, zt, wt, holes, m, mb=None):
    """wall i covered from zb to zt, w 0..wt, except holes [(s0, s1, z0, z1, kind)], kind None | ('arch', r) |
    ('circle', r): arch = semicircular head of radius r = (s1 - s0) / 2 ending at z1; circle = round hole"""
    mb = mb or fac(i)
    fr = FR[i]
    L = fr.L
    rects = []
    for s0, s1, z0, z1, kind in holes:
        z0c, z1c = max(z0, zb), min(z1, zt)
        if z1c > z0c:
            rects.append((s0, s1, z0c, z1c))
    ss = sorted({0.0, L} | {v for r in rects for v in (r[0], r[1]) if 0.0 < v < L})
    zz = sorted({zb, zt} | {v for r in rects for v in (r[2], r[3]) if zb < v < zt})
    sa0, sb0 = s_ends(i, 0.0)
    sa1, sb1 = s_ends(i, wt)
    for j in range(len(zz) - 1):
        z0, z1 = zz[j], zz[j + 1]
        zm = (z0 + z1) / 2
        run = None
        cells = []
        for k in range(len(ss) - 1):
            sm = (ss[k] + ss[k + 1]) / 2
            covered = any(r[0] < sm < r[1] and r[2] < zm < r[3] for r in rects)
            if not covered:
                run = (run[0], k + 1) if run is not None else (k, k + 1)
            elif run is not None:
                cells.append(run)
                run = None
        if run is not None:
            cells.append(run)
        for k0, k1 in cells:
            a0, a1 = (sa0, sa1) if k0 == 0 else (ss[k0], ss[k0])
            b0, b1 = (sb0, sb1) if k1 == len(ss) - 1 else (ss[k1], ss[k1])
            cellbox(mb, fr, a0, a1, b0, b1, 0.0, wt, z0, z1, m)
    # infill between round heads / round holes and their bounding rectangles
    for s0, s1, z0, z1, kind in holes:
        if not kind:
            continue
        r = kind[1]
        sc = (s0 + s1) / 2
        n = 10
        if kind[0] == "arch":
            zs = z1 - r
            pts = semi(sc, r, zs, n)
            for k in range(n):
                (sa, za), (sb, zb_) = pts[k], pts[k + 1]
                ext(mb, fr, [(sa, za), (sb, zb_), (sb, z1), (sa, z1)], 0.0, wt, m)
        else:
            zc = (z0 + z1) / 2
            for sgn, zlim in ((1, z1), (-1, z0)):
                pts = semi(sc, r, zc, n)
                pts = [(a, zc + sgn * (b - zc)) for a, b in pts]
                for k in range(n):
                    (sa, za), (sb, zb_) = pts[k], pts[k + 1]
                    ext(mb, fr, [(sa, za), (sb, zb_), (sb, zlim), (sa, zlim)], 0.0, wt, m)


# ------------------------------------------------------------------ windows
def sash(fr, sc, wd, z0, z1, cols=2, rows=(), frame=0.08, bar=0.05, glass_mb=None, head=None):
    """glass on the massing wall plane + white frame, mullions, rails; head = ('arch', r) for a round head"""
    gmb = glass_mb or fac(FR.index(fr))
    a = wd / 2
    if head:
        r = head[1]
        zs = z1 - r
        ext(gmb, fr, arch_poly(sc, a, z0, zs, 10), 0.0, 0.03, GLASS)
        ring(WD, fr, sc, a - frame, a, zs, 0.03, 0.1, WHITE, 10)
        box(WD, fr, sc - a, sc - a + frame, 0.03, 0.1, z0, zs, WHITE)
        box(WD, fr, sc + a - frame, sc + a, 0.03, 0.1, z0, zs, WHITE)
        box(WD, fr, sc - a, sc + a, 0.03, 0.1, z0, z0 + frame, WHITE)
        zt = zs
    else:
        ext(gmb, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], 0.0, 0.03, GLASS)
        box(WD, fr, sc - a, sc - a + frame, 0.03, 0.1, z0, z1, WHITE)
        box(WD, fr, sc + a - frame, sc + a, 0.03, 0.1, z0, z1, WHITE)
        box(WD, fr, sc - a, sc + a, 0.03, 0.1, z0, z0 + frame, WHITE)
        box(WD, fr, sc - a, sc + a, 0.03, 0.1, z1 - frame, z1, WHITE)
        zt = z1
    for c in range(1, cols):
        s_c = sc - a + wd * c / cols
        z_top = zt + math.sqrt(max(a * a - (s_c - sc) ** 2, 0.0)) - 0.02 if head else z1 - 0.02
        box(WD, fr, s_c - bar / 2, s_c + bar / 2, 0.03, 0.09, z0, z_top, WHITE)
    for zr in rows:
        box(WD, fr, sc - a, sc + a, 0.03, 0.09, zr - bar / 2, zr + bar / 2, WHITE)


def sill(mb, fr, sc, wd, z0, proj=0.32):
    box(mb, fr, sc - wd / 2 - 0.1, sc + wd / 2 + 0.1, 0.0, proj, z0 - 0.14, z0, LIME)


def guard(fr, sc, wd, z0):
    """low black iron guard rail standing on a 1st-floor sill: 2 bars + posts every ~0.5 m (non-colliding detail)"""
    a = wd / 2
    w0, w1 = 0.22, 0.25
    for zb in (z0 + 0.12, z0 + 0.55):
        box(TD, fr, sc - a, sc + a, w0, w1, zb - 0.02, zb + 0.02, BRONZE)
    n = max(2, int(round(wd / 0.5)))
    for k in range(n + 1):
        s_k = sc - a + 0.02 + (wd - 0.04) * k / n
        box(TD, fr, s_k - 0.015, s_k + 0.015, w0 + 0.005, w1 - 0.005, z0, z0 + 0.57, BRONZE)


def keystone(mb, fr, sc, z1, w0=0.0, w1=0.30, h=0.55, b=0.20, t=0.28):
    ext(mb, fr, [(sc - b, z1), (sc + b, z1), (sc + t, z1 + h), (sc - t, z1 + h)], w0, w1, LIME)


def louvre(fr, sc, wd, z0, z1, m=WHITE):
    """louvre panel: white AC grilles in the window heads, dark bronze vents in the basement"""
    a = wd / 2
    box(WD, fr, sc - a, sc + a, 0.03, 0.06, z0, z1, m)
    for zz in np.arange(z0 + 0.08, z1 - 0.04, 0.12):
        ext_wz(WD, fr, [(0.06, zz), (0.12, zz + 0.02), (0.06, zz + 0.07)], sc - a + 0.05, sc + a - 0.05, m)


def frieze_panel(mb, fr, sc, wd=2.1, z0=F3[0], z1=F3[1], w=SKIN_B):
    """brick panel framed in stone (the attic frieze between the small windows)"""
    a, f = wd / 2, 0.09
    box(mb, fr, sc - a, sc + a, w, w + 0.04, z0, z0 + f, LIME)
    box(mb, fr, sc - a, sc + a, w, w + 0.04, z1 - f, z1, LIME)
    box(mb, fr, sc - a, sc - a + f, w, w + 0.04, z0 + f, z1 - f, LIME)
    box(mb, fr, sc + a - f, sc + a, w, w + 0.04, z0 + f, z1 - f, LIME)
    # the real panels are brick laid in a darker diaper pattern: read from the street as a plain brick panel in the
    # stone frame, so no stone lozenges (review defect 5)


def basement_window(i, sc, wd, z0, z1, kind="glass"):
    fr = FR[i]
    if kind == "louvre":
        louvre(fr, sc, wd, z0, z1, BRONZE)
        ext(fac(i), fr, [(sc - wd / 2, z0), (sc + wd / 2, z0), (sc + wd / 2, z1), (sc - wd / 2, z1)], 0.0, 0.03, GLASS)
    else:
        sash(fr, sc, wd, z0, z1, cols=2)
        if kind == "grille":
            for k in range(1, 8):
                s_k = sc - wd / 2 + wd * k / 8
                box(WD, fr, s_k - 0.015, s_k + 0.015, 0.12, 0.15, z0, z1, BRONZE)


def bwin_z(i, sc, z1=BW1, h=1.45):
    """basement window sill: 1.45 m below the head, but at least 0.35 m above the lidar grade"""
    return max(z1 - h, grade_s(i, sc) + 0.35)


# ================================================================== WEST front (S Bellefield Ave): main entrance
iW = SIDE["W"]
frW = FR[iW]
LW = frW.L                       # 44.77 (s from the NW corner)
SCW = LW / 2                     # portal axis (v 88.15)
P_RI, P_RO, P_ZS = 2.4, 4.2, 13.64          # portal intrados / extrados radius, springing (extrados top 17.84)
Z_LAND = 5.95                    # entrance landing / door sill (DEM 5.88 at the wall, sidewalk 5.6 at 3 m)
LAND_W, STEP_W = 1.55, 0.36
W_LOW = [SCW + t for t in (-18.2, -13.0, -7.8, 7.8, 13.0, 18.2)]      # bays of the 1st / 2nd floors + basement
W_ATTIC = [SCW + t for t in (-18.2, -13.0, -7.8, -2.6, 2.6, 7.8, 13.0, 18.2)]
W_PANEL = [SCW + t for t in (-20.8, -15.6, -10.4, -5.2, 5.2, 10.4, 15.6, 20.8)]

# ================================================================== SOUTH (Filmore St)
iS = SIDE["S"]
LS = FR[iS].L                    # 55.16 (s from the SW corner)
S_BAY = [5.3 + 5.0 * k for k in range(10)]          # 5.0 m module (Google 3D head-on; stair bay s 40.3, door 35.3)
S_STAIR, S_WIDE, S_DOOR = 7, 9, 6
# ================================================================== EAST (S Dithridge St): concert-hall front
iE = SIDE["E"]
LE = FR[iE].L                    # 43.6 (s from the SE corner)
E_ARCH = [LE / 2 + k * 5.14 for k in (-2, -1, 0, 1, 2)]
E_END = [LE / 2 - 16.5, LE / 2 + 16.5]
E_PANEL = [LE / 2 + t for t in (-17.0, -13.6, -7.71, -2.57, 2.57, 7.71, 13.6, 17.0)]
EA_W, EA_Z0, EA_ZS = 2.5, 12.05, 14.5          # arched window width, sill, springing (apex 15.75)
ER_R = 1.8                                      # arched brick recess radius (apex 16.3)
# ================================================================== NORTH (Winthrop St): not seen, regular bays
iN = SIDE["N"]
LN = FR[iN].L                    # 65.27 (s from the NE corner)
N_BAY = [LN / 2 + (k - 5.5) * 5.0 for k in range(12)]   # same 5.0 m module as the south front, 5.1 m margins

# ------------------------------------------------------------------ holes per wall: (s0, s1, z0, z1, kind)
HB = {i: [] for i in range(4)}   # brick skin holes
HS = {i: [] for i in range(4)}   # stone base holes


def rect_hole(i, sc, wd, z0, z1, stone=False, kind=None):
    (HS if stone else HB)[i].append((sc - wd / 2, sc + wd / 2, z0, z1, kind))


# west
for sc in W_LOW:
    rect_hole(iW, sc, 1.7, *F1)
    rect_hole(iW, sc, 1.6, *F2)
    rect_hole(iW, sc, 1.5, bwin_z(iW, sc), BW1, stone=True)
for sc in W_ATTIC:
    rect_hole(iW, sc, 1.4, *F3)
HB[iW].append((SCW - P_RO, SCW + P_RO, WT, P_ZS + P_RO, ("arch", P_RO)))      # the portal (stone surround fills it)
HS[iW].append((SCW - P_RI, SCW + P_RI, 0.0, WT + 1.0, None))                 # doorway through the base
# south
for k, sc in enumerate(S_BAY):
    if k == S_STAIR:
        rect_hole(iS, sc, 1.1, 10.2, 13.4)
        HB[iS].append((sc - 1.0, sc + 1.0, 14.3, 17.6, ("arch", 1.0)))
    elif k == S_WIDE:
        rect_hole(iS, sc, 3.0, 10.2, 13.75)
        rect_hole(iS, sc, 2.6, *F2)
    else:
        rect_hole(iS, sc, 2.2, 10.2, 13.75)
        rect_hole(iS, sc, 1.8, *F2)
    rect_hole(iS, sc, 1.4, *F3)
    if k == S_DOOR:
        g = grade_s(iS, sc)
        rect_hole(iS, sc, 1.15, g + 0.02, g + 2.45, stone=True)
    else:
        wd = 2.6 if k == S_WIDE else 1.6
        rect_hole(iS, sc, wd, bwin_z(iS, sc, h=1.3), BW1, stone=True)
# east
for sc in E_ARCH:
    HB[iE].append((sc - ER_R, sc + ER_R, WT, EA_ZS + ER_R, ("arch", ER_R)))
    rect_hole(iE, sc, 1.5, bwin_z(iE, sc, h=1.0), BW1, stone=True)
for sc in E_END:
    rect_hole(iE, sc, 2.3, WT, 14.45)
    HB[iE].append((sc - 1.0, sc + 1.0, 15.6, 17.6, ("circle", 1.0)))
    rect_hole(iE, sc, 1.2, bwin_z(iE, sc, h=1.0), BW1, stone=True)
for sc in E_ARCH:
    rect_hole(iE, sc, 1.4, *F3)
# north
for sc in N_BAY:
    rect_hole(iN, sc, 2.2, 10.2, 13.75)
    rect_hole(iN, sc, 1.8, *F2)
    rect_hole(iN, sc, 1.4, *F3)
    rect_hole(iN, sc, 1.6, bwin_z(iN, sc, h=1.3), BW1, stone=True)

# ------------------------------------------------------------------ skins
for i in range(4):
    gmin = min(grade_s(i, s, 0.5) for s in np.linspace(0, FR[i].L, 40))
    skin(i, gmin - 0.4, WT, SKIN_S, HS[i], LIME)
    skin(i, WT, ARC, SKIN_B, HB[i], BRICK)

# ------------------------------------------------------------------ bands: water table, string course, cornice
P_GAP = {iW: [(SCW - P_RO, SCW + P_RO)]}
band([(0.0, WT - 0.22), (0.34, WT - 0.22), (0.34, WT - 0.08), (0.27, WT + 0.04), (0.0, WT + 0.04)], LIME, fac, P_GAP)
band([(0.0, STR0), (0.30, STR0), (0.30, STR1 - 0.06), (0.26, STR1), (0.0, STR1)], LIME, fac)
band([(0.0, ARC), (0.30, ARC), (0.30, ARC + 0.22), (0.0, ARC + 0.22)], LIME, fac)                      # architrave
band([(0.0, ARC + 0.22), (0.26, ARC + 0.22), (0.26, ARC + 0.52), (0.0, ARC + 0.52)], LIME, fac)        # dentil backing
band([(0.0, ARC + 0.52), (0.50, ARC + 0.52), (0.56, ARC + 0.62), (0.56, ARC + 0.70), (0.0, ARC + 0.70)], LIME, fac)
band([(0.0, ARC + 0.70), (0.56, ARC + 0.70), (1.20, SOFFIT - 0.08), (1.20, SOFFIT), (0.0, SOFFIT)], LIME, fac)   # cove
band([(1.19, SOFFIT - 0.02), (1.27, SOFFIT - 0.02), (1.27, GUTTER + 0.02), (1.19, GUTTER + 0.02)], LIME,
     lambda i: B["ROOFS"])                                                                             # crown / gutter face
for i in range(4):                                                                                     # dentils
    sa, sb = s_ends(i, 0.4)
    for s in np.arange(sa + 0.25, sb - 0.2, 0.34):
        box(TD, FR[i], s - 0.08, s + 0.08, 0.26, 0.42, ARC + 0.26, ARC + 0.50, LIME)

# ================================================================== WEST front details
for sc in W_LOW:
    sash(frW, sc, 1.7, *F1, cols=2, rows=(12.35,))
    sill(fac(iW), frW, sc, 1.7, F1[0])
    keystone(fac(iW), frW, sc, F1[1], 0.0, SKIN_B + 0.1)
    if abs(sc - (SCW - 7.8)) < 0.01:                                   # louvre panel, not a window (review)
        louvre(frW, sc, 1.6, *F2, WHITE)
    else:
        sash(frW, sc, 1.6, *F2, cols=2, rows=(16.2,))
    sill(fac(iW), frW, sc, 1.6, F2[0])
    z0 = bwin_z(iW, sc)
    basement_window(iW, sc, 1.5, z0, BW1)
    sill(fac(iW), frW, sc, 1.5, z0, 0.34)
for sc in W_ATTIC:
    sash(frW, sc, 1.4, *F3, cols=2)
for sc in W_PANEL:
    frieze_panel(fac(iW), frW, sc)

# ---- the portal: rusticated limestone jambs + voussoirs, moulded architrave, keystone cartouche
FP = fac(iW)
PW0, PW1 = 0.0, 0.42             # surround projects 0.42 from the massing wall (0.22 proud of the brick)
box(FP, frW, SCW - P_RO, SCW - P_RI, PW0, PW1 - 0.06, Z_LAND, P_ZS, LIME)          # backing (the joints read dark)
box(FP, frW, SCW + P_RI, SCW + P_RO, PW0, PW1 - 0.06, Z_LAND, P_ZS, LIME)
ring(FP, frW, SCW, P_RI, P_RO, P_ZS, PW0, PW1 - 0.06, LIME, 12)
crs = np.linspace(Z_LAND + 0.25, P_ZS, 14)                                         # jamb courses
for z0, z1 in zip(crs[:-1], crs[1:]):
    for sgn in (-1, 1):
        a, b = sorted((SCW + sgn * (P_RI + 0.22), SCW + sgn * (P_RO - 0.02)))
        box(TD, frW, a, b, PW1 - 0.06, PW1, z0 + 0.025, z1 - 0.025, LIME)
for sgn in (-1, 1):                                                               # plinth course (jambs only)
    a, b = sorted((SCW + sgn * P_RI, SCW + sgn * (P_RO + 0.05)))
    box(FP, frW, a, b, 0.0, PW1 + 0.02, Z_LAND, Z_LAND + 0.25, LIME)
NV = 17                                                                           # voussoirs (the middle one = keystone)
for k in range(NV):
    t0, t1 = math.pi * k / NV + 0.012, math.pi * (k + 1) / NV - 0.012
    r_out = P_RO + (0.25 if k == NV // 2 else 0.0)
    ring(TD, frW, SCW, P_RI + 0.22, r_out, P_ZS, PW1 - 0.06, PW1 + (0.1 if k == NV // 2 else 0.0), LIME, 2, t0, t1)
ring(FP, frW, SCW, P_RI, P_RI + 0.22, P_ZS, 0.0, PW1 + 0.06, LIME, 14)            # moulded architrave (intrados)
box(FP, frW, SCW - P_RI - 0.22, SCW - P_RI, 0.0, PW1 + 0.06, Z_LAND + 0.25, P_ZS, LIME)
box(FP, frW, SCW + P_RI, SCW + P_RI + 0.22, 0.0, PW1 + 0.06, Z_LAND + 0.25, P_ZS, LIME)
box(FP, frW, SCW - P_RO - 0.12, SCW - P_RO + 0.1, 0.0, PW1 + 0.08, P_ZS - 0.3, P_ZS, LIME)          # impost blocks
box(FP, frW, SCW + P_RO - 0.1, SCW + P_RO + 0.12, 0.0, PW1 + 0.08, P_ZS - 0.3, P_ZS, LIME)
# cartouche: a shield in a scrolled frame on the keystone, up to the string course
CZ0, CZ1 = 16.55, 19.45
ext(FP, frW, [(SCW - 0.55, CZ0), (SCW + 0.55, CZ0), (SCW + 0.8, CZ0 + 0.9), (SCW + 0.8, CZ1 - 0.6),
              (SCW + 0.45, CZ1), (SCW - 0.45, CZ1), (SCW - 0.8, CZ1 - 0.6), (SCW - 0.8, CZ0 + 0.9)], 0.0, 0.55, LIME)
ext(TD, frW, [(SCW - 0.42, CZ0 + 0.55), (SCW + 0.42, CZ0 + 0.55), (SCW + 0.5, CZ0 + 1.5), (SCW + 0.42, CZ1 - 0.6),
              (SCW - 0.42, CZ1 - 0.6), (SCW - 0.5, CZ0 + 1.5)], 0.55, 0.66, LIME)                       # shield
for sgn in (-1, 1):                                                                                    # side scrolls
    disc(TD, frW, SCW + sgn * 0.78, CZ1 - 0.75, 0.2, 0.0, 0.6, LIME, 8)
    disc(TD, frW, SCW + sgn * 0.62, CZ0 + 0.55, 0.17, 0.0, 0.6, LIME, 8)
disc(TD, frW, SCW, CZ1 - 0.05, 0.22, 0.0, 0.58, LIME, 8)                                               # crest
# glazed arch: bronze frame, 3 mullions, transoms; 4 glass doors below
ext(FP, frW, arch_poly(SCW, P_RI, 9.05, P_ZS, 14), 0.0, 0.03, GLASS)
ring(WD, frW, SCW, P_RI - 0.12, P_RI, P_ZS, 0.03, 0.14, BRONZE, 14)
for t in (-1.2, 0.0, 1.2):
    zt = P_ZS + math.sqrt(P_RI ** 2 - t * t) - 0.05
    box(WD, frW, SCW + t - 0.07, SCW + t + 0.07, 0.03, 0.14, 8.9, zt, BRONZE)
for zt in (11.3, P_ZS):
    box(WD, frW, SCW - P_RI, SCW + P_RI, 0.03, 0.14, zt - 0.06, zt + 0.06, BRONZE)
box(FP, frW, SCW - P_RI, SCW + P_RI, 0.0, 0.16, 8.85, 9.1, BRONZE)                 # door head / transom bar
DOOR_W = 2 * P_RI / 4
for k in range(4):
    s0 = SCW - P_RI + k * DOOR_W
    ext(FP, frW, [(s0, Z_LAND), (s0 + DOOR_W, Z_LAND), (s0 + DOOR_W, 8.85), (s0, 8.85)], 0.0, 0.04, GLASS)
    box(FP, frW, s0, s0 + 0.13, 0.04, 0.1, Z_LAND, 8.85, BRONZE)                    # stiles
    box(FP, frW, s0 + DOOR_W - 0.13, s0 + DOOR_W, 0.04, 0.1, Z_LAND, 8.85, BRONZE)
    box(FP, frW, s0 + 0.13, s0 + DOOR_W - 0.13, 0.04, 0.1, Z_LAND, Z_LAND + 0.32, BRONZE)   # bottom rail
    box(FP, frW, s0 + 0.13, s0 + DOOR_W - 0.13, 0.04, 0.1, 8.65, 8.85, BRONZE)              # top rail
    box(WD, frW, s0 + 0.2, s0 + DOOR_W - 0.2, 0.1, 0.13, 7.0, 7.06, BRONZE)                 # push bar
# dark bronze panels on the lower jambs (under the lanterns) and the Yellin lanterns
for sgn in (-1, 1):
    a, b = sorted((SCW + sgn * (P_RI + 0.4), SCW + sgn * (P_RO - 0.25)))
    box(FP, frW, a, b, PW1, PW1 + 0.04, Z_LAND + 0.3, 8.7, BRONZE)
    lc = SCW + sgn * 3.3
    box(WD, frW, lc - 0.05, lc + 0.05, PW1, PW1 + 0.55, 9.75, 9.85, BRONZE)        # bracket arm
    box(WD, frW, lc - 0.04, lc + 0.04, PW1, PW1 + 0.06, 9.4, 10.1, BRONZE)          # back plate
    ext(WD, frW, [(lc - 0.17, 9.15), (lc + 0.17, 9.15), (lc + 0.2, 9.65), (lc - 0.2, 9.65)],
        PW1 + 0.35, PW1 + 0.72, BRONZE)                                             # lantern body
    ext(WD, frW, [(lc - 0.24, 9.65), (lc + 0.24, 9.65), (lc, 10.05)], PW1 + 0.3, PW1 + 0.78, BRONZE)   # roof
    box(WD, frW, lc - 0.05, lc + 0.05, PW1 + 0.5, PW1 + 0.58, 8.95, 9.15, BRONZE)    # finial drop
# landing, two steps to the sidewalk, and the level approach walk north of the portal with its rail
ext_wz(FP, frW, [(0.0, Z_LAND - 0.6), (LAND_W, Z_LAND - 0.6), (LAND_W, Z_LAND), (0.0, Z_LAND)],
       SCW - P_RO - 0.3, SCW + P_RO + 0.3, LIME)
G_OUT = grade(*frW.uv(SCW, LAND_W + STEP_W + 0.4))     # sidewalk at the foot of the steps
RISE = (Z_LAND - G_OUT) / 2                          # two risers: landing -> one tread -> sidewalk
ext_wz(FP, frW, [(LAND_W, Z_LAND - 0.6), (LAND_W + STEP_W, Z_LAND - 0.6), (LAND_W + STEP_W, Z_LAND - RISE),
                 (LAND_W, Z_LAND - RISE)], SCW - P_RO - 0.3, SCW + P_RO + 0.3, LIME)
# The sidewalk falls south along the front (grade at the step foot 5.80 at the N end, 5.64 on the axis, 5.55 at the
# S end), so the S half gets a 3rd step and both lower steps wrap round the landing's S end (review defect 8).
S_LAND1 = SCW + P_RO + 0.3                           # S end of the landing (s grows southward)
T2 = Z_LAND - RISE                                   # tread of the 2nd step
ext_wz(FP, frW, [(0.0, Z_LAND - 0.6), (LAND_W + STEP_W, Z_LAND - 0.6), (LAND_W + STEP_W, T2), (0.0, T2)],
       S_LAND1, S_LAND1 + STEP_W, LIME)                                            # 2nd step round the S end
S3_0 = SCW + 2.0                                     # 3rd step from where the bottom riser would pass ~0.2 m
G3 = min(grade(*frW.uv(s, w)) for s in np.linspace(S3_0, S_LAND1 + 2 * STEP_W, 6)
         for w in (LAND_W + 2 * STEP_W + 0.2, 0.3))
T3 = (T2 + G3) / 2
ext_wz(FP, frW, [(LAND_W + STEP_W, Z_LAND - 0.6), (LAND_W + 2 * STEP_W, Z_LAND - 0.6), (LAND_W + 2 * STEP_W, T3),
                 (LAND_W + STEP_W, T3)], S3_0, S_LAND1 + STEP_W, LIME)
ext_wz(FP, frW, [(0.0, Z_LAND - 0.6), (LAND_W + 2 * STEP_W, Z_LAND - 0.6), (LAND_W + 2 * STEP_W, T3), (0.0, T3)],
       S_LAND1 + STEP_W, S_LAND1 + 2 * STEP_W, LIME)
WALK0 = SCW - 9.6                # the walk runs north to where the sidewalk has risen to the landing (v ~97.5)
WALK_SEG = np.linspace(WALK0, SCW - P_RO - 0.3, 6)
WALK_TOPS = []
for s0, s1 in zip(WALK_SEG[:-1], WALK_SEG[1:]):     # level at 5.93, but never under the sidewalk (+3 cm)
    zt = max(Z_LAND - 0.02, max(grade(*frW.uv(s, w)) for s in (s0, s1) for w in (0.1, 0.8, LAND_W)) + 0.03)
    WALK_TOPS.append(round(zt, 3))
    ext_wz(FP, frW, [(0.0, Z_LAND - 0.6), (LAND_W, Z_LAND - 0.6), (LAND_W, zt), (0.0, zt)], s0, s1, LIME)
for s in np.arange(WALK0 + 0.6, SCW - P_RO - 0.2, 1.5):                                           # rail posts
    box(TD, frW, s - 0.025, s + 0.025, LAND_W - 0.08, LAND_W - 0.03, Z_LAND, Z_LAND + 1.05, BRONZE)
box(TD, frW, WALK0 + 0.6, SCW - P_RO - 0.25, LAND_W - 0.09, LAND_W - 0.02, Z_LAND + 1.0, Z_LAND + 1.06, BRONZE)
box(TD, frW, WALK0 + 0.6, SCW - P_RO - 0.25, LAND_W - 0.08, LAND_W - 0.03, Z_LAND + 0.45, Z_LAND + 0.48, BRONZE)
STEP_END = LAND_W + STEP_W
for t in (-0.05,):                                                                                   # centre handrail
    for wq in (LAND_W - 0.2, STEP_END + 0.15):
        zq = Z_LAND if wq < LAND_W else G_OUT
        box(TD, frW, SCW + t - 0.025, SCW + t + 0.025, wq - 0.025, wq + 0.025, zq, zq + 0.95, BRONZE)
    beam(TD, frW.P(SCW + t, LAND_W - 0.2, Z_LAND + 0.92), frW.P(SCW + t, STEP_END + 0.15, G_OUT + 0.92), 0.05, 0.05,
         BRONZE)

# ================================================================== SOUTH front details
frS = FR[iS]
for k, sc in enumerate(S_BAY):
    if k == S_STAIR:
        sash(frS, sc, 1.1, 10.2, 13.4, cols=1, rows=(12.2,))
        sill(fac(iS), frS, sc, 1.1, 10.2)
        keystone(fac(iS), frS, sc, 13.4, 0.0, 0.3)
        sash(frS, sc, 1.4, 14.8, 17.25, cols=2, rows=(16.0,), head=("arch", 0.7))
        sill(fac(iS), frS, sc, 1.4, 14.8)
        ring(fac(iS), frS, sc, 1.0, 1.22, 16.6, 0.0, SKIN_B + 0.04, BRICK, 10)
        keystone(fac(iS), frS, sc, 17.5, 0.0, 0.3, h=0.45)
    else:
        wd = 3.0 if k == S_WIDE else 2.2
        sash(frS, sc, wd, 10.2, 13.15, cols=3 if k == S_WIDE else 2, rows=(12.0,))
        louvre(frS, sc, wd, 13.15, 13.75)
        sill(fac(iS), frS, sc, wd, 10.2)
        keystone(fac(iS), frS, sc, 13.75, 0.0, 0.3)
        wd2 = 2.6 if k == S_WIDE else 1.8
        if k == S_WIDE:                                                       # big louvred panel (review)
            louvre(frS, sc, wd2, *F2, BRONZE)
        else:
            sash(frS, sc, wd2, *F2, cols=2, rows=(16.2,))
        guard(frS, sc, wd, 10.2)
        sill(fac(iS), frS, sc, wd2, F2[0])
    sash(frS, sc, 1.4, *F3, cols=2)
    if k == S_DOOR:                                                             # service door at sidewalk grade
        g = grade_s(iS, sc)
        box(fac(iS), frS, sc - 0.55, sc + 0.55, 0.0, 0.06, g + 0.02, g + 2.4, BRONZE)
        box(fac(iS), frS, sc - 0.62, sc + 0.62, 0.0, 0.1, g + 2.4, g + 2.47, BRONZE)
        box(WD, frS, sc - 0.12, sc + 0.12, SKIN_S, SKIN_S + 0.18, g + 2.75, g + 2.95, WHITE)   # lamp over the door
    else:
        wd = 2.6 if k == S_WIDE else 1.6
        z0 = bwin_z(iS, sc, h=1.3)
        basement_window(iS, sc, wd, z0, BW1, "grille" if k == S_WIDE else ("louvre" if k in (3, 4, S_STAIR) else "glass"))
        sill(fac(iS), frS, sc, wd, z0, 0.34)
        if k == 3:                                                            # steel exhaust hood over the vent
            ext_wz(TD, frS, [(SKIN_S, BW1 + 0.12), (SKIN_S + 0.6, BW1 - 0.22), (SKIN_S + 0.6, BW1 - 0.42),
                             (SKIN_S, BW1 - 0.42)], sc - 0.8, sc + 0.8, BRONZE)
for k in range(9):
    frieze_panel(fac(iS), frS, (S_BAY[k] + S_BAY[k + 1]) / 2)

# ================================================================== EAST front details
frE = FR[iE]
for sc in E_ARCH:
    sash(frE, sc, EA_W, EA_Z0, EA_ZS + EA_W / 2, cols=4, rows=(13.0, 14.0), head=("arch", EA_W / 2))
    sill(fac(iE), frE, sc, EA_W, EA_Z0, 0.26)
    ring(fac(iE), frE, sc, ER_R, ER_R + 0.24, EA_ZS, 0.0, SKIN_B + 0.04, BRICK, 10)     # rowlock arch round the recess
    keystone(fac(iE), frE, sc, EA_ZS + ER_R - 0.1, 0.0, 0.32, h=0.6)
    for a, b, z0, z1 in ((-1.15, 1.15, 10.3, 10.42), (-1.15, 1.15, 11.48, 11.6), (-1.15, -1.03, 10.42, 11.48),
                         (1.03, 1.15, 10.42, 11.48)):
        box(fac(iE), frE, sc + a, sc + b, 0.0, 0.08, z0, z1, BRICK)                      # apron panel frame
    z0 = bwin_z(iE, sc, h=1.0)
    basement_window(iE, sc, 1.5, z0, BW1, "louvre")
for sc in E_END:
    sash(frE, sc, 1.7, 10.4, 13.9, cols=2, rows=(12.6,))
    sill(fac(iE), frE, sc, 1.7, 10.4)
    guard(frE, sc, 1.7, 10.4)
    keystone(fac(iE), frE, sc, 14.45, 0.0, 0.32)
    ring(fac(iE), frE, sc, 0.78, 1.0, 16.6, 0.0, SKIN_B + 0.06, BRICK, 16, 0.0, 2 * math.pi)  # oculus moulding
    disc(fac(iE), frE, sc, 16.6, 0.8, 0.0, 0.1, LIME, 16)                                   # blind stone roundel
    z0 = bwin_z(iE, sc, h=1.0)
    basement_window(iE, sc, 1.2, z0, BW1, "glass")
for sc in E_ARCH:
    sash(frE, sc, 1.4, *F3, cols=2)
for sc in E_PANEL:
    frieze_panel(fac(iE), frE, sc)

# ================================================================== NORTH (Winthrop St) details (assumed)
frN = FR[iN]
for k, sc in enumerate(N_BAY):
    sash(frN, sc, 2.2, 10.2, 13.15, cols=2, rows=(12.0,))
    louvre(frN, sc, 2.2, 13.15, 13.75)
    sill(fac(iN), frN, sc, 2.2, 10.2)
    keystone(fac(iN), frN, sc, 13.75, 0.0, 0.3)
    sash(frN, sc, 1.8, *F2, cols=2, rows=(16.2,))
    sill(fac(iN), frN, sc, 1.8, F2[0])
    sash(frN, sc, 1.4, *F3, cols=2)
    z0 = bwin_z(iN, sc, h=1.3)
    basement_window(iN, sc, 1.6, z0, BW1, "glass")
    sill(fac(iN), frN, sc, 1.6, z0, 0.34)
for k in range(11):
    frieze_panel(fac(iN), frN, (N_BAY[k] + N_BAY[k + 1]) / 2)

# ================================================================== ROOFS: tile courses, hip + ridge rolls, chimney caps
RF = B["ROOFS"]


def contour(z):
    """corners (u, v) of the outer tile slopes' contour at height z (S, E, N, W planes; corner k between k-1 and k)"""
    planes = [OUTER[0], OUTER[2], OUTER[1], OUTER[3]]            # massing order is S, N, E, W -> reorder S E N W
    pts = []
    for k in range(4):
        a1, b1, c1 = planes[(k - 1) % 4]
        a2, b2, c2 = planes[k]
        A = np.array([[b1, c1], [b2, c2]])
        rhs = np.array([z - a1, z - a2])
        pts.append(tuple(np.linalg.solve(A, rhs)))
    return pts


def lift(p, z):
    return (*W(*p), z)


z_lo = 21.9 + LIFT
z_hi = CAP - 0.25
for z in np.arange(z_lo, z_hi, 0.17):                  # tile courses: a lip every ~0.37 m up the 27 deg slope
    c0, c1 = contour(z + 0.01), contour(z + 0.10)
    for k in range(4):
        a0, a1 = c0[k], c0[(k + 1) % 4]
        b0, b1 = c1[k], c1[(k + 1) % 4]
        pts = [lift(a0, z + 0.01), lift(a1, z + 0.01), lift(a0, z + 0.06), lift(a1, z + 0.06),
               lift(b0, z + 0.10), lift(b1, z + 0.10)]
        RF.solid(pts, [[0, 1, 3, 2], [2, 3, 5, 4], [0, 4, 5, 1], [0, 2, 4], [1, 5, 3]], TILE)
cl, ch = contour(21.9 + LIFT), contour(CAP - 0.02)
for k in range(4):                                     # hip rolls
    beam(RF, lift(cl[k], 21.9 + LIFT + 0.1), lift(ch[k], CAP + 0.08), 0.26, 0.18, TILE)
for k in range(4):                                     # ridge rolls along the cap's outer edge
    beam(RF, lift(ch[k], CAP + 0.08), lift(ch[(k + 1) % 4], CAP + 0.08), 0.26, 0.18, TILE)
for name, u0, u1, v0, v1, top in TOPS:                 # stone caps on the chimneys and stacks
    if "Chimney" in name or "Stack" in name:
        fr = Fr((u0, v0), d=(1.0, 0.0))                # n = (0, -1): w = v0 - v
        box(RF, fr, -0.1, u1 - u0 + 0.1, -(v1 - v0) - 0.1, 0.1, top + LIFT - 0.22, top + LIFT, LIME)

# ================================================================== build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL"}
for k, mb in B.items():
    mb.mesh(f"{PARENT}_{k}", COLLS[k])
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print(f"FACADES: model triangles {tris}; west L {LW:.2f} portal axis s {SCW:.2f}; south L {LS:.2f}; east L {LE:.2f}; "
      f"north L {LN:.2f}; landing {Z_LAND} risers {RISE:.3f} steps end w {STEP_END:.2f} "
      f"(grade there {grade(*frW.uv(SCW, STEP_END)):.2f}); walk from s {WALK0:.2f} (grade {grade(*frW.uv(WALK0, 0.8)):.2f}) "
      f"walk tops {WALK_TOPS}; S 3rd step tread {T3:.3f} over grade {G3:.2f}; S bays {[round(b, 2) for b in S_BAY]}")
bpy.ops.wm.save_mainfile()

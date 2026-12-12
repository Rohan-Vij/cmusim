"""Music Building (University of Pittsburgh, 4337 Fifth Ave at N. Bellefield Ave) PASS 2: facades + roofs.
Not a CMU building (cmu:false). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/pitt_music_building.blend \
        --python blender/reference/pitt_music_building/src/facades.py

1. re-runs massing.py in-process (no save), so the massing is always fresh, then carves the entrance loggia
   (two front arches on Fifth Ave, one side arch on Bellefield) out of M_House so it is walkable to the door;
2. rebuilds PITT_MUSIC_BUILDING_FACADE_{SE,NE,NW,SW}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _ROOF_DETAIL;
3. box UVs (1 unit = 1 m), saves.

Plan frame from massing.py (TH = 43.8 deg; u NE along Fifth Ave, v NW away from it). Every wall is a local frame
(s along the wall, w outward from the massing wall plane, z up). The elevations are a rock-faced sandstone skin
(w 0..0.3) built proud of the massing walls, so every opening is a real reveal; the glass sits on the massing
plane. Gable faces are skin pieces clipped to the massing roof outline, with stone copings and kneelers.

Imagery (reference only, nothing saved or traced): Google Street View Nov 2024 (Fifth Ave head-on from across the
street, the Fifth x Bellefield corner from the SE, Bellefield side from the NE, the rear path off Bellefield), scaled
with the lidar heights (addition parapet 17.7, eaves 18.5-19.6, gable apexes 24.2 / 25.0, terrace wall 11.78).
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/pitt_music_building/src"
PARENT = "PITT_MUSIC_BUILDING"

# ---- fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
DZ, X0, Y0, CELL = NS["DZ"], NS["X0"], NS["Y0"], NS["CELL"]
CHIMNEYS = NS["CHIMNEYS"]
ADD_TOP = NS["ADD_TOP"]


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def grade(u, v):
    """bilinear lidar ground (REF_terrain source) at plan point (u, v)"""
    x, y = W(u, v)
    fi, fj = (x - X0) / CELL, (y - Y0) / CELL
    i0, j0 = int(math.floor(fi)), int(math.floor(fj))
    a, b = fi - i0, fj - j0
    return float(DZ[j0, i0] * (1 - a) * (1 - b) + DZ[j0, i0 + 1] * a * (1 - b) + DZ[j0 + 1, i0] * (1 - a) * b
                 + DZ[j0 + 1, i0 + 1] * a * b)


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


STONE, SLATE, MEMB = "MAT_Sandstone", "MAT_Slate", "MAT_RoofMembraneDark"     # from massing.py
GLASS, WHITE, BRONZE = "MAT_Glass", "MAT_TrimWhite", "MAT_DarkBronze"
BRICK = "MAT_BrickBuff"
mat(BRICK, (0.62, 0.52, 0.38), 0.85)                       # buff stretcher-bond brick (shared value, ruskin_hall)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)       # dark sash glass (shared values)
mat(WHITE, (0.86, 0.85, 0.81), 0.6)                         # cream-white painted sash frames (shared values)
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                   # doors, iron railings, ridge caps (shared values)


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
    if len(poly_sz) < 3 or w1 - w0 < 1e-5:
        return
    pts = [fr.P(a, w0, z) for a, z in poly_sz] + [fr.P(a, w1, z) for a, z in poly_sz]
    mb.solid(pts, prism_faces(len(poly_sz)), m)


def ext_wz(mb, fr, poly_wz, s0, s1, m):
    """convex polygon in (w, z) extruded along the wall from s0 to s1"""
    pts = [fr.P(s0, w, z) for w, z in poly_wz] + [fr.P(s1, w, z) for w, z in poly_wz]
    mb.solid(pts, prism_faces(len(poly_wz)), m)


def box(mb, fr, s0, s1, w0, w1, z0, z1, m):
    if s1 - s0 > 1e-4 and w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
        ext(mb, fr, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], w0, w1, m)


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


def P3(u, v, z):
    return (*W(u, v), z)


# ------------------------------------------------------------------ convex clipping (gable outlines)
def area2(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly)))


def ccw(poly):
    return poly if area2(poly) > 0 else list(reversed(poly))


def clip(poly, outline):
    """Sutherland-Hodgman: poly clipped to the convex CCW outline (both in (s, z))"""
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
    """a hole: rect s0..s1 x z0..z1; kind ('arch', r) = semicircular head ending at z1; w_in = how deep the arch
    infill reaches behind the massing plane (for openings cut right through the wall)"""
    return (s0, s1, z0, z1, kind, w_in)


def skin(fr, outline, holes, wt, m, mb):
    """wall skin w 0..wt over the convex outline [(s, z)], minus the holes"""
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
    for s0, s1, z0, z1, kind, w_in in holes:          # spandrel infill over round heads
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


KEYS = ("FACADE_SE", "FACADE_NE", "FACADE_NW", "FACADE_SW", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL", "ROOF_DETAIL")
COLLS = {k: coll_of(f"{PARENT}_{k}") for k in KEYS}
B = {k: MB() for k in KEYS}
SE, NE, NW, SW = B["FACADE_SE"], B["FACADE_NE"], B["FACADE_NW"], B["FACADE_SW"]
WD, TD, RD, RF = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["ROOF_DETAIL"], B["ROOFS"]

WT = 0.30            # skin depth = window reveal (rock-faced ashlar)


# ------------------------------------------------------------------ windows, bands, copings
def sash(fr, sc, wd, z0, z1, mbg, cols=1, rows=(), head=None, frame=0.08, bar=0.05, wg=0.0):
    """glass on the wall plane (w = wg) + white frame, mullions, rails; head = ('arch', r) for a round head"""
    a = wd / 2
    if head:
        r = head[1]
        zs = z1 - r
        ext(mbg, fr, arch_poly(sc, a, z0, zs, 12), wg, wg + 0.03, GLASS)
        ring(WD, fr, sc, a - frame, a, zs, wg + 0.03, wg + 0.1, WHITE, 12)
        box(WD, fr, sc - a, sc - a + frame, wg + 0.03, wg + 0.1, z0, zs, WHITE)
        box(WD, fr, sc + a - frame, sc + a, wg + 0.03, wg + 0.1, z0, zs, WHITE)
        box(WD, fr, sc - a, sc + a, wg + 0.03, wg + 0.1, z0, z0 + frame, WHITE)
        zt = zs
    else:
        ext(mbg, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], wg, wg + 0.03, GLASS)
        box(WD, fr, sc - a, sc - a + frame, wg + 0.03, wg + 0.1, z0, z1, WHITE)
        box(WD, fr, sc + a - frame, sc + a, wg + 0.03, wg + 0.1, z0, z1, WHITE)
        box(WD, fr, sc - a, sc + a, wg + 0.03, wg + 0.1, z0, z0 + frame, WHITE)
        box(WD, fr, sc - a, sc + a, wg + 0.03, wg + 0.1, z1 - frame, z1, WHITE)
        zt = z1
    for c in range(1, cols):
        s_c = sc - a + wd * c / cols
        z_top = zt + math.sqrt(max(a * a - (s_c - sc) ** 2, 0.0)) - 0.02 if head else z1 - 0.02
        box(WD, fr, s_c - bar / 2, s_c + bar / 2, wg + 0.03, wg + 0.09, z0, z_top, WHITE)
    for zr in rows:
        box(WD, fr, sc - a, sc + a, wg + 0.03, wg + 0.09, zr - bar / 2, zr + bar / 2, WHITE)


def window(fr, mb, holes, sc, wd, z0, z1, cols=1, rows=None, sill=True, lintel=True, wt=WT, wg=0.0):
    """punched 1-over-1 sash window: hole, glass + frame, stone sill, rock-faced lintel (wg: glass plane)"""
    holes.append(H(sc - wd / 2, sc + wd / 2, z0, z1))
    sash(fr, sc, wd, z0, z1, mb, cols=cols, rows=((z0 + z1) / 2,) if rows is None else rows, wg=wg)
    if sill:
        box(mb, fr, sc - wd / 2 - 0.12, sc + wd / 2 + 0.12, wg, wt + 0.08, z0 - 0.16, z0, STONE)
    if lintel:
        box(mb, fr, sc - wd / 2 - 0.2, sc + wd / 2 + 0.2, wg, wt + 0.05, z1, z1 + 0.4, STONE)


def band(mb, fr, s0, s1, z0, z1, w1, w0=0.0):
    box(mb, fr, s0, s1, w0, w1, z0, z1, STONE)


def cornice(mb, fr, s0, s1, z_top, wt=WT, big=True):
    """moulded stone eave cornice / belt: a fillet and a projecting crown course"""
    if big:
        band(mb, fr, s0, s1, z_top - 0.42, z_top - 0.22, wt + 0.12)
        band(mb, fr, s0 - 0.12, s1 + 0.12, z_top - 0.22, z_top, wt + 0.28)
    else:
        band(mb, fr, s0, s1, z_top - 0.25, z_top, wt + 0.14)


def rake(fr, sa, za, sb, zb, wt=WT):
    """stone coping along a gable edge (sa, za) -> (sb, zb), on top of the skin"""
    beam(TD, fr.P(sa, wt / 2, za + 0.1), fr.P(sb, wt / 2, zb + 0.1), wt + 0.34, 0.32, STONE)


def kneeler(fr, s, z, wt=WT):
    box(TD, fr, s - 0.3, s + 0.3, -0.1, wt + 0.2, z - 0.15, z + 0.3, STONE)


def louvre(fr, sc, wd, z0, z1, m=WHITE, wg=0.0):
    a = wd / 2
    box(WD, fr, sc - a, sc + a, wg, wg + 0.04, z0, z1, BRONZE)
    for zz in np.arange(z0 + 0.06, z1 - 0.04, 0.11):
        ext_wz(WD, fr, [(wg + 0.04, zz), (wg + 0.1, zz + 0.02), (wg + 0.04, zz + 0.07)], sc - a + 0.04, sc + a - 0.04, m)


def stone_door(fr, mb, sc, wd, z0, z1, wg=0.0, glass=True, leaves=2, transom=None):
    """door leaves on the wall plane (glazed or solid), optional transom light above z1"""
    a = wd / 2
    for k in range(leaves):
        s0 = sc - a + k * wd / leaves
        s1 = s0 + wd / leaves
        if glass:
            ext(mb, fr, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], wg, wg + 0.04, GLASS)
            box(mb, fr, s0, s0 + 0.12, wg + 0.04, wg + 0.1, z0, z1, BRONZE)
            box(mb, fr, s1 - 0.12, s1, wg + 0.04, wg + 0.1, z0, z1, BRONZE)
            box(mb, fr, s0 + 0.12, s1 - 0.12, wg + 0.04, wg + 0.1, z0, z0 + 0.3, BRONZE)
            box(mb, fr, s0 + 0.12, s1 - 0.12, wg + 0.04, wg + 0.1, z1 - 0.14, z1, BRONZE)
        else:
            box(mb, fr, s0 + 0.01, s1 - 0.01, wg, wg + 0.06, z0, z1, BRONZE)
            for zp0, zp1 in ((z0 + 0.25, (z0 + z1) / 2 - 0.1), ((z0 + z1) / 2 + 0.1, z1 - 0.2)):   # raised panels
                box(WD, fr, s0 + 0.12, s1 - 0.12, wg + 0.06, wg + 0.09, zp0, zp1, BRONZE)
    if transom:
        ext(mb, fr, [(sc - a, z1 + 0.08), (sc + a, z1 + 0.08), (sc + a, transom), (sc - a, transom)], wg, wg + 0.03, GLASS)
        box(WD, fr, sc - a, sc + a, wg + 0.03, wg + 0.1, z1, z1 + 0.08, WHITE)
        box(WD, fr, sc - 0.03, sc + 0.03, wg + 0.03, wg + 0.09, z1 + 0.08, transom, WHITE)


def basement(fr, mb, holes, sc, wd, z1, g, vent=False):
    """small basement window (or louvred vent) just above grade: sill >= grade + 0.3"""
    z0 = max(z1 - 1.0, g + 0.3)
    if z1 - z0 < 0.3:
        return
    holes.append(H(sc - wd / 2, sc + wd / 2, z0, z1))
    if vent:
        louvre(fr, sc, wd, z0, z1, BRONZE)
    else:
        sash(fr, sc, wd, z0, z1, mb, cols=2)
    box(mb, fr, sc - wd / 2 - 0.1, sc + wd / 2 + 0.1, 0.0, WT + 0.06, z0 - 0.12, z0, STONE)


def gmin_along(fr, s0, s1, w=0.4):
    return min(grade(*fr.uv(s, w)) for s in np.linspace(s0, s1, 25))


# ================================================================== levels (z, NAVD88 - 272 frame)
FL = 11.30            # house ground floor = loggia floor = terrace (lidar: < 11.4 between the terrace wall and house)
BELT = 15.30          # belt course under the 2nd-floor sills
F2 = (15.42, 17.42)   # 2nd-floor windows (1-over-1)
EAVE_SE, EAVE_NE, EAVE_NW, EAVE_NWB, EAVE_SW = 18.48, 19.55, 19.62, 19.25, 18.54   # massing eave lines


# ================================================================== the loggia: carve it out of M_House
# (two round arches on Fifth Ave, u -282.27..-279.87 and -279.10..-276.70; one side arch on Bellefield at
# v 519.25..520.85; the room behind runs to the door wall at v 521.4)
LOG = dict(u0=-282.4, u1=-276.4, v0=518.75, v1=521.4, z0=FL, z1=14.6)
LA = [(-281.07, 1.2), (-277.90, 1.2)]            # front arches: centre u, radius (piers 0.77 m, corner pier 1.0 m)
LA_ZS = 13.0                                     # springing (crown 14.2, extrados 14.75 under the 15.3 belt)
SA = (520.05, 0.8, 12.2, 13.5)                   # side arch: centre v, radius, sill (parapet), springing


def cutter(name, u0, u1, v0, v1, z0, z1):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((*W(u, v), z)) for z in (z0, z1) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for f in prism_faces(4):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


house = bpy.data.objects["M_House"]
cuts = [cutter("CUT_Loggia", LOG["u0"], LOG["u1"], LOG["v0"], LOG["v1"], LOG["z0"], LOG["z1"])]
for uc, r in LA:
    cuts.append(cutter("CUT_Arch", uc - r, uc + r, 518.0, LOG["v0"] + 0.1, FL, LA_ZS + r))
cuts.append(cutter("CUT_Side", LOG["u1"] - 0.1, -275.5, SA[0] - SA[1], SA[0] + SA[1], SA[2], SA[3] + SA[1]))
for c in cuts:
    mod = house.modifiers.new("D", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = c
    with bpy.context.temp_override(object=house, active_object=house, selected_objects=[house]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    me = c.data
    bpy.data.objects.remove(c, do_unlink=True)
    bpy.data.meshes.remove(me)
bm = bmesh.new()
bm.from_mesh(house.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
for f in bm.faces:                               # roofs slate; walls, loggia floor and soffit sandstone
    f.material_index = 1 if (f.normal.z > 0.3 and f.calc_center_median().z > 17.0) else 0
nonman = sum(1 for e in bm.edges if not e.is_manifold)
bm.to_mesh(house.data)
bm.free()
print(f"LOGGIA carved; M_House non-manifold edges {nonman}")


# ================================================================== FIFTH AVE (SE): addition front
frA = Fr((-304.75, 514.4), (-287.3, 514.4))      # s = u + 304.75, L 17.45
LA_ = frA.L
gA = gmin_along(frA, 0, LA_)
PAR = 17.62                                      # parapet top under the coping (lidar edge returns 17.6-17.7)
A_ARCH = [4.0, 6.75, 9.5, 15.15]                 # 3 grouped arched windows + the single one next to the house
AW_R, AW_Z0, AW_ZS = 1.0, 12.3, 14.1             # arched windows: radius, sill, springing (crown 15.1)
hA = []
for k, sc in enumerate(A_ARCH):
    hA.append(H(sc - AW_R, sc + AW_R, AW_Z0, AW_ZS + AW_R, ("arch", AW_R)))
    sash(frA, sc, 2 * AW_R, AW_Z0, AW_ZS + AW_R, SE, cols=3, rows=(AW_ZS,), head=("arch", AW_R))
    NV = 11
    for j in range(NV):                          # radiating voussoirs, a heavier keystone
        t0, t1 = math.pi * j / NV + 0.01, math.pi * (j + 1) / NV - 0.01
        ring(TD, frA, sc, AW_R, AW_R + (0.55 if j == NV // 2 else 0.45), AW_ZS, WT - 0.01, WT + 0.06, STONE, 2, t0, t1)
    basement(frA, SE, hA, sc, 1.4, 11.0, grade(*frA.uv(sc, 0.5)), vent=(k == 3))
skin(frA, [(0, gA - 0.3), (LA_ + WT, gA - 0.3), (LA_ + WT, PAR), (0, PAR)], hA, WT, STONE, SE)
band(SE, frA, 0, LA_ + WT, 11.05, 11.22, WT + 0.08)                     # base course over the basement
band(SE, frA, 0, LA_ + WT, AW_Z0 - 0.18, AW_Z0, WT + 0.1)                # sill course
cornice(SE, frA, 0.12, LA_ + WT - 0.12, 16.22)                           # moulded cornice over the arches
box(TD, frA, -0.0, LA_ + WT + 0.08, -0.12, WT + 0.08, PAR, PAR + 0.13, STONE)   # parapet coping (17.75)
for sc in (5.375, 8.125):                        # colonnettes between the grouped arches
    box(TD, frA, sc - 0.17, sc + 0.17, WT, WT + 0.16, AW_Z0, AW_ZS - 0.28, STONE)
    box(TD, frA, sc - 0.26, sc + 0.26, WT, WT + 0.22, AW_ZS - 0.28, AW_ZS, STONE)
for sc in (A_ARCH[0], A_ARCH[3]):                # outer imposts
    for sg in (-1, 1):
        box(TD, frA, sc + sg * AW_R - 0.2, sc + sg * AW_R + 0.2, WT, WT + 0.12, AW_ZS - 0.22, AW_ZS, STONE)

# addition NE return (faces the terrace)
frAR = Fr((-287.3, 514.4), (-287.3, 518.2))      # s = v - 514.4
skin(frAR, [(0, FL - 1.6), (frAR.L - WT, FL - 1.6), (frAR.L - WT, PAR), (0, PAR)], [], WT, STONE, SE)
cornice(SE, frAR, 0.0, frAR.L - WT, 16.22)
band(SE, frAR, 0, frAR.L - WT, AW_Z0 - 0.18, AW_Z0, WT + 0.1)
box(TD, frAR, 0.0, frAR.L - WT, -0.12, WT + 0.08, PAR, PAR + 0.13, STONE)


# ================================================================== FIFTH AVE (SE): the house front
frH = Fr((-287.3, 518.2), (-275.7, 518.2))      # s = u + 287.3, L 11.6


def sH(u):
    return u + 287.3


hH = []
for uc, r in LA:                                 # the loggia arches (cut through the wall: infill reaches w -0.6)
    hH.append(H(sH(uc) - r, sH(uc) + r, FL, LA_ZS + r, ("arch", r), -0.6))
# tall window under the dormer line (review: leaded glazing from about 12.3 up in both Fifth Ave SVs, not a door)
TDOOR = sH(-285.45)
window(frH, SE, hH, TDOOR, 1.0, 12.0, 14.0, rows=(13.35,))
for u in (-286.7, -284.4, -282.0, -279.7, -277.4):     # 2nd floor: 5 windows (1 left of the dormer line, 4 under it)
    window(frH, SE, hH, sH(u), 0.95, *F2)
skin(frH, [(0, gmin_along(frH, 0, frH.L) - 0.3), (frH.L + WT, 9.0), (frH.L + WT, EAVE_SE), (0, EAVE_SE)], hH, WT,
     STONE, SE)
# front gable (ridge 24.22 at u -279.99) and the dormer (22.37 at u -285.8): skins clipped to the roof outline
G_OUT = [(sH(-284.4), EAVE_SE), (frH.L + WT, EAVE_SE), (frH.L + WT, 19.67), (sH(-279.99), 24.19), (sH(-284.4), 19.45)]
hG = []
for u in (-281.13, -279.99, -278.85):            # attic: 3 grouped windows
    window(frH, SE, hG, sH(u), 0.82, 19.75, 20.85, sill=False, lintel=False)
box(SE, frH, sH(-281.6), sH(-278.38), 0.0, WT + 0.08, 19.59, 19.75, STONE)        # shared sill
box(SE, frH, sH(-281.65), sH(-278.33), 0.0, WT + 0.05, 20.85, 21.2, STONE)        # shared lintel
skin(frH, G_OUT, hG, WT, STONE, SE)
D_OUT = [(sH(-287.35), EAVE_SE), (sH(-284.4), EAVE_SE), (sH(-284.4), 20.65), (sH(-285.8), 22.34), (sH(-287.35), 20.42)]
hD = []
window(frH, SE, hD, sH(-285.8), 0.8, 19.25, 20.3, lintel=False)
skin(frH, D_OUT, hD, WT, STONE, SE)
rake(frH, sH(-284.4), 19.48, sH(-279.99), 24.22)
rake(frH, sH(-279.99), 24.22, frH.L + WT, 19.70)
kneeler(frH, sH(-284.4) + 0.25, 19.48)
kneeler(frH, frH.L + WT - 0.25, 19.70)
rake(frH, sH(-287.35), 20.45, sH(-285.8), 22.37)
rake(frH, sH(-285.8), 22.37, sH(-284.4), 20.68)
band(SE, frH, 0, frH.L + WT, BELT - 0.25, BELT, WT + 0.12)               # belt course
cornice(SE, frH, 0.0, frH.L + WT, EAVE_SE)                                 # eave string course across the front
for uc, r in LA:                                                           # loggia voussoirs + imposts
    NV = 13
    for j in range(NV):
        t0, t1 = math.pi * j / NV + 0.01, math.pi * (j + 1) / NV - 0.01
        ring(TD, frH, sH(uc), r, r + 0.5, LA_ZS, WT - 0.01, WT + 0.06, STONE, 2, t0, t1)
for s0, s1 in ((sH(-282.27) - 0.35, sH(-282.27)), (sH(-279.87), sH(-279.10)), (sH(-276.70), frH.L + WT)):
    box(SE, frH, s0 - 0.08, s1 + 0.08, -0.6, WT + 0.12, LA_ZS - 0.3, LA_ZS, STONE)     # carved capitals
    box(SE, frH, s0 - 0.05, s1 + 0.05, -0.6, WT + 0.08, FL, FL + 0.3, STONE)             # pier bases

# ---- loggia back wall: the main entrance (double door + transom), lantern
frL = Fr((LOG["u0"], LOG["v1"]), (LOG["u1"], LOG["v1"]))     # faces SE into the loggia, s = u + 282.4
MAIN_S = -281.07 - LOG["u0"]
box(SE, frL, MAIN_S - 0.95, MAIN_S + 0.95, 0.0, 0.12, FL, 14.45, STONE)                   # door surround
stone_door(frL, SE, MAIN_S, 1.5, FL, 13.75, wg=0.12, glass=False, transom=14.3)
box(WD, frL, MAIN_S - 0.05, MAIN_S + 0.05, 0.12, 0.2, 12.55, 12.75, BRONZE)               # handles
for sg in (-1, 1):
    box(WD, frL, MAIN_S + sg * 0.12 - 0.02, MAIN_S + sg * 0.12 + 0.02, 0.16, 0.2, 12.2, 12.9, BRONZE)
for z0, z1, h in ((14.1, LOG["z1"], 0.03), (13.75, 14.1, 0.32), (13.65, 13.75, 0.2)):   # pendant lantern
    fr_l = Fr((-279.5 - h / 2, 520.0 + h / 2), d=(1.0, 0.0))
    box(WD, fr_l, 0, h, 0, h, z0, z1, BRONZE)

# ---- terrace, corner stair, cheek wall and rails (Fifth x Bellefield corner)
frT = Fr((-287.3, 518.2), d=(1.0, 0.0))          # n = (0, -1): w = 518.2 - v
box(SE, frT, 0.0, sH(-280.1), 0.0, 518.2 - 515.5, 9.0, FL, STONE)                # T1 behind the terrace wall
box(SE, frT, sH(-280.1), frH.L, 0.0, 518.2 - 516.4, 9.0, FL, STONE)              # T2 in front of the right arch
ST_TOP, ST_W0, ST_W1 = sH(-278.2), 518.2 - 516.4, 518.2 - 514.6                 # stair: top riser, strip w
box(SE, frT, sH(-280.1), ST_TOP, ST_W0, ST_W1, 9.0, FL, STONE)                   # top landing
G_FOOT = min(grade(u, v) for u in (-275.3, -274.9) for v in (514.8, 515.5, 516.2))
N_RISE = max(2, int(math.ceil((FL - G_FOOT) / 0.175)))
RISE = (FL - G_FOOT) / N_RISE
TREAD = 0.30
for k in range(1, N_RISE):
    box(SE, frT, ST_TOP + (k - 1) * TREAD, ST_TOP + k * TREAD, ST_W0, ST_W1, 9.0, FL - k * RISE, STONE)
ST_FOOT = ST_TOP + (N_RISE - 1) * TREAD
frC = Fr((-280.1, 514.6), d=(1.0, 0.0))          # cheek wall on the Fifth side of the stair (w = 514.6 - v)
ext(SE, frC, [(0.0, 9.0), (ST_FOOT - sH(-280.1) + 0.1, 9.0), (ST_FOOT - sH(-280.1) + 0.1, G_FOOT + RISE + 0.12),
              (ST_TOP - sH(-280.1), FL + 0.12), (0.0, FL + 0.12)], 0.0, 0.3, STONE)     # low stringer: steps read open
RAIL_H = 0.9
for v_r in (516.32, 514.8):                     # two iron handrails down the stair
    # follow-up (Street View Nov 2024, Bellefield x Fifth): both balustrades stop at the top step. The inboard one
    # (v 516.32) used to run on level 1.8 m across the top landing, a free-standing rail the collider keeps, which
    # blocked the turn from the landing onto the terrace toward the arches: it now ends 0.3 m past the top riser.
    top_ext = 0.3 if v_r > 516.0 else 1.8
    p_top = P3(-287.3 + ST_TOP - top_ext, v_r, FL + RAIL_H)
    p_a = P3(-287.3 + ST_TOP, v_r, FL + RAIL_H)
    p_b = P3(-287.3 + ST_FOOT, v_r, G_FOOT + RISE + RAIL_H)
    beam(TD, p_top, p_a, 0.05, 0.05, BRONZE)
    beam(TD, p_a, p_b, 0.05, 0.05, BRONZE)
    for s in np.linspace(ST_TOP - top_ext, ST_FOOT, 6):
        zt = FL if s <= ST_TOP else FL - (s - ST_TOP) / TREAD * RISE
        fr_p = Fr((-287.3 + s - 0.025, v_r + 0.025), d=(1.0, 0.0))
        box(TD, fr_p, 0, 0.05, 0, 0.05, zt, zt + RAIL_H, BRONZE)
    beam(TD, P3(-287.3 + ST_TOP, v_r, FL + 0.45), P3(-287.3 + ST_FOOT, v_r, G_FOOT + RISE + 0.45), 0.03, 0.03, BRONZE)
# level guard rail on the terrace edge east of the stair top (T2 drops to the stair)
beam(TD, P3(-287.3 + ST_TOP, 516.42, FL + RAIL_H), P3(-275.75, 516.42, FL + RAIL_H), 0.05, 0.05, BRONZE)


# ================================================================== BELLEFIELD (NE)
frN = Fr((-275.7, 518.2), (-275.7, 538.1))       # s = v - 518.2, L 19.9


def sN(v):
    return v - 518.2


hN = []
SA_S = sN(SA[0])
hN.append(H(SA_S - SA[1], SA_S + SA[1], SA[2], SA[3] + SA[1], ("arch", SA[1]), -0.75))    # loggia side arch
box(NE, frN, SA_S - SA[1] - 0.05, SA_S + SA[1] + 0.05, -0.75, WT + 0.1, SA[2] - 0.15, SA[2], STONE)   # arch sill
for sg in (-1, 1):
    box(NE, frN, SA_S + sg * SA[1] - 0.2, SA_S + sg * SA[1] + 0.2, 0.0, WT + 0.12, SA[3] - 0.25, SA[3], STONE)
NVs = 9
for j in range(NVs):
    t0, t1 = math.pi * j / NVs + 0.012, math.pi * (j + 1) / NVs - 0.012
    ring(TD, frN, SA_S, SA[1], SA[1] + 0.42, SA[3], WT - 0.01, WT + 0.06, STONE, 2, t0, t1)
# ground floor (sill 12.0, carved transom panels over the two south windows), basement windows below
for v, wd, cols, panel in ((522.6, 1.0, 1, True), (527.2, 1.0, 1, True), (534.4, 1.0, 1, False),
                           (536.55, 1.9, 2, False)):
    window(frN, NE, hN, sN(v), wd, 12.0, 14.1, cols=cols)
    if panel:
        box(NE, frN, sN(v) - 0.55, sN(v) + 0.55, WT, WT + 0.06, 14.6, 15.0, STONE)
    basement(frN, NE, hN, sN(v), min(wd, 1.2), 11.0, grade(*frN.uv(sN(v), 0.5)))
for v in (520.0, 525.0, 528.95, 530.1, 534.4, 536.9):        # 2nd floor (the pair at 528.95 / 530.1)
    window(frN, NE, hN, sN(v), 0.95, *F2)
gN = gmin_along(frN, 0, frN.L)
skin(frN, [(0, gN - 0.3), (frN.L, gN - 0.3), (frN.L, EAVE_NE), (0, EAVE_NE)], hN, WT, STONE, NE)
band(NE, frN, -0.42, frN.L + 0.0, FL - 0.15, FL + 0.1, WT + 0.1)          # water table
band(NE, frN, 0.0, frN.L, BELT - 0.25, BELT, WT + 0.12)                   # belt course
cornice(NE, frN, -0.4, frN.L + WT, EAVE_NE)                                # eave cornice
# attic: S dormer, the central wall gable (4-window band + louvred vent), N dormer, chimney stacks flush with the wall
hDS = []
window(frN, NE, hDS, sN(520.9), 0.8, 19.85, 20.85, lintel=False)
skin(frN, [(sN(519.4), EAVE_NE), (sN(522.4), EAVE_NE), (sN(522.4), 21.27), (sN(520.9), 22.23), (sN(519.4), 21.28)],
     hDS, WT, STONE, NE)
rake(frN, sN(519.4), 21.31, sN(520.9), 22.26)
rake(frN, sN(520.9), 22.26, sN(522.4), 21.30)
hWG = []
for t in (-1.575, -0.525, 0.525, 1.575):
    window(frN, NE, hWG, sN(527.35) + t, 0.75, 20.1, 21.0, sill=False, lintel=False)
box(NE, frN, sN(527.35) - 2.05, sN(527.35) + 2.05, 0.0, WT + 0.08, 19.94, 20.1, STONE)
box(NE, frN, sN(527.35) - 2.1, sN(527.35) + 2.1, 0.0, WT + 0.05, 21.0, 21.35, STONE)
hWG.append(H(sN(527.35) - 0.6, sN(527.35) + 0.6, 22.55, 23.25))
louvre(frN, sN(527.35), 1.2, 22.55, 23.25)
skin(frN, [(sN(524.6), EAVE_NE), (sN(530.3), EAVE_NE), (sN(530.3), 21.43), (sN(527.35), 24.97), (sN(524.6), 21.53)],
     hWG, WT, STONE, NE)                          # 0.03 under the slate planes: the rake coping covers the edge
rake(frN, sN(524.6), 21.56, sN(527.35), 25.0)
rake(frN, sN(527.35), 25.0, sN(530.3), 21.46)
hDN = []
window(frN, NE, hDN, sN(533.0), 0.7, 19.75, 20.35, sill=False, lintel=False)
skin(frN, [(sN(531.9), EAVE_NE), (sN(537.6), EAVE_NE), (sN(537.6), 19.57), (sN(531.9), 20.85)], hDN, WT, STONE, NE)
rake(frN, sN(531.9), 20.85, sN(537.6), 19.57)
for name, u0, u1, v0, v1, top in CHIMNEYS:       # the two stacks flanking the wall gable rise from the wall face
    if name in ("M_Chimney_NE_S", "M_Chimney_NE_N"):
        box(NE, frN, sN(v0), sN(v1), 0.0, WT, EAVE_NE, top - 0.45, STONE)
for v in (523.75, 535.3):                        # downspouts
    box(TD, frN, sN(v) - 0.05, sN(v) + 0.05, WT, WT + 0.1, gN, EAVE_NE - 0.3, WHITE)
# back wing on Bellefield (flush with the house face, roof 15.6): one 1-over-1 window like the house ground floor
frNW_ = Fr((-275.7, 538.1), (-275.7, 541.7))     # s = v - 538.1
hNW_ = []
window(frNW_, NE, hNW_, 540.0 - 538.1, 1.0, 12.0, 14.1)
basement(frNW_, NE, hNW_, 540.0 - 538.1, 1.0, 11.0, grade(-275.4, 540.0))
gW = gmin_along(frNW_, 0, frNW_.L)
skin(frNW_, [(0, gW - 0.3), (frNW_.L + 0.25, gW - 0.3), (frNW_.L + 0.25, 15.45), (0, 15.45)], hNW_, WT, STONE, NE)
box(TD, frNW_, 0.0, frNW_.L + 0.33, -0.1, WT + 0.08, 15.45, 15.62, STONE)                 # coping
band(NE, frNW_, 0.0, frNW_.L + 0.25, FL - 0.15, FL + 0.1, WT + 0.1)


# ================================================================== REAR (NW): house above the wing, wing, addition
frR = Fr((-275.7, 538.1), (-289.5, 538.1))       # s = -275.7 - u, L 13.8
hR = []
for u in (-278.6, -283.3):
    window(frR, NW, hR, -275.7 - u, 0.95, 16.05, 17.5)
skin(frR, [(-WT, 15.6), (9.3, 15.6), (9.3, EAVE_NW), (-WT, EAVE_NW)], hR, WT, STONE, NW)
skin(frR, [(9.3, 15.6), (12.25, 15.6), (12.25, EAVE_NWB), (9.3, EAVE_NWB)], [], WT, STONE, NW)
skin(frR, [(12.25, ADD_TOP), (frR.L + WT, ADD_TOP), (frR.L + WT, EAVE_NWB), (12.25, EAVE_NWB)], [], WT, STONE, NW)
cornice(NW, frR, -WT, 9.3, EAVE_NW)
cornice(NW, frR, 9.3, frR.L + WT, EAVE_NWB)

# wing NW faces
frWE = Fr((-275.7, 541.7), (-280.2, 541.7))      # Wing_E, top 15.6
hWE = []
window(frWE, NW, hWE, 2.3, 0.9, 12.0, 14.0)
gWE = gmin_along(frWE, 0, frWE.L)
skin(frWE, [(0, gWE - 0.3), (frWE.L, gWE - 0.3), (frWE.L, 15.45), (0, 15.45)], hWE, 0.25, STONE, NW)
box(TD, frWE, -0.08, frWE.L, -0.1, 0.33, 15.45, 15.62, STONE)
# the low rear wing stands right at the lidar edge (2.5 m walls): its skins are set into the massing plane
frWL = Fr((-280.2 - 0.25, 541.7), (-280.2 - 0.25, 545.6))      # Wing_Low NE face, shed 16.14 -> 13.02
hWL = []
window(frWL, NE, hWL, 1.6, 0.9, 11.6, 13.4, wt=0.25, wg=0.25)      # flush on the massing face (no skin)
TOP_WL = lambda v: 15.9 - 0.8 * (v - 542.0)
beam(TD, frWL.P(0.0, 0.07, TOP_WL(541.7) - 0.05), frWL.P(frWL.L, 0.07, TOP_WL(545.6) - 0.05), 0.36, 0.2, STONE)
frWW = Fr((-280.2 - 0.25, 545.6 - 0.25), (-287.95, 545.6 - 0.25))   # Wing_Low (13.02) + Wing_W (14.18) rear faces
hWW = []
window(frWW, NW, hWW, 1.5, 0.9, 11.4, 12.6, wt=0.25, wg=0.25)
window(frWW, NW, hWW, 5.0, 1.0, 11.6, 13.5, wt=0.25, wg=0.25)
box(TD, frWW, 0.0, 2.75, -0.15, 0.25, 12.87, 13.02, STONE)
box(TD, frWW, 2.75, frWW.L, -0.15, 0.25, 14.03, 14.18, STONE)

# addition rear walls and the stair / elevator box: plain buff stretcher-bond brick (rear SV, Nov 2020), flat brick
# parapet with a thin stone coping, no cornice or base course
def blank(fr, mb, holes, sc, wd, z0, z1):
    """opening filled with a cream painted panel set 0.1 m back from the face"""
    holes.append(H(sc - wd / 2, sc + wd / 2, z0, z1))
    box(mb, fr, sc - wd / 2, sc + wd / 2, WT - 0.13, WT - 0.1, z0, z1, WHITE)


def panel_door(fr, mb, sc, wd, z0, z1, m=WHITE, leaves=2):
    """solid painted door leaves (raised panels) on the massing plane"""
    for k in range(leaves):
        s0 = sc - wd / 2 + k * wd / leaves
        s1 = s0 + wd / leaves
        box(mb, fr, s0 + 0.01, s1 - 0.01, 0.0, 0.06, z0, z1, m)
        for zp0, zp1 in ((z0 + 0.25, (z0 + z1) / 2 - 0.1), ((z0 + z1) / 2 + 0.1, z1 - 0.2)):
            box(WD, fr, s0 + 0.12, s1 - 0.12, 0.06, 0.09, zp0, zp1, m)
    box(WD, fr, sc - 0.05, sc + 0.05, 0.06, 0.12, z0 + 0.95, z0 + 1.15, BRONZE)        # pull handles


ADD_REAR = [((-287.95, 545.45), (-295.0, 545.45), 0.0, -WT), ((-295.0, 545.45), (-295.0, 548.5), 0.0, WT),
            ((-295.0, 548.5), (-299.9, 548.5), 0.0, WT), ((-299.9, 548.5), (-299.9, 545.45), 0.0, -WT),
            ((-299.9, 545.45), (-304.75, 545.45), 0.0, WT)]
BP = NS["BACK_PORCH"]
DECK_TOP = 13.75                                 # fire-stair landing (lidar 13.7-14.1 with the rail)
UP_DOOR_S = -287.95 - (-289.7)                   # upper door behind the landing, on the addition rear wall
REAR_DOOR_S = -299.9 - (-302.4)                  # the real at-grade back door, SW of the stair box
rear_door = {}
for k, (p0, p1, e0, e1) in enumerate(ADD_REAR):
    fr = Fr(p0, p1)
    g = gmin_along(fr, 0, fr.L)
    s1 = fr.L + e1
    holes = []
    if k == 0:                                   # upper fire-stair door (solid, dark), sill on the deck
        holes.append(H(UP_DOOR_S - 0.5, UP_DOOR_S + 0.5, DECK_TOP, DECK_TOP + 2.1))
        panel_door(fr, NW, UP_DOOR_S, 1.0, DECK_TOP, DECK_TOP + 2.1, m=BRONZE, leaves=1)
        box(NW, fr, UP_DOOR_S - 0.6, UP_DOOR_S + 0.6, 0.0, WT + 0.04, DECK_TOP + 2.1, DECK_TOP + 2.3, STONE)
    if k == 2:                                   # stair box, lot face: ground-floor window + vent panel near the top
        window(fr, NW, holes, fr.L / 2, 1.0, g + 1.3, g + 2.7, lintel=False)
        holes.append(H(fr.L / 2 - 0.5, fr.L / 2 + 0.5, 16.2, 16.8))
        louvre(fr, fr.L / 2, 1.0, 16.2, 16.8, m=WHITE)
    if k == 4:                                   # the back door: cream solid double door, louvre over, concrete landing
        gd = max(grade(*fr.uv(sc_, w_)) for sc_ in (REAR_DOOR_S - 1.3, REAR_DOOR_S + 1.3) for w_ in (WT, WT + 1.5))
        RD_SILL = round(gd + 0.30, 3)
        holes.append(H(REAR_DOOR_S - 0.9, REAR_DOOR_S + 0.9, RD_SILL, RD_SILL + 2.2))
        panel_door(fr, NW, REAR_DOOR_S, 1.8, RD_SILL, RD_SILL + 2.2)
        box(NW, fr, REAR_DOOR_S - 1.0, REAR_DOOR_S + 1.0, 0.0, WT + 0.04, RD_SILL + 2.2, RD_SILL + 2.4, STONE)
        LV0 = max(13.0, RD_SILL + 2.4 + 0.05)
        holes.append(H(REAR_DOOR_S - 0.6, REAR_DOOR_S + 0.6, LV0, LV0 + 0.6))
        louvre(fr, REAR_DOOR_S, 1.2, LV0, LV0 + 0.6, m=WHITE)
        # landing 2.6 x 1.5 (collides), 2 risers of 0.15 down its NE end (towards the stair box)
        box(NW, fr, REAR_DOOR_S - 1.3, REAR_DOOR_S + 1.3, WT, WT + 1.5, gd - 0.4, RD_SILL, STONE)
        box(NW, fr, REAR_DOOR_S - 1.3 - 0.32, REAR_DOOR_S - 1.3, WT, WT + 1.5, gd - 0.4, RD_SILL - 0.15, STONE)
        rear_door.update(s=REAR_DOOR_S, sill=RD_SILL, grade=gd)
    skin(fr, [(e0, g - 0.3), (s1, g - 0.3), (s1, PAR), (e0, PAR)], holes, WT, BRICK, NW)
    box(TD, fr, e0, s1 + max(e1, 0) * 0.27, -0.12, WT + 0.08, PAR, PAR + 0.13, STONE)

# exterior steel fire stair at the addition / wing corner (was modelled as a vestibule): the upper landing in front of
# the upper door on BACK_PORCH's plan, deck on posts, guard rail, one flight running NE (+u) down to the lot.
# Open steelwork: TRIM_DETAIL, no collision.
DK = dict(u0=BP["u0"], u1=BP["u1"], v0=BP["v0"] + WT + 0.02, v1=BP["v1"])
frD = Fr((DK["u0"], DK["v0"]), d=(1.0, 0.0))     # n = (0, -1): w = v0 - v
DW = DK["v1"] - DK["v0"]
box(TD, frD, 0.0, DK["u1"] - DK["u0"], -DW, 0.0, DECK_TOP - 0.2, DECK_TOP, BRONZE)                    # deck + joists
for su in (0.05, DK["u1"] - DK["u0"] - 0.15):
    for sw in (-DW + 0.05, -0.15):
        g_p = grade(*frD.uv(su + 0.05, sw + 0.05))
        box(TD, frD, su, su + 0.1, sw, sw + 0.1, g_p - 0.1, DECK_TOP - 0.2, BRONZE)                       # posts
RAIL_TOP = 14.65
for pa, pb in (((DK["u0"], DK["v1"]), (DK["u1"], DK["v1"])), ((DK["u0"], DK["v0"]), (DK["u0"], DK["v1"]))):
    beam(TD, P3(*pa, RAIL_TOP), P3(*pb, RAIL_TOP), 0.05, 0.05, BRONZE)                                    # top rail
    beam(TD, P3(*pa, (DECK_TOP + RAIL_TOP) / 2), P3(*pb, (DECK_TOP + RAIL_TOP) / 2), 0.03, 0.03, BRONZE)  # mid rail
    for t_ in np.linspace(0, 1, 5):
        pu, pv = pa[0] + (pb[0] - pa[0]) * t_, pa[1] + (pb[1] - pa[1]) * t_
        fr_p = Fr((pu - 0.025, pv - 0.025), d=(1.0, 0.0))
        box(TD, fr_p, 0, 0.05, -0.05, 0.0, DECK_TOP, RAIL_TOP, BRONZE)
# the flight: from the deck's NE edge down toward +u, 1.0 m wide along the outer edge of the landing
FV0, FV1 = DK["v1"] - 1.05, DK["v1"] - 0.05
G_SF = grade(DK["u1"] + 4.0, (FV0 + FV1) / 2)
N_SR = int(math.ceil((DECK_TOP - G_SF) / 0.185))
SR = (DECK_TOP - G_SF) / N_SR
ST = 0.25
frF = Fr((DK["u1"], FV0), d=(1.0, 0.0))          # n = (0, -1): w = FV0 - v
for k in range(1, N_SR):
    zt = DECK_TOP - k * SR
    box(TD, frF, (k - 1) * ST, k * ST, -(FV1 - FV0), 0.0, zt - 0.04, zt, BRONZE)                       # treads
F_END = (N_SR - 1) * ST
for vv in (FV0 + 0.04, FV1 - 0.04):              # stringers, handrails
    beam(TD, P3(DK["u1"], vv, DECK_TOP - 0.15), P3(DK["u1"] + F_END + 0.2, vv, G_SF), 0.06, 0.25, BRONZE)
    beam(TD, P3(DK["u1"], vv, DECK_TOP + 0.9), P3(DK["u1"] + F_END, vv, G_SF + SR + 0.9), 0.05, 0.05, BRONZE)
    for s_ in np.linspace(0.1, F_END - 0.1, 4):
        zt = DECK_TOP - (s_ / ST) * SR
        fr_p = Fr((DK["u1"] + s_ - 0.025, vv - 0.025), d=(1.0, 0.0))
        box(TD, fr_p, 0, 0.05, -0.05, 0.0, zt, zt + 0.9, BRONZE)


# ================================================================== SW (parking lot): addition side + house above it
# Street View from the Pitt lot (Nov 2020, head-on): buff stretcher-bond brick, flat parapet with a thin coping, no
# cornice / base course. High row: 12 blanked panels in 4 groups of 3; mid row: 6 openings (2 blanked); basement:
# 4 segmental windows (the one nearest Fifth blanked). Only the last 0.6 m by Fifth Ave is the stone front's return.
frS = Fr((-304.75, 545.45), (-304.75, 514.4))    # s = 545.45 - v, L 31.05
gS = gmin_along(frS, 0, frS.L)
hS = []
for gc in (5.3, 11.0, 16.8, 22.7):               # high row: 3 x (1.3 x 1.0) cream panels per group
    for t_ in (-1.45, 0.0, 1.45):
        blank(frS, SW, hS, gc + t_, 1.3, 14.9, 15.9)
    box(SW, frS, gc - 2.15, gc + 2.15, 0.0, WT + 0.04, 14.78, 14.9, BRICK)                 # soldier sill
for sc, is_blank in ((4.5, True), (9.7, False), (12.3, True), (17.9, False), (22.7, False), (27.7, False)):
    if is_blank:
        blank(frS, SW, hS, sc, 1.6, 12.2, 13.8)
        box(SW, frS, sc - 0.9, sc + 0.9, 0.0, WT + 0.06, 12.08, 12.2, STONE)
    else:
        window(frS, SW, hS, sc, 1.6, 12.2, 13.8, cols=2, rows=(), lintel=False)
for sc, is_blank in ((11.1, False), (17.2, False), (23.2, False), (29.2, True)):     # basement, segmental heads
    z0 = max(9.8, grade(*frS.uv(sc, 0.5)) + 0.12)
    if is_blank:
        blank(frS, SW, hS, sc, 1.8, z0, 10.7)
    else:
        hS.append(H(sc - 0.9, sc + 0.9, z0, 10.7))
        sash(frS, sc, 1.8, z0, 10.7, SW, cols=2)
        box(SW, frS, sc - 1.0, sc + 1.0, 0.0, WT + 0.06, z0 - 0.12, z0, STONE)
    SEG_R = 2.125                                # segmental brick arch: springs at the head corners, rise 0.2
    SEG_A = math.acos(1.0 / SEG_R)
    ring(SW, frS, sc, SEG_R, SEG_R + 0.22, 10.7 - math.sqrt(SEG_R ** 2 - 1.0), WT, WT + 0.03, BRICK, 5,
         SEG_A, math.pi - SEG_A)
S_STONE = frS.L - 0.6
skin(frS, [(0, gS - 0.3), (S_STONE, gS - 0.3), (S_STONE, PAR), (0, PAR)], hS, WT, BRICK, SW)
skin(frS, [(S_STONE, gS - 0.3), (frS.L + WT, gS - 0.3), (frS.L + WT, PAR), (S_STONE, PAR)], [], WT, STONE, SW)
box(TD, frS, 0.0, frS.L + WT + 0.08, -0.12, WT + 0.08, PAR, PAR + 0.13, STONE)

frHS = Fr((-289.5, 538.1), (-289.5, 518.2))      # house SW wall above the addition roof, s = 538.1 - v


def sS(v):
    return 538.1 - v


hNB = []
window(frHS, SW, hNB, 2.2, 0.85, 20.5, 21.7)
skin(frHS, [(0, ADD_TOP), (sS(534.1), ADD_TOP), (sS(534.1), 23.22), (sS(537.3), 23.22), (0, EAVE_NWB)], hNB, WT,
     STONE, SW)
skin(frHS, [(sS(534.1), ADD_TOP), (frHS.L + WT, ADD_TOP), (frHS.L + WT, EAVE_SW), (sS(534.1), EAVE_SW)], [], WT,
     STONE, SW)
cornice(SW, frHS, sS(534.1), frHS.L + WT, EAVE_SW, big=False)
hSG = []
for t in (-0.55, 0.55):
    window(frHS, SW, hSG, sS(526.03) + t, 0.8, 19.8, 20.9, sill=False)
skin(frHS, [(sS(531.2), EAVE_SW), (sS(520.8), EAVE_SW), (sS(520.8), 18.95), (sS(526.03), 24.16), (sS(531.2), 18.78)],
     hSG, WT, STONE, SW)
rake(frHS, sS(531.2), 18.78, sS(526.03), 24.16)
rake(frHS, sS(526.03), 24.16, sS(520.8), 18.95)
box(TD, frHS, sS(534.1), sS(534.1) + 0.1, -0.1, WT + 0.15, 23.05, 23.3, STONE)


# ================================================================== ROOFS: ridge + hip rolls, chimney caps, NW block deck
UC = NS["MAIN"]["uc"]
ZR = NS["MAIN"]["h"]
KW, KE = NS["MAIN"]["kw"], NS["MAIN"]["ke"]


def roll(p0, p1, wd=0.24, ht=0.14):
    beam(RD, (p0[0], p0[1], p0[2] + 0.05), (p1[0], p1[1], p1[2] + 0.05), wd, ht, BRONZE)


roll(P3(UC, 525.01, ZR), P3(UC, 531.44, ZR))                                        # main ridge
roll(P3(-279.99, 518.18, 24.22), P3(-279.99, 522.74, 24.22))                        # Fifth gable ridge
roll(P3(-289.52, 526.03, 24.16), P3(-284.74, 526.03, 24.16))                        # SW cross gable ridge
roll(P3(-275.68, 527.35, 25.0), P3(-280.5, 527.35, 25.0))                           # Bellefield wall gable ridge
roll(P3(-285.8, 518.18, 22.37), P3(-285.8, 521.8, 22.37), 0.2, 0.12)                # Fifth dormer ridge
roll(P3(-275.68, 520.9, 22.26), P3(-279.0, 520.9, 22.26), 0.2, 0.12)                # Bellefield S dormer ridge


def hip(z_top, z_bot, side, end):
    """hip line between the W/E main slope and the SE/NW hip plane, from z_top down to z_bot"""
    pts = []
    for z in (z_top, z_bot):
        u = UC - (ZR - z) / KW if side == "W" else UC + (ZR - z) / KE
        v = (z + 628.226) / 1.248 if end == "SE" else (614.238 - z) / 1.105
        pts.append(P3(u, v, z))
    roll(*pts)


hip(ZR, EAVE_SE + 0.02, "W", "SE")
hip(ZR, 24.25, "E", "SE")
hip(ZR, 23.3, "W", "NW")
hip(ZR, EAVE_NW + 0.02, "E", "NW")
for name, u0, u1, v0, v1, top in CHIMNEYS:       # corbelled stone caps (never above the lidar stack top)
    if name in ("M_Chimney_NE_S", "M_Chimney_NE_N"):
        u1 += WT
    fr = Fr((u0, v0), d=(1.0, 0.0))              # n = (0, -1): w = v0 - v
    box(RF, fr, -0.12, u1 - u0 + 0.12, -(v1 - v0) - 0.12, 0.12, top - 0.5, top - 0.2, STONE)
    box(RF, fr, -0.05, u1 - u0 + 0.05, -(v1 - v0) - 0.05, 0.05, top - 0.2, top - 0.14, STONE)
    for k in range(max(1, int(round((u1 - u0) / 0.6)))):                           # flue pots
        n_ = max(1, int(round((u1 - u0) / 0.6)))
        s0 = (u1 - u0) * (k + 0.5) / n_ - 0.11
        box(RD, fr, s0, s0 + 0.22, -(v1 - v0) / 2 - 0.11, -(v1 - v0) / 2 + 0.11, top - 0.16, top, BRONZE)
# NW block flat deck: a metal-capped edge round the 23.25 deck
NWB = NS["NWB"]
frB = Fr((NWB["u0"], NWB["v0"]), d=(1.0, 0.0))
for s0, s1, w0, w1 in ((0, NWB["u1"] - NWB["u0"], -0.1, 0.06),
                       (NWB["u1"] - NWB["u0"] - 0.06, NWB["u1"] - NWB["u0"] + 0.04, -(NWB["mansard_v"] - NWB["v0"]), 0.06)):
    box(RD, frB, s0, s1, w0, w1, 23.18, 23.32, BRONZE)
# addition roof: plain black membrane (lidar 17.27-17.33 everywhere: no hatches or units)


# ================================================================== build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "ROOF_DETAIL"}
for k, mb in B.items():
    mb.mesh(f"{PARENT}_{k}", COLLS[k])
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print(f"FACADES: model triangles {tris}; stair {N_RISE} risers of {RISE:.3f} from {FL} to foot grade {G_FOOT:.2f} "
      f"(foot s {ST_FOOT:.2f} = u {-287.3 + ST_FOOT:.2f}); rear door {rear_door}; fire stair {N_SR} x {SR:.3f} "
      f"to grade {G_SF:.2f} at u {DK['u1'] + F_END:.2f}; "
      f"addition grade min {gA:.2f}; NE grade min {gN:.2f}")
bpy.ops.wm.save_mainfile()

"""Pittsburgh Public Schools Administration Building (341 S Bellefield Ave, 1927) PASS 2: facades + roofs.
Not a CMU building (cmu:false). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/pps_admin_building.blend \
        --python blender/reference/pps_admin_building/src/facades.py

1. re-runs massing.py in-process (no save, no verify) with the four outer wall prisms inset WT = 0.30 m, so the
   facade skins built here (w -WT..0) restore the measured wall line and every opening is a real reveal;
2. rebuilds PPS_ADMIN_BUILDING_FACADE_{W,E,N,S,COURT}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _ROOF_DETAIL and the
   sign panels SIGN_1..3;
3. box UVs (1 unit = 1 m) on everything, saves.

Wall frames (world): each outer wall runs from its start corner (S from SW, E from SE, N from NE, W from NW, i.e.
left to right as seen from the street), s along the wall, w outward from the measured wall face (w = 0), z up.
Corners are mitred: within 1 m of a corner, s is sheared by w * tan so runs and skins meet on the bisector.

Imagery (reference only, nothing saved or traced): Google Street View Dec 2024 on S Bellefield Ave (head-on at the
main door, obliques from the centre and from the south end), Nov 2024 on S Dithridge St (entrance) and Filmore St
(close-up of the base and the NE corner), Sep 2026 from Forbes Ave (S face behind the lawn trees). Levels are scaled
from those views between the lidar eave (22.0 wall top) and the DEM sidewalk at the doors; bay positions from
bearings (see NOTES.md, "Facades").
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG = "pps_admin_building"
SRC = ROOT / f"blender/reference/{SLUG}/src"
PARENT = "PPS_ADMIN_BUILDING"
WT = 0.30                                        # skin depth = window reveal

# ---- fresh massing with the outer walls inset by WT (courtyard walls, roofs, pavilions unchanged)
_ms = (SRC / "massing.py").read_text(encoding="utf-8")
_old = "WALL_O = [shift(l, OVERHANG) for l in OUT]"
assert _old in _ms, "massing.py wall line changed: update facades.py"
_ms = _ms.replace(_old, f"WALL_O = [shift(l, OVERHANG + {WT}) for l in OUT]")
NS = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
Gm = NS["G"]
DEM = NS["dem"]
NX, X0, Y0, CELL, DZ = DEM["nx"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
Z_SOFFIT, Z_EAVE, Z_RIDGE = NS["Z_SOFFIT"], NS["Z_EAVE"], NS["Z_RIDGE"]
CW = [Gm(*p) for p in NS["ring"]([NS["shift"](l, NS["OVERHANG"]) for l in NS["OUT"]])]   # true wall corners
CI = [Gm(*p) for p in NS["C_WI"]]                                                       # courtyard wall corners
C_OUT = [Gm(*p) for p in NS["C_OUT"]]
C_INN = [Gm(*p) for p in NS["C_INN"]]
C_MID = [Gm(*p) for p in NS["C_MID"]]
V_ANNEX_N, Z_ANNEX = NS["V_ANNEX_N"], NS["Z_ANNEX"]
_c, _s = math.cos(math.radians(NS["TH"])), math.sin(math.radians(NS["TH"]))


def to_grid(x, y):
    dx, dy = x - NS["OX"], y - NS["OY"]
    return (dx * _c + dy * _s, -dx * _s + dy * _c)


def grade(x, y):
    """bilinear lidar ground (the REF_terrain source) at world (x, y)"""
    fi, fj = (x - X0) / CELL, (y - Y0) / CELL
    i0, j0 = int(math.floor(fi)), int(math.floor(fj))
    a, b = fi - i0, fj - j0
    z = lambda i, j: DZ[j * NX + i]
    return float(z(i0, j0) * (1 - a) * (1 - b) + z(i0 + 1, j0) * a * (1 - b) + z(i0, j0 + 1) * (1 - a) * b
                 + z(i0 + 1, j0 + 1) * a * b)


# ------------------------------------------------------------------ materials (8 in all, shared names/values)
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


STONE, TILE = "MAT_Limestone", "MAT_RoofTileRed"            # massing.py values
GLASS, WHITE, BRONZE = "MAT_Glass", "MAT_TrimWhite", "MAT_DarkBronze"
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)       # shared values
mat(WHITE, (0.86, 0.86, 0.83), 0.7)                          # painted sash / casement frames (Street View: white)
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)                    # doors, lanterns, iron balconettes, fanlight grille


# ------------------------------------------------------------------ geometry builder
class Fr:
    """wall frame in world xy: origin o, unit d along the wall, unit n outward; ends mitred by tangents a (start),
    b (end) over the first / last metre"""

    def __init__(s, o, d, n, L, a=0.0, b=0.0):
        s.o, s.d, s.n, s.L, s.a, s.b = o, d, n, L, a, b

    def xy(s, ss, w):
        m = s.a * max(0.0, 1.0 - ss) + s.b * max(0.0, 1.0 - (s.L - ss))
        t = ss + w * m
        return (s.o[0] + t * s.d[0] + w * s.n[0], s.o[1] + t * s.d[1] + w * s.n[1])

    def P(s, ss, w, z):
        return (*s.xy(ss, w), z)

    def N3(s):
        return (s.n[0], s.n[1], 0.0)


class MB:
    """one output object; convex solids (faces oriented away from the solid's centroid) and one-sided quads"""

    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def solid(s, pts, faces, m, skip=()):
        P = [np.array(p, float) for p in pts]
        cen = sum(P) / len(P)
        mi = s._mi(m)
        for k, f in enumerate(faces):
            if k in skip:
                continue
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

    def poly(s, pts, m, nrm):
        P = [np.array(p, float) for p in pts]
        n = np.zeros(3)
        for i in range(1, len(P) - 1):
            n += np.cross(P[i] - P[0], P[i + 1] - P[0])
        if n @ np.array(nrm, float) < 0:
            P = P[::-1]
        base = len(s.v)
        s.v += [tuple(p) for p in P]
        s.f.append(tuple(range(base, base + len(P))))
        s.m.append(s._mi(m))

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


def box_uv(me, M=None):
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    R = M.to_3x3() if M is not None else None
    for p in me.polygons:
        n = R @ p.normal if R is not None else p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if M is not None:
                co = M @ co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def prism_faces(n):
    return [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]


def ext(mb, fr, poly_sz, w0, w1, m, back=True):
    """convex polygon in (s, z) extruded from w0 to w1 (back=False drops the w0 face, which sits on the wall)"""
    if len(poly_sz) < 3 or w1 - w0 < 1e-5:
        return
    pts = [fr.P(a, w0, z) for a, z in poly_sz] + [fr.P(a, w1, z) for a, z in poly_sz]
    mb.solid(pts, prism_faces(len(poly_sz)), m, skip=() if back else (0,))


def ext_sw(mb, fr, poly_sw, z0, z1, m):
    """convex polygon in plan (s, w) extruded from z0 to z1"""
    pts = [fr.P(a, w, z0) for a, w in poly_sw] + [fr.P(a, w, z1) for a, w in poly_sw]
    mb.solid(pts, prism_faces(len(poly_sw)), m)


def box(mb, fr, s0, s1, w0, w1, z0, z1, m, back=True):
    if s1 - s0 > 1e-4 and w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
        ext(mb, fr, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], w0, w1, m, back)


def flat(mb, fr, poly_sz, w, m):
    """one-sided polygon in the plane w, facing out"""
    mb.poly([fr.P(a, w, z) for a, z in poly_sz], m, fr.N3())


def semi(sc, r, zs, n):
    return [(sc - r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def ring(mb, fr, sc, r0, r1, zs, w0, w1, m, n=10, a0=0.0, a1=math.pi):
    for k in range(n):
        t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        ext(mb, fr, [(sc + r0 * math.cos(t0), zs + r0 * math.sin(t0)), (sc + r1 * math.cos(t0), zs + r1 * math.sin(t0)),
                     (sc + r1 * math.cos(t1), zs + r1 * math.sin(t1)), (sc + r0 * math.cos(t1), zs + r0 * math.sin(t1))],
            w0, w1, m, back=False)


def ell(sc, zc, ax, az, n):
    return [(sc + ax * math.cos(2 * math.pi * k / n), zc + az * math.sin(2 * math.pi * k / n)) for k in range(n)]


def ering(mb, fr, sc, zc, ax, az, t, w0, w1, m, n=16):
    """elliptical ring surround (inner half axes ax, az; band width t) on the wall face"""
    a, b = ell(sc, zc, ax, az, n), ell(sc, zc, ax + t, az + t, n)
    for k in range(n):
        ext(mb, fr, [a[k], b[k], b[(k + 1) % n], a[(k + 1) % n]], w0, w1, m, back=False)


def oculus(fr, holes, sc, zc, ax, az, n=16):
    """oval / round window: a rectangular skin hole, reveal infill between the rectangle and the ellipse, white frame
    + glass on the GW plane, stone ring on the face. Everything but the hole goes in the no-collide detail."""
    holes.append(H(sc - ax, sc + ax, zc - az, zc + az))
    pts = ell(sc, zc, ax, az, n)                          # n even: angles 0 and pi are vertices, no segment crosses zc
    for k in range(n):
        (sa, za), (sb, zb_) = pts[k], pts[(k + 1) % n]
        ze = zc + az if za + zb_ > 2 * zc else zc - az
        ext(TD, fr, [(sa, za), (sb, zb_), (sb, ze), (sa, ze)], -WT, 0.0, STONE, back=False)
    flat(WD, fr, ell(sc, zc, ax, az, n), GW, WHITE)
    flat(WD, fr, ell(sc, zc, ax - 0.07, az - 0.07, n), GW + 0.01, GLASS)
    ering(TD, fr, sc, zc, ax, az, 0.16, 0.0, 0.07, STONE, n)
    box(TD, fr, sc - 0.1, sc + 0.1, 0.0, 0.1, zc + az + 0.06, zc + az + 0.3, STONE, back=False)   # keystone


def disc(mb, fr, sc, zc, r, w0, w1, m, n=10):
    ext(mb, fr, [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)],
        w0, w1, m, back=False)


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


def H(s0, s1, z0, z1, r=None):
    """opening: rectangle s0..s1 x z0..z1; r = radius of a round head whose crown is z1"""
    return (s0, s1, z0, z1, r)


def skin(fr, outline, holes, m, mb):
    """wall skin w -WT..0 over the convex outline [(s, z)] minus the holes (round heads get spandrel infill)"""
    outline = ccw(outline)
    smin, smax = min(p[0] for p in outline), max(p[0] for p in outline)
    zmin, zmax = min(p[1] for p in outline), max(p[1] for p in outline)
    rects = []
    for s0, s1, z0, z1, r in holes:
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
                ext(mb, fr, poly, -WT, 0.0, m)
    for s0, s1, z0, z1, r in holes:
        if not r:
            continue
        sc, zs, n = (s0 + s1) / 2, z1 - r, 12
        pts = semi(sc, r, zs, n)
        for k in range(n):
            (sa, za), (sb, zb_) = pts[k], pts[k + 1]
            poly = clip([(sa, za), (sb, zb_), (sb, z1), (sa, z1)], outline)
            if len(poly) >= 3 and abs(area2(poly)) > 1e-6:
                ext(mb, fr, poly, -WT, 0.0, m)


def cut_runs(a, b, gaps):
    """[a, b] minus the gap intervals -> list of (s0, s1)"""
    out, cur = [], a
    for g0, g1 in sorted(gaps):
        if g1 <= cur or g0 >= b:
            continue
        if g0 > cur:
            out.append((cur, g0))
        cur = max(cur, g1)
    if cur < b:
        out.append((cur, b))
    return [(x, y) for x, y in out if y - x > 0.02]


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


SIDES = ("S", "E", "N", "W")
KEYS = tuple(f"FACADE_{k}" for k in SIDES) + ("FACADE_COURT", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL", "ROOF_DETAIL")
COLLS = {k: coll_of(f"{PARENT}_{k}") for k in KEYS}
B = {k: MB() for k in KEYS}
WD, TD, RD, RF = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["ROOF_DETAIL"], B["ROOFS"]


# ================================================================== levels (z, NAVD88 - 272 frame), level all round
# Scaled from the head-on Bellefield view (door sill 3.6-4.0 DEM, tile edge 22.40 lidar) and checked on Dithridge.
STRING = (10.45, 10.85)          # moulded string course = top of the rusticated base
GF = (8.00, 9.60)                # raised ground-floor windows in the base
BSM = (5.00, 5.80)               # semi-basement windows, only where the sidewalk is low enough (W, S, SE)
PN = (11.60, 14.00)              # piano nobile: tall casements with cornice hoods on consoles
F2 = (15.55, 17.35)              # second floor: plainer casements with sills
ATT_BAND = (18.00, 18.25)        # band course under the attic
ATT = (18.55, 19.35)             # attic row of small near-square windows
COR = (21.20, 22.00)             # crown cornice under the tile eave (soffit 22.00 = massing)
COURSE = 0.60                    # rustication course height (Filmore close-up), channel 0.06
W_PN, W_F2, W_ATT, W_GF, W_BSM = 1.30, 1.20, 1.00, 1.10, 1.00
GW = -0.20                       # glass / frame plane inside the 0.30 reveal
E_END = 4.0                      # end-bay window axis from each corner (Bellefield S end, NE corner)
FIRST, PITCH = 9.0, 5.3          # first regular bay from the centre-bay axis, regular bay pitch (W and E)
QUOIN = (4.0, 4.9, 5.3)          # centre-bay quoin strips: inner edge, short / long block outer edge from the axis
# end bays on W / E / N (review fix 1; Bellefield S end Dec 2024, NE corner Nov 2024): one tall window from the balcony
# to 16.0, a big pediment on consoles 16.18-17.3, no second-floor window, an oval oculus in the attic storey,
# a quoin strip on the inner side of the bay and quoins on every outer corner from the string course to the cornice
END_W, END_TOP = 1.40, 16.00
END_PED = (16.18, 0.65)          # pediment base z, rise (top of the raking lip ~17.33)
OCU_END = (19.00, 0.50, 0.35)    # oval oculus: centre z, half width, half height (~1.0 x 0.7)
END_QUOIN = 2.3                  # inner quoin strip edge from the end-bay axis (blocks run toward the wall centre)
# Forbes-side (S) middle bays (review fix 3; Sep 2026 view behind the lawn trees: 3 arches seen, 5 bays assumed)
S_ARCH = (1.60, 11.60, 16.80)    # round-headed piano-nobile opening: width, sill, crown (r 0.8)
OCU_S = (18.95, 0.40)            # round attic oculi between the attic rectangles: z, r
RUST_BLOCK = 1.40                # rusticated base block length (staggered half a block per course; review low 1)


# ================================================================== wall frames
def unit(v):
    L = math.hypot(*v)
    return (v[0] / L, v[1] / L)


FR, LEN, RAW = {}, {}, {}
for i, sd in enumerate(SIDES):
    A, Bc = CW[i], CW[(i + 1) % 4]
    d = unit((Bc[0] - A[0], Bc[1] - A[1]))
    RAW[sd] = [A, d, (d[1], -d[0]), math.dist(A, Bc)]
for i, sd in enumerate(SIDES):
    o, d, n, L = RAW[sd]
    pv = RAW[SIDES[i - 1]]                         # previous wall ends at this start corner
    nx = RAW[SIDES[(i + 1) % 4]]                   # next wall starts at this end corner
    m0 = unit((pv[2][0] + n[0], pv[2][1] + n[1]))
    m1 = unit((n[0] + nx[2][0], n[1] + nx[2][1]))
    a = (m0[0] * d[0] + m0[1] * d[1]) / (m0[0] * n[0] + m0[1] * n[1])
    b = (m1[0] * d[0] + m1[1] * d[1]) / (m1[0] * n[0] + m1[1] * n[1])
    FR[sd] = Fr(o, d, n, L, a, b)
    LEN[sd] = L


def g_at(fr, s, w=0.6):
    return grade(*fr.xy(s, w))


def gmin(fr, s0, s1, w=0.6, k=30):
    return min(g_at(fr, s, w) for s in np.linspace(s0, s1, k))


def gmax(fr, s0, s1, w=0.6, k=30):
    return max(g_at(fr, s, w) for s in np.linspace(s0, s1, k))


def s_of(fr, x, y):
    return (x - fr.o[0]) * fr.d[0] + (y - fr.o[1]) * fr.d[1]


# entrance axes = the raised pavilions' axes (Street View bearings put both doors within 1 m of them)
def pav_centre(name):
    ob = bpy.data.objects[name]
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    return (sum(v.x for v in vs) / len(vs), sum(v.y for v in vs) / len(vs))


C_W = s_of(FR["W"], *pav_centre("M_Pavilion_W"))
C_E = s_of(FR["E"], *pav_centre("M_Pavilion_E"))
CENTRE = {"W": C_W, "E": C_E, "N": None, "S": None}


def columns(sd):
    """window axes: [(s, kind)] kind = end / reg / centre"""
    L, c = LEN[sd], CENTRE[sd]
    cols = [(E_END, "end"), (L - E_END, "end")]
    if c is None:
        pitch = 6.2 if sd == "N" else 5.6          # Filmore bays are wider (close-up), Forbes side 5 bays
        n = max(1, round((L - 2 * E_END) / pitch))
        cols += [(E_END + (L - 2 * E_END) * k / n, "reg") for k in range(1, n)]
    else:
        cols.append((c, "centre"))
        s = c - FIRST
        while s >= E_END + 5.0:
            cols.append((s, "reg"))
            s -= PITCH
        s = c + FIRST
        while s <= L - E_END - 5.0:
            cols.append((s, "reg"))
            s += PITCH
    return sorted(cols)


# ------------------------------------------------------------------ window parts
def casement(fr, mb, sc, wd, z0, z1, transom=True, r=None, fw=0.07):
    """white frame plate + glass panes on the GW plane: two leaves, an upper light over a transom;
    r = round head (crown at z1)"""
    a = wd / 2
    zs = z1 - r if r else z1
    plate = [(sc - a, z0), (sc + a, z0), (sc + a, zs)] + ([] if not r else
                                                          [p for p in reversed(semi(sc, a, zs, 10))][1:-1]) + [(sc - a, zs)]
    flat(mb, fr, plate, GW, WHITE)
    zt = z0 + 0.74 * (zs - z0) if transom and not r else zs
    for s0, s1 in ((sc - a + fw, sc - fw / 2), (sc + fw / 2, sc + a - fw)):
        flat(mb, fr, [(s0, z0 + fw), (s1, z0 + fw), (s1, zt - fw / 2), (s0, zt - fw / 2)], GW + 0.01, GLASS)
    if transom and not r:
        flat(mb, fr, [(sc - a + fw, zt + fw / 2), (sc + a - fw, zt + fw / 2), (sc + a - fw, zs - fw),
                      (sc - a + fw, zs - fw)], GW + 0.01, GLASS)
    if r:
        rr = a - fw
        pts = [(sc + rr, zs + fw / 2)] + [p for p in reversed(semi(sc, rr, zs + fw / 2, 10))][1:-1] + [(sc - rr, zs + fw / 2)]
        flat(mb, fr, pts, GW + 0.01, GLASS)


def surround(fr, sc, wd, z0, z1, fw=0.18, proj=0.07, top=True):
    a = wd / 2
    box(TD, fr, sc - a - fw, sc - a, 0.0, proj, z0, z1, STONE, back=False)
    box(TD, fr, sc + a, sc + a + fw, 0.0, proj, z0, z1, STONE, back=False)
    if top:
        box(TD, fr, sc - a - fw, sc + a + fw, 0.0, proj, z1, z1 + fw, STONE, back=False)


def hood(fr, sc, wd, z, fw=0.18):
    """frieze + cornice cap over a piano-nobile window"""
    a = wd / 2 + fw
    box(TD, fr, sc - a, sc + a, 0.0, 0.08, z, z + 0.27, STONE, back=False)
    box(TD, fr, sc - a - 0.2, sc + a + 0.2, 0.0, 0.28, z + 0.27, z + 0.50, STONE, back=False)


def pediment(fr, sc, half, z, rise, proj=0.26):
    box(TD, fr, sc - half + 0.2, sc + half - 0.2, 0.0, 0.08, z, z + 0.27, STONE, back=False)
    box(TD, fr, sc - half, sc + half, 0.0, proj, z + 0.27, z + 0.42, STONE, back=False)
    ext(TD, fr, [(sc - half, z + 0.42), (sc + half, z + 0.42), (sc, z + 0.42 + rise)], 0.0, proj - 0.04, STONE, back=False)
    for sg in (-1, 1):                                  # raking cornice lip
        beam(TD, fr.P(sc + sg * (half + 0.05), proj / 2, z + 0.47), fr.P(sc, proj / 2, z + 0.47 + rise + 0.08),
             proj + 0.02, 0.12, STONE, up=(0.0, 0.0, 1.0))


def pn_sill(fr, sc, wd):
    """projecting sill on two scroll consoles with a carved panel between (Filmore close-up)"""
    a = wd / 2 + 0.3
    box(TD, fr, sc - a, sc + a, 0.0, 0.20, PN[0] - 0.18, PN[0], STONE, back=False)
    for sg in (-1, 1):
        ext(TD, fr, [(sc + sg * (a - 0.06), PN[0] - 0.18), (sc + sg * (a - 0.28), PN[0] - 0.18),
                     (sc + sg * (a - 0.24), PN[0] - 0.68), (sc + sg * (a - 0.1), PN[0] - 0.68)], 0.0, 0.16, STONE,
            back=False)
    box(TD, fr, sc - a + 0.3, sc + a - 0.3, 0.0, 0.05, PN[0] - 0.62, PN[0] - 0.22, STONE, back=False)


def balconette(fr, sc, wd, z0, ht=0.55):
    """low iron guard across the lower lights, set in the reveal"""
    a = wd / 2
    wg = GW + 0.08
    box(WD, fr, sc - a, sc + a, wg, wg + 0.03, z0 + ht - 0.04, z0 + ht, BRONZE)
    box(WD, fr, sc - a, sc + a, wg, wg + 0.03, z0 + 0.06, z0 + 0.1, BRONZE)
    for k in range(1, 8):
        s_ = sc - a + wd * k / 8
        box(WD, fr, s_ - 0.012, s_ + 0.012, wg, wg + 0.025, z0 + 0.1, z0 + ht - 0.04, BRONZE)


def balustrade(mb, fr, s0, s1, w0, w1, z0, ht=0.95, pitch=0.24):
    """stone balustrade round the front (w1) and the two sides of a balcony slab whose top is z0"""
    zr = z0 + ht
    box(mb, fr, s0, s1, w1 - 0.18, w1, zr - 0.12, zr, STONE)
    box(mb, fr, s0, s1, w1 - 0.16, w1 - 0.02, z0, z0 + 0.1, STONE)
    for sg in (s0, s1 - 0.18):
        box(mb, fr, sg, sg + 0.18, w0, w1, zr - 0.12, zr, STONE)
    n = max(2, int((s1 - s0 - 0.3) / pitch))
    for k in range(n + 1):
        s_ = s0 + 0.15 + (s1 - s0 - 0.3) * k / n
        box(mb, fr, s_ - 0.05, s_ + 0.05, w1 - 0.14, w1 - 0.04, z0 + 0.1, zr - 0.12, STONE)
    for sg in (s0 + 0.09, s1 - 0.09):
        for w_ in np.linspace(w0 + 0.15, w1 - 0.25, 2):
            box(mb, fr, sg - 0.05, sg + 0.05, w_ - 0.05, w_ + 0.05, z0 + 0.1, zr - 0.12, STONE)


def balcony(fr, sc, half, z, dep, cons):
    """slab on consoles + balustrade (end-bay windows and the Bellefield centre window)"""
    box(TD, fr, sc - half, sc + half, 0.0, dep, z - 0.28, z, STONE, back=False)
    for sg in (-1, 1):
        c_ = sc + sg * cons
        ext(TD, fr, [(c_ - 0.14, z - 0.28), (c_ + 0.14, z - 0.28), (c_ + 0.14, z - 1.0), (c_ - 0.14, z - 1.0)],
            0.0, 0.12, STONE, back=False)
        ext_sw(TD, fr, [(c_ - 0.14, 0.0), (c_ + 0.14, 0.0), (c_ + 0.14, dep - 0.1), (c_ - 0.14, dep - 0.1)],
               z - 0.55, z - 0.28, STONE)
    balustrade(TD, fr, sc - half + 0.05, sc + half - 0.05, 0.0, dep - 0.05, z)


def quoins(fr, sc_edge, sgn, z0, z1, phase=0):
    """rusticated quoin strip: alternating short / long blocks from the strip's inner edge outward (sgn);
    phase 1 starts with a long block (so the two faces of an outer corner alternate)"""
    nb = int(round((z1 - z0) / 0.6))
    hz = (z1 - z0) / nb
    for k in range(nb):
        o = QUOIN[1] - QUOIN[0] if (k + phase) % 2 == 0 else QUOIN[2] - QUOIN[0]
        s0, s1 = sorted((sc_edge, sc_edge + sgn * o))
        box(TD, fr, s0, s1, 0.0, 0.07, z0 + k * hz + 0.03, z0 + (k + 1) * hz - 0.03, STONE, back=False)


def lantern(fr, s_, z, mb=None):
    """wall lantern: iron arm and cage, glass sides"""
    mb = mb or TD
    box(mb, fr, s_ - 0.06, s_ + 0.06, 0.0, 0.40, z + 0.30, z + 0.36, BRONZE, back=False)
    box(mb, fr, s_ - 0.09, s_ + 0.09, 0.0, 0.05, z + 0.15, z + 0.55, BRONZE, back=False)
    box(mb, fr, s_ - 0.14, s_ + 0.14, 0.30, 0.58, z - 0.18, z + 0.22, GLASS)
    box(mb, fr, s_ - 0.17, s_ + 0.17, 0.27, 0.61, z + 0.22, z + 0.30, BRONZE)
    box(mb, fr, s_ - 0.08, s_ + 0.08, 0.36, 0.52, z - 0.26, z - 0.18, BRONZE)


# ================================================================== the four street elevations
REPORT, ENTR = {}, {}
for sd in SIDES:
    fr, L, c = FR[sd], LEN[sd], CENTRE[sd]
    mb = B[f"FACADE_{sd}"]
    g_lo, g_hi = gmin(fr, 0.0, L, k=60), gmax(fr, 0.0, L, k=60)
    zb = g_lo - 0.6
    holes, base_gaps = [], []
    cols = columns(sd)
    for sc, kind in cols:
        gl = gmin(fr, sc - 0.8, sc + 0.8)
        if kind == "centre":
            continue                                   # centre bays are built with the entrances below
        # ---- base: semi-basement window (low sidewalk only) and raised ground-floor window
        if BSM[0] - gl >= 0.45:
            holes.append(H(sc - W_BSM / 2, sc + W_BSM / 2, *BSM))
            casement(fr, mb, sc, W_BSM, *BSM, transom=False)
            for k in range(1, 5):                      # iron grille bars
                s_ = sc - W_BSM / 2 + W_BSM * k / 5
                box(WD, fr, s_ - 0.015, s_ + 0.015, GW + 0.05, GW + 0.08, BSM[0], BSM[1], BRONZE)
            base_gaps.append((sc - W_BSM / 2, sc + W_BSM / 2, *BSM))
        holes.append(H(sc - W_GF / 2, sc + W_GF / 2, *GF))
        casement(fr, mb, sc, W_GF, *GF)
        box(TD, fr, sc - W_GF / 2 - 0.1, sc + W_GF / 2 + 0.1, 0.0, 0.12, GF[0] - 0.12, GF[0], STONE, back=False)
        base_gaps.append((sc - W_GF / 2, sc + W_GF / 2, *GF))
        end3 = kind == "end" and sd != "S"
        arch = kind == "reg" and sd == "S"
        if end3:
            # ---- end bay: one tall window balcony -> 16.0, big pediment on consoles, oval oculus, inner quoins
            holes.append(H(sc - END_W / 2, sc + END_W / 2, PN[0], END_TOP))
            casement(fr, mb, sc, END_W, PN[0], END_TOP)
            surround(fr, sc, END_W, PN[0], END_TOP)
            balcony(fr, sc, 1.15, PN[0], 0.62, 0.8)
            ph = END_W / 2 + 0.18 + 0.38
            for sg in (-1, 1):                                   # consoles under the pediment ends
                c_ = sc + sg * (END_W / 2 + 0.30)
                ext(TD, fr, [(c_ - 0.12, END_PED[0]), (c_ + 0.12, END_PED[0]), (c_ + 0.09, END_PED[0] - 0.7),
                             (c_ - 0.09, END_PED[0] - 0.7)], 0.0, 0.22, STONE, back=False)
            pediment(fr, sc, ph, END_PED[0], END_PED[1], proj=0.30)
            oculus(fr, holes, sc, *OCU_END)
            sgn = 1 if sc < L / 2 else -1
            quoins(fr, sc + sgn * END_QUOIN, sgn, STRING[1], COR[0])
            continue
        if arch:
            # ---- Forbes side middle bay: tall round-arched window on a balustrade over the string course
            aw, a0, a1 = S_ARCH
            ar = aw / 2
            holes.append(H(sc - ar, sc + ar, a0, a1, ar))
            casement(fr, mb, sc, aw, a0, a1, r=ar)
            surround(fr, sc, aw, a0, a1 - ar, fw=0.18, proj=0.07, top=False)
            ring(TD, fr, sc, ar, ar + 0.2, a1 - ar, 0.0, 0.08, STONE, 10)
            box(TD, fr, sc - 0.15, sc + 0.15, 0.0, 0.14, a1 - 0.08, a1 + 0.32, STONE, back=False)   # keystone
            for sg in (-1, 1):                                                                      # imposts
                s0_, s1_ = sorted((sc + sg * ar, sc + sg * (ar + 0.28)))
                box(TD, fr, s0_, s1_, 0.0, 0.10, a1 - ar - 0.15, a1 - ar, STONE, back=False)
            balustrade(TD, fr, sc - 0.95, sc + 0.95, 0.0, 0.32, STRING[1], ht=1.0)
            # attic: plain rectangle as before
            holes.append(H(sc - W_ATT / 2, sc + W_ATT / 2, *ATT))
            casement(fr, mb, sc, W_ATT, *ATT, transom=False)
            surround(fr, sc, W_ATT, *ATT, fw=0.12, proj=0.05)
            continue
        # ---- piano nobile
        holes.append(H(sc - W_PN / 2, sc + W_PN / 2, *PN))
        casement(fr, mb, sc, W_PN, *PN)
        surround(fr, sc, W_PN, *PN)
        if kind == "end":
            pediment(fr, sc, W_PN / 2 + 0.45, PN[1] + 0.18, 0.62)
            balcony(fr, sc, 1.15, PN[0], 0.62, 0.8)
        else:
            hood(fr, sc, W_PN, PN[1] + 0.18)
            pn_sill(fr, sc, W_PN)
            balconette(fr, sc, W_PN, PN[0])
        # ---- second floor (round-headed on the Forbes side)
        r2 = W_F2 / 2 if sd == "S" else None
        holes.append(H(sc - W_F2 / 2, sc + W_F2 / 2, *F2, r2))
        casement(fr, mb, sc, W_F2, *F2, r=r2)
        if r2:
            surround(fr, sc, W_F2, F2[0], F2[1] - r2, fw=0.15, proj=0.06, top=False)
            ring(TD, fr, sc, r2, r2 + 0.15, F2[1] - r2, 0.0, 0.06, STONE, 8)
            box(TD, fr, sc - 0.12, sc + 0.12, 0.0, 0.1, F2[1] - 0.05, F2[1] + 0.25, STONE, back=False)
        else:
            surround(fr, sc, W_F2, *F2, fw=0.15, proj=0.06)
        box(TD, fr, sc - W_F2 / 2 - 0.25, sc + W_F2 / 2 + 0.25, 0.0, 0.14, F2[0] - 0.15, F2[0], STONE, back=False)
        # ---- attic
        holes.append(H(sc - W_ATT / 2, sc + W_ATT / 2, *ATT))
        casement(fr, mb, sc, W_ATT, *ATT, transom=False)
        surround(fr, sc, W_ATT, *ATT, fw=0.12, proj=0.05)

    # ---- Forbes side: round oculi between the attic rectangles; outer-corner quoins on every wall
    if sd == "S":
        for (s_a, _), (s_b, _) in zip(cols, cols[1:]):
            oculus(fr, holes, (s_a + s_b) / 2, OCU_S[0], OCU_S[1], OCU_S[1])
    ph_ = SIDES.index(sd) % 2
    quoins(fr, 0.0, 1, STRING[1], COR[0], phase=ph_)
    quoins(fr, L, -1, STRING[1], COR[0], phase=ph_)

    # ---- centre bays and entrances
    if sd == "W":
        # Bellefield main door: round-arched doorway in the rustication, voussoirs + keystone, glazed double doors
        # with side lights under a sign band, radial fanlight grille; balcony on two big consoles, tall French
        # window with a segmental hood and a carved cartouche; quoin strips either side up to the attic band.
        AR = 1.30
        # sill clears the DEM inside the 0.30 reveal too (3.80-3.89 there; review low 2)
        sill = round(max(gmax(fr, c - AR, c + AR, w=wv, k=12) for wv in (0.3, -0.05, -0.15, -0.28)) + 0.03, 3)
        spring = sill + 3.0
        crown = spring + AR
        holes.append(H(c - AR, c + AR, sill, crown, AR))
        base_gaps.append((c - AR - 0.05, c + AR + 0.05, sill, crown + 0.9))
        wd_ = -0.26                                                     # door plane
        flat(mb, fr, [(c - AR, sill + 2.95), (c + AR, sill + 2.95), (c + AR, spring)]
             + [p for p in reversed(semi(c, AR, spring, 14))][1:-1] + [(c - AR, spring)], wd_, GLASS)   # fanlight
        box(mb, fr, c - AR, c + AR, wd_ - 0.02, wd_ + 0.06, sill + 2.70, sill + 2.95, BRONZE)        # transom bar
        for s0, s1 in ((c - AR, c - 0.9), (c + 0.9, c + AR)):                                       # side lights
            box(mb, fr, s0, s1, wd_ - 0.02, wd_, sill, sill + 2.70, BRONZE)
            flat(mb, fr, [(s0 + 0.07, sill + 0.5), (s1 - 0.07, sill + 0.5), (s1 - 0.07, sill + 2.62),
                          (s0 + 0.07, sill + 2.62)], wd_ + 0.005, GLASS)
        for s0, s1 in ((c - 0.9, c - 0.01), (c + 0.01, c + 0.9)):                                   # door leaves
            box(mb, fr, s0, s1, wd_ - 0.02, wd_ + 0.03, sill, sill + 2.70, BRONZE)
            flat(mb, fr, [(s0 + 0.13, sill + 0.35), (s1 - 0.13, sill + 0.35), (s1 - 0.13, sill + 2.5),
                          (s0 + 0.13, sill + 2.5)], wd_ + 0.035, GLASS)
        for sg in (-1, 1):
            box(WD, fr, c + sg * 0.12 - 0.02, c + sg * 0.12 + 0.02, wd_ + 0.03, wd_ + 0.09, sill + 0.9, sill + 1.5, BRONZE)
        for k in range(1, 6):                                                                        # fanlight grille
            ang = math.pi * k / 6
            beam(WD, fr.P(c + 0.25 * math.cos(ang), wd_ + 0.03, spring + 0.25 * math.sin(ang)),
                 fr.P(c + (AR - 0.05) * math.cos(ang), wd_ + 0.03, spring + (AR - 0.05) * math.sin(ang)),
                 0.04, 0.04, BRONZE, up=fr.N3())
        ring(WD, fr, c, 0.6, 0.66, spring, wd_ + 0.01, wd_ + 0.05, BRONZE, 8)
        ring(WD, fr, c, 0.2, 0.26, spring, wd_ + 0.01, wd_ + 0.05, BRONZE, 6)
        # voussoirs (9 wedge stones) and keystone
        for k in range(9):
            t0, t1 = math.pi * k / 9 + 0.012, math.pi * (k + 1) / 9 - 0.012
            r1 = AR + 0.75
            ext(TD, fr, [(c + AR * math.cos(t0), spring + AR * math.sin(t0)), (c + r1 * math.cos(t0), spring + r1 * math.sin(t0)),
                         (c + r1 * math.cos(t1), spring + r1 * math.sin(t1)), (c + AR * math.cos(t1), spring + AR * math.sin(t1))],
                0.0, 0.08, STONE, back=False)
        ext(TD, fr, [(c - 0.28, crown - 0.1), (c + 0.28, crown - 0.1), (c + 0.36, crown + 0.95), (c - 0.36, crown + 0.95)],
            0.0, 0.16, STONE, back=False)
        # sign band over the doors (the blue welcome sign) and the street number
        sb = MB()
        box(sb, fr, c - 0.85, c + 0.85, wd_ + 0.06, wd_ + 0.1, sill + 2.98, sill + 3.38, BRONZE)
        ENTR["sign1"] = sb
        sn = MB()
        box(sn, fr, c - 2.25, c - 1.85, 0.05, 0.08, sill + 1.55, sill + 1.8, BRONZE)     # on the rustication face
        ENTR["sign2"] = sn
        for sg in (-1, 1):
            lantern(fr, c + sg * 2.3, sill + 2.75)
        # low stone benches either side of the door (Street View)
        for s0, s1 in ((c - 4.1, c - 1.9), (c + 1.9, c + 4.1)):
            gb = gmax(fr, s0, s1, w=0.5, k=8)
            box(mb, fr, s0, s1, -0.02, 0.6, gmin(fr, s0, s1, w=0.5, k=8) - 0.3, gb + 0.45, STONE)
            box(TD, fr, s0 - 0.03, s1 + 0.03, 0.0, 0.65, gb + 0.45, gb + 0.52, STONE, back=False)
        # landing flush with the sill in front of the door, then one low step down to the sidewalk (the old single
        # 0.21-0.23 lip split into two risers <= ~0.2)
        g_edge = gmin(fr, c - 1.7, c + 1.7, w=1.15, k=8)
        zstep = round((sill + g_edge) / 2, 3)
        box(mb, fr, c - 1.7, c + 1.7, -0.02, 0.75, gmin(fr, c - 1.7, c + 1.7, w=0.5, k=8) - 0.4, sill, STONE)
        box(mb, fr, c - 1.7, c + 1.7, 0.75, 1.10, g_edge - 0.4, zstep, STONE)
        # balcony + French window + segmental hood + cartouche
        holes.append(H(c - 0.8, c + 0.8, STRING[1], PN[1]))
        casement(fr, mb, c, 1.6, STRING[1], PN[1])
        surround(fr, c, 1.6, STRING[1], PN[1], fw=0.22, proj=0.08)
        box(TD, fr, c - 1.75, c + 1.75, 0.0, 0.85, STRING[0], STRING[1] + 0.02, STONE, back=False)
        for sg in (-1, 1):                                                   # the two big consoles
            c_ = c + sg * 1.45
            ext_sw(TD, fr, [(c_ - 0.2, 0.0), (c_ + 0.2, 0.0), (c_ + 0.2, 0.75), (c_ - 0.2, 0.75)], STRING[0] - 0.45,
                   STRING[0], STONE)
            ext(TD, fr, [(c_ - 0.2, STRING[0] - 0.45), (c_ + 0.2, STRING[0] - 0.45), (c_ + 0.14, STRING[0] - 1.1),
                         (c_ - 0.14, STRING[0] - 1.1)], 0.0, 0.3, STONE, back=False)
        balustrade(TD, fr, c - 1.7, c + 1.7, 0.0, 0.8, STRING[1] + 0.02)
        zh = PN[1] + 0.22
        box(TD, fr, c - 1.25, c + 1.25, 0.0, 0.08, zh, zh + 0.3, STONE, back=False)
        box(TD, fr, c - 1.45, c + 1.45, 0.0, 0.26, zh + 0.3, zh + 0.45, STONE, back=False)
        Rs, hs = (0.5 ** 2 + 1.45 ** 2) / (2 * 0.5), 0.5                      # segmental hood: chord 2.9, rise 0.5
        z0s = zh + 0.45 + hs - Rs
        a0 = math.asin(1.45 / Rs)
        seg = [(c + Rs * math.sin(t), z0s + Rs * math.cos(t)) for t in np.linspace(a0, -a0, 9)]
        ext(TD, fr, [(c - 1.45, zh + 0.45), (c + 1.45, zh + 0.45)] + seg[1:-1], 0.0, 0.24, STONE, back=False)
        zc = zh + 1.05
        ext(TD, fr, [(c - 0.5, zc - 0.55), (c + 0.5, zc - 0.55), (c + 0.62, zc + 0.35), (c + 0.35, zc + 0.85),
                     (c - 0.35, zc + 0.85), (c - 0.62, zc + 0.35)], 0.0, 0.16, STONE, back=False)      # cartouche
        disc(TD, fr, c, zc + 0.1, 0.36, 0.16, 0.24, STONE, 10)
        ext(TD, fr, [(c - 0.3, zc + 0.85), (c + 0.3, zc + 0.85), (c, zc + 1.2)], 0.0, 0.12, STONE, back=False)
        # centre attic window
        holes.append(H(c - W_ATT / 2, c + W_ATT / 2, *ATT))
        casement(fr, mb, c, W_ATT, *ATT, transom=False)
        surround(fr, c, W_ATT, *ATT, fw=0.12, proj=0.05)
        for sg in (-1, 1):
            quoins(fr, c + sg * QUOIN[0], sg, STRING[1], ATT_BAND[0])
        ENTR["W"] = (round(c, 2), sill, [round(v, 2) for v in fr.xy(c, 0.0)],
                     "landing edge grade", round(gmin(fr, c - 1.7, c + 1.7, w=1.1, k=8), 2), round(gmax(fr, c - 1.7, c + 1.7, w=1.1, k=8), 2))
    if sd == "E":
        # Dithridge door (review fix 2, Nov 2024 pano): 5 steps up to a landing; double doors under a 4-light transom;
        # block jambs rising through the string course to ~12.7; inscription panel "THE BOARD OF / PUBLIC EDUCATION /
        # OF PITTSBURGH" over the transom; architrave, frieze of 5 blocks, cornice and a pediment 12.7-14.6; carved
        # garland panels either side above the string course; lanterns; handrails both sides of the stair.
        DW, DOOR, TRN, JT = 1.90, 2.50, 3.20, 12.70
        LAND, TRD, NR = 1.40, 0.32, 5
        foot_w = LAND + (NR - 1) * TRD
        g_land = gmax(fr, c - 1.6, c + 1.6, w=0.7, k=10)
        g_foot = gmin(fr, c - 1.6, c + 1.6, w=foot_w + 0.3, k=10)
        sill = round(max(g_land + 0.6, g_foot + 0.8), 3)
        rise = (sill - g_foot) / NR
        head = sill + TRN
        JO = DW / 2 + 0.52                                                  # jamb outer edge from the axis
        holes.append(H(c - DW / 2, c + DW / 2, sill, head))
        base_gaps.append((c - JO, c + JO, sill - 1.0, JT))
        wd_ = -0.24
        for s0, s1 in ((c - DW / 2, c - 0.01), (c + 0.01, c + DW / 2)):
            box(mb, fr, s0, s1, wd_ - 0.02, wd_ + 0.03, sill, sill + DOOR, BRONZE)
            flat(mb, fr, [(s0 + 0.15, sill + 0.95), (s1 - 0.15, sill + 0.95), (s1 - 0.15, sill + DOOR - 0.15),
                          (s0 + 0.15, sill + DOOR - 0.15)], wd_ + 0.035, GLASS)
        box(mb, fr, c - DW / 2, c + DW / 2, wd_ - 0.02, wd_ + 0.04, sill + DOOR, sill + DOOR + 0.1, BRONZE)
        flat(mb, fr, [(c - DW / 2, sill + DOOR + 0.1), (c + DW / 2, sill + DOOR + 0.1), (c + DW / 2, head),
                      (c - DW / 2, head)], wd_, GLASS)
        for k in range(1, 4):                                               # 4-light transom
            s_ = c - DW / 2 + DW * k / 4
            box(mb, fr, s_ - 0.03, s_ + 0.03, wd_, wd_ + 0.04, sill + DOOR + 0.1, head, BRONZE)
        # block jambs: alternating 0.40 / 0.52 blocks, sill -> JT (through the string course)
        nb = int(round((JT - sill) / 0.6))
        hz = (JT - sill) / nb
        for sg in (-1, 1):
            for k in range(nb):
                o = 0.52 if k % 2 == 0 else 0.40
                s0_, s1_ = sorted((c + sg * DW / 2, c + sg * (DW / 2 + o)))
                box(TD, fr, s0_, s1_, 0.0, 0.16, sill + k * hz + 0.02, sill + (k + 1) * hz - 0.02, STONE, back=False)
        sp4 = MB()                                                          # inscription panel (own node)
        box(sp4, fr, c - DW / 2 - 0.02, c + DW / 2 + 0.02, 0.0, 0.05, sill + 3.30, sill + 4.10, STONE)
        ENTR["sign4"] = sp4
        zA = sill + 4.20
        box(TD, fr, c - JO, c + JO, 0.0, 0.18, zA, zA + 0.2, STONE, back=False)          # architrave
        zF0, zF1 = zA + 0.22, JT - 0.32
        for k in range(5):                                                                # frieze blocks
            s0_ = c - DW / 2 + DW * k / 5 + 0.03
            box(TD, fr, s0_, s0_ + DW / 5 - 0.06, 0.0, 0.12, zF0, zF1, STONE, back=False)
        box(TD, fr, c - JO - 0.15, c + JO + 0.15, 0.0, 0.30, JT - 0.30, JT, STONE, back=False)   # cornice
        pediment(fr, c, JO + 0.55, JT, 1.40, proj=0.34)                                   # top of the lip ~14.6
        for sg in (-1, 1):
            lantern(fr, c + sg * 1.85, sill + 2.55)
            s0_, s1_ = sorted((c + sg * 2.45, c + sg * 3.55))                             # garland relief panels
            box(TD, fr, s0_, s1_, 0.0, 0.05, STRING[1] + 0.45, 14.20, STONE, back=False)
            box(TD, fr, s0_ + 0.15, s1_ - 0.15, 0.0, 0.10, 13.00, 13.60, STONE, back=False)   # festoon swag mass
            box(TD, fr, (s0_ + s1_) / 2 - 0.08, (s0_ + s1_) / 2 + 0.08, 0.0, 0.10, 11.60, 13.00, STONE, back=False)
        # stair: landing + 4 treads (risers equal, <= 0.35), stone; handrails both sides
        zbl = g_foot - 0.4
        box(mb, fr, c - 1.6, c + 1.6, -0.02, LAND, zbl, sill, STONE)
        for k in range(1, NR):
            box(mb, fr, c - 1.6, c + 1.6, -0.02, LAND + k * TRD, zbl, sill - k * rise, STONE)
        for sg in (-1, 1):
            s_r = c + sg * 1.5
            pa, pb = fr.P(s_r, LAND - 0.1, sill + 0.9), fr.P(s_r, foot_w - 0.1, g_foot + rise + 0.9)
            beam(TD, pa, pb, 0.05, 0.05, BRONZE)
            beam(TD, fr.P(s_r, 0.05, sill + 0.9), pa, 0.05, 0.05, BRONZE)
            for w_, zt in ((0.1, sill), (LAND - 0.1, sill), (foot_w - 0.1, g_foot + rise)):
                box(TD, fr, s_r - 0.025, s_r + 0.025, w_ - 0.025, w_ + 0.025, zt, zt + 0.9, BRONZE)
        # centre bay above the door pediment: second floor, attic
        holes.append(H(c - W_F2 / 2, c + W_F2 / 2, *F2))
        casement(fr, mb, c, W_F2, *F2)
        surround(fr, c, W_F2, *F2, fw=0.15, proj=0.06)
        box(TD, fr, c - W_F2 / 2 - 0.25, c + W_F2 / 2 + 0.25, 0.0, 0.14, F2[0] - 0.15, F2[0], STONE, back=False)
        holes.append(H(c - W_ATT / 2, c + W_ATT / 2, *ATT))
        casement(fr, mb, c, W_ATT, *ATT, transom=False)
        surround(fr, c, W_ATT, *ATT, fw=0.12, proj=0.05)
        for sg in (-1, 1):
            quoins(fr, c + sg * QUOIN[0], sg, STRING[1], ATT_BAND[0])
        ENTR["E"] = (round(c, 2), sill, [round(v, 2) for v in fr.xy(c, 0.0)], round(rise, 3), round(g_foot, 2))

    # ---- skin
    skin(fr, [(0.0, zb), (L, zb), (L, Z_SOFFIT), (0.0, Z_SOFFIT)], holes, STONE, mb)

    # ---- rusticated base: level courses (0.06 channels) from below the lowest grade to the string course,
    # cut round the base openings; a smooth plinth following the sidewalk covers their feet
    zt, row = STRING[0], 0
    while zt - COURSE > zb - 0.6:
        z0, z1 = zt - COURSE + 0.03, zt - 0.03
        gaps = [(a, b) for a, b, c0, c1 in base_gaps if c0 < z1 and c1 > z0]
        # block rustication: 0.06 vertical channels every RUST_BLOCK, staggered half a block per course
        off = (RUST_BLOCK / 2) * (row % 2) + 0.35
        joints = np.arange(off, L, RUST_BLOCK)
        for s0, s1 in cut_runs(0.0, L, gaps):
            if z1 > gmin(fr, s0, s1, k=12) - 0.1:
                js = [s0] + [j for j in joints if s0 + 0.35 < j < s1 - 0.35] + [s1]
                for k in range(len(js) - 1):
                    a_ = js[k] + (0.03 if k > 0 else 0.0)
                    b_ = js[k + 1] - (0.03 if k < len(js) - 2 else 0.0)
                    box(TD, fr, a_, b_, 0.0, 0.05, max(z0, zb), z1, STONE, back=False)
        zt -= COURSE
        row += 1
    door_spans = [(a, b) for a, b, c0, c1 in base_gaps if c0 < g_hi + 1.2 and (b - a) > 2.0]
    edges = np.linspace(0.0, L, max(2, int(L / 2.5)) + 1)
    for k in range(len(edges) - 1):
        for s0, s1 in cut_runs(edges[k], edges[k + 1], door_spans):
            g0, g1 = g_at(fr, s0, 0.15), g_at(fr, s1, 0.15)
            ext(mb, fr, [(s0, min(g0, g1) - 0.5), (s1, min(g0, g1) - 0.5), (s1, g1 + 0.7), (s0, g0 + 0.7)],
                -0.02, 0.10, STONE)

    # ---- horizontal courses (full length; the corner mitre in Fr wraps them round the corners)
    def run(z0, z1, w1, gaps=()):
        for s0, s1 in cut_runs(0.0, L, gaps):
            box(TD, fr, s0, s1, 0.0, w1, z0, z1, STONE, back=False)

    cgap = [(c - 1.75, c + 1.75)] if sd == "W" else [(c - 1.47, c + 1.47)] if sd == "E" else []   # E: door jambs
    run(STRING[0], STRING[0] + 0.15, 0.14, cgap)
    run(STRING[0] + 0.15, STRING[1], 0.26, cgap)
    run(*ATT_BAND, 0.12)
    run(COR[0], COR[0] + 0.2, 0.12)                     # architrave fillet
    run(COR[0] + 0.2, COR[0] + 0.42, 0.28)              # bed moulding
    run(COR[0] + 0.42, Z_SOFFIT - 0.01, 0.50)           # corona (the tile eave overhangs it by 0.05)
    REPORT[sd] = dict(L=round(L, 2), grade=(round(g_lo, 2), round(g_hi, 2)), bays=len(cols),
                      cols=[round(s, 1) for s, _ in cols], mitre=(round(fr.a, 3), round(fr.b, 3)))

# signs (own nodes; the runtime draws the wording on the panel)
sg1 = ENTR["sign1"].mesh("SIGN_1", COLLS["TRIM_DETAIL"], {"text": "Welcome to\nAdministration Building", "cm_collide": 0})
sg2 = ENTR["sign2"].mesh("SIGN_2", COLLS["TRIM_DETAIL"], {"text": "341", "cm_collide": 0})
sp = MB()
_fw, _c = FR["W"], C_W
_sill = ENTR["W"][1]
box(sp, _fw, _c - 3.6, _c - 2.75, 0.05, 0.08, _sill + 1.35, _sill + 1.95, BRONZE)
ENTR["sign4"].mesh("SIGN_4", COLLS["TRIM_DETAIL"], {"text": "THE BOARD OF\nPUBLIC EDUCATION\nOF PITTSBURGH",
                                                  "cm_collide": 0})
sg3 = sp.mesh("SIGN_3", COLLS["TRIM_DETAIL"], {"text": "(bronze plaque beside the main door, wording not legible)",
                                              "cm_collide": 0})


# ================================================================== courtyard elevations (on the massing faces)
fc = B["FACADE_COURT"]
COURT = []
for i in range(4):
    A_, B_ = CI[(i + 1) % 4], CI[i]                    # reversed: outward (right of d) = into the courtyard
    d = unit((B_[0] - A_[0], B_[1] - A_[1]))
    COURT.append(Fr(A_, d, (d[1], -d[0]), math.dist(A_, B_)))
n_court = 0
for fr in COURT:
    L = fr.L
    n = max(1, int((L - 4.0) / 3.8))
    for k in range(n + 1):
        sc = 2.0 + (L - 4.0) * k / max(n, 1)
        x, y = fr.xy(sc, 0.0)
        gu, gv = to_grid(x, y)
        gcy = grade(*fr.xy(sc, 1.0))
        for (z0, z1), wd in ((GF, W_GF), (PN, 1.2), (F2, 1.2), (ATT, W_ATT)):
            if z0 < gcy + 0.6:
                continue
            if gv < V_ANNEX_N + 0.4 and z0 < Z_ANNEX + 0.4:
                continue
            a = wd / 2
            flat(fc, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], 0.01, WHITE)
            for s0, s1 in ((sc - a + 0.07, sc - 0.035), (sc + 0.035, sc + a - 0.07)):
                flat(fc, fr, [(s0, z0 + 0.07), (s1, z0 + 0.07), (s1, z1 - 0.07), (s0, z1 - 0.07)], 0.02, GLASS)
            box(fc, fr, sc - a - 0.08, sc + a + 0.08, 0.0, 0.1, z0 - 0.1, z0, STONE, back=False)
            n_court += 1
    # band courses on the courtyard faces too (string course and attic band, plain)
    box(TD, fr, 0.0, L, 0.0, 0.1, STRING[1] - 0.2, STRING[1], STONE, back=False)
    box(TD, fr, 0.0, L, 0.0, 0.08, *ATT_BAND, STONE, back=False)


# ================================================================== pavilions: windows on the courtyard face
for pname in ("M_Pavilion_E", "M_Pavilion_W"):
    ob = bpy.data.objects[pname]
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    top = [v for v in vs if abs(v.z - NS["Z_PAV_EAVE"]) < 0.01]
    ridge = [v for v in vs if abs(v.z - NS["Z_PAV_RIDGE"]) < 0.01]
    # courtyard face: the long eave edge farthest from the outer street wall line
    cxy = (sum(v.x for v in top) / 4, sum(v.y for v in top) / 4)
    best = None
    for k in range(4):
        p, q = top[k], top[(k + 1) % 4]
        Lk = math.dist((p.x, p.y), (q.x, q.y))
        if Lk < 8:
            continue
        mid = ((p.x + q.x) / 2, (p.y + q.y) / 2)
        dc = math.dist(mid, ((sum(c[0] for c in CI) / 4), (sum(c[1] for c in CI) / 4)))
        if best is None or dc < best[0]:
            best = (dc, p, q)
    _, p, q = best
    d = unit((q.x - p.x, q.y - p.y))
    n = (d[1], -d[0])
    if (n[0] * ((p.x + q.x) / 2 - cxy[0]) + n[1] * ((p.y + q.y) / 2 - cxy[1])) < 0:
        p, q = q, p
        d = unit((q.x - p.x, q.y - p.y))
        n = (d[1], -d[0])
    fp = Fr((p.x, p.y), d, n, math.dist((p.x, p.y), (q.x, q.y)))
    for k in range(5):
        sc = 1.6 + (fp.L - 3.2) * k / 4
        flat(RF, fp, [(sc - 0.5, 23.1), (sc + 0.5, 23.1), (sc + 0.5, 24.9), (sc - 0.5, 24.9)], 0.01, WHITE)
        for s0, s1 in ((sc - 0.43, sc - 0.03), (sc + 0.03, sc + 0.43)):
            flat(RF, fp, [(s0, 23.17), (s1, 23.17), (s1, 24.83), (s0, 24.83)], 0.02, GLASS)
        box(RF, fp, sc - 0.6, sc + 0.6, 0.0, 0.1, 23.0, 23.1, STONE, back=False)
    # pavilion ridge + hip caps
    r0, r1 = sorted(ridge, key=lambda v: v.x)
    beam(RD, (r0.x, r0.y, r0.z - 0.07), (r1.x, r1.y, r1.z - 0.07), 0.28, 0.14, TILE)   # caps sit in the lidar ridge
    for v in top:
        rr = min((r0, r1), key=lambda r: (r.x - v.x) ** 2 + (r.y - v.y) ** 2)
        beam(RD, (v.x, v.y, v.z - 0.06), (rr.x, rr.y, rr.z - 0.07), 0.26, 0.12, TILE)


# ================================================================== main roof: ridge caps, hip caps, chimney caps
for i in range(4):
    j = (i + 1) % 4
    beam(RD, (*C_MID[i], Z_RIDGE - 0.07), (*C_MID[j], Z_RIDGE - 0.07), 0.3, 0.14, TILE)      # top flush with the
    beam(RD, (*C_OUT[i], Z_EAVE - 0.065), (*C_MID[i], Z_RIDGE - 0.07), 0.28, 0.13, TILE)              # lidar ridge; hips
for ob in bpy.data.collections[f"{PARENT}_MASSING"].objects:
    if not ob.name.startswith("M_Chimney"):
        continue
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    zt = max(v.z for v in vs)
    tv = [v for v in vs if abs(v.z - zt) < 1e-3]
    cx, cy = sum(v.x for v in tv) / len(tv), sum(v.y for v in tv) / len(tv)
    pts = []
    # cap 0.02 proud of the stack top so its top face is not coplanar with the massing top (review low 3)
    for zz, grow in ((zt - 0.12, 0.09), (zt + 0.02, 0.09)):
        for v in tv:
            dx, dy = v.x - cx, v.y - cy
            Lr = math.hypot(dx, dy)
            pts.append((v.x + dx / Lr * grow, v.y + dy / Lr * grow, zz))
    RD.solid(pts, prism_faces(len(tv)), STONE)


# ================================================================== build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "ROOF_DETAIL"}
for k, mbx in B.items():
    mbx.mesh(f"{PARENT}_{k}", COLLS[k])
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0
    for o in COLLS[k].objects:
        o["cm_collide"] = 0

for o in bpy.data.collections[f"{PARENT}_MASSING"].all_objects:      # box UVs on the massing volumes too
    if o.type == "MESH":
        box_uv(o.data, o.matrix_world)

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for sd in SIDES:
    print("FACADE", sd, REPORT[sd])
print("ENTRANCES", {k: v for k, v in ENTR.items() if k in ("W", "E")})
print(f"FACADES: model triangles {tris}; courtyard windows {n_court}; C_W {C_W:.2f} C_E {C_E:.2f}")
bpy.ops.wm.save_mainfile()

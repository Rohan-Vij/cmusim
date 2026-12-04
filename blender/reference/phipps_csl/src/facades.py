# Phipps Center for Sustainable Landscapes (OSM way/392348779): facade / roof pass for CMU Sim, revised after the
# independent review (REVIEW.md, published photos: Wikimedia Commons "Center for Sustainable Landscapes" by Sage Ross
# -1/-10/-11/-12/-19 and the 2015-10-10 set, ArchDaily 364575). Re-runnable:
#   blender -b blender/phipps_csl.blend --python blender/reference/phipps_csl/src/facades.py
# 1. re-execs massing.py (fresh PHIPPS_CSL_MASSING, no verify / save) and repaints some volumes;
# 2. rebuilds every other child collection of PHIPPS_CSL:
#    FACADE_S   the lagoon face: level 1 light grey fibre-cement panel over a concrete plinth with a clerestory strip
#               (2.95-3.7) under a tube-edged canopy at 2.9, a tall window group + door at the W end and 2-light
#               windows; level 2 the reclaimed-wood box (3.9-9.1) with one continuous ribbon window (5.6-7.9) behind
#               the 7.0 louvred sunshade (the lidar shelf), the taller corner window at the E end; 0.15 m metal coping;
#    FACADE_E   the SE corner: level 1 recessed 1.5 m under the cantilevered wood box (white-framed storefront, door
#               pair, white round columns, wood soffit); level 2 wood with a 3-light and a 2-light window; the
#               full-height glazed stair between the bar and the tower; the grey concrete stair tower; the north
#               wing's concrete east faces with the glazed door wall at the stair landing;
#    FACADE_W / FACADE_N   the W end (L1 panel with a tall corner window under the returned canopy, L2 wood), the
#               white NW arm, the court faces (wood, grade-checked windows);
#    LEVEL3     glass pavilion under the thin white overhanging roof (M_L3Roof), glazed roof monitor, glazed
#               entrance on the plaza (NE diagonal) with SIGN_1 "Center for Sustainable Landscapes";
#    ROOFS      copings (mitred), paving (perimeter walks, E terrace), PV on the monitor;
#    ROOF_RAIL  the metal guard rail on the green-roof edges (collidable: MAT_RailAluminium);
#    *_DETAIL (cm_collide 0): mullions, frames, sunshade outriggers / slats, canopy, tower mast.
# 3. box UVs (1 unit = 1 m); 4. lidar check, save.
# Frame B (massing.py): u along the bar (WNW -> ESE), v across (SSW -> NNE); -v is the lagoon face.
import json
import math

import bpy
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "phipps_csl", "PHIPPS_CSL"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
W, NW_PTS, UP_PTS, L3_IN = MS["W"], MS["NW_PTS"], MS["UP_PTS"], MS["L3_IN"]
ROOF, UPPER, DECK, Z2, L3_SLAB = MS["ROOF"], MS["UPPER"], MS["DECK"], MS["L2_FLOOR"], MS["L3_SLAB"]
def mon_top(y):
    return MS["mon_top"](0.0, y)


# ------------------------------------------------------------------ materials
def mat(name, rgb, rough, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness, m.metallic = rough, metal
    m.use_backface_culling = cull
    return m


WOOD, GLASS, ALU, MUL = "MAT_WoodCladding", "MAT_GlassDark", "MAT_AluminiumPanel", "MAT_MullionSilver"
WHITE, CONC, DARK, PAVE = "MAT_WhitePanel", "MAT_Concrete", "MAT_MullionDark", "MAT_Paving"
GREEN, MEMB, PV = "MAT_GreenRoof", "MAT_RoofMembrane", "MAT_SolarPanel"
PANEL, RAIL, SIGNM = "MAT_FiberCementPanel", "MAT_RailAluminium", "MAT_SignPanel"
mat(WOOD, (0.42, 0.36, 0.30), 0.85)            # reclaimed barn siding, weathered grey-brown (same as massing.py)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.6)      # dark low-E vision glass (shared value)
mat(ALU, (0.86, 0.87, 0.88), 0.35, 0.2)        # natural aluminium copings, sunshades (shared value)
mat(MUL, (0.62, 0.64, 0.66), 0.35, 0.7)        # aluminium mullions
mat(WHITE, (0.80, 0.80, 0.79), 0.6, 0.1)       # level-3 roof slab, rooftop boxes, storefront frames, columns
mat(CONC, (0.62, 0.61, 0.58), 0.9)             # plinth, stair tower, north-wing east faces (board-formed)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)       # door frames
mat(PAVE, (0.62, 0.60, 0.56), 0.9)             # roof walks / terrace
mat(GREEN, (0.33, 0.42, 0.22), 0.95)
mat(MEMB, (0.86, 0.86, 0.84), 0.85)
mat(PV, (0.10, 0.12, 0.17), 0.3, 0.2)
mat(PANEL, (0.66, 0.64, 0.60), 0.85)           # level-1 light grey-beige fibre-cement panels
mat(RAIL, (0.58, 0.60, 0.62), 0.4, 0.6)        # roof guard rail (name has "Rail": kept in the collider)
mat(SIGNM, (0.10, 0.10, 0.11), 0.4)            # SIGN_1 lettering band (shared, sign node only)

# repaint massing volumes (slot 0 = walls)
REPAINT = {"M_SunshadeS": ALU, "M_SunshadeE": ALU, "M_Level3": WHITE, "M_L3Roof": WHITE, "M_Monitor": WHITE,
           "M_StairSE": CONC, "M_StairGlass": WHITE, "M_ArmNW": WHITE, "M_RoofHouse": WHITE, "M_RoofHouse2": WHITE,
           "M_BarL1": PANEL}
for n, m in REPAINT.items():
    me = bpy.data.objects[n].data
    me.materials[0] = bpy.data.materials[m]

# ------------------------------------------------------------------ DEM (bare earth) sampler
_ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_dem = _ref["dem"]
del _ref


def grade(x, y):
    fx = (x - _dem["x0"]) / _dem["cell"] - 0.5
    fy = (y - _dem["y0"]) / _dem["cell"] - 0.5
    i0 = min(max(int(math.floor(fx)), 0), _dem["nx"] - 2)
    j0 = min(max(int(math.floor(fy)), 0), _dem["ny"] - 2)
    tx, ty = min(max(fx - i0, 0.0), 1.0), min(max(fy - j0, 0.0), 1.0)
    z, nx = _dem["z"], _dem["nx"]
    a, b = z[j0 * nx + i0], z[j0 * nx + i0 + 1]
    c, d = z[(j0 + 1) * nx + i0], z[(j0 + 1) * nx + i0 + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


# ------------------------------------------------------------------ collections
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)
COLLS = {}


def coll(name):
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------ world mesh builder
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, hint, m):
        """polygon (world points); flipped so its normal agrees with the world direction `hint`"""
        P = [Vector(p) for p in pts]
        n = Vector((0, 0, 0))
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        if n.length < 1e-9:
            return
        if n.dot(Vector(hint)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += [tuple(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def obj(s, name, cname, collide=True, props=None):
        if not s.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        me.update()
        me.validate()
        ob = bpy.data.objects.new(name, me)
        coll(cname).objects.link(ob)
        if not collide:
            ob["cm_collide"] = 0
        for k, v in (props or {}).items():
            ob[k] = v
        return ob


def _pip(x, y, poly):
    c = False
    n = len(poly)
    for i in range(n):
        (a, b), (p, q) = poly[i], poly[(i + 1) % n]
        if (b > y) != (q > y) and x < a + (y - b) * (p - a) / (q - b):
            c = not c
    return c


class Wall:
    """a vertical wall plane over the world segment A -> B; local (s along, w outward, z). `poly` (the volume's
    plan) fixes the outward side: +w points out of it."""

    def __init__(s, A, B, poly=None):
        s.A = Vector((A[0], A[1]))
        d = Vector((B[0] - A[0], B[1] - A[1]))
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x))
        if poly is not None:
            m = s.A + s.t * (s.L / 2) + s.n * 0.3
            if _pip(m.x, m.y, poly):
                s.n = -s.n

    def P(s, sl, w, z):
        q = s.A + s.t * sl + s.n * w
        return (q.x, q.y, z)

    def xy(s, sl, w=0.0):
        q = s.A + s.t * sl + s.n * w
        return q.x, q.y

    def dirn(s, ds, dw, dz):
        q = s.t * ds + s.n * dw
        return (q.x, q.y, dz)

    def face(s, mb, pts, hint, m):
        mb.face([s.P(*p) for p in pts], s.dirn(*hint), m)

    def box(s, mb, s0, s1, w0, w1, z0, z1, m, skip=""):
        """local box; skip letters: F (front, +w), B (back), L (s0), R (s1), T, D"""
        s0, s1, w0, w1 = min(s0, s1), max(s0, s1), min(w0, w1), max(w0, w1)
        if s1 - s0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        F = {"F": ([(s0, w1, z0), (s1, w1, z0), (s1, w1, z1), (s0, w1, z1)], (0, 1, 0)),
             "B": ([(s0, w0, z0), (s1, w0, z0), (s1, w0, z1), (s0, w0, z1)], (0, -1, 0)),
             "L": ([(s0, w0, z0), (s0, w1, z0), (s0, w1, z1), (s0, w0, z1)], (-1, 0, 0)),
             "R": ([(s1, w0, z0), (s1, w1, z0), (s1, w1, z1), (s1, w0, z1)], (1, 0, 0)),
             "T": ([(s0, w0, z1), (s1, w0, z1), (s1, w1, z1), (s0, w1, z1)], (0, 0, 1)),
             "D": ([(s0, w0, z0), (s1, w0, z0), (s1, w1, z0), (s0, w1, z0)], (0, 0, -1))}
        for k, (pts, h) in F.items():
            if k not in skip:
                s.face(mb, pts, h, m)

    def min_grade(s, a, b, w=0.6):
        return min(grade(*s.xy(a + (b - a) * k / 4, w)) for k in range(5))

    def max_grade(s, a, b, w=1.0):
        return max(grade(*s.xy(a + (b - a) * k / 4, w)) for k in range(5))


def skin(wl, mb, s0, s1, z0, z1, holes, m, d=0.15, caps=(True, True), top=True, bottom=False):
    """cladding skin: back on the massing face (w 0), outer face w = d, rectangular openings (a, b, za, zb, ...)
    with real reveals (jambs, sill, head)"""
    H = [o for o in holes if o[0] >= s0 - 1e-4 and o[1] <= s1 + 1e-4]
    zs = sorted({z0, z1} | {o[2] for o in H} | {o[3] for o in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((o[0], o[1]) for o in H if o[2] <= zm <= o[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                wl.face(mb, [(u, d, za), (a, d, za), (a, d, zb), (u, d, zb)], (0, 1, 0), m)
            u = max(u, b)
    for o in H:
        a, b, za, zb = o[:4]
        wl.face(mb, [(a, d, za), (a, 0, za), (a, 0, zb), (a, d, zb)], (1, 0, 0), m)        # jambs
        wl.face(mb, [(b, d, za), (b, 0, za), (b, 0, zb), (b, d, zb)], (-1, 0, 0), m)
        wl.face(mb, [(a, d, za), (b, d, za), (b, 0, za), (a, 0, za)], (0, 0, 1), m)        # sill
        wl.face(mb, [(a, d, zb), (b, d, zb), (b, 0, zb), (a, 0, zb)], (0, 0, -1), m)       # head
    if top:
        wl.face(mb, [(s0, 0, z1), (s1, 0, z1), (s1, d, z1), (s0, d, z1)], (0, 0, 1), m)
    if bottom:
        wl.face(mb, [(s0, 0, z0), (s1, 0, z0), (s1, d, z0), (s0, d, z0)], (0, 0, -1), m)
    if caps[0]:
        wl.face(mb, [(s0, 0, z0), (s0, d, z0), (s0, d, z1), (s0, 0, z1)], (-1, 0, 0), m)
    if caps[1]:
        wl.face(mb, [(s1, 0, z0), (s1, d, z0), (s1, d, z1), (s1, 0, z1)], (1, 0, 0), m)


def fill(wl, gl, det, o, wg=0.03, frame=MUL, bw=0.06, dframe=DARK):
    """window / door in an opening: a glass pane at wg plus a perimeter frame, mullions (cols) and transoms (rows)"""
    a, b, za, zb = o[:4]
    kind = o[4] if len(o) > 4 else "win"
    cols = o[5] if len(o) > 5 else 1
    rows = o[6] if len(o) > 6 else 1
    wl.face(gl, [(a, wg, za), (b, wg, za), (b, wg, zb), (a, wg, zb)], (0, 1, 0), GLASS)
    fm = dframe if kind == "door" else frame
    w0, w1 = wg - 0.005, wg + 0.06
    wl.box(det, a, a + bw, w0, w1, za, zb, fm, "B")
    wl.box(det, b - bw, b, w0, w1, za, zb, fm, "B")
    wl.box(det, a + bw, b - bw, w0, w1, zb - bw, zb, fm, "BLR")
    wl.box(det, a + bw, b - bw, w0, w1 + (0.04 if kind == "win" else 0.0), za, za + bw, fm, "BLR")
    for i in range(1, cols):
        sl = a + (b - a) * i / cols
        wl.box(det, sl - bw / 2, sl + bw / 2, w0, w1, za + bw, zb - bw, fm, "BTD")
    for j in range(1, rows):
        zl = za + (zb - za) * j / rows if kind == "win" else min(za + 2.45, zb - 0.3)
        wl.box(det, a + bw, b - bw, w0, w1, zl - bw / 2, zl + bw / 2, fm, "BLR")
    if kind == "door":                                    # push bars (a pair, or one on a single leaf)
        mid = (a + b) / 2
        for sl in ((mid - 0.35, mid + 0.35) if b - a >= 1.5 else (mid,)):
            hw = min(0.3, (b - a) / 2 - 0.12)
            wl.box(det, sl - hw, sl + hw, w1, w1 + 0.06, za + 1.0, za + 1.05, MUL)


def windows(wl, a, b, za, zb, width, pitch=None, n=None, cols=1, rows=1, clear=0.4):
    """a row of equal windows between s = a .. b (centred); dropped where the DEM grade is within `clear` of the sill"""
    if n is None:
        n = max(1, int((b - a + pitch - width) // pitch))
    if pitch is None:
        pitch = (b - a) / n
    span = (n - 1) * pitch + width
    s0 = (a + b) / 2 - span / 2
    out = []
    for i in range(n):
        x0 = s0 + i * pitch
        if wl.min_grade(x0, x0 + width) + clear > za:
            continue
        out.append((x0, x0 + width, za, zb, "win", cols, rows))
    return out


def mullion_grid(wl, det, s0, s1, za, zb, pitch, transoms=(), wg=0.03, m=MUL, bw=0.06, ends=True):
    """mullions at ~pitch over s0..s1 (z za..zb), head / sill bars and transoms at the given heights"""
    nb = max(1, round((s1 - s0) / pitch))
    for i in range(nb + 1):
        if not ends and i in (0, nb):
            continue
        sl = s0 + (s1 - s0) * i / nb
        a, b = max(s0, sl - bw / 2), min(s1, sl + bw / 2)
        wl.box(det, a, b, wg - 0.015, wg + 0.07, za, zb, m, "BTD")
    for zl in (za + bw / 2, zb - bw / 2) + tuple(transoms):
        wl.box(det, s0, s1, wg - 0.015, wg + 0.07, zl - bw / 2, zl + bw / 2, m, "BLR")


# ------------------------------------------------------------------ mitred bands along world polylines
def _offset(pts, ws, closed):
    """mitred offset of a world polyline (2D points); ws[k] = signed offset of segment k (+ = left of its direction)"""
    P = [Vector((p[0], p[1])) for p in pts]
    n = len(P)
    segs = n if closed else n - 1
    lines = []
    for k in range(segs):
        a, b = P[k], P[(k + 1) % n]
        t = (b - a).normalized()
        lines.append((a + Vector((-t.y, t.x)) * ws[k], t, (b - a).length))
    out = []
    for i in range(n):
        if not closed and i == 0:
            out.append(lines[0][0])
            continue
        if not closed and i == n - 1:
            p, t, ln = lines[-1]
            out.append(p + t * ln)
            continue
        (p1, t1, _), (p2, t2, _) = lines[(i - 1) % segs], lines[i % segs]
        den = t1.x * t2.y - t1.y * t2.x
        if abs(den) < 1e-4:
            out.append(p2)
            continue
        s = ((p2.x - p1.x) * t2.y - (p2.y - p1.y) * t2.x) / den
        out.append(p1 + t1 * s)
    return out


def band(mb, pts, wo, wi, z0, z1, m, left_out, closed=False, inner_z0=None, faces="TOIDE"):
    """a band (coping, rail) between the outward offsets wo (outer, scalar or per segment) and wi (inner) of a world
    polyline, z0..z1. left_out: the outward side is left of the path direction. faces: T top, O outer, I inner,
    D bottom, E end caps; inner_z0 runs the inner face further down (a parapet's roof side)."""
    n = len(pts)
    segs = n if closed else n - 1
    sg = 1.0 if left_out else -1.0
    wo = wo if isinstance(wo, (list, tuple)) else [wo] * segs
    wi = wi if isinstance(wi, (list, tuple)) else [wi] * segs
    O = _offset(pts, [sg * w for w in wo], closed)
    I = _offset(pts, [sg * w for w in wi], closed)
    for k in range(segs):
        j = (k + 1) % n
        t = (Vector(pts[j][:2]) - Vector(pts[k][:2])).normalized()
        nout = Vector((-t.y, t.x)) * sg
        o0, o1, i0, i1 = O[k], O[j], I[k], I[j]
        if "T" in faces:
            mb.face([(o0.x, o0.y, z1), (o1.x, o1.y, z1), (i1.x, i1.y, z1), (i0.x, i0.y, z1)], (0, 0, 1), m)
        if "D" in faces:
            mb.face([(o0.x, o0.y, z0), (o1.x, o1.y, z0), (i1.x, i1.y, z0), (i0.x, i0.y, z0)], (0, 0, -1), m)
        if "O" in faces:
            mb.face([(o0.x, o0.y, z0), (o1.x, o1.y, z0), (o1.x, o1.y, z1), (o0.x, o0.y, z1)], (nout.x, nout.y, 0), m)
        if "I" in faces:
            zi = z0 if inner_z0 is None else inner_z0
            mb.face([(i0.x, i0.y, zi), (i1.x, i1.y, zi), (i1.x, i1.y, z1), (i0.x, i0.y, z1)], (-nout.x, -nout.y, 0), m)
    if not closed and "E" in faces:
        for (o, i, d) in ((O[0], I[0], -1), (O[-1], I[-1], 1)):
            k = 0 if d < 0 else segs - 1
            t = (Vector(pts[k + 1][:2]) - Vector(pts[k][:2])).normalized() * d
            zi = z0 if inner_z0 is None else inner_z0
            mb.face([(o.x, o.y, z0), (i.x, i.y, zi), (i.x, i.y, z1), (o.x, o.y, z1)], (t.x, t.y, 0), m)


def post(mb, p, t, h, z0, z1, m):
    """a square post (half-width h) at world xy p, aligned with direction t; no bottom face"""
    t = Vector((t[0], t[1])).normalized()
    nn = Vector((-t.y, t.x))
    c = [p + t * a * h + nn * b * h for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mb.face([(q.x, q.y, z1) for q in c], (0, 0, 1), m)
    for k in range(4):
        a, b = c[k], c[(k + 1) % 4]
        mid = (a + b) / 2 - p
        mb.face([(a.x, a.y, z0), (b.x, b.y, z0), (b.x, b.y, z1), (a.x, a.y, z1)], (mid.x, mid.y, 0), m)


def cylinder(mb, cx, cy, r, z0, z1, m, n=10):
    pts = [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    mb.face([(x, y, z1) for x, y in pts], (0, 0, 1), m)
    for k in range(n):
        (ax, ay), (bx, by) = pts[k], pts[(k + 1) % n]
        mb.face([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], ((ax + bx) / 2 - cx, (ay + by) / 2 - cy, 0), m)


def flat(mb, pts, z, m, h=0.03):
    """a thin slab over a world polygon (top + sides)"""
    pts = MS["ccw"]([tuple(p) for p in pts])
    mb.face([(x, y, z + h) for x, y in pts], (0, 0, 1), m)
    for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
        mb.face([(ax, ay, z), (bx, by, z), (bx, by, z + h), (ax, ay, z + h)], (by - ay, ax - bx, 0), m)


# =============================================================================== constants
ZC, Z_TOP = 9.1, 9.25           # wood runs to 9.1, metal coping 9.1-9.25 (parapet), inner face down to the 9.0 roof
DL1, DL2, DLC = 0.05, 0.17, 0.05   # skin depths: L1 panel, L2 wood (proud of L1), concrete
Z_PL = 0.45                      # concrete plinth top
Z_CAN = 2.9                      # level-1 canopy (tube-edged blade) under the clerestory
BAR = [W(129.6, -790.55), W(180.0, -790.55), W(180.0, -777.4), W(129.6, -777.4)]
BAR1 = [tuple(p) for p in MS["BAR1_PTS"]]
WING = [tuple(p) for p in NW_PTS]
S = Wall(W(129.6, -790.55), W(180.0, -790.55), BAR)       # s = u - 129.6, +w = lagoon (-v)
SR = 171.0 - 129.6                                         # 41.4: the SE recess starts at u 171
E_BAR = Wall(W(180.0, -790.55), W(180.0, -777.4), BAR)     # s = v + 790.55, +w = east (+u)
WB = Wall(W(129.6, -777.4), W(129.6, -790.55), BAR)        # s 0 = north corner, s L = SW corner, +w = west

# =========================================================================================== SOUTH: lagoon face
fac, gl, det, shade, wd, pn = MB(), MB(), MB(), MB(), MB(), MB()
# level 1: plinth + fibre-cement panel (u 129.6 .. 171, then the recess), wraps the SW corner
door_s = (6.4, 7.6)                                         # u 136.0 .. 137.2
S.box(fac, -(DL1 + 0.03), door_s[0], -0.02, DL1 + 0.03, -0.3, Z_PL, CONC, "B")
S.box(fac, door_s[0], door_s[1], DL1, DL1 + 0.03, -0.3, Z_PL, CONC, "BLR")      # under the door: the reveal sill is its top
S.box(fac, door_s[1], SR, -0.02, DL1 + 0.03, -0.3, Z_PL, CONC, "B")
dz = Z_PL                                                   # door sill on the plinth (grade 0.3)
L1H = [(0.7, 6.2, 0.7, 2.8, "win", 4, 1),                  # tall window group at the W end (u 130.3 .. 135.8)
       (door_s[0], door_s[1], dz, 2.8, "door", 1, 1),
       (0.9, 40.9, 2.95, 3.7, "win", 27, 1)]               # clerestory strip under the wood soffit
for c in (13.0, 19.0, 25.0, 31.0, 37.0):                    # 2-light windows every ~6 m
    L1H.append((c - 0.8, c + 0.8, 0.7, 2.8, "win", 2, 1))
L1S = [o for o in L1H if o[4] != "door"]
skin(S, pn, -DL1, SR, Z_PL, Z2, L1S + [(door_s[0], door_s[1], Z_PL, 2.8)], PANEL, d=DL1, top=False)
for o in L1H:
    fill(S, gl, det, o, wg=0.02)
S.box(fac, door_s[0] - 0.1, door_s[1] + 0.1, DL1 + 0.03, 0.6, dz - 0.12, dz, CONC, "B")   # step
# tube-edged canopy at 2.9 (blade + edge tube + outriggers), u 128.6 .. 171; it returns 2 m along the W face
S.box(shade, -1.04, SR, DL1, 0.96, Z_CAN - 0.04, Z_CAN, ALU, "B")
S.box(shade, -1.04, SR, 0.96, 1.04, Z_CAN - 0.07, Z_CAN + 0.01, MUL)
for k in range(int(SR // 3.0) + 1):
    sl = min(0.3 + k * 3.0, SR - 0.1)
    S.box(shade, sl - 0.02, sl + 0.02, DL1, 0.96, Z_CAN - 0.12, Z_CAN - 0.04, MUL, "B")
# level 2: the wood box with one continuous ribbon window, the taller corner window at the E end
L2H = [(0.6, 44.3, 5.6, 7.9, "win", 29, 1), (44.45, 50.0, 4.6, 7.9, "win", 4, 2)]
skin(S, wd, -DL2, S.L + DL2, Z2, ZC, L2H, WOOD, d=DL2, top=False)
S.face(wd, [(-DL2, 0, Z2), (SR, 0, Z2), (SR, DL2, Z2), (-DL2, DL2, Z2)], (0, 0, -1), WOOD)   # L2 overhang underside
for o in L2H:
    fill(S, gl, det, o, wg=0.03)
# the 7.0 louvred sunshade (M_SunshadeS is the lidar shelf): outriggers every ~3 m under it, slats on top, nosing
for k in range(18):
    sl = -0.7 + k * (S.L + 1.4) / 17
    S.box(shade, sl - 0.025, sl + 0.025, DL2, 1.45, 6.70, 6.85, MUL, "B")
for j in range(6):
    w0 = 0.25 + j * 0.2
    S.box(shade, -0.75, S.L + 0.75, w0, w0 + 0.05, 7.05, 7.11, ALU, "D")
S.box(shade, -0.8, S.L + 0.8, 1.45, 1.50, 6.82, 7.08, ALU)
fac.obj("F_S_Bands", "FACADE_S")
pn.obj("F_S_Panel", "FACADE_S")
wd.obj("F_S_Wood", "FACADE_S")
gl.obj("F_S_Glass", "FACADE_S")
det.obj("F_S_Mullions", "CURTAIN_DETAIL", collide=False)
shade.obj("F_S_Sunshade", "SHADE_DETAIL", collide=False)

# ================================================================================ EAST: SE corner, glazed stair, wing
fac, gl, det, wd, conc = MB(), MB(), MB(), MB(), MB()
# level 2 east end: wood, a 3-light window near the S corner and a 2-light one toward the N (M_SunshadeE crosses them)
EH = [(1.0, 4.0, 5.6, 7.9, "win", 3, 1), (10.4, 11.6, 5.6, 7.9, "win", 2, 1)]
skin(E_BAR, wd, 0.0, E_BAR.L, Z2, ZC, EH, WOOD, d=DL2, caps=(False, True), top=False)
for o in EH:
    fill(E_BAR, gl, det, o)
# level 1 recess: white-framed storefront on u 178.5 (v -789.05 .. -777.4) and on v -789.05 (u 171 .. 178.5)
RE = Wall(W(178.5, -789.05), W(178.5, -777.4), BAR1)
RS = Wall(W(171.0, -789.05), W(178.5, -789.05), BAR1)
for wl, door in ((RE, (2.0, 3.9)), (RS, None)):
    z0 = 0.3
    segs = [(0.0, wl.L)] if door is None else [(0.0, door[0]), (door[1], wl.L)]
    for a, b in segs:
        wl.face(gl, [(a, 0.03, z0), (b, 0.03, z0), (b, 0.03, Z2 - 0.05), (a, 0.03, Z2 - 0.05)], (0, 1, 0), GLASS)
        mullion_grid(wl, det, a, b, z0, Z2 - 0.05, 1.5, transoms=(2.75,), m=WHITE, bw=0.08, ends=True)
    wl.box(fac, 0.0, wl.L, -0.02, 0.12, -0.3, z0, CONC, "B")                       # curb
    wl.box(fac, 0.0, wl.L, -0.02, 0.12, Z2 - 0.05, Z2 - 0.01, WHITE, "B")         # head
    if door:
        fill(wl, gl, det, (door[0], door[1], 0.35, Z2 - 0.05, "door", 2, 2), dframe=WHITE)
# wood soffit over the recess (just under the level-2 box) and the round white columns at its corners
SOF = [W(171.0, -790.55 - DL2), W(180.0 + DL2, -790.55 - DL2), W(180.0 + DL2, -777.4), W(178.5, -777.4),
       W(178.5, -789.05), W(171.0, -789.05)]
wd.face([(x, y, Z2 - 0.01) for x, y in SOF], (0, 0, -1), WOOD)
for u, v in ((179.75, -790.3), (171.25, -790.3)):
    cylinder(fac, *W(u, v), 0.15, 0.2, Z2 - 0.01, WHITE)
# glazed stair between the wood box and the tower (u 180, v -777.4 .. -775.5): grade -> 12.85, white roof edge
GS = Wall(W(180.0, -777.4), W(180.0, -775.5), WING)
g0 = round(GS.max_grade(0.0, GS.L, 0.6) + 0.05, 2)
GS.face(gl, [(0.0, 0.03, g0), (GS.L, 0.03, g0), (GS.L, 0.03, 12.85), (0.0, 0.03, 12.85)], (0, 1, 0), GLASS)
mullion_grid(GS, det, 0.0, GS.L, g0, 12.85, 0.95, transoms=(Z2, ROOF + 0.2), m=WHITE, bw=0.07)
GS.box(fac, -0.12, GS.L, -0.02, 0.12, 12.85, 12.97, WHITE, "B")
GSS = Wall(W(179.3, -777.4), W(180.0, -777.4), [W(179.3, -777.4), W(180, -777.4), W(180, -775.5), W(179.3, -775.5)])
GSS.face(gl, [(0.0, 0.03, Z_TOP), (GSS.L, 0.03, Z_TOP), (GSS.L, 0.03, 12.85), (0.0, 0.03, 12.85)], (0, 1, 0), GLASS)
mullion_grid(GSS, det, 0.0, GSS.L, Z_TOP, 12.85, 0.7, m=WHITE, bw=0.07)
GSS.box(fac, 0.0, GSS.L - 0.02, -0.02, 0.12, 12.85, 12.97, WHITE, "B")
# north wing east faces: grey board-formed concrete; one glazed door wall (2 door pairs) at the stair landing just N
# of the tower (the sandstone stair up to it is landscape)
WE = [((-244.78, -737.1), (-244.85, -746.65)), ((-244.85, -746.65), (-243.95, -746.66)),
      ((-243.95, -746.66), (-243.95, -750.0)), ((-243.95, -750.0), tuple(W(180.0, -771.9)))]
for k, (A, B) in enumerate(WE):
    wl = Wall(A, B, WING)
    hs = []
    if k == 3:
        sill = round(wl.max_grade(0.3, wl.L - 0.3, 1.0) + 0.02, 2)
        half = (wl.L - 0.6 - 0.1) / 2
        hs = [(0.3, 0.3 + half, sill, sill + 3.0, "door", 2, 2), (0.4 + half, wl.L - 0.3, sill, sill + 3.0, "door", 2, 2)]
        wl.box(fac, 0.2, wl.L - 0.2, DLC, 0.6, sill - 0.1, sill, CONC, "B")         # landing slab edge (abuts the reveal sills)
    skin(wl, conc, 0.0, wl.L, -0.3, ZC, hs, CONC, d=DLC, top=False)
    for o in hs:
        fill(wl, gl, det, o, wg=0.02, dframe=MUL)
fac.obj("F_E_Bands", "FACADE_E")
wd.obj("F_E_Wood", "FACADE_E")
conc.obj("F_E_Concrete", "FACADE_E")
gl.obj("F_E_Glass", "FACADE_E")
det.obj("F_E_Frames", "WINDOW_DETAIL", collide=False)
# anemometer mast on the tower (photo -11)
mast = MB()
tc = W(179.25, -773.7)
post(mast, Vector(tc), W(1, 0), 0.04, 14.2, 17.2, MUL)
ax = Vector(W(1, 0))
for a, b in ((Vector(tc) - ax * 0.6, Vector(tc) + ax * 0.6),):
    band(mast, [tuple(a), tuple(b)], 0.02, -0.02, 16.9, 16.95, MUL, True)
mast.obj("F_TowerMast", "MAST_DETAIL", collide=False)

# ================================================================================ WEST: bar end + NW arm
fac, gl, det, wd, pn, shade = MB(), MB(), MB(), MB(), MB(), MB()
WB.box(fac, 0.0, WB.L - 0.02, -0.02, DL1 + 0.03, -0.3, Z_PL, CONC, "B")
WH1 = [(10.9, 12.5, 0.7, 2.8, "win", 1, 1), (10.9, 12.5, 2.95, 3.7, "win", 1, 1)]   # tall corner window + clerestory
skin(WB, pn, 0.0, WB.L, Z_PL, Z2, WH1, PANEL, d=DL1, caps=(True, False), top=False)
for o in WH1:
    fill(WB, gl, det, o, wg=0.02)
WH2 = [(4.6, 6.1, 5.6, 7.9, "win", 1, 1), (8.6, 10.1, 5.6, 7.9, "win", 1, 1)]
skin(WB, wd, 0.0, WB.L, Z2, ZC, WH2, WOOD, d=DL2, caps=(True, False), top=False, bottom=True)
for o in WH2:
    fill(WB, gl, det, o)
# the canopy returns 2 m along the W face (stops at the S canopy's back edge)
WB.box(shade, WB.L - 2.0, WB.L + DL1, DL1, 0.96, Z_CAN - 0.04, Z_CAN, ALU, "BR")
WB.box(shade, WB.L - 2.0, WB.L + 0.96, 0.96, 1.04, Z_CAN - 0.07, Z_CAN + 0.01, MUL, "R")
# NW arm (white): west face and north face; the north face follows the sloped roof profile
ARM = [W(127.5, -777.4), W(137.8, -777.4), W(137.8, -772.9), W(127.5, -772.9)]
aw = Wall(ARM[3], ARM[0], ARM)                             # west face
hs = [(1.4, 3.1, 1.6, 8.6, "win", 1, 3)]                   # tall stair window (uncertain)
skin(aw, wd, 0.0, aw.L, -0.3, 9.85, hs, WHITE, d=0.08)
for o in hs:
    fill(aw, gl, det, o, wg=0.02)
aw.box(fac, 0.0, aw.L, -0.2, 0.08, 9.85, 10.0, ALU)
an = Wall(ARM[2], ARM[3], ARM)                             # north face, s 0 = east end (u 137.8)
prof = [(0.0, 12.15), (137.8 - 133.55, 12.15), (137.8 - 130.0, 9.85), (an.L, 9.85)]
for (sa, za), (sb, zb) in zip(prof, prof[1:]):
    an.face(fac, [(sa, 0.08, -0.3), (sb, 0.08, -0.3), (sb, 0.08, zb), (sa, 0.08, za)], (0, 1, 0), WHITE)
    an.face(fac, [(sa, 0.0, za), (sb, 0.0, zb), (sb, 0.08, zb), (sa, 0.08, za)], (0, 0, 1), ALU)
fac.obj("F_W_Bands", "FACADE_W")
pn.obj("F_W_Panel", "FACADE_W")
wd.obj("F_W_Wood", "FACADE_W")
gl.obj("F_W_Glass", "FACADE_W")
det.obj("F_W_Frames", "WINDOW_DETAIL", collide=False)
shade.obj("F_W_Canopy", "SHADE_DETAIL", collide=False)

# ================================================================================ NORTH: court face + wing
fac, gl, det, wd = MB(), MB(), MB(), MB()
NC = Wall(W(153.8, -777.4), W(137.8, -777.4), BAR)         # bar's north face on the court
hs = windows(NC, 0.6, NC.L - 0.6, 1.1, 3.3, 2.6, n=4, cols=2, rows=2) + \
    windows(NC, 0.6, NC.L - 0.6, 5.2, 7.4, 2.6, n=4, cols=2, rows=2)
skin(NC, wd, 0.0, NC.L, -0.3, ZC, hs, WOOD, d=DL2, top=False)
for o in hs:
    fill(NC, gl, det, o)
# north wing: west face, the short NW edge and the north edge (grade climbs the hill from 0.8 to 9.0)
WN = [(tuple(W(153.8, -777.4)), tuple(W(153.8, -770.9))), (tuple(W(153.8, -770.9)), (-265.15, -737.1)),
      ((-265.15, -737.1), (-244.78, -737.1))]
for A, B in WN:
    wl = Wall(A, B, WING)
    hs = windows(wl, 0.8, wl.L - 0.8, 1.1, 3.3, 1.5, pitch=3.2, rows=2) + \
        windows(wl, 0.8, wl.L - 0.8, 5.2, 7.4, 1.5, pitch=3.2, rows=2)
    skin(wl, wd, 0.0, wl.L, -0.3, ZC, hs, WOOD, d=DL2, top=False)
    for o in hs:
        fill(wl, gl, det, o)
fac.obj("F_N_Bands", "FACADE_N")
wd.obj("F_N_Wood", "FACADE_N")
gl.obj("F_N_Glass", "FACADE_N")
det.obj("F_N_Frames", "WINDOW_DETAIL", collide=False)

# ================================================================================ LEVEL 3: glass pavilion, monitor
fac, gl, det, wd = MB(), MB(), MB(), MB()
G0, G1, TR = 9.3, L3_SLAB, 11.6               # glazing over a 0.4 m concrete base, up to the roof slab; transom
n3 = len(L3_IN)
sign_done = False
for k in range(n3):
    A, B = L3_IN[k], L3_IN[(k + 1) % n3]
    wl = Wall(A, B, L3_IN)
    if wl.L < 0.3:
        continue
    if k == 1:                                  # east face: only the strip south of the glazed stair shows
        s1 = (-777.4) - (-778.35)
        wl.box(fac, 0.0, s1, -0.02, 0.06, DECK, G0, CONC, "B")
        wl.face(gl, [(0.0, 0.03, G0), (s1, 0.03, G0), (s1, 0.03, G1), (0.0, 0.03, G1)], (0, 1, 0), GLASS)
        mullion_grid(wl, det, 0.0, s1, G0, G1, 1.5, transoms=(TR,))
        continue
    if k == n3 - 1:                             # west face: white panel with two tall windows
        hs = [(1.6, 3.1, 9.4, 12.3, "win", 1, 2), (wl.L - 3.1, wl.L - 1.6, 9.4, 12.3, "win", 1, 2)]
        skin(wl, wd, 0.0, wl.L, DECK, G1, hs, WHITE, d=0.08, top=False)
        for o in hs:
            fill(wl, gl, det, o, wg=0.02)
        continue
    mon_n = abs(A[1] + 745.6) < 0.01 and abs(B[1] + 745.6) < 0.01     # the monitor's N face, flush with level 3
    zt = mon_top(-745.6) - 0.1 if mon_n else G1
    door = None
    if k == 0:                                  # roof-garden door pair (S face, onto the terrace)
        door = (2.0, 3.8)
    if k == 3:                                  # main entrance on the plaza (NE diagonal, under the roof overhang)
        m0 = wl.L / 2
        door = (m0 - 0.95, m0 + 0.95)
    base_segs = [(0.0, wl.L)] if door is None else [(0.0, door[0]), (door[1], wl.L)]
    for a, b in base_segs:
        wl.box(fac, a, b, -0.02, 0.06, DECK, G0, CONC, "B")
        wl.face(gl, [(a, 0.03, G0), (b, 0.03, G0), (b, 0.03, zt), (a, 0.03, zt)], (0, 1, 0), GLASS)
    if door:
        wl.face(gl, [(door[0], 0.03, 11.45), (door[1], 0.03, 11.45), (door[1], 0.03, zt), (door[0], 0.03, zt)],
                (0, 1, 0), GLASS)
        fill(wl, gl, det, (door[0], door[1], ROOF, 11.45, "door", 2, 1), wg=0.03, dframe=MUL)
    mullion_grid(wl, det, 0.0, wl.L, G0, zt, 1.5, transoms=(TR, 12.75) if mon_n else (TR,))
    if k == 3 and not sign_done:               # lettering band over the entrance doors
        sg = MB()
        wl.box(sg, m0 - 1.8, m0 + 1.8, 0.11, 0.17, 11.70, 12.10, SIGNM, "B")
        sg.obj("SIGN_1", "SIGN_DETAIL", collide=False, props={"text": "Center for Sustainable Landscapes"})
        sign_done = True
# monitor: glazed S, E and W faces from the roof slab up to the sloped roof (14.6 N -> 16.1 S)
MON = [(-253.6, -752.1), (-247.6, -752.1), (-247.6, -745.6), (-253.6, -745.6)]
for A, B in zip(MON, MON[1:] + MON[:1]):
    if abs(A[1] + 745.6) < 0.01 and abs(B[1] + 745.6) < 0.01:
        continue                                # N face: done with level 3 (glass from 9.3)
    wl = Wall(A, B, MON)
    z0 = UPPER + 0.02

    def ztop(sl, wl=wl):
        return mon_top(wl.xy(sl)[1]) - 0.1
    wl.face(gl, [(0.0, 0.03, z0), (wl.L, 0.03, z0), (wl.L, 0.03, ztop(wl.L)), (0.0, 0.03, ztop(0.0))], (0, 1, 0), GLASS)
    nb = max(2, round(wl.L / 1.5))
    for i in range(nb + 1):
        sl = min(max(wl.L * i / nb, 0.03), wl.L - 0.03)
        wl.box(det, sl - 0.03, sl + 0.03, 0.015, 0.10, z0, ztop(sl), MUL, "BD")
    wl.box(det, 0.0, wl.L, 0.015, 0.10, z0, z0 + 0.06, MUL, "BLR")
fac.obj("F_L3_Base", "LEVEL3")
wd.obj("F_L3_Skin", "LEVEL3")
gl.obj("F_L3_Glass", "LEVEL3")
det.obj("F_L3_Frames", "WINDOW_DETAIL", collide=False)

# ================================================================================ ROOFS: copings, paving, PV
rf = MB()
# bar parapet (W, S, E edges): mitred metal coping 9.1-9.25, its roof side down to the 9.0 green roof
band(rf, [W(129.6, -777.4), W(129.6, -790.55), W(180.0, -790.55), W(180.0, -777.4)], DL2 + 0.04, -0.25, ZC, Z_TOP,
     ALU, left_out=False, inner_z0=ROOF)
# court face, north wing (W face, NW edge, north edge on the hill) and the wing's concrete east faces
COURT = [W(137.8, -777.4), W(153.8, -777.4), W(153.8, -770.9), (-265.15, -737.1), (-244.78, -737.1),
         (-244.85, -746.65), (-243.95, -746.66), (-243.95, -750.0), W(180.0, -771.9)]
band(rf, COURT, [DL2 + 0.04] * 4 + [DLC + 0.04] * 4, -0.25, ZC, Z_TOP, ALU, left_out=True, inner_z0=ROOF)
# rooftop boxes (white, 11.7 / 10.8 / 10.25) and the stair tower (14.05): closed coping rings
for (u0, u1, v0, v1, zt) in ((129.6, 141.5, -783.1, -780.3, 11.7), (129.6, 134.4, -780.3, -777.4, 10.8),
                             (145.4, 147.6, -782.0, -779.5, 10.25), (178.0, 180.5, -775.5, -771.9, 14.05)):
    P = [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]           # ccw: outward is right of the path
    band(rf, P, 0.05, -0.2, zt, zt + 0.12, ALU, left_out=False, closed=True, faces="TOID")
# paving (0.04 m slabs; the lidar reads the planted roof flat at 8.96-9.00, so no raised beds):
flat(rf, [W(129.85, -789.8), W(170.0, -789.8), W(170.0, -788.6), W(129.85, -788.6)], ROOF, PAVE, 0.04)   # S walk
flat(rf, [W(129.85, -788.6), W(131.65, -788.6), W(131.65, -783.1), W(129.85, -783.1)], ROOF, PAVE, 0.04)  # W walk
flat(rf, [W(141.5, -779.2), W(158.5, -779.2), W(158.5, -777.65), W(141.5, -777.65)], ROOF, PAVE, 0.04)    # N walk
flat(rf, [W(141.5, -788.6), W(143.0, -788.6), W(158.5, -780.6), W(158.5, -779.35), W(157.0, -779.35),
          W(141.5, -787.3)], ROOF, PAVE, 0.04)                                                            # diagonal
flat(rf, [W(158.5, -782.0), W(170.0, -782.0), W(170.0, -789.8), W(179.75, -789.8), W(179.75, -778.4),
          W(158.5, -778.4)], ROOF, PAVE, 0.04)                                                            # E terrace
flat(rf, [W(142.0, -782.2), W(142.0, -779.4), W(152.5, -779.4), W(152.5, -781.3)], ROOF, PAVE, 0.04)
# PV on the monitor roof: rows of modules (dark) with aluminium frames, following the 14.6 -> 16.1 slope
for r in range(4):
    y0, y1 = -745.85 - r * 1.55, -745.85 - r * 1.55 - 1.45
    for x0, x1 in ((-253.4, -250.65), (-250.55, -247.8)):
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        rf.face([(x, y, mon_top(y) + 0.08) for x, y in pts], (0, -0.23, 1), PV)
        for (ax_, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            rf.face([(ax_, ay, mon_top(ay) + 0.01), (bx, by, mon_top(by) + 0.01), (bx, by, mon_top(by) + 0.08),
                     (ax_, ay, mon_top(ay) + 0.08)], (by - ay, ax_ - bx, 0), ALU)
rf.obj("R_Roofs", "ROOFS")

# ================================================================================ ROOF RAIL (collidable)
rl = MB()
RAIL_W, Z_R0, Z_R1, Z_RM = -0.10, Z_TOP, 10.3, 9.78


def rail(pts, left_out):
    sg = 1.0 if left_out else -1.0
    C = _offset(pts, [sg * RAIL_W] * (len(pts) - 1), False)
    for k in range(len(C) - 1):
        a, b = C[k], C[k + 1]
        n = max(1, math.ceil((b - a).length / 1.5))
        for i in range(0 if k == 0 else 1, n + 1):
            post(rl, a + (b - a) * (i / n), b - a, 0.025, Z_R0, Z_R1 - 0.05, RAIL)
    for z0, z1 in ((Z_R1 - 0.05, Z_R1), (Z_RM - 0.025, Z_RM + 0.025)):
        band(rl, pts, RAIL_W + 0.025, RAIL_W - 0.025, z0, z1, RAIL, left_out)


rail([W(129.6, -783.25), W(129.6, -790.55), W(180.0, -790.55), W(180.0, -777.55)], False)    # W, S (lagoon), E
rail([W(137.95, -777.4), W(153.8, -777.4), W(153.8, -770.9), (-265.15, -737.1), (-253.0, -737.1)], True)  # court
rail([(-244.8, -742.0), (-244.85, -746.65), (-243.95, -746.66), (-243.95, -749.6)], True)    # wing E (stair side)
rl.obj("F_Roof_Rail", "ROOF_RAIL")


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
            ax_ = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                if ax_ == 2:
                    uv[li].uv = (c.x, c.y if n.z > 0 else -c.y)
                elif ax_ == 0:
                    uv[li].uv = (c.y if n.x > 0 else -c.y, c.z)
                else:
                    uv[li].uv = (-c.x if n.y > 0 else c.x, c.z)
    return len(done)


print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify, save
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for o in _all_objs(top):
    if o.type != "MESH":
        continue
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    me.calc_loop_triangles()
    tris[o.name] = len(me.loop_triangles)
    total += len(me.loop_triangles)
    e.to_mesh_clear()
print("TRIS", total, json.dumps({k: v for k, v in tris.items() if not k.startswith("M_")}))
print("L3_IN", [tuple(round(c, 2) for c in p) for p in L3_IN])
if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()

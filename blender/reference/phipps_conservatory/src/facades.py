# Phipps Conservatory (OSM relation/2785563 + relation/18260908): facade / roof pass for CMU Sim. Re-runnable:
#   blender -b blender/phipps_conservatory.blend --python blender/reference/phipps_conservatory/src/facades.py
# Rebuilds the massing (src/massing.py, no verify/save) while recording every volume's plan rings, then builds the
# visible skin details on top of the lidar-verified glass volumes (which stay the glazing, the shadow source and
# the collider):
#   - IRON_DETAIL (cm_collide 0): white-painted glazing bars (sash bars) at ~0.75 m on the Victorian range, heavier
#     ribs every ~3 m and on every polygon corner of the domes / apses / tiers, eave gutters, purlins on every tier
#     and dome ring, ridge caps; Venlo bars, ridges and gutters on the production range; the aluminium grid of the
#     Tropical Forest Conservatory (curved wall bands + mullions, roof grid) and the exhibit hall curtain wall.
#     Every bar polyline is clipped against the other volumes (segments inside a neighbour are dropped) and cut
#     into < 6 m pieces so the collider builder sees short facade relief.
#   - FACADE_VICTORIAN / FACADE_WELCOME / FACADE_TFC: the low stone kneewall the glass walls stand on (grade + 0.75
#     from the DEM), the limestone vestibule's cornice and plinth, doors (Welcome Center, the two spine porches).
#   - ROOFS: the exhibit hall's roof-edge fascia and the PV array rows, the flat-roof copings.
# Frame P (u, v) as in massing.py: u = x cos43 + y sin43 (SW -> NE, the Victorian front faces +u), v = -x sin + y cos.
# No sign wording was verified (Street View unavailable this pass; obliques showed none legible): no SIGN_ panels.
import json
import math

import bpy

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "phipps_conservatory", "PHIPPS_CONSERVATORY"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

# ------------------------------------------------------------------ massing, re-run while recording the volumes
_src = open(SRC + "massing.py").read()
_cut = _src.index('GL = "MAT_ConservatoryVaultGlass"')
MS = {"__name__": "__v__"}
exec(_src[:_cut], MS)          # materials, helpers, collection reset
REC = {}                       # name -> ("loft", rings, base) | ("prism", u0, u1, section, base) | ("plane", pts, zf, base)


def _area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts))) / 2


_loft0, _prism0, _plane0 = MS["loft"], MS["prism_v"], MS["plane_top"]


def _loft(name, rings, base, mat, topmat=None, wallmat=None):
    rr = [(z, list(p)) for z, p in rings]
    if _area(rr[0][1]) < 0:
        rr = [(z, p[::-1]) for z, p in rr]
    REC[name] = ("loft", rr, base, mat, topmat or mat)
    return _loft0(name, rings, base, mat, topmat, wallmat)


def _prism(name, u0, u1, section, base, mat, topmat=None):
    REC[name] = ("prism", u0, u1, list(section), base)
    return _prism0(name, u0, u1, section, base, mat, topmat)


def _plane(name, pts, zf, base, mat, wallmat=None):
    p = list(pts)
    if _area(p) < 0:
        p = p[::-1]
    REC[name] = ("plane", p, zf, base)
    return _plane0(name, pts, zf, base, mat, wallmat)


MS["loft"], MS["prism_v"], MS["plane_top"] = _loft, _prism, _plane
exec(_src[_cut:_src.index("tris = sum(")], MS)
MCOLL = MS["coll"]
TH = MS["TH"]
CT, ST = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * CT - v * ST, u * ST + v * CT)


# ------------------------------------------------------------------ materials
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


VGL, PGL, TGL = "MAT_ConservatoryVaultGlass", "MAT_GreenhouseGlass", "MAT_TFCGlass"
LIME, MEMB, PV = "MAT_Limestone", "MAT_RoofMembrane", "MAT_SolarPanel"
IRON, DARK = "MAT_WhiteMetal", "MAT_MullionDark"
# glass a little darker than the massing's milky value so the white ironwork reads against it (panes reflect the
# sky / show the planting; the summer shade wash keeps them pale green-grey)
mat(VGL, (0.64, 0.74, 0.70), 0.12)   # review: milky pale green-white panes (Street View)
mat(PGL, (0.70, 0.75, 0.74), 0.2)
mat(TGL, (0.42, 0.52, 0.54), 0.08)
mat(IRON, (0.90, 0.90, 0.88), 0.45, 0.2)    # white-painted iron / aluminium (shared name, MAT_WhiteMetal)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)    # door frames (shared name)

# ------------------------------------------------------------------ DEM (bare earth) sampler
_ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_dem = _ref["dem"]
del _ref


def grade(u, v):
    """bilinear DEM height at frame-P (u, v) (DEM values are cell centres)"""
    x, y = W(u, v)
    fx = (x - _dem["x0"]) / _dem["cell"] - 0.5
    fy = (y - _dem["y0"]) / _dem["cell"] - 0.5
    i0 = min(max(int(math.floor(fx)), 0), _dem["nx"] - 2)
    j0 = min(max(int(math.floor(fy)), 0), _dem["ny"] - 2)
    tx, ty = min(max(fx - i0, 0.0), 1.0), min(max(fy - j0, 0.0), 1.0)
    z = _dem["z"]
    nx = _dem["nx"]
    a, b = z[j0 * nx + i0], z[j0 * nx + i0 + 1]
    c, d = z[(j0 + 1) * nx + i0], z[(j0 + 1) * nx + i0 + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


# ------------------------------------------------------------------ volumes: inside test
def _pip(u, v, poly):
    c = False
    n = len(poly)
    for i in range(n):
        (a, b), (p, q) = poly[i], poly[(i + 1) % n]
        if (b > v) != (q > v) and u < a + (v - b) * (p - a) / (q - b):
            c = not c
    return c


def inside(name, u, v, z):
    r = REC[name]
    if r[0] == "loft":
        rings, base = r[1], r[2]
        if z < base or z > rings[-1][0]:
            return False
        if z <= rings[0][0]:
            return _pip(u, v, rings[0][1])
        for k in range(len(rings) - 1):
            z0, z1 = rings[k][0], rings[k + 1][0]
            if z0 <= z <= z1:
                t = 0 if z1 - z0 < 1e-6 else (z - z0) / (z1 - z0)
                poly = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(rings[k][1], rings[k + 1][1])]
                return _pip(u, v, poly)
        return False
    if r[0] == "prism":
        _, u0, u1, sec, base = r
        if not (min(u0, u1) <= u <= max(u0, u1)) or z < base or not (sec[0][0] <= v <= sec[-1][0]):
            return False
        for (va, za), (vb, zb) in zip(sec, sec[1:]):
            if va <= v <= vb:
                zt = za if vb - va < 1e-6 else za + (zb - za) * (v - va) / (vb - va)
                return z <= zt
        return False
    _, pts, zf, base = r
    return base <= z <= zf(u, v) and _pip(u, v, pts)


BBOX = {}


def _bbox(name):
    r = REC[name]
    if r[0] == "loft":
        pts = r[1][0][1]
        return (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts))
    if r[0] == "prism":
        return (min(r[1], r[2]), max(r[1], r[2]), r[3][0][0], r[3][-1][0])
    pts = r[1]
    return (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts))


def hidden(owner, u, v, z):
    for n in REC:
        if n == owner:
            continue
        if n not in BBOX:
            BBOX[n] = _bbox(n)
        b = BBOX[n]
        if b[0] <= u <= b[1] and b[2] <= v <= b[3] and inside(n, u, v, z):
            return True
    return False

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
        if name.endswith("_DETAIL"):
            c["cm_collide"] = 0
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------ mesh builder (frame P in, world out)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def vert(s, p):
        x, y = W(p[0], p[1])
        s.v.append((x, y, p[2]))
        return len(s.v) - 1

    def face(s, pts, m):
        s.f.append([s.vert(p) for p in pts])
        s.m.append(s._mi(m))

    def obj(s, name, cname, props=None):
        if not s.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for m in s.mats:
            me.materials.append(bpy.data.materials[m])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        me.validate()
        me.update()
        o = bpy.data.objects.new(name, me)
        for k, val in (props or {}).items():
            o[k] = val
        coll(cname).objects.link(o)
        return o


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    L = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
    return (0.0, 0.0, 1.0) if L < 1e-9 else (a[0] / L, a[1] / L, a[2] / L)


def dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


# door openings (frame P boxes u0, u1, v0, v1, z0, z1): bars and ribs are cut where they cross a door, and the
# kneewall is cut across each door span (door width + 0.3 m); filled in before any ironwork is built
DOOR_BOXES = []


def _clip_box(a, b, bx, pad):
    """parametric interval (t0, t1) of segment a->b inside the box (expanded by pad), or None (Liang-Barsky)"""
    t0, t1 = 0.0, 1.0
    for k in range(3):
        lo, hi = bx[2 * k] - pad, bx[2 * k + 1] + pad
        d = b[k] - a[k]
        if abs(d) < 1e-12:
            if a[k] < lo or a[k] > hi:
                return None
            continue
        ta, tb = (lo - a[k]) / d, (hi - a[k]) / d
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t0 >= t1:
            return None
    return (t0, t1)


def keep_intervals(a, b, boxes, pad=0.0, dims=3):
    """parts [(t0, t1)] of segment a->b outside every box (dims 2: plan only)"""
    keep = [(0.0, 1.0)]
    for bx in boxes:
        if dims == 2:
            hit = _clip_box((a[0], a[1], 0.0), (b[0], b[1], 0.0), bx[:4] + (-1.0, 1.0), pad)
        else:
            hit = _clip_box(a, b, bx, pad)
        if not hit:
            continue
        out = []
        for s0, s1 in keep:
            if hit[1] <= s0 or hit[0] >= s1:
                out.append((s0, s1))
                continue
            if hit[0] > s0:
                out.append((s0, hit[0]))
            if hit[1] < s1:
                out.append((hit[1], s1))
        keep = out
    return keep


PIECE = 2.4     # m: bars are cut into straight pieces no longer than this: a straight vertical or horizontal stick is
                # facade relief to the collider builder (dropped), and above the walk zone a piece < 2.6 m is a speck
                # it drops when over budget, so the glass volumes stay exact in COLLIDER_
GAP = 0.016     # m: gap between pieces (> the 1 cm proxy weld) at every bend and cut


def bar(mb, owner, pts, nrm, w, m, off=0.03, depth=0.0, closed=False):
    """a bar along the surface polyline pts (frame P, z), outward normals nrm per point: a ribbon of width w
    standing off the surface by `off` (depth > 0: a rib with two sides). Segments whose midpoint (nudged outward)
    lies inside another volume are dropped; every segment is its own piece (cut again past PIECE)."""
    P = list(pts) + ([pts[0]] if closed else [])
    N = list(nrm) + ([nrm[0]] if closed else [])
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        L = dist(a, b)
        if L < 0.05:
            continue
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2)
        na, nb = N[i], N[i + 1]
        nm = norm(add(na, nb))
        q = add(mid, nm, 0.12)
        if owner is not None and hidden(owner, q[0], q[1], q[2]):
            continue
        T = norm(sub(b, a))
        g = GAP / 2 / L
        spans = []
        for s0, s1 in (keep_intervals(a, b, DOOR_BOXES, pad=w / 2 + 0.02) if DOOR_BOXES else [(0.0, 1.0)]):
            if (s1 - s0) * L < 0.08:
                continue
            k = max(1, math.ceil((s1 - s0) * L / PIECE))
            spans += [(s0 + (s1 - s0) * ci / k, s0 + (s1 - s0) * (ci + 1) / k) for ci in range(k)]
        for c0, c1 in spans:
            t0, t1 = c0 + g, c1 - g
            if t1 - t0 < 1e-3:
                continue
            pa, pb = add(a, sub(b, a), t0), add(a, sub(b, a), t1)
            n0 = norm(add(na, sub(nb, na), t0))
            n1 = norm(add(na, sub(nb, na), t1))
            B0, B1 = norm(cross(n0, T)), norm(cross(n1, T))
            h = w / 2
            ai, bi = add(pa, n0, off), add(pb, n1, off)
            ao, bo = add(pa, n0, off + depth), add(pb, n1, off + depth)
            mb.face([add(ao, B0, -h), add(bo, B1, -h), add(bo, B1, h), add(ao, B0, h)], m)
            if depth > 0:
                mb.face([add(ai, B0, -h), add(bi, B1, -h), add(bo, B1, -h), add(ao, B0, -h)], m)
                mb.face([add(ai, B0, h), add(ao, B0, h), add(bo, B1, h), add(bi, B1, h)], m)


def box(mb, u0, u1, v0, v1, z0, z1, m, faces="all"):
    """axis box in frame P; faces: 'all' or a string of e (+u) w (-u) n (+v) s (-v) t (top) b (bottom)"""
    c = {k: (u, v, z) for k, (u, v, z) in {
        0: (u0, v0, z0), 1: (u1, v0, z0), 2: (u1, v1, z0), 3: (u0, v1, z0),
        4: (u0, v0, z1), 5: (u1, v0, z1), 6: (u1, v1, z1), 7: (u0, v1, z1)}.items()}
    F = {"b": (0, 3, 2, 1), "t": (4, 5, 6, 7), "s": (0, 1, 5, 4), "e": (1, 2, 6, 5), "n": (2, 3, 7, 6),
         "w": (3, 0, 4, 7)}
    for k, idx in F.items():
        if faces == "all" or k in faces:
            mb.face([c[i] for i in idx], m)


# ------------------------------------------------------------------ loft ironwork
def ring_pt(ring, i, f):
    n = len(ring)
    a, b = ring[i], ring[(i + 1) % n]
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)


def loft_iron(mb, name, sp, rib_sp, w=0.06, rib_w=0.12, rib_d=0.10, ring_lines="all", knee=0.75,
              bar_m=IRON, gutter_w=0.22, bars_up=True, skip_edge=None):
    """glazing bars up every face of a recorded loft (constant fraction across the rings), ribs, ring lines.
    Returns the kneewall top per ring-0 vertex."""
    _, rings, base, _m, _tm = REC[name]
    n = len(rings[0][1])
    z0 = rings[0][0]
    levels = [(None, rings[0][1])] + rings   # level 0 = the kneewall top, then each ring

    def P(k, i, f):
        u, v = ring_pt(levels[k][1], i, f)
        if k == 0:
            if not knee:
                return (u, v, base)
            return (u, v, min(grade(u, v) + knee, z0 - 0.4))
        return (u, v, levels[k][0])

    def Nrm(k, i, f):
        ring = levels[k][1]
        a, b = ring[i], ring[(i + 1) % n]
        T = (b[0] - a[0], b[1] - a[1], 0.0)
        out = norm((T[1], -T[0], 0.0))
        lo, hi = max(k - 1, 0), min(k + 1, len(levels) - 1)
        if k <= 1:
            Up = (0.0, 0.0, 1.0)
        else:
            Up = sub(P(hi, i, f), P(lo, i, f))
        Nn = norm(cross(T, Up))
        if Nn[0] * out[0] + Nn[1] * out[1] < -1e-6 or (abs(Nn[0]) + abs(Nn[1]) < 1e-3 and Nn[2] < 0):
            Nn = (-Nn[0], -Nn[1], -Nn[2])
        return Nn

    if bars_up:
        for i in range(n):
            if skip_edge and skip_edge(i, rings[0][1][i], rings[0][1][(i + 1) % n]):
                continue
            L = math.dist(rings[0][1][i], rings[0][1][(i + 1) % n])
            nb = max(1, round(L / sp))
            every = max(1, round(rib_sp / sp)) if rib_sp else 0
            for j in range(nb):
                f = j / nb
                rib = j == 0 or (every and j % every == 0)
                pts = [P(k, i, f) for k in range(len(levels))]
                nrm = [Nrm(k, i, f) for k in range(len(levels))]
                if rib:
                    bar(mb, name, pts, nrm, rib_w, bar_m, off=-0.04, depth=rib_d)
                else:
                    bar(mb, name, pts, nrm, w, bar_m, off=0.015)
    ks = range(1, len(levels)) if ring_lines == "all" else ring_lines
    for k in ks:
        pts, nrm = [], []
        for i in range(n):
            pts.append(P(k, i, 0.0))
            nrm.append(norm(add(Nrm(k, i, 0.0), Nrm(k, (i - 1) % n, 1.0))))
        ww = gutter_w if k == 1 else 0.10
        bar(mb, name, pts, nrm, ww, bar_m, off=0.02 if k == 1 else -0.03, depth=0.12 if k == 1 else 0.07, closed=True)
    return knee


def kneewall(mb, name, knee, m=LIME, t=0.14, piece=3.0):
    """low masonry wall under the glass: outer face + top, standing proud of the glass wall by t"""
    _, rings, base, _m, _tm = REC[name]
    ring = rings[0][1]
    z0 = rings[0][0]
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        T = (b[0] - a[0], b[1] - a[1])
        L = math.hypot(*T)
        if L < 1e-4:
            continue
        o = (T[1] / L * t, -T[0] / L * t)
        spans = keep_intervals((a[0], a[1], 0.0), (b[0], b[1], 0.0), DOOR_BOXES, pad=0.15, dims=2)
        for s0, s1 in spans:
            if (s1 - s0) * L < 0.1:
                continue
            k = max(1, math.ceil((s1 - s0) * L / piece))
            ts = [s0 + (s1 - s0) * j / k for j in range(k + 1)]
            pts = [(a[0] + T[0] * tt, a[1] + T[1] * tt) for tt in ts]
            zs = [min(grade(p[0], p[1]) + knee, z0 - 0.4) for p in pts]
            for j in range(k):
                p, q = pts[j], pts[j + 1]
                za, zb = zs[j], zs[j + 1]
                mu, mv = (p[0] + q[0]) / 2 + o[0] * 2, (p[1] + q[1]) / 2 + o[1] * 2
                if hidden(name, mu, mv, (za + zb) / 2 - 0.2):
                    continue
                A0, B0 = (p[0] + o[0], p[1] + o[1]), (q[0] + o[0], q[1] + o[1])
                mb.face([(A0[0], A0[1], base), (B0[0], B0[1], base), (B0[0], B0[1], zb), (A0[0], A0[1], za)], m)
                mb.face([(A0[0], A0[1], za), (B0[0], B0[1], zb), (q[0], q[1], zb), (p[0], p[1], za)], m)
            # end caps where a door cut the wall (both windings: seen from either side of the cut)
            for tt, zc, cut in ((s0, zs[0], s0 > 1e-6), (s1, zs[-1], s1 < 1 - 1e-6)):
                if not cut:
                    continue
                p = (a[0] + T[0] * tt, a[1] + T[1] * tt)
                P0 = (p[0] + o[0], p[1] + o[1])
                cap = [(p[0], p[1], base), (P0[0], P0[1], base), (P0[0], P0[1], zc), (p[0], p[1], zc)]
                mb.face(cap, m)
                mb.face(cap[::-1], m)


def cap_grid(mb, name, sp_u, sp_v, z, m=IRON, w=0.06):
    """bars on a flat glass roof of a recorded box loft (one ring, axis-aligned rectangle)"""
    ring = REC[name][1][-1][1]
    us, vs = [p[0] for p in ring], [p[1] for p in ring]
    u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
    up = (0.0, 0.0, 1.0)
    nu = max(1, round((u1 - u0) / sp_u))
    for k in range(1, nu):
        u = u0 + (u1 - u0) * k / nu
        bar(mb, name, [(u, v0, z), (u, v1, z)], [up, up], w, m, off=0.03)
    nv = max(1, round((v1 - v0) / sp_v))
    for k in range(1, nv):
        v = v0 + (v1 - v0) * k / nv
        bar(mb, name, [(u0, v, z), (u1, v, z)], [up, up], w, m, off=0.03)


# ================================================================== VICTORIAN RANGE (Lord & Burnham 1893)
VIC_WINGS = ["M_FrontSpine", "M_CrossNW", "M_CrossSE", "M_RearNW", "M_RearSE", "M_RearCrossSE"]
VIC_DOMES = ["M_DomeNW", "M_DomeSE"]
VIC_TIER = ["M_PalmCourt", "M_RearCentre"]
VIC_LOW = ["M_PorchNW", "M_PorchNWStub", "M_PorchSE", "M_PorchSEStub", "M_LinkPC", "M_LinkW"]

# porch doors: double doors (dark frame, glazed) in the outer end of each porch stub, at the local grade
DOOR_W, DOOR_H = 1.8, 2.4


def door_v(mb, uc, vface, sgn, w=DOOR_W, h=DOOR_H):
    """door in a wall facing sgn*v at v = vface (frame and panels proud of the glass by 0.06-0.12)"""
    g = grade(uc, vface + sgn * 1.0)
    # frame 0.16 deep: 2 cm proud of the 0.14 kneewall plane (review: the old 0.14 frame z-fought with it)
    box(mb, uc - w / 2 - 0.12, uc + w / 2 + 0.12, min(vface, vface + sgn * 0.16), max(vface, vface + sgn * 0.16), g, g + h + 0.15, DARK)
    # glazed leaves inset into the frame: two glass panels
    for k in (-1, 1):
        u0 = uc + (0.06 if k > 0 else -w / 2 + 0.06)
        u1 = uc + (w / 2 - 0.06 if k > 0 else -0.06)
        vv = vface + sgn * 0.18
        z0, z1 = g + 0.25, g + h - 0.1
        quad = [(u0, vv, z0), (u1, vv, z0), (u1, vv, z1), (u0, vv, z1)]
        mb.face(quad if sgn < 0 else quad[::-1], VGL)


def door_u(mb, vc, uface, sgn, w=DOOR_W, h=DOOR_H, gz=None):
    g = grade(uface + sgn * 1.0, vc) if gz is None else gz
    box(mb, min(uface, uface + sgn * 0.16), max(uface, uface + sgn * 0.16), vc - w / 2 - 0.12, vc + w / 2 + 0.12, g, g + h + 0.15, DARK)
    for k in (-1, 1):
        v0 = vc + (0.06 if k > 0 else -w / 2 + 0.06)
        v1 = vc + (w / 2 - 0.06 if k > 0 else -0.06)
        uu = uface + sgn * 0.18
        z0, z1 = g + 0.25, g + h - 0.1
        quad = [(uu, v0, z0), (uu, v1, z0), (uu, v1, z1), (uu, v0, z1)]
        mb.face(quad if sgn > 0 else quad[::-1], VGL)



PORCH_DOORS = [(-594.7, -293.1, +1),     # NW porch stub, facing NW (+v)
               (-594.7, -432.1, -1)]     # SE porch stub, facing SE (-v)
for _uc, _vf, _sg in PORCH_DOORS:
    _g = grade(_uc, _vf + _sg * 1.0)
    DOOR_BOXES.append((_uc - DOOR_W / 2 - 0.12, _uc + DOOR_W / 2 + 0.12, _vf - 0.4, _vf + 0.4, _g - 1.0,
                       _g + DOOR_H + 0.2))

iron_v = MB()
fac_v = MB()
for nm in VIC_WINGS:
    rings = REC[nm][1]
    mid = len(rings) // 2
    zk = loft_iron(iron_v, nm, 0.9, 3.2, ring_lines=[1, mid + 1, len(rings)])
    kneewall(fac_v, nm, zk)
for nm in VIC_DOMES:
    # octagonal domes: a rib on each of the 8 corners, 3 bars per face, every ring a purlin
    loft_iron(iron_v, nm, 1.0, 0, knee=0)
for nm in VIC_TIER:
    zk = loft_iron(iron_v, nm, 0.9, 3.2)
    kneewall(fac_v, nm, zk)
for nm in VIC_LOW:
    zk = loft_iron(iron_v, nm, 0.9, 3.2)
    kneewall(fac_v, nm, zk)
cap_grid(iron_v, "M_LinkPC", 0.75, 9.0, REC["M_LinkPC"][1][-1][0])

# Palm Court crown: white lantern cresting along the clerestory ridge (a low rail with a run of pierced lozenges,
# two-sided) and a finial at the front (+u) edge (Street View); cm_collide 0 with the rest of IRON_DETAIL
_pc = REC["M_PalmCourt"][1][-1]
_pz = _pc[0]
_pu = sum(p[0] for p in _pc[1]) / len(_pc[1])
_pv0, _pv1 = min(p[1] for p in _pc[1]) + 0.3, max(p[1] for p in _pc[1]) - 0.3
box(iron_v, _pu - 0.05, _pu + 0.05, _pv0, _pv1, _pz, _pz + 0.12, IRON, "ewnst")
_nl = max(2, round((_pv1 - _pv0) / 0.6))
for _k in range(_nl + 1):
    _v = _pv0 + (_pv1 - _pv0) * _k / _nl
    _lz = [(_v - 0.2, _pz + 0.32), (_v, _pz + 0.12), (_v + 0.2, _pz + 0.32), (_v, _pz + 0.62)]
    _q = [(_pu, vv, zz) for vv, zz in _lz]
    iron_v.face(_q, IRON)
    iron_v.face(_q[::-1], IRON)
_fu, _fv = _pu + 0.6, (_pv0 + _pv1) / 2
for _i in range(8):           # octagonal shaft, a bulb and a spike
    a0, a1 = 2 * math.pi * _i / 8, 2 * math.pi * (_i + 1) / 8
    def _r(a, r, z):
        return (_fu + r * math.cos(a), _fv + r * math.sin(a), z)
    iron_v.face([_r(a0, 0.07, _pz), _r(a1, 0.07, _pz), _r(a1, 0.07, _pz + 0.7), _r(a0, 0.07, _pz + 0.7)], IRON)
    iron_v.face([_r(a0, 0.07, _pz + 0.7), _r(a1, 0.07, _pz + 0.7), _r(a1, 0.18, _pz + 0.85), _r(a0, 0.18, _pz + 0.85)], IRON)
    iron_v.face([_r(a0, 0.18, _pz + 0.85), _r(a1, 0.18, _pz + 0.85), _r(a1, 0.04, _pz + 1.0), _r(a0, 0.04, _pz + 1.0)], IRON)
    iron_v.face([_r(a0, 0.04, _pz + 1.0), _r(a1, 0.04, _pz + 1.0), (_fu, _fv, _pz + 1.25)], IRON)

for _d in PORCH_DOORS:
    door_v(fac_v, *_d)

# limestone vestibule: plinth, cornice and coping on the exposed faces (the Welcome Center dome hides its +u face)
VU0, VU1, VV0, VV1, VTOP = -585.7, -578.5, -370.5, -354.5, 17.9
g_ves = min(grade(VU1, VV0), grade(VU1, VV1), grade(VU0 + 1, VV0 - 1))
box(fac_v, VU0 + 0.1, VU1 + 0.12, VV0 - 0.12, VV1 + 0.12, 11.0, g_ves + 0.5, LIME, "nse")       # plinth
box(fac_v, VU0 + 0.1, VU1 + 0.3, VV0 - 0.3, VV1 + 0.3, VTOP - 0.75, VTOP - 0.35, LIME, "nseb")           # cornice
box(fac_v, VU0 + 0.1, VU1 + 0.05, VV0 - 0.05, VV1 + 0.05, VTOP - 0.35, VTOP + 0.25, LIME, "nset")        # parapet
box(fac_v, VU0 + 0.1, VU1 + 0.12, VV0 - 0.12, VV1 + 0.12, VTOP + 0.25, VTOP + 0.35, LIME, "nset")        # coping

iron_v.obj("I_Victorian", "IRON_DETAIL", {"cm_collide": 0})
fac_v.obj("F_Victorian", "FACADE_VICTORIAN")
# vestibule roof: low white rooftop units (satellite: dark roof with white units)
roof_v = MB()
box(roof_v, -584.6, -582.8, -368.6, -366.8, VTOP, VTOP + 0.7, MEMB, "ewnst")
box(roof_v, -584.4, -582.4, -360.2, -358.0, VTOP, VTOP + 0.6, MEMB, "ewnst")
box(roof_v, -581.6, -580.4, -364.0, -362.4, VTOP, VTOP + 0.5, MEMB, "ewnst")
roof_v.obj("R_Vestibule", "ROOFS")

# ================================================================== WELCOME CENTER (2005)
# Entrance fix (2026-12, 2024 lidar + Street View Jun 2013 + Google 3D): the glass dome stands on the lawn / terrace
# (12.6-12.7) on a short vertical glazed drum (eave ring 15.3). The lobby is under the terrace at the level of the
# sunken round entry court NE of the dome (floor 8.45). Its curved entrance facade closes the SW half of the court
# (bearings 133-323 deg about the court centre, face r 9.55): cream walls, six segmental-arched openings with dark-
# framed glazing (three lights and a transom at the springing, a raised stone archivolt), and on the dome axis
# (bearing 228) a glazed entrance between two projecting piers - two single glass doors, a fixed centre light,
# sidelights and a transom - under a glass canopy on radiating dark fins (lidar: canopy top 11.4-11.7, 2.4 m deep).
# A cornice, the parapet (massing M_WelcomeParapet, top 12.97) and a dark picket railing finish the top. The twin
# curved stairs from the court up to the terrace are landscape (data/landscape/phipps.json). The terrace-level door,
# canopy and arches of the first fix (on a 15.3 "deck" that was really the dome's eave ring) are gone.
iron_w = MB()      # dome bars (IRON_DETAIL, cm_collide 0)
fac_w = MB()       # court facade wall skin: piers, spandrels, reveals, entrance piers (collides)
ent_w = MB()       # glazing, mullions, archivolts, cornice, doors, canopy, railing, drum plinth (cm_collide 0)
loft_iron(iron_w, "M_WelcomeDome", 1.4, 0, w=0.08, rib_w=0.14, rib_d=0.12, knee=0)

court_uv = MS["court_uv"]
CF = MS["CRT_FLOOR"]           # court floor 8.45
WB0, WB1 = MS["CRT_B0"], MS["CRT_B1"]
AX = 228.0                     # dome axis bearing from the court centre
RF, RG, RM = 9.55, 9.80, 9.85  # wall face, glazing / door plane, massing face (lobby block)
ZB, ZC = CF - 0.5, 12.40       # wall skin bottom (below the floor), cornice bottom


def CP(b, r, z):
    u, v = court_uv(b, r)
    return (u, v, z)


def _w2p(dx, dy):
    return (dx * CT + dy * ST, -dx * ST + dy * CT, 0.0)


def IN(b):
    """toward the court centre (the facade's outward normal) at bearing b, frame P"""
    a = math.radians(b)
    return _w2p(-math.sin(a), -math.cos(a))


def TG(b):
    """along increasing bearing at b, frame P"""
    a = math.radians(b)
    return _w2p(math.cos(a), -math.sin(a))


def BR(s):
    """bearing of arc length s (measured on the wall face RF, positive = increasing bearing) from the axis"""
    return AX + math.degrees(s / RF)


def SP(s, r, z):
    return CP(BR(s), r, z)


UP, DOWN = (0.0, 0.0, 1.0), (0.0, 0.0, -1.0)


def face_to(mb, pts, m, want):
    """add a planar face, wound so its normal points along `want`"""
    n = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))
    if n[0] * want[0] + n[1] * want[1] + n[2] * want[2] < 0:
        pts = pts[::-1]
    mb.face(pts, m)


def strips(s0, s1, step):
    n = max(1, math.ceil((s1 - s0) / step - 1e-9))
    return [(s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n) for k in range(n)]


def rbox(mb, s0, s1, r0, r1, z0, z1, m, faces="fbltrd", step=1.0):
    """curved box between arc lengths s0..s1, radii r0 (court side) .. r1, heights z0..z1;
    faces: f front (r0) b back (r1) l (s0 end) r (s1 end) t top d bottom"""
    for a, b in strips(s0, s1, step):
        bm_ = BR((a + b) / 2)
        if "f" in faces:
            face_to(mb, [SP(a, r0, z0), SP(b, r0, z0), SP(b, r0, z1), SP(a, r0, z1)], m, IN(bm_))
        if "b" in faces:
            face_to(mb, [SP(a, r1, z0), SP(b, r1, z0), SP(b, r1, z1), SP(a, r1, z1)], m, tuple(-c for c in IN(bm_)))
        if "t" in faces:
            face_to(mb, [SP(a, r0, z1), SP(b, r0, z1), SP(b, r1, z1), SP(a, r1, z1)], m, UP)
        if "d" in faces:
            face_to(mb, [SP(a, r0, z0), SP(b, r0, z0), SP(b, r1, z0), SP(a, r1, z0)], m, DOWN)
    if "l" in faces:
        face_to(mb, [SP(s0, r0, z0), SP(s0, r1, z0), SP(s0, r1, z1), SP(s0, r0, z1)], m,
                tuple(-c for c in TG(BR(s0))))
    if "r" in faces:
        face_to(mb, [SP(s1, r0, z0), SP(s1, r1, z0), SP(s1, r1, z1), SP(s1, r0, z1)], m, TG(BR(s1)))


S0 = math.radians(WB0 - AX) * RF      # -15.83
S1 = math.radians(WB1 - AX) * RF      # +15.83
# bays (arc lengths on RF): entrance opening |s| < 1.8 between piers 0.9 wide, then three arches each side
# (2.7 m openings, 1.0 m piers), plain wall from |s| 12.8 to the stair heads
ENT_HW, ENT_PIER, ENT_TOP = 1.8, 0.9, CF + 2.95
AR_HW, AR_SILL, AR_SPRING, AR_RISE = 1.35, CF + 0.30, CF + 2.60, 0.60
AR_C = [sg * (ENT_HW + ENT_PIER + AR_HW + k * (2 * AR_HW + 1.0)) for sg in (-1, 1) for k in range(3)]
edge = ENT_HW + ENT_PIER
solid = []
cuts = sorted([(c - AR_HW, c + AR_HW) for c in AR_C] + [(-edge, edge)])
prev = S0
for a, b in cuts:
    if a > prev + 1e-6:
        solid.append((prev, a))
    prev = b
solid.append((prev, S1))
# plain wall and piers between the arches, full height
for a, b in solid:
    rbox(fac_w, a, b, RF, RM, ZB, ZC, LIME, faces="f", step=1.0)
rbox(fac_w, S0, S1, RF, RM, ZB, ZC, LIME, faces="lr", step=99)

# arches: segmental head (span 2.7, rise 0.6), dark-framed glazing in three lights with a transom at the springing
RHO = (AR_HW ** 2 + AR_RISE ** 2) / (2 * AR_RISE)
ZCC = AR_SPRING + AR_RISE - RHO
PHI = math.asin(AR_HW / RHO)
NA = 8
BW, BD = 0.22, 0.05            # archivolt band width, projection
for c in AR_C:
    th = [-PHI + 2 * PHI * i / NA for i in range(NA + 1)]
    arc = [(c + RHO * math.sin(t), ZCC + RHO * math.cos(t)) for t in th]
    # spandrel wall above the head, wall under the sill
    for (s_a, z_a), (s_b, z_b) in zip(arc, arc[1:]):
        face_to(fac_w, [SP(s_a, RF, z_a), SP(s_b, RF, z_b), SP(s_b, RF, ZC), SP(s_a, RF, ZC)], LIME, IN(BR((s_a + s_b) / 2)))
    rbox(fac_w, c - AR_HW, c + AR_HW, RF, RM, ZB, AR_SILL, LIME, faces="f", step=1.0)
    # reveals: jambs, sill, soffit
    for sg in (-1, 1):
        s_ = c + sg * AR_HW
        want = TG(BR(s_)) if sg < 0 else tuple(-x for x in TG(BR(s_)))
        face_to(fac_w, [SP(s_, RF, AR_SILL), SP(s_, RG, AR_SILL), SP(s_, RG, AR_SPRING), SP(s_, RF, AR_SPRING)], LIME, want)
    rbox(fac_w, c - AR_HW, c + AR_HW, RF, RG, AR_SILL - 0.1, AR_SILL, LIME, faces="t", step=1.0)
    for (s_a, z_a), (s_b, z_b), t_a, t_b in zip(arc, arc[1:], th, th[1:]):
        tm = (t_a + t_b) / 2
        tg = TG(BR((s_a + s_b) / 2))
        want = (-tg[0] * math.sin(tm), -tg[1] * math.sin(tm), -math.cos(tm))
        face_to(fac_w, [SP(s_a, RF, z_a), SP(s_b, RF, z_b), SP(s_b, RG, z_b), SP(s_a, RG, z_a)], LIME, want)
    # glazing in vertical strips (planar on the curve)
    for (s_a, z_a), (s_b, z_b) in zip(arc, arc[1:]):
        face_to(ent_w, [SP(s_a, RG, AR_SILL), SP(s_b, RG, AR_SILL), SP(s_b, RG, z_b), SP(s_a, RG, z_a)], VGL,
                IN(BR((s_a + s_b) / 2)))
    # dark frame: jambs, bottom rail, transom, two mullions (6 cm proud of the glass)

    def head_z(s_):
        return ZCC + math.sqrt(max(RHO ** 2 - (s_ - c) ** 2, 0.0))
    for s_ in (c - AR_HW + 0.04, c - AR_HW / 3, c + AR_HW / 3, c + AR_HW - 0.04):
        rbox(ent_w, s_ - 0.04, s_ + 0.04, RG - 0.06, RG, AR_SILL, head_z(s_) - 0.02, DARK, faces="flr", step=9)
    rbox(ent_w, c - AR_HW, c + AR_HW, RG - 0.06, RG, AR_SILL, AR_SILL + 0.10, DARK, faces="ft", step=1.0)
    rbox(ent_w, c - AR_HW, c + AR_HW, RG - 0.06, RG, AR_SPRING - 0.04, AR_SPRING + 0.04, DARK, faces="ftd", step=1.0)
    # raised stone archivolt round the head
    inner = arc
    outer = [(c + (RHO + BW) * math.sin(t), ZCC + (RHO + BW) * math.cos(t)) for t in th]
    for i in range(NA):
        (si0, zi0), (si1, zi1) = inner[i], inner[i + 1]
        (so0, zo0), (so1, zo1) = outer[i], outer[i + 1]
        bm_ = BR((si0 + si1) / 2)
        face_to(ent_w, [SP(si0, RF - BD, zi0), SP(si1, RF - BD, zi1), SP(so1, RF - BD, zo1), SP(so0, RF - BD, zo0)], LIME, IN(bm_))
        tm = (th[i] + th[i + 1]) / 2
        tg = TG(bm_)
        out = (tg[0] * math.sin(tm), tg[1] * math.sin(tm), math.cos(tm))
        face_to(ent_w, [SP(so0, RF, zo0), SP(so1, RF, zo1), SP(so1, RF - BD, zo1), SP(so0, RF - BD, zo0)], LIME, out)
    # impost blocks at the springing
    for sg in (-1, 1):
        s_ = c + sg * (AR_HW + 0.12)
        rbox(ent_w, s_ - 0.17, s_ + 0.17, RF - BD, RF, AR_SPRING - 0.16, AR_SPRING, LIME, faces="ftdlr", step=9)

# entrance: projecting piers, lintel wall, reveals, glazed doors, canopy on radiating fins
for sg in (-1, 1):
    a, b = sorted((sg * ENT_HW, sg * edge))
    rbox(fac_w, a, b, RF - 0.15, RF, ZB, ZC, LIME, faces="flr", step=9)
rbox(fac_w, -ENT_HW, ENT_HW, RF, RM, ENT_TOP, ZC, LIME, faces="f", step=1.0)
for sg in (-1, 1):
    s_ = sg * ENT_HW
    want = TG(BR(s_)) if sg < 0 else tuple(-x for x in TG(BR(s_)))
    face_to(fac_w, [SP(s_, RF, CF), SP(s_, RG + 0.03, CF), SP(s_, RG + 0.03, ENT_TOP), SP(s_, RF, ENT_TOP)], LIME, want)
rbox(fac_w, -ENT_HW, ENT_HW, RF, RG + 0.03, CF, ENT_TOP, LIME, faces="d", step=1.0)
RD = RG + 0.03                 # dark door frame / backing plane, 2 cm in front of the massing face
rbox(ent_w, -ENT_HW, ENT_HW, RD, RD + 0.01, CF, ENT_TOP, DARK, faces="f", step=1.0)
for a, b in ((-1.74, -1.50), (-1.42, -0.58), (-0.50, 0.50), (0.58, 1.42), (1.50, 1.74)):
    rbox(ent_w, a, b, RD - 0.03, RD, CF + 0.06, CF + 2.30, VGL, faces="f", step=9)
for a, b in ((-1.74, -0.58), (-0.50, 0.50), (0.58, 1.74)):
    rbox(ent_w, a, b, RD - 0.03, RD, CF + 2.40, ENT_TOP - 0.06, VGL, faces="f", step=9)
for s_ in (-0.66, 0.66):          # vertical pull handles on the two doors
    rbox(ent_w, s_ - 0.02, s_ + 0.02, RD - 0.10, RD - 0.03, CF + 0.85, CF + 1.95, DARK, faces="flr", step=9)
CAN_R0, CAN_R1, CAN_Z = 7.0, RF - 0.15, 11.58
CAN_HB = 13.8                       # canopy half-width in degrees about the axis (2.3 m at the wall)
for k in range(6):
    b0, b1 = AX - CAN_HB + 2 * CAN_HB * k / 6, AX - CAN_HB + 2 * CAN_HB * (k + 1) / 6
    face_to(ent_w, [CP(b0, CAN_R0, CAN_Z), CP(b1, CAN_R0, CAN_Z), CP(b1, CAN_R1, CAN_Z), CP(b0, CAN_R1, CAN_Z)], VGL, UP)
    face_to(ent_w, [CP(b0, CAN_R0, CAN_Z - 0.03), CP(b1, CAN_R0, CAN_Z - 0.03), CP(b1, CAN_R1, CAN_Z - 0.03),
                    CP(b0, CAN_R1, CAN_Z - 0.03)], VGL, DOWN)
    # front edge beam
    face_to(ent_w, [CP(b0, CAN_R0, CAN_Z - 0.22), CP(b1, CAN_R0, CAN_Z - 0.22), CP(b1, CAN_R0, CAN_Z + 0.02),
                    CP(b0, CAN_R0, CAN_Z + 0.02)], DARK, IN((b0 + b1) / 2))
    face_to(ent_w, [CP(b0, CAN_R0, CAN_Z - 0.22), CP(b1, CAN_R0, CAN_Z - 0.22), CP(b1, CAN_R0 + 0.1, CAN_Z - 0.22),
                    CP(b0, CAN_R0 + 0.1, CAN_Z - 0.22)], DARK, DOWN)
for k in range(7):                  # radiating fins (they point at the court centre)
    b_ = AX - CAN_HB + 2 * CAN_HB * k / 6
    for sg in (-1, 1):
        dw = math.degrees(0.035 / ((CAN_R0 + CAN_R1) / 2))
        bb = b_ + sg * dw
        face_to(ent_w, [CP(bb, CAN_R0, CAN_Z - 0.30), CP(bb, CAN_R1, CAN_Z - 0.30), CP(bb, CAN_R1, CAN_Z - 0.03),
                        CP(bb, CAN_R0, CAN_Z - 0.03)], DARK, TG(b_) if sg > 0 else tuple(-x for x in TG(b_)))
    dw = math.degrees(0.035 / ((CAN_R0 + CAN_R1) / 2))
    face_to(ent_w, [CP(b_ - dw, CAN_R0, CAN_Z - 0.30), CP(b_ + dw, CAN_R0, CAN_Z - 0.30), CP(b_ + dw, CAN_R1, CAN_Z - 0.30),
                    CP(b_ - dw, CAN_R1, CAN_Z - 0.30)], DARK, DOWN)

# cornice under the parapet, dark picket railing on the parapet
rbox(ent_w, S0, S1, RF - 0.22, RF, ZC, ZC + 0.22, LIME, faces="ftdlr", step=1.4)
RR = 9.78
RT = MS["CRT_TOP"] + 0.25          # parapet top 12.97
rbox(ent_w, S0, S1, RR - 0.03, RR + 0.03, RT + 0.95, RT + 1.0, DARK, faces="fbt", step=1.4)
rbox(ent_w, S0, S1, RR - 0.02, RR + 0.02, RT + 0.08, RT + 0.12, DARK, faces="fbt", step=1.4)
npk = round((S1 - S0) / 0.4)
for k in range(npk + 1):
    s_ = S0 + (S1 - S0) * k / npk
    w_ = 0.025 if k % 4 else 0.045      # a heavier post every 1.6 m
    rbox(ent_w, s_ - w_, s_ + w_, RR - w_, RR + w_, RT, RT + 0.95, DARK, faces="fb", step=9)

# low stone plinth round the foot of the dome drum (terrace grade 12.6-12.7)
_wc = REC["M_WelcomeDome"][1][0][1]
_cu = sum(p[0] for p in _wc) / len(_wc)
_cv = sum(p[1] for p in _wc) / len(_wc)
_pl = [(_cu + (p[0] - _cu) * 1.025, _cv + (p[1] - _cv) * 1.025) for p in _wc]
for i in range(len(_wc)):
    j = (i + 1) % len(_wc)
    out = norm((_pl[j][1] - _pl[i][1], -(_pl[j][0] - _pl[i][0]), 0.0))
    face_to(ent_w, [(*_pl[i], 12.3), (*_pl[j], 12.3), (*_pl[j], 12.95), (*_pl[i], 12.95)], LIME, out)
    face_to(ent_w, [(*_wc[i], 12.95), (*_wc[j], 12.95), (*_pl[j], 12.95), (*_pl[i], 12.95)], LIME, UP)

iron_w.obj("I_WelcomeDome", "IRON_DETAIL", {"cm_collide": 0})
fac_w.obj("F_WelcomeCenter", "FACADE_WELCOME")
ent_w.obj("F_WelcomeEntrance", "FACADE_WELCOME", {"cm_collide": 0})

# ================================================================== TROPICAL FOREST CONSERVATORY + exhibit hall
iron_t = MB()
roof_t = MB()


def wall_grid(mb, owner, a, b, zb_a, zb_b, zt_a, zt_b, sp, band, m=IRON, w=0.08, d=0.08, transom_w=0.10):
    """mullions every sp and horizontal bands every `band` m on a vertical wall from plan point a to b (frame P),
    bottom zb_*, top zt_* (linear along the wall)"""
    T = (b[0] - a[0], b[1] - a[1])
    L = math.hypot(*T)
    if L < 1e-3:
        return
    out = (T[1] / L, -T[0] / L, 0.0)
    nb = max(1, round(L / sp))
    for j in range(nb + 1):
        f = j / nb
        u, v = a[0] + T[0] * f, a[1] + T[1] * f
        z0, z1 = zb_a + (zb_b - zb_a) * f, zt_a + (zt_b - zt_a) * f
        if z1 - z0 < 0.3:
            continue
        bar(mb, owner, [(u, v, z0), (u, v, z1)], [out, out], w, m, off=0.02, depth=d)
    zlo, zhi = min(zb_a, zb_b), max(zt_a, zt_b)
    z = zlo + band
    while z < zhi - 0.3:
        za = max(z, zb_a)
        # clip the band to the wall's top line
        fa = 0.0 if z <= zt_a else None
        fb = 1.0 if z <= zt_b else None
        if fa is None and fb is None:
            z += band
            continue
        if fa is None:
            fa = (z - zt_a) / (zt_b - zt_a)
        if fb is None:
            fb = (z - zt_a) / (zt_b - zt_a)
        pa = (a[0] + T[0] * fa, a[1] + T[1] * fa, z)
        pb = (a[0] + T[0] * fb, a[1] + T[1] * fb, z)
        if z > max(zb_a, zb_b) + 0.2:
            bar(mb, owner, [pa, pb], [out, out], transom_w, m, off=0.02, depth=0.05)
        z += band


# TFC: the curved west wall is a tall glass wall with horizontal bands (imagery) and aluminium mullions; the
# other walls likewise; roof = a planar glass roof on a grid of aluminium rafters (along the fall) and purlins
_, tfc_pts, tfc_zf, tfc_base = REC["M_TropicalForest"]
for i in range(len(tfc_pts)):
    a, b = tfc_pts[i], tfc_pts[(i + 1) % len(tfc_pts)]
    ga, gb = grade(*a), grade(*b)
    wall_grid(iron_t, "M_TropicalForest", a, b, ga, gb, tfc_zf(*a), tfc_zf(*b), 1.8, 2.2)
# roof grid: rafters along u (the fall) every 2.0 m in v, purlins (constant u) every 3.0 m


def clip_line(poly, p0, p1):
    """segments of the line p0->p1 (plan) inside polygon poly"""
    ts = []
    n = len(poly)
    d = (p1[0] - p0[0], p1[1] - p0[1])
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        e = (b[0] - a[0], b[1] - a[1])
        den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-12:
            continue
        t = ((a[0] - p0[0]) * e[1] - (a[1] - p0[1]) * e[0]) / den
        s = ((a[0] - p0[0]) * d[1] - (a[1] - p0[1]) * d[0]) / den
        if 0 <= s <= 1:
            ts.append(t)
    ts.sort()
    segs = []
    for k in range(0, len(ts) - 1, 2):
        segs.append(((p0[0] + d[0] * ts[k], p0[1] + d[1] * ts[k]), (p0[0] + d[0] * ts[k + 1], p0[1] + d[1] * ts[k + 1])))
    return segs


def roof_grid(mb, owner, poly, zf, sp_v, sp_u, m=IRON, w=0.10, d=0.08, step=2.0):
    us, vs = [p[0] for p in poly], [p[1] for p in poly]
    # the roof plane's normal
    zc = zf(0, 0)
    n_ = norm((-(zf(1, 0) - zc), -(zf(0, 1) - zc), 1.0))
    lines = []
    v = min(vs) + sp_v
    while v < max(vs) - 0.2:
        lines.append(((min(us) - 1, v), (max(us) + 1, v)))
        v += sp_v
    u = min(us) + sp_u
    while u < max(us) - 0.2:
        lines.append(((u, min(vs) - 1), (u, max(vs) + 1)))
        u += sp_u
    for p0, p1 in lines:
        for a, b in clip_line(poly, p0, p1):
            L = math.dist(a, b)
            k = max(1, math.ceil(L / step))
            pts = [(a[0] + (b[0] - a[0]) * t / k, a[1] + (b[1] - a[1]) * t / k) for t in range(k + 1)]
            bar(mb, owner, [(p[0], p[1], zf(*p)) for p in pts], [n_] * len(pts), w, m, off=-0.03, depth=d)


roof_grid(iron_t, "M_TropicalForest", tfc_pts, tfc_zf, 2.0, 3.0)
# roof edge: a white fascia along the top of every wall
fas = [(p[0], p[1], tfc_zf(*p) - 0.26) for p in tfc_pts]
fn = []
for i in range(len(tfc_pts)):
    a, b, c = tfc_pts[i - 1], tfc_pts[i], tfc_pts[(i + 1) % len(tfc_pts)]
    t1, t2 = norm((b[0] - a[0], b[1] - a[1], 0)), norm((c[0] - b[0], c[1] - b[1], 0))
    fn.append(norm(add((t1[1], -t1[0], 0.0), (t2[1], -t2[0], 0.0))))
bar(iron_t, "M_TropicalForest", fas, fn, 0.45, IRON, off=0.02, depth=0.12, closed=True)

# exhibit hall: glass curtain wall (mullions 1.5 m, a transom band at door-head height), white roof-edge fascia,
# rows of PV panels on the flat roof
_, eh_pts, eh_zf, eh_base = REC["M_ExhibitHall"]
for i in range(len(eh_pts)):
    a, b = eh_pts[i], eh_pts[(i + 1) % len(eh_pts)]
    ga, gb = grade(*a), grade(*b)
    if min(14.75 - ga, 14.75 - gb) < 0.5:
        continue
    wall_grid(iron_t, "M_ExhibitHall", a, b, ga, gb, 14.75, 14.75, 1.5, 2.6)
efn = []
for i in range(len(eh_pts)):
    a, b, c = eh_pts[i - 1], eh_pts[i], eh_pts[(i + 1) % len(eh_pts)]
    t1, t2 = norm((b[0] - a[0], b[1] - a[1], 0)), norm((c[0] - b[0], c[1] - b[1], 0))
    efn.append(norm(add((t1[1], -t1[0], 0.0), (t2[1], -t2[0], 0.0))))
bar(roof_t, "M_ExhibitHall", [(p[0], p[1], 14.75 - 0.3) for p in eh_pts], efn, 0.6, IRON, off=0.02, depth=0.15,
    closed=True)
# PV rows (tilted panels 1.0 m deep facing SW-ish, rows along v every 1.8 m), inside the roof outline less 0.8 m
up = (0.0, 0.0, 1.0)
for k in range(9):
    u = -657.4 + 0.9 + k * 1.75
    if u + 1.1 > -643.1 - 0.8:
        continue
    for a, b in clip_line(eh_pts, (u, -420), (u, -380)):
        v0, v1 = sorted((a[1], b[1]))
        v0, v1 = v0 + 0.8, v1 - 0.8
        if v1 - v0 < 1.0:
            continue
        # one inclined slab: low edge at u, high edge at u + 1.1 (z 14.70 -> 14.92), tilted to the SW
        # (low tilt: the panel tops average the DSM's 14.80 over the roof, so the lidar residual holds)
        roof_t.face([(u, v0, 14.70), (u + 1.1, v0, 14.92), (u + 1.1, v1, 14.92), (u, v1, 14.70)], PV)
        roof_t.face([(u + 1.1, v0, 14.92), (u + 1.1, v0, 14.70), (u + 1.1, v1, 14.70), (u + 1.1, v1, 14.92)], IRON)

# link strip TFC -> rear range: glass with bars
zk = loft_iron(iron_t, "M_LinkTFC", 1.5, 0, knee=0)
iron_t.obj("I_TropicalForest", "IRON_DETAIL", {"cm_collide": 0})
roof_t.obj("R_ExhibitHall", "ROOFS")

# ================================================================== PRODUCTION GREENHOUSES (Venlo)
iron_p = MB()
PROD = [n for n in REC if n.startswith("M_Production") and REC[n][0] == "prism"]


def sec_z(sec, v):
    for (va, za), (vb, zb) in zip(sec, sec[1:]):
        if va <= v <= vb:
            return za if vb - va < 1e-6 else za + (zb - za) * (v - va) / (vb - va)
    return sec[-1][1]


for nm in PROD:
    _, u0, u1, sec, base = REC[nm]
    ua, ub = min(u0, u1), max(u0, u1)
    # roof normals per section vertex (in the u-normal plane)
    nrm = []
    for k in range(len(sec)):
        a, b = sec[max(k - 1, 0)], sec[min(k + 1, len(sec) - 1)]
        dv, dz = b[0] - a[0], b[1] - a[1]
        nrm.append(norm((0.0, -dz, dv)) if dv > 0 else (0.0, 0.0, 1.0))
    # glazing bars down the slopes (constant u) every ~1.25 m
    nb = max(1, round((ub - ua) / 1.25))
    for j in range(1, nb):
        u = ua + (ub - ua) * j / nb
        bar(iron_p, nm, [(u, v, z) for v, z in sec], nrm, 0.05, IRON, off=0.03)
    # ridges and gutters along u (gutters: the white trough), with a gutter on each eave
    for k, (v, z) in enumerate(sec):
        is_g = k in (0, len(sec) - 1) or z < sec[min(k + 1, len(sec) - 1)][1] and z < sec[max(k - 1, 0)][1]
        n_ = nrm[k]
        bar(iron_p, nm, [(ua, v, z), (ub, v, z)], [n_, n_], 0.22 if is_g else 0.08, IRON, off=-0.03 if is_g else 0.01,
            depth=0.12 if is_g else 0.0)
    # end walls (u = ua faces -u, u = ub faces +u): mullions at every section vertex and every 1.53 m
    for uf, sgn in ((ua, -1), (ub, +1)):
        vs = [sec[0][0]]
        for (va, _za), (vb, _zb) in zip(sec, sec[1:]):
            m_ = max(1, round((vb - va) / 0.8))
            vs += [va + (vb - va) * t / m_ for t in range(1, m_ + 1)]
        out = (float(sgn), 0.0, 0.0)
        for v in vs:
            g = grade(uf, v)
            z1 = sec_z(sec, v)
            if z1 - g > 0.5:
                bar(iron_p, nm, [(uf, v, g + 0.6), (uf, v, z1)], [out, out], 0.06, IRON, off=0.03)
        # sill rail and a mid rail
        for zr in (0.6, 2.4):
            pts = [(uf, v, grade(uf, v) + zr) for v in (sec[0][0], sec[-1][0])]
            bar(iron_p, nm, pts, [out, out], 0.10, IRON, off=0.03, depth=0.05)
    # side walls (v = v0 faces -v, v = v1 faces +v): mullions every 1.53 m
    for vf, sgn in ((sec[0][0], -1), (sec[-1][0], +1)):
        out = (0.0, float(sgn), 0.0)
        z1 = sec[0][1] if sgn < 0 else sec[-1][1]
        nm_ = max(1, round((ub - ua) / 1.53))
        for j in range(nm_ + 1):
            u = ua + (ub - ua) * j / nm_
            g = grade(u, vf)
            if z1 - g > 0.5:
                bar(iron_p, nm, [(u, vf, g + 0.6), (u, vf, z1)], [out, out], 0.06, IRON, off=0.03)
        for zr in (0.6, 2.4):
            bar(iron_p, nm, [(ua, vf, grade(ua, vf) + zr), (ub, vf, grade(ub, vf) + zr)], [out, out], 0.10, IRON,
                off=0.03, depth=0.05)
# header house and service strip / north corner: walls barred, flat glass roof of the header on a grid
loft_iron(iron_p, "M_ProductionHeader", 1.53, 6.12, knee=0.6)
cap_grid(iron_p, "M_ProductionHeader", 1.53, 4.35, 21.45)
# the service strip is an opaque white building (MAT_RoofMembrane walls in the massing, no bars) with PV on its
# flat roof (NE oblique): three low-tilt rows along its length
roof_p = MB()
for u_lo in (-640.0, -637.6, -635.2):
    v0_, v1_ = -348.0, -287.1
    face_to(roof_p, [(u_lo, v0_, 18.44), (u_lo, v1_, 18.44), (u_lo + 1.9, v1_, 18.62), (u_lo + 1.9, v0_, 18.62)], PV,
            (0, 0, 1))
    face_to(roof_p, [(u_lo + 1.9, v0_, 18.62), (u_lo + 1.9, v1_, 18.62), (u_lo + 1.9, v1_, 18.40),
                     (u_lo + 1.9, v0_, 18.40)], IRON, (1, 0, 0))
roof_p.obj("R_ProductionService", "ROOFS", {"cm_collide": 0})
loft_iron(iron_p, "M_ProductionNorthCorner", 1.53, 0, knee=0.6)
iron_p.obj("I_Production", "IRON_DETAIL", {"cm_collide": 0})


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
if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()

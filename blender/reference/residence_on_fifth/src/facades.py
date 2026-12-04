# Residence on Fifth (4700 Fifth Ave, OSM way/739910512): facades and roofs.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/residence_on_fifth.blend \
#       --python blender/reference/residence_on_fifth/src/facades.py
# 1. re-execs massing.py (rebuilds RESIDENCE_ON_FIFTH_MASSING, no verify / save), then splits M_Main into the brick
#    upper block (Z_B .. roof, the lidar outline) and a base block that is recessed under the overhang on Fifth Ave and
#    on the N part of the S Neville (W) face, and drops the box canopy (rebuilt here as a barrel vault);
# 2. rebuilds every other child collection of RESIDENCE_ON_FIFTH; 3. box UVs; 4. lidar check, save.
#
# Method: every elevation gets a skin OFF proud of its massing face (mitred at the corners) with recessed openings, so
# the massing stays the shadow / collider source and the roof fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026, Fifth Ave: pano S8fJRa07QilJ5HxAjS-p8g (40.447091, -79.9468518; G u -91.9, v 242.1) headings
#     175 / 125: the Fifth Ave face, column rhythm, the base (storefront, cream band, mezzanine ribbon), the canopy with
#     "4700" on its fascia. Heights from the pano (vertical fov 90 deg -> f 347.5 px, pitch 15): camera 11.9 m from
#     the wall, z 7.06; brick bottom 10.45, belt courses 13.6 / 16.6 / 19.7, window 11.63-13.03.
#   Street View Nov 2020, the S service lane: pano iLHSWl-Aph8-Dojy8xnEew (40.4466779, -79.9467054; u -83.9, v 195.3)
#     headings 354 (pitch 15 and 40): the S face, 4 brick storeys, round columns ending under the top storey, brick
#     plinth, ribbon windows, white panel band, cream ledge, the undercroft opening; pano a73U4sR1ZlywGscjEQfP6A
#     (40.4467287, -79.9464672; u -63.3, v 198.9) headings 264 / 330: the SE corner, the E face (concrete slab bands).
#   Street View Mar 2025, S Neville St: pano 09x59eHCOJqBA8dUlySNVw (40.4468173, -79.9471366) heading 72: the W face
#     (concrete grid of 2 square columns + slab bands, recessed base under the cantilever, glazed box at the S end).
#   Google Maps 3D top-down (Dec 2026): penthouse, 8-fan air handler, ~16 roof vents.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = 5.5 deg.
# Face frame: s along p0->p1 (rings are CCW), w outward (right of travel), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "residence_on_fifth", "RESIDENCE_ON_FIFTH"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, _c, _s = MS["G"], MS["_c"], MS["_s"]
N_V, S_V, E_U, w_u = MS["N_V"], MS["S_V"], MS["E_U"], MS["w_u"]
Z_ROOF, Z_PARAPET, PARAPET_W = MS["Z_ROOF"], MS["Z_PARAPET"], MS["PARAPET_W"]
MAIN_RING, PH_RING, PH_TOP = MS["MAIN_RING"], MS["PH_RING"], MS["PH_TOP"]
CANOPY = MS["CANOPY"]
z_ground = MS["z_ground"]

# ------------------------------------------------------------------ measured / read numbers
OFF, G_W = 0.12, 0.02           # brick skin plane / glass plane, w outward of the massing face
Z_B = 10.45                     # underside of the brick block (the brick starts here on every face)
FL = [10.45, 13.52, 16.59, 19.66]   # brick storey floor lines (belt courses at 13.6 / 16.6 / 19.7 in Street View)
SILL, WIN_H, WIN_W, PAIR_GAP = 1.18, 1.40, 1.25, 0.45
STR_D = 1.05                    # upper storeys: window centres +-1.05 m either side of a column line
Z_COP0, Z_COP1 = 23.70, 23.82   # light coping over the 0.4 m parapet (lidar parapet p50 23.80)
COL_TOP = FL[3] + 0.15          # the columns stop under the top storey (every face)
RN, RW, S_WREC = 1.5, 2.0, 20.5  # base recess under the overhang: Fifth Ave face, W face (N part, s < S_WREC from NW)
Z_PLINTH, Z_RIB1, Z_LEDGE = 5.60, 7.05, 10.00   # S / E / W-glazed-box base: brick plinth, ribbon head, ledge

# columns (centres in u): N and S from the two panos (N: -102.7 -96.4 -90.1 -83.5 -76.1 -67.8, S: -101.6 -95.4 -89.3
# -83.2 -76.1 -70.3, averaged), plus the NW corner column seen from S Neville St. The E-most one stands at the E corner
# (SE corner pano a73U4sR1ZlywGscjEQfP6A heading 330; the N pano reads -67.8), so it is set 0.7 m in from the corner.
COLS_S = [-102.2, -95.9, -89.7, -83.35, -76.1, -67.6]
COLS_N = [-108.6] + COLS_S
COL_R = 0.30
# W face (from NW, 27.12 m): square columns at s 10.3 / 18.4 (S Neville pano); E face mirrored from the S end.
WCOL_S = [10.3, 18.4]

# ------------------------------------------------------------------ materials (7; one mesh each after pack)
BRICK, CONC, ROOF, METAL = "MAT_BrickRed", "MAT_Concrete", "MAT_RoofMembrane", "MAT_MetalPanel"
GLASS, DARK, WHITE = "MAT_GlassDark", "MAT_MullionDark", "MAT_WhitePanel"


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


# shared names / colours with the other heroes
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)
mat(WHITE, (0.86, 0.85, 0.81), 0.7)

top = bpy.data.collections[TOP]
MCOLL = bpy.data.collections[TOP + "_MASSING"]
for c in list(top.children):
    if c.name != MCOLL.name:
        for o in list(c.objects):
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
        bpy.data.collections.remove(c)


def drop(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ ground
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_uv(u, v):
    return gz(*G(u, v))


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def add(s, P, N, m):
        P = [Vector(p) for p in P]
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-9:
            return
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        if m not in s.mats:
            s.mats.append(m)
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s.mats.index(m))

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
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


COLLS = {}


def coll(name, parent=None):
    full = f"{TOP}_{name}"
    if full not in COLLS:
        c = bpy.data.collections.get(full)
        if c is None:
            c = bpy.data.collections.new(full)
            (parent or top).children.link(c)
        COLLS[full] = c
    return COLLS[full]


def put(mb, name, cname, collide=True, target=None):
    if not mb.f:
        return None
    drop(name)
    ob = bpy.data.objects.new(name, mb.mesh(name))
    (target or coll(cname)).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


def gv(u, v, z):
    return Vector((*G(u, v), z))


def gdir(du, dv):
    return Vector((du * _c - dv * _s, du * _s + dv * _c, 0))


class Face:
    """a vertical face from p0 to p1 (G u, v); s along, w outward (right of travel), z world."""

    def __init__(s, name, p0, p1):
        s.name, s.p0, s.p1 = name, p0, p1
        du, dv = p1[0] - p0[0], p1[1] - p0[1]
        s.L = math.hypot(du, dv)
        s.d = (du / s.L, dv / s.L)
        s.n = (s.d[1], -s.d[0])
        s.T, s.Nw = gdir(*s.d), gdir(*s.n)

    def uv(s, sv, w):
        return (s.p0[0] + s.d[0] * sv + s.n[0] * w, s.p0[1] + s.d[1] * sv + s.n[1] * w)

    def P(s, sv, w, z):
        return gv(*s.uv(sv, w), z)

    def N(s, ns, nw, nz):
        return s.T * ns + s.Nw * nw + Vector((0, 0, nz))

    def proj(s, u, v):
        return (u - s.p0[0]) * s.d[0] + (v - s.p0[1]) * s.d[1]

    def ground(s, s0, s1, w=1.0):
        return [gz_uv(*s.uv(t, w)) for t in frange(s0, s1, 1.0)]


def frange(a, b, step):
    n = max(1, int(math.ceil((b - a) / step)))
    return [a + (b - a) * i / n for i in range(n + 1)]


def q(mb, F, pts, nrm, m):
    mb.add([F.P(*p) for p in pts], F.N(*nrm), m)


def fbox(mb, F, s0, s1, w0, w1, z0, z1, m, sides="FBTDLR"):
    if s1 - s0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
        return
    if "F" in sides: q(mb, F, [(s0, w1, z0), (s1, w1, z0), (s1, w1, z1), (s0, w1, z1)], (0, 1, 0), m)
    if "B" in sides: q(mb, F, [(s0, w0, z0), (s1, w0, z0), (s1, w0, z1), (s0, w0, z1)], (0, -1, 0), m)
    if "T" in sides: q(mb, F, [(s0, w0, z1), (s1, w0, z1), (s1, w1, z1), (s0, w1, z1)], (0, 0, 1), m)
    if "D" in sides: q(mb, F, [(s0, w0, z0), (s1, w0, z0), (s1, w1, z0), (s0, w1, z0)], (0, 0, -1), m)
    if "L" in sides: q(mb, F, [(s0, w0, z0), (s0, w1, z0), (s0, w1, z1), (s0, w0, z1)], (-1, 0, 0), m)
    if "R" in sides: q(mb, F, [(s1, w0, z0), (s1, w1, z0), (s1, w1, z1), (s1, w0, z1)], (1, 0, 0), m)


def wall_holes(mb, F, s0, s1, z0, z1, w, holes, matz, extra_z=()):
    """the plane w over [s0,s1]x[z0,z1] minus holes (s0,s1,z0,z1), facing out; matz(zmid) -> material."""
    xs = sorted({s0, s1, *[min(max(h[0], s0), s1) for h in holes], *[min(max(h[1], s0), s1) for h in holes]})
    zs = sorted({z0, z1, *[z for z in extra_z if z0 < z < z1],
                 *[min(max(h[2], z0), z1) for h in holes], *[min(max(h[3], z0), z1) for h in holes]})
    for zi in range(len(zs) - 1):
        za, zb = zs[zi], zs[zi + 1]
        if zb - za < 1e-4:
            continue
        zm = 0.5 * (za + zb)
        run = None
        for xi in range(len(xs) - 1):
            xa, xb = xs[xi], xs[xi + 1]
            if xb - xa < 1e-4:
                continue
            xm = 0.5 * (xa + xb)
            inside = any(h[0] < xm < h[1] and h[2] < zm < h[3] for h in holes)
            if not inside:
                run = (run[0] if run else xa, xb)
            elif run:
                q(mb, F, [(run[0], w, za), (run[1], w, za), (run[1], w, zb), (run[0], w, zb)], (0, 1, 0), matz(zm))
                run = None
        if run:
            q(mb, F, [(run[0], w, za), (run[1], w, za), (run[1], w, zb), (run[0], w, zb)], (0, 1, 0), matz(zm))


def reveal(mb, F, h, w_out, w_in, m, sill=True):
    a, b, c, e = h
    q(mb, F, [(a, w_in, c), (a, w_out, c), (a, w_out, e), (a, w_in, e)], (1, 0, 0), m)
    q(mb, F, [(b, w_in, c), (b, w_out, c), (b, w_out, e), (b, w_in, e)], (-1, 0, 0), m)
    q(mb, F, [(a, w_in, e), (b, w_in, e), (b, w_out, e), (a, w_out, e)], (0, 0, -1), m)
    if sill:
        q(mb, F, [(a, w_in, c), (b, w_in, c), (b, w_out, c), (a, w_out, c)], (0, 0, 1), m)


def frame_ring(mb, F, h, w, t, m):
    """flat picture frame of width t just in front of the glass"""
    a, b, c, e = h
    for pts in ([(a, w, c), (b, w, c), (b, w, c + t), (a, w, c + t)],
                [(a, w, e - t), (b, w, e - t), (b, w, e), (a, w, e)],
                [(a, w, c + t), (a + t, w, c + t), (a + t, w, e - t), (a, w, e - t)],
                [(b - t, w, c + t), (b, w, c + t), (b, w, e - t), (b - t, w, e - t)]):
        q(mb, F, pts, (0, 1, 0), m)


def glass(mb, F, h, w):
    a, b, c, e = h
    q(mb, F, [(a, w, c), (b, w, c), (b, w, e), (a, w, e)], (0, 1, 0), GLASS)


def mullions(mb, F, h, w, pitch, t=0.07, m=DARK, transoms=()):
    a, b, c, e = h
    n = max(1, int(round((b - a) / pitch)))
    for i in range(1, n):
        sm = a + (b - a) * i / n
        q(mb, F, [(sm - t / 2, w, c), (sm + t / 2, w, c), (sm + t / 2, w, e), (sm - t / 2, w, e)], (0, 1, 0), m)
    for zt in transoms:
        q(mb, F, [(a, w, zt - t / 2), (b, w, zt - t / 2), (b, w, zt + t / 2), (a, w, zt + t / 2)], (0, 1, 0), m)


def cyl(mb, cx, cy, r, z0, z1, m, n=12, top_m=None, bottom=False):
    pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        nm = Vector(((x0 + x1) / 2 - cx, (y0 + y1) / 2 - cy, 0))
        mb.add([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], nm, m)
    mb.add([(x, y, z1) for x, y in pts], (0, 0, 1), top_m or m)
    if bottom:
        mb.add([(x, y, z0) for x, y in pts], (0, 0, -1), m)


def prism(mb, ring, z0, z1, side_m, top_m=None, bot_m=None):
    n = len(ring)
    for i in range(n):
        (ua, va), (ub, vb) = ring[i], ring[(i + 1) % n]
        nrm = gdir(vb - va, -(ub - ua))
        mb.add([gv(ua, va, z0), gv(ub, vb, z0), gv(ub, vb, z1), gv(ua, va, z1)], nrm, side_m)
    if top_m:
        mb.add([gv(u, v, z1) for u, v in ring], (0, 0, 1), top_m)
    if bot_m:
        mb.add([gv(u, v, z0) for u, v in ring], (0, 0, -1), bot_m)


def offset_ring(ring, d):
    """offset a CCW ring outward by d (negative = inward)"""
    n = len(ring)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = (y2 - y1) / L, -(x2 - x1) / L
        lines.append(((x1 + nx * d, y1 + ny * d), (x2 - x1, y2 - y1)))
    out = []
    for i in range(n):
        (p, r), (qq, s_) = lines[i - 1], lines[i]
        den = r[0] * s_[1] - r[1] * s_[0]
        t = ((qq[0] - p[0]) * s_[1] - (qq[1] - p[1]) * s_[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


def line_x(p, d, q0, e):
    """intersection of p + t d with q0 + k e"""
    den = d[0] * e[1] - d[1] * e[0]
    t = ((q0[0] - p[0]) * e[1] - (q0[1] - p[1]) * e[0]) / den
    return (p[0] + t * d[0], p[1] + t * d[1])


# ================================================================== 1. massing: upper block + recessed base
SW, SE, NE, NW = MAIN_RING
F_W_up = Face("W", NW, SW)
Pw = F_W_up.uv(S_WREC, 0.0)                      # where the W recess ends (flush glazed box to the S)
P_in = F_W_up.uv(S_WREC, -RW)
Q = line_x((E_U, N_V - RN), (-1, 0), F_W_up.uv(0, -RW), F_W_up.d)
NE_r = (E_U, N_V - RN)
BASE_RING = [SW, SE, NE_r, Q, P_in, Pw]

for nm in ("M_Main", "M_Canopy", "M_CanopyPost0", "M_CanopyPost1"):
    drop(nm)
mb = MB()
prism(mb, MAIN_RING, Z_B, Z_ROOF, BRICK, ROOF, CONC)        # soffit of the overhang = light concrete
put(mb, "M_MainUpper", None, target=MCOLL)
mb = MB()
prism(mb, BASE_RING, z_ground, Z_B, BRICK)                  # no top (inside), no bottom (buried)
put(mb, "M_MainBase", None, target=MCOLL)

# ================================================================== 2. facades
SKIN = offset_ring(MAIN_RING, OFF)
UPPER = [Face(nm, MAIN_RING[i], MAIN_RING[(i + 1) % 4]) for i, nm in enumerate(("S", "E", "N", "W"))]


def skin_span(F, i, ring_off):
    a, b = ring_off[i], ring_off[(i + 1) % len(ring_off)]
    return F.proj(*a), F.proj(*b)


def win_row(s_list, z0, w=WIN_W):
    return [(sc - w / 2, sc + w / 2, z0, z0 + WIN_H) for sc in s_list]


def bay_windows(bounds):
    """centres of the punched windows between column s-positions: a centred pair in a bay <= 7 m, two singles
    at the quarter points in a wider bay, none in a bay under 3 m (Street View N and S faces)."""
    out = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        wdt = b - a
        if wdt < 3.0:
            continue
        m = 0.5 * (a + b)
        if wdt <= 7.0:
            out += [m - (WIN_W + PAIR_GAP) / 2, m + (WIN_W + PAIR_GAP) / 2]
        else:
            out += [a + wdt / 4, b - wdt / 4]
    return out


def brick_storeys(mb, dt, F, s0, s1, rows):
    """upper brick skin Z_B..Z_COP0 with the punched windows; rows = list per storey of window s-centres (or holes)"""
    holes = []
    for k, row in enumerate(rows):
        for h in row:
            holes.append(h if isinstance(h, tuple) else (h - WIN_W / 2, h + WIN_W / 2, FL[k] + SILL, FL[k] + SILL + WIN_H))
    wall_holes(mb, F, s0, s1, Z_B, Z_COP0, OFF, holes, lambda z: BRICK)
    for h in holes:
        reveal(mb, F, h, OFF, G_W, BRICK, sill=False)
        glass(mb, F, h, G_W)
        frame_ring(dt, F, h, G_W + 0.015, 0.06, DARK)
        a, b, c, e = h
        fbox(dt, F, a - 0.05, b + 0.05, G_W, OFF + 0.05, c - 0.07, c, CONC, "FTDLR")     # light sill
        if b - a > 2.0:                                                                   # triple unit (W face)
            mullions(dt, F, h, G_W + 0.02, (b - a) / 3, 0.06)
    return holes


def belt_courses(mb, F, s0, s1, kind):
    """N / S: projecting brick soldier courses at the floor lines; E / W: exposed light concrete slab edges."""
    if kind == "brick":
        for z in FL:
            fbox(mb, F, s0, s1, 0.0, OFF + 0.04, z, z + 0.24, BRICK, "FTD")
    else:
        fbox(mb, F, s0, s1, 0.0, OFF + 0.05, Z_B - 0.15, Z_B + 0.20, CONC, "FTD")
        for z in FL[1:3]:
            fbox(mb, F, s0, s1, 0.0, OFF + 0.05, z - 0.15, z + 0.15, CONC, "FTD")
        fbox(mb, F, s0, s1, 0.0, OFF + 0.04, FL[3], FL[3] + 0.24, BRICK, "FTD")   # brick course under the top storey


def round_columns(mb, F, s_list):
    for sc in s_list:
        u, v = F.uv(sc, OFF + 0.10)
        zb = gz_uv(u, v) - 0.4
        cyl(mb, *G(u, v), COL_R, zb, COL_TOP, CONC, 12)


def square_columns(mb, F, s_list, w0=-0.05):
    for sc in s_list:
        u, v = F.uv(sc, 0.3)
        zb = gz_uv(u, v) - 0.4
        fbox(mb, F, sc - 0.28, sc + 0.28, w0, OFF + 0.08, zb, COL_TOP, CONC, "FBTLR")


# ---- upper brick block, every face
WIN_HOLES = 0
for i, F in enumerate(UPPER):
    s0, s1 = skin_span(F, i, SKIN)
    mb, dt = MB(), MB()
    if F.name in ("S", "N"):
        cols = COLS_S if F.name == "S" else COLS_N
        cs = sorted(F.proj(u, S_V if F.name == "S" else N_V) for u in cols)
        # storeys 1-2: a pair centred in each bay; storeys 3-4: a pair straddling each column line (the column runs up
        # between the two windows, clear gap ~0.85 m), corner columns left out (review defect 1, Street View Sep 2026)
        bay = bay_windows([0.0] + cs + [F.L])
        straddle = [x for c in cs if c - STR_D - WIN_W / 2 >= 0.5 and c + STR_D + WIN_W / 2 <= F.L - 0.5
                    for x in (c - STR_D, c + STR_D)]
        top_row = straddle + ([F.proj(-78.9, N_V)] if F.name == "N" else [])   # single in the N 7.25 m bay, storey 4
        rows = [bay, bay, straddle, top_row]
        hs = brick_storeys(mb, dt, F, s0, s1, rows)
        belt_courses(mb, F, s0, s1, "brick")
        round_columns(mb, F, cs)
    else:
        # E / W end faces: 3 bays split by two square columns; a centred pair in the middle bay, a single near each
        # corner (W: a triple window in the lowest brick storey near the NW end).
        cs = WCOL_S if F.name == "W" else [F.L - WCOL_S[1], F.L - WCOL_S[0]]
        mid = 0.5 * (cs[0] + cs[1])
        pair = [mid - (WIN_W + PAIR_GAP) / 2, mid + (WIN_W + PAIR_GAP) / 2]
        if F.name == "W":
            rows = [[2.0, (3.4, 7.15, FL[0] + SILL, FL[0] + SILL + WIN_H)] + pair + [F.L - 2.0]] + \
                   [[2.0] + pair + [F.L - 2.0]] * 3
        else:
            rows = [[2.2] + pair + [F.L - 2.2]] * 4
        hs = brick_storeys(mb, dt, F, s0, s1, rows)
        if F.name == "W":                       # small dark louvre just S of the centred pair, storey 3 (S Neville view)
            sl = pair[1] + WIN_W / 2 + 0.35
            fbox(dt, F, sl, sl + 0.45, OFF - 0.02, OFF + 0.02, FL[2] + SILL + 0.25, FL[2] + SILL + 1.15, DARK, "F")
        belt_courses(mb, F, s0, s1, "concrete")
        square_columns(mb, F, cs)
    WIN_HOLES += len(hs)
    put(mb, f"F_{F.name}_Upper", f"FACADE_{F.name}")
    put(dt, f"D_{F.name}_Windows", "WINDOW_DETAIL", collide=False)

# ---- base: flush faces (S, E up to the recess, W glazed box) = brick plinth, ribbon windows, white panel, ledge
BASE = [Face(nm, BASE_RING[i], BASE_RING[(i + 1) % 6]) for i, nm in enumerate(("S", "E", "Nr", "Wr", "Wstep", "Wf"))]
BSKIN = offset_ring(BASE_RING, OFF)
FB = {F.name: F for F in BASE}


def ribbon_segments(F, cs, s0, s1, margin=1.0):
    bounds = [s0] + [c for c in cs if s0 < c < s1] + [s1]
    out = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b - a > 2 * margin + 1.0:
            out.append((a + margin, b - margin))
    return out


def flush_base(F, i, cs, doors=(), voids=(), louvres=(), ribbons=None):
    s0, s1 = skin_span(F, i, BSKIN)
    zb = min(F.ground(0, F.L)) - 0.4
    mb, dt = MB(), MB()
    holes = [(a, b, Z_PLINTH, Z_RIB1) for a, b in (ribbons or ribbon_segments(F, cs, 0.0, F.L))]
    holes += list(doors) + list(voids)
    wall_holes(mb, F, s0, s1, zb, Z_LEDGE, OFF, holes,
               lambda z: BRICK if z < Z_PLINTH else WHITE, extra_z=(Z_PLINTH,))
    for h in holes:
        if h in voids:
            reveal(mb, F, h, OFF, 0.01, BRICK)
            q(mb, F, [(h[0], 0.01, h[2]), (h[1], 0.01, h[2]), (h[1], 0.01, h[3]), (h[0], 0.01, h[3])], (0, 1, 0), DARK)
            continue
        reveal(mb, F, h, OFF, G_W, BRICK if h[2] < Z_PLINTH else WHITE, sill=h not in doors)
        glass(mb, F, h, G_W)
        frame_ring(dt, F, h, G_W + 0.015, 0.06, DARK)
        mullions(dt, F, h, G_W + 0.02, 1.25 if h not in doors else 0.9)
    for a, b, c, e in louvres:                               # dark louvre grilles in the plinth (Street View, S face)
        fbox(dt, F, a, b, OFF - 0.02, OFF + 0.02, c, e, DARK, "F")
    fbox(mb, F, s0, s1, 0.0, OFF + 0.15, Z_LEDGE, Z_B + 0.02, CONC, "FTD")   # cream ledge under the brick
    put(mb, f"F_{F.name}_Base", f"FACADE_{F.name[0] if F.name != 'Nr' else 'N'}")
    put(dt, f"D_{F.name}_Base", "WINDOW_DETAIL", collide=False)
    return holes


# S face: the undercroft opening (u -96.4 .. -90.7, top ~4.4) and grilles in the plinth (Street View)
FS = FB["S"]
s_void = (FS.proj(-96.4, S_V), FS.proj(-90.7, S_V))
zg_void = min(gz_uv(u, S_V - 1.0) for u in (-96.4, -93.5, -90.7))
voids_S = [(s_void[0], s_void[1], zg_void - 0.4, 4.40)]
lv_S = [(FS.proj(u, S_V) - 0.45, FS.proj(u, S_V) + 0.45, 3.55, 4.25) for u in (-86.4, -85.2, -81.0, -73.6)]
flush_base(FS, 0, [FS.proj(u, S_V) for u in COLS_S], voids=voids_S, louvres=lv_S)
# E face: a service door near the S end at grade (Street View: the stair / areaway at the SE corner)
FE = FB["E"]
zd = gz_uv(*FE.uv(6.9, 1.0))
door_E = (6.0, 7.8, zd, zd + 2.30)
flush_base(FE, 1, [], doors=[door_E], ribbons=[(1.0, 5.5), (9.0, 15.1), (17.2, 23.9)])
# W glazed box at the S end
FWf = FB["Wf"]
flush_base(FWf, 5, [])

# ---- base: recessed faces (Fifth Ave under the overhang, W face N part)
FN = FB["Nr"]


def recessed_base(F, i, store_top, cream_mat, mezz_windows, door=None):
    s0, s1 = skin_span(F, i, offset_ring(BASE_RING, 0.15))
    zb = min(F.ground(0, F.L)) - 0.4
    mb, dt = MB(), MB()
    W0 = 0.15
    z_pl = 5.45
    if door is None:
        fbox(mb, F, s0, s1, 0.0, W0, zb, z_pl, BRICK, "FT")                       # low brick plinth
    else:                                                                         # plinth split at the doors
        da, db, dz = door
        fbox(mb, F, s0, da, 0.0, W0, zb, z_pl, BRICK, "FTR")
        fbox(mb, F, db, s1, 0.0, W0, zb, z_pl, BRICK, "FTL")
        fbox(mb, F, da, db, -0.20, 0.30, dz - 0.30, dz + 0.05, CONC, "FTLR")      # 0.05 m threshold at the walk
        glass(mb, F, (da, db, dz + 0.05, z_pl), G_W)                              # door glass down to the threshold
    hs = (s0, s1, z_pl, store_top)
    glass(mb, F, hs, G_W)                                                         # storefront / ribbon glazing
    mullions(dt, F, hs, G_W + 0.02, 1.5, 0.08)
    fbox(mb, F, s0, s1, 0.0, 0.30, store_top, store_top + 0.40, DARK, "FTD")      # dark fascia band
    fbox(mb, F, s0, s1, 0.0, 0.40, store_top + 0.40, store_top + 1.10, CONC, "FTD")   # cream band (mezzanine floor)
    zm = store_top + 1.10
    if mezz_windows == "ribbon":
        hm = (s0, s1, zm, 10.00)
        glass(mb, F, hm, G_W)
        mullions(dt, F, hm, G_W + 0.02, 1.5, 0.08)
        fbox(mb, F, s0, s1, 0.0, 0.15, 10.00, Z_B, DARK, "FD")                    # dark head under the soffit
    else:                                                                         # cream wall, small windows
        holes = [(a, a + 1.0, zm + 0.5, zm + 1.6) for a in mezz_windows]
        wall_holes(mb, F, s0, s1, zm, Z_B, W0, holes, lambda z: cream_mat)
        for h in holes:
            reveal(mb, F, h, W0, G_W, cream_mat)
            glass(mb, F, h, G_W)
            frame_ring(dt, F, h, G_W + 0.015, 0.06, DARK)
    put(mb, f"F_{F.name}_Base", "FACADE_N" if F.name == "Nr" else "FACADE_W")
    put(dt, f"D_{F.name}_Base", "WINDOW_DETAIL", collide=False)


S_D0, S_D1 = FN.proj(-87.3, 0), FN.proj(-85.1, 0)
Z_DOOR = gz_uv(-86.2, 228.5)
recessed_base(FN, 2, 7.60, CONC, "ribbon", door=(min(S_D0, S_D1), max(S_D0, S_D1), Z_DOOR))
FWr = FB["Wr"]
recessed_base(FWr, 3, 7.60, CONC, [FWr.L * 0.35, FWr.L * 0.55])
# the short return wall where the W recess meets the glazed box
FWs = FB["Wstep"]
mb = MB()
fbox(mb, FWs, -0.15, FWs.L + OFF, 0.0, 0.15, min(FWs.ground(0, FWs.L)) - 0.4, Z_B, CONC, "F")
put(mb, "F_Wstep_Base", "FACADE_W")

# ---- Fifth Ave entrance canopy: a barrel vault on a rectangular plan (lidar: rises from 8.75 at both edges to 9.33 at
# the crown, u ~ -86.2, full 3.8 m width out to v 234.12), straight dark fascia 8.30-8.75 on the front and sides, cream
# soffit at 8.30, flat concrete arched end panel over the front fascia, two square posts at the front corners
# (Street View Sep 2026 + Google 3D; review defect 2).
CU0, CU1, CUC, CV1 = -88.10, -84.30, -86.20, 234.12
CZ_S, CZ_F, CZ_C = 8.30, 8.75, 9.33
vb = N_V - RN + 0.15
_ha, _rise = 0.5 * (CU1 - CU0), CZ_C - CZ_F
_R = (_ha * _ha + _rise * _rise) / (2 * _rise)
_zc, _a0 = CZ_C - _R, math.asin(_ha / _R)
ARCH = [(CUC + _R * math.sin(-_a0 + 2 * _a0 * k / 10), _zc + _R * math.cos(-_a0 + 2 * _a0 * k / 10)) for k in range(11)]
ARCH[0], ARCH[-1] = (CU0, CZ_F), (CU1, CZ_F)
mb = MB()
for k in range(10):                                                    # vault top
    (u0, z0), (u1, z1) = ARCH[k], ARCH[k + 1]
    mb.add([gv(u0, vb, z0), gv(u1, vb, z1), gv(u1, CV1, z1), gv(u0, CV1, z0)],
           gdir(-(z1 - z0), 0) + Vector((0, 0, u1 - u0)), CONC)
for v_, sgn in ((CV1, 1), (vb, -1)):                                   # arched end panels (front and back)
    mb.add([gv(u, v_, z) for u, z in ARCH], gdir(0, sgn), CONC)
    mb.add([gv(CU0, v_, CZ_S), gv(CU1, v_, CZ_S), gv(CU1, v_, CZ_F), gv(CU0, v_, CZ_F)], gdir(0, sgn),
           DARK if sgn > 0 else CONC)                                  # straight fascia (front), back closer
for u_, sgn in ((CU0, -1), (CU1, 1)):                                  # fascia: sides
    mb.add([gv(u_, vb, CZ_S), gv(u_, CV1, CZ_S), gv(u_, CV1, CZ_F), gv(u_, vb, CZ_F)], gdir(sgn, 0), DARK)
mb.add([gv(CU0, vb, CZ_S), gv(CU1, vb, CZ_S), gv(CU1, CV1, CZ_S), gv(CU0, CV1, CZ_S)], (0, 0, -1), CONC)   # soffit
z_walk = min(gz_uv(u, 233.8) for u in (CU0 + 0.2, CU1 - 0.2))
for uu in (CU0, CU1 - 0.35):
    prism(mb, [(uu, 233.62), (uu + 0.35, 233.62), (uu + 0.35, 233.97), (uu, 233.97)], z_walk - 0.4, CZ_S, CONC)
put(mb, "F_N_Canopy", "FACADE_N")
# SIGN_1: "4700" in white on the straight front fascia (Street View Sep 2026); flat panel, runtime draws the text
mb = MB()
F_sign = Face("sign", (CUC + 0.6, CV1), (CUC - 0.6, CV1))
fbox(mb, F_sign, 0.0, 1.2, 0.01, 0.04, CZ_S + 0.03, CZ_F - 0.02, DARK)
sg = put(mb, "SIGN_1", "FACADE_N", collide=False)
sg["text"] = "4700"
# entrance doors under the canopy: glass pair with dark frames from the walk (threshold) to the storefront head
dt = MB()
hd = (min(S_D0, S_D1), max(S_D0, S_D1), Z_DOOR + 0.05, 7.60)
frame_ring(dt, FN, hd, G_W + 0.05, 0.10, DARK)
mullions(dt, FN, hd, G_W + 0.055, (hd[1] - hd[0]) / 2, 0.10)
put(dt, "D_N_Doors", "WINDOW_DETAIL", collide=False)
# E service door canopy
mb = MB()
fbox(mb, FE, door_E[0] - 0.3, door_E[1] + 0.3, OFF, OFF + 0.9, door_E[3] + 0.05, door_E[3] + 0.25, DARK)
put(mb, "F_E_DoorCanopy", "FACADE_E")

# ================================================================== 3. roofs
mb, dt = MB(), MB()
# coping over the parapet ring (light), from the inner parapet face out past the skin
outer, inner = offset_ring(MAIN_RING, OFF + 0.04), offset_ring(MAIN_RING, -PARAPET_W - 0.03)
for i in range(4):
    a0, a1, b0, b1 = outer[i], outer[(i + 1) % 4], inner[i], inner[(i + 1) % 4]
    mb.add([gv(*a0, Z_COP1), gv(*a1, Z_COP1), gv(*b1, Z_COP1), gv(*b0, Z_COP1)], (0, 0, 1), CONC)
    mb.add([gv(*a0, Z_COP0), gv(*a1, Z_COP0), gv(*a1, Z_COP1), gv(*a0, Z_COP1)],
           gdir(a1[1] - a0[1], -(a1[0] - a0[0])), CONC)
    mb.add([gv(*b0, Z_COP0 + 0.05), gv(*b1, Z_COP0 + 0.05), gv(*b1, Z_COP1), gv(*b0, Z_COP1)],
           -gdir(b1[1] - b0[1], -(b1[0] - b0[0])), CONC)
    mb.add([gv(*a0, Z_COP0), gv(*a1, Z_COP0), gv(*b1, Z_COP0), gv(*b0, Z_COP0)], (0, 0, -1), CONC)
# penthouse coping
po, pi_ = offset_ring(PH_RING, 0.05), offset_ring(PH_RING, -0.30)
for i in range(len(PH_RING)):
    j = (i + 1) % len(PH_RING)
    mb.add([gv(*po[i], PH_TOP + 0.12), gv(*po[j], PH_TOP + 0.12), gv(*pi_[j], PH_TOP + 0.12), gv(*pi_[i], PH_TOP + 0.12)],
           (0, 0, 1), CONC)
    mb.add([gv(*po[i], PH_TOP - 0.10), gv(*po[j], PH_TOP - 0.10), gv(*po[j], PH_TOP + 0.12), gv(*po[i], PH_TOP + 0.12)],
           gdir(po[j][1] - po[i][1], -(po[j][0] - po[i][0])), CONC)
    mb.add([gv(*pi_[i], PH_TOP), gv(*pi_[j], PH_TOP), gv(*pi_[j], PH_TOP + 0.12), gv(*pi_[i], PH_TOP + 0.12)],
           -gdir(pi_[j][1] - pi_[i][1], -(pi_[j][0] - pi_[i][0])), CONC)
# penthouse door (S wall) and louvre (W wall)
F_ph_s = Face("phS", (-90.09, 213.05), (-76.66, 213.05))
fbox(mb, F_ph_s, F_ph_s.proj(-88.3, 0), F_ph_s.proj(-87.3, 0), 0.0, 0.04, Z_ROOF, Z_ROOF + 2.15, DARK, "FTLR")
F_ph_w = Face("phW", (-90.09, 219.45), (-90.09, 213.05))
fbox(mb, F_ph_w, 4.6, 5.6, 0.0, 0.04, Z_ROOF + 1.0, Z_ROOF + 2.2, DARK, "FTLR")
# roof vents (Google top-down: ~16 small caps spread over the membrane, lidar roof vents at 23.7-24.0)
VENTS = [(-100, 207), (-100, 215), (-101, 224), (-94, 206), (-95, 226), (-86, 205.5), (-87, 225.5), (-79, 206.5),
         (-79, 224.5), (-73, 206), (-73, 213.5), (-72.5, 221), (-70, 227), (-105.5, 226), (-96.5, 219), (-90, 222.5)]
for u, v in VENTS:
    F_v = Face("v", (u - 0.22, v - 0.22), (u + 0.22, v - 0.22))
    fbox(mb, F_v, 0.0, 0.44, -0.44, 0.0, Z_ROOF, Z_ROOF + 0.32, METAL, "FBLR")
    fbox(mb, F_v, -0.10, 0.54, -0.54, 0.10, Z_ROOF + 0.32, Z_ROOF + 0.42, METAL)
# vent stacks on the penthouse roof (lidar: 13 points to z 29.9 near u -81..-79, v 213-214)
for u, v, zt in ((-80.9, 213.7, 29.8), (-79.7, 213.6, 29.2), (-84.5, 214.0, 28.2)):
    cyl(mb, *G(u, v), 0.13, PH_TOP, zt, METAL, 8)
put(mb, "R_Roof", "ROOFS")
# air handler fans: 8 dark round fan shrouds in two rows of four on the unit top (25.88)
for i in range(2):
    for j in range(4):
        u = -83.84 + 0.5625 + i * 1.125
        v = 208.14 + 0.4525 + j * 0.905
        cyl(dt, *G(u, v), 0.40, 25.88, 26.02, DARK, 10)
put(dt, "R_AHU_Fans", "ROOFS_DETAIL", collide=False)


# ================================================================== 4. UVs, report, verify, save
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
            n_ = R3m @ p.normal
            horiz = abs(n_.z) > 0.7
            t = Vector((0, 0, 1)).cross(n_).normalized() if not horiz else None
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                uv[li].uv = (c.x, c.y) if horiz else (c.dot(t), c.z)
    return len(done)


print("UVS", box_uvs())
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [top] + list(top.children):
    t = 0
    for o in _all_objs(c) if c is not top else c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("WINDOWS", WIN_HOLES, "TRIS", total, json.dumps(tris))
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" for m in o.data.materials if m}))
print("BASE_RING", [(round(u, 2), round(v, 2)) for u, v in BASE_RING])
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

# Winthrop St. outbuilding (OSM way/543159701, Google label "4626-4628", on Spring Way behind 4626-4630 Winthrop St):
# facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/winthrop_aux.blend \
#       --python blender/reference/winthrop_aux/src/facades.py
# 1. re-execs massing.py (rebuilds WINTHROP_AUX_MASSING; no verify / save), 2. rebuilds every other child collection of
# WINTHROP_AUX (FACADE_N / E / S / W, ROOFS, TRIM_DETAIL), 3. box UVs, 4. lidar check, save.
# Every wall gets a brick skin OFF m proud of its massing face with the openings recessed back to the glass plane GW, so the
# massing stays the shadow / collider source and the lidar fit is unchanged. Sashes, sills, grille, corbels, arch rowlocks,
# ivy and the TV aerial are cm_collide = 0 detail.
#
# Evidence (Street View, reference only, nothing saved or traced; NOTES.md "Facades"):
#   SV Nov 2020, pano KfkfIl8vx-4IvaHvAIQqOA (Spring Way, parking bays 2-4), heading 86: the W wall head-on. Blank common
#     brick, one small dark window a little S of centre at ~3.0-3.7 m, red Virginia creeper over the N half from the
#     parapet down to a stem at the base S of centre, green vines either side of the window, a thin vine further S,
#     light metal coping, a yagi aerial over the N part of the roof.
#   SV Nov 2020, pano znEXo5vBpC3VNcgqmGmXLA (Spring Way, NW), heading 118: the N wall obliquely. Three tall segmental-arched
#     1-over-1 upper windows with stone sills (one far E, two close together near the NW corner; the middle one has an iron
#     grille over its lower half), a corbelled brick band + dentil course under the coping, and on the ground floor a
#     wide opening under a light painted steel lintel filled with framed glazing, a door near the NW corner and a window
#     under the E upper window. Positions along the wall from a pano-heading fit on the two wall corners (+-0.5 m).
#   SV Nov 2020, pano JhEU25UHFlAZkDX9VtKvdg (Spring Way, SW), heading 40: W wall from the S (creeper on the N half,
#     trees hide the SW corner and the diagonal).
#   NOT SEEN (ASSUMED): E wall (two upper windows like the N ones), the S diagonal (blank, it is the lot line along the
#     Filmore St yards), the ground floor of the N wall behind bushes (sills / door step).
# Frames: G = building grid (massing.py): u east, v north. Wall frame: s along a->b, w outward (right of a->b seen from
# above), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "winthrop_aux", "WINTHROP_AUX"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, PLAN, inset = MS["G"], MS["PLAN"], MS["inset"]
WW, WN, WE, v_diag = MS["WW"], MS["WN"], MS["WE"], MS["v_diag"]
ROOF_Z, PARAPET_Z, PARAPET_W = MS["ROOF_Z"], MS["PARAPET_Z"], MS["PARAPET_W"]
DEM = MS["dem"]

OFF, GW = 0.10, 0.01            # brick skin / glass plane (w, m outward of the massing wall)
COP_Z0, COP_Z1, COP_OH = PARAPET_Z - 0.06, PARAPET_Z + 0.02, 0.05     # metal coping: 7.42..7.50, 5 cm past the skin

BRICK, MEMB, COPING = "MAT_Brick", "MAT_RoofMembraneDark", "MAT_MetalCoping"
GLASS, DARK, CONC, IVY, ORANGE = "MAT_Glass", "MAT_TrimDark", "MAT_Concrete", "MAT_Ivy", "MAT_HatchOrange"


def dem_at(x, y):
    nx, ny, x0, y0, c, z = DEM["nx"], DEM["ny"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
    fx, fy = (x - x0) / c, (y - y0) / c            # DEM samples sit at x0 + i c (as REF_terrain and verify read them)
    i, j = max(0, min(nx - 2, int(math.floor(fx)))), max(0, min(ny - 2, int(math.floor(fy))))
    tx, ty = min(1, max(0, fx - i)), min(1, max(0, fy - j))
    a, b = z[j * nx + i], z[j * nx + i + 1]
    cc, d = z[(j + 1) * nx + i], z[(j + 1) * nx + i + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (cc * (1 - tx) + d * tx) * ty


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


# ------------------------------------------------------------------ materials (shared names / values; 8 in all)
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


mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)    # dark old sash glazing (shared value)
mat(DARK, (0.12, 0.10, 0.09), 0.8)                        # dark painted sashes, door, grille, glazing frames (shared value)
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # stone / concrete sills, door step (shared value)
mat(IVY, (0.15, 0.19, 0.07), 0.95)                         # Virginia creeper (olive: green in summer, red in Nov 2020)
mat(ORANGE, (0.80, 0.33, 0.07), 0.6)                      # the orange roof hatch (Google top-down)
assert all(n in bpy.data.materials for n in (BRICK, MEMB, COPING))       # massing.py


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


OUTER = inset(PLAN, -OFF)       # skin corners (the skins of neighbouring walls meet there, mitred by construction)


class Wall:
    """Facade plane on massing edge k (PLAN[k] -> PLAN[k+1], CCW); outward = right of a->b seen from above.
    s = 0 at the massing corner a; the skin runs s0..s1 between the offset (skin) corners."""

    def __init__(s, name, k):
        s.name = name
        a, b = PLAN[k], PLAN[(k + 1) % len(PLAN)]
        s.p0 = Vector((*G(*a), 0.0))
        p1 = Vector((*G(*b), 0.0))
        d = p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        oa, ob = OUTER[k], OUTER[(k + 1) % len(PLAN)]
        s.s0 = (Vector((*G(*oa), 0)) - s.p0).dot(s.t)
        s.s1 = (Vector((*G(*ob), 0)) - s.p0).dot(s.t)
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def xy(s, sv, w=0.0):
        p = s.p0 + s.t * sv + s.n * w
        return p.x, p.y

    def grade(s, sv):
        return dem_at(*s.xy(sv, 0.5))

    def grade_min(s):
        return min(s.grade(s.s0 + (s.s1 - s.s0) * i / 20) for i in range(21))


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


# ------------------------------------------------------------------ openings
def arc_pts(a, b, zs, rise, n=8):
    """segmental arch from (a, zs) over the crown (mid, zs + rise) to (b, zs)"""
    hw = (b - a) / 2
    R = (hw * hw + rise * rise) / (2 * rise)
    cs, cz = (a + b) / 2, zs + rise - R
    t0 = math.asin(hw / R)
    return [(cs + R * math.sin(-t0 + 2 * t0 * i / n), cz + R * math.cos(-t0 + 2 * t0 * i / n)) for i in range(n + 1)], (cs, cz)


def skin(W, z0, z1, m=BRICK):
    """Brick skin at w = OFF over the whole wall from z0 to z1, the wall's holes cut out and revealed back to GW.
    hole = dict(a, b, za, zb, rise (segmental arch, 0 = flat), stepped (door: no bottom reveal))"""
    Hs = W.holes
    xs = sorted({W.s0, W.s1} | {h["a"] for h in Hs} | {h["b"] for h in Hs})
    mb = W.mb
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h["za"], h["zb"]) for h in Hs if h["a"] <= sm <= h["b"])
        z = z0
        for za, zb in cuts:
            if za - z > 1e-4:
                mb.rect_w(sa, sb, z, za, OFF, 1, m)
            z = max(z, zb)
        if z1 - z > 1e-4:
            mb.rect_w(sa, sb, z, z1, OFF, 1, m)
    for h in Hs:
        a, b, za, zb, rise = h["a"], h["b"], h["za"], h["zb"], h.get("rise", 0.0)
        zs = zb - rise
        mb.rect_s(a, GW, OFF, za, zs, 1, m)
        mb.rect_s(b, GW, OFF, za, zs, -1, m)
        if not h.get("stepped"):
            mb.rect_z(a, b, GW, OFF, za, 1, m)
        if rise <= 0:
            mb.rect_z(a, b, GW, OFF, zb, -1, m)
            continue
        P, (cs, cz) = arc_pts(a, b, zs, rise)
        for (s0, z0_), (s1, z1_) in zip(P, P[1:]):
            # spandrel above the arc (skin plane) and the arch soffit (reveal)
            mb.face([(s0, OFF, z0_), (s1, OFF, z1_), (s1, OFF, zb), (s0, OFF, zb)], (0, 1, 0), m)
            sm_, zm_ = (s0 + s1) / 2, (z0_ + z1_) / 2
            mb.face([(s0, GW, z0_), (s1, GW, z1_), (s1, OFF, z1_), (s0, OFF, z0_)], (cs - sm_, 0, cz - zm_), m)


def glass_face(W, h, w=GW, m=GLASS):
    a, b, za, zb, rise = h["a"], h["b"], h["za"], h["zb"], h.get("rise", 0.0)
    if rise > 0:
        P, _ = arc_pts(a, b, zb - rise, rise)
        pts = [(a, w, za), (b, w, za)] + [(s_, w, z_) for s_, z_ in reversed(P)]
        W.mb.face(pts, (0, 1, 0), m)
    else:
        W.mb.rect_w(a, b, za, zb, w, 1, m)


def window(W, sc, gw, za, zb, rise=0.0, sill=True, grille=False, rail=True, rowlock=True):
    """old 1-over-1 sash: dark glass at GW, dark painted frame + meeting rail, stone sill, brick rowlock arch"""
    a, b = sc - gw / 2, sc + gw / 2
    h = dict(a=a, b=b, za=za, zb=zb, rise=rise, stepped=sill)     # a sill covers the reveal floor (no coplanar faces)
    W.holes.append(h)
    glass_face(W, h)
    fw, d0, d1 = 0.06, GW, GW + 0.05
    zs = zb - rise
    W.db.box(a, b, d0, d1, za, za + fw, DARK, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zs, DARK, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zs, DARK, "FL")
    if rise > 0:
        W.db.box(a + fw, b - fw, d0, d1, zs - fw, zs, DARK, "FTD")             # head of the sash under the arched light
        P, (cs, cz) = arc_pts(a, b, zs, rise, 6)
        for (s0, z0_), (s1, z1_) in zip(P, P[1:]):
            t = Vector((s1 - s0, 0, z1_ - z0_)).normalized()
            nrm = Vector((-t.z, 0, t.x))                                      # toward the arch centre
            q = [(s0, d1, z0_), (s1, d1, z1_), (s1 - nrm.x * fw, d1, z1_ - nrm.z * fw), (s0 - nrm.x * fw, d1, z0_ - nrm.z * fw)]
            W.db.face(q, (0, 1, 0), DARK)
    else:
        W.db.box(a, b, d0, d1, zb - fw, zb, DARK, "FD")
    if rail:
        zm = za + (zs - za) * 0.5
        W.db.box(a + fw, b - fw, d0, d1 + 0.02, zm - 0.035, zm + 0.035, DARK, "FTD")
    if sill:
        W.db.box(a - 0.08, b + 0.08, GW, OFF + 0.05, za - 0.10, za + 0.005, CONC, "FTDLR")
    if grille:                                                                # iron security bars (N middle window)
        for i in range(1, 8):
            x = a + (b - a) * i / 8
            W.db.box(x - 0.01, x + 0.01, OFF - 0.03, OFF - 0.01, za, za + 1.15, DARK, "FLR")
        for zz in (za + 0.08, za + 0.6, za + 1.12):
            W.db.box(a, b, OFF - 0.035, OFF - 0.015, zz - 0.015, zz + 0.015, DARK, "FTD")
    if rowlock and rise > 0:                                                  # brick rowlock arch, 1 cm proud
        P, (cs, cz) = arc_pts(a, b, zs, rise, 8)
        R = math.hypot(P[0][0] - cs, P[0][1] - cz)
        k = (R + 0.22) / R
        Q = [(cs + (s_ - cs) * k, cz + (z_ - cz) * k) for s_, z_ in P]
        for i in range(len(P) - 1):
            pts = [(P[i][0], OFF + 0.012, P[i][1]), (P[i + 1][0], OFF + 0.012, P[i + 1][1]),
                   (Q[i + 1][0], OFF + 0.012, Q[i + 1][1]), (Q[i][0], OFF + 0.012, Q[i][1])]
            W.db.face(pts, (0, 1, 0), BRICK)
        W.db.face([(Q[0][0], OFF, Q[0][1]), (P[0][0], OFF, P[0][1]), (P[0][0], OFF + 0.012, P[0][1]),
                   (Q[0][0], OFF + 0.012, Q[0][1])], (0, 0, -1), BRICK)
        W.db.face([(P[-1][0], OFF, P[-1][1]), (Q[-1][0], OFF, Q[-1][1]), (Q[-1][0], OFF + 0.012, Q[-1][1]),
                   (P[-1][0], OFF + 0.012, P[-1][1])], (0, 0, -1), BRICK)
    elif rowlock:                                                             # flat soldier-course head
        W.db.box(a - 0.05, b + 0.05, OFF, OFF + 0.012, zb, zb + 0.22, BRICK, "FTLR")


def door(W, a, b, h_leaf=2.25, step_w=0.35, step_h=0.15):
    """dark painted leaf (two raised panels) recessed to GW, flat soldier head, concrete step; the threshold sits
    step_h above the higher ground at the two jambs (export pass: was a fixed 0.35, under the terrain)"""
    zs = max(W.grade(a), W.grade(b)) + step_h
    zt = zs + h_leaf
    W.holes.append(dict(a=a, b=b, za=zs, zb=zt, stepped=True))
    W.mb.rect_w(a, b, zs, zt, GW, 1, DARK)
    for z0, z1 in ((zs + 0.15, zs + 0.95), (zs + 1.10, zt - 0.15)):
        W.db.box(a + 0.12, b - 0.12, GW, GW + 0.02, z0, z1, DARK, "FTDLR")
    W.db.box(b - 0.16, b - 0.10, GW, GW + 0.07, zs + 0.95, zs + 1.02, COPING, "FTDLR")       # knob
    W.db.box(a - 0.05, b + 0.05, OFF, OFF + 0.012, zt, zt + 0.22, BRICK, "FTLR")
    g = min(W.grade(a), W.grade(b))
    W.mb.box(a - 0.10, b + 0.10, OFF, OFF + step_w, g - 0.15, zs, CONC, "FTLR")


def glazed_bay(W, a, b, za, zl, z_tr, n_lights=4):
    """wide former vehicle opening under a painted steel lintel, infilled with framed glazing: dark frame, n_lights
    vertical lights and a transom at z_tr (N wall, ground floor)"""
    h = dict(a=a, b=b, za=za, zb=zl + 0.25, stepped=True)          # the sill covers the reveal floor
    W.holes.append(h)
    W.mb.rect_w(a, b, za, zl, GW, 1, GLASS)
    LF = OFF + 0.03                                                                     # lintel face 3 cm proud (no flicker)
    W.mb.box(a, b, GW, LF, zl, zl + 0.25, COPING, "FTD")                                # steel lintel in the opening
    W.mb.box(a - 0.20, a, OFF, LF, zl, zl + 0.25, COPING, "FTDL")                       # lintel bearing ends
    W.mb.box(b, b + 0.20, OFF, LF, zl, zl + 0.25, COPING, "FTDR")
    fw, d0, d1 = 0.08, GW, GW + 0.06
    W.db.box(a, b, d0, d1, za, za + fw, DARK, "FT")
    W.db.box(a, b, d0, d1, zl - fw, zl, DARK, "FD")
    W.db.box(a, b, d0, d1, z_tr - fw / 2, z_tr + fw / 2, DARK, "FTD")
    for i in range(n_lights + 1):
        x = a + (b - a) * i / n_lights
        W.db.box(max(a, x - fw / 2), min(b, x + fw / 2), d0, d1, za + fw, zl - fw, DARK, "FLR")
    W.db.box(a - 0.08, b + 0.08, GW, OFF + 0.05, za - 0.10, za + 0.005, CONC, "FTDLR")


def ivy(W, pts_sz, w=None, amp=0.12, step=0.35, seed=1):
    """Virginia creeper as flat patches just proud of the skin: the outline (s, z) is subdivided every ~step m and
    each new point pushed in / out by up to amp (deterministic) so the edges read as leafy, not as cut card"""
    w = OFF + 0.03 if w is None else w
    rnd = (seed * 7919) % 1000 / 1000.0
    out = []
    n = len(pts_sz)
    for i in range(n):
        (s0, z0), (s1, z1) = pts_sz[i], pts_sz[(i + 1) % n]
        L = math.hypot(s1 - s0, z1 - z0)
        k = max(1, int(L / step))
        ns, nz = (z1 - z0) / L, -(s1 - s0) / L
        for j in range(k):
            t = j / k
            rnd = (rnd * 9301 + 0.49297) % 1.0
            d = 0.0 if j == 0 else amp * (2 * rnd - 1)
            sz = (s0 + (s1 - s0) * t + ns * d, z0 + (z1 - z0) * t + nz * d)
            if sz[1] < pts_sz[i][1] and min(z0, z1) <= 0.0:
                sz = (sz[0], max(sz[1], 0.0))
            out.append(sz)
    # points on the base line (z <= 0) go 0.1 m into the ground at that spot, so the stems meet the terrain
    W.db.face([(s_, w, W.grade(s_) - 0.10 if z_ <= 1e-6 else z_) for s_, z_ in out], (0, 1, 0), IVY)


# ------------------------------------------------------------------ elevations
UPPER = (4.10, 6.45, 0.30)      # upper windows: sill z, crown z, arch rise (N oblique view: ~3.9-6.3 m over grade 0.2-0.6)
UPPER_W = 0.95                  # opening width (frame outside)


def wall_n():
    """N wall (v 90.00, toward the 4626-4630 Winthrop St yards), a = NE corner, b = NW corner; s = -153.65 - u"""
    W = Wall("N", 2)
    S = lambda u: WE - u
    for u, gr in ((-157.6, False), (-162.1, True), (-164.35, False)):
        window(W, S(u), UPPER_W, UPPER[0], UPPER[1], UPPER[2], grille=gr)
    window(W, S(-157.6), UPPER_W, 1.30, 3.05, 0.22)                                       # ground window under the E one
    glazed_bay(W, S(-159.85), S(-163.35), 0.75, 3.05, 2.30)                                  # a, b in s (s grows to the W)
    door(W, S(-163.95), S(-164.85))
    print("N DOOR grade", round(W.grade(S(-163.95)), 3), round(W.grade(S(-164.85)), 3),
          "BAY grade", [round(W.grade(S(u)), 2) for u in (-159.85, -161.6, -163.35)])
    zg = W.grade_min() - 0.35
    skin(W, zg, COP_Z0)
    # corbelled brick band + dentil course under the coping (N oblique view), the full length of the wall
    s0, s1 = W.s0, W.s1
    W.db.box(s0, s1, OFF, OFF + 0.045, 7.12, COP_Z0, BRICK, "FDLR")
    W.db.box(s0, s1, OFF, OFF + 0.03, 6.98, 7.06, BRICK, "FTDLR")
    x = s0 + 0.12
    while x + 0.11 < s1 - 0.05:
        W.db.box(x, x + 0.11, OFF, OFF + 0.03, 6.80, 6.98, BRICK, "FDLR")
        x += 0.30
    ivy(W, [(S(-165.40) - 0.05, 0.0), (S(-165.40) - 0.05, 6.2), (S(-165.0), 5.6), (S(-164.9), 3.0), (S(-165.1), 0.0)], amp=0.06, seed=4)
    # dark horizontal fixture (light bar / conduit box?) at head height between the E and middle upper windows (SV N)
    W.db.box(S(-159.75), S(-161.25), OFF, OFF + 0.12, 5.92, 6.08, DARK, "FTDLR")
    emit(W, "N")
    return W


def wall_w():
    """W wall (u -165.40, Spring Way), a = NW corner, b = SW corner; s = 90.00 - v"""
    W = Wall("W", 3)
    S = lambda v: WN - v
    window(W, S(81.6), 0.65, 3.00, 3.70, 0.0)                                             # the one small window
    zg = W.grade_min() - 0.35
    skin(W, zg, COP_Z0)
    # creeper (head-on view, wall 16.0 m x 7.5 m): red mass over the N half from under the coping down to a stem at
    # the base S of centre, green vines either side of the window, a thin vine further S
    g = 0.0
    ivy(W, [(0.2, g + 2.0), (0.4, g + 5.3), (1.7, g + 6.5), (3.9, g + 6.6), (6.1, g + 6.2), (7.65, g + 6.5),
            (7.75, g + 4.2), (7.5, g + 0.0), (6.3, g + 0.0), (6.1, g + 1.1), (4.3, g + 1.9), (2.0, g + 1.6)])
    ivy(W, [(9.25, g + 4.4), (9.65, g + 4.4), (9.75, g + 0.0), (8.95, g + 0.0), (9.05, g + 2.5)], seed=2)
    ivy(W, [(12.7, g + 4.8), (13.3, g + 5.0), (13.85, g + 0.0), (12.9, g + 0.0)], seed=3)
    emit(W, "W")
    return W


def wall_e():
    """E wall (u -153.65, side yard; NOT SEEN): two upper windows like the N ones (ASSUMED); a = SE, b = NE; s = v - 80.90"""
    W = Wall("E", 1)
    S = lambda v: v - v_diag(WE)
    for v in (83.6, 87.4):
        window(W, S(v), UPPER_W, UPPER[0], UPPER[1], UPPER[2])
    zg = W.grade_min() - 0.35
    skin(W, zg, COP_Z0)
    emit(W, "E")
    return W


def wall_s():
    """S diagonal (lot line along the 4631/4633 Filmore St yards; NOT SEEN): blank brick (ASSUMED)"""
    W = Wall("S", 0)
    zg = W.grade_min() - 0.35
    skin(W, zg, COP_Z0)
    emit(W, "S")
    return W


walls = [wall_n(), wall_w(), wall_e(), wall_s()]


# ------------------------------------------------------------------ roofs: coping, skylights, hatch, TV aerial
def W3(u, v, z):
    return Vector((*G(u, v), z))


def obj(name, mb, cname, collide=True):
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


class MBW(MB):
    """world-space builder (G grid helpers)"""

    def fxyz(s, P, N, m):
        s.face_xyz(P, N, m)

    def gbox(s, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
        c = [W3(u0, v0, 0), W3(u1, v0, 0), W3(u1, v1, 0), W3(u0, v1, 0)]
        du, dv = (c[1] - c[0]).normalized(), (c[3] - c[0]).normalized()
        P = lambda i, z: Vector((c[i].x, c[i].y, z))
        if "T" in sides: s.fxyz([P(0, z1), P(1, z1), P(2, z1), P(3, z1)], (0, 0, 1), m)
        if "D" in sides: s.fxyz([P(0, z0), P(1, z0), P(2, z0), P(3, z0)], (0, 0, -1), m)
        if "S" in sides: s.fxyz([P(0, z0), P(1, z0), P(1, z1), P(0, z1)], -dv, m)
        if "N" in sides: s.fxyz([P(3, z0), P(2, z0), P(2, z1), P(3, z1)], dv, m)
        if "W" in sides: s.fxyz([P(0, z0), P(3, z0), P(3, z1), P(0, z1)], -du, m)
        if "E" in sides: s.fxyz([P(1, z0), P(2, z0), P(2, z1), P(1, z1)], du, m)

    def bar(s, p0, p1, r, m):
        """square-section bar from p0 to p1 (world)"""
        d = (p1 - p0).normalized()
        a = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        e1 = d.cross(a).normalized() * r
        e2 = d.cross(e1).normalized() * r
        ring = [e1 + e2, -e1 + e2, -e1 - e2, e1 - e2]
        for i in range(4):
            q0, q1 = ring[i], ring[(i + 1) % 4]
            s.fxyz([p0 + q0, p0 + q1, p1 + q1, p1 + q0], (q0 + q1), m)
        s.fxyz([p1 + q for q in ring], d, m)
        s.fxyz([p0 + q for q in ring], -d, m)


# metal coping ring over the parapet + skin (top-down: a white rim all round, incl. the diagonal)
cop = MBW()
out_c, in_c = inset(PLAN, -(OFF + COP_OH)), inset(PLAN, PARAPET_W + 0.02)
n = len(PLAN)
for i in range(n):
    j = (i + 1) % n
    oa, ob_, ia, ib = W3(*out_c[i], 0), W3(*out_c[j], 0), W3(*in_c[i], 0), W3(*in_c[j], 0)
    Z_ = lambda p, z: Vector((p.x, p.y, z))
    t = (ob_ - oa).normalized()
    nout = Vector((t.y, -t.x, 0))
    cop.fxyz([Z_(oa, COP_Z1), Z_(ob_, COP_Z1), Z_(ib, COP_Z1), Z_(ia, COP_Z1)], (0, 0, 1), COPING)
    cop.fxyz([Z_(oa, COP_Z0), Z_(ob_, COP_Z0), Z_(ob_, COP_Z1), Z_(oa, COP_Z1)], nout, COPING)
    cop.fxyz([Z_(ia, COP_Z0), Z_(ib, COP_Z0), Z_(ib, COP_Z1), Z_(ia, COP_Z1)], -nout, COPING)
    # drip underside between the skin face and the coping edge
    sa, sb = W3(*inset(PLAN, -OFF)[i], 0), W3(*inset(PLAN, -OFF)[j], 0)
    cop.fxyz([Z_(oa, COP_Z0), Z_(ob_, COP_Z0), Z_(sb, COP_Z0), Z_(sa, COP_Z0)], (0, 0, -1), COPING)
obj("R_Coping", cop, "ROOFS")

# three low skylights / curbs (Google top-down: light 2.0 x 0.6 m rectangles along the W half; < 0.3 m, not in lidar)
sk = MBW()
for (uc, vc) in ((-163.0, 87.0), (-162.5, 84.0), (-162.5, 80.5)):
    sk.gbox(uc - 1.0, uc + 1.0, vc - 0.3, vc + 0.3, ROOF_Z - 0.02, ROOF_Z + 0.18, CONC, "SNEW")
    sk.gbox(uc - 0.97, uc + 0.97, vc - 0.27, vc + 0.27, ROOF_Z + 0.18, ROOF_Z + 0.26, COPING, "SNEWT")
# orange hatch / box by the E parapet (top-down, ~0.6 m square)
sk.gbox(-154.85, -154.25, 84.2, 84.8, ROOF_Z - 0.02, ROOF_Z + 0.35, ORANGE, "SNEWT")
obj("R_Skylights", sk, "ROOFS")

# TV aerial: mast from the roof to ~10.35 (lidar 10.25-10.38 over u -159.5..-158.15, v 85.55..87.0; SV: a yagi over
# the N/W part of the roof), a boom along u with 6 elements across, a small base plate. Non-colliding detail.
ae = MBW()
um, vm = -158.8, 86.3
ae.gbox(um - 0.15, um + 0.15, vm - 0.15, vm + 0.15, ROOF_Z - 0.01, ROOF_Z + 0.05, DARK)
ae.bar(W3(um, vm, ROOF_Z + 0.05), W3(um, vm, 10.30), 0.022, COPING)
ae.bar(W3(um - 0.70, vm, 10.25), W3(um + 0.65, vm, 10.25), 0.012, COPING)
for k in range(6):
    uk = um - 0.65 + 1.25 * k / 5
    half = 0.62 - 0.05 * k
    ae.bar(W3(uk, vm - half, 10.25), W3(uk, vm + half, 10.25), 0.006, COPING)
for (du_, dv_) in ((1.1, 0.0), (-0.8, 0.8), (-0.8, -0.8)):                                    # guy wires
    ae.bar(W3(um, vm, 9.3), W3(um + du_, vm + dv_, ROOF_Z + 0.01), 0.004, DARK)
obj("R_Aerial", ae, DETAIL, collide=False)

# small dark vent hood on the W parapet at v ~81.5 (both Spring Way panos: a lump 0.3-0.5 m over the coping)
vh = MBW()
vh.gbox(WW - 0.05, WW + 0.40, 81.30, 81.75, COP_Z1 - 0.01, COP_Z1 + 0.40, DARK, "SNEWT")
obj("R_VentHood", vh, DETAIL, collide=False)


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
            nn = R3m @ p.normal
            ax = max(range(3), key=lambda k: abs(nn[k]))
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    uv[li].uv = (c.x, c.y if nn.z > 0 else -c.y)
                elif ax == 0:
                    uv[li].uv = (c.y if nn.x > 0 else -c.y, c.z)
                else:
                    uv[li].uv = (-c.x if nn.y > 0 else c.x, c.z)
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
for W in walls:
    print("WALL", W.name, "L", round(W.L, 2), "s", round(W.s0, 3), round(W.s1, 3), "grade_min", round(W.grade_min(), 2))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

# 1094 Devon Road (CMU-owned house, 1912; OSM way/27643505): facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/devon_1094.blend \
#       --python blender/reference/devon_1094/src/facades.py
# 1. re-execs massing.py (rebuilds DEVON_1094_MASSING; no verify / save), 2. rebuilds every other child collection of
# DEVON_1094 (FACADE_E / S / W / N, FACADE_GARAGE, ENTRY, ROOFS, TRIM_DETAIL, SIGN_DETAIL), 3. box UVs, 4. lidar
# check, save. Every house wall gets a brick skin 0.10 m proud of its massing face with the openings recessed back to
# the glass, so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Jun 2019, pano jXiAEaDBbpphP9Rr1_IFgw (Devon Rd, head-on, heading 290). Camera solved on the two
#     front wall corners, the SE eave end and the two S chimney tops (residuals <= 2 px): eye (400.72, 15.85, 30.73),
#     heading 291.1, pitch 2, f 637 px on 1536 px. Wall-plane positions below are image rays cut with u 385.65.
#   Street View Jun 2019, pano GVJBzfJLH3aQYmNfn0Y3AA (in front of 1091, heading 320): the SE corner and the front
#     obliquely (brackets, SE downspout); the S wall is behind the trees.
#   Street View Jun 2019, pano -tY8Xc0eMGc_-jVG1U425A (in front of 1085, heading 240): the N wall between the two
#     chimney breasts, the N dormer, the NE downspout and the garage front (white panel door, gable vent).
#   Not seen (ASSUMED, marked below): the S and W walls' openings, the rear wing, the basement windows.
# Frames: G = house grid (massing.py): u ESE (toward Devon Rd; the front faces +u), v NNE, TH = -23.55 deg.
#   GG = garage grid (TH -27.45). Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "devon_1094", "DEVON_1094"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, GG = MS["G"], MS["GG"]
MAIN, EAVE, CURB, RIDGE = MS["MAIN"], MS["EAVE"], MS["CURB"], MS["RIDGE"]
Z_EAVE, Z_SOFF, Z_CURB, Z_RIDGE = MS["Z_EAVE"], MS["Z_SOFF"], MS["Z_CURB"], MS["Z_RIDGE"]
CHIMNEYS, DORMERS, PORT, REAR, GAR = MS["CHIMNEYS"], MS["DORMERS"], MS["PORT"], MS["REAR"], MS["GAR"]
zS, zN, zE, zW = MS["zS"], MS["zN"], MS["zE"], MS["zW"]
Z_BASE = MS["z_base"]
Z_RG = MS["z_rear_ground"]
Z_GG = MS["z_gar_ground"]
DEM = MS["dem"]

UW, UE, VS, VN = MAIN["u0"], MAIN["u1"], MAIN["v0"], MAIN["v1"]        # 374.72 / 385.65 / 16.00 / 28.12

OFF, GW = 0.10, 0.03            # skin / glass plane (w, m outward of the massing wall)
FF = 31.20                      # ground floor: door sill one step over the portico floor (31.05)
G_HEAD = 33.00                  # ground-floor window heads (head-on: both front windows 32.98 / 33.00)
U_SILL, U_HEAD = 34.45, 36.00   # 2nd-floor windows (head-on: sills 34.42 / 34.52, heads just under the soffit)

BRICK, TILE, MEMB, WHITE = "MAT_BrickRed", "MAT_RoofTileRed", "MAT_RoofMembrane", "MAT_TrimWhite"
GLASS, CONC, DARK = "MAT_Glass", "MAT_Concrete", "MAT_TrimDark"


def dem_at(x, y):
    nx, ny, x0, y0, c, z = DEM["nx"], DEM["ny"], DEM["x0"], DEM["y0"], DEM["cell"], DEM["z"]
    fx, fy = (x - x0) / c, (y - y0) / c
    i, j = max(0, min(nx - 2, int(fx))), max(0, min(ny - 2, int(fy)))
    tx, ty = min(1, max(0, fx - i)), min(1, max(0, fy - j))
    a, b = z[j * nx + i], z[j * nx + i + 1]
    cc, d = z[(j + 1) * nx + i], z[(j + 1) * nx + i + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (cc * (1 - tx) + d * tx) * ty


def gz(u, v, g=G):
    return dem_at(*g(u, v))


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


# ------------------------------------------------------------------ materials (shared names / colours; 8 in all)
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
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # chimney caps, steps, foundation stoops (shared value)
mat(DARK, (0.12, 0.10, 0.09), 0.8)                        # wrought-iron door grille, lantern, mail slot (shared value)
assert all(n in bpy.data.materials for n in (BRICK, TILE, MEMB, WHITE))       # massing.py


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
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above."""

    def __init__(s, name, a, b, off=OFF, g=G):
        s.name = name
        s.off = off
        s.p0 = Vector((*g(*a), 0.0))
        s.p1 = Vector((*g(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []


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


# ------------------------------------------------------------------ skin with holes
def skin(W, s0, s1, z0, z1, m=BRICK, w_out=None, w_in=GW):
    """Skin face at w_out over s0..s1, z0..z1 with the wall's holes (a, b, za, zb[, kind]) cut out and revealed back to
    w_in. kind "stepped" (a door) gets no bottom reveal; kind "arch" gets no top reveal (arch() closes the head)."""
    w_out = W.off if w_out is None else w_out
    H = []
    for h in W.holes:
        a, b, za, zb = h[:4]
        kind = h[4] if len(h) > 4 else ""
        if b <= s0 + 1e-4 or a >= s1 - 1e-4 or zb <= z0 + 1e-4 or za >= z1 - 1e-4:
            continue
        H.append((max(a, s0), min(b, s1), max(za, z0), min(zb, z1),
                  [a < s0 - 1e-6, b > s1 + 1e-6, za < z0 - 1e-6 or kind == "stepped", zb > z1 - 1e-6 or kind == "arch"]))
    xs = sorted({s0, s1} | {h[0] for h in H} | {h[1] for h in H})
    for sa, sb in zip(xs, xs[1:]):
        if sb - sa < 1e-5:
            continue
        sm = (sa + sb) / 2
        cuts = sorted((h[2], h[3]) for h in H if h[0] <= sm <= h[1])
        z = z0
        for za, zb in cuts:
            if za - z > 1e-4:
                W.mb.rect_w(sa, sb, z, za, w_out, 1, m)
            z = max(z, zb)
        if z1 - z > 1e-4:
            W.mb.rect_w(sa, sb, z, z1, w_out, 1, m)
    for (a, b, za, zb, clip) in H:
        if not clip[0]:
            W.mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        if not clip[1]:
            W.mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        if not clip[2]:
            W.mb.rect_z(a, b, w_in, w_out, za, 1, m)
        if not clip[3]:
            W.mb.rect_z(a, b, w_in, w_out, zb, -1, m)


def arch_pts(a, b, spring, crown, n=8):
    """points of a (semi-elliptical) arch head from (a, spring) over the crown to (b, spring)"""
    sc, rx, rz = (a + b) / 2, (b - a) / 2, crown - spring
    return [(sc - rx * math.cos(math.pi * k / n), spring + rz * math.sin(math.pi * k / n)) for k in range(n + 1)]


def arch_head(W, a, b, spring, crown, fill=GLASS, n=8, frame=WHITE, reveal=BRICK, archivolt=0.0):
    """closes an "arch" hole (a, b, .., crown): brick spandrels in the skin plane, a brick soffit ring back to the glass,
    the arched glass / panel at GW and a white frame band inside the arch edge"""
    P = arch_pts(a, b, spring, crown, n)
    w_o, w_i = W.off, GW
    for (s0, z0), (s1, z1) in zip(P, P[1:]):                                   # spandrels (two halves)
        W.mb.face([(s0, w_o, z0), (s1, w_o, z1), (s1, w_o, crown), (s0, w_o, crown)], (0, 1, 0), BRICK)
        W.mb.face([(s0, w_i, z0), (s1, w_i, z1), (s1, w_o, z1), (s0, w_o, z0)], (z1 - z0, 0, -(s1 - s0)), reveal)
    W.mb.face([(s, w_i, z) for s, z in P], (0, 1, 0), fill)                   # arched panel / glass
    if archivolt > 0:                                                          # white trim band round the head
        Q = arch_pts(a - archivolt, b + archivolt, spring, crown + archivolt, n)
        for (p0, p1), (q0, q1) in zip(zip(P, P[1:]), zip(Q, Q[1:])):
            W.db.face([(p0[0], w_o + 0.005, p0[1]), (p1[0], w_o + 0.005, p1[1]), (q1[0], w_o + 0.005, q1[1]),
                       (q0[0], w_o + 0.005, q0[1])], (0, 1, 0), frame)
    for (s0, z0), (s1, z1) in zip(P, P[1:]):                                   # frame band
        L = math.hypot(s1 - s0, z1 - z0)
        cx, cz = (a + b) / 2, spring
        m0 = ((s0 + s1) / 2, (z0 + z1) / 2)
        nx, nz = (cx - m0[0]), (cz - m0[1])
        k = 0.05 / max(math.hypot(nx, nz), 1e-6)
        W.db.face([(s0, w_i + 0.035, z0), (s1, w_i + 0.035, z1), (s1 + nx * k, w_i + 0.035, z1 + nz * k),
                   (s0 + nx * k, w_i + 0.035, z0 + nz * k)], (0, 1, 0), frame)


# ------------------------------------------------------------------ openings
def frame(W, a, b, za, zh, splits=(), rails=(), fw=0.06, d0=GW, dep=0.04, m=WHITE):
    """white painted wood window frame with vertical mullions at fractions `splits` and horizontal rails at heights"""
    d1 = d0 + dep
    W.db.box(a, b, d0, d1, zh - fw, zh, m, "FD")
    W.db.box(a, b, d0, d1, za, za + fw, m, "FT")
    W.db.box(a, a + fw, d0, d1, za + fw, zh - fw, m, "FR")
    W.db.box(b - fw, b, d0, d1, za + fw, zh - fw, m, "FL")
    for f in splits:
        x = a + (b - a) * f
        W.db.box(x - 0.03, x + 0.03, d0, d1, za + fw, zh - fw, m, "FLR")
    for z in rails:
        W.db.box(a + fw, b - fw, d0, d1 + 0.01, z - 0.03, z + 0.03, m, "FTD")


def stone_sill(W, a, b, za, ext=0.08, dep=0.06):
    """white stone / painted sill (head-on: a light sill under every front window)"""
    W.mb.box(a - ext, b + ext, GW, W.off + dep, za - 0.10, za, WHITE, "FTDLR")


def window(W, sc, width, za, zh, splits=(), dh=True, transom=None, tsplits=(), sill=True):
    """recessed window: glass at GW, white frame; dh = double-hung meeting rail at mid-height (below the transom)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, GW, 1, GLASS)
    rails = []
    if transom:
        rails.append(transom)
    if dh:
        rails.append((za + (transom or zh)) / 2)
    frame(W, a, b, za, zh, splits, rails)
    for f in tsplits:                                                        # transom muntins (prairie small lights)
        x = a + (b - a) * f
        W.db.box(x - 0.015, x + 0.015, GW, GW + 0.04, transom, zh - 0.06, WHITE, "FLR")
    if sill:
        stone_sill(W, a, b, za)


def arched_window(W, sc, width, za, crown):
    """small round-headed window (head-on: three over the portico, white frames, white-trimmed round heads)"""
    a, b = sc - width / 2, sc + width / 2
    spring = crown - width / 2
    W.holes.append((a, b, za, crown, "arch"))
    W.mb.rect_w(a, b, za, spring, GW, 1, GLASS)
    arch_head(W, a, b, spring, crown, reveal=WHITE, archivolt=0.06)
    frame(W, a, b, za, spring + 0.03, (), ((za + spring) / 2,))
    W.db.box(a, a + 0.06, GW, GW + 0.04, spring, spring + 0.10, WHITE, "FR")
    W.db.box(b - 0.06, b, GW, GW + 0.04, spring, spring + 0.10, WHITE, "FL")


def downspout(W, sc, z0, z1):
    """white downspout (NE / SE views: white pipes at the front corners)"""
    W.db.box(sc - 0.04, sc + 0.04, W.off + 0.02, W.off + 0.10, z0, z1, WHITE, "FTLR")


def brackets(W, ss, z_top=Z_SOFF, out=None):
    """white scroll brackets under the deep soffit (head-on + SE view): a stepped profile 0.12 thick from the wall to
    near the fascia, 0.62 deep at the wall"""
    out = (0.87 if out is None else out)
    prof = [(0.0, z_top), (out, z_top), (out, z_top - 0.12), (out * 0.55, z_top - 0.22), (0.30, z_top - 0.36),
            (0.0, z_top - 0.64)]                                       # convex
    for sc in ss:
        for s in (sc - 0.06, sc + 0.06):
            W.db.face([(s, W.off + w, z) for w, z in prof], (1 if s > sc else -1, 0, 0), WHITE)
        for (w0, z0), (w1, z1) in zip(prof, prof[1:] + prof[:1]):
            if w0 < 1e-6 and w1 < 1e-6:
                continue
            W.db.face([(sc - 0.06, W.off + w0, z0), (sc + 0.06, W.off + w0, z0), (sc + 0.06, W.off + w1, z1),
                       (sc - 0.06, W.off + w1, z1)], _out_n(prof, w0, z0, w1, z1), WHITE)


def _out_n(prof, w0, z0, w1, z1):
    """outward normal (in the w,z plane) of a profile edge: away from the profile centroid"""
    cw = sum(p[0] for p in prof) / len(prof)
    cz = sum(p[1] for p in prof) / len(prof)
    nw, nz = (z1 - z0), -(w1 - w0)
    mw, mz = (w0 + w1) / 2, (z0 + z1) / 2
    if (mw - cw) * nw + (mz - cz) * nz < 0:
        nw, nz = -nw, -nz
    return (0, nw, nz)


def even(a, b, n):
    return [a + (b - a) * k / (n - 1) for k in range(n)]


# ================================================================== E FRONT (Devon Rd, outward +u)
def facade_e():
    w = Wall("E", (UE, VS), (UE, VN))                                   # s = v - VS
    S = lambda v: v - VS
    vc = PORT["vc"]
    # 2nd floor (head-on): two 1-over-1 double-hung windows, symmetric about v 22.0
    for v in (19.17, 24.87):
        window(w, S(v), 1.26, U_SILL, U_HEAD)
    # three small round-headed windows over the portico, on a white band course (head-on: v 20.39-21.07,
    # 21.64-22.36, 22.93-23.59; sills 35.18, crowns 36.12 -> 36.05 under the soffit)
    for v in (vc - 1.27, vc, vc + 1.27):
        arched_window(w, S(v), 0.68, 35.20, 36.04)
    w.mb.box(S(19.90), S(24.10), GW, OFF + 0.07, 34.98, 35.15, WHITE, "FTDLR")      # band course (head-on 34.95-35.2)
    for v in (19.98, vc - 1.905, vc - 0.635, vc + 0.635, vc + 1.905, 24.02):        # corbel blocks under it at the piers
        w.mb.box(S(v) - 0.09, S(v) + 0.09, OFF, OFF + 0.05, 34.80, 34.98, WHITE, "FTDLR")
    # ground floor (head-on): S window v 18.65-19.74 with a prairie transom; N triple window v 24.21-26.77, transom
    # bar 32.58, three lights each split into three small transom lights
    window(w, S(19.20), 1.10, 31.55, G_HEAD, dh=False, transom=32.58, tsplits=(1 / 3, 2 / 3))
    window(w, S(25.49), 2.56, 31.45, G_HEAD, splits=(1 / 3, 2 / 3), dh=False, transom=32.58,
           tsplits=[k / 9 for k in (1, 2, 4, 5, 7, 8)])
    # entrance (head-on): white surround v 21.25-22.75, door with sidelights, arched fanlight (crown 33.38)
    da, db_ = S(vc - 0.75), S(vc + 0.75)
    spring = 32.63
    w.holes.append((da, db_, FF, 33.38, "arch"))
    w.mb.rect_w(da, db_, FF, spring, GW, 1, WHITE)                      # door / sidelight panel backing
    arch_head(w, da, db_, spring, 33.38, fill=GLASS, n=10)
    dl, dr = S(vc - 0.45), S(vc + 0.45)
    w.db.box(dl, dr, GW, GW + 0.03, FF, spring - 0.06, WHITE, "FTLR")                 # door leaf
    w.db.rect_w(dl + 0.12, dr - 0.12, FF + 0.85, spring - 0.25, GW + 0.032, 1, GLASS)  # its big glass light
    for k in range(5):                                                                  # wrought-iron grille over it
        x = dl + 0.12 + (dr - dl - 0.24) * (k + 0.5) / 5
        w.db.box(x - 0.012, x + 0.012, GW + 0.032, GW + 0.045, FF + 0.85, spring - 0.25, DARK, "FLR")
    for z in (FF + 1.25, FF + 1.70):
        w.db.box(dl + 0.12, dr - 0.12, GW + 0.032, GW + 0.045, z - 0.012, z + 0.012, DARK, "FTD")
    for s0, s1 in ((da + 0.06, dl - 0.05), (dr + 0.05, db_ - 0.06)):                    # sidelights over low panels
        w.db.rect_w(s0, s1, FF + 0.55, spring - 0.08, GW + 0.005, 1, GLASS)
    w.db.box(da, db_, GW, GW + 0.04, spring - 0.06, spring, WHITE, "FTD")               # transom bar under the fan
    w.mb.box(da - 0.05, db_ + 0.05, GW, OFF + 0.06, FF - 0.15, FF, WHITE, "FTLR")       # marble threshold
    for k in range(1, 4):                                                               # fan muntins (radial)
        t = math.pi * k / 4
        r = 0.72
        w.db.face([(S(vc) - 0.015, GW + 0.03, spring), (S(vc) + 0.015, GW + 0.03, spring),
                   (S(vc) - r * math.cos(t) + 0.015, GW + 0.03, spring + 0.72 * math.sin(t)),
                   (S(vc) - r * math.cos(t) - 0.015, GW + 0.03, spring + 0.72 * math.sin(t))], (0, 1, 0), WHITE)
    # pilaster surround (white) round the opening
    for s0, s1 in ((da - 0.16, da), (db_, db_ + 0.16)):
        w.mb.box(s0, s1, OFF - 0.01, OFF + 0.04, FF, spring, WHITE, "FTLR")
    skin(w, -OFF, w.L + OFF, Z_BASE, Z_SOFF)
    downspout(w, S(VS) + 0.12, Z_BASE + 0.3, Z_SOFF)                    # SE view: white pipes at the front corners
    downspout(w, S(VN) - 0.12, Z_BASE + 0.3, Z_SOFF)
    # eave brackets (head-on / SE: paired at the corners, ~2.3 m apart between)
    brackets(w, [S(16.30), S(17.60), S(2 * PORT["vc"] - 17.60), S(27.82)])     # head-on: 17.6 m; symmetric
    emit(w, "E")


# ================================================================== S (eave side, behind the trees: openings ASSUMED)
SB = [c for c in CHIMNEYS if c[0] == "M_Chimney_SB"][0][2]          # S breast (u0, u1, v0, v1)


def facade_s():
    w = Wall("S", (UW, VS), (UE, VS))                                    # s = u - UW
    S = lambda u: u - UW
    for u, wd in ((376.20, 1.20), (379.55, 1.10), (384.70, 0.90)):     # ASSUMED: one bay a floor between the stacks
        window(w, S(u), wd, 31.65, G_HEAD)
        window(w, S(u), wd, U_SILL, U_HEAD - 0.05)
    for u in (376.20, 379.55):                                          # ASSUMED basement lights (ground 28.6-29.0)
        g = gz(u, VS - 0.3)
        window(w, S(u), 0.80, g + 0.25, g + 0.70, dh=False, sill=False)
    s_c0, s_c1 = S(SB[0]), S(SB[1])
    for a, b in ((-OFF, s_c0), (s_c1, w.L + OFF)):
        skin(w, a, b, Z_BASE, Z_SOFF)
    downspout(w, w.L - 0.12, Z_BASE + 0.3, Z_SOFF)
    downspout(w, 0.12, Z_BASE + 0.3, Z_SOFF)
    brackets(w, [S(374.97), S(377.30), S(383.40), S(385.40)])
    emit(w, "S")


# ================================================================== N (driveway / garage side)
NB = [c[2] for c in CHIMNEYS if c[0] in ("M_Chimney_NE", "M_Chimney_NW")]          # NE then NW breast


def facade_n():
    w = Wall("N", (UE, VN), (UW, VN))                                    # s = UE - u
    S = lambda u: UE - u
    # NE view (pano in front of 1085): a narrow window a floor between the NE corner and the NE breast, two narrow
    # 2nd-floor windows and a small + a wider ground-floor window between the breasts
    window(w, S(384.60), 0.75, 34.60, 35.95)
    window(w, S(384.60), 0.75, 32.00, G_HEAD, dh=False)
    window(w, S(380.65), 0.70, 34.60, 35.95)
    window(w, S(379.05), 0.70, 34.60, 35.95)
    window(w, S(380.70), 0.60, 32.30, G_HEAD, dh=False)
    window(w, S(378.40), 1.00, 31.60, G_HEAD, splits=(0.5,), dh=False, transom=32.60)
    cuts = sorted((S(b[1]), S(b[0])) for b in NB)
    edges = [-OFF] + [x for c in cuts for x in c] + [w.L + OFF]
    for a, b in zip(edges[0::2], edges[1::2]):
        skin(w, a, b, Z_BASE, Z_SOFF)
    downspout(w, 0.12, Z_BASE + 0.3, Z_SOFF)                            # NE view: white pipe at the NE corner
    downspout(w, w.L - 0.12, Z_BASE + 0.3, Z_SOFF)
    brackets(w, [S(385.40), S(380.10), S(378.10)])                     # NW corner: the breast runs up there
    emit(w, "N")


# ================================================================== W (rear: never seen, ASSUMED) + the rear wing
def facade_w():
    w = Wall("W", (UW, VN), (UW, VS))                                    # s = VN - v
    S = lambda v: VN - v
    R = REAR
    window(w, S(18.30), 1.10, 31.65, G_HEAD)                            # S of the wing: ground + basement
    g = gz(UW - 0.3, 18.30)
    window(w, S(18.30), 0.80, g + 0.25, g + 0.70, dh=False, sill=False)
    for v in (18.30, 22.10, 25.60):                                     # 2nd floor over the wing
        window(w, S(v), 1.10, U_SILL, U_HEAD - 0.05)
    window(w, S(27.55), 0.55, 31.90, G_HEAD, dh=False)                  # N of the wing: small (pantry) window
    sa, sb = S(R["v1"]), S(R["v0"])
    skin(w, -OFF, sa, Z_BASE, Z_SOFF)
    skin(w, sb, w.L + OFF, Z_BASE, Z_SOFF)
    skin(w, sa, sb, R["top"], Z_SOFF)
    downspout(w, 0.12, Z_BASE + 0.3, Z_SOFF)
    downspout(w, w.L - 0.12, Z_BASE + 0.3, Z_SOFF)
    brackets(w, [S(28.00), S(24.0), S(20.30), S(16.25)], out=0.92)
    emit(w, "W")
    # rear wing (one storey, flat roof 33.88; ASSUMED a kitchen / sun room): W face windows, N back door, white
    # fascia band round the flat roof
    zr = R["top"]
    ww = Wall("RW_W", (R["u0"], R["v1"]), (R["u0"], R["v0"]))            # s = v1 - v
    Sw = lambda v: R["v1"] - v
    for v in (21.55, 23.80, 26.05):
        window(ww, Sw(v), 1.35, 31.70, 33.10)
    skin(ww, -OFF, ww.L + OFF, Z_RG, zr - 0.30)
    ww.mb.box(-OFF - 0.05, ww.L + OFF + 0.05, 0.0, OFF + 0.05, zr - 0.30, zr + 0.02, WHITE, "FTDLR")
    emit(ww, "W")
    wn = Wall("RW_N", (R["u1"], R["v1"]), (R["u0"], R["v1"]))            # s = u1 - u
    dc = wn.L / 2 + 0.05
    wn.holes.append((dc - 0.45, dc + 0.45, FF, FF + 2.05, "stepped"))
    wn.mb.rect_w(dc - 0.45, dc + 0.45, FF, FF + 2.05, GW, 1, WHITE)
    wn.db.rect_w(dc - 0.30, dc + 0.30, FF + 1.05, FF + 1.90, GW + 0.005, 1, GLASS)
    frame(wn, dc - 0.45, dc + 0.45, FF, FF + 2.05)
    skin(wn, 0.0, wn.L + OFF, Z_RG, zr - 0.30)
    wn.mb.box(0.0, wn.L, 0.0, OFF + 0.05, zr - 0.30, zr + 0.02, WHITE, "FTDLR")
    emit(wn, "N")
    ws = Wall("RW_S", (R["u0"], R["v0"]), (R["u1"], R["v0"]))            # s = u - u0
    window(ws, ws.L / 2, 0.70, 31.70, 33.10)
    skin(ws, -OFF, ws.L, Z_RG, zr - 0.30)
    ws.mb.box(0.0, ws.L, 0.0, OFF + 0.05, zr - 0.30, zr + 0.02, WHITE, "FTDLR")
    emit(ws, "S")
    return dc


facade_e()
facade_s()
facade_n()
rw_door = facade_w()


# ================================================================== world-space builders (grid G / GG)
def W3(p, g=G):
    x, y = g(p[0], p[1])
    return Vector((x, y, p[2]))


def fxyz(mb, P, N, m, g=G):
    o = W3((0, 0, 0), g)
    mb.face_xyz([W3(p, g) for p in P], tuple(W3(N, g) - o), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD", g=G):
    """box aligned with grid g; sides: S/N/E/W (v0/v1/u1/u0), T top, D bottom"""
    if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
        return
    if "S" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], (0, -1, 0), m, g)
    if "N" in sides: fxyz(mb, [(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)], (0, 1, 0), m, g)
    if "E" in sides: fxyz(mb, [(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], (1, 0, 0), m, g)
    if "W" in sides: fxyz(mb, [(u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)], (-1, 0, 0), m, g)
    if "T" in sides: fxyz(mb, [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], (0, 0, 1), m, g)
    if "D" in sides: fxyz(mb, [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)], (0, 0, -1), m, g)


def bar(mb, p0, p1, r, m, g=G):
    """square bar of half-width r between two grid points (u, v, z)"""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    e1 = d.cross(up).normalized() * r
    e2 = d.cross(e1).normalized() * r
    C = [e1 + e2, e1 - e2, -e1 - e2, -e1 + e2]
    for k in range(4):
        c0, c1 = C[k], C[(k + 1) % 4]
        fxyz(mb, [tuple(a + c0), tuple(b + c0), tuple(b + c1), tuple(a + c1)], tuple((c0 + c1)), m, g)
    fxyz(mb, [tuple(b + c) for c in C], tuple(d), m, g)
    fxyz(mb, [tuple(a + c) for c in C], tuple(-d), m, g)


def cyl(mb, uc, vc, z0, z1, r0, r1, m, n=12, caps=True):
    """vertical n-gon frustum (column shaft) in grid G"""
    P0 = [(uc + r0 * math.cos(2 * math.pi * k / n), vc + r0 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    P1 = [(uc + r1 * math.cos(2 * math.pi * k / n), vc + r1 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for k in range(n):
        k2 = (k + 1) % n
        a = 2 * math.pi * (k + 0.5) / n
        fxyz(mb, [(*P0[k], z0), (*P0[k2], z0), (*P1[k2], z1), (*P1[k], z1)], (math.cos(a), math.sin(a), 0), m)
    if caps:
        fxyz(mb, [(*p, z1) for p in P1], (0, 0, 1), m)
        fxyz(mb, [(*p, z0) for p in P0], (0, 0, -1), m)


ent, ent_d, rf, rd, gar, gar_d = MB(), MB(), MB(), MB(), MB(), MB()

# ================================================================== ENTRY: portico columns, cornice, lantern, steps
P_ = PORT
uc, vc, r = P_["uc"], P_["vc"], P_["r"]
z_fl, z_so = P_["floor"], P_["soffit"]
# head-on: two free Tuscan columns at the front of the half circle and two at its sides by the wall (the rear pair
# reads outside the front pair in the photo)
COLS = [(uc + (r - 0.25) * math.cos(math.radians(a)), vc + (r - 0.25) * math.sin(math.radians(a)))
        for a in (-50, 50)] + [(uc - 0.05, vc - r + 0.25), (uc - 0.05, vc + r - 0.25)]
for (cu, cv) in COLS:
    gbox(ent, cu - 0.19, cu + 0.19, cv - 0.19, cv + 0.19, z_fl, z_fl + 0.12, WHITE, "SNEWT")     # plinth
    cyl(ent, cu, cv, z_fl + 0.12, z_so - 0.20, 0.15, 0.125, WHITE, n=12, caps=False)             # tapered shaft
    cyl(ent, cu, cv, z_so - 0.20, z_so - 0.12, 0.135, 0.16, WHITE, n=12, caps=False)             # echinus
    gbox(ent, cu - 0.19, cu + 0.19, cv - 0.19, cv + 0.19, z_so - 0.12, z_so, WHITE, "SNEWD")     # abacus


def ring(mb, r_out, r_in, z0, z1, m, n=16, back=MAIN["u1"] + OFF):
    """flat ring band following the portico plan (half circle + straight returns to the wall) between radii"""
    def P(rr):
        pts = [(back, vc - rr)]
        for k in range(n + 1):
            a = -math.pi / 2 + math.pi * k / n
            pts.append((uc + rr * math.cos(a), vc + rr * math.sin(a)))
        pts.append((back, vc + rr))
        return pts
    Po, Pi = P(r_out), P(r_in)
    for k in range(len(Po) - 1):
        (u0, v0), (u1, v1) = Po[k], Po[k + 1]
        nrm = (v1 - v0, -(u1 - u0), 0)
        mid = ((u0 + u1) / 2 - uc, (v0 + v1) / 2 - vc)
        if nrm[0] * mid[0] + nrm[1] * mid[1] < 0:
            nrm = (-nrm[0], -nrm[1], 0)
        fxyz(mb, [(u0, v0, z0), (u1, v1, z0), (u1, v1, z1), (u0, v0, z1)], nrm, m)
        (a0, b0), (a1, b1) = Pi[k], Pi[k + 1]
        fxyz(mb, [(u0, v0, z1), (u1, v1, z1), (a1, b1, z1), (a0, b0, z1)], (0, 0, 1), m)
        fxyz(mb, [(u0, v0, z0), (u1, v1, z0), (a1, b1, z0), (a0, b0, z0)], (0, 0, -1), m)


ring(ent_d, r + 0.07, r - 0.05, P_["top"] - 0.14, P_["top"] - 0.02, WHITE)      # cornice lip (head-on)
ring(ent_d, r + 0.03, r - 0.05, z_so + 0.14, z_so + 0.20, WHITE)                # architrave fillet
# house number on the entablature front (head-on: small dark numerals "1094" centred over the door)
sg = MB()
fu = uc + r + 0.012
gbox(sg, fu, fu + 0.012, vc - 0.17, vc + 0.17, 33.98, 34.12, WHITE, "SNEWTD")
ob_ = bpy.data.objects.new("SIGN_1", sg.mesh("SIGN_1"))
coll("SIGN_DETAIL").objects.link(ob_)
ob_["text"] = "1094"
ob_["cm_collide"] = 0
# hanging lantern under the portico ceiling (head-on: a small lantern in front of the fanlight)
# (review #5: hung 0.08 under the ceiling, clear of the sight line from the walk to the fanlight crown)
bar(ent_d, (uc - 0.1, vc, z_so), (uc - 0.1, vc, z_so - 0.07), 0.008, DARK)
gbox(ent_d, uc - 0.21, uc + 0.01, vc - 0.11, vc + 0.11, z_so - 0.40, z_so - 0.08, GLASS, "SNEWD")
gbox(ent_d, uc - 0.23, uc + 0.03, vc - 0.13, vc + 0.13, z_so - 0.10, z_so - 0.06, DARK, "SNEWTD")
# steps straight down the front of the portico to the walk (head-on: concrete, ~0.18 m risers)
g_walk = gz(uc + r + 1.2, vc)
n_s = max(1, round((z_fl - g_walk) / 0.18))
rise = (z_fl - g_walk) / n_s
u_front = uc + r - 0.02
for k in range(1, n_s + 1):
    u0 = u_front + 0.30 * (k - 1) - 0.25
    gbox(ent, u0, u_front + 0.30 * k, vc - 0.85, vc + 0.85, g_walk - 0.30, z_fl - rise * k, CONC, "SNET")
print("PORTICO walk", round(g_walk, 2), "steps", n_s, round(rise, 3))
# rear wing back door stoop (ASSUMED; ground at the wing's N side)
R_ = REAR
g_b = gz(R_["u1"] - 0.8, R_["v1"] + 1.0)
n_b = max(1, round((FF - 0.05 - g_b) / 0.18))
r_b = (FF - 0.05 - g_b) / n_b
du = R_["u1"] - rw_door
gbox(ent, du - 0.65, du + 0.65, R_["v1"] + OFF, R_["v1"] + 1.10, g_b - 0.25, FF - 0.05, CONC, "SNEWT")
for k in range(1, n_b):
    gbox(ent, du - 0.55, du + 0.55, R_["v1"] + 1.10 + 0.28 * (k - 1), R_["v1"] + 1.10 + 0.28 * k, g_b - 0.25,
         FF - 0.05 - r_b * k, CONC, "SNEWT")
print("STOOP yard", round(g_b, 2), "risers", n_b, round(r_b, 3))

# ================================================================== ROOFS
# chimneys: brick corbel course 0.45 under the top, stone cap; a clay pot on the S breast stack (head-on)
for nm, (su0, su1, sv0, sv1, stop), br in CHIMNEYS:
    gbox(rf, su0 - 0.05, su1 + 0.05, sv0 - 0.05, sv1 + 0.05, stop - 0.45, stop - 0.30, BRICK)
    gbox(rf, su0 - 0.03, su1 + 0.03, sv0 - 0.03, sv1 + 0.03, stop - 0.07, stop + 0.01, CONC, "SNEWTD")   # cap top 1 cm over the stack (review #1)
    if nm == "M_Chimney_SB":
        cu_, cv_ = (su0 + su1) / 2, (sv0 + sv1) / 2
        cyl(rd, cu_, cv_, stop + 0.01, stop + 0.22, 0.12, 0.10, CONC, n=8)
# hip caps (roof colour) from the eave corners to the deck curb corners
E_, K_ = EAVE, CURB
for (eu, ev), (ku, kv) in (((E_["u0"], E_["v0"]), (K_["u0"], K_["v0"])), ((E_["u1"], E_["v0"]), (K_["u1"], K_["v0"])),
                           ((E_["u1"], E_["v1"]), (K_["u1"], K_["v1"])), ((E_["u0"], E_["v1"]), (K_["u0"], K_["v1"]))):
    bar(rd, (eu, ev, Z_EAVE + 0.01), (ku, kv, Z_CURB + 0.01), 0.045, TILE)
# deck curb: metal / white coping round the low membrane deck (Google top-down: a light edge)
for (a, b) in (((K_["u0"], K_["v0"]), (K_["u1"], K_["v0"])), ((K_["u1"], K_["v0"]), (K_["u1"], K_["v1"])),
               ((K_["u1"], K_["v1"]), (K_["u0"], K_["v1"])), ((K_["u0"], K_["v1"]), (K_["u0"], K_["v0"]))):
    bar(rd, (*a, Z_CURB), (*b, Z_CURB), 0.04, WHITE)
# K-gutter along all four eaves (white, on the fascia)
gt = 0.12
gbox(rd, E_["u0"] - gt, E_["u1"] + gt, E_["v0"] - gt, E_["v0"], Z_EAVE - 0.16, Z_EAVE - 0.02, WHITE, "SEWTD")
gbox(rd, E_["u0"] - gt, E_["u1"] + gt, E_["v1"], E_["v1"] + gt, Z_EAVE - 0.16, Z_EAVE - 0.02, WHITE, "NEWTD")
gbox(rd, E_["u1"], E_["u1"] + gt, E_["v0"], E_["v1"], Z_EAVE - 0.16, Z_EAVE - 0.02, WHITE, "ETD")
gbox(rd, E_["u0"] - gt, E_["u0"], E_["v0"], E_["v1"], Z_EAVE - 0.16, Z_EAVE - 0.02, WHITE, "WTD")
# rear wing roof: no extra (white membrane on the massing top + the fascia band above)


# dormers: white painted front with a window (NE view: N dormer window in a white face; Google top-down: whitish
# fronts). Front at the wall line, roof plane height at the front from massing.py.
def dormer_front(name, side, t0, t1, top_):
    z_eave = top_ - 0.35
    if side == "S":
        a, b, z0 = (t0, VS), (t1, VS), zS(VS)
    elif side == "N":
        a, b, z0 = (t1, VN), (t0, VN), zN(VN)
    else:
        a, b, z0 = (UW, t1), (UW, t0), zW(UW)
    w = Wall(name, a, b, off=0.0)
    L = w.L
    w.db.box(0.0, L, 0.0, 0.025, z0 - 0.05, z_eave - 0.14, WHITE, "FLR")                 # white face
    w.db.rect_w(0.22, L - 0.22, z0 + 0.12, z_eave - 0.26, 0.026, 1, GLASS)
    frame(w, 0.22, L - 0.22, z0 + 0.12, z_eave - 0.26, (0.5,), (), d0=0.026, dep=0.03)
    emit(w, side)


for nm, sd, t0, t1, tp in DORMERS:
    dormer_front("D" + nm[1:], sd, t0, t1, tp)


# ================================================================== GARAGE (grid GG; front gable faces E / Devon Rd)
A_ = GAR
wg = Wall("GAR_E", (A_["wu1"], A_["wv0"]), (A_["wu1"], A_["wv1"]), off=0.0, g=GG)     # s = v - wv0
Sg = lambda v: v - A_["wv0"]
z_gf = gz(A_["wu1"] + 0.8, 31.80, GG)                                                 # driveway at the door
dv0, dv1, dh = 30.28, 33.33, z_gf + 2.25            # head-on + NE view: door + casing ~65% of the front (review #3)
wg.mb.rect_w(Sg(dv0), Sg(dv1), z_gf, dh, 0.015, 1, WHITE)
for k in range(1, 4):                                                                 # 4 sections
    z = z_gf + (dh - z_gf) * k / 4
    wg.db.box(Sg(dv0) + 0.02, Sg(dv1) - 0.02, 0.015, 0.025, z - 0.012, z + 0.012, CONC, "FTD")
wg.db.box(Sg(dv0) - 0.14, Sg(dv0), 0.0, 0.05, z_gf, dh + 0.14, WHITE, "FTLR")          # white casing
wg.db.box(Sg(dv1), Sg(dv1) + 0.14, 0.0, 0.05, z_gf, dh + 0.14, WHITE, "FTLR")
wg.db.box(Sg(dv0) - 0.14, Sg(dv1) + 0.14, 0.0, 0.05, dh, dh + 0.14, WHITE, "FTDLR")
# gable vent (NE view: square louvre under the apex)
zv = A_["z_ridge"] - 0.95
sv_ = Sg(A_["ridge_v"])
wg.db.box(sv_ - 0.24, sv_ + 0.24, 0.0, 0.03, zv - 0.24, zv + 0.24, WHITE, "FTDLR")
for k in range(5):
    z = zv - 0.16 + 0.08 * k
    wg.db.box(sv_ - 0.19, sv_ + 0.19, 0.03, 0.05, z - 0.015, z + 0.015, WHITE, "FTD")
emit(wg, "GARAGE")
# ASSUMED: one small window on the garage S side facing the house is not seen; none modelled.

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

# Roberts Engineering Hall facades + roofs (CMU Sim, PASS 2). Re-runnable:
#   blender -b blender/roberts_hall.blend --python blender/reference/roberts_hall/src/facades.py
# 1. re-execs massing.py (rebuilds ROBERTS_HALL_MASSING from the lidar numbers, no save), 2. insets the massing faces
# that get a brick skin by D, 3. rebuilds the facade / roof / detail child collections, 4. box-projected UVs,
# triangle report, lidar check, save.
#
# Imagery (reference only, never traced):
#   Street View S Neville St, Mar 2025 (pano across Junction Hollow, headings 82 / 103 / 125, fov 30-45): the whole
#     hollow-side (west) front over the trees. Cream/buff brick, 7 window bays separated by flat brick pilasters, a
#     cast-stone cornice at the terrace line; top row = three windows inside a framed cast-stone surround with
#     terracotta-coloured piers between them; lower rows = three windows per bay, the centre one in a tall recessed
#     strip with light panels between the floors; railing on the terrace; set-back top storey with a continuous
#     ribbon of dark windows under a grey metal roof; the semicircular rotunda drum glazed all round above the
#     terrace (light reflective glass, white coping band), the Hamerschlag tower rising behind it.
#   Google 3D obliques (west h105 at 30-45 m, north h150, south h40): 4 window rows visible below the cornice
#     (lowest hidden by trees at the south), brown membrane strips at the low eaves of the metal roof, brown rotunda
#     roof with a white rim, the glazed atrium with light mullions, plain brick end pavilions with white rooftop units.
# Frame: building grid G as in massing.py (u along -15.5 deg, v 90 deg further). Wall frame (as Scott / TCS): local
# u along p0->p1, w outward (right of p0->p1 seen from above, i.e. outside for CCW rings), z = world Z.
import json
import math

import bpy
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "roberts_hall", "ROBERTS_HALL"
SRC = ROOT + "/blender/reference/roberts_hall/src/"

G = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), G)          # fresh massing (no save)
W = G["W"]
C_, S_ = G["C_"], G["S_"]
U_W, U_SET, U_E, U_EAVE_E, U_HAM, U_HAM_WING = (G[k] for k in ("U_W", "U_SET", "U_E", "U_EAVE_E", "U_HAM", "U_HAM_WING"))
V_N_BAND, V_S_BAND, V_N, V_S, V_S_LEDGE = (G[k] for k in ("V_N_BAND", "V_S_BAND", "V_N", "V_S", "V_S_LEDGE"))
Z_TERRACE, Z_EAVE_W, Z_RIDGE, Z_LEDGE, Z_PAV = (G[k] for k in ("Z_TERRACE", "Z_EAVE_W", "Z_RIDGE", "Z_LEDGE", "Z_PAV"))
V_X_N, V_X_S, V_XE_N, V_XE_S = (G[k] for k in ("V_X_N", "V_X_S", "V_XE_N", "V_XE_S"))
V_AT_N, V_AT_S, V_AT_R, Z_AT_RIDGE, Z_PROW = (G[k] for k in ("V_AT_N", "V_AT_S", "V_AT_R", "Z_AT_RIDGE", "Z_PROW"))
Z_AT_EAVE = G["Z_AT_EAVE"]
U_AT_W, U_TIP = G["U_AT_W"], G["U_TIP"]
ROT_C, ROT_R, Z_ROT = G["ROT_C"], G["ROT_R"], G["Z_ROT"]
PAV_N, PAV_S = G["PAV_N"], G["PAV_S"]
BODY_TOP = G["BODY_TOP"]

D = 0.30                          # massing inset behind the brick skins (= reveal depth)
# Storeys on the hollow side (inferred from the window rows in the S Neville St pano + 3D obliques, ~4.6 m
# floor-to-floor lab floors; no source gives the levels): floors -11.4, -6.8, -2.2, +2.4 under the 7.81 terrace,
# set-back top floor ~7.9.
ROWS = [(-10.5, -8.0), (-5.9, -3.4), (-1.3, 1.2)]     # lower window rows (sill, head)
TOPROW = (3.6, 6.1)                                   # framed top row under the cornice
RIBBON = (8.45, 10.30)                                # set-back storey ribbon windows
STRING = 3.0                                          # string course under the framed row
CORNICE = 7.30                                        # cornice band 7.30 -> 7.81 (+ coping)
WIN = 1.2                                             # window width (lower rows)
COLS = (-2.35, 0.0, 2.35)                             # window columns in a bay (centre = tall strip)
BAY_P, BAY_0, NBAY = 9.9, 6.45, 7                     # bay pitch / first bay centre (from the north end) / count

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def G_of(x, y):
    return x * C_ + y * S_, -x * S_ + y * C_


# ------------------------------------------------------------------ materials
def mat(name, rgb, rough, metal=0.0, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, alpha)
    m.roughness, m.metallic = rough, metal
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except AttributeError:
            m.blend_method = "BLEND"
    return m


mat("MAT_Glass", (0.10, 0.14, 0.18), 0.06, 0.25)               # punched windows (dark, shared values)
mat("MAT_GlassLight", (0.36, 0.47, 0.50), 0.05, 0.35)          # rotunda drum glazing: light, reflective (Street View)
mat("MAT_CastStone", (0.80, 0.77, 0.69), 0.8)                  # cornice, string course, surrounds, base, panels
mat("MAT_MullionDark", (0.15, 0.16, 0.17), 0.35, 0.6)          # window frames
mat("MAT_FrameTerracotta", (0.62, 0.42, 0.27), 0.6, 0.2)       # piers between the framed top-row windows
mat("MAT_WhiteMetal", (0.88, 0.88, 0.86), 0.35, 0.2)           # atrium mullions, rotunda coping band
mat("MAT_RoofBrown", (0.38, 0.30, 0.24), 0.85)                 # brown membrane: terrace, eave strips, rotunda roof
mat("MAT_Louvre", (0.30, 0.31, 0.31), 0.5, 0.4)                # rooftop unit louvres
mat("MAT_DarkBronze", (0.12, 0.10, 0.08), 0.5, 0.4)            # service door
mat("MAT_RailSteel", (0.16, 0.17, 0.18), 0.5, 0.6)             # terrace railing
for n in ("MAT_BuffBrick", "MAT_MetalRoof", "MAT_RoofMembrane", "MAT_AtriumGlass", "MAT_MetalPanel"):
    assert n in bpy.data.materials, n
BRICK, STONE = "MAT_BuffBrick", "MAT_CastStone"


# ------------------------------------------------------------------ mesh builder (wall-local coords)
def V(u, w, z):
    return Vector((u, -w, z))


class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        P = [V(*p) for p in pts]
        N = V(*nrm)
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if u1 - u0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.face([(u0, w1, z0), (u1, w1, z0), (u1, w1, z1), (u0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w0, z1), (u0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(u0, w0, z1), (u1, w0, z1), (u1, w1, z1), (u0, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w1, z0), (u0, w1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def bar(s, a, b, r, m, up=(0, 0, 1)):
        """Square-section bar (4 sides, no caps) between world points a, b (identity wall)."""
        a, b = Vector(a), Vector(b)
        ax = (b - a).normalized()
        upv = Vector(up)
        if abs(ax.dot(upv)) > 0.9:
            upv = Vector((1, 0, 0))
        e1 = ax.cross(upv).normalized()
        e2 = e1.cross(ax).normalized()
        for p, q in ((e1, e2), (e2, -e1), (-e1, -e2), (-e2, e1)):
            P = [a + (p + q) * r, b + (p + q) * r, b + (q - p) * r, a + (q - p) * r]
            n = q
            s.face([(t.x, -t.y, t.z) for t in P], (n.x, -n.y, n.z), m)

    def mesh(s, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in s.v], [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        me.update()
        return me


class Wall:
    def __init__(s, name, p0, p1):
        s.name = name
        s.p0 = Vector((p0[0], p0[1], 0.0))
        s.p1 = Vector((p1[0], p1[1], 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb = MB()

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def ground(s, u0=0.0, u1=None, w=1.2, fn=min):
        u1 = s.L if u1 is None else u1
        n = max(2, int((u1 - u0) / 1.0) + 1)
        return fn(gz(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))


def gwall(name, a, b):
    return Wall(name, W(*a), W(*b))


IDENT = Wall("World", (0.0, 0.0), (1.0, 0.0))  # identity frame for world-coordinate builders

COLLS = {}


def coll(name):
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[TOP].children.link(c)
        COLLS[name] = c
    return COLLS[name]


# wipe previous facade output (everything under TOP except the massing)
for c in list(bpy.data.collections[TOP].children):
    if c.name == f"{TOP}_MASSING":
        continue
    for o in list(c.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

FW, FN, FS, FE = (f"{TOP}_FACADE_WEST", f"{TOP}_FACADE_NORTH", f"{TOP}_FACADE_SOUTH", f"{TOP}_FACADE_EAST")
FR = f"{TOP}_FACADE_ROTUNDA"
RF = f"{TOP}_ROOFS"
DT = f"{TOP}_WINDOW_DETAIL"           # mullions, frames, sills, railing: never collide
RD = f"{TOP}_ROOF_DETAIL"             # standing-seam ribs, atrium mullions: never collide


def emit(wall, mb, suffix, cname):
    if not mb.f:
        return None
    name = f"F_{wall.name}_{suffix}"
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    ob.matrix_world = wall.M
    return ob


# ------------------------------------------------------------------ massing edits
MC = bpy.data.collections[f"{TOP}_MASSING"]
M = {o.name: o for o in MC.objects}


def inset(ob, rules):
    """Move massing vertices that lie on a plan line, in grid coords. rules: list of (test(u, v), du, dv)."""
    for vtx in ob.data.vertices:
        u, v = G_of(vtx.co.x, vtx.co.y)
        for test, du, dv in rules:
            if test(u, v):
                u, v = u + du, v + dv
        vtx.co.x, vtx.co.y = W(u, v)
    ob.data.update()


def on_u(u0, du):
    return (lambda u, v: abs(u - u0) < 0.03, du, 0.0)


def on_v(v0, dv):
    return (lambda u, v: abs(v - v0) < 0.03, 0.0, dv)


inset(M["M_WestBand"], [on_u(U_W, D), on_v(V_N_BAND, -D), on_v(V_S_BAND, D)])
inset(M["M_Body"], [on_u(U_SET, D), on_u(U_E, -D), on_v(V_N, -D), on_v(V_S, D)])   # east eave face: skin set out instead
inset(M["M_LedgeS"], [on_u(U_E, -D), on_v(V_S_LEDGE, D)])
inset(M["M_CrossEast"], [on_v(V_XE_N, -D), on_v(V_XE_S, D)])
inset(M["M_LinkN"], [on_v(-270.9, -D)])
inset(M["M_LinkNPar"], [on_v(-270.9, -D)])


def swap(ob, old, new):
    mats = ob.data.materials
    for i, m in enumerate(mats):
        if m and m.name == old:
            mats[i] = bpy.data.materials[new]


# terrace and rotunda roof read brown in the 3D imagery (membrane / pavers)
swap(M["M_WestBand"], "MAT_RoofMembrane", "MAT_RoofBrown")
swap(M["M_Rotunda"], "MAT_RoofMembrane", "MAT_RoofBrown")
# body: the flat west eave strip (10.75) is a brown membrane band; the 0.6 m ridge-band steps are metal, not brick
body = M["M_Body"].data
if "MAT_RoofBrown" not in [m.name for m in body.materials]:
    body.materials.append(bpy.data.materials["MAT_RoofBrown"])
i_brown = [m.name for m in body.materials].index("MAT_RoofBrown")
for p in body.polygons:
    zs = [body.vertices[i].co.z for i in p.vertices]
    if p.normal.z > 0.99 and abs(min(zs) - Z_EAVE_W) < 0.02 and abs(max(zs) - Z_EAVE_W) < 0.02:
        p.material_index = i_brown
    elif p.normal.z > 0.99 and abs(min(zs) - Z_RIDGE) < 0.02 and abs(max(zs) - Z_RIDGE) < 0.02:
        p.material_index = i_brown           # flat ridge band: brown in the top-down / oblique imagery (review fix)
    elif abs(p.normal.z) < 0.2 and min(zs) > 12.0:
        p.material_index = i_brown           # 0.6 m ridge-band steps: the brown edge bands seen from above


# ------------------------------------------------------------------ brick skin with recessed openings
def skin(mb, ua, ub, z0, z1, holes, m=BRICK, end_caps=(False, False), d=D):
    """Brick skin, outer face at w=0, d thick, rectangular holes (u0,u1,za,zb) with d-deep reveals."""
    H = [h for h in holes if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = ua
        for a, b in cut + [(ub, ub)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, m)
            u = max(u, b)
    for (a, b, za, zb) in H:
        mb.face([(a, 0, za), (a, -d, za), (a, -d, zb), (a, 0, zb)], (1, 0, 0), m)
        mb.face([(b, 0, za), (b, -d, za), (b, -d, zb), (b, 0, zb)], (-1, 0, 0), m)
        mb.face([(a, 0, zb), (b, 0, zb), (b, -d, zb), (a, -d, zb)], (0, 0, -1), m)
        mb.face([(a, 0, za), (b, 0, za), (b, -d, za), (a, -d, za)], (0, 0, 1), STONE)    # cast-stone sill
    if end_caps[0]:
        mb.face([(ua, 0, z0), (ua, -d, z0), (ua, -d, z1), (ua, 0, z1)], (-1, 0, 0), m)
    if end_caps[1]:
        mb.face([(ub, 0, z0), (ub, -d, z0), (ub, -d, z1), (ub, 0, z1)], (1, 0, 0), m)


def window(mb, dmb, h, glass="MAT_Glass", panes=(2, 3), d=D):
    """Glass 0.07 m in front of the reveal back, dark frame + mullions (detail), projecting stone sill."""
    a, b, za, zb = h
    mb.rect_w(a, b, za, zb, -d + 0.07, 1, glass)
    wg = -d + 0.07
    dmb.box(a, b, wg, wg + 0.06, za, za + 0.07, "MAT_MullionDark", "FT")
    dmb.box(a, b, wg, wg + 0.06, zb - 0.07, zb, "MAT_MullionDark", "FD")
    dmb.box(a, a + 0.07, wg, wg + 0.06, za, zb, "MAT_MullionDark", "FR")
    dmb.box(b - 0.07, b, wg, wg + 0.06, za, zb, "MAT_MullionDark", "FL")
    nc, nr = panes
    for k in range(1, nc):
        x = a + (b - a) * k / nc
        dmb.box(x - 0.03, x + 0.03, wg, wg + 0.05, za, zb, "MAT_MullionDark", "FLR")
    for k in range(1, nr):
        z = za + (zb - za) * k / nr
        dmb.box(a, b, wg, wg + 0.05, z - 0.03, z + 0.03, "MAT_MullionDark", "FTD")
    dmb.box(a - 0.06, b + 0.06, -0.02, 0.07, za - 0.08, za, STONE, "FTLR")       # projecting sill


def door(mb, dmb, h, d=D):
    a, b, za, zb = h
    mb.rect_w(a, b, za, zb, -d + 0.06, 1, "MAT_DarkBronze")
    wg = -d + 0.06
    dmb.box((a + b) / 2 - 0.025, (a + b) / 2 + 0.025, wg, wg + 0.04, za, zb - 0.06, "MAT_MullionDark", "FLR")
    dmb.box(a, b, wg, wg + 0.04, zb - 0.06, zb, "MAT_MullionDark", "FD")


def base_course(mb, wall, ua, ub, zbot, hgt=0.9, proj=0.06, step=3.0):
    """Cast-stone water table following the local grade (sloped top), from below grade to grade + hgt."""
    n = max(1, int(math.ceil((ub - ua) / step)))
    xs = [ua + (ub - ua) * k / n for k in range(n + 1)]
    tops = [wall.ground(max(0.0, x - 0.5), min(wall.L, x + 0.5), w=1.2) + hgt for x in xs]
    for x0, x1, t0, t1 in zip(xs, xs[1:], tops, tops[1:]):
        mb.face([(x0, proj, zbot), (x1, proj, zbot), (x1, proj, t1), (x0, proj, t0)], (0, 1, 0), STONE)
        mb.face([(x0, 0.0, t0), (x1, 0.0, t1), (x1, proj, t1), (x0, proj, t0)], (0, 0, 1), STONE)
    mb.face([(ua, 0, zbot), (ua, proj, zbot), (ua, proj, tops[0]), (ua, 0, tops[0])], (-1, 0, 0), STONE)
    mb.face([(ub, 0, zbot), (ub, proj, zbot), (ub, proj, tops[-1]), (ub, 0, tops[-1])], (1, 0, 0), STONE)


def cornice(mb, ua, ub, z0=CORNICE, z1=Z_TERRACE, proj=0.25, ends=(True, True)):
    """Cast-stone cornice band with a thin coping cap that laps 0.3 m back over the roof."""
    sides = "FTD" + ("L" if ends[0] else "") + ("R" if ends[1] else "")
    mb.box(ua - (proj if ends[0] else 0), ub + (proj if ends[1] else 0), -0.02, proj, z0, z1 - 0.10, STONE, sides)
    mb.box(ua - (proj if ends[0] else 0), ub + (proj if ends[1] else 0), -0.35, proj + 0.03, z1 - 0.10, z1, STONE,
           "FTD" + sides[3:])


def lower_holes(wall, cu_list, cols=COLS, rows=ROWS, wid=WIN, clear=0.6, strip=True):
    """Window holes for the lower rows; the centre column becomes one tall strip (windows + light panels).
    Rows whose sill would sit less than `clear` above the local grade are left out."""
    holes, wins, panels = [], [], []
    for cu in cu_list:
        for off in cols:
            a, b = cu + off - wid / 2, cu + off + wid / 2
            if a < 0.3 or b > wall.L - 0.3:
                continue
            g = wall.ground(max(0.0, a - 0.3), min(wall.L, b + 0.3), w=1.5)
            gw = wall.ground(a, b, w=0.4, fn=max)                    # grade right at the wall face
            ok = [r for r in rows if r[0] > g + clear and r[0] > gw + 0.3]
            if not ok:
                continue
            if strip and abs(off) < 1e-6 and len(ok) > 1:
                holes.append((a, b, ok[0][0], ok[-1][1]))
                wins += [(a, b, r[0], r[1]) for r in ok]
                panels += [(a, b, r0[1], r1[0]) for r0, r1 in zip(ok, ok[1:])]
            else:
                for r in ok:
                    holes.append((a, b, r[0], r[1]))
                    wins.append((a, b, r[0], r[1]))
    return holes, wins, panels


# ------------------------------------------------------------------ WEST (hollow) front, north -> south
wW = gwall("W_Front", (U_W, V_N_BAND), (U_W, V_S_BAND))
dW = MB()
zbotW = wW.ground(w=1.5) - 0.8
BAYS = [BAY_0 + BAY_P * k for k in range(NBAY)]
holes, wins, panels = lower_holes(wW, BAYS)
TOP_HALF = 3.0                    # framed top-row group: 3 windows over 6.0 m
for cu in BAYS:
    holes.append((cu - TOP_HALF, cu + TOP_HALF, TOPROW[0], TOPROW[1]))
skin(wW.mb, 0.0, wW.L, zbotW, CORNICE, holes)     # no end returns: the N/S band skins close the corners
wW.mb.rect_w(0.0, wW.L, CORNICE, Z_TERRACE, -0.02, 1, BRICK)      # behind the cornice band
for h in wins:
    window(wW.mb, dW, h)
for (a, b, za, zb) in panels:    # light spandrel panels in the tall centre strips
    wW.mb.rect_w(a, b, za, zb, -D + 0.10, 1, STONE)
    dW.box(a, b, -D + 0.10, -D + 0.16, za, za + 0.06, "MAT_MullionDark", "FT")
# framed top row: glass, terracotta piers between the 3 windows, cast-stone surround + sill ledge + head
PW = 0.70
for cu in BAYS:
    a, b = cu - TOP_HALF, cu + TOP_HALF
    za, zb = TOPROW
    wW.mb.rect_w(a, b, za, zb, -D + 0.07, 1, "MAT_Glass")
    ww = (2 * TOP_HALF - 2 * PW) / 3
    for k in (1, 2):
        x0 = a + k * ww + (k - 1) * PW
        wW.mb.box(x0, x0 + PW, -D + 0.07, -0.10, za, zb, "MAT_FrameTerracotta", "FLR")
    for k in range(3):
        x0 = a + k * (ww + PW)
        dW.box(x0 + ww / 2 - 0.03, x0 + ww / 2 + 0.03, -D + 0.07, -D + 0.12, za, zb, "MAT_MullionDark", "FLR")
        dW.box(x0, x0 + ww, -D + 0.07, -D + 0.12, za + 0.62 * (zb - za) - 0.03, za + 0.62 * (zb - za) + 0.03,
               "MAT_MullionDark", "FTD")
    # surround: 0.35 m cast-stone border standing 0.06 proud, deeper sill ledge, head band
    fr = 0.35
    wW.mb.box(a - fr, a, 0.0, 0.06, za - fr, zb + fr, STONE, "FTDLR")
    wW.mb.box(b, b + fr, 0.0, 0.06, za - fr, zb + fr, STONE, "FTDLR")
    wW.mb.box(a, b, 0.0, 0.06, zb, zb + fr, STONE, "FTD")
    wW.mb.box(a - fr - 0.1, b + fr + 0.1, 0.0, 0.16, za - fr - 0.05, za, STONE, "FTDLR")
# pilasters between the bays and at both corners (flat brick, 0.15 proud), from the base course to the cornice
pil = [(BAY_0 + BAY_P * (k + 0.5)) for k in range(NBAY - 1)]
for x in pil:
    wW.mb.box(x - 0.5, x + 0.5, 0.0, 0.15, zbotW, CORNICE, BRICK, "FLR")
wW.mb.box(0.0, 0.9, 0.0, 0.15, zbotW, CORNICE, BRICK, "FLR")
wW.mb.box(wW.L - 0.9, wW.L, 0.0, 0.15, zbotW, CORNICE, BRICK, "FLR")
# string course under the framed row (stops against the pilasters)
edges = [0.9] + [p for x in pil for p in (x - 0.5, x + 0.5)] + [wW.L - 0.9]
for a, b in zip(edges[0::2], edges[1::2]):
    wW.mb.box(a, b, 0.0, 0.10, STRING - 0.45, STRING - 0.25, STONE, "FTD")
cornice(wW.mb, 0.0, wW.L)
base_course(wW.mb, wW, 0.0, wW.L, zbotW, proj=0.18)
emit(wW, wW.mb, "skin", FW)
emit(wW, dW, "frames", DT)

# terrace railing along the cornice (Street View: thin posts + rail at the terrace edge)
rl = MB()
wR = gwall("W_TerraceRail", (U_W + D + 0.05, V_N_BAND - D), (U_W + D + 0.05, V_S_BAND + D))
xs = [0.1 + 1.8 * k for k in range(int((wR.L - 0.2) / 1.8) + 1)] + [wR.L - 0.1]
for x in xs:
    wR.mb.box(x - 0.025, x + 0.025, -0.025, 0.025, Z_TERRACE + 0.10, Z_TERRACE + 1.07, "MAT_RailSteel", "FBLR")
wR.mb.box(0.0, wR.L, -0.03, 0.03, Z_TERRACE + 1.02, Z_TERRACE + 1.07, "MAT_RailSteel", "FBTD")
wR.mb.box(0.0, wR.L, -0.015, 0.015, Z_TERRACE + 0.55, Z_TERRACE + 0.58, "MAT_RailSteel", "FBTD")
emit(wR, wR.mb, "rail", DT)


# ------------------------------------------------------------------ set-back storey ribbon windows
def ribbon_wall(name, a, b, cname, z0, z1, rib=RIBBON, sp=1.6, eave=None, margin=0.6):
    w = gwall(name, a, b)
    dm = MB()
    ra, rb = margin, w.L - margin
    skin(w.mb, 0.0, w.L, z0, z1, [(ra, rb, rib[0], rib[1])])
    w.mb.rect_w(ra, rb, rib[0], rib[1], -D + 0.07, 1, "MAT_Glass")
    n = max(1, round((rb - ra) / sp))
    wg = -D + 0.07
    for k in range(n + 1):
        x = ra + (rb - ra) * k / n
        dm.box(max(ra, x - 0.05), min(rb, x + 0.05), wg, wg + 0.08, rib[0], rib[1], "MAT_MullionDark", "FLR")
    dm.box(ra, rb, wg, wg + 0.08, rib[0], rib[0] + 0.08, "MAT_MullionDark", "FT")
    dm.box(ra, rb, wg, wg + 0.08, rib[1] - 0.08, rib[1], "MAT_MullionDark", "FD")
    dm.box(ra, rb, wg, wg + 0.06, rib[0] + 0.75 - 0.03, rib[0] + 0.75 + 0.03, "MAT_MullionDark", "FTD")
    dm.box(ra - 0.05, rb + 0.05, -0.02, 0.08, rib[0] - 0.08, rib[0], STONE, "FTLR")
    if eave is not None:          # brown metal fascia under the eave
        w.mb.box(-0.1, w.L + 0.1, -D - 0.05, 0.30, eave - 0.30, eave + 0.02, "MAT_RoofBrown", "FTDLR")
    emit(w, w.mb, "ribbon", cname)
    emit(w, dm, "frames", DT)
    return w


# the rotunda drum cuts the set-back face between v -304.2 and -315.8
dv_rot = math.sqrt(ROT_R ** 2 - (ROT_C[0] - U_SET) ** 2)
ribbon_wall("W_SetbackN", (U_SET, V_N), (U_SET, ROT_C[1] + dv_rot), FW, Z_TERRACE, Z_EAVE_W, eave=Z_EAVE_W)
ribbon_wall("W_SetbackS", (U_SET, ROT_C[1] - dv_rot), (U_SET, V_S), FW, Z_TERRACE, Z_EAVE_W, eave=Z_EAVE_W)


# ------------------------------------------------------------------ rotunda drum: glazed ring above the terrace
rot = MB()
rotd = MB()
SEG = 32
cu, cv = ROT_C
zg0, zg1 = Z_TERRACE + 0.45, 11.5                  # glass band; stone sill below, deep solid light band above
                                                   # (11.5 -> 12.95, review fix: was glazed to 12.20)
for k in range(SEG):
    a0, a1 = 2 * math.pi * k / SEG, 2 * math.pi * (k + 1) / SEG
    p0 = (cu + ROT_R * math.cos(a0), cv + ROT_R * math.sin(a0))
    p1 = (cu + ROT_R * math.cos(a1), cv + ROT_R * math.sin(a1))
    mu, mv = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    if mu > cu + 0.5:                                  # east half: buried in the body / cross block
        continue
    if mu > U_SET and V_X_S < mv < V_X_N:              # inside the cross block (12.85)
        continue
    w = gwall(f"Rot{k:02d}", p0, p1)
    w.mb.rect_w(0.0, w.L, zg0, zg1, 0.02, 1, "MAT_GlassLight")
    w.mb.box(-0.02, w.L + 0.02, 0.0, 0.10, Z_TERRACE - 0.3, zg0, STONE, "FT")                 # stone sill band
    w.mb.box(-0.03, w.L + 0.03, 0.0, 0.12, zg1, Z_ROT + 0.10, "MAT_WhiteMetal", "FT")          # white coping band
    w.mb.box(0.0, w.L, -0.35, 0.12, Z_ROT + 0.10, Z_ROT + 0.14, "MAT_WhiteMetal", "T")
    rotd.box(-0.04, 0.04, 0.02, 0.12, zg0, zg1, "MAT_MullionDark", "FLR")
    rotd.box(0.0, w.L, 0.02, 0.09, zg0 + 1.75, zg0 + 1.81, "MAT_MullionDark", "FTD")
    emit(w, w.mb, "glass", FR)
    emit(w, rotd, "mull", DT)
    rotd = MB()


# ------------------------------------------------------------------ NORTH end
# west band north face (west -> east would face south; walk east -> west so w points north)
wNB = gwall("N_Band", (U_SET + 0.3, V_N_BAND), (U_W, V_N_BAND))
dNB = MB()
zb = wNB.ground(w=1.5) - 0.8
hc, wn, pn = lower_holes(wNB, [wNB.L / 2 - 0.3], cols=(0.0,), strip=True)
hc.append((wNB.L / 2 - 0.3 - 0.75, wNB.L / 2 - 0.3 + 0.75, TOPROW[0], TOPROW[1]))
wn.append(hc[-1])
skin(wNB.mb, 0.0, wNB.L, zb, CORNICE, hc)
wNB.mb.rect_w(0.0, wNB.L, CORNICE, Z_TERRACE, -0.02, 1, BRICK)
for h in wn:
    window(wNB.mb, dNB, h)
for (a, b, za, zb_) in pn:
    wNB.mb.rect_w(a, b, za, zb_, -D + 0.10, 1, STONE)
wNB.mb.box(wNB.L - 0.9, wNB.L, 0.0, 0.15, zb, CORNICE, BRICK, "FL")      # corner pilaster (west end)
wNB.mb.box(0.0, wNB.L - 0.9, 0.0, 0.10, STRING - 0.45, STRING - 0.25, STONE, "FTDL")
cornice(wNB.mb, 0.0, wNB.L, ends=(False, False))
base_course(wNB.mb, wNB, 0.0, wNB.L, zb, proj=0.18)
emit(wNB, wNB.mb, "skin", FN)
emit(wNB, dNB, "frames", DT)

# body north face, exposed between the set-back line and the north pavilion
PAV_W = -66.2
wNb = gwall("N_Body", (PAV_W, V_N), (U_SET, V_N))
dNb = MB()
zb = wNb.ground(w=1.5) - 0.8
hc, wn, pn = lower_holes(wNb, [wNb.L / 2], cols=(-1.6, 1.6), strip=False)
for off in (-1.6, 1.6):
    h = (wNb.L / 2 + off - 0.6, wNb.L / 2 + off + 0.6, TOPROW[0], TOPROW[1])
    hc.append(h)
    wn.append(h)
for off in (-1.6, 1.6):
    h = (wNb.L / 2 + off - 0.9, wNb.L / 2 + off + 0.9, RIBBON[0], RIBBON[1])
    hc.append(h)
    wn.append(h)
skin(wNb.mb, 0.0, wNb.L, zb, Z_EAVE_W, hc)
for h in wn:
    window(wNb.mb, dNb, h)
wNb.mb.box(0.0, wNb.L, 0.0, 0.10, STRING - 0.45, STRING - 0.25, STONE, "FTDLR")
wNb.mb.box(0.0, wNb.L, 0.0, 0.25, CORNICE, Z_TERRACE, STONE, "FTDLR")      # terrace-line band carried round
base_course(wNb.mb, wNb, 0.0, wNb.L, zb)
emit(wNb, wNb.mb, "skin", FN)
emit(wNb, dNb, "frames", DT)

# north link to Hamerschlag's north wing: brick, one window row, cast-stone coping on the parapet
wL = gwall("N_Link", (U_HAM_WING, -270.9), (U_E - 0.4, -270.9))
dL = MB()
zb = wL.ground(w=1.5) - 0.8
hl = [(x - 0.6, x + 0.6, TOPROW[0], TOPROW[1]) for x in (wL.L * 0.25, wL.L * 0.5, wL.L * 0.75)]
skin(wL.mb, 0.0, wL.L, zb, 8.9, hl)
for h in hl:
    window(wL.mb, dL, h)
wL.mb.box(0.0, wL.L, -0.9, 0.08, 8.9, 9.02, STONE, "FTD")
wL.mb.box(0.0, wL.L, 0.0, 0.10, STRING - 0.45, STRING - 0.25, STONE, "FTD")
base_course(wL.mb, wL, 0.0, wL.L, zb)
emit(wL, wL.mb, "skin", FN)
emit(wL, dL, "frames", DT)


# ------------------------------------------------------------------ SOUTH end
wSB = gwall("S_Band", (U_W, V_S_BAND), (U_SET + 0.3, V_S_BAND))
dSB = MB()
zb = wSB.ground(w=1.5) - 0.8
hc, wn, pn = lower_holes(wSB, [wSB.L / 2 + 0.3], cols=(0.0,), strip=True)
hc.append((wSB.L / 2 + 0.3 - 0.75, wSB.L / 2 + 0.3 + 0.75, TOPROW[0], TOPROW[1]))
wn.append(hc[-1])
skin(wSB.mb, 0.0, wSB.L, zb, CORNICE, hc)
wSB.mb.rect_w(0.0, wSB.L, CORNICE, Z_TERRACE, -0.02, 1, BRICK)
for h in wn:
    window(wSB.mb, dSB, h)
for (a, b, za, zb_) in pn:
    wSB.mb.rect_w(a, b, za, zb_, -D + 0.10, 1, STONE)
wSB.mb.box(0.0, 0.9, 0.0, 0.15, zb, CORNICE, BRICK, "FR")
wSB.mb.box(0.9, wSB.L, 0.0, 0.10, STRING - 0.45, STRING - 0.25, STONE, "FTDR")
cornice(wSB.mb, 0.0, wSB.L, ends=(False, False))
base_course(wSB.mb, wSB, 0.0, wSB.L, zb, proj=0.18)
emit(wSB, wSB.mb, "skin", FS)
emit(wSB, dSB, "frames", DT)

# south ledge face (7.86) between the set-back line and the south pavilion
wSL = gwall("S_Ledge", (U_SET + 0.3, V_S_LEDGE), (PAV_W, V_S_LEDGE))
dSL = MB()
zb = wSL.ground(w=1.5) - 0.8
hc, wn, pn = lower_holes(wSL, [wSL.L / 2], cols=(-1.6, 1.6), strip=False)
for off in (-1.6, 1.6):
    h = (wSL.L / 2 + off - 0.6, wSL.L / 2 + off + 0.6, TOPROW[0], TOPROW[1])
    hc.append(h)
    wn.append(h)
skin(wSL.mb, 0.0, wSL.L, zb, Z_LEDGE, hc)
for h in wn:
    window(wSL.mb, dSL, h)
wSL.mb.box(0.0, wSL.L, 0.0, 0.10, STRING - 0.45, STRING - 0.25, STONE, "FTDLR")
wSL.mb.box(0.0, wSL.L, -0.35, 0.25, CORNICE, Z_LEDGE + 0.08, STONE, "FTDLR")
base_course(wSL.mb, wSL, 0.0, wSL.L, zb)
emit(wSL, wSL.mb, "skin", FS)
emit(wSL, dSL, "frames", DT)

# body south face above the ledge: set-back storey ribbon
ribbon_wall("S_Setback", (U_SET, V_S), (PAV_W, V_S), FS, Z_LEDGE, Z_EAVE_W, eave=Z_EAVE_W, margin=0.8)


# ------------------------------------------------------------------ EAST (light well)
def east_wall(name, va, vb, cname):
    """Body east face u = U_E (outward +u, walk south -> north), one window row (the light-well grade is +1..+5)."""
    w = gwall(name, (U_E, va), (U_E, vb))
    dm = MB()
    zb_ = w.ground(w=1.2) - 0.8
    n = int((w.L - 1.0) / 2.35)
    x0 = (w.L - (n - 1) * 2.35) / 2
    hs = []
    for k in range(n):
        x = x0 + 2.35 * k
        g = w.ground(max(0.0, x - 0.9), min(w.L, x + 0.9), w=1.2)
        for r in [TOPROW] + ROWS[::-1]:
            if r[0] > g + 0.6:
                hs.append((x - 0.6, x + 0.6, r[0], r[1]))
    skin(w.mb, 0.0, w.L, zb_, Z_LEDGE, hs)
    for h in hs:
        window(w.mb, dm, h)
    w.mb.box(0.0, w.L, -0.9, 0.08, Z_LEDGE - 0.25, Z_LEDGE + 0.06, STONE, "FTD")    # ledge coping
    emit(w, w.mb, "skin", cname)
    emit(w, dm, "frames", DT)


east_wall("E_BodyN", V_XE_N, V_N, FE)
east_wall("E_BodyS", V_S, V_XE_S, FE)
# top-storey east face at the east eave (u -57.2): ribbon windows, walk south -> north. The massing face is not
# inset (that would flatten the lidar-fitted roof slope), so this skin stands D proud of it instead.
ribbon_wall("E_SetbackN", (U_EAVE_E + D, V_X_N), (U_EAVE_E + D, -276.0), FE, Z_LEDGE, 10.88, eave=10.88)
ribbon_wall("E_SetbackS", (U_EAVE_E + D, -344.6), (U_EAVE_E + D, V_X_S), FE, Z_LEDGE, 10.88, eave=10.88)


# cross wing over the light well: N and S faces
def cross_face(name, a, b):
    w = gwall(name, a, b)
    dm = MB()
    zb_ = w.ground(w=1.2) - 0.8
    hs = []
    for x in (w.L * 0.3, w.L * 0.7):
        hs.append((x - 0.6, x + 0.6, TOPROW[0], TOPROW[1]))
        hs.append((x - 0.6, x + 0.6, 8.6, 10.9))
    skin(w.mb, 0.0, w.L, zb_, Z_RIDGE - 0.4, hs)
    for h in hs:
        window(w.mb, dm, h)
    w.mb.box(-0.05, w.L + 0.05, -0.3, 0.12, Z_RIDGE - 0.4, Z_RIDGE + 0.05, STONE, "FTDLR")
    w.mb.box(0.0, w.L, 0.0, 0.25, CORNICE, Z_TERRACE, STONE, "FTD")
    emit(w, w.mb, "skin", FE)
    emit(w, dm, "frames", DT)


cross_face("E_CrossN", (U_HAM, V_XE_N), (U_E - 0.3, V_XE_N))
cross_face("E_CrossS", (U_E - 0.3, V_XE_S), (U_HAM, V_XE_S))


# ------------------------------------------------------------------ end pavilions (prow plans)
def pavilion(tag, ring, cname, door_face=None):
    """Brick prows: stone coping at the 15.28 roof, terrace-line band, a column of narrow stair windows on the two
    long angled faces. Faces are overlays standing 0.02-0.08 proud of the massing (no inset)."""
    area = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1]
               for i in range(len(ring)))
    rg = ring if area > 0 else ring[::-1]          # CCW so w points outward
    n = len(rg)
    for i in range(n):
        a, b = rg[i], rg[(i + 1) % n]
        w = gwall(f"Pav{tag}{i}", a, b)
        dm = MB()
        # coping all round (laps back over the roof), terrace-line band on the faces outside the body
        w.mb.box(-0.06, w.L + 0.06, -0.35, 0.08, Z_PAV - 0.05, Z_PAV + 0.17, STONE, "FTD")
        if w.L > 4.0:
            zg_ = w.ground(w=1.2)
            w.mb.box(0.0, w.L, 0.0, 0.20, CORNICE, Z_TERRACE, STONE, "FTD")
            w.mb.box(0.0, w.L, 0.0, 0.08, STRING - 0.45, STRING - 0.25, STONE, "FTD")
            xc = w.L / 2
            for (za, zb_) in ROWS + [TOPROW, (8.6, 10.9), (11.9, 14.2)]:
                g = max(w.ground(xc - 1.0, xc + 1.0, w=0.4, fn=max), w.ground(xc - 1.0, xc + 1.0, w=1.2))
                if za < g + 0.6:
                    continue
                w.mb.rect_w(xc - 0.55, xc + 0.55, za, zb_, 0.03, 1, "MAT_Glass")
                dm.box(xc - 0.65, xc + 0.65, 0.0, 0.10, za - 0.12, za, STONE, "FTDLR")
                dm.box(xc - 0.65, xc - 0.55, 0.0, 0.08, za, zb_, "MAT_MullionDark", "FLR")
                dm.box(xc + 0.55, xc + 0.65, 0.0, 0.08, za, zb_, "MAT_MullionDark", "FLR")
                dm.box(xc - 0.65, xc + 0.65, 0.0, 0.08, zb_, zb_ + 0.10, "MAT_MullionDark", "FTD")
                dm.box(xc - 0.55, xc + 0.55, 0.03, 0.07, (za + zb_) / 2 - 0.03, (za + zb_) / 2 + 0.03,
                       "MAT_MullionDark", "FTD")
            if door_face == i:
                # inferred service door near the tip end of the face, at the local grade (not confirmed)
                x1 = w.L - 1.6
                g = round(w.ground(x1 - 1.0, x1 + 1.0, w=1.0), 2)
                w.mb.box(x1 - 1.0, x1 + 1.0, 0.0, 0.03, g, g + 2.4, "MAT_DarkBronze", "F")
                dm.box(x1 - 1.1, x1 + 1.1, 0.0, 0.10, g + 2.4, g + 2.55, STONE, "FTDLR")
                dm.box(x1 - 0.02, x1 + 0.02, 0.03, 0.06, g, g + 2.4, "MAT_MullionDark", "FLR")
                dm.box(x1 - 1.3, x1 + 1.3, 0.0, 1.2, g + 2.8, g + 2.95, "MAT_DarkBronze", "FBTDLR")    # flat canopy
            base = w.ground(w=1.2) - 0.8
            base_course(w.mb, w, 0.0, w.L, base, proj=0.08)
        emit(w, w.mb, "skin", cname)
        emit(w, dm, "frames", DT)


pavilion("N", PAV_N, FN, door_face=4)
pavilion("S", PAV_S, FS)


# ------------------------------------------------------------------ roofs
# rooftop units on the pavilions: louvre bands + coping (white units in the imagery)
for o in MC.objects:
    if not o.name.startswith("M_PavUnit"):
        continue
    xs_ = [v.co for v in o.data.vertices]
    ztop = max(v.z for v in xs_)
    gu = [G_of(v.x, v.y) for v in xs_]
    u0, u1 = min(p[0] for p in gu), max(p[0] for p in gu)
    v0, v1 = min(p[1] for p in gu), max(p[1] for p in gu)
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        w = gwall(f"{o.name}_{i}", a, b)
        w.mb.box(0.15, w.L - 0.15, 0.0, 0.04, Z_PAV + 0.4, min(ztop - 0.3, Z_PAV + 1.2), "MAT_Louvre", "F")
        w.mb.box(-0.02, w.L + 0.02, -0.05, 0.05, ztop - 0.10, ztop + 0.025, "MAT_WhiteMetal", "FT")
        emit(w, w.mb, "trim", RF)

# standing-seam ribs on the two metal slopes of the body (skip the cross block and the pavilions)
rb_ = MB()
WS = [(-72.0, Z_EAVE_W), (-65.9, 12.27)]          # west slope (u, z) low -> high
ES = [(U_EAVE_E, 10.88), (-62.9, 12.32)]  # east slope
v = V_S + 0.4
while v < V_N - 0.4:
    in_x = V_X_S - 0.1 < v < V_X_N + 0.1
    if not in_x:
        for (ua, za), (ub, zb_) in (WS, ES):
            if v > -276.0 and ua > -66.3 and ub > -66.3:
                continue
            rb_.bar((*W(ua, v), za + 0.03), (*W(ub, v), zb_ + 0.03), 0.022, "MAT_MetalRoof")
    v += 0.6
emit(IDENT, rb_, "seams", RD)

# atrium: light mullion grid on the glazed gable and on the flat V prow
at = MB()
z_e, z_r = Z_AT_EAVE, Z_AT_RIDGE
u = U_AT_W
while u <= U_HAM + 1e-6:
    for vv in (V_AT_N, V_AT_S):
        at.bar((*W(u, vv), z_e + 0.01), (*W(u, V_AT_R), z_r + 0.01), 0.03, "MAT_WhiteMetal")
    u += 1.62
for vv, t in ((V_AT_N, 0.0), (V_AT_S, 0.0), (V_AT_N, 0.5), (V_AT_S, 0.5), (V_AT_N, 1.0)):
    vz = vv + (V_AT_R - vv) * t
    zz = z_e + (z_r - z_e) * t + 0.01
    at.bar((*W(U_AT_W, vz), zz), (*W(U_HAM, vz), zz), 0.035 if t in (0.0, 1.0) else 0.03, "MAT_WhiteMetal")
# prow grid: lines parallel to v across the triangle (tip at U_TIP)
u = U_AT_W - 1.6
while u > U_TIP + 0.4:
    f = (u - U_TIP) / (U_AT_W - U_TIP)
    va, vb = V_AT_R + (V_AT_N - V_AT_R) * f, V_AT_R + (V_AT_S - V_AT_R) * f
    at.bar((*W(u, va), Z_PROW + 0.04), (*W(u, vb), Z_PROW + 0.04), 0.03, "MAT_WhiteMetal")
    u -= 1.6
at.bar((*W(U_TIP + 0.3, V_AT_R), Z_PROW + 0.04), (*W(U_AT_W, V_AT_R), Z_PROW + 0.04), 0.03, "MAT_WhiteMetal")
emit(IDENT, at, "atrium", RD)



# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += _all_objs(ch)
    return out


def box_uvs():
    done = set()
    for o in _all_objs(bpy.data.collections[TOP]):
        if o.type != "MESH" or o.data.name in done:
            continue
        me = o.data
        done.add(me.name)
        Mw = o.matrix_world
        R = Mw.to_3x3()
        uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name="UVMap")
        uv = uvl.data
        for p in me.polygons:
            nw = R @ p.normal
            ax = max(range(3), key=lambda k: abs(nw[k]))
            for li in p.loop_indices:
                c = Mw @ me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    uv[li].uv = (c.x, c.y if nw.z > 0 else -c.y)
                elif ax == 0:
                    uv[li].uv = (c.y if nw.x > 0 else -c.y, c.z)
                else:
                    uv[li].uv = (-c.x if nw.y > 0 else c.x, c.z)
    return len(done)


print("UVS", box_uvs())
for c in bpy.data.collections[TOP].children:
    if c.name.endswith("_DETAIL"):
        for o in c.objects:
            o["cm_collide"] = 0

# ------------------------------------------------------------------ report, verify, save
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [bpy.data.collections[TOP]] + list(bpy.data.collections[TOP].children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

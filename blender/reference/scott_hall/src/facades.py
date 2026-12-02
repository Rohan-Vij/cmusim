# Scott Hall facades + roofs (CMU Sim, PASS 2). Re-runnable:
#   blender -b blender/scott_hall.blend --python blender/reference/scott_hall/src/facades.py
# 1. re-execs massing.py (rebuilds SCOTT_HALL_MASSING from the lidar numbers, no save), 2. insets the massing faces
# that get a curtain wall or a brick skin by D, 3. rebuilds the facade / roof / detail child collections,
# 4. box-projected UVs, triangle report, lidar check, save.
#
# Imagery (reference only, never traced):
#   Street View Hamerschlag Dr, Sep 2023 (h170-h250 from the road below the north wall): dark grey brick base and
#     tower with randomly placed thin white accent bars and small staggered punched windows; a grey service door
#     with a short rail on top of the grey ribbed equipment enclosure; the glass box overhangs the base; west of the
#     base the box sits on sloped round white columns over a fenced yard; white soffit; glass reads as a grid of
#     ~1.5 m modules with lighter (fritted) and darker (vision) panels.
#   Street View S Neville St, Mar 2025 (h120): west elevation = light fritted panels with scattered darker vision
#     panels ("pixel" pattern), a continuous vision strip on the top floor at the south end; fanned white columns.
#   Street View Mall plaza, Nov 2017 (h20 / h80 / h330): south curtain wall with large clear panes, a dark
#     indigo spandrel band at every slab, tinted glass fins (blue / amber / green) standing off the wall on the west
#     half; the Mall-level entrance at the east end next to Wean, under a dark band carrying
#     "SHERMAN AND JOYCE BOWIE / SCOTT HALL"; a picket rail along the walkway to Hamerschlag Hall.
# Frame: building grid G as in massing.py (u along -15.5 deg, v 90 deg further). Wall frame (as TCS / Tepper): local
# u along p0->p1, w outward (right of p0->p1 seen from above, i.e. outside for CCW rings), z = world Z.
import json
import math
import random

import bpy
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "scott_hall", "SCOTT_HALL"
SRC = ROOT + "/blender/reference/scott_hall/src/"

G = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), G)          # fresh massing (no save)
W, vs = G["W"], G["v_south"]
U_W, U_WBAY, V_N, U_KINK = G["U_W"], G["U_WBAY"], G["V_N"], G["U_KINK"]
U_T0, U_T1, V_TN, V_TS = G["U_T0"], G["U_T1"], G["V_TN"], G["V_TS"]
U_E1, U_E2, V_EN, V_ES = G["U_E1"], G["U_E2"], G["V_EN"], G["V_ES"]
U_BASE_W, V_BASE_N = G["U_BASE_W"], G["V_BASE_N"]
Z_ROOF, Z_ROOF_W, Z_SOFFIT, Z_TOWER = G["Z_ROOF"], G["Z_ROOF_W"], G["Z_SOFFIT"], G["Z_TOWER"]
PAV, PAV_Z = G["PAV"], G["PAV_Z"]
SIGN2_TEXT = "CLAIRE AND JOHN BERTUCCI\nNANOTECHNOLOGY\nLABORATORY"   # Street View, Mall, Nov 2017
C_, S_ = G["C_"], G["S_"]

D = 0.25                          # massing inset behind curtain walls / brick skins (= reveal depth)
GL = -0.10                        # curtain-wall glass plane (w); mullion caps stand out to +0.04
FLOORS = [4.0, 8.4, 12.8, 17.2, 21.6]   # slab lines of the box (lidar shade/band returns 8.25 / 12.6 / 17.0 / 21.0)
Z_PLAZA = 13.76                   # Mall-level plaza at the south entrance (DEM 13.75-13.79)
Z_WP = Z_ROOF_W + 0.15           # west-bay parapet top (review: lidar along the west-bay edge p50 22.27-22.40)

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


mat("MAT_GlassLight", (0.36, 0.47, 0.50), 0.05, 0.35)          # reflective blue-green vision glass (as TCS)
mat("MAT_Glass", (0.10, 0.14, 0.18), 0.06, 0.25)               # dark punched windows / door glass (shared values)
mat("MAT_SpandrelGlassFrit", (0.66, 0.71, 0.72), 0.25, 0.1)    # light fritted opaque panels (north / west pixel pattern)
mat("MAT_SpandrelGlassIndigo", (0.17, 0.17, 0.30), 0.25, 0.2)  # dark indigo slab bands, south wall
mat("MAT_SpandrelGlassFinBlue", (0.38, 0.58, 0.80), 0.15, 0.1)  # tinted glass fins (south): opaque so they never glow
mat("MAT_SpandrelGlassFinAmber", (0.78, 0.66, 0.32), 0.15, 0.1)
mat("MAT_SpandrelGlassFinGreen", (0.58, 0.74, 0.58), 0.15, 0.1)
mat("MAT_GlassRail", (0.45, 0.56, 0.60), 0.05, 0.2, alpha=0.3)
mat("MAT_MullionSilver", (0.62, 0.64, 0.66), 0.35, 0.7)
mat("MAT_MullionDark", (0.15, 0.16, 0.17), 0.35, 0.6)
mat("MAT_DarkPanel", (0.22, 0.23, 0.24), 0.5, 0.3)
mat("MAT_WhiteMetal", (0.88, 0.88, 0.86), 0.35, 0.2)          # soffit, sloped columns, box fascia
mat("MAT_AccentWhite", (0.86, 0.86, 0.83), 0.6)               # white accent bars in the dark brick
for n in ("MAT_MasonryDark", "MAT_MetalPanel", "MAT_RoofMembrane", "MAT_CurtainGlass", "MAT_Concrete"):
    assert n in bpy.data.materials, n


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
        if "F" in sides: s.face([(u0, w1, z0), (u1, w1, z0), (u1, w1, z1), (u0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w0, z1), (u0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(u0, w0, z1), (u1, w0, z1), (u1, w1, z1), (u0, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w1, z0), (u0, w1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def tube(s, a, b, r, m, seg=10):
        """Round strut between world points a, b (pass world coords; emitted with the identity wall)."""
        a, b = Vector(a), Vector(b)
        ax = (b - a).normalized()
        ref_ = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
        e1 = ax.cross(ref_).normalized()
        e2 = ax.cross(e1)
        ring = [e1 * math.cos(2 * math.pi * k / seg) + e2 * math.sin(2 * math.pi * k / seg) for k in range(seg)]
        for k in range(seg):
            p, q = ring[k], ring[(k + 1) % seg]
            pts = [a + p * r, a + q * r, b + q * r, b + p * r]
            n = (p + q) / 2
            s.face([(t.x, -t.y, t.z) for t in pts], (n.x, -n.y, n.z), m)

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

    def loc(s, ug, vg):
        """Local u of the grid point (ug, vg) projected on this wall."""
        x, y = W(ug, vg)
        return (Vector((x, y, 0.0)) - s.p0).dot(s.t)

    def ground(s, u0=0.0, u1=None, w=1.2, fn=min):
        u1 = s.L if u1 is None else u1
        n = max(2, int((u1 - u0) / 1.0) + 1)
        return fn(gz(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))


def gwall(name, a, b):
    return Wall(name, W(*a), W(*b))


IDENT = Wall("Undercroft", (0.0, 0.0), (1.0, 0.0))  # identity frame for world-coordinate builders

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

FN, FW, FS, FE = (f"{TOP}_FACADE_NORTH", f"{TOP}_FACADE_WEST", f"{TOP}_FACADE_SOUTH", f"{TOP}_FACADE_EAST")
FU, RF = f"{TOP}_FACADE_UNDERCROFT", f"{TOP}_ROOFS"
DT = f"{TOP}_MULLION_DETAIL"          # mullions, fins, accent bars, rails, ledge: never collide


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
    """Move massing vertices that lie on a plan line by D, in grid coords. rules: list of (test(u, v), du, dv)."""
    for vtx in ob.data.vertices:
        u, v = G_of(vtx.co.x, vtx.co.y)
        for test, du, dv in rules:
            if test(u, v):
                u, v = u + du, v + dv
        vtx.co.x, vtx.co.y = W(u, v)
    ob.data.update()


on_north = (lambda u, v: abs(v - V_N) < 0.03, 0.0, -D)
on_west = (lambda u, v: abs(u - U_W) < 0.03, D, 0.0)
on_south = (lambda u, v: abs(v - vs(u)) < 0.03, 0.0, D)
inset(M["M_Box"], [on_north, on_south])
inset(M["M_BoxWest"], [on_north, on_west, on_south])
inset(M["M_Base"], [(lambda u, v: abs(v - V_BASE_N) < 0.03, 0.0, -D), on_south])
inset(M["M_Tower"], [(lambda u, v: abs(v - V_TN) < 0.03, 0.0, -D)])
inset(M["M_East"], [on_south])
# soffit of the lifted box is white (Street View), not concrete
for n in ("M_Box", "M_BoxWest"):
    mats = M[n].data.materials
    for i, m in enumerate(mats):
        if m.name == "MAT_Concrete":
            mats[i] = bpy.data.materials["MAT_WhiteMetal"]


# ------------------------------------------------------------------ curtain walls
def rows_for(z0, z1, split=2):
    """Row edges between z0 and z1: slab lines (FLOORS), each storey split in `split` rows."""
    edges = [z0]
    for k, f in enumerate(FLOORS):
        nxt = FLOORS[k + 1] if k + 1 < len(FLOORS) else 23.0
        for j in range(split):
            z = f + (nxt - f) * j / split
            if z0 + 0.3 < z < z1 - 0.3 and z not in edges:
                edges.append(z)
    edges.append(z1)
    return sorted(set(edges))


def pixel(seed, frac):
    """Deterministic pixel pattern: returns pattern(i, j) -> vision?; clusters of 1-2 panels, never a full row."""
    rnd = random.Random(seed)
    cache = {}

    def f(i, j):
        if (i, j) not in cache:
            left = cache.get((i - 1, j), False)
            p = frac * (0.55 if left and cache.get((i - 2, j), False) else 1.25 if left else 0.85)
            cache[(i, j)] = rnd.random() < p
        return cache[(i, j)]
    return f


def curtain(wall, u0, u1, z0, z1, sp, pat, mb_g, mb_d, vision="MAT_GlassLight", opaque="MAT_SpandrelGlassFrit",
            split=2, bands=False, slab_tr=0.12, first_mullion=True):
    """Glass cells at w=GL (vision or fritted per pat(i, j)), silver mullions / transoms out to w=+0.04 (detail).
    first_mullion=False skips the mullion at u0 (a run continuing another run that already has one there)."""
    n = max(1, round((u1 - u0) / sp))
    zs = rows_for(z0, z1, split)
    xs = [u0 + (u1 - u0) * i / n for i in range(n + 1)]
    for j, (za, zb) in enumerate(zip(zs, zs[1:])):
        for i, (xa, xb) in enumerate(zip(xs, xs[1:])):
            mb_g.rect_w(xa, xb, za, zb, GL, 1, vision if pat is None or pat(i, j) else opaque)
    for x in (xs if first_mullion else xs[1:]):
        mb_d.box(max(u0, x - 0.035), min(u1, x + 0.035), GL, 0.04, z0, z1, "MAT_MullionSilver", "FLR")
    for z in zs[1:-1]:
        h = slab_tr if any(abs(z - f) < 1e-6 for f in FLOORS) else 0.06
        mb_d.box(u0, u1, GL, 0.03, z - h / 2, z + h / 2, "MAT_MullionSilver", "FTD")
    if bands:
        for f in FLOORS[1:]:
            if z0 < f - 0.45 and f + 0.1 < z1:
                mb_g.box(u0, u1, GL, 0.0, f - 0.45, f + 0.1, "MAT_SpandrelGlassIndigo", "FTD")


def coping(mb, u0, u1, z, wback=-D - 0.05):
    mb.box(u0, u1, wback, 0.06, z, z + 0.12, "MAT_MullionSilver", "FBTD")


def fascia(mb, u0, u1, z=Z_SOFFIT):
    """White edge band at the underside of the lifted box."""
    mb.box(u0, u1, -D, 0.05, z - 0.35, z + 0.1, "MAT_WhiteMetal", "FD")


# --- north wall of the box (Hamerschlag Dr): east (tower) -> west
wN = gwall("N_Box", (U_T0, V_N), (U_W, V_N))
dN = MB()
lb = wN.loc(U_BASE_W, V_N)
lwb = wN.loc(U_WBAY, V_N)
pN = pixel(11, 0.42)
curtain(wN, 0.0, lwb, Z_SOFFIT, Z_ROOF, 1.5, pN, wN.mb, dN)
curtain(wN, lwb, wN.L, Z_SOFFIT, Z_WP, 1.5, lambda i, j: pN(i + 1000, j), wN.mb, dN, first_mullion=False)
fascia(wN.mb, 0.0, wN.L)
coping(wN.mb, 0.0, lwb, Z_ROOF)
coping(wN.mb, lwb, wN.L, Z_WP)                 # west bay: low 0.15 m parapet (lidar edge p50 22.27-22.40)
emit(wN, wN.mb, "cw", FN)
emit(wN, dN, "mullions", DT)

# --- exposed 0.75 m step face of M_Box above the west-bay roof (u = U_WBAY, faces west): metal panel + coping
wSt = gwall("WBay_Step", (U_WBAY, V_N - 0.10), (U_WBAY, vs(U_WBAY) + 0.10))
wSt.mb.rect_w(0.0, wSt.L, Z_ROOF_W, Z_ROOF, 0.02, 1, "MAT_MetalPanel")
wSt.mb.box(0.0, wSt.L, -0.25, 0.06, Z_ROOF + 0.01, Z_ROOF + 0.13, "MAT_MullionSilver", "FBTDLR")
emit(wSt, wSt.mb, "panel", RF)

# --- west wall: north -> south
wW = gwall("W_Box", (U_W, V_N), (U_W, vs(U_W)))
dW = MB()
pw = pixel(23, 0.36)
top_strip = wW.L * 0.45                       # south half of the top storey: continuous vision strip (S Neville St)
curtain(wW, 0.0, wW.L, Z_SOFFIT, Z_WP, 1.5,
        lambda i, j: True if (j >= 8 and i * 1.5 >= top_strip) else pw(i, j), wW.mb, dW)
fascia(wW.mb, 0.0, wW.L)
coping(wW.mb, 0.0, wW.L, Z_WP)
dW.box(-0.3, wW.L + 0.3, 0.0, 0.92, 16.92, 17.06, "MAT_MullionSilver", "FBTDLR")     # z 17.0 ledge (lidar to -69.0)
emit(wW, wW.mb, "cw", FW)
emit(wW, dW, "mullions", DT)

# --- south wall, west run (U_W -> kink): box glass from the soffit; under it the glazed base from u -52.6
wS1 = gwall("S1_Box", (U_W, vs(U_W)), (U_KINK, vs(U_KINK)))
dS1 = MB()
lbs = wS1.loc(U_BASE_W, vs(U_BASE_W))
lws = wS1.loc(U_WBAY, vs(U_WBAY))
curtain(wS1, 0.0, lws, Z_SOFFIT, Z_WP, 3.0, None, wS1.mb, dS1, bands=True)
curtain(wS1, lws, wS1.L, Z_SOFFIT, Z_ROOF, 3.0, None, wS1.mb, dS1, bands=True, first_mullion=False)
curtain(wS1, lbs, wS1.L, -3.0, Z_SOFFIT, 3.0, None, wS1.mb, dS1, split=1)        # glazed base (lower court)
wS1.mb.box(lbs, wS1.L, GL, 0.0, Z_SOFFIT - 0.45, Z_SOFFIT + 0.1, "MAT_SpandrelGlassIndigo", "FTD")
fascia(wS1.mb, 0.0, lbs)
coping(wS1.mb, 0.0, lws, Z_WP)
coping(wS1.mb, lws, wS1.L, Z_ROOF)
# tinted glass fins standing off the whole south wall (blue / amber / green), one storey each, staggered and turned
# ~30 deg in plan (Street View, Mall plaza, Nov 2017: fins along the whole south wall right up to the entrance)
FINS = ["MAT_SpandrelGlassFinBlue", "MAT_SpandrelGlassFinAmber", "MAT_SpandrelGlassFinGreen", "MAT_SpandrelGlassFinBlue"]


def fin(mb, x, zb, zt, m, ang=30.0, depth=0.54, t=0.04, w0=0.04):
    """Glass fin rooted at (x, w0), turned `ang` deg in plan from the wall normal (wall-local coords)."""
    a = math.radians(ang)
    du, dw = math.sin(a), math.cos(a)            # fin direction
    nu, nw = dw * t / 2, -du * t / 2             # half-thickness offset
    p0, p1 = (x, w0), (x + du * depth, w0 + dw * depth)
    c = [(p0[0] + nu, p0[1] + nw), (p1[0] + nu, p1[1] + nw), (p1[0] - nu, p1[1] - nw), (p0[0] - nu, p0[1] - nw)]
    for i in range(4):
        (ua, wa), (ub, wb) = c[i], c[(i + 1) % 4]
        mu, mw = (ua + ub) / 2 - x - du * depth / 2, (wa + wb) / 2 - w0 - dw * depth / 2
        mb.face([(ua, wa, zb), (ub, wb, zb), (ub, wb, zt), (ua, wa, zt)], (mu, mw, 0), m)
    mb.face([(u, w, zt) for u, w in c], (0, 0, 1), m)
    mb.face([(u, w, zb) for u, w in c], (0, 0, -1), m)


rnd = random.Random(7)
for k, f in enumerate(FLOORS):
    zt = FLOORS[k + 1] - 0.5 if k + 1 < len(FLOORS) else 22.6
    x = 1.5 + (k % 2) * 1.5
    while x < wS1.L - 0.5:
        if rnd.random() < 0.7:
            zt_ = min(zt, Z_WP - 0.2) if x < lws else zt
            fin(dS1, x, f + 0.15, zt_, FINS[rnd.randrange(len(FINS))])
        x += 3.0
emit(wS1, wS1.mb, "cw", FS)
emit(wS1, dS1, "mullions", DT)

# --- south wall, east run (kink -> E2): box glass, then the 2-storey Mall-level lobby of the east block
wS2 = gwall("S2", (U_KINK, vs(U_KINK)), (U_E2, vs(U_E2)))
dS2 = MB()
# below the plaza (13.76) the run is only exposed under the walkway (u -33.2..-30.6, DEM 13.4-13.8 elsewhere)
lgap = wS2.loc(-30.6, vs(-30.6))
curtain(wS2, 0.0, lgap, 0.0, Z_PLAZA, 3.0, None, wS2.mb, dS2, bands=True)
curtain(wS2, 0.0, wS2.L, Z_PLAZA, Z_ROOF, 3.0, None, wS2.mb, dS2, bands=True)
coping(wS2.mb, 0.0, wS2.L, Z_ROOF)
# entrance: glass door pair at the east end, white jamb panel against Wean, sign on the dark band above
ud0, ud1 = wS2.loc(-20.9, vs(-20.9)), wS2.loc(-19.1, vs(-19.1))
us0, us1 = wS2.loc(-22.2, vs(-22.2)), wS2.loc(-19.2, vs(-19.2))
# staggered tinted fins on the lobby run too, from the plaza up, stopping 1 m short of the door / sign
rnd = random.Random(17)
for k, (zb, zt) in enumerate(((Z_PLAZA + 0.2, FLOORS[3] - 0.5), (FLOORS[3] + 0.15, FLOORS[4] - 0.5),
                              (FLOORS[4] + 0.15, 22.6))):
    x = 1.5 + (k % 2) * 1.5
    while x < min(ud0, us0) - 1.0:
        if rnd.random() < 0.7:
            fin(dS2, x, zb, zt, FINS[rnd.randrange(len(FINS))])
        x += 3.0
zg = Z_PLAZA
wS2.mb.box(ud1 + 0.05, wS2.L - 0.01, -0.05, 0.12, zg - 0.3, 22.9, "MAT_WhiteMetal", "FTLR")    # white jamb / corner panel
wS2.mb.box(ud0 - 0.1, ud1 + 0.05, -0.02, 0.10, zg + 2.75, zg + 2.95, "MAT_MullionDark", "FTD")
for x in (ud0, (ud0 + ud1) / 2, ud1):
    wS2.mb.box(x - 0.06, x + 0.06, -0.02, 0.10, zg, zg + 2.75, "MAT_MullionDark", "FLR")
wS2.mb.rect_w(ud0, ud1, zg, zg + 2.75, 0.0, 1, "MAT_Glass")
wS2.mb.box(ud0 + 0.15, ud1 - 0.15, 0.0, 0.08, zg + 1.0, zg + 1.05, "MAT_MullionSilver", "FTD")   # push bars
wS2.mb.box(ud0 - 0.6, ud1 + 0.05, 0.0, 0.55, zg + 2.95, zg + 3.1, "MAT_MullionDark", "FBTDLR")  # slim door hood
emit(wS2, wS2.mb, "cw", FS)
emit(wS2, dS2, "mullions", DT)
sg = Wall("SIGN", wS2.xy(0.0), wS2.xy(wS2.L))
sg.mb.box(us0, us1, 0.05, 0.13, 16.95, 17.5, "MAT_DarkPanel")      # directly over the entrance, above the hood
sign = emit(sg, sg.mb, "x", FS)
sign.name = sign.data.name = "SIGN_1"
sign["text"] = "SHERMAN AND JOYCE BOWIE\nSCOTT HALL"


# ------------------------------------------------------------------ brick: skins with recessed openings + accent bars
def skin(mb, ua, ub, z0, z1, holes, m, end_caps=(False, False)):
    """Brick skin, outer face at w=0, D thick, rectangular holes (u0,u1,za,zb) with D-deep reveals."""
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
        mb.face([(a, 0, za), (a, -D, za), (a, -D, zb), (a, 0, zb)], (1, 0, 0), m)
        mb.face([(b, 0, za), (b, -D, za), (b, -D, zb), (b, 0, zb)], (-1, 0, 0), m)
        mb.face([(a, 0, zb), (b, 0, zb), (b, -D, zb), (a, -D, zb)], (0, 0, -1), m)
        mb.face([(a, 0, za), (b, 0, za), (b, -D, za), (a, -D, za)], (0, 0, 1), m)
    if end_caps[0]:
        mb.face([(ua, 0, z0), (ua, -D, z0), (ua, -D, z1), (ua, 0, z1)], (-1, 0, 0), m)
    if end_caps[1]:
        mb.face([(ub, 0, z0), (ub, -D, z0), (ub, -D, z1), (ub, 0, z1)], (1, 0, 0), m)


def window(mb, h, glass="MAT_Glass"):
    a, b, za, zb = h
    mb.rect_w(a, b, za, zb, -D + 0.07, 1, glass)
    mb.box(a, b, -D + 0.07, -D + 0.12, za, za + 0.05, "MAT_MullionDark", "FT")
    mb.box(a, b, -D + 0.07, -D + 0.12, zb - 0.05, zb, "MAT_MullionDark", "FD")
    mb.box(a - 0.04, b + 0.04, -0.02, 0.05, za - 0.06, za, "MAT_MullionSilver", "FTLR")      # metal sill


def door(mb, h):
    a, b, za, zb = h
    mb.rect_w(a, b, za, zb, -D + 0.06, 1, "MAT_MetalPanel")
    mb.box(a, b, -D + 0.06, -D + 0.10, zb - 0.06, zb, "MAT_MullionDark", "FD")
    mb.box((a + b) / 2 - 0.02, (a + b) / 2 + 0.02, -D + 0.06, -D + 0.09, za, zb - 0.06, "MAT_MullionDark", "FLR")


def bars(mb, ua, ub, z0, z1, holes, seed, w0=0.0, density=0.55):
    """Thin white accent bars (Street View: random lengths, horizontal, a few per metre of height)."""
    rnd = random.Random(seed)
    z = z0 + 0.5 + rnd.random() * 0.4
    while z < z1 - 0.4:
        for _ in range(2):
            if rnd.random() < density:
                ln = 0.7 + rnd.random() * 1.9
                a = ua + 0.2 + rnd.random() * max(0.1, ub - ua - ln - 0.4)
                b = min(ub - 0.2, a + ln)
                if b - a > 0.3 and not any(a < h[1] + 0.3 and b > h[0] - 0.3 and z < h[3] + 0.3 and z + 0.1 > h[2] - 0.3
                                           for h in holes):
                    mb.box(a, b, w0, w0 + 0.018, z, z + 0.09, "MAT_AccentWhite", "FTDLR")
        z += 0.55 + rnd.random() * 0.75


# tower north (Hamerschlag Dr): T1 -> T0, small staggered punched windows
wT = gwall("N_Tower", (U_T1, V_TN), (U_T0, V_TN))
dT = MB()
zt0 = wT.ground(w=2.0) - 0.6
TW = [(-3.6, 1.3), (0.6, 4.9), (4.8, 2.6), (9.2, 5.6), (13.6, 1.6), (18.0, 4.2), (22.4, 2.2), (25.9, 5.3)]
holes_t = [(u, u + 0.9, z, z + 0.8) for z, u in TW if z > zt0 + 0.8]
skin(wT.mb, 0.0, wT.L, zt0, Z_TOWER, holes_t, "MAT_MasonryDark", (True, True))
for h in holes_t:
    window(wT.mb, h)
wT.mb.box(-0.05, wT.L + 0.05, -D - 0.05, 0.06, Z_TOWER, Z_TOWER + 0.12, "MAT_MullionSilver", "FBTDLR")
bars(dT, 0.0, wT.L, zt0 + 1.0, Z_TOWER - 0.3, holes_t, 101)
emit(wT, wT.mb, "skin", FN)
emit(wT, dT, "bars", DT)

# base north (under the glass, 0.42 m behind it): T0 -> U_BASE_W; service door under the canopy, onto the
# enclosure roof (rail), and a second door at the yard level at the west end
wB = gwall("N_Base", (U_T0, V_BASE_N), (U_BASE_W, V_BASE_N))
dB = MB()
zb0 = wB.ground(w=2.0) - 0.6
ua, ub = wB.loc(-42.3, V_BASE_N), wB.loc(-40.9, V_BASE_N)
uc, ud = wB.loc(-52.0, V_BASE_N), wB.loc(-50.2, V_BASE_N)
zyw = wB.ground(wB.loc(-51.5, V_BASE_N) - 1, wB.loc(-51.5, V_BASE_N) + 1, w=1.5)
holes_b = [(min(ua, ub), max(ua, ub), -8.1, -5.75), (min(uc, ud), max(uc, ud), zyw, zyw + 3.0)]
skin(wB.mb, 0.0, wB.L, zb0, Z_SOFFIT, holes_b, "MAT_MasonryDark", (False, True))
for h in holes_b:
    door(wB.mb, h)
bars(dB, 0.0, wB.L, zb0 + 1.5, Z_SOFFIT - 0.3, holes_b, 202)
# rail on the enclosure roof in front of the door (u -46.4 .. -36.0, 1.6 m out)
r0, r1 = sorted((wB.loc(-46.4, V_BASE_N), wB.loc(-36.0, V_BASE_N)))
for x in [r0 + k * 1.6 for k in range(int((r1 - r0) / 1.6) + 1)] + [r1]:
    dB.box(x - 0.03, x + 0.03, 1.57, 1.63, -8.1, -7.03, "MAT_MullionSilver", "FBLR")
dB.box(r0, r1, 1.56, 1.64, -7.08, -7.02, "MAT_MullionSilver", "FBTD")
dB.box(r0, r1, 1.58, 1.62, -7.6, -7.56, "MAT_MullionSilver", "FBTD")
emit(wB, wB.mb, "skin", FN)
emit(wB, dB, "bars", DT)

# base west face (behind the columns) and the remaining brick faces: accent bars only (no openings seen)
BR = [
    ("W_Base", (U_BASE_W, V_BASE_N), (U_BASE_W, vs(U_BASE_W)), None, Z_SOFFIT - 0.3, FW),
    ("N_East", (U_E1, V_EN), (U_T1, V_EN), None, Z_ROOF - 0.3, FN),
    ("E_Bump", (U_E1, V_ES), (U_E1, V_EN), None, Z_ROOF - 0.3, FE),
    ("S_Bump", (U_E2, V_ES), (U_E1, V_ES), Z_PLAZA, Z_ROOF - 0.3, FE),
    ("E_East", (U_E2, vs(U_E2)), (U_E2, V_ES), Z_PLAZA, Z_ROOF - 0.3, FE),
    ("W_TowerTop", (U_T0, V_TN - D), (U_T0, V_TS), Z_ROOF + 0.3, Z_TOWER - 0.3, RF),
    ("S_TowerTop", (U_T0, V_TS), (U_T1, V_TS), Z_ROOF + 0.3, Z_TOWER - 0.3, RF),
    ("E_TowerTop", (U_T1, V_TS), (U_T1, V_TN - D), Z_ROOF + 0.3, Z_TOWER - 0.3, RF),
]
for k, (nm, a, b, z0, z1, cn) in enumerate(BR):
    w = gwall(nm, a, b)
    if z0 is None:
        z0 = w.ground(w=1.5) + 0.3
    bars(w.mb, 0.0, w.L, z0, z1, [], 300 + k)
    if nm.endswith("TowerTop"):
        w.mb.box(-0.05, w.L + 0.05, -0.3, 0.06, Z_TOWER, Z_TOWER + 0.12, "MAT_MullionSilver", "FBTD")
    if nm in ("N_East", "E_Bump", "S_Bump", "E_East"):
        w.mb.box(-0.05, w.L + 0.05, -0.3, 0.06, Z_ROOF, Z_ROOF + 0.12, "MAT_MullionSilver", "FBTD")
    emit(w, w.mb, "bars", DT)


# ------------------------------------------------------------------ undercroft: sloped white columns
uc_mb = MB()
FEET = [(-60.6, -251.5), (-60.6, -242.0), (-60.6, -232.5)]
for k, (fu, fv) in enumerate(FEET):
    fx, fy = W(fu, fv)
    zf = gz(fx, fy) - 0.3
    tops = [(-66.6, fv - 3.2), (-66.6, fv + 3.2), (-54.0, fv + (1.5 if k != 1 else -1.5))]
    for tu, tv in tops:
        tx, ty = W(tu, tv)
        uc_mb.tube((fx, fy, zf), (tx, ty, Z_SOFFIT + 0.05), 0.26, "MAT_WhiteMetal")
    uc_mb.tube((fx, fy, zf - 0.5), (fx, fy, zf + 0.5), 0.55, "MAT_Concrete", seg=10)      # footing collar
emit(IDENT, uc_mb, "columns", FU)


# ------------------------------------------------------------------ walkway to Hamerschlag Hall: picket rails
# Only the light-well (west) side has a rail (Street View); east of the deck the ground is already the plaza.
# Posts and handrail are detail; the glass infill is its own collidable object so the 10 m drop is guarded.
for nm, uu in (("Bridge_W", -33.05),):
    w = gwall(nm, (uu, -274.5), (uu, vs(uu) + 0.3))
    for x in [0.05 + 1.5 * k for k in range(int((w.L - 0.1) / 1.5) + 1)] + [w.L - 0.05]:
        w.mb.box(x - 0.03, x + 0.03, -0.18, -0.12, 13.85, 14.92, "MAT_MullionSilver", "FBLR")
    w.mb.box(0, w.L, -0.19, -0.11, 14.87, 14.92, "MAT_MullionSilver", "FBTD")
    emit(w, w.mb, "rail", DT)
    g_ = MB()
    g_.box(0, w.L, -0.165, -0.135, 13.85, 14.85, "MAT_GlassRail", "FBLR")
    emit(w, g_, "guard", FS)


# ------------------------------------------------------------------ Bertucci entry pavilion: mullions, fascia, door
pu0, pu1, pv0, pv1 = PAV
corner = {"SW": (pu0, pv0), "SE": (pu1, pv0), "NE": (pu1, pv1), "NW": (pu0, pv1)}
for nm, k0, k1 in (("Pav_S", "SW", "SE"), ("Pav_E", "SE", "NE"), ("Pav_N", "NE", "NW"), ("Pav_W", "NW", "SW")):
    w = gwall(nm, corner[k0], corner[k1])
    za, zb = PAV_Z[k0], PAV_Z[k1]
    top = lambda x: za + (zb - za) * x / w.L
    zg_ = w.ground(w=1.0) - 0.3
    n = max(1, round(w.L / 1.5))
    for i in range(n + 1):
        x = w.L * i / n
        w.mb.box(max(0, x - 0.04), min(w.L, x + 0.04), 0.0, 0.10, zg_, top(x) - 0.3, "MAT_MullionSilver", "FLR")
    w.mb.face([(0, 0.12, top(0) - 0.45), (w.L, 0.12, top(w.L) - 0.45), (w.L, 0.12, top(w.L) + 0.05),
               (0, 0.12, top(0) + 0.05)], (0, 1, 0), "MAT_MetalPanel")                          # roof fascia
    if nm != "Pav_N":
        w.mb.box(0, w.L, 0.0, 0.08, Z_PLAZA + 2.9, Z_PLAZA + 3.0, "MAT_MullionSilver", "FTD")
    else:
        # double glass door at the east end of the N face (Street View, Nov 2017), sill on the local DEM
        xc = w.loc(-21.3, pv1)
        zs_ = round(gz(*w.xy(xc, 1.0)), 2)
        m0 = xc - 0.9
        w.mb.box(0, w.L, 0.0, 0.08, zs_ + 2.9, zs_ + 3.0, "MAT_MullionSilver", "FTD")       # door-head band
        for x in (m0, m0 + 0.9, m0 + 1.8):
            w.mb.box(x - 0.05, x + 0.05, 0.0, 0.12, zs_, zs_ + 2.7, "MAT_MullionDark", "FLR")
        w.mb.box(m0, m0 + 1.8, 0.0, 0.12, zs_ + 2.7, zs_ + 2.82, "MAT_MullionDark", "FTD")
        # steel-framed glass canopy over the door, just above the head band, rising ~0.25 m to its outer edge
        OH, c1 = 1.3, xc + 1.3
        zc = lambda w_: zs_ + 3.15 + 0.25 * w_ / OH
        w.mb.face([(0, 0.12, zc(0.12)), (c1, 0.12, zc(0.12)), (c1, OH, zc(OH)), (0, OH, zc(OH))], (0, 0, 1),
                  "MAT_GlassRail")
        w.mb.face([(0, 0.12, zc(0.12) - 0.03), (c1, 0.12, zc(0.12) - 0.03), (c1, OH, zc(OH) - 0.03),
                   (0, OH, zc(OH) - 0.03)], (0, 0, -1), "MAT_GlassRail")
        w.mb.box(0, c1, OH, OH + 0.08, zc(OH) - 0.16, zc(OH) + 0.03, "MAT_MullionDark", "FBTDLR")   # edge beam
        for x in (0.03, c1 - 0.03):                                                                # side rafters
            w.mb.face([(x - 0.03, 0.12, zc(0.12) - 0.15), (x - 0.03, OH, zc(OH) - 0.15),
                       (x - 0.03, OH, zc(OH) - 0.03), (x - 0.03, 0.12, zc(0.12) - 0.03)], (-1, 0, 0), "MAT_MullionDark")
            w.mb.face([(x + 0.03, 0.12, zc(0.12) - 0.15), (x + 0.03, OH, zc(OH) - 0.15),
                       (x + 0.03, OH, zc(OH) - 0.03), (x + 0.03, 0.12, zc(0.12) - 0.03)], (1, 0, 0), "MAT_MullionDark")
            w.mb.face([(x - 0.03, 0.12, zc(0.12) - 0.15), (x + 0.03, 0.12, zc(0.12) - 0.15),
                       (x + 0.03, OH, zc(OH) - 0.15), (x - 0.03, OH, zc(OH) - 0.15)], (0, 0, -1), "MAT_MullionDark")
        # "CLAIRE AND JOHN BERTUCCI / NANOTECHNOLOGY / LABORATORY" on the glass above the canopy (Street View)
        s2 = Wall("SIGN2", w.xy(0.0), w.xy(w.L))
        s2.mb.box(0.3, c1, 0.13, 0.19, zs_ + 3.55, zs_ + 4.45, "MAT_DarkPanel")
        sign2 = emit(s2, s2.mb, "x", FS)
        sign2.name = sign2.data.name = "SIGN_2"
        sign2["text"] = SIGN2_TEXT
    emit(w, w.mb, "mullions", DT)


# ------------------------------------------------------------------ roofs: screen louvres, coping on rooftop boxes
rf = MB()
for o in MC.objects:
    if not (o.name.startswith("M_Screen") or o.name.startswith("M_Equip") or o.name == "M_Penthouse"):
        continue
    xs = [v.co for v in o.data.vertices]
    ztop = max(v.z for v in xs)
    gu = [G_of(v.x, v.y) for v in xs]
    u0, u1 = min(p[0] for p in gu), max(p[0] for p in gu)
    v0, v1 = min(p[1] for p in gu), max(p[1] for p in gu)
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        w = gwall(f"{o.name}_{i}", a, b)
        zb_ = Z_TOWER if o.name == "M_Penthouse" else Z_ROOF
        if o.name.startswith("M_Screen"):
            nrib = int(w.L / 0.3)
            for r in range(1, nrib):
                x = w.L * r / nrib
                w.mb.box(x - 0.03, x + 0.03, 0.0, 0.05, zb_ + 0.2, ztop - 0.12, "MAT_MetalPanel", "FLR")
        else:
            w.mb.box(0.15, w.L - 0.15, 0.0, 0.04, zb_ + 0.4, min(ztop - 0.25, zb_ + 1.6), "MAT_DarkPanel", "F")  # louvre
        w.mb.box(-0.02, w.L + 0.02, -0.05, 0.05, ztop - 0.10, ztop + 0.025, "MAT_MullionSilver", "FT")
        emit(w, w.mb, "trim", DT)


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

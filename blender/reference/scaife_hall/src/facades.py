# Scaife Hall (new, KieranTimberlake 2023) facades + roofs for CMU Sim. Re-runnable:
#   blender -b blender/scaife_hall.blend --python blender/reference/scaife_hall/src/facades.py
# 1. re-execs massing.py (rebuilds SCAIFE_HALL_MASSING from the lidar lines, no verify / save),
# 2. rebuilds every other child collection of SCAIFE_HALL (facades, roofs, detail), 3. box UVs, 4. lidar check, save.
#
# Imagery (Street View Nov 2024 at 4829 Frew St h10 / h300 and 4807 Frew St h345; Google 3D obliques from S, SSE, W):
#   Bar south:  12 bays of flat champagne pilasters (~0.7 m) with a window column between; L2 tall window 13.0-17.0,
#               champagne spandrel 17.0-18.1, L3 window 18.1-20.7, panel 20.7-21.4, recessed top panel to the thin
#               overhanging roof slab at 22.3; a wide solid pilaster at the east corner. Ground storey set back and dark:
#               wood cladding + café glazing at the west, the open portal, black brick east of it.
#   Tower east: SE corner zone of solid champagne panels; 2-storey unitized curtain wall (blue-grey glass, slim mullions,
#               floor shades) over a glazed ground storey; top storey of champagne fins with glass between.
#   Tower south:west part = narrow punched windows over dark panels between champagne pilasters; east part = solid
#               folded champagne panels; ground band with a 3-pane window and "Carnegie Mellon University / SCAIFE HALL";
#               black brick base.
#   Tower west: champagne pilasters + narrow windows (4 storeys) over ~10.8 m of black brick with 2 rows of lab windows.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, th = -15.8 deg.
# Wall frame (as TCS Hall): s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "scaife_hall", "SCAIFE_HALL"
SRC = ROOT + "/blender/reference/scaife_hall/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
T_W, T_E, T_S, T_N = MS["T_W"], MS["T_E"], MS["T_S"], MS["T_N"]
B_W, B_E, B_S, B_N_W, B_N_E = MS["B_W"], MS["B_E"], MS["B_S"], MS["B_N_W"], MS["B_N_E"]
P_W, P_N, P_RAIL_E = MS["P_W"], MS["P_N"], MS["P_RAIL_E"]
PORT_W, PORT_E, R = MS["PORT_W"], MS["PORT_E"], MS["GF_RECESS"]
Y_E, Y_N = MS["Y_E"], MS["Y_N"]
INS, GF_W_E, CAFE = MS["INS"], MS["GF_W_E"], MS["CAFE"]
CAV = INS + 0.02                                   # closing faces reach this far behind the measured lines
Z_PLAZA, Z_RAIL, Z_SOFFIT, Z_BAR, Z_TOWER, Z_TPAR = 8.10, 9.20, 12.40, 22.30, 26.45, 27.70
TF = (8.10, 12.40, 17.60, 22.00)                   # tower floors above the plaza (4 storeys)
LVL_B, LVL_A = -2.70, 2.70                         # plinth floors (Junction Hollow side)
BN = (B_N_W + B_N_E) / 2 - R                       # recessed north line of the bar's ground storey

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


_tc, _ts = math.cos(math.radians(MS["TH"])), math.sin(math.radians(MS["TH"]))


def grade(x, y):
    """Finished grade for plaza-level doors (review fix 1): the plinth roof is the 8.10 plaza slab; elsewhere the DEM,
    never below the 8.0 courtyard / plaza paving."""
    u, v = x * _tc + y * _ts, -x * _ts + y * _tc
    if P_W - 0.05 <= u <= T_E + 0.05 and T_N - 0.35 <= v <= P_N + 0.05:
        return Z_PLAZA
    return max(gz(x, y), 8.0)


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
    return m


CH = "MAT_AluminiumChampagne"     # champagne anodised aluminium panels, pilasters, fins (massing colour)
mat(CH, (0.80, 0.76, 0.67), 0.5, 0.2)       # review fix 12: warm near-white matte (was metallic 0.6)
mat("MAT_DarkBrick", (0.07, 0.07, 0.075), 0.85)                 # black brick (plinth, bar ground storey)
mat("MAT_Glass", (0.10, 0.14, 0.18), 0.08, 0.25)                # punched / bar windows (dark blue-grey)
mat("MAT_GlassLight", (0.34, 0.45, 0.50), 0.06, 0.3)            # tower curtain wall (blue-grey reflective)
mat("MAT_GlassDark", (0.09, 0.11, 0.13), 0.06, 0.3)             # entrance doors
mat("MAT_SpandrelGlass", (0.17, 0.19, 0.21), 0.2, 0.2)          # opaque curtain-wall spandrel band
mat("MAT_MullionSilver", (0.62, 0.62, 0.60), 0.35, 0.7)         # curtain wall / storefront frames
mat("MAT_DarkPanel", (0.22, 0.23, 0.24), 0.5, 0.3)              # dark grey panels under the punched windows
mat("MAT_WoodCladding", (0.55, 0.37, 0.20), 0.7)                # café wall under the bar (warm timber)
mat("MAT_Louvre", (0.30, 0.31, 0.31), 0.6, 0.3)
mat("MAT_Concrete", (0.66, 0.65, 0.62), 0.9)
mat("MAT_MetalPanel", (0.70, 0.71, 0.72), 0.4, 0.6)
mat("MAT_GreenRoof", (0.20, 0.18, 0.15), 0.95)                    # review fix 11: browner sedum field
assert "MAT_RoofMembrane" in bpy.data.materials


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

    def cyl(s, u, w, r, z0, z1, m, seg=10):
        pts = [(u + r * math.cos(2 * math.pi * i / seg), w + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            a, b = pts[i], pts[(i + 1) % seg]
            mid = ((a[0] + b[0]) / 2 - u, (a[1] + b[1]) / 2 - w)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)
        s.face([(p[0], p[1], z1) for p in pts], (0, 0, 1), m)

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
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above."""

    def __init__(s, name, a, b):
        s.name = name
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade, non-colliding detail

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def ground(s, u0=0.0, u1=None, w=1.5, fn=min):
        u1 = s.L if u1 is None else u1
        n = max(2, int((u1 - u0) / 1.0) + 1)
        return fn(gz(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))

    def grade(s, u0, u1, w=1.5):
        n = max(2, int((u1 - u0) / 0.5) + 1)
        return max(grade(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))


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


DETAIL = "FIN_DETAIL"


def emit(wall, side):
    for mb, cname, suf in ((wall.mb, f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M


# ------------------------------------------------------------------ elements
def skin(mb, s0, s1, z0, z1, holes, m, d, caps=(False, False), top=False, bot=None, capw=0.0):
    """Panel / brick skin: outer face at w=d over the massing face (w=0), rectangular holes (s0,s1,za,zb) with
    reveals back to w=0 (the caller puts glass / dark panels in them)."""
    H = [(max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)) for h in holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, d, 1, m)
            u = max(u, b)
    for (a, b, za, zb) in H:
        if a > s0 + 1e-4:
            mb.face([(a, 0, za), (a, d, za), (a, d, zb), (a, 0, zb)], (1, 0, 0), m)
        if b < s1 - 1e-4:
            mb.face([(b, 0, za), (b, d, za), (b, d, zb), (b, 0, zb)], (-1, 0, 0), m)
        if zb < z1 - 1e-4:
            mb.face([(a, 0, zb), (b, 0, zb), (b, d, zb), (a, d, zb)], (0, 0, -1), m)
        if za > z0 + 1e-4:
            mb.face([(a, 0, za), (b, 0, za), (b, d, za), (a, d, za)], (0, 0, 1), m)
    if top:                                       # closes the cavity behind the skin (cores sit INS back)
        mb.box(s0, s1, -CAV, d, z1 - 0.01, z1, m, "T")
    if bot is not None:                           # soffit of a skin standing proud of the one below (from w = bot)
        mb.box(s0, s1, bot, d, z0, z0 + 0.01, m, "D")
    if caps[0]:
        mb.face([(s0, -capw, z0), (s0, d, z0), (s0, d, z1), (s0, -capw, z1)], (-1, 0, 0), m)
    if caps[1]:
        mb.face([(s1, -capw, z0), (s1, d, z0), (s1, d, z1), (s1, -capw, z1)], (1, 0, 0), m)


def punched(wall, cols, floors, W, sill, head, panel=0.0, glass="MAT_Glass", ground_w=1.5, min_above=0.3):
    """Holes for punched windows centred on `cols` (s), one per floor; optional dark panel `panel` m tall under the
    glass. Windows whose sill is below grade + min_above are skipped (slope / buried plinth)."""
    holes = []
    for f in floors:
        for c in cols:
            a, b = c - W / 2, c + W / 2
            za, zb = f + sill - panel, f + head
            if za < wall.ground(a, b, w=ground_w, fn=max) + min_above:
                continue
            holes.append((a, b, za, zb))
            if panel:
                wall.mb.rect_w(a, b, za, za + panel, 0.04, 1, "MAT_DarkPanel")
            wall.mb.rect_w(a, b, za + panel, zb, 0.03, 1, glass)
            wall.db.box(a, b, 0.0, 0.10, za + panel - 0.03, za + panel + 0.03, "MAT_MullionSilver", "FT")   # sill frame
            if W > 1.2:
                wall.db.box((a + b) / 2 - 0.03, (a + b) / 2 + 0.03, 0.03, 0.09, za + panel, zb, "MAT_MullionSilver", "FLR")
    return holes


def coping(mb, s0, s1, w0, w1, z, m=CH):
    mb.box(s0, s1, w0, w1, z, z + 0.08, m, "FBTDLR")


def storefront(wall, s0, s1, z0, z1, sp=1.5, doors=(), w=0.05, gm="MAT_Glass", frame="MAT_MullionSilver",
               door_z=None, back=None):
    """Ground-storey glazing: glass at w, mullions every ~sp, head / sill frames, door pairs (s centre) of 1.9 m in
    dark glass with push bars. z0 is the glass bottom (run it 0.1-0.2 m below grade); door_z(s) gives each door's
    sill (default z0). The glass is cut around the doors (no stacked planes). back: jambs at both ends run from
    w = -back to the frame face, closing the gap to the core behind."""
    cuts = []
    for c in doors:
        dz = door_z(c) if door_z else z0
        cuts.append((c - 0.95, c + 0.95, dz))
    u = s0
    for a, b, dz in sorted(cuts) + [(s1, s1, z0)]:
        wall.mb.rect_w(u, a, z0, z1, w, 1, gm)
        if b > a:
            wall.mb.rect_w(a, b, dz + 2.55, z1, w, 1, gm)        # transom light over the door
            wall.mb.rect_w(a, b, z0, dz, w, 1, gm)                # below the sill (under grade)
        u = b
    if back is not None:
        for a, b in ((s0, s0 + 0.08), (s1 - 0.08, s1)):
            wall.mb.box(a, b, -back, w + 0.14, z0, z1, frame, "FLRT")
    n = max(1, round((s1 - s0) / sp))
    for i in range(n + 1):
        x = s0 + (s1 - s0) * i / n
        wall.db.box(max(s0, x - 0.04), min(s1, x + 0.04), w, w + 0.14, z0, z1, frame, "FLR")
    wall.db.box(s0, s1, w, w + 0.14, z0, z0 + 0.12, frame, "FT")
    wall.db.box(s0, s1, w, w + 0.14, z1 - 0.12, z1, frame, "FD")
    for a, b, dz in cuts:
        c = (a + b) / 2
        wall.mb.rect_w(a, b, dz, dz + 2.4, w, 1, "MAT_GlassDark")
        wall.mb.box(a - 0.06, b + 0.06, w, w + 0.16, dz + 2.4, dz + 2.55, frame, "FTD")
        for x in (a, c, b):
            wall.db.box(x - 0.05, x + 0.05, w, w + 0.16, dz, dz + 2.4, frame, "FLR")
        wall.db.box(a + 0.1, b - 0.1, w + 0.10, w + 0.16, dz + 1.0, dz + 1.06, frame, "FTD")


def curtain_wall(wall, s0, s1, z0, z1, sp=1.5, trans=(), shades=(), spand=None, gm="MAT_GlassLight", g=0.05,
                 fin=None):
    """Unitized curtain wall: glass plane at w=g, mullions every ~sp (w g..0.25), transoms, an optional opaque
    spandrel band (za, zb) in the glass plane, and horizontal sunshades (z, depth) at the floor lines.
    fin=(width, depth): champagne vertical fins instead of the silver mullions."""
    wall.mb.rect_w(s0, s1, z0, spand[0] if spand else z1, g, 1, gm)
    if spand:
        wall.mb.rect_w(s0, s1, spand[0], spand[1], g, 1, "MAT_SpandrelGlass")
    n = max(1, round((s1 - s0) / sp))
    for i in range(n + 1):
        x = s0 + (s1 - s0) * i / n
        if fin:
            wall.db.box(max(s0, x - fin[0] / 2), min(s1, x + fin[0] / 2), g, fin[1], z0, z1, CH, "FLRT")
        else:
            wall.db.box(max(s0, x - 0.035), min(s1, x + 0.035), g, 0.25, z0, z1, "MAT_MullionSilver", "FLR")
    for t in trans:
        if any(abs(t - z) < 0.1 for z, _ in shades):
            continue                              # the shade at this floor line already covers the transom
        wall.db.box(s0, s1, g, g + 0.12, t - 0.04, t + 0.04, "MAT_MullionSilver", "FTD")
    for z, dep in shades:
        wall.db.box(s0, s1, 0.0, dep, z - 0.05, z + 0.05, CH, "FTDLR")


def fins(wall, s0, s1, z0, z1, sp=1.2, dep=0.45, fw=0.12, gm="MAT_GlassLight"):
    """Top-storey band: glass at the massing face with champagne vertical fins every ~sp."""
    wall.mb.rect_w(s0, s1, z0, z1, 0.04, 1, gm)
    n = max(1, round((s1 - s0) / sp))
    for i in range(n + 1):
        x = s0 + (s1 - s0) * i / n
        wall.db.box(max(s0, x - fw / 2), min(s1, x + fw / 2), 0.0, dep, z0, z1, CH, "FLRTD")


# ------------------------------------------------------------------ bar: bay modules (linked data + Array)
PW, DP, DN, WG = 0.70, 0.40, 0.15, 0.03        # pilaster width, pilaster depth, panel depth, glass plane


def bar_bay(P, solid=False):
    key = f"FM_BarBay_{'solid' if solid else 'win'}_{P:.3f}"
    me = bpy.data.meshes.get(key)
    if me is not None:
        return me
    mb = MB()
    z0, z1 = Z_SOFFIT, Z_BAR
    mb.box(0, PW, 0, DP, z0, z1, CH, "FLRD")                          # pilaster
    if solid:
        mb.rect_w(PW, P, z0, z1, DN, 1, CH)
        mb.box(PW, P, DN - 0.02, DN, 17.30, 17.34, "MAT_DarkPanel", "F")  # panel joint at the floor line
    else:
        mid = (PW + P) / 2
        mb.box(PW, P, 0, DN, z0, 13.0, CH, "FTD")                     # L2 sill panel
        mb.rect_w(PW, P, 13.0, 17.0, WG, 1, "MAT_Glass")
        mb.box(PW, P, 0, DN, 17.0, 18.1, CH, "FTD")                   # spandrel at the L3 floor line
        mb.rect_w(PW, P, 18.1, 20.7, WG, 1, "MAT_Glass")
        mb.box(PW, P, 0, DN, 20.7, 21.4, CH, "FTD")
        mb.rect_w(PW, P, 21.4, z1, 0.06, 1, CH)                       # recessed top panel under the roof slab
        for za, zb in ((13.0, 17.0), (18.1, 20.7)):
            mb.box(mid - 0.03, mid + 0.03, WG, 0.09, za, zb, "MAT_MullionSilver", "FLR")
    return mb.mesh(key)


def bar_face(wall, side, n, end_w=(PW, PW), solid=False, ext=(0.0, 0.0)):
    """n bays between a start pilaster and a closing pilaster end_w[1] wide; ext extends the end pilasters past
    the wall ends (to wrap convex corners)."""
    P = (wall.L - end_w[1]) / n
    ob = bpy.data.objects.new(f"F_{wall.name}_bays", bar_bay(P, solid))
    coll(f"FACADE_{side}").objects.link(ob)
    ob.matrix_world = wall.M
    a = ob.modifiers.new("Array", "ARRAY")
    a.count = n
    a.use_relative_offset = False
    a.use_constant_offset = True
    a.constant_offset_displace = (P, 0, 0)
    mb = wall.mb
    mb.box(wall.L - end_w[1], wall.L + ext[1], 0, DP, Z_SOFFIT, Z_BAR, CH, "FLRD")   # closing pilaster
    if ext[0]:
        mb.box(-ext[0], 0, 0, DP, Z_SOFFIT, Z_BAR, CH, "FLD")
    mb.box(-ext[0], wall.L + ext[1], -CAV, 0.25, Z_SOFFIT - 0.30, Z_SOFFIT, CH, "FDLRB")  # slab edge, closes the cavity
    return P


def roof_slab(wall, s0, s1, dep=0.9):
    """Thin flat roof slab overhanging the bar faces (22.30-22.62)."""
    wall.mb.box(s0, s1, -CAV - 0.05, dep, Z_BAR, Z_BAR + 0.32, CH, "FTDLRB")


def sawtooth(wall, s0, s1, z0, z1, n, proud=0.40):
    """Angled (sawtooth) champagne rainscreen panels on the skin face (w = D): n modules, each a triangular prism
    rising from the skin at its start to `proud` at its end, then a return face. Non-colliding detail."""
    m = (s1 - s0) / n
    for k in range(n):
        a, b = s0 + k * m, s0 + (k + 1) * m
        wall.db.face([(a, D, z0), (b, D + proud, z0), (b, D + proud, z1), (a, D, z1)], (-proud, m, 0), CH)
        wall.db.face([(b, D, z0), (b, D + proud, z0), (b, D + proud, z1), (b, D, z1)], (1, 0, 0), CH)
        wall.db.face([(a, D, z1), (b, D, z1), (b, D + proud, z1)], (0, 0, 1), CH)
        wall.db.face([(a, D, z0), (b, D, z0), (b, D + proud, z0)], (0, 0, -1), CH)


def ledges(wall, s0, s1, zs=(12.4, 17.6, 22.0), dep=0.25, h=0.15):
    """Thin dark bronze ledges at the tower's floor lines, standing on the skin face (non-colliding)."""
    for z in zs:
        wall.db.box(s0, s1, D, D + dep, z, z + h, "MAT_DarkPanel", "FTDLR")


# ================================================================== BAR
# south (Frew St courtyard): u T_E -> B_E
CONN = 2.6                     # glazed connector bay between the tower's E face and the first pilaster (review fix 9)
w = Wall("Bar_S", (T_E + CONN, B_S), (B_E, B_S))
bar_face(w, "SOUTH", 11, end_w=(PW, 1.40), ext=(0, DP))
roof_slab(w, -CONN, w.L + 0.9)
w.mb.rect_w(-CONN + 0.26, 0, Z_SOFFIT, Z_BAR, 0.0, 1, "MAT_Glass")   # starts past the tower E mullions             # full-height glass, 0.4 m behind the fins
w.mb.box(-CONN, 0, -CAV, 0.25, Z_SOFFIT - 0.30, Z_SOFFIT, CH, "FDLB")   # slab edge under it
w.db.box(-CONN / 2 - 0.04, -CONN / 2 + 0.04, 0.0, 0.14, Z_SOFFIT, Z_BAR, "MAT_MullionSilver", "FLR")
w.db.box(-CONN, 0, 0.0, 0.12, 17.56, 17.64, "MAT_MullionSilver", "FTD")
emit(w, "SOUTH")
# north (plaza): u B_E -> B_W along the drifting edge
w = Wall("Bar_N", (B_E, B_N_E), (B_W, B_N_W))
bar_face(w, "NORTH", 16, ext=(DP, DP))
roof_slab(w, -0.9, w.L + 0.9)
emit(w, "NORTH")
# west end (over the plaza, against the tower's north face)
w = Wall("Bar_W", (B_W, B_N_W), (B_W, T_N))
bar_face(w, "WEST", 4)
roof_slab(w, -0.9, w.L)
emit(w, "WEST")
# east end (Porter Hall side): solid champagne panels
w = Wall("Bar_E", (B_E, B_S), (B_E, B_N_E))
bar_face(w, "EAST", 6, solid=True)
roof_slab(w, -0.9, w.L + 0.9)
emit(w, "EAST")

# ---- ground storey under the bar (set back 1 m; the massing is black brick). Storefront glass stands SW = 0.25 m
# proud of the brick core with jambs and a head band closing the gap (review fix 3). Door sills sit on finished grade
# (`grade`: 8.10 on the plinth roof, else max(DEM, 8.0); review fix 1); glass runs 0.15 m below it.
SW_ = 0.25
HEAD = Z_SOFFIT - 0.35


def gf_storefront(w, s0, s1, z1=HEAD, doors=(), head=True, gm="MAT_Glass"):
    g0 = w.grade(s0, s1) - 0.15
    storefront(w, s0, s1, g0, z1, doors=doors, w=SW_, gm=gm, back=0.0,
               door_z=lambda c: round(w.grade(c - 0.95, c + 0.95), 2))
    if head:
        w.mb.box(s0 - 0.08, s1 + 0.08, 0, SW_ + 0.17, z1, Z_SOFFIT if z1 > Z_SOFFIT - 0.5 else z1 + 0.15,
                 "MAT_DarkPanel", "FDLRT")


# south lobby line (u -54.4..-50): timber at the tower, café shopfront with its door; the rest of the bar's south
# ground storey (u -50..-36.5) is the open undercroft joined to the portal (Street View 4829 Frew St, Nov 2024)
w = Wall("BarGF_SW", (T_E, B_S + R), (GF_W_E, B_S + R))
zg = w.grade(0, w.L) - 0.15
w.mb.box(0.2, 1.4, 0, 0.10, zg, Z_SOFFIT, "MAT_WoodCladding", "FTLR")   # starts clear of the tower E jamb
for k in range(4):                                                    # vertical timber battens
    x = 0.32 + k * 0.29
    w.db.box(x, x + 0.06, 0.10, 0.16, zg, Z_SOFFIT, "MAT_WoodCladding", "FLR")
gf_storefront(w, 1.5, w.L - 0.1, doors=(3.0,))
emit(w, "SOUTH")
# lobby east face, looking into the undercroft (glazed toward the café, brick to the north)
w = Wall("BarGF_SE", (GF_W_E, B_S + R), (GF_W_E, BN))
gf_storefront(w, 0.2, 7.5, doors=(4.5,))
emit(w, "SOUTH")
# north (plaza), lobby: storefront with the plaza doors (u -53 and -58)
w = Wall("BarGF_NW", (GF_W_E, BN), (B_W + R, BN))
gf_storefront(w, 0.3, w.L - 0.6, doors=(3.0, 8.0))
emit(w, "NORTH")
# west end of the ground storey (lobby glazing toward the plaza's west side, on the plinth roof)
w = Wall("BarGF_W", (B_W + R, BN), (B_W + R, T_N))
gf_storefront(w, 0.5, w.L - 0.3, doors=(w.L / 2,))
emit(w, "WEST")
# north, east of the portal: brick with a glazed bay at the portal and a service door
w = Wall("BarGF_NE", (B_E - R, BN), (PORT_E, BN))
gf_storefront(w, w.L - 5.2, w.L - 0.5, z1=Z_SOFFIT - 1.2, doors=(w.L - 2.0,))
zd = round(w.grade(3.0, 4.8), 2)
w.mb.box(3.0, 4.8, 0.0, 0.12, zd - 0.1, zd + 2.4, "MAT_DarkPanel", "FLRT")        # service door
w.db.box(2.9, 4.9, 0.0, 0.18, zd + 2.4, zd + 2.5, "MAT_MullionSilver", "FTD")
emit(w, "NORTH")
# café volume in the undercroft (white metal box, one window to Frew St)
cu0, cu1, cv0, cv1 = CAFE
w = Wall("Cafe_S", (cu0, cv0), (cu1, cv0))
gf_storefront(w, 1.2, 3.8, z1=11.0, head=False)
w.mb.box(1.12, 3.88, 0, SW_ + 0.17, 11.0, 11.12, "MAT_MetalPanel", "FDLRT")
emit(w, "SOUTH")

# ================================================================== TOWER
D = 0.25         # champagne panel skin depth over the massing face
DB = 0.12        # brick skin depth

# ---- south (Frew St): punched windows west, folded solid panels east, ground band with sign, black brick base
w = Wall("Tower_S", (T_W, T_S), (T_E, T_S))
zb_ = w.ground(w=2.0) - 1.2
colsW = [1.25 + 2.2 * k for k in range(7)]
holes = punched(w, colsW, TF[1:], 0.95, 0.9, 3.2, panel=0.7)
holes += punched(w, colsW[:4], TF[:1], 0.95, 0.9, 3.2, panel=0.7)
holes += [(10.4, 14.2, 8.8, 11.9)]                                    # 3-pane ground-band window (Street View)
w.mb.rect_w(10.4, 14.2, 8.8, 11.9, 0.03, 1, "MAT_GlassLight")
for x in (11.67, 12.93):
    w.db.box(x - 0.04, x + 0.04, 0.03, 0.12, 8.8, 11.9, "MAT_MullionSilver", "FLR")
skin(w.mb, -D, w.L + D, 8.4, Z_TPAR, holes, CH, D, caps=(True, True), bot=DB)
coping(w.mb, -D - 0.03, w.L + D + 0.03, -0.8, D + 0.05, Z_TPAR)
sawtooth(w, 15.25, w.L, 12.55, Z_TPAR - 0.1, 8)                         # angled champagne panels (Street View h300/320)
ledges(w, 0, w.L + D)
hb = punched(w, [1.25 + 2.8 * k for k in range(4)], (LVL_A,), 1.4, 0.9, 3.0)
skin(w.mb, -DB, w.L + DB, zb_, 8.4, hb, "MAT_DarkBrick", DB, caps=(True, True), top=True)
emit(w, "SOUTH")
sg = Wall("Tower_S_sign", (T_W, T_S), (T_E, T_S))
sg.mb.box(-60.2 - T_W, -56.0 - T_W, D, D + 0.10, 9.9, 11.0, CH, "FTDLR")   # 4.2 x 1.1 m (review fix 10)
ob = bpy.data.objects.new("SIGN_1", sg.mb.mesh("SIGN_1"))
ob["text"] = "^Carnegie Mellon University\nSCAIFE HALL"
ob["cm_collide"] = 0
coll("FACADE_SOUTH").objects.link(ob)
ob.matrix_world = sg.M

# ---- west (Junction Hollow): pilasters + narrow windows over 2 storeys of black brick with lab windows
w = Wall("Tower_W", (T_W, T_N), (T_W, T_S))
zb_ = w.ground(w=2.0) - 1.2
cols = [1.41 + 2.82 * k for k in range(10)]
holes = punched(w, cols, TF, 1.0, 0.9, 3.3, panel=0.6)
skin(w.mb, 0, w.L, 8.4, Z_TPAR, holes, CH, D, bot=DB)
coping(w.mb, 0, w.L, -0.8, D + 0.05, Z_TPAR)
hb = punched(w, cols, (LVL_B, LVL_A), 1.4, 0.9, 3.0)
skin(w.mb, 0, w.L, zb_, 8.4, hb, "MAT_DarkBrick", DB, top=True)
emit(w, "WEST")

# ---- east (courtyard): SE solid zone, 2-storey curtain wall + floor shades, fin storey, glazed ground storey
w = Wall("Tower_E", (T_E, T_S), (T_E, T_N))
SE = 5.8                       # solid champagne corner zone
BAR = B_S - T_S                # 22.6: the bar starts here (12.4-22.3)
zg = w.ground(0, BAR, w=2.0) - 0.05
gd = round(w.grade(0, BAR + R), 2)                                     # courtyard grade (7.99-8.08 -> 8.05)
holes = punched(w, [2.9], TF[1:], 1.0, 0.9, 3.3, panel=0.6)
skin(w.mb, 0, SE, 12.4, Z_TPAR, holes, CH, D, caps=(False, True), bot=-CAV)
skin(w.mb, SE, w.L, 26.45, Z_TPAR, [], CH, D, bot=-CAV)               # parapet band over the glazing
coping(w.mb, 0, w.L, -0.8, D + 0.05, Z_TPAR)
for a, b in ((0.0, 2.3), (3.5, SE)):                                   # angled panels around the narrow window column
    sawtooth(w, a, b, 12.55, Z_TPAR - 0.1, 2)
ledges(w, 0, SE)
curtain_wall(w, SE, BAR, 12.4, 22.45, trans=(17.6, 21.7), spand=(21.7, 22.45),
             shades=((12.4, 0.6), (17.6, 0.6), (22.45, 0.6)))
fins(w, SE, w.L, 22.45, 26.45)
w.mb.rect_w(BAR, w.L, Z_BAR, 22.45, 0.04, 1, CH)                       # flashing between the bar roof and the fins
storefront(w, 0.0, BAR + R, gd - 0.15, 12.4, doors=(19.4,), gm="MAT_GlassLight", back=CAV,
           door_z=lambda c: 8.05)
for x in (SE, 11.4, 17.0):                                             # column line in front of the ground storey
    w.mb.box(x - 0.25, x + 0.25, 0.0, 0.5, gd - 0.15, 12.4, CH, "FLR")
skin(w.mb, 0, BAR + R, zg - 1.5, gd - 0.15, [], "MAT_DarkBrick", DB, top=True)
emit(w, "EAST")

# ---- north (plaza): curtain wall west of the bar, fin storey above the bar roof, brick below the plaza at the NW
w = Wall("Tower_N", (T_E, T_N), (T_W, T_N))
BW = T_E - B_W                 # 10.6: the bar's west end (bar covers s 0..BW up to 22.3)
PW_ = T_E - P_W                # 23.9: the plinth's west wall (west of it the face runs down to the lane)
# unconfirmed curtain wall: Google 3D from the N reads champagne fins over the glass, so the mullions are fins
# (0.12 x 0.45 m at ~1.4 m, review fix 5)
curtain_wall(w, BW, w.L, 12.4, 22.45, sp=1.4, trans=(17.6, 21.7), spand=(21.7, 22.45),
             shades=((12.4, 0.6), (17.6, 0.6), (22.45, 0.6)), fin=(0.12, 0.45))
storefront(w, BW - 1.0, w.L, Z_PLAZA - 0.15, 12.4, doors=(13.5,), gm="MAT_GlassLight", back=CAV,
           door_z=lambda c: Z_PLAZA)
fins(w, 0, w.L, 22.45, 26.45)
w.mb.rect_w(0, BW, Z_BAR, 22.45, 0.04, 1, CH)                          # flashing between the bar roof and the fins
skin(w.mb, -D, w.L + D, 26.45, Z_TPAR, [], CH, D, caps=(True, True), bot=-CAV)
coping(w.mb, -D - 0.03, w.L + D + 0.03, -0.8, D + 0.05, Z_TPAR)
zb_ = w.ground(PW_, w.L, w=2.0) - 1.2
hb = punched(w, [PW_ + 1.3], (LVL_B, LVL_A), 1.2, 0.9, 3.0)
skin(w.mb, PW_, w.L + DB, zb_, Z_PLAZA, hb, "MAT_DarkBrick", DB, caps=(False, True), top=True)
emit(w, "NORTH")

# ================================================================== PLINTH (black brick, Junction Hollow side + north end)
w = Wall("Plinth_W", (P_W, P_N), (P_W, T_N))
zb_ = w.ground(w=2.0) - 1.2
cols = [1.45 + 2.9 * k for k in range(10)]
hb = punched(w, cols, (LVL_B, LVL_A), 1.4, 0.9, 3.0)
skin(w.mb, -DB, w.L, zb_, Z_RAIL, hb, "MAT_DarkBrick", DB, caps=(True, False))
coping(w.mb, -DB - 0.03, w.L, -0.33, DB + 0.04, Z_RAIL, "MAT_Concrete")
emit(w, "WEST")
w = Wall("Plinth_N", (T_E, P_N), (P_W, P_N))
zb_ = w.ground(w=2.0) - 1.2
hb = punched(w, [1.6 + 2.9 * k for k in range(8)], (LVL_A,), 1.4, 0.9, 3.0)
skin(w.mb, 0, w.L, zb_, Z_PLAZA, hb, "MAT_DarkBrick", DB, top=True, caps=(True, False), capw=CAV)
RS = T_E - P_RAIL_E            # 8.6: the guard wall runs from here to the west corner
skin(w.mb, RS, w.L, Z_PLAZA, Z_RAIL, [], "MAT_DarkBrick", DB, caps=(True, False))
coping(w.mb, RS - 0.03, w.L + DB, -0.33, DB + 0.04, Z_RAIL, "MAT_Concrete")
emit(w, "NORTH")

# ---- service yard between the bar and Porter Hall: overhead door + louvre on its north face
w = Wall("Yard_N", (Y_E, Y_N), (B_E, Y_N))
zg = w.ground(w=1.5)
w.mb.box(1.8, 5.4, 0.0, 0.15, zg, zg + 3.4, "MAT_Louvre", "FLRT")
w.db.box(1.7, 5.5, 0.0, 0.22, zg + 3.4, zg + 3.55, "MAT_MullionSilver", "FTDLR")
w.mb.box(0, w.L, 0, 0.1, 11.4, MS["Z_YARD"], CH, "FTD")                 # metal fascia band
emit(w, "NORTH")

# ================================================================== ROOFS
RF = "ROOFS"
rb = MB()                       # built in grid G (s = u, w = -v) via a Wall along +u at v = 0
rw = Wall("Roofs", (0.0, 0.0), (1.0, 0.0))
rw.mb = rb


def gbox(u0, u1, v0, v1, z0, z1, m, sides="FBTDLR", mb=None):
    """Axis-aligned box in grid G (w = -v in the +u wall frame)."""
    (mb or rb).box(u0, u1, -v1, -v0, z0, z1, m, sides)


# bar green roof: gravel margin inside the roof slab (0.15 m boxes) and ~70 raised light boxes in staggered rows
# (Google 3D top-down; review fix 11)
ZR = Z_BAR + 0.15
ve = (B_N_W + B_N_E) / 2
ci = CAV + 0.05                                                        # inner edge of the roof slabs
gbox(T_E, B_E - ci, B_S + ci, B_S + ci + 0.6, Z_BAR, ZR, "MAT_Concrete", "TB")
gbox(B_W + ci, B_E - ci, ve - ci - 0.6, ve - ci, Z_BAR, ZR, "MAT_Concrete", "TF")
gbox(B_W + ci, B_W + ci + 0.6, T_N, ve - ci - 0.6, Z_BAR, ZR, "MAT_Concrete", "TR")
gbox(B_E - ci - 0.6, B_E - ci, B_S + ci + 0.6, ve - ci - 0.6, Z_BAR, ZR, "MAT_Concrete", "TL")
HATCH = [(-60.0, -386.0), (-30.0, -386.0)]
nbox = 0
for r_, v in enumerate((-395.2, -392.2, -389.2, -386.2, -383.2)):
    for i in range(17):
        u = -63.5 + i * 2.5 + (1.25 if r_ % 2 else 0.0)
        if u + 1.0 > B_E - ci - 0.8 or (u < T_E + 0.8 and v < T_N + 0.6):
            continue
        if any(hu - 1.2 < u < hu + 2.2 and hv - 1.6 < v < hv + 1.2 for hu, hv in HATCH):
            continue
        gbox(u, u + 1.0, v, v + 1.4, Z_BAR, Z_BAR + 0.3, "MAT_Concrete", "TFBLR")
        nbox += 1
print("BAR ROOF BOXES", nbox)
for u, v in HATCH:                                                     # roof hatches
    gbox(u, u + 1.0, v, v + 1.0, Z_BAR, Z_BAR + 0.5, "MAT_MetalPanel")
# tower: walkway pads, penthouse louvres, exhaust stacks, roof hatch
pu0, pu1, pv0, pv1 = -71.0, -63.0, -416.0, -402.0
gbox(pu0 - 0.18, pu1 + 0.18, pv0 - 0.18, pv1 + 0.18, 27.4, 29.8, "MAT_Louvre", "FBLRTD")   # 0.18 m off the walls
gbox(pu0 - 0.22, pu1 + 0.22, pv0 - 0.22, pv1 + 0.22, 30.42, 30.62, "MAT_MetalPanel", "FBLRTD")
for v in (-404.3, -401.5, -398.7):
    rb.cyl(-75.0, -v, 0.38, 30.5, 31.3, "MAT_MetalPanel")
gbox(-78.0, -77.0, -418.5, -417.5, Z_TOWER, Z_TOWER + 0.5, "MAT_MetalPanel")
for (u0, u1, v0, v1) in ((-62.5, -56.0, -407.0, -406.2), (-78.5, -76.5, -416.0, -397.0)):
    gbox(u0, u1, v0, v1, Z_TOWER, Z_TOWER + 0.15, "MAT_Concrete", "TFBLR")
ob = bpy.data.objects.new("F_Roofs", rb.mesh("F_Roofs"))
coll(RF).objects.link(ob)
ob.matrix_world = rw.M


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
        R3 = o.matrix_world.to_3x3()
        for p in me.polygons:
            n = R3 @ p.normal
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
for c in [top] + list(top.children):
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
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

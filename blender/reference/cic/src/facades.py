"""CIC facade + roof pass (pass 2). Re-runnable: rebuilds M_Base from geom.py with per-face insets, clears
and rebuilds the child collections CIC_FACADE_{N,E,S,W}, CIC_TOPFLOOR and CIC_ROOF, then saves.

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/cic.blend \
        --python blender/reference/cic/src/facades.py

Frame: X east, Y north, Z = NAVD88 - 272. Every wall is a Wall(p0, p1) along a CCW ring edge of the massing
polygon: u along p0->p1, w outward (right of p0->p1), z world. w = 0 is the lidar-true wall line; nothing in
this file sticks out beyond w = 0 except the two lidar-backed entrance canopies.

Levels (Street View 2023-2025 + lidar, see NOTES "Facades"):
  garage (west/south/north-west only, behind a horizontal slat screen) -14.5 .. 3.5, 5 levels of 3.6 m
  F1 3.5 (east grade storey: recessed glass arcade on Hamburg side), F2 7.4, F3 10.5, F4 13.6,
  lower-body roof / terrace ledge 16.67, set-back glass top floor 16.67 .. 20.86, eave 19.82, parapet 21.17.
"""
import importlib
import json
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SRC = ROOT + "/blender/reference/cic/src"
if SRC not in sys.path:
    sys.path.insert(0, SRC)
import geom  # noqa: E402

importlib.reload(geom)

ref = json.load(open(ROOT + "/blender/reference/cic/ref.json"))
DEM = ref["dem"]


def grade(x, y):
    i = min(max(int(round((x - DEM["x0"]) / DEM["cell"])), 0), DEM["nx"] - 1)
    j = min(max(int(round((y - DEM["y0"]) / DEM["cell"])), 0), DEM["ny"] - 1)
    return DEM["z"][j * DEM["nx"] + i]


# ------------------------------------------------------------------ levels
FL = [3.5, 7.4, 10.5, 13.6]          # occupied floors of the lower body
Z_LB = geom.Z_BASE                   # 16.67 lower-body roof (terrace ledge)
GAR = [-14.5, -10.9, -7.3, -3.7, -0.1]   # garage levels (west grade -14.5 .. F1)
ARC_TOP = 7.4                        # east arcade soffit (= F2)
D = 0.30                             # terra-cotta skin depth = window reveal
DG = 0.85                            # ribbon walls: glass line behind the wall line (ledges/piers fill the front)

# ------------------------------------------------------------------ materials
def mat(name, rgb, rough, metal=0.0, alpha=1.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, alpha)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


mat("MAT_TerraCotta", (0.80, 0.74, 0.62), 0.7)             # beige-grey terra-cotta rainscreen (Street View)
mat("MAT_TerraCottaBand", (0.70, 0.64, 0.53), 0.7)         # darker horizontal course at each floor line
mat("MAT_Glass", (0.13, 0.17, 0.20), 0.06, 0.3, cull=False)          # dark vision glass (punched windows, top floor)
mat("MAT_GlassLight", (0.42, 0.58, 0.62), 0.05, 0.2, cull=False)     # light blue-green ribbon glass (west/south)
mat("MAT_SpandrelGlass", (0.86, 0.88, 0.86), 0.3, 0.0)     # opaque white spandrel bands of the ribbon walls
mat("MAT_MetalFrame", (0.50, 0.52, 0.54), 0.35, 0.6)       # grey window surrounds / storefront frames
mat("MAT_MullionSilver", (0.62, 0.64, 0.66), 0.35, 0.7)
mat("MAT_WhiteLedge", (0.88, 0.88, 0.86), 0.5, 0.1)        # white floor-line ledges / sunshades / eave
mat("MAT_GarageSlat", (0.74, 0.70, 0.62), 0.7)             # horizontal slat screen of the garage
mat("MAT_Void", (0.035, 0.035, 0.04), 0.9)                 # dark garage interior / louvre backs
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.85)
mat("MAT_DarkSteel", (0.16, 0.17, 0.18), 0.4, 0.6)         # canopy steel, doors, fan housings
for n in ("MAT_MetalPanel", "MAT_RoofMembrane", "MAT_Louver"):
    assert n in bpy.data.materials, n


# ------------------------------------------------------------------ mesh builder in wall-local coords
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

    def cyl(s, u, w, r, z0, z1, m, seg=12, cap=True):
        pts = [(u + r * math.cos(2 * math.pi * i / seg), w + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            a, b = pts[i], pts[(i + 1) % seg]
            mid = ((a[0] + b[0]) / 2 - u, (a[1] + b[1]) / 2 - w)
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mid[0], mid[1], 0), m)
        if cap:
            s.face([(a, b, z1) for a, b in pts], (0, 0, 1), m)

    def mesh(s, name):
        me = bpy.data.meshes.get(name)
        if me is not None:
            me.name = name + "_old"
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
    def __init__(s, name, p0, p1):
        s.name = name
        s.p0 = Vector((p0[0], p0[1], 0.0))
        s.p1 = Vector((p1[0], p1[1], 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def grades(s, w=2.0, step=1.0):
        n = max(2, int(s.L / step) + 1)
        return [grade(*s.xy(s.L * i / (n - 1), w)) for i in range(n)]


# ------------------------------------------------------------------ collections
parent = bpy.data.collections["CIC"]
COLLS = {}


def coll(name):
    c = COLLS.get(name)
    if c is None:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            parent.children.link(c)
        for o in list(c.objects):
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me is not None and me.users == 0 and not me.use_fake_user:
                bpy.data.meshes.remove(me)
        COLLS[name] = c
    return c


for n in ("CIC_FACADE_N", "CIC_FACADE_E", "CIC_FACADE_S", "CIC_FACADE_W", "CIC_TOPFLOOR", "CIC_ROOF"):
    coll(n)
# drop shared module meshes from earlier runs (rebuilt below)
for me in list(bpy.data.meshes):
    if me.name.startswith("FM_") and me.users == 0:
        bpy.data.meshes.remove(me)


def emit(wall, mb, name, cname):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    COLLS[cname].objects.link(ob)
    ob.matrix_world = wall.M
    return ob


def place(me, wall, u, z, name, cname, n=1, du=0.0, w=0.0):
    """Instance a shared module mesh in a wall frame, optionally as an Array of n along u."""
    ob = bpy.data.objects.new(name, me)
    COLLS[cname].objects.link(ob)
    ob.matrix_world = wall.M @ Matrix.Translation(V(u, w, z))
    if n > 1:
        a = ob.modifiers.new("Array", "ARRAY")
        a.count = n
        a.use_relative_offset = False
        a.use_constant_offset = True
        a.constant_offset_displace = (du, 0, 0)
    return ob


def zarray(ob, n, dz):
    a = ob.modifiers.new("ArrayZ", "ARRAY")
    a.count = n
    a.use_relative_offset = False
    a.use_constant_offset = True
    a.constant_offset_displace = (0, 0, dz)


# ------------------------------------------------------------------ shared modules (linked mesh data)
def module(key, build):
    me = bpy.data.meshes.get(key)
    if me is None:
        mb = MB()
        build(mb)
        me = mb.mesh(key)
    return me


WIN_W, WIN_H, WIN_SILL, BAY = 2.40, 2.05, 0.95, 3.60


def _win(mb, W=WIN_W, H=WIN_H):
    """Punched terra-cotta window: pair of lights with a low transom, recessed 0.2, grey metal surround."""
    g = -0.20
    mb.rect_w(0, W, 0, H, g, 1, "MAT_Glass")
    for x in (0.0, W / 2 - 0.03, W - 0.06):
        mb.box(x, x + 0.06, g, g + 0.08, 0, H, "MAT_MetalFrame", "FLR")
    mb.box(0, W, g, g + 0.08, 0.62, 0.68, "MAT_MetalFrame", "FTD")               # transom (awning light below)
    mb.box(0, W, g, g + 0.08, H - 0.06, H, "MAT_MetalFrame", "FD")
    # projecting grey metal surround (jambs, head, sill) - set into the reveal, flush at the wall line
    # (fix pass: front faces 15 mm proud of the skin - they were coplanar with F_*_skin and flickered)
    s, p = 0.10, 0.015
    mb.box(-s, 0, -D, p, -s, H + s, "MAT_MetalFrame", "FLR")
    mb.box(W, W + s, -D, p, -s, H + s, "MAT_MetalFrame", "FLR")
    mb.box(0, W, -D, p, H, H + s, "MAT_MetalFrame", "FD")
    mb.box(0, W, -D, p, -s, 0, "MAT_MetalFrame", "FT")


def _vent(mb, W=WIN_W, H=1.20):
    """Garage ventilation opening in terra cotta: dark back + louvre blades."""
    mb.rect_w(0, W, 0, H, -D, 1, "MAT_Void")
    k = 6
    for i in range(k):
        z = (i + 0.5) * H / k
        mb.box(0, W, -D + 0.05, -0.05, z - 0.02, z + 0.02, "MAT_Louver", "FT")


def _slat(L):
    def b(mb):
        mb.box(0, L, -0.10, 0.0, 0.0, 0.10, "MAT_GarageSlat", "FTD")
    return b


def _mullion(H, w0, d=0.10, wdt=0.06, m="MAT_MullionSilver"):
    def b(mb):
        mb.box(-wdt / 2, wdt / 2, w0, w0 + d, 0, H, m, "FLR")
    return b


# ------------------------------------------------------------------ elements
def skin(mb, ua, ub, z0, z1, holes, m="MAT_TerraCotta", coping=True):
    """Terra-cotta skin, outer face at w=0, D thick, with rectangular holes (u0,u1,za,zb) + reveal faces."""
    H = [(max(h[0], ua), min(h[1], ub), max(h[2], z0), min(h[3], z1)) for h in holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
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
        if a > ua + 1e-4:
            mb.face([(a, 0, za), (a, -D, za), (a, -D, zb), (a, 0, zb)], (1, 0, 0), m)
        if b < ub - 1e-4:
            mb.face([(b, 0, za), (b, -D, za), (b, -D, zb), (b, 0, zb)], (-1, 0, 0), m)
        if zb < z1 - 1e-4:
            mb.face([(a, 0, zb), (b, 0, zb), (b, -D, zb), (a, -D, zb)], (0, 0, -1), m)
        if za > z0 + 1e-4:
            mb.face([(a, 0, za), (b, 0, za), (b, -D, za), (a, -D, za)], (0, 0, 1), m)
    if coping:   # metal coping on the lower-body parapet edge (the terrace ledge seen from the street)
        mb.box(ua, ub, -D - 0.05, 0.0, z1, z1 + 0.08, "MAT_WhiteLedge", "FBT")


def bands(mb, ua, ub, zs, holes):
    """Darker terra-cotta course (0.30 tall, 2 cm proud) at each floor line, broken by openings."""
    for z in zs:
        za, zb = z - 0.15, z + 0.15
        cut = sorted((h[0], h[1]) for h in holes if h[2] < zb and h[3] > za)
        u = ua
        for a, b in cut + [(ub, ub)]:
            if a - u > 0.05:
                mb.box(u, a, 0.0, 0.02, za, zb, "MAT_TerraCottaBand", "FTDLR")
            u = max(u, b)


def layout(L, pitch=BAY, w=WIN_W, margin=0.9):
    """Centred window positions (left edges) at a regular pitch."""
    n = int((L - 2 * margin - w) // pitch) + 1 if L >= w + 2 * margin else 0
    if n <= 0:
        return []
    span = (n - 1) * pitch + w
    u0 = (L - span) / 2
    return [u0 + i * pitch for i in range(n)]


# ------------------------------------------------------------------ wall classification (base ring edges)
base = geom.ccw(geom.base_poly())
NB = len(base)
# edge index -> kind. Edge 0 S, 1 chamfer, 2 SE diagonal, 3-5 SE notch, 6 E (main, Hamburg), 7 E step,
# 8 E north part, 9-10 NE re-entrant (Forbes entrance), 11 N east part, 12 N step, 13 N NW block, 14 W.
KIND = {0: "ribbon", 1: "plain", 2: "punched", 3: "plain", 4: "punched", 5: "plain", 6: "arcade", 7: "plain",
        8: "arcade", 9: "entry", 10: "entry", 11: "punched", 12: "plain", 13: "punched", 14: "ribbon"}
CNAME = {0: "CIC_FACADE_S", 1: "CIC_FACADE_S", 2: "CIC_FACADE_E", 3: "CIC_FACADE_E", 4: "CIC_FACADE_E",
         5: "CIC_FACADE_E", 6: "CIC_FACADE_E", 7: "CIC_FACADE_E", 8: "CIC_FACADE_E", 9: "CIC_FACADE_N",
         10: "CIC_FACADE_N", 11: "CIC_FACADE_N", 12: "CIC_FACADE_N", 13: "CIC_FACADE_N", 14: "CIC_FACADE_W"}
N_EAST_WINS = [(1.9, 2.4), (6.9, 2.4), (11.9, 2.4)]     # N face east part: 3 paired windows + stair strip
N_NW_WINS = [(3.2, 1.2), (7.2, 2.4)]                    # NW block (flush to the top): a single and a pair
W_TC_NORTH = 12.4     # west wall: the first 12.4 m south of the NW corner is terra cotta with punched windows
ARC_D = 1.60          # east arcade depth (glass line behind the columns)
assert NB == 15, NB


# ------------------------------------------------------------------ M_Base rebuilt with per-edge insets
def offset_edges(poly, ds):
    n = len(poly)
    L = []
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        l = math.hypot(x1 - x0, y1 - y0)
        nx_, ny_ = -(y1 - y0) / l, (x1 - x0) / l        # inward normal of a CCW ring
        L.append(((x0 + nx_ * ds[i], y0 + ny_ * ds[i]), (x1 - x0, y1 - y0)))
    out = []
    for i in range(n):
        (p, u), (q, v) = L[i - 1], L[i]
        den = u[0] * v[1] - u[1] * v[0]
        if abs(den) < 1e-9:
            out.append(q)
            continue
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
        out.append((p[0] + u[0] * t, p[1] + u[1] * t))
    return out


def inset_for(i, band):
    k = KIND[i]
    if k == "ribbon":
        return {"gar": 0.60, "low": DG + 0.10, "up": DG + 0.10}[band]
    if k == "arcade":
        return {"gar": ARC_D + 0.10, "low": ARC_D + 0.10, "up": D}[band]
    if k == "entry":
        return {"gar": 0.70, "low": 0.70, "up": D}[band]
    return D


def rebuild_base():
    ob = bpy.data.objects["M_Base"]
    zg = min(v.co.z for v in ob.data.vertices)
    bm = bmesh.new()
    mats = ["MAT_TerraCotta", "MAT_RoofMembrane", "MAT_Void", "MAT_WhiteLedge"]
    # Fix pass: one shell. Between bands only the visible strips (ledges / soffits) are built, no hidden
    # full-plan caps at 3.5 and 7.4. A strip quad (lower_i, lower_i+1, upper_i+1, upper_i) faces up where the
    # lower band sticks out (ledge) and down where the upper band overhangs (soffit) - orientation comes for free.
    prev = None
    for band, z0, z1 in (("gar", zg, FL[0]), ("low", FL[0], ARC_TOP), ("up", ARC_TOP, Z_LB)):
        ins = [inset_for(i, band) for i in range(NB)]
        ring = offset_edges(base, ins)
        bot = [bm.verts.new((x, y, z0)) for x, y in ring]
        top = [bm.verts.new((x, y, z1)) for x, y in ring]
        if prev is None:
            bm.faces.new(bot[::-1]).material_index = 0
        else:
            ptop, pins = prev
            for i in range(NB):
                if abs(ins[i] - pins[i]) < 1e-4:
                    continue
                j = (i + 1) % NB
                f = bm.faces.new((ptop[i], ptop[j], bot[j], bot[i]))
                f.material_index = 3 if ins[i] < pins[i] else 0        # soffit = white panel, ledge = terra cotta
        if band == "up":
            ft = bm.faces.new(top)
            ft.material_index = 1
            # beauty-triangulate the concave 15-gon roof cap (dark sliver seam across the east ledge)
            bmesh.ops.triangulate(bm, faces=[ft], quad_method="BEAUTY", ngon_method="BEAUTY")
        for i in range(NB):
            f = bm.faces.new((bot[i], bot[(i + 1) % NB], top[(i + 1) % NB], top[i]))
            f.material_index = 2 if KIND[i] == "ribbon" or (band == "low" and KIND[i] == "arcade") else 0
        prev = (top, ins)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    me = ob.data
    me.materials.clear()                       # (clearing slots after to_mesh resets the face indices)
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    bm.to_mesh(me)
    bm.free()
    me.update()
    return zg


ZG = rebuild_base()

# ------------------------------------------------------------------ module meshes
ME_WIN = module("FM_Win", _win)


def win_me(W):
    return ME_WIN if abs(W - WIN_W) < 1e-6 else module(f"FM_Win_{W:.2f}", lambda mb: _win(mb, W))
STATS = {"windows": 0, "vents": 0, "bays": {}}


def wall_of(i):
    return Wall(f"B{i:02d}", base[i], base[(i + 1) % NB])


def place_windows(wall, cname, us, zs, holes, tag, widths=None):
    """Windows at the given left edges and sill heights; arrays along u where the pitch is regular."""
    if not us:
        return
    if widths:
        for z in zs:
            for u, W in zip(us, widths):
                place(win_me(W), wall, u, z, f"F_{wall.name}_{tag}_win_{u:.1f}_{z:.1f}", cname)
                holes.append((u, u + W, z, z + WIN_H))
            STATS["windows"] += len(us)
        return
    regular = len(us) > 1 and all(abs((us[k + 1] - us[k]) - BAY) < 1e-6 for k in range(len(us) - 1))
    for z in zs:
        if regular:
            place(ME_WIN, wall, us[0], z, f"F_{wall.name}_{tag}_win_{z:.1f}", cname, len(us), BAY)
        else:
            for u in us:
                place(ME_WIN, wall, u, z, f"F_{wall.name}_{tag}_win_{u:.1f}_{z:.1f}", cname)
        for u in us:
            holes.append((u, u + WIN_W, z, z + WIN_H))
        STATS["windows"] += len(us)


def vent_at(mb, u, z, W=WIN_W, H=1.20):
    """Garage ventilation opening in terra cotta (same as _vent), written straight into the wall's mesh."""
    mb.rect_w(u, u + W, z, z + H, -D, 1, "MAT_Void")
    k = 6
    for i in range(k):
        zz = z + (i + 0.5) * H / k
        mb.box(u, u + W, -D + 0.05, -0.05, zz - 0.02, zz + 0.02, "MAT_Louver", "FT")


def place_vents(wall, mb, us, holes, skip=()):
    """Fix pass: grade is sampled per vent column (the old version used the wall's minimum grade for whole rows,
    burying vents up to 7.9 m under the slope). A vent is kept only if its sill clears the highest ground in
    front of it (sampled at 0.5 and 1.5 m out) by 0.3 m. `skip` = (u0, u1, z0, z1) zones kept free."""
    for u in us:
        g = max(grade(*wall.xy(u + t, w)) for t in (0.0, WIN_W / 2, WIN_W) for w in (0.5, 1.5))
        for gl in GAR:
            z = gl + 1.6
            if z < g + 0.3 or z + 1.2 > FL[0]:
                continue
            if any(a < u + WIN_W and b > u and za < z + 1.2 and zb > z for a, b, za, zb in skip):
                continue
            vent_at(mb, u, z)
            holes.append((u, u + WIN_W, z, z + 1.2))
            STATS["vents"] += 1


# ------------------------------------------------------------------ terra-cotta walls (punched / plain / arcade / entry)
def tc_wall(i, ua=0.0, ub=None, glazed_strip=None, kind=None, wins=None, vent_us=None, skip=(), extra=None):
    """wins: optional explicit [(u_left, width)] window columns (north face, from Street View).
    vent_us: explicit vent columns; skip: zones with no vents; extra(wall, mb, holes): adds openings/elements."""
    wall = wall_of(i)
    ub = wall.L if ub is None else ub
    cname = CNAME[i]
    kind = kind or KIND[i]
    gr = wall.grades()
    gmin = min(gr)
    mb = MB()
    holes = []
    us = [ua + u for u in layout(ub - ua)] if kind in ("punched", "arcade") else []
    if glazed_strip:                                         # full-height glazed stair strip
        a, b = glazed_strip
        us = [u for u in us if u + WIN_W < a - 0.6 or u > b + 0.6]
        holes.append((a, b, FL[0] + 0.3, Z_LB - 0.6))
        mb.rect_w(a, b, FL[0] + 0.3, Z_LB - 0.6, -0.20, 1, "MAT_Glass")
        n = max(1, round((b - a) / 1.2))
        for k in range(n + 1):
            x = a + (b - a) * k / n
            mb.box(x - 0.03, x + 0.03, -0.20, -0.10, FL[0] + 0.3, Z_LB - 0.6, "MAT_MetalFrame", "FLR")
        for z in FL[1:]:
            mb.box(a, b, -0.20, -0.10, z - 0.15, z + 0.15, "MAT_SpandrelGlass", "FTD")
    widths = None
    if wins:
        us, widths = [w_[0] for w_ in wins], [w_[1] for w_ in wins]
    STATS["bays"][wall.name] = len(us)
    zs = [z + WIN_SILL for z in (FL if kind == "punched" else FL[1:]) if z + WIN_SILL > gmin + 0.5]
    place_windows(wall, cname, us, zs, holes, "tc", widths)
    if us and gmin < FL[0] - 2.0:
        vu = vent_us if vent_us is not None else ([ua + u for u in layout(ub - ua)] if widths else us)
        place_vents(wall, mb, vu, holes, skip)
    if extra:
        extra(wall, mb, holes)
    z0 = ZG
    if kind == "arcade":
        z0 = ARC_TOP
        arcade(wall, mb, ua, ub, gr)
    if kind == "entry":
        z0 = ARC_TOP
        entry(wall, mb, ua, ub, i)
    skin(mb, ua, ub, z0, Z_LB, holes)
    bands(mb, ua, ub, [z for z in FL[1:] if z > z0 + 0.2] + ([FL[0]] if z0 < FL[0] - 0.2 else []), holes)
    emit(wall, mb, f"F_{wall.name}_skin", cname)
    return wall


def arcade(wall, mb, ua, ub, gr):
    """East (Hamburg) ground floor: storefront glass ARC_D behind the wall line, columns on the wall line."""
    gw = -ARC_D
    zb = min(gr) - 0.3
    mb.rect_w(ua, ub, zb, ARC_TOP, gw, 1, "MAT_Glass")
    n = max(1, round((ub - ua) / 1.5))
    for k in range(n + 1):
        x = ua + (ub - ua) * k / n
        mb.box(x - 0.03, x + 0.03, gw, gw + 0.10, zb, ARC_TOP, "MAT_MetalFrame", "FLR")
    mb.box(ua, ub, gw, gw + 0.08, FL[0] + 2.75, FL[0] + 2.85, "MAT_MetalFrame", "FTD")      # transom
    mb.box(ua, ub, gw, gw + 0.10, ARC_TOP - 0.7, ARC_TOP, "MAT_SpandrelGlass", "FD")      # ceiling spandrel
    # columns (0.6 m square, terra-cotta clad) every 2 bays, under the skin
    nc = max(1, round((ub - ua) / (2 * BAY)))
    for k in range(nc + 1):
        c = ua + min(max((ub - ua) * k / nc, 0.3), ub - ua - 0.3)
        mb.box(c - 0.3, c + 0.3, -0.6, 0.0, zb, ARC_TOP, "MAT_TerraCotta", "FLR")
    # soffit fascia band
    mb.box(ua, ub, -0.05, 0.0, ARC_TOP - 0.05, ARC_TOP + 0.35, "MAT_TerraCottaBand", "FD")


def entry(wall, mb, ua, ub, i):
    """NE re-entrant corner on Forbes: glass entrance wall (0.6 behind the line) with doors at grade."""
    gw = -0.60
    gx, gy = wall.xy((ua + ub) / 2, 1.5)
    g0 = grade(gx, gy)
    mb.rect_w(ua, ub, g0 - 0.5, ARC_TOP, gw, 1, "MAT_Glass")
    n = max(1, round((ub - ua) / 1.3))
    for k in range(n + 1):
        x = ua + (ub - ua) * k / n
        mb.box(x - 0.04, x + 0.04, gw, gw + 0.12, g0 - 0.5, ARC_TOP, "MAT_MetalFrame", "FLR")
    mb.box(ua, ub, gw, gw + 0.10, g0 + 2.6, g0 + 2.7, "MAT_MetalFrame", "FTD")
    mb.box(ua, ub, -0.6, 0.0, ARC_TOP - 0.05, ARC_TOP + 0.35, "MAT_TerraCottaBand", "FD")
    if i == 9:     # main Forbes doors, facing north, sill at the sidewalk grade
        c = (ub - ua) / 2
        mb.box(c - 1.0, c + 1.0, gw, gw + 0.06, g0, g0 + 2.45, "MAT_DarkSteel", "F")
        mb.rect_w(c - 0.95, c + 0.95, g0 + 0.05, g0 + 2.35, gw + 0.07, 1, "MAT_Glass")
        mb.box(c - 0.01, c + 0.01, gw + 0.06, gw + 0.09, g0, g0 + 2.4, "MAT_DarkSteel", "F")


# ------------------------------------------------------------------ ribbon walls (west, south)
PIER = 7.5     # terra-cotta pier spacing on the ribbon walls (west Street View: piers every ~3 mullion bays)


def _fin_pair(H):
    """West face (fix pass): a pair of slender white vertical fins, 0.15 wide x 0.5 deep, 0.6 m apart, inside the
    wall line (lidar shows nothing projecting beyond the west wall)."""
    def b(mb):
        for x in (0.0, 0.60):
            mb.box(x, x + 0.15, -0.55, -0.05, 0.0, H, "MAT_WhiteLedge", "FLR")
    return b


def ribbon_wall(i, ua=0.0, ub=None, sunshade=False, fins=False, dark=None):
    """dark = (u0, u1, z0, z1): darker full-height glazing (west mid-face 2-storey bay, Google h90)."""
    wall = wall_of(i)
    ub = wall.L if ub is None else ub
    cname = CNAME[i]
    gr = wall.grades()
    gmin = min(gr)
    mb = MB()
    tag = f"F_{wall.name}"
    # --- garage: concrete base + horizontal slat screen + posts
    zb = min(gmin, FL[0]) - 0.3
    base_top = gmin + 1.0
    mb.rect_w(ua, ub, ZG, base_top, 0.0, 1, "MAT_Concrete")
    mb.box(ua, ub, -0.6, 0.0, base_top - 0.02, base_top, "MAT_Concrete", "T")
    n_sl = int((FL[0] - 0.25 - base_top) / 0.30)
    if n_sl > 0:
        posts = max(2, round((ub - ua) / PIER) + 1)
        pitch = (ub - ua) / (posts - 1)
        # openings in the screen: one per bay per garage level (Street View: dark square openings with rails)
        ops = [(ua + pitch * (k + 0.5) - 1.0, ua + pitch * (k + 0.5) + 1.0, g + 0.9, g + 2.9)
               for k in range(posts - 1) for g in GAR if g + 0.9 > base_top + 0.3 and g + 2.9 < FL[0] - 0.2]
        sl = MB()
        for j in range(n_sl):
            z = base_top + 0.10 + j * 0.30
            cut = sorted((o[0], o[1]) for o in ops if o[2] < z + 0.10 and o[3] > z)
            u = ua
            for a_, b_ in cut + [(ub, ub)]:
                if a_ - u > 0.05:
                    sl.box(u, a_, -0.10, 0.0, z, z + 0.10, "MAT_GarageSlat", "FTD")
                u = max(u, b_)
        for (a_, b_, za, zb_) in ops:
            sl.box(a_, b_, -0.45, -0.40, za + 1.0, za + 1.06, "MAT_WhiteLedge", "FTD")      # guard rail
            sl.box(a_ - 0.04, a_, -0.10, 0.0, za, zb_, "MAT_GarageSlat", "FR")
            sl.box(b_, b_ + 0.04, -0.10, 0.0, za, zb_, "MAT_GarageSlat", "FL")
        emit(wall, sl, f"{tag}_slats", cname)
        for k in range(posts):
            x = ua + (ub - ua) * k / (posts - 1)
            x = min(max(x, ua + 0.2), ub - 0.2)
            mb.box(x - 0.2, x + 0.2, -0.5, -0.10, base_top, FL[0], "MAT_Concrete", "FLR")
        # garage floor slabs seen between the slats
        for g in GAR[1:]:
            if g > base_top:
                mb.box(ua, ub, -0.6, -0.15, g - 0.3, g, "MAT_Concrete", "FD")
    # --- occupied floors: spandrel band + light glass between terra-cotta piers, white ledges at each floor
    gw = -DG
    zf = FL + [Z_LB]
    for a, b in zip(zf, zf[1:]):
        if dark and dark[2] - 1e-3 <= a and b <= dark[3] + 1e-3:
            mb.rect_w(ua, dark[0], a, a + 0.95, gw, 1, "MAT_SpandrelGlass")
            mb.rect_w(ua, dark[0], a + 0.95, b, gw, 1, "MAT_GlassLight")
            mb.rect_w(dark[0], dark[1], a, b, gw, 1, "MAT_Glass")
            mb.rect_w(dark[1], ub, a, a + 0.95, gw, 1, "MAT_SpandrelGlass")
            mb.rect_w(dark[1], ub, a + 0.95, b, gw, 1, "MAT_GlassLight")
        else:
            mb.rect_w(ua, ub, a, a + 0.95, gw, 1, "MAT_SpandrelGlass")
            mb.rect_w(ua, ub, a + 0.95, b, gw, 1, "MAT_GlassLight")
        mb.box(ua, ub, -DG, 0.0, a - 0.22, a, "MAT_WhiteLedge", "FTD")          # floor-line ledge
        if sunshade:                                                            # south: extra blade at head height
            mb.box(ua, ub, -0.65, -0.05, b - 0.75, b - 0.71, "MAT_MullionSilver", "FTD")
    mb.box(ua, ub, -DG - 0.1, 0.0, Z_LB - 0.30, Z_LB, "MAT_WhiteLedge", "FTD")    # terrace edge at 16.67
    # piers
    npier = max(1, round((ub - ua) / PIER))
    for k in range(npier + 1):
        x = ua + (ub - ua) * k / npier
        x0, x1 = max(ua, x - 0.45), min(ub, x + 0.45)
        mb.box(x0, x1, -DG, -0.02, FL[0], Z_LB - 0.30, "MAT_TerraCotta", "FLR")
    STATS["bays"][wall.name] = npier
    if fins:   # two fin pairs per pier bay, at the quarter points (~3.7 m spacing), F1 .. under the terrace edge
        P = (ub - ua) / npier
        me_f = module(f"FM_FinPair_{Z_LB - 0.30 - FL[0]:.2f}", _fin_pair(Z_LB - 0.30 - FL[0]))
        place(me_f, wall, ua + P / 4 - 0.375, FL[0], f"{tag}_fins", cname, 2 * npier, P / 2)
    # mullions: one shared mesh, arrayed along u
    nm = max(1, round((ub - ua) / 1.25))
    me = module(f"FM_RibMull_{Z_LB - FL[0]:.2f}", _mullion(Z_LB - 0.30 - FL[0], -DG, 0.12))
    place(me, wall, ua, FL[0], f"{tag}_mullions", cname, nm + 1, (ub - ua) / nm)
    emit(wall, mb, f"{tag}_ribbon", cname)
    return wall


# ------------------------------------------------------------------ fix-pass elements
SE_WINS = [(2.1, 3.0), (8.35, 3.0), (14.6, 3.0)]   # SE diagonal: 3 pilaster-framed bays, one paired window each
SE_PIL = [0.5, 6.73, 12.98, 19.23]                 # pilaster centres on B02 (L 19.73)


def se_extra(wall, mb, holes):
    """SE diagonal (Google oblique from the S): projecting full-height pilasters at the bay lines and a white
    sunshade hood blade (0.6 deep) over every window."""
    for c in SE_PIL:
        mb.box(c - 0.5, c + 0.5, 0.0, 0.25, ZG, Z_LB, "MAT_TerraCotta", "FLRT")
    for (u, W) in SE_WINS:
        for (a, b, za, zb) in holes:
            if abs(a - u) < 1e-6 and abs(b - u - W) < 1e-6 and zb - za > 2.0:
                mb.box(u - 0.15, u + W + 0.15, 0.0, 0.6, zb + 0.12, zb + 0.20, "MAT_WhiteLedge", "FTDLR")


def n_pilasters(wall, mb, holes):
    """North face east part (Google h180): 0.2 m proud pilasters at the corner and between the 3 window bays."""
    for c in (0.4, 5.6, 10.6, 15.65):
        mb.box(c - 0.4, c + 0.4, 0.0, 0.2, ZG, Z_LB - 0.25, "MAT_TerraCotta", "FLRT")


# Garage vehicle entrance on the NW block's north face (B13). Lidar: a sunken drive at z -12.1 between two
# low walls at x -102 (top -11.0) and x -97 (top -8.8) runs north from the wall; a canopy/frame (DSM -8.1 .. -9.2)
# sits over it 2 m out from the wall at x -101.8 .. -96.6. CyLab's parking guide: gated entry by the tracks under
# the Forbes bridge, clearance bar 6'-8", slat screen above the opening.
GP_U = (7.0, 11.6)          # portal on B13 (u from x -90.2 westward): x -97.2 .. -101.8
GP_FLOOR = -12.1
GP_TOP = GP_FLOOR + 2.6
GP_CAN = (GP_TOP + 0.2, GP_TOP + 0.9)    # canopy slab -9.3 .. -8.6
GP_SLAT = (GP_CAN[1] + 0.1, -4.4)


def garage_portal(wall, mb, holes):
    a, b = GP_U
    holes.append((a, b, ZG, GP_TOP))
    holes.append((a, b, GP_SLAT[0], GP_SLAT[1]))
    mb.rect_w(a, b, ZG, GP_TOP, -0.25, 1, "MAT_Void")                 # dark garage interior
    mb.rect_w(a, b, GP_SLAT[0], GP_SLAT[1], -0.25, 1, "MAT_Void")
    z = GP_SLAT[0] + 0.1
    while z + 0.1 < GP_SLAT[1]:                                        # horizontal slat screen above the opening
        mb.box(a, b, -0.12, -0.02, z, z + 0.10, "MAT_GarageSlat", "FTD")
        z += 0.30
    mb.box(a - 0.6, b + 0.6, 0.0, 2.0, GP_CAN[0], GP_CAN[1], "MAT_Concrete", "FBTDLR")     # canopy / frame
    mb.box(a - 0.6, b + 0.6, 1.9, 2.0, GP_CAN[1], GP_CAN[1] + 0.25, "MAT_DarkSteel", "FTLR")  # fascia
    for x in (a - 0.3, b + 0.3):                                       # frame posts
        mb.box(x - 0.15, x + 0.15, 1.6, 1.9, GP_FLOOR - 0.3, GP_CAN[0], "MAT_DarkSteel", "FBLR")
    hb = GP_FLOOR + 2.03                                               # clearance bar 6'-8" on chains
    mb.box(a + 0.2, b - 0.2, 1.95, 2.05, hb, hb + 0.12, "MAT_SafetyYellow", "FBTDLR")
    for x in (a + 0.4, b - 0.4):
        mb.box(x - 0.01, x + 0.01, 1.99, 2.01, hb + 0.12, GP_CAN[0], "MAT_DarkSteel", "FB")
    mb.box(a + 0.3, a + 0.6, 0.6, 1.0, GP_FLOOR, GP_FLOOR + 1.1, "MAT_DarkSteel", "FBTLR")   # gate operator
    mb.box(a + 0.6, b - 0.4, 0.75, 0.85, GP_FLOOR + 0.95, GP_FLOOR + 1.05, "MAT_SafetyYellow", "FBTDR")  # gate arm
    mb.rect_w(a - 0.3, b + 0.3, GP_FLOOR - 0.3, GP_FLOOR, 0.0, 1, "MAT_Concrete")   # kerb face
    mb.box(a - 0.3, b + 0.3, -0.3, 2.0, GP_FLOOR - 0.3, GP_FLOOR, "MAT_Concrete", "T")   # drive slab at the door
    # drive retaining walls (lidar lines at x -102 / -97), concrete, 0.3 thick
    mb.box(11.6, 11.9, 0.0, 9.0, GP_FLOOR - 1.0, -11.0, "MAT_Concrete", "FBTLR")
    mb.box(6.7, 7.0, 0.0, 8.0, GP_FLOOR - 1.0, -8.8, "MAT_Concrete", "FBTLR")


def notch_curtain(i):
    """SE notch (Google h270): a dark recessed full-height glazed slot on B04; B03 / B05 stay terra-cotta returns."""
    wall = wall_of(i)
    g = min(wall.grades(w=1.0))
    mb = MB()
    gw = -0.25
    mb.rect_w(0.0, wall.L, g - 0.3, Z_LB, gw, 1, "MAT_Glass")
    n = max(1, round(wall.L / 1.25))
    for k in range(n + 1):
        x = min(max(wall.L * k / n, 0.04), wall.L - 0.04)
        mb.box(x - 0.04, x + 0.04, gw, gw + 0.12, g - 0.3, Z_LB, "MAT_MetalFrame", "FLR")
    for z in FL[1:]:
        mb.box(0.0, wall.L, gw, gw + 0.10, z - 0.20, z + 0.20, "MAT_SpandrelGlass", "FTD")
    mb.box(0.0, wall.L, -D - 0.05, 0.0, Z_LB, Z_LB + 0.08, "MAT_WhiteLedge", "FBT")
    mb.box(0.0, wall.L, gw, 0.0, Z_LB - 0.35, Z_LB, "MAT_WhiteLedge", "FD")
    emit(wall, mb, f"F_{wall.name}_curtain", CNAME[i])
    STATS["bays"][wall.name] = n


mat("MAT_SafetyYellow", (0.85, 0.66, 0.08), 0.5)

# ------------------------------------------------------------------ build the lower body
for i in range(NB):
    k = KIND[i]
    if i == 14:
        tc_wall(i, 0.0, W_TC_NORTH, kind="punched")
        P14 = (wall_of(14).L - W_TC_NORTH) / max(1, round((wall_of(14).L - W_TC_NORTH) / PIER))
        ribbon_wall(i, W_TC_NORTH, None, fins=True,
                    dark=(W_TC_NORTH + 3 * P14 + 0.45, W_TC_NORTH + 4 * P14 - 0.45, FL[1], FL[3]))
    elif i == 11:
        w = wall_of(i)
        tc_wall(i, glazed_strip=(w.L - 2.6, w.L - 0.5), wins=N_EAST_WINS, extra=n_pilasters)
    elif i == 13:
        tc_wall(i, wins=N_NW_WINS, skip=[(GP_U[0] - 0.8, GP_U[1] + 2.0, ZG, GP_SLAT[1] + 0.3)], extra=garage_portal)
    elif i == 2:
        tc_wall(i, wins=SE_WINS, vent_us=[u + 0.3 for u, _ in SE_WINS], extra=se_extra)
    elif i == 4:
        notch_curtain(i)
    elif k == "ribbon":
        ribbon_wall(i, sunshade=(i == 0))
    else:
        tc_wall(i)
# the TC/ribbon junction on the west wall: a full-height terra-cotta return pier
w14 = wall_of(14)
mb = MB()
mb.box(W_TC_NORTH - 0.5, W_TC_NORTH + 0.5, -DG - 0.1, 0.0, ZG, Z_LB, "MAT_TerraCotta", "FLRT")
mb.box(w14.L - 1.0, w14.L, -DG - 0.1, 0.0, ZG, Z_LB, "MAT_TerraCotta", "FLRT")     # SW corner pier
mb.box(0.0, W_TC_NORTH, -DG - 0.1, -D, Z_LB - 0.02, Z_LB, "MAT_RoofMembrane", "T")   # close the gap skin/massing
emit(w14, mb, "F_B14_piers", "CIC_FACADE_W")
w0 = wall_of(0)
mb = MB()
mb.box(0.0, 1.0, -DG - 0.1, 0.0, ZG, Z_LB, "MAT_TerraCotta", "FLRT")
mb.box(w0.L - 1.0, w0.L, -DG - 0.1, 0.0, ZG, Z_LB, "MAT_TerraCotta", "FLRT")
emit(w0, mb, "F_B00_piers", "CIC_FACADE_S")


# ------------------------------------------------------------------ canopies (lidar-backed)
def canopy_east():
    """East (Hamburg) entrance doors in the arcade storefront, sill at local grade.
    Fix pass: the steel trellis that was here (beams at z 5.0-5.4) is removed. Its lidar returns are only
    1.6-1.8 m above the plaza (railings / bike racks / people), it left 1.41 m of headroom and cut the doors,
    and no imagery shows a canopy on this face."""
    w6 = wall_of(6)
    mb = MB()
    u_of = lambda y: y - base[6][1]
    g0 = grade(*w6.xy(u_of(-119.0), 1.0))
    c = u_of(-119.0)
    mb.box(c - 1.0, c + 1.0, -ARC_D, -ARC_D + 0.08, g0, g0 + 2.45, "MAT_DarkSteel", "F")
    mb.rect_w(c - 0.95, c + 0.95, g0 + 0.05, g0 + 2.35, -ARC_D + 0.09, 1, "MAT_Glass")
    emit(w6, mb, "F_E_Doors", "CIC_FACADE_E")
    return g0


def canopy_ne():
    """Flat canopy over the NE Forbes entrance (lidar returns z 5-6.5 around x -69..-65, y -77..-72)."""
    w9 = wall_of(9)        # (-66.63,-77.62) -> (-70.6,-77.62): faces north
    mb = MB()
    z = 6.0
    g0 = grade(*w9.xy(w9.L / 2, 1.5))
    mb.box(-0.6, w9.L, -0.6, 3.4, z, z + 0.35, "MAT_WhiteLedge", "FBTDLR")
    for u in (0.0, w9.L - 0.3):
        mb.cyl(u + 0.15, 3.1, 0.12, g0, z, "MAT_DarkSteel", seg=8, cap=False)
    emit(w9, mb, "F_N_EntryCanopy", "CIC_FACADE_N")
    return g0


G_E = canopy_east()
G_NE = canopy_ne()

# ------------------------------------------------------------------ top floor (glass, set back): mullions + spandrel
upper = geom.ccw(geom.upper_poly())
ZT0, ZT1 = Z_LB, geom.Z_EAVE_BOT
me_tm = module("FM_TopMull", _mullion(ZT1 - ZT0, 0.0, 0.10, 0.07, "MAT_WhiteLedge"))
for i in range(len(upper)):
    w = Wall(f"T{i:02d}", upper[i], upper[(i + 1) % len(upper)])
    if w.L < 0.8:
        continue
    if i == 8:   # NW block runs flush to the top in terra cotta (Street View from Forbes): TC overlay + windows
        ws = Wall("T08tc", w.xy(0, 0.06), w.xy(w.L, 0.06))
        mb = MB()
        holes = [(u, u + W, ZT0 + 0.9, ZT0 + 0.9 + WIN_H) for u, W in N_NW_WINS]
        skin(mb, 0.0, w.L, ZT0, ZT1, holes, coping=False)
        for (u, W) in N_NW_WINS:
            for x in (u, u + W / 2, u + W):
                mb.box(x - 0.03, x + 0.03, -0.12, -0.04, ZT0 + 0.9, ZT0 + 0.9 + WIN_H, "MAT_MetalFrame", "FLR")
        emit(ws, mb, "T_T08_terracotta", "CIC_TOPFLOOR")
        continue
    mb = MB()
    mb.box(0, w.L, 0.0, 0.03, ZT0, ZT0 + 0.75, "MAT_SpandrelGlass", "FTLR")       # sill band
    mb.box(0, w.L, 0.0, 0.04, ZT1 - 0.35, ZT1, "MAT_WhiteLedge", "FDLR")         # head band under the eave
    emit(w, mb, f"T_{w.name}_bands", "CIC_TOPFLOOR")
    n = max(1, round(w.L / 1.5))
    place(me_tm, w, 0.0, ZT0, f"T_{w.name}_mullions", "CIC_TOPFLOOR", n + 1, w.L / n)

# ------------------------------------------------------------------ roof (fix pass): fans, screen fence, AHUs
# Google 3D (h90 / h270) shows one continuous tall tan louvred screen fence around the AHUs and a N-S row of
# 4 exhaust fans on the penthouse. The DSM hot spots on the penthouse come in two pairs (y -111..-113.5 and
# -117..-120, x -83..-82, top 29.1), so the 4 fans sit there.
mat("MAT_AHU", (0.70, 0.71, 0.70), 0.45, 0.4)
mb = MB()
roofw = Wall("ROOF", (0.0, 0.0), (1.0, 0.0))          # identity-ish frame: u = x, w = -y
for y in (-111.3, -113.4, -117.6, -119.7):
    x = -82.3
    mb.cyl(x, -y, 0.85, 27.10, 28.55, "MAT_DarkSteel", seg=16, cap=False)
    mb.cyl(x, -y, 0.65, 28.55, 29.2, "MAT_MetalPanel", seg=16, cap=True)
emit(roofw, mb, "R_ExhaustFans", "CIC_ROOF")

RA = math.radians(2.57)                                  # roof_boxes.json grid: u = x cos + y sin, v = -x sin + y cos
gridw = Wall("ROOFG", (0.0, 0.0), (math.cos(RA), math.sin(RA)))   # local (u, w) with w = -v
boxes = json.load(open(SRC + "/roof_boxes.json"))


def uv_rect(b):
    P = [(x * math.cos(RA) + y * math.sin(RA), -x * math.sin(RA) + y * math.cos(RA)) for x, y in b["poly"]]
    return (min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P))


pent = [uv_rect(b) for b in boxes if b["layer"] == 2]
inside = lambda r, q, e=0.3: r[0] >= q[0] - e and r[1] <= q[1] + e and r[2] >= q[2] - e and r[3] <= q[3] + e
encl = lambda r, q: r[0] <= q[0] and r[1] >= q[1] and r[2] <= q[2] and r[3] >= q[3]
FILL_TOP = 23.8           # layer-0 rectangles at 23.9 are the screened volume (fill); lower ones are solid kit
solid, fence_src = [], []
for b in boxes:
    r = uv_rect(b)
    if b["layer"] == 2 or any(inside(r, q) for q in pent) or any(encl(r, q) for q in pent):
        continue                                          # penthouse (massing) / its duplicates / the ring round it
    fence_src.append(r)
    if b["layer"] == 1 or b["top"] < FILL_TOP:
        solid.append((r, b["top"]))

# raster the union at 0.5 m, close 1-cell gaps, fill holes -> outer outline -> thin fence walls on its edges
CS = 0.5
U0 = min(r[0] for r in fence_src) - 2 * CS
V0 = min(r[2] for r in fence_src) - 2 * CS
NU = int((max(r[1] for r in fence_src) - U0) / CS) + 3
NV = int((max(r[3] for r in fence_src) - V0) / CS) + 3
cell = set()
for r in fence_src:
    for i in range(NU):
        for j in range(NV):
            cu, cv = U0 + (i + 0.5) * CS, V0 + (j + 0.5) * CS
            if r[0] <= cu <= r[1] and r[2] <= cv <= r[3]:
                cell.add((i, j))
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
dil = {(i + di, j + dj) for (i, j) in cell for di in (-1, 0, 1) for dj in (-1, 0, 1)}
cell = {c for c in dil if all((c[0] + di, c[1] + dj) in dil for di in (-1, 0, 1) for dj in (-1, 0, 1))} | cell
outside, stack = set(), [(-1, -1)]
while stack:
    c = stack.pop()
    if c in outside or c in cell or not (-1 <= c[0] <= NU and -1 <= c[1] <= NV):
        continue
    outside.add(c)
    stack += [(c[0] + di, c[1] + dj) for di, dj in N4]
cell = {(i, j) for i in range(-1, NU + 1) for j in range(-1, NV + 1) if (i, j) not in outside}
# components; tiny ones (< 8 m2) get no fence (their kit stays solid)
comp, seen = [], set()
for c in sorted(cell):
    if c in seen:
        continue
    cc, st = set(), [c]
    while st:
        d = st.pop()
        if d in seen or d not in cell:
            continue
        seen.add(d)
        cc.add(d)
        st += [(d[0] + di, d[1] + dj) for di, dj in N4]
    comp.append(cc)
FENCE_TOP, FT_ = 23.9, 0.15
mbf = MB()
fence_len = 0.0
small = set()
for cc in comp:
    if len(cc) * CS * CS < 8.0:
        small |= cc
        continue
    # boundary edges, merged into runs: horizontal edges (along u) keyed by (j_edge, side), vertical by (i_edge, side)
    runs = {}
    for (i, j) in cc:
        for di, dj in N4:
            if (i + di, j + dj) in cc:
                continue
            if dj:      # edge along u at v-line j (+1 if dj>0); outward = +-v
                key = ("h", j + (1 if dj > 0 else 0), dj)
                runs.setdefault(key, []).append(i)
            else:
                key = ("v", i + (1 if di > 0 else 0), di)
                runs.setdefault(key, []).append(j)
    for (kind, line, side), idx in runs.items():
        idx.sort()
        segs, s0 = [], idx[0]
        for p_, q_ in zip(idx, idx[1:] + [None]):
            if q_ != p_ + 1:
                segs.append((s0, p_ + 1))
                s0 = q_
        for a_, b_ in segs:
            ext = FT_                                     # overlap the corners so they close
            if kind == "h":
                vline = V0 + line * CS
                u0_, u1_ = U0 + a_ * CS - ext, U0 + b_ * CS + ext
                v0_, v1_ = (vline - FT_ + 0.05, vline + 0.05) if side > 0 else (vline - 0.05, vline + FT_ - 0.05)
            else:
                uline = U0 + line * CS
                v0_, v1_ = V0 + a_ * CS - ext, V0 + b_ * CS + ext
                u0_, u1_ = (uline - FT_ + 0.05, uline + 0.05) if side > 0 else (uline - 0.05, uline + FT_ - 0.05)
            mbf.box(u0_, u1_, -v1_, -v0_, geom.Z_ROOF - 0.02, FENCE_TOP, "MAT_Louver", "FBTLR")
            # horizontal louvre blades on the outer face
            z = geom.Z_ROOF + 0.25
            while z + 0.10 < FENCE_TOP - 0.1:
                if kind == "h":
                    vo = v1_ if side > 0 else v0_
                    vb = (vo, vo + 0.06) if side > 0 else (vo - 0.06, vo)
                    mbf.box(u0_, u1_, -vb[1], -vb[0], z, z + 0.10, "MAT_Louver", "FT" if side < 0 else "BT")
                else:
                    uo = u1_ if side > 0 else u0_
                    ub_ = (uo, uo + 0.06) if side > 0 else (uo - 0.06, uo)
                    mbf.box(ub_[0], ub_[1], -v1_, -v0_, z, z + 0.10, "MAT_Louver", "RT" if side > 0 else "LT")
                z += 0.35
            fence_len += (u1_ - u0_) if kind == "h" else (v1_ - v0_)
emit(gridw, mbf, "R_ScreenFence", "CIC_ROOF")

# AHUs / solid kit inside (layer-1 rectangles at 24.0-26.0 and the low layer-0 kit), plus anything in tiny comps
mba = MB()
n_ahu = 0
for b in boxes:
    r = uv_rect(b)
    if b["layer"] == 2 or any(inside(r, q) for q in pent) or any(encl(r, q) for q in pent):
        continue
    cu, cv = (r[0] + r[1]) / 2, (r[2] + r[3]) / 2
    in_small = (int((cu - U0) / CS), int((cv - V0) / CS)) in small
    if not ((r, b["top"]) in solid or in_small):
        continue
    mba.box(r[0], r[1], -r[3], -r[2], geom.Z_ROOF - 0.05, b["top"], "MAT_AHU", "FBTLR")
    n_ahu += 1
emit(gridw, mba, "R_AHUs", "CIC_ROOF")
nblade = 0
STATS["roof"] = {"fence_m": round(fence_len, 1), "fence_comps": sum(1 for cc in comp if len(cc) * CS * CS >= 8.0),
                 "solid_boxes": n_ahu}

# ------------------------------------------------------------------ report + save
tris = {}
deps = bpy.context.evaluated_depsgraph_get()
for c in ["CIC_MASSING"] + list(COLLS):
    t = 0
    for o in bpy.data.collections[c].objects:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        t += sum(len(p.vertices) - 2 for p in me.polygons)
        ev.to_mesh_clear()
    tris[c] = t
print("FACADES", json.dumps({"tris": tris, "total": sum(tris.values()), "windows": STATS["windows"],
                             "vents": STATS["vents"], "bays": STATS["bays"], "grade_E_door": round(G_E, 2),
                             "grade_NE_door": round(G_NE, 2), "roof": STATS["roof"],
                             "objects": {c: len(bpy.data.collections[c].objects) for c in COLLS}}))
bpy.ops.wm.save_mainfile()

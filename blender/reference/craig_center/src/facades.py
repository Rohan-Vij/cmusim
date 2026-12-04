# Craig Center (Berry Fresh II), OSM way/543159680: facades, roofs and signs.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_center.blend \
#       --python blender/reference/craig_center/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_CENTER_MASSING, no verify / save); 2. rebuilds every other child collection
# of CRAIG_CENTER; 3. box UVs; 4. stats, lidar check, save.
#
# Method (as residence_on_fifth): every elevation gets a skin OFF proud of its massing face with recessed openings
# (reveals back to the glass just in front of the massing face), so the massing stays the shadow / collider source and
# the roof fit is unchanged. Sills, lintels, cornices, bays, dormers, stoop and shopfronts are added on top.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026 pano bhSFsR0NWixkoB6XF52_cA (40.4457422, -79.948817; G u -271.9, v 106.4), headings 60 / 95 /
#     100 / 115 / 150: Irish Design Center shopfront (3 green fascias, blue-grey frame, tan brick band, slate mansard
#     with dormers), the courtyard (pergola, sign boards, rose planters, Berry Fresh sign over the back wall, basket-weave
#     parapet), the stucco block (corner entry with a slim column, plain coping), the N row above it.
#   Street View Sep 2026 pano wNM8eibnowRmIP0jlr8rIA (40.445439, -79.9487831; u -272.9, v 72.8), headings 40 / 52 /
#     75 / 110: the S row "313 S Craig": two brick storeys on a raised sandstone base, three two-storey canted bays,
#     the tall glazed entrance slot with a 4-step stoop and blue-grey rails, the "CRAIG SQUARE SHOPS" plaque and the
#     "CRAIG CENTER / 311 South Craig Street" directory, blue-grey bracketed cornice, slate mansard with two pointed
#     gable dormers and small shed dormers / skylights.
#   Owner photo on the Berry Fresh II place page (Feb 2026): the storefront bay (black aluminium door between two
#     sidelights, "301 305" on the left one, transom), "BERRY [strawberry] FRESH" and "frozen yogurt" sign, tan brick
#     pier with downspout on the left, stucco return with an intercom box on the right, brick pavers.
#   Street View Nov 2024 Winthrop St (40.445845, -79.948560 heading 170): the Winthrop block (peach stucco, 3 arched
#     ground windows, 4 upper sashes), IDC N face (tan panels, mansard with 2 dormers), the low white back building.
import json
import math
import os

import bpy
import bmesh
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), ".."))
SLUG, TOP = "craig_center", "CRAIG_CENTER"
SRC = os.path.join(ROOT, "blender", "reference", SLUG, "src")

MS = {"__name__": "__v__"}
exec(open(os.path.join(SRC, "massing.py")).read(), MS)          # fresh massing (no verify / save)
G, _c, _s = MS["G"], MS["_c"], MS["_s"]
RS, RN = MS["RS"], MS["RN"]

OFF, G_W = 0.10, 0.02          # skin plane / glass plane, w outward of the massing face

# ------------------------------------------------------------------ materials (shared names where the real material
# matches another hero; colours from the imagery)
BRICK, BUFF, STUCCO, SLATE = "MAT_BrickRed", "MAT_BuffBrick", "MAT_Stucco", "MAT_Slate"
ROOF, ROOFD, METAL = "MAT_RoofMembrane", "MAT_RoofMembraneDark", "MAT_MetalPanel"
STONE, TRIM, WHITE, GLASS, DARK = "MAT_CastStone", "MAT_TrimBlueGrey", "MAT_WhitePanel", "MAT_GlassDark", "MAT_MullionDark"
TAN, BLOCK, SHRUB = "MAT_StuccoTan", "MAT_SplitFaceBlock", "MAT_Shrub"
S_GREEN, S_MAROON, S_PURPLE, S_DARK, S_RED = "MAT_SignGreen", "MAT_SignMaroon", "MAT_SignPurple", "MAT_SignPanel", "MAT_SignRed"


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


mat(STONE, (0.78, 0.72, 0.60), 0.85)            # light sandstone base / sills / lintels (S row), plaque
mat(TRIM, (0.33, 0.40, 0.46), 0.6)              # blue-grey painted wood / steel: IDC shopfront, cornices, rails
mat(WHITE, (0.86, 0.85, 0.81), 0.7)             # white sashes, WELCOME board (shared)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # shared
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)        # black aluminium storefront, dark grey steel pergola (shared)
mat(TAN, (0.80, 0.64, 0.50), 0.9)               # peach / tan painted stucco: Winthrop block, IDC N panels
mat(BLOCK, (0.58, 0.57, 0.54), 0.95)            # split-face block planter walls (shared)
mat(SHRUB, (0.20, 0.33, 0.16), 0.9)             # rose bushes, strawberry leaves
mat(S_GREEN, (0.04, 0.45, 0.25), 0.5)           # Irish Design Center fascias
mat(S_MAROON, (0.42, 0.10, 0.24), 0.5)          # "frozen yogurt" swoosh band
mat(S_PURPLE, (0.24, 0.13, 0.36), 0.5)          # FROZEN YOGURT board
mat(S_DARK, (0.10, 0.10, 0.11), 0.4)            # Craig Center board, directory, awning (shared)
mat(S_RED, (0.80, 0.10, 0.14), 0.4)             # the strawberry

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
for o in list(bpy.data.objects):          # orphans from earlier runs (signs etc.)
    if o.name.startswith(("SIGN_", "F_", "D_", "R_", "C_")) and not o.users_collection:
        bpy.data.objects.remove(o, do_unlink=True)

# ------------------------------------------------------------------ ground
ref = json.load(open(os.path.join(ROOT, "blender", "reference", SLUG, "ref.json")))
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


def coll(name):
    full = f"{TOP}_{name}"
    if full not in COLLS:
        c = bpy.data.collections.get(full)
        if c is None:
            c = bpy.data.collections.new(full)
            top.children.link(c)
        COLLS[full] = c
    return COLLS[full]


def put(mb, name, cname, collide=True):
    if not mb.f:
        return None
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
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

    def sv(s, v_or_u):
        """s of a coordinate along the face (v for u-constant faces, u for v-constant faces)"""
        if abs(s.d[0]) < 0.5:
            return s.proj(s.p0[0], v_or_u)
        return s.proj(v_or_u, s.p0[1])

    def g(s, sv, w=1.0):
        return gz_uv(*s.uv(sv, w))


def q(mb, F, pts, nrm, m):
    mb.add([F.P(*p) for p in pts], F.N(*nrm), m)


def fbox(mb, F, s0, s1, w0, w1, z0, z1, m, sides="FBTDLR"):
    if s0 > s1:
        s0, s1 = s1, s0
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
    if not callable(matz):
        _m = matz
        matz = lambda z: _m  # noqa: E731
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


def reveal(mb, F, h, w_out, w_in, m, sill=True, head=True):
    a, b, c, e = h
    q(mb, F, [(a, w_in, c), (a, w_out, c), (a, w_out, e), (a, w_in, e)], (1, 0, 0), m)
    q(mb, F, [(b, w_in, c), (b, w_out, c), (b, w_out, e), (b, w_in, e)], (-1, 0, 0), m)
    if head:
        q(mb, F, [(a, w_in, e), (b, w_in, e), (b, w_out, e), (a, w_out, e)], (0, 0, -1), m)
    if sill:
        q(mb, F, [(a, w_in, c), (b, w_in, c), (b, w_out, c), (a, w_out, c)], (0, 0, 1), m)


def frame_ring(mb, F, h, w, t, m):
    a, b, c, e = h
    for pts in ([(a, w, c), (b, w, c), (b, w, c + t), (a, w, c + t)],
                [(a, w, e - t), (b, w, e - t), (b, w, e), (a, w, e)],
                [(a, w, c + t), (a + t, w, c + t), (a + t, w, e - t), (a, w, e - t)],
                [(b - t, w, c + t), (b, w, c + t), (b, w, e - t), (b - t, w, e - t)]):
        q(mb, F, pts, (0, 1, 0), m)


def glass(mb, F, h, w, m=GLASS):
    a, b, c, e = h
    q(mb, F, [(a, w, c), (b, w, c), (b, w, e), (a, w, e)], (0, 1, 0), m)


def bars(mb, F, h, w, m, vert=(), horiz=(), t=0.06):
    a, b, c, e = h
    for sm in vert:
        q(mb, F, [(sm - t / 2, w, c), (sm + t / 2, w, c), (sm + t / 2, w, e), (sm - t / 2, w, e)], (0, 1, 0), m)
    for zt in horiz:
        q(mb, F, [(a, w, zt - t / 2), (b, w, zt - t / 2), (b, w, zt + t / 2), (a, w, zt + t / 2)], (0, 1, 0), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, top_m=None, sides="NSEWTD"):
    """axis-aligned box in G"""
    P = lambda u, v, z: gv(u, v, z)  # noqa: E731
    if "W" in sides: mb.add([P(u0, v0, z0), P(u0, v1, z0), P(u0, v1, z1), P(u0, v0, z1)], gdir(-1, 0), m)
    if "E" in sides: mb.add([P(u1, v0, z0), P(u1, v1, z0), P(u1, v1, z1), P(u1, v0, z1)], gdir(1, 0), m)
    if "S" in sides: mb.add([P(u0, v0, z0), P(u1, v0, z0), P(u1, v0, z1), P(u0, v0, z1)], gdir(0, -1), m)
    if "N" in sides: mb.add([P(u0, v1, z0), P(u1, v1, z0), P(u1, v1, z1), P(u0, v1, z1)], gdir(0, 1), m)
    if "T" in sides: mb.add([P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)], (0, 0, 1), top_m or m)
    if "D" in sides: mb.add([P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0)], (0, 0, -1), m)


def cyl(mb, cx, cy, r, z0, z1, m, n=8, top_m=None):
    pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        mb.add([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], ((x0 + x1) / 2 - cx, (y0 + y1) / 2 - cy, 0), m)
    mb.add([(x, y, z1) for x, y in pts], (0, 0, 1), top_m or m)


def blob(mb, cx, cy, z, rx, ry, rz, m, seed=0):
    """low-poly lump (icosphere level 1, jittered): shrubs, the strawberry"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    k = 0
    for f in bm.faces:
        P = []
        for vtx in f.verts:
            co = vtx.co
            j = 1.0 + 0.12 * math.sin(7.3 * co.x + 3.1 * co.y + 5.7 * co.z + seed)
            P.append((cx + co.x * rx * j, cy + co.y * ry * j, z + co.z * rz * j))
        mb.add(P, (f.normal.x, f.normal.y, f.normal.z), m)
        k += 1
    bm.free()


SIGNS = []


def sign(text, F, s0, s1, z0, z1, w0, w1, m, note=""):
    """a SIGN_<n> box panel (12 tris) in face frame F; text faces out of F (+w)."""
    n = len(SIGNS) + 1
    name = f"SIGN_{n}"
    mb = MB()
    fbox(mb, F, s0, s1, w0, w1, z0, z1, m)
    ob = put(mb, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    SIGNS.append((name, text, m, F.name, note))
    return ob


# ================================================================== A. South row (313 S Craig, "Craig Square Shops")
u0, u1, v0, v1 = RS
Z_FLOOR = 6.75             # raised ground floor (4-step stoop; sandstone base course to here)
GF = (7.30, 9.55)          # ground-floor window sill / head
UF = (10.45, 12.50)        # upper-floor window sill / head
Z_CORN0, Z_CORN = 12.85, MS["RS_CORNICE"]
RS_TOP = MS["RS_TOP"]
BAY_D, BAY_HW, BAY_FW = 0.60, 1.50, 0.90     # canted bay: depth, half width at the wall, half width of the front
BAYS = [70.4, 74.6, 80.6]                    # bay centres (v): two under the pointed dormers, one N of the entrance
ENT = (76.45, 77.75)                         # glazed entrance slot (v)

wall, det, trim = MB(), MB(), MB()
FW = Face("rowS_W", (u0, v1), (u0, v0))      # Craig St front, s = v1 - v
ga = sum(FW.g(s) for s in (2, 8, 14, 20)) / 4  # sidewalk ~5.95


def stone_below(zb):
    return lambda z: STONE if z < zb else BRICK


def punched(mb, dmb, F, sc, wd, z0, z1, holes, wall_m=BRICK, frame_m=TRIM, rail=True, sill=True, lintel=True,
            off=OFF, depth=None):
    h = (sc - wd / 2, sc + wd / 2, z0, z1)
    holes.append(h)
    gw = G_W if depth is None else off - depth
    reveal(mb, F, h, off, gw, wall_m)
    glass(mb, F, h, gw)
    frame_ring(dmb, F, h, gw + 0.01, 0.06, frame_m)
    if rail:
        bars(dmb, F, h, gw + 0.012, frame_m, horiz=((z0 + z1) / 2,), t=0.05)
    if sill:
        fbox(mb, F, sc - wd / 2 - 0.08, sc + wd / 2 + 0.08, off - 0.02, off + 0.07, z0 - 0.09, z0, STONE)
    if lintel:
        fbox(mb, F, sc - wd / 2 - 0.12, sc + wd / 2 + 0.12, off - 0.02, off + 0.03, z1, z1 + 0.26, STONE)


# --- front: flat wall parts
holes = []
for vc in BAYS:
    s_c = FW.sv(vc)
    holes.append((s_c - BAY_HW, s_c + BAY_HW, ga - 0.5, Z_CORN0))
for vc, kind in ((61.9, "w"), (63.6, "d"), (65.1, "d"), (66.9, "w"), (83.3, "w")):
    if kind == "w":
        punched(wall, det, FW, FW.sv(vc), 0.95, *GF, holes)
    else:   # shop doors (glass, to the floor)
        punched(wall, det, FW, FW.sv(vc), 1.0, Z_FLOOR, GF[1], holes, rail=False, sill=False)
        bars(det, FW, (FW.sv(vc) - 0.5, FW.sv(vc) + 0.5, Z_FLOOR, GF[1]), G_W + 0.012, TRIM, horiz=(8.05, 8.95), t=0.06)
for vc in (62.4, 64.6, 66.9, 83.3):
    punched(wall, det, FW, FW.sv(vc), 0.95, *UF, holes)
# entrance slot: glass from the floor to just under the cornice, door at the bottom
s_a, s_b = sorted((FW.sv(ENT[0]), FW.sv(ENT[1])))
he = (s_a, s_b, Z_FLOOR, 12.55)
holes.append(he)
reveal(wall, FW, he, OFF, G_W, BRICK, sill=False)
glass(wall, FW, he, G_W)
frame_ring(det, FW, he, G_W + 0.01, 0.09, TRIM)
bars(det, FW, he, G_W + 0.015, TRIM, horiz=(9.35, 10.15, 11.35), vert=((s_a + s_b) / 2,), t=0.07)
fbox(wall, FW, s_a - 0.1, s_b + 0.1, OFF - 0.02, OFF + 0.03, 12.55, 12.8, STONE)
wall_holes(wall, FW, -OFF, FW.L + OFF, ga - 0.4, Z_CORN0, OFF, holes, stone_below(Z_FLOOR))
# water table on the base course
fbox(wall, FW, -OFF, FW.L + OFF, OFF, OFF + 0.06, Z_FLOOR - 0.12, Z_FLOOR, STONE, "FTD")


def bay(F, sc, zb, z1, gf, uf):
    """two-storey canted bay: three faces, windows recessed 0.1 into each, flat top under the cornice."""
    pts = [(sc - BAY_HW, OFF), (sc - BAY_FW, OFF + BAY_D), (sc + BAY_FW, OFF + BAY_D), (sc + BAY_HW, OFF)]
    for i in range(3):
        SF = Face(f"{F.name}_bay", F.uv(*pts[i]), F.uv(*pts[i + 1]))
        L = SF.L
        wd = 0.95 if i == 1 else 0.42
        hs = []
        for (za, zc) in (gf, uf):
            punched(wall, det, SF, L / 2, wd, za, zc, hs, off=0.0, depth=0.10)
        wall_holes(wall, SF, 0.0, L, zb, z1, 0.0, hs, stone_below(Z_FLOOR))
        fbox(wall, SF, 0.0, L, 0.0, 0.06, Z_FLOOR - 0.12, Z_FLOOR, STONE, "FTD")
    # top cap + base cap (blue-grey sheet metal)
    ring = [F.P(*p, z1) for p in pts]
    trim.add(ring, (0, 0, 1), TRIM)
    for i in range(3):
        a, b = pts[i], pts[i + 1]
        q(trim, F, [(a[0], a[1], z1), (b[0], b[1], z1), (b[0], b[1], z1 + 0.12), (a[0], a[1], z1 + 0.12)],
          (-(b[1] - a[1]), b[0] - a[0], 0), TRIM)
    trim.add([F.P(*p, z1 + 0.12) for p in pts], (0, 0, 1), TRIM)


for vc in BAYS:
    bay(FW, FW.sv(vc), ga - 0.4, Z_CORN0, GF, UF)

# stoop: 4 steps from the sidewalk to the floor, landing 1.1 m deep, blue-grey pipe rails each side
sm, sw = FW.sv(sum(ENT) / 2), 1.75
z_st = FW.g(FW.sv(77.1), 2.0)
rise = (Z_FLOOR - z_st) / 4
fbox(wall, FW, sm - sw, sm + sw, OFF, OFF + 1.1, z_st - 0.3, Z_FLOOR, STONE)
for k in range(3):
    fbox(wall, FW, sm - sw - 0.1 * (k + 1), sm + sw + 0.1 * (k + 1), OFF + 1.1 + 0.30 * k, OFF + 1.4 + 0.30 * k,
         z_st - 0.3, z_st + rise * (3 - k), STONE)
for ss_ in (sm - sw + 0.08, sm + sw - 0.08):
    for (wa, za), (wb, zb_) in (((OFF + 0.05, Z_FLOOR + 0.9), (OFF + 1.1, Z_FLOOR + 0.9)),
                                ((OFF + 1.1, Z_FLOOR + 0.9), (OFF + 2.2, z_st + 0.9))):
        q(det, FW, [(ss_ - 0.025, wa, za - 0.05), (ss_ + 0.025, wa, za - 0.05), (ss_ + 0.025, wb, zb_ - 0.05),
                    (ss_ - 0.025, wb, zb_ - 0.05)], (0, 0, 1), TRIM)
        q(det, FW, [(ss_, wa, za - 0.05), (ss_, wb, zb_ - 0.05), (ss_, wb, zb_), (ss_, wa, za)], (1, 0, 0), TRIM)
    for wp, zp in ((OFF + 1.1, Z_FLOOR), (OFF + 2.2, z_st)):
        fbox(det, FW, ss_ - 0.03, ss_ + 0.03, wp - 0.03, wp + 0.03, zp, zp + 0.9, TRIM)

# plaque and directory on the pier N of the entrance (SIGN panels)
sp = FW.sv(78.42)
sign("CRAIG\nSQUARE\nSHOPS", FW, sp - 0.36, sp + 0.36, 9.55, 10.45, OFF, OFF + 0.04, STONE,
     "stone-grey plaque, incised deco capitals (Street View Sep 2026, legible)")
sign("CRAIG CENTER\n^^311 South Craig Street", FW, sp - 0.40, sp + 0.40, 7.45, 8.70, OFF, OFF + 0.06, S_DARK,
     "black-framed tenant directory; header legible, tenant strips not")

# cornice: frieze board, crown and brackets (front + S return)
FS = Face("rowS_S", (u0, v0), (u1, v0))
for F, sA, sB in ((FW, -0.55, FW.L), (FS, -0.55, FS.L)):
    fbox(trim, F, sA, sB, OFF, OFF + 0.05, Z_CORN0, Z_CORN - 0.3, TRIM, "FTD")
    fbox(trim, F, sA, sB, OFF, OFF + 0.50, Z_CORN - 0.30, Z_CORN, TRIM)
    s_ = sA + 0.5
    while s_ < sB - 0.3:
        fbox(det, F, s_ - 0.06, s_ + 0.06, OFF + 0.05, OFF + 0.36, Z_CORN0 + 0.05, Z_CORN - 0.30, TRIM)
        s_ += 0.95

# --- S end wall (faces the lot N of Filmore St)
holes = []
gs = FS.g(4.0)
for uc in (-259.4, -256.4, -253.4):
    punched(wall, det, FS, FS.sv(uc), 0.95, *GF, holes)
    punched(wall, det, FS, FS.sv(uc), 0.95, *UF, holes)
wall_holes(wall, FS, -OFF, FS.L + OFF, gs - 0.4, Z_CORN0, OFF, holes, stone_below(Z_FLOOR))
fbox(wall, FS, -OFF, FS.L + OFF, OFF, OFF + 0.06, Z_FLOOR - 0.12, Z_FLOOR, STONE, "FTD")

# --- rear ell: S and E faces (2 storeys of plain sash windows, brick), main block rear wall above it
a = MS["RS_REAR"]
for nm, p0, p1, zt, cs in (("rowS_ellS", (a[0], a[2]), (a[1], a[2]), a[4], (-250.2, -246.8)),
                           ("rowS_ellE", (a[1], a[2]), (a[1], 74.6), a[4], (61.6, 65.0, 68.4, 71.8))):
    F = Face(nm, p0, p1)
    holes = []
    for cc in cs:
        punched(wall, det, F, F.sv(cc), 0.85, 7.4, 9.4, holes, frame_m=WHITE)
        punched(wall, det, F, F.sv(cc), 0.85, 10.4, 12.3, holes, frame_m=WHITE)
    wall_holes(wall, F, -OFF, F.L + OFF, F.g(1.0) - 0.4, zt - 0.05, OFF, holes, BRICK)
    fbox(trim, F, -OFF, F.L + OFF, OFF - 0.02, OFF + 0.12, zt - 0.20, zt + 0.08, STONE)
F = Face("rowS_E", (u1, v0), (u1, v1))
holes = []
for vc in (62.3, 72.4, 82.2):
    punched(wall, det, F, F.sv(vc), 0.85, 14.3, 15.7, holes, frame_m=WHITE)
wall_holes(wall, F, 0.0, F.L, a[4] - 0.05, RS_TOP - 0.05, OFF, holes, BRICK)

# --- mansard dormers. Mansard plane: z = Z_CORN + (u - u0) / INSET_W * (RS_TOP - Z_CORN)
IW = MS["RS_INSET_W"]


def mans_z(u):
    return Z_CORN + (u - u0) / IW * (RS_TOP - Z_CORN)


DR = Face("rowS_dormer", (u0, v1), (u0, v0))   # same frame as the front


def pointed_dormer(vc):
    s_c = DR.sv(vc)
    hw, wf, eave, peak = 0.85, 0.25, 15.55, 16.85     # front at w = +0.25 behind the wall line (u -261.05)
    wb = -(MS["RS_INSET_W"]) - 0.05                    # back at the mansard top edge
    z0 = Z_CORN - 0.05
    hs = []
    hw_ = (s_c - 0.38, s_c + 0.38, 13.95, 15.25)
    hs.append(hw_)
    wall_holes(trim, DR, s_c - hw, s_c + hw, z0, eave, -wf, hs, SLATE)
    reveal(trim, DR, hw_, -wf, -wf - 0.08, TRIM)
    glass(trim, DR, hw_, -wf - 0.08)
    frame_ring(det, DR, hw_, -wf - 0.07, 0.06, WHITE)
    bars(det, DR, hw_, -wf - 0.068, WHITE, horiz=(14.6,), t=0.05)
    # gable triangle + steep roof planes back to the mansard top
    q(trim, DR, [(s_c - hw, -wf, eave), (s_c + hw, -wf, eave), (s_c, -wf, peak)], (0, 1, 0), SLATE)
    for sgn in (-1, 1):
        q(trim, DR, [(s_c + sgn * (hw + 0.08), -wf + 0.08, eave - 0.06), (s_c, -wf + 0.08, peak + 0.06),
                     (s_c, wb, peak + 0.06), (s_c + sgn * (hw + 0.08), wb, eave - 0.06)], (sgn, 0, 0.6), SLATE)
        q(trim, DR, [(s_c + sgn * hw, -wf, z0), (s_c + sgn * hw, wb, z0), (s_c + sgn * hw, wb, eave),
                     (s_c + sgn * hw, -wf, eave)], (sgn, 0, 0), SLATE)
    # blue-grey bargeboards
    for sgn in (-1, 1):
        q(det, DR, [(s_c + sgn * (hw + 0.1), -wf + 0.1, eave - 0.12), (s_c, -wf + 0.1, peak - 0.02),
                    (s_c, -wf + 0.1, peak + 0.1), (s_c + sgn * (hw + 0.1), -wf + 0.1, eave)], (0, 1, 0), TRIM)


def shed_dormer(F, vc, wf, z0, zt, hw=0.55, wb=None, frame=WHITE):
    s_c = F.sv(vc)
    hs = [(s_c - 0.33, s_c + 0.33, z0 + 0.25, zt - 0.25)]
    wall_holes(trim, F, s_c - hw, s_c + hw, z0, zt, -wf, hs, TRIM)
    reveal(trim, F, hs[0], -wf, -wf - 0.06, TRIM)
    glass(trim, F, hs[0], -wf - 0.06)
    frame_ring(det, F, hs[0], -wf - 0.05, 0.05, frame)
    wb = wb if wb is not None else -wf - 1.2
    q(trim, F, [(s_c - hw - 0.05, -wf + 0.08, zt), (s_c + hw + 0.05, -wf + 0.08, zt), (s_c + hw + 0.05, wb, zt + 0.12),
                (s_c - hw - 0.05, wb, zt + 0.12)], (0, 0.2, 1), SLATE)
    for sgn in (-1, 1):
        q(trim, F, [(s_c + sgn * hw, -wf, z0), (s_c + sgn * hw, wb, z0), (s_c + sgn * hw, wb, zt + 0.1),
                    (s_c + sgn * hw, -wf, zt)], (sgn, 0, 0), SLATE)


for vc in (70.4, 74.6):
    pointed_dormer(vc)
for vc in (62.9, 65.9, 80.6, 83.2):
    shed_dormer(DR, vc, 0.55, 14.10, 15.45, wb=-(IW + 0.05))
# mansard top edge trim
ring_top = [(u0 + IW, v0 + MS["RS_INSET_S"]), (u1, v0 + MS["RS_INSET_S"]), (u1, v1), (u0 + IW, v1)]
for i, j in ((3, 0), (0, 1)):
    Ft = Face("rowS_top", ring_top[i], ring_top[j])
    fbox(trim, Ft, -0.05, Ft.L + 0.05, -0.02, 0.06, RS_TOP - 0.12, RS_TOP + 0.06, TRIM)
# chimneys (lidar bumps: 17.5 at u -258.0 / -253.7, v 72.6-73.2; 17.5 at -252.0, 63.2; 17.5 at v 84.2; 17.0 at v 61.2)
for uc, vc, zt, hu, hv in ((-258.0, 72.8, 17.50, 0.45, 0.40), (-253.7, 73.0, 17.47, 0.65, 0.50),
                           (-252.0, 63.2, 17.50, 0.45, 0.40), (-257.7, 84.0, 17.50, 0.45, 0.35),
                           (-253.8, 84.0, 17.55, 0.50, 0.35), (-258.2, 61.2, 17.00, 0.35, 0.30),
                           (-253.5, 61.2, 17.00, 0.35, 0.30)):
    gbox(wall, uc - hu, uc + hu, vc - hv, vc + hv, RS_TOP - 0.3, zt - 0.1, BRICK)
    gbox(trim, uc - hu - 0.06, uc + hu + 0.06, vc - hv - 0.06, vc + hv + 0.06, zt - 0.1, zt, STONE)

put(wall, "F_RowS_Walls", "FACADE_ROWS")
put(trim, "F_RowS_Trim", "FACADE_ROWS")
put(det, "D_RowS_Detail", "ROWS_DETAIL", collide=False)

# ================================================================== B. North row (taller brick house behind the stucco)
wall, det, trim = MB(), MB(), MB()
u0, u1, v0, v1 = RN
EAVE, RTOP, IWN = MS["RN_EAVE"], MS["RN_TOP"], MS["RN_INSET_W"]
z_st = MS["STUCCO_TOP"]
FW = Face("rowN_W", (u0, v1), (u0, v0))
holes = []
for vc in (88.3, 91.6):
    punched(wall, det, FW, FW.sv(vc), 0.95, 11.05, 13.35, holes, frame_m=WHITE)
wall_holes(wall, FW, -OFF, FW.L + OFF, z_st - 0.05, EAVE - 0.3, OFF, holes, BRICK)
fbox(trim, FW, -OFF, FW.L + OFF, OFF, OFF + 0.45, EAVE - 0.30, EAVE, TRIM)
s_ = 0.4
while s_ < FW.L:
    fbox(det, FW, s_ - 0.06, s_ + 0.06, OFF, OFF + 0.32, EAVE - 0.55, EAVE - 0.30, TRIM)
    s_ += 0.9
# round-headed dormers on the steep front mansard (Street View: three, white frames, arched hoods)
for vc in (87.6, 89.95, 92.3):
    s_c = FW.sv(vc)
    wf = 0.05
    hs = [(s_c - 0.33, s_c + 0.33, 14.85, 16.3)]
    wall_holes(trim, FW, s_c - 0.55, s_c + 0.55, EAVE, 16.45, -wf, hs, TRIM)
    reveal(trim, FW, hs[0], -wf, -wf - 0.07, TRIM)
    glass(trim, FW, hs[0], -wf - 0.07)
    frame_ring(det, FW, hs[0], -wf - 0.06, 0.05, WHITE)
    # arched hood: a 5-segment half ring over the dormer, back to the roof
    pts = [(s_c + 0.6 * math.cos(math.pi * k / 5), 16.45 + 0.35 * math.sin(math.pi * k / 5)) for k in range(6)]
    for k in range(5):
        (sa, za), (sb, zb_) = pts[k], pts[k + 1]
        q(trim, FW, [(sa, -wf + 0.06, za), (sb, -wf + 0.06, zb_), (sb, -IWN - 0.05, zb_), (sa, -IWN - 0.05, za)],
          ((sa + sb) / 2 - s_c, 0, (za + zb_) / 2 - 16.45), TRIM)
    trim.add([FW.P(sa, -wf + 0.06, za) for sa, za in pts], FW.N(0, 1, 0), TRIM)
    for sgn in (-1, 1):
        q(trim, FW, [(s_c + sgn * 0.55, -wf, EAVE), (s_c + sgn * 0.55, -IWN - 0.05, EAVE),
                     (s_c + sgn * 0.55, -IWN - 0.05, 16.45), (s_c + sgn * 0.55, -wf, 16.45)], (sgn, 0, 0), SLATE)
# N face over the courtyard strip: brick to the top, two rows of three windows, cornice band
FN = Face("rowN_N", (u1, v1), (u0, v1))
holes = []
for uc in (-258.6, -255.7, -252.8):
    punched(wall, det, FN, FN.sv(uc), 0.95, 11.05, 13.35, holes, frame_m=WHITE)
    punched(wall, det, FN, FN.sv(uc), 0.90, 14.55, 16.45, holes, frame_m=WHITE)
wall_holes(wall, FN, -OFF, FN.L + OFF, MS["STRIP_TOP"] - 0.05, RTOP - 0.25, OFF, holes, BRICK)
fbox(trim, FN, -OFF, FN.L + 0.55, OFF - 0.02, OFF + 0.30, RTOP - 0.25, RTOP + 0.05, TRIM)
fbox(trim, FW, -0.55, FW.L + 0.1, -IWN - 0.05, -IWN + 0.05, RTOP - 0.1, RTOP + 0.05, TRIM)
# rear ell N face (above the strip) and the rear wall of the main block above the ell
FE = Face("rowN_ellN", (MS["RN_REAR_U"][1], v1), (MS["RN_REAR_U"][0], v1))
holes = []
for uc in (-247.8, -244.8):
    punched(wall, det, FE, FE.sv(uc), 0.85, 10.55, 12.3, holes, frame_m=WHITE)
    punched(wall, det, FE, FE.sv(uc), 0.80, 13.1, 14.5, holes, frame_m=WHITE)
wall_holes(wall, FE, -OFF, FE.L + OFF, MS["STRIP_TOP"] - 0.05, 15.15, OFF, holes, BRICK)
FR = Face("rowN_E", (u1, v0), (u1, v1))
holes = []
for vc in (88.0, 91.5):
    punched(wall, det, FR, FR.sv(vc), 0.85, 15.5, 16.8, holes, frame_m=WHITE)
wall_holes(wall, FR, 0.0, FR.L, 15.15, RTOP - 0.05, OFF, holes, BRICK)
for uc, zt in ((-257.0, 18.9), (-252.3, 19.1)):      # chimneys on the S edge (lidar 18.4-19.6)
    gbox(wall, uc - 0.5, uc + 0.5, v0 + 0.05, v0 + 0.85, RTOP - 0.3, zt - 0.1, BRICK)
    gbox(trim, uc - 0.56, uc + 0.56, v0 - 0.01, v0 + 0.91, zt - 0.1, zt, STONE)
put(wall, "F_RowN_Walls", "FACADE_ROWN")
put(trim, "F_RowN_Trim", "FACADE_ROWN")
put(det, "D_RowN_Detail", "ROWN_DETAIL", collide=False)

# ================================================================== C. Stucco block (EatUnique Cafe / Craig Center entry)
wall, det, trim = MB(), MB(), MB()
ST = MS["STUCCO_ENTRY"]
FW = Face("stucco_W", (-265.3, ST[2]), (-265.3, 84.4))
gw_ = FW.g(5.0)
holes = []
# EatUnique storefront (S half): picture window + glass door under a dark awning
for (va, vb, za, zb_, vert) in ((85.2, 88.9, 6.25, 8.55, (86.45, 87.65)), (89.2, 90.3, gw_ + 0.02, 8.55, ())):
    sa, sb = sorted((FW.sv(va), FW.sv(vb)))
    h = (sa, sb, za, zb_)
    holes.append(h)
    reveal(wall, FW, h, OFF, G_W, STUCCO, sill=za > gw_ + 0.1)
    glass(wall, FW, h, G_W)
    frame_ring(det, FW, h, G_W + 0.01, 0.07, DARK)
    if vert:
        bars(det, FW, h, G_W + 0.012, DARK, vert=[FW.sv(x) for x in vert], t=0.07)
    else:
        bars(det, FW, h, G_W + 0.012, DARK, horiz=(8.0,), t=0.07)
# N half: big picture window
sa, sb = sorted((FW.sv(90.9), FW.sv(93.9)))
h = (sa, sb, 6.35, 8.55)
holes.append(h)
reveal(wall, FW, h, OFF, G_W, STUCCO)
glass(wall, FW, h, G_W)
frame_ring(det, FW, h, G_W + 0.01, 0.07, DARK)
bars(det, FW, h, G_W + 0.012, DARK, vert=(sum(h[:2]) / 2,), t=0.07)
wall_holes(wall, FW, -OFF, FW.L + OFF, gw_ - 0.4, MS["STUCCO_TOP"], OFF, holes, STUCCO)
# awning over the EatUnique window and door (dark fabric, front valance carries the lettering)
sa, sb = sorted((FW.sv(85.0), FW.sv(90.5)))
q(trim, FW, [(sa, OFF, 9.35), (sb, OFF, 9.35), (sb, OFF + 1.05, 8.95), (sa, OFF + 1.05, 8.95)], (0, 0.4, 1), S_DARK)
q(trim, FW, [(sa, OFF, 8.95), (sb, OFF, 8.95), (sb, OFF + 1.05, 8.95), (sa, OFF + 1.05, 8.95)], (0, 0, -1), S_DARK)
for s_e in (sa, sb):
    q(trim, FW, [(s_e, OFF, 8.95), (s_e, OFF + 1.05, 8.95), (s_e, OFF, 9.35)], (1 if s_e == sb else -1, 0, 0), S_DARK)
sign("eatunique", FW, sa + 0.3, sb - 0.3, 8.62, 8.95, OFF + 1.02, OFF + 1.07, S_DARK,
     "awning valance; Street View shows '...unique' (the tree hides the start); business EatUnique Cafe")
# front coping / parapet (lidar 10.6 at the front edge)
FN_ = Face("stucco_N", (-256.4, 96.3), (-263.7, 96.3))
# (review fix 6) both copings run over the corner entry head (u -265.3 .. -263.7, v 94.4 .. 96.3) and meet at the NW corner
for F, sA, sB in ((FW, FW.sv(96.3) - OFF, FW.L + OFF), (FN_, -0.3, FN_.sv(-265.3) + OFF)):
    fbox(trim, F, sA, sB, -0.25, OFF + 0.05, MS["STUCCO_TOP"] - 0.05, 10.60, STUCCO)
    fbox(trim, F, sA - 0.03, sB + 0.03, -0.28, OFF + 0.08, 10.60, 10.66, STONE)
# corner entry: recess walls, slim dark column at the corner, door + sidelight at the back, two steps
z_e = gz_uv(-266.0, 95.3)
z_fl = z_e + 0.34
rE = (-265.3, -263.7, ST[2], 96.3)
gbox(wall, rE[0], rE[1], rE[2], rE[3], z_e - 0.3, z_fl, STONE, sides="T")
gbox(wall, rE[0] - 0.32, rE[0], rE[2] + 0.2, rE[3], z_e - 0.3, z_e + 0.17, STONE)
gbox(wall, rE[0], rE[1], rE[3], rE[3] + 0.32, z_e - 0.3, z_e + 0.17, STONE)
FD = Face("stucco_entry", (rE[1], rE[3]), (rE[1], rE[2]))          # back wall of the recess, facing W
hd = (FD.sv(95.95), FD.sv(94.75), z_fl, z_fl + 2.3)
hd = (min(hd[:2]), max(hd[:2]), hd[2], hd[3])
glass(det, FD, hd, 0.06)
frame_ring(det, FD, hd, 0.07, 0.07, DARK)
bars(det, FD, hd, 0.072, DARK, vert=(hd[0] + 0.45,), horiz=(z_fl + 2.0,), t=0.06)
cyl(wall, *G(-265.15, 96.15), 0.09, z_fl, ST[4], DARK, 8)
# N face (to the courtyard): plain stucco, small window, intercom box by the Berry Fresh door
holes = []
punched(wall, det, FN_, FN_.sv(-260.6), 1.2, 6.6, 8.2, holes, wall_m=STUCCO, frame_m=DARK, rail=False, sill=False,
        lintel=False)
wall_holes(wall, FN_, 0.0, FN_.L, gz_uv(-260, 97) - 0.4, MS["STUCCO_TOP"] - 0.05, OFF, holes, STUCCO)
# (review fix 7) grey utility box low on the return next to the Berry Fresh door (owner photo: bottom ~0.3 m above the
# floor, ~0.25 x 0.7 m) with a conduit running up the wall
_zb = gz_uv(-256.8, 96.9) + 0.03
fbox(det, FN_, 0.25, 0.50, OFF, OFF + 0.10, _zb + 0.30, _zb + 1.00, METAL)
fbox(det, FN_, 0.36, 0.40, OFF, OFF + 0.04, _zb + 1.00, 8.60, METAL)
put(wall, "F_Stucco_Walls", "FACADE_STUCCO")
put(trim, "F_Stucco_Trim", "FACADE_STUCCO")
put(det, "D_Stucco_Detail", "STUCCO_DETAIL", collide=False)

# ================================================================== D. Courtyard: Berry Fresh II storefront, back wall,
# pergola, planters, sign boards, pavers
wall, det, trim, plants = MB(), MB(), MB(), MB()
zc = gz_uv(-260.0, 100.0)                 # courtyard paving ~5.75
Z_PAV = zc + 0.03                          # reference level for planters / posts / back wall (all reach below grade)


def gzb(u, v):
    """bilinear DEM at a G point"""
    x, y = G(u, v)
    fx, fy = (x - _d["x0"]) / _d["cell"], (y - _d["y0"]) / _d["cell"]
    i, j = int(math.floor(fx)), int(math.floor(fy))
    ax, ay = fx - i, fy - j

    def Z(ii, jj):
        ii = min(max(ii, 0), _d["nx"] - 1)
        jj = min(max(jj, 0), _d["ny"] - 1)
        return _d["z"][jj * _d["nx"] + ii]
    return ((Z(i, j) * (1 - ax) + Z(i + 1, j) * ax) * (1 - ay) + (Z(i, j + 1) * (1 - ax) + Z(i + 1, j + 1) * ax) * ay)


def pave(mb, u0, u1, v0, v1, m, step=1.0, skirt=0.25, edges="NSEW"):
    """(review fix 2) paving that follows the DEM: ~1 m quads with corners at grade + 0.03, skirts on the open edges"""
    nu, nv = max(1, round((u1 - u0) / step)), max(1, round((v1 - v0) / step))
    us = [u0 + (u1 - u0) * i / nu for i in range(nu + 1)]
    vs = [v0 + (v1 - v0) * j / nv for j in range(nv + 1)]
    h = {(i, j): gzb(us[i], vs[j]) + 0.03 for i in range(nu + 1) for j in range(nv + 1)}
    for i in range(nu):
        for j in range(nv):
            mb.add([gv(us[i], vs[j], h[i, j]), gv(us[i + 1], vs[j], h[i + 1, j]),
                    gv(us[i + 1], vs[j + 1], h[i + 1, j + 1]), gv(us[i], vs[j + 1], h[i, j + 1])], (0, 0, 1), m)
    for e, pts, nrm in (("W", [(0, j) for j in range(nv + 1)], gdir(-1, 0)),
                        ("E", [(nu, j) for j in range(nv + 1)], gdir(1, 0)),
                        ("S", [(i, 0) for i in range(nu + 1)], gdir(0, -1)),
                        ("N", [(i, nv) for i in range(nu + 1)], gdir(0, 1))):
        if e not in edges:
            continue
        for (a_, b_) in zip(pts[:-1], pts[1:]):
            pa, pb = gv(us[a_[0]], vs[a_[1]], h[a_]), gv(us[b_[0]], vs[b_[1]], h[b_])
            mb.add([pa, pb, pb - Vector((0, 0, skirt)), pa - Vector((0, 0, skirt))], nrm, m)


Z_SILL = gzb(-256.55, 97.5) + 0.03         # paving level at the Berry Fresh door (~5.62)
# --- Berry Fresh II: door bay in the stucco face at u -256.4 (massing face at -256.1), v 96.3 .. 98.9
FB = Face("berry_W", (-256.4, 98.9), (-256.4, 96.3))     # s = 98.9 - v
OPEN = (FB.sv(98.55), FB.sv(96.42), Z_SILL, 8.75)        # the opening, left (N) to right (S), sill at the paving
hb = (OPEN[0], OPEN[1], OPEN[2], OPEN[3])
DEP = 0.27                                                 # storefront set back in the opening
wall_holes(wall, FB, 0.0, FB.sv(96.3), Z_SILL - 0.3, MS["STRIP_TOP"], 0.0, [hb], STUCCO)
reveal(wall, FB, hb, 0.0, -DEP, STUCCO, sill=False)
# parapet to 10.1 over the storefront (lidar 10.0-10.1 along v 97-98.5), stucco with a light cap
fbox(trim, FB, 0.0, FB.sv(96.3), -0.32, 0.0, MS["STRIP_TOP"] - 0.02, 10.08, STUCCO)
fbox(trim, FB, -0.02, FB.sv(96.3) + 0.02, -0.28, 0.03, 10.08, 10.13, STONE)
# black aluminium storefront: left sidelight (301 305), door, right sidelight, full-width transom
w_sf = -DEP
s_l, s_r = hb[0], hb[1]
# (review fix 1, owner photo): N sidelight ~0.63 / door 0.86 / S sidelight ~0.64 under a common head at sill + 2.10,
# a solid light-grey header (0.24 m), one dark bar, then ONE full-width transom pane up to the 0.08 frame (8.67).
s_d0, s_d1 = FB.sv(97.92), FB.sv(97.06)
Z_H = Z_SILL + 2.10
glass(wall, FB, (s_l, s_r, Z_SILL, 8.75), w_sf)
frame_ring(det, FB, (s_l, s_r, Z_SILL, 8.75), w_sf + 0.01, 0.08, DARK)
bars(det, FB, (s_l, s_r, Z_SILL, Z_H), w_sf + 0.012, DARK, vert=(s_d0, s_d1), horiz=(Z_SILL + 0.12,), t=0.08)
fbox(det, FB, s_l, s_r, w_sf + 0.005, w_sf + 0.05, Z_H, Z_H + 0.24, METAL)                  # header panel
bars(det, FB, (s_l, s_r, Z_H, 8.75), w_sf + 0.012, DARK, horiz=(Z_H + 0.27,), t=0.06)
fbox(det, FB, s_d0 + 0.08, s_d0 + 0.12, w_sf + 0.02, w_sf + 0.12, Z_SILL + 0.95, Z_SILL + 1.85, METAL)   # pull handle
fbox(det, FB, s_l, s_r, w_sf - 0.02, w_sf + 0.12, Z_SILL - 0.01, Z_SILL + 0.03, DARK)       # threshold
# brick pier with a downspout on the left (N), stucco return on the right is the stucco block's N wall
fbox(wall, FB, FB.sv(98.9) - 0.0, FB.sv(98.55), 0.0, 0.08, Z_PAV - 0.3, 9.65, BUFF)
cyl(det, *G(-256.32, 98.78), 0.05, Z_PAV, 9.55, METAL, 6)
# BERRY [strawberry] FRESH (red letters with white outline, one line) and "frozen yogurt" on the maroon swoosh band
sign("BERRY", FB, FB.sv(98.53), FB.sv(97.62), 9.40, 9.76, 0.0, 0.05, STUCCO,
     "red channel letters, white outline (owner photo Feb 2026)")
sign("FRESH", FB, FB.sv(97.24), FB.sv(96.40), 9.40, 9.76, 0.0, 0.05, STUCCO,
     "red channel letters, white outline (owner photo Feb 2026)")
sign("frozen yogurt", FB, FB.sv(98.55), FB.sv(96.42), 9.05, 9.36, 0.0, 0.05, S_MAROON,
     "white script on the maroon / purple swoosh band (owner photo)")
sign("301\n305", FB, FB.sv(98.42), FB.sv(98.05), Z_SILL + 1.25, Z_SILL + 1.55, w_sf + 0.02, w_sf + 0.025, GLASS,
     "white vinyl numerals on the N sidelight (owner photo)")
# the strawberry: a faceted red berry with a green leaf cap between BERRY and FRESH
bx, by = G(-256.47, 97.43)
blob(det, bx, by, 9.55, 0.10, 0.10, 0.17, S_RED, seed=1.3)
for k in range(5):
    ang = 2 * math.pi * k / 5
    cx_, cy_ = bx + 0.09 * math.cos(ang), by + 0.09 * math.sin(ang)
    det.add([(bx, by, 9.70), (cx_, cy_, 9.74), (bx + 0.05 * math.cos(ang + 0.6), by + 0.05 * math.sin(ang + 0.6), 9.80)],
            (0, 0, 1), SHRUB)
# (review fix 5) dark gooseneck lamp over the strawberry: arm out of the parapet face at 10.0, 0.2 m shade at 9.95
_arm = [(-256.40, 10.00), (-256.50, 10.16), (-256.66, 10.15), (-256.75, 10.03)]
for (ua, za), (ub_, zb_) in zip(_arm[:-1], _arm[1:]):
    for dv_, dz_ in ((0.015, 0.0), (-0.015, 0.0)):
        det.add([gv(ua, 97.43 + dv_, za - 0.015), gv(ub_, 97.43 + dv_, zb_ - 0.015), gv(ub_, 97.43 + dv_, zb_ + 0.015),
                 gv(ua, 97.43 + dv_, za + 0.015)], gdir(0, 1 if dv_ > 0 else -1), DARK)
    det.add([gv(ua, 97.415, za + 0.015), gv(ub_, 97.415, zb_ + 0.015), gv(ub_, 97.445, zb_ + 0.015),
             gv(ua, 97.445, za + 0.015)], (0, 0, 1), DARK)
_lx, _ly = G(-256.75, 97.43)
cyl(det, _lx, _ly, 0.10, 9.92, 9.99, DARK, 6)
det.add([(_lx + 0.10 * math.cos(math.pi * k / 3), _ly + 0.10 * math.sin(math.pi * k / 3), 9.92) for k in range(6)],
        (0, 0, -1), DARK)

# --- back wall N of it (u -256.4, v 98.9 .. 103.6): tan brick, blue-grey framed window, basket-weave parapet
FB2 = Face("courtyard_E", (-256.4, 103.6), (-256.4, 98.9))
hw2 = (FB2.sv(101.95), FB2.sv(99.45), Z_PAV + 0.45, 8.05)
hw2 = (min(hw2[:2]), max(hw2[:2]), hw2[2], hw2[3])
wall_holes(wall, FB2, 0.0, FB2.L, Z_PAV - 0.3, 9.70, OFF, [hw2], BUFF)
reveal(wall, FB2, hw2, OFF, G_W, BUFF)
glass(wall, FB2, hw2, G_W)
frame_ring(det, FB2, hw2, G_W + 0.01, 0.10, TRIM)
bars(det, FB2, hw2, G_W + 0.012, TRIM, vert=((hw2[0] + hw2[1]) / 2,), horiz=(7.3,), t=0.08)
fbox(wall, FB2, hw2[0] - 0.1, hw2[1] + 0.1, OFF, OFF + 0.08, hw2[2] - 0.08, hw2[2], STONE)
# basket weave: 0.3 m squares in a checker, alternate ones 3 cm proud (z 8.85 .. 9.65)
for i in range(int(FB2.L / 0.3)):
    for j in range(3):
        if (i + j) % 2 == 0:
            fbox(trim, FB2, i * 0.3 + 0.01, i * 0.3 + 0.29, OFF, OFF + 0.03, 8.85 + j * 0.27, 9.10 + j * 0.27, BUFF,
                 "FTDLR")
fbox(trim, FB2, -0.02, FB2.L + 0.02, -0.2, OFF + 0.05, 9.70, 9.76, STONE)
gbox(wall, -256.4 + 0.0, -256.0, 98.9, 103.6, MS["BF"][4] - 0.05, 9.70, BUFF, sides="ET")   # parapet thickness

# --- pergola: dark grey steel (lidar points z 8.4-8.55): one beam from the sidewalk edge to the back wall along the S
#     edge of the walk (v 98.0-99.0, u -265 .. -258) and a cross beam near the back wall (u -258 .. -257, v 97 .. 102.5)
#     tied into the wall; posts at the front end and the N end.
#     The main beam bears on the tan brick pier N of the Berry Fresh door (v 98.55 .. 98.9), so it never crosses the
#     storefront (the owner photo shows no beam in front of the transom).
PZ = 8.55
gbox(det, -265.0, -256.4, 98.62, 98.82, PZ - 0.30, PZ, DARK)
# (review fix 4) the canopy over the back-wall window is a flat layer at 8.56-8.90 over u -258.7 .. -256.0,
# v 100.0 .. 102.7: cross beam at u -258.75 .. -258.55 (top 8.80), purlins from it to the wall (tops 8.85)
gbox(det, -258.75, -258.55, 98.62, 102.6, 8.50, 8.80, DARK)
for vb_ in (100.2, 100.9, 101.6, 102.5):
    gbox(det, -258.55, -256.4, vb_ - 0.05, vb_ + 0.05, 8.65, 8.85, DARK)
for ub in (-264.0, -262.6, -261.2, -259.8, -258.4):        # short purlins over the S planter edge
    gbox(det, ub - 0.05, ub + 0.05, 98.2, 99.25, PZ, PZ + 0.10, DARK)
for (pu, pv, pt) in ((-264.9, 98.72, PZ - 0.30), (-258.65, 102.5, 8.50)):
    gbox(wall, pu - 0.08, pu + 0.08, pv - 0.08, pv + 0.08, Z_PAV - 0.25, pt, DARK)   # posts collide

# --- planters: split-face block walls 0.5 m with rose bushes (S along the stucco wall, N along the IDC wall)
for (pu0, pu1, pv0, pv1) in ((-263.5, -258.6, 96.3, 98.3), (-265.0, -259.4, 102.45, 103.6)):
    gbox(wall, pu0, pu1, pv0, pv1, Z_PAV - 0.2, Z_PAV + 0.48, BLOCK, top_m=SHRUB)
    n = int((pu1 - pu0) / 0.9)
    for k in range(n):
        cxu = pu0 + 0.45 + k * (pu1 - pu0 - 0.9) / max(n - 1, 1)
        bx, by = G(cxu, (pv0 + pv1) / 2)
        blob(plants, bx, by, Z_PAV + 0.85, 0.48, 0.48, 0.45 + 0.1 * (k % 2), SHRUB, seed=k)
# brick pavers following the grade (falls ~0.25 m from the sidewalk to the back wall): the walk, the strip by the
# corner entry, the patch in front of the Berry Fresh door and the strip N of the N planter's E end
pave(wall, -265.3, -256.4, 98.3, 102.45, BRICK)
pave(wall, -265.3, -263.5, 96.3, 98.3, BRICK, edges="WSE")
pave(wall, -258.6, -256.4, 96.3, 98.3, BRICK, edges="WSE")
pave(wall, -259.4, -256.4, 102.45, 103.54, BRICK, edges="NEW")

# --- free-standing sign boards near the courtyard mouth (Street View Sep 2026), all facing Craig St (W)
# They stand in the S rose planter: FROZEN YOGURT on the left (N), WELCOME STUDENTS on the right, CRAIG CENTER over it.
FSB = Face("courtyard_signs", (-262.9, 98.3), (-262.9, 96.3))
for vp in (96.45, 98.2):                              # two dark posts and a dark slatted backing board
    gbox(wall, -262.95, -262.85, vp - 0.05, vp + 0.05, Z_PAV - 0.2, 8.25, DARK)
fbox(wall, FSB, FSB.sv(98.25), FSB.sv(96.4), -0.06, 0.0, 6.15, 7.45, DARK)
sign("FROZEN\nYOGURT", FSB, FSB.sv(98.2), FSB.sv(97.15), 6.40, 7.35, 0.0, 0.04, S_PURPLE,
     "purple / navy board with ice-cream cone graphics")
sign("WELCOME\nSTUDENTS", FSB, FSB.sv(97.1), FSB.sv(96.45), 6.25, 7.05, 0.0, 0.04, WHITE,
     "white / pink board, a smaller line below not legible")
sign("CRAIG\nCENTER\n^^301-303-305\n^^South Craig Street", FSB, FSB.sv(97.15), FSB.sv(96.42), 7.45, 8.20, 0.0, 0.05,
     S_DARK, "navy post sign, white serif capitals; the address line is small but legible")
sign("(small white arrow sign over the FROZEN YOGURT board: '<- IR...', the rest hidden)", FSB, FSB.sv(98.15),
     FSB.sv(97.35), 7.42, 7.62, 0.0, 0.03, WHITE)
put(wall, "C_Courtyard", "COURTYARD")
put(trim, "F_Courtyard_Trim", "COURTYARD")
put(det, "D_Courtyard_Detail", "COURTYARD_DETAIL", collide=False)
put(plants, "D_Courtyard_Roses", "COURTYARD_DETAIL", collide=False)

# ================================================================== E. Irish Design Center
wall, det, trim = MB(), MB(), MB()
u0, u1, v0, v1 = MS["IDC"]
ZC, ITOP, II = MS["IDC_CORNICE"], MS["IDC_TOP"], MS["IDC_INSET"]
FW = Face("idc_W", (u0, v1), (u0, v0))          # s = v1 - v
g_i = FW.g(3.0)
SF_TOP, Z_SFC = 9.15, 9.40                       # shopfront fascia top, shopfront cornice top
# bays from S to N (v): corner pilaster, S window, pilaster, door, pilaster, N window, corner pilaster
BAYS_I = [("w", 104.0, 105.25), ("d", 105.6, 106.75), ("w", 107.1, 109.35)]
PIL = [(103.6, 104.0), (105.25, 105.6), (106.75, 107.1), (109.35, 109.75)]
OFFI = 0.15
holes = []
for kind, va, vb in BAYS_I:
    sa, sb = sorted((FW.sv(va), FW.sv(vb)))
    if kind == "w":
        h = (sa, sb, g_i + 0.50, 8.30)
        holes.append(h)
        reveal(wall, FW, h, OFFI, 0.04, TRIM)
        glass(wall, FW, h, 0.04)
        frame_ring(det, FW, h, 0.05, 0.07, TRIM)
        fbox(wall, FW, sa + 0.08, sb - 0.08, OFFI, OFFI + 0.03, g_i + 0.10, g_i + 0.42, TRIM, "FTDLR")   # bulkhead panel
    else:
        h = (sa, sb, g_i + 0.02, 8.30)
        holes.append(h)
        reveal(wall, FW, h, OFFI, 0.04, TRIM, sill=False)
        glass(wall, FW, h, 0.04)
        frame_ring(det, FW, h, 0.05, 0.09, TRIM)
        bars(det, FW, h, 0.052, TRIM, horiz=(7.25, 7.75), t=0.10)
    sign("IRISH\n^^design center", FW, sa - 0.02, sb + 0.02, 8.40, SF_TOP, OFFI, OFFI + 0.04, S_GREEN,
         "white serif 'IRISH' with the Celtic triskele logo on the left, 'design center' below, on green")
wall_holes(wall, FW, -OFFI, FW.L + OFFI, g_i - 0.3, Z_SFC, OFFI, holes, TRIM)
for va, vb in PIL:
    sa, sb = sorted((FW.sv(va), FW.sv(vb)))
    fbox(trim, FW, sa, sb, OFFI, OFFI + 0.10, g_i - 0.2, SF_TOP, TRIM)
fbox(trim, FW, -OFFI - 0.1, FW.L + OFFI, OFFI, OFFI + 0.30, SF_TOP, Z_SFC, TRIM)
# tan brick band and the main blue-grey cornice under the mansard
wall_holes(wall, FW, -0.1, FW.L + 0.1, Z_SFC, ZC - 0.25, 0.08, [], BUFF)
fbox(trim, FW, -0.45, FW.L + 0.1, 0.08, 0.45, ZC - 0.25, ZC + 0.05, TRIM)
# green blade sign at the S corner (bracket + panel perpendicular to the front)
fbox(det, FW, FW.sv(103.85) - 0.02, FW.sv(103.85) + 0.02, OFFI, OFFI + 0.75, 9.0, 9.05, DARK)
FBL = Face("idc_blade", (u0 - 0.85, 103.85), (u0 - 0.2, 103.85))
sign("(green blade sign: triskele logo and 'IRISH design center' set vertically)", FBL, 0.0, FBL.L, 7.95, 8.95,
     -0.02, 0.02, S_GREEN)


def mansard_dormer(F, sc, hw, z0, zt, paired, wf=0.05, back=None):
    hs = [(sc - hw + 0.12, sc + hw - 0.12, z0 + 0.25, zt - 0.2)]
    wall_holes(trim, F, sc - hw, sc + hw, z0, zt, -wf, hs, TRIM)
    reveal(trim, F, hs[0], -wf, -wf - 0.06, TRIM)
    glass(trim, F, hs[0], -wf - 0.06)
    frame_ring(det, F, hs[0], -wf - 0.05, 0.05, WHITE)
    bars(det, F, hs[0], -wf - 0.048, WHITE, vert=((sc,) if paired else ()), horiz=((hs[0][2] + hs[0][3]) / 2,), t=0.05)
    back = back if back is not None else -II - 0.05
    q(trim, F, [(sc - hw - 0.08, -wf + 0.12, zt), (sc + hw + 0.08, -wf + 0.12, zt), (sc + hw + 0.08, back, zt + 0.15),
                (sc - hw - 0.08, back, zt + 0.15)], (0, 0.3, 1), SLATE)
    for sgn in (-1, 1):
        q(trim, F, [(sc + sgn * hw, -wf, z0), (sc + sgn * hw, back, z0), (sc + sgn * hw, back, zt + 0.1),
                    (sc + sgn * hw, -wf, zt)], (sgn, 0, 0), SLATE)


for vc in (105.3, 108.1):        # two dormers with paired sashes facing Craig
    mansard_dormer(FW, FW.sv(vc), 0.75, ZC + 0.1, 12.35, True)
FNI = Face("idc_N", (u1, v1), (u0, v1))        # Winthrop face, s = u1 - u
holes = []
wall_holes(wall, FNI, -0.1, FNI.L + 0.1, FNI.g(3.0) - 0.4, ZC - 0.25, 0.08, holes, TAN)
for uc in (-262.6, -259.6, -256.9):            # flat pilaster strips between the tan panels
    fbox(trim, FNI, FNI.sv(uc) - 0.15, FNI.sv(uc) + 0.15, 0.08, 0.16, FNI.g(FNI.sv(uc)) - 0.2, ZC - 0.25, TAN)
fbox(trim, FNI, -0.1, FNI.L + 0.45, 0.08, 0.45, ZC - 0.25, ZC + 0.05, TRIM)
cyl(det, *G(-259.3, v1 + 0.15), 0.05, FNI.g(FNI.sv(-259.3)), ZC - 0.25, METAL, 6)
for uc, paired in ((-262.0, False), (-258.4, True)):
    mansard_dormer(FNI, FNI.sv(uc), 0.75 if paired else 0.45, ZC + 0.1, 12.35, paired)
# S face over the courtyard (tan brick, plain) with a light coping; top trim along the mansard top edge
FSI = Face("idc_S", (u0, v0), (u1, v0))
wall_holes(wall, FSI, -0.1, FSI.L, Z_PAV - 0.3, ZC, 0.06, [], BUFF)
fbox(trim, FSI, -0.1, FSI.L, -0.2, 0.12, ZC, ZC + 0.08, STONE)
for (pa, pb) in (((u0 + II, v1 - II), (u0 + II, v0)), ((u1, v1 - II), (u0 + II, v1 - II))):
    Ft = Face("idc_top", pa, pb)
    fbox(trim, Ft, -0.05, Ft.L + 0.05, -0.02, 0.06, ITOP - 0.12, ITOP + 0.05, TRIM)
put(wall, "F_IDC_Walls", "FACADE_IDC")
put(trim, "F_IDC_Trim", "FACADE_IDC")
put(det, "D_IDC_Detail", "IDC_DETAIL", collide=False)

# ================================================================== F. Winthrop St block and the low back building
wall, det, trim = MB(), MB(), MB()
W_ = MS["WIN"]
FWN = Face("winthrop_N", (W_[1], W_[3]), (W_[0], W_[3]))    # s = -245.2 - u
holes = []
for uc in (-247.3, -250.9, -253.35):          # three ground windows with segmental arched heads, dark frames
    sc = FWN.sv(uc)
    gl = FWN.g(sc)
    h = (sc - 0.48, sc + 0.48, gl + 1.15, gl + 2.95)
    holes.append(h)
    reveal(wall, FWN, h, OFF, G_W, TAN)
    glass(wall, FWN, h, G_W)
    frame_ring(det, FWN, h, G_W + 0.01, 0.07, DARK)
    bars(det, FWN, h, G_W + 0.012, DARK, vert=(sc - 0.16, sc + 0.16), horiz=(gl + 2.05,), t=0.03)
    arc = [(sc + 0.62 * math.cos(math.pi * k / 4), gl + 2.95 + 0.22 * math.sin(math.pi * k / 4)) for k in range(5)]
    for k in range(4):
        (sa, za), (sb, zb_) = arc[k], arc[k + 1]
        q(trim, FWN, [(sa, OFF, za), (sb, OFF, zb_), (sb, OFF + 0.05, zb_), (sa, OFF + 0.05, za)], (0, 0, 1), TRIM)
    trim.add([FWN.P(sa, OFF + 0.05, za) for sa, za in arc], FWN.N(0, 1, 0), TRIM)
    fbox(wall, FWN, sc - 0.58, sc + 0.58, OFF - 0.02, OFF + 0.07, gl + 1.05, gl + 1.15, TRIM)
for uc in (-247.4, -249.55, -251.3, -253.2):  # four upper sashes, white frames, grey surrounds
    sc = FWN.sv(uc)
    gl = FWN.g(sc)
    punched(wall, det, FWN, sc, 0.85, gl + 4.05, gl + 5.6, holes, wall_m=TAN, frame_m=WHITE, lintel=False)
    frame_ring(trim, FWN, (sc - 0.53, sc + 0.53, gl + 3.95, gl + 5.7), OFF + 0.02, 0.10, TRIM)
g0 = FWN.g(0.5)
wall_holes(wall, FWN, -OFF, FWN.L + 0.05, g0 - 0.5, W_[4] - 0.3, OFF, holes, TAN)
fbox(trim, FWN, -OFF, FWN.L + 0.05, OFF, OFF + 0.30, W_[4] - 0.30, W_[4] + 0.05, TRIM)
# white side door at the E end and the low white building behind (black glazed doors)
F2 = Face("shed2_N", (-241.15, 108.5), (-243.4, 108.5))
gl = F2.g(1.0)
hd = (0.35, 1.9, gl + 0.02, gl + 2.45)
wall_holes(wall, F2, -OFF, F2.L + OFF, gl - 0.4, MS["SHED2"][4], OFF, [hd], WHITE)
reveal(wall, F2, hd, OFF, G_W, WHITE, sill=False)
glass(wall, F2, hd, G_W)
frame_ring(det, F2, hd, G_W + 0.01, 0.08, DARK)
bars(det, F2, hd, G_W + 0.012, DARK, vert=(1.125,), horiz=(gl + 2.05,), t=0.08)
FE2 = Face("winthrop_E", (W_[1], 105.7), (W_[1], W_[3]))
gl = FE2.g(2.0)
hd = (FE2.L - 1.6, FE2.L - 0.7, gl + 0.02, gl + 2.15)
wall_holes(wall, FE2, 0.0, FE2.L + OFF, gl - 0.4, W_[4] - 0.3, OFF, [hd], TAN)
reveal(wall, FE2, hd, OFF, G_W, TAN, sill=False)
fbox(wall, FE2, hd[0], hd[1], G_W, G_W + 0.03, hd[2], hd[3], WHITE)
put(wall, "F_Winthrop_Walls", "FACADE_WINTHROP")
put(trim, "F_Winthrop_Trim", "FACADE_WINTHROP")
put(det, "D_Winthrop_Detail", "WINTHROP_DETAIL", collide=False)

# ================================================================== G. Roofs: copings and rooftop units
roof, rdet = MB(), MB()


def coping(ring, zt, m=STONE, w=0.3):
    n = len(ring)
    for i in range(n):
        F = Face("cop", ring[i], ring[(i + 1) % n])
        fbox(roof, F, -0.02, F.L + 0.02, -w, 0.04, zt - 0.02, zt + 0.10, m)


coping(MS["STRIP"], MS["STRIP_TOP"], STUCCO)
coping(MS["LOW_E"], MS["LOW_E_TOP"], STUCCO)
for nm in ("BF_E", "SHED1", "SHED2"):
    a = MS[nm]
    coping([(a[0], a[2]), (a[1], a[2]), (a[1], a[3]), (a[0], a[3])], a[4], STUCCO)
a = MS["WIN"]
coping([(a[0], a[2]), (a[1], a[2]), (a[1], a[3]), (a[0], a[3])], a[4], TRIM, 0.2)
a = MS["LINK"]
coping([(a[0], a[2]), (a[1], a[2]), (a[1], a[3]), (a[0], a[3])], a[4], STONE)
# rear ell copings
for a in [MS["RS_REAR"]] + MS["RS_REAR_HI"]:
    coping([(a[0], a[2]), (a[1], a[2]), (a[1], a[3]), (a[0], a[3])], a[4], STONE, 0.25)
# rooftop units: the grey box on the strip (lidar 10.65), a condenser on the BF roof, vents on the rows
a = MS["STRIP_UNIT"]
for k in range(3):
    gbox(rdet, a[0] + 0.25 + k * 0.95, a[0] + 1.0 + k * 0.95, a[2] + 0.25, a[3] - 0.25, a[4] - 0.02, a[4] + 0.03, DARK,
         sides="T")
gbox(roof, -255.2, -254.1, 100.2, 101.4, MS["BF"][4], MS["BF"][4] + 0.85, METAL)
gbox(roof, -248.5, -247.4, 100.0, 101.2, MS["BF_E"][4], MS["BF_E"][4] + 0.75, METAL)
for uc, vc in ((-256.0, 66.0), (-255.0, 78.5), (-256.5, 90.0), (-253.0, 91.5), (-259.5, 106.5), (-257.0, 108.0)):
    top_z = MS["RS_TOP"] if vc < 85 else (MS["RN_TOP"] if vc < 94 else MS["IDC_TOP"])
    cyl(rdet, *G(uc, vc), 0.12, top_z, top_z + 0.55, METAL, 6)
put(roof, "R_Roofs", "ROOFS")
put(rdet, "R_Roof_Detail", "ROOFS_DETAIL", collide=False)


# ================================================================== H. UVs, report, verify, save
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
    for o in (_all_objs(c) if c is not top else c.objects):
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
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" for m in o.data.materials if m}))
for s in SIGNS:
    ob = bpy.data.objects[s[0]]
    print("SIGN", s[0], repr(s[1]), s[2], s[3], len(ob.data.polygons) * 2, "|", s[4])
g = {"REF_JSON": os.path.join(ROOT, "blender", "reference", SLUG, "ref.json"), "MODEL_COLLECTION": TOP,
     "__name__": "__v__"}
exec(open(os.path.join(ROOT, "blender", "scripts", "verify_against_lidar.py")).read(), g)
r = dict(g["result"])
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

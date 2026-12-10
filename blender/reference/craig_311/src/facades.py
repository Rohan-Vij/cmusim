# 311 S. Craig St. (CMU map code CA), OSM way/44156182: facades, roofs.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_311.blend \
#       --python blender/reference/craig_311/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_311_MASSING with the corner loggias cut, no verify / save); 2. rebuilds every
# other child collection of CRAIG_311; 3. box UVs; 4. stats, lidar check, save.
#
# Method (as craig_center): every elevation gets a painted skin OFF proud of its massing face with recessed openings
# (reveals back to the glass just in front of the massing face), so the massing stays the shadow / collider source and
# the roof fit is unchanged. The corner loggias are real voids in the massing (massing.py VOIDS); the skin has matching
# holes and the loggia back walls get glazing.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024 pano 9yha8iaNUYSALsIOPHtvgQ "4612 Filmore St" (Filmore St, opposite the S face), headings
#     345 / 10: three storeys of windows over a grey split-face block plinth; two large white-framed windows per storey
#     (4 lights wide, a transom light over three rows), a wide plain pier between them; at both corners a stack of three
#     open bays (Craig Center's brick, the brick house and the sky show through: open on both faces), slim corner pier;
#     a thin horizontal joint at each floor line; plain parapet, no cornice; no door or sign on this face.
#   Street View Nov 2020 panos VVgrSomvVpqkpiQs1zdXSg / 65K8Dq8_7odtXMKDapowWw (Zebina Way lot, E and NE of the E face):
#     E face mostly blank, a wide window column S of the middle, a narrow window column, a 3-high column of white
#     4-light windows near the N end, the NE corner bay stack; the lower-ground storey of split-face block with two
#     roll-up garage doors (yellow guard posts) and two wall packs; a wood fence S of the doors.
#   Google 3D (Dec 2026, massing pass): N and W faces soft; roof membrane, two air handlers, W curb block.
import json
import math
import os

import bpy
import bmesh
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), ".."))
SLUG, TOP = "craig_311", "CRAIG_311"
SRC = os.path.join(ROOT, "blender", "reference", SLUG, "src")

MS = {"__name__": "__v__"}
exec(open(os.path.join(SRC, "massing.py")).read(), MS)          # fresh massing (no verify / save)
G, _c, _s = MS["G"], MS["_c"], MS["_s"]
U0, U1, V0, V1 = MS["MAIN"]
ROOF_Z, PARAPET, PAR_T = MS["ROOF"], MS["PARAPET"], MS["PAR_T"]
F_LV, VOID_H, CW, PIER, VOIDS = MS["F_LV"], MS["VOID_H"], MS["CW"], MS["PIER"], MS["VOIDS"]
L_SILL, L_HEAD = MS["L_SILL"], MS["L_HEAD"]

OFF, G_W = 0.10, 0.02          # skin plane / glass plane, w outward of the massing face
PL = 6.35                      # top of the split-face block plinth (S: 0.8 m over the W end of the sidewalk, 1.4 m E;
#                                E / N: the whole exposed lower-ground storey)
SILL, HEAD = 0.20, 2.55        # window sill / head above each floor line (S Street View: just inside the bay heights)

# ------------------------------------------------------------------ materials (shared names)
PAINT, BLOCK, ROOFM, METAL = "MAT_PaintedMasonry", "MAT_SplitFaceBlock", "MAT_RoofMembrane", "MAT_MetalPanel"
GLASS, FRAME, DARK, CONC = "MAT_Glass", "MAT_WhiteMetal", "MAT_MullionDark", "MAT_Concrete"
JOINT, DOOR, YELLOW, COPING = "MAT_Joint", "MAT_GarageDoorGrey", "MAT_SafetyYellow", "MAT_MetalCoping"
VOID = "MAT_Void"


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


mat(PAINT, (0.82, 0.78, 0.70), 0.85)                # warm cream painted masonry (massing value)
mat(BLOCK, (0.58, 0.57, 0.54), 0.95)                # grey split-face block plinth (shared)
mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)   # shared glazing value
mat(FRAME, (0.86, 0.87, 0.86), 0.45, 0.3)           # white aluminium window frames / mullions
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)            # shared: dark door frames, fan grilles, wall packs
mat(CONC, (0.62, 0.61, 0.58), 0.85)                 # shared: loggia floors, door aprons
mat(JOINT, (0.55, 0.54, 0.51), 0.9)                 # floor-line joints (shadowed groove)
mat(DOOR, (0.55, 0.56, 0.57), 0.5, 0.5)             # galvanised roll-up doors
mat(YELLOW, (0.85, 0.68, 0.10), 0.6)                # guard posts at the garage doors
mat(COPING, (0.72, 0.72, 0.70), 0.5, 0.4)           # light sheet-metal parapet coping
mat(VOID, (0.035, 0.035, 0.04), 0.9)                # shared: dark louvre backs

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
for o in list(bpy.data.objects):          # orphans from earlier runs
    if o.name.startswith(("SIGN_", "F_", "D_", "R_")) and not o.users_collection:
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


def reveal(mb, F, h, w_out, w_in, m, sill=True, head=True, m_sill=None):
    a, b, c, e = h
    q(mb, F, [(a, w_in, c), (a, w_out, c), (a, w_out, e), (a, w_in, e)], (1, 0, 0), m)
    q(mb, F, [(b, w_in, c), (b, w_out, c), (b, w_out, e), (b, w_in, e)], (-1, 0, 0), m)
    if head:
        q(mb, F, [(a, w_in, e), (b, w_in, e), (b, w_out, e), (a, w_out, e)], (0, 0, -1), m)
    if sill:
        q(mb, F, [(a, w_in, c), (b, w_in, c), (b, w_out, c), (a, w_out, c)], (0, 0, 1), m_sill or m)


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


def paint_or_block(z):
    return BLOCK if z < PL else PAINT


# ------------------------------------------------------------------ windows
def window(wall, det, F, s0, s1, z0, z1, holes, kind="big"):
    """punched window: hole in the skin, painted reveals back to the glass, white frame and mullions.
    kind: big (4 lights + transom over 3 rows), mid (2 lights + transom over 2 rows), narrow (1 light, 3 rows)."""
    h = (s0, s1, z0, z1)
    holes.append(h)
    reveal(wall, F, h, OFF, G_W, PAINT, m_sill=PAINT)
    glass(wall, F, h, G_W)
    frame_ring(det, F, h, G_W + 0.01, 0.07, FRAME)
    wd, ht = s1 - s0, z1 - z0
    zt = z1 - 0.24 * ht                                 # transom bar
    if kind == "big":
        bars(det, F, h, G_W + 0.012, FRAME, vert=[s0 + wd * k / 4 for k in (1, 2, 3)], horiz=(zt,), t=0.07)
        bars(det, F, (s0, s1, z0, zt), G_W + 0.013, FRAME, horiz=[z0 + (zt - z0) * k / 3 for k in (1, 2)], t=0.045)
    elif kind == "mid":
        bars(det, F, h, G_W + 0.012, FRAME, vert=(s0 + wd / 2,), horiz=(zt,), t=0.07)
        bars(det, F, (s0, s1, z0, zt), G_W + 0.013, FRAME, horiz=((z0 + zt) / 2,), t=0.045)
    else:
        bars(det, F, h, G_W + 0.012, FRAME, horiz=[z0 + ht * k / 3 for k in (1, 2)], t=0.05)
    # thin painted sill lip (Street View: the sills read as a slight shadow line, no stone)
    fbox(wall, F, s0 - 0.03, s1 + 0.03, OFF - 0.01, OFF + 0.035, z0 - 0.05, z0, PAINT, "FTDLR")


def window_L(wall, det, F, ms0, ms1, es0, es1, z0, z1, ze0, holes):
    """(review defect 1) L-shaped window: a main window ms0..ms1 x z0..z1 (2 lights wide, 4 rows) plus a one-row head
    extension es0..es1 x ze0..z1 that shares the main window's head, on one side (es0 == ms1 or es1 == ms0)."""
    hm, he = (ms0, ms1, z0, z1), (es0, es1, ze0, z1)
    holes += [hm, he]
    right = abs(es0 - ms1) < 1e-6           # extension on the +s side of the main window
    so = es1 if right else es0              # extension's outer jamb
    # reveals: main jambs (the shared one only below the extension), the extension's outer jamb, heads, sills.
    # Each jamb faces back into its opening (+s at the opening's low side, -s at its high side).
    jambs = [(ms0, z0, z1 if right else ze0, 1), (ms1, z0, ze0 if right else z1, -1), (so, ze0, z1, -1 if right else 1)]
    for sx, za, zb, ns in jambs:
        q(wall, F, [(sx, G_W, za), (sx, OFF, za), (sx, OFF, zb), (sx, G_W, zb)], (ns, 0, 0), PAINT)
    for a, b, c, e in (hm, he):
        q(wall, F, [(a, G_W, e), (b, G_W, e), (b, OFF, e), (a, OFF, e)], (0, 0, -1), PAINT)
        q(wall, F, [(a, G_W, c), (b, G_W, c), (b, OFF, c), (a, OFF, c)], (0, 0, 1), PAINT)
    glass(wall, F, hm, G_W)
    glass(wall, F, he, G_W)
    frame_ring(det, F, hm, G_W + 0.01, 0.07, FRAME)
    frame_ring(det, F, he, G_W + 0.01, 0.07, FRAME)
    # one central mullion, three rails (4 rows); the top rail lines up with the extension's sill
    bars(det, F, hm, G_W + 0.012, FRAME, vert=((ms0 + ms1) / 2,), horiz=(ze0,), t=0.07)
    bars(det, F, (ms0, ms1, z0, ze0), G_W + 0.013, FRAME, horiz=[z0 + (ze0 - z0) * k / 3 for k in (1, 2)], t=0.05)
    bars(det, F, he, G_W + 0.012, FRAME, vert=((es0 + es1) / 2,), t=0.05)
    fbox(wall, F, ms0 - 0.03, ms1 + 0.03, OFF - 0.01, OFF + 0.035, z0 - 0.05, z0, PAINT, "FTDLR")


L_ZE = 2.00                    # extension sill above the floor line (head = HEAD, shared with the main window)
SIGNS = []
# ------------------------------------------------------------------ elevations
# Faces run with the building on the left (w outward): S face W->E, E face S->N, N face E->W, W face N->S.
FACES = {
    "S": Face("S", (U0, V0), (U1, V0)),
    "E": Face("E", (U1, V0), (U1, V1)),
    "N": Face("N", (U1, V1), (U0, V1)),
    "W": Face("W", (U0, V1), (U0, V0)),
}
# corner keys at the start / end of each face, and whether that face is open there (VOIDS sides: "u" = W/E face)
ENDS = {"S": ("SW", "SE", "v"), "E": ("SE", "NE", "u"), "N": ("NE", "NW", "v"), "W": ("NW", "SW", "u")}

# window layout per face: (s0, s1, kind, floors) with s measured along the face from its start corner
# (export pass) S / N: L-shaped windows (review defect 1): main 2 x 4 lights, a one-row extension toward the centre pier.
# "L" entries: (main s0, main s1, "L", floors, (ext s0, ext s1)).
W_S = [(4.10, 6.45, "L", (0, 1, 2), (6.45, 7.60)), (12.55, 14.90, "L", (0, 1, 2), (11.40, 12.55))]
W_N = list(W_S)                                              # mirror of S (assumed; Google 3D soft); symmetric about mid
W_E = [(66.0 - V0, 66.9 - V0, "narrow", (1, 2)),            # small windows near the S end (Google 3D, soft)
       (80.2 - V0, 81.8 - V0, "mid", (0, 1, 2)),             # wide column S of the middle (lot Street View)
       # the white column by the NE bays, S of the S garage door with its extension on the S side (review defect 3)
       (86.0 - V0, 87.6 - V0, "L", (0, 1, 2), (85.0 - V0, 86.0 - V0))]
W_W = [(V1 - 69.6, V1 - 68.0, "mid", (0, 1, 2)),             # over Craig Center's rear yard
       (V1 - 76.0, V1 - 75.2, "narrow", (1, 2)),             # above Craig Center's 9.8 m strip roof (Google 3D W, soft)
       (V1 - 86.8, V1 - 85.0, "mid", (1, 2))]
WINS = {"S": W_S, "E": W_E, "N": W_N, "W": W_W}

wall, det, trim = MB(), MB(), MB()
JOINT_H, JOINT_D = 0.04, 0.025
for key, F in FACES.items():
    c0, c1, side = ENDS[key]
    holes = []
    # corner loggia openings at both ends of the face
    for ck, at_start in ((c0, True), (c1, False)):
        if side not in VOIDS[ck][4]:
            continue
        sa, sb = (PIER, CW) if at_start else (F.L - CW, F.L - PIER)
        for fz in F_LV:
            h = (sa, sb, fz + L_SILL, fz + L_HEAD)
            holes.append(h)
            reveal(wall, F, h, OFF, 0.0, PAINT, m_sill=CONC)
            # guard rail inside the opening (Street View: a thin dark rail behind the opening), detail, no collision
            for zr, tr in ((fz + L_SILL + 0.90, 0.025), (fz + L_SILL + 0.45, 0.012)):
                fbox(det, F, sa, sb, -0.36, -0.32, zr - tr, zr + tr, DARK)
    # windows
    for wspec in WINS[key]:
        s0, s1, kind, floors = wspec[:4]
        for k in floors:
            if kind == "L":
                e0, e1 = wspec[4]
                window_L(wall, det, F, s0, s1, e0, e1, F_LV[k] + SILL, F_LV[k] + HEAD, F_LV[k] + L_ZE, holes)
            else:
                window(wall, det, F, s0, s1, F_LV[k] + SILL, F_LV[k] + HEAD, holes, kind)
    # E face: lower-ground storey with two roll-up garage doors (Zebina Way lot)
    if key == "E":
        for va, vb in ((88.1, 91.4), (91.8, 95.6)):
            sa, sb = va - V0, vb - V0
            zg = min(F.g(sa), F.g(sb))
            h = (sa, sb, zg - 0.05, zg + 2.50)
            holes.append(h)
            reveal(wall, F, h, OFF, 0.01, BLOCK, sill=False)
            q(wall, F, [(sa, 0.01, h[2]), (sb, 0.01, h[2]), (sb, 0.01, h[3]), (sa, 0.01, h[3])], (0, 1, 0), DOOR)
            for k in range(1, 12):           # roll-up slats
                zz = h[2] + (h[3] - h[2]) * k / 12
                fbox(det, F, sa + 0.05, sb - 0.05, 0.01, 0.03, zz - 0.012, zz + 0.012, DOOR, "FTD")
            fbox(det, F, sa - 0.02, sb + 0.02, OFF, OFF + 0.06, h[3], h[3] + 0.10, BLOCK)   # head course
            fbox(det, F, sa + 0.15, sb - 0.15, OFF, OFF + 0.12, h[3] + 0.35, h[3] + 0.38, DARK)   # door hood strip
            # wall pack light over each door
            sm = (sa + sb) / 2
            fbox(det, F, sm - 0.14, sm + 0.14, OFF, OFF + 0.14, h[3] + 0.45, h[3] + 0.70, DARK)
        for vp in (87.85, 91.6, 95.85):      # yellow guard posts at the door jambs
            sp = vp - V0
            zg = F.g(sp)
            cyl(det, *G(U1 + OFF + 0.25, vp), 0.09, zg - 0.2, zg + 1.15, YELLOW, 8)
    # floor-line joints: shallow grooves right under each floor line, broken only by the loggia openings
    for fz in F_LV:
        # (review defect 7) no joint inside the W face's Craig Center cut-out (v 74.6 .. 96.05 below 9.85)
        spans = ((V1 - 74.6, F.L + OFF),) if key == "W" and fz < 9.85 else ((-OFF, F.L + OFF),)
        for s0, s1 in spans:
            jh = (s0, s1, fz - JOINT_H, fz)
            holes.append(jh)
            wb = OFF - JOINT_D
            q(wall, F, [(s0, wb, fz - JOINT_H), (s1, wb, fz - JOINT_H), (s1, wb, fz), (s0, wb, fz)], (0, 1, 0), JOINT)
            q(wall, F, [(s0, wb, fz), (s1, wb, fz), (s1, OFF, fz), (s0, OFF, fz)], (0, 0, -1), PAINT)
            q(wall, F, [(s0, wb, fz - JOINT_H), (s1, wb, fz - JOINT_H), (s1, OFF, fz - JOINT_H), (s0, OFF, fz - JOINT_H)],
              (0, 0, 1), PAINT)
    if key == "W":   # Craig Center's one-storey strip abuts v 74.6 .. 96.05 up to 9.80 (its face = this skin plane)
        holes.append((-OFF - 0.01, V1 - 74.6, 0.0, 9.85))
    zlo = min(F.g(s) for s in (0.5, F.L / 2, F.L - 0.5)) - 0.5
    wall_holes(wall, F, -OFF, F.L + OFF, zlo, PARAPET, OFF, holes, paint_or_block, extra_z=(PL,))
    # S, N, E plinth: a slight drip at the top of the block (the block reads proud of the paint by a few cm)
    fbox(wall, F, -OFF, F.L + OFF, OFF, OFF + 0.03, PL - 0.06, PL, BLOCK, "FTD")

# loggia interiors: glazed back walls (door-height glass, white frame, transom) on every inner wall that faces an open
# side. Local frame per corner: a = inward along u, b = inward along v. Wall A (plane a = CW) is parallel to the W/E
# face; wall B (plane b = CW) is parallel to the S/N face. Both face back toward the corner.
for ck, (uc, vc, su, sv_, op) in VOIDS.items():
    spec = []
    if "u" in op:   # wall A is the back wall seen through the W/E opening
        spec.append(((uc + su * CW, vc + sv_ * (0.0 if "v" in op else PIER)), (uc + su * CW, vc + sv_ * CW), (-su, 0)))
    if "v" in op:   # wall B is the back wall seen through the S/N opening
        spec.append(((uc + su * (0.0 if "u" in op else PIER), vc + sv_ * CW), (uc + su * CW, vc + sv_ * CW), (0, -sv_)))
    for p0, p1, nrm in spec:
        Fi = Face(f"loggia_{ck}", p0, p1)
        if Fi.n[0] * nrm[0] + Fi.n[1] * nrm[1] < 0:
            Fi = Face(f"loggia_{ck}", p1, p0)
        sm = Fi.L / 2
        for fz in F_LV:
            h = (sm - 0.55, sm + 0.55, fz + L_SILL + 0.02, fz + L_HEAD - 0.02)
            glass(wall, Fi, h, 0.02)
            frame_ring(det, Fi, h, 0.03, 0.07, FRAME)
            bars(det, Fi, h, 0.032, FRAME, horiz=(fz + 1.90,), t=0.06)

put(wall, "F_Walls", "FACADE_ALL")
put(det, "D_Window_Detail", "WINDOW_DETAIL", collide=False)

# ------------------------------------------------------------------ roofs: parapet coping, unit details, curb hatch
roof, rdet = MB(), MB()
ring = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
for i in range(4):
    Fc = Face("cop", ring[i], ring[(i + 1) % 4])        # w outward
    if i % 2 == 0:      # S and N copings run the full width
        fbox(roof, Fc, -OFF - 0.04, Fc.L + OFF + 0.04, -PAR_T - 0.03, OFF + 0.04, PARAPET - 0.01, PARAPET + 0.04, COPING)
    else:               # E and W stop at the S / N copings' inner edge (review nit: no overlapping corners)
        fbox(roof, Fc, PAR_T + 0.03, Fc.L - PAR_T - 0.03, -PAR_T - 0.03, OFF + 0.04, PARAPET - 0.01, PARAPET + 0.04,
             COPING, "FBTD")
    fbox(roof, Fc, -OFF - 0.04, Fc.L + OFF + 0.04, OFF, OFF + 0.04, PARAPET - 0.12, PARAPET - 0.01, COPING, "FDLR")
# air handlers: fan grilles on top, a louvre panel on each long side, a base curb
for k, a in enumerate(MS["UNITS"]):
    u0_, u1_, v0_, v1_, zt = a
    # (review defect 4) Google top-down: 4 smaller fan discs in a 2 x 2 cluster on each unit's E half
    vm = (v0_ + v1_) / 2
    for du in (-0.5, 0.5):
        for dv in (-0.5, 0.5):
            cyl(rdet, *G(u1_ - 1.1 + du, vm + dv), 0.40, zt, zt + 0.06, DARK, 10)
    for vv, sgn in ((v0_, -1), (v1_, 1)):
        Fl = Face("unit", (u0_, vv), (u1_, vv)) if sgn < 0 else Face("unit", (u1_, vv), (u0_, vv))
        fbox(rdet, Fl, 0.4, Fl.L - 0.4, 0.0, 0.02, ROOF_Z + 0.45, zt - 0.35, VOID, "F")
        for j in range(1, 8):
            zz = ROOF_Z + 0.45 + (zt - 0.35 - ROOF_Z - 0.45) * j / 8
            fbox(rdet, Fl, 0.4, Fl.L - 0.4, 0.0, 0.05, zz - 0.02, zz + 0.02, METAL, "FT")
    gbox(roof, u0_ - 0.15, u1_ + 0.15, v0_ - 0.15, v1_ + 0.15, ROOF_Z, ROOF_Z + 0.25, METAL)
# duct link between the two units (lidar 19.1-19.3 in the gap)
gbox(roof, -232.55, -231.15, 78.9, 80.0, 18.6, 19.25, METAL)
# roof hatch on the W curb block
a = MS["CURB"]
gbox(roof, a[0] + 0.8, a[0] + 1.75, a[2] + 0.7, a[3] - 0.7, a[4], a[4] + 0.25, METAL)
# vent stacks and roof drains (generic, small)
for uc, vc in ((-228.0, 70.0), (-236.0, 88.0), (-226.0, 90.5)):
    cyl(rdet, *G(uc, vc), 0.08, ROOF_Z, ROOF_Z + 0.6, METAL, 6)
put(roof, "R_Roof", "ROOFS")
put(rdet, "R_Roof_Detail", "ROOFS_DETAIL", collide=False)


# ================================================================== UVs, report, verify, save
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
g = {"REF_JSON": os.path.join(ROOT, "blender", "reference", SLUG, "ref.json"), "MODEL_COLLECTION": TOP,
     "__name__": "__v__"}
exec(open(os.path.join(ROOT, "blender", "scripts", "verify_against_lidar.py")).read(), g)
r = dict(g["result"])
r.pop("lidar_only_sample_xy", None)
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

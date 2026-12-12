# Craig Hall (University of Pittsburgh, 200 S Craig St), OSM way/154387896: facades, roofs, entrances. PASS 2.
# Not CMU (cmu:false).  Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_hall.blend \
#       --python blender/reference/craig_hall/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_HALL_MASSING); 2. rebuilds every other child collection of CRAIG_HALL;
# 3. box UVs; 4. stats, lidar check, save.
#
# Method: every elevation gets a skin proud of its massing face (field / brick plane at w = FW, glass at w = G_W),
# so the massing stays the shadow / collider source and the roof fit is unchanged.  The E (S Craig St) and N (Henry St)
# office floors are a mid-grey precast field with raised light beige precast panels (w FW..PW) between continuous
# ribbon windows that carry thin red head / sill lines.  Near the NE corner a ~1.1 m dark vertical strip splits off a
# ~6 m corner bay on both faces whose panels are inset (field shows above / below them); the bottom panel band runs
# round the corner.  W and S walls are orange-red brick with few openings.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2026 pano 5UmyRvj9aM2WVCXVyCvElA (40.44626, -79.94887, S Craig St NE of the building, heading 235)
#     and B6uiMNLp1wo66XhBBuBy5g (40.44617, -79.94887, heading 275, the E face square on): 4 ribbon rows over a bottom
#     panel band, the corner bay + dark strip, the brick plinth with white picket railing, the 6-riser main steps with
#     4 handrails under the NE cantilever, the ramp rails at the corner, dark lobby glazing.
#   Street View Sep 2026 pano fLDdWgq9vNOkQ5aN8HYKsg (40.44635, -79.94887, Craig / Henry corner, heading 215): the
#     steps, the corner ramp with white rails and its low wall, columns under the N overhang.
#   Street View Nov 2024 panos bsnNcrM6up8RYOsW1ENk9g and k_4HxBdPKciz_LMbGfjiJw (Henry St, headings 165 / 150): N
#     lobby landing behind a grey-brick plinth with a railing, steps / rails at its E end, dark columns, the garage ramp
#     between grey-brick cheek walls, the service area with yellow-based columns and dumpsters west of it.
#   User photo Apr 2024 (Henry St at UTDC, heading 95): the NW corner, the grey corner strip, the plain orange-red
#     brick W wall with a louvre and a few small dark windows, the open service bay under the N overhang.
import json
import math
import os

import bpy
import bmesh
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), ".."))
SLUG, TOP = "craig_hall", "CRAIG_HALL"
SRC = os.path.join(ROOT, "blender", "reference", SLUG, "src")

MS = {"__name__": "__v__", "__file__": os.path.join(SRC, "massing.py")}
exec(open(os.path.join(SRC, "massing.py")).read(), MS)          # fresh massing (it saves; harmless)
G, _c, _s = MS["W"], MS["C"], MS["S"]
U0, U1, V0, V1 = MS["WALL"]
Z_ROOF, Z_SOF = MS["Z_ROOF"], MS["Z_SOFFIT"]
UB1 = U1 - MS["BASE_SET_E"]          # ground-floor E face (-284.65)
VB1 = V1 - MS["BASE_SET_N"]          # ground-floor N face (171.75)

G_W, FW, PW = 0.02, 0.10, 0.24       # glass plane, field / brick plane, precast panel front (w, out of the massing)

# ------------------------------------------------------------------ materials
PRE, FIELD, RED, GLASS, GLASSD = "MAT_PrecastLight", "MAT_PrecastGrey", "MAT_TrimRed", "MAT_Glass", "MAT_GlassDark"
MUL, BRICK, GBRICK, CONC = "MAT_MullionDark", "MAT_BrickOrange", "MAT_BrickGrey", "MAT_Concrete"
WHITE, DARKM, LOUV, DOOR = "MAT_WhiteMetal", "MAT_MetalPanelDark", "MAT_Louvre", "MAT_DoorMetal"
YEL, GEN, METAL, SIGNM = "MAT_SafetyYellow", "MAT_GeneratorBlue", "MAT_MetalPanel", "MAT_SignPanel"
PAD = "MAT_MetalPanelDark"   # walkway pads reuse the dark metal (review nit: MAT_RoofPad carried only a few dozen tris)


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


mat(PRE, (0.72, 0.69, 0.63), 0.85)              # light beige precast panels (Street View, sunlit E face)
mat(FIELD, (0.44, 0.44, 0.43), 0.85)            # mid-grey precast field, vertical strips, fascia, corner pier
mat(RED, (0.55, 0.13, 0.12), 0.5)               # red / maroon window head + sill lines
mat(GLASS, (0.20, 0.27, 0.34), 0.06, 0.35, cull=False)   # light blue-grey sky-reflecting ribbon glass (review nit)
mat(GLASSD, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # shared: ground-floor / lobby glazing in the undercroft shade
mat(MUL, (0.15, 0.16, 0.17), 0.45, 0.5)         # shared: dark mullions, door frames
mat(BRICK, (0.60, 0.36, 0.23), 0.9)             # orange-red brick, W and S walls (user photo Apr 2024)
mat(GBRICK, (0.47, 0.44, 0.40), 0.9)            # grey-brown brick: plinths, garage cheek walls, N service walls
mat(CONC, (0.62, 0.61, 0.58), 0.9)              # shared: steps, landings, ramp, copings of the plinths
mat(WHITE, (0.88, 0.88, 0.86), 0.5, 0.3)        # shared: white picket railings and pipe handrails
mat(DARKM, (0.30, 0.31, 0.32), 0.5, 0.4)        # shared: roof coping, columns
mat(LOUV, (0.30, 0.31, 0.31), 0.6, 0.4)         # shared
mat(DOOR, (0.30, 0.29, 0.30), 0.5, 0.3)         # shared: steel service doors
mat(YEL, (0.85, 0.66, 0.08), 0.6)               # shared: column guards in the service bay
mat(GEN, (0.16, 0.30, 0.52), 0.5, 0.3)          # blue emergency generator enclosure (SW corner)
mat(METAL, (0.70, 0.71, 0.71), 0.5, 0.3)        # shared: penthouses (massing placeholder recoloured to the shared value)
mat(SIGNM, (0.10, 0.10, 0.11), 0.4)             # shared: sign panels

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
for o in list(bpy.data.objects):
    if o.name.startswith(("SIGN_", "F_", "D_", "R_", "G_")) and not o.users_collection:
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
    """a vertical face from p0 to p1 (u, v); s along, w outward (right of travel), z world."""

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

    def sv(s, coord):
        """s of a u (v-constant faces) or v (u-constant faces) coordinate"""
        if abs(s.d[0]) < 0.5:
            return (coord - s.p0[1]) * s.d[1]
        return (coord - s.p0[0]) * s.d[0]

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


def wall_holes(mb, F, s0, s1, z0, z1, w, holes, matf, extra_s=()):
    """the plane w over [s0,s1]x[z0,z1] minus holes (s0,s1,z0,z1), facing out; matf(s, z) -> material."""
    if not callable(matf):
        _m = matf
        matf = lambda s_, z_: _m  # noqa: E731
    xs = sorted({s0, s1, *[x for x in extra_s if s0 < x < s1],
                 *[min(max(h[0], s0), s1) for h in holes], *[min(max(h[1], s0), s1) for h in holes]})
    zs = sorted({z0, z1, *[min(max(h[2], z0), z1) for h in holes], *[min(max(h[3], z0), z1) for h in holes]})
    for zi in range(len(zs) - 1):
        za, zb = zs[zi], zs[zi + 1]
        if zb - za < 1e-4:
            continue
        zm = 0.5 * (za + zb)
        run, rm = None, None
        for xi in range(len(xs) - 1):
            xa, xb = xs[xi], xs[xi + 1]
            if xb - xa < 1e-4:
                continue
            xm = 0.5 * (xa + xb)
            inside = any(h[0] < xm < h[1] and h[2] < zm < h[3] for h in holes)
            m = None if inside else matf(xm, zm)
            if run and (inside or m != rm):
                q(mb, F, [(run[0], w, za), (run[1], w, za), (run[1], w, zb), (run[0], w, zb)], (0, 1, 0), rm)
                run = None
            if not inside:
                run, rm = ((run[0] if run else xa), xb), m
        if run:
            q(mb, F, [(run[0], w, za), (run[1], w, za), (run[1], w, zb), (run[0], w, zb)], (0, 1, 0), rm)


def reveal(mb, F, h, w_out, w_in, m, sill=True, head=True, jl=True, jr=True):
    a, b, c, e = h
    if jl: q(mb, F, [(a, w_in, c), (a, w_out, c), (a, w_out, e), (a, w_in, e)], (1, 0, 0), m)
    if jr: q(mb, F, [(b, w_in, c), (b, w_out, c), (b, w_out, e), (b, w_in, e)], (-1, 0, 0), m)
    if head: q(mb, F, [(a, w_in, e), (b, w_in, e), (b, w_out, e), (a, w_out, e)], (0, 0, -1), m)
    if sill: q(mb, F, [(a, w_in, c), (b, w_in, c), (b, w_out, c), (a, w_out, c)], (0, 0, 1), m)


def glass(mb, F, h, w, m=GLASS):
    a, b, c, e = h
    q(mb, F, [(a, w, c), (b, w, c), (b, w, e), (a, w, e)], (0, 1, 0), m)


def frame_ring(mb, F, h, w, t, m):
    a, b, c, e = h
    for pts in ([(a, w, c), (b, w, c), (b, w, c + t), (a, w, c + t)],
                [(a, w, e - t), (b, w, e - t), (b, w, e), (a, w, e)],
                [(a, w, c + t), (a + t, w, c + t), (a + t, w, e - t), (a, w, e - t)],
                [(b - t, w, c + t), (b, w, c + t), (b, w, e - t), (b - t, w, e - t)]):
        q(mb, F, pts, (0, 1, 0), m)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, top_m=None, sides="NSEWTD"):
    P = gv
    if "W" in sides: mb.add([P(u0, v0, z0), P(u0, v1, z0), P(u0, v1, z1), P(u0, v0, z1)], gdir(-1, 0), m)
    if "E" in sides: mb.add([P(u1, v0, z0), P(u1, v1, z0), P(u1, v1, z1), P(u1, v0, z1)], gdir(1, 0), m)
    if "S" in sides: mb.add([P(u0, v0, z0), P(u1, v0, z0), P(u1, v0, z1), P(u0, v0, z1)], gdir(0, -1), m)
    if "N" in sides: mb.add([P(u0, v1, z0), P(u1, v1, z0), P(u1, v1, z1), P(u0, v1, z1)], gdir(0, 1), m)
    if "T" in sides: mb.add([P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)], (0, 0, 1), top_m or m)
    if "D" in sides: mb.add([P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0)], (0, 0, -1), m)


def cyl(mb, u, v, r, z0, z1, m, n=8, top_m=None):
    cx, cy = G(u, v)
    pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        mb.add([(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], ((x0 + x1) / 2 - cx, (y0 + y1) / 2 - cy, 0), m)
    mb.add([(x, y, z1) for x, y in pts], (0, 0, 1), top_m or m)


def bar3(mb, a, b, t, m):
    """a square bar of side t between world points a and b (rails, posts)"""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    ref_ = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    x = d.cross(ref_).normalized() * (t / 2)
    y = d.cross(x).normalized() * (t / 2)
    cs = [x + y, -x + y, -x - y, x - y]
    for i in range(4):
        p, r = cs[i], cs[(i + 1) % 4]
        mb.add([a + p, a + r, b + r, b + p], (p + r), m)


SIGNS = []


def sign(text, F, s0, s1, z0, z1, w0, w1, m=SIGNM, note=""):
    n = len(SIGNS) + 1
    name = f"SIGN_{n}"
    mb = MB()
    fbox(mb, F, s0, s1, w0, w1, z0, z1, m)
    ob = put(mb, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    SIGNS.append((name, text, m, F.name, note))
    return ob


# ================================================================== A. Office floors: precast + ribbon windows (E, N)
# levels (from the soffit): fascia, P0 panel, R1, P1, R2, P2, R3, P3, R4, P4 top panel, coping.  4 ribbon rows over a
# bottom panel band (Street View), proportions scaled to the lidar roof 26.00 and the EST soffit 11.45.
Z_FASCIA = Z_SOF + 0.40
# PASS 4 (review defect 1): Street View (pano B6uiMNLp1wo66XhBBuBy5g h265 p18, Henry St agrees) gives a steady
# ribbon : panel ratio of 0.65-0.70, so the ribbons are the narrower band.  1.30 / 1.90 keeps the 3.2 m floor.
RIB_H, PAN_H = 1.30, 1.90
ROWS_R, ROWS_P = [], [(Z_FASCIA, Z_FASCIA + PAN_H)]
z = Z_FASCIA + PAN_H
for k in range(4):
    ROWS_R.append((z, z + RIB_H))
    z += RIB_H
    ROWS_P.append((z, z + (PAN_H if k < 3 else 25.85 - z)))
    z += PAN_H
Z_COPE0 = 25.85
PANE = 1.36            # ribbon mullion spacing (~23 panes on the 30.5 m E face, Street View count)
INSET = 0.25           # corner-bay panels: field shows this much above / below each panel


def precast_face(F, segs, hole, gl, rv, jl, jr, corner_mullion, wall_mb, pan_mb, det_mb, s_lo, s_hi, dark_r1=None):
    """segs: (s0, s1, kind, joints) with kind 'main' | 'corner' | 'strip'.  Ribbons: hole = field hole (s), gl = glass
    run, rv = reveal head/sill run, jl / jr = jamb reveals at the ends, corner_mullion = s of a corner post or None.
    dark_r1 = (s0, s1): the part of the lowest ribbon (R1) glazed with the darker MAT_GlassDark, or None."""
    holes = []
    for ri_, (za, zb) in enumerate(ROWS_R):
        holes.append((hole[0], hole[1], za, zb))
        reveal(wall_mb, F, (rv[0], rv[1], za, zb), FW, G_W, FIELD, jl=jl, jr=jr)
        a, e = gl
        if ri_ == 0 and dark_r1:
            d0, d1 = max(a, dark_r1[0]), min(e, dark_r1[1])
            if d0 > a: glass(wall_mb, F, (a, d0, za, zb), G_W)
            glass(wall_mb, F, (d0, d1, za, zb), G_W, GLASSD)
            if d1 < e: glass(wall_mb, F, (d1, e, za, zb), G_W)
        else:
            glass(wall_mb, F, (a, e, za, zb), G_W)
        fbox(det_mb, F, a, e, G_W, G_W + 0.035, za, za + 0.07, RED, sides="FT")          # red sill line
        fbox(det_mb, F, a, e, G_W, G_W + 0.035, zb - 0.07, zb, RED, sides="FD")          # red head line
        n = max(1, round((e - a) / PANE))
        for i in range(1, n):
            sm = a + (e - a) * i / n
            fbox(det_mb, F, sm - 0.03, sm + 0.03, G_W, G_W + 0.06, za + 0.07, zb - 0.07, MUL, sides="FLR")
        if corner_mullion is not None:
            c = corner_mullion
            fbox(det_mb, F, c - 0.04, c + 0.04, G_W - 0.04, G_W + 0.06, za + 0.07, zb - 0.07, MUL)
    wall_holes(wall_mb, F, s_lo, s_hi, Z_SOF, Z_COPE0, FW, holes, FIELD)
    for s0, s1, kind, joints in segs:
        if kind == "strip":
            continue
        for ri, (za, zb) in enumerate(ROWS_P):
            if kind == "corner" and ri > 0:
                za, zb = za + INSET, zb - (INSET if ri < 4 else 0.20)
            cuts = [s0] + [j for j in (joints[ri] if joints else []) if s0 < j < s1] + [s1]
            for i in range(len(cuts) - 1):
                a = cuts[i] + (0.05 if i > 0 else 0)
                b = cuts[i + 1] - (0.05 if i < len(cuts) - 2 else 0)
                fbox(pan_mb, F, a, b, FW, PW, za + 0.015, zb - 0.015, PRE)


# --- E face (S Craig St): s = v - 144.20, L 30.55
FE = Face("E_upper", (U1, V0), (U1, V1))
STRIP_E = (FE.sv(167.60), FE.sv(168.70))
wall, pan, det = MB(), MB(), MB()
J_E = [[7.8, 15.6], [5.9, 13.7, 19.6], [9.1, 17.0], [5.9, 13.7, 19.6], [7.8, 15.6]]
precast_face(FE, [(-PW, STRIP_E[0], "main", J_E), STRIP_E + ("strip", None),
                  (STRIP_E[1], FE.L - 0.40, "corner", None)],
             hole=(-FW, FE.L + FW), gl=(-G_W, FE.L + G_W), rv=(-FW, FE.L + G_W), jl=False, jr=False,
             corner_mullion=FE.L, wall_mb=wall, pan_mb=pan, det_mb=det, s_lo=-FW, s_hi=FE.L + FW,
             dark_r1=(STRIP_E[1], FE.L + G_W))        # the 2nd-floor corner-bay ribbon reads darker in Street View
fbox(pan, FE, FE.L - 0.40, FE.L + PW, FW, PW, ROWS_P[0][0] + 0.015, ROWS_P[0][1] - 0.015, PRE, sides="FTDL")  # P0 to corner
put(wall, "F_E_Field", "FACADE_EAST")
put(pan, "F_E_Panels", "FACADE_EAST")
put(det, "D_E_Ribbons", "RIBBON_DETAIL", collide=False)

# --- N face (Henry St): s = -281.65 - u, L 34.45; grey corner pier at the W end (0.8 m), no panels there
FN = Face("N_upper", (U1, V1), (U0, V1))
STRIP_N = (FN.sv(-287.70), FN.sv(-288.80))
wall, pan, det = MB(), MB(), MB()
J_N = [[15.0, 24.0], [12.5, 20.5, 28.0], [16.0, 25.0], [12.5, 20.5, 28.0], [15.0, 24.0]]
precast_face(FN, [(0.40, STRIP_N[0], "corner", None), STRIP_N + ("strip", None),
                  (STRIP_N[1], FN.L - 0.80, "main", J_N)],
             hole=(-FW, FN.L - 0.80), gl=(-G_W, FN.L - 0.80), rv=(-FW, FN.L - 0.80), jl=False, jr=True,
             corner_mullion=None, wall_mb=wall, pan_mb=pan, det_mb=det, s_lo=-FW, s_hi=FN.L + FW)
fbox(pan, FN, -FW, 0.40, FW, PW, ROWS_P[0][0] + 0.015, ROWS_P[0][1] - 0.015, PRE, sides="FTD")      # P0 round the corner
put(wall, "F_N_Field", "FACADE_NORTH")
put(pan, "F_N_Panels", "FACADE_NORTH")
put(det, "D_N_Ribbons", "RIBBON_DETAIL", collide=False)

# fascia under the bottom panel band (dark grey, slightly proud) + soffit lining, E and N
fas = MB()
fbox(fas, FE, -PW - 0.02, FE.L + PW + 0.02, -0.02, PW + 0.02, Z_SOF - 0.02, Z_FASCIA, FIELD, sides="FTDLR")
fbox(fas, FN, 0.02, FN.L + FW, -0.02, PW + 0.02, Z_SOF - 0.02, Z_FASCIA, FIELD, sides="FTDR")
# soffit (underside of the cantilever): a lining just under the massing soffit over the undercroft
for (a, b, c, d) in ((UB1, U1 + 0.0, V0, V1), (U0, UB1, VB1, V1)):
    fas.add([gv(a, c, Z_SOF - 0.03), gv(b, c, Z_SOF - 0.03), gv(b, d, Z_SOF - 0.03), gv(a, d, Z_SOF - 0.03)],
            (0, 0, -1), FIELD)
put(fas, "F_Fascia", "FACADE_NORTH")

# ================================================================== B. W wall (parking lot): orange-red brick
FWF = Face("W", (U0, V1), (U0, V0))            # s = 174.75 - v
wall, det = MB(), MB()
holes = []
gW = FWF.g(15.0)                               # lot ~8.1


def punched(F, sc, wd, z0, z1, frame=True, m=GLASSD, wall_m=BRICK, depth=G_W):
    h = (sc - wd / 2, sc + wd / 2, z0, z1)
    holes.append(h)
    reveal(wall, F, h, FW, depth, wall_m)
    if m == LOUV:
        fbox(wall, F, h[0], h[1], depth - 0.02, depth, z0, z1, LOUV, sides="F")
        nsl = max(2, int((z1 - z0) / 0.12))
        for i in range(nsl):
            zz = z0 + (i + 0.5) * (z1 - z0) / nsl
            q(det, F, [(h[0], depth + 0.06, zz + 0.03), (h[1], depth + 0.06, zz + 0.03), (h[1], depth, zz - 0.03),
                       (h[0], depth, zz - 0.03)], (0, 1, 1), LOUV)
    elif m == DOOR:
        fbox(wall, F, h[0], h[1], depth - 0.02, depth, z0, z1, DOOR, sides="F")
        frame_ring(det, F, h, depth + 0.005, 0.06, MUL)
    else:
        glass(wall, F, h, depth, m)
        if frame:
            frame_ring(det, F, h, depth + 0.005, 0.05, MUL)
        fbox(wall, F, h[0] - 0.05, h[1] + 0.05, FW - 0.02, FW + 0.05, z0 - 0.08, z0, CONC)   # sill


SILL = [ROWS_R[k][0] + 0.10 for k in range(4)]             # floors 2-5 window sills
punched(FWF, FWF.sv(163.55), 1.0, gW + 0.03, gW + 2.25, m=DOOR)           # steel door to the lot
punched(FWF, FWF.sv(152.0), 10.0, 9.00, 10.00)                             # low dark ribbon window
punched(FWF, FWF.sv(171.15), 1.5, gW + 0.20, gW + 1.20, m=LOUV)          # ground louvre (NW)
for k in (0, 1, 2):
    punched(FWF, FWF.sv(150.0), 0.9, SILL[k], SILL[k] + 1.4)
for k in (1, 3):
    punched(FWF, FWF.sv(166.0), 0.9, SILL[k], SILL[k] + 1.4)
punched(FWF, FWF.sv(170.9), 1.8, 17.0, 18.2, m=LOUV)
punched(FWF, FWF.sv(157.5), 2.0, 23.4, 24.6, m=LOUV)
holes.append((-FW, 2.90, gW - 0.6, Z_SOF))      # open service bay under the N cantilever (no wall below it)
wall_holes(wall, FWF, -FW, FWF.L + FW, gW - 0.6, Z_COPE0, FW, holes,
           lambda s_, z_: FIELD if (s_ < 0.6 and z_ > Z_SOF) else BRICK, extra_s=(0.6,))
put(wall, "F_W_Wall", "FACADE_WEST")
put(det, "D_W_Detail", "WALL_DETAIL", collide=False)

# ================================================================== C. S wall (service gap): brick + the precast return
FS = Face("S", (U0, V0), (U1, V0))             # s = u + 316.10
wall, pan, det = MB(), MB(), MB()
holes = []
SB = FS.sv(UB1)                                # 31.45: brick ends, the cantilevered precast return begins
g_door = FS.g(FS.sv(-308.6))
punched(FS, FS.sv(-308.6), 1.0, g_door + 0.03, g_door + 2.25, m=DOOR)
g_l = FS.g(FS.sv(-299.8))
punched(FS, FS.sv(-299.8), 1.5, g_l + 1.2, g_l + 2.2, m=LOUV)
for k in range(4):
    punched(FS, FS.sv(-297.5), 0.9, SILL[k], SILL[k] + 1.4)
punched(FS, FS.sv(-311.0), 2.0, 23.4, 24.6, m=LOUV)
# precast return under the cantilever: ribbons s SB+0.55 .. corner
for (za, zb) in ROWS_R:
    h = (SB + 0.55, FS.L + FW, za, zb)
    holes.append(h)
    reveal(wall, FS, (SB + 0.55, FS.L + G_W, za, zb), FW, G_W, FIELD, jr=False)
    glass(wall, FS, (SB + 0.55, FS.L + G_W, za, zb), G_W)
    fbox(det, FS, SB + 0.55, FS.L + G_W, G_W, G_W + 0.035, za, za + 0.07, RED, sides="FT")
    fbox(det, FS, SB + 0.55, FS.L + G_W, G_W, G_W + 0.035, zb - 0.07, zb, RED, sides="FD")
    fbox(det, FS, FS.L + 0.04, FS.L + G_W + 0.06, G_W - 0.02, G_W + 0.06, za + 0.07, zb - 0.07, MUL)
    fbox(det, FS, SB + 1.85, SB + 1.91, G_W, G_W + 0.06, za + 0.07, zb - 0.07, MUL, sides="FLR")
wall_holes(wall, FS, -FW, SB, FS.g(15) - 2.4, Z_COPE0, FW, [h for h in holes if h[1] <= SB + 0.01], BRICK)
wall_holes(wall, FS, SB, FS.L + FW, Z_SOF, Z_COPE0, FW, [h for h in holes if h[0] >= SB], FIELD)
for ri, (za, zb) in enumerate(ROWS_P):
    fbox(pan, FS, SB + 0.15, FS.L + FW, FW, PW, za + 0.015, zb - 0.015, PRE, sides="FTDL")
fbox(pan, FS, SB, FS.L - 0.02, -0.02, PW + 0.02, Z_SOF - 0.02, Z_FASCIA, FIELD, sides="FTDL")
put(wall, "F_S_Wall", "FACADE_SOUTH")
put(pan, "F_S_Panels", "FACADE_SOUTH")
put(det, "D_S_Detail", "WALL_DETAIL", collide=False)

# ================================================================== D. Ground floor, entrances and the street
Z_L = 7.90             # lobby / terrace / landing floor (6 risers x 0.175 over the Craig St sidewalk at the NE)
gnd, gdet, rail = MB(), MB(), MB()

# --- E base face (behind the terrace + the main lobby): s = v - 144.20
FBE = Face("E_base", (UB1, V0), (UB1, VB1))
holes = []
S_LOB = FBE.sv(164.6)
# terrace glazing: dark storefront over a grey-brick sill wall
h = (0.6, S_LOB - 0.4, 8.50, 10.90)
holes.append(h)
reveal(gnd, FBE, h, FW, G_W, FIELD)
glass(gnd, FBE, h, G_W, GLASSD)
n = round((h[1] - h[0]) / 1.5)
for i in range(1, n):
    sm = h[0] + (h[1] - h[0]) * i / n
    fbox(gdet, FBE, sm - 0.035, sm + 0.035, G_W, G_W + 0.07, h[2], h[3], MUL, sides="FLR")
frame_ring(gdet, FBE, h, G_W + 0.005, 0.07, MUL)
# lobby: glass wall floor to 10.90 with a transom bar, double doors centred on the steps
h = (S_LOB, FBE.L + FW, Z_L, 10.90)
holes.append(h)
reveal(gnd, FBE, (S_LOB, FBE.L + G_W, Z_L, 10.90), FW, G_W, FIELD, sill=False, jr=False)
glass(gnd, FBE, (S_LOB, FBE.L + G_W, Z_L, 10.90), G_W, GLASSD)
D_E = (FBE.sv(167.20), FBE.sv(169.00))
for sm in [S_LOB + 0.04] + [S_LOB + (D_E[0] - S_LOB) * i / 2 for i in (1,)] + [D_E[0], (D_E[0] + D_E[1]) / 2, D_E[1]] + \
        [D_E[1] + (FBE.L - D_E[1]) * i / 2 for i in (1,)]:
    fbox(gdet, FBE, sm - 0.04, sm + 0.04, G_W, G_W + 0.08, Z_L, 10.90, MUL, sides="FLR")
fbox(gdet, FBE, S_LOB, FBE.L + G_W, G_W, G_W + 0.08, 10.15, 10.23, MUL, sides="FTD")      # transom
fbox(gdet, FBE, D_E[0], D_E[1], G_W, G_W + 0.08, Z_L + 2.40, Z_L + 2.48, MUL, sides="FTD")   # door head
for sc in ((D_E[0] + D_E[1]) / 2 - 0.25, (D_E[0] + D_E[1]) / 2 + 0.25):                    # push bars
    fbox(gdet, FBE, sc - 0.30, sc + 0.30, G_W + 0.08, G_W + 0.12, Z_L + 1.00, Z_L + 1.05, WHITE)
wall_holes(gnd, FBE, -FW, FBE.L + FW, 6.6, Z_SOF, FW, holes, lambda s_, z_: GBRICK if z_ < 8.5 else FIELD)
# lobby sign over the doors (wording not legible in Street View)
sign("(Craig Hall lobby sign over the S Craig St doors: wording not legible in Street View)",
     FBE, D_E[0] - 0.6, D_E[1] + 0.6, 10.95, 11.35, FW, FW + 0.05)

# --- N base face: s = -284.65 - u
FBN = Face("N_base", (UB1, VB1), (U0, VB1))
holes = []
S_NL = FBN.sv(-300.0)                          # lobby glazing u -284.65 .. -300
h = (-FW, S_NL, Z_L, 10.90)
holes.append(h)
reveal(gnd, FBN, (-FW, S_NL, Z_L, 10.90), FW, G_W, FIELD, sill=False, jl=False)
glass(gnd, FBN, (-G_W, S_NL, Z_L, 10.90), G_W, GLASSD)
D_N = (FBN.sv(-289.80), FBN.sv(-291.60))
for sm in (1.6, 3.3, D_N[0], (D_N[0] + D_N[1]) / 2, D_N[1], 8.9, 10.6, 12.3, 14.0, S_NL - 0.04):
    fbox(gdet, FBN, sm - 0.04, sm + 0.04, G_W, G_W + 0.08, Z_L, 10.90, MUL, sides="FLR")
fbox(gdet, FBN, -G_W, S_NL, G_W, G_W + 0.08, 10.15, 10.23, MUL, sides="FTD")
fbox(gdet, FBN, -G_W - 0.06, 0.04, G_W - 0.06, G_W + 0.08, Z_L, 10.90, MUL)                # lobby corner post
# garage portal (ramp down into the basement), recessed 1.0 m, dark interior
GAR = (FBN.sv(-303.20), FBN.sv(-309.40))
# PASS 4 (review defect 3): the ramp surface stays at or above the DEM (7.78-7.83 under the overhang) so the sim
# terrain never covers it; the descent reads only through a dark, taller portal (sill on the ramp, head 10.15).
# The DEM rises W across the ramp (7.7 at u -303 to 8.1 at u -309), so the ramp is a grid whose vertices sit 3 cm over
# the highest DEM cell round them.
GR_U = [-303.20, -304.75, -306.30, -307.85, -309.40]
GR_V = [VB1 - 1.0, VB1, 172.75, 173.75, 175.00]
gar_z = lambda u_, v_: round(max(gz_uv(u_ + du, v_ + dv) for du in (-0.5, 0.5) for dv in (-0.5, 0.5)) + 0.03, 3)  # noqa: E731
GR_Z = [[gar_z(u_, v_) for u_ in GR_U] for v_ in GR_V]
Z_GAR = min(GR_Z[1])                            # portal sill: the lowest ramp point on the base face line
Z_GAR_HEAD = 10.15
h = (GAR[0], GAR[1], Z_GAR, Z_GAR_HEAD)
holes.append(h)
reveal(gnd, FBN, h, FW, G_W, GBRICK, sill=False)
glass(gnd, FBN, h, G_W, SIGNM)                                                                     # dark interior
fbox(gdet, FBN, GAR[0] + 0.1, GAR[1] - 0.1, 0.25, 0.33, 9.92, 10.09, YEL)                        # clearance bar
sign("(clearance bar over the garage ramp: wording not legible in Street View)",
     FBN, GAR[0] + 1.6, GAR[1] - 1.6, 10.20, 10.52, FW, FW + 0.05, m=YEL)
# service door + louvre at the W end, under the overhang
g_sd = FBN.g(FBN.sv(-312.75), 1.5)
h = (FBN.sv(-312.25), FBN.sv(-313.25), g_sd + 0.03, g_sd + 2.25)
holes.append(h)
reveal(gnd, FBN, h, FW, G_W, GBRICK, sill=False)
fbox(gnd, FBN, h[0], h[1], G_W - 0.02, G_W, h[2], h[3], DOOR, sides="F")
frame_ring(gdet, FBN, h, G_W + 0.005, 0.06, MUL)
h = (FBN.sv(-314.2), FBN.sv(-315.6), 9.0, 10.2)
holes.append(h)
reveal(gnd, FBN, h, FW, G_W, GBRICK)
fbox(gnd, FBN, h[0], h[1], G_W - 0.02, G_W, h[2], h[3], LOUV, sides="F")
wall_holes(gnd, FBN, -FW, FBN.L + FW, 6.6, Z_SOF, FW, holes,
           lambda s_, z_: FIELD if s_ < S_NL and z_ > 10.9 else GBRICK)

# --- terrace / landings (concrete slabs, solid down into the ground)
def slab(u0, u1, v0, v1, ztop=Z_L, sides="NSEWT"):
    gbox(gnd, u0, u1, v0, v1, 5.8, ztop, CONC, sides=sides)


U_PL = U1 - 0.25                                # plinth inner face (-281.90)
slab(UB1, U_PL, V0, 165.0)                      # E terrace
slab(UB1, -282.55, 165.0, 170.4)                # landing behind the main steps
slab(UB1, U_PL, 170.4, 173.10)                  # NE landing
slab(-300.0, UB1, VB1, 173.10)                  # N landing in front of the lobby
slab(-300.0, -286.40, 173.10, 174.60, sides="SEWT")   # N landing W of the Henry St stair (plinth covers its N face)

# main steps (S Craig St): 6 risers x 0.175 from the sidewalk (6.85) to the landing, treads 0.30
Z_SW = 6.85
for k in range(6):
    u_front = U1 + 0.60 - 0.30 * k
    zt = Z_SW + 0.175 * (k + 1)
    gbox(gnd, -282.55, u_front, 165.0, 170.4, 5.8, zt, CONC, sides="NSEWT" if k == 0 else "NSET")
# cheek blocks at the step ends (concrete, flush with the treads, 0.25 wide)
for va, vb in ((164.75, 165.0), (170.4, 170.65)):
    gbox(gnd, -282.55, U1 + 0.60, va, vb, 5.8, Z_SW + 0.175, CONC)
# handrails: 4 sloped pipes with posts (white), Street View shows two at the ends and two dividing the flight
for vr in (165.1, 166.9, 168.5, 170.3):
    zb_, zt_ = Z_SW + 0.175 + 0.90, Z_L + 0.90
    a, b = gv(U1 + 0.45, vr, zb_), gv(-282.55, vr, zt_)
    bar3(rail, a, b, 0.045, WHITE)
    bar3(rail, gv(-282.55, vr, zt_), gv(-283.3, vr, zt_), 0.045, WHITE)
    for up in (U1 + 0.45, -282.0, -283.3):
        zz = Z_L if up < -282.5 else Z_SW + 0.175 * (1 + int((U1 + 0.60 - up) / 0.30))
        zr = zt_ if up < -282.5 else zb_ + (zt_ - zb_) * (U1 + 0.45 - up) / (U1 + 0.45 + 282.55)
        bar3(rail, gv(up, vr, zz), gv(up, vr, zr), 0.04, WHITE)

# PASS 4 (review defect 2): Henry St stair at the NE corner.  Street View (Nov 2024 pano bsnNcrM6up8RYOsW1ENk9g,
# headings 130 / 165, and Sep 2026 pano fLDdWgq9vNOkQ5aN8HYKsg heading 225) shows a ~4 m wide flight of 5 light
# treads descending NORTH from the landing to the Henry St sidewalk, just W of the corner column, with a pipe rail on
# each side and one down the middle; the grey-brick plinth with the picket railing starts at its W edge.  There is no
# ramp at the corner (the "sloped rails beyond" are the main S Craig St flight's handrails).  The easiest approach
# is the W end of the N landing, where the Henry sidewalk (7.75) is only 0.15 m below the landing (7.90).
P = gv
HS_U0, HS_U1 = -286.40, -282.40                 # stair width (u)
HS_TOP = 173.60                                 # front of the top riser (the landing edge)
HS_N, HS_T = 5, 0.30                            # risers, tread depth
Z_HB = 7.12                                     # Henry St sidewalk at the stair foot (DEM 7.06-7.23 at v 175)
HS_H = (Z_L - Z_HB) / HS_N                      # 0.156 m risers
HS_F = [HS_TOP + HS_T * (HS_N - 1 - k) for k in range(HS_N)]      # front v of step k (k = 0 bottom .. 4 top)
for k in range(HS_N):
    zt = Z_HB + HS_H * (k + 1)
    vb = HS_F[k + 1] if k < HS_N - 1 else 173.10                    # back of this tread (front of the next step up)
    vf = HS_F[k]
    zr = Z_HB + HS_H * k if k > 0 else 5.8                           # riser from the tread below (or the ground)
    gnd.add([P(HS_U0, vb, zt), P(HS_U1, vb, zt), P(HS_U1, vf, zt), P(HS_U0, vf, zt)], (0, 0, 1), CONC)   # tread
    gnd.add([P(HS_U0, vf, zr), P(HS_U1, vf, zr), P(HS_U1, vf, zt), P(HS_U0, vf, zt)], gdir(0, 1), CONC)  # riser
    gnd.add([P(HS_U1, vb, 5.8), P(HS_U1, vf, 5.8), P(HS_U1, vf, zt), P(HS_U1, vb, zt)], gdir(1, 0), CONC)  # E side
print("HENRY STAIR risers", HS_N, "x", round(HS_H, 3), "from", Z_HB, "fronts", [round(x, 2) for x in HS_F])
# grey-brick plinth (concrete cap) on the Henry St edge of the N landing, from the stair W to the landing end
FC = Face("curb_N", (HS_U0, 174.60), (-300.0, 174.60))   # s = -286.40 - u, w = v - 174.60
fbox(gnd, FC, 0.0, FC.L, 0.0, 0.25, 5.8, 8.00, GBRICK, sides="FBLR")
fbox(gnd, FC, -0.03, FC.L, -0.03, 0.28, 8.00, 8.08, CONC)
# plinth wall along S Craig St in front of the terrace (grey brick, concrete cap) + its S return
FP = Face("plinth_E", (U1 + 0.10, V0), (U1 + 0.10, 173.10))    # outer face u -281.55, s = v - 144.20
for sa, sb in ((0.0, FP.sv(164.75)), (FP.sv(170.65), FP.L)):
    fbox(gnd, FP, sa, sb, -0.35, 0.0, 5.8, 8.00, GBRICK)
    fbox(gnd, FP, sa - 0.03, sb, -0.38, 0.03, 8.00, 8.08, CONC)
gbox(gnd, UB1, U1 + 0.10, V0, V0 + 0.30, 5.8, 8.00, GBRICK)
gbox(gnd, UB1, U1 + 0.13, V0 - 0.03, V0 + 0.33, 8.00, 8.08, CONC, sides="NSEWT")

# white picket railings: on the E plinth, its S return, the N curb W of the ramp; pipe rails along the ramp
def picket_rail(pts, z_base, h=1.0, gap=0.15):
    """pts: list of (u, v) polyline at constant base z_base (or a callable z(u, v))"""
    zf = z_base if callable(z_base) else (lambda u, v: z_base)
    for (ua, va), (ub, vb) in zip(pts[:-1], pts[1:]):
        L = math.hypot(ub - ua, vb - va)
        n = max(1, int(L / gap))
        za, zb_ = zf(ua, va), zf(ub, vb)
        bar3(rail, gv(ua, va, za + h), gv(ub, vb, zb_ + h), 0.05, WHITE)
        bar3(rail, gv(ua, va, za + 0.10), gv(ub, vb, zb_ + 0.10), 0.04, WHITE)
        for i in range(n + 1):
            t = i / n
            u, v = ua + (ub - ua) * t, va + (vb - va) * t
            zz = za + (zb_ - za) * t
            bar3(rail, gv(u, v, zz + 0.10), gv(u, v, zz + h), 0.022 if i % 8 else 0.05, WHITE)


picket_rail([(U1 - 0.08, 164.70), (U1 - 0.08, V0 + 0.15), (UB1 + 0.05, V0 + 0.15)], 8.08)
picket_rail([(U1 - 0.08, 170.70), (U1 - 0.08, 173.05)], 8.08)
picket_rail([(-286.50, 174.70), (-299.95, 174.70)], 8.08)
# Henry St stair handrails: E side, middle, W side (Street View), sloped along the nosing line, top run on the landing
z_nose = lambda v: Z_L + (v - HS_TOP) * (Z_HB + HS_H - Z_L) / (HS_F[0] - HS_TOP)  # noqa: E731
for ur in (HS_U1 - 0.10, (HS_U0 + HS_U1) / 2, HS_U0 + 0.12):
    va, vb_ = HS_TOP - 0.10, HS_F[0] + 0.20
    zb_ = z_nose(HS_F[0]) + 0.90
    bar3(rail, gv(ur, 173.25, Z_L + 0.90), gv(ur, va, Z_L + 0.90), 0.045, WHITE)                  # landing run
    bar3(rail, gv(ur, va, Z_L + 0.90), gv(ur, HS_F[0], zb_), 0.045, WHITE)                       # sloped run
    bar3(rail, gv(ur, HS_F[0], zb_), gv(ur, vb_, zb_), 0.045, WHITE)                             # bottom extension
    if ur != (HS_U0 + HS_U1) / 2:
        bar3(rail, gv(ur, va, Z_L + 0.45), gv(ur, HS_F[0], z_nose(HS_F[0]) + 0.45), 0.04, WHITE)  # mid rail
    for vp, zp in ((173.25, Z_L), (va, Z_L), (HS_F[2] - 0.15, Z_HB + HS_H * 3), (vb_, gz_uv(ur, vb_))):
        ztop = Z_L + 0.90 if vp <= va else (zb_ if vp >= HS_F[0] else z_nose(vp) + 0.90)
        bar3(rail, gv(ur, vp, zp - 0.02), gv(ur, vp, ztop), 0.045, WHITE)

# garage ramp: slab from the Henry St sidewalk down to the portal, grey-brick cheek walls with a dark coping
for j in range(len(GR_V) - 1):
    for i in range(len(GR_U) - 1):
        for tri in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))):
            gnd.add([P(GR_U[a_], GR_V[b_], GR_Z[b_][a_]) for a_, b_ in tri], (0, 0, 1), CONC)
print("GARAGE ramp z (rows v", GR_V, ")", GR_Z, "portal sill", Z_GAR)
for ua, ub in ((-303.20, -302.85), (-309.75, -309.40)):
    gbox(gnd, ua, ub, VB1, 174.60, 5.8, 8.45, GBRICK)
    gbox(gnd, ua - 0.03, ub + 0.03, VB1, 174.63, 8.45, 8.53, DARKM, sides="NEWT")

# columns under the cantilever (dark grey, 0.5 m square); yellow guards in the W service bay
for (cu, cv, guard) in ((-282.55, 172.55, False), (-289.0, 172.55, False), (-296.0, 172.55, False),
                        (-302.60, 173.70, False), (-310.30, 173.70, True), (-315.30, 173.70, True)):
    zg = Z_L if cu > -300.5 else gz_uv(cu, cv)
    gbox(gnd, cu - 0.25, cu + 0.25, cv - 0.25, cv + 0.25, zg - 0.3, Z_SOF, DARKM, sides="NSEW")
    if guard:
        gbox(gdet, cu - 0.27, cu + 0.27, cv - 0.27, cv + 0.27, zg, zg + 1.0, YEL, sides="NSEWT")

# blue emergency generator in the S service gap at the SW corner (lidar 2.6-3.8 m), exhaust pipe up the corner
g_gen = gz_uv(-317.2, 142.1)
gbox(gnd, -319.0, -315.4, 141.2, 143.0, g_gen - 0.2, g_gen + 2.60, GEN, sides="NSEWT")
gbox(gnd, -319.1, -315.3, 141.1, 143.1, g_gen - 0.2, g_gen + 0.15, CONC, sides="NSEWT")   # pad
cyl(gdet, -315.75, 142.65, 0.12, g_gen + 2.60, g_gen + 3.80, DARKM, 6)
cyl(gdet, -316.35, 143.45, 0.10, g_gen + 0.5, 13.0, DARKM, 6)                              # flue up the S wall

put(gnd, "G_Ground", "FACADE_GROUND")
put(gdet, "D_Ground_Detail", "GROUND_DETAIL", collide=False)
put(rail, "D_Rails", "RAIL_DETAIL", collide=False)

# ================================================================== E. Roofs: coping, penthouse louvres / doors, units
roof, rdet = MB(), MB()
ZC0, ZC1 = Z_COPE0, Z_ROOF + 0.06
gbox(roof, U1 - 0.30, U1 + PW + 0.03, V0 - PW - 0.03, V1 + PW + 0.03, ZC0, ZC1, DARKM, sides="NSEWTD")
gbox(roof, U0 - FW - 0.03, U0 + 0.30, V0 - PW - 0.03, V1 + PW + 0.03, ZC0, ZC1, DARKM, sides="NSEWTD")
gbox(roof, U0 + 0.30, U1 - 0.30, V1 - 0.30, V1 + PW + 0.03, ZC0, ZC1, DARKM, sides="NSTD")
gbox(roof, U0 + 0.30, U1 - 0.30, V0 - PW - 0.03, V0 + 0.30, ZC0, ZC1, DARKM, sides="NSTD")
# penthouses: louvre banks, steel doors, cap flashing
R = {n: (a, b, c, d, t) for n, a, b, c, d, t, _ in MS["ROOFTOP"]}
a, b, c, d, t = R["M_Pent_W"]
gbox(roof, b, b + 0.05, 153.0, 157.5, Z_ROOF + 0.4, t - 0.5, LOUV, sides="ESNT")
gbox(roof, b, b + 0.05, 158.3, 159.3, Z_ROOF, Z_ROOF + 2.15, DOOR, sides="ESN")
a, b, c, d, t = R["M_Pent_M"]
gbox(roof, b, b + 0.05, 162.0, 163.0, Z_ROOF, Z_ROOF + 2.15, DOOR, sides="ESN")
gbox(roof, a + 1.0, a + 4.0, c - 0.05, c, Z_ROOF + 0.8, t - 0.6, LOUV, sides="SEWT")
for nm in ("M_Pent_W", "M_Pent_M", "M_Pent_M_N", "M_Pent_WN"):
    a, b, c, d, t = R[nm]
    gbox(roof, a - 0.04, b + 0.04, c - 0.04, d + 0.04, t - 0.15, t + 0.02, DARKM, sides="NSEWT")
# SW plant: three rooftop-unit fan shrouds on the low plant (top-down imagery)
a, b, c, d, t = R["M_Pent_SW"]
for k in range(3):
    cyl(rdet, a + 2.2 + k * 3.7, (c + d) / 2, 0.75, t - 0.05, t + 0.08, DARKM, 10)
# stack cap ring
a_, b_, c_, d_, t_ = MS["STACK"][1:]
gbox(roof, a_ - 0.06, b_ + 0.06, c_ - 0.06, d_ + 0.06, t_ - 0.25, t_, DARKM, sides="NSEWD")
# small unit (lidar 27.0, 3 pts) and the vent box louvres
gbox(roof, -292.25, -291.35, 158.05, 158.95, Z_ROOF - 0.05, 26.85, METAL, sides="NSEWT")
# walkway pads from the W penthouse door along the roof (brownish lines in the top-down)
for (ua, ub, va, vb) in ((-307.3, -296.0, 158.45, 159.15), (-296.7, -296.0, 159.15, 160.3), (-303.9, -303.2, 151.75, 158.45)):
    gbox(rdet, min(ua, ub), max(ua, ub), min(va, vb), max(va, vb), Z_ROOF - 0.01, Z_ROOF + 0.03, PAD, sides="T")
# PASS 4 (review defect 4): rooftop equipment on M_Pent_W (lidar points): a narrow unit along the W edge at
# u -315.0..-313.9, v 154.6..158.2 (points 30.8-31.05) and a fan box at u -312.0..-310.7, v 155.5..156.7 (30.3-30.4)
a, b, c, d, t = R["M_Pent_W"]
gbox(rdet, -315.00, -313.90, 154.60, 158.20, t - 0.05, 31.00, METAL, top_m=DARKM, sides="NSEWT")
gbox(rdet, -312.00, -310.70, 155.50, 156.70, t - 0.05, 30.35, METAL, top_m=DARKM, sides="NSEWT")
put(roof, "R_Roof", "ROOFS")
put(rdet, "R_Roof_Detail", "ROOFS_DETAIL", collide=False)


# ================================================================== F. UVs, report, verify, save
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
for s_ in SIGNS:
    ob = bpy.data.objects[s_[0]]
    print("SIGN", s_[0], repr(s_[1]), s_[2], s_[3], len(ob.data.polygons) * 2, "|", s_[4])
g = {"REF_JSON": os.path.join(ROOT, "blender", "reference", SLUG, "ref.json"), "MODEL_COLLECTION": TOP,
     "__name__": "__v__"}
exec(open(os.path.join(ROOT, "blender", "scripts", "verify_against_lidar.py")).read(), g)
r = dict(g["result"])
r.pop("lidar_only_sample_xy", None)
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

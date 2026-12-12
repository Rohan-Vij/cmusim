# Rand Building (4570 Fifth Ave at S Craig St, OSM way/44150736, cmu:false): facades and roofs (PASS 2).
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/rand_building.blend \
#       --python blender/reference/rand_building/src/facades.py
#
# 1. Opens the ground storey in the massing (RAND_BUILDING_MASSING): M_Lower (rebuilt from _plan.json) is split at the
#    ground-storey soffit SOFFIT into M_Lower (soffit .. ledge, full outline) and M_Base (grade .. soffit) whose outline
#    is notched for (a) the open entrance porch under the NE glass drum and (b) the Henry St undercroft (pass-through
#    lane + garage entrance) behind a row of piers M_Pier_*. Roof heights and the footprint do not change.
# 2. Rebuilds every other child collection of RAND_BUILDING: precast skins with punched windows, ground-floor
#    storefronts, the drum curtain wall, the NW glass curtain wall, the 6th-floor ribbon window, the entrance platform
#    and steps, signs, copings, roof detail. Box UVs, lidar check, save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Dec 2024 Fifth Ave pano AeWb0fZrZf6EIQ3RDOcRbA (h 140-170): N face, 9 window columns on floors 2-5 between
#     the drum and the NW glass, deep-set 2-light windows with a transom; ground floor = storefront in 3 structural bays
#     (piers every 3 columns) on a dark granite base with light frosted glass panels; heavy precast band above it;
#     "Citizens" bank letters over the W bay; 6th floor a continuous glass ribbon set back behind the ledge.
#   pano hPuZZDM8-1X57wi9TdEjWQ (h 200): the NE corner. The drum is a dark-glass curtain wall from floor 2 to the roof
#     with a band at every floor; its ground storey is an open porch (soffit with downlights, one column) with the
#     glazed lobby entrance set back; 3-4 steps up from Fifth, granite plinth walls with frosted glass rails ("4570").
#   Street View Sep 2026 S Craig St pano sEQx-8DyojQyXHs4aPFWtA (h 235 / 300): E face 8 columns + the SE steps, the same
#     storefront on a taller granite base (Craig falls to the S), steps up into the corner porch from Craig.
#   Street View Nov 2024 Henry St panos bsnNcrM6up8RYOsW1ENk9g, k_4HxBdPKciz_LMbGfjiJw (h 340 / 355 / 40): S face has
#     an open ground storey on square piers (every 3 window columns): "Pass-Through Lane" / "Clearance 9'6"" signs on
#     the fascia, granite dado walls, a back wall of precast panels; open through the SE corner to Craig; 5 window rows.
#   user photosphere Apr 2024 (Henry St, W end): garage ramp entrance "CLEARANCE 6'4"" behind the W undercroft bay.
#   pano Yi0cuHRA5r0iESjM194mNw (h 150 / 190): the NW stepped corner is a full-height dark-glass curtain wall (grid
#     mullions) with a glazed door at the foot; the SEI gap is closed by a black fence.
#   Export-pass fixes (REVIEW.md "Fixes after review"): "RAND" raised letters on the drum crown (SIGN_6), soffit 13.20,
#   NW doors down to the landing, drum glazing + frosted porch fascia, garage-ramp bay with dado + rail, "Clearance 9' 8"",
#   porch plinth + cheek walls, service door moved into the W bay, finer NW grid, sills merged with the reveal floors.
# Frame (massing.py): x = u cos TH - v sin TH, y = u sin TH + v cos TH, TH = 5.23 deg; +v = Fifth Ave, +u = Craig St.
# Face frame: s along a->b, w outward (right of a->b seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "rand_building", "RAND_BUILDING"
HERE = ROOT + f"/blender/reference/{SLUG}/"
TH = math.radians(5.23)
_c, _s = math.cos(TH), math.sin(TH)


def G(u, v):
    return (u * _c - v * _s, u * _s + v * _c)


# ------------------------------------------------------------------ numbers (massing.py)
K_N = 0.0776
B_LOW, B_TOP = 250.51, 249.66
S_V, W_U = 183.55, -329.45
NW1_V, NW1_U = 218.50, -324.25
NW2_V, NW2_U = 222.90, -320.80
SE1_U, SE1_V = -288.60, 186.00
SE2_U, SE2_V = -286.20, 192.60
E_TOP, E_LOW = -284.50, -283.70
DRUM_C, DRUM_R = (-293.70, 217.69), 10.0
LEDGE, ROOF, PARAPET, CROWN, LIFT = 29.90, 33.78, 34.08, 34.35, 0.03


def nB(u):
    return K_N * u + B_LOW


def nT(u):
    return K_N * u + B_TOP


# ------------------------------------------------------------------ facade numbers (Street View, see header)
SOFFIT = 13.20            # ground-storey storefront head / undercroft + porch soffit (review: 12.40 was ~0.8 low;
                          # scaled from the lidar-anchored 2.3 m floor-2 windows in the Henry + Fifth panos)
BAND_TOP = 14.55          # heavy precast band over the N/E storefronts (top), floor-2 sills just above
FFL = 8.85                # lobby / porch / storefront floor (Fifth sidewalk 8.2..9.0, Craig 7.0..7.9)
FLOORS = [14.0, 18.0, 22.0, 26.0]
ROWS_LOW = [(f + 0.80, f + 3.10) for f in FLOORS]            # floors 2-5 punched windows
ROW_F6 = (30.70, 33.00)                                      # floor 6 on the flush S / W / SE faces
ROWS_ALL = ROWS_LOW + [ROW_F6]
WIN_W = 2.05
OFF, G_W, OFF_G = 0.15, 0.02, 0.35   # precast skin, glass plane, ground-storey piers + band (w outward)
GOFF = 0.10                          # curtain-wall glass plane (drum, NW corner)
VEST_E, VEST_N = 216.00, -295.40     # porch: lobby glass runs from (E_LOW, VEST_E) to (VEST_N, nB(VEST_N))
UC_U, UC_V = -324.80, 189.00         # Henry St undercroft: u > UC_U, v < UC_V
S_BAYS = [UC_U + 9.05 * k for k in range(5)]                # S pier lines (-324.8 .. -288.6)
PIER_U = [-315.75, -306.70, -297.65]                         # free-standing undercroft piers (0.9 m square)

PRE, CONC, MEMB, METALD = "MAT_PrecastLight", "MAT_Concrete", "MAT_RoofMembraneDark", "MAT_MetalPanelDark"
GLASS, MULL, GRAN, RAIL = "MAT_GlassDark", "MAT_MullionDark", "MAT_Granite", "MAT_GlassRail"

ref = json.load(open(HERE + "ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_uv(u, v):
    return gz(*G(u, v))


# ------------------------------------------------------------------ materials (shared names / colours)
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


mat(PRE, (0.74, 0.71, 0.65), 0.8)                        # cream precast panels (massing.py)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)    # dark blue-grey office glass (shared)
mat(MULL, (0.15, 0.16, 0.17), 0.45, 0.5)                 # dark aluminium mullions, frames, doors (shared)
mat(GRAN, (0.13, 0.13, 0.13), 0.35)                      # polished dark granite base / plinths (shared)
mat(RAIL, (0.62, 0.72, 0.70), 0.25, cull=False)          # frosted light-green glass rail + base panels (shared)
mat(METALD, (0.20, 0.27, 0.28), 0.5, 0.3)                # dark teal-grey penthouse metal, drum spandrels (massing.py)
mat(CONC, (0.62, 0.61, 0.58), 0.8)
mat(MEMB, (0.16, 0.16, 0.17), 0.8)

top = bpy.data.collections[TOP]
MCOLL = bpy.data.collections[TOP + "_MASSING"]
PLAN = json.load(open(HERE + "src/_plan.json"))


# ------------------------------------------------------------------ mesh builder (face-local coords)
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
        c = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            c += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += [Vector(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def face(s, pts, nrm, m):
        s.face_xyz([V(*p) for p in pts], V(*nrm), m)

    def quad_w(s, a, b, z0, z1, w, m):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            s.face([(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, 1, 0), m)

    def rect_s(s, u, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u, w0, z0), (u, w1, z0), (u, w1, z1), (u, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and w1 - w0 > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if u1 - u0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.face([(u0, w1, z0), (u1, w1, z0), (u1, w1, z1), (u0, w1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w0, z1), (u0, w0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(u0, w0, z1), (u1, w0, z1), (u1, w1, z1), (u0, w1, z1)], (0, 0, 1), m)
        if "D" in sides: s.face([(u0, w0, z0), (u1, w0, z0), (u1, w1, z0), (u0, w1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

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


def W3(u, v, z):
    return Vector((*G(u, v), z))


def prism_uv(mb, poly, z0, z1, m_side, m_top=None, bottom=False, top=True, zfn=None):
    """vertical prism over a CCW (u, v) polygon, world coords; zfn(u, v) -> per-vertex base z (follows grade)"""
    m_top = m_top or m_side
    n = len(poly)
    lo = [W3(u, v, zfn(u, v) if zfn else z0) for u, v in poly]
    hi = [W3(u, v, z1) for u, v in poly]
    for i in range(n):
        j = (i + 1) % n
        (ua, va), (ub, vb) = poly[i], poly[j]
        L = math.hypot(ub - ua, vb - va)
        if L < 1e-5:
            continue
        nu, nv = (vb - va) / L, -(ub - ua) / L
        N = Vector((*G(nu, nv), 0.0))
        mb.face_xyz([lo[i], lo[j], hi[j], hi[i]], N, m_side)
    if top:
        mb.face_xyz(hi, (0, 0, 1), m_top)
    if bottom:
        mb.face_xyz(lo, (0, 0, -1), m_top)


def ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
            for i in range(len(poly)))
    return poly if a > 0 else list(reversed(poly))


def arc(r, a0, a1, n):
    """points on the drum circle at radius r, angles (deg) clockwise from +v (N tangent = 0, E tangent = 90)"""
    cu, cv = DRUM_C
    return [(cu + r * math.sin(math.radians(a)), cv + r * math.cos(math.radians(a)))
            for a in [a0 + (a1 - a0) * k / n for k in range(n + 1)]]


# ================================================================== 1. open the ground storey (massing split)
def ground_min(poly, buf=1.0):
    us = [p[0] for p in poly]
    vs = [p[1] for p in poly]
    best = 1e9
    for i in range(60):
        for j in range(60):
            u = min(us) - buf + (max(us) - min(us) + 2 * buf) * i / 59
            v = min(vs) - buf + (max(vs) - min(vs) + 2 * buf) * j / 59
            best = min(best, gz_uv(u, v))
    return float(best) - 0.6


LOWER = [tuple(p) for p in PLAN["M_Lower"]]
ZB = ground_min(LOWER)
BASE = [(W_U, S_V), (UC_U, S_V), (UC_U, UC_V), (SE2_U, UC_V), (SE2_U, SE2_V), (E_LOW, SE2_V), (E_LOW, VEST_E),
        (VEST_N, nB(VEST_N)), (NW2_U, nB(NW2_U)), (NW2_U, NW2_V), (NW1_U, NW2_V), (NW1_U, NW1_V), (W_U, NW1_V)]
MASS_MATS = [PRE, MEMB, CONC, METALD]


def mass_prism(name, poly, z0, z1, top_mat=CONC):
    old = bpy.data.objects.get(name)
    if old is not None:
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    poly = ccw(poly)
    bm = bmesh.new()
    lo = [bm.verts.new((*G(u, v), z0)) for u, v in poly]
    hi = [bm.verts.new((*G(u, v), z1)) for u, v in poly]
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ng = [f for f in bm.faces if len(f.verts) > 4]
    if ng:
        bmesh.ops.triangulate(bm, faces=ng, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = MASS_MATS.index(top_mat) if f.normal.z > 0.98 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for n in MASS_MATS:
        me.materials.append(bpy.data.materials[n])
    ob = bpy.data.objects.new(name, me)
    MCOLL.objects.link(ob)
    ob["cm_part"] = "massing"
    return ob


for o in list(MCOLL.objects):
    if o.name.startswith("M_Pier_") or o.name == "M_Base":
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
mass_prism("M_Lower", LOWER, SOFFIT, LEDGE + LIFT)
mass_prism("M_Base", BASE, ZB, SOFFIT)
PIERS = [(u - 0.45, u + 0.45, S_V, S_V + 0.90) for u in PIER_U]
PIERS += [(SE1_U - 0.90, SE1_U, S_V, S_V + 0.90),                 # SE corner pier
          (SE2_U - 0.90, SE2_U, SE1_V, SE1_V + 0.90)]             # pier under the SE step
for k, (u0, u1, v0, v1) in enumerate(PIERS):
    mass_prism(f"M_Pier_{k + 1}", [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], ZB, SOFFIT + 0.01, top_mat=PRE)

# ------------------------------------------------------------------ 2. clean the previous facade pass
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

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


def put(mb, name, cname, M=None, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if M is not None:
        ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


# ================================================================== faces
def turn(p, q, r):
    """> 0: left turn at q (convex corner of a CCW ring), < 0: concave, ~0: straight / tangent"""
    d1 = (q[0] - p[0], q[1] - p[1])
    d2 = (r[0] - q[0], r[1] - q[1])
    l1, l2 = math.hypot(*d1), math.hypot(*d2)
    return (d1[0] * d2[1] - d1[1] * d2[0]) / (l1 * l2)


class Face:
    def __init__(s, a, b, name, side, off=OFF, prev=None, nxt=None):
        s.a, s.b, s.name, s.side, s.off = a, b, name, side, off
        (ua, va), (ub, vb) = a, b
        du, dv = ub - ua, vb - va
        s.L = math.hypot(du, dv)
        s.du, s.dv = du / s.L, dv / s.L
        s.nu, s.nv = s.dv, -s.du
        s.p0 = Vector((*G(*a), 0.0))
        p1 = Vector((*G(*b), 0.0))
        s.t = (p1 - s.p0) / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()
        s.holes = []          # (s0, s1, z0, z1, reveal material, floor?)
        s.regions = []        # (s0, s1, z0, z1, material, w)
        # corner extension of the skin: convex corner +off, concave -off, tangent 0
        s.e0 = 0.0 if prev is None else (off if turn(prev, a, b) > 0.05 else -off if turn(prev, a, b) < -0.05 else 0.0)
        s.e1 = 0.0 if nxt is None else (off if turn(a, b, nxt) > 0.05 else -off if turn(a, b, nxt) < -0.05 else 0.0)

    def uv(s, sv, w=0.0):
        return s.a[0] + s.du * sv + s.nu * w, s.a[1] + s.dv * sv + s.nv * w

    def s_of(s, u, v):
        return (u - s.a[0]) * s.du + (v - s.a[1]) * s.dv

    def ground(s, s0=0.0, s1=None, w=1.0, fn=min):
        s1 = s.L if s1 is None else s1
        n = max(2, int(abs(s1 - s0) / 0.8) + 1)
        return fn(gz_uv(*s.uv(s0 + (s1 - s0) * k / (n - 1), w)) for k in range(n))


def build_regions(F):
    """skin quads of every region minus the holes, then the hole reveals"""
    for (s0, s1, z0, z1, m, w) in F.regions:
        H = [h for h in F.holes if h[0] < s1 - 1e-6 and h[1] > s0 + 1e-6 and h[2] < z1 - 1e-6 and h[3] > z0 + 1e-6]
        cuts = sorted({s0, s1} | {c for h in H for c in (h[0], h[1]) if s0 < c < s1})
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-5:
                continue
            mid = (a + b) / 2
            hs = sorted((h for h in H if h[0] <= mid <= h[1]), key=lambda h: h[2])
            z = z0
            for h in hs:
                if h[2] > z:
                    F.mb.quad_w(a, b, z, min(h[2], z1), w, m)
                z = max(z, h[3])
            if z1 > z:
                F.mb.quad_w(a, b, z, z1, w, m)
    for (a, b, za, zb, rm, fl) in F.holes:
        w = F.off
        F.mb.rect_s(a, G_W, w, za, zb, 1, rm)
        F.mb.rect_s(b, G_W, w, za, zb, -1, rm)
        if fl:
            F.mb.rect_z(a, b, G_W, w, za, 1, rm)
        F.mb.rect_z(a, b, G_W, w, zb, -1, rm)


def window(F, sc, za, zb, width=WIN_W):
    """deep-set office window in the precast: two lights (centre mullion) under a transom, dark frames,
    a projecting precast sill"""
    a, b = sc - width / 2, sc + width / 2
    F.holes.append((a, b, za, zb, PRE, False))      # no reveal floor: the sill box below runs back to the glass
    F.mb.quad_w(a, b, za, zb, G_W, GLASS)
    d = F.db
    e = G_W + 0.03
    fw = 0.06
    d.quad_w(a, b, zb - fw, zb, e, MULL)
    d.quad_w(a, b, za, za + fw, e, MULL)
    d.quad_w(a, a + fw, za + fw, zb - fw, e, MULL)
    d.quad_w(b - fw, b, za + fw, zb - fw, e, MULL)
    if width > 1.3:
        d.quad_w(sc - 0.035, sc + 0.035, za + fw, zb - fw, e + 0.005, MULL)
    zt = za + (zb - za) * 0.78
    d.quad_w(a + fw, b - fw, zt - 0.03, zt + 0.03, e + 0.006, MULL)
    F.db.box(a - 0.05, b + 0.05, G_W, F.off + 0.05, za - 0.08, za, PRE, "FTLR")


def glass_door(F, sc, width, zs, height, leaves=2, w=G_W):
    a, b = sc - width / 2, sc + width / 2
    zt = zs + height
    d = F.db
    e = w + 0.03
    fw = 0.08
    d.quad_w(a, a + fw, zs, zt, e, MULL)
    d.quad_w(b - fw, b, zs, zt, e, MULL)
    d.quad_w(a, b, zt - fw, zt, e, MULL)
    d.quad_w(a, b, zs, zs + 0.18, e, MULL)
    for k in range(1, leaves):
        x = a + width * k / leaves
        d.quad_w(x - 0.05, x + 0.05, zs, zt, e, MULL)
    for k in range(leaves):                                   # vertical pull bars
        x = a + width * (k + 0.5) / leaves + (0.25 if k % 2 == 0 else -0.25) * (width / leaves) / 1.0
        d.box(x - 0.02, x + 0.02, e, e + 0.06, zs + 0.85, zs + 1.75, MULL, "FLR")


def storefront_glass(F, s0, s1, z0, z1, pitch=1.55, transom=None):
    F.mb.quad_w(s0, s1, z0, z1, G_W, GLASS)
    d = F.db
    e = G_W + 0.03
    n = max(1, round((s1 - s0) / pitch))
    for k in range(n + 1):
        x = s0 + (s1 - s0) * k / n
        d.quad_w(max(s0, x - 0.04), min(s1, x + 0.04), z0, z1, e, MULL)
    d.quad_w(s0, s1, z1 - 0.08, z1, e, MULL)
    d.quad_w(s0, s1, z0, z0 + 0.08, e, MULL)
    if transom:
        d.quad_w(s0, s1, transom - 0.04, transom + 0.04, e, MULL)


def ground_storefront(F, piers, s_lo, s_hi, doors=()):
    """N / E ground storey: precast piers (granite feet) at the structural lines, a heavy band from SOFFIT to
    BAND_TOP, and between the piers granite base + frosted glass panel + storefront glazing."""
    zb = F.ground(s_lo, s_hi, w=1.0) - 0.30
    for p0, p1 in piers:
        gmax = F.ground(p0, p1, w=1.0, fn=max)
        zgr = max(gmax + 0.45, FFL - 0.25)
        F.mb.box(p0, p1, 0.0, OFF_G + 0.02, zb, zgr, GRAN, "FLRT")
        F.mb.box(p0, p1, 0.0, OFF_G, zgr, SOFFIT, PRE, "FLR")
    F.mb.box(s_lo - (OFF_G if F.e0 > 0 else 0), s_hi + (OFF_G if F.e1 > 0 else 0), 0.0, OFF_G, SOFFIT, BAND_TOP, PRE,
             "FTD")
    edges = sorted([s_lo, s_hi] + [x for p in piers for x in p])
    gaps = []
    for k in range(0, len(edges) - 1):
        a, b = edges[k], edges[k + 1]
        if b - a < 0.3:
            continue
        mid = (a + b) / 2
        if any(p0 - 1e-6 <= mid <= p1 + 1e-6 for p0, p1 in piers):
            continue
        gaps.append((a, b))
    for a, b in gaps:
        gmax = F.ground(a, b, w=1.0, fn=max)
        zgr = max(gmax + 0.35, FFL - 0.25)
        zfr = FFL + 0.55
        F.mb.box(a, b, 0.0, OFF_G - 0.10, zb, zgr, GRAN, "FT")
        F.mb.box(a, b, 0.0, OFF_G - 0.14, zgr, zfr, RAIL, "FT")
        F.mb.rect_z(a, b, G_W, OFF_G, SOFFIT, -1, PRE)        # storefront head soffit
        F.mb.rect_s(a, G_W, OFF_G, zfr, SOFFIT, 1, PRE)
        F.mb.rect_s(b, G_W, OFF_G, zfr, SOFFIT, -1, PRE)
        storefront_glass(F, a, b, zfr, SOFFIT, transom=zfr + 2.45)
    return gaps


# ------------------------------------------------------------------ face list (CCW rings, outward = right)
NA, NB_ = (DRUM_C[0], nB(DRUM_C[0])), (NW2_U, nB(NW2_U))
N_LOW = Face(NA, NB_, "N_low", "N", nxt=(NW2_U, NW2_V))
N_TOP = Face((DRUM_C[0], nT(DRUM_C[0])), (NW2_U, nT(NW2_U)), "N_top", "N", prev=(DRUM_C[0], DRUM_C[1] + DRUM_R),
             nxt=(NW2_U, NW2_V))
N_RET = Face((DRUM_C[0], DRUM_C[1] + DRUM_R), (DRUM_C[0], nT(DRUM_C[0])), "N_ret", "N",
             nxt=(NW2_U, nT(NW2_U)))
E_LOWF = Face((E_LOW, SE2_V), (E_LOW, DRUM_C[1]), "E_low", "E", prev=(SE2_U, SE2_V))
E_TOPF = Face((E_TOP, SE2_V), (E_TOP, DRUM_C[1]), "E_top", "E", prev=(SE2_U, SE2_V), nxt=(E_LOW, DRUM_C[1]))
E_RET = Face((E_TOP, DRUM_C[1]), (E_LOW, DRUM_C[1]), "E_ret", "E", prev=(E_TOP, SE2_V))
S_F = Face((W_U, S_V), (SE1_U, S_V), "S", "S", prev=(W_U, NW1_V), nxt=(SE1_U, SE1_V))
SE1_E = Face((SE1_U, S_V), (SE1_U, SE1_V), "SE1_E", "E", prev=(W_U, S_V), nxt=(SE2_U, SE1_V))
SE1_S = Face((SE1_U, SE1_V), (SE2_U, SE1_V), "SE1_S", "S", prev=(SE1_U, S_V), nxt=(SE2_U, SE2_V))
SE2_E = Face((SE2_U, SE1_V), (SE2_U, SE2_V), "SE2_E", "E", prev=(SE1_U, SE1_V), nxt=(E_LOW, SE2_V))
SE2_S = Face((SE2_U, SE2_V), (E_LOW, SE2_V), "SE2_S", "S", prev=(SE2_U, SE1_V), nxt=(E_LOW, DRUM_C[1]))
W_F = Face((W_U, NW1_V), (W_U, S_V), "W", "W", prev=(NW1_U, NW1_V), nxt=(SE1_U, S_V))
NW_A = Face((NW2_U, nB(NW2_U)), (NW2_U, NW2_V), "NW_a", "W", off=GOFF, prev=(DRUM_C[0], nB(DRUM_C[0])),
            nxt=(NW1_U, NW2_V))
NW_B = Face((NW2_U, NW2_V), (NW1_U, NW2_V), "NW_b", "N", off=GOFF, prev=(NW2_U, 230), nxt=(NW1_U, NW1_V))
NW_C = Face((NW1_U, NW2_V), (NW1_U, NW1_V), "NW_c", "W", off=GOFF, prev=(NW2_U, NW2_V), nxt=(W_U, NW1_V))
NW_D = Face((NW1_U, NW1_V), (W_U, NW1_V), "NW_d", "N", off=GOFF, prev=(NW1_U, NW2_V), nxt=(W_U, S_V))
VEST = Face((E_LOW, VEST_E), (VEST_N, nB(VEST_N)), "Vestibule", "NE", off=OFF_G)
UC_W = Face((UC_U, S_V), (UC_U, UC_V), "UC_w", "S", prev=(W_U, S_V), nxt=(SE2_U, UC_V))
UC_B = Face((UC_U, UC_V), (SE2_U, UC_V), "UC_back", "S", prev=(UC_U, S_V), nxt=(SE2_U, SE2_V))
FACES = [N_LOW, N_TOP, N_RET, E_LOWF, E_TOPF, E_RET, S_F, SE1_E, SE1_S, SE2_E, SE2_S, W_F, NW_A, NW_B, NW_C, NW_D,
         VEST, UC_W, UC_B]
SIGNS = []
LOG = {}


def ext(F, lo=True, hi=True):
    return (-F.e0 if lo else 0.0), (F.L + F.e1 if hi else F.L)


def place_rows(F, cols, rows, width=WIN_W):
    for sc in cols:
        for za, zb in rows:
            window(F, sc, za, zb, width)


def granite(F, s0, s1, z0, z1, w=None, skip=(), sides="FT"):
    """granite dado / base course in front of the skin, broken where doors or portals cut it"""
    w = F.off + 0.03 if w is None else w
    pieces = [(s0, s1)]
    for a, b in skip:
        nxt = []
        for p0, p1 in pieces:
            if b <= p0 or a >= p1:
                nxt.append((p0, p1))
                continue
            if a > p0:
                nxt.append((p0, a))
            if b < p1:
                nxt.append((b, p1))
        pieces = nxt
    for p0, p1 in pieces:
        sd = sides + ("L" if p0 > s0 + 1e-6 else "") + ("R" if p1 < s1 - 1e-6 else "")
        F.mb.box(p0, p1, 0.0, w, z0, z1, GRAN, sd)


# ---------------------------------------------------------------- N (Fifth Ave), floors G-5
# 9 window columns in 3 structural bays (piers every 3 columns), pitch L/9 ~ 3.02 m
F = N_LOW
bay = F.L / 3
N_COLS = [bay * (k // 3) + bay * ((k % 3) + 0.5) / 3 for k in range(9)]
place_rows(F, N_COLS, ROWS_LOW)
s0, s1 = ext(F)
F.regions.append((s0, s1, BAND_TOP, LEDGE + LIFT, PRE, OFF))
s_porch = F.s_of(VEST_N, nB(VEST_N))
N_PIERS = [(s_porch, s_porch + 1.0), (bay - 0.5, bay + 0.5), (2 * bay - 0.5, 2 * bay + 0.5), (F.L - 1.0, F.L)]
N_GAPS = ground_storefront(F, N_PIERS, s_porch, F.L)
# precast band end over the porch (the band runs on to the drum above the porch soffit)
F.mb.box(-0.0, s_porch, 0.0, OFF_G, SOFFIT, BAND_TOP, PRE, "FTD")
# "Citizens" bank letters on the band over the W bay (pano AeWb0f h170, Yi0cuH h190)
SIGNS.append((F, (N_GAPS[-1][0] + N_GAPS[-1][1]) / 2, SOFFIT + 0.20, 4.6, 0.90, "Citizens", OFF_G))
# "4570" sits on the frosted rail of the granite plinth under the drum (review defect 7): SIGN_2, added at the porch
SIGNS.append(None)
LOG["N_cols"] = len(N_COLS)

# ---------------------------------------------------------------- E (S Craig St), floors G-5: 8 columns
F = E_LOWF
E_COLS = [F.L * (k + 0.5) / 8 for k in range(8)]
place_rows(F, E_COLS, ROWS_LOW)
s0, s1 = ext(F)
F.regions.append((s0, s1, BAND_TOP, LEDGE + LIFT, PRE, OFF))
s_porch_e = F.s_of(E_LOW, VEST_E)
m34, m67 = (E_COLS[2] + E_COLS[3]) / 2, (E_COLS[5] + E_COLS[6]) / 2
E_PIERS = [(0.0, 1.0), (m34 - 0.5, m34 + 0.5), (m67 - 0.5, m67 + 0.5), (s_porch_e - 1.0, s_porch_e)]
ground_storefront(F, E_PIERS, 0.0, s_porch_e)
F.mb.box(s_porch_e, F.L, 0.0, OFF_G, SOFFIT, BAND_TOP, PRE, "FTD")
LOG["E_cols"] = len(E_COLS)

# ---------------------------------------------------------------- 6th floor (set back): continuous glass ribbon
RIB0, RIB1 = 30.40, 33.35


def ribbon(F, cols_pitch):
    s0, s1 = ext(F)
    F.regions.append((s0, s1, LEDGE - 0.10, RIB0, PRE, OFF))
    F.regions.append((s0, s1, RIB1, ROOF + LIFT + 0.04, PRE, OFF))
    F.holes.append((max(s0, 0.25), min(s1, F.L - 0.25), RIB0, RIB1, PRE, False))
    a, b = max(s0, 0.25), min(s1, F.L - 0.25)
    F.mb.quad_w(a, b, RIB0, RIB1, G_W, GLASS)
    d = F.db
    e = G_W + 0.03
    n = max(1, round((b - a) / cols_pitch))
    for k in range(n + 1):
        x = a + (b - a) * k / n
        d.quad_w(max(a, x - 0.04), min(b, x + 0.04), RIB0, RIB1, e, MULL)
    d.quad_w(a, b, RIB0, RIB0 + 0.07, e, MULL)
    d.quad_w(a, b, RIB1 - 0.07, RIB1, e, MULL)
    d.quad_w(a, b, RIB0 + 0.85 - 0.03, RIB0 + 0.85 + 0.03, e, MULL)        # sill-height transom
    F.db.box(a - 0.05, b + 0.05, G_W, F.off + 0.06, RIB0 - 0.08, RIB0, PRE, "FTLR")


ribbon(N_TOP, N_LOW.L / 18)
ribbon(E_TOPF, E_LOWF.L / 16)
for F in (N_RET, E_RET):
    s0, s1 = ext(F)
    F.regions.append((s0, s1, LEDGE - 0.10, ROOF + LIFT + 0.04, PRE, OFF))

# ledge at 29.9: precast cap over the lower N / E skins
for F in (N_LOW, E_LOWF):
    s0, s1 = ext(F)
    F.mb.box(s0, s1, -0.02, OFF + 0.06, LEDGE + LIFT - 0.02, LEDGE + LIFT + 0.10, CONC, "FTD")
# roof-edge metal coping on the set-back N / E walls and their returns (no parapet: roof edge ~33.85)
for F in (N_TOP, E_TOPF, N_RET, E_RET):
    s0, s1 = ext(F)
    F.db.box(s0, s1, -0.25, OFF + 0.05, ROOF + LIFT + 0.04, ROOF + LIFT + 0.12, METALD, "FTD")

# ---------------------------------------------------------------- S (Henry St): open ground storey + 13 columns
F = S_F
S_COLS = [(UC_U - W_U) / 2] + [S_BAYS[k] - W_U + 9.05 * (j + 0.5) / 3 for k in range(4) for j in range(3)]
place_rows(F, S_COLS, ROWS_ALL)
s0, s1 = ext(F)
F.regions.append((s0, s1, SOFFIT, PARAPET + LIFT, PRE, OFF))
s_uc = UC_U - W_U
zb_s = F.ground(0, s_uc, w=1.0) - 0.30
F.regions.append((s0, s_uc, zb_s, SOFFIT, PRE, OFF))
g_w = F.ground(0, s_uc, w=1.0, fn=max)
F.mb.box(s0, s_uc + 0.02, 0.0, OFF + 0.03, zb_s, g_w + 0.50, GRAN, "FTL")
F.mb.rect_z(s_uc, F.L + F.e1, 0.0, OFF, SOFFIT, -1, PRE)               # fascia underside over the undercroft
F.mb.rect_s(s_uc, 0.0, OFF, zb_s, SOFFIT, 1, PRE)
F.db.box(s_uc, F.L, OFF, OFF + 0.04, SOFFIT - 0.02, SOFFIT + 0.14, PRE, "FD")   # drip edge
LOG["S_cols"] = len(S_COLS)
# granite dado walls between the E piers (bays 3, 4); bays 1, 2 open (garage ramp, pass-through lane)
for k in (2, 3):
    a_u, b_u = S_BAYS[k] + 0.45, S_BAYS[k + 1] - (0.45 if k < 3 else 0.90)
    a, b = F.s_of(a_u, S_V), F.s_of(b_u, S_V)
    gmax = F.ground(a, b, w=0.6, fn=max)
    zlo = F.ground(a, b, w=0.6) - 0.30
    F.mb.box(a, b, -0.40, 0.0, zlo, gmax + 1.20, GRAN, "FBTLR")
# signs on the fascia over the pass-through lane bay (pano k_4HxB h355): small green panels
lane_c = F.s_of((S_BAYS[1] + S_BAYS[2]) / 2, S_V)
SIGNS.append((F, lane_c - 0.9, SOFFIT + 0.20, 1.20, 0.22, "Pass-Through Lane", OFF))
SIGNS.append((F, lane_c + 0.6, SOFFIT + 0.20, 1.20, 0.22, "Clearance 9' 8\"", OFF))   # pano k_4HxB h354 fov 20

# undercroft back wall (v = UC_V) and its W end wall: precast panels on a granite dado
F = UC_W
zb_ = F.ground(w=0.8) - 0.30
gm = F.ground(w=0.8, fn=max)
F.regions.append((-F.e0, F.L + F.e1, gm + 1.20, SOFFIT, PRE, OFF))
granite(F, -F.e0, F.L + F.e1, zb_, gm + 1.20)
F = UC_B
zb_ = F.ground(w=0.8) - 0.30
gm = F.ground(w=0.8, fn=max)
# garage ramp in the W bay ("CLEARANCE 6'4"", photosphere; review defect 5): a ~1 m precast dado wall with a steel
# rail on top looks down onto the descending ramp (not modelled); above it the dark ramp void, with the clearance
# beam set back over the ramp at about grade + 2.4. The void is a near-black panel in the reveal.
ga, gb = F.s_of(UC_U + 1.0, UC_V), F.s_of(UC_U + 6.6, UC_V)
gzz = F.ground(ga, gb, w=0.8, fn=max)
GZ_DADO, GZ_OPEN = gzz + 1.0, gzz + 3.60
F.holes.append((ga, gb, GZ_DADO, GZ_OPEN, PRE, True))
F.mb.quad_w(ga, gb, GZ_DADO, GZ_OPEN, G_W - 0.01, MULL)                                   # ramp void
F.mb.box(ga, gb, G_W, G_W + 0.08, gzz + 2.40, gzz + 2.75, CONC, "FTD")                    # set-back clearance beam
F.mb.box(ga, gb, OFF - 0.02, OFF + 0.06, GZ_DADO, GZ_DADO + 0.06, CONC, "FT")             # dado cap
for k in range(6):                                                                         # steel rail on the dado
    x = ga + 0.15 + (gb - ga - 0.30) * k / 5
    F.mb.box(x - 0.025, x + 0.025, OFF - 0.01, OFF + 0.04, GZ_DADO + 0.06, GZ_DADO + 1.07, MULL, "FBLR")
F.mb.box(ga + 0.10, gb - 0.10, OFF - 0.02, OFF + 0.05, GZ_DADO + 1.02, GZ_DADO + 1.07, MULL, "FBTD")
F.mb.box(ga + 0.10, gb - 0.10, OFF - 0.01, OFF + 0.04, GZ_DADO + 0.55, GZ_DADO + 0.58, MULL, "FBTD")
SIGNS.append((F, (ga + gb) / 2, gzz + 2.44, 2.6, 0.28, "CLEARANCE 6'4\"", G_W + 0.08))
# steel service door at the back of the W bay, just W of the pier at u -315.75 (pano k_4HxB h318)
sd = F.s_of(-317.00, UC_V)
zd = F.ground(sd - 0.5, sd + 0.5, w=0.8, fn=max) + 0.02
F.holes.append((sd - 0.5, sd + 0.5, zd, zd + 2.15, PRE, False))
F.mb.quad_w(sd - 0.5, sd + 0.5, zd, zd + 2.15, G_W, METALD)
F.db.box(sd + 0.30, sd + 0.38, G_W, G_W + 0.06, zd + 0.95, zd + 1.05, MULL, "FLRT")
F.regions.append((-F.e0, F.L + F.e1, zb_, SOFFIT, PRE, OFF))
granite(F, -F.e0, F.L + F.e1, zb_, gm + 1.20, skip=[(ga, gb), (sd - 0.5, sd + 0.5)])
SERVICE_DOOR = (F.uv(sd, 1.0), zd)
GARAGE = (F.uv((ga + gb) / 2, 1.0), gzz)

# ---------------------------------------------------------------- SE stepped corner (flush to the roof)
for F, cols, width, rows in ((SE1_E, [SE1_E.L / 2], 1.20, ROWS_ALL), (SE1_S, [SE1_S.L / 2], 1.20, ROWS_ALL),
                             (SE2_E, [SE2_E.L * 0.25, SE2_E.L * 0.75], 1.80, ROWS_ALL),
                             (SE2_S, [SE2_S.L / 2 - 0.4], 1.20, ROWS_LOW)):
    place_rows(F, cols, rows, width)
    s0, s1 = ext(F)
    ztop = ROOF + LIFT + 0.04 if F is not SE2_S else LEDGE + LIFT
    F.regions.append((s0, s1, SOFFIT, ztop, PRE, OFF))
F = SE2_E
s_uc = F.s_of(SE2_U, UC_V)
zb_ = F.ground(s_uc, F.L, w=1.0) - 0.30
gm = F.ground(s_uc, F.L, w=1.0, fn=max)
F.regions.append((s_uc, F.L + F.e1, gm + 0.60, SOFFIT, PRE, OFF))
granite(F, s_uc, F.L + F.e1, zb_, gm + 0.60, sides="FTL")
F.mb.rect_z(0.0, s_uc, 0.0, OFF, SOFFIT, -1, PRE)
F = SE2_S
zb_ = F.ground(w=1.0) - 0.30
gm = F.ground(w=1.0, fn=max)
s0, s1 = ext(F)
F.regions.append((s0, s1, gm + 0.60, SOFFIT, PRE, OFF))
F.mb.box(s0, s1, 0.0, OFF + 0.03, zb_, gm + 0.60, GRAN, "FTLR")
for F in (SE1_E, SE1_S):
    s0, s1 = ext(F)
    F.mb.rect_z(s0, s1, 0.0, OFF, SOFFIT, -1, PRE)
# SE2 top: the 6th floor wall above the S return of the lower E wall stops at E_TOP; the bit of the lower face
# u E_TOP..E_LOW ends at the ledge (covered by SE2_S region top LEDGE). SE2_S above the ledge, u SE2_U..E_TOP:
F = SE2_S
F.regions.append((-F.e0, F.s_of(E_TOP, SE2_V) + OFF, LEDGE + LIFT, ROOF + LIFT + 0.04, PRE, OFF))

# ---------------------------------------------------------------- W (gap to the SEI): 11 columns, 5 rows
F = W_F
W_COLS = [F.L * (k + 0.5) / 11 for k in range(11)]
place_rows(F, W_COLS, ROWS_ALL)
s0, s1 = ext(F)
zb_w = F.ground(w=1.0) - 0.30
gmw = F.ground(w=1.0, fn=max)
F.regions.append((s0, s1, zb_w, PARAPET + LIFT, PRE, OFF))
# steel exit door near the S end of the W face (the gap is a service way)
sd = F.L - 4.0
zd = F.ground(sd - 0.5, sd + 0.5, w=1.0, fn=max) + 0.02
F.holes.append((sd - 0.5, sd + 0.5, zd, zd + 2.15, PRE, False))
F.mb.quad_w(sd - 0.5, sd + 0.5, zd, zd + 2.15, G_W, METALD)
F.db.box(sd - 0.38, sd - 0.30, G_W, G_W + 0.06, zd + 0.95, zd + 1.05, MULL, "FLRT")
granite(F, s0, s1, zb_w, gmw + 0.50, skip=[(sd - 0.5, sd + 0.5)])
LOG["W_cols"] = len(W_COLS)
W_DOOR = (F.uv(sd, 1.0), zd)


# ---------------------------------------------------------------- NW stepped corner: full-height glass curtain wall
def curtain(F, s0, s1, z0, z1, pitch=1.20, floors=FLOORS + [LEDGE], door=None):
    """grid curtain wall: verticals ~1.2 m, a spandrel band at each slab, a sill rail and transoms at fz+1.8 / +2.9
    (review defect 10). door = (d0, d1, ztop): no verticals below ztop inside d0..d1 (the door frame takes over)"""
    F.mb.quad_w(s0, s1, z0, z1, F.off, GLASS)
    d = F.db
    e = F.off + 0.04
    n = max(1, round((s1 - s0) / pitch))
    for k in range(n + 1):
        x = s0 + (s1 - s0) * k / n
        zlo = z0
        if door and door[0] - 0.05 < x < door[1] + 0.05:
            zlo = door[2]
        d.box(max(s0, x - 0.04), min(s1, x + 0.04), F.off, e + 0.06, zlo, z1, MULL, "FLR")
    for fz in floors:
        if z0 + 0.2 < fz < z1 - 0.2:
            d.box(s0, s1, F.off, e, fz - 0.35, fz + 0.10, MULL, "FTD")          # spandrel band at the slab
            d.box(s0, s1, F.off, e, fz + 1.05 - 0.03, fz + 1.05 + 0.03, MULL, "FTD")  # sill-height rail
            for tz in (fz + 1.8, fz + 2.9):
                if tz < z1 - 0.3:
                    d.box(s0, s1, F.off, e - 0.01, tz - 0.025, tz + 0.025, MULL, "FTD")
    d.box(s0, s1, F.off, e + 0.02, z1 - 0.12, z1, MULL, "FTD")


# glazed door at the foot of the Fifth-facing glass (pano Yi0cuH h190): second entrance off Fifth Ave. Review defect 3:
# the doors stand on the landing, not on the 0.33 m granite base course: the base and the glass are split at the door.
NW_SC = NW_B.L / 2
NW_ZS = NW_B.ground(NW_SC - 1.0, NW_SC + 1.0, w=0.8, fn=max) + 0.02
DOOR_HW = 0.95
for F in (NW_A, NW_B, NW_C, NW_D):
    zb_ = F.ground(w=0.8) - 0.30
    gm = F.ground(w=0.8, fn=max)
    s0, s1 = ext(F)
    if F is NW_A:
        s_t = F.s_of(NW2_U, nT(NW2_U))
        curtain(F, s0, s1, gm + 0.35, LEDGE + LIFT)
        curtain(F, s_t, s1, LEDGE + LIFT, ROOF + LIFT + 0.04, floors=[])
        F.db.box(s0, s_t, -0.85, F.off + 0.06, LEDGE + LIFT, LEDGE + LIFT + 0.10, METALD, "FTD")
    elif F is NW_B:
        d0, d1 = NW_SC - DOOR_HW, NW_SC + DOOR_HW
        curtain(F, s0, s1, gm + 0.35, PARAPET + LIFT, door=(d0, d1, NW_ZS + 2.40))
        F.mb.quad_w(d0, d1, NW_ZS, gm + 0.35, F.off, GLASS)                       # door glass down to the landing
        F.mb.box(s0, d0, 0.0, F.off + 0.04, zb_, gm + 0.35, GRAN, "FTR")
        F.mb.box(d1, s1, 0.0, F.off + 0.04, zb_, gm + 0.35, GRAN, "FTL")
        F.mb.box(d0, d1, 0.0, F.off + 0.04, zb_, NW_ZS - 0.02, GRAN, "FT")
        continue
    else:
        curtain(F, s0, s1, gm + 0.35, PARAPET + LIFT)
    F.mb.box(s0, s1, 0.0, F.off + 0.04, zb_, gm + 0.35, GRAN, "FT")
F = NW_B
sc, zs = NW_SC, NW_ZS
glass_door(F, sc, 1.90, zs, 2.40, leaves=2, w=F.off)
F.mb.box(sc - 1.3, sc + 1.3, 0.0, F.off + 1.2, zs - 0.25, zs, GRAN, "FTLR")       # threshold landing
NW_DOOR = (F.uv(sc, 1.5), zs)

# ---------------------------------------------------------------- NE drum: dark-glass curtain wall from floor 2 to the roof
DR = coll("FACADE_NE")
dmb, ddb = MB(), MB()
ARC_E2N = arc(DRUM_R, 90.0, 0.0, 14)          # CCW (E tangent -> N tangent): outward = right
DRUM_Z0, DRUM_Z1 = SOFFIT, CROWN - 0.02
for i in range(14):
    F = Face(ARC_E2N[i], ARC_E2N[i + 1], f"Drum{i}", "NE", off=GOFF)
    e0 = 0.0
    curtain_floors = FLOORS + [LEDGE]
    mb_, db_ = F.mb, F.db
    mb_.quad_w(-0.01, F.L + 0.01, DRUM_Z0 + 0.60, ROOF - 0.10, F.off, GLASS)
    # light frosted-glass fascia over the porch (review defect 4); its underside is the only soffit face here
    # (the old precast rect_z under it was coplanar: defect 8)
    mb_.box(-0.01, F.L + 0.01, 0.0, F.off + 0.06, DRUM_Z0, DRUM_Z0 + 0.60, RAIL, "FD")
    # dense horizontal glazing: a slim light floor line at each slab and slim dark transoms, 3 lights per storey
    for fz in curtain_floors:
        db_.box(-0.01, F.L + 0.01, F.off, F.off + 0.05, fz - 0.15, fz + 0.10, RAIL, "FTD")
        for tz in (fz + 1.35, fz + 2.70):
            if tz < ROOF - 0.3:
                db_.box(-0.01, F.L + 0.01, F.off, F.off + 0.04, tz - 0.03, tz + 0.03, MULL, "FTD")
    db_.box(-0.04, 0.04, F.off, F.off + 0.12, DRUM_Z0 + 0.60, ROOF - 0.10, MULL, "FLR")       # vertical mullion
    mb_.box(-0.01, F.L + 0.01, 0.0, F.off + 0.06, ROOF - 0.10, CROWN + LIFT, METALD, "FTD")   # crown fascia
    put(F.mb, f"F_Drum{i}_skin", "FACADE_NE", F.M)
    put(F.db, f"F_Drum{i}_detail", "WINDOW_DETAIL", F.M, collide=False)

# ---------------------------------------------------------------- porch: lobby glass, platform, steps, column, rails
F = VEST
storefront_glass(F, 0.0, F.L, FFL, SOFFIT, pitch=1.6, transom=FFL + 2.75)
F.mb.rect_z(0.0, F.L, G_W, OFF_G, SOFFIT, -1, PRE)
d_c = F.L / 2
for dc in (d_c - 2.3, d_c + 2.3):                                      # two pairs of glass doors
    glass_door(F, dc, 1.90, FFL, 2.50, leaves=2)
MAIN_ENTRANCE = (F.uv(d_c, 2.0), FFL)

ent = MB()
PLAT = ccw([(E_LOW, VEST_E)] + arc(DRUM_R, 90.0, 0.0, 14) + [(VEST_N, nB(VEST_N))])
zplat0 = min(gz_uv(u, v) for u, v in PLAT) - 0.30
prism_uv(ent, PLAT, zplat0, FFL, GRAN, CONC)
STEP_T = 0.32
FLIGHTS = {}
# review defect 7: the Fifth flight starts E of a granite plinth (0 .. PLINTH_A deg) that carries a frosted rail with
# "4570"; each flight has a granite cheek wall (CHEEK m) with a frosted rail at both ends
FLIGHT_A = (("fifth", 15.0, 32.0), ("craig", 60.0, 88.0))
CHEEK = 0.25
PLINTH_A = 15.0 - math.degrees(CHEEK / DRUM_R)
for name, a0, a1 in FLIGHT_A:
    gs = [gz_uv(*p) for p in arc(DRUM_R + 1.8, a0, a1, 6)]
    g_low = min(gs)
    n = max(1, int(math.ceil((FFL - g_low) / 0.17 - 1e-6)))
    rise = (FFL - g_low) / n
    for j in range(1, n):
        r0, r1 = DRUM_R + (j - 1) * STEP_T - 0.01, DRUM_R + j * STEP_T
        poly = ccw(arc(r1, a0, a1, 6) + list(reversed(arc(r0, a0, a1, 6))))
        prism_uv(ent, poly, g_low - 0.35, FFL - j * rise, GRAN, CONC)
    FLIGHTS[name] = (n, round(rise, 3), round(g_low, 2), round(DRUM_R + (n - 1) * STEP_T, 2))


def radial_strip(a, side, r0, r1, wd):
    """plan quad along the radial line at angle a from r0 to r1, wd m wide on the side (+1 = increasing angle)"""
    cu, cv = DRUM_C
    ru, rv = math.sin(math.radians(a)), math.cos(math.radians(a))
    tu, tv = rv * side, -ru * side          # +angle direction (clockwise seen from above)
    return [(cu + ru * r0, cv + rv * r0), (cu + ru * r1, cv + rv * r1),
            (cu + ru * r1 + tu * wd, cv + rv * r1 + tv * wd), (cu + ru * r0 + tu * wd, cv + rv * r0 + tv * wd)]


def sloped_block(mb, quad, zbot, ztop_fn, m_side, m_top):
    """vertical block over a plan quad (u, v) whose top follows ztop_fn(u, v) (a plane along the radial line)"""
    quad = ccw(quad)
    lo = [W3(u, v, zbot) for u, v in quad]
    hi = [W3(u, v, ztop_fn(u, v)) for u, v in quad]
    for i in range(4):
        j = (i + 1) % 4
        (ua, va), (ub, vb) = quad[i], quad[j]
        mb.face_xyz([lo[i], lo[j], hi[j], hi[i]], Vector((*G(vb - va, -(ub - ua)), 0.0)), m_side)
    mb.face_xyz(hi, (0, 0, 1), m_top)


CHEEKS = []
for name, a0, a1 in FLIGHT_A:
    n, rise, g_low, r_out = FLIGHTS[name]
    r_end = r_out + 0.15

    def ztop(u, v, n=n, rise=rise, g_low=g_low, r_end=r_end):
        r = math.hypot(u - DRUM_C[0], v - DRUM_C[1])
        t = min(max((r - DRUM_R) / (r_end - DRUM_R), 0.0), 1.0)
        return max(FFL + 0.20 - t * (FFL - g_low), g_low + 0.30)
    for a, side in ((a0, -1), (a1, +1)):
        q = radial_strip(a, side, DRUM_R - 0.30, r_end, CHEEK)
        sloped_block(ent, q, g_low - 0.35, ztop, GRAN, GRAN)
        CHEEKS.append((a + side * math.degrees(CHEEK / 2 / DRUM_R), r_end, ztop))
# granite plinth under the drum, E of the first N pier (0 .. PLINTH_A deg), about 0.9 m over the Fifth sidewalk
pl_out = arc(DRUM_R + 0.30, 0.0, PLINTH_A, 4)
pl_in = arc(DRUM_R - 0.30, 0.0, PLINTH_A, 4)
PLINTH_TOP = max(gz_uv(*p) for p in pl_out) + 0.90
prism_uv(ent, ccw(pl_out + list(reversed(pl_in))), min(gz_uv(*p) for p in pl_out) - 0.35, PLINTH_TOP, GRAN, GRAN)
# porch column under the drum (pano hPuZZDM8 h200)
col_p = arc(DRUM_R - 1.5, 45.0, 45.0, 1)[0]
oct_ = [(col_p[0] + 0.33 * math.cos(math.radians(22.5 + 45 * k)), col_p[1] + 0.33 * math.sin(math.radians(22.5 + 45 * k)))
        for k in range(8)]
prism_uv(ent, oct_, FFL - 0.05, SOFFIT, PRE)
ob = bpy.data.objects.new("F_Entrance", ent.mesh("F_Entrance"))
coll("ENTRANCE").objects.link(ob)

# frosted glass rails on the platform edge between the flights, and handrails down both flights (no collision)
rl = MB()


def rail_run(pts, z_bot, z_top):
    """frosted glass rail panel with a dark cap; z_bot / z_top: a number or a function (u, v) -> z"""
    zb = z_bot if callable(z_bot) else (lambda u, v: z_bot)
    zt = z_top if callable(z_top) else (lambda u, v: z_top)
    for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
        P = [W3(u0, v0, zb(u0, v0)), W3(u1, v1, zb(u1, v1)), W3(u1, v1, zt(u1, v1)), W3(u0, v0, zt(u0, v0))]
        nu, nv = (v1 - v0), -(u1 - u0)
        rl.face_xyz(P, Vector((*G(nu, nv), 0)), RAIL)
        rl.face_xyz(P[::-1], Vector((*G(-nu, -nv), 0)), RAIL)
        # cap rail
        Q = [W3(u0, v0, zt(u0, v0)), W3(u1, v1, zt(u1, v1)), W3(u1, v1, zt(u1, v1) + 0.05), W3(u0, v0, zt(u0, v0) + 0.05)]
        rl.face_xyz(Q, Vector((*G(nu, nv), 0)), MULL)


dA = math.degrees(CHEEK / DRUM_R)
rail_run(arc(DRUM_R - 0.12, 32.0 + dA, 60.0 - dA, 5), FFL, FFL + 1.02)       # platform edge between the flights
rail_run(arc(DRUM_R - 0.12, 88.0 + dA, 90.0, 1), FFL, FFL + 1.02)
rail_run(arc(DRUM_R, 0.0, PLINTH_A, 3), PLINTH_TOP, FFL + 1.05)              # frosted rail on the plinth
for a, r_end, ztop in CHEEKS:                                                 # frosted rails on the cheek walls
    p0, p1 = arc(DRUM_R - 0.25, a, a, 1)[0], arc(r_end - 0.05, a, a, 1)[0]
    rail_run([p0, p1], ztop, lambda u, v, zf=ztop: zf(u, v) + 0.80)
# "4570" on the plinth rail, facing Fifth (pano hPuZZDM8 h200; review defect 7)
SF = Face(arc(DRUM_R + 0.03, PLINTH_A / 2 + 3.0, PLINTH_A / 2 + 3.0, 1)[0],
          arc(DRUM_R + 0.03, PLINTH_A / 2 - 3.0, PLINTH_A / 2 - 3.0, 1)[0], "sign2", "N", off=0.0)
SIGNS[1] = (SF, SF.L / 2, FFL + 0.60, 0.55, 0.22, "4570", 0.0)


def handrail(a, n, rise, g_low):
    pts = [arc(DRUM_R - 0.3 + k * STEP_T, a, a, 1)[0] for k in range(n + 1)]
    for k, (u, v) in enumerate(pts):
        z = FFL - k * rise + 0.90
        x, y = G(u, v)
        rl.face_xyz([Vector((x - 0.02, y, z - 0.9)), Vector((x + 0.02, y, z - 0.9)), Vector((x + 0.02, y, z)),
                     Vector((x - 0.02, y, z))], Vector((0, -1, 0)), MULL)
    for k in range(n):
        (u0, v0), (u1, v1) = pts[k], pts[k + 1]
        z0, z1 = FFL - k * rise + 0.90, FFL - (k + 1) * rise + 0.90
        P = [W3(u0, v0, z0 - 0.05), W3(u1, v1, z1 - 0.05), W3(u1, v1, z1), W3(u0, v0, z0)]
        rl.face_xyz(P, Vector((*G(v1 - v0, -(u1 - u0)), 0)), MULL)
        rl.face_xyz(P[::-1], Vector((*G(-(v1 - v0), (u1 - u0)), 0)), MULL)


for name, a0, a1 in FLIGHT_A:
    n, rise, g_low, _ = FLIGHTS[name]
    handrail((a0 + a1) / 2, n, rise, g_low)                 # centre handrail (the cheek walls carry the side rails)
ob = bpy.data.objects.new("F_Rails", rl.mesh("F_Rails"))
coll("RAIL_DETAIL").objects.link(ob)
ob["cm_collide"] = 0

# ================================================================== build every face
for F in FACES:
    build_regions(F)
    put(F.mb, f"F_{F.name}_skin", f"FACADE_{F.side}", F.M)
    put(F.db, f"F_{F.name}_detail", "WINDOW_DETAIL", F.M, collide=False)

# ---------------------------------------------------------------- signs (flat panels; the runtime draws the text)
# SIGN_6 "RAND": large raised letters standing on the drum crown, centred on the drum and facing the Fifth / Craig
# corner (pano hPuZZDM8 h215 p40 and the Google 3D view; review defect 1). A 5.6 x 1.2 m flat panel on the 45 deg
# bisector, tangent at r 9.75 so it stands on the 0.35 m crown band; the runtime draws the letters.
_cu, _cv = DRUM_C
_P = (_cu + 9.75 * math.sin(math.radians(45)), _cv + 9.75 * math.cos(math.radians(45)))
_t = (-math.sqrt(0.5), math.sqrt(0.5))
RF = Face((_P[0] - 2.8 * _t[0], _P[1] - 2.8 * _t[1]), (_P[0] + 2.8 * _t[0], _P[1] + 2.8 * _t[1]), "rand", "NE", off=0.0)
SIGNS.append((RF, RF.L / 2, CROWN + LIFT + 0.02, RF.L, 1.20, "RAND", 0.0, 0.05))
for i, sg in enumerate(SIGNS, 1):
    F, sc, z0, wd, ht, text, w0 = sg[:7]
    th = sg[7] if len(sg) > 7 else 0.03
    sm = MB()
    sm.box(sc - wd / 2, sc + wd / 2, w0, w0 + th, z0, z0 + ht, METALD if text in ("Pass-Through Lane", "Clearance 9' 8\"", "RAND") else PRE,
           "FTDLR")
    ob = put(sm, f"SIGN_{i}", "SIGN_DETAIL", F.M, collide=False)
    ob["text"] = text

# ================================================================== roofs: copings, penthouse detail
rf, rd = MB(), MB()


def gbox(mb, u0, u1, v0, v1, z0, z1, m):
    prism_uv(mb, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], z0, z1, m, m)


# S / W / NW parapet coping caps (massing M_Parapet_* top 34.11): a precast cap 0.05 proud of the skins
for p0, p1, side in (((W_U, NW1_V), (W_U, S_V), "W"), ((W_U, S_V), (SE1_U, S_V), "S")):
    F = Face(p0, p1, "cap", side)
    m = MB()
    m.box(-OFF - 0.05, F.L + OFF + 0.05, -0.32, OFF + 0.05, PARAPET + LIFT, PARAPET + LIFT + 0.06, CONC, "FBTLR")
    put(m, f"F_Coping_{side}", "ROOFS", F.M)
for F in (NW_B, NW_C, NW_D):
    m = MB()
    m.box(-F.e0, F.L + F.e1, -0.32, F.off + 0.08, PARAPET + LIFT, PARAPET + LIFT + 0.06, METALD, "FBTLR")
    put(m, f"F_Coping_{F.name}", "ROOFS", F.M)

# penthouse: screen louvres (horizontal slats on the outside of the screen walls), machine-room door + louvre,
# roof hatch, a few vent caps on the membrane
SU0, SU1, SV0, SV1, STOP_, ST = -311.35, -302.20, 201.15, 209.35, 39.55, 0.35
for k in range(9):
    z = ROOF + 0.6 + k * (STOP_ - ROOF - 1.0) / 8
    for (u0, u1, v0, v1) in ((SU0 - 0.06, SU1 + 0.06, SV0 - 0.06, SV0), (SU0 - 0.06, SU1 + 0.06, SV1, SV1 + 0.06),
                             (SU0 - 0.06, SU0, SV0, SV1), (SU1, SU1 + 0.06, SV0, SV1)):
        gbox(rd, u0, u1, v0, v1, z - 0.04, z, METALD)
MR = (-302.30, -292.76, 200.60, 209.35, 37.35)
gbox(rd, -297.0, -295.9, MR[2] - 0.05, MR[2], ROOF + 0.05, ROOF + 2.20, MULL)                # steel door (S side)
gbox(rd, -300.5, -298.3, MR[2] - 0.05, MR[2], ROOF + 1.20, ROOF + 2.40, MULL)                # louvre
gbox(rf, -316.0, -315.0, 190.0, 191.0, ROOF, ROOF + 0.55, METALD)                            # roof hatch
for u, v in ((-322.0, 200.0), (-322.0, 190.0), (-290.0, 189.5), (-314.0, 188.0), (-295.0, 214.0)):
    gbox(rd, u - 0.25, u + 0.25, v - 0.25, v + 0.25, ROOF, ROOF + 0.60, METALD)
ob = bpy.data.objects.new("F_Roof", rf.mesh("F_Roof"))
coll("ROOFS").objects.link(ob)
ob = bpy.data.objects.new("F_Roof_detail", rd.mesh("F_Roof_detail"))
coll("ROOF_DETAIL").objects.link(ob)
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
for F in FACES:
    print("FACE", F.name, "L", round(F.L, 2), "e", round(F.e0, 2), round(F.e1, 2), "holes", len(F.holes))


def rep(name, t):
    (u, v), z = t
    print(name, "uv", (round(u, 2), round(v, 2)), "xy", tuple(round(c, 2) for c in G(u, v)), "z", round(z, 2))


rep("MAIN_ENTRANCE", MAIN_ENTRANCE)
rep("NW_DOOR", NW_DOOR)
rep("GARAGE", GARAGE)
rep("SERVICE_DOOR", SERVICE_DOOR)
rep("W_DOOR", W_DOOR)
print("FLIGHTS", FLIGHTS, "LOG", LOG, "ZB", round(ZB, 2))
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
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" for m in o.data.materials}))
g = {"REF_JSON": HERE + "ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
r.pop("model_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

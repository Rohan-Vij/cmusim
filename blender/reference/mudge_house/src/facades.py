# Mudge House (CMU residence, Fifth Ave x Morewood Ave; OSM A way/27591703, B way/27591706, C way/27591702)
# facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/mudge_house.blend \
#       --python blender/reference/mudge_house/src/facades.py
# 1. re-execs massing.py (rebuilds MUDGE_HOUSE_MASSING; no verify / save), 2. rebuilds every other child collection of
# MUDGE_HOUSE (facades, roofs, detail), 3. box UVs, 4. lidar check, save. The massing stays the shadow / collider
# source: every facade is a skin OFF proud of its massing wall with recessed openings, so the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Google Maps 3D oblique from Morewood Ave looking W + top-down (massing pass): A = pale cream ashlar mansion, strong
#     cornice at 22.3 over an attic storey with smaller windows, low pale-tan hip roof, white chimney stacks at the N and
#     S ends, symmetric E front with two full-height bowed bays and an entrance porch between them, regular punched
#     windows (~3 bays on each flat part). B / C = flat-roofed 1960s suite towers with light walls and white membrane
#     roofs; the courtyard annex / link read as the same pale masonry as A.
#   CMU Housing (mudge.html): A floors 1-3, B / C floors 0-3 (garden level 0), the B / C semi-suite quads have "three
#     floor to ceiling windows" (photo caption), courtyard with koi pond, apartment patio "surrounded by wood fence".
#   Lidar (ref.json, massing.py): every level, outline and roof height.
#   NOT verified at street level: Street View could not be loaded (machine at 100 % CPU, the tab froze twice, in this
#   pass and the massing pass). Window counts, door positions, B / C wall material and the porch's form are inferred
#   from the oblique and from the building type; NOTES.md "Facades" lists every guess for the review.
# Export pass (after the independent review, REVIEW.md "Fixes after review (export pass ...)"): open half-round portico
#   with columns and an arched grilled door, dark-bronze casements on A without hoods / architraves, the floor-2
#   aedicule, SIGN_1, 10-facet bows, red-brick courtyard faces on B / C (MAT_BrickRed).
# Frames: G (A, C, annex, link, vestibule) and GB (B) from massing.py. Wall frame: s along p0->p1, w outward (right of
# p0->p1 seen from above), z = world Z; w = 0 is the massing wall.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "mudge_house", "MUDGE_HOUSE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, GB, bow = MS["G"], MS["GB"], MS["bow"]
BOW_N, PORCH_V, PORCH_R, PORCH_Z0 = MS["BOW_N"], MS["PORCH_V"], MS["PORCH_R"], MS["PORCH_Z0"]
A_U0, A_U1, A_V0, A_V1 = MS["A_U0"], MS["A_U1"], MS["A_V0"], MS["A_V1"]
A_IN, A_CB, A_EAVE, A_BAND, A_K = MS["A_IN"], MS["A_CB"], MS["A_EAVE"], MS["A_BAND"], MS["A_K"]
B_TOP, C_TOP = MS["B_TOP"], MS["C_TOP"]
B_W, B_E, B_S, B_N, B_NU, B_NV = (MS[k] for k in ("B_W", "B_E", "B_S", "B_N", "B_NU", "B_NV"))
C_W, C_E, C_S, C_N, C_NU, C_NV = (MS[k] for k in ("C_W", "C_E", "C_S", "C_N", "C_NU", "C_NV"))
AW0, AW1, AV0, AV1 = A_U0 + A_IN, A_U1 - A_IN, A_V0 + A_IN, A_V1 - A_IN   # A's ashlar wall line (G)

# ---- levels ----
# A (mansion, floors 1-3, ~3.8 m storeys; grade 10.75-10.95): floor 1 at 11.45 (porch roof 15.15 = the floor-2 belt)
A_WIN = ((12.15, 14.45), (15.85, 18.05), (19.55, 20.85))     # sill / head per floor (attic storey: smaller windows)
A_BELTS = ((15.00, 15.25), (19.15, 19.30))                   # belt courses under the floor-2 and attic sills
A_PLINTH = 11.55                                             # water table top
A_FLOOR1 = 11.45
# B (floors 0-3, 2.60 m; grade 8.5 NW .. 10.0 E) and C (floors 0-3, 2.85 m; grade 9.5 W .. 11.0 E); parapet to the roof
B_LV = (8.75, 11.35, 13.95, 16.55)
C_LV = (9.60, 12.45, 15.30, 18.15)
TW = (0.75, 1.90)                                            # tower window sill / head above a floor (Street View, Fifth Ave)
TWIDE, TNAR, TGAP = 1.80, 0.55, 0.60                         # wide 3-light + narrow window, alternating (Street View)
OFF, AOFF, G_W = 0.10, 0.12, 0.01                            # tower skin / A skin / glass plane (w outward of the wall)

STONE, ROOFT, MEMB = "MAT_Stone", "MAT_RoofTile", "MAT_RoofMembrane"
BRICK = "MAT_BrickRed"   # export pass (independent review): B / C COURTYARD faces are red brick over a stone garden
                         # level (Aug 2019 courtyard photo); the street faces stay pale limestone ashlar (Street View)
SIGNR = "MAT_SignRed"    # CMU wayfinding sign panel (own SIGN_ node, not a visual mesh)
METAL, GLASS, WHITE, DARK = "MAT_MetalPanel", "MAT_Glass", "MAT_WhiteSteel", "MAT_DarkBronze"

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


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


# ------------------------------------------------------------------ materials (shared names / colours; <= 8 in all)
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


mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)     # dark window glass (shared)
mat(WHITE, (0.86, 0.86, 0.84), 0.4, 0.1)                  # white sashes, tower window frames (shared)
mat(DARK, (0.11, 0.095, 0.08), 0.4, 0.6)                  # doors, rails, flue caps, A's casement frames (shared)
mat(BRICK, (0.45, 0.20, 0.15), 0.85)                       # red-brown face brick (shared name: Alumni Hall, Morewood E)
mat(SIGNR, (0.62, 0.07, 0.11), 0.5)                        # CMU red wayfinding panel
assert all(n in bpy.data.materials for n in (STONE, ROOFT, MEMB, METAL))   # from massing.py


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
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


class Wall:
    """A facade plane between world points P0 and P1; outward = right of P0->P1 seen from above."""

    def __init__(s, name, P0, P1, F=None, a=None, b=None):
        s.name, s.F, s.a, s.b = name, F, a, b
        s.p0 = Vector((*P0, 0.0))
        s.p1 = Vector((*P1, 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []

    def s_of(s, u=None, v=None):
        """wall coordinate s of a grid line u (walls along u) or v (walls along v)"""
        (ua, va), (ub, vb) = s.a, s.b
        if u is not None:
            return (u - ua) / (ub - ua) * s.L
        return (v - va) / (vb - va) * s.L

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def g(s, u, w=1.0):
        return gz(*s.xy(u, w))

    def ground(s, u0=0.0, u1=None, w=1.5, fn=min):
        u1 = s.L if u1 is None else u1
        n = max(2, int((u1 - u0) / 1.0) + 1)
        return fn(gz(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))

    def side(s):
        a = math.degrees(math.atan2(s.n.y, s.n.x)) % 360
        return "ENWS"[int(((a + 45) % 360) // 90)]


def WG(name, F, a, b):
    return Wall(name, F(*a), F(*b), F, a, b)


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


def emit(wall):
    for mb, cname, suf in ((wall.mb, f"FACADE_{wall.side()}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


# ------------------------------------------------------------------ skin with holes
def skin(mb, s0, s1, z0, z1, holes, m, w_out, w_in):
    """Flat skin face at w_out with rectangular holes (s0,s1,za,zb); each hole gets reveals back to w_in."""
    H = []
    for h in holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            H.append((a, b, za, zb))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, w_out, 1, m)
            u = max(u, b)
    for (a, b, za, zb) in H:
        mb.rect_s(a, w_in, w_out, za, zb, 1, m)
        mb.rect_s(b, w_in, w_out, za, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, zb, -1, m)
        mb.rect_z(a, b, w_in, w_out, za, 1, m)


def finish(W, ztop, m, off, ext=None, z0=None):
    """the wall's skin from below grade to ztop, holes cut, then emit"""
    ext = off if ext is None else ext
    z0 = W.ground(w=1.0) - 0.5 if z0 is None else z0
    skin(W.mb, -ext[0] if isinstance(ext, tuple) else -ext, W.L + (ext[1] if isinstance(ext, tuple) else ext),
         z0, ztop, W.holes, m, off, G_W)
    emit(W)


# ------------------------------------------------------------------ A: classical openings
def a_window(W, s0, s1, za, zh, off=AOFF, hood=False, surround=False, door=False, mullion=True):
    """punched opening in the ashlar. Export pass (independent review, Oct 2021 / Aug 2019 photos): tall multi-pane
    casements with a transom in dark bronze frames, in plain reveals with a stone sill; no hoods or architraves (kept as
    options for the floor-2 French door aedicule). mullion=False: half of a window split over two bow facets (the facet
    joint is the mullion)."""
    W.holes.append((s0, s1, za, zh))
    W.mb.rect_w(s0, s1, za, zh, G_W, 1, DARK if door else GLASS)
    w0, w1, fw = G_W, G_W + 0.05, 0.06
    W.db.box(s0, s1, w0, w1, zh - fw, zh, DARK, "FD")
    W.db.box(s0, s0 + fw, w0, w1, za, zh, DARK, "FR")
    W.db.box(s1 - fw, s1, w0, w1, za, zh, DARK, "FL")
    if door:                                       # glazed transom over a dark panelled door pair
        zt = zh - 0.55
        W.db.box(s0, s1, w0, w1 + 0.01, zt - 0.04, zt + 0.04, DARK, "FTD")
        W.db.rect_w(s0 + fw, s1 - fw, zt + 0.04, zh - fw, w0 + 0.005, 1, GLASS)
        W.db.box((s0 + s1) / 2 - 0.02, (s0 + s1) / 2 + 0.02, w0, w1, za, zt, DARK, "FLR")
    else:
        zt = za + 0.75 * (zh - za)
        W.db.box(s0, s1, w0, w1, zt - 0.035, zt + 0.035, DARK, "FTD")          # transom bar
        W.db.box(s0, s1, w0, w1, za, za + fw, DARK, "FT")                      # bottom rail
        for k in (1, 2):                                                       # 2 glazing bars per leaf
            zb = za + (zt - za) * k / 3
            W.db.box(s0, s1, w0, w1 - 0.02, zb - 0.015, zb + 0.015, DARK, "FTD")
        if mullion:
            c = (s0 + s1) / 2
            W.db.box(c - 0.03, c + 0.03, w0, w1, za, zh, DARK, "FLR")         # centre mullion
        W.db.box(s0 - 0.08, s1 + 0.08, 0.0, off + 0.07, za - 0.10, za, STONE, "FTDLR")   # sill
    if surround:
        e = 0.13
        W.db.box(s0 - e, s0, off, off + 0.04, za, zh + e, STONE, "FTLR")
        W.db.box(s1, s1 + e, off, off + 0.04, za, zh + e, STONE, "FTLR")
        W.db.box(s0, s1, off, off + 0.04, zh, zh + e, STONE, "FD")
    if hood:
        W.db.box(s0 - 0.25, s1 + 0.25, off, off + 0.17, zh + 0.15, zh + 0.30, STONE, "FTDLR")


def a_bands(W, s0, s1, off=AOFF, belts=True, plinth=True, frieze=True, zg=None):
    zg = W.ground(s0, s1, w=1.0) - 0.4 if zg is None else zg
    if plinth:
        W.mb.box(s0 - 0.06, s1 + 0.06, 0.0, off + 0.07, zg, A_PLINTH, STONE, "FTLR")
    if belts:
        for z0, z1 in A_BELTS:
            W.db.box(s0 - 0.04, s1 + 0.04, off, off + 0.06, z0, z1, STONE, "FTDLR")
    if frieze:                                         # bed moulding under the cornice soffit + modillions
        W.db.box(s0, s1, off, off + 0.05, A_CB - 0.30, A_CB, STONE, "FD")
        n = max(1, int((s1 - s0) / 0.60))
        for k in range(n):
            c = s0 + (k + 0.5) * (s1 - s0) / n
            W.db.box(c - 0.06, c + 0.06, off + 0.05, A_IN - 0.02, A_CB - 0.16, A_CB, STONE, "FDLR")


def a_floors(W, centres, width, floors=(0, 1, 2), off=AOFF, hood=(True, True, False), surround=True, zmin=None):
    for c in centres:
        for f in floors:
            za, zh = A_WIN[f]
            if zmin is not None and za < zmin:
                continue
            a_window(W, c - width / 2, c + width / 2, za, zh, off=off, hood=hood[f], surround=surround)


def crown(W, s0, s1):
    """crown moulding at the top of the cornice face (the wall line is A_IN behind the lidar outline)"""
    W.db.box(s0, s1, A_IN - 0.01, A_IN + 0.09, A_EAVE - 0.18, A_EAVE, STONE, "FTDLR")


# ================================================================== A: the mansion
# ---- generic wall-local solids (s along the wall, w outward, z up)
def prism(mb, ring, z0, z1, m, top=True, bottom=False, sides=True):
    """vertical prism over a convex (s, w) ring"""
    cs = sum(p[0] for p in ring) / len(ring)
    cw = sum(p[1] for p in ring) / len(ring)
    n = len(ring)
    if sides:
        for i in range(n):
            a, b = ring[i], ring[(i + 1) % n]
            nm = ((a[0] + b[0]) / 2 - cs, (a[1] + b[1]) / 2 - cw, 0)
            mb.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], nm, m)
    if top:
        mb.face([(p[0], p[1], z1) for p in ring], (0, 0, 1), m)
    if bottom:
        mb.face([(p[0], p[1], z0) for p in ring], (0, 0, -1), m)


def column(mb, cs, cw, r, z0, z1, m, n=12):
    prism(mb, [(cs + r * math.cos(2 * math.pi * i / n), cw + r * math.sin(2 * math.pi * i / n)) for i in range(n)],
          z0, z1, m, top=False)


def seg(mb, a, b, wd, z0, z1, m, caps=True, top=True, bottom=True):
    """box of width wd along the (s, w) segment a -> b"""
    ds, dw = b[0] - a[0], b[1] - a[1]
    L = math.hypot(ds, dw)
    ps, pw = -dw / L * wd / 2, ds / L * wd / 2
    ring = [(a[0] + ps, a[1] + pw), (a[0] - ps, a[1] - pw), (b[0] - ps, b[1] - pw), (b[0] + ps, b[1] + pw)]
    cs, cw = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    for i in range(4):
        if not caps and i % 2 == 1:
            continue
        p, q = ring[i], ring[(i + 1) % 4]
        nm = ((p[0] + q[0]) / 2 - cs, (p[1] + q[1]) / 2 - cw, 0)
        mb.face([(p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)], nm, m)
    if top:
        mb.face([(p[0], p[1], z1) for p in ring], (0, 0, 1), m)
    if bottom:
        mb.face([(p[0], p[1], z0) for p in ring], (0, 0, -1), m)


def arc_pts(c, r, n, a0=-90.0, a1=90.0):
    """(s, w) points on a half circle about (c, 0) in plan (angle 0 = straight out from the wall)"""
    out = []
    for i in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * i / n)
        out.append((c + r * math.sin(t), r * math.cos(t)))
    return out


def sz_bar(mb, a, b, wd, w0, w1, m):
    """bar in the wall plane between (s, z) points a and b, w0..w1 deep: front + two long sides"""
    ds, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(ds, dz)
    ps, pz = -dz / L * wd / 2, ds / L * wd / 2
    A0, A1 = (a[0] + ps, a[1] + pz), (a[0] - ps, a[1] - pz)
    B0, B1 = (b[0] + ps, b[1] + pz), (b[0] - ps, b[1] - pz)
    mb.face([(A0[0], w1, A0[1]), (A1[0], w1, A1[1]), (B1[0], w1, B1[1]), (B0[0], w1, B0[1])], (0, 1, 0), m)
    for P, Q, sg in ((A0, B0, 1), (A1, B1, -1)):
        mb.face([(P[0], w0, P[1]), (Q[0], w0, Q[1]), (Q[0], w1, Q[1]), (P[0], w1, P[1])], (sg * ps, 0, sg * pz), m)


# ---- E front (Morewood Ave): flat parts between and outside the two bows, the portico in the centre bay
bows = {}
for tag, v0, v1, sag in MS["BOWS"]:
    ring = bow(v0, v1, sag, n=BOW_N, inset=A_IN)
    bows[tag] = ring[1:-1]                                   # the BOW_N + 1 arc points, S -> N


def g_inv(x, y):
    c, s = math.cos(math.radians(2.1)), math.sin(math.radians(2.1))
    return x * c + y * s, -x * s + y * c


vS0, vS1 = g_inv(*bows["South"][0])[1], g_inv(*bows["South"][-1])[1]
vN0, vN1 = g_inv(*bows["North"][0])[1], g_inv(*bows["North"][-1])[1]

# portico (export pass, independent review: Google Maps place photo Oct 2021 + Aug 2019 Morewood photo): an OPEN
# half-round portico. Two free-standing Corinthian columns and flat responds carry a curved entablature (the massing
# slab M_PorchEast, z PORCH_Z0-15.15, the lidar top) with a curved wrought-iron balcony rail; an arched door with a
# semicircular fanlight and a black iron grille opens almost flush onto the paved forecourt (one low step).
DOOR_HW, DOOR_SPRING = 0.85, 13.65        # half width; springing line (apex 14.50, under the slab soffit)
COL_OFF, COL_RC, COL_R = 1.20, 1.62, 0.225
PORCH_N2 = 16


def portico(w):
    c = w.s_of(v=PORCH_V)
    zw = w.g(c, PORCH_R + 0.8)                                    # forecourt in front of the portico
    zf = zw + 0.15                                                # portico floor = door threshold (one low step)
    # floor: half disc, one step up from the forecourt
    prism(w.mb, [(c - 2.35, 0.0)] + arc_pts(c, 2.35, 12)[1:-1] + [(c + 2.35, 0.0)], zw - 0.30, zf, STONE)
    # arched door: rectangular hole to the apex, stone spandrels in the skin plane, arch soffit, archivolt, keystone
    s0, s1, r = c - DOOR_HW, c + DOOR_HW, DOOR_HW
    apex = DOOR_SPRING + r
    w.holes.append((s0, s1, zf, apex))
    w.mb.rect_w(s0, s1, zf, apex, G_W, 1, GLASS)
    arc = [(c - r * math.cos(math.pi * i / 10), DOOR_SPRING + r * math.sin(math.pi * i / 10)) for i in range(11)]
    ro = r + 0.14
    for i in range(10):
        (sa, za), (sb, zb) = arc[i], arc[i + 1]
        corner = (s0, apex) if i < 5 else (s1, apex)
        w.mb.face([(corner[0], AOFF, corner[1]), (sa, AOFF, za), (sb, AOFF, zb)], (0, 1, 0), STONE)     # spandrel
        nm = (c - (sa + sb) / 2, 0, DOOR_SPRING - (za + zb) / 2)
        w.mb.face([(sa, G_W, za), (sb, G_W, zb), (sb, AOFF, zb), (sa, AOFF, za)], nm, STONE)            # soffit
        ta, tb = math.pi * i / 10, math.pi * (i + 1) / 10                                                 # archivolt
        oa = (c - ro * math.cos(ta), DOOR_SPRING + ro * math.sin(ta))
        ob = (c - ro * math.cos(tb), DOOR_SPRING + ro * math.sin(tb))
        w.db.face([(sa, AOFF + 0.05, za), (sb, AOFF + 0.05, zb), (ob[0], AOFF + 0.05, ob[1]),
                   (oa[0], AOFF + 0.05, oa[1])], (0, 1, 0), STONE)
        w.db.face([(oa[0], AOFF, oa[1]), (ob[0], AOFF, ob[1]), (ob[0], AOFF + 0.05, ob[1]), (oa[0], AOFF + 0.05, oa[1])],
                  ((oa[0] + ob[0]) / 2 - c, 0, (oa[1] + ob[1]) / 2 - DOOR_SPRING), STONE)
    w.db.box(c - 0.12, c + 0.12, AOFF, AOFF + 0.10, apex - 0.05, apex + 0.24, STONE, "FTLR")                 # keystone
    for x in (s0 - 0.14, s1):                                                                              # archivolt legs
        w.db.box(x, x + 0.14, AOFF, AOFF + 0.05, zf, DOOR_SPRING, STONE, "FLR")
    # door leaves: dark iron frame, kick panels, grille over the glass; fanlight with radial bars
    fw, g0, g1 = 0.07, G_W, G_W + 0.05
    w.db.box(s0, s0 + fw, g0, g1, zf, DOOR_SPRING, DARK, "FR")
    w.db.box(s1 - fw, s1, g0, g1, zf, DOOR_SPRING, DARK, "FL")
    w.db.box(c - 0.04, c + 0.04, g0, g1, zf, DOOR_SPRING, DARK, "FLR")
    w.db.box(s0, s1, g0, g1, DOOR_SPRING - 0.05, DOOR_SPRING + 0.05, DARK, "FTD")
    w.db.rect_w(s0 + fw, s1 - fw, zf, zf + 0.85, g0 + 0.005, 1, DARK)
    for z in (zf + 0.85, zf + 1.75):
        w.db.box(s0, s1, g0, g1 - 0.01, z - 0.025, z + 0.025, DARK, "FTD")
    for k in range(1, 10):
        x = s0 + k * (s1 - s0) / 10
        if abs(x - c) > 0.06:
            w.db.box(x - 0.012, x + 0.012, g0, g1 - 0.015, zf + 0.85, DOOR_SPRING - 0.05, DARK, "FLR")
    for i in range(1, 6):
        t = math.pi * i / 6
        sz_bar(w.db, (c, DOOR_SPRING + 0.05), (c - (r - 0.03) * math.cos(t), DOOR_SPRING + (r - 0.03) * math.sin(t)),
               0.025, g0, g1 - 0.015, DARK)
    # responds (flat pilasters on the wall) and the two free-standing columns
    zc0, zc1 = zf + 0.25, PORCH_Z0 - 0.42
    cw = math.sqrt(COL_RC ** 2 - COL_OFF ** 2)
    for sg in (-1, 1):
        x = c + sg * COL_OFF
        w.mb.box(x - 0.22, x + 0.22, AOFF, AOFF + 0.10, zf, PORCH_Z0, STONE, "FTLR")
        w.mb.box(x - 0.30, x + 0.30, cw - 0.30, cw + 0.30, zf, zc0, STONE, "FBTLR")                     # plinth + base
        column(w.mb, x, cw, COL_R, zc0, zc1, STONE)
        w.db.box(x - 0.24, x + 0.24, cw - 0.24, cw + 0.24, zc1, PORCH_Z0 - 0.12, STONE, "FBTLR")        # capital
        w.db.box(x - 0.32, x + 0.32, cw - 0.32, cw + 0.32, PORCH_Z0 - 0.12, PORCH_Z0, STONE, "FBTDLR")  # abacus
    # entablature crown moulding round the slab edge, then the curved iron rail on the balcony
    pts = arc_pts(c, PORCH_R + 0.04, PORCH_N2)
    for a, b in zip(pts, pts[1:]):
        seg(w.db, a, b, 0.10, 15.00, 15.17, STONE)
    zr = 15.15
    rp = arc_pts(c, PORCH_R - 0.12, 16)
    for a, b in zip(rp, rp[1:]):
        seg(w.db, a, b, 0.05, zr + 0.86, zr + 0.92, DARK, caps=False)                                     # top rail
        seg(w.db, a, b, 0.03, zr + 0.06, zr + 0.10, DARK, caps=False, top=False, bottom=False)            # bottom rail
        for k in range(3):
            t = (k + 0.5) / 3
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            w.db.box(p[0] - 0.011, p[0] + 0.011, p[1] - 0.011, p[1] + 0.011, zr, zr + 0.86, DARK, "FBLR")  # bars
    return c, zw, zf


for nm, va, vb, cs in (("A_E1", AV0, vS0, (185.6, 188.4, 191.2)),
                       ("A_E2", vS1, vN0, (200.0, 207.0)),
                       ("A_E3", vN1, AV1, (215.6, 218.4, 221.2))):
    w = WG(nm, G, (AW1, va), (AW1, vb))
    zg = w.ground(w=1.0) - 0.5
    for c in cs:
        s = w.s_of(v=c)
        for f in range(3):
            a_window(w, s - 0.60, s + 0.60, *A_WIN[f])
    if nm == "A_E2":
        pc, pzw, pzf = portico(w)
        print("PORTICO", round(pc, 2), "forecourt", round(pzw, 2), "floor", round(pzf, 2))
        # French door onto the portico roof (floor 2): carved stone aedicule, a moulded frame with consoles and a
        # scrolled pediment round a cartouche (Oct 2021 photo)
        s0, s1, zh = pc - 0.62, pc + 0.62, A_WIN[1][1]
        a_window(w, s0, s1, A_BELTS[0][1] + 0.05, zh, surround=True, door=True)
        for x in (s0 - 0.27, s1 + 0.13):
            w.db.box(x, x + 0.14, AOFF, AOFF + 0.16, zh - 0.45, zh + 0.13, STONE, "FTDLR")             # consoles
        w.db.box(s0 - 0.30, s1 + 0.30, AOFF, AOFF + 0.20, zh + 0.13, zh + 0.25, STONE, "FTDLR")          # cornice
        for x0, x1 in ((s0 - 0.22, pc - 0.22), (pc + 0.22, s1 + 0.22)):
            w.db.box(x0, x1, AOFF, AOFF + 0.12, zh + 0.25, zh + 0.43, STONE, "FTLR")                    # scrolls
        w.db.box(pc - 0.20, pc + 0.20, AOFF, AOFF + 0.16, zh + 0.25, zh + 0.62, STONE, "FTLR")            # cartouche
        a_window(w, pc - 0.55, pc + 0.55, *A_WIN[2])
        # plinth split round the door; belts + frieze over the whole front
        a_bands(w, 0.0, w.L, plinth=False, zg=zg)
        a_bands(w, 0.06, pc - DOOR_HW - 0.06, belts=False, frieze=False, zg=zg)
        a_bands(w, pc + DOOR_HW + 0.06, w.L - 0.06, belts=False, frieze=False, zg=zg)
        # CMU wayfinding sign on the wall just N of the portico, ~1.25-1.55 m over the forecourt (Oct 2021 photo)
        sc = w.s_of(v=205.95)
        sm = MB()
        sm.box(sc - 0.325, sc + 0.325, AOFF, AOFF + 0.03, pzw + 1.25, pzw + 1.55, SIGNR, "FTDLR")
        so = bpy.data.objects.new("SIGN_1", sm.mesh("SIGN_1"))
        so["text"] = "Mudge House"
        so["cm_collide"] = 0
        coll("FACADE_E").objects.link(so)
        so.matrix_world = w.M
    else:
        a_bands(w, 0.0, w.L, zg=zg)
    ext = (AOFF if nm == "A_E1" else 0.0, AOFF if nm == "A_E3" else 0.0)
    if nm == "A_E1":
        crown(w, -A_IN, w.L)
    elif nm == "A_E3":
        crown(w, 0.0, w.L + A_IN)
    else:
        crown(w, 0.0, w.L)
    finish(w, A_CB, STONE, AOFF, ext=ext, z0=zg)

# bow facets: BOW_N (10) per bay, so the curve reads smooth. Three windows, each split over a facet pair (the facet
# joint is its mullion): facets (1,2), (4,5), (7,8); solid piers on facets 0, 3, 6, 9.
BOW_HALF = 0.42
assert BOW_N == 10
for tag, pts in bows.items():
    for k in range(BOW_N):
        w = Wall(f"A_Bow{tag}{k}", pts[k], pts[k + 1])
        zg = w.ground(w=1.0) - 0.5
        if k % 3 in (1, 2):
            sa, sb = (w.L - BOW_HALF, w.L + 0.03) if k % 3 == 1 else (-0.03, BOW_HALF)
            for f in range(3):
                a_window(w, sa, sb, *A_WIN[f], mullion=False)
        a_bands(w, -0.02, w.L + 0.02, zg=zg)
        finish(w, A_CB, STONE, AOFF, ext=0.03, z0=zg)

# ---- S and N ends (review, Street View from Fifth x Morewood and Morewood S): four window columns on every floor
# across the whole end; the three stacks rise from the cornice over the W half (lidar), there is no blank breast below
# the eave. Floor-2 windows on the N end carry wrought-iron Juliet rails.
def juliet(W, s0, s1, za, off=AOFF):
    w0, w1 = off + 0.06, off + 0.09
    W.db.box(s0 - 0.04, s1 + 0.04, w0, w1, za + 0.90, za + 0.95, DARK, "FBTD")
    W.db.box(s0 - 0.04, s1 + 0.04, w0, w1, za + 0.05, za + 0.09, DARK, "FBTD")
    n = max(2, int((s1 - s0) / 0.13))
    for k in range(n + 1):
        x = s0 + k * (s1 - s0) / n
        W.db.box(x - 0.01, x + 0.01, w0 + 0.005, w1 - 0.005, za + 0.09, za + 0.90, DARK, "FBLR")


for nm, a, b, tag in (("A_S", (AW0, AV0), (AW1, AV0), "S"), ("A_N", (AW1, AV1), (AW0, AV1), "N")):
    w = WG(nm, G, a, b)
    zg = w.ground(w=1.0) - 0.5
    for k in range(4):
        s = w.L * (k + 0.5) / 4
        for f in range(3):
            a_window(w, s - 0.55, s + 0.55, *A_WIN[f])
        if tag == "N":
            juliet(w, s - 0.55, s + 0.55, A_WIN[1][0])
    a_bands(w, 0.0, w.L, zg=zg)
    crown(w, -A_IN, w.L + A_IN)
    finish(w, A_CB, STONE, AOFF, ext=AOFF, z0=zg)

# ---- W (courtyard) side of A: exposed S of the annex (v 183.5-191.25, all floors) and above the link (v 216.1-223.85,
# floors 2-3); the annex / strip / block cover the rest (no openings there)
w = WG("A_W", G, (AW0, AV1), (AW0, AV0))
zg = w.ground(0.0, w.L, w=4.0) - 0.5
for c in (185.6, 188.4):
    for f in range(3):
        s = w.s_of(v=c)
        a_window(w, s - 0.55, s + 0.55, *A_WIN[f])
for c in (218.4, 221.2):
    for f in (1, 2):
        s = w.s_of(v=c)
        a_window(w, s - 0.55, s + 0.55, *A_WIN[f])
a_bands(w, w.s_of(v=191.25), w.L, zg=zg)
a_bands(w, 0.0, w.s_of(v=216.1), plinth=False, zg=zg)
crown(w, -A_IN, w.L + A_IN)
finish(w, A_CB, STONE, AOFF, ext=AOFF, z0=zg)


# ================================================================== annex, link, vestibule (pale masonry like A)
def coping(W, ztop, ext, m=STONE):
    W.db.box(-ext - 0.05, W.L + ext + 0.05, -0.25, OFF + 0.06, ztop - 0.10, ztop + 0.02, m, "FBTDLR")


def low_block(nm, a, b, ztop, cols, floors, ext=(OFF, OFF), door=None):
    """annex-type wall: stone skin, A-style windows without hoods on the given floors, coping"""
    w = WG(nm, G, a, b)
    zg = w.ground(w=1.0) - 0.5
    for c in cols:
        s = w.s_of(u=c) if a[1] == b[1] else w.s_of(v=c)
        for f in floors:
            za, zh = A_WIN[f]
            zh = min(zh, ztop - 0.6)
            if zh - za > 0.6:
                a_window(w, s - 0.5, s + 0.5, za, zh, off=OFF, hood=False)
    if door:
        s = door
        a_window(w, s - 0.55, s + 0.55, w.g(s, 1.0) + 0.15, w.g(s, 1.0) + 2.45, off=OFF, hood=False, door=True)
    w.mb.box(-ext[0], w.L + ext[1], 0.0, OFF + 0.05, zg, max(zg + 0.6, A_PLINTH - 0.4), STONE, "FTLR")
    coping(w, ztop, 0.0)
    finish(w, ztop, STONE, OFF, ext=ext, z0=zg)
    return w


AXW = A_U0 + A_IN       # the annex volumes butt A's W wall here
low_block("Annex_S", (231.90, 191.25), (AXW, 191.25), 19.80, (233.9, 236.3, 238.6), (0, 1), ext=(OFF, 0.0))
low_block("Annex_W", (231.90, 197.30), (231.90, 191.25), 19.80, (193.3, 195.3), (0, 1))
low_block("Annex_N", (236.85, 197.30), (231.90, 197.30), 19.80, (234.4,), (0, 1), ext=(0.0, OFF))
low_block("Strip_W", (236.85, 210.75), (236.85, 197.30), 20.00, (199.7, 202.6, 205.5, 208.4), (0, 1),
          ext=(0.0, 0.0))
low_block("Block_S", (232.75, 210.75), (236.85, 210.75), 22.05, (234.8,), (0, 1, 2), ext=(OFF, 0.0))
low_block("Block_W", (232.75, 216.10), (232.75, 210.75), 22.05, (212.2, 214.6), (0, 1, 2))
low_block("Block_N", (236.60, 216.10), (232.75, 216.10), 22.05, (234.7,), (0, 1, 2), ext=(0.0, OFF))
# one-storey link to B: windows on the courtyard face, a door to the courtyard
LK_TOP = 13.73
w = WG("Link_W", G, (236.60, 227.75), (236.60, 216.10))
zg = w.ground(w=1.0) - 0.5
for c in (226.0, 223.6, 218.6):
    s = w.s_of(v=c)
    a_window(w, s - 0.5, s + 0.5, 11.95, 13.10, off=OFF, hood=False)
s = w.s_of(v=221.1)
a_window(w, s - 0.55, s + 0.55, w.g(s, 1.0) + 0.15, w.g(s, 1.0) + 2.45, off=OFF, hood=False, door=True)
coping(w, LK_TOP, 0.0)
finish(w, LK_TOP, STONE, OFF, ext=(0.0, 0.0), z0=zg)

# vestibule between C and the annex (16.10): door on its E face (the walk from Morewood between C and A), a window
# on each other face. Uncertain block (NOTES).
VT = 16.10
for nm, a, b, kind in (("Vest_E", (236.40, 185.30), (236.40, 188.40), "door"),
                       ("Vest_N", (236.40, 188.40), (233.80, 188.40), "win"),
                       ("Vest_W", (233.80, 188.40), (233.80, 185.30), "win"),
                       ("Vest_S", (233.80, 185.30), (236.40, 185.30), "win")):
    w = WG(nm, G, a, b)
    zg = w.ground(w=1.0) - 0.5
    c = w.L / 2
    zf = w.g(c, 1.0) + 0.15
    if kind == "door":
        a_window(w, c - 0.55, c + 0.55, zf, zf + 2.35, off=OFF, hood=False, door=True)
        w.db.box(c - 0.9, c + 0.9, 0.0, 1.10, zf + 2.75, zf + 2.90, METAL, "FBTDLR")   # flat canopy
    else:
        a_window(w, c - 0.45, c + 0.45, zf + 0.9, zf + 2.4, off=OFF, hood=False)
    coping(w, VT, 0.0)
    finish(w, VT, STONE, OFF, ext=OFF, z0=zg)


# ================================================================== B and C: 1960s suite towers
def t_window(W, s0, s1, za, zh, lights=1, frame=METAL):
    """tower window (review: ~1.15 m tall, wide 3-light + narrow single, Street View): dark glass, grey aluminium frame
    and mullions (courtyard faces: white frames, export pass), stone sill"""
    W.holes.append((s0, s1, za, zh))
    W.mb.rect_w(s0, s1, za, zh, G_W, 1, GLASS)
    w0, w1, fw = G_W, G_W + 0.05, 0.05
    W.db.box(s0, s1, w0, w1, zh - fw, zh, frame, "FD")
    W.db.box(s0, s0 + fw, w0, w1, za, zh, frame, "FR")
    W.db.box(s1 - fw, s1, w0, w1, za, zh, frame, "FL")
    W.db.box(s0, s1, w0, w1, za, za + fw, frame, "FT")
    for k in range(1, lights):
        x = s0 + k * (s1 - s0) / lights
        W.db.box(x - 0.025, x + 0.025, w0, w1, za + fw, zh - fw, frame, "FLR")
    if frame == WHITE:                                                  # sash meeting rail
        zm = (za + zh) / 2
        W.db.box(s0, s1, w0, w1 - 0.01, zm - 0.025, zm + 0.025, frame, "FTD")
    W.db.box(s0 - 0.04, s1 + 0.04, 0.0, OFF + 0.05, za - 0.06, za, STONE, "FTDLR")


def tower_cols(L, edge):
    """alternating wide / narrow window columns, wide at both ends, centred: [(centre, width, lights)]"""
    period = TWIDE + TNAR + 2 * TGAP
    n = max(0, int((L - 2 * edge - TWIDE) / period))
    total = TWIDE * (n + 1) + (TNAR + 2 * TGAP) * n
    s, out = (L - total) / 2, []
    for k in range(n + 1):
        out.append((s + TWIDE / 2, TWIDE, 3))
        s += TWIDE + TGAP
        if k < n:
            out.append((s + TNAR / 2, TNAR, 1))
            s += TNAR + TGAP
    return out


def t_door(W, s, zf, canopy=True):
    """entrance: glazed door pair + transom in a white frame, flat canopy over it"""
    W.holes.append((s - 0.95, s + 0.95, zf, zf + 2.75))
    W.mb.rect_w(s - 0.95, s + 0.95, zf, zf + 2.75, G_W, 1, GLASS)
    w0, w1 = G_W, G_W + 0.06
    W.db.box(s - 0.95, s + 0.95, w0, w1, zf + 2.15, zf + 2.22, WHITE, "FTD")
    for x in (s - 0.95, s - 0.03, s + 0.89):
        W.db.box(x, x + 0.06, w0, w1, zf, zf + 2.75, WHITE, "FLR")
    W.db.box(s - 0.95, s + 0.95, w0, w1, zf + 2.70, zf + 2.75, WHITE, "FD")
    for x in (s - 0.25, s + 0.17):
        W.db.box(x, x + 0.08, w1, w1 + 0.05, zf + 0.95, zf + 1.05, DARK, "FTDLR")
    if canopy:
        W.mb.box(s - 1.40, s + 1.40, OFF, OFF + 1.40, zf + 2.95, zf + 3.15, METAL, "FTDLR")
    # pad at the door (the grade can fall away along the face)
    zw = W.g(s, 1.5)
    if zf - zw > 0.12:
        W.mb.box(s - 1.2, s + 1.2, OFF, OFF + 1.5, zw - 0.3, zf, STONE, "FTLR")


COURT_W, COURT_PITCH = 1.00, 2.60                             # courtyard faces: single white-framed windows


def court_cols(L, edge):
    n = max(1, int((L - 2 * edge - COURT_W) / COURT_PITCH) + 1)
    s0 = (L - (n - 1) * COURT_PITCH) / 2
    return [(s0 + k * COURT_PITCH, COURT_W, 1) for k in range(n)]


def tower_face(W, levels, ztop, mod, edge, doors=(), lone=None, louvre=False, court=False):
    """alternating wide / narrow windows on floors 1-3 (edge = solid wall at each end), small garden-level windows
    under the wide ones where the level is above grade, a string course over the garden level; doors = [s] at grade
    (a door removes the windows of its floor near it); lone = [s]: a single narrow window column instead (() = blank
    wall); louvre: a dark louvre panel at the top of the lone column.
    court (export pass, independent review, Aug 2019 courtyard photo): a courtyard face, red brick over a stone garden
    level, single ~1.0 m white-framed windows on an even pitch"""
    frame = WHITE if court else METAL
    if court:
        cols = court_cols(W.L, edge) if lone is None else [(c, COURT_W, 1) for c in lone]
    else:
        cols = tower_cols(W.L, edge) if lone is None else [(c, TNAR, 1) for c in lone]
    dz = []
    for s in doors:
        zf = W.g(s, 1.0) + 0.10                                       # doors open at the local grade
        t_door(W, s, zf)
        dz.append((s, zf))
    garden = len(levels) == 4
    for c, wd, nl in cols:
        zgl = W.g(c, 1.0)
        for i, L in enumerate(levels):
            if garden and i == 0:
                if wd < 1.0:
                    continue
                za = levels[1] - 1.00
                zh = za + 0.50                                        # small garden-level window under the string course
                if za < zgl + 0.20 or any(abs(c - s) < 1.6 and za < zf + 3.2 for s, zf in dz):
                    continue
                t_window(W, c - 0.45, c + 0.45, za, zh, 1, frame)
                continue
            za, zh = L + TW[0], L + TW[1]
            if za < zgl + 0.30:
                continue                                              # buried (garden level on the high side)
            if any(abs(c - s) < wd / 2 + 1.0 and za < zf + 3.2 for s, zf in dz):
                continue
            t_window(W, c - wd / 2, c + wd / 2, za, zh, nl, frame)
    if louvre and cols:
        c = cols[0][0]
        W.db.box(c - 0.55, c + 0.55, OFF, OFF + 0.04, ztop - 1.45, ztop - 0.75, DARK, "FTDLR")
    if garden:                                                        # string course over the garden level
        W.db.box(-OFF, W.L + OFF, OFF, OFF + 0.05, levels[1] - 0.30, levels[1] - 0.18, STONE, "FTDLR")
    coping(W, ztop, OFF)
    if not court:
        finish(W, ztop, STONE, OFF, ext=OFF)
        return
    # courtyard face: stone garden level up to the string course, red brick above it (notch faces: brick only)
    z0 = W.ground(w=1.0) - 0.5
    zs = levels[1] - 0.24 if garden else z0
    if zs > z0:
        skin(W.mb, -OFF, W.L + OFF, z0, zs, W.holes, STONE, OFF, G_W)
    skin(W.mb, -OFF, W.L + OFF, max(zs, z0), ztop, W.holes, BRICK, OFF, G_W)
    emit(W)


# ---- B (north, along Fifth Ave; GB frame)
w = WG("B_N", GB, (B_E, B_N), (B_W, B_N))
tower_face(w, B_LV, B_TOP, 1.55, 1.3)                                         # Fifth Ave face
w = WG("B_S", GB, (B_W, B_S), (B_NU, B_S))
tower_face(w, B_LV, B_TOP, 1.55, 1.3, doors=(3.2,), court=True)              # courtyard face (brick), door near W end
w = WG("B_W", GB, (B_W, B_N), (B_W, B_S))
tower_face(w, B_LV, B_TOP, 1.55, 1.3, doors=(w.L / 2,), lone=(w.L / 2,))     # Devonshire end: door + window column
w = WG("B_E", GB, (B_E, B_NV), (B_E, B_N))
tower_face(w, B_LV, B_TOP, 1.55, 1.3, lone=(w.L / 2,), louvre=True)          # E end: one narrow column + louvre (SV)
w = WG("B_NotchE", GB, (B_NU, B_S), (B_NU, B_NV))                              # notch faces above the link
tower_face(w, B_LV[2:], B_TOP, 1.55, 0.5, lone=(w.L / 2,), court=True)
w = WG("B_NotchS", GB, (B_NU, B_NV), (B_E, B_NV))
tower_face(w, B_LV[2:], B_TOP, 1.55, 0.5, lone=(w.L / 2,), court=True)

# ---- C (south, along Morewood Pl; G frame)
w = WG("C_S", G, (C_W, C_S), (C_E, C_S))
tower_face(w, C_LV, C_TOP, 1.55, 1.3, doors=(w.L - 5.0,))                     # Morewood Pl face, door near the E end
w = WG("C_N", G, (C_NU, C_N), (C_W, C_N))
tower_face(w, C_LV, C_TOP, 1.55, 1.3, doors=(w.L - 3.2,), court=True)        # courtyard face (brick), door near W end
w = WG("C_E", G, (C_E, C_S), (C_E, C_NV))
tower_face(w, C_LV, C_TOP, 1.55, 1.3, lone=())                               # Morewood Ave end: blank ashlar (SV)
w = WG("C_W", G, (C_W, C_N), (C_W, C_S))
tower_face(w, C_LV, C_TOP, 1.55, 1.3, lone=(w.L / 2,))                        # Devonshire end
w = WG("C_NotchN", G, (C_E, C_NV), (C_NU, C_NV))
tower_face(w, C_LV, C_TOP, 1.55, 0.5, lone=(w.L / 2,), court=True)
w = WG("C_NotchE", G, (C_NU, C_NV), (C_NU, C_N))
tower_face(w, C_LV, C_TOP, 1.55, 0.5, lone=())                                # recessed, blank from Morewood (SV)


# ================================================================== ROOFS (world-space builder)
rf = MB()


def fxyz(P, N, m):
    rf.face_xyz([Vector(p) for p in P], Vector(N), m)


def gbox(F, u0, u1, v0, v1, z0, z1, m, bottom=False):
    c = [Vector((*F(u, v), 0)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    for i in range(4):
        A, B = c[i], c[(i + 1) % 4]
        nn = Vector(((B - A).y, -(B - A).x, 0))
        fxyz([(A.x, A.y, z0), (B.x, B.y, z0), (B.x, B.y, z1), (A.x, A.y, z1)], tuple(nn), m)
    fxyz([(p.x, p.y, z1) for p in c], (0, 0, 1), m)
    if bottom:
        fxyz([(p.x, p.y, z0) for p in c], (0, 0, -1), m)


def beam(P, Q, wd, h, m):
    """cap strip along the 3D line P->Q (hip / ridge): a box wd wide, h high, sitting on the line"""
    P, Q = Vector(P), Vector(Q)
    d = (Q - P).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized() * (wd / 2)
    up = Vector((0, 0, h))
    c = [P - side, P + side, Q + side, Q - side]
    t = [p + up for p in c]
    fxyz([tuple(p) for p in t], (0, 0, 1), m)
    for i in range(4):
        a, b = i, (i + 1) % 4
        nn = ((c[a] + c[b]) / 2 - (P + Q) / 2)
        fxyz([tuple(c[a]), tuple(c[b]), tuple(t[b]), tuple(t[a])], tuple(nn), m)


# A: hip and ridge caps on the low hip (massing ring inner corners -> ridge ends)
half = (A_U1 - A_U0) / 2 - A_BAND
um = (A_U0 + A_U1) / 2
zr = A_EAVE + A_K * half
ra = (*G(um, A_V0 + A_BAND + half), zr)
rb = (*G(um, A_V1 - A_BAND - half), zr)
inn = [(*p, A_EAVE) for p in MS["rect"](G, A_U0 + A_BAND, A_U1 - A_BAND, A_V0 + A_BAND, A_V1 - A_BAND)]
beam(ra, rb, 0.30, 0.10, ROOFT)
for p, q in ((inn[0], ra), (inn[1], ra), (inn[2], rb), (inn[3], rb)):
    beam(p, q, 0.25, 0.08, ROOFT)

# A: chimney caps (stone cap slab, a dark flue band under it) on the six stacks (tops are lidar)
for tag, (v0, v1), stacks, ztop in (("S", (182.70, 184.15), ((243.0, 245.0), (246.3, 247.5), (249.3, 250.5)), 26.10),
                                    ("N", (222.90, 224.30), ((243.5, 245.0), (246.3, 247.5), (249.0, 250.3)), 26.55)):
    for u0, u1 in stacks:
        gbox(G, u0 - 0.08, u1 + 0.08, v0 - 0.08, v1 + 0.08, ztop - 0.18, ztop, STONE, bottom=True)
        gbox(G, u0 - 0.03, u1 + 0.03, v0 - 0.03, v1 + 0.03, ztop - 0.60, ztop - 0.45, DARK, bottom=True)
    # breast cap
    gbox(G, stacks[0][0] - 0.06, stacks[-1][1] + 0.06, v0 - 0.06, v1 + 0.06, 23.28, 23.40, STONE, bottom=True)

# A: roof boxes get a dark louvre band (vents / skylight housings, massing M_RoofBox*)
for u0, u1, v0, v1 in ((242.0, 244.5, 196.3, 197.3), (242.0, 244.5, 209.8, 210.8),
                       (247.5, 249.0, 193.8, 196.3), (247.5, 249.0, 210.5, 213.2)):
    gbox(G, u0 - 0.02, u1 + 0.02, v0 - 0.02, v1 + 0.02, 24.35, 24.60, DARK)
    gbox(G, u0 - 0.06, u1 + 0.06, v0 - 0.06, v1 + 0.06, 24.80, 24.88, METAL, bottom=True)

# B / C: roof hatches over the stairs at each end, plumbing vents, unit curbs (the imagery shows more small kit than the
# lidar resolves; nothing here rises over 0.6 m above the membrane)
for F, ztop, pts in ((GB, B_TOP, ((196.0, 233.0), (233.0, 236.0), (207.5, 234.0), (222.0, 233.5))),
                     (G, C_TOP, ((200.0, 177.5), (236.0, 176.0), (205.0, 178.5), (224.0, 177.5)))):
    for k, (u, v) in enumerate(pts):
        if k < 2:
            gbox(F, u - 0.45, u + 0.45, v - 0.45, v + 0.45, ztop - 0.05, ztop + 0.45, METAL)     # roof hatch
        else:
            gbox(F, u - 0.08, u + 0.08, v - 0.08, v + 0.08, ztop - 0.05, ztop + 0.40, DARK)      # vent stack
for n, F, (u0, u1, v0, v1), t in (("B1", GB, (202.6, 203.6, 233.7, 235.2), 20.46),
                                  ("B2", GB, (212.1, 213.1, 234.7, 235.7), 20.07),
                                  ("B3", GB, (216.6, 217.6, 233.7, 234.7), 20.59),
                                  ("C1", G, (210.9, 211.9, 176.9, 177.9), 22.06),
                                  ("C2", G, (216.4, 216.9, 175.9, 176.9), 21.94)):
    zb = B_TOP if F is GB else C_TOP
    gbox(F, u0 - 0.12, u1 + 0.12, v0 - 0.12, v1 + 0.12, zb - 0.05, zb + 0.15, METAL)
    gbox(F, u0 - 0.02, u1 + 0.02, v0 - 0.02, v1 + 0.02, t - 0.20, t - 0.12, DARK)

ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)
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
mats = sorted({s.material.name for o in _all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("MATS", len(mats), mats)
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

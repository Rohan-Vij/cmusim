# Fifth and Clyde Residence Hall (OSM way/1007453778) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fifth_clyde.blend \
#       --python blender/reference/fifth_clyde/src/facades.py
# 1. re-execs massing.py (rebuilds FIFTH_CLYDE_MASSING: set-back walls under the overhanging roof cap; no verify /
#    save), 2. rebuilds every other child collection of FIFTH_CLYDE (facades, roofs, detail, sign), 3. box UVs,
#    4. lidar check, save.
# Every facade is a skin whose outer face is the brick / panel plane, SKIN (0.20 m) proud of the massing walls, with
# recessed openings, so the massing stays the shadow / collider source and the lidar fit is unchanged.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Google Street View, Sep 2026 (Fifth Ave) and Sep 2022 (Clyde St):
#     - Fifth Ave pano 19.4 m off the S face, heading 354.45 (square-on), 325 / 15 (along it);
#     - Fifth Ave W of the building, headings 40 / 60 / 84 (SW corner, W face, lobby fascia with the CMU sign);
#     - Fifth & Clyde corner heading 320; Clyde St at v 268 (headings 240 / 300), v 290 (264 / 300), N end (174).
#   Walls: grey blend brick (mottled light/dark grey running bond) on the street faces (S, E, N); light silver metal
#   panel on the W end and (from the W obliques and the CMU description: brick / metal panel / cement panel) the
#   courtyard faces. Punched windows ~1.4 x 1.6 in light-trimmed surrounds; many reveals are rust red on one side
#   (LTL's corbelled surrounds, tuned for shading / privacy). Two-storey glazed lounges with rust-red fins and a
#   light metal frame at the corners (S face E end floors 5-6 and 2 + ground; SE end on Clyde floors 3-4; NE on Clyde
#   floors 5-6; N face floor 3). A light metal-panel ROOF CAP (fascia ~1.5 m) overhangs everything, deeply at the W
#   end, the SE corner and the courtyard side of the S bar (massing.py). SW ground floor: glazed lobby recessed under
#   a metal fascia band lettered "Carnegie Mellon University". W face: stacked projecting glazed bays near the SW
#   corner. N face ground floor: grey service / loading doors near Clyde St.
#   Window columns on the S face: measured on the square-on pano (horizontal scale from the lidar cap ends,
#   u -19.23 / 21.40); rows from a pinhole solve (f = 347.5 px on the 695 px tall view, eye ~5.6).
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = +5.55 deg.
# Wall frame: s along a->b, w outward (right of a->b seen from above, rings are CCW), z = world Z; w = 0 is the
# brick / panel plane (the skin's outer face), the massing wall is at w = -SKIN.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "fifth_clyde", "FIFTH_CLYDE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, SKIN, U_RING, L_RING = MS["G"], MS["SKIN"], MS["U_RING"], MS["L_RING"]
Z_BASE, Z_CAP0 = MS["Z_BASE"], MS["Z_CAP0"]
for m in list(bpy.data.materials):
    if m.users == 0:
        bpy.data.materials.remove(m)

# ---- levels (pinhole solve on the square-on S pano; 6 storeys, roof slab under the cap at 23.60)
FL = [8.00, 11.12, 14.24, 17.36, 20.48]          # floors 2-6
SILL, HEAD = 0.90, 2.50                           # punched windows: sill / head above the floor (1.60 tall)
WIN_W = 1.40
GF_HEAD = 7.00                                    # ground-storey punched windows
G_W = -SKIN + 0.05                                # glass plane (0.15 behind the brick plane)

BRICK, PANEL, GLASS, MULL, FIN = "MAT_BrickLightGrey", "MAT_MetalPanel", "MAT_Glass", "MAT_MullionSilver", "MAT_FinRust"
ROOFM = "MAT_RoofMembrane"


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


mat(GLASS, (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)     # shared dark window glass
mat(MULL, (0.62, 0.64, 0.66), 0.35, 0.7)                  # shared: light window frames, storefront mullions
mat(FIN, (0.52, 0.20, 0.12), 0.6, 0.2)                    # rust-red lounge fins and window reveals
assert all(n in bpy.data.materials for n in (BRICK, PANEL, ROOFM, "MAT_GreenRoof"))   # from massing.py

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
for o in list(bpy.data.objects):
    if o.name.startswith("SIGN_") and not o.users_collection:
        bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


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
    """A facade plane between grid points a=(u,v) and b=(u,v) on the brick / panel plane; outward = right of a->b."""

    def __init__(s, name, a, b, side):
        s.name, s.side = name, side
        s.a, s.b = a, b
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail
        s.holes = []                     # (s0, s1, z0, z1, red_side) holes in the skin

    def s_of(s, u=None, v=None):
        (ua, va), (ub, vb) = s.a, s.b
        if u is not None:
            return (u - ua) / (ub - ua) * s.L
        return (v - va) / (vb - va) * s.L

    def sc(s, k):
        """s of a grid coordinate along the wall (u for E-W walls, v for N-S walls)"""
        (ua, va), (ub, vb) = s.a, s.b
        return s.s_of(u=k) if abs(ub - ua) > abs(vb - va) else s.s_of(v=k)

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def ground(s, u0=0.0, u1=None, w=1.5, fn=min):
        u1 = s.L if u1 is None else u1
        n = max(2, int((u1 - u0) / 1.0) + 1)
        return fn(gz(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))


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
    for mb, cname, suf in ((wall.mb, f"FACADE_{wall.side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


# ------------------------------------------------------------------ skin with holes
def skin(W, s0, s1, z0, z1, m):
    """Flat skin face at w = 0 with rectangular holes; each hole gets reveals back to the glass plane. A hole's
    red_side ('L' / 'R' / None) paints that jamb reveal rust red (the coloured corbelled reveals)."""
    H = []
    for h in W.holes:
        a, b, za, zb = max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1)
        if b - a > 1e-3 and zb - za > 1e-3:
            H.append((a, b, za, zb, h[4]))
    mb = W.mb
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, m)
            u = max(u, b)
    for (a, b, za, zb, red) in H:
        mb.rect_s(a, G_W, 0.0, za, zb, 1, FIN if red == "L" else m)
        mb.rect_s(b, G_W, 0.0, za, zb, -1, FIN if red == "R" else m)
        mb.rect_z(a, b, G_W, 0.0, zb, -1, m)
        if abs(za - Z_BASE) > 1e-4:                    # at Z_BASE the ground-storey skin top closes it
            mb.rect_z(a, b, G_W, 0.0, za, 1, m)


_rng = [12345]


def rnd():
    """small deterministic LCG (the red reveals vary bay by bay)"""
    _rng[0] = (_rng[0] * 1103515245 + 12345) % (2 ** 31)
    return _rng[0] / 2 ** 31


def window(W, sc, z0, z1, width=WIN_W, red=0.45, surround=True, side=None):
    """punched window centred at s = sc: hole, glass, a light aluminium frame with a low transom (the inward vent),
    a light corbelled surround (head, sill, jambs 0.10 proud); a share of the windows has one rust-red jamb reveal."""
    a, b = sc - width / 2, sc + width / 2
    rs = None
    if red and rnd() < red:
        rs = side or ("L" if rnd() < 0.5 else "R")      # side: the jamb fixed per face (review: S face = W jamb)
    W.holes.append((a, b, z0, z1, rs))
    W.mb.rect_w(a, b, z0, z1, G_W, 1, GLASS)
    fw, d, w0 = 0.06, 0.05, G_W
    db = W.db
    db.box(a, b, w0, w0 + d, z1 - fw, z1, MULL, "FD")
    db.box(a, b, w0, w0 + d, z0, z0 + fw, MULL, "FT")
    db.box(a, a + fw, w0, w0 + d, z0 + fw, z1 - fw, MULL, "FR")
    db.box(b - fw, b, w0, w0 + d, z0 + fw, z1 - fw, MULL, "FL")
    zt = z0 + 0.50
    db.box(a + fw, b - fw, w0, w0 + d, zt - 0.03, zt + 0.03, MULL, "FTD")
    if surround:
        e, p = 0.12, 0.10
        db.box(a - e, b + e, 0.0, p, z1, z1 + e, PANEL, "FTLR" + "D")
        db.box(a - e, b + e, 0.0, p + 0.04, z0 - e, z0, PANEL, "FTDLR")
        db.box(a - e, a, 0.0, p, z0, z1, PANEL, "FL")
        db.box(b, b + e, 0.0, p, z0, z1, PANEL, "FR")


def lounge(W, a, b, z_floors, fins=(1 / 3, 2 / 3), frame=True, top=None):
    """glazed lounge (one or more floors): floor-to-ceiling glass between s=a and s=b on each floor in z_floors
    (list of (z0, z1)), aluminium mullions ~1.2 m, rust-red fins at the given fractions, a light metal band over each
    floor slab between the glazing, and a light metal frame (0.30 proud) round the whole group."""
    nm = max(2, round((b - a) / 1.2))
    for z0, z1 in z_floors:
        W.holes.append((a, b, z0, z1, None))
        W.mb.rect_w(a, b, z0, z1, G_W, 1, GLASS)
        for k in range(1, nm):
            s = a + (b - a) * k / nm
            W.db.box(s - 0.03, s + 0.03, G_W, G_W + 0.08, z0, z1, MULL, "FLR")
        W.db.box(a, b, G_W, G_W + 0.08, z0 + 1.05, z0 + 1.10, MULL, "FTD")
        for fr in fins:
            s = a + (b - a) * fr
            W.mb.box(s - 0.06, s + 0.06, G_W, 0.28, z0, z1, FIN, "FLR")
    zs = sorted(z_floors)
    for (z0, z1), (z2, z3) in zip(zs, zs[1:]):
        W.mb.box(a - 0.02, b + 0.02, 0.005, 0.10, z1, z2, PANEL, "FTD")
    if frame:
        za, zb = zs[0][0], zs[-1][1]
        t, p = 0.18, 0.30
        W.mb.box(a - t, b + t, 0.005, p, zb, zb + t, PANEL, "FTDLR")
        W.mb.box(a - t, b + t, 0.005, p, za - t, za, PANEL, "FTDLR")
        W.mb.box(a - t, a, 0.005, p, za, zb, PANEL, "FLR")
        W.mb.box(b, b + t, 0.005, p, za, zb, PANEL, "FLR")


def storefront(W, a, b, z0, z1, pitch=1.55, doors=()):
    """ground-storey curtain wall: glass between s=a..b, z0..z1, mullions at ~pitch, a transom at z0 + 3.0, door
    pairs (centre s, 1.9 wide) with a heavier frame and push bars"""
    W.holes.append((a, b, z0, z1, None))
    W.mb.rect_w(a, b, z0, z1, G_W, 1, GLASS)
    n = max(1, round((b - a) / pitch))
    for k in range(1, n):
        s = a + (b - a) * k / n
        W.db.box(s - 0.04, s + 0.04, G_W, G_W + 0.12, z0, z1, MULL, "FLR")
    zt = min(z0 + 3.0, z1 - 0.3)
    W.db.box(a, b, G_W, G_W + 0.12, zt - 0.04, zt + 0.04, MULL, "FTD")
    W.db.box(a, b, G_W, G_W + 0.12, z0, z0 + 0.12, MULL, "FT")
    for dc in doors:                                   # glazed door pair: heavy frame, meeting stiles, push bars
        W.db.box(dc - 1.0, dc + 1.0, G_W, G_W + 0.14, z0 + 2.25, z0 + 2.40, MULL, "FTDLR")
        for x0, x1 in ((dc - 1.0, dc - 0.88), (dc + 0.88, dc + 1.0), (dc - 0.06, dc + 0.06)):
            W.db.box(x0, x1, G_W, G_W + 0.14, z0, z0 + 2.25, MULL, "FLR")
        for sg in (-1, 1):
            W.db.box(dc + sg * 0.55 - 0.25, dc + sg * 0.55 + 0.25, G_W + 0.14, G_W + 0.19, z0 + 1.0, z0 + 1.05, MULL,
                     "FTD")


def service_door(W, sc, width, z0, height):
    """grey overhead service door (N face, by the loading area)"""
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, z0, z0 + height, None))
    W.mb.rect_w(a, b, z0, z0 + height, G_W, 1, MULL)
    for k in range(1, 6):
        z = z0 + height * k / 6
        W.db.box(a, b, G_W, G_W + 0.03, z - 0.02, z + 0.02, PANEL, "FTD")


def panel_joints(W, s0, s1, m=PANEL):
    """horizontal panel reveals at the floor lines on the metal-panel walls (0.03 proud)"""
    for f in FL:
        W.db.box(s0, s1, 0.0, 0.03, f - 0.04, f + 0.04, m, "FTD")


# ------------------------------------------------------------------ walls
def ring_walls(ring, prefix):
    out = []
    n = len(ring)
    for i in range(n):
        out.append((i, ring[i], ring[(i + 1) % n]))
    return out


z_court = 3.76
FLR = [(f + SILL, f + HEAD) for f in FL]
ALL = list(range(5))


def punched_cols(W, cols, floors=ALL, **kw):
    for f in floors:
        for c in cols:
            window(W, W.sc(c), FL[f] + SILL, FL[f] + HEAD, **kw)


def lounge_grid(W, k0, k1, floors, **kw):
    a, b = sorted((W.sc(k0), W.sc(k1)))
    lounge(W, a, b, [(FL[f] + 0.25, FL[f] + 2.85) for f in floors], **kw)


# --- upper storeys (Z_BASE .. Z_CAP0)
UPPER = {
    0: ("S", BRICK), 1: ("E", BRICK), 2: ("E", BRICK), 3: ("E", BRICK), 4: ("N", BRICK),
    5: ("W", PANEL), 6: ("W", PANEL), 7: ("W", PANEL), 8: ("W", PANEL), 9: ("W", PANEL),
    10: ("COURT", PANEL), 11: ("COURT", PANEL), 12: ("COURT", PANEL), 13: ("COURT", PANEL), 14: ("COURT", PANEL),
    15: ("W", PANEL),
}
for i, a, b in ring_walls(U_RING, "U"):
    side, m = UPPER[i]
    W = Wall(f"U{i:02d}", a, b, side)
    if i == 0:      # S face (Fifth Ave)
        punched_cols(W, [-12.0, -8.4, -4.8, -1.3, 2.6, 6.6], red=0.85, side="L")
        lounge_grid(W, 10.0, 17.6, [3, 4])
        lounge_grid(W, 10.0, 17.6, [0])
        punched_cols(W, [11.8, 15.8], floors=[1, 2], red=0.85, side="L")
    elif i == 1:    # S bar E end under the SE soffit (Clyde St), then the entrance slot (review defect 1)
        lounge_grid(W, 263.6, 274.8, [1, 2], fins=(0.25, 0.5, 0.75))
        punched_cols(W, [266.0, 271.0], floors=[0, 3, 4], red=0.85, side="L")
        punched_cols(W, [279.6, 283.2], red=0, surround=False)     # plain windows in the metal-panel slot
        sp = W.sc(MS["S_V1"])
        skin(W, 0.0, sp, Z_BASE, Z_CAP0, BRICK)
        skin(W, sp, W.L, Z_BASE, Z_CAP0, PANEL)
        W.mb.rect_z(0.0, W.L, -SKIN, 0.0, Z_BASE, -1, PANEL)
        panel_joints(W, sp, W.L)
        emit(W)
        continue
    elif i == 3:    # E face (Clyde St)
        punched_cols(W, [286.8, 290.4, 294.0, 297.6, 301.2], red=0.85, side="L")
        lounge_grid(W, 304.2, 313.0, [3, 4])
        punched_cols(W, [306.0, 310.4], floors=[0, 1, 2], red=0.85, side="L")
    elif i == 4:    # N face
        cols = [17.1, 13.6, 10.1, 6.6, 3.1, -0.4, -3.9, -7.4, -10.9, -14.4]
        punched_cols(W, cols[2:], red=0.4)
        punched_cols(W, cols[:2], floors=[0, 2, 3, 4], red=0.4)
        lounge_grid(W, 11.8, 19.4, [1])
    elif i == 5:    # N bar W end: narrow vertical glazed strip
        for f in ALL:
            window(W, W.sc(311.2), FL[f] + 0.10, FL[f] + 3.02, width=1.10, red=0, surround=False)
        W.db.box(W.sc(311.2) + 0.55, W.sc(311.2) + 0.67, 0.0, 0.10, FL[0] + 0.1, FL[-1] + 3.02, PANEL, "FLR")
        W.db.box(W.sc(311.2) - 0.67, W.sc(311.2) - 0.55, 0.0, 0.10, FL[0] + 0.1, FL[-1] + 3.02, PANEL, "FLR")
    elif i == 9:
        punched_cols(W, [303.5], red=0, surround=False)
    elif i == 10:   # N bar courtyard face
        punched_cols(W, [-10.5, -7.0, -3.5, 0.0, 3.5], red=0, surround=False)
    elif i == 11:
        punched_cols(W, [292.8, 297.0], red=0, surround=False)
    elif i == 12:
        punched_cols(W, [5.56], red=0, surround=False)
    elif i == 13:   # E wing courtyard face
        punched_cols(W, [276.4, 280.0, 283.6, 287.2], red=0, surround=False)
    elif i == 14:   # S bar courtyard face (under the 3.3 m cap overhang)
        punched_cols(W, [0.6, -3.0, -6.6, -10.2, -13.8], red=0, surround=False)
    elif i == 15:   # S bar W face, N from the SW corner: brick with one window column, the 5 projecting glazed bays,
        #             then metal panel (review defect 2, Street View W of the building headings 25 / 45)
        punched_cols(W, [264.4], red=0.6, surround=True)
        a0, a1 = sorted((W.sc(266.4), W.sc(268.8)))
        for f in ALL:
            z0, z1 = FL[f] + 0.30, FL[f] + 2.85
            W.mb.rect_w(a0, a1, z0, z1, 0.60, 1, GLASS)
            W.mb.rect_s(a0, 0.0, 0.60, z0, z1, -1, GLASS)
            W.mb.rect_s(a1, 0.0, 0.60, z0, z1, 1, GLASS)
            W.mb.box(a0 - 0.08, a1 + 0.08, 0.0, 0.68, z1, z1 + 0.16, PANEL, "FTDLR")
            W.mb.box(a0 - 0.08, a1 + 0.08, 0.0, 0.68, z0 - 0.16, z0, PANEL, "FTDLR")
            W.db.box(a0, a1, 0.60, 0.65, z0 + 1.05, z0 + 1.10, MULL, "FTD")
            W.db.box((a0 + a1) / 2 - 0.03, (a0 + a1) / 2 + 0.03, 0.60, 0.65, z0, z1, MULL, "FLR")
        sb = W.sc(266.0)
        skin(W, 0.0, min(sb, W.L), Z_BASE, Z_CAP0, PANEL)
        skin(W, min(sb, W.L), W.L, Z_BASE, Z_CAP0, BRICK)
        W.mb.rect_z(0.0, W.L, -SKIN, 0.0, Z_BASE, -1, PANEL)
        panel_joints(W, 0.0, min(sb, W.L))
        emit(W)
        continue
    skin(W, 0.0, W.L, Z_BASE, Z_CAP0, m)
    W.mb.rect_z(0.0, W.L, -SKIN, 0.0, Z_BASE, -1, PANEL)          # underside of the skin where it overhangs
    if m == PANEL:
        panel_joints(W, 0.0, W.L)
    emit(W)

# --- ground storey (grade .. Z_BASE)
LOWER = {0: ("S", PANEL), 1: ("S", BRICK), 2: ("S", BRICK), 3: ("E", BRICK), 4: ("E", BRICK), 5: ("E", BRICK),
         6: ("N", BRICK)}
for i, a, b in ring_walls(L_RING, "L"):
    o = i if i < 4 else (i - 2 if i >= 6 else None)     # index before the entrance recess (i 4, 5 are new)
    if o is None:
        side, m = ("E", BRICK) if i == 4 else ("E", PANEL)
    else:
        side, m = LOWER.get(o, ("COURT" if 12 <= o <= 19 else "W", PANEL))
    W = Wall(f"L{i:02d}", a, b, side)
    g = W.ground(w=1.5)
    zb = g - 0.30
    gfs = max(g + 0.90, 4.30)
    if i == 0:      # SW lobby storefront (behind the fascia band) with the main entrance pair
        storefront(W, 0.15, W.L - 0.15, g + 0.05, 7.15, doors=(W.sc(-11.0),))
    elif i == 5:    # Clyde St entrance: storefront recessed to u 17.6 under the canopy, door pair, rust-red N jamb
        gi = W.ground(w=1.0, fn=max)
        storefront(W, 0.15, W.L - 0.15, gi + 0.05, 7.40, doors=(W.sc(280.0),))
        W.db.box(W.L - 0.55, W.L - 0.15, G_W, 0.10, gi + 0.05, 7.40, FIN, "FL")
    elif o is None:
        pass
    elif o == 2:    # S face ground storey
        for c in [-1.3, 2.6, 6.6]:
            window(W, W.sc(c), gfs, GF_HEAD, red=0.85, side="L")
        a0, a1 = sorted((W.sc(10.0), W.sc(17.6)))
        lounge(W, a0, a1, [(g + 0.35, 7.40)], frame=False)
    elif o == 3:
        window(W, W.sc(266.0), gfs, GF_HEAD, red=0.85, side="L")
    elif o == 5:
        for c in [286.8, 290.4, 294.0, 297.6, 301.2, 306.0, 310.4]:
            window(W, W.sc(c), max(W.ground(W.sc(c) - 1, W.sc(c) + 1) + 0.9, 4.0), GF_HEAD, red=0.85, side="L")
    elif o == 6:    # N face: service doors by Clyde St, windows to the W
        for c in [17.0, 13.8, 10.6]:
            gd = W.ground(W.sc(c) - 1.5, W.sc(c) + 1.5, fn=max)
            service_door(W, W.sc(c), 2.8, gd, 3.6)
        for c in [6.6, 3.1, -0.4, -3.9, -7.4, -10.9, -14.4]:
            window(W, W.sc(c), gfs, GF_HEAD, red=0.4)
    elif o == 7:    # N bar W end: glazed entry under the strip
        a0, a1 = sorted((W.sc(309.4), W.sc(313.0)))
        storefront(W, a0, a1, g + 0.05, 7.40, doors=((a0 + a1) / 2,))
    elif o == 11:
        window(W, W.sc(303.5), gfs, GF_HEAD, red=0, surround=False)
    elif o == 12:   # N bar courtyard face: lounges on the ground floor
        for c in [-10.5, -7.0, -3.5, 0.0, 3.5]:
            window(W, W.sc(c), z_court + 0.6, GF_HEAD, width=2.2, red=0, surround=False)
    elif o == 13:
        for c in [292.8, 297.0]:
            window(W, W.sc(c), z_court + 0.6, GF_HEAD, width=2.0, red=0, surround=False)
    elif o == 15:
        for c in [281.0, 284.6, 288.2]:
            window(W, W.sc(c), z_court + 0.6, GF_HEAD, width=2.0, red=0, surround=False)
    elif 16 <= o <= 20:     # one-storey courtyard wing + lobby W face: glazed commons
        doors = ((W.L / 2,) if o == 18 else ())
        storefront(W, 0.15, W.L - 0.15, g + 0.05, 7.40, doors=doors)
    skin(W, 0.0, W.L, zb, Z_BASE, m)
    W.mb.rect_z(0.0, W.L, -SKIN, 0.0, Z_BASE, 1, ROOFM)             # top of the skin where the base is one storey
    emit(W)

# ================================================================== lobby fascia band + sign (S face, SW corner)
UL0, UL1, VS, VL = MS["U_LOB0"], MS["U_LOB1"], MS["V_S"], MS["V_LOB"]


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="SNEWTD"):
    """axis box in grid G (world coords)"""
    P = lambda u, v, z: Vector((*G(u, v), z))
    c = [P(u0, v0, z0), P(u1, v0, z0), P(u1, v1, z0), P(u0, v1, z0),
         P(u0, v0, z1), P(u1, v0, z1), P(u1, v1, z1), P(u0, v1, z1)]
    nS, nE = (P(0, -1, 0) - P(0, 0, 0)), (P(1, 0, 0) - P(0, 0, 0))
    F = {"S": ([0, 1, 5, 4], nS), "N": ([2, 3, 7, 6], -nS), "E": ([1, 2, 6, 5], nE), "W": ([3, 0, 4, 7], -nE),
         "T": ([4, 5, 6, 7], Vector((0, 0, 1))), "D": ([0, 3, 2, 1], Vector((0, 0, -1)))}
    for k in sides:
        idx, n = F[k]
        mb.face_xyz([c[i] for i in idx], n, m)


fb = MB()
gbox(fb, UL0 - 0.10, UL1, VS - 0.22, VL, 7.20, Z_BASE, PANEL, "SWTD")        # S fascia band over the lobby
gbox(fb, UL0 - 0.22, UL0, VL, 278.30, 7.20, Z_BASE + 0.05, PANEL, "WTD")       # W fascia (under the W cap overhang)
ob = bpy.data.objects.new("F_LobbyFascia", fb.mesh("F_LobbyFascia"))
coll("FACADE_S").objects.link(ob)

sb = MB()
gbox(sb, -19.0, -16.0, VS - 0.27, VS - 0.22, 7.85, 8.15, PANEL, "SNEWTD")   # ~3 m at the W end (review)
sign = bpy.data.objects.new("SIGN_1", sb.mesh("SIGN_1"))
sign["text"] = "Carnegie Mellon University"
sign["cm_collide"] = 0
coll("SIGNS").objects.link(sign)

# Clyde St entrance canopy (review defect 1): colliding slab top 8.40 over u 18.6-21.2, v 270.0-284.5 (lidar flat
# z 8.3-8.9 there), a 7.60-8.10 fascia on its E face, SIGN_2 "Carnegie Mellon University" on the fascia (Street View
# from the Fifth & Clyde corner, heading 340).
CU0, CU1, CV0, CV1 = MS["U_SE"], 21.20, 270.00, MS["V_SLOT"]
cb = MB()
gbox(cb, CU0, CU1, CV0, CV1, 8.10, Z_BASE, PANEL, "SEWTD")
gbox(cb, CU1 - 0.18, CU1, CV0, CV1, 7.60, 8.10, PANEL, "SEWD")
ob = bpy.data.objects.new("F_ClydeCanopy", cb.mesh("F_ClydeCanopy"))
coll("FACADE_E").objects.link(ob)
s2 = MB()
gbox(s2, CU1, CU1 + 0.05, 274.0, 280.0, 7.80, 8.20, PANEL, "SNEWTD")
sign2 = bpy.data.objects.new("SIGN_2", s2.mesh("SIGN_2"))
sign2["text"] = "Carnegie Mellon University"
sign2["cm_collide"] = 0
coll("SIGNS").objects.link(sign2)

# ================================================================== ROOFS: louvred screen slats, coping lip, AHU grille
rf = MB()
SC = MS["SCREENS"]
ST = MS["SCREEN_TOP"]
for nm, u0, u1, v0, v1 in SC:
    for k in range(1, 8):
        z = MS["Z_ROOF_N"] + 0.1 + k * (ST - MS["Z_ROOF_N"] - 0.2) / 8
        if nm in ("M_ScreenS", "M_ScreenN"):
            vv = v0 - 0.04 if nm == "M_ScreenS" else v1
            gbox(rf, u0, u1, vv, vv + 0.04, z - 0.03, z + 0.03, PANEL, "SNTD")
        else:
            uu = u0 - 0.04 if nm == "M_ScreenW" else u1
            gbox(rf, uu, uu + 0.04, v0, v1, z - 0.03, z + 0.03, PANEL, "EWTD")
au0, au1, av0, av1, azt = MS["AHU"]
for k in range(1, 9):
    u = au0 + (au1 - au0) * k / 9
    gbox(rf, u - 0.05, u + 0.05, av0 + 0.2, av1 - 0.2, azt, azt + 0.06, MULL, "EWTSN")
pu0, pu1, pv0, pv1, pz = MS["PH"]
for k in range(1, 12):                                  # penthouse louvre bands (E face, toward Clyde St)
    z = MS["Z_ROOF_E"] + 0.6 + k * 0.22
    gbox(rf, pu1, pu1 + 0.04, pv0 + 2.0, pv1 - 8.0, z - 0.03, z + 0.03, PANEL, "ETD")
ob = bpy.data.objects.new("F_Roof_detail", rf.mesh("F_Roof_detail"))
coll("ROOFS").objects.link(ob)
ob["cm_collide"] = 0


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all_objs(c):
    out = list(c.objects)
    for chl in c.children:
        out += _all_objs(chl)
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
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

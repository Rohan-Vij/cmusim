"""Zupancic Family STEM Center PASS 2: facades + roofs. Re-runnable; run headless:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/zupanic_stem.blend \
        --python blender/reference/zupanic_stem/src/facades.py

1. Re-runs massing.py in-process (without its save), so every run starts from the lidar massing.
2. Massing edits (plan tops unchanged, so the lidar fit is unchanged): M_Main's W, S and N walls and the two west
   bays are pushed in by the skin depth D, and a brick skin with real (recessed) openings is built on the lidar line.
   The E curtain wall, the tower strips and the low wing's storefront are flush glazing on the massing face.
3. Every other child collection of ZUPANIC_STEM (facades, roofs, detail) is rebuilt; box UVs; lidar check; save.

Imagery (reference only, nothing saved or traced; NOTES.md "Facades"):
  Street View S Neville St (Mar 2025): head-on at the W face (pano G19 -66.3, 171.8), from the SW corner (h 40) and
  from the S end looking N (h 341); Street View in the north lot (Nov 2020, pano G19 -45.8, 211.9, h 150).
  Google 3D obliques from W, N, E, SE and top-down.
  * Window groups: tall 2-lite openings in a light cast-stone surround with white frames, floors 2-4. From the sill up:
    clear | blue | clear | blue | clear (the blue bands are opaque blue panels over the slabs).
  * W face: 3 sections of 3 groups (S, middle, N) split by the two lower bays; each bay front has a narrow strip
    window over a small window, each bay return a dark glass slit. Lettering "Rudolph F. Zupancic '50" on the
    parapet over the south bay, "Science / Technology / Engineering / Math" over the S-most group.
  * N face: 3 groups; the east one has a door at a stair landing (lidar z ~4.4) reached by steps from the east.
  * S face: 2 groups; the SE tower carries a light-glass curtain strip; L1 windows, a glass door and a long white
    canopy over the lower-campus entrance.
  * E face: blue curtain wall in 4 bays between brick piers, blue spandrels at the slabs. The SE tower's east face
    carries a large cross (its arm is the lidar "ledge" at z 13.75). The NE tower has a tall glass slit on its south
    face. The one-storey wing has a glass storefront on the plaza and on the open lobby corner.
Frames as massing.py: G19 (u ENE, v NNW, TH 19 deg) and G5 (annex). Each wall is a local frame (s along the wall,
w outward = right of p0 -> p1 seen from above, z = world Z), walked with the building on the left.
"""
import json
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "zupanic_stem", "ZUPANIC_STEM"
SRC = ROOT + "/blender/reference/zupanic_stem/src/"

# ------------------------------------------------------------------ 1. pristine massing (no save)
_ms = open(SRC + "massing.py", encoding="utf-8").read().replace("bpy.ops.wm.save_mainfile()", "pass")
MS = {"__name__": "__zs_massing__", "__file__": SRC + "massing.py"}
exec(compile(_ms, SRC + "massing.py", "exec"), MS)
G19, G5 = MS["G19"], MS["G5"]
M_U0, M_U1, M_V0, M_V1 = MS["M_U0"], MS["M_U1"], MS["M_V0"], MS["M_V1"]
Z_PAR, Z_TOWER, Z_ANNEX, Z_LOW, Z_BAY = MS["Z_PAR"], MS["Z_TOWER"], MS["Z_ANNEX"], MS["Z_LOW"], MS["Z_BAY"]
TNE, ANX, LOW = MS["TNE"], MS["ANX"], MS["LOW"]
rect19, flat = MS["rect19"], MS["flat"]

D = 0.35            # skin depth: the core stands back this far behind the skin on the W, S and N faces
RG = 0.20           # glass plane behind the skin face in the punched openings
Z_SKIN = 15.0       # skin top = parapet bottom (massing ZBOT)
BAYS = ((166.1, 170.3), (181.6, 185.8))
BAY_U = -53.15


def rebuild(name, poly, plane, wall_mat, roof_mat):
    o = bpy.data.objects[name]
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(me)
    MS["prism"](name, poly, plane, MS["ground_min"](poly) - 1.0, wall_mat, roof_mat)


rebuild("M_Main", rect19(M_U0 + D, M_U1, M_V0 + D, M_V1 - D), MS["ROOF_MAIN"], "MAT_BrickRed", "MAT_RoofMembraneDark")
for k, (va, vb) in enumerate(BAYS):
    rebuild(f"M_BayW{k + 1}", rect19(BAY_U + D, M_U0 + 0.45, va + D, vb - D), flat(Z_BAY), "MAT_BrickRed", "MAT_CastStone")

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

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


# ------------------------------------------------------------------ materials (shared names / colours)
def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness, m.metallic = rough, metal
    m.use_backface_culling = True          # single-sided in glTF (review defect 3)
    return m


BRICK, STONE, MEMB, METAL = "MAT_BrickRed", "MAT_CastStone", "MAT_RoofMembraneDark", "MAT_MetalPanel"
GLASS_C = "MAT_GlassLight"            # clear lites of the window groups, tower strips (light blue-green in the sun)
BLUE = "MAT_SpandrelGlassBlue"        # opaque blue panels in the groups and the curtain wall
GLASS_B = "MAT_GlassBlue"             # blue-tinted vision glass of the east curtain wall and the storefronts
GLASS_D = "MAT_GlassDark"             # dark slits on the bay returns, glass doors
FRAME = "MAT_WhiteMetal"              # white / light window frames, canopies, doors
MULL = "MAT_MullionSilver"
LOUV, CONC, RAIL = "MAT_Louvre", "MAT_Concrete", "MAT_RailSteel"
assert all(n in bpy.data.materials for n in (BRICK, STONE, MEMB, METAL))   # from massing.py
mat(GLASS_C, (0.38, 0.50, 0.52), 0.08, 0.2)
mat(BLUE, (0.08, 0.12, 0.80), 0.25, 0.1)
mat(GLASS_B, (0.16, 0.26, 0.48), 0.08, 0.25)
mat(GLASS_D, (0.09, 0.11, 0.13), 0.08, 0.25)
mat(FRAME, (0.86, 0.86, 0.84), 0.45, 0.3)
mat(MULL, (0.75, 0.76, 0.77), 0.35, 0.6)
mat(LOUV, (0.30, 0.31, 0.31), 0.6, 0.3)
mat(CONC, (0.62, 0.61, 0.58), 0.9)
mat(RAIL, (0.40, 0.41, 0.42), 0.4, 0.7)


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


def g19(u, v):
    return G19.w(u, v)


class Wall:
    """A facade plane between world points a and b (xy); outward = right of a->b seen from above."""

    def __init__(s, name, a, b):
        s.name = name
        s.p0 = Vector((a[0], a[1], 0.0))
        s.p1 = Vector((b[0], b[1], 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def ground(s, u0=0.0, u1=None, w=1.5, fn=min):
        u1 = s.L if u1 is None else u1
        n = max(2, int(abs(u1 - u0) / 1.0) + 1)
        return fn(gz(*s.xy(u0 + (u1 - u0) * k / (n - 1), w)) for k in range(n))


def W19(name, a, b):
    return Wall(name, g19(*a), g19(*b))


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


DETAIL = "WINDOW_DETAIL"


def emit(wall, side, cname_skin=None):
    for mb, cname, suf in ((wall.mb, cname_skin or f"FACADE_{side}", "skin"), (wall.db, DETAIL, "detail")):
        if mb.f:
            name = f"F_{wall.name}_{suf}"
            ob = bpy.data.objects.new(name, mb.mesh(name))
            coll(cname).objects.link(ob)
            ob.matrix_world = wall.M
            if mb is wall.db:
                ob["cm_collide"] = 0


# ------------------------------------------------------------------ elements
def skin(mb, s0, s1, z0, z1, holes, w_in=-RG):
    """Brick skin face at w = 0 over s0..s1 x z0..z1 with rectangular holes (s0, s1, za, zb, reveal_mat);
    each hole gets reveals (jambs, head, sill) back to w_in."""
    H = [(max(h[0], s0), min(h[1], s1), max(h[2], z0), min(h[3], z1), h[4]) for h in holes]
    H = [h for h in H if h[1] - h[0] > 1e-3 and h[3] - h[2] > 1e-3]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = s0
        for a, b in cut + [(s1, s1)]:
            if a - u > 1e-4:
                mb.rect_w(u, a, za, zb, 0.0, 1, BRICK)
            u = max(u, b)
    for (a, b, za, zb, rm) in H:
        mb.rect_s(a, w_in, 0.0, za, zb, 1, rm)
        mb.rect_s(b, w_in, 0.0, za, zb, -1, rm)
        mb.rect_z(a, b, w_in, 0.0, zb, -1, rm)
        mb.rect_z(a, b, w_in, 0.0, za, 1, rm)


Z_G0, Z_G1 = 3.0, 14.5                       # window groups: sill / head (Street View, N lot and Neville St)
BANDS = [(3.0, 5.4, GLASS_C), (5.4, 8.0, BLUE), (8.0, 9.9, GLASS_C), (9.9, 12.4, BLUE), (12.4, 14.5, GLASS_C)]
BARS = (3.45, 8.95, 14.0)                    # extra transoms inside the clear bands
BANDS_DOOR = [(6.7, 8.0, BLUE), (8.0, 9.9, GLASS_C), (9.9, 12.4, BLUE), (12.4, 14.5, GLASS_C)]


def frame(db, s0, s1, z0, z1, w, cols=1, bars=(), fw=0.08, m=FRAME):
    """White frame in an opening: perimeter, `cols - 1` vertical mullions, horizontal bars at z in `bars`."""
    d0, d1 = w, w + 0.07
    db.box(s0, s1, d0, d1, z1 - fw, z1, m, "FD")
    db.box(s0, s1, d0, d1, z0, z0 + fw, m, "FT")
    db.box(s0, s0 + fw, d0, d1, z0 + fw, z1 - fw, m, "FR")
    db.box(s1 - fw, s1, d0, d1, z0 + fw, z1 - fw, m, "FL")
    for k in range(1, cols):
        x = s0 + (s1 - s0) * k / cols
        db.box(x - 0.045, x + 0.045, d0, d1, z0 + fw, z1 - fw, m, "FLR")
    for z in bars:
        if z0 + fw < z < z1 - fw:
            db.box(s0 + fw, s1 - fw, d0, d1, z - 0.035, z + 0.035, m, "FTD")


def surround(db, s0, s1, z0, z1, wd=0.12):
    """Flush light cast-stone surround round a punched opening (jambs + head)."""
    db.box(s0 - wd, s0, 0.0, 0.025, z0, z1 + wd, STONE, "FTLR")
    db.box(s1, s1 + wd, 0.0, 0.025, z0, z1 + wd, STONE, "FTLR")
    db.box(s0, s1, 0.0, 0.025, z1, z1 + wd, STONE, "FTD")


def sill(mb, s0, s1, z, w_in=-RG):
    mb.box(s0 - 0.08, s1 + 0.08, w_in, 0.07, z - 0.14, z + 0.02, STONE, "FTLR")


def group(wall, holes, sc, gw, door=False):
    """Tall 2-lite window group, floors 2-4 (optionally with a door at the N stair landing in place of the bottom
    lites)."""
    s0, s1 = sc - gw / 2, sc + gw / 2
    zb = 4.4 if door else Z_G0
    holes.append((s0, s1, zb, Z_G1, STONE))
    bands = BANDS_DOOR if door else BANDS
    for za, zc, m in bands:
        wall.mb.rect_w(s0, s1, za, zc, -RG, 1, m)
    z0 = bands[0][0]
    frame(wall.db, s0, s1, z0, Z_G1, -RG, 2, [b[1] for b in bands[:-1]] + [b for b in BARS if b > z0])
    surround(wall.db, s0, s1, zb, Z_G1)
    if door:                                   # glass door + side lites at the landing (z 4.4 .. 6.7)
        wall.mb.rect_w(s0, s1, 4.4, 6.7, -RG, 1, GLASS_D)
        frame(wall.db, s0, s1, 4.4, 6.7, -RG, 1, (6.6,))
        frame(wall.db, sc - 0.55, sc + 0.55, 4.4, 6.6, -RG + 0.01, 1)
        wall.db.box(sc - 0.4, sc + 0.4, -RG + 0.07, -RG + 0.12, 5.4, 5.45, MULL, "FTD")          # push bar
        wall.mb.box(s0, s1, -RG, 0.0, 4.25, 4.4, CONC, "T")                                        # threshold
    else:
        sill(wall.mb, s0, s1, Z_G0)


def punched(wall, holes, s0, s1, z0, z1, glass=GLASS_C, cols=2, bars=(), rev=STONE, sill_=True):
    holes.append((s0, s1, z0, z1, rev))
    wall.mb.rect_w(s0, s1, z0, z1, -RG, 1, glass)
    frame(wall.db, s0, s1, z0, z1, -RG, cols, bars)
    if sill_:
        sill(wall.mb, s0, s1, z0)


def door_in(wall, holes, s0, s1, z0, z1, m=FRAME, leaves=2):
    """Recessed solid (or glass, m = GLASS_D) door in the skin."""
    holes.append((s0, s1, z0, z1, BRICK))
    wall.mb.rect_w(s0, s1, z0, z1, -RG, 1, m)
    frame(wall.db, s0, s1, z0, z1, -RG, leaves, (), 0.06, MULL if m == FRAME else FRAME)


def belt(wall, s0, s1, z0=1.2, z1=1.5, w1=0.05):
    wall.mb.box(s0, s1, 0.0, w1, z0, z1, STONE, "FTDLR")


def lip(wall, z, s0=-0.03, s1=None, w0=-0.02, h=0.22):
    """Light coping lip on a parapet / roof edge (outer edge of the cap)."""
    s1 = wall.L + 0.03 if s1 is None else s1
    wall.db.box(s0, s1, w0, 0.05, z - h, z + 0.03, STONE, "FBTDLR")


def flush_glazing(wall, s0, s1, z0, z1, ncol, zbars, glass, spandrels=(), wg=0.04, mdepth=0.12, m=MULL, skip=()):
    """Glazing on the massing face (curtain wall / storefront): panes at w = wg, mullions and transoms."""
    zs = sorted({z0, z1} | {z for z in zbars if z0 < z < z1}
                | {a for a, b in spandrels if z0 < a < z1} | {b for a, b in spandrels if z0 < b < z1})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        g = BLUE if any(a <= zm <= b for a, b in spandrels) else glass
        wall.mb.rect_w(s0, s1, za, zb, wg, 1, g)
    for k in range(ncol + 1):
        if k in skip:
            continue
        x = s0 + (s1 - s0) * k / ncol
        wall.db.box(max(s0, x - 0.04), min(s1, x + 0.04), wg, wg + mdepth, z0, z1, m, "FLRT")
    for z in zs:
        wall.db.box(s0, s1, wg, wg + mdepth * 0.8, max(z0, z - 0.035), min(z1, z + 0.035), m, "FTD")


def strip_frame(wall, s0, s1, z0, z1, fw=0.15, depth=0.12, m=STONE):
    """Projecting surround round a flush glazed strip (so the glass reads as set in)."""
    wall.mb.box(s0 - fw, s0, 0.0, depth, z0, z1 + fw, m, "FTLR")
    wall.mb.box(s1, s1 + fw, 0.0, depth, z0, z1 + fw, m, "FTLR")
    wall.mb.box(s0, s1, 0.0, depth, z1, z1 + fw, m, "FTD")
    wall.mb.box(s0 - fw, s1 + fw, 0.0, depth + 0.03, z0 - fw, z0, m, "FTDLR")


def canopy(wall, s0, s1, depth, z0, z1, m=FRAME):
    wall.mb.box(s0, s1, 0.0, depth, z0, z1, m, "FTDLR")


# ================================================================== WEST (S Neville St): skin over the pushed-in core
w = W19("Main_W", (M_U0, M_V1), (M_U0, M_V0))                 # s = 198.4 - v (north -> south)
sv = lambda v: M_V1 - v
zb = w.ground(w=1.0) - 0.6
holes = []
SECTIONS = ((153.5, 166.1), (170.3, 181.6), (185.8, 198.4))   # 3 groups each (3D west oblique, Street View)
GW_W = 2.7
for va, vb in SECTIONS:
    p = (vb - va) / 3
    for k in range(3):
        group(w, holes, sv(va + p * (k + 0.5)), GW_W)
# lower level (L1, S section only, below the belt course): service door at the SW, windows under groups 2 and 3
for va, vb in ((154.6, 156.4),):                                # white service door at the SW corner (Street View)
    zd = w.ground(sv(vb), sv(va), w=1.5)
    door_in(w, holes, sv(vb), sv(va), zd, zd + 2.3)
# two pairs of tall narrow L1 lites (Street View 212 S Neville St, Mar 2025; no door / canopy here: review defect 2);
# the sill stays >= 0.35 m above the DEM at the wall line
for vc in (159.8, 164.0):
    zs_ = max(-1.45, w.ground(sv(vc + 1.0), sv(vc - 1.0), w=0.3, fn=max) + 0.35)
    print("W L1 window v %.1f sill %.2f" % (vc, zs_))
    punched(w, holes, sv(vc + 1.0), sv(vc - 1.0), zs_, 0.75, GLASS_C, 2, (0.2,))
    surround(w.db, sv(vc + 1.0), sv(vc - 1.0), zs_, 0.75, 0.10)
segs = [(0.0, sv(BAYS[1][1])), (sv(BAYS[1][0]), sv(BAYS[0][1])), (sv(BAYS[0][0]), w.L)]
for a, b in segs:
    skin(w.mb, a, b, zb, Z_SKIN, holes)
    belt(w, a, b)
lip(w, Z_PAR)
# lettering on the parapet (Street View, Neville St)
for nm, (va, vb), (za, zc), txt in (("SIGN_1", (161.8, 167.0), (15.82, 16.40), "Rudolph F. Zupancic '50"),
                                    ("SIGN_2", (154.2, 157.4), (14.80, 16.50), "Science\nTechnology\nEngineering\nMath")):
    sg = W19(nm, (M_U0, M_V1), (M_U0, M_V0))
    sg.mb.box(sv(vb), sv(va), 0.0, 0.02, za, zc, BRICK, "FTDLR")
    ob = bpy.data.objects.new(nm, sg.mb.mesh(nm))
    ob["text"] = txt
    ob["cm_collide"] = 0
    coll("FACADE_W").objects.link(ob)
    ob.matrix_world = sg.M
emit(w, "W")

# the two lower bays: front (narrow strip over a small window) and returns (dark slits), coping cap
for k, (va, vb) in enumerate(BAYS):
    f = W19(f"BayW{k + 1}_front", (BAY_U, vb), (BAY_U, va))
    zbb = f.ground(w=1.0) - 0.6
    h = []
    c = f.L / 2
    punched(f, h, c - 0.4, c + 0.4, 8.4, Z_G1, GLASS_C, 1, (11.45, 14.0))
    surround(f.db, c - 0.4, c + 0.4, 8.4, Z_G1)
    punched(f, h, c - 0.4, c + 0.4, 3.8, 5.4, GLASS_C, 1, ())
    surround(f.db, c - 0.4, c + 0.4, 3.8, 5.4)
    if k == 0:                                                  # louvre in the L1 brick under the south bay
        h.append((c - 0.45, c + 0.45, -1.0, 0.3, BRICK))
        f.mb.rect_w(c - 0.45, c + 0.45, -1.0, 0.3, -0.10, 1, LOUV)
    skin(f.mb, 0, f.L, zbb, Z_BAY, h)
    belt(f, -0.05, f.L + 0.05)
    emit(f, "W")
    for nm, a, b in (("N", (M_U0, vb), (BAY_U, vb)), ("S", (BAY_U, va), (M_U0, va))):
        r = W19(f"BayW{k + 1}_ret{nm}", a, b)
        h = [(0.18, 0.52, Z_G0, Z_G1, STONE)]
        r.mb.rect_w(0.18, 0.52, Z_G0, Z_G1, -RG, 1, GLASS_D)
        skin(r.mb, 0, r.L, zbb, Z_BAY, h)
        belt(r, 0.0, r.L)
        emit(r, "W")
    cap = W19(f"BayW{k + 1}_cap", (0.0, 0.0), (1.0, 0.0))     # grid G19: s = u, w = -v
    cap.mb.box(BAY_U - 0.06, M_U0 + 0.30, -(vb + 0.06), -(va - 0.06), Z_BAY - 0.10, Z_BAY + 0.07, STONE)
    emit(cap, "W")

# ================================================================== SOUTH (lower campus)
w = W19("Main_S", (M_U0, M_V0), (-40.0, M_V0))                # s = u - M_U0 (west -> east)
su = lambda u: u - M_U0
zb = w.ground(w=1.0) - 0.6
holes = []
# west -> east (Google 3D from the S, Street View 306 S Neville St; review defect 1): group, group, a tall light-glass
# strip under the main parapet over the glass entrance, then the SE tower's plain brick front
for uc in (-49.5, -45.7):
    group(w, holes, su(uc), 2.4)
for uc in (-49.5, -45.7):                                       # L1 windows under the groups; sill >= DEM + 0.35
    zs_ = max(-1.45, w.ground(su(uc - 0.95), su(uc + 0.95), w=0.3, fn=max) + 0.35)
    print("S L1 window u %.1f sill %.2f" % (uc, zs_))
    punched(w, holes, su(uc - 0.95), su(uc + 0.95), zs_, 0.75, GLASS_C, 2, (0.2,))
    surround(w.db, su(uc - 0.95), su(uc + 0.95), zs_, 0.75, 0.10)
punched(w, holes, su(-43.3), su(-40.45), Z_G0, Z_G1, GLASS_C, 3, [Z_G0 + 1.5 * k for k in range(1, 8)])
surround(w.db, su(-43.3), su(-40.45), Z_G0, Z_G1)
zd = w.ground(su(-43.3), su(-41.3), w=1.5)
door_in(w, holes, su(-43.2), su(-41.4), zd, zd + 2.4, GLASS_D)  # glass entrance under the canopy
skin(w.mb, 0, w.L, zb, Z_SKIN, holes)
w.mb.rect_s(w.L, -D, 0.0, zb, Z_SKIN, 1, BRICK)                 # closes the skin gap against the SE tower
belt(w, -0.05, w.L)
canopy(w, su(-45.8), w.L, 1.3, 0.95, 1.45)                      # long white canopy over the lower-campus entrance:
#   ~2.4 m deep in Street View (Mar 2025), but the 2024 DSM reads grade there, so it is held to 1.3 m (0 model-only)
lip(w, Z_PAR, s1=su(-40.0))
emit(w, "S")

# SE tower, south face: plain brick front (the glass strip is on Main_S), narrow dark slit, glass doors under the
# canopy, canopy continues to the corner
t = W19("TowerSE_S", (-40.0, 153.55), (-35.7, 153.55))
zg = t.ground(w=1.5)
t.mb.rect_w(-36.9 + 40.0, -36.5 + 40.0, 3.0, 15.0, 0.02, 1, GLASS_D)   # narrow dark slit (u -36.9..-36.5)
belt(t, 0.0, t.L)
flush_glazing(t, 1.25, 3.05, zg, zg + 2.4, 2, (zg + 2.1,), GLASS_D, (), 0.03, 0.08, FRAME)
canopy(t, 0.0, t.L + 1.0, 1.35, 0.95, 1.45)
emit(t, "S")

# SE tower, east face: the cross (arm = the lidar "ledge" at z 13.75, u -34.5..-34.0, v 155..159.5)
t = W19("TowerSE_E", (-34.5, 153.55 + 1.2), (-34.5, 161.0 - 1.2))
c = 157.25 - (153.55 + 1.2)
t.mb.box(c - 0.25, c + 0.25, 0.0, 0.42, 1.6, 16.8, STONE)
t.mb.box(c - 2.25, c + 2.25, 0.0, 0.50, 13.45, 14.05, STONE)
emit(t, "E")

# ================================================================== NORTH (upper campus lot)
w = W19("Main_N", (M_U1, M_V1), (M_U0, M_V1))                 # s = M_U1 - u (east -> west)
sn = lambda u: M_U1 - u
zb = w.ground(w=1.0) - 0.6
holes = []
group(w, holes, sn(-40.4), 2.4, door=True)                       # east group: door at the stair landing
for uc in (-44.6, -48.8):
    group(w, holes, sn(uc), 2.4)
skin(w.mb, 0, w.L, zb, Z_SKIN, holes)
w.mb.rect_s(0.0, -D, 0.0, zb, Z_SKIN, -1, BRICK)                # closes the skin gap at the NE corner
lip(w, Z_PAR)
emit(w, "N")

# stair + landing to the N door (lidar z ~4.4 at G19 u -43.5..-38, v 198.5..199.8; steps rise from the east)
st = W19("N_stair", (0.0, 0.0), (1.0, 0.0))                     # grid G19: s = u, w = -v


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="FBTDLR"):
    """Axis-aligned box in grid G19 (w = -v in the +u wall frame). F = south, B = north, L = west, R = east."""
    mb.box(u0, u1, -v1, -v0, z0, z1, m, sides)


Z_LAND = 4.4
VS0, VS1 = M_V1, M_V1 + 1.6
zlo = min(gz(*g19(u, VS1 + 0.5)) for u in (-36.0, -37.0)) - 0.3
gbox(st.mb, -41.7, -39.1, VS0, VS1, zlo, Z_LAND, CONC, "BTLR")
nst = 11
rise, run = (Z_LAND - (zlo + 0.3)) / nst, 0.30
for k in range(nst - 1):
    u0 = -39.1 + k * run
    gbox(st.mb, u0, u0 + run, VS0, VS1, zlo, Z_LAND - rise * (k + 1), CONC,
         "FBTR" if u0 + run > M_U1 else "BTR")    # south side closed past the main block's NE corner (review defect 4)
uE = -39.1 + (nst - 1) * run
for vr in (VS1 - 0.05,):
    for u in (-41.6, -40.3, -39.1, -37.6, uE - 0.05):          # posts
        zt = Z_LAND if u <= -39.1 else Z_LAND - rise * (u + 39.1) / run
        gbox(st.db, u - 0.03, u + 0.03, vr - 0.03, vr + 0.03, zt, zt + 1.0, RAIL, "FBLR")
    gbox(st.db, -41.65, -39.1, vr - 0.03, vr + 0.03, Z_LAND + 0.97, Z_LAND + 1.03, RAIL)
    rl = W19("N_stair_rail", (-39.1, vr), (uE, vr))          # sloped rail along the flight
    zr0, zr1 = Z_LAND + 1.0, Z_LAND - rise * (nst - 1) + 1.0
    rl.db.face([(0, -0.03, zr0 - 0.03), (rl.L, -0.03, zr1 - 0.03), (rl.L, -0.03, zr1 + 0.03), (0, -0.03, zr0 + 0.03)], (0, 1, 0), RAIL)
    rl.db.face([(0, 0.03, zr0 - 0.03), (rl.L, 0.03, zr1 - 0.03), (rl.L, 0.03, zr1 + 0.03), (0, 0.03, zr0 + 0.03)], (0, -1, 0), RAIL)
    rl.db.face([(0, -0.03, zr0 + 0.03), (rl.L, -0.03, zr1 + 0.03), (rl.L, 0.03, zr1 + 0.03), (0, 0.03, zr0 + 0.03)], (0, 0, 1), RAIL)
    emit(rl, "N")
emit(st, "N")

# ================================================================== EAST: curtain wall between the towers (flush)
w = W19("Main_E_CW", (M_U1, 161.0), (M_U1, 182.0))             # s = v - 161 (south -> north), outward +u
PIERS = ((0.0, 0.45), (5.1, 5.7), (10.35, 10.95), (15.6, 16.2), (20.55, 21.0))
SPANDRELS = ((5.8, 7.0), (10.2, 11.4))
for k in range(4):
    a, b = PIERS[k][1], PIERS[k + 1][0]
    zg = w.ground(a, b, w=1.5)                 # below the low wing roof the glass is inside the wing (hidden)
    flush_glazing(w, a, b, zg, Z_G1, 3, (zg + 2.6, 9.9, 13.6), GLASS_B, SPANDRELS)
    w.db.box(a, b, 0.0, 0.18, Z_G1, Z_G1 + 0.12, MULL, "FTDLR")                  # head cap
for a, b in PIERS:
    zg = w.ground(a, b, w=1.5) - 0.3
    w.mb.box(a, b, 0.0, 0.22, zg, Z_G1 + 0.12, BRICK, "FTLR")
zg = w.ground(6.2, 8.2, w=1.5)                                   # plaza doors (bay 2)
w.db.box(6.4, 8.4, 0.16, 0.20, zg, zg + 2.4, FRAME, "FTDLR")
w.mb.rect_w(6.5, 8.3, zg, zg + 2.3, 0.205, 1, GLASS_D)
w.db.box(7.37, 7.43, 0.20, 0.24, zg, zg + 2.3, FRAME, "FLR")
lip(w, Z_PAR)
emit(w, "E")
w = W19("Main_E_N", (M_U1, G19.uv(*ANX[3])[1]), (M_U1, M_V1))
lip(w, Z_PAR)
emit(w, "E")

# NE tower: tall glass slit on the south face (over the open lobby corner), louvre high on the west face, copings
t = Wall("TowerNE_S", g19(M_U1, 182.0), MS["ARC_NE"][0])
zg = t.ground(w=1.5)
flush_glazing(t, 0.5, 1.3, max(zg, 2.3), 18.6, 1, [2.3 + 1.6 * k for k in range(1, 11)], GLASS_C, (), 0.03, 0.09)
strip_frame(t, 0.5, 1.3, max(zg, 2.3), 18.6)
emit(t, "E")
t = Wall("TowerNE_W", TNE[-1], TNE[0])
t.mb.box(t.L / 2 - 1.2, t.L / 2 + 1.2, 0.0, 0.08, 17.3, 18.7, LOUV, "FTDLR")
emit(t, "E")
for i in range(len(TNE)):                                        # tower copings (incl. the rounded SE corner)
    e = Wall(f"TowerNE_lip{i}", TNE[i], TNE[(i + 1) % len(TNE)])
    lip(e, Z_TOWER, h=0.30)
    emit(e, "E")
for i in (1, 2):                                                 # annex east / north copings
    e = Wall(f"Annex_lip{i}", ANX[i], ANX[(i + 1) % 4])
    lip(e, Z_ANNEX)
    emit(e, "N")

# one-storey wing: storefront onto the plaza and the open lobby corner, door + canopy on the north, copings
LW = [Wall(f"LowWing_{i}", LOW[i], LOW[(i + 1) % len(LOW)]) for i in range(len(LOW))]
s_face, e_face, n_face, diag = LW[0], LW[1], LW[2], LW[-2]
for wl, side, door in ((s_face, "E", (4.0, 6.0)), (diag, "E", None)):
    zg = wl.ground(w=1.5)
    n = max(2, round(wl.L / 1.25))
    flush_glazing(wl, 0.0, wl.L, zg, 5.6, n, (zg + 2.6,), GLASS_B, (), 0.04, 0.12, MULL,
                  (0,) if wl is s_face else ())   # k = 0 would lie on the E curtain wall (review defect 5)
    wl.mb.box(-0.02, wl.L + 0.02, 0.0, 0.10, 5.6, 5.95, STONE, "FTDLR")           # head band
    if door:
        a, b = door
        wl.db.box(a, b, 0.16, 0.20, zg, zg + 2.45, FRAME, "FTDLR")
        wl.mb.rect_w(a + 0.08, b - 0.08, zg, zg + 2.37, 0.205, 1, GLASS_D)
        wl.db.box((a + b) / 2 - 0.03, (a + b) / 2 + 0.03, 0.20, 0.24, zg, zg + 2.37, FRAME, "FLR")
    lip(wl, Z_LOW)
    emit(wl, side)
lip(e_face, Z_LOW)
emit(e_face, "E")
zg = n_face.ground(w=1.5)
c = n_face.L / 2
n_face.mb.rect_w(c - 0.9, c + 0.9, zg, zg + 2.3, 0.03, 1, GLASS_D)
frame(n_face.db, c - 0.9, c + 0.9, zg, zg + 2.3, 0.03, 2, ())
canopy(n_face, c - 1.6, c + 1.6, 1.5, zg + 2.9, zg + 3.1, METAL)
lip(n_face, Z_LOW)
emit(n_face, "N")

# ================================================================== ROOFS
rf = W19("Roof_items", (0.0, 0.0), (1.0, 0.0))                  # grid G19: s = u, w = -v
# penthouse louvres (3D obliques: grey box with louvre bands on the long faces)
for u0, u1, sides in ((-44.35, -44.30, "L"), (-40.90, -40.85, "R")):
    for va, vb in ((185.3, 188.4), (189.3, 192.4)):
        gbox(rf.mb, u0, u1, va, vb, 16.1, 17.7, LOUV, "FBTD" + sides)
# RTU fan tops (dark discs as square plates) and the low-wing units
# RTU fan arrays: dark decks (MAT_Louvre top, massing.py) with 2 x 3 fan plates (3D top-down; review defect 9)
for (ua, ub, va, vb, zt) in ((-47.35, -44.65, 159.0, 161.1, 16.40), (-47.55, -44.65, 162.85, 165.0, 16.35),
                             (-48.4, -44.3, 188.6, 190.9, 16.40)):
    r_ = min((ub - ua) / 3, (vb - va) / 2) / 2 - 0.08
    for k in range(3):
        for j in range(2):
            um = ua + (ub - ua) * (k + 0.5) / 3
            vm = va + (vb - va) * (j + 0.5) / 2
            gbox(rf.db, um - r_, um + r_, vm - r_, vm + r_, zt, zt + 0.12, RAIL, "TFBLR")
for (ua, ub, va, vb) in ((-76.0, -75.0, 172.5, 173.6), (-73.0, -71.0, 178.0, 179.0)):
    P = [G5.w(ua, va), G5.w(ub, va), G5.w(ub, vb), G5.w(ua, vb)]
    bm_ = bmesh.new()
    bt = [bm_.verts.new((x, y, Z_LOW - 0.05)) for x, y in P]
    tp = [bm_.verts.new((x, y, Z_LOW + 0.70)) for x, y in P]
    bm_.faces.new(tp)
    for i in range(4):
        j = (i + 1) % 4
        bm_.faces.new((bt[i], bt[j], tp[j], tp[i]))
    bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces)
    me = bpy.data.meshes.new(f"F_LowWing_unit_{ua:.0f}")
    bm_.to_mesh(me)
    bm_.free()
    me.materials.append(bpy.data.materials[METAL])
    ob = bpy.data.objects.new(me.name, me)
    coll("ROOFS").objects.link(ob)
emit(rf, "ROOFS", "ROOFS")

# five lab-exhaust stacks (NOTES.md): thin galvanised cylinders with a cap, not colliding
bm_ = bmesh.new()
for u, v, zt in ((-46.76, 165.65, 18.38), (-45.69, 169.26, 18.37), (-46.68, 174.61, 18.51),
                 (-46.89, 184.91, 18.63), (-47.11, 187.13, 18.48)):
    x, y = g19(u, v)
    z0 = 15.3
    bmesh.ops.create_cone(bm_, cap_ends=True, cap_tris=False, segments=8, radius1=0.22, radius2=0.22,
                          depth=zt - 0.15 - z0, matrix=Matrix.Translation((x, y, (z0 + zt - 0.15) / 2)))
    bmesh.ops.create_cone(bm_, cap_ends=True, cap_tris=False, segments=8, radius1=0.32, radius2=0.32,
                          depth=0.15, matrix=Matrix.Translation((x, y, zt - 0.075)))
me = bpy.data.meshes.new("F_Roof_stacks")
bm_.to_mesh(me)
bm_.free()
me.materials.append(bpy.data.materials[MULL])
ob = bpy.data.objects.new("F_Roof_stacks", me)
ob["cm_collide"] = 0
coll("ROOFS").objects.link(ob)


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
    t_ = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t_ += len(me.loop_triangles)
        e.to_mesh_clear()
    tris[c.name] = t_
    total += t_
print("TRIS", total, json.dumps(tris))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

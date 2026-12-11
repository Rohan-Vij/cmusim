# Bellefield Towers (100 N Bellefield Ave / Fifth Ave, OSM way/104205387, cmu:false): facades and roofs (PASS 2).
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/bellefield_towers.blend \
#       --python blender/reference/bellefield_towers/src/facades.py
# Keeps BELLEFIELD_TOWERS_MASSING (massing.py: lidar-verified, renders, shadow source and exact collider core; the
# lobby arcade, the colonnade terrace and the garage mouth are cut there) and rebuilds every other child collection.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024 N Bellefield Ave: pano VZWhgMY2nfPkEAVdOQpJJg (40.44714, -79.95218) heading 72: the whole W
#     face. 5 ribbon rows (blue tinted glass, ~1.5 m lights) between cream bands, wrapping the curve; the slab carried
#     on round white columns: short ones on the 2-storey parking podium (cream tile, mauve-rose tile base and stripe,
#     railing at the terrace edge), tall ones over the recessed curved lobby (storefront, white sign band "Bellefield
#     Towers / 100 North Bellefield Ave", 2nd-floor windows, cream band with a rose stripe, 3rd-floor ribbon).
#     Garage mouth with a "CLEARANCE" header, 3 columns, a glass-block panel and a door.
#   pano WfxowpKpgttd1VWmlLMaWg (40.44734, -79.95228) headings 105 / 150: NW corner pier, N face punched windows.
#   pano bzzuajGfai6RSms8Weqmkw (40.44669, -79.95198) headings 15 / 40: SW curve, columns, curved lobby glazing.
#   Street View Dec 2024 Fifth Ave: panos 4UBWFYfkPsBmeXL-9J2JKg (40.44659, -79.95170) and 8p74l8HgJtyHpuAK-6fzVQ
#     (40.44667, -79.95148): the short straight Fifth Ave face (top ribbon continuous, rows below in one group of
#     lights between solid piers, 2-storey storefront over a maroon base), the maroon-brown brick core east of the slab
#     with a stack of 6 glass-block panels and a round stone medallion at the top, and the 4401 Fifth Ave entrance:
#     glazed double doors in the brick vestibule up ~7 steps from the sidewalk.
# Frame (massing.py): x = u cos TH - v sin TH, y = u sin TH + v cos TH, TH = 18.8 deg; u along the N wall (ESE),
# v along the N Bellefield wall (NNW). Wall frame: s along a->b, w outward (right of a->b), z = world Z.
import json
import math

import bmesh
import bpy
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "bellefield_towers", "BELLEFIELD_TOWERS"
HERE = ROOT + f"/blender/reference/{SLUG}/"
TH = math.radians(18.8)
_c, _s = math.cos(TH), math.sin(TH)


def G(u, v):
    return (u * _c - v * _s, u * _s + v * _c)


# ------------------------------------------------------------------ numbers (massing.py + Street View)
UW, UE, VN = -444.85, -423.50, 420.65
VSE, KS = 363.05, -0.243
ARC_R, ARC_CU, ARC_CV = 14.75, -430.10, 379.85
LIFT = 0.03
ROOF, PAR_TOP = 41.02 + LIFT, 42.56 + LIFT
ZS, Z_POD, Z_GAR, INSET, POD_S = 20.60, 18.02 + LIFT, 13.70, 2.50, 397.5
CORE = dict(u0=-430.85, u1=-418.45, v0=378.75, v1=405.65, top=45.62 + LIFT)   # as massing.py (export pass)
ROWS = [(39.85 - 3.85 * (4 - k) - 1.95, 39.85 - 3.85 * (4 - k)) for k in range(5)]   # floors 4-8 ribbons
ROW_T = (18.60, 20.20)              # 3rd floor (colonnade / lobby top storey)
STORE_TOP = 14.60                   # lobby storefront head / sign band bottom
L_FLOOR = 10.90                     # lobby floor (W entrance at grade; Fifth Ave entrance up 7 steps)
OFF, GW = 0.12, 0.03                # spandrel band face / glass plane, outward of the massing wall
LIGHT = 1.50                        # ribbon mullion module

CREAM, MEMB, BRICK = "MAT_PrecastTan", "MAT_RoofMembraneDark", "MAT_BrickRed"
GLASS, ROSE, METAL, GBLOCK, CONC = "MAT_GlassBlue", "MAT_TileRose", "MAT_MullionSilver", "MAT_GlassBlock", "MAT_Concrete"

ref = json.load(open(HERE + "ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_uv(u, v):
    return gz(*G(u, v))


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


# ------------------------------------------------------------------ materials (8 in all, with the massing's 3)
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


assert all(n in bpy.data.materials for n in (CREAM, MEMB, BRICK))      # from massing.py
mat(GLASS, (0.20, 0.32, 0.46), 0.05, 0.4, cull=False)    # blue reflective ribbon / lobby glass
mat(ROSE, (0.50, 0.37, 0.37), 0.6)                       # mauve-rose tile base, stripes, granite plinth
mat(METAL, (0.62, 0.64, 0.66), 0.4, 0.6)                 # mullions, railings, door frames, rooftop units (shared)
mat(GBLOCK, (0.72, 0.76, 0.78), 0.3, 0.0, cull=False)    # glass-block panels (core stack, garage door side)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                       # steps, landings (shared)


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def poly(s, P, m, N=None, C=None):
        """P world Vectors. Orientation: along N if given, else away from point C."""
        nrm = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            nrm += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if nrm.length < 1e-10:
            return
        if N is not None and nrm.dot(N) < 0:
            P = P[::-1]
        elif C is not None:
            ctr = sum(P, Vector((0, 0, 0))) / len(P)
            if nrm.dot(ctr - C) < 0:
                P = P[::-1]
        i = len(s.v)
        s.v += list(P)
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def hexa(s, c8, m, sides="FBTDLR"):
        """c8: 8 corners (s0w0z0, s1w0z0, s1w1z0, s0w1z0, then the same at z1). Closed box faces, outward."""
        C = sum(c8, Vector((0, 0, 0))) / 8
        F = {"D": (0, 1, 2, 3), "T": (4, 5, 6, 7), "B": (0, 1, 5, 4), "R": (1, 2, 6, 5), "F": (2, 3, 7, 6),
             "L": (3, 0, 4, 7)}
        for k, idx in F.items():
            if k in sides:
                s.poly([c8[i] for i in idx], m, C=C)

    def cyl(s, x, y, r, z0, z1, m, n=16, caps=True):
        ring0 = [Vector((x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z0)) for i in range(n)]
        ring1 = [p + Vector((0, 0, z1 - z0)) for p in ring0]
        C = Vector((x, y, (z0 + z1) / 2))
        for i in range(n):
            j = (i + 1) % n
            s.poly([ring0[i], ring0[j], ring1[j], ring1[i]], m, C=C)
        if caps:
            s.poly(ring1, m, N=Vector((0, 0, 1)))
            s.poly(ring0, m, N=Vector((0, 0, -1)))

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
    name = f"{TOP}_{name}"
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


def put(mb, name, cname, collide=True, props=None):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


class Wall:
    """Wall frame on the plan segment a -> b (u, v); outward = right of a -> b."""

    def __init__(s, a, b):
        s.a, s.b = a, b
        du, dv = b[0] - a[0], b[1] - a[1]
        s.L = math.hypot(du, dv)
        s.du, s.dv = du / s.L, dv / s.L
        s.nu, s.nv = s.dv, -s.du

    def P(s, sv, w, z):
        u = s.a[0] + s.du * sv + s.nu * w
        v = s.a[1] + s.dv * sv + s.nv * w
        return Vector((*G(u, v), z))

    def N(s):
        return (s.P(0, 1, 0) - s.P(0, 0, 0)).normalized()

    def g(s, sv, w=1.0):
        return gz_uv(s.a[0] + s.du * sv + s.nu * w, s.a[1] + s.dv * sv + s.nv * w)

    def gmin(s, s0=0.0, s1=None, w=1.0):
        s1 = s.L if s1 is None else s1
        n = max(2, int((s1 - s0) / 0.8) + 2)
        return min(s.g(s0 + (s1 - s0) * k / (n - 1), w) for k in range(n))

    def quad(s, mb, s0, s1, z0, z1, w, m):
        if s1 - s0 > 1e-4 and z1 - z0 > 1e-4:
            mb.poly([s.P(s0, w, z0), s.P(s1, w, z0), s.P(s1, w, z1), s.P(s0, w, z1)], m, N=s.N())

    def box(s, mb, s0, s1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if s1 - s0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        c = [s.P(s0, w0, z0), s.P(s1, w0, z0), s.P(s1, w1, z0), s.P(s0, w1, z0),
             s.P(s0, w0, z1), s.P(s1, w0, z1), s.P(s1, w1, z1), s.P(s0, w1, z1)]
        mb.hexa(c, m, sides)

    def disc(s, mb, sc, zc, r, w0, w1, m, n=24):
        f0 = [s.P(sc + r * math.cos(2 * math.pi * i / n), w0, zc + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        f1 = [s.P(sc + r * math.cos(2 * math.pi * i / n), w1, zc + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
        C = s.P(sc, (w0 + w1) / 2, zc)
        mb.poly(f1, m, N=s.N())
        for i in range(n):
            j = (i + 1) % n
            mb.poly([f0[i], f0[j], f1[j], f1[i]], m, C=C)


def south_v(u):
    return VSE + KS * (u - UE)


A_END = math.degrees(math.atan2(-1.0, KS)) + 360.0
NSEG = 12


def arc_pts(r):
    return [(ARC_CU + r * math.cos(math.radians(a)), ARC_CV + r * math.sin(math.radians(a)))
            for a in [180.0 + (A_END - 180.0) * i / NSEG for i in range(NSEG + 1)]]


ARC = arc_pts(ARC_R)
ARC_IN = arc_pts(ARC_R - INSET)
ARC_SEGS = [Wall(ARC[i], ARC[i + 1]) for i in range(NSEG)]           # outward = away from the arc centre
ARC_IN_SEGS = [Wall(ARC_IN[i], ARC_IN[i + 1]) for i in range(NSEG)]

W_UP = Wall((UW, VN), (UW, ARC_CV))           # N Bellefield wall, s = 0 at the NW corner, runs south
S_FIFTH = Wall(ARC[-1], (UE, south_v(UE)))    # straight Fifth Ave wall, s = 0 at the curve
N_WALL = Wall((UE, VN), (UW, VN))             # north wall (faces the garage), s = 0 at the NE corner
E_WALL = Wall((UE, south_v(UE)), (UE, VN))    # east wall (alley), s = 0 at the SE corner, runs north


def e_s(v):
    return v - south_v(UE)


def w_s(v):
    return VN - v


# ================================================================== ribbon bands (W wall, curve, Fifth top row)
def mullions(wall, mb, s0, s1, z0, z1, step=LIGHT, w=GW + 0.05, ends=True, last=True):
    n = max(1, round((s1 - s0) / step))
    ks = range(0 if ends else 1, (n + 1 if last else n) if ends else n)
    for k in ks:
        sm = s0 + (s1 - s0) * k / n
        wall.box(mb, sm - 0.03, sm + 0.03, GW - 0.01, w, z0, z1, METAL, sides="FTDLR")


def ribbon_wall(wall, mb, det, s0, s1, rows, z_bot, z_top, mull=True, glass_s=None, tag=None):
    """Spandrel bands (proud by OFF) between ribbon rows, glass rows recessed. glass_s: per-row (s0, s1) override."""
    edges = [z_bot] + [z for r in rows for z in r] + [z_top]
    for i in range(0, len(edges), 2):
        za, zb = edges[i], edges[i + 1]
        wall.box(mb, s0, s1, 0.0, OFF, za, zb, CREAM, sides="FTDLR")
    for k, (za, zb) in enumerate(rows):
        a, b = (glass_s[k] if glass_s and glass_s[k] else (s0, s1))
        if a > s0:
            wall.box(mb, s0, a, 0.0, OFF, za, zb, CREAM, sides="FLR")
        if b < s1:
            wall.box(mb, b, s1, 0.0, OFF, za, zb, CREAM, sides="FLR")
        wall.quad(mb, a, b, za, zb, GW, GLASS)
        if mull:
            mullions(wall, det, a, b, za, zb)


ribbon = MB()
rdet = MB()
# N Bellefield (W) wall: solid 1.0 m pier at the NW corner, ribbons run on round the curve
ribbon_wall(W_UP, ribbon, rdet, 0.0, W_UP.L, ROWS, ZS, PAR_TOP,
            glass_s=[(1.0, W_UP.L)] * 5)
# curve: continuous ribbons, a mullion at every facet joint
for i, seg in enumerate(ARC_SEGS):
    ribbon_wall(seg, ribbon, rdet, 0.0, seg.L, ROWS, ZS, PAR_TOP, mull=False)
    for za, zb in ROWS:
        seg.box(rdet, -0.03, 0.03, GW - 0.01, GW + 0.05, za, zb, METAL, sides="FTDLR")
        if i == NSEG - 1:
            seg.box(rdet, seg.L - 0.03, seg.L + 0.03, GW - 0.01, GW + 0.05, za, zb, METAL, sides="FTDLR")
put(ribbon, "W_Ribbons", "FACADE_W")
put(rdet, "W_RibbonMullions", "MULLION_DETAIL", collide=False)

# ================================================================== Fifth Ave straight face (S)
fifth, fdet = MB(), MB()
SW = S_FIFTH
g_f = SW.gmin()
PIER_E = 1.6
grp = (1.0, SW.L - PIER_E)
rows_f = [ROW_T] + ROWS
ribbon_wall(SW, fifth, fdet, 0.0, SW.L, rows_f, 17.20, PAR_TOP,
            glass_s=[grp, grp, grp, grp, grp, (0.0, SW.L - PIER_E)])
# two-storey storefront over a maroon plinth; rose band on top; east pier solid to the ground
SW.box(fifth, 0.0, SW.L, 0.0, OFF + 0.04, g_f - 0.3, L_FLOOR, ROSE, sides="FTLR")          # granite plinth
SW.box(fifth, 0.0, SW.L, 0.0, OFF + 0.04, 16.55, 17.20, ROSE, sides="FTDLR")               # rose band
SW.box(fifth, SW.L - PIER_E, SW.L, 0.0, OFF, L_FLOOR, 16.55, CREAM, sides="FLR")          # east pier
SW.box(fifth, 0.0, 0.30, 0.0, OFF, L_FLOOR, 16.55, CREAM, sides="FLR")                    # west jamb
SW.quad(fifth, 0.30, SW.L - PIER_E, L_FLOOR, 16.55, GW, GLASS)
mullions(SW, fdet, 0.30, SW.L - PIER_E, L_FLOOR, 16.55, step=1.6)
SW.box(fdet, 0.30, SW.L - PIER_E, GW - 0.01, GW + 0.07, 14.55, 14.65, METAL, sides="FTDLR")  # transom
# the 2.5 m return where the recessed curved lobby meets the flush Fifth Ave face is the massing's own wall
put(fifth, "S_FifthFace", "FACADE_S")
put(fdet, "S_FifthMullions", "MULLION_DETAIL", collide=False)

# ================================================================== recessed lobby (curve + W wall south of the podium)
lobby, ldet = MB(), MB()
W_LOB = Wall((UW + INSET, POD_S), (UW + INSET, ARC_CV))           # recessed W wall, s = 0 at the podium end
LOBBY_WALLS = [W_LOB] + ARC_IN_SEGS
ENTRY_V = (388.5, 390.5)                                          # main doors (glazed pair), on N Bellefield Ave
for wl in LOBBY_WALLS:
    g0 = wl.gmin(w=1.5)
    zb = max(L_FLOOR, g0 + 0.25)
    wl.box(lobby, 0.0, wl.L, 0.0, 0.08, g0 - 0.3, zb, ROSE, sides="FTLR")                 # rose tile base
    wl.quad(lobby, 0.0, wl.L, zb, STORE_TOP, GW, GLASS)
    wl.box(lobby, 0.0, wl.L, 0.0, 0.10, STORE_TOP, 15.40, CREAM, sides="FTDLR")        # sign / fascia band
    wl.quad(lobby, 0.0, wl.L, 15.40, 17.20, GW, GLASS)                                  # 2nd floor
    wl.box(lobby, 0.0, wl.L, 0.0, 0.10, 17.20, ROW_T[0], CREAM, sides="FTDLR")         # spandrel
    wl.box(lobby, 0.0, wl.L, 0.10, 0.13, 17.60, 17.90, ROSE, sides="FTDLR")            # rose stripe
    wl.quad(lobby, 0.0, wl.L, ROW_T[0], ROW_T[1], GW, GLASS)                            # 3rd floor ribbon
    wl.box(lobby, 0.0, wl.L, 0.0, 0.10, ROW_T[1], ZS, CREAM, sides="FDLR")
    step = LIGHT if wl is W_LOB else wl.L
    for (za, zb_) in ((zb, STORE_TOP), (15.40, 17.20), ROW_T):
        mullions(wl, ldet, 0.0, wl.L, za, zb_, step=step)
# main entrance: glazed double doors with a dark frame, under the sign band
sd0, sd1 = POD_S - ENTRY_V[1], POD_S - ENTRY_V[0]
W_LOB.box(lobby, sd0 - 0.12, sd1 + 0.12, 0.0, 0.14, L_FLOOR, L_FLOOR + 2.55, METAL, sides="FLRT")
W_LOB.quad(lobby, sd0, sd1, L_FLOOR, L_FLOOR + 2.45, 0.15, GLASS)
W_LOB.box(ldet, (sd0 + sd1) / 2 - 0.04, (sd0 + sd1) / 2 + 0.04, 0.15, 0.20, L_FLOOR, L_FLOOR + 2.45, METAL)
for sx in (sd0 + 0.25, sd1 - 0.25):
    W_LOB.box(ldet, sx - 0.02, sx + 0.02, 0.15, 0.24, L_FLOOR + 0.95, L_FLOOR + 1.15, METAL)  # pulls
put(lobby, "W_Lobby", "FACADE_W")
put(ldet, "W_LobbyMullions", "MULLION_DETAIL", collide=False)

# sign band lettering (runtime draws the wording on the panel's outward face)
sg = MB()
W_LOB.box(sg, POD_S - 396.0, POD_S - 386.2, 0.10, 0.16, 14.68, 15.32, CREAM)
o = put(sg, "SIGN_1", "FACADE_W", props={"text": "Bellefield Towers\n^100 North Bellefield Ave"})

# ================================================================== columns (one line 0.55 m inside the slab face)
cols = MB()
COL_R, COL_W = 0.40, -0.55


def col_at(wall, sv, z0):
    p = wall.P(sv, COL_W, 0)
    cols.cyl(p.x, p.y, COL_R, z0, ZS, CREAM)


for v in (395.0, 388.0, 381.0):                       # tall: ground to the soffit (W wall)
    col_at(W_UP, w_s(v), W_UP.g(w_s(v), w=-0.5) - 0.1)
for d in (6.0, 13.0):                                 # tall: on the curve (arc length from the W tangent)
    ang = 180.0 + math.degrees(d / ARC_R)
    cu = ARC_CU + (ARC_R + COL_W) * math.cos(math.radians(ang))
    cv = ARC_CV + (ARC_R + COL_W) * math.sin(math.radians(ang))
    x, y = G(cu, cv)
    cols.cyl(x, y, COL_R, gz(x, y) - 0.1, ZS, CREAM)
for v in (420.0, 415.0, 410.0, 405.0, 400.0):         # short: on the podium terrace
    col_at(W_UP, w_s(v), Z_POD)
put(cols, "W_Columns", "FACADE_W")

# ================================================================== parking podium (W wall north of the lobby + N wing)
pod, pdet = MB(), MB()
PW = Wall((UW, 428.55), (UW, POD_S))                 # podium + north wing W face, s = 0 at the wing's NW corner
GP0, GP1, GPD = 398.8, 414.6, 1.5
GB0, GB1, GBD = 405.6, 414.6, 6.0


def ps(v):
    return 428.55 - v


segs = [(ps(428.55), ps(GP1)), (ps(GP0), ps(POD_S))]            # solid podium face either side of the garage porch
for a, b in segs:
    g0 = PW.gmin(a, b)
    PW.box(pod, a, b, 0.0, 0.06, g0 - 0.3, STORE_TOP, ROSE, sides="FTLR")                 # rose tile base
    PW.box(pod, a, b, 0.0, 0.03, STORE_TOP, Z_POD, CREAM, sides="FLR")                     # cream tile
    PW.box(pod, a, b, 0.03, 0.06, 16.40, 16.75, ROSE, sides="FTDLR")                       # rose stripe
# over the porch: header (rose above the "CLEARANCE" band) and cream tile above
a, b = ps(GP1), ps(GP0)
PW.box(pod, a, b, 0.0, 0.06, Z_GAR + 0.6, STORE_TOP, ROSE, sides="FTDLR")
PW.box(pod, a, b, -0.10, 0.06, Z_GAR - 0.15, Z_GAR + 0.6, CREAM, sides="FTDLR")          # clearance header beam (hangs 0.15 below the soffit)
PW.box(pod, a, b, 0.0, 0.03, STORE_TOP, Z_POD, CREAM, sides="FLR")
PW.box(pod, a, b, 0.03, 0.06, 16.40, 16.75, ROSE, sides="FTDLR")
# coping + terrace railing along the whole podium edge (and the N wing)
PW.box(pod, 0.0, PW.L, -0.35, 0.08, Z_POD, Z_POD + 0.40, CREAM)
NWW = Wall((-418.55, 428.55), (UW, 428.55))           # N wing north face (abuts the Webster Hall garage)
NWW.box(pod, 0.0, NWW.L, -0.35, 0.0, Z_POD, Z_POD + 0.40, CREAM, sides="TBLR")
for wl, a, b in ((PW, 0.0, PW.L), (NWW, 0.0, NWW.L)):
    wl.box(pdet, a, b, -0.25, -0.19, Z_POD + 1.05, Z_POD + 1.11, METAL)                  # top rail
    wl.box(pdet, a, b, -0.24, -0.20, Z_POD + 0.70, Z_POD + 0.73, METAL)                  # mid rail
    n = int((b - a) / 2.0)
    for k in range(n + 1):
        sx = a + (b - a) * k / max(n, 1)
        wl.box(pdet, sx - 0.03, sx + 0.03, -0.25, -0.19, Z_POD + 0.40, Z_POD + 1.05, METAL)
# garage porch: soffit, back wall (glass-block panel + steel door), dark vehicle bay
PORCH = Wall((UW + GPD, GP1), (UW + GPD, GP0))        # porch back wall line, s = 0 at the north end
gp = PORCH.gmin(w=0.5)
PORCH.box(pod, PORCH.L - 4.6, PORCH.L - 2.4, 0.0, 0.05, gp + 0.8, Z_GAR - 0.5, GBLOCK, sides="FTDLR")
PORCH.box(pod, PORCH.L - 1.9, PORCH.L - 0.9, 0.0, 0.06, gp, gp + 2.15, METAL, sides="FTLR")      # steel door
PORCH.box(pod, GP1 - GB0, PORCH.L, 0.0, 0.08, gp - 0.3, gp + 0.45, ROSE, sides="FTLR")            # rose base
BAY = Wall((UW + GBD, GB1), (UW + GBD, GB0))
BAY.quad(pod, 0.0, BAY.L, BAY.gmin(w=0.5) - 0.2, Z_GAR, 0.02, MEMB)                       # dark bay back
for v in (412.6, 405.2, 399.6):     # porch columns: narrow N opening (bins) | wide vehicle opening | glass block + door
    p = W_UP.P(w_s(v), -0.45, 0)
    pod.cyl(p.x, p.y, 0.32, gz(p.x, p.y) - 0.1, Z_GAR, CREAM)
put(pod, "W_Podium", "FACADE_W")
put(pdet, "W_PodiumRail", "RAIL_DETAIL", collide=False)
o = MB()
PW.box(o, ps(GP0) - 9.0, ps(GP0) - 5.0, 0.06, 0.10, Z_GAR + 0.12, Z_GAR + 0.48, CREAM)
put(o, "SIGN_2", "FACADE_W", props={"text": "(garage clearance header: \"CLEARANCE 6'...\", height figure not legible)"})

# colonnade terrace: the recessed storey behind the short columns (massing M_BodyMid face) gets the 3rd-floor ribbon
col_w, col_d = MB(), MB()
TERR = Wall((UW + INSET, VN), (UW + INSET, POD_S))
TERR.box(col_w, 0.0, TERR.L, 0.0, 0.10, Z_POD, ROW_T[0], CREAM, sides="FTLR")
TERR.quad(col_w, 0.0, TERR.L, ROW_T[0], ROW_T[1], GW, GLASS)
TERR.box(col_w, 0.0, TERR.L, 0.0, 0.10, ROW_T[1], ZS, CREAM, sides="FDLR")
mullions(TERR, col_d, 0.0, TERR.L, ROW_T[0], ROW_T[1], last=False)   # the lobby wall carries the mullion at POD_S
put(col_w, "W_Terrace", "FACADE_W")
put(col_d, "W_TerraceMullions", "MULLION_DETAIL", collide=False)

# ================================================================== N and E faces: punched windows
pun, pdt = MB(), MB()


def punched(wall, mb, det, s0, s1, z_from, n_win, wwin=1.6, rows=ROWS):
    sp = (s1 - s0) / n_win
    for za, zb in rows:
        if za < z_from + 0.3:
            continue
        for k in range(n_win):
            sc = s0 + sp * (k + 0.5)
            a, b = sc - wwin / 2, sc + wwin / 2
            wall.box(mb, a - 0.10, b + 0.10, 0.0, 0.10, za - 0.12, za, CREAM, sides="FTDLR")   # sill
            wall.box(mb, a - 0.10, a, 0.0, 0.06, za, zb, CREAM, sides="FLR")                  # jambs / head
            wall.box(mb, b, b + 0.10, 0.0, 0.06, za, zb, CREAM, sides="FLR")
            wall.box(mb, a - 0.10, b + 0.10, 0.0, 0.06, zb, zb + 0.10, CREAM, sides="FTDLR")
            wall.quad(mb, a, b, za, zb, 0.02, GLASS)
            wall.box(det, sc - 0.025, sc + 0.025, 0.02, 0.06, za, zb, METAL)


# north face above the N wing; 1.0 m corner piers like the W face
punched(N_WALL, pun, pdt, 1.0, N_WALL.L - 1.0, Z_POD, 6)
# east face above the low blocks, either side of the core's 5 m projection
punched(E_WALL, pun, pdt, e_s(365.6) + 0.6, e_s(378.75) - 0.4, 18.22, 3)
punched(E_WALL, pun, pdt, e_s(405.65) + 0.4, e_s(VN) - 1.0, 19.47, 4)
# a plain cream plinth on the SE corner strip facing the entrance steps
E_WALL.box(pun, 0.0, e_s(365.6), 0.0, 0.06, E_WALL.gmin(0, 2.5) - 0.3, L_FLOOR, ROSE, sides="FTLR")
put(pun, "NE_Punched", "FACADE_NE")
put(pdt, "NE_PunchedMullions", "MULLION_DETAIL", collide=False)

# ================================================================== brick core: glass-block stack + medallion (Fifth Ave)
core, cdt = MB(), MB()
CS = Wall((UE, CORE["v0"]), (-418.45, CORE["v0"]))      # core's projecting south face, s = 0 at the slab wall
sc = CS.L / 2
LOWSE_N_TOP = 18.22 + LIFT
for za, zb in [ROW_T] + ROWS:
    zg = max(za - 0.35, LOWSE_N_TOP + 0.05)
    CS.box(core, sc - 1.45, sc + 1.45, 0.0, 0.05, zg, zb + 0.55, GBLOCK, sides="FTDLR")
    if za - 0.50 > LOWSE_N_TOP + 0.05:
        CS.box(core, sc - 1.55, sc + 1.55, 0.0, 0.12, za - 0.50, za - 0.35, CREAM, sides="FTDLR")    # stone sill
CS.disc(core, sc, 43.30, 1.25, 0.0, 0.12, CREAM)                                                 # round medallion
CS.disc(core, sc, 43.30, 1.05, 0.12, 0.16, CREAM, n=24)
# stone copings on the core and the overrun
def ring_walls(pts):
    return [Wall(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]


u0, u1, v0, v1 = CORE["u0"], CORE["u1"], CORE["v0"], CORE["v1"]
core_ring = [(u1, v0), (u1, v1), (u0, v1)] + [(u0 + 4 + 4 * math.cos(math.radians(a)), v0 + 4 + 4 * math.sin(math.radians(a)))
                                              for a in (180.0, 202.5, 225.0, 247.5, 270.0)]
for ring_, zt in ((core_ring, CORE["top"]), ([(-425.60, 393.90), (-423.40, 393.90), (-423.40, 399.40), (-425.60, 399.40)], 50.03)):
    for wl in ring_walls(ring_):
        wl.box(core, -0.05, wl.L + 0.05, -0.30, 0.06, zt - 0.05, zt + 0.45, CREAM)   # rim returns 46.0-46.2
put(core, "E_Core", "FACADE_E")

# ================================================================== 4401 Fifth Ave entrance (SE brick vestibule)
ent, edt = MB(), MB()
VS = Wall((UE, 365.6), (-418.75, 365.6))                 # vestibule S face, s = 0 at the slab's E wall
DOOR_S = (1.75, 3.75)                                     # glazed pair, centred on the steps
STEP_S = (0.35, 4.05)                                     # east edge: the tan pier (export pass)
N_RISE = 7
g_walk = min(gz_uv(-421.0, 362.2), gz_uv(-420.0, 362.2))
R = (L_FLOOR - g_walk) / N_RISE
TREAD = 0.30
VS.box(ent, DOOR_S[0] - 0.25, DOOR_S[1] + 0.25, 0.0, 0.18, L_FLOOR, L_FLOOR + 3.20, BRICK, sides="FTLR")   # portal
VS.box(ent, DOOR_S[0] - 0.08, DOOR_S[1] + 0.08, 0.18, 0.22, L_FLOOR, L_FLOOR + 3.00, METAL, sides="FTLR")  # frame
VS.quad(ent, DOOR_S[0], DOOR_S[1], L_FLOOR, L_FLOOR + 2.90, 0.23, GLASS)
VS.box(edt, sum(DOOR_S) / 2 - 0.04, sum(DOOR_S) / 2 + 0.04, 0.23, 0.27, L_FLOOR, L_FLOOR + 2.90, METAL)
VS.box(edt, DOOR_S[0], DOOR_S[1], 0.23, 0.27, L_FLOOR + 2.25, L_FLOOR + 2.32, METAL)                   # transom bar
VS.quad(ent, 0.6, 4.15, 13.95, 14.95, 0.02, GLASS)                                                        # upper window
VS.box(ent, 0.5, 4.25, 0.0, 0.10, 13.83, 13.95, CREAM, sides="FTDLR")
# landing (1.2 m) then 7 risers down to the sidewalk; rose granite cheek walls either side
land_w = 1.20
VS.box(ent, STEP_S[0], STEP_S[1], 0.0, land_w, g_walk - 0.4, L_FLOOR, CONC)
for k in range(N_RISE - 1):
    w0 = land_w + TREAD * k
    VS.box(ent, STEP_S[0], STEP_S[1], w0, w0 + TREAD, g_walk - 0.4, L_FLOOR - R * (k + 1), CONC)
w_end = land_w + TREAD * (N_RISE - 1)
VS.box(ent, 0.0, STEP_S[0], 0.0, w_end, g_walk - 0.4, L_FLOOR + 0.55, ROSE)                  # west cheek wall
# tan pier block east of the flight (export pass, review defect 2): DSM 13.0-13.8 along u -419.4..-418.8 from the
# vestibule (v 365.6) out to v ~360.5 over a 9.8 sidewalk; Street View shows a one-storey beige block forward of the
# brick vestibule, right of the doors. Stops at u -418.75 (Webster Hall's PASS_W / annex).
PIER_W = 5.10
PIER_TOP = 13.60
g_pier = min(VS.g(s, w) for s in (STEP_S[1], VS.L) for w in (0.5, 2.5, PIER_W - 0.2))
VS.box(ent, STEP_S[1], VS.L, 0.0, PIER_W, g_pier - 0.3, g_pier + 0.60, ROSE, sides="FTLR")       # tile base course
VS.box(ent, STEP_S[1], VS.L, 0.0, PIER_W, g_pier + 0.60, PIER_TOP, CREAM, sides="FLR")
VS.box(ent, STEP_S[1] - 0.05, VS.L, -0.0, PIER_W + 0.05, PIER_TOP, PIER_TOP + 0.12, CREAM)        # cap
for sx in (STEP_S[0] + 0.12, sum(STEP_S) / 2, STEP_S[1] - 0.12):                                # handrails
    p_top, p_bot = L_FLOOR + 0.9, g_walk + 0.9
    VS.box(edt, sx - 0.025, sx + 0.025, 0.2, land_w + 0.05, p_top - 0.05, p_top, METAL)
    # sloped rail as a thin quad strip down the flight
    a0, a1 = land_w, w_end
    pts = [VS.P(sx - 0.025, a0, p_top), VS.P(sx + 0.025, a0, p_top), VS.P(sx + 0.025, a1, p_bot), VS.P(sx - 0.025, a1, p_bot)]
    edt.poly(pts, METAL, N=Vector((0, 0, 1)))
    edt.poly([p + Vector((0, 0, -0.05)) for p in pts], METAL, N=Vector((0, 0, -1)))
    for wp, zp in ((0.3, p_top), (a1 - 0.15, p_bot)):
        VS.box(edt, sx - 0.025, sx + 0.025, wp - 0.025, wp + 0.025, zp - 0.9, zp, METAL)
put(ent, "S_FifthEntrance", "FACADE_S")
put(edt, "S_FifthEntranceRail", "RAIL_DETAIL", collide=False)

# ================================================================== roofs: parapet coping, units, hatch
rf = MB()
slab = [(UE, south_v(UE)), (UE, VN), (UW, VN)] + ARC
for i in range(len(slab)):
    a, b = slab[i], slab[(i + 1) % len(slab)]
    wl = Wall(a, b)
    wl.box(rf, -0.02, wl.L + 0.02, -0.75, OFF + 0.02, PAR_TOP - 0.10, PAR_TOP + 0.02, METAL)      # metal coping cap
# (no extra rooftop units: the 2024 DSM is flat 18.0 on the N wing roof and 43.1 on the raised deck, apart from
# the massing's M_Unit; the units seen in Google 3D are below the lidar's 1 m resolution or gone)
# core roof: four small units at the isolated DSM high spots on the core roof (45.6 flat; 46.5-46.7 single cells),
# export pass, review defect 8. World centre (x, y), half size, top.
for cx_, cy_, h_, zt_ in ((-526.0, 232.0, 0.6, 46.40), (-530.3, 245.6, 0.7, 46.40), (-530.6, 242.0, 0.6, 46.55),
                          (-535.0, 242.0, 0.6, 46.40)):
    cu_, cv_ = cx_ * _c + cy_ * _s, -cx_ * _s + cy_ * _c
    u0_, u1_, v0_, v1_ = cu_ - h_, cu_ + h_, cv_ - h_, cv_ + h_
    q = [Vector((*G(u0_, v0_), 0)), Vector((*G(u1_, v0_), 0)), Vector((*G(u1_, v1_), 0)), Vector((*G(u0_, v1_), 0))]
    z0_, z1_ = CORE["top"] - 0.05, zt_
    rf.hexa([p + Vector((0, 0, z0_)) for p in q] + [p + Vector((0, 0, z1_)) for p in q], METAL, sides="FBTLR")
put(rf, "Roof_Details", "ROOFS")

# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m) on everything
for c in top.children_recursive:
    for ob in c.objects:
        me = ob.data
        if me is None or not hasattr(me, "uv_layers"):
            continue
        uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        for p in me.polygons:
            n = p.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uvl.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)

tris = sum(len(p.vertices) - 2 for c in top.children_recursive for o in c.objects for p in o.data.polygons)
print(f"FACADES {sum(len(c.objects) for c in top.children_recursive)} objects, {tris} tris (incl. massing)")
bpy.ops.wm.save_mainfile()

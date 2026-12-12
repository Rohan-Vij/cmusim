# Courtyard Pittsburgh University Center (100 Lytton Ave, OSM way/543156474, cmu:false): facades and roofs (PASS 2).
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/courtyard_marriott_oakland.blend \
#       --python blender/reference/courtyard_marriott_oakland/src/facades.py
# Keeps COURTYARD_MARRIOTT_OAKLAND_MASSING (massing.py: lidar-verified, shadow source and collider core; the
# drive-through under the NW end pavilion is cut there) and rebuilds every other child collection.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Sep 2022, Lytton Ave (pano at 40.44577,-79.95484, heading 47): the SW face. Tan/buff brick slab; the
#     guest-room windows stand in vertical columns: "pairs" (two windows side by side in a white precast frame, white
#     spandrels between floors) and "singles" (one punched window in the brick). The whole top floor is a white precast
#     band with the windows cut through it. A plain brick stair/elevator shaft rises through the band to the rooftop
#     penthouse (vent stacks on top). Podium: a long dark blue-grey metal canopy on thin posts over a glazed
#     restaurant front and a railed patio, plain buff parapet above, lawn and flower beds to the sidewalk.
#   Street View Sep 2022 / Nov 2020, Lytton Ave at the drive (40.44597,-79.95509 heading 60; 40.44605,-79.95490
#     headings 5 and 47): the NW end pavilion stands on round white columns and a white beam over a two-lane
#     drive-through ("11' Clearance" / "13' Clearance" signs, centre column on a yellow island). The hotel lobby glass
#     and a sidewalk with a bench are on its SE side, the medical building's dark glass on its NW side. A large circular
#     window (cross mullion) sits on the plain brick NW half of the pavilion above the beam on both long faces; a pair
#     column runs up the SE half. A sloped glass skylight leans on the podium's NW end beside three flagpoles.
#     NW of the passage: the medical building entrance (dark glass under a curved glass canopy with the purple "UPMC
#     University Center Medical Building" fascia), a glazed link above, the grey retaining wall with a second UPMC sign
#     and an ivy planter on top.
#   Street View Nov 2020, Tennyson Ave lot (40.44634,-79.95443 headings 200 / 226; 40.44598,-79.95399 heading 250):
#     the drive exits under the pavilion on the NE side the same way (second circle window). The NE podium is a tall
#     brick storey with big segmental-arched windows under white arch heads; the slab's NE face repeats the pair /
#     single rhythm. The SE end looks onto a service alley beside Alumni Hall.
#   Street View Nov 2024, Bigelow Blvd (40.44655,-79.95509 heading 137) and Sep 2022 Lytton Ave (40.44614,-79.95532
#     heading 60): the medical wing, 4 storeys of buff brick with punched windows on white sills, a glass-block stair
#     window over a door and a big louvre on the Lytton end.
#   2024 lidar: the skylight (15.5 at the podium wall falling to 12.4), the canopy (v -35..-11.2), the slot SE of the
#     drive (ground) and the open drive-through (ground at 11.2-11.4 right up to the slab on both sides).
#   Signage: the 2020-22 imagery shows Wyndham-era letters ("WYNDHAM" on the NE podium, a blue "100" pylon); the hotel
#     became a Courtyard in 2024 and no newer imagery shows the new letters, so none are modelled. The UPMC signs are.
import json
import math

import bmesh
import bpy
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "courtyard_marriott_oakland", "COURTYARD_MARRIOTT_OAKLAND"
HERE = ROOT + f"/blender/reference/{SLUG}/"
TH = 43.43
OX, OY = -776.0, 132.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


# ------------------------------------------------------------------ numbers (massing.py + Street View)
T_SW_END, T_NE_END, T_SW, T_NE = -16.85, 2.75, -16.50, 2.35
T_SE, T_NW, G_V0, G_V1 = -58.25, 10.95, -49.60, 2.50
Z_TDECK, Z_TPAR, Z_PH = 38.45, 38.80, 44.10
PH = (-17.00, -6.05, -27.00, -19.70)
BAY_N = (2.35, 3.80, -12.00, -0.20)
BAY_S = (2.35, 3.95, -58.25, -49.10)
Z_BAY = 33.40
Z_POD = 17.30
NE_POD_U1, NE_POD_V0, NE_POD_STEP_U, NE_POD_V1A, NE_POD_V1B = 16.65, -57.75, 6.80, -7.10, -3.30
SW_POD = (-29.05, -19.30, -49.35, -9.80)
CAN = (-34.20, -29.05, -35.00, -11.20)
LINK1 = (-13.30, 1.80, T_NW, 18.25, 19.90)
WING = (-29.15, 29.35, 18.25, 45.90)
COURT = (-14.30, -0.30, 18.25, 25.40)
Z_WING = 27.50
W_WALL = (-33.20, 33.40, 13.40, 14.80, 15.30)
PASS_TOP = 15.10

# hotel storeys: lobby 11.3, then 2.9 m guest floors (floor 2 = 15.6 ... floor 9 = 35.9, deck 38.45)
FL = {k: 15.60 + 2.90 * (k - 2) for k in range(2, 10)}
SILL, HEAD = 0.60, 2.35
BAND0, BAND1 = 36.20, 38.85            # white precast band round the top floor (rim 38.80)
WP, WS = 1.80, 1.60                    # window width in a pair column / a single column
PAIR_W = 2 * WP + 0.20 + 2 * 0.30      # 4.40: two windows, 0.20 centre mullion, 0.30 stiles
LOBBY_FL = 11.30
# medical wing storeys (upper grade 14.06)
W_FL = [14.35, 17.65, 20.95, 24.25]

BRICK, WHITE, GLASS, DARK = "MAT_BuffBrick", "MAT_WhitePanel", "MAT_GlassDark", "MAT_MullionDark"
ROOFM, MEMB, METAL, CONC = "MAT_MetalRoof", "MAT_RoofMembraneDark", "MAT_MetalPanel", "MAT_Concrete"
SKY, SIGNM, SIGNB = "MAT_SkylightGlass", "MAT_SignPurpleUPMC", "MAT_SignBlue"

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


# ------------------------------------------------------------------ materials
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


assert all(n in bpy.data.materials for n in (BRICK, ROOFM, MEMB, METAL, CONC))      # from massing.py
mat(WHITE, (0.86, 0.85, 0.81), 0.8)                       # white precast: window frames, top band, beams, columns
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # shared: guest-room and storefront glass reads dark
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)                  # shared: window frames, door frames, posts, rails
mat(SKY, (0.32, 0.42, 0.44), 0.05, 0.3, cull=False)       # sloped lobby skylight, curved medical canopy, glazed link
mat(SIGNM, (0.36, 0.17, 0.40), 0.4)                       # purple UPMC sign panels (sign nodes only)
mat(SIGNB, (0.10, 0.28, 0.62), 0.4)                       # blue clearance signs on the drive-through beam


# ------------------------------------------------------------------ mesh builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def poly(s, P, m, N=None, C=None):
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
        C = sum(c8, Vector((0, 0, 0))) / 8
        F = {"D": (0, 1, 2, 3), "T": (4, 5, 6, 7), "B": (0, 1, 5, 4), "R": (1, 2, 6, 5), "F": (2, 3, 7, 6),
             "L": (3, 0, 4, 7)}
        for k, idx in F.items():
            if k in sides:
                s.poly([c8[i] for i in idx], m, C=C)

    def cyl(s, x, y, r, z0, z1, m, n=12, caps=True):
        ring0 = [Vector((x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z0)) for i in range(n)]
        ring1 = [p + Vector((0, 0, z1 - z0)) for p in ring0]
        C = Vector((x, y, (z0 + z1) / 2))
        for i in range(n):
            j = (i + 1) % n
            s.poly([ring0[i], ring0[j], ring1[j], ring1[i]], m, C=C)
        if caps:
            s.poly(ring1, m, N=Vector((0, 0, 1)))

    def boxuv(s, u0, u1, v0, v1, z0, z1, m, sides="FBTDLR"):
        """axis-aligned box in grid G"""
        q = [Vector((*G(u0, v0), 0)), Vector((*G(u1, v0), 0)), Vector((*G(u1, v1), 0)), Vector((*G(u0, v1), 0))]
        s.hexa([p + Vector((0, 0, z0)) for p in q] + [p + Vector((0, 0, z1)) for p in q], m, sides)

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
    """Wall frame on the grid-G segment a -> b; outward = right of a -> b. s along, w outward, z up."""

    def __init__(s, a, b):
        s.a, s.b = a, b
        du, dv = b[0] - a[0], b[1] - a[1]
        s.L = math.hypot(du, dv)
        s.du, s.dv = du / s.L, dv / s.L
        s.nu, s.nv = s.dv, -s.du

    def uv(s, sv, w=0.0):
        return (s.a[0] + s.du * sv + s.nu * w, s.a[1] + s.dv * sv + s.nv * w)

    def P(s, sv, w, z):
        return Vector((*G(*s.uv(sv, w)), z))

    def N(s):
        return (s.P(0, 1, 0) - s.P(0, 0, 0)).normalized()

    def g(s, sv, w=1.0):
        return gz_uv(*s.uv(sv, w))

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

    def s_of(s, u, v):
        """s coordinate of a grid point projected on the wall"""
        return (u - s.a[0]) * s.du + (v - s.a[1]) * s.dv


GW = 0.03          # glass plane, outward of the massing wall


def window(wall, mb, det, s0, s1, z0, z1, frame=True, sill=True):
    """dark glass with a dark frame (detail) and a white sill"""
    wall.quad(mb, s0, s1, z0, z1, GW, GLASS)
    if frame:
        f = 0.06
        wall.box(det, s0, s0 + f, 0.0, 0.08, z0, z1, DARK, sides="FLR")
        wall.box(det, s1 - f, s1, 0.0, 0.08, z0, z1, DARK, sides="FLR")
        wall.box(det, s0, s1, 0.0, 0.08, z1 - f, z1, DARK, sides="FD")
        wall.box(det, s0, s1, 0.0, 0.08, z0, z0 + f, DARK, sides="FT")
        wall.box(det, s0 + f, s1 - f, 0.0, 0.07, z0 + 0.62 * (z1 - z0), z0 + 0.62 * (z1 - z0) + 0.05, DARK,
                 sides="FTD")       # transom of the vent sash
    if sill:
        wall.box(mb, s0 - 0.08, s1 + 0.08, 0.0, 0.10, z0 - 0.10, z0, WHITE, sides="FTDLR")


# ================================================================== hotel slab
slab, sdet = MB(), MB()
# CCW ring of the slab (outward = right of each edge)
R = [(T_SW_END, T_SE), (T_NE_END, T_SE), (T_NE_END, G_V0), (T_NE, G_V0), (T_NE, G_V1), (T_NE_END, G_V1),
     (T_NE_END, T_NW), (T_SW_END, T_NW), (T_SW_END, G_V1), (T_SW, G_V1), (T_SW, G_V0), (T_SW_END, G_V0)]
SW_ALL = [Wall(R[i], R[(i + 1) % len(R)]) for i in range(len(R))]
SE_F, NE_PSE, _r1, NE_MID, _r2, NE_PNW, NW_F, SW_PNW, _r3, SW_MID, _r4, SW_PSE = SW_ALL
BAND_OPEN = {id(w): [] for w in SW_ALL}


def pair_col(wall, c, k0, k1, band=True, bay=None):
    """pair column centred at s = c on `wall`: rows k0..k1 (k1 <= 8) under the band, plus the floor-9 windows in
    the band when band=True. White stiles 0.18 proud, white spandrels 0.10 proud, dark centre mullion."""
    h = PAIR_W / 2
    zb = FL[k0] + SILL - 0.45
    zt = FL[k1] + HEAD + 0.10 if not band else BAND0
    wall.box(slab, c - h, c - h + 0.30, 0.0, 0.18, zb, zt, WHITE, sides="FTDLR")
    wall.box(slab, c + h - 0.30, c + h, 0.0, 0.18, zb, zt, WHITE, sides="FTDLR")
    wall.box(slab, c - 0.10, c + 0.10, 0.0, 0.12, zb, zt, WHITE, sides="FLR")
    edges = [zb] + [z for k in range(k0, k1 + 1) for z in (FL[k] + SILL, FL[k] + HEAD)] + [zt]
    for i in range(0, len(edges), 2):
        wall.box(slab, c - h + 0.30, c + h - 0.30, 0.0, 0.10, edges[i], edges[i + 1], WHITE, sides="FTD")
    for k in range(k0, k1 + 1):
        for a, b in ((c - h + 0.30, c - 0.10), (c + 0.10, c + h - 0.30)):
            window(wall, slab, sdet, a, b, FL[k] + SILL, FL[k] + HEAD, sill=False)
    if band:
        BAND_OPEN[id(wall)].append((c - h + 0.30, c + h - 0.30))
        for a, b in ((c - h + 0.30, c - 0.10), (c + 0.10, c + h - 0.30)):
            window(wall, slab, sdet, a, b, FL[9] + SILL, FL[9] + HEAD, sill=False)


def single_col(wall, c, k0, k1=8, band=True):
    for k in range(k0, k1 + 1):
        window(wall, slab, sdet, c - WS / 2, c + WS / 2, FL[k] + SILL, FL[k] + HEAD)
    if band:
        BAND_OPEN[id(wall)].append((c - WS / 2, c + WS / 2))
        window(wall, slab, sdet, c - WS / 2, c + WS / 2, FL[9] + SILL, FL[9] + HEAD, sill=False)


def at(wall, v=None, u=None):
    """s on wall of a grid line"""
    return wall.s_of(u if u is not None else wall.a[0], v if v is not None else wall.a[1])


# --- SW face (Lytton Ave). Order NW -> SE from the Lytton pano: pavilion pair (circle on the plain NW half), single,
# pair, single, brick shaft (v -27..-20), pair x3, SE pavilion pair. Rows start at floor 2 where nothing stands in
# front and at floor 3 behind the podium (deck 17.30).
pair_col(SW_PNW, at(SW_PNW, v=4.75), 2, 8)
single_col(SW_MID, at(SW_MID, v=-2.00), 2)
pair_col(SW_MID, at(SW_MID, v=-9.00), 2, 8)
single_col(SW_MID, at(SW_MID, v=-15.50), 3)
for v in (-31.00, -38.50, -45.60):
    pair_col(SW_MID, at(SW_MID, v=v), 3, 8)
pair_col(SW_PSE, at(SW_PSE, v=-53.90), 2, 8)
# brick stair/elevator shaft, 0.5 m proud, ground to the penthouse
g_sh = min(gz_uv(-17.5, v) for v in (-27.0, -23.5, -20.0))
slab.boxuv(-17.00, T_SW, -27.00, -20.00, g_sh - 0.3, Z_TDECK, BRICK, sides="FBTDLR")
BAND_OPEN[id(SW_MID)].append((at(SW_MID, v=-20.0), at(SW_MID, v=-27.0)))

# --- NE face (Tennyson Ave lot). NE podium against it (deck 17.30) from v -57.75 to -7.10; two projecting bays.
# (export pass) the NW pavilion's NE face is plain brick with only the circle window (Google 3D NE obliques)
BAYN_W = Wall((BAY_N[1], BAY_N[2]), (BAY_N[1], BAY_N[3]))          # bay face u 3.80, outward +u
BAYS_W = Wall((BAY_S[1], BAY_S[2]), (BAY_S[1], BAY_S[3]))          # bay face u 3.95
# (export pass) NE face re-laid from the Google 3D NE obliques (heading 225, 45 m / 90 m), SE -> NW: pair on bay S,
# five evenly spaced pairs (7.5 m pitch, no singles between), a single and a pair on bay N; NW pavilion plain brick.
pair_col(BAYN_W, at(BAYN_W, v=-3.10), 2, 7, band=False)
pair_col(NE_MID, at(NE_MID, v=-3.10), 8, 8)
single_col(BAYN_W, at(BAYN_W, v=-9.00), 3, 7, band=False)
single_col(NE_MID, at(NE_MID, v=-9.00), 8, 8)
pair_col(BAYS_W, at(BAYS_W, v=-53.70), 3, 7, band=False)
pair_col(NE_PSE, at(NE_PSE, v=-53.70), 8, 8)
for v in (-46.00, -38.50, -31.00, -23.50, -16.00):
    pair_col(NE_MID, at(NE_MID, v=v), 3, 8)
# bay copings (white) and bay side returns stay brick (massing)
for b in (BAY_N, BAY_S):
    slab.boxuv(b[0] + 0.05, b[1] + 0.10, b[2] - (0.10 if b is BAY_N else 0.10), b[3] + 0.10, Z_BAY - 0.35, Z_BAY + 0.05,
               WHITE, sides="FBTDLR")

# --- SE end (service alley): two pair columns from floor 2; lower level service doors at the alley grade
for u in (-12.00, -1.20):
    pair_col(SE_F, at(SE_F, u=u), 2, 8)
g_se = SE_F.gmin(w=1.0)
for u0, u1 in ((-7.6, -6.4), (-4.2, -3.0)):
    s0, s1 = at(SE_F, u=u0), at(SE_F, u=u1)
    g_se = SE_F.g((s0 + s1) / 2, w=1.0)                     # (export pass) local grade at each door
    SE_F.box(slab, s0 - 0.10, s1 + 0.10, 0.0, 0.12, g_se + 2.20, g_se + 2.40, WHITE)
    SE_F.quad(slab, s0, s1, g_se, g_se + 2.20, 0.04, DARK)                    # steel service doors
    SE_F.box(slab, s0 - 0.30, s1 + 0.30, -0.10, 1.40, g_se - 0.40, g_se + 0.15, CONC)   # stoop (one 0.15 riser)
for u in (-12.0, -1.2):                        # lobby-level windows over the alley
    s = at(SE_F, u=u)
    window(SE_F, slab, sdet, s - 1.6, s + 1.6, 12.10, 14.40)

# --- NW face over the link (floors 4-8 above the 19.90 link roof)
for u in (-11.60, -1.40):
    pair_col(NW_F, at(NW_F, u=u), 4, 8)

# --- circle windows on the plain NW half of the pavilion (both long faces), above the drive-through beam
def circle_window(wall, c, zc, r=1.65, n=20):
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = [(c + r * math.cos(a0), zc + r * math.sin(a0)), (c + r * math.cos(a1), zc + r * math.sin(a1))]
        q = [(c + (r + 0.25) * math.cos(a0), zc + (r + 0.25) * math.sin(a0)),
             (c + (r + 0.25) * math.cos(a1), zc + (r + 0.25) * math.sin(a1))]
        slab.poly([wall.P(p[0][0], GW, p[0][1]), wall.P(p[1][0], GW, p[1][1]), wall.P(c, GW, zc)], GLASS, N=wall.N())
        slab.poly([wall.P(p[0][0], 0.12, p[0][1]), wall.P(p[1][0], 0.12, p[1][1]),
                   wall.P(q[1][0], 0.12, q[1][1]), wall.P(q[0][0], 0.12, q[0][1])], WHITE, N=wall.N())
        slab.poly([wall.P(q[0][0], 0.0, q[0][1]), wall.P(q[1][0], 0.0, q[1][1]),
                   wall.P(q[1][0], 0.12, q[1][1]), wall.P(q[0][0], 0.12, q[0][1])], WHITE,
                  C=wall.P(c, 0.06, zc))
        slab.poly([wall.P(p[0][0], 0.0, p[0][1]), wall.P(p[1][0], 0.0, p[1][1]),
                   wall.P(p[1][0], 0.12, p[1][1]), wall.P(p[0][0], 0.12, p[0][1])], WHITE,
                  N=wall.P(c, 0, zc) - wall.P((p[0][0] + p[1][0]) / 2, 0, (p[0][1] + p[1][1]) / 2))
    wall.box(sdet, c - 0.05, c + 0.05, 0.0, 0.08, zc - r, zc + r, DARK, sides="FLR")
    wall.box(sdet, c - r, c + r, 0.0, 0.08, zc - 0.05, zc + 0.05, DARK, sides="FTD")


for w in (SW_PNW, NE_PNW):
    circle_window(w, at(w, v=8.95), 18.60)

# --- white band round the top floor, broken by the floor-9 windows
for w in SW_ALL:
    if w.L < 0.5:                       # pavilion returns (0.35-0.4 m): band straight round
        w.box(slab, -0.12, w.L + 0.12, 0.0, 0.12, BAND0, BAND1, WHITE, sides="FTDLR")
        continue
    ops = sorted(BAND_OPEN[id(w)])
    zw0, zw1 = FL[9] + SILL, FL[9] + HEAD
    w.box(slab, -0.12, w.L + 0.12, 0.0, 0.12, BAND0, zw0, WHITE, sides="FTDLR")
    w.box(slab, -0.12, w.L + 0.12, 0.0, 0.12, zw1, BAND1, WHITE, sides="FTDLR")
    prev = -0.12
    for a, b in ops:
        w.box(slab, prev, a, 0.0, 0.12, zw0, zw1, WHITE, sides="FLR")
        prev = b
    w.box(slab, prev, w.L + 0.12, 0.0, 0.12, zw0, zw1, WHITE, sides="FLR")

# ================================================================== drive-through under the NW pavilion (main entrance)
door, ddet = MB(), MB()
G_PASS = 11.25                       # drive grade under the pavilion (DSM 11.13-11.33 both ends)
# columns: SW face, mid-depth and NE face on three lines (SE curb, centre island, NW corner)
for u in (-16.45, -7.05, 2.35):
    for v in (4.75, 7.75, 10.60):
        x, y = G(u, v)
        door.cyl(x, y, 0.30, G_PASS - 0.3, PASS_TOP, WHITE, n=12)
# white fascia beams on both faces, downstand beams along the column lines, white soffit
for u0, u1 in ((T_SW_END - 0.15, T_SW_END + 0.30), (T_NE_END - 0.30, T_NE_END + 0.15)):
    door.boxuv(u0, u1, G_V1 - 0.05, T_NW + 0.12, PASS_TOP - 0.55, PASS_TOP + 1.00, WHITE)
for v in (4.75, 7.75, 10.60):
    door.boxuv(T_SW_END, T_NE_END, v - 0.25, v + 0.25, PASS_TOP - 0.55, PASS_TOP, WHITE, sides="BFD")
q = [Vector((*G(T_SW_END, G_V1), PASS_TOP - 0.01)), Vector((*G(T_NE_END, G_V1), PASS_TOP - 0.01)),
     Vector((*G(T_NE_END, T_NW), PASS_TOP - 0.01)), Vector((*G(T_SW_END, T_NW), PASS_TOP - 0.01))]
door.poly(q, WHITE, N=Vector((0, 0, -1)))
# clearance signs on the beams (legible: "11' Clearance" on the Lytton side, "13' Clearance" on the lot side)
# sidewalk along the lobby glass, centre island, sidewalk along the medical glass (0.15-0.25 curbs)
door.boxuv(T_SW_END - 0.5, T_NE_END + 0.5, G_V1, 4.45, G_PASS - 0.4, G_PASS + 0.17, CONC)
door.boxuv(T_SW_END, T_NE_END, 7.35, 8.15, G_PASS - 0.4, G_PASS + 0.15, CONC)
door.boxuv(-13.30, T_NE_END, 10.30, T_NW, G_PASS - 0.4, G_PASS + 0.15, CONC)
# lobby glass wall at v 2.5 (faces NW into the passage) with the main doors
LOB = Wall((T_NE, G_V1), (T_SW, G_V1))        # outward +v, s = 0 at the NE corner
zf = G_PASS + 0.17
LOB.quad(door, 0.0, LOB.L, zf, PASS_TOP - 0.55, GW, GLASS)
LOB.box(door, 0.0, LOB.L, 0.0, 0.10, zf - 0.05, zf + 0.25, DARK, sides="FTLR")             # base rail
n = round(LOB.L / 1.55)
for k in range(n + 1):
    sk = LOB.L * k / n
    LOB.box(ddet, sk - 0.04, sk + 0.04, 0.0, 0.12, zf, PASS_TOP - 0.55, DARK, sides="FLR")
LOB.box(ddet, 0.0, LOB.L, 0.0, 0.10, zf + 2.55, zf + 2.65, DARK, sides="FTD")              # transom
D0 = at(LOB, u=-9.70)
D1 = at(LOB, u=-7.30)
LOB.box(door, min(D0, D1) - 0.15, max(D0, D1) + 0.15, 0.0, 0.25, zf, zf + 2.80, DARK, sides="FLRT")   # door frame
LOB.quad(door, min(D0, D1), max(D0, D1), zf, zf + 2.55, 0.26, GLASS)                       # sliding leaves
LOB.box(ddet, (D0 + D1) / 2 - 0.03, (D0 + D1) / 2 + 0.03, 0.26, 0.30, zf, zf + 2.55, DARK)
# medical building glass on the passage's NW side (link SE face, v 10.95) on a white base
MED = Wall((-13.30, T_NW), (LINK1[1], T_NW))   # outward -v
MED.box(door, 0.0, MED.L, 0.0, 0.10, G_PASS - 0.2, G_PASS + 0.55, WHITE, sides="FTLR")
MED.quad(door, 0.0, MED.L, G_PASS + 0.55, PASS_TOP - 0.55, GW, GLASS)
n = round(MED.L / 1.55)
for k in range(n + 1):
    sk = MED.L * k / n
    MED.box(ddet, sk - 0.04, sk + 0.04, 0.0, 0.10, G_PASS + 0.55, PASS_TOP - 0.55, DARK, sides="FLR")
put(door, "D_DriveThrough", "FACADE_ENTRANCE")
put(ddet, "D_DriveThroughMullions", "MULLION_DETAIL", collide=False)
# clearance signs on the Lytton beam (blue panels, one over each lane, Street View Nov 2020). The soffit is one level
# (3.30 m clear), so both read "11' Clearance" (the "13'" reading was doubtful, NOTES.md).
sg = MB()
SWB = Wall((T_SW_END - 0.15, T_NW), (T_SW_END - 0.15, G_V1))    # outward -u
s_c = at(SWB, v=9.20)
SWB.box(sg, s_c - 0.55, s_c + 0.55, 0.0, 0.04, PASS_TOP - 0.45, PASS_TOP - 0.20, SIGNB)
put(sg, "SIGN_1", "FACADE_ENTRANCE", collide=False, props={"text": "11' Clearance"})
sg = MB()
s_c = at(SWB, v=6.20)
SWB.box(sg, s_c - 0.55, s_c + 0.55, 0.0, 0.04, PASS_TOP - 0.45, PASS_TOP - 0.20, SIGNB)
put(sg, "SIGN_2", "FACADE_ENTRANCE", collide=False, props={"text": "11' Clearance"})

# --- lobby storefront on the SW face where the slab meets the ground (v -9.8 .. 2.5)
lob, ldet = MB(), MB()
SWL0, SWL1 = at(SW_MID, v=2.50), at(SW_MID, v=-9.80)
g_l = SW_MID.gmin(SWL0, SWL1, w=1.5)
SW_MID.box(lob, SWL0, SWL1, 0.0, 0.10, g_l - 0.3, LOBBY_FL + 0.35, BRICK, sides="FTLR")
SW_MID.quad(lob, SWL0, SWL1, LOBBY_FL + 0.35, 14.90, GW, GLASS)
SW_MID.box(lob, SWL0, SWL1, 0.0, 0.14, 14.90, 15.60, WHITE, sides="FTDLR")
n = round((SWL1 - SWL0) / 1.55)
for k in range(n + 1):
    sk = SWL0 + (SWL1 - SWL0) * k / n
    SW_MID.box(ldet, sk - 0.04, sk + 0.04, 0.0, 0.10, LOBBY_FL + 0.35, 14.90, DARK, sides="FLR")
# floor-2 windows over the lobby storefront are the single at v -2 and the pair at v -9 (rows from floor 2)

# ================================================================== sloped lobby skylight on the SW podium's NW end
# Lidar: 15.3-15.5 at v -9, 13.3-13.8 at v -8, 12.9-13.1 at v -7, 12.3-12.5 at v -6; u -29 .. -20.
sky, skd = MB(), MB()
SK_U0, SK_U1 = -28.90, -19.50
prof = [(-9.80, 15.60), (-8.00, 13.40), (-5.90, 12.50)]
g_sk = min(gz_uv(u, -5.6) for u in (SK_U0, -24.0, SK_U1))
KW = 12.30                                  # brick knee wall top along the outer edge
for (v0, z0), (v1, z1) in zip(prof, prof[1:]):
    a = [Vector((*G(SK_U0, v0), z0)), Vector((*G(SK_U1, v0), z0)), Vector((*G(SK_U1, v1), z1)), Vector((*G(SK_U0, v1), z1))]
    sky.poly(a, SKY, N=Vector((0, 0, 1)))
sky.boxuv(SK_U0, SK_U1, -5.90, -5.55, g_sk - 0.3, KW + 0.20, BRICK)                       # knee wall
sky.boxuv(SK_U0, SK_U1, -6.05, -5.50, KW + 0.10, KW + 0.30, WHITE)                        # coping / gutter
for uu, nn in ((SK_U0, Vector((*G(-1, 0), 0)) - Vector((*G(0, 0), 0))), (SK_U1, Vector((*G(1, 0), 0)) - Vector((*G(0, 0), 0)))):
    pts = [Vector((*G(uu, -9.80), g_sk)), Vector((*G(uu, -5.90), g_sk))] + [Vector((*G(uu, v), z)) for v, z in prof[::-1]]
    sky.poly(pts, SKY, N=nn)
k = 0
u = SK_U0
while u <= SK_U1 + 1e-6:
    for (v0, z0), (v1, z1) in zip(prof, prof[1:]):
        a = [Vector((*G(u - 0.04, v0), z0 + 0.02)), Vector((*G(u + 0.04, v0), z0 + 0.02)),
             Vector((*G(u + 0.04, v1), z1 + 0.02)), Vector((*G(u - 0.04, v1), z1 + 0.02))]
        b = [p + Vector((0, 0, 0.10)) for p in a]
        skd.hexa(a + b, DARK, sides="TLRBF")
    u += (SK_U1 - SK_U0) / 8
put(sky, "P_Skylight", "FACADE_SW")
put(skd, "P_SkylightRafters", "MULLION_DETAIL", collide=False)
# flagpoles (three, by the skylight; lidar 17.4 at u -23..-20, v -5)
fl = MB()
for u_ in (-23.2, -21.7, -20.2):
    x, y = G(u_, -4.90)
    fl.cyl(x, y, 0.06, gz(x, y) - 0.2, gz(x, y) + 6.2, "MAT_MetalPanel", n=6)
put(fl, "P_Flagpoles", "MULLION_DETAIL", collide=False)

# ================================================================== SW podium: restaurant front under the canopy
pod, pdet = MB(), MB()
SWP = Wall((SW_POD[0], SW_POD[3]), (SW_POD[0], SW_POD[2]))        # u -29.05, outward -u, s = 0 at v -9.8
PATIO = 11.30
g_p = SWP.gmin(w=1.0)
SWP.box(pod, 0.0, SWP.L, 0.0, 0.08, g_p - 0.3, PATIO + 0.30, BRICK, sides="FTLR")
s0, s1 = 0.60, SWP.L - 0.60
SWP.quad(pod, s0, s1, PATIO + 0.30, 14.90, GW, GLASS)
SWP.box(pod, 0.0, SWP.L, 0.0, 0.14, 14.90, 15.35, WHITE, sides="FTDLR")
SWP.box(pod, -0.10, SWP.L + 0.10, -0.30, 0.10, Z_POD - 0.25, Z_POD + 0.10, WHITE)          # coping
n = round((s1 - s0) / 1.60)
for k in range(n + 1):
    sk = s0 + (s1 - s0) * k / n
    SWP.box(pdet, sk - 0.04, sk + 0.04, 0.0, 0.10, PATIO + 0.30, 14.90, DARK, sides="FLR")
SWP.box(pdet, s0, s1, 0.0, 0.09, PATIO + 2.55, PATIO + 2.63, DARK, sides="FTD")
# restaurant doors (double, glazed) on the patio
sd = at(SWP, v=-22.0)
SWP.box(pod, sd - 1.10, sd + 1.10, 0.0, 0.22, PATIO, PATIO + 2.75, DARK, sides="FLRT")
SWP.quad(pod, sd - 0.95, sd + 0.95, PATIO, PATIO + 2.55, 0.23, GLASS)
SWP.box(pdet, sd - 0.03, sd + 0.03, 0.23, 0.27, PATIO, PATIO + 2.55, DARK)
# patio under the canopy and on along the restaurant (paving at 11.30 over the 10.7-11.3 lawn edge)
# (export pass) the Lytton grade falls from 11.27 to 9.50 under the outer edge, so the patio is a solid plinth down to
# the lowest grade along that edge (minus 0.3) instead of a floating slab; its top rail collides (edge up to 1.8 m).
g_pat = min(gz_uv(uu, vv) for uu in (CAN[0] - 0.5, CAN[0] + 0.5) for vv in [-48.6 + 0.8 * i for i in range(49)])
pod.boxuv(CAN[0], SW_POD[0], -48.60, -10.50, g_pat - 0.3, PATIO, CONC)
# canopy posts (outer edge) and the patio railing with the gap at the restaurant door
for v in (-34.70, -29.95, -25.20, -20.45, -15.70, -11.50):
    x, y = G(CAN[0] + 0.30, v)
    pdet.cyl(x, y, 0.07, PATIO, 15.55 + 0.26 * 0.30 - 0.60, DARK, n=8)
RAIL_U = CAN[0] + 0.15
for va, vb in ((-48.40, -23.10), (-20.90, -10.70)):
    pod.boxuv(RAIL_U - 0.03, RAIL_U + 0.03, va, vb, PATIO + 1.00, PATIO + 1.06, DARK)     # top rail collides
    pdet.boxuv(RAIL_U - 0.02, RAIL_U + 0.02, va, vb, PATIO + 0.10, PATIO + 0.14, DARK)
    nb = max(1, round((vb - va) / 0.12))
    for i in range(0, nb + 1, 1):
        if i % 2:
            continue
        v = va + (vb - va) * i / nb
        pdet.boxuv(RAIL_U - 0.012, RAIL_U + 0.012, v - 0.012, v + 0.012, PATIO + 0.14, PATIO + 1.00, DARK, sides="FBLR")
pod.boxuv(CAN[0] + 0.15, SW_POD[0], -48.43, -48.37, PATIO + 1.00, PATIO + 1.06, DARK)
# NW end of the SW podium (behind the skylight): brick, white coping; SE end and the slot side: brick, a service door
NWP = Wall((SW_POD[1], SW_POD[3]), (SW_POD[0], SW_POD[3]))        # v -9.8, outward +v
NWP.box(pod, -0.10, NWP.L + 0.10, -0.30, 0.10, Z_POD - 0.25, Z_POD + 0.10, WHITE)
SEP = Wall((SW_POD[0], SW_POD[2]), (SW_POD[1], SW_POD[2]))        # v -49.35, outward -v
SEP.box(pod, -0.10, SEP.L + 0.10, -0.30, 0.10, Z_POD - 0.25, Z_POD + 0.10, WHITE)
sd = at(SEP, u=-21.5)
g_e = SEP.g(sd, w=1.0)                                   # (export pass) local grade at the door
SEP.quad(pod, sd - 0.55, sd + 0.55, g_e + 0.15, g_e + 2.30, 0.04, DARK)
SEP.box(pod, sd - 0.90, sd + 0.90, 0.0, 1.20, g_e - 0.40, g_e + 0.15, CONC)
SLP = Wall((SW_POD[1], SW_POD[2]), (SW_POD[1], SW_POD[3]))        # u -19.3, outward +u (slot side)
SLP.box(pod, -0.10, SLP.L + 0.10, -0.30, 0.10, Z_POD - 0.25, Z_POD + 0.10, WHITE)
put(pod, "P_SWPodium", "FACADE_SW")
put(pdet, "P_SWPodiumDetail", "MULLION_DETAIL", collide=False)

# ================================================================== NE podium (Tennyson Ave lot): arched windows
ne, ned = MB(), MB()
NEF = Wall((NE_POD_U1, NE_POD_V0), (NE_POD_U1, NE_POD_V1B))       # u 16.65, outward +u, s = 0 at the SE corner
g_n = NEF.gmin(w=1.0)


def arch_window(wall, mb, det, c, w, z0, zs, rise, nseg=6):
    """segmental-arched window: glass, white arch head (0.35 deep band), white sill, dark mullion grid"""
    h = w / 2
    R_ = (h * h + rise * rise) / (2 * rise)
    zc = zs + rise - R_
    a0 = math.asin(h / R_)
    pts = [(c - h, z0), (c + h, z0), (c + h, zs)]
    arc = [(c + R_ * math.sin(a0 - 2 * a0 * i / nseg), zc + R_ * math.cos(a0 - 2 * a0 * i / nseg)) for i in range(nseg + 1)]
    pts += arc[1:-1] + [(c - h, zs)]
    mb.poly([wall.P(sx, GW, zz) for sx, zz in pts], GLASS, N=wall.N())
    for (sa, za), (sb, zb) in zip(arc, arc[1:]):
        ra = [(c + (R_ + 0.40) * (sa - c) / R_, zc + (R_ + 0.40) * (za - zc) / R_),
              (c + (R_ + 0.40) * (sb - c) / R_, zc + (R_ + 0.40) * (zb - zc) / R_)]
        mb.poly([wall.P(sa, 0.12, za), wall.P(sb, 0.12, zb), wall.P(ra[1][0], 0.12, ra[1][1]), wall.P(ra[0][0], 0.12, ra[0][1])],
                WHITE, N=wall.N())
        mb.poly([wall.P(ra[0][0], 0.0, ra[0][1]), wall.P(ra[1][0], 0.0, ra[1][1]),
                 wall.P(ra[1][0], 0.12, ra[1][1]), wall.P(ra[0][0], 0.12, ra[0][1])], WHITE, C=wall.P(c, 0.06, zc))
    wall.box(mb, c - h - 0.10, c + h + 0.10, 0.0, 0.12, z0 - 0.15, z0, WHITE)
    for f in (-1 / 3, 0.0, 1 / 3):
        wall.box(det, c + f * w - 0.035, c + f * w + 0.035, 0.0, 0.07, z0, zs + rise * (1 - (2 * f) ** 2) - 0.02, DARK, sides="FLR")
    for zz in (z0 + 0.95, z0 + 1.95):
        wall.box(det, c - h, c + h, 0.0, 0.07, zz, zz + 0.06, DARK, sides="FTD")


NEF.box(ne, 0.0, NEF.L, 0.0, 0.06, g_n - 0.3, 11.60, BRICK, sides="FTLR")                 # plinth course
for v in (-51.80, -45.30, -38.80, -32.30, -25.80, -19.30, -12.80):
    arch_window(NEF, ne, ned, at(NEF, v=v), 3.20, 12.30, 14.90, 0.70)
NEF.box(ne, -0.10, NEF.L + 0.10, -0.30, 0.10, Z_POD - 0.30, Z_POD + 0.10, WHITE)           # coping
NEF.box(ne, 0.0, NEF.L, 0.0, 0.08, 16.40, 16.70, WHITE, sides="FTDLR")                     # band (old letter line)
# SE end (alley): loading door + steel door; NW end faces (drive exit): glazed side entrance under a flat canopy
NSE = Wall((T_NE, NE_POD_V0), (NE_POD_U1, NE_POD_V0))              # v -57.75, outward -v
g_ns = NSE.gmin(w=1.0)
NSE.box(ne, -0.10, NSE.L + 0.10, -0.30, 0.10, Z_POD - 0.30, Z_POD + 0.10, WHITE)
s_ld = at(NSE, u=9.00)
g_ns = NSE.g(s_ld, w=1.0)                                # (export pass) local grade at the roll-up door
NSE.box(ne, s_ld - 1.75, s_ld + 1.75, 0.0, 0.12, g_ns + 3.20, g_ns + 3.45, WHITE)
NSE.quad(ne, s_ld - 1.60, s_ld + 1.60, g_ns, g_ns + 3.20, 0.04, METAL)                     # roll-up door
for i in range(1, 12):
    NSE.box(ned, s_ld - 1.60, s_ld + 1.60, 0.0, 0.06, g_ns + i * 0.27, g_ns + i * 0.27 + 0.03, DARK, sides="FTD")
s_d = at(NSE, u=13.50)
g_ns = NSE.g(s_d, w=1.0)                                 # (export pass) local grade at the steel door
NSE.quad(ne, s_d - 0.50, s_d + 0.50, g_ns + 0.15, g_ns + 2.30, 0.04, DARK)
NSE.box(ne, s_d - 0.80, s_d + 0.80, 0.0, 1.20, g_ns - 0.40, g_ns + 0.15, CONC)
NNW = Wall((NE_POD_U1, NE_POD_V1B), (NE_POD_STEP_U, NE_POD_V1B))   # v -3.3, outward +v
NNW.box(ne, -0.10, NNW.L + 0.10, -0.30, 0.10, Z_POD - 0.30, Z_POD + 0.10, WHITE)
s_e = at(NNW, u=11.80)
g_nn = NNW.g(s_e, w=1.0)                                 # (export pass) local grade at the glazed side door
NNW.box(ne, s_e - 1.20, s_e + 1.20, 0.0, 0.20, g_nn, g_nn + 2.75, DARK, sides="FLRT")
NNW.quad(ne, s_e - 1.05, s_e + 1.05, g_nn, g_nn + 2.55, 0.21, GLASS)
NNW.box(ned, s_e - 0.03, s_e + 0.03, 0.21, 0.25, g_nn, g_nn + 2.55, DARK)
NNW.box(ne, s_e - 1.80, s_e + 1.80, 0.0, 1.30, g_nn + 3.10, g_nn + 3.40, WHITE)            # flat entrance canopy
for u in (8.50, 14.80):
    s = at(NNW, u=u)
    g_w8 = NNW.g(s, w=1.0)
    window(NNW, ne, ned, s - 0.9, s + 0.9, g_w8 + 1.0, g_w8 + 2.6)
NST = Wall((NE_POD_STEP_U, NE_POD_V1B), (NE_POD_STEP_U, NE_POD_V1A))   # u 6.8, outward -u
NST.box(ne, -0.10, NST.L + 0.10, -0.30, 0.10, Z_POD - 0.30, Z_POD + 0.10, WHITE)
NN2 = Wall((NE_POD_STEP_U, NE_POD_V1A), (T_NE, NE_POD_V1A))        # v -7.1, outward +v
NN2.box(ne, -0.10, NN2.L + 0.10, -0.30, 0.10, Z_POD - 0.30, Z_POD + 0.10, WHITE)
# ground storey on the slab's NE face between the podium and the drive exit (bay N and the middle face)
gq = BAYN_W.gmin(at(BAYN_W, v=-7.1), BAYN_W.L, w=1.0)
s = at(BAYN_W, v=-3.6)
window(BAYN_W, ne, ned, s - 1.6, s + 1.6, gq + 1.0, 14.40)
put(ne, "P_NEPodium", "FACADE_NE")
put(ned, "P_NEPodiumDetail", "MULLION_DETAIL", collide=False)

# ================================================================== link (glazed, over the medical entrance) + medical entrance
lk, lkd = MB(), MB()
LSW = Wall((LINK1[0], LINK1[3]), (LINK1[0], LINK1[2]))           # u -13.3, outward -u, s = 0 at v 18.25
LNE = Wall((LINK1[1], LINK1[2]), (LINK1[1], LINK1[3]))           # u 1.8, outward +u
for wl in (LSW, LNE):
    wl.box(lk, 0.0, wl.L, 0.0, 0.12, 15.00, 15.60, WHITE, sides="FTDLR")
    wl.quad(lk, 0.0, wl.L, 15.60, 19.45, GW, SKY)
    wl.box(lk, -0.05, wl.L + 0.05, -0.20, 0.14, 19.45, 20.05, WHITE)
    n = round(wl.L / 1.5)
    for k in range(n + 1):
        sk = wl.L * k / n
        wl.box(lkd, sk - 0.04, sk + 0.04, 0.0, 0.10, 15.60, 19.45, DARK, sides="FLR")
    wl.box(lkd, 0.0, wl.L, 0.0, 0.09, 17.50, 17.58, DARK, sides="FTD")
# ground storey of the link: medical entrance glass at the drive grade (v 10.95..13.4, SW face)
s_a, s_b = at(LSW, v=13.40), at(LSW, v=T_NW)
LSW.box(lk, s_a, s_b, 0.0, 0.10, G_PASS - 0.2, G_PASS + 0.55, WHITE, sides="FTLR")
LSW.quad(lk, s_a, s_b, G_PASS + 0.55, 15.00, GW, GLASS)
sm = (s_a + s_b) / 2
LSW.box(lk, sm - 0.95, sm + 0.95, 0.0, 0.20, G_PASS + 0.15, G_PASS + 2.70, DARK, sides="FLRT")
LSW.quad(lk, sm - 0.85, sm + 0.85, G_PASS + 0.15, G_PASS + 2.50, 0.21, GLASS)
LSW.box(lkd, sm - 0.03, sm + 0.03, 0.21, 0.25, G_PASS + 0.15, G_PASS + 2.50, DARK)
# above the upper grade (v 14.8..18.25): glass band
s_c, s_d2 = at(LSW, v=18.25), at(LSW, v=14.80)
LSW.quad(lk, s_c, s_d2, 14.20, 15.00, GW, GLASS)
# curved glass canopy over the medical entrance (quarter vault on the link's SW face) with the purple fascia
CV_U0, CV_V0, CV_V1 = -15.90, 10.95, 13.40
NSEG = 6
arcp = [(LINK1[0] - 2.6 * math.cos(math.pi / 2 * i / NSEG), 14.60 + 1.9 * math.sin(math.pi / 2 * i / NSEG)) for i in range(NSEG + 1)]
for (ua, za), (ub, zb) in zip(arcp, arcp[1:]):
    lk.poly([Vector((*G(ua, CV_V0), za)), Vector((*G(ub, CV_V0), zb)), Vector((*G(ub, CV_V1), zb)), Vector((*G(ua, CV_V1), za))],
            SKY, N=Vector((0, 0, 1)))
    lk.poly([Vector((*G(ua, CV_V0), za)), Vector((*G(ub, CV_V0), zb)), Vector((*G(LINK1[0], CV_V0), 14.60))], SKY,
            N=Vector((*G(0, -1), 0)) - Vector((*G(0, 0), 0)))
    lk.poly([Vector((*G(ua, CV_V1), za)), Vector((*G(ub, CV_V1), zb)), Vector((*G(LINK1[0], CV_V1), 14.60))], SKY,
            N=Vector((*G(0, 1), 0)) - Vector((*G(0, 0), 0)))
for i in range(NSEG + 1):
    ua, za = arcp[i]
    lkd.boxuv(ua - 0.05, ua + 0.05, CV_V0, CV_V1, za, za + 0.08, DARK)
lk.boxuv(arcp[0][0] - 0.12, arcp[0][0] + 0.05, CV_V0 - 0.05, CV_V1 + 0.05, 13.95, 14.62, DARK)       # fascia beam
for v in (CV_V0 + 0.20, CV_V1 - 0.20):
    x, y = G(arcp[0][0] + 0.10, v)
    lk.cyl(x, y, 0.10, G_PASS, 13.95, DARK, n=8)
put(lk, "L_Link", "FACADE_LINK")
put(lkd, "L_LinkMullions", "MULLION_DETAIL", collide=False)
sg = MB()
sg.boxuv(arcp[0][0] - 0.17, arcp[0][0] - 0.12, CV_V0 + 0.05, CV_V1 - 0.05, 14.00, 14.57, SIGNM)
put(sg, "SIGN_3", "FACADE_LINK", collide=False, props={"text": "UPMC University Center\n^Medical Building"})

# ================================================================== retaining wall: coping, UPMC sign
rw = MB()
rw.boxuv(W_WALL[0] - 0.08, W_WALL[1] + 0.08, W_WALL[2] - 0.08, W_WALL[3] + 0.08, W_WALL[4] - 0.10, W_WALL[4] + 0.12, CONC)
put(rw, "W_RetainingWallCoping", "FACADE_SITE")
sg = MB()
RWS = Wall((W_WALL[0], W_WALL[2]), (W_WALL[1], W_WALL[2]))       # v 13.4, outward -v (faces the drive)
s_u = at(RWS, u=-27.60)
RWS.box(sg, s_u - 2.30, s_u + 2.30, 0.0, 0.08, 12.25, 13.15, SIGNM)
put(sg, "SIGN_4", "FACADE_SITE", props={"text": "UPMC University Center\n^Medical Building"})

# ================================================================== NW wing (UPMC University Center Medical Building)
wg, wgd = MB(), MB()
WR = [(WING[0], WING[2]), (COURT[0], WING[2]), (COURT[0], COURT[3]), (COURT[1], COURT[3]), (COURT[1], WING[2]),
      (WING[1], WING[2]), (WING[1], WING[3]), (WING[0], WING[3])]
W_WALLS = [Wall(WR[i], WR[(i + 1) % len(WR)]) for i in range(len(WR))]
WS_W, WC_W, WC_N, WC_E, WS_E, WE, WN, WW = W_WALLS
WWIN, WPITCH = 2.60, 4.10


def wing_face(wall, rows, bands=True, skip=()):
    if wall.L < 2.0:
        return
    g0 = wall.gmin(w=1.0)
    wall.box(wg, -0.10, wall.L + 0.10, 0.0, 0.10, g0 - 0.3, W_FL[0] + 0.15, BRICK, sides="FTLR")      # base course
    wall.box(wg, -0.12, wall.L + 0.12, -0.25, 0.12, Z_WING - 0.30, Z_WING + 0.12, WHITE)              # coping
    n = max(1, int((wall.L - 1.2) / WPITCH))
    off = (wall.L - n * WPITCH) / 2
    for k in rows:
        f = W_FL[k]
        if bands:
            wall.box(wg, -0.10, wall.L + 0.10, 0.0, 0.10, f + 0.55, f + 0.85, WHITE, sides="FTDLR")
            wall.box(wg, -0.10, wall.L + 0.10, 0.0, 0.10, f + 2.45, f + 2.70, WHITE, sides="FTDLR")
        for i in range(n):
            c = off + WPITCH * (i + 0.5)
            if any(a <= c <= b for a, b in skip):
                continue
            window(wall, wg, wgd, c - WWIN / 2, c + WWIN / 2, f + 0.85, f + 2.45, sill=not bands)


wing_face(WS_W, range(4))
wing_face(WS_E, range(4))
wing_face(WE, range(4))
wing_face(WN, range(4), bands=False)
for wl in (WC_W, WC_N, WC_E):
    wing_face(wl, (2, 3))
# Lytton end (W): stair with a glass-block window over the door, a big louvre at the S end, windows elsewhere
s_door = at(WW, v=31.0)
s_louv = (at(WW, v=23.8), at(WW, v=19.2))
wing_face(WW, range(4), bands=False, skip=[(s_door - 1.5, s_door + 1.5), (min(s_louv), max(s_louv))])
g_w = WW.g(s_door, w=1.0)
WW.box(wg, s_door - 0.85, s_door + 0.85, 0.0, 0.18, g_w + 0.15, g_w + 2.55, DARK, sides="FLRT")
WW.quad(wg, s_door - 0.75, s_door + 0.75, g_w + 0.15, g_w + 2.40, 0.19, GLASS)
WW.box(wg, s_door - 1.10, s_door + 1.10, 0.0, 1.40, g_w - 0.40, g_w + 0.15, CONC)       # landing (one 0.15 riser)
WW.box(wg, s_door - 1.25, s_door + 1.25, 0.0, 1.20, g_w + 2.85, g_w + 3.05, WHITE)      # door hood
WW.quad(wg, s_door - 0.80, s_door + 0.80, g_w + 3.30, 26.40, GW, "MAT_SkylightGlass")    # glass-block stair window
WW.box(wgd, s_door - 0.90, s_door + 0.90, 0.0, 0.10, g_w + 3.20, g_w + 3.30, WHITE)
for i in range(int((26.40 - g_w - 3.30) / 0.6)):
    zz = g_w + 3.30 + 0.6 * (i + 1)
    WW.box(wgd, s_door - 0.80, s_door + 0.80, 0.0, 0.05, zz - 0.02, zz + 0.02, WHITE, sides="FTD")
la, lb = min(s_louv), max(s_louv)
WW.box(wg, la, lb, 0.0, 0.08, W_FL[0] + 0.3, W_FL[1] + 2.4, METAL, sides="FTDLR")       # louvre screen
for i in range(14):
    zz = W_FL[0] + 0.5 + i * 0.36
    WW.box(wgd, la + 0.05, lb - 0.05, 0.08, 0.20, zz, zz + 0.06, METAL, sides="FTD")
put(wg, "W_WingFaces", "FACADE_WING")
put(wgd, "W_WingWindowFrames", "MULLION_DETAIL", collide=False)

# ================================================================== roofs: hotel gable seams, penthouse vents, unit grilles
rf, rfd = MB(), MB()


def zt(u):
    return min(42.30 - 0.38 * abs(u + 7.075), 42.30)


# standing seams on the hotel gable (every 2.2 m along v), ridge cap
v = -42.0 + 1.1
while v < G_V1:
    for ua, ub in ((T_SW, -7.075), (-7.075, T_NE)):
        a = [Vector((*G(ua, v - 0.03), zt(ua) + 0.01)), Vector((*G(ub, v - 0.03), zt(ub) + 0.01)),
             Vector((*G(ub, v + 0.03), zt(ub) + 0.01)), Vector((*G(ua, v + 0.03), zt(ua) + 0.01))]
        b = [p + Vector((0, 0, 0.06)) for p in a]
        rfd.hexa(a + b, ROOFM, sides="TLRBF")
    v += 2.2
for va, vb in ((G_V0, -49.00), (-42.00, G_V1)):              # (export pass) broken over the SE plant well
    rfd.boxuv(-7.30, -6.85, va, vb, 42.28, 42.40, ROOFM)
# penthouse: vent stacks and the antenna frame on top
# (export pass) lidar sees the penthouse roof flat (44.13-44.21) where four stacks stood; the one high return
# (DSM 44.98 at u -8.6, v -22.2) is a low unit
rf.boxuv(-9.10, -8.20, -22.90, -21.50, Z_PH - 0.05, 44.95, METAL)
rf.boxuv(-17.05, -5.95, -27.05, -19.65, Z_PH - 0.15, Z_PH + 0.15, WHITE)                  # penthouse coping
# end-deck units: louvred faces
for (u0, u1, v0, v1) in ((-9.50, -5.50, -57.90, -53.40), (-9.50, -5.50, 4.70, 9.25)):
    for i in range(4):
        zz = Z_TDECK + 0.20 + 0.30 * i
        rfd.boxuv(u0 - 0.04, u0, v0 + 0.2, v1 - 0.2, zz, zz + 0.08, DARK, sides="FBLRT")
        rfd.boxuv(u1, u1 + 0.04, v0 + 0.2, v1 - 0.2, zz, zz + 0.08, DARK, sides="FBLRT")
# podium + wing roof hatches / drains (low boxes)
for (u0, v0) in ((-24.0, -30.0), (10.0, -25.0), (12.0, -15.0)):
    rf.boxuv(u0, u0 + 1.0, v0, v0 + 1.0, Z_POD - 0.05, Z_POD + 0.45, METAL)
put(rf, "R_RoofDetails", "ROOFS")
put(rfd, "R_RoofSeams", "ROOFS", collide=False)

# ================================================================== put all slab facade pieces
put(slab, "T_SlabFacades", "FACADE_SLAB")
put(sdet, "T_SlabWindowFrames", "MULLION_DETAIL", collide=False)
put(lob, "T_LobbyFront", "FACADE_SW")
put(ldet, "T_LobbyMullions", "MULLION_DETAIL", collide=False)

# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m) on everything
for c in top.children_recursive:
    for ob in c.objects:
        me = ob.data
        if me is None or not hasattr(me, "uv_layers"):
            continue
        uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        for p in me.polygons:
            n_ = p.normal
            ax = max(range(3), key=lambda k: abs(n_[k]))
            for li in p.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                uvl.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)

tris = sum(len(p.vertices) - 2 for c in top.children_recursive for o in c.objects for p in o.data.polygons)
print(f"FACADES {sum(len(c.objects) for c in top.children_recursive)} objects, {tris} tris (incl. massing)")
bpy.ops.wm.save_mainfile()

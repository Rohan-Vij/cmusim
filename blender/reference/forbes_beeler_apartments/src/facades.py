# Forbes Beeler Apartments (5087 Forbes Ave, OSM way/1203786280): facades and roofs.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_beeler_apartments.blend \
#       --python blender/reference/forbes_beeler_apartments/src/facades.py
# 1. re-execs massing.py (rebuilds FORBES_BEELER_APARTMENTS_MASSING; no verify / save), maps its materials onto the
#    8 shared names below, replaces the three study bays and the core glass stack with chamfered (canted) oriels,
#    and closes the 0.4 m slot between the lobby and the north band;
# 2. rebuilds every other child collection of FORBES_BEELER_APARTMENTS; 3. box UVs; 4. lidar check, save.
#
# Method (as fairfax_apartments / greek_house_27630030): every vertical face of every massing volume is clipped against
# the others (sampled every 0.25 m), and each exposed band gets a skin OFF proud of the massing with recessed openings,
# so the massing stays the shadow / collider source and the roof fit is unchanged. Unlike Fairfax, the skin top follows
# each edge's own top (a parapet, or the low-slope roof plane at a gutter edge), and covers can float (the oriels).
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"):
#   Street View Nov 2024, Forbes Ave: pano xqDs4bezfkhIidTTdUdqmA (40.4441005, -79.9400429; ~u 470, v -45) headings
#     354 / 0 (fov 45): the bar's Forbes face, the study-bay oriels, the window rhythm; pano dGPC1k_kM7FDmrd5OKAn4Q
#     (40.4441658, -79.9403834) heading 330: the W end and the window surrounds; pano GgDY2R6lkPz3Z476bHDvRQ
#     (40.4439535, -79.9392094) headings 330 / 355 / 20: the core glass stack, porch, lobby doors, the north band's
#     court face, the wing's court face, Scotty's Market; pano 2OapsoDBRF9B_a1MuZDdFw (40.4439271, -79.9390837)
#     heading 20: the market corner (curtain wall, ledges, storefront, the "scotty's market" letters).
#   Beeler St, pano ixQnyriGHMYtRBtI-XdzHg (40.4440726, -79.9383751) heading 265: the Beeler face, 4 window rows.
#   Google Maps 3D (Dec 2026) from the N and the NE: the bar's hill face (2 rows), standing-seam roofs with the hip,
#     core rooftop well, roof vents / small units, the Beeler face.
# Frames: G = building grid (massing.py): x = u cos - v sin, y = u sin + v cos, TH = -5.49 deg.
# Wall frame: s along p0->p1, w outward (right of p0->p1 seen from above; every ring is CCW), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_beeler_apartments", "FORBES_BEELER_APARTMENTS"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
_c, _s = MS["_c"], MS["_s"]
zB, zN, zE, zL, uW, uE = MS["zB"], MS["zN"], MS["zE"], MS["zL"], MS["uW"], MS["uE"]
BAR_S, BAR_N, NB_S = MS["BAR_S"], MS["BAR_N"], MS["NB_S"]
INNER, NE = MS["INNER"], MS["NE"]

OFF, G_W = 0.10, 0.02           # skin plane / glass plane, w outward of the massing wall (0.08 reveal)

# ------------------------------------------------------------------ materials: 8 in all (pack budget: one mesh each)
BRICK, PANEL, WHITE, METAL = "MAT_BuffBrick", "MAT_StonePanelGrey", "MAT_WhitePanel", "MAT_MetalPanel"
GLASS_L, GLASS_D, DARK, GREEN = "MAT_GlassLight", "MAT_GlassDark", "MAT_MullionDark", "MAT_GreenRoof"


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


# shared names / colours (other heroes): buff brick (Street View: pale cream-buff, mottled), the greige striated panel of
# the market corner and the core (Street View), off-white curved core wall and rooftop screens, light grey metal
# (standing-seam roofs, oriel frames, curtain-wall mullions, copings), light reflective curtain-wall glass, dark
# punched-window glass, dark grey window surrounds / canopies, sedum roof.
mat(BRICK, (0.80, 0.72, 0.56), 0.85)
mat(PANEL, (0.66, 0.64, 0.60), 0.75)
mat(WHITE, (0.86, 0.85, 0.81), 0.7)
mat(METAL, (0.70, 0.71, 0.72), 0.4, 0.6)
mat(GLASS_L, (0.38, 0.50, 0.52), 0.06, 0.3, cull=False)
mat(GLASS_D, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)
mat(DARK, (0.15, 0.16, 0.17), 0.45, 0.5)
mat(GREEN, (0.24, 0.34, 0.15), 0.95)
REMAP = {"MAT_AluminiumPanel": PANEL, "MAT_MetalRoof": METAL, "MAT_RoofMembrane": WHITE, "MAT_DarkBronze": DARK,
         "MAT_Glass": GLASS_L}

top = bpy.data.collections[TOP]
MCOLL = bpy.data.collections[TOP + "_MASSING"]
for c in list(top.children):
    if c.name != MCOLL.name:
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)


def remap(o):
    me = o.data
    for i, m in enumerate(me.materials):
        if m is not None and m.name in REMAP:
            me.materials[i] = bpy.data.materials[REMAP[m.name]]


def drop(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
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
        if c.dot(Vector(N)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += [Vector(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def face(s, pts, nrm, m):
        s.face_xyz([V(*p) for p in pts], V(*nrm), m)

    def quad_w(s, a, b, za0, zb0, za1, zb1, w, m):
        if b - a > 1e-4 and (za1 - za0 > 1e-4 or zb1 - zb0 > 1e-4):
            s.face([(a, w, za0), (b, w, zb0), (b, w, zb1), (a, w, za1)], (0, 1, 0), m)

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


def put(mb, name, cname, M=None, collide=True, target=None):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    (target or coll(cname)).objects.link(ob)
    if M is not None:
        ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


def gxyz(u, v, z):
    return Vector((*G(u, v), z))


NU = Vector((_c, _s, 0))            # +u in world
NV = Vector((-_s, _c, 0))           # +v in world


def prism_xyz(mb, ring, z0, z1, side_m, top_m=None, bot_m=None):
    """vertical prism over a CCW (u, v) ring, flat z0..z1 (numbers); side faces outward."""
    n = len(ring)
    for i in range(n):
        (ua, va), (ub, vb) = ring[i], ring[(i + 1) % n]
        du, dv = ub - ua, vb - va
        nrm = NU * dv - NV * du                      # right of travel = outward for CCW
        mb.face_xyz([gxyz(ua, va, z0), gxyz(ub, vb, z0), gxyz(ub, vb, z1), gxyz(ua, va, z1)], nrm, side_m)
    if top_m:
        mb.face_xyz([gxyz(u, v, z1) for u, v in ring], Vector((0, 0, 1)), top_m)
    if bot_m:
        mb.face_xyz([gxyz(u, v, z0) for u, v in ring], Vector((0, 0, -1)), bot_m)


def offset_ring(ring, d):
    """offset a CCW ring outward by d (edge lines shifted right of travel, re-intersected)"""
    n = len(ring)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = (y2 - y1) / L, -(x2 - x1) / L
        lines.append(((x1 + nx * d, y1 + ny * d), (x2 - x1, y2 - y1)))
    out = []
    for i in range(n):
        (p, r), (q, s_) = lines[i - 1], lines[i]
        den = r[0] * s_[1] - r[1] * s_[0]
        if abs(den) < 1e-9:
            out.append(q)
            continue
        t = ((q[0] - p[0]) * s_[1] - (q[1] - p[1]) * s_[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gz_uv(u, v):
    return gz(*G(u, v))


# ------------------------------------------------------------------ storeys
# Street View (pano xqDs4bez heading 0, fov 45; scaled between the Forbes sidewalk and the 36.80 parapet): three window
# rows on the bar's Forbes face, floors 2-4 (the bar's floor 1 is in the hill: CMU housing plans), 3.45 m storeys.
# Floor 1 (20.3, the lobby / market / east block on Beeler St) is ~4.6 m tall. Windows: sill floor + 0.70, head + 2.80;
# floor 1 has high windows (22.1-23.9: Beeler pano ixQnyriG, lowest of four rows ~1 m over the sidewalk).
FLOORS = {1: 20.30, 2: 24.90, 3: 28.35, 4: 31.80}
R1, R2, R3, R4 = (22.10, 23.90), (25.60, 27.70), (29.05, 31.15), (32.50, 34.60)
ROWS = [R2, R3, R4]

# ================================================================== massing edits
# east wing: the massing ring ran on under the market tower to v -44 with its W face 0.1-0.35 m proud of the tower's
# W face there (the two are flush in Street View). Its W edge now turns into the tower at the tower's N face (v -38.3),
# so only the ~0.6 m strip of wing wall E of the tower (roof 35.2, lidar) stays outside the tower.
drop("M_EastWing")
_tw_w44 = 556.25 + (555.80 - 556.25) * (44.0 - 38.3) / (45.8 - 38.3)
EW_RING = [INNER, (uW(-38.30), -38.30), (_tw_w44 + 0.30, MS["WING_S"]), (uE(MS["WING_S"]), MS["WING_S"]), NE]
MS["prism"]("M_EastWing", EW_RING, MS["zg_east"], zE, "MAT_BuffBrick", "MAT_MetalRoof")
# walkway canopy along the wing's court face: the lidar top (24.02) stays, but it is a thin dark ledge in Street View
# (pano GgDY2R6l heading 20), not a 0.45 m slab
# porch canopy (review defect 7): Street View shows a warm wood soffit under the dark fascia; with no room for a 9th
# material its underside takes the buff brick colour, which reads as the light wood
drop("M_PorchCanopy")
_pu0, _pu1, _pv0, _pv1 = MS["PORCH"]
MS["prism"]("M_PorchCanopy", MS["rect"](_pu0, _pu1, _pv1, _pv0), lambda u, v: zL(u, v) - MS["CANOPY_T"], zL,
            "MAT_DarkBronze", "MAT_DarkBronze", "MAT_BuffBrick")
drop("M_WalkCanopy")
MS["prism"]("M_WalkCanopy", MS["WALK"] + [(uW(-46.50), -46.50), (uW(-22.50), -22.50)], MS["Z_WALK"] - 0.22,
            MS["Z_WALK"], "MAT_DarkBronze", "MAT_DarkBronze")
for o in MCOLL.objects:
    remap(o)

# study-bay oriels (Street View): canted glass bays (front + two 45-degree cheeks) on floors 2-4, cantilevered from the
# brick wall over the planting strip; a light grey metal soffit band under floor 2, a band at each floor, a tall metal
# cap to the lidar top 36.60. The massing boxes (grade to 36.60) become oriels 24.70..36.60.
BAY_FRONT, BAY_BACK, BAY_CH = MS["BAY_S"], BAR_S + 0.30, 1.00
Z_BAY0, Z_BAY1 = 24.70, MS["Z_BAY"]


def bay_ring(u0, u1, vf, vb, ch):
    """CCW plan of a canted bay: W side, W cheek, front, E cheek, E side, back (last edge = against the wall)"""
    return [(u0, vb), (u0, vf + ch * 1.2), (u0 + ch, vf), (u1 - ch, vf), (u1, vf + ch * 1.2), (u1, vb)]


BAY_RINGS = []
for k, (u0, u1) in enumerate(MS["BAYS"]):
    drop(f"M_Bay{k + 1}")
    ring = bay_ring(u0, u1, BAY_FRONT, BAY_BACK, BAY_CH)
    BAY_RINGS.append(ring)
    mb = MB()
    prism_xyz(mb, ring, Z_BAY0, Z_BAY1, GLASS_L, METAL, METAL)
    ob = bpy.data.objects.new(f"M_Bay{k + 1}", mb.mesh(f"M_Bay{k + 1}"))
    MCOLL.objects.link(ob)

# core glass stack (Street View pano GgDY2R6l heading 330): a full-height curtain-wall bay with canted front corners in
# front of the core, light glass, grey spandrel bands and sunshade ledges at each floor, flat top 35.40 (lidar).
cu0, cu1, cvf, cvb, CZ = MS["CORE_BAY"]
drop("M_CoreBay")
CORE_BAY_RING = bay_ring(cu0, cu1, cvf, cvb + 0.30, 0.90)
_cg = min(gz_uv(u, cvf - 0.8) for u in (cu0, (cu0 + cu1) / 2, cu1)) - 1.0
mb = MB()
prism_xyz(mb, CORE_BAY_RING, _cg, CZ, GLASS_L, WHITE, METAL)
ob = bpy.data.objects.new("M_CoreBay", mb.mesh("M_CoreBay"))
MCOLL.objects.link(ob)

# lobby: close the 0.4 m slot to the north band's court face (the massing stopped at v -18.40 to stay clear of the DSM
# edge; the green roof runs to the brick wall in the obliques)
lu0, lu1, lv0, lv1 = MS["LOBBY"]
lv0 = NB_S
drop("M_Lobby")
_lg = MS["ground_min"](MS["rect"](lu0, lu1, lv0, lv1)) - 1.0
mb = MB()
LOBBY_RING = [(lu0, lv1), (lu1, lv1), (lu1, lv0), (lu0, lv0)]
n = len(LOBBY_RING)
for i in range(n):
    (ua, va), (ub, vb) = LOBBY_RING[i], LOBBY_RING[(i + 1) % n]
    mb.face_xyz([gxyz(ua, va, _lg), gxyz(ub, vb, _lg), gxyz(ub, vb, zL(ub, vb)), gxyz(ua, va, zL(ua, va))],
                NU * (vb - va) - NV * (ub - ua), GLASS_L)
mb.face_xyz([gxyz(u, v, zL(u, v)) for u, v in LOBBY_RING], Vector((0, 0, 1)), GREEN)
mb.face_xyz([gxyz(u, v, _lg) for u, v in LOBBY_RING], Vector((0, 0, -1)), GLASS_L)
ob = bpy.data.objects.new("M_Lobby", mb.mesh("M_Lobby"))
MCOLL.objects.link(ob)


# ================================================================== volumes for the skins (grid G)
def const(z):
    return lambda u, v: z


BAR_RING, CORE_RING, NB_RING, TOWER_RING = MS["BAR_RING"], MS["CORE_RING"], MS["NB_RING"], MS["TOWER_RING"]
P_BAR, P_EB, P_CORE, P_TOWER = MS["Z_BAR_PARAPET"], MS["Z_EB_PARAPET"], MS["Z_CORE_PARAPET"], MS["Z_TOWER_PARAPET"]

VOLS = [
    # name, ring, cover top (roof), per-edge skin top, kind
    dict(name="Bar", ring=BAR_RING, zc=zB, kind="bar",
         etop=[const(P_BAR), None, zB] + [const(P_BAR)] * (len(BAR_RING) - 3)),
    dict(name="Core", ring=CORE_RING, zc=const(MS["Z_CORE_ROOF"]), kind="core", etop=[const(P_CORE)] * len(CORE_RING)),
    dict(name="NB", ring=NB_RING, zc=zN, kind="brick",
         etop=[const(P_EB), None, None, const(P_EB), None, zN, zN]),
    dict(name="EW", ring=EW_RING, zc=zE, kind="brick", etop=[const(P_EB), None, None, zE, None]),
    dict(name="Tower", ring=TOWER_RING, zc=const(MS["Z_TOWER_ROOF"]), kind="tower",
         etop=[const(P_TOWER)] * len(TOWER_RING)),
    dict(name="Lobby", ring=LOBBY_RING, zc=zL, kind="lobby", etop=[zL] * 4),
]
COVERS = [dict(name=f"Bay{k + 1}", ring=r, zb=Z_BAY0, zc=const(Z_BAY1)) for k, r in enumerate(BAY_RINGS)]
COVERS.append(dict(name="CoreBay", ring=CORE_BAY_RING, zb=-99.0, zc=const(CZ)))


def in_ring(u, v, ring):
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > v) != (y2 > v) and u < (x2 - x1) * (v - y1) / (y2 - y1 + 1e-12) + x1:
            inside = not inside
    return inside


def subtract(iv, z0, z1):
    out = []
    for a, b in iv:
        if z1 <= a or z0 >= b:
            out.append((a, b))
            continue
        if z0 > a:
            out.append((a, z0))
        if z1 < b:
            out.append((z1, b))
    return out


TOPZ = 999.0                                         # marker: "up to the edge's own (possibly sloped) top"


class Wall:
    """One vertical face of a volume, between ring points a and b; outward = right of a->b."""

    def __init__(s, vol, k):
        ring = vol["ring"]
        s.vol, s.k = vol, k
        s.a, s.b = ring[k], ring[(k + 1) % len(ring)]
        (ua, va), (ub, vb) = s.a, s.b
        du, dv = ub - ua, vb - va
        L = math.hypot(du, dv)
        s.du, s.dv = du / L, dv / L
        s.nu, s.nv = s.dv, -s.du
        s.side = "E" if s.nu > 0.7 else "W" if s.nu < -0.7 else "N" if s.nv > 0 else "S"
        s.name = f"{vol['name']}_{s.side}{k}"
        s.p0 = Vector((*G(*s.a), 0.0))
        s.p1 = Vector((*G(*s.b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.M = Matrix(((s.t.x, -s.n.x, 0, s.p0.x), (s.t.y, -s.n.y, 0, s.p0.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.db = MB(), MB()
        s.holes = []
        s.scuts = set()
        f = vol["etop"][k]
        s.has_top = f is not None
        if s.has_top:
            s.ta, s.tb = f(*s.a), f(*s.b)
            s.parapet = abs(s.ta - vol["zc"](*s.a)) > 0.05 or abs(s.tb - vol["zc"](*s.b)) > 0.05
        s.zg = min(gz_uv(*s.uv(s.L * f_, 1.0)) for f_ in (0, 0.25, 0.5, 0.75, 1.0)) - 0.30
        s.segs = s._segments() if s.has_top else []

    def uv(s, sv, w=0.0):
        return s.a[0] + s.du * sv + s.nu * w, s.a[1] + s.dv * sv + s.nv * w

    def xy(s, sv, w=0.0):
        return G(*s.uv(sv, w))

    def top(s, sv):
        return s.ta + (s.tb - s.ta) * sv / s.L

    def ground(s, s0=0.0, s1=None, w=1.0, fn=min):
        s1 = s.L if s1 is None else s1
        n = max(2, int((s1 - s0) / 1.0) + 1)
        return fn(gz(*s.xy(s0 + (s1 - s0) * k / (n - 1), w)) for k in range(n))

    def _exposed(s, sv):
        iv = [(s.zg, TOPZ)]
        for w in (0.15, -0.25):
            u, v = s.uv(sv, w)
            for vol in VOLS:
                if vol is s.vol or not in_ring(u, v, vol["ring"]):
                    continue
                if w < 0 and vol["zc"](u, v) < s.top(sv) - 0.05:
                    continue                                     # only a taller neighbour swallows this wall
                zc = math.floor(vol["zc"](u, v) * 2) / 2          # 0.5 m steps; the overlap hides in the neighbour
                if zc >= s.top(sv) - 0.05:
                    zc = TOPZ
                iv = subtract(iv, -99.0, zc)
            for cv in COVERS:
                if w > 0 and in_ring(u, v, cv["ring"]):
                    iv = subtract(iv, cv["zb"], cv["zc"](u, v))
        return tuple((round(a, 2), round(b, 2)) for a, b in iv if b - a > 0.02)

    def _segments(s):
        n = max(2, int(s.L / 0.25) + 1)
        samples = [(s.L * i / (n - 1), s._exposed(min(max(s.L * i / (n - 1), 0.02), s.L - 0.02))) for i in range(n)]
        out = []
        for i in range(n - 1):
            a, ia = samples[i]
            b, ib = samples[i + 1]
            key = ia if ia == ib else s._exposed((a + b) / 2)
            if not key:
                continue
            if out and out[-1][2] == key and abs(out[-1][1] - a) < 1e-6:
                out[-1][1] = b
            else:
                out.append([a, b, key])
        return out

    def band_at(s, sv):
        for a, b, iv in s.segs:
            if a - 1e-6 <= sv <= b + 1e-6:
                return iv
        return ()

    def fits(s, a, b, z0, z1, below=0.20, above=0.25):
        n = max(2, int((b - a) / 0.25) + 1)
        for k in range(n):
            sv = a + (b - a) * k / (n - 1)
            ok = False
            for lo, hi in s.band_at(sv):
                hi = s.top(sv) if hi >= TOPZ else hi
                if lo <= z0 - below and hi >= z1 + above:
                    ok = True
            if not ok:
                return False
        return True


# ------------------------------------------------------------------ skin with holes, material per (s, z) cell
def build_skin(W, m_of, zcuts=()):
    H = W.holes
    hc = set()
    for (a, b, za, zb) in H:
        hc |= {a, b}
    for si, (a0, b0, ivs) in enumerate(W.segs):
        A0 = -OFF if a0 < 1e-6 else a0
        B0 = W.L + OFF if b0 > W.L - 1e-6 else b0
        cuts = sorted({A0, B0} | {c for c in hc | W.scuts if A0 < c < B0})
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-5:
                continue
            mid = (a + b) / 2
            for lo, hi in ivs:
                to_top = hi >= TOPZ
                hs = sorted((h for h in H if h[0] <= mid <= h[1] and h[3] > lo and h[2] < (W.top(mid) if to_top else hi)),
                            key=lambda h: h[2])
                solids, z = [], lo
                for h in hs:
                    if h[2] > z:
                        solids.append((z, h[2]))
                    z = max(z, h[3])
                solids.append((z, None if to_top else hi))
                for z0, z1 in solids:
                    zt_a = W.top(max(a, 0)) if z1 is None else z1
                    zt_b = W.top(min(b, W.L)) if z1 is None else z1
                    if z1 is None:
                        zt_a, zt_b = W.top(min(max(a, 0), W.L)), W.top(min(max(b, 0), W.L))
                    if max(zt_a, zt_b) - z0 < 1e-3:
                        continue
                    zs = [z0] + [c for c in zcuts if z0 < c < min(zt_a, zt_b)]
                    for za, zb in zip(zs, zs[1:] + [None]):
                        if zb is None:
                            W.mb.quad_w(a, b, za, za, zt_a, zt_b, OFF, m_of(W, mid, (za + min(zt_a, zt_b)) / 2))
                        else:
                            W.mb.quad_w(a, b, za, za, zb, zb, OFF, m_of(W, mid, (za + zb) / 2))
    for (a, b, za, zb) in H:
        mm = m_of(W, (a + b) / 2, (za + zb) / 2)
        W.mb.rect_s(a, G_W, OFF, za, zb, 1, mm)
        W.mb.rect_s(b, G_W, OFF, za, zb, -1, mm)
        W.mb.rect_z(a, b, G_W, OFF, za, 1, mm)
        W.mb.rect_z(a, b, G_W, OFF, zb, -1, mm)


# ------------------------------------------------------------------ openings
KIND = {"n": 1.05, "w": 1.90, "s": 0.70, "t": 0.85}     # narrow, wide (2 lights), slot, tall-narrow (wing court face)
FR, FD = 0.07, 0.13                                      # surround: face width, projection beyond the skin


def window(W, sc, kind, row, panel=True):
    """punched window (Street View): dark glass in a deep reveal, a projecting dark grey metal box surround (deeper at
    the sill), a dark panel under the sill, a low transom; wide windows have a centre mullion."""
    width = KIND[kind]
    za, zh = row
    a, b = sc - width / 2, sc + width / 2
    W.holes.append((a, b, za, zh))
    W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS_D)
    d = W.db
    # head / sill boxes stop 0.01 m short of the reveal ceiling / floor planes (zh / za) so they never z-fight
    d.box(a - FR, b + FR, OFF, OFF + FD, zh - 0.01, zh + FR, DARK, "FTDLR")          # head
    d.box(a - FR, a, OFF, OFF + FD, za, zh, DARK, "FLR")                            # jambs
    d.box(b, b + FR, OFF, OFF + FD, za, zh, DARK, "FLR")
    d.box(a - FR, b + FR, OFF, OFF + FD + 0.05, za - FR, za + 0.01, DARK, "FTDLR")   # sill
    zt = za + 0.42
    d.rect_w(a, b, zt, zt + 0.05, G_W + 0.03, 1, DARK)                              # transom
    if kind == "w":
        d.rect_w(sc - 0.03, sc + 0.03, za, zh, G_W + 0.03, 1, DARK)                  # centre mullion
    if panel:
        d.rect_w(a - FR, b + FR, za - 0.42, za - FR, OFF + 0.006, 1, DARK)            # dark panel under the sill


def place_row(W, sc, kind, rows, panel=True):
    w2 = KIND[kind] / 2 + FR
    for row in rows:
        if not W.fits(sc - w2, sc + w2, *row):
            continue
        if any(h[0] - 0.3 < sc + w2 and h[1] + 0.3 > sc - w2 and h[2] < row[1] + 0.3 and h[3] > row[0] - 0.3
               for h in W.holes):
            continue
        if W.ground(max(sc - w2, 0), min(sc + w2, W.L), w=0.8, fn=max) > row[0] - 0.40:
            continue
        window(W, sc, kind, row, panel)


def auto_windows(W, rows, pattern=("n",), spacing=2.8, margin=0.9, s0=None, s1=None):
    """windows across every run where the rows fit, centre spacing ~spacing, kinds cycling through pattern"""
    lo, hi = (0.0 if s0 is None else s0), (W.L if s1 is None else s1)
    for row in rows:
        runs, run = [], None
        n = max(2, int((hi - lo) / 0.25) + 1)
        for k in range(n):
            sv = lo + (hi - lo) * k / (n - 1)
            ok = W.fits(sv - 0.01, sv + 0.01, *row)
            if ok and run is None:
                run = sv
            if (not ok or k == n - 1) and run is not None:
                runs.append((run, sv if ok else lo + (hi - lo) * (k - 1) / (n - 1)))
                run = None
        for A, B in runs:
            span = B - A - 2 * margin
            if span < 1.2:
                continue
            cnt = max(1, int(span / spacing + 0.5) + 1)
            step = span / (cnt - 1) if cnt > 1 else 0
            for j in range(cnt):
                sc = A + margin + (j * step if cnt > 1 else span / 2)
                kd = pattern[j % len(pattern)]
                place_row(W, sc, kd, [row])


# ================================================================== build every face
WALLS = []
for vol in VOLS:
    for k in range(len(vol["ring"])):
        W = Wall(vol, k)
        if W.segs:
            WALLS.append(W)
BY = {(W.vol["name"], W.k): W for W in WALLS}
DONE = set()


def m_brick(W, sv, z):
    return BRICK


# ---------------------------------------------------------------- bar, Forbes face (edge 0, s = u - 433.45)
# Street View (pano xqDs4bez heading 0, fov 45, between the 1st and 2nd study bays, 23.7 m): eight windows per row,
# narrow ones paired, one wide window: offsets 1.75 n, 4.5 n, 6.6 n, 10.4 w, 13.9 n, 16.4 n, 20.4 n, 22.8 n. The other
# bays between the oriels repeat it (pano dGPC1k_k heading 330: the W segment has the same rhythm).
PAT = [(1.75, "n"), (4.5, "n"), (6.6, "n"), (10.4, "w"), (13.9, "n"), (16.4, "n"), (20.4, "n"), (22.8, "n")]
W = BY[("Bar", 0)]
u_bays = MS["BAYS"]
SEGS_F = [(433.45, u_bays[0][0]), (u_bays[0][1], u_bays[1][0]), (u_bays[1][1], u_bays[2][0])]
for ua, ub in SEGS_F:
    f = (ub - ua) / 23.7
    for off, kd in PAT:
        place_row(W, (ua + off * f) - 433.45, kd, ROWS)
for u in (516.65, 518.55):                    # between the 3rd bay and the core glass stack (pano GgDY2R6l heading 330)
    place_row(W, u - 433.45, "n", ROWS)
build_skin(W, m_brick)
DONE.add(W.name)

# ---------------------------------------------------------------- bar, W end (bowed): three columns
for vc in (-27.6, -22.0, -16.4):
    for W in (BY.get(("Bar", k)) for k in range(3, len(BAR_RING))):
        if W is None:
            continue
        ss = [(W.a[1] - vc) / (W.a[1] - W.b[1] + 1e-9)]
        if 0.0 <= ss[0] <= 1.0:
            sc = min(max(ss[0] * W.L, 0.75), W.L - 0.75)
            place_row(W, sc, "n", ROWS)
for k in range(3, len(BAR_RING)):
    W = BY.get(("Bar", k))
    if W is not None:
        build_skin(W, m_brick)
        DONE.add(W.name)

# ---------------------------------------------------------------- bar, hill (N) face: floors 3-4 above the slope
W = BY[("Bar", 2)]
auto_windows(W, ROWS, pattern=("n", "n", "w"), spacing=2.9)
build_skin(W, m_brick)
DONE.add(W.name)


# ---------------------------------------------------------------- core
N_DRUM = len(MS["CORE_DRUM"]) - 1        # ring edges 1..N_DRUM are the SE drum facets, N_DRUM + 1 the E face
K_SLOT = 3                                 # the drum facet (532.12, -28) - (532.98, -25) carries the glazed slot


def m_core(W, sv, z):
    u, v = W.uv(sv)
    if W.k == 0 and u < MS["CORE_BAY"][0] and z < P_BAR:
        return BRICK                       # the brick of the bar runs on to the glass stack (pano GgDY2R6l)
    if 1 <= W.k <= N_DRUM + 1:
        return WHITE                       # the off-white curved SE drum and the E face over the lobby
    return PANEL


for k in range(len(CORE_RING)):
    W = BY.get(("Core", k))
    if W is None:
        continue
    if k == 0:
        place_row(W, 521.55 - W.a[0], "n", [R1] + ROWS)
    if k == K_SLOT:                        # tall glazed slot in the white SE drum (pano GgDY2R6l heading 330)
        sc = W.L * 0.5
        g = W.ground(sc - 1, sc + 1, w=0.8, fn=max)
        W.holes.append((sc - 0.65, sc + 0.65, g + 0.30, 34.90))
        W.mb.rect_w(sc - 0.65, sc + 0.65, g + 0.30, 34.90, G_W, 1, GLASS_L)
        for z in (FLOORS[2], FLOORS[3], FLOORS[4]):
            W.db.rect_w(sc - 0.65, sc + 0.65, z - 0.25, z + 0.25, G_W + 0.03, 1, METAL)
    build_skin(W, m_core)
    DONE.add(W.name)

# ---------------------------------------------------------------- north band
W = BY.get(("NB", 0))                      # W end over the hill
if W:
    auto_windows(W, ROWS, pattern=("n",), spacing=3.2)
    build_skin(W, m_brick)
    DONE.add(W.name)
W = BY.get(("NB", 3))                      # court face over the lobby / porch (pano GgDY2R6l heading 20)
if W:
    auto_windows(W, [R1] + ROWS, pattern=("n", "n", "n", "w"), spacing=2.6, margin=0.8)
    build_skin(W, m_brick)
    DONE.add(W.name)
for k in (5, 6):                           # hill (N) faces
    W = BY.get(("NB", k))
    if W:
        auto_windows(W, ROWS, pattern=("n", "n", "w"), spacing=2.9)
        build_skin(W, m_brick)
        DONE.add(W.name)

# ---------------------------------------------------------------- east wing
# court (W) face (pano GgDY2R6l heading 20): tall narrow windows, the market storefront under the walkway canopy
W = BY.get(("EW", 0))
if W:
    s_sf0 = (W.a[1] - (-29.0)) / (W.a[1] - W.b[1]) * W.L      # storefront from v -29.0 to the tower
    s_sf1 = (W.a[1] - (-38.3)) / (W.a[1] - W.b[1]) * W.L
    g = W.ground(s_sf0, s_sf1, w=1.0, fn=max)
    W.holes.append((s_sf0, s_sf1, g + 0.15, 23.30))
    W.mb.rect_w(s_sf0, s_sf1, g + 0.15, 23.30, G_W, 1, GLASS_L)
    nm = max(1, int((s_sf1 - s_sf0) / 1.5 + 0.5))
    for j in range(nm + 1):
        x = s_sf0 + (s_sf1 - s_sf0) * j / nm
        W.db.rect_w(x - 0.04, x + 0.04, g + 0.15, 23.30, G_W + 0.04, 1, METAL)
    W.db.rect_w(s_sf0, s_sf1, g + 2.70, g + 2.76, G_W + 0.04, 1, METAL)
    W.db.rect_w(s_sf0, s_sf1, g + 0.15, g + 0.45, G_W + 0.04, 1, METAL)
    auto_windows(W, ROWS, pattern=("t",), spacing=2.4, margin=0.8)
    auto_windows(W, [R1], pattern=("n",), spacing=2.6, margin=0.8, s1=s_sf0 - 0.5)
    build_skin(W, m_brick)
    DONE.add(W.name)
W = BY.get(("EW", 3))                      # Beeler St face: four rows where the street falls (pano ixQnyriG)
if W:
    # tall glazed slot at the market corner end (pano ixQnyriG: a full-height glass strip by the tower)
    sc = (-41.0 - W.a[1]) / (W.b[1] - W.a[1]) * W.L
    g = W.ground(sc - 1, sc + 1, w=0.8, fn=max)
    zt = min(W.ta, W.tb) - 0.45
    W.holes.append((sc - 0.40, sc + 0.40, g + 0.40, zt))
    W.mb.rect_w(sc - 0.40, sc + 0.40, g + 0.40, zt, G_W, 1, GLASS_L)
    for z in (FLOORS[2], FLOORS[3], FLOORS[4]):
        W.db.rect_w(sc - 0.40, sc + 0.40, z - 0.05, z + 0.05, G_W + 0.03, 1, METAL)
    auto_windows(W, [R1] + ROWS, pattern=("n", "n", "w"), spacing=2.7, margin=1.0, s0=sc + 0.4)
    _slot = sc                             # S of the slot the wall is the tower's panel base (no windows)
    build_skin(W, lambda W_, s_, z_: PANEL if s_ < _slot else BRICK)
    # review defect 8: a light cast-stone base course ~1 m tall at the foot of the brick where Beeler St falls
    # (pano ixQnyriG heading 280); it follows the grade and stays under the floor-1 sill panels (R1 sill - 0.50),
    # so it dies into the rising street ~6 m N of the slot
    zcap = R1[0] - 0.50
    sb = sc + 0.40
    while sb < W.L - 0.5:
        se = min(sb + 1.0, W.L)
        ga, gb = gz(*W.xy(sb, 0.6)), gz(*W.xy(se, 0.6))
        ta, tb = min(ga + 1.0, zcap), min(gb + 1.0, zcap)
        if min(ta - ga, tb - gb) < 0.25:
            break
        W.db.quad_w(sb, se, min(ga, gb) - 0.40, min(ga, gb) - 0.40, ta, tb, OFF + 0.012, PANEL)
        sb = se
    DONE.add(W.name)

# ---------------------------------------------------------------- market corner tower
# Street View (pano 2OapsoDB heading 20, pano GgDY2R6l heading 20): greige striated panel; a curtain wall wraps the
# curved SW corner from the W face (v -44.6) along the Forbes face to u ~567.5: a short clerestory row, two tall tiers,
# light grey mullions ~1.15 m, transoms, projecting sunshade ledges at its foot, mid-height and under the clerestory;
# below it a panel band with the "scotty's market" letters over a glazed storefront (8 bays) under a thin canopy.
# W face: two columns of narrow slot windows; E face (Beeler, pano ixQnyriG): one tall glazed slot near its N end.
TW = [BY.get(("Tower", k)) for k in range(len(TOWER_RING))]
perim, acc = [], 0.0
_nT = len(TOWER_RING)
for k in range(_nT):
    perim.append(acc)
    (ua, va), (ub, vb) = TOWER_RING[k], TOWER_RING[(k + 1) % _nT]
    acc += math.hypot(ub - ua, vb - va)
(ua, va), (ub, vb) = TOWER_RING[0], TOWER_RING[1]
P_CW0 = (va - (-44.6)) / (va - vb) * math.hypot(ub - ua, vb - va)
P_CW1 = None
for k in range(_nT):
    (ua, va), (ub, vb) = TOWER_RING[k], TOWER_RING[(k + 1) % _nT]
    if ua <= 567.5 <= ub:
        P_CW1 = perim[k] + (567.5 - ua) / (ub - ua) * math.hypot(ub - ua, vb - va)
CW_Z0, CW_Z1, SF_Z1 = 25.50, 35.70, 23.30
LEDGES = [25.50, 30.55, 34.75]
TRANSOMS = [27.90, 33.20]
SIGN_EDGE = None
for k, W in enumerate(TW):
    if W is None:
        continue
    s0, s1 = max(P_CW0 - perim[k], 0.0), min(P_CW1 - perim[k], W.L)
    if s1 - s0 > 0.05:
        g = W.ground(s0, s1, w=1.0, fn=max)
        for z0, z1 in ((g + 0.20, SF_Z1), (CW_Z0, CW_Z1)):
            W.holes.append((s0, s1, z0, z1))
            W.mb.rect_w(s0, s1, z0, z1, G_W, 1, GLASS_L)
        d = W.db
        # review defect 5: at a chord joint inside the curtain wall (s0 = 0) the previous facet's last mullion already
        # stands on the corner, so skip the first one here; ledges / transoms of alternate facets sit 12 mm apart so the
        # overlapping wedges at the joints never share a plane
        j0 = 1 if s0 < 1e-6 else 0
        dzk = 0.012 * (k % 2)
        nm = max(1, int((s1 - s0) / 1.15 + 0.5))
        for j in range(j0, nm + 1):
            x = s0 + (s1 - s0) * j / nm
            d.box(x - 0.04, x + 0.04, G_W, G_W + 0.14, CW_Z0, CW_Z1, METAL, "FLR")
        for z in TRANSOMS:
            d.box(s0, s1, G_W, G_W + 0.10 + dzk, z - 0.05 + dzk, z + 0.05 + dzk, METAL, "FTD")
        for z in LEDGES:                                   # sunshade ledges
            d.box(s0 - 0.02, s1 + 0.02, G_W, OFF + 0.55 + dzk, z - 0.06 + dzk, z + 0.04 + dzk, METAL, "FTD")
        ns = max(1, int((s1 - s0) / 1.55 + 0.5))
        for j in range(j0, ns + 1):
            x = s0 + (s1 - s0) * j / ns
            d.box(x - 0.05, x + 0.05, G_W, G_W + 0.10, g + 0.20, SF_Z1, METAL, "FLR")
        d.box(s0, s1, G_W, G_W + 0.10, g + 0.20, g + 0.50 + dzk, METAL, "FTLR")      # storefront base rail
        d.box(s0 - 0.02, s1 + 0.02, OFF, OFF + 0.75, 23.92 + dzk, 24.02 + dzk, DARK, "FTDLR")  # thin canopy
    if k == 0:                                             # W face slot windows
        for vc in (-39.6, -41.1):
            place_row(W, (W.a[1] - vc) / (W.a[1] - W.b[1]) * W.L, "s", [R1] + ROWS)
    build_skin(W, lambda W_, s_, z_: PANEL)
    # horizontal reveals in the striated panel (every 0.9 m, the coursing seen in pano 2OapsoDB)
    zr = 20.0
    while zr < P_TOWER - 0.3:
        for a, b, ivs in W.segs:
            for lo, hi in ivs:
                hi = P_TOWER if hi >= TOPZ else hi
                if lo + 0.2 < zr < hi - 0.2:
                    cut = [(a, b)]
                    for (ha, hb, hz0, hz1) in W.holes:
                        if hz0 - 0.1 < zr < hz1 + 0.1:
                            cut = [(x0, x1) for (p0, p1) in cut
                                   for (x0, x1) in ((p0, min(p1, ha)), (max(p0, hb), p1)) if x1 - x0 > 0.05]
                    for x0, x1 in cut:
                        W.db.rect_w(max(x0, -OFF), min(x1, W.L + OFF), zr, zr + 0.03, OFF + 0.012, 1, DARK)
        zr += 0.90
    DONE.add(W.name)

# SIGN_1: "scotty's market" (Street View panos 2OapsoDB and GgDY2R6l: white lower-case letters above the storefront on
# the curved Forbes face). A plain panel; the runtime draws the wording in a real font.
# Flat on the chord (558, -47.55) - (562, -48.50) of the curved face, just proud of the skin, z 23.38..23.86.
(sa_u, sa_v), (sb_u, sb_v) = (558.0, -47.55), (562.0, -48.50)
_L = math.hypot(sb_u - sa_u, sb_v - sa_v)
tu_, tv_ = (sb_u - sa_u) / _L, (sb_v - sa_v) / _L
nu_, nv_ = tv_, -tu_                                         # outward (right of travel along the CCW ring)
mu, mv = (sa_u + sb_u) / 2, (sa_v + sb_v) / 2
mb = MB()
corners = []
for w_ in (0.13, 0.16):
    for t_ in (-1.5, 1.5):
        corners.append((mu + tu_ * t_ + nu_ * w_, mv + tv_ * t_ + nv_ * w_))
(a0, a1, b0, b1) = corners                                   # back-left, back-right, front-left, front-right
for z0, z1, nz in ((23.38, 23.38, -1), (23.86, 23.86, 1)):
    mb.face_xyz([gxyz(*a0, z0), gxyz(*a1, z0), gxyz(*b1, z0), gxyz(*b0, z0)], Vector((0, 0, nz)), PANEL)
for p, q, nrm in ((b0, b1, NU * nu_ + NV * nv_), (a1, a0, -(NU * nu_ + NV * nv_)), (a0, b0, -(NU * tu_ + NV * tv_)),
                  (b1, a1, NU * tu_ + NV * tv_)):
    mb.face_xyz([gxyz(*p, 23.38), gxyz(*q, 23.38), gxyz(*q, 23.86), gxyz(*p, 23.86)], nrm, PANEL)
sign = put(mb, "SIGN_1", "SIGNS", collide=False)
sign["text"] = "scotty's market"

# ---------------------------------------------------------------- lobby (glass, green roof)
W = BY.get(("Lobby", 0))                   # S face under the porch: the main entrance (double glass doors)
for k in range(4):
    W = BY.get(("Lobby", k))
    if W is None:
        continue
    g = W.ground(w=1.0, fn=max) + 0.05
    if k == 0:                     # S face under the porch: flat grade, head under the porch canopy (unchanged)
        zt = min(W.ta, W.tb) - 0.75
        for a, b, ivs in W.segs:
            if not ivs or ivs[0][0] > g or b - a < 1.0:
                continue
            a, b = a + 0.25, b - 0.25
            W.holes.append((a, b, g, zt))
            W.mb.rect_w(a, b, g, zt, G_W, 1, GLASS_L)
            nm = max(1, int((b - a) / 1.5 + 0.5))
            for j in range(nm + 1):
                x = a + (b - a) * j / nm
                W.db.box(x - 0.04, x + 0.04, G_W, G_W + 0.12, g, zt, DARK, "FLR")
            W.db.box(a, b, G_W, G_W + 0.10, g + 2.75, g + 2.83, DARK, "FTD")
    else:
        # E / W faces (review defect 1): the grade rises ~2.3 m along them, so the glazing steps in ~1.5 m panels.
        # Each panel's sill is the highest grade under it (never below the 20.30 lobby floor), its head the roof edge
        # at the panel less 0.25 (under the fascia); 0.08 m dark skin mullions between panels; a transom only where
        # the panel is tall enough for one.
        for a, b, ivs in W.segs:
            if b - a < 0.6:
                continue
            a0, b0 = a + (0.25 if a > 1e-6 else 0.15), b - (0.25 if b < W.L - 1e-6 else 0.15)
            nm = max(1, int((b0 - a0) / 1.5 + 0.5))
            for j in range(nm):
                pa = a0 + (b0 - a0) * j / nm + (0.04 if j > 0 else 0.0)
                pb = a0 + (b0 - a0) * (j + 1) / nm - (0.04 if j < nm - 1 else 0.0)
                gp = max(W.ground(pa, pb, w=0.6, fn=max) + 0.05, FLOORS[1] + 0.05)
                hp = min(W.top(pa), W.top(pb)) - 0.25
                lo = min(l for l, h in W.band_at((pa + pb) / 2)) if W.band_at((pa + pb) / 2) else 99.0
                if hp - gp < 0.6 or lo > gp:
                    continue
                W.holes.append((pa, pb, gp, hp))
                W.mb.rect_w(pa, pb, gp, hp, G_W, 1, GLASS_L)
                if gp + 2.75 < hp - 0.2:
                    W.db.box(pa, pb, G_W, G_W + 0.10, gp + 2.75, gp + 2.83, DARK, "FTD")
    if k == 0:                                             # double doors, u 539.2..541.2 (pano GgDY2R6l heading 20)
        x0 = 539.2 - W.a[0]
        W.db.rect_w(x0, x0 + 2.0, g, g + 2.45, G_W + 0.05, 1, DARK)
        W.db.rect_w(x0 + 0.08, x0 + 0.96, g + 0.10, g + 2.37, G_W + 0.06, 1, GLASS_D)
        W.db.rect_w(x0 + 1.04, x0 + 1.92, g + 0.10, g + 2.37, G_W + 0.06, 1, GLASS_D)
    build_skin(W, lambda W_, s_, z_: DARK)
    DONE.add(W.name)

# ---------------------------------------------------------------- anything left: plain skins
for W in WALLS:
    if W.name not in DONE:
        build_skin(W, m_core if W.vol["kind"] == "core" else (lambda W_, s_, z_: PANEL) if W.vol["kind"] == "tower"
                   else m_brick)
        DONE.add(W.name)

for W in WALLS:
    put(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}", W.M)
    put(W.db, f"F_{W.name}_detail", "WINDOW_DETAIL", W.M, collide=False)

# ================================================================== oriels: floor bands, mullions, cap; core stack fins
od = MB()


def ring_band(mb, ring, z0, z1, d, m, skip_last=True):
    """a band proud of the oriel faces (outward offset d), side faces + top / bottom lips; the back edge is skipped"""
    outer = offset_ring(ring, d)
    n = len(ring)
    for i in range(n - (1 if skip_last else 0)):
        j = (i + 1) % n
        (ua, va), (ub, vb) = outer[i], outer[j]
        nrm = NU * (vb - va) - NV * (ub - ua)
        mb.face_xyz([gxyz(ua, va, z0), gxyz(ub, vb, z0), gxyz(ub, vb, z1), gxyz(ua, va, z1)], nrm, m)
        (pa, qa), (pb, qb) = ring[i], ring[j]
        mb.face_xyz([gxyz(pa, qa, z1), gxyz(pb, qb, z1), gxyz(ub, vb, z1), gxyz(ua, va, z1)], Vector((0, 0, 1)), m)
        mb.face_xyz([gxyz(pa, qa, z0), gxyz(pb, qb, z0), gxyz(ub, vb, z0), gxyz(ua, va, z0)], Vector((0, 0, -1)), m)


def ring_mullions(mb, ring, z0, z1, d, m, every=1.2, skip_last=True):
    outer = offset_ring(ring, d)
    n = len(ring)
    for i in range(n - (1 if skip_last else 0)):
        j = (i + 1) % n
        (ua, va), (ub, vb) = outer[i], outer[j]
        L = math.hypot(ub - ua, vb - va)
        k = max(1, int(L / every + 0.5))
        tu, tv = (ub - ua) / L, (vb - va) / L
        for q in range(k + 1):
            if q == k and i < n - 2:
                continue
            cu, cv = ua + tu * L * q / k, va + tv * L * q / k
            P = [gxyz(cu - tu * 0.04, cv - tv * 0.04, z0), gxyz(cu + tu * 0.04, cv + tv * 0.04, z0),
                 gxyz(cu + tu * 0.04, cv + tv * 0.04, z1), gxyz(cu - tu * 0.04, cv - tv * 0.04, z1)]
            mb.face_xyz(P, NU * tv - NV * tu, m)


for ring in BAY_RINGS:
    ring_band(od, ring, Z_BAY0, 25.40, 0.04, METAL)                                    # soffit band
    for zf in (FLOORS[3], FLOORS[4]):
        ring_band(od, ring, zf - 0.30, zf + 0.25, 0.04, METAL)
    ring_band(od, ring, 34.90, Z_BAY1 + 0.02, 0.04, METAL)                             # cap (2 cm over the bay top)
    ring_mullions(od, ring, 25.40, 34.90, 0.02, METAL, every=1.3)
ring = CORE_BAY_RING
for zf in (FLOORS[2], FLOORS[3], FLOORS[4]):
    ring_band(od, ring, zf - 0.30, zf + 0.30, 0.04, METAL)
    ring_band(od, ring, zf + 0.30, zf + 0.36, 0.45, METAL)                              # sunshade ledge
ring_band(od, ring, 34.80, CZ + 0.02, 0.05, METAL)          # cap lip 2 cm over the stack top (no shared plane)
ring_mullions(od, ring, _cg + 1.0, 34.80, 0.02, METAL, every=1.1)
ring_band(od, ring, _cg + 1.0, _cg + 1.35, 0.04, METAL)
put(od, "F_Oriel_detail", "ORIEL_DETAIL", collide=False)

# ================================================================== copings, gutters and roofs (world coords)
cp = MB()
for i, W in enumerate(WALLS):
    if W.vol["kind"] == "lobby":
        continue
    M = W.M
    dz = 0.004 * (i % 2)

    def P(s_, w_, z_):
        return M @ V(s_, w_, z_)
    for a, b, ivs in W.segs:
        if not any(hi >= TOPZ for lo, hi in ivs):
            continue
        a = -(OFF + 0.06) if a < 1e-6 else a
        b = W.L + OFF + 0.06 if b > W.L - 1e-6 else b
        za, zb = W.top(min(max(a, 0), W.L)) + 0.06 + dz, W.top(min(max(b, 0), W.L)) + 0.06 + dz
        ov = OFF + 0.06
        if W.parapet:                                  # metal coping over the parapet
            pw = 0.45 if W.vol["kind"] != "tower" else MS["TOWER_PARAPET_W"]
            pw += 0.012                                # inner lip 12 mm off the parapet's inner face (no shared plane)
            cp.face_xyz([P(a, -pw, za), P(b, -pw, zb), P(b, ov, zb), P(a, ov, za)], (0, 0, 1), METAL)
            cp.face_xyz([P(a, ov, za - 0.18), P(b, ov, zb - 0.18), P(b, ov, zb), P(a, ov, za)], tuple(W.n), METAL)
            cp.face_xyz([P(a, OFF, za - 0.18), P(b, OFF, zb - 0.18), P(b, ov, zb - 0.18), P(a, ov, za - 0.18)],
                        (0, 0, -1), METAL)
            cp.face_xyz([P(a, -pw, za - 0.10), P(b, -pw, zb - 0.10), P(b, -pw, zb), P(a, -pw, za)], tuple(-W.n), METAL)
        else:                                          # gutter edge: eave fascia + box gutter
            g0, g1 = -0.10, OFF + 0.22
            cp.face_xyz([P(a, g1, za - 0.32), P(b, g1, zb - 0.32), P(b, g1, zb), P(a, g1, za)], tuple(W.n), METAL)
            cp.face_xyz([P(a, OFF, za - 0.32), P(b, OFF, zb - 0.32), P(b, g1, zb - 0.32), P(a, g1, za - 0.32)],
                        (0, 0, -1), METAL)
            cp.face_xyz([P(a, g0, za), P(b, g0, zb), P(b, g1, zb), P(a, g1, za)], (0, 0, 1), METAL)
put(cp, "F_Coping", "ROOFS")

# standing-seam ribs (Google 3D: fine ribs running down the slope on every low-slope roof; ~0.5 m pitch)
rb = MB()
RIB = 0.50


def rib(mb, p0, p1, f):
    """a 0.05 m ridge from p0 to p1 (u, v) on the roof plane f"""
    (ua, va), (ub, vb) = p0, p1
    L = math.hypot(ub - ua, vb - va)
    if L < 0.3:
        return
    tu, tv = (ub - ua) / L, (vb - va) / L
    nu_, nv_ = -tv * 0.03, tu * 0.03
    A0 = gxyz(ua + nu_, va + nv_, f(ua, va) + 0.005)
    A1 = gxyz(ub + nu_, vb + nv_, f(ub, vb) + 0.005)
    B0 = gxyz(ua - nu_, va - nv_, f(ua, va) + 0.005)
    B1 = gxyz(ub - nu_, vb - nv_, f(ub, vb) + 0.005)
    C0 = gxyz(ua, va, f(ua, va) + 0.055)
    C1 = gxyz(ub, vb, f(ub, vb) + 0.055)
    side = NU * nu_ + NV * nv_
    mb.face_xyz([A0, A1, C1, C0], side + Vector((0, 0, 0.05)), METAL)
    mb.face_xyz([B0, B1, C1, C0], -side + Vector((0, 0, 0.05)), METAL)


# bar: ribs along v from the parapet's inner face to the N gutter, u 434.2..516.9 (W end bow trimmed)
u = 434.4
while u < 516.9:
    rib(rb, (u, BAR_S + 0.45), (u, BAR_N + 0.05), zB)
    u += RIB
# north band: along v from the S parapet to the N gutter, clipped by the hip for u > INNER
HIP_T = (NE[0] - INNER[0]) / (NE[1] - INNER[1])


def nb_north(u):
    if u <= 570.5:
        return 0.49 + (0.45 - 0.49) * (u - 524.0) / (570.5 - 524.0) - 0.05
    return 0.45 + (NE[1] - 0.45) * (u - 570.5) / (NE[0] - 570.5) - 0.05


u = 524.0 + 1.1
while u < NE[0] - 0.4:
    if u < 533.6:
        v0 = -7.17 + 0.05                       # behind the core
    elif u <= INNER[0]:
        v0 = NB_S + 0.55                        # inside the court-face parapet
    else:
        v0 = INNER[1] + (u - INNER[0]) / HIP_T  # the hip
    v1 = nb_north(u)
    if v1 - v0 > 0.3:
        rib(rb, (u, v0), (u, v1), zN)
    u += RIB
# east wing: along u from the W parapet (or the hip) to the Beeler gutter, v -38.2..hip end
v = -38.0
while v < NE[1] - 0.3:
    u0 = uW(v) + 0.55
    if v > INNER[1]:
        u0 = INNER[0] + (v - INNER[1]) * HIP_T
    u1 = uE(v) - 0.05
    if u1 - u0 > 0.3:
        rib(rb, (u0, v), (u1, v), zE)
    v += RIB
put(rb, "F_Roof_ribs", "ROOF_DETAIL", collide=False)

# roof furniture: hip cap, vents and the small units on the north band (Google 3D from the NE), core well screen
rt = MB()


def gbox(u0, u1, v0, v1, z0, z1, m, mb, sides="SNEWTD"):
    P = {k: gxyz(u, v, 0) for k, (u, v) in {"a": (u0, v0), "b": (u1, v0), "c": (u1, v1), "d": (u0, v1)}.items()}

    def q(p, z):
        return Vector((p.x, p.y, z))
    if "T" in sides: mb.face_xyz([q(P["a"], z1), q(P["b"], z1), q(P["c"], z1), q(P["d"], z1)], Vector((0, 0, 1)), m)
    if "D" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["c"], z0), q(P["d"], z0)], Vector((0, 0, -1)), m)
    if "S" in sides: mb.face_xyz([q(P["a"], z0), q(P["b"], z0), q(P["b"], z1), q(P["a"], z1)], -NV, m)
    if "N" in sides: mb.face_xyz([q(P["d"], z0), q(P["c"], z0), q(P["c"], z1), q(P["d"], z1)], NV, m)
    if "W" in sides: mb.face_xyz([q(P["a"], z0), q(P["d"], z0), q(P["d"], z1), q(P["a"], z1)], -NU, m)
    if "E" in sides: mb.face_xyz([q(P["b"], z0), q(P["c"], z0), q(P["c"], z1), q(P["b"], z1)], NU, m)


# hip cap along INNER -> NE
hu, hv = NE[0] - INNER[0], NE[1] - INNER[1]
hl = math.hypot(hu, hv)
pu, pv = -hv / hl * 0.15, hu / hl * 0.15
rt.face_xyz([gxyz(INNER[0] + pu, INNER[1] + pv, zN(*INNER) + 0.03), gxyz(NE[0] + pu, NE[1] + pv, zN(*NE) + 0.03),
             gxyz(NE[0], NE[1], zN(*NE) + 0.09), gxyz(INNER[0], INNER[1], zN(*INNER) + 0.09)],
            Vector((0, 0, 1)), METAL)
rt.face_xyz([gxyz(INNER[0] - pu, INNER[1] - pv, zN(*INNER) + 0.03), gxyz(NE[0] - pu, NE[1] - pv, zN(*NE) + 0.03),
             gxyz(NE[0], NE[1], zN(*NE) + 0.09), gxyz(INNER[0], INNER[1], zN(*INNER) + 0.09)],
            Vector((0, 0, 1)), METAL)
for u, v, f in ((448.0, -20.0, zB), (472.0, -24.0, zB), (497.0, -19.0, zB), (541.0, -9.0, zN), (566.0, -12.0, zE),
                (569.0, -28.0, zE), (548.0, -3.0, zN)):
    z = f(u, v)
    gbox(u - 0.20, u + 0.20, v - 0.20, v + 0.20, z - 0.05, z + 0.55, METAL, rt, "SNEWT")
for u, v in ((561.5, -6.0), (563.5, -4.0)):                       # small exhaust units (Google 3D)
    z = zE(u, v) if u > INNER[0] + (v - INNER[1]) * HIP_T else zN(u, v)
    gbox(u - 0.55, u + 0.55, v - 0.45, v + 0.45, z - 0.10, z + 0.85, METAL, rt, "SNEWT")
# core rooftop well: the bank of mechanical units on the well floor (review defect 2: raw lidar max z 37.9-39.0 over
# u 519.5-530.5, v -28.5..-24.5 with min z 35.5 between them; the satellite view shows ~2 rows of 4 dark units)
_UB_U, _UB_V, _UB_GAP, _UB_TOP = (521.6, 529.4), (-28.4, -24.4), 0.30, 38.60
_bw = (_UB_U[1] - _UB_U[0] - 3 * _UB_GAP) / 4
_bd = (_UB_V[1] - _UB_V[0] - _UB_GAP) / 2
for i_ in range(4):
    for j_ in range(2):
        u0_ = _UB_U[0] + i_ * (_bw + _UB_GAP)
        v0_ = _UB_V[0] + j_ * (_bd + _UB_GAP)
        gbox(u0_, u0_ + _bw, v0_, v0_ + _bd, MS["Z_WELL"] - 0.02, _UB_TOP, METAL, rt, "SNEWT")
put(rt, "F_Roof_detail", "ROOF_DETAIL", collide=False)

# porch canopy: wood-look soffit is dark here (one material less); a fascia lip on its free edges
pc = MB()
pu0, pu1, pv0, pv1 = MS["PORCH"]
for (ua, va), (ub, vb) in (((pu0, pv1), (pu1, pv1)), ((pu1, pv1), (pu1, pv0))):
    za, zb = zL(ua, va), zL(ub, vb)
    nrm = NU * (vb - va) - NV * (ub - ua)
    dn = nrm.normalized() * 0.08
    pc.face_xyz([gxyz(ua, va, za - 0.60) + dn, gxyz(ub, vb, zb - 0.60) + dn, gxyz(ub, vb, zb + 0.08) + dn,
                 gxyz(ua, va, za + 0.08) + dn], nrm, DARK)
put(pc, "F_Porch_detail", "ROOF_DETAIL", collide=False)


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
            n_ = R3m @ p.normal
            ax = max(range(3), key=lambda k: abs(n_[k]))
            for li in p.loop_indices:
                c = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                if ax == 2:
                    uv[li].uv = (c.x, c.y if n_.z > 0 else -c.y)
                elif ax == 0:
                    uv[li].uv = (c.y if n_.x > 0 else -c.y, c.z)
                else:
                    uv[li].uv = (-c.x if n_.y > 0 else c.x, c.z)
    return len(done)


print("UVS", box_uvs())

# ------------------------------------------------------------------ report, verify, save
nwin = 0
for W in WALLS:
    nwin += len(W.holes)
    print("FACE", W.name, "L", round(W.L, 2), "zg", round(W.zg, 2), "holes", len(W.holes),
          [(round(a, 2), round(b, 2), iv) for a, b, iv in W.segs][:6])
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
print("OPENINGS", nwin, "TRIS", total, json.dumps(tris))
print("MATERIALS", sorted({m.name for o in _all_objs(top) if o.type == "MESH" for m in o.data.materials if m}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

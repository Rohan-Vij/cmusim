# East Campus Garage (OSM way/27574237, multi-storey parking, 5040 Forbes Ave) facades, roof deck detail and signs.
# Re-runnable:
#   blender -b blender/east_campus_garage.blend --python blender/reference/east_campus_garage/src/facades.py
# 1. re-execs massing.py (rebuilds EAST_CAMPUS_GARAGE_MASSING; no verify / save), 2. rebuilds every other child
# collection of EAST_CAMPUS_GARAGE, 3. box UVs, 4. lidar check against ref_masked.json (grandstand masked), save.
#
# Imagery (reference only, nothing saved; NOTES.md "Facades"):
#   Street View Nov 2024, Forbes Ave at 5087 (facing the middle of the Forbes face): buff brick pilasters ~1.2 m wide
#     with a vertical reveal and stepped cast-stone caps that rise just above the parapet, dark-green steel grille screens
#     between them (3 columns x 8 rows) from a cast-stone sill at ~22 to a white frieze at ~27.2-27.7, a galvanised
#     two-rail pipe rail on the parapet, white uplight sconces on the pilasters at ~23.3, a brick base with small
#     square grilled basement windows where the ground drops (NW corner, east half), one wide 3-screen bay at u 46-54.
#   Street View Nov 2020, west end (Forbes / entrance drive): two white-framed 3-panel screens on the upper levels of
#     the west face; under the north one a white canopy + gate frame (the vehicle entrance), a brick pier with the blue
#     "P" sign, a second L1 opening with yellow bollards under the south screen, and a solid brick SW corner with a
#     white door and a small window at grade.
#   Street View Nov 2024 at Forbes / Beeler (three panos) and a May 2022 photo: the east entrance is three L1 openings in
#     the six Forbes bays next to the NE corner, two bays each, between brick piers under every other pilaster. Concrete
#     lintel haunched at the jambs, a white board under each: DO NOT ENTER, DO NOT ENTER (exits), ENTRANCE (west). Inside:
#     a walk behind a yellow kerb and bollards along the east wall, whose level-1 grille you see the ball field through;
#     a yellow-kerbed island; a nose with a keep-right sign outside the B / C pier; a clearance bar on a pipe gantry.
#   Street View Jun 2013, south lawn of the west block: brick piers on the same rhythm as Forbes, grey metal panels in
#     the L1 bays with small vents above, small grilled openings at L2, open slots with pipe rails at the top level.
# Export pass, after REVIEW.md: white-framed 11-row Forbes screens (wide bay = three 2-column screens, white mullions),
# west north bay = closed white booth (no "P" sign: that was a Maps marker), east screens 19.3-27.2 with 4 columns, a
# transom and a slot between them, yellow stall stripes at +0.025, ramp recess into level 3 (M_Recess_* in massing.py).
# Frame G (massing.py): u along the garage (ESE), v across (v = 0 the grandstand edge, v ~ 31-34 the Forbes face).
import json
import os
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.environ.get("CMUSIM_ROOT", r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP = "east_campus_garage", "EAST_CAMPUS_GARAGE"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
CG, SG = MS["CG"], MS["SG"]
U_W, U_E = MS["U_W"], MS["U_E"]
V_S_W, V_S_E, V_N_W, V_N_M, V_N_E = MS["V_S_W"], MS["V_S_E"], MS["V_N_W"], MS["V_N_M"], MS["V_N_E"]
U_JOG_W, U_JOG_E = MS["U_JOG_W"], MS["U_JOG_E"]
TOWER_W, TOWER_E, Z_TOWER = MS["TOWER_W"], MS["TOWER_E"], MS["Z_TOWER"]
PARAPETS, Z_PARAPET = MS["PARAPETS"], MS["Z_PARAPET"]
RAMP_U0, RAMP_U1, RAMP_WALL_V1 = MS["RAMP_U0"], MS["RAMP_U1"], MS["RAMP_WALL_V1"]
REC_U0, REC_V0, REC_V1, Z_SOFFIT, ramp_z = MS["REC_U0"], MS["REC_V0"], MS["REC_V1"], MS["Z_SOFFIT"], MS["ramp_z"]
UHAT = Vector((CG, SG, 0.0))
VHAT = Vector((-SG, CG, 0.0))

_d = MS["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzG(u, v):
    return gz(*G(u, v))


# ------------------------------------------------------------------ deck surface (ray cast onto the fresh massing)
_mv, _mp = [], []
for o in bpy.data.collections[TOP + "_MASSING"].objects:
    mw = o.matrix_world
    base = len(_mv)
    _mv += [mw @ v.co for v in o.data.vertices]
    _mp += [[base + i for i in p.vertices] for p in o.data.polygons]
BVH = BVHTree.FromPolygons(_mv, _mp)


def deck_at(u, v):
    x, y = G(u, v)
    hit = BVH.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else None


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


BRICK, CONC, STONE, HCONC = "MAT_BuffBrick", "MAT_Concrete", "MAT_CastStone", "MAT_ConcreteHall"
GREEN, VOID, WHITE, GALV = "MAT_DoorGreen", "MAT_Void", "MAT_WhiteMetal", "MAT_SteelGalv"
DOOR, YELLOW, SRED = "MAT_MetalPanelDark", "MAT_SafetyYellow", "MAT_SignRed"
mat(BRICK, (0.80, 0.72, 0.56), 0.85)                   # buff brick (shared name + value: West Wing, Baker, Gesling gate)
mat(CONC, (0.62, 0.60, 0.56), 0.9)                     # deck, slab edges, beams (same as gesling_stadium)
mat(STONE, (0.80, 0.77, 0.69), 0.85)                   # cast-stone pilaster caps, sills, copings (shared value)
mat(GREEN, (0.12, 0.24, 0.19), 0.5)                    # dark-green steel grille screens (shared value: green steel)
mat(VOID, (0.035, 0.035, 0.04), 0.9)                   # open parking levels behind the screens (shared value)
mat(WHITE, (0.88, 0.88, 0.86), 0.45, 0.3)              # white frieze, screen frames, booth cladding, sconces
mat(GALV, (0.66, 0.67, 0.68), 0.45, 0.8)               # pipe rails, light poles (same as gesling_stadium)
mat(DOOR, (0.30, 0.31, 0.32), 0.5, 0.3)                # steel doors, grey L1 louvre panels (shared value)
mat(YELLOW, (0.85, 0.66, 0.08), 0.5)                   # bollards at the openings, roof-deck stall stripes (shared value)
mat(SRED, (0.70, 0.10, 0.12), 0.6)                     # no-entry discs on the "DO NOT ENTER" boards
SBLUE, LENS = "MAT_SignBlue", "MAT_GlassAtriumLens"
mat(SBLUE, (0.05, 0.22, 0.55), 0.6)                    # access symbols on the "ENTRANCE" board
mat(LENS, (0.86, 0.87, 0.84), 0.4)                      # hall ceiling lights ("Atrium": lit as a whole at night)


# ------------------------------------------------------------------ world-space mesh builder
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def hexa(s, P, m, skip=()):
        """8 corners: bottom ring CCW from above (0-3), top ring above it (4-7)"""
        i = len(s.v)
        s.v += [tuple(p) for p in P]
        faces = {"D": (3, 2, 1, 0), "T": (4, 5, 6, 7), "0": (0, 1, 5, 4), "1": (1, 2, 6, 5), "2": (2, 3, 7, 6),
                 "3": (3, 0, 4, 7)}
        for k, f in faces.items():
            if k not in skip:
                s.f.append(tuple(i + j for j in f))
                s.m.append(s._mi(m))

    def gbox(s, u0, u1, v0, v1, z0, z1, m, skip=()):
        u0, u1 = min(u0, u1), max(u0, u1)
        v0, v1 = min(v0, v1), max(v0, v1)
        if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
            return
        R = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
        s.hexa([(*p, z0) for p in R] + [(*p, z1) for p in R], m, skip)

    def poly(s, P, m, outward=None):
        """one flat face; flipped if needed so its normal points along `outward`"""
        P = [Vector(p) for p in P]
        if outward is not None:
            n = (P[1] - P[0]).cross(P[2] - P[0])
            if n.dot(Vector(outward)) < 0:
                P = P[::-1]
        i = len(s.v)
        s.v += [tuple(p) for p in P]
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def beam(s, p0, p1, w, h, m):
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        if d.length < 1e-4:
            return
        d.normalize()
        sd = Vector((0, 0, 1)).cross(d)
        if sd.length < 1e-4:
            sd = Vector((1, 0, 0))
        sd.normalize()
        up = d.cross(sd)
        up.normalize()
        Q = []
        for hh in (-h / 2, h / 2):
            for (a, b) in ((p0, -1), (p1, -1), (p1, 1), (p0, 1)):
                Q.append(a + sd * (b * w / 2) + up * hh)
        s.hexa(Q, m)

    def obj(s, name, cname, collide=True, props=None):
        if not s.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        me.update()
        ob = bpy.data.objects.new(name, me)
        coll(cname).objects.link(ob)
        if not collide:
            ob["cm_collide"] = 0
        for k, v in (props or {}).items():
            ob[k] = v
        return ob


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


# ------------------------------------------------------------------ faces: s runs along the face, d outward, z up
class Face:
    def __init__(s, kind, c, sgn, s0, s1):
        s.kind, s.c, s.sgn, s.s0, s.s1 = kind, c, sgn, s0, s1
        s.out = (VHAT if kind == "v" else UHAT) * sgn
        # hexa side facing back into the wall
        s.back = {("v", 1): "0", ("v", -1): "2", ("u", -1): "1", ("u", 1): "3"}[(kind, sgn)]

    def uv(s, a, d):
        return (a, s.c + s.sgn * d) if s.kind == "v" else (s.c + s.sgn * d, a)

    def P(s, a, d, z):
        return (*G(*s.uv(a, d)), z)

    def box(s, mb, a0, a1, d0, d1, z0, z1, m, skip="B"):
        sk = tuple(s.back if k == "B" else k for k in skip)
        (u0, v0), (u1, v1) = s.uv(a0, d0), s.uv(a1, d1)
        mb.gbox(u0, u1, v0, v1, z0, z1, m, sk)

    def quad(s, mb, a0, a1, d, z0, z1, m):
        mb.poly([s.P(a0, d, z0), s.P(a1, d, z0), s.P(a1, d, z1), s.P(a0, d, z1)], m, s.out)

    def grade(s, a, d=0.8):
        return gzG(*s.uv(a, d))


F_NW = Face("v", V_N_W, 1, U_W, U_JOG_W)
F_NM = Face("v", V_N_M, 1, U_JOG_W, U_JOG_E)
F_NE = Face("v", V_N_E, 1, U_JOG_E, U_E)
F_W = Face("u", U_W, -1, V_S_W, V_N_W)
F_E = Face("u", U_E, 1, V_S_E, V_N_E)
F_SW = Face("v", V_S_W, -1, U_W, U_JOG_W)
F_SE = Face("v", V_S_E, -1, U_JOG_E, U_E)
F_TWS = Face("v", TOWER_W[2], -1, TOWER_W[0], TOWER_W[1])
F_TES = Face("v", TOWER_E[2], -1, TOWER_E[0], TOWER_E[1])
F_TWN = Face("v", TOWER_W[3], 1, TOWER_W[0], TOWER_W[1])
F_TEN = Face("v", TOWER_E[3], 1, TOWER_E[0], TOWER_E[1])

# levels (NOTES.md "Levels"): roof 27.2-27.6 measured, L3 24.35 measured at the ramp, L2 / L1 estimated
Z_L1, Z_L2, Z_L3 = 18.1, 21.2, 24.35
Z_SILL0, Z_SILL1 = 21.82, 22.05          # cast-stone sill under the screens (Street View: ~1.3 m over the Forbes walk)
Z_SCR0, Z_SCR1 = Z_SILL1, 27.20          # grille screens
Z_FRZ0, Z_FRZ1 = 27.20, 27.69            # white frieze (top 1 cm under the cap steps: no shared plane)
Z_CAP0, Z_CAP1, Z_CAP2 = 27.70, 27.95, 28.32   # pilaster cap steps (lidar cap returns 0.1-0.6 m outside the face)
PIL_W, PIL_D = 1.2, 0.30

# pilaster centres on Forbes (lidar cap returns, NOTES.md); -4.2 fills the gap between -8.1 and -0.3; the 3-screen bay
# 46.4-54.1 has no pilaster at 50.2; the east block is regular between its measured ends (111.4 .. 142.3, 3.86 m)
PIL_NW = [-41.6, -37.75, -33.7, -30.1, -26.4, -22.3, -18.4, -14.6, -10.4]
PIL_NM = [-8.1, -4.2, -0.3, 3.9, 7.6, 11.4, 15.1, 19.0, 23.0, 27.4, 31.0, 34.9, 38.5, 42.4, 46.4, 54.1, 58.2, 61.9,
          65.6, 69.6, 73.3, 77.4, 81.3, 85.0, 89.2, 92.9, 97.0, 100.8, 104.8, 108.9]
PIL_NE = [111.4 + k * (142.3 - 111.4) / 8 for k in range(9)]
WIDE_BAY = (46.4, 54.1)
# east entrance: the six Forbes bays next to the NE corner, three openings (a = west jamb, b = east jamb, c = the
# pilaster over the middle, which stops at the sill)
ENT = [(PIL_NE[k] + PIL_W / 2, PIL_NE[k + 2] - PIL_W / 2, PIL_NE[k + 1]) for k in (2, 4, 6)]
HALL, HALL_PIER_D, HALL_WIN = MS["HALL"], MS["HALL_PIER_D"], MS["HALL_WIN"]
Z_HALL, HALL_VS, hall_floor = MS["Z_HALL"], MS["HALL_VS"], MS["hall_floor"]
Z_LINT, Z_HAUNCH, HAUNCH_W = 21.10, 20.76, 1.6       # lintel soffit mid-span / at the jambs, length of the haunch
Z_BEAM0, Z_BEAM1 = 21.25, 21.82                      # west face openings

facN, grille, rails, roofd, roofs, towers, facW, facE, facS = (MB() for _ in range(9))


def rail_line(mb, pts, h=1.0, pipe=0.05, spacing=2.4, mid=True):
    """pipe guard rail along a polyline of base points (x, y, z): top rail at +h, mid rail, posts every ~spacing"""
    for a, b in zip(pts, pts[1:]):
        A, B = Vector(a), Vector(b)
        mb.beam(A + Vector((0, 0, h)), B + Vector((0, 0, h)), pipe, pipe, GALV)
        if mid:
            mb.beam(A + Vector((0, 0, h * 0.5)), B + Vector((0, 0, h * 0.5)), pipe, pipe, GALV)
        n = max(1, int(round((B - A).length / spacing)))
        for k in range(n + (1 if b is pts[-1] else 0)):
            P = A + (B - A) * (k / n)
            mb.beam((P.x, P.y, P.z), (P.x, P.y, P.z + h), pipe, pipe, GALV)


def screen(face, a0, a1, z0, z1, cols=3, rows=8, frame=GREEN, slab=False):
    """open parking bay behind a steel grille: dark interior (Street View reads the screens as uniformly dark; slab=True
    would show the L3 slab edge through them), the grille in front"""
    face.quad(grille, a0, a1, 0.01, z0, z1, VOID)
    if slab and z0 < Z_L3 - 0.6 and z1 > Z_L3:
        face.quad(grille, a0, a1, 0.02, Z_L3 - 0.6, Z_L3, CONC)
    fw = 0.12 if frame == GREEN else 0.16
    face.box(grille, a0, a1, 0.0, 0.14, z0, z0 + fw, frame)                       # frame
    face.box(grille, a0, a1, 0.0, 0.14, z1 - fw, z1, frame)
    face.box(grille, a0, a0 + fw, 0.0, 0.14, z0 + fw, z1 - fw, frame)
    face.box(grille, a1 - fw, a1, 0.0, 0.14, z0 + fw, z1 - fw, frame)
    for k in range(1, cols):                                                     # mullions
        a = a0 + (a1 - a0) * k / cols
        face.box(grille, a - 0.05, a + 0.05, 0.02, 0.14, z0 + fw, z1 - fw, frame)
    for k in range(1, rows):                                                     # grille bars
        z = z0 + (z1 - z0) * k / rows
        face.box(grille, a0 + fw, a1 - fw, 0.04, 0.11, z - 0.03, z + 0.03, GREEN)


def pilaster(mb, face, a, z_base, sconce=True, top_z=Z_CAP0, cap=True, w=PIL_W, d=PIL_D):
    h = w / 2
    face.box(mb, a - h, a - 0.04, 0.0, d, z_base, top_z, BRICK, skip="BD")
    face.box(mb, a + 0.04, a + h, 0.0, d, z_base, top_z, BRICK, skip="BD")
    face.box(mb, a - 0.04, a + 0.04, 0.0, d - 0.08, z_base, top_z, BRICK, skip="BD")   # vertical reveal
    if cap:
        face.box(mb, a - h - 0.1, a + h + 0.1, 0.0, d + 0.12, Z_CAP0, Z_CAP1, STONE, skip="B")
        face.box(mb, a - h + 0.02, a + h - 0.02, 0.0, d + 0.04, Z_CAP1, Z_CAP2, STONE, skip="BD")
    if sconce:                                                                    # white uplight bowl
        face.box(mb, a - 0.22, a + 0.22, d, d + 0.26, 23.15, 23.42, WHITE, skip="B")
        face.box(mb, a - 0.05, a + 0.05, d, d + 0.08, 22.95, 23.15, WHITE, skip="B")


def basement_window(face, a, zg):
    """small square grilled window in the brick base, only where the ground drops below the Forbes walk"""
    if zg > 20.15:
        return
    z0, z1 = 20.45, 21.15
    face.quad(grille, a - 0.45, a + 0.45, 0.01, z0, z1, VOID)
    face.box(facN, a - 0.55, a + 0.55, 0.0, 0.1, z0 - 0.12, z0, STONE)
    for k in range(1, 4):
        x = a - 0.45 + 0.9 * k / 4
        face.box(grille, x - 0.02, x + 0.02, 0.0, 0.05, z0, z1, GREEN, skip="BDT")


# =====================================================================================================
# FORBES FACES: pilasters, grille screens, sill, frieze, basement windows, the east entrance
# =====================================================================================================
def forbes(face, pils):
    edges = [face.s0] + sorted(pils) + [face.s1]
    zb = lambda a: min(face.grade(a), 21.0) - 0.3
    for a in pils:                                    # over an opening the pilaster stands on the sill
        pilaster(facN, face, a, Z_SILL1 if face is F_NE and any(a == c for _, _, c in ENT) else zb(a))
    for a0, a1 in zip(edges, edges[1:]):
        b0 = a0 + (PIL_W / 2 if a0 in pils else 0.0)
        b1 = a1 - (PIL_W / 2 if a1 in pils else 0.0)
        if b1 - b0 < 1.5:
            continue                                  # corner / jog piers: plain brick
        face.box(facN, b0, b1, 0.0, 0.1, Z_SILL0, Z_SILL1, STONE, skip="B")      # sill
        face.box(facN, b0, b1, 0.0, 0.04, Z_FRZ0, Z_FRZ1, WHITE, skip="BD")      # frieze
        if (a0, a1) == WIDE_BAY:                      # three 2-column screens split by white mullions (5087 Forbes)
            w = (b1 - b0 - 0.4) / 3
            for k in range(3):
                s0 = b0 + k * (w + 0.2)
                screen(face, s0, s0 + w, Z_SCR0, Z_SCR1, cols=2, rows=11, frame=WHITE)
            for k in (1, 2):
                s = b0 + k * (w + 0.2) - 0.2
                face.box(facN, s, s + 0.2, 0.0, 0.14, Z_SCR0, Z_SCR1, WHITE, skip="BD")
        else:                                         # white perimeter frame, ~11 rows (review 5)
            screen(face, b0, b1, Z_SCR0, Z_SCR1, rows=11, frame=WHITE)
        mid = (b0 + b1) / 2
        if face is F_NE and b0 > ENT[0][0] - 0.1:
            continue                                  # the entrance openings
        basement_window(face, mid, face.grade(mid))


forbes(F_NW, PIL_NW)
forbes(F_NM, PIL_NM)
forbes(F_NE, PIL_NE)

# =====================================================================================================
# EAST ENTRANCE (level 1, NE corner): three open two-bay openings into the hollow hall of massing.py (M_Entry_*)
# =====================================================================================================
# positions seen in two Nov 2024 panos whose sight lines cross within ~0.5 m (gantry, nose, boards); interior estimated
dem = MS["gz_at"]
hu0, hu1, hv0, hv1 = HALL
zfl = lambda v: float(MS["np"].interp(v, HALL_VS[:-1], [hall_floor(x) for x in HALL_VS[:-1]]))      # floor inside, flat to the lip
hall, halld = MB(), MB()                             # colliding parts, detail
Z_BOARD0, Z_BOARD1, BOARD_D = 20.80, 21.22, 0.11


def slope_box(mb, a0, a1, v0, v1, base, zf, m, skip=()):
    """box over a G-frame rectangle whose top follows zf(u, v)"""
    R = [(a0, v0), (a1, v0), (a1, v1), (a0, v1)]
    mb.hexa([(*G(*p), base) for p in R] + [(*G(*p), zf(*p)) for p in R], m, skip)


def prism(mb, ring, z0, z1, side, topm, cuts=()):
    """kerbed island: ring of (u, v), CCW from above; z1 = a height or a function of (u, v), planar over the ring;
    no side along the v lines in `cuts` (where two pieces of one island meet)"""
    top_z = z1 if callable(z1) else (lambda u, v: z1)
    n = len(ring)
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        if any(abs(p[1] - c) < 1e-6 and abs(q[1] - c) < 1e-6 for c in cuts):
            continue
        i0 = len(mb.v)
        mb.v += [(*G(*p), z0), (*G(*q), z0), (*G(*q), top_z(*q)), (*G(*p), top_z(*p))]
        mb.f.append((i0, i0 + 1, i0 + 2, i0 + 3))
        mb.m.append(mb._mi(side))
    mb.poly([(*G(*p), top_z(*p)) for p in ring], topm, (0, 0, 1))


def clip_v(ring, v0, v1):
    """the part of a convex ring between two v lines"""
    for lim, keep in ((v0, 1), (v1, -1)):
        out = []
        for p, q in zip(ring, ring[1:] + ring[:1]):
            a, b = keep * (p[1] - lim), keep * (q[1] - lim)
            if a >= 0:
                out.append(p)
            if (a > 0 > b) or (a < 0 < b):
                t = a / (a - b)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        ring = out
    return ring


def disc(mb, face, a, z, r, d, m, n=16):
    mb.poly([face.P(a + r * math.cos(2 * math.pi * k / n), d, z + r * math.sin(2 * math.pi * k / n)) for k in range(n)], m, face.out)


def stroke(mb, face, pts, w, d, m):
    """flat polyline in the plane of a face (symbols only, never lettering); pts = (along, z)"""
    for (a0, z0), (a1, z1) in zip(pts, pts[1:]):
        L = math.hypot(a1 - a0, z1 - z0)
        na, nz = -(z1 - z0) / L * w / 2, (a1 - a0) / L * w / 2
        mb.poly([face.P(a0 + na, d, z0 + nz), face.P(a0 - na, d, z0 - nz), face.P(a1 - na, d, z1 - nz), face.P(a1 + na, d, z1 + nz)], m, face.out)


def bollard(u, v, z, h=1.05, r=0.075, n=8):
    ring = [(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    prism(hall, ring, z - 0.05, z + h, YELLOW, YELLOW)


def lintel(a, b):
    """concrete lintel, haunched at the jambs, 0.4 deep and 2 cm proud of the brick band above it"""
    P = [(a, Z_HAUNCH), (a + HAUNCH_W, Z_LINT), (b - HAUNCH_W, Z_LINT), (b, Z_HAUNCH)]
    for (u0, z0), (u1, z1) in zip(P, P[1:]):
        R = [G(u0, hv1 - 0.4), G(u1, hv1 - 0.4), G(u1, hv1 + 0.02), G(u0, hv1 + 0.02)]
        hall.hexa([(*R[0], z0), (*R[1], z1), (*R[2], z1), (*R[3], z0)] + [(*p, Z_HALL + 0.02) for p in R], CONC, skip=("1", "3"))


def entry_board(c, access):
    """white board under the lintel; a no-entry disc (or the blue access symbol) at each end, the wording is a SIGN_ panel"""
    F_NE.box(halld, c - 1.5, c + 1.5, 0.05, BOARD_D, Z_BOARD0, Z_BOARD1, WHITE, skip="")
    F_NE.box(hall, c - 0.16, c + 0.16, 0.0, 0.22, 21.42, 21.66, DOOR, skip="B")          # flood light on the brick band
    zc = (Z_BOARD0 + Z_BOARD1) / 2
    for a in (c - 1.27, c + 1.27):
        if not access:
            disc(halld, F_NE, a, zc, 0.165, BOARD_D + 0.015, SRED)
            stroke(halld, F_NE, [(a - 0.11, zc), (a + 0.11, zc)], 0.055, BOARD_D + 0.027, WHITE)
            continue
        F_NE.quad(halld, a - 0.17, a + 0.17, BOARD_D + 0.015, zc - 0.17, zc + 0.17, SBLUE)
        at = lambda x, z: (a - x, zc + z)                        # x to the right as seen from the street
        disc(halld, F_NE, *at(-0.03, 0.115), 0.024, BOARD_D + 0.027, WHITE, n=8)
        stroke(halld, F_NE, [at(-0.03, 0.08), at(-0.02, -0.015), at(0.055, -0.015), at(0.085, -0.1), at(0.115, -0.09)], 0.026, BOARD_D + 0.027, WHITE)
        stroke(halld, F_NE, [at(-0.045 + 0.085 * math.cos(t), -0.05 + 0.085 * math.sin(t))
                             for t in [math.radians(115 + 27 * k) for k in range(9)]], 0.02, BOARD_D + 0.027, WHITE)


for a, b, c in ENT:
    lintel(a, b)
    entry_board(c, access=(c == ENT[0][2]))

# --- hall lining: concrete side walls; a low concrete wall across the back with the dark level beyond it
F_HS, F_HW, F_HE = Face("v", hv0, 1, hu0, hu1), Face("u", hu0, 1, hv0, hv1), Face("u", hu1, -1, hv0, hv1)
zf0 = zfl(hv0) - 0.1                                   # under the floor everywhere
F_HS.quad(halld, hu0, hu1, 0.01, zf0, Z_HALL, VOID)
F_HS.box(hall, hu0, hu1, 0.0, 0.25, zf0, zfl(hv0) + 1.1, HCONC, skip="BD")
F_HW.quad(halld, hv0, hv1 - HALL_PIER_D, 0.01, zf0, Z_HALL, HCONC)
wv0, wv1, wz0, wz1 = HALL_WIN
for r in ((hv0, wv0, zf0, Z_HALL), (wv1, hv1 - HALL_PIER_D, zf0, Z_HALL), (wv0, wv1, zf0, wz0), (wv0, wv1, wz1, Z_HALL)):
    F_HE.quad(halld, r[0], r[1], 0.01, r[2], r[3], HCONC)
for u in [hu0 + (hu1 - hu0) * (k + 0.5) / 12 for k in range(12)]:                         # double-tee stems
    hall.gbox(u - 0.1, u + 0.1, hv0 + 0.02, hv1 - 0.4, Z_HALL - 0.36, Z_HALL + 0.01, HCONC, skip=("T",))
for v in (17.6, 22.0, 27.6):                                                               # ceiling lights
    for u in [hu0 + (hu1 - hu0) * k / 12 for k in (2, 5, 8, 11)]:
        halld.gbox(u - 0.62, u + 0.62, v - 0.12, v + 0.12, Z_HALL - 0.1, Z_HALL + 0.01, WHITE, skip=("T",))
        halld.gbox(u - 0.58, u + 0.58, v - 0.09, v + 0.09, Z_HALL - 0.13, Z_HALL - 0.1, LENS, skip=("T",))
for u in (PIL_NE[4], PIL_NE[6]):                                                           # columns on the pier lines
    hall.gbox(u - 0.25, u + 0.25, 21.6, 22.1, zf0, Z_HALL + 0.01, HCONC, skip=("T", "D"))

# --- yellow-kerbed island that turns the lanes behind the two western openings
ISLAND = [(hu0, hv0 + 0.25), (134.9, hv0 + 0.25), (134.9, 21.6), (134.4, 23.2), (133.0, 24.4), (130.9, 25.0), (123.4, 25.0),
          (121.4, 24.5), (119.8, 23.4), (hu0, 22.0)]
for v0, v1 in zip(HALL_VS, HALL_VS[1:]):                # cut at the floor's profile nodes, so the kerb follows its fall
    ring = clip_v(ISLAND, v0, v1)
    if len(ring) > 2:
        prism(hall, ring, zf0, lambda u, v: zfl(v) + 0.15, YELLOW, HCONC, cuts=HALL_VS[1:-1])
for u, v in ((122.6, 24.5), (127.9, 24.6), (133.0, 23.9)):
    bollard(u, v, zfl(v) + 0.15)

# --- the walk along the east wall: flush at the threshold, a kerb up inside, yellow kerb edge and bollards to the lane
WALK_U = 140.35
z_walk = lambda u, v: dem(u, v) + 0.04 if v > hv1 - 0.01 else zfl(v) + 0.12
_vs = [hv0 + 0.25] + HALL_VS[1:-1] + [hv1]
for v0, v1 in zip(_vs, _vs[1:]):
    slope_box(hall, WALK_U + 0.15, hu1, v0, v1, zf0, z_walk, HCONC if v1 < hv1 else CONC, ("D",))
    slope_box(hall, WALK_U, WALK_U + 0.15, v0, v1, zf0, z_walk, YELLOW, ("D",))
for v in (33.0, 31.9):
    bollard(WALK_U + 0.08, v, dem(WALK_U, v) + 0.02)
for v in (30.4, 28.9):
    bollard(WALK_U + 0.08, v, zfl(v) + 0.1)
bollard(ENT[1][1] - 0.25, hv1 + 0.3, dem(ENT[1][1], hv1) + 0.02)

# --- the open grille in the east wall (level 1): the ball field shows through it
gv = [(wv0 + (wv1 - wv0) * k / 7) for k in range(8)]
gz_ = [wz0 + (wz1 - wz0) * k / 4 for k in range(5)]
for k, v in enumerate(gv):
    w = 0.06 if k in (0, 7) else 0.045
    hall.gbox(U_E - 0.2, U_E - 0.1, min(max(v - w, wv0), wv1 - 2 * w), min(max(v - w, wv0), wv1 - 2 * w) + 2 * w, wz0, wz1, GREEN, skip=("T", "D"))
for k, z in enumerate(gz_):
    z0 = min(max(z - 0.035, wz0), wz1 - 0.07)
    hall.gbox(U_E - 0.18, U_E - 0.12, wv0, wv1, z0, z0 + 0.07, GREEN)
F_E.box(facE, wv0 - 0.1, wv1 + 0.1, 0.0, 0.1, wz0 - 0.16, wz0, STONE)

# --- outside the pier between B and C: a kerbed nose, two posts, the keep-right sign; the clearance bar on its gantry
_pc = PIL_NE[4]
_nz = max(dem(_pc, hv1), dem(_pc, 33.9))
NOSE = [(_pc - 0.6, hv1), (_pc + 0.6, hv1), (_pc + 0.6, 33.4), (_pc + 0.35, 33.85), (_pc, 34.0), (_pc - 0.35, 33.85), (_pc - 0.6, 33.4)]
prism(hall, NOSE[::1], _nz - 0.4, _nz + 0.15, YELLOW, YELLOW)
for s in (-0.36, 0.36):
    bollard(_pc + s, 32.1, _nz + 0.15, h=1.2, r=0.11)
F_SIGN = Face("v", 33.5, 1, _pc - 1, _pc + 1)
hall.gbox(_pc - 0.035, _pc + 0.035, 33.42, 33.49, _nz, 21.35, GALV)
F_SIGN.box(halld, _pc - 0.3, _pc + 0.3, 0.0, 0.02, 20.6, 21.35, WHITE, skip="")
_k = lambda x, z: (_pc - x, 20.97 + z)                                                     # x to the right from the street
stroke(halld, F_SIGN, [_k(-0.02, -0.26), _k(-0.02, -0.12), _k(0.09, 0.02), _k(0.09, 0.16)], 0.07, 0.035, DOOR)
halld.poly([F_SIGN.P(*(lambda q: (q[0], 0.035, q[1]))(_k(*p))) for p in ((0.0, 0.15), (0.18, 0.15), (0.09, 0.3))], DOOR, F_SIGN.out)
halld.poly([F_SIGN.P(*(lambda q: (q[0], 0.035, q[1]))(_k(*p))) for p in ((-0.2, 0.1), (-0.08, 0.1), (-0.14, -0.14))], DOOR, F_SIGN.out)

_gp, _ge = (123.8, 37.0), (_pc + 0.05, 33.55)                                              # gantry post, far end of the arm
_z0, _zt = dem(*_gp), 21.5
PA, PB = Vector((*G(*_gp), _zt)), Vector((*G(*_ge), _zt))
_ax = (PB - PA).normalized()
hall.beam((PA.x, PA.y, _z0 - 0.1), (PA.x, PA.y, _zt - 0.25), 0.12, 0.12, GALV)
hall.beam((PA.x, PA.y, _zt - 0.25), PA + _ax * 0.25, 0.12, 0.12, GALV)
hall.beam(PA + _ax * 0.25, PB, 0.12, 0.12, GALV)
PIPE_BAR = (PA + _ax * 0.55 + Vector((0, 0, -0.6)), PB - _ax * 0.25 + Vector((0, 0, -0.6)))     # 2.03 m clear (6 ft 8 in)
halld.beam(*PIPE_BAR, 0.12, 0.12, WHITE)
for t in (0.08, 0.92):
    q = PIPE_BAR[0].lerp(PIPE_BAR[1], t)
    halld.beam(q, q + Vector((0, 0, 0.57)), 0.02, 0.02, GALV)
hall.obj("F_East_entrance", "FACADE_N")
halld.obj("F_East_entrance_detail", "ENTRY_DETAIL", collide=False)

# jog returns and the west-block / east-block Forbes corners: plain brick (massing), coping below

# =====================================================================================================
# WEST FACE (entrance drive): two white-framed screens, vehicle entrance with a white canopy + gate frame under the
# north one, the "P" pier, an L1 opening with bollards under the south one, solid SW corner with a door + window
# =====================================================================================================
W_SCR_A, W_SCR_B = (18.3, 27.4), (3.7, 10.6)
for s0, s1 in (W_SCR_A, W_SCR_B):
    screen(F_W, s0, s1, Z_SCR0, Z_SCR1, frame=WHITE)
    F_W.box(facW, s0 - 0.1, s1 + 0.1, 0.0, 0.1, Z_SILL0, Z_SILL1, STONE)
    F_W.box(facW, s0 - 0.1, s1 + 0.1, 0.0, 0.04, Z_FRZ0, Z_FRZ1, WHITE, skip="BD")
for s in (V_N_W - 0.75, 18.3 - 0.75, 10.6 + 0.75, 3.7 - 0.75):      # brick corner piers / buttress strips framing the screens
    F_W.box(facW, s - 0.6, s + 0.6, 0.0, 0.2, F_W.grade(s) - 0.3, Z_CAP0, BRICK, skip="BD")
    F_W.box(facW, s - 0.7, s + 0.7, 0.0, 0.3, Z_CAP0, Z_CAP1, STONE)
# north bay: a closed white-clad booth (Street View Nov 2020; review defect 2): white wall, a ribbon of 5 small windows,
# a dark pedestrian door at its south end, white fascia band. The vehicle way in is the south opening.
e0, e1 = 18.8, 26.9
zg = min(F_W.grade(e0), F_W.grade(e1))
F_W.box(facW, e0, e1, 0.0, 0.06, zg - 0.2, Z_BEAM0, WHITE, skip="BD")                                      # cladding
for k in range(5):
    c = 20.3 + 0.45 + (26.5 - 20.3 - 0.9) * k / 4
    F_W.quad(grille, c - 0.45, c + 0.45, 0.07, 20.2, 20.8, VOID)
    F_W.box(facW, c - 0.5, c + 0.5, 0.06, 0.1, 20.14, 20.2, WHITE, skip="B")                               # window sill
zd = F_W.grade(19.5)
F_W.box(facW, 19.0, 20.0, 0.06, 0.1, zd - 0.05, zd + 2.2, DOOR, skip="B")                                  # door
F_W.box(facW, e0 - 0.3, e1 + 0.3, 0.0, 0.3, Z_BEAM0, Z_BEAM1 - 0.15, WHITE, skip="B")                       # header
F_W.box(facW, e0 - 0.5, e1 + 0.5, 0.0, 0.35, Z_BEAM1 - 0.15, Z_BEAM1 + 0.05, WHITE, skip="B")              # fascia band
# L1 opening (south) under screen B, with bollards
o0, o1 = 4.1, 10.2
zg = min(F_W.grade(o0), F_W.grade(o1))
F_W.quad(grille, o0, o1, 0.012, zg - 0.1, Z_BEAM0, VOID)
F_W.box(facW, o0 - 0.2, o1 + 0.2, 0.0, 0.12, Z_BEAM0, Z_BEAM1, CONC, skip="B")
for k in range(4):
    a = o0 + 0.5 + (o1 - o0 - 1.0) * k / 3
    F_W.box(facW, a - 0.1, a + 0.1, 0.5, 0.7, zg, zg + 1.0, YELLOW, skip="D")
# SW corner block: white door + small grilled window at grade
zg = F_W.grade(-2.7)
F_W.box(facW, -3.2, -2.2, 0.0, 0.05, zg, zg + 2.2, WHITE, skip="B")
F_W.box(facW, -3.35, -2.05, 0.0, 0.1, zg + 2.2, zg + 2.4, STONE, skip="B")
F_W.quad(grille, 0.2, 1.0, 0.01, zg + 1.2, zg + 2.0, VOID)
for k in range(1, 4):
    x = 0.2 + 0.8 * k / 4
    F_W.box(grille, x - 0.02, x + 0.02, 0.0, 0.05, zg + 1.2, zg + 2.0, GREEN, skip="BDT")

# =====================================================================================================
# EAST FACE (Beeler St): two white-framed upper screens, a lower L1 screen at the north end, SE corner doors
# =====================================================================================================
# both screens run from level 1 (~19.3) to the frieze: 4 columns of large panes, a white transom at ~22.0, and a narrow
# dark full-height slot between them (Google 3D h286; review defect 6)
# (the north one is two stacked: the upper screen from the sill, and the open level-1 grille of the entrance hall below)
E_SCR = [(17.3, 27.5, Z_SILL1), (4.1, 14.3, 19.3)]
print("EAST_GRADES", [round(F_E.grade(s), 2) for s in (4.1, 9.0, 14.6, 17.3, 22.0, 27.5)])
for s0, s1, Z_E0 in E_SCR:
    screen(F_E, s0, s1, Z_E0, Z_SCR1, cols=4, rows=4 if Z_E0 < 20 else 3, frame=WHITE)
    if Z_E0 < 20:
        F_E.box(facE, s0, s1, 0.0, 0.16, 21.92, 22.12, WHITE, skip="B")                   # transom
    F_E.box(facE, s0 - 0.1, s1 + 0.1, 0.0, 0.1, Z_E0 - 0.18, Z_E0, STONE)
    F_E.box(facE, s0 - 0.1, s1 + 0.1, 0.0, 0.04, Z_FRZ0, Z_FRZ1, WHITE, skip="BD")
screen(F_E, 14.6, 15.8, 19.3, 27.0, cols=1, rows=12, frame=WHITE)                          # the slot
for s, h in ((V_N_E - 0.75, 0.6), (16.55, 0.6), (14.45, 0.15), (4.1 - 0.75, 0.6)):
    F_E.box(facE, s - h, s + h, 0.0, 0.2, F_E.grade(s) - 0.3, Z_CAP0, BRICK, skip="BD")
    F_E.box(facE, s - h - 0.1, s + h + 0.1, 0.0, 0.3, Z_CAP0, Z_CAP1, STONE)
zg = F_E.grade(-1.0)
F_E.box(facE, 0.5, 1.5, 0.0, 0.05, F_E.grade(1.0), F_E.grade(1.0) + 2.2, WHITE, skip="B")     # white service door
F_E.box(facE, -3.5, -2.5, 0.0, 0.05, F_E.grade(-3.0), F_E.grade(-3.0) + 2.2, DOOR, skip="B")  # dark steel door
for s in (1.0, -3.0):
    z = F_E.grade(s) + 2.2
    F_E.box(facE, s - 0.65, s + 0.65, 0.0, 0.1, z, z + 0.2, STONE, skip="B")
F_E.quad(grille, -1.5, -0.5, 0.01, 23.6, 24.6, VOID)
for k in range(1, 4):
    x = -1.5 + 1.0 * k / 4
    F_E.box(grille, x - 0.02, x + 0.02, 0.0, 0.05, 23.6, 24.6, GREEN, skip="BDT")


# =====================================================================================================
# SOUTH FACES of the end blocks (lawn / track side): piers on the Forbes rhythm, grey L1 panels with vents,
# small grilled openings at L2, open slots with pipe rails at L3
# =====================================================================================================
def south(face, pils):
    edges = [face.s0] + sorted(pils) + [face.s1]
    for a in pils:
        face.box(facS, a - 0.5, a + 0.5, 0.0, 0.25, face.grade(a) - 0.3, Z_PARAPET - 0.1, BRICK, skip="BD")
        face.box(facS, a - 0.58, a + 0.58, 0.0, 0.33, Z_PARAPET - 0.1, Z_PARAPET + 0.05, STONE, skip="B")
    for a0, a1 in zip(edges, edges[1:]):
        b0 = a0 + (0.5 if a0 in pils else 0.0)
        b1 = a1 - (0.5 if a1 in pils else 0.0)
        if b1 - b0 < 1.8:
            continue
        mid = (b0 + b1) / 2
        zg = face.grade(mid)
        face.box(facS, b0 + 0.25, b1 - 0.25, 0.0, 0.05, zg - 0.1, zg + 2.6, DOOR, skip="B")   # grey L1 panel
        for k in range(1, 6):
            z = zg + 2.6 * k / 6
            face.box(facS, b0 + 0.3, b1 - 0.3, 0.05, 0.09, z - 0.02, z + 0.02, DOOR, skip="BD")
        face.quad(grille, mid - 0.6, mid + 0.6, 0.01, zg + 2.9, zg + 3.4, VOID)                 # vent
        face.box(facS, mid - 0.7, mid + 0.7, 0.0, 0.08, zg + 2.78, zg + 2.9, STONE, skip="B")
        face.quad(grille, mid - 0.5, mid + 0.5, 0.01, 22.4, 23.4, VOID)                         # L2 opening
        for k in range(1, 4):
            x = mid - 0.5 + k / 4
            face.box(grille, x - 0.02, x + 0.02, 0.0, 0.05, 22.4, 23.4, GREEN, skip="BDT")
        face.box(facS, mid - 0.6, mid + 0.6, 0.0, 0.08, 22.28, 22.4, STONE, skip="B")
        face.quad(grille, b0 + 0.2, b1 - 0.2, 0.01, 25.35, 26.95, VOID)                         # L3 open slot
        face.box(facS, b0 + 0.1, b1 - 0.1, 0.0, 0.1, 25.23, 25.35, STONE, skip="B")
        rail_line(rails, [face.P(b0 + 0.2, 0.06, 25.35), face.P(b1 - 0.2, 0.06, 25.35)], h=1.05, spacing=9.0)


south(F_SW, PIL_NW)
south(F_SE, PIL_NE)

# =====================================================================================================
# STAIR TOWERS: grille-screened stair window on the field side, doors at grade, roof doors onto the deck, coping
# =====================================================================================================
for face, (w0, w1), (d0, d1), dmat in ((F_TWS, (-6.2, -3.4), (-1.9, -0.9), WHITE), (F_TES, (103.4, 106.2), (100.9, 101.9), DOOR)):
    screen(face, w0, w1, 21.0, 30.6, cols=2, rows=12, slab=False)
    face.box(towers, w0 - 0.1, w1 + 0.1, 0.0, 0.1, 20.85, 21.0, STONE)
    zg = face.grade((d0 + d1) / 2)
    face.box(towers, d0, d1, 0.0, 0.05, zg - 0.05, zg + 2.2, dmat, skip="B")
    face.box(towers, d0 - 0.15, d1 + 0.15, 0.0, 0.1, zg + 2.2, zg + 2.4, STONE, skip="B")
    face.box(towers, d0 - 0.4, d1 + 0.4, 0.0, 1.5, zg - 0.3, zg + 0.02, CONC, skip="BD")     # landing
W_DOOR_SIGN = (-1.85, -0.95)
for face, dc in ((F_TWN, -4.5), (F_TEN, 104.8)):
    zd = deck_at(dc, face.c + 1.0) or 27.5
    face.box(towers, dc - 0.5, dc + 0.5, 0.0, 0.05, zd, zd + 2.2, DOOR, skip="B")
    face.box(towers, dc - 0.65, dc + 0.65, 0.0, 0.1, zd + 2.2, zd + 2.4, STONE, skip="B")
    face.quad(grille, dc + 1.3, dc + 2.5, 0.01, zd + 1.0, zd + 2.2, VOID)
for (u0, u1, v0, v1) in (TOWER_W, TOWER_E):
    t = 0.08
    for (a0, a1, b0, b1) in ((u0 - t, u1 + t, v0 - t, v0 + 0.3), (u0 - t, u1 + t, v1 - 0.3, v1 + t),
                             (u0 - t, u0 + 0.3, v0 + 0.3, v1 - 0.3), (u1 - 0.3, u1 + t, v0 + 0.3, v1 - 0.3)):
        towers.gbox(a0, a1, b0, b1, Z_TOWER - 0.3, Z_TOWER + 0.12, STONE)    # coping parapet ring

# =====================================================================================================
# PARAPETS: cast-stone coping + galvanised two-rail pipe rail on every outer parapet (none on the stadium edge)
# =====================================================================================================
for name, (u0, u1, v0, v1) in PARAPETS.items():
    roofs.gbox(u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, Z_PARAPET - 0.1, Z_PARAPET + 0.02, STONE, skip="D")
    if u1 - u0 > v1 - v0:
        vc = (v0 + v1) / 2
        pts = [(*G(u0 + 0.15, vc), Z_PARAPET), (*G(u1 - 0.15, vc), Z_PARAPET)]
    else:
        uc = (u0 + u1) / 2
        pts = [(*G(uc, v0 + 0.15), Z_PARAPET), (*G(uc, v1 - 0.15), Z_PARAPET)]
    if (Vector(pts[1]) - Vector(pts[0])).length > 1.0:
        rail_line(rails, pts, h=1.0, spacing=2.4)

# =====================================================================================================
# ROOF DECK: light poles (lidar_probe.py poles), stall striping, pole bases
# =====================================================================================================
POLES_N = [(-33.9, V_N_W - 1.1), (-10.4, V_N_W - 1.1)] + [(u, V_N_M - 1.0) for u in (15.3, 38.7, 61.8, 85.3)] \
    + [(111.1, V_N_E - 1.1), (134.4, V_N_E - 1.1)]
POLES_C = [(u, 14.85) for u in (-18.4, 7.5, 31.1, 69.8, 93.1, 118.9)]
POLES_S = [(-33.8, -3.5)] + [(u, 0.3) for u in (15.3, 38.7, 62.1, 85.4)] + [(141.7 - 0.8, 8.4)]
Z_HEAD = 32.45
for (u, v), two in [(p, False) for p in POLES_N + POLES_S] + [(p, True) for p in POLES_C]:
    zd = deck_at(u, v)
    if zd is None:
        continue
    x, y = G(u, v)
    roofs.gbox(u - 0.3, u + 0.3, v - 0.3, v + 0.3, zd - 0.1, zd + 0.6, CONC)                # concrete pier
    roofd.beam((x, y, zd + 0.6), (x, y, Z_HEAD - 0.1), 0.18, 0.18, GALV)
    if two:
        for s in (-1, 1):
            hx, hy = G(u + s * 0.8, v)
            roofd.beam((x, y, Z_HEAD - 0.1), (hx, hy, Z_HEAD - 0.1), 0.08, 0.08, GALV)
            roofd.gbox(u + s * 0.8 - 0.3, u + s * 0.8 + 0.3, v - 0.18, v + 0.18, Z_HEAD - 0.2, Z_HEAD, GALV)
    else:
        din = -1 if v > 20 else 1                                           # head leans over the deck
        roofd.gbox(u - 0.18, u + 0.18, v + din * 0.05, v + din * 0.65, Z_HEAD - 0.2, Z_HEAD, GALV)

# stall striping: the dividers of the roof-deck stalls, the same layout the parked cars stand in. data/parking.json
# (the garage's `deck` rows, measured on imagery) -> pipeline/build_parking.py -> ../roof_stalls.json (frame G);
# draped on the deck here (yellow, review 4). Re-run this script and re-export after build_parking.py rewrites it.
STALLS = json.load(open(ROOT + f"/blender/reference/{SLUG}/roof_stalls.json"))
HW = STALLS["width"] / 2
n_stripes = 0
for (u0, v0), (u1, v1) in STALLS["lines"]:
    du, dv = u1 - u0, v1 - v0
    ln = math.hypot(du, dv)
    nu, nv = -dv / ln * HW, du / ln * HW                     # half the line width, to the left of the line
    ts = [i / 4 for i in range(5)]                            # a point every quarter (rows are 4.6-6.9 m long)
    pts = [(u0 + du * t, v0 + dv * t) for t in ts]
    zs = [deck_at(u, v) for u, v in pts]
    if any(z is None or z > 27.85 for z in zs):
        continue
    L = [(*G(u + nu, v + nv), z + 0.025) for (u, v), z in zip(pts, zs)]
    R = [(*G(u - nu, v - nv), z + 0.025) for (u, v), z in zip(pts, zs)]
    for i in range(len(pts) - 1):
        roofd.poly([L[i], R[i], R[i + 1], L[i + 1]], YELLOW, (0, 0, 1))
    n_stripes += 1
print("STRIPES", n_stripes, "of", len(STALLS["lines"]))

# =====================================================================================================
# RAMP LOW END: the ramp runs on under the roof slab into level 3 (massing M_Recess_*; review defect 1)
# =====================================================================================================
F_REC_FRONT = Face("u", RAMP_U0, 1, REC_V0, REC_V1)
F_REC_BACK = Face("u", REC_U0, 1, REC_V0, REC_V1)
F_REC_S = Face("v", REC_V0, 1, REC_U0, RAMP_U0)
F_REC_N = Face("v", REC_V1, -1, REC_U0, RAMP_U0)
z_fl = ramp_z(RAMP_U0, REC_V1)                                  # lowest floor point (v 13.8)
F_REC_BACK.quad(grille, REC_V0, REC_V1, 0.01, z_fl - 0.05, Z_SOFFIT, VOID)          # dark level 3 beyond
for f in (F_REC_S, F_REC_N):                                                         # concrete side walls
    f.quad(grille, REC_U0, RAMP_U0, 0.01, z_fl - 0.05, Z_SOFFIT, CONC)
zt = deck_at(RAMP_U0 - 0.6, 7.0) or 27.4
F_REC_FRONT.quad(grille, REC_V0, REC_V1, 0.01, Z_SOFFIT - 0.3, zt, CONC)            # slab edge / spandrel
facN_rec = MB()
F_REC_FRONT.box(facN_rec, REC_V0, REC_V1, -0.3, 0.0, Z_SOFFIT - 0.3, Z_SOFFIT + 0.05, CONC, skip="")   # soffit lip
for vc in (4.8, 9.3):                                                                 # columns
    zf = ramp_z(RAMP_U0, vc)
    F_REC_BACK.box(facN_rec, vc - 0.3, vc + 0.3, 1.7, 2.3, zf - 0.1, Z_SOFFIT + 0.05, CONC, skip="")

# ------------------------------------------------------------------ objects
facN_rec.obj("F_Ramp_recess", "ROOFS")
facN.obj("F_Forbes_pilasters_sills", "FACADE_N")
facW.obj("F_West_entrance_piers", "FACADE_W")
facE.obj("F_East_piers_doors", "FACADE_E")
facS.obj("F_South_piers_panels", "FACADE_S")
towers.obj("F_Towers_doors_coping", "TOWERS")
roofs.obj("F_Roof_coping_pole_bases", "ROOFS")
grille.obj("F_Grilles_openings_detail", "GRILLE_DETAIL", collide=False)
rails.obj("F_Rails_detail", "RAIL_DETAIL", collide=False)
roofd.obj("F_Roof_poles_striping_detail", "ROOF_DETAIL", collide=False)


# signs: flat panels with the real wording (src/render/text.ts draws it on the largest outward face)
def sign(name, face, a0, a1, d, z0, z1, text, m, cname):
    mb = MB()
    face.box(mb, a0, a1, d, d + 0.04, z0, z1, m, skip="")
    ob = mb.obj(name, cname, collide=False)
    ob["text"] = text
    return ob


# (no "P" sign on the west pier: that was a Google Maps place marker, review defect 3)
sign("SIGN_1", F_W, 19.15, 19.85, 0.1, F_W.grade(19.5) + 2.3, F_W.grade(19.5) + 2.6, "(door sign)", DOOR, "FACADE_W")
# the three boards under the entrance lintels: white panel, the wording between two symbols (drawn in entry_board)
for _n, (_a, _b, _c), _t in (("SIGN_2", ENT[2], "DO NOT ENTER"), ("SIGN_4", ENT[1], "DO NOT ENTER"),
                             ("SIGN_5", ENT[0], "ENTRANCE")):
    sign(_n, F_NE, _c - 1.05, _c + 1.05, BOARD_D, Z_BOARD0, Z_BOARD1, _t, WHITE, "FACADE_N")
# red door signs on the W stair tower's field door (Street View Jun 2013, illegible): a note, not drawn
sign("SIGN_3", F_TWS, W_DOOR_SIGN[0] + 0.1, W_DOOR_SIGN[1] - 0.1, 0.05, F_TWS.grade(-1.4) + 1.3,
     F_TWS.grade(-1.4) + 1.7, "(door signs)", SRED, "TOWERS")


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

# ------------------------------------------------------------------ report, verify (masked reference), save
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
for _n in ("MAT_SignBlue",):
    _m = bpy.data.materials.get(_n)
    if _m is not None and _m.users == 0:
        bpy.data.materials.remove(_m)
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref_masked.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

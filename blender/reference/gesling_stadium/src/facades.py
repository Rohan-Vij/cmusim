# Gesling Stadium (OSM way/220799870, building=stadium) facades, seating and stadium detail for CMU Sim. Re-runnable:
#   blender -b blender/gesling_stadium.blend --python blender/reference/gesling_stadium/src/facades.py
# 1. re-execs massing.py (rebuilds GESLING_STADIUM_MASSING; no verify / save; the facade pass turned the smooth rake
#    into stepped concrete terraces (16 rows since the export pass) and cut the 4 vomitory trenches there), 2. rebuilds every other child collection
#    of GESLING_STADIUM, 3. box UVs, 4. lidar check against ref_masked.json (the garage-masked reference), save.
#
# Imagery (reference only, nothing saved; NOTES.md "Facades"):
#   Street View photosphere Jul 2015 on the south track (40.44278, -79.94031), headings ~45 and ~315: grey aluminium
#     bench rows on concrete terraces, aisle stairs with a dark vomitory mouth in the lower rows at each aisle, a low
#     front wall over the grass bank; the tan precast back wall (garage parapet) with pilasters ~3 m apart and a cap;
#     4 light masts standing in it; the press box = tan side piers and fascia, two bands of 7 lites in white frames with
#     a white name band "GESLING STADIUM" between them, a tan base down to the seats, a grey metal low gable roof and a
#     thin flagpole at its west side; the east scoreboard = maroon cabinet with a white "Carnegie Mellon" script header
#     over a dark display; white goal posts.
#   Google 3D obliques (massing pass): goal posts on the end lines; 8 stadium masts.
# Export pass (fixes after REVIEW.md): 16 rows at the lidar 0.61 m pitch, solid tan press-box pylons, tan press-box back
#   with a deck door, 4 bank stairs (ends + centre aisles), 8 lites per press-box band, tan garage side of the parapet,
#   the campus gateway (GESLING_STADIUM_GATE). Review evidence: Google 3D h16 close / h187, Street View Jun 2013.
# Frame G (massing.py): u along the stands (ESE), v across (v = 0 garage edge, v < 0 toward the field).
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "gesling_stadium", "GESLING_STADIUM"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G = MS["G"]
ROW_V, ROW_Z, ROW_D, N_ROWS = MS["ROW_V"], MS["ROW_Z"], MS["ROW_D"], MS["N_ROWS"]
VOM_C, VOM_W, VOM_ROW, Z_VOM = MS["VOM_C"], MS["VOM_W"], MS["VOM_ROW"], MS["Z_VOM"]
V_FRONT, V_ROW1, Z_AISLE_F = MS["V_FRONT"], MS["V_ROW1"], MS["Z_AISLE_F"]
V_RAKE_TOP, Z_AISLE_T, V_WALL, Z_WALL, V_DECK = MS["V_RAKE_TOP"], MS["Z_AISLE_T"], MS["V_WALL"], MS["Z_WALL"], MS["V_DECK"]
U0, U1 = MS["U0"], MS["U1"]
PB_U0, PB_U1, PB_FRONT = MS["PB_U0"], MS["PB_U1"], MS["PB_FRONT"]
CG, SG, AXIS = MS["CG"], MS["SG"], MS["AXIS"]
VHAT = Vector((-SG, CG, 0.0))                       # +v in world (toward the garage)
UHAT = Vector((CG, SG, 0.0))                        # +u in world


def nose(v):
    """terrace nosing line (tread tops at their front edges)"""
    return MS["rake"](v) - 0.03


site = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref_site.json"))
_d = site["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzG(u, v):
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


CONC, GALV, DARK, ROOFM = "MAT_Concrete", "MAT_SteelGalv", "MAT_DarkPanel", "MAT_MetalRoof"   # from massing.py
TAN, WHITE, VOID, LAMP = "MAT_PrecastTan", "MAT_WhiteMetal", "MAT_Void", "MAT_Floodlight"
RED, GOAL, DOOR = "MAT_ScoreboardRed", "MAT_WhiteSteel", "MAT_MetalPanelDark"
mat(TAN, (0.74, 0.66, 0.50), 0.85)                     # tan precast: back wall / garage parapet, press box (Street View 2015)
mat(WHITE, (0.88, 0.88, 0.86), 0.45, 0.3)              # press box window frames + name band (shared value)
mat(VOID, (0.035, 0.035, 0.04), 0.9)                   # vomitory tunnel mouths (shared value)
mat(LAMP, (0.80, 0.81, 0.80), 0.3, 0.2)                # floodlight housings / lenses on the mast heads
mat(RED, (0.48, 0.09, 0.11), 0.6)                      # maroon scoreboard cabinet frame (Street View 2015)
mat(GOAL, (0.86, 0.86, 0.84), 0.4, 0.1)                # white goal posts (shared value)
mat(DOOR, (0.30, 0.31, 0.32), 0.5, 0.3)                # steel doors to the concourse (shared value)
BRICK, STONE, GREEN = "MAT_BuffBrick", "MAT_CastStone", "MAT_DoorGreen"
mat(BRICK, (0.80, 0.72, 0.56), 0.85)                   # tan brick gateway piers (shared name + value: West Wing, Baker)
mat(STONE, (0.80, 0.77, 0.69), 0.85)                   # cast-stone pier caps / copings (shared value)
mat(GREEN, (0.12, 0.24, 0.19), 0.5)                    # green steel gate (shared value)
assert all(n in bpy.data.materials for n in (CONC, GALV, DARK, ROOFM))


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

    def gslope(s, u0, u1, v0, v1, z0, ztop_v0, ztop_v1, m):
        """box over u0..u1 x v0..v1 from z0 up to a top sloping along v"""
        R = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
        T = [ztop_v0, ztop_v0, ztop_v1, ztop_v1]
        s.hexa([(*p, z0) for p in R] + [(*p, t) for p, t in zip(R, T)], m)

    def wbox(s, c, ax_deg, L, D, z0, z1, m):
        a = math.radians(ax_deg)
        ax, ay = math.cos(a), math.sin(a)
        nx, ny = -ay, ax
        cx, cy = c
        R = [(cx - ax * L / 2 - nx * D / 2, cy - ay * L / 2 - ny * D / 2), (cx + ax * L / 2 - nx * D / 2, cy + ay * L / 2 - ny * D / 2),
             (cx + ax * L / 2 + nx * D / 2, cy + ay * L / 2 + ny * D / 2), (cx - ax * L / 2 + nx * D / 2, cy - ay * L / 2 + ny * D / 2)]
        s.hexa([(*p, z0) for p in R] + [(*p, z1) for p in R], m)

    def beam(s, p0, p1, w, h, m):
        """square-ish bar from p0 to p1 (3D), width w (horizontal), height h"""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        if d.length < 1e-4:
            return
        d.normalize()
        z = Vector((0, 0, 1))
        sd = z.cross(d)
        if sd.length < 1e-4:                         # vertical bar
            sd = Vector((1, 0, 0))
        sd.normalize()
        up = d.cross(sd)
        up.normalize()
        Q = []
        for hh in (-h / 2, h / 2):
            for (a, b) in ((p0, -1), (p1, -1), (p1, 1), (p0, 1)):
                Q.append(a + sd * (b * w / 2) + up * hh)
        s.hexa(Q, m)

    def post(s, x, y, z0, z1, w, m):
        s.beam((x, y, z0), (x, y, z1), w, w, m)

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


def rail_line(mb, pts, h=1.0, pipe=0.05, spacing=2.0, mid=True):
    """pipe guard rail along a polyline of ground points (x, y, z): top rail at +h, mid rail, posts every ~spacing"""
    for a, b in zip(pts, pts[1:]):
        A, B = Vector(a), Vector(b)
        mb.beam(A + Vector((0, 0, h)), B + Vector((0, 0, h)), pipe, pipe, GALV)
        if mid:
            mb.beam(A + Vector((0, 0, h * 0.5)), B + Vector((0, 0, h * 0.5)), pipe * 0.8, pipe * 0.8, GALV)
        n = max(1, int(round((B - A).length / spacing)))
        for k in range(n + (1 if b is pts[-1] else 0)):
            P = A + (B - A) * (k / n)
            mb.post(P.x, P.y, P.z - 0.05, P.z + h, pipe, GALV)


def Gp(u, v, z):
    return (*G(u, v), z)


# =====================================================================================================
# SEATING: aluminium bench rows on the terraces (detail: no collision), aisle steps, vomitories
# =====================================================================================================
seat = MB()
aisle = MB()
rails = MB()
AISLE_FL = 1.1           # flanking stairs beside each vomitory in rows 0-2 (lidar: no bench returns at u c-2.2..c-1.0 and
                         # c+0.75..c+1.75 in v -11.6..-9.6, residual -0.1 against +0.05 on the benches)
CHEEK = 0.2
RISER = ROW_Z[1] - ROW_Z[0]                         # 0.30 m
PYL_U0, PYL_U1, PYL_FRONT = 42.3, 58.2, -5.0         # press-box pylons (massing.py M_PressBox_PylonW/E)


def gaps_for_row(k):
    g = []
    for c in VOM_C:
        if k < VOM_ROW:
            g.append((c - VOM_W / 2 - CHEEK - AISLE_FL, c + VOM_W / 2 + CHEEK + AISLE_FL))
        else:
            g.append((c - VOM_W / 2, c + VOM_W / 2))
    vb1 = ROW_V[k] + ROW_D - 0.12                      # bench back edge (below)
    if vb1 > PYL_FRONT - 0.05:                          # rows behind the pylon fronts: stop at the pylons
        g.append((PYL_U0 - 0.05, PYL_U1 + 0.05))
    elif vb1 > PB_FRONT - 0.2:                          # rows that would run into the press box skin (front - 0.18)
        g.append((PB_U0 - 0.1, PB_U1 + 0.1))
    return sorted(g)


BENCH_D, BENCH_H, BENCH_T = 0.25, 0.43, 0.05      # plank depth, seat height above the tread, plank thickness
for k in range(N_ROWS):
    vb1 = ROW_V[k] + ROW_D - 0.12                   # bench back edge 0.12 m in front of the next riser
    vb0 = vb1 - BENCH_D
    zt = ROW_Z[k]
    u = U0 + 0.3
    for a, b in gaps_for_row(k) + [(U1 - 0.3, U1 - 0.3)]:
        if a - u > 0.4:
            seat.gbox(u, a, vb0, vb1, zt + BENCH_H - BENCH_T, zt + BENCH_H, GALV)
            n = max(2, int(round((a - u) / 2.4)) + 1)        # bench brackets every ~2.4 m
            for j in range(n):
                uu = u + 0.15 + (a - u - 0.3) * j / (n - 1)
                seat.gbox(uu - 0.03, uu + 0.03, vb0 + 0.05, vb1 - 0.05, zt, zt + BENCH_H - BENCH_T, GALV, skip="D")
        u = max(u, b)

# aisle half-steps (0.2 m) on the back half of every tread: one aisle per vomitory line above the portal (rows 3-11),
# two flanking aisles beside the vomitory in rows 0-2, plus the step up from the front cross-aisle
for c in VOM_C:
    for k in range(N_ROWS):
        if k >= VOM_ROW:
            spans = [(c - VOM_W / 2, c + VOM_W / 2)]
        else:
            spans = [(c - VOM_W / 2 - CHEEK - AISLE_FL, c - VOM_W / 2 - CHEEK), (c + VOM_W / 2 + CHEEK, c + VOM_W / 2 + CHEEK + AISLE_FL)]
        for a, b in spans:
            aisle.gbox(a, b, ROW_V[k] + ROW_D / 2, ROW_V[k] + ROW_D, ROW_Z[k] - 0.1, ROW_Z[k] + RISER / 2, CONC)
            if k == 0:
                aisle.gbox(a, b, V_ROW1 - 0.35, V_ROW1, Z_AISLE_F - 0.1, (Z_AISLE_F + ROW_Z[0]) / 2, CONC)
    # centre handrail up the aisle above the portal
    v0, v1 = ROW_V[VOM_ROW] + 0.6, V_RAKE_TOP - 0.4
    rail_line(rails, [Gp(c, v0, nose(v0)), Gp(c, v1, nose(v1))], h=0.9, spacing=2.4, mid=False)

    # vomitory: cheek walls with rails, dark tunnel mouth, guard rail over the portal
    vp = ROW_V[VOM_ROW]
    zc0, zc1 = Z_AISLE_F + 1.0, ROW_Z[VOM_ROW] + 0.25
    for a, b in ((c - VOM_W / 2 - CHEEK, c - VOM_W / 2), (c + VOM_W / 2, c + VOM_W / 2 + CHEEK)):
        aisle.gslope(a, b, V_ROW1, vp + 0.2, Z_VOM - 0.2, zc0, zc1, CONC)
        m = (a + b) / 2
        rail_line(rails, [Gp(m, V_ROW1 + 0.1, zc0), Gp(m, vp + 0.1, zc1)], h=0.9, spacing=1.5, mid=False)
    aisle.gbox(c - VOM_W / 2, c + VOM_W / 2, vp - 0.03, vp, Z_VOM, ROW_Z[VOM_ROW] - 0.35, VOID)
    rail_line(rails, [Gp(c - VOM_W / 2, vp + 0.12, ROW_Z[VOM_ROW]), Gp(c + VOM_W / 2, vp + 0.12, ROW_Z[VOM_ROW])],
              h=0.95, spacing=1.5)

# ---- front of the stands: low wall + pipe rail along the cross-aisle, bank stairs down to the track
# Google 3D (two altitudes) + Street View Jun 2013 (review defect 3): bank stairs only at both ends and at the two centre
# aisles; the front wall and its rail run on across u 21.25 and 79.6
STAIRS_U = [2.2, VOM_C[1], VOM_C[2], U1 - 2.2]
STAIR_W = 1.8
front = MB()
u = U0
for a, b in [(s - STAIR_W / 2, s + STAIR_W / 2) for s in STAIRS_U] + [(U1, U1)]:
    if a - u > 0.05:
        front.gbox(u, a, V_FRONT, V_FRONT + 0.2, Z_AISLE_F, Z_AISLE_F + 0.45, CONC, skip="D")   # on the cross-aisle
        rail_line(rails, [Gp(u + 0.1, V_FRONT + 0.1, Z_AISLE_F + 0.45), Gp(a - 0.1, V_FRONT + 0.1, Z_AISLE_F + 0.45)],
                  h=0.6, spacing=2.4, mid=False)
    u = max(u, b)
N_STEP, TREAD = 15, 0.40
for s in STAIRS_U:
    a, b = s - STAIR_W / 2, s + STAIR_W / 2
    v_end = V_FRONT - N_STEP * TREAD
    z_end = min(gzG(a, v_end - 0.3), gzG(b, v_end - 0.3), gzG(s, v_end - 0.3))
    dz = (Z_AISLE_F - z_end) / N_STEP
    for i in range(N_STEP):
        vh, vl = V_FRONT - i * TREAD, V_FRONT - (i + 1) * TREAD
        zt = Z_AISLE_F - (i + 1) * dz + 0.01
        zb = min(gzG(a, vl), gzG(b, vl), gzG(s, vl)) - 0.4
        front.gbox(a, b, vl, vh, min(zb, zt - 0.2), zt, CONC)
    for x in (a + 0.06, b - 0.06):
        rail_line(rails, [Gp(x, V_FRONT - 0.2, Z_AISLE_F - dz * 0.5), Gp(x, v_end + 0.2, z_end + dz * 0.5)],
                  h=0.9, spacing=2.0, mid=False)

# ---- end walls: guard rails along the stepped ends, steel doors into the concourse (way/506453538 runs under the
# stands at v -6.1 (W) .. -5.7 (E); the massing pass saw a steel door in the W end wall on Street View 2013)
ends = MB()
for ue, out in ((U0 + 0.08, -1), (U1 - 0.08, 1)):
    pts = [Gp(ue, V_FRONT + 0.15, Z_AISLE_F), Gp(ue, V_ROW1, Z_AISLE_F), Gp(ue, V_ROW1 + 0.01, nose(V_ROW1)),
           Gp(ue, V_RAKE_TOP, nose(V_RAKE_TOP)), Gp(ue, V_RAKE_TOP + 0.01, Z_AISLE_T), Gp(ue, V_WALL - 0.1, Z_AISLE_T)]
    for p, q in ((pts[0], pts[1]), (pts[2], pts[3]), (pts[4], pts[5])):
        rail_line(rails, [p, q], h=1.07, spacing=2.0)
    uf = U0 - 0.05 if out < 0 else U1
    dv0, dv1 = (-7.3, -6.1) if out < 0 else (-7.0, -5.8)
    zg = gzG(uf + out * 1.0, (dv0 + dv1) / 2)
    ends.gbox(uf, uf + 0.05, dv0, dv1, zg - 0.05, zg + 2.2, DOOR)
    ends.gbox(uf, uf + 0.05, dv0 - 0.15, dv1 + 0.15, zg + 2.2, zg + 2.4, CONC)

# =====================================================================================================
# BACK WALL (garage parapet facing the stands): tan precast skin, pilasters ~3 m apart, cap
# =====================================================================================================
back = MB()
SKIN = 0.04
pb_gap = (PYL_U0, PYL_U1)                           # pylons + press box stand in front of the wall here
for a, b in ((U0, pb_gap[0]), (pb_gap[1], U1)):
    back.gbox(a, b, V_WALL - SKIN, V_WALL, Z_AISLE_T - 0.05, Z_WALL - 0.22, TAN)
    n = int((b - a) / 3.0)
    for j in range(n):
        uc = a + (b - a) * (j + 0.5) / n
        back.gbox(uc - 0.22, uc + 0.22, V_WALL - 0.22, V_WALL - SKIN, Z_AISLE_T - 0.05, Z_WALL - 0.22, TAN, skip="D")
back.gbox(U0, U1, V_WALL - 0.12, V_DECK + 0.04, Z_WALL - 0.22, Z_WALL + 0.03, TAN)       # cap (dark line in SV)
# garage side of the parapet (review defect 8): tan skin from below the deck top (hidden in M_DeckStrip_*) to the cap
back.gbox(U0, 55.0, V_DECK, V_DECK + SKIN, 27.5, Z_WALL - 0.22, TAN, skip="D")
back.gbox(55.0, U1, V_DECK, V_DECK + SKIN, 24.4, Z_WALL - 0.22, TAN, skip="D")

# =====================================================================================================
# PRESS BOX: tan base, side piers and fascia; two bands of 7 lites in white frames; white name band
# levels from the 2015 photosphere scaled to the lidar box (21.6 at the seats .. 30.6 under the eaves)
# =====================================================================================================
pb = MB()
pbd = MB()
F = PB_FRONT
Z_PB_BASE, Z_L0, Z_L1, Z_B0, Z_B1, Z_U0, Z_U1, Z_FASC = 21.0, 23.45, 25.55, 25.75, 26.65, 26.85, 28.95, 30.6
PIER = 0.8
G0, G1 = PB_U0 + PIER, PB_U1 - PIER                 # glazed width 9.9 m, 7 lites of 1.41 m
D = 0.16                                            # skin depth: the glass (massing face) sits 0.16 m back
pb.gbox(PB_U0 - 0.05, PB_U1 + 0.05, F - D, F, Z_PB_BASE, Z_L0 - 0.15, TAN)            # base
pb.gbox(PB_U0 - 0.05, G0, F - D, F, Z_L0 - 0.15, Z_FASC, TAN)                         # piers
pb.gbox(G1, PB_U1 + 0.05, F - D, F, Z_L0 - 0.15, Z_FASC, TAN)
pb.gbox(G0, G1, F - D, F, Z_U1 + 0.15, Z_FASC, TAN)                                   # fascia
pb.gbox(G0, G1, F - D - 0.02, F, Z_L0 - 0.15, Z_L0, WHITE)                            # sill band
pb.gbox(G0, G1, F - D - 0.02, F, Z_L1, Z_U0, WHITE)                                   # name band (+ frames)
pb.gbox(G0, G1, F - D - 0.02, F, Z_U1, Z_U1 + 0.15, WHITE)                            # head band
for z0, z1 in ((Z_L0, Z_L1), (Z_U0, Z_U1)):
    for j in range(9):                              # 8 lites per band (Google 3D: 7 intermediate mullions)
        uu = G0 + (G1 - G0) * j / 8
        pbd.gbox(uu - 0.05, uu + 0.05, F - 0.1, F, z0, z1, WHITE)
pbd.gbox(G0, G1, F - 0.1, F, Z_U1 - 0.55, Z_U1 - 0.49, WHITE)                         # upper transom
# sides (were glass in the massing): tan panels
for uu, sgn in ((PB_U0, -1), (PB_U1, 1)):
    a, b = (uu - 0.05, uu) if sgn < 0 else (uu, uu + 0.05)
    pb.gbox(a, b, F - 0.05, V_DECK, Z_PB_BASE, Z_FASC, TAN)
# eave fascia trim + ridge cap on the metal roof
RU0, RU1 = PB_U0 - 0.2, PB_U1 + 0.2
pbd.gbox(RU0, RU1, MS["PB_EAVE_F"] - 0.05, MS["PB_EAVE_F"] + 0.05, MS["PB_EAVE_Z"] - 0.3, MS["PB_EAVE_Z"] + 0.02, WHITE)
pbd.gbox(RU0, RU1, MS["PB_RIDGE_V"] - 0.15, MS["PB_RIDGE_V"] + 0.15, MS["PB_RIDGE_Z"] - 0.06, MS["PB_RIDGE_Z"] + 0.04, ROOFM)
# the flanks are solid tan pylons with flared caps (massing.py M_PressBox_PylonW/E + WingW/E; review defect 1)
# back face toward the garage deck is tan (massing.py) with one steel door at deck level (review defect 4)
pb.gbox(49.5, 50.5, V_DECK + 0.04, V_DECK + 0.07, 27.6, 29.8, DOOR)
# flagpole at the press box's west side (lidar spike u 42.1, v -1.15, top 37.17; thin pole in the 2015 photosphere),
# standing on the west pylon cap's overhang (cap top 31.1)
fx, fy = G(42.1, -1.15)
pbd.post(fx, fy, 31.05, 37.17, 0.1, GALV)
pbd.post(fx, fy, 37.1, 37.25, 0.18, GALV)

# =====================================================================================================
# LIGHT MASTS: floodlight grid (4 x 3 lamps) on the field side of each head
# =====================================================================================================
lamps = MB()
HL, HD, HH = MS["HEAD_L"], MS["HEAD_D"], MS["HEAD_H"]
for heads, toward in ((MS["MASTS_N"], -1), (MS["MASTS_S"], 1)):
    nrm = VHAT * toward
    for (hx, hy), zt in heads:
        for r in range(3):
            zc = zt - 0.35 - r * 0.6
            for cidx in range(4):
                off = (-1.35 + 0.9 * cidx)
                c = Vector((hx, hy, 0)) + UHAT * off + nrm * (HD / 2 + 0.17)
                lamps.wbox((c.x, c.y), AXIS, 0.62, 0.34, zc - 0.24, zc + 0.24, LAMP)
        # back catwalk rail
        cb = Vector((hx, hy, 0)) - nrm * (HD / 2 + 0.45)
        p0, p1 = cb - UHAT * (HL / 2), cb + UHAT * (HL / 2)
        lamps.beam((p0.x, p0.y, zt - HH - 0.1), (p1.x, p1.y, zt - HH - 0.1), 0.6, 0.06, GALV)
        lamps.beam((p0.x, p0.y, zt - HH + 0.95), (p1.x, p1.y, zt - HH + 0.95), 0.05, 0.05, GALV)

# =====================================================================================================
# SCOREBOARD (east end): maroon frame with the "Carnegie Mellon" header over the dark display, facing west
# =====================================================================================================
sb = MB()
SBC, SBA = MS["SB_C"], MS["SB_AX"]
a = math.radians(SBA)
ax_ = Vector((math.cos(a), math.sin(a), 0))
nw = Vector((-ax_.y, ax_.x, 0))                   # west normal of the cabinet
if nw.x > 0:
    nw = -nw
face = Vector((*SBC, 0)) + nw * 0.4


def sbbox(o0, o1, z0, z1, d0, d1, m):
    c = face + ax_ * ((o0 + o1) / 2) + nw * ((d0 + d1) / 2)
    sb.wbox((c.x, c.y), SBA, o1 - o0, d1 - d0, z0, z1, m)


SB_Z0, SB_Z1 = 20.75, 26.85
sbbox(-3.85, 3.85, SB_Z1 - 1.25, SB_Z1 + 0.05, -0.02, 0.06, RED)          # header
sbbox(-3.85, 3.85, SB_Z0 - 0.05, SB_Z0 + 0.75, -0.02, 0.06, RED)          # bottom strip
sbbox(-3.85, -3.55, SB_Z0 + 0.75, SB_Z1 - 1.25, -0.02, 0.06, RED)         # side borders
sbbox(3.55, 3.85, SB_Z0 + 0.75, SB_Z1 - 1.25, -0.02, 0.06, RED)
sb_back = face - nw * 0.8
sb.wbox((sb_back.x, sb_back.y), SBA, 7.7, 0.04, SB_Z0 - 0.05, SB_Z1 + 0.05, RED)   # back skin (maroon cabinet)

# =====================================================================================================
# GOAL POSTS (white, single-post gooseneck goals on the end lines; lidar crossbars z 18.0, 5.6 m, uprights to >= 23.9)
# =====================================================================================================
goals = MB()
FA = math.radians(-15.9)
fhat = Vector((math.cos(FA), math.sin(FA), 0))
phat = Vector((-fhat.y, fhat.x, 0))
for (cx, cy), out in (((391.1, -187.0), -1), ((497.0, -217.2), 1)):
    C = Vector((cx, cy, 0))
    zg = gz(cx, cy)
    zc = 18.0
    L, R = C - phat * 2.82, C + phat * 2.82
    goals.beam((L.x, L.y, zc), (R.x, R.y, zc), 0.12, 0.12, GOAL)
    for P in (L, R):
        goals.post(P.x, P.y, zc - 0.06, 24.0, 0.1, GOAL)
    B = C + fhat * (out * 1.8)
    goals.post(B.x, B.y, zg - 0.3, zc - 0.7, 0.2, GOAL)
    goals.beam((B.x, B.y, zc - 0.7), (C.x, C.y, zc - 0.7), 0.15, 0.15, GOAL)
    goals.post(C.x, C.y, zc - 0.78, zc, 0.15, GOAL)


# =====================================================================================================
# GATEWAY FROM CAMPUS (review defect 5): the stepped entrance from the West Wing / Resnik passage down to the track,
# opposite the press box. Street View Jun 2013 (pano ~ G(49.9, -104.2), heading 20) + Google 3D h187, reference only:
# two square tan-brick piers with cast-stone caps, a green steel gate between them, a maroon plaque on the right (E)
# pier, pipe rails, stairs down to the track. Lidar (ref_site.json): a flat run of returns at 17.86-18.11 over
# u 48.1-51.9, v -102.6..-103.4 (pier caps + gate top), the plaza at DEM 16.85 south of v -103.5, the track at 15.0
# north of v -98.6, and max-DSM ridges 1.0-1.5 m over the bare-earth ramp at u 47.5-49.0 / 51.0-53.0 between them
# (brick cheek walls) with a low channel at u 49.5-50.5 (the stair). Stair = 12 risers in two flights with a landing.
# =====================================================================================================
gate = MB()
gated = MB()
GU, GV = 50.15, -103.0                 # gate centre (u), gate line (v)
PIER_W, OPEN_W = 1.3, 2.5
Z_PLAZA = 16.85
V_HEAD = GV + PIER_W / 2               # -102.35: pier front faces = stair head
V_FOOT = -98.6
z_foot = gzG(GU, V_FOOT + 0.3)
piers = ((GU - OPEN_W / 2 - PIER_W, GU - OPEN_W / 2), (GU + OPEN_W / 2, GU + OPEN_W / 2 + PIER_W))


def dem_min(u0, u1, v0, v1):
    return min(gzG(u, v) for u in (u0, (u0 + u1) / 2, u1) for v in (v0, (v0 + v1) / 2, v1))


def slope_slab(mb, u0, u1, v0, v1, zt0, zt1, zb0, zb1, m):
    """box over u0..u1 x v0..v1 with top and bottom both sloping along v (zt0/zb0 at v0, zt1/zb1 at v1)"""
    R = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
    mb.hexa([(*R[0], zb0), (*R[1], zb0), (*R[2], zb1), (*R[3], zb1),
             (*R[0], zt0), (*R[1], zt0), (*R[2], zt1), (*R[3], zt1)], m)


Z_PIER, Z_CAP = 17.92, 18.12
for a, b in piers:
    gate.gbox(a, b, GV - PIER_W / 2, GV + PIER_W / 2, dem_min(a, b, GV - 0.65, GV + 0.65) - 0.3, Z_PIER, BRICK)
    gate.gbox(a - 0.06, b + 0.06, GV - PIER_W / 2 - 0.06, GV + PIER_W / 2 + 0.06, Z_PIER, Z_CAP, STONE)
    # brick cheek walls down the bank beside the stair, cast-stone coping, top 0.9 m over the stair line
    zt0, zt1 = Z_PLAZA + 0.75, z_foot + 0.9
    slope_slab(gate, a, b, V_HEAD, V_FOOT, zt0, zt1, dem_min(a, b, V_HEAD, V_HEAD + 1) - 0.4, z_foot - 0.4, BRICK)
    slope_slab(gate, a - 0.04, b + 0.04, V_HEAD, V_FOOT + 0.04, zt0 + 0.1, zt1 + 0.1, zt0, zt1, STONE)
# plaza landing behind the gate (the bare-earth ramp starts at the gate line) and the stair: 12 risers of ~0.15 m,
# 0.28 m treads, a 0.95 m landing after riser 6
s0, s1 = GU - OPEN_W / 2, GU + OPEN_W / 2
gate.gbox(s0, s1, GV - 1.0, V_HEAD, dem_min(s0, s1, GV - 1.0, V_HEAD) - 0.3, Z_PLAZA, CONC)
N_R, T_R = 12, 0.28
L_LAND = (V_FOOT - V_HEAD) - (N_R - 2) * T_R
dz = (Z_PLAZA - z_foot) / N_R
v = V_HEAD
for i in range(1, N_R):
    d = L_LAND if i == N_R // 2 else T_R
    zt = Z_PLAZA - i * dz
    gate.gbox(s0, s1, v, v + d, dem_min(s0, s1, v, v + d) - 0.3, zt, CONC)
    v += d
# galvanised centre handrail and a rail on each cheek-wall coping
rail_line(gated, [Gp(GU, V_HEAD + 0.15, Z_PLAZA), Gp(GU, V_FOOT - 0.15, z_foot)], h=0.9, spacing=1.8, mid=False)
# green steel gate: two leaves between the piers (top rail at the lidar 17.9), pickets every ~0.12 m
gz0, gz1 = Z_PLAZA + 0.1, 17.9
for a, b in ((s0, GU - 0.02), (GU + 0.02, s1)):
    gated.gbox(a, b, GV - 0.03, GV + 0.03, gz1 - 0.06, gz1, GREEN)
    gated.gbox(a, b, GV - 0.03, GV + 0.03, gz0, gz0 + 0.06, GREEN)
    for x in (a, b - 0.05):
        gated.gbox(x, x + 0.05, GV - 0.03, GV + 0.03, gz0, gz1, GREEN)
    n = int((b - a) / 0.12)
    for j in range(1, n):
        x = a + (b - a) * j / n
        gated.gbox(x - 0.01, x + 0.01, GV - 0.01, GV + 0.01, gz0 + 0.06, gz1 - 0.06, GREEN)

# ------------------------------------------------------------------ objects
seat.obj("F_Seats_detail", "SEATING_DETAIL", collide=False)
aisle.obj("F_Aisles_Vomitories", "FACADE_S")
front.obj("F_Front_Wall_BankStairs", "FACADE_S")
pb.obj("F_PressBox_skin", "FACADE_S")
pbd.obj("F_PressBox_detail", "ROOFS", collide=False)
back.obj("F_BackWall_precast", "FACADE_N")
ends.obj("F_EndWalls_doors", "FACADE_W")
rails.obj("F_Rails_detail", "RAIL_DETAIL", collide=False)
lamps.obj("F_Mast_lamps_detail", "MAST_DETAIL", collide=False)
sb.obj("F_Scoreboard_skin", "SCOREBOARD")
goals.obj("F_GoalPosts", "FIELD")
gate.obj("F_Gateway", "GATE")
gated.obj("F_Gateway_gate_rails_detail", "GATE", collide=False)


# signs: flat panels with the real wording (src/render/text.ts draws it on the largest outward face)
def sign(name, u0, u1, v_face, z0, z1, text, mcol=WHITE, depth=0.04, cname="FACADE_S"):
    mb = MB()
    mb.gbox(u0, u1, v_face - depth, v_face, z0, z1, mcol)
    ob = mb.obj(name, cname, collide=False)
    ob["text"] = text
    return ob


sign("SIGN_1", G0 + 1.2, G1 - 1.2, F - D - 0.02, Z_L1 + 0.12, Z_U0 - 0.12, "GESLING STADIUM")
smb = MB()
c = face + nw * 0.08 + Vector((0, 0, 0))
smb.wbox((c.x, c.y), SBA, 6.6, 0.04, SB_Z1 - 1.12, SB_Z1 - 0.12, RED)
ob = smb.obj("SIGN_2", "SCOREBOARD", collide=False)
ob["text"] = "Carnegie Mellon"
# maroon plaque on the south (plaza) face of the east gate pier; illegible in Street View 2013, so a note, not drawn
sign("SIGN_3", piers[1][0] + 0.25, piers[1][1] - 0.25, GV - PIER_W / 2, 17.15, 17.65, "(plaque)", mcol=RED,
     depth=0.03, cname="GATE")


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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref_masked.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

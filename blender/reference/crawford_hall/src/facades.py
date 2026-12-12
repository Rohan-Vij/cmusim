# Crawford Hall (University of Pittsburgh, Kuhn, Newcomer & Valentour, 1966-69): PASS 2, facades and roofs.
# Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/crawford_hall.blend \
#       --python blender/reference/crawford_hall/src/facades.py
# 1. re-execs massing.py in-process (rebuilds CRAWFORD_HALL_MASSING with CORE_INSET 0.40; no verify / save);
# 2. dresses the four faces of the 4-storey bar: V-faced limestone piers standing on the measured wall lines, deep
#    full-height slot windows between them (glass on the core plane 0.37 m back, spandrels and bars per floor), a
#    smooth base course up to the ground-floor level 16.0, a plain top band and the coping;
# 3. the two SE entrances off the raised SE terrace, the NE (Ruskin Ave) service door and its stoop;
# 4. the glazed curtain-wall bays of the NE link (Ruskin Ave and courtyard sides), the penthouse louvres and cap,
#    the top storey's fascia, the rust exhaust stacks;
# 5. the SE terrace (landing + 1:20 ramp along the SE face), its planter wall, the 14-riser courtyard stair, rails;
# 6. box UVs (1 unit = 1 m), triangle report, lidar check, save.
#
# Imagery (reference only, nothing saved or traced): Street View Sep 2022 on Tennyson Ave at the courtyard walk
# (SW end, SE terrace, stair, planters), Nov 2024 on Bigelow Blvd (NW face), Aug 2021 on Ruskin Ave (NE end, link,
# service door); Google 3D obliques (headings 136, 150, 316, 325, 330) and top-down over the courtyard.
# Lidar (ref.json points, see NOTES.md "Facades"): terrace landing flat at 16.00 (u -24.5..-19.3, v -10.8..-12.0),
# stair nosings falling 0.54 m/m from v -12.0, terrace strip falling 16.01 (u -19) -> 15.75 (u -14) = the 1:20 ramp,
# planter-wall tops 16.55-16.66 (v -11.3..-12.6, u -19..2), landing guard / planters 16.2-16.9 (u -31..-25).
# Frames: grid G (massing.py). Every face has its own frame: s along the edge (CCW ring order), w outward (w = 0 on
# the measured wall line, w = -CI on the inset core), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "crawford_hall", "CRAWFORD_HALL"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py", encoding="utf-8").read(), MS)       # fresh massing (no verify / save)
G = MS["G"]
CI = MS["CORE_INSET"]
assert CI > 0.3, "facades need the inset core (massing.py CORE_INSET = 0.40)"
M_SW, M_NE, M_SE, M_NW = MS["M_SW"], MS["M_NE"], MS["M_SE"], MS["M_NW"]
T_SW, T_NE, T_SE = MS["T_SW"], MS["T_NE"], MS["T_SE"]
P_SW, P_NE, P_SE, P_NW = MS["P_SW"], MS["P_NE"], MS["P_SE"], MS["P_NW"]
Z_DECK, Z_PAR, Z_UP, Z_PENT, Z_LINK = MS["Z_DECK"], MS["Z_PAR"], MS["Z_UP"], MS["Z_PENT"], MS["Z_LINK"]
U_SW, U_NE, U_SE, U_NW = MS["U_SW"], MS["U_NE"], MS["U_SE"], MS["U_NW"]
MASS = bpy.data.collections[TOP + "_MASSING"]
top_coll = bpy.data.collections[TOP]

ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
_d = ref["dem"]


def gz(x, y):
    i = min(max(int(round((x - _d["x0"]) / _d["cell"])), 0), _d["nx"] - 1)
    j = min(max(int(round((y - _d["y0"]) / _d["cell"])), 0), _d["ny"] - 1)
    return _d["z"][j * _d["nx"] + i]


def gzG(u, v):
    return gz(*G(u, v))


# ------------------------------------------------------------------ constants (NOTES.md "Facades")
Z_FL = 16.00              # ground floor = SE terrace landing (lidar flat 16.00) = NE door sill (DEM 14.87 + 6 risers)
FLOORS = [16.00, 19.85, 23.70, 27.55]       # 4 storeys of 3.85 m up to the terrace deck 31.39 (not published)
Z_BAND = 29.90            # slots stop ~1.5 m under the parapet (plain top band, obliques)
SLOT_W = 0.70             # slot width (lidar 0.6-0.8)
PIER_V = 0.12             # V-faced piers: apex on the measured line, edges 0.12 behind (obliques: centre crease)
WG = -CI + 0.03           # glass plane in the slots (just in front of the core)
MODULE = 3.20             # slot module (NW lidar returns + 17 slots in Street View / obliques)
SLOTS_LONG = [-26.30 + MODULE * k for k in range(17)]             # u of the NW slots (k 0..16), SE uses k 0..12
SLOTS_END = [-4.75, -1.55, 1.65]                                  # v of the 3 NE-end slots (Ruskin Ave view); SW end is blank
SE_DOORS = [1, 2]         # SE entrances at the foot of slots k = 1, 2 (u -23.1, -19.9; obliques + Pitt photo)
DOOR_W, DOOR_H = 1.90, 19.00
NE_DOOR_W, NE_DOOR_H = 1.80, 18.70

LIME, CONC, PANEL, RED, DARKM, METAL = ("MAT_Limestone", "MAT_Concrete", "MAT_WhitePanel", "MAT_RoofMembraneRed",
                                        "MAT_RoofMembraneDark", "MAT_MetalPanel")
GLASS, FRAME = "MAT_Glass", "MAT_MullionSilver"

# ------------------------------------------------------------------ clean the previous facade pass
for c in list(top_coll.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(top_coll.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ materials (8 in total)
def mat(name, rgb, rough, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness, m.metallic = rough, metal
    m.use_backface_culling = True
    return m


mat(LIME, (0.78, 0.74, 0.66), 0.85)               # light grey-beige limestone ashlar (massing colour)
mat(CONC, (0.70, 0.69, 0.66), 0.85)               # base course, top storey, terrace, planters, stair
mat(PANEL, (0.86, 0.85, 0.81), 0.60)              # white penthouse panels
mat(RED, (0.55, 0.30, 0.24), 0.85)                # rust-red deck membrane, hatch, rust exhaust stacks
mat(DARKM, (0.35, 0.35, 0.36), 0.85)              # dark membrane, planter soil, louvre backs
mat(METAL, (0.70, 0.71, 0.72), 0.40, 0.6)         # slot spandrels, curtain-wall spandrels, louvres, service doors
mat(GLASS, (0.16, 0.19, 0.21), 0.08, 0.25)        # window glass (shared name)
mat(FRAME, (0.80, 0.81, 0.80), 0.35, 0.7)         # aluminium frames, door frames, rails (shared name)


# ------------------------------------------------------------------ geometry builder (world coords)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def face(s, P, N, m):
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
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


BUILD = {}


def mb(key):
    if key not in BUILD:
        BUILD[key] = MB()
    return BUILD[key]


class Wall:
    """Frame on the edge a -> b (world xy): s along, w outward (right of a->b seen from above), z world."""

    def __init__(s, a, b, side):
        s.p0 = Vector((a[0], a[1], 0.0))
        d = Vector((b[0] - a[0], b[1] - a[1], 0.0))
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.side = side
        s.skin, s.det = mb(f"FACADE_{side}"), mb("WINDOW_DETAIL")

    def P(s, u, w, z):
        return s.p0 + s.t * u + s.n * w + Vector((0, 0, z))

    def xy(s, u, w=0.0):
        p = s.p0 + s.t * u + s.n * w
        return p.x, p.y

    def rect(s, b, pts, nrm, m):
        b.face([s.P(*p) for p in pts], s.t * nrm[0] + s.n * nrm[1] + Vector((0, 0, nrm[2])), m)

    def rect_w(s, b, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.rect(b, [(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_s(s, b, u, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.rect(b, [(u, w0, z0), (u, w1, z0), (u, w1, z1), (u, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, b, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and w1 - w0 > 1e-4:
            s.rect(b, [(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def box(s, b, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if u1 - u0 < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(b, u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(b, u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(b, u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(b, u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(b, u0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(b, u1, w0, w1, z0, z1, 1, m)

    def ground(s, s0, s1, w=1.0, step=0.5):
        n = max(1, int((s1 - s0) / step))
        return min(gz(*s.xy(s0 + (s1 - s0) * k / n, w)) for k in range(n + 1))


def ubox(b, u0, u1, v0, v1, z0, z1, m):
    """Closed axis-aligned box in grid G."""
    ring_prism(b, [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)], z0, z1, m, bottom=True)


def ring_prism(b, ring, z0, z1, m, topm=None, top=True, bottom=False, topz=None):
    """Vertical prism on a world-xy ring; topz(x, y) optionally slopes the top."""
    a = 0.5 * sum(ring[i - 1][0] * ring[i][1] - ring[i][0] * ring[i - 1][1] for i in range(len(ring)))
    if a < 0:
        ring = ring[::-1]
    n = len(ring)
    zt = [topz(x, y) if topz else z1 for x, y in ring]
    for i in range(n):
        (x0, y0), (x1, y1) = ring[i], ring[(i + 1) % n]
        b.face([(x0, y0, z0), (x1, y1, z0), (x1, y1, zt[(i + 1) % n]), (x0, y0, zt[i])], (y1 - y0, -(x1 - x0), 0), m)
    if top:
        b.face([(x, y, zt[k]) for k, (x, y) in enumerate(ring)], (0, 0, 1), topm or m)
    if bottom:
        b.face([(x, y, z0) for x, y in ring], (0, 0, -1), m)


def octring(cx, cy, r, n=8):
    return [(cx + r * math.cos(2 * math.pi * (k + 0.5) / n), cy + r * math.sin(2 * math.pi * (k + 0.5) / n))
            for k in range(n)]


STATS = {"slots": 0, "doors": 0}


# ================================================================== the bar: piers, slots, bands
def pier(wall, b, sa, sb, z0, z1, apex=None, half=None):
    """Limestone pier from the core (w = -CI) to its face; V-faced when apex given (apex on w = 0)."""
    if sb - sa < 1e-3 or z1 - z0 < 1e-3:
        return
    if apex is None:
        wf = lambda s: 0.0
        pts = [sa, sb]
    else:
        wf = lambda s: -PIER_V * min(1.0, abs(s - apex) / half)
        pts = [sa] + ([apex] if sa < apex < sb else []) + [sb]
    for p, q in zip(pts, pts[1:]):
        wall.rect(b, [(p, wf(p), z0), (q, wf(q), z0), (q, wf(q), z1), (p, wf(p), z1)], (0, 1, 0), LIME)
    wall.rect_s(b, sa, -CI, wf(sa), z0, z1, -1, LIME)
    wall.rect_s(b, sb, -CI, wf(sb), z0, z1, 1, LIME)
    poly_t = [(sa, -CI)] + [(p, wf(p)) for p in pts] + [(sb, -CI)]
    wall.rect(b, [(p, w, z1) for p, w in poly_t], (0, 0, 1), LIME)
    wall.rect(b, [(p, w, z0) for p, w in poly_t], (0, 0, -1), LIME)


def slot_glazing(wall, a, b_, z0, z1):
    """Glass + per-floor spandrels and bars in one slot a..b_ (z0..z1)."""
    wall.rect_w(wall.skin, a, b_, z0, z1, WG, 1, GLASS)
    d = wall.det
    fw = 0.05
    wall.box(d, a, a + fw, WG, WG + 0.05, z0, z1, FRAME, "FR")
    wall.box(d, b_ - fw, b_, WG, WG + 0.05, z0, z1, FRAME, "FL")
    for zf in FLOORS + [Z_BAND]:
        lo, hi = max(z0, zf - 0.20), min(z1, zf + 0.30)
        if hi - lo > 0.05:                          # spandrel panel at each floor line
            wall.box(d, a + fw, b_ - fw, WG, WG + 0.03, lo, hi, METAL, "FTD")
    for f0, f1 in zip(FLOORS, FLOORS[1:] + [Z_BAND]):
        for k in (1, 2):                            # two bars per storey (3 lites, the middle one operable)
            z = f0 + 0.45 + (f1 - f0 - 0.80) * k / 3
            if z0 + 0.1 < z < z1 - 0.1:
                wall.box(d, a + fw, b_ - fw, WG, WG + 0.05, z - 0.03, z + 0.03, FRAME, "FTD")
    STATS["slots"] += 1


def dress_face(wall, slots, s0, s1, doors=(), door_w=DOOR_W, door_h=DOOR_H, end_flat=(True, True), zg=None):
    """Piers + slots + bands of one face run s0..s1 (s along the wall frame). slots: list of slot centres (s);
    doors: indices into slots that have an entrance at the foot."""
    zg = wall.ground(s0, s1) if zg is None else zg
    zbot = zg - 0.40
    cuts = sorted(slots)
    edges = [(c - SLOT_W / 2, c + SLOT_W / 2) for c in cuts]
    # piers between slots (V-faced; end piers flat so the corners close on the measured lines)
    bounds = [s0] + [x for e in edges for x in e] + [s1]
    for i in range(0, len(bounds), 2):
        sa, sb = bounds[i], bounds[i + 1]
        flat = (i == 0 and end_flat[0]) or (i == len(bounds) - 2 and end_flat[1])
        apex, half = (None, None) if flat else ((sa + sb) / 2, (sb - sa) / 2)
        # lower interval: door bays widen the opening
        za = Z_FL
        if doors:
            lo_a, lo_b = sa, sb
            for k in doors:
                c = cuts[k]
                if abs(lo_a - (c + SLOT_W / 2)) < 1e-6:
                    lo_a = c + door_w / 2
                if abs(lo_b - (c - SLOT_W / 2)) < 1e-6:
                    lo_b = c - door_w / 2
            pier(wall, wall.skin, lo_a, lo_b, Z_FL, door_h, apex, half)
            za = door_h
        pier(wall, wall.skin, sa, sb, za, Z_BAND, apex, half)
    # slots: sill + glazing; door bays get the entrance
    for k, (a, b_) in enumerate(edges):
        if k in doors:
            c = cuts[k]
            entrance(wall, c, door_w, door_h, solid=(door_w == NE_DOOR_W))
            slot_glazing(wall, a, b_, door_h + 0.30, Z_BAND)
            wall.box(wall.skin, a, b_, -CI, -0.20, door_h, door_h + 0.30, LIME, "FTD")          # head over the door
        else:
            wall.box(wall.skin, a - 0.04, b_ + 0.04, -CI, 0.02, Z_FL, Z_FL + 0.30, LIME, "FTLR")  # stone sill block
            slot_glazing(wall, a, b_, Z_FL + 0.30, Z_BAND)
    # base course (smooth, slightly proud) from below grade to the ground floor
    e0 = 0.04 if end_flat[0] else 0.0
    e1 = 0.04 if end_flat[1] else 0.0
    wall.box(wall.skin, s0 - e0, s1 + e1, -CI, 0.04, zbot, Z_FL, CONC, "FTD")
    # top band (plain) up to the deck, coping band on the parapet
    wall.box(wall.skin, s0, s1, -CI, 0.0, Z_BAND, Z_DECK, LIME, "FD")
    wall.box(wall.skin, s0 - e0, s1 + e1, 0.0, 0.05, Z_PAR - 0.14, Z_PAR, LIME, "FTD")
    return zg


def entrance(wall, c, width, head, solid=False):
    """Door assembly in a widened slot foot: two leaves + transom on the core plane, frame, lights."""
    a, b_ = c - width / 2, c + width / 2
    sk, d = wall.skin, wall.det
    wd = -CI + 0.02
    zt = head - 0.55 if not solid else head - 0.35                  # door head under the transom / panel
    if solid:
        wall.rect_w(sk, a, b_, Z_FL, head, wd, 1, METAL)            # painted steel pair + louvred panel
        wall.box(d, (a + b_) / 2 - 0.02, (a + b_) / 2 + 0.02, wd, wd + 0.03, Z_FL, zt, FRAME, "FLR")
        wall.box(d, a + 0.05, b_ - 0.05, wd, wd + 0.04, zt - 0.03, zt + 0.03, FRAME, "FTD")
        for x in (a + 0.12, b_ - 0.12):                             # wall lights either side (Ruskin Ave view)
            wall.box(d, x - 0.4 - 0.09, x - 0.4 + 0.09, 0.0, 0.14, head - 0.15, head + 0.10, FRAME, "FTDLR")
    else:
        wall.rect_w(sk, a, b_, Z_FL, head, wd, 1, GLASS)
        for x in (a, (a + b_) / 2, b_):                             # stiles
            x0, x1 = max(a, x - 0.06), min(b_, x + 0.06)
            wall.box(d, x0, x1, wd, wd + 0.07, Z_FL, head, FRAME, "FLRT")
        wall.box(d, a, b_, wd, wd + 0.08, zt, zt + 0.12, FRAME, "FTD")                   # transom bar
        wall.box(d, a, b_, wd, wd + 0.08, head - 0.08, head, FRAME, "FD")                 # head frame
        wall.box(d, a, b_, wd, wd + 0.07, Z_FL, Z_FL + 0.22, FRAME, "FT")                 # kick plates
        for x in (c - 0.30, c + 0.30):                                                    # pulls
            wall.box(d, x - 0.02, x + 0.02, wd + 0.07, wd + 0.11, Z_FL + 0.85, Z_FL + 1.55, FRAME, "FTDLR")
    # stone reveals / threshold
    wall.box(sk, a, b_, -CI, 0.0, Z_FL - 0.02, Z_FL, CONC, "T")
    STATS["doors"] += 1


# ---- faces of the bar (CCW ring: SE, NE, NW, SW)
corner = {"S": G(M_SW, M_SE), "E": G(M_NE, M_SE), "N": G(M_NE, M_NW), "W": G(M_SW, M_NW)}
f_se = Wall(corner["S"], corner["E"], "SE")          # s = u - M_SW
f_ne = Wall(corner["E"], corner["N"], "NE")          # s = v - M_SE
f_nw = Wall(corner["N"], corner["W"], "NW")          # s = M_NE - u
f_sw = Wall(corner["W"], corner["S"], "SW")          # s = M_NW - v

# SE: slots k 0..12 up to the link (u 14.6); the 0.85 m return beyond the link (u 29.3..30.15) is a plain pier
se_slots = [u - M_SW for u in SLOTS_LONG[:13]]
ZG_SE = dress_face(f_se, se_slots, 0.0, T_SW - M_SW, doors=SE_DOORS, end_flat=(True, False))
pier(f_se, f_se.skin, T_NE - M_SW, M_NE - M_SW, f_se.ground(T_NE - M_SW, M_NE - M_SW) - 0.4, Z_DECK)
f_se.box(f_se.skin, T_NE - M_SW, M_NE - M_SW + 0.04, 0.0, 0.05, Z_PAR - 0.14, Z_PAR, LIME, "FTDR")
# NE (Ruskin Ave): 3 slots, the service door under the middle one
ne_slots = [v - M_SE for v in SLOTS_END]
ZG_NE = dress_face(f_ne, ne_slots, 0.0, M_NW - M_SE, doors=[1], door_w=NE_DOOR_W, door_h=NE_DOOR_H)
# NW (Bigelow Blvd): 17 slots
nw_slots = [M_NE - u for u in SLOTS_LONG]
ZG_NW = dress_face(f_nw, nw_slots, 0.0, M_NE - M_SW)
# SW (Tennyson Ave): a blank end of V-faced limestone panels, no glass (export pass, review: Google 3D oblique from the
# SW and the 179 Tennyson Ave Street View, Sep 2022, show 4-5 blank V-faced panels). 5 panels between the corner
# strips; the corner 0.40 m squares belong to the NW / SE faces' flat end piers.
N_SW_PANELS = 5


def dress_end_panels(wall, n):
    s0, s1 = 0.0, wall.L
    zg = wall.ground(s0, s1)
    a0, a1 = CI, wall.L - CI
    pw_ = (a1 - a0) / n
    for i in range(n):
        sa, sb = a0 + i * pw_, a0 + (i + 1) * pw_
        pier(wall, wall.skin, sa, sb, Z_FL, Z_BAND, apex=(sa + sb) / 2, half=pw_ / 2)
    wall.box(wall.skin, s0, s1, -CI, 0.04, zg - 0.40, Z_FL, CONC, "FTD")          # base course
    wall.box(wall.skin, s0, s1, -CI, 0.0, Z_BAND, Z_DECK, LIME, "FD")             # top band
    wall.box(wall.skin, s0, s1, 0.0, 0.05, Z_PAR - 0.14, Z_PAR, LIME, "FTD")      # coping band
    return zg


ZG_SW = dress_end_panels(f_sw, N_SW_PANELS)
STATS["sw_panels"] = N_SW_PANELS
# 1968 datestone at the S corner on the SW face (Street View: "1968" cut in the base course): SIGN_1, 2 cm proud
SIGN_MB = MB()
f_sw.box(SIGN_MB, f_sw.L - 1.20, f_sw.L - 0.25, 0.04, 0.06, Z_FL - 1.35, Z_FL - 0.75, CONC, "FTDLR")


# ================================================================== NE link: curtain-wall bays
def curtain(wall, s0, s1, ncol, zg, pier_at=None):
    sk, d = wall.skin, wall.det
    wall.box(sk, s0, s1, 0.0, 0.10, zg - 0.4, Z_FL, LIME, "FTDLR")             # limestone plinth
    wall.rect_w(sk, s0, s1, Z_FL, 30.60, 0.02, 1, GLASS)
    wall.box(sk, s0, s1, 0.0, 0.06, 30.60, Z_LINK, METAL, "FTLR")             # top fascia
    for k in range(ncol + 1):
        x = s0 + (s1 - s0) * k / ncol
        wall.box(d, max(s0, x - 0.05), min(s1, x + 0.05), 0.02, 0.16, Z_FL, 30.60, FRAME, "FLR")
    for zf in FLOORS[1:] + [30.60]:
        wall.box(d, s0, s1, 0.02, 0.05, zf - 0.55, zf + 0.45, METAL, "FTD")     # spandrel band per floor
    for f0, f1 in zip(FLOORS, FLOORS[1:] + [30.60]):
        for z in (f0 + 0.45, (f0 + 0.45 + f1 - 0.55) / 2):
            wall.box(d, s0, s1, 0.02, 0.12, z - 0.04, z + 0.04, FRAME, "FTD")
    if pier_at:
        a, b_ = pier_at
        wall.box(sk, a, b_, 0.0, 0.20, zg - 0.4, Z_LINK, LIME, "FTLR")


# Export pass: the link ends on Langley Hall's outline line (massing.py v_lang: the Langley hero's M_NorthLink v 646.3)
v_lang = MS["v_lang"]
VLN, VLS = v_lang(T_NE), v_lang(T_SW)   # -14.58 on the NE (Ruskin Ave) face, -14.44 on the SW (courtyard) face
V_GLAZE = -13.40          # glazing between Crawford's E corner and a ~1 m limestone pier next to Langley
l_ne = Wall(G(T_NE, VLN), G(T_NE, M_SE + CI + 0.02), "NE")      # s = v - VLN
l_sw = Wall(G(T_SW, M_SE + CI + 0.02), G(T_SW, VLS), "SW")      # s = (M_SE+CI+0.02) - v
zg_l = l_ne.ground(0.0, M_SE - VLN)
curtain(l_ne, V_GLAZE - VLN, M_SE - VLN, 4, zg_l, pier_at=(0.0, V_GLAZE - VLN))
v0 = M_SE + CI + 0.02
curtain(l_sw, v0 - M_SE, v0 - V_GLAZE, 4, l_sw.ground(0.4, v0 - VLS), pier_at=(v0 - V_GLAZE, v0 - VLS))

# ================================================================== ROOFS
rf = mb("ROOFS")
# top storey: projecting fascia cap (obliques: light band with a cap) on all four sides
tsw = [Wall(G(U_SW, U_SE), G(U_NE, U_SE), "R"), Wall(G(U_NE, U_SE), G(U_NE, U_NW), "R"),
       Wall(G(U_NE, U_NW), G(U_SW, U_NW), "R"), Wall(G(U_SW, U_NW), G(U_SW, U_SE), "R")]
for w in tsw:
    w.box(rf, -0.18, w.L + 0.18, 0.0, 0.18, Z_UP - 0.45, Z_UP, CONC, "FTDLR")
    w.box(rf, 0.0, w.L, 0.0, 0.03, Z_DECK, Z_DECK + 0.35, DARKM, "F")          # membrane upstand / flashing
# penthouse: cap overhang + louvres on the NE (Ruskin Ave) and SW (courtyard) faces
pw = {"NE": Wall(G(P_NE, v_lang(P_NE)), G(P_NE, P_NW), "R"), "NW": Wall(G(P_NE, P_NW), G(P_SW, P_NW), "R"),
      "SW": Wall(G(P_SW, P_NW), G(P_SW, v_lang(P_SW)), "R")}
for k, w in pw.items():   # no overhang at the Langley end (it would lie over Langley's 35.40 roof)
    w.box(rf, -0.25 if k == "NW" else 0.0, w.L + (0.25 if k == "NW" else 0.0), 0.0, 0.25, Z_PENT - 0.30, Z_PENT,
          PANEL, "FTDLR")
for k in ("NE", "SW"):
    w = pw[k]
    L = w.L
    for c in (L * 0.30, L * 0.62):
        a, b_ = c - 1.0, c + 1.0
        w.rect_w(rf, a, b_, 33.70, 34.80, 0.01, 1, DARKM)
        for j in range(8):
            z = 33.75 + j * 0.135
            w.box(rf, a, b_, 0.01, 0.07, z, z + 0.05, METAL, "FTD")
        w.box(rf, a - 0.05, b_ + 0.05, 0.01, 0.08, 34.80, 34.86, METAL, "FTDLR")
# rust exhaust stacks (Ruskin Ave view: rust-brown flues with a light top band)
for (uc, vc) in ((16.65, -11.85), (16.60, -14.20)):
    x, y = G(uc, vc)
    ring_prism(rf, octring(x, y, 0.52), MS["Z_PENT_HI"], 38.95, RED, top=False)
    ring_prism(rf, octring(x, y, 0.53), 38.95, 39.30, METAL, DARKM)
# light square item on the SW deck (obliques / top-down: white box, < 0.5 m: no lidar height)
ubox(rf, -30.20, -27.80, -7.60, -5.20, Z_DECK, Z_DECK + 0.35, PANEL)

# ================================================================== SE terrace, ramp, stair (entrance approach)
st = mb("FACADE_SE")
rails = mb("RAIL_DETAIL")
V_CORE = M_SE + CI                    # core face (-8.68): the terrace runs under the door recesses up to it
V_TER = -11.30                        # terrace / ramp edge (planter wall inner face; lidar strip v -9.3..-11.3)
V_PL = -12.50                         # planter wall outer face (lidar -11.3..-12.6)
V_LAND = -12.00                       # landing edge = top of the stair (lidar profile: flat to -12.0)
V_PLL = -13.10                        # landing planters' outer face
U_RAMP0, U_RAMP1, Z_RAMP1 = -18.60, 4.40, 14.85     # ramp 16.00 -> 14.85 over 23 m (1:20; lidar 15.93 @ -18, 15.75 @ -14)
U_ST0, U_ST1 = -24.60, -19.50         # courtyard stair between its cheek walls (lidar landing u -24.5..-19.3)
U_PL1 = 2.50                          # planter wall ends (lidar tops 16.55-16.66 to u 2)
Z_PLT = 16.60                         # planter tops
zg_t = min(gzG(u, v) for u in range(-32, 5) for v in (-9.5, -12.5, -14.0))
ZB_T = zg_t - 0.50


def ramp_z(u):
    if u <= U_RAMP0:
        return Z_FL
    return Z_FL + (Z_RAMP1 - Z_FL) * min(1.0, (u - U_RAMP0) / (U_RAMP1 - U_RAMP0))


def gring(u0, u1, v0, v1):
    return [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]


# landing (flat 16.00) in front of the two doors, from its SW planter to the ramp head, out to the stair top.
# Lidar: 16.00 only at u -24.5..-19.3; nothing at 16.0 SW of u -25 (DEM 13.5 there, so it would show) -> the landing
# does not reach the SW end; Street View shows a low walled well between the S corner and the landing's SW wall.
U_LS = U_ST0 - 0.25                   # landing SW edge = SW cheek wall (-24.85)
U_PLS = -26.00                        # SW planter on the landing's Tennyson-side wall (lidar tops 16.5-16.6 at u -26..-25)
ring_prism(st, gring(U_LS, U_RAMP0, V_LAND, V_CORE), ZB_T, Z_FL, CONC)
# ramp: sloped top
_c, _s = math.cos(math.radians(MS["TH"])), math.sin(math.radians(MS["TH"]))
uof = lambda x, y: (x - MS["OX"]) * _c + (y - MS["OY"]) * _s
MS_v = lambda x, y: -(x - MS["OX"]) * _s + (y - MS["OY"]) * _c
ring_prism(st, gring(U_RAMP0, U_RAMP1, V_TER, V_CORE), ZB_T, Z_FL, CONC, topz=lambda x, y: ramp_z(uof(x, y)))
# planter wall along the ramp (u -19.5..2.5) and along the landing SW of the stair (u -31.5..-24.6)
for (u0, u1, va, vb) in ((-19.50, U_PL1, V_PL, V_TER), (U_PLS, U_LS, V_PL, V_CORE)):
    ring_prism(st, gring(u0, u1, va, vb), ZB_T, Z_PLT, CONC, top=False)
    ring_prism(st, gring(u0 + 0.18, u1 - 0.18, va + 0.18, vb - 0.18), Z_PLT - 0.12, Z_PLT - 0.12, DARKM, top=True)
    # rim
    for (a0, a1, b0, b1) in ((u0, u1, va, va + 0.18), (u0, u1, vb - 0.18, vb), (u0, u0 + 0.18, va, vb),
                             (u1 - 0.18, u1, va, vb)):
        ring_prism(st, gring(a0, a1, b0, b1), Z_PLT - 0.12, Z_PLT, CONC)
# the strip between the ramp planter and the landing edge at the stair's NE cheek (u -19.5..-18.6, v -11.3..-12.0)
ring_prism(st, gring(-19.50, U_RAMP0, V_LAND, V_TER), ZB_T, Z_FL, CONC)
# low walled well between the S corner and the landing (Street View Sep 2022: a ~0.9 m concrete parapet at the
# walk with a shadowed recess behind it; depth unknown, modelled shallow so the base course stays closed)
Z_WELL_TOP = gzG(-30.0, -12.5) + 0.90
Z_WELL_FL = gzG(-30.0, -10.0) - 0.30
ring_prism(st, gring(M_SW + 0.25, U_PLS, V_PLL + 0.25, V_CORE), ZB_T, Z_WELL_FL, DARKM)   # inside its walls (no coplanar sides)
for (u0, u1, va, vb) in ((M_SW, U_PLS, V_PLL, V_PLL + 0.25), (M_SW, M_SW + 0.25, V_PLL + 0.25, V_CORE - 0.4)):
    ring_prism(st, gring(u0, u1, va, vb), ZB_T, Z_WELL_TOP, CONC)

# courtyard stair: 14 risers from the walk (DEM 13.73 at the foot) to the landing 16.00, treads 0.30
Z_FOOT = gzG(-22.0, -16.3)
N_R = 14
RISE = (Z_FL - Z_FOOT) / N_R
for k in range(1, N_R):
    va = V_LAND - 0.30 * (N_R - k)
    vb = V_LAND - 0.30 * (N_R - k - 1)
    ring_prism(st, gring(U_ST0, U_ST1, va, vb), ZB_T, Z_FOOT + RISE * k, CONC)
V_FOOT = V_LAND - 0.30 * (N_R - 1)
# cheek walls along both sides (0.25 m thick, 0.15 above the nosings)
for (u0, u1) in ((U_ST0 - 0.25, U_ST0), (U_ST1, U_ST1 + 0.25)):
    ring_prism(st, gring(u0, u1, V_FOOT, V_LAND if u0 < -22 else V_TER), ZB_T, Z_FL + 0.15,
               CONC, topz=lambda x, y: min(Z_FL + 0.15, max(Z_FOOT + 0.30,
                                                             Z_FOOT + 0.15 + RISE * (MS_v(x, y) - V_FOOT) / 0.30)))
STATS["risers"] = N_R


# handrails (non-colliding): both sides and the middle, 0.9 m over the nosings, extending 0.3 m at the ends
def rail(b, pts, r=0.025):
    for p0, p1 in zip(pts, pts[1:]):
        p0, p1 = Vector(p0), Vector(p1)
        d = (p1 - p0)
        side = Vector((-d.y, d.x, 0)).normalized() * r
        up = Vector((0, 0, r))
        b.face([p0 - side + up, p1 - side + up, p1 + side + up, p0 + side + up], (0, 0, 1), FRAME)
        b.face([p0 - side - up, p1 - side - up, p1 - side + up, p0 - side + up], -side, FRAME)
        b.face([p0 + side - up, p1 + side - up, p1 + side + up, p0 + side + up], side, FRAME)


def post(b, x, y, z0, z1, r=0.025):
    w = Wall((x - r, y), (x + r, y), "TMP")
    w.box(b, 0, 2 * r, -r, r, z0, z1, FRAME, "FBLR")


for u in (U_ST0 + 0.12, (U_ST0 + U_ST1) / 2, U_ST1 - 0.12):
    p_top = (*G(u, V_LAND + 0.30), Z_FL + 0.90)
    p_up = (*G(u, V_LAND), Z_FL + 0.90)
    p_lo = (*G(u, V_FOOT), Z_FOOT + RISE + 0.90)
    p_bot = (*G(u, V_FOOT - 0.30), Z_FOOT + RISE + 0.90)
    rail(rails, [p_top, p_up, p_lo, p_bot])
    for (vv, zz) in ((V_LAND + 0.25, Z_FL), (V_LAND - 1.95, Z_FOOT + RISE * (N_R - 7)), (V_FOOT + 0.15, Z_FOOT + RISE)):
        x, y = G(u, vv)
        post(rails, x, y, zz, zz + 0.90 if vv < V_LAND else Z_FL + 0.90)
    x, y = G(u, V_FOOT - 0.25)
    post(rails, x, y, Z_FOOT, Z_FOOT + RISE + 0.90)
# ramp handrail along the building side (ADA route; 0.9 m over the ramp, on brackets off the base course)
pts = [(*G(u, V_CORE - 0.30 - 0.06), ramp_z(u) + 0.90) for u in (U_RAMP0 - 0.3, U_RAMP0, U_RAMP1, U_RAMP1 + 0.3)]
pts[0] = (pts[0][0], pts[0][1], Z_FL + 0.90)
pts[-1] = (pts[-1][0], pts[-1][1], Z_RAMP1 + 0.90)
rail(rails, pts)

# ================================================================== NE stoop (service door, Ruskin Ave) + raised planters
ne_st = mb("FACADE_NE")
v_d = SLOTS_END[1]
SV0, SV1 = v_d - 1.05, v_d + 1.05                # stoop 2.1 m wide
U_ST = M_NE + 1.30                               # landing 1.3 m deep
Z_NEG = gzG(M_NE + 3.0, v_d)                     # walk at the foot (DEM 14.87)
NR_NE = 6
R_NE = (Z_FL - Z_NEG) / NR_NE
ZB_NE = min(gzG(M_NE + 1, v) for v in range(-9, 10)) - 0.5
ring_prism(ne_st, gring(M_NE - CI, U_ST, SV0, SV1), ZB_NE, Z_FL, CONC)
for k in range(1, NR_NE):
    ua = U_ST + 0.30 * (NR_NE - 1 - k)
    ring_prism(ne_st, gring(ua, ua + 0.30, SV0, SV1), ZB_NE, Z_NEG + R_NE * k, CONC)
U_NEFOOT = U_ST + 0.30 * (NR_NE - 1)
for (va, vb) in ((SV0 - 0.25, SV0), (SV1, SV1 + 0.25)):          # cheek walls
    ring_prism(ne_st, gring(M_NE, U_NEFOOT, va, vb), ZB_NE, Z_FL + 0.10, CONC,
               topz=lambda x, y: min(Z_FL + 0.10, Z_NEG + 0.25 + R_NE * max(0.0, (U_NEFOOT - uof(x, y)) / 0.30)))
# raised planters either side (concrete base + box, Street View Aug 2021)
for (va, vb) in ((M_SE + 0.20, SV0 - 0.25), (SV1 + 0.25, M_NW - 1.20)):
    ring_prism(ne_st, gring(M_NE, M_NE + 1.30, va, vb), ZB_NE, 15.55, CONC)
    ring_prism(ne_st, gring(M_NE + 0.05, M_NE + 1.15, va + 0.10, vb - 0.10), 15.55, 16.20, CONC, top=False)
    ring_prism(ne_st, gring(M_NE + 0.17, M_NE + 1.03, va + 0.22, vb - 0.22), 16.08, 16.08, DARKM)
    for (a0, a1, b0, b1) in ((M_NE + 0.05, M_NE + 1.15, va + 0.10, va + 0.22), (M_NE + 0.05, M_NE + 1.15, vb - 0.22, vb - 0.10),
                             (M_NE + 0.05, M_NE + 0.17, va + 0.10, vb - 0.10), (M_NE + 1.03, M_NE + 1.15, va + 0.10, vb - 0.10)):
        ring_prism(ne_st, gring(a0, a1, b0, b1), 16.08, 16.20, CONC)
# rail on the NW cheek of the stoop
uu = [U_NEFOOT + 0.25, U_NEFOOT, U_ST, M_NE + 0.30]
zz = [Z_NEG + R_NE + 0.90, Z_NEG + R_NE + 0.90, Z_FL + 0.90, Z_FL + 0.90]
rail(rails, [(*G(u, SV1 - 0.10), z) for u, z in zip(uu, zz)])
for u, z0 in ((U_NEFOOT + 0.20, Z_NEG), (U_ST + 0.15, Z_FL - R_NE), (M_NE + 0.35, Z_FL)):
    x, y = G(u, SV1 - 0.10)
    post(rails, x, y, z0, z0 + 0.92 if u > U_ST else Z_FL + 0.90)


# ------------------------------------------------------------------ emit
def coll(name):
    full = f"{TOP}_{name}"
    c = bpy.data.collections.get(full)
    if c is None:
        c = bpy.data.collections.new(full)
        top_coll.children.link(c)
    return c


for key, b in BUILD.items():
    if not b.f or key == "FACADE_TMP":
        continue
    o = bpy.data.objects.new(f"F_{key}", b.mesh(f"F_{key}"))
    coll(key).objects.link(o)
    if key.endswith("_DETAIL"):
        o["cm_collide"] = 0
# datestone sign (own node; style roman / carved belongs in data/signs.json at integrate)
o = bpy.data.objects.new("SIGN_1", SIGN_MB.mesh("SIGN_1"))
o["text"] = "1968"
o["cm_collide"] = 0
coll("SIGN_DETAIL").objects.link(o)


# ------------------------------------------------------------------ box-projected UVs (1 unit = 1 m)
def _all(c):
    out = list(c.objects)
    for ch in c.children:
        out += _all(ch)
    return out


def box_uvs():
    done = set()
    for o in _all(top_coll):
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
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c in [top_coll] + list(top_coll.children):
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
print("TRIS", total, json.dumps(tris), "STATS", json.dumps(STATS))
mats = sorted({m.name for o in _all(top_coll) if o.type == "MESH" for m in o.data.materials if m})
print("MATERIALS", len(mats), mats)
print("LEVELS", json.dumps({"ZG_SE": round(ZG_SE, 2), "ZG_NE": round(ZG_NE, 2), "ZG_NW": round(ZG_NW, 2),
                            "ZG_SW": round(ZG_SW, 2), "Z_FOOT": round(Z_FOOT, 2), "RISE": round(RISE, 3),
                            "Z_NEG": round(Z_NEG, 2), "R_NE": round(R_NE, 3)}))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

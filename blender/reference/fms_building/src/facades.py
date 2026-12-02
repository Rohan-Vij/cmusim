"""Facilities Management Services Building PASS 2: facades + roofs. Re-runnable; run in background Blender:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/fms_building.blend \
        --python blender/reference/fms_building/src/facades.py

Re-runs massing.py in-process (without its save), then edits the massing and rebuilds every child collection of
FMS_BUILDING except _MASSING, and saves the .blend.

Frame G (TH -15.5 deg) as in massing.py: u ESE, v NNE.  Every wall here is a G-aligned plane; a wall-local frame
(a, w, z) has a = the in-plane G coordinate, w = outward distance from the lidar-true massing line, z = world Z.

Massing edits (every run starts from a fresh massing):
  * faces that get real recessed openings are pushed in by the skin depth D = 0.3 and re-skinned at w = 0:
    M_Main + M_ParapetW west face (Hamerschlag Dr), M_Tower west face, M_ShopS south face (service yard),
    M_EastCross east gable end (drive-through portal), M_EastWing north gable end (CIC forecourt);
  * boolean cuts: the arched road tunnel in the west face and the drive-through under the cross gable;
  * M_CoolerNW stands on a steel platform: its solid stops at the platform (-10.6), legs + generator below;
  * M_TowerScreen is a 0.9 m cast-stone upstand under an open light steel frame (review fix 4); M_StairN is the white
    head house; one yard-road passage is cut W-E through M_LaneDeck, M_Loggia and the wing (review fix 1).

Street View (Sep 2023), see NOTES.md "Facades":
  * Hamerschlag Dr (W): tan precast with horizontal reveals over a rough stone base; a segmental-arched road tunnel
    just north of the tower, a grey roll-up door, a man door and a louvre between it and the tower; the NW cooler is
    a grey louvred unit on a steel platform over a teal generator in a fenced compound.
  * Tower: a tall arched window on the W face (glass block below, clear arched lights above), banded upper wall.
  * Service yard (S): split-face block base with a big louvre, smooth tan wall above with two reveal bands,
    green gutter.
  * East (Newell-Simon side): the drive-through ("Overhead Clearance 13'9") under the cross gable, with a curved
    canopy on diagonal struts, a large gridded window above it; tan stucco walls with a band, green eaves.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/fms_building/src"
PARENT = "FMS_BUILDING"
PFX = "FMS_BUILDING_"
D = 0.30

# ------------------------------------------------------------------ fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text().replace("bpy.ops.wm.save_mainfile()", "pass")
_ns = {"__name__": "fms_massing"}
exec(compile(_ms, str(SRC / "massing.py"), "exec"), _ns)
for _k in ("chamfer_rect", "rect", "T_U0", "T_U1", "T_V0", "T_V1", "T_K", "Z_TDECK", "Z_TSCREEN", "Z_UNIT", "Z_PLAZA",
           "SH_VS", "SH_VR", "SH_VN", "zsh", "zshn", "Z_SHR", "zline", "EW_U0", "EW_UR", "EW_UE", "EW_ZR", "EW_K",
           "EW_V0", "EW_V1", "CR_V0", "CR_VR", "CR_V1", "Z_TUPSTAND", "Z_UNIT_TOP"):
    globals()[_k] = _ns[_k]

TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


def gmap(u, v, z):
    x, y = W(u, v)
    return Vector((x, y, z))


_ref = json.load(open(ROOT / "blender/reference/fms_building/ref.json"))
_dem = _ref["dem"]


def gz(u, v):
    x, y = W(u, v)
    i = min(max(int(round((x - _dem["x0"]) / _dem["cell"])), 0), _dem["nx"] - 1)
    j = min(max(int(round((y - _dem["y0"]) / _dem["cell"])), 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


# ------------------------------------------------------------------ materials (names shared with other heroes)
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)          # dark window glass
mat("MAT_GlassLight", (0.62, 0.70, 0.70), 0.15, 0.1, cull=False)     # tower glass block (light, translucent look)
mat("MAT_WhiteSteel", (0.86, 0.86, 0.84), 0.4, 0.1)                  # window frames, mullions
mat("MAT_SplitFaceBlock", (0.62, 0.55, 0.45), 0.95)                  # tan split-face block / rough stone base
mat("MAT_CastStone", (0.80, 0.77, 0.69), 0.85)                       # bands, sills, copings, head house
mat("MAT_Louvre", (0.30, 0.31, 0.31), 0.6, 0.3)                      # louvres, cooling-tower screen
mat("MAT_Void", (0.035, 0.035, 0.04), 0.9)                           # tunnel / drive-through interiors
mat("MAT_RailSteel", (0.16, 0.17, 0.18), 0.5, 0.6)                   # rails, platform steel, piles
mat("MAT_SteelTeal", (0.13, 0.36, 0.34), 0.45, 0.4)                  # generator enclosure (teal)
mat("MAT_DarkBronze", (0.30, 0.20, 0.13), 0.5, 0.3)                  # brown man doors
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)
for n in ("MAT_BuffBrick", "MAT_CopperRoof", "MAT_Paving", "MAT_Concrete", "MAT_MetalPanel"):
    assert n in bpy.data.materials, n


# ------------------------------------------------------------------ mesh builder
class MB:
    def __init__(s, mapf=gmap):
        s.v, s.f, s.m, s.mats = [], [], [], []
        s.mapf = mapf

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        P = [s.mapf(*p) for p in pts]
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        N = s.mapf(c[0] + 0.01 * nrm[0], c[1] + 0.01 * nrm[1], c[2] + 0.01 * nrm[2]) - s.mapf(*c)
        cr = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            cr += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if cr.length < 1e-10:
            return
        if cr.dot(N) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def rect_w(s, a0, a1, z0, z1, w, sign, m):
        if a1 - a0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(a0, w, z0), (a1, w, z0), (a1, w, z1), (a0, w, z1)], (0, sign, 0), m)

    def rect_z(s, a0, a1, w0, w1, z, sign, m):
        if a1 - a0 > 1e-4 and abs(w1 - w0) > 1e-4:
            s.face([(a0, w0, z), (a1, w0, z), (a1, w1, z), (a0, w1, z)], (0, 0, sign), m)

    def box(s, a0, a1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if "F" in sides: s.rect_w(a0, a1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(a0, a1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(a0, a1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(a0, a1, w0, w1, z0, -1, m)
        if "L" in sides: s.face([(a0, w0, z0), (a0, w1, z0), (a0, w1, z1), (a0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(a1, w0, z0), (a1, w1, z0), (a1, w1, z1), (a1, w0, z1)], (1, 0, 0), m)

    def cyl(s, a, w, r, z0, z1, m, seg=8, caps=False):
        pts = [(a + r * math.cos(2 * math.pi * i / seg), w + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        for i in range(seg):
            p, q = pts[i], pts[(i + 1) % seg]
            s.face([(p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)],
                   ((p[0] + q[0]) / 2 - a, (p[1] + q[1]) / 2 - w, 0), m)
        if caps:
            s.face([(p[0], p[1], z1) for p in pts], (0, 0, 1), m)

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
        box_uv(bm)
        bm.to_mesh(me)
        bm.free()
        me.update()
        return me


def box_uv(bm):
    """Box-projected UVs (objects sit at identity, so world space), 1 unit = 1 m."""
    uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def frame(side, p):
    """Wall-local (a, w, z) -> world for a G-aligned wall plane: side W/E at u = p, S/N at v = p (outward +w)."""
    if side == "W":
        return lambda a, w, z: gmap(p - w, a, z)
    if side == "E":
        return lambda a, w, z: gmap(p + w, a, z)
    if side == "S":
        return lambda a, w, z: gmap(a, p - w, z)
    return lambda a, w, z: gmap(a, p + w, z)


# ------------------------------------------------------------------ collections / emit
COLLS = {}


def coll(key):
    name = PFX + key
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[PARENT].children.link(c)
        COLLS[name] = c
    return COLLS[name]


def clear_colls():
    for c in list(bpy.data.collections[PARENT].children):
        if c.name == PFX + "MASSING":
            continue
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def emit(name, mb, key, nocollide=False):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    if nocollide:
        ob["cm_collide"] = 0
    return ob


# ------------------------------------------------------------------ massing edits
MO = {o.name: o for o in bpy.data.collections[PFX + "MASSING"].objects}


def inset(name, side, p, d=D, pred=None):
    """Push the vertices on the wall plane (side, p) of a massing object inward by d."""
    o = MO[name]
    for vt in o.data.vertices:
        u, v = G(vt.co.x, vt.co.y)
        if pred is not None and not pred(u, v, vt.co.z):
            continue
        if side == "W" and abs(u - p) < 0.05: u += d
        elif side == "E" and abs(u - p) < 0.05: u -= d
        elif side == "S" and abs(v - p) < 0.05: v += d
        elif side == "N" and abs(v - p) < 0.05: v -= d
        else:
            continue
        vt.co.x, vt.co.y = W(u, v)
    o.data.update()


def bool_cut(name, u0, u1, v0, v1, z0, z1, m="MAT_Void"):
    """Difference with a G-aligned box; the cavity faces get material m."""
    target = MO[name]
    mb = MB()
    mb.box(u0, u1, v0, v1, z0, z1, m)          # (a, w) = (u, v) with the default gmap
    me = mb.mesh("FMS_tmp_cutter")
    cut = bpy.data.objects.new("FMS_tmp_cutter", me)
    bpy.context.scene.collection.objects.link(cut)
    mod = target.modifiers.new("fms_cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cut
    mod.material_mode = "TRANSFER"
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(target.evaluated_get(deps), depsgraph=deps)
    old = target.data
    target.modifiers.remove(mod)
    nm = old.name
    target.data = new
    bpy.data.meshes.remove(old)
    new.name = nm
    bpy.data.objects.remove(cut)
    bpy.data.meshes.remove(me)


def set_mats(name, idx_to_mat):
    me = MO[name].data
    for i, m in idx_to_mat.items():
        me.materials[i] = bpy.data.materials[m]


clear_colls()

# west face of the body + its plaza parapet; tower west face; shop south face; cross-gable east end; wing north end
inset("M_Main", "W", -55.0)
inset("M_ParapetW", "W", -55.0)
inset("M_Tower", "W", -60.45)
inset("M_ShopS", "S", -210.65)
inset("M_EastCross", "E", 3.2)
inset("M_EastWing", "N", -182.3)

# Hamerschlag Dr road tunnel (segmental arch; the box runs to the crown, the arch spandrels are skin)
# review fix 2: 5.8 m deep from the face (was 3.4).  The back stays >= 1.2 m inside M_Main's N face (u -46.35 for
# v > -183.8) so the manifest terrain patch fms_w_tunnel hides its one-cell step inside the solid.
TUN = dict(v0=-188.2, v1=-180.6, floor=-14.0, spring=-10.1, crown=-9.0)
bool_cut("M_Main", -55.6, -49.2, TUN["v0"], TUN["v1"], -30.0, TUN["crown"])
# drive-through under the cross gable (Overhead Clearance 13'9" = 4.19 m over the road at -9.45)
# review fix 1: the yard road runs W-E under the lane deck, the walk and the wing on this line, from the S yard
# (road about -10.6) to the drive-through (-9.45): one through passage (manifest terrain patch fms_yard_road).
DT = dict(v0=-217.4, v1=-211.8, floor=-9.45, top=-5.20)
for nm in ("M_LaneDeck", "M_Loggia", "M_EastWing", "M_EastCross", "M_EastAisle"):
    bool_cut(nm, -22.0, 3.8, DT["v0"], DT["v1"], -30.0, DT["top"])
# review fix 5: recess for the brown roll-up door on the tower's N face (street level, Street View Sep 2023)
TDOOR = (-58.3, -55.3, -10.4)
bool_cut("M_Tower", TDOOR[0], TDOOR[1], T_V1 - 0.3, T_V1 + 0.45, -30.0, TDOOR[2])

# NW cooler: grey unit on a steel platform (underside -10.6); legs + teal generator below (facade detail)
COOL_DECK = -10.6
for vt in MO["M_CoolerNW"].data.vertices:
    if vt.co.z < COOL_DECK:
        vt.co.z = COOL_DECK
MO["M_CoolerNW"].data.update()

set_mats("M_TowerScreen", {0: "MAT_CastStone", 1: "MAT_Concrete"})      # review fix 4: 0.9 m solid upstand
set_mats("M_LaneDeck", {0: "MAT_Concrete"})                             # retaining wall of the lane deck
set_mats("M_StairN", {0: "MAT_CastStone"})

COUNT = {}


# ------------------------------------------------------------------ helpers
def skin(mb, ua, ub, z0, z1, holes, d=D, m="MAT_BuffBrick", top_cap=None, end_caps=(True, True)):
    """Wall skin a in ua..ub, z0..z1 at w = 0, d deep, with rectangular holes (a0, a1, za, zb[, opts])."""
    H = []
    for h in holes:
        o = h[4] if len(h) > 4 else {}
        if h[0] >= ua - 1e-4 and h[1] <= ub + 1e-4 and h[2] >= z0 - 1e-4 and h[3] <= z1 + 1e-4:
            H.append((h[0], h[1], h[2], h[3], o))
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        a = ua
        for p, q in cut + [(ub, ub)]:
            if p - a > 1e-4:
                mb.rect_w(a, p, za, zb, 0.0, 1, m)
            a = max(a, q)
    for (p, q, za, zb, o) in H:
        jm = o.get("jamb", m)
        mb.face([(p, 0, za), (p, -d, za), (p, -d, zb), (p, 0, zb)], (1, 0, 0), jm)
        mb.face([(q, 0, za), (q, -d, za), (q, -d, zb), (q, 0, zb)], (-1, 0, 0), jm)
        if not o.get("nosill"):
            mb.rect_z(p, q, 0, -d, za, 1, o.get("sill", "MAT_CastStone"))
        if not o.get("nohead"):
            mb.rect_z(p, q, 0, -d, zb, -1, o.get("head", m))
    if top_cap:
        mb.rect_z(ua, ub, 0, -d, z1, 1, top_cap)
    if end_caps[0]:
        mb.face([(ua, 0, z0), (ua, -d, z0), (ua, -d, z1), (ua, 0, z1)], (-1, 0, 0), m)
    if end_caps[1]:
        mb.face([(ub, 0, z0), (ub, -d, z0), (ub, -d, z1), (ub, 0, z1)], (1, 0, 0), m)


def gable_skin(mb, ua, ub, ze, ar, zr, slope, m="MAT_BuffBrick", d=D, drop=0.02):
    """Gable triangle of a skin above the eave line ze (apex at a = ar, z = zr), with its rake caps.

    The rake runs `drop` under the roof plane so the caps never share it (review fix 9)."""
    zr = zr - drop
    za_ = zr - slope * (ar - ua)
    zb_ = zr - slope * (ub - ar)
    pts = []
    for p in [(ua, 0, ze), (ub, 0, ze), (ub, 0, zb_), (ar, 0, zr), (ua, 0, za_)]:
        if not pts or abs(p[2] - pts[-1][2]) + abs(p[0] - pts[-1][0]) > 1e-3:
            pts.append(p)
    if abs(pts[-1][2] - pts[0][2]) + abs(pts[-1][0] - pts[0][0]) < 1e-3:
        pts.pop()
    mb.face(pts, (0, 1, 0), m)
    mb.face([(ua, 0, za_), (ar, 0, zr), (ar, -d, zr), (ua, -d, za_)], (-slope, 0, 1), m)
    mb.face([(ar, 0, zr), (ub, 0, zb_), (ub, -d, zb_), (ar, -d, zr)], (slope, 0, 1), m)


def arc_pts(am, zc0, R, zs, n):
    """Points of the circle (centre am, zc0, radius R) from the left spring (z = zs) over the top to the right."""
    h = math.sqrt(max(R * R - (zs - zc0) ** 2, 0.0))
    tl, tr = math.atan2(zs - zc0, -h), math.atan2(zs - zc0, h)
    return [(am + R * math.cos(tl + (tr - tl) * i / n), zc0 + R * math.sin(tl + (tr - tl) * i / n)) for i in range(n + 1)]


def arch_geom(a0, a1, zs, zc):
    half, rise = (a1 - a0) / 2, zc - zs
    R = (half * half + rise * rise) / (2 * rise)
    return (a0 + a1) / 2, zc - R, R


def spandrels(mb, a0, a1, zs, zc, m, d=D, soffit=None, n=12):
    """Fill the corners of a rectangular skin hole (a0..a1, up to zc) above an arch springing at zs."""
    am, zc0, R = arch_geom(a0, a1, zs, zc)
    P = arc_pts(am, zc0, R, zs, n)
    k = n // 2
    for corner, seg in (((a0, zc), P[:k + 1]), ((a1, zc), P[k:])):
        for i in range(len(seg) - 1):
            mb.face([(corner[0], 0, corner[1]), (seg[i][0], 0, seg[i][1]), (seg[i + 1][0], 0, seg[i + 1][1])],
                    (0, 1, 0), m)
    for i in range(n):
        (pa, za), (pb, zb) = P[i], P[i + 1]
        mc, zm = (pa + pb) / 2, (za + zb) / 2
        mb.face([(pa, 0, za), (pb, 0, zb), (pb, -d, zb), (pa, -d, za)], (am - mc, 0, zc0 - zm), soffit or m)
    return P


def win(mb, a0, a1, z0, z1, cols=2, rows=2, gw=-0.20, fw=0.08, frame_m="MAT_WhiteSteel", glass="MAT_Glass"):
    """Rectangular window in a skin hole: glass at w = gw, frame + mullions 0.07 proud of it."""
    wf = gw + 0.07
    mb.rect_w(a0, a1, z0, z1, gw, 1, glass)
    mb.box(a0, a1, gw, wf, z1 - fw, z1, frame_m, "FD")
    mb.box(a0, a1, gw, wf, z0, z0 + fw, frame_m, "FT")
    mb.box(a0, a0 + fw, gw, wf, z0, z1, frame_m, "FR")
    mb.box(a1 - fw, a1, gw, wf, z0, z1, frame_m, "FL")
    for i in range(1, cols):
        a = a0 + (a1 - a0) * i / cols
        mb.box(a - 0.035, a + 0.035, gw, wf, z0 + fw, z1 - fw, frame_m, "FLR")
    for j in range(1, rows):
        z = z0 + (z1 - z0) * j / rows
        mb.box(a0 + fw, a1 - fw, gw, wf, z - 0.035, z + 0.035, frame_m, "FTD")


def door(mb, a0, a1, z0, z1, m="MAT_DarkBronze", gw=-0.15, leaves=1):
    mb.rect_w(a0, a1, z0, z1, gw, 1, m)
    for i in range(1, leaves):
        a = a0 + (a1 - a0) * i / leaves
        mb.box(a - 0.02, a + 0.02, gw, gw + 0.03, z0, z1, "MAT_RailSteel", "FLR")


def rollup(mb, a0, a1, z0, z1, gw=-0.18, m="MAT_MetalPanel"):
    """Roll-up door: slatted panel (horizontal ribs every 0.6 m) + hood box at the head."""
    mb.rect_w(a0, a1, z0, z1, gw, 1, m)
    z = z0 + 0.6
    while z < z1 - 0.2:
        mb.box(a0, a1, gw, gw + 0.03, z - 0.03, z, "MAT_Louvre", "FTD")
        z += 0.6


def louvre(mb, a0, a1, z0, z1, gw=-0.12, pitch=0.15):
    mb.rect_w(a0, a1, z0, z1, gw - 0.05, 1, "MAT_Void")
    z = z0 + pitch / 2
    while z < z1:
        mb.face([(a0, gw, z - 0.06), (a1, gw, z - 0.06), (a1, gw + 0.05, z + 0.04), (a0, gw + 0.05, z + 0.04)],
                (0, 1, 0.6), "MAT_Louvre")
        z += pitch


def band(mb, a0, a1, z0, z1, out=0.05, m="MAT_CastStone", sides="FTDLR"):
    mb.box(a0, a1, 0, out, z0, z1, m, sides)


def offset_poly(poly, d):
    """Offset a convex CCW polygon (u, v) outward by d."""
    n = len(poly)
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = (y1 - y0) / L, -(x1 - x0) / L
        lines.append(((x0 + nx * d, y0 + ny * d), (x1 - x0, y1 - y0)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


def ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    return poly if a > 0 else poly[::-1]


def ring_band(mb, poly, z0, z1, out, m, top=True, bottom=True, base_out=0.0, gaps=None):
    """Closed band around a convex polygon (G u, v), from offset base_out to out, z0..z1.

    gaps: {edge index: [(t0, t1), ...]} parametric spans along an edge (0..1) left open (door openings)."""
    P = ccw(poly)
    o = offset_poly(P, out)
    i_ = offset_poly(P, base_out) if base_out else P
    n = len(P)
    cu = sum(p[0] for p in P) / n
    cv = sum(p[1] for p in P) / n
    gaps = gaps or {}

    def lerp(a, b, t):
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

    for k in range(n):
        j = (k + 1) % n
        mu, mv = (o[k][0] + o[j][0]) / 2 - cu, (o[k][1] + o[j][1]) / 2 - cv
        spans, t = [], 0.0
        for g0, g1 in sorted(gaps.get(k, [])):
            spans.append((t, g0))
            t = g1
        spans.append((t, 1.0))
        for t0, t1 in spans:
            if t1 - t0 < 1e-4:
                continue
            ok, oj = lerp(o[k], o[j], t0), lerp(o[k], o[j], t1)
            ik, ij = lerp(i_[k], i_[j], t0), lerp(i_[k], i_[j], t1)
            mb.face([(ok[0], ok[1], z0), (oj[0], oj[1], z0), (oj[0], oj[1], z1), (ok[0], ok[1], z1)], (mu, mv, 0), m)
            if top:
                mb.face([(ik[0], ik[1], z1), (ij[0], ij[1], z1), (oj[0], oj[1], z1), (ok[0], ok[1], z1)], (0, 0, 1), m)
            if bottom:
                mb.face([(ik[0], ik[1], z0), (ij[0], ij[1], z0), (oj[0], oj[1], z0), (ok[0], ok[1], z0)], (0, 0, -1), m)
            for tt, sg in ((t0, -1), (t1, 1)):
                if 0 < tt < 1:
                    a_, b_ = lerp(i_[k], i_[j], tt), lerp(o[k], o[j], tt)
                    d_ = (o[j][0] - o[k][0], o[j][1] - o[k][1])
                    mb.face([(a_[0], a_[1], z0), (b_[0], b_[1], z0), (b_[0], b_[1], z1), (a_[0], a_[1], z1)],
                            (sg * d_[0], sg * d_[1], 0), m)


def beam(mb, p0, p1, s, m):
    """Square beam (side s) between two G-frame points (u, v, z); 4 side faces."""
    a, b = Vector(p0), Vector(p1)
    t = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
    n1 = t.cross(up).normalized() * (s / 2)
    n2 = t.cross(n1).normalized() * (s / 2)
    cs = [n1 + n2, n1 - n2, -n1 - n2, -n1 + n2]
    for k in range(4):
        c0, c1 = cs[k], cs[(k + 1) % 4]
        mb.face([tuple(a + c0), tuple(b + c0), tuple(b + c1), tuple(a + c1)], tuple((c0 + c1)), m)


def grade_min(side, p, a0, a1, w=1.2):
    pts = [a0 + (a1 - a0) * i / 20 for i in range(21)]
    if side in "WE":
        uu = p - w if side == "W" else p + w
        return min(gz(uu, a) for a in pts)
    vv = p - w if side == "S" else p + w
    return min(gz(a, vv) for a in pts)


# ================================================================== WEST: Hamerschlag Dr
# ---- M_Main west face (u -55.0), v -194.75 .. -168.8, plaza parapet top -3.40
WM = frame("W", -55.0)
mb, tr, wn = MB(WM), MB(WM), MB(WM)
A0, A1 = -194.75, -168.8
g0 = grade_min("W", -55.0, A0, A1)
ZB = g0 - 1.0
TOPW = -3.40
ROLL = (-193.1, -190.1, -14.0, -10.4)
# (review fix 5: no man door here; Street View shows a split-face pier between the grey door and the tower)
LOUV = (-189.7, -188.8, -13.4, -11.0)
holes = [(TUN["v0"], TUN["v1"], ZB, TUN["crown"], {"jamb": "MAT_Void", "nosill": True, "nohead": True}),
         (ROLL[0], ROLL[1], ZB, ROLL[3], {"nosill": True}),
         (LOUV[0], LOUV[1], LOUV[2], LOUV[3])]
skin(mb, A0, A1, ZB, TOPW, holes, top_cap="MAT_CastStone", end_caps=(True, True))
spandrels(mb, TUN["v0"], TUN["v1"], TUN["spring"], TUN["crown"], "MAT_BuffBrick", soffit="MAT_Concrete")
rollup(wn, ROLL[0], ROLL[1], gz(-56, -191.6), ROLL[3])
louvre(wn, LOUV[0], LOUV[1], LOUV[2], LOUV[3])
# rough stone base (1.2 m) broken by the openings, rose-tan band over the arch, reveal bands, coping
for a, b in ((A0, ROLL[0]), (ROLL[1], TUN["v0"]), (TUN["v1"], A1)):
    tr.box(a, b, 0, 0.06, ZB, g0 + 1.2, "MAT_SplitFaceBlock", "FT")
tr.box(A0, A1, 0, 0.05, TUN["crown"] + 0.05, TUN["crown"] + 0.75, "MAT_CastStone", "FTD")
for zb_ in (-7.4, -5.9):
    tr.box(A0, A1, 0, 0.03, zb_, zb_ + 0.10, "MAT_CastStone", "FTD")
tr.box(A0 - 0.1, A1, -1.0, 0.08, TOPW + 0.03, TOPW + 0.15, "MAT_CastStone", "FTDLR")   # 3 cm over the parapet
tr.box(ROLL[0] - 0.15, ROLL[1] + 0.15, 0, 0.35, ROLL[3], ROLL[3] + 0.55, "MAT_MetalPanel", "FTDLR")   # door hood
# steel H-piles of the retaining wall at the north end (Street View from the CIC garage)
for a in (-173.9, -171.6, -169.3):
    tr.box(a - 0.15, a + 0.15, 0, 0.30, ZB, -8.6, "MAT_RailSteel", "FLRT")
emit("FAC_MainW_Skin", mb, "FACADE_WEST")
emit("FAC_MainW_Trim", tr, "FACADE_WEST")
emit("FAC_MainW_Doors", wn, "FACADE_WEST", nocollide=True)
COUNT["MainW"] = "tunnel, roll-up, door, louvre"

# ---- tower: west face skin with the tall arched window; bands wrapping all 8 faces
T_OUT = chamfer_rect(T_U0, T_U1, T_V0, T_V1, T_K)                    # from massing.py
TW = frame("W", T_U0)
mb, wn = MB(TW), MB(TW)
TA0, TA1 = T_V0 + T_K, T_V1 - T_K
tg = min(gz(T_U0 - 1.2, a) for a in (TA0, (TA0 + TA1) / 2, TA1))
TZB = min(tg, min(gz(u, v) for u, v in T_OUT)) - 1.0
AW = dict(a0=-203.3, a1=-198.9, sill=-7.0, gb=-2.2, spring=-0.8)
AW["crown"] = AW["spring"] + (AW["a1"] - AW["a0"]) / 2
skin(mb, TA0, TA1, TZB, Z_TDECK - 0.3, [(AW["a0"], AW["a1"], AW["sill"], AW["crown"], {"nohead": True})],
     top_cap=None, end_caps=(True, True))
P = spandrels(mb, AW["a0"], AW["a1"], AW["spring"], AW["crown"], "MAT_BuffBrick")
# glazing: glass block below gb, clear arched lights above, light frames
GW = -0.20
wn.rect_w(AW["a0"], AW["a1"], AW["sill"], AW["gb"], GW, 1, "MAT_GlassLight")
wn.rect_w(AW["a0"], AW["a1"], AW["gb"], AW["spring"], GW, 1, "MAT_Glass")
am = (AW["a0"] + AW["a1"]) / 2
for i in range(len(P) - 1):
    wn.face([(am, GW, AW["spring"]), (P[i][0], GW, P[i][1]), (P[i + 1][0], GW, P[i + 1][1])], (0, 1, 0), "MAT_Glass")
_, zc0, R = arch_geom(AW["a0"], AW["a1"], AW["spring"], AW["crown"])
Q = arc_pts(am, zc0, R - 0.12, AW["spring"], len(P) - 1)
for i in range(len(P) - 1):
    wn.face([(P[i][0], GW + 0.06, P[i][1]), (P[i + 1][0], GW + 0.06, P[i + 1][1]),
             (Q[i + 1][0], GW + 0.06, Q[i + 1][1]), (Q[i][0], GW + 0.06, Q[i][1])], (0, 1, 0), "MAT_WhiteSteel")
for k in (1, 2, 3):                                                   # 3 mullions, full height to the arch
    a = AW["a0"] + (AW["a1"] - AW["a0"]) * k / 4
    ztop = zc0 + math.sqrt(R * R - (a - am) ** 2) - 0.1
    wn.box(a - 0.05, a + 0.05, GW, GW + 0.07, AW["sill"], ztop, "MAT_WhiteSteel", "FLR")
for z in (AW["sill"], AW["gb"], AW["spring"]):                        # sill, glass-block head, spring transoms
    wn.box(AW["a0"], AW["a1"], GW, GW + 0.07, z - 0.06, z + 0.06, "MAT_WhiteSteel", "FTD")
for a in [AW["a0"] + 0.55 * i for i in range(1, 8)]:                  # glass-block joints
    wn.box(a - 0.015, a + 0.015, GW, GW + 0.02, AW["sill"], AW["gb"], "MAT_WhiteSteel", "F")
z = AW["sill"] + 0.55
while z < AW["gb"] - 0.1:
    wn.box(AW["a0"], AW["a1"], GW, GW + 0.02, z - 0.015, z + 0.015, "MAT_WhiteSteel", "F")
    z += 0.55
emit("FAC_TowerW_Skin", mb, "FACADE_WEST")
emit("FAC_TowerW_Window", wn, "FACADE_WEST", nocollide=True)
COUNT["TowerW"] = "1 arched window (glass block + arched lights)"

tr = MB()
# N face = edge 4 of chamfer_rect, (u1-k, v1) -> (u0+k, v1) running west; leave the roll-up door open
_n0, _n1 = T_U1 - T_K, T_U0 + T_K
_tg = tuple(sorted(((TDOOR[1] - _n0) / (_n1 - _n0), (TDOOR[0] - _n0) / (_n1 - _n0))))
ring_band(tr, T_OUT, TZB, tg + 1.5, 0.06, "MAT_SplitFaceBlock", bottom=False, gaps={4: [_tg]})  # stone base
ring_band(tr, T_OUT, AW["sill"] - 0.45, AW["sill"] - 0.15, 0.08, "MAT_CastStone")      # sill-line band
for zb_ in (-0.8, -0.1, 0.6, 1.3):                                                     # upper reveal bands
    ring_band(tr, T_OUT, zb_, zb_ + 0.10, 0.03, "MAT_CastStone")
ring_band(tr, T_OUT, Z_TDECK - 0.3, Z_TDECK + 0.03, 0.12, "MAT_CastStone")             # deck cornice (fix 9a)
# steel screen frame: posts at the corners + mid-edges, mid + top rails, light grey (review fix 4: Street View h125
# shows an open guard frame over a solid upstand, see-through to the cooling unit)
SP = []
for k in range(len(T_OUT)):
    p, q = T_OUT[k], T_OUT[(k + 1) % len(T_OUT)]
    SP += [p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)]
cu = sum(p[0] for p in T_OUT) / len(T_OUT)
cv = sum(p[1] for p in T_OUT) / len(T_OUT)
det = MB()
for (u, v) in SP:
    L = math.hypot(u - cu, v - cv)
    uu, vv = u + 0.08 * (u - cu) / L, v + 0.08 * (v - cv) / L
    det.box(uu - 0.08, uu + 0.08, vv - 0.08, vv + 0.08, Z_TDECK + 0.03, Z_TSCREEN + 0.15, "MAT_MetalPanel", "FBLRT")
ring_band(det, T_OUT, Z_TSCREEN, Z_TSCREEN + 0.15, 0.10, "MAT_MetalPanel")
ring_band(det, T_OUT, 4.20, 4.30, 0.10, "MAT_MetalPanel")
ring_band(tr, T_OUT, Z_TUPSTAND, Z_TUPSTAND + 0.06, 0.04, "MAT_CastStone")              # upstand coping lip
emit("FAC_Tower_Bands", tr, "FACADE_WEST")
# review fix 5: tower N face (v -194.75, street side u -58.95..-55.0): brown roll-up door in a 0.3 m recess (cut in
# M_Tower above), hood, and two tall narrow windows over it (Street View Sep 2023, h75 / h125; +-0.5 m)
TN = frame("N", T_V1)
tn, tnt = MB(TN), MB(TN)
tdz = gz(-56.8, -193.6)
rollup(tn, TDOOR[0], TDOOR[1], tdz, TDOOR[2], gw=-0.25, m="MAT_DarkBronze")
tnt.box(TDOOR[0] - 0.15, TDOOR[1] + 0.15, 0, 0.35, TDOOR[2], TDOOR[2] + 0.55, "MAT_MetalPanel", "FTDLR")
for z0_, z1_ in ((-7.0, -5.2), (-2.7, -0.95)):
    win(tn, -56.4, -55.6, z0_, z1_, cols=1, rows=1, gw=0.03)
    tnt.box(-56.5, -55.5, 0, 0.10, z0_ - 0.12, z0_, "MAT_CastStone", "FTLR")
emit("FAC_TowerN_Door", tn, "FACADE_WEST", nocollide=True)
emit("FAC_TowerN_Trim", tnt, "FACADE_WEST")
emit("FAC_Tower_ScreenFrame", det, "SCREEN_DETAIL", nocollide=True)

# ---- NW cooler: platform steel, legs, teal generator, louvre band
CL = chamfer_rect(-64.6, -56.3, -181.2, -175.0, 1.2)
cg = min(gz(u, v) for u, v in CL)
c = MB()
# (offsets kept to 2.5 cm: the unit's north edge is 4 cm from a lidar cell centre, see NOTES "Facades")
ring_band(c, CL, COOL_DECK - 0.35, COOL_DECK + 0.05, 0.025, "MAT_RailSteel")
ring_band(c, CL, -9.9, -7.4, 0.02, "MAT_Louvre", top=False, bottom=False)
for (u, v) in ((-64.2, -180.0), (-64.2, -176.2), (-60.45, -180.8), (-60.45, -175.4), (-56.7, -180.0), (-56.7, -176.2)):
    c.box(u - 0.13, u + 0.13, v - 0.13, v + 0.13, cg - 0.5, COOL_DECK - 0.35, "MAT_RailSteel", "FBLR")
c.box(-63.4, -57.6, -180.0, -176.2, cg - 0.5, gz(-60.5, -178.1) + 2.3, "MAT_SteelTeal", "FBLRT")
emit("FAC_CoolerNW_Platform", c, "FACADE_WEST")

# ================================================================== SOUTH: service yard
SM = frame("S", SH_VS)
mb, tr, wn = MB(SM), MB(SM), MB(SM)
SA0, SA1 = -45.3, -22.0
sg = grade_min("S", SH_VS, SA0, SA1)
SZB = sg - 1.0
SZT = -6.29
BASE_TOP = -9.0
LV = (-37.2, -33.0, -11.0, -9.4)
holes = [(LV[0], LV[1], LV[2], LV[3])]
skin(mb, SA0, SA1, SZB, SZT, holes, top_cap="MAT_BuffBrick", end_caps=(True, True))
louvre(wn, *LV)
tr.box(SA0, SA1, 0, 0.06, SZB, BASE_TOP - 0.25, "MAT_SplitFaceBlock", "FT")
for a, b in ((SA0, LV[0]), (LV[1], SA1)):
    tr.box(a, b, 0, 0.08, BASE_TOP - 0.25, BASE_TOP, "MAT_CastStone", "FTD")
tr.box(LV[0], LV[1], 0, 0.08, BASE_TOP - 0.25, BASE_TOP, "MAT_CastStone", "FTD")
for zb_ in (-8.0, -7.0):
    tr.box(SA0, SA1, 0, 0.03, zb_, zb_ + 0.10, "MAT_CastStone", "FTD")
tr.box(SA0, SA1 + 0.3, 0, 0.35, SZT - 0.28, SZT + 0.02, "MAT_CopperRoof", "FTDLR")              # eave gutter
for a in (SA0 + 0.35, SA1 - 0.35):
    tr.cyl(a, 0.15, 0.07, sg - 0.3, SZT - 0.28, "MAT_CopperRoof", seg=6)
emit("FAC_ShopS_Skin", mb, "FACADE_SOUTH")
emit("FAC_ShopS_Trim", tr, "FACADE_SOUTH")
emit("FAC_ShopS_Louvre", wn, "FACADE_SOUTH", nocollide=True)
COUNT["ShopS"] = "1 louvre"

# ================================================================== EAST: drive-through gable, aisle, wing north end
# ---- cross gable east end (u 3.2), v -220.0 .. -209.2, eave 1.42, ridge 4.12 at v -214.6
EM = frame("E", 3.2)
mb, tr, wn = MB(EM), MB(EM), MB(EM)
EA0, EA1 = CR_V0, CR_V1
eg = grade_min("E", 3.2, EA0, EA1)
EZB = eg - 1.0
EZE = zline(EW_ZR, 0.5, CR_VR - CR_V0)                                 # 1.42
BW_ = (-216.8, -212.4, -2.9, 0.7)                                       # big gridded window over the canopy
holes = [(DT["v0"], DT["v1"], EZB, DT["top"], {"jamb": "MAT_Void", "nosill": True, "head": "MAT_Void"}),
         (BW_[0], BW_[1], BW_[2], BW_[3])]
skin(mb, EA0, EA1, EZB, EZE, holes, end_caps=(True, True))
gable_skin(mb, EA0, EA1, EZE, CR_VR, EW_ZR, 0.5)
win(wn, *BW_, cols=6, rows=3)
# lunette in the pediment (proud glass + frame ring)
LU = dict(am=CR_VR, zs=1.75, r=1.45)
pts = [(LU["am"] + LU["r"] * math.cos(math.pi * (1 - i / 12)), LU["zs"] + LU["r"] * math.sin(math.pi * (1 - i / 12)))
       for i in range(13)]
for i in range(12):
    wn.face([(LU["am"], 0.07, LU["zs"]), (pts[i][0], 0.07, pts[i][1]), (pts[i + 1][0], 0.07, pts[i + 1][1])],
            (0, 1, 0), "MAT_Glass")
    qi = (LU["am"] + (pts[i][0] - LU["am"]) * 0.9, LU["zs"] + (pts[i][1] - LU["zs"]) * 0.9)
    qj = (LU["am"] + (pts[i + 1][0] - LU["am"]) * 0.9, LU["zs"] + (pts[i + 1][1] - LU["zs"]) * 0.9)
    wn.face([(pts[i][0], 0.09, pts[i][1]), (pts[i + 1][0], 0.09, pts[i + 1][1]), (qj[0], 0.09, qj[1]),
             (qi[0], 0.09, qi[1])], (0, 1, 0), "MAT_WhiteSteel")
wn.box(LU["am"] - LU["r"] - 0.1, LU["am"] + LU["r"] + 0.1, 0, 0.14, LU["zs"] - 0.12, LU["zs"], "MAT_CastStone", "FTDLR")
for ang in (math.pi / 4, math.pi / 2, 3 * math.pi / 4):
    ca, sa = math.cos(ang), math.sin(ang)
    t = 0.04
    q = [(LU["am"] - sa * t, LU["zs"] + ca * t), (LU["am"] + ca * LU["r"] * 0.9 - sa * t, LU["zs"] + sa * LU["r"] * 0.9 + ca * t),
         (LU["am"] + ca * LU["r"] * 0.9 + sa * t, LU["zs"] + sa * LU["r"] * 0.9 - ca * t), (LU["am"] + sa * t, LU["zs"] - ca * t)]
    wn.face([(p[0], 0.08, p[1]) for p in q], (0, 1, 0), "MAT_WhiteSteel")
# canopy over the portal: arched fascia, curved soffit, flat top, diagonal struts (Street View)
CN = dict(v0=DT["v0"] - 0.7, v1=DT["v1"] + 0.7, out=1.6, top=-4.15, lo_end=-5.75, lo_mid=-5.2)
cm = MB(EM)
n = 8
prof = []
for i in range(n + 1):
    t = i / n
    a = CN["v0"] + (CN["v1"] - CN["v0"]) * t
    prof.append((a, CN["lo_end"] + (CN["lo_mid"] - CN["lo_end"]) * math.sin(math.pi * t)))
for i in range(n):
    (pa, za), (pb, zb) = prof[i], prof[i + 1]
    cm.face([(pa, CN["out"], za), (pb, CN["out"], zb), (pb, CN["out"], CN["top"]), (pa, CN["out"], CN["top"])],
            (0, 1, 0), "MAT_BuffBrick")
    cm.face([(pa, 0, za), (pb, 0, zb), (pb, CN["out"], zb), (pa, CN["out"], za)], (0, 0, -1), "MAT_CastStone")
cm.rect_z(CN["v0"], CN["v1"], 0, CN["out"], CN["top"], 1, "MAT_Concrete")
cm.face([(CN["v0"], 0, CN["lo_end"]), (CN["v0"], CN["out"], CN["lo_end"]), (CN["v0"], CN["out"], CN["top"]),
         (CN["v0"], 0, CN["top"])], (-1, 0, 0), "MAT_BuffBrick")
cm.face([(CN["v1"], 0, CN["lo_end"]), (CN["v1"], CN["out"], CN["lo_end"]), (CN["v1"], CN["out"], CN["top"]),
         (CN["v1"], 0, CN["top"])], (1, 0, 0), "MAT_BuffBrick")
emit("FAC_CrossE_Canopy", cm, "FACADE_EAST")
st = MB()
for a in (CN["v0"] + 0.25, CN["v1"] - 0.25):
    beam(st, (3.2 + CN["out"] - 0.2, a, CN["lo_end"] + 0.05), (3.2 + 0.05, a, CN["lo_end"] - 2.4), 0.22, "MAT_BuffBrick")
emit("FAC_CrossE_Struts", st, "FACADE_EAST", nocollide=True)
# portal piers' split-face base, bands, rake coping
for a, b in ((EA0, DT["v0"]), (DT["v1"], EA1)):
    tr.box(a, b, 0, 0.06, EZB, eg + 1.0, "MAT_SplitFaceBlock", "FT")
tr.box(EA0, EA1, 0, 0.04, -3.45, -3.30, "MAT_CastStone", "FTD")
tr.box(EA0, EA1, 0, 0.08, EZE - 0.25, EZE, "MAT_CastStone", "FTDLR")
emit("FAC_CrossE_Skin", mb, "FACADE_EAST")
emit("FAC_CrossE_Trim", tr, "FACADE_EAST")
emit("FAC_CrossE_Windows", wn, "FACADE_EAST", nocollide=True)
# painted clearance sign over the portal (Street View: dark lettering on the wall; drawn as a sign panel)
sgn = MB(EM)
sgn.box(-215.3, -213.9, 0, 0.04, -4.05, -3.55, "MAT_SignPanel")
ob = emit("SIGN_1", sgn, "FACADE_EAST", nocollide=True)
ob["text"] = "^^Overhead Clearance\n13'9\""
COUNT["CrossE"] = "drive-through portal + canopy, 6x3 window, lunette, sign"

# ---- east aisle wall (u 1.1 / bay 2.6): split-face base, band, eave gutter, downspouts (no openings seen)
tr = MB()
for (u, v0, v1, ze) in ((1.1, -222.5, -220.0, -1.04), (1.1, -209.2, -201.0, -1.04), (2.6, -201.0, -193.5, -1.84),
                        (1.1, -193.5, -182.3, -1.04)):
    g = min(gz(u + 1.2, v0 + (v1 - v0) * k / 6) for k in range(7))
    tr.box(u, u + 0.06, v0, v1, g - 1.0, g + 1.0, "MAT_SplitFaceBlock", "FT")
    tr.box(u, u + 0.04, v0, v1, -3.45, -3.30, "MAT_CastStone", "FTD")
    tr.box(u - 0.05, u + 0.30, v0, v1, ze - 0.28, ze + 0.02, "MAT_CopperRoof", "FTD")
for v in (-222.2, -201.3, -182.6):
    tr.cyl(1.25, v, 0.07, gz(2.3, v) - 0.3, -1.3, "MAT_CopperRoof", seg=6)
emit("FAC_AisleE_Trim", tr, "FACADE_EAST")

# ---- wing north gable end (v -182.3), u -13.9 .. -3.4: fanlight, 2 windows + door, base, eave cornice
NM = frame("N", EW_V1)
mb, tr, wn = MB(NM), MB(NM), MB(NM)
NA0, NA1 = EW_U0, EW_UE
ng = grade_min("N", EW_V1, NA0, NA1)
NZB = ng - 1.0
NZE = zline(EW_ZR, EW_K, EW_UR - EW_U0)                             # 1.33
WN = [(-12.3, -10.9, -2.9, -0.7), (-6.4, -5.0, -2.9, -0.7)]
DN = (-9.5, -7.8, ng, ng + 2.5)
FAN = (-11.0, -6.28, NZE)                                          # fanlight a0, a1, spring (semicircle)
holes = [(w_[0], w_[1], w_[2], w_[3]) for w_ in WN] + [(DN[0], DN[1], NZB, DN[3], {"nosill": True})]
skin(mb, NA0, NA1, NZB, NZE, holes, end_caps=(True, False))
gable_skin(mb, NA0, NA1, NZE, EW_UR, EW_ZR, EW_K)
for w_ in WN:
    win(wn, *w_, cols=2, rows=2)
door(wn, DN[0], DN[1], DN[2], DN[3], m="MAT_Glass", leaves=2)
wn.box(DN[0], DN[1], -0.15, -0.08, DN[3] - 0.1, DN[3], "MAT_WhiteSteel", "FD")
# review fix 7: the fanlight springs from the eave cornice (spring 1.33, crown 3.69, under the 4.12 ridge), so the
# cornice runs unbroken under it; glass, frame ring and spokes are all proud of the gable skin on one plane each.
fa_m = (FAN[0] + FAN[1]) / 2
fr = (FAN[1] - FAN[0]) / 2
NS = 14
arc = [(fa_m + fr * math.cos(math.pi * (1 - i / NS)), FAN[2] + fr * math.sin(math.pi * (1 - i / NS))) for i in range(NS + 1)]
for i in range(NS):
    (pa, za), (pb, zb) = arc[i], arc[i + 1]
    wn.face([(fa_m, 0.03, FAN[2]), (pa, 0.03, za), (pb, 0.03, zb)], (0, 1, 0), "MAT_Glass")
    qa = (fa_m + (pa - fa_m) * 0.93, FAN[2] + (za - FAN[2]) * 0.93)
    qb = (fa_m + (pb - fa_m) * 0.93, FAN[2] + (zb - FAN[2]) * 0.93)
    wn.face([(pa, 0.07, za), (pb, 0.07, zb), (qb[0], 0.07, qb[1]), (qa[0], 0.07, qa[1])], (0, 1, 0), "MAT_WhiteSteel")
for ang in (math.pi / 6, math.pi / 3, math.pi / 2, 2 * math.pi / 3, 5 * math.pi / 6):
    ca, sa = math.cos(ang), math.sin(ang)
    t = 0.04
    p0 = (fa_m + ca * 0.35, FAN[2] + sa * 0.35)
    p1 = (fa_m + ca * fr * 0.93, FAN[2] + sa * fr * 0.93)
    wn.face([(p0[0] - sa * t, 0.06, p0[1] + ca * t), (p1[0] - sa * t, 0.06, p1[1] + ca * t),
             (p1[0] + sa * t, 0.06, p1[1] - ca * t), (p0[0] + sa * t, 0.06, p0[1] - ca * t)], (0, 1, 0), "MAT_WhiteSteel")
hub = [(fa_m + 0.35 * math.cos(math.pi * (1 - i / 6)), FAN[2] + 0.35 * math.sin(math.pi * (1 - i / 6))) for i in range(7)]
for i in range(6):
    wn.face([(fa_m, 0.065, FAN[2]), (hub[i][0], 0.065, hub[i][1]), (hub[i + 1][0], 0.065, hub[i + 1][1])], (0, 1, 0),
            "MAT_WhiteSteel")
tr.box(NA0, NA1, 0, 0.06, NZB, ng + 0.9, "MAT_SplitFaceBlock", "FT")
for w_ in WN:
    tr.box(w_[0] - 0.08, w_[1] + 0.08, 0, 0.08, w_[2] - 0.12, w_[2], "MAT_CastStone", "FTDLR")
tr.box(NA0, NA1, 0, 0.10, NZE - 0.30, NZE, "MAT_CastStone", "FTD")
emit("FAC_WingN_Skin", mb, "FACADE_NORTH")
emit("FAC_WingN_Trim", tr, "FACADE_NORTH")
emit("FAC_WingN_Windows", wn, "FACADE_NORTH", nocollide=True)
COUNT["WingN"] = "fanlight, 2 windows, glass double door"

# ---- wing west face over the roof walk (u -13.9, deck -0.19, eave 1.33): short windows (proud), cross-gable door
WW = frame("W", EW_U0)
wn, tr = MB(WW), MB(WW)
ww = [-226.9, -223.0] + [-207.2 + 3.25 * k for k in range(8)]
for a in ww:
    win(wn, a - 0.75, a + 0.75, 0.05, 1.05, cols=2, rows=1, gw=0.02)
    wn.box(a - 0.85, a + 0.85, 0, 0.10, -0.05, 0.05, "MAT_CastStone", "FTLR")
# door under the cross-gable pediment over the walk + lunette above
door(wn, -215.4, -213.8, -0.19, 1.30, m="MAT_Glass", gw=0.02, leaves=2)
wn.box(-215.55, -213.65, 0, 0.10, 1.30, 1.42, "MAT_WhiteSteel", "FTDLR")
lu = [(-214.6 + 1.0 * math.cos(math.pi * (1 - i / 10)), 1.75 + 1.0 * math.sin(math.pi * (1 - i / 10))) for i in range(11)]
for i in range(10):
    wn.face([(-214.6, 0.03, 1.75), (lu[i][0], 0.03, lu[i][1]), (lu[i + 1][0], 0.03, lu[i + 1][1])], (0, 1, 0), "MAT_Glass")
wn.box(-215.7, -213.5, 0, 0.10, 1.63, 1.75, "MAT_CastStone", "FTDLR")
tr.box(EW_V0, CR_V0, 0, 0.30, NZE - 0.25, NZE + 0.03, "MAT_CopperRoof", "FTDLR")
tr.box(CR_V1, EW_V1, 0, 0.30, NZE - 0.25, NZE + 0.03, "MAT_CopperRoof", "FTDLR")
emit("FAC_WingW_Windows", wn, "FACADE_WEST", nocollide=True)
emit("FAC_WingW_Trim", tr, "FACADE_WEST")
COUNT["WingW"] = f"{len(ww)} windows, door + lunette"

# ---- roof walk (M_Loggia, top -0.19): parapet runs where the lidar has them, pipe rail elsewhere, coping
LG = MB()
ZD = -0.19
for v0, v1 in ((-202.0, -191.0), (-219.0, -209.0)):
    LG.box(-18.35, -18.05, v0, v1, ZD, ZD + 1.0, "MAT_CastStone")
rails = [(-229.0, -219.0), (-209.0, -202.0), (-191.0, -182.3)]
RL = MB()
for v0, v1 in rails:
    RL.box(-18.30, -18.22, v0, v1, ZD + 1.0, ZD + 1.07, "MAT_RailSteel", "LRTD")
    RL.box(-18.30, -18.22, v0, v1, ZD + 0.5, ZD + 0.55, "MAT_RailSteel", "LRTD")
    v = v0
    while v <= v1 + 1e-6:
        RL.box(-18.31, -18.21, v - 0.04, v + 0.04, ZD, ZD + 1.07, "MAT_RailSteel", "FBLR")
        v += 1.8
RL.box(-18.35, -13.9, -229.0, -228.92, ZD + 1.0, ZD + 1.07, "MAT_RailSteel", "FBTD")
LG.box(-18.45, -13.9, -229.1, -182.3, ZD - 0.35, ZD, "MAT_CastStone", "BDL")              # deck edge coping
lg_g = min(gz(-19.5, v) for v in (-185.0, -195.0, -205.0))
LG.box(-18.41, -18.35, -208.6, -182.3, lg_g - 1.0, lg_g + 1.0, "MAT_SplitFaceBlock", "LT")
# review fix 11: the 1 m walled planter on the walk (lidar walls 0.9-1.0 at v -194.4..-195.2 / -197.8..-198.6,
# soil 0.25 between, u -17.7..-15.3)
for (a0_, a1_, b0_, b1_) in ((-17.6, -15.3, -198.6, -198.35), (-17.6, -15.3, -194.65, -194.4),
                             (-17.6, -17.35, -198.35, -194.65), (-15.55, -15.3, -198.35, -194.65)):
    LG.box(a0_, a1_, b0_, b1_, ZD, 0.95, "MAT_CastStone", "FBTLR")
LG.box(-17.35, -15.55, -198.35, -194.65, ZD, 0.25, "MAT_DarkBronze", "T")                  # soil / planting
# review fix 1: the lane deck south of the shop (M_LaneDeck): W parapet with a cast-stone cap (lidar top -3.3),
# and a cast-stone lintel over the yard-road portal in its retaining wall
LD = MB()
LD.box(-21.6, -21.15, -227.5, -208.6, -4.42, -3.42, "MAT_Concrete", "FBLR")
LD.box(-21.68, -21.07, -227.5, -208.6, -3.42, -3.30, "MAT_CastStone", "FBTDLR")
LD.box(-21.68, -21.6, DT["v0"] - 0.3, DT["v1"] + 0.3, DT["top"] - 0.05, -4.55, "MAT_CastStone", "LTDFB")
emit("FAC_Lane_Parapet", LD, "FACADE_WEST")
# north stub of the walk (top 1.06) railing
for (ua, v0, v1) in ((-18.26, -182.3, -169.0), (-14.30, -176.0, -169.0)):
    RL.box(ua - 0.04, ua + 0.04, v0, v1, 1.06 + 1.0, 1.06 + 1.07, "MAT_RailSteel", "LRTD")
    RL.box(ua - 0.04, ua + 0.04, v0, v1, 1.06 + 0.5, 1.06 + 0.55, "MAT_RailSteel", "LRTD")
    v = v0
    while v <= v1 + 1e-6:
        RL.box(ua - 0.05, ua + 0.05, v - 0.04, v + 0.04, 1.06, 2.13, "MAT_RailSteel", "FBLR")
        v += (v1 - v0) / max(1, round((v1 - v0) / 1.8))
# bridge slab edge coping (M_LoggiaBridge, review fix 6)
LG.box(-18.45, -14.1, -176.0, -168.95, 0.25, 1.06, "MAT_CastStone", "LRDF")
emit("FAC_Walk_Parapets", LG, "FACADE_WEST")
emit("FAC_Walk_Rails", RL, "RAIL_DETAIL", nocollide=True)

# ---- head house at the north end of the walk (white pediment, M_StairN): arched opening face
hh = MB(frame("N", -176.0))
hh.rect_w(-14.55, -13.45, 1.06, 2.6, 0.02, 1, "MAT_Void")
hl = [(-14.0 + 0.55 * math.cos(math.pi * (1 - i / 8)), 2.6 + 0.55 * math.sin(math.pi * (1 - i / 8))) for i in range(9)]
for i in range(8):
    hh.face([(-14.0, 0.02, 2.6), (hl[i][0], 0.02, hl[i][1]), (hl[i + 1][0], 0.02, hl[i + 1][1])], (0, 1, 0), "MAT_Void")
emit("FAC_HeadHouse_Opening", hh, "FACADE_NORTH", nocollide=True)

# ================================================================== NORTH: plaza side
# shop north wall above the plaza (v -194.55, u -45.3 .. -26.7; plaza -4.40 to eave 0.0): glass doors, band
SN = frame("N", SH_VN)
wn, tr = MB(SN), MB(SN)
for a in (-41.0, -31.0):
    door(wn, a - 0.9, a + 0.9, Z_PLAZA, Z_PLAZA + 2.4, m="MAT_Glass", gw=0.02, leaves=2)
    wn.box(a - 1.0, a + 1.0, 0, 0.08, Z_PLAZA + 2.4, Z_PLAZA + 2.55, "MAT_WhiteSteel", "FTDLR")
    for k in (-1, 1):
        wn.box(a + k * 0.95 - 0.05, a + k * 0.95 + 0.05, 0, 0.08, Z_PLAZA, Z_PLAZA + 2.4, "MAT_WhiteSteel", "FLR")
for a in (-44.2, -36.0, -27.8):
    win(wn, a - 0.9, a + 0.9, Z_PLAZA + 1.0, Z_PLAZA + 2.6, cols=2, rows=1, gw=0.02)
tr.box(-45.3, -26.7, 0, 0.05, Z_PLAZA + 3.1, Z_PLAZA + 3.25, "MAT_CastStone", "FTD")
tr.box(-45.3, -26.7, 0, 0.32, -0.28, 0.02, "MAT_CopperRoof", "FTDLR")
tr.box(-45.3, -26.7, 0, 0.06, Z_PLAZA - 0.05, Z_PLAZA + 0.45, "MAT_SplitFaceBlock", "FT")
emit("FAC_ShopN_Doors", wn, "FACADE_NORTH", nocollide=True)
emit("FAC_ShopN_Trim", tr, "FACADE_NORTH")
# plaza planters (concrete, 0.6 m; lidar median 1-3 m of shrubs / trees in the north half)
pl = MB()
for (u0, u1, v0, v1) in ((-41.0, -37.0, -186.0, -173.5), (-34.0, -26.5, -187.0, -178.0)):
    pl.box(u0, u1, v0, v1, Z_PLAZA - 0.2, Z_PLAZA + 0.6, "MAT_Concrete", "FBLRT")
emit("FAC_Plaza_Planters", pl, "FACADE_NORTH")

# ================================================================== ROOFS
RD = MB()       # standing-seam ribs (detail, no collision)
RG = MB()       # ridge caps, rake trims, skylight, raised pediment, cooling-tower parts


def rib(mb, p0, p1, w=0.05, h=0.045):
    """Standing-seam rib along the roof from p0 to p1 (G u, v, z), raised h."""
    a, b = Vector(p0), Vector(p1)
    t = Vector((b.x - a.x, b.y - a.y, 0))
    if t.length < 0.2:
        return
    t.normalize()
    n_ = Vector((-t.y, t.x, 0)) * (w / 2)
    up_ = Vector((0, 0, h))
    A0, A1, B0, B1 = a - n_, a + n_, b - n_, b + n_
    mb.face([tuple(A0 + up_), tuple(B0 + up_), tuple(B1 + up_), tuple(A1 + up_)], (0, 0, 1), "MAT_CopperRoof")
    mb.face([tuple(A0), tuple(B0), tuple(B0 + up_), tuple(A0 + up_)], tuple(-n_), "MAT_CopperRoof")
    mb.face([tuple(A1), tuple(B1), tuple(B1 + up_), tuple(A1 + up_)], tuple(n_), "MAT_CopperRoof")


SEAM = 0.6
# shop south slope (z = 98.846 + 0.4991 v) from the eave to the ridge / the clipped NE corner; north slope
u = -45.3 + SEAM / 2
nrib = 0
while u < -22.0:
    if u <= -26.7:
        vt = SH_VR
    else:
        vt = -198.3 + (u + 26.7) * (-5.2 / 4.7)
    rib(RD, (u, SH_VS + 0.3, zsh(u, SH_VS + 0.3)), (u, vt, zsh(u, vt)))
    if u <= -26.7:
        rib(RD, (u, SH_VR, zshn(u, SH_VR)), (u, SH_VN, zshn(u, SH_VN)))
    nrib += 1
    u += SEAM
# wing W slope, E slope (+aisle, + bay), skipping the cross-gable band
zw = lambda u_: EW_ZR - EW_K * abs(u_ - EW_UR)  # noqa: E731
v = EW_V0 + SEAM / 2
while v < EW_V1:
    if not (CR_V0 - 0.1 < v < CR_V1 + 0.1):
        rib(RD, (EW_U0, v, zw(EW_U0)), (EW_UR, v, zw(EW_UR)))
        ue = 2.6 if -201.0 < v < -193.5 else (1.1 if v > -222.5 else EW_UE)
        rib(RD, (EW_UR, v, zw(EW_UR)), (ue, v, zw(ue)))
        nrib += 2
    v += SEAM
# cross gable: ribs down both slopes, only where the cross roof is above the wing roof
zc_ = lambda v_: EW_ZR - 0.5 * abs(v_ - CR_VR)  # noqa: E731
u = EW_U0 + SEAM / 2
while u < 3.1:
    dz = EW_K * abs(u - EW_UR) if EW_U0 <= u <= 1.1 else 99.0
    half = min(CR_VR - CR_V0, dz / 0.5) if u <= 1.1 else CR_VR - CR_V0
    if u < EW_UE and u > EW_U0:
        half = min(half, EW_K * abs(u - EW_UR) / 0.5)
    if half > 0.3:
        rib(RD, (u, CR_VR - half, zc_(CR_VR - half)), (u, CR_VR, EW_ZR))
        rib(RD, (u, CR_VR, EW_ZR), (u, CR_VR + half, zc_(CR_VR + half)))
        nrib += 2
    u += SEAM
emit("FAC_Roof_Seams", RD, "ROOF_DETAIL", nocollide=True)

# ridge caps
RG.box(EW_UR - 0.15, EW_UR + 0.15, EW_V0, EW_V1, EW_ZR - 0.05, EW_ZR + 0.10, "MAT_CopperRoof", "FBTLR")
RG.box(EW_U0, 3.2, CR_VR - 0.15, CR_VR + 0.15, EW_ZR - 0.05, EW_ZR + 0.10, "MAT_CopperRoof", "FBTLR")
RG.box(-45.3, -26.7, SH_VR - 0.15, SH_VR + 0.15, Z_SHR - 0.05, Z_SHR + 0.10, "MAT_CopperRoof", "FBTLR")
# raised pediment / parapet gable on the cross gable's east end (lidar 0.5-0.7 m over the roof there)
PE = MB(frame("E", 3.2))
pz = 0.6
pr = [(CR_V0, EZE), (CR_VR, EW_ZR), (CR_V1, EZE)]
for (a0, z0), (a1, z1) in zip(pr, pr[1:]):
    for w_, s in ((0.06, 1), (-D, -1)):
        PE.face([(a0, w_, z0), (a1, w_, z1), (a1, w_, z1 + pz), (a0, w_, z0 + pz)], (0, s, 0), "MAT_CastStone")
    sl = (z1 - z0) / (a1 - a0)
    PE.face([(a0, -D, z0 + pz), (a1, -D, z1 + pz), (a1, 0.06, z1 + pz), (a0, 0.06, z0 + pz)], (-sl, 0, 1), "MAT_CastStone")
for a, z0 in ((CR_V0, EZE), (CR_V1, EZE)):
    PE.face([(a, -D, z0), (a, 0.06, z0), (a, 0.06, z0 + pz), (a, -D, z0 + pz)], (1 if a > CR_VR else -1, 0, 0), "MAT_CastStone")
emit("FAC_Roof_CrossPediment", PE, "ROOFS")
# (review fix 8: no skylight strip; the satellite shows unbroken standing seam, the lidar dropout is specular metal)
# cooling tower: 4 fan stacks (rims 8.0-8.55, dark fan wells), the stack on the deck
CT = MB()
for uc in (-58.8 + 11.2 / 4, -58.8 + 3 * 11.2 / 4):
    for vc in (-205.9 + 7.9 / 4, -205.9 + 3 * 7.9 / 4):
        CT.cyl(uc, vc, 1.75, Z_UNIT_TOP, Z_UNIT + 0.55, "MAT_MetalPanel", seg=12)
        CT.cyl(uc, vc, 1.68, Z_UNIT_TOP + 0.05, Z_UNIT + 0.55, "MAT_MetalPanel", seg=12)
        pts_ = [(uc + 1.68 * math.cos(2 * math.pi * i / 12), vc + 1.68 * math.sin(2 * math.pi * i / 12)) for i in range(12)]
        CT.face([(p[0], p[1], Z_UNIT + 0.20) for p in pts_], (0, 0, 1), "MAT_Void")
        pts2 = [(uc + 1.75 * math.cos(2 * math.pi * i / 12), vc + 1.75 * math.sin(2 * math.pi * i / 12)) for i in range(12)]
        for i in range(12):
            j = (i + 1) % 12
            CT.face([(pts_[i][0], pts_[i][1], Z_UNIT + 0.55), (pts_[j][0], pts_[j][1], Z_UNIT + 0.55),
                     (pts2[j][0], pts2[j][1], Z_UNIT + 0.55), (pts2[i][0], pts2[i][1], Z_UNIT + 0.55)], (0, 0, 1),
                    "MAT_MetalPanel")
ring_band(CT, rect(-58.8, -47.6, -205.9, -198.0), Z_TDECK + 0.4, Z_UNIT - 0.7, 0.04, "MAT_Louvre", top=False,
          bottom=False)
CT.cyl(-51.3, -196.6, 0.45, Z_TDECK, 7.2, "MAT_MetalPanel", seg=10, caps=True)
emit("FAC_Roof_CoolingTower", CT, "ROOFS")
emit("FAC_Roof_Trim", RG, "ROOFS")
COUNT["seam_ribs"] = nrib

# ------------------------------------------------------------------ box UVs on the (edited) massing too
for o_ in bpy.data.collections[PFX + "MASSING"].objects:
    bm_ = bmesh.new()
    bm_.from_mesh(o_.data)
    box_uv(bm_)
    bm_.to_mesh(o_.data)
    bm_.free()

# ------------------------------------------------------------------ report + save
dg = bpy.context.evaluated_depsgraph_get()
tot, per = 0, {}
for c in [bpy.data.collections[PFX + "MASSING"]] + list(COLLS.values()):
    n_ = 0
    for o_ in c.objects:
        if o_.type == "MESH":
            e = o_.evaluated_get(dg)
            n_ += sum(len(p.vertices) - 2 for p in e.data.polygons)
    per[c.name] = (len(c.objects), n_)
    tot += n_
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("COUNT", COUNT)
bpy.ops.wm.save_mainfile()

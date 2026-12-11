"""Hillman Library (University of Pittsburgh), PASS 2: facades, roofs, entrances.  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/hillman_library.blend \
        --python blender/reference/hillman_library/src/facades.py

1. re-execs massing.py in-process (no save), so the massing is always fresh (2026 build with the addition);
2. FIN BLOCK: M_Block is split into the top band (23.6..25.62, full lidar outline, the roof), the soffit band
   (9.6..10.4, full outline) and a core set back D = 0.9 m.  Between the bands each face is a PLEATED wall: vertical
   folds, ridges on the lidar line every module, valleys at the core; one narrow slot window per storey sits on each
   slanted face beside the valley, so seen head-on the windows read in pairs (Sep 2026 Forbes Street View);
3. recessed first floor: mullions, transom, stone-clad columns every 3 modules, the Forbes terrace doors, and the
   terrace floor carried in under the soffit to the glazing line (walkable to the doors);
4. podium: Forbes podium wall (base course on the sidewalk grade, ribbon of ground-floor windows, stone panels,
   terrace railing), the ribbed upstand wall behind the Forbes ramp with "HILLMAN LIBRARY" lettering at its west end,
   ramp guard + handrail, the east (Schenley Plaza) arcade glazing, columns and fascia, the east terrace railing;
5. 2025 glass addition: curtain-wall mullions on every floor, white slab-edge bands, white soffits under the
   cantilevers, the main entrance on Schenley Plaza (portal, two pairs of glass doors, transom, landing,
   downlights, "HILLMAN LIBRARY" lettering on the band above), the NE corner doors on Forbes, the L1 patio railing;
6. roof: penthouse louvre panels; box UVs (1 unit = 1 m); report; save.

Plan frame (massing.py): TH = 18.95 deg, u ENE along Forbes, v NNW.  Face-local frame for each wall: s along the
face, w outward (w = 0 on the face), z up.  Materials (8): MAT_Limestone, MAT_Concrete, MAT_RoofMembrane, MAT_Glass,
MAT_GlassBlue, MAT_GreenRoof, MAT_MullionDark, MAT_WhiteMetal (MAT_Paving from the massing is folded into Concrete).
Imagery (reference only, nothing saved or traced): Google Street View Sep 2026 (Forbes Ave head-on and oblique, the
Forbes / Schenley Dr corner) and Nov 2024 (Schenley Dr, the addition's steel frame and the old east face).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP = "hillman_library", "HILLMAN_LIBRARY"
SRC = ROOT / f"blender/reference/{SLUG}/src"

_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
W, dem_at, mbox = NS["W"], NS["dem_at"], NS["box"]
BU0, BU1, BV0, BV1 = NS["BU0"], NS["BU1"], NS["BV0"], NS["BV1"]
B_TOP, B_SOFFIT, INSET = NS["B_TOP"], NS["B_SOFFIT"], NS["INSET"]
T_N, T_W, T_S, T_E, T_E2 = NS["T_N"], NS["T_W"], NS["T_S"], NS["T_E"], NS["T_E2"]
POD_W_U, POD_S_V, POD_N_V, POD_NW_V = NS["POD_W_U"], NS["POD_S_V"], NS["POD_N_V"], NS["POD_NW_V"]
POD_E_U, POD_E2_U, POD_E_SPLIT = NS["POD_E_U"], NS["POD_E2_U"], NS["POD_E_SPLIT"]
RAMP_U0, RAMP_U1 = NS["RAMP_U0"], NS["RAMP_U1"]
A_UW, A_UE_G, A_UE, A_UE_L2 = NS["A_UW"], NS["A_UE_G"], NS["A_UE"], NS["A_UE_L2"]
A_VN_G, A_VN, A_VN_L2, A_VS, A_VS_L2 = NS["A_VN_G"], NS["A_VN"], NS["A_VN_L2"], NS["A_VS"], NS["A_VS_L2"]
A_L1, A_L2, A_TOP = NS["A_L1"], NS["A_L2"], NS["A_TOP"]
L2_NW, L2_NE, L2_SE = NS["L2_NW"], NS["L2_NE"], NS["L2_SE"]
l2_soffit, L2_VERTS, L2_SOFFIT_FACES = NS["l2_soffit"], NS["L2_VERTS"], NS["L2_SOFFIT_FACES"]
SLAB_T, ARC_SET = NS["SLAB_T"], NS["ARC_SET"]
PENT, STAIR_W = NS["PENT"], NS["STAIR_W"]
MASS = bpy.data.collections[TOP + "_MASSING"]
UB, VB = BU1 - INSET, BV1 - INSET          # the old first-floor glazing line where the addition meets the block

Z_R0 = dem_at(RAMP_U0, (POD_NW_V + POD_N_V) / 2) + 0.05


def ramp_z(u):
    """Forbes ramp walking surface (massing M_Ramp_Forbes)."""
    t = min(max((u - RAMP_U0) / (RAMP_U1 - RAMP_U0), 0.0), 1.0)
    return Z_R0 + (T_N - Z_R0) * t


# ------------------------------------------------------------------------------------------------ numbers (facades)
D = 0.90                       # pleat depth: ridge on the lidar line, valley on the core (Street View obliques)
NMOD = 21                      # pleat modules per 62 m face (Sep 2026 head-on Forbes view: ~10.5 from the view axis
                               # at u -785 to the NW corner) -> 2.96 m
Z_BAND0, Z_BAND1 = B_SOFFIT, 10.40         # soffit band (full outline)
Z_TOPB = 23.60                              # top band bottom (full outline above)
WIN_ROWS = [(11.00, 14.30), (15.50, 18.80), (20.00, 23.30)]   # 2nd / 3rd / 4th floor slot windows (4.5 m floors)
WIN_T = (0.55, 0.93)           # window across the slanted face, 0 = ridge, 1 = valley
COL_EVERY = 3                  # first-floor columns every 3 modules (head-on view)
Z_TRANSOM = 8.70               # first-floor clerestory transom

MATS = {
    "MAT_MullionDark": ((0.10, 0.10, 0.10), 0.45, 0.6),   # dark bronze / black anodised frames, rails, doors
    "MAT_WhiteMetal": ((0.86, 0.87, 0.86), 0.35, 0.3),    # the addition's mullions, slab-edge bands, soffits
}
for n, (rgb, rough, metal) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.use_backface_culling = True
_gb = bpy.data.materials["MAT_GlassBlue"]          # review defect 2: neutral grey-green, reflective
_gb.diffuse_color = (0.30, 0.37, 0.37, 1)
_b = _gb.node_tree.nodes.get("Principled BSDF") if _gb.node_tree else None
if _b:
    _b.inputs["Base Color"].default_value = (0.30, 0.37, 0.37, 1)
    _b.inputs["Roughness"].default_value = 0.10
LIME, CONC, ROOF, GLASS, GLASSB = "MAT_Limestone", "MAT_Concrete", "MAT_RoofMembrane", "MAT_Glass", "MAT_GlassBlue"
DARK, WHITE = "MAT_MullionDark", "MAT_WhiteMetal"

# fold MAT_Paving (massing terrace / ramp tops) into MAT_Concrete: 8 materials in all
for o in MASS.objects:
    for s in o.material_slots:
        if s.material and s.material.name == "MAT_Paving":
            s.material = bpy.data.materials[CONC]
pv = bpy.data.materials.get("MAT_Paving")
if pv is not None and pv.users == 0:
    bpy.data.materials.remove(pv)

# ------------------------------------------------------------------------------------------------ clean previous pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(top.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

COLLS = {}


def coll(key):
    name = f"{TOP}_{key}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------------------------------------ mesh builder
class MB:
    """Faces in a local frame mapped to world by mapf(a, b, c) -> Vector."""

    def __init__(s, mapf):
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

    def box(s, a0, a1, b0, b1, z0, z1, m, sides="FBTDLR", m_top=None):
        """Box in the local frame; F = +b face, B = -b, T = top, D = bottom, L = -a, R = +a."""
        if a1 - a0 < 1e-4 or b1 - b0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.face([(a0, b1, z0), (a1, b1, z0), (a1, b1, z1), (a0, b1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(a0, b0, z0), (a1, b0, z0), (a1, b0, z1), (a0, b0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(a0, b0, z1), (a1, b0, z1), (a1, b1, z1), (a0, b1, z1)], (0, 0, 1), m_top or m)
        if "D" in sides: s.face([(a0, b0, z0), (a1, b0, z0), (a1, b1, z0), (a0, b1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(a0, b0, z0), (a0, b1, z0), (a0, b1, z1), (a0, b0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(a1, b0, z0), (a1, b1, z0), (a1, b1, z1), (a1, b0, z1)], (1, 0, 0), m)

    def bar(s, a0, z0, a1, z1, b0, b1, h, m):
        """Sloped bar along a from (a0, z0) to (a1, z1) (bottom edge), b0..b1 thick, h tall: a rail on a ramp."""
        q = [(a0, b0, z0), (a1, b0, z1), (a1, b1, z1), (a0, b1, z0)]
        t = [(x, y, z + h) for x, y, z in q]
        s.face(t, (0, 0, 1), m)
        s.face(q, (0, 0, -1), m)
        s.face([q[0], q[1], t[1], t[0]], (0, -1, 0), m)
        s.face([q[3], q[2], t[2], t[3]], (0, 1, 0), m)
        s.face([q[0], q[3], t[3], t[0]], (-1, 0, 0), m)
        s.face([q[1], q[2], t[2], t[1]], (1, 0, 0), m)


def box_uv(me):
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def emit(name, mb, key, collide=True, props=None):
    if not mb.f:
        return None
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in mb.v], [], mb.f)
    for mt in mb.mats:
        me.materials.append(bpy.data.materials[mt])
    for p, mi in zip(me.polygons, mb.m):
        p.material_index = mi
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me)
    bm.free()
    me.update()
    box_uv(me)
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


def plan_map(u, v, z):
    return Vector((*W(u, v), z))


class Edge:
    """Face-local frame: s along the face from P0 in direction t, w outward along n."""

    def __init__(s, p0, t, n, L, side):
        s.p0, s.t, s.n, s.L, s.side = p0, t, n, L, side

    def uv(s, a, w):
        return (s.p0[0] + a * s.t[0] + w * s.n[0], s.p0[1] + a * s.t[1] + w * s.n[1])

    def mapf(s, a, w, z):
        return plan_map(*s.uv(a, w), z)


def remove_obj(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


def pad(mb, a0, a1, w1, sill, ground, m, lip=0.5, zb=None):
    """Door landing in a face frame: level top at `sill` from the wall (w 0) out to w1 - lip, then a `lip` wide edge
    sloping down to the ground on the front and both sides (no curb).  ground(a, w) -> grade z."""
    zb = (min(ground(a, w) for a in (a0, a1) for w in (0.0, w1)) - 0.4) if zb is None else zb
    ai0, ai1, wi = a0 + lip, a1 - lip, w1 - lip
    g = lambda a, w: min(ground(a, w) + 0.01, sill)
    mb.face([(ai0, 0, sill), (ai1, 0, sill), (ai1, wi, sill), (ai0, wi, sill)], (0, 0, 1), m)
    mb.face([(ai0, wi, sill), (ai1, wi, sill), (ai1, w1, g(ai1, w1)), (ai0, w1, g(ai0, w1))], (0, 0, 1), m)
    mb.face([(a0, 0, g(a0, 0)), (ai0, 0, sill), (ai0, wi, sill), (a0, wi, g(a0, wi))], (0, 0, 1), m)
    mb.face([(ai1, 0, sill), (a1, 0, g(a1, 0)), (a1, wi, g(a1, wi)), (ai1, wi, sill)], (0, 0, 1), m)
    mb.face([(a0, wi, g(a0, wi)), (ai0, wi, sill), (ai0, w1, g(ai0, w1)), (a0, w1, g(a0, w1))], (0, 0, 1), m)
    mb.face([(ai1, wi, sill), (a1, wi, g(a1, wi)), (a1, w1, g(a1, w1)), (ai1, w1, g(ai1, w1))], (0, 0, 1), m)
    # skirt down into the ground on the three open sides
    for (pa, pb, nn) in ((((a0, w1), (a1, w1)), None, (0, 1, 0)), (((a0, 0), (a0, w1)), None, (-1, 0, 0)),
                         (((a1, 0), (a1, w1)), None, (1, 0, 0))):
        (xa, wa), (xb, wbb) = pa
        if nn == (0, 1, 0):
            pts = [(xa, wa), (ai0, w1), (ai1, w1), (xb, wbb)]
        else:
            pts = [(xa, wa), (xa, wi), (xb, wbb)]
        for (p0, p1) in zip(pts, pts[1:]):
            mb.face([(p0[0], p0[1], zb), (p1[0], p1[1], zb), (p1[0], p1[1], g(*p1)), (p0[0], p0[1], g(*p0))], nn, m)


def interp(bps, a):
    """piecewise-linear z along a face from breakpoints [(a, z), ...]"""
    for (a0, z0), (a1, z1) in zip(bps, bps[1:]):
        if a <= a1 + 1e-9:
            t = 0.0 if a1 - a0 < 1e-9 else min(max((a - a0) / (a1 - a0), 0.0), 1.0)
            return z0 + (z1 - z0) * t
    return bps[-1][1]


def unit(p, q):
    d = (q[0] - p[0], q[1] - p[1])
    L = math.hypot(*d)
    return (d[0] / L, d[1] / L), L


# ================================================================================================ 1. fin block
# M_Block -> top band (the roof, full outline) + soffit band (full outline) + core set back D
remove_obj("M_Block")
mbox("M_Block", BU0, BU1, BV0, BV1, Z_TOPB, B_TOP)
mbox("M_Block_SoffitBand", BU0, BU1, BV0, BV1, Z_BAND0, Z_BAND1 + 0.02)
mbox("M_Block_Core", BU0 + D, BU1 - D, BV0 + D, BV1 - D, Z_BAND1, Z_TOPB + 0.02)

FACES = {
    "N": Edge((BU0, BV1), (1, 0), (0, 1), BU1 - BU0, "N"),
    "S": Edge((BU1, BV0), (-1, 0), (0, -1), BU1 - BU0, "S"),
    "E": Edge((BU1, BV0), (0, 1), (1, 0), BV1 - BV0, "E"),
    "W": Edge((BU0, BV1), (0, -1), (-1, 0), BV1 - BV0, "W"),
}


def visible_z(side, s_mid):
    """z ranges of the pleated wall that are outside the addition / the west stair tower at face position s."""
    full = [(Z_BAND1, Z_TOPB)]
    if side == "N" and BU0 + s_mid > A_UW:                        # behind the addition (L2 top 15.9)
        return [(A_TOP, Z_TOPB)]
    if side == "E":
        v = BV0 + s_mid
        if v > A_VS_L2:
            return [(A_TOP, Z_TOPB)]
        if v > A_VS:
            return [(A_L2, Z_TOPB)]                                 # over the L1 roof patio
    if side == "W":
        v = BV1 - s_mid
        if STAIR_W[2] - 0.3 < v < STAIR_W[3] + 0.3:
            return [(STAIR_W[4], Z_TOPB)]                           # stair tower in front, top 24.75 -> nothing
    return full


for side, e in FACES.items():
    M = e.L / NMOD
    pm = MB(e.mapf)                         # pleats (limestone)
    gm = MB(e.mapf)                         # slot windows
    hy = math.hypot(M / 2, D)
    for k in range(NMOD):
        s0, sv, s1 = k * M, (k + 0.5) * M, (k + 1) * M
        for z0, z1 in visible_z(side, sv):
            if z1 - z0 < 0.05:
                continue
            nl, nr = (D, M / 2, 0), (-D, M / 2, 0)
            pm.face([(s0, 0, z0), (sv, -D, z0), (sv, -D, z1), (s0, 0, z1)], nl, LIME)
            pm.face([(sv, -D, z0), (s1, 0, z0), (s1, 0, z1), (sv, -D, z1)], nr, LIME)
            off = 0.02
            for za, zb in WIN_ROWS:
                if za < z0 - 1e-3 or zb > z1 + 1e-3:
                    continue
                ta, tb = WIN_T
                # left slanted face (ridge s0 -> valley sv), right one (ridge s1 -> valley sv)
                for (rs, sgn, nn) in ((s0, 1, nl), (s1, -1, nr)):
                    ox, ow = nn[0] / hy * off, nn[1] / hy * off
                    pa = (rs + sgn * ta * M / 2 + ox, -ta * D + ow)
                    pb = (rs + sgn * tb * M / 2 + ox, -tb * D + ow)
                    gm.face([(pa[0], pa[1], za), (pb[0], pb[1], za), (pb[0], pb[1], zb), (pa[0], pa[1], zb)], nn, GLASS)
                    # stone sill and head reveal lines read as the thin dark frame: one dark sill strip
                    gm.face([(pa[0], pa[1], za - 0.12), (pb[0], pb[1], za - 0.12), (pb[0], pb[1], za), (pa[0], pa[1], za)],
                            nn, DARK)
    emit(f"F_Block_Pleats_{side}", pm, f"FACADE_{side}")
    emit(f"F_Block_Windows_{side}", gm, "WINDOW_DETAIL", collide=False)

# ================================================================================================ 2. first floor
# recessed glazing (massing M_Block_Base, inset 2.0): mullions, transom, columns every 3 modules, terrace infill
TER = {"N": T_N, "S": T_S, "W": T_W}


def ter_z(side, s):
    if side != "E":
        return TER[side]
    return T_E if BV0 + s < POD_E_SPLIT else T_E2


def covered_ff(side, s):
    """first-floor glazing hidden inside the addition"""
    if side == "N":
        return BU0 + s > A_UW - 0.2
    if side == "E":
        return BV0 + s > A_VS - 0.2
    return False


DOOR_N = (39.6, 4.2)            # Forbes terrace doors: centre s on the N face (u -775.2), total width
for side, e in FACES.items():
    M = e.L / NMOD
    mm = MB(e.mapf)
    cm = MB(e.mapf)
    wg = -INSET
    # mullions on the module half-grid, between the corner returns (s 2..L-2)
    n = int(e.L / (M / 2))
    for k in range(1, n):
        s = k * M / 2
        if s < INSET + 0.1 or s > e.L - INSET - 0.1 or covered_ff(side, s):
            continue
        if side == "N" and abs(s - DOOR_N[0]) < DOOR_N[1] / 2 + 0.1:
            continue
        if k % (2 * COL_EVERY) == 0:
            continue
        z0 = ter_z(side, s)
        mm.box(s - 0.035, s + 0.035, wg, wg + 0.09, z0, B_SOFFIT, DARK, "BFLR")
    # transom + sill rail along the glazing
    segs = []
    a = INSET
    if side == "N":
        segs = [(INSET, A_UW - BU0)]
    elif side == "E":
        segs = [(INSET, POD_E_SPLIT - BV0), (POD_E_SPLIT - BV0, A_VS - BV0)]
    else:
        segs = [(INSET, e.L - INSET)]
    for a0, a1 in segs:
        for z in (Z_TRANSOM,):
            mm.box(a0, a1, wg, wg + 0.08, z - 0.06, z + 0.06, DARK, "FTD")
        z0 = ter_z(side, a0 + 0.5)
        mm.box(a0, a1, wg, wg + 0.08, z0, z0 + 0.12, DARK, "FT")
    # stone-clad columns (fins carried down), every COL_EVERY modules
    for k in range(1, NMOD // COL_EVERY + 1):
        s = k * COL_EVERY * M
        if s > e.L - 1.0 or covered_ff(side, s):
            continue
        z0 = ter_z(side, s) - 0.05
        cm.box(s - 0.5, s + 0.5, wg - 0.05, wg + 0.75, z0, B_SOFFIT, LIME, "FLR")
    emit(f"F_FirstFloor_Mullions_{side}", mm, "WINDOW_DETAIL", collide=False)
    emit(f"F_FirstFloor_Columns_{side}", cm, f"FACADE_{side}")

# terrace floor carried in under the soffit to the glazing line (walkable to the doors); concrete
tf = MB(plan_map)
G0 = 1.0
tf.box(BU0 + 0.5, A_UW, VB, BV1 - 0.5 + 0.02, G0, T_N, CONC, "TLRFB")            # north
tf.box(BU0 + 0.5, BU0 + INSET, BV0 + INSET, VB, G0, T_W, CONC, "TLRFB")             # west
tf.box(BU0 + 0.5, BU1 - 0.5, BV0 + 0.5 - 0.02, BV0 + INSET, G0, T_S, CONC, "TLRFB")  # south
tf.box(UB, BU1 - 0.5, BV0 + INSET, POD_E_SPLIT, G0, T_E, CONC, "TLRFB")              # east, south part
tf.box(UB, BU1 - 0.5, POD_E_SPLIT, A_VS, G0, T_E2, CONC, "TLRFB")                    # east, north part
emit("F_Terrace_UnderSoffit", tf, "PODIUM")

# Forbes terrace doors (first floor, sill = north terrace 5.55): two pairs of glass doors in dark frames
e = FACES["N"]
dm = MB(e.mapf)
dg = MB(e.mapf)
c, wdt = DOOR_N
sill = T_N
wd = -INSET + 0.02
for pc in (c - 1.05, c + 1.05):
    for lc in (pc - 0.45, pc + 0.45):
        dg.box(lc - 0.40, lc + 0.40, wd, wd + 0.03, sill + 0.12, sill + 2.25, GLASS, "F")
        dm.box(lc - 0.45, lc - 0.40, wd, wd + 0.06, sill, sill + 2.35, DARK, "FLR")
        dm.box(lc + 0.40, lc + 0.45, wd, wd + 0.06, sill, sill + 2.35, DARK, "FLR")
        dm.box(lc - 0.40, lc + 0.40, wd, wd + 0.06, sill, sill + 0.12, DARK, "FT")
        dm.box(lc - 0.40, lc + 0.40, wd, wd + 0.06, sill + 2.25, sill + 2.35, DARK, "FD")
        dm.box(lc - 0.30, lc + 0.30, wd + 0.06, wd + 0.10, sill + 0.98, sill + 1.04, DARK, "FTD")   # push bar
dm.box(c - wdt / 2, c + wdt / 2, wd, wd + 0.10, sill + 2.35, Z_TRANSOM + 0.06, DARK, "FD")            # door head
dm.box(c - wdt / 2 - 0.08, c - wdt / 2, wd, wd + 0.10, sill, Z_TRANSOM, DARK, "FLR")
dm.box(c + wdt / 2, c + wdt / 2 + 0.08, wd, wd + 0.10, sill, Z_TRANSOM, DARK, "FLR")
# downlights in the soffit over the doors
for x in (c - 1.5, c, c + 1.5):
    dm.box(x - 0.15, x + 0.15, -1.2, -0.9, B_SOFFIT - 0.04, B_SOFFIT, WHITE, "D")
emit("F_Forbes_TerraceDoors", dm, "DOOR_DETAIL")
emit("F_Forbes_TerraceDoorGlass", dg, "DOOR_DETAIL")

# ================================================================================================ 3. podium
# Forbes podium wall (north face of M_Podium_N, v 18.6, u -800 .. -770): base course on the sidewalk grade, ribbon of
# ground-floor windows, stone panels, coping; metal railing on the terrace edge.
e_pn = Edge((RAMP_U1, POD_N_V), (1, 0), (0, 1), A_UW - RAMP_U1, "N")
pw = MB(e_pn.mapf)
pg = MB(e_pn.mapf)
seg = 3.0
k = 0
while k * seg < e_pn.L - 1e-3:
    a0, a1 = k * seg, min((k + 1) * seg, e_pn.L)
    g = dem_at(RAMP_U1 + (a0 + a1) / 2, POD_N_V + 1.0)
    pw.box(a0, a1, 0.0, 0.08, g - 0.3, g + 0.55, LIME, "FTLR")                           # rusticated base course
    gl0, gl1 = a0 + (0.25 if k % 3 == 0 else 0.05), a1 - (0.25 if k % 3 == 2 else 0.05)
    pg.box(gl0, gl1, 0.0, 0.02, g + 0.62, g + 1.0, GLASS, "F")                            # ribbon window
    pg.box(gl0, gl1, 0.0, 0.035, g + 0.55, g + 0.62, DARK, "FT")
    k += 1
pw.box(0.0, e_pn.L, -0.35, 0.06, T_N - 0.02, T_N + 0.10, LIME, "FTBL")                    # coping
emit("F_Podium_ForbesWall", pw, "PODIUM")
emit("F_Podium_ForbesRibbon", pg, "WINDOW_DETAIL", collide=False)


def railing(mb, a0, a1, b, z_of, h=1.07, post=1.5, m=DARK):
    """Metal railing in a local frame: posts every `post`, top rail, bottom rail; z_of(a) = walking surface."""
    n = max(1, int(round((a1 - a0) / post)))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        z = z_of(a)
        mb.box(a - 0.03, a + 0.03, b - 0.03, b + 0.03, z, z + h, m, "FBLR")
    for zz, hh in ((h - 0.05, 0.05), (0.10, 0.04)):
        mb.bar(a0, z_of(a0) + zz, a1, z_of(a1) + zz, b - 0.03, b + 0.03, hh, m)


rl = MB(plan_map)
# north terrace edge on Forbes (v 18.6, u -800..-770)
railing(rl, RAMP_U1, A_UW, POD_N_V - 0.15, lambda a: T_N)
emit("F_Rail_NorthTerrace", rl, "RAIL_DETAIL", collide=False)

# Ribbed upstand wall on the ramp's inner side (v 14.6), u -829 .. -800, top 6.45; the free-standing west end
# (u -829 .. -823.2, west of the ramp foot) carries the "HILLMAN LIBRARY" lettering (Sep 2026 Street View).
U_LW0 = -829.0
WALL_TOP = 6.45
uw = MB(plan_map)
uw.box(U_LW0, RAMP_U1, POD_NW_V - 0.30, POD_NW_V, 3.0, WALL_TOP, CONC, "FBTLR")
emit("F_Ramp_Wall", uw, "PODIUM")
rb = MB(plan_map)
u = U_LW0 + 0.2
while u < RAMP_U1 - 0.1:
    z0 = dem_at(u, POD_NW_V + 1.0) if u < RAMP_U0 else ramp_z(u)
    rb.box(u - 0.06, u + 0.06, POD_NW_V, POD_NW_V + 0.06, z0, WALL_TOP - 0.08, CONC, "FLR")
    u += 0.40
emit("F_Ramp_WallRibs", rb, "RAMP_DETAIL", collide=False)
sg = MB(plan_map)
g_lw = dem_at(-826.0, POD_NW_V + 0.6)
sg.box(-828.6, -823.4, POD_NW_V + 0.07, POD_NW_V + 0.11, 5.30, 5.95, CONC)
emit("SIGN_2", sg, "SIGN_DETAIL", collide=False, props={"text": "HILLMAN LIBRARY"})

# Forbes ramp: guard on the sidewalk side (posts, top + bottom rails; the real infill is glass) and a handrail on the
# wall side at 0.86 m; the landing at the top (u -800) opens onto the north terrace.
rg = MB(plan_map)
railing(rg, RAMP_U0 + 0.1, RAMP_U1, POD_N_V - 0.06, ramp_z, h=1.07, post=1.6)
for a0, a1 in ((RAMP_U0 + 0.3, RAMP_U1 - 0.3),):
    rg.bar(a0, ramp_z(a0) + 0.86, a1, ramp_z(a1) + 0.86, POD_NW_V + 0.10, POD_NW_V + 0.15, 0.05, DARK)
    for a in (a0 + 1.0, (a0 + a1) / 2, a1 - 1.0):
        rg.box(a - 0.02, a + 0.02, POD_NW_V + 0.06, POD_NW_V + 0.12, ramp_z(a) + 0.86, ramp_z(a) + 0.90, DARK, "TLR")
emit("F_Ramp_Rails", rg, "RAIL_DETAIL", collide=False)

# East (Schenley Plaza) podium faces: ground-floor arcade glazing, columns, fascia; E2 terrace railing
# Deep arcade (review defect 4, Nov 2024 / Jul 2019 Street View): the terrace is a 1.0 m slab with a heavy fascia,
# square columns at the face carry it, and the dark ground-floor glazing stands ARC_SET (3.5 m) back on the face of
# the set-back ground-floor box.  The arcade floor is the plaza (DEM): players walk in at grade.
for name, u_face, v0, v1, tz in (("E", POD_E_U, BV0 + 0.4, POD_E_SPLIT, T_E), ("E2", POD_E2_U, POD_E_SPLIT, A_VS, T_E2)):
    e = Edge((u_face, v0), (0, 1), (1, 0), v1 - v0, "E")
    es = Edge((u_face - ARC_SET, v0), (0, 1), (1, 0), v1 - v0, "E")
    am = MB(e.mapf)
    ag = MB(es.mapf)
    zsl = tz - SLAB_T                                                                     # slab underside
    am.box(0.0, e.L, 0.0, 0.10, zsl - 0.05, tz + (0.90 if name == "E" else 0.0), CONC, "FTDLR")  # fascia (+ parapet)
    ncol = max(1, int(round(e.L / 6.0)))
    for i in range(ncol + 1):
        a = e.L * i / ncol
        g = dem_at(u_face - 0.35, v0 + a)
        am.box(max(a - 0.35, 0), min(a + 0.35, e.L), -0.70, 0.0, g - 0.3, zsl + 0.01, CONC, "FBLR")
    for i in range(ncol):
        a0, a1 = e.L * i / ncol + 0.05, e.L * (i + 1) / ncol - 0.05
        g = min(dem_at(u_face - ARC_SET + 0.4, v0 + a) for a in (a0, (a0 + a1) / 2, a1)) - 0.05
        ag.box(a0, a1, 0.0, 0.03, g, zsl, GLASS, "F")
        for j in range(0, 5):
            x = a0 + (a1 - a0) * j / 4
            ag.box(x - 0.04, x + 0.04, 0.03, 0.09, g, zsl, DARK, "FLR")
        ag.box(a0, a1, 0.03, 0.09, zsl - 0.12, zsl, DARK, "FD")                           # head
        ag.box(a0, a1, 0.03, 0.09, g, g + 0.15, DARK, "FT")                               # sill
    emit(f"F_Podium_Arcade_{name}", am, "PODIUM")
    emit(f"F_Podium_ArcadeGlass_{name}", ag, "WINDOW_DETAIL", collide=False)
er = MB(Edge((POD_E2_U, POD_E_SPLIT), (0, 1), (1, 0), A_VS - POD_E_SPLIT, "E").mapf)
railing(er, 0.0, A_VS - POD_E_SPLIT, -0.15, lambda a: T_E2)
emit("F_Rail_EastTerrace", er, "RAIL_DETAIL", collide=False)

# West stair tower (review defect 3, Sep 2026 Street View 3955 Forbes h130): since the renovation a glazed shaft with
# grey metal panels and dark floor lines.  Glass 6 cm proud from the panel base to the coping, dark floor bands at
# the 2nd-4th floor lines, verticals about every 1.5 m, grey metal panel base at terrace level with the exit door
# (EST, not seen) on the west face, grey metal coping (top 24.77, clear of the 24.75 roof: no z-fight).
SW_U0, SW_U1, SW_V0, SW_V1, SW_TOP = STAIR_W
SW_FACES = {
    "W": Edge((SW_U0, SW_V1), (0, -1), (-1, 0), SW_V1 - SW_V0, "W"),
    "N": Edge((SW_U1, SW_V1), (-1, 0), (0, 1), SW_U1 - SW_U0, "N"),
    "S": Edge((SW_U0, SW_V0), (1, 0), (0, -1), SW_U1 - SW_U0, "S"),
}
Z_SWB = T_W + 2.6                     # top of the metal-panel base
for side, e in SW_FACES.items():
    cl = MB(e.mapf)
    cl.box(0.0, e.L, 0.0, 0.06, Z_SWB, SW_TOP - 0.40, GLASS, "F")
    cl.box(0.0, e.L, 0.0, 0.06, T_W - 0.05, Z_SWB, CONC, "FT")                            # metal panel base
    for zf in (10.20, 14.70, 19.20):
        cl.box(0.0, e.L, 0.06, 0.10, zf - 0.15, zf + 0.15, DARK, "FTD")                    # floor lines
    n = max(1, int(round(e.L / 1.5)))
    for i in range(n + 1):
        a = e.L * i / n
        w = 0.06 if i in (0, n) else 0.025
        cl.box(max(a - w, -0.06 if i == 0 else 0.0), min(a + w, e.L + (0.06 if i == n else 0.0)), 0.06, 0.10,
               Z_SWB, SW_TOP - 0.40, DARK, "FLR")
    ext = 0.12 if side == "W" else 0.0                                                     # W coping wraps the corners
    cl.box(-ext, e.L + ext, -0.02, 0.12, SW_TOP - 0.40, SW_TOP + 0.02, CONC, "FTDLR")     # coping
    emit(f"F_StairW_Clad_{side}", cl, "WINDOW_DETAIL", collide=False)
e = SW_FACES["W"]
sw = MB(e.mapf)
c = e.L / 2
sw.box(c - 0.55, c + 0.55, 0.06, 0.11, T_W, T_W + 2.2, DARK, "FLRT")
emit("F_StairW_Door", sw, "FACADE_W")

# West podium wall (review defect 7, Sep 2026 3955 Forbes): ribbon of ground-floor windows at grade like the Forbes
# podium wall, a stone base course stepped every 3 m with the grade, and a coping on the solid terrace parapet.
e_pw = Edge((POD_W_U, POD_NW_V), (0, -1), (-1, 0), POD_NW_V - POD_S_V, "W")
pw = MB(e_pw.mapf)
pg = MB(e_pw.mapf)
seg = 3.0
k = 0
while k * seg < e_pw.L - 1e-3:
    a0, a1 = max(k * seg, 0.5), min((k + 1) * seg, e_pw.L - 0.3)
    k += 1
    if a1 - a0 < 0.5:
        continue
    g = dem_at(*e_pw.uv((a0 + a1) / 2, 1.0))
    pw.box(a0, a1, 0.0, 0.08, g - 0.3, g + 0.55, LIME, "FTLR")
    gl0, gl1 = a0 + (0.25 if k % 3 == 1 else 0.05), a1 - (0.25 if k % 3 == 0 else 0.05)
    pg.box(gl0, gl1, 0.0, 0.02, g + 0.62, g + 1.0, GLASS, "F")
    pg.box(gl0, gl1, 0.0, 0.035, g + 0.55, g + 0.62, DARK, "FT")
pw.box(0.3, e_pw.L, -0.40, 0.05, 6.47, 6.57, LIME, "FTBLR")                                # parapet coping
emit("F_Podium_WestWall", pw, "PODIUM")
emit("F_Podium_WestRibbon", pg, "WINDOW_DETAIL", collide=False)

# ================================================================================================ 4. 2025 addition
SKIP = {}      # face name -> [(a0, a1)] door spans without curtain mullions


def curtain(mb, e, z0f, z1, step=1.5, corner=True, skip=()):
    """Vertical mullions every `step` along the face (z0f(a) -> z1): thin dark-silver frames (review defect 2: 0.05 m,
    corners 0.10 m), so the glass reads as one reflective skin, not a white grid."""
    n = max(1, int(round(e.L / step)))
    for i in range(0 if corner else 1, n + 1 if corner else n):
        a = e.L * i / n
        if any(s0 - 0.1 < a < s1 + 0.1 for s0, s1 in skip):
            continue
        w = 0.05 if i in (0, n) else 0.025
        mb.box(a - w, a + w, 0.0, 0.07, z0f(a), z1, DARK, "FLR")


ADD = {
    # name: Edge, z0, z1 (G floor: z0 from the local grade)
    "G_N": (Edge((A_UW, A_VN_G), (1, 0), (0, 1), A_UE_G - A_UW, "N"), None, A_L1),
    "G_E": (Edge((A_UE_G, A_VS), (0, 1), (1, 0), A_VN_G - A_VS, "E"), None, A_L1),
    "G_S": (Edge((A_UE_G, A_VS), (-1, 0), (0, -1), A_UE_G - POD_E2_U, "S"), None, A_L1),
    "L1_N": (Edge((A_UW, A_VN), (1, 0), (0, 1), A_UE - A_UW, "N"), A_L1, A_L2),
    "L1_E": (Edge((A_UE, A_VS), (0, 1), (1, 0), A_VN - A_VS, "E"), A_L1, A_L2),
    "L1_S": (Edge((A_UE, A_VS), (-1, 0), (0, -1), A_UE - UB, "S"), A_L1, A_L2),
    "L1_W": (Edge((A_UW, A_VN), (0, -1), (-1, 0), A_VN - VB, "W"), A_L1, A_L2),
}
# L2 on the canted plan (review defect 1): its underside (and so the bottom of the mullions and the slab-edge band)
# follows the raked cantilever soffit; breakpoints are the L2 solid's vertices.
_P = L2_VERTS()
_tn, _ln = unit(L2_NW, L2_NE)
_te, _le = unit(L2_SE, L2_NE)
L2E = {
    "L2_N": Edge(L2_NW, _tn, (-_tn[1], _tn[0]), _ln, "N"),
    "L2_E": Edge(L2_SE, _te, (_te[1], -_te[0]), _le, "E"),
    "L2_S": Edge(L2_SE, (-1, 0), (0, -1), L2_SE[0] - UB, "S"),
    "L2_W": Edge(L2_NW, (0, -1), (-1, 0), L2_NW[1] - VB, "W"),
}
L2BP = {
    "L2_N": [(0.0, l2_soffit(*L2_NW)), (_ln, l2_soffit(*L2_NE))],
    "L2_E": [(0.0, l2_soffit(*L2_SE)), (_P["I3"][1] - L2_SE[1], l2_soffit(*_P["I3"])), (_le, l2_soffit(*L2_NE))],
    "L2_S": [(0.0, l2_soffit(*L2_SE)), (L2_SE[0] - A_UE, l2_soffit(A_UE, A_VS_L2)),
             (L2_SE[0] - UB, l2_soffit(A_UE, A_VS_L2))],
    "L2_W": [(0.0, l2_soffit(*L2_NW)), (L2_NW[1] - A_VN, l2_soffit(A_UW, A_VN)), (L2_NW[1] - VB, l2_soffit(A_UW, A_VN))],
}
L2BP["L2_E"][1] = (_le * (_P["I3"][1] - L2_SE[1]) / (L2_NE[1] - L2_SE[1]), L2BP["L2_E"][1][1])
for k_, e_ in L2E.items():
    ADD[k_] = (e_, "L2", A_TOP)
E_MAIN_V = 1.0                 # main entrance centre (v), EST
SKIP["G_E"] = [(1.0 - A_VS - 2.3, 1.0 - A_VS + 2.3)]
SKIP["G_N"] = [(-736.6 - A_UW - 1.2, -736.6 - A_UW + 1.2)]
for name, (e, z0, z1) in ADD.items():
    m = MB(e.mapf)
    if z0 is None:
        zf = lambda a, e=e: dem_at(*e.uv(a, 0.6)) - 0.05
    elif z0 == "L2":
        zf = lambda a, bp=L2BP[name]: interp(bp, a)
    else:
        zf = lambda a, z0=z0: z0
    curtain(m, e, zf, z1 - 0.02, skip=SKIP.get(name, ()))
    b = MB(e.mapf)
    if name.startswith("L1"):
        b.box(-0.02, e.L + 0.02, 0.0, 0.12, A_L1 - 0.05, A_L1 + 0.30, WHITE, "FTDLR")      # slab edge (0.35 m)
        if name == "L1_E":                                                                  # sign backer (SIGN_1)
            b.box(E_MAIN_V - A_VS - 3.75, E_MAIN_V - A_VS + 3.75, 0.0, 0.125, A_L1 - 0.05, A_L1 + 0.47, WHITE, "FTDLR")
        if name == "L1_S":
            b.box(-0.02, e.L + 0.02, 0.0, 0.12, A_L2 - 0.35, A_L2 + 0.05, WHITE, "FTDLR")  # patio edge
    if name.startswith("L2"):
        bp = L2BP[name]
        for (a0, z0_), (a1, z1_) in zip(bp, bp[1:]):                                        # slab edge on the rake
            if a1 - a0 > 1e-3:
                b.bar(a0 - (0.02 if a0 == 0 else 0), z0_ - 0.05, a1 + (0.02 if a1 == bp[-1][0] else 0), z1_ - 0.05,
                      0.0, 0.12, 0.40, WHITE)
        b.box(-0.02, e.L + 0.02, -0.25, 0.12, A_TOP - 0.40, A_TOP + 0.10, WHITE, "FTDLRB")  # parapet / coping
    if name.startswith("G") and name != "G_S":
        n = int(e.L / 1.5)
        for i in range(n):                                                                    # dark base at grade
            a0, a1 = e.L * i / n, e.L * (i + 1) / n
            g = dem_at(*e.uv((a0 + a1) / 2, 0.6))
            b.box(a0, a1, 0.0, 0.06, g - 0.3, g + 0.12, DARK, "FTLR")
    if name == "L1_W":                                                                        # above the north terrace
        pass
    emit(f"F_Add_{name}_Mullions", m, "ADDITION_DETAIL", collide=False)
    if b.f:
        emit(f"F_Add_{name}_Bands", b, "FACADE_ADDITION")

# white soffits under the cantilevers (L1 beyond G, L2 beyond L1)
so = MB(plan_map)
so.box(A_UW, A_UE, A_VN_G, A_VN, A_L1 - 0.08, A_L1 - 0.06, WHITE, "D")
so.box(A_UE_G, A_UE, A_VS, A_VN_G, A_L1 - 0.08, A_L1 - 0.06, WHITE, "D")
for f in L2_SOFFIT_FACES:            # raked white soffit under the L2 prow, 2 cm under the massing underside
    so.face([(*_P[k], l2_soffit(*_P[k]) - 0.02) for k in f], (0, 0, -1), WHITE)
emit("F_Add_Soffits", so, "ADDITION_DETAIL", collide=False)

# L1 roof patio (v -17..-12, z 10.4): railing on its south and east edges
pr = MB(Edge((UB, A_VS), (1, 0), (0, -1), A_UE - UB, "S").mapf)
railing(pr, 0.3, A_UE - UB - 0.15, -0.25, lambda a: A_L2)
emit("F_Add_PatioRail_S", pr, "RAIL_DETAIL", collide=False)
pr = MB(Edge((A_UE, A_VS), (0, 1), (1, 0), A_VS_L2 - A_VS, "E").mapf)
railing(pr, 0.15, A_VS_L2 - A_VS, -0.25, lambda a: A_L2)
emit("F_Add_PatioRail_E", pr, "RAIL_DETAIL", collide=False)


# ------------------------------------------------------------------------------------------------ entrances (addition)
def glass_doors(dm, dg, c, sill, pairs, w0, head=2.45, leaf=0.9):
    """`pairs` pairs of glass leaves centred on c, dark stiles and rails, push bars; on the plane w0."""
    span = pairs * 2 * leaf + (pairs - 1) * 0.25
    head = sill + head
    a = c - span / 2
    for p in range(pairs):
        for l in range(2):
            l0, l1 = a, a + leaf
            dg.box(l0 + 0.06, l1 - 0.06, w0, w0 + 0.03, sill + 0.14, head - 0.08, GLASS, "F")
            dm.box(l0, l0 + 0.06, w0, w0 + 0.07, sill, head, DARK, "FLR")
            dm.box(l1 - 0.06, l1, w0, w0 + 0.07, sill, head, DARK, "FLR")
            dm.box(l0 + 0.06, l1 - 0.06, w0, w0 + 0.07, sill, sill + 0.14, DARK, "FT")
            dm.box(l0 + 0.06, l1 - 0.06, w0, w0 + 0.07, head - 0.08, head, DARK, "FD")
            dm.box(l0 + 0.15, l1 - 0.15, w0 + 0.07, w0 + 0.11, sill + 0.98, sill + 1.04, DARK, "FTD")
            a += leaf
        a += 0.25
    return span


# Main entrance: east face of G on Schenley Plaza, centre v 1.0 (EST), level with the plaza.
g_main = dem_at(A_UE_G + 1.0, E_MAIN_V)
SILL_MAIN = round(g_main + 0.04, 2)
e = Edge((A_UE_G, A_VS), (0, 1), (1, 0), A_VN_G - A_VS, "E")
c = E_MAIN_V - A_VS
dm, dg, pt = MB(e.mapf), MB(e.mapf), MB(e.mapf)
span = glass_doors(dm, dg, c, SILL_MAIN, 2, 0.03)
hd = SILL_MAIN + 2.45
# transom glass + frame over the doors, white portal surround standing 0.35 m proud of the glass
dg.box(c - span / 2, c + span / 2, 0.03, 0.05, hd + 0.08, hd + 0.95, GLASS, "F")
dm.box(c - span / 2, c + span / 2, 0.03, 0.10, hd, hd + 0.08, DARK, "FTD")
pt.box(c - span / 2 - 0.35, c - span / 2, 0.0, 0.35, SILL_MAIN, hd + 1.30, WHITE, "FLRT")
pt.box(c + span / 2, c + span / 2 + 0.35, 0.0, 0.35, SILL_MAIN, hd + 1.30, WHITE, "FLRT")
pt.box(c - span / 2, c + span / 2, 0.0, 0.35, hd + 0.95, hd + 1.30, WHITE, "FTD")
# landing: plaza-level concrete threshold slab under the L1 overhang (2 m) and 1.5 m beyond
# (review defect 8: the outer 0.5 m slopes from the sill down to the plaza on the front and both sides: no curb)
pad(pt, c - span / 2 - 1.5, c + span / 2 + 1.5, (A_UE - A_UE_G) + 1.5, SILL_MAIN,
    lambda a, w, e=e: dem_at(*e.uv(a, w)), CONC)
emit("F_Main_Portal", pt, "ENTRANCE")
for x in (c - span / 2 + 0.5, c, c + span / 2 - 0.5):                                     # soffit downlights
    dm.box(x - 0.15, x + 0.15, 0.9, 1.2, A_L1 - 0.11, A_L1 - 0.08, WHITE, "D")
emit("F_Main_Doors", dm, "DOOR_DETAIL")
emit("F_Main_DoorGlass", dg, "DOOR_DETAIL")
# "HILLMAN LIBRARY" on the white L1 band above the entrance (east face of L1, u -731.5)
sg = MB(plan_map)
sg.box(A_UE + 0.12, A_UE + 0.15, E_MAIN_V - 3.6, E_MAIN_V + 3.6, A_L1 - 0.02, A_L1 + 0.42, WHITE)
emit("SIGN_1", sg, "SIGN_DETAIL", collide=False, props={"text": "HILLMAN LIBRARY"})

# NE corner doors on Forbes (north face of G at v 18.6), onto the corner plaza
U_NE = -736.6
g_ne = dem_at(U_NE, A_VN_G + 1.0)
SILL_NE = round(g_ne + 0.04, 2)
e = Edge((A_UW, A_VN_G), (1, 0), (0, 1), A_UE_G - A_UW, "N")
c = U_NE - A_UW
dm, dg, pt = MB(e.mapf), MB(e.mapf), MB(e.mapf)
span = glass_doors(dm, dg, c, SILL_NE, 1, 0.03)
hd = SILL_NE + 2.45
dg.box(c - span / 2, c + span / 2, 0.03, 0.05, hd + 0.08, hd + 0.95, GLASS, "F")
dm.box(c - span / 2, c + span / 2, 0.03, 0.10, hd, hd + 0.08, DARK, "FTD")
pt.box(c - span / 2 - 0.3, c - span / 2, 0.0, 0.3, SILL_NE, hd + 1.2, WHITE, "FLRT")
pt.box(c + span / 2, c + span / 2 + 0.3, 0.0, 0.3, SILL_NE, hd + 1.2, WHITE, "FLRT")
pt.box(c - span / 2, c + span / 2, 0.0, 0.3, hd + 0.95, hd + 1.2, WHITE, "FTD")
# landing trimmed to v 19.8 (under the L1 overhang, review defect 8), outer 0.5 m sloping to the sidewalk
pad(pt, c - span / 2 - 1.0, c + span / 2 + 1.0, 19.8 - A_VN_G, SILL_NE, lambda a, w, e=e: dem_at(*e.uv(a, w)), CONC)
for x in (c - 0.6, c + 0.6):
    dm.box(x - 0.15, x + 0.15, 0.6, 0.9, A_L1 - 0.11, A_L1 - 0.08, WHITE, "D")
emit("F_NE_Portal", pt, "ENTRANCE")
emit("F_NE_Doors", dm, "DOOR_DETAIL")
emit("F_NE_DoorGlass", dg, "DOOR_DETAIL")

# ================================================================================================ 5. roof
pl = MB(plan_map)
pu0, pu1, pv0, pv1, ptop = PENT
for (a0, a1, b0, b1) in ((pu0, pu1, pv1, pv1 + 0.05), (pu0, pu1, pv0 - 0.05, pv0),
                         (pu1, pu1 + 0.05, pv0, pv1), (pu0 - 0.05, pu0, pv0, pv1)):
    horiz = (a1 - a0) > (b1 - b0)
    L = (a1 - a0) if horiz else (b1 - b0)
    n = 5
    for i in range(n):
        t0, t1 = (i + 0.08) / n, (i + 0.92) / n
        if horiz:
            pl.box(a0 + L * t0, a0 + L * t1, b0, b1, 26.6, 29.4, DARK, "FBLRT")
        else:
            pl.box(a0, a1, b0 + L * t0, b0 + L * t1, 26.6, 29.4, DARK, "FBLRT")
emit("F_Roof_PenthouseLouvres", pl, "ROOF_DETAIL", collide=False)

# ------------------------------------------------------------------------------------------------ UVs, report, save
for o in MASS.objects:
    if o.type == "MESH":
        box_uv(o.data)


def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


dg_ = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c_ in [top] + list(top.children):
    t = 0
    for o in c_.objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg_)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        ev.to_mesh_clear()
    tris[c_.name] = t
    total += t
mats = sorted({s.material.name for o in all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
print("ENTRANCES", json.dumps({"main_sill": SILL_MAIN, "main_grade": round(g_main, 2), "ne_sill": SILL_NE,
                               "ne_grade": round(g_ne, 2), "forbes_terrace_sill": T_N, "ramp_foot": round(Z_R0, 2)}))
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), mats)
bpy.ops.wm.save_mainfile()

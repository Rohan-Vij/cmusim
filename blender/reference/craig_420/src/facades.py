# 420 South Craig Street, Chase Bank (OSM way/853372508, NOT CMU): facades and roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_420.blend \
#       --python blender/reference/craig_420/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_420_MASSING, no verify / save), then edits the massing:
#    - M_Corner gets a 0.60 m deep notch for the recessed "4551" office door on Forbes Ave (H a 0.62..1.81), so the
#      recess is walkable up to the closed door; a stucco lintel (FACADE_S) closes the notch above the door head;
#    - M_Cornice (the old house's bracketed cornice slab) is repainted MAT_TrimDark (dark brown in Street View).
# 2. rebuilds every other child collection of CRAIG_420 (FACADE_E/S/N, ROOFS, TRIM_DETAIL, SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View Sep 2026:
#   - SE corner of Forbes / S Craig, heading 310: the corner block's two street faces, the corner pier, the gridded
#     ground-floor windows, the belt course, the CHASE signs, the projecting top cornice, the old house behind;
#   - Forbes Ave S kerb (4551 Forbes pano, camera W (-278.14, -64.23)), headings 10 and 335, nearly frontal on the
#     Forbes face: the "4551" office door under a dark awning at the W end, the grey metal panel infill with a high
#     window, the 4 x 4 and 2 x 4 gridded windows, the three upper windows (narrow, big two-light, narrow). Positions
#     along the face from a camera fit on the two face corners (f 284 px); heights scaled between the sidewalk (3.85)
#     and the lidar parapet (14.57), good to about +/-0.2 m;
#   - S Craig E kerb (420 S Craig pano, camera W (-269.94, -38.01)), heading 255, nearly frontal on the old house:
#     six arched second-floor windows with white hoods, three round-arched dormers and a central brick cross gable
#     with an arched window in the mansard, the red chimney with arched panels, the dark cornice, two downpipes; the
#     addition's white panel fascia, the projecting light band, the silver-framed storefront (5 + 4 + 1 columns, the
#     "420" glass door). Positions from two camera fits (anchors: chimney, old house N end, addition ends), +/-0.5 m;
#   - 411 S Craig pano, heading 220: the N face is hidden by the street tree (kept plain brick + mansard dormers).
# Frames (massing.py): G = craig_418's grid (u east, v north, 1.1 deg); H = square to Forbes (a ENE, b NNW, 18.5 deg).
# Facade frame F(p0, p1): s along p0->p1, w outward (right of p0->p1 seen from above), z = world Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_420", "CRAIG_420"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

NS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), NS)          # fresh massing (no verify / save)
G, H, Z, to_G, to_H, isect = NS["G"], NS["H"], NS["Z"], NS["to_G"], NS["to_H"], NS["isect"]
MW, ME, MN, MSB = NS["MW"], NS["ME"], NS["MN"], NS["MS"]
CS, CN = NS["CS"], NS["CN"]
CB, ADD, MAIN = NS["CB"], NS["ADD"], NS["MAIN"]
CB_FACE, ADD_FACE, add_roof_h = NS["CB_FACE"], NS["ADD_FACE"], NS["add_roof_h"]
Z_BASE, dem_at = NS["Z_BASE"], NS["dem_at"]
CB_LOW = NS["CB_LOW"]

BRICK, SLATE, MEMB, STUCCO, WPANEL, MGREY = ("MAT_Brick", "MAT_Slate", "MAT_RoofMembraneDark", "MAT_StuccoGrey",
                                            "MAT_WhitePanel", "MAT_MetalGrey")
GLASS, GLIGHT, TRIM_W, TRIM_D = "MAT_GlassDark", "MAT_GlassLight", "MAT_TrimWhite", "MAT_TrimDark"
SILVER, CAST, CONC = "MAT_MullionSilver", "MAT_CastStone", "MAT_Concrete"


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


mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # shop and sash glazing (shared)
mat(GLIGHT, (0.62, 0.66, 0.68), 0.10, 0.2, cull=False)    # the big upper windows read white (blinds) in every pano
mat(TRIM_W, (0.86, 0.86, 0.83), 0.7)                      # hoods, sills, dormer fronts, muntins (shared)
mat(TRIM_D, (0.12, 0.10, 0.09), 0.8)                      # old house cornice, brackets, awning, downpipes (shared)
mat(SILVER, (0.66, 0.67, 0.68), 0.4, 0.6)                 # the addition's storefront frames (shared)
mat(CAST, (0.80, 0.77, 0.69), 0.85)                       # corner block plinth / stall risers (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.9)                        # thresholds, recess floor (shared)
for n in (BRICK, SLATE, MEMB, STUCCO, WPANEL, MGREY):
    assert n in bpy.data.materials, n                     # from massing.py

# ------------------------------------------------------------------ 1. massing edits
mcoll = bpy.data.collections[TOP + "_MASSING"]


def drop(name):
    old = bpy.data.objects.get(name)
    if old is not None:
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if me.users == 0:
            bpy.data.meshes.remove(me)


DOOR_F = (0.62, 1.81)                                     # Forbes "4551" door recess, H a
DOOR_F_D = 0.60                                           # recess depth
drop("M_Corner")
CB_N = [CB[0], H(DOOR_F[0], CS), H(DOOR_F[0], CS + DOOR_F_D), H(DOOR_F[1], CS + DOOR_F_D), H(DOOR_F[1], CS),
        CB[1], CB[2], CB[3]]
NS["prism"]("M_Corner", CB_N, Z_BASE, Z(CB_LOW), [STUCCO, MEMB], side_mat=0, top_mat=1)
bpy.data.objects["M_Cornice"].data.materials[0] = bpy.data.materials[TRIM_D]

# ------------------------------------------------------------------ 2. clean the previous facade pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ mesh builder (world coordinates)
class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, P, N, m):
        Q = []
        for p in P:
            p = Vector(p)
            if not Q or (p - Q[-1]).length > 1e-5:
                Q.append(p)
        if len(Q) > 2 and (Q[0] - Q[-1]).length < 1e-5:
            Q.pop()
        if len(Q) < 3:
            return
        c = Vector((0, 0, 0))
        for i in range(1, len(Q) - 1):
            c += (Q[i] - Q[0]).cross(Q[i + 1] - Q[0])
        if c.length < 1e-10:
            return
        if c.dot(Vector(N)) < 0:
            Q = Q[::-1]
        i = len(s.v)
        s.v += Q
        s.f.append(tuple(range(i, i + len(Q))))
        s.m.append(s._mi(m))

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


def emit(mb, name, cname, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    return ob


DETAIL = "TRIM_DETAIL"


class F:
    """Facade frame between world xy points p0, p1; outward = right of p0->p1 seen from above.
    Local coordinates (s, w, z): s along p0->p1, w outward, z world Z."""

    def __init__(s, p0, p1):
        s.p0 = Vector((p0[0], p0[1], 0.0))
        d = Vector((p1[0] - p0[0], p1[1] - p0[1], 0.0))
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))

    def P(s, sc, w, z):
        return s.p0 + s.t * sc + s.n * w + Vector((0, 0, z))

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

    def s_of(s, x, y):
        return (Vector((x, y, 0.0)) - s.p0).dot(s.t)

    def xy(s, sc, w=0.0):
        p = s.P(sc, w, 0)
        return p.x, p.y

    def quad(s, mb, pts, nrm, m):
        mb.face([s.P(*p) for p in pts], s.N(*nrm), m)

    def rect_w(s, mb, a, b, z0, z1, w, m, sign=1):
        if b - a > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(a, w, z0), (b, w, z0), (b, w, z1), (a, w, z1)], (0, sign, 0), m)

    def rect_s(s, mb, sc, w0, w1, z0, z1, sign, m):
        if w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
            s.quad(mb, [(sc, w0, z0), (sc, w1, z0), (sc, w1, z1), (sc, w0, z1)], (sign, 0, 0), m)

    def rect_z(s, mb, a, b, w0, w1, z, sign, m):
        if b - a > 1e-4 and w1 - w0 > 1e-4:
            s.quad(mb, [(a, w0, z), (b, w0, z), (b, w1, z), (a, w1, z)], (0, 0, sign), m)

    def box(s, mb, a, b, w0, w1, z0, z1, m, sides="FBTDLR"):
        if b - a < 1e-4 or w1 - w0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.rect_w(mb, a, b, z0, z1, w1, m, 1)
        if "B" in sides: s.rect_w(mb, a, b, z0, z1, w0, m, -1)
        if "T" in sides: s.rect_z(mb, a, b, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(mb, a, b, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_s(mb, a, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_s(mb, b, w0, w1, z0, z1, 1, m)

    def prof_prism(s, mb, prof, w0, w1, m_front, m_side, m_back=None):
        """prism of a convex (s, z) profile from w0 (back) to w1 (front); sides per profile edge"""
        s.quad(mb, [(a, w1, z) for a, z in prof], (0, 1, 0), m_front)
        if m_back:
            s.quad(mb, [(a, w0, z) for a, z in prof], (0, -1, 0), m_back)
        n = len(prof)
        cs = sum(a for a, _ in prof) / n
        cz = sum(z for _, z in prof) / n
        for i in range(n):
            (a0, z0), (a1, z1) = prof[i], prof[(i + 1) % n]
            mid = ((a0 + a1) / 2 - cs, (z0 + z1) / 2 - cz)
            s.quad(mb, [(a0, w0, z0), (a1, w0, z1), (a1, w1, z1), (a0, w1, z0)], (mid[0], 0, mid[1]),
                   m_side(i) if callable(m_side) else m_side)


# ------------------------------------------------------------------ terrain (REF_terrain = the sim's ground)
_TER = bpy.data.objects.get("REF_terrain")
_TBVH = BVHTree.FromObject(_TER, bpy.context.evaluated_depsgraph_get()) if _TER is not None else None


def ground_z(x, y):
    if _TBVH is not None:
        M = _TER.matrix_world
        Mi = M.inverted()
        hit = _TBVH.ray_cast(Mi @ Vector((x, y, 100.0)), (Mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if hit[0] is not None:
            return (M @ hit[0]).z
    return dem_at(x, y)


def ground_f(Fr, s0, s1, ws=(0.05, 0.6)):
    """highest terrain along the facade between s0 and s1, sampled just outside the face"""
    return max(ground_z(*Fr.xy(s0 + (s1 - s0) * k / 4, w)) for k in range(5) for w in ws)


# ------------------------------------------------------------------ shape helpers
def arch(sc, hw, zs, rise, n=6):
    """(s, z) points of a segmental (rise < hw) or semicircular (rise = hw) arch, right to left"""
    R = (hw * hw + rise * rise) / (2 * rise)
    zc = zs + rise - R
    half = math.asin(min(1.0, hw / R))
    return [(sc + R * math.sin(half - 2 * half * k / n), zc + R * math.cos(half - 2 * half * k / n))
            for k in range(n + 1)], (zc, R, half)


def arched_shape(sc, hw, z0, zs, rise, n=6):
    pts, _ = arch(sc, hw, zs, rise, n)
    return [(sc - hw, z0), (sc + hw, z0)] + pts


def arch_band(Fr, mb, sc, hw, zs, rise, t, w0, w1, m, n=6, ext=0.0):
    """moulding band of radial thickness t outside the arch (same centre), from w0 to w1; ext widens the angle"""
    _, (zc, R, half) = arch(sc, hw, zs, rise, n)
    half += ext
    ang = [half - 2 * half * k / n for k in range(n + 1)]
    pi_ = [(sc + R * math.sin(a), zc + R * math.cos(a)) for a in ang]
    po = [(sc + (R + t) * math.sin(a), zc + (R + t) * math.cos(a)) for a in ang]
    for k in range(n):
        Fr.quad(mb, [(pi_[k][0], w1, pi_[k][1]), (pi_[k + 1][0], w1, pi_[k + 1][1]),
                     (po[k + 1][0], w1, po[k + 1][1]), (po[k][0], w1, po[k][1])], (0, 1, 0), m)
        mo = ((po[k][0] + po[k + 1][0]) / 2 - sc, (po[k][1] + po[k + 1][1]) / 2 - zc)
        Fr.quad(mb, [(po[k][0], w0, po[k][1]), (po[k + 1][0], w0, po[k + 1][1]),
                     (po[k + 1][0], w1, po[k + 1][1]), (po[k][0], w1, po[k][1])], (mo[0], 0, mo[1]), m)
        Fr.quad(mb, [(pi_[k][0], w0, pi_[k][1]), (pi_[k + 1][0], w0, pi_[k + 1][1]),
                     (pi_[k + 1][0], w1, pi_[k + 1][1]), (pi_[k][0], w1, pi_[k][1])], (-mo[0], 0, -mo[1]), m)
    for k in (0, n):                                      # end caps
        Fr.quad(mb, [(pi_[k][0], w0, pi_[k][1]), (po[k][0], w0, po[k][1]), (po[k][0], w1, po[k][1]),
                     (pi_[k][0], w1, pi_[k][1])], (0, 0, -1), m)


def wprism(mb, pts, z0, z1, m, top=True, bot=True):
    """closed prism over world xy points (any winding)"""
    b = [Vector((x, y, z0)) for x, y in pts]
    t = [Vector((x, y, z1)) for x, y in pts]
    if top:
        mb.face(t, (0, 0, 1), m)
    if bot:
        mb.face(b[::-1], (0, 0, -1), m)
    c = sum(b, Vector((0, 0, 0))) / len(b)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        mid = (b[i] + b[j]) / 2 - c
        mb.face([b[i], b[j], t[j], t[i]], Vector((mid.x, mid.y, 0)), m)


def off_line(p0, p1, d):
    """the world line p0-p1 moved d to its right (outward for CCW outlines)"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    nx, ny = dy / L, -dx / L
    return (p0[0] + nx * d, p0[1] + ny * d), (p1[0] + nx * d, p1[1] + ny * d)


def strips(mb, pts, d, z0, z1, m):
    """moulding along the polyline pts (CCW outline order), proud d, mitred at the inner corners, square ends"""
    offs = [off_line(pts[i], pts[i + 1], d) for i in range(len(pts) - 1)]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        oa = isect(*offs[i - 1], *offs[i]) if i > 0 else offs[i][0]
        ob = isect(*offs[i], *offs[i + 1]) if i < len(pts) - 2 else offs[i][1]
        wprism(mb, [a, b, ob, oa], z0, z1, m)


def grid_glass(Fr, mb, db, s0, s1, z0, z1, ncol, rows_z, gm, fm, w=0.01, fw=0.06, bw=0.035, d=0.05):
    """glazing s0..s1 x z0..z1 on plane w with a frame (fw) and a bar grid (ncol columns, horizontal bars rows_z)"""
    Fr.rect_w(mb, s0, s1, z0, z1, w, gm)
    Fr.box(db, s0, s1, w, w + d, z0, z0 + fw, fm, "FT")
    Fr.box(db, s0, s1, w, w + d, z1 - fw, z1, fm, "FD")
    Fr.box(db, s0, s0 + fw, w, w + d, z0, z1, fm, "FR")
    Fr.box(db, s1 - fw, s1, w, w + d, z0, z1, fm, "FL")
    for k in range(1, ncol):
        x = s0 + (s1 - s0) * k / ncol
        Fr.box(db, x - bw / 2, x + bw / 2, w, w + d * 0.8, z0 + fw, z1 - fw, fm, "FLR")
    for zb in rows_z:
        Fr.box(db, s0 + fw, s1 - fw, w, w + d * 0.8, zb - bw / 2, zb + bw / 2, fm, "FTD")


def sign(name, Fr, a, b, z0, z1, text, m, w0, d):
    sg = MB()
    Fr.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


ROOF_MB, DET_ROOF = MB(), MB()

# ================================================================== OLD HOUSE (grid H)
# ---- E face (S Craig St, above the addition roof): s = b - MS (b -17.00 .. -0.35)
FE = F(H(ME, MSB), H(ME, MN))
sE = lambda b: b - MSB
E_mb, E_db = MB(), MB()
OH_Z0, OH_ZS, OH_RISE, OH_HW = 10.90, 12.55, 0.35, 0.475     # sill, springline, arch rise, half width (Street View)
OH_WIN_B = [-15.6, -12.4, -10.1, -7.9, -4.9, -2.3]          # window centres (two camera fits, +/-0.5 m)


def oh_window(Fr, mb, db, sc, hw=OH_HW, z0=OH_Z0, zs=OH_ZS, rise=OH_RISE):
    shape = arched_shape(sc, hw, z0, zs, rise)
    Fr.quad(mb, [(a, 0.012, z) for a, z in shape], (0, 1, 0), GLASS)
    # white sash frame: jambs, arched head, meeting rail, centre bar (2-over-2)
    Fr.box(db, sc - hw - 0.07, sc - hw, 0.0, 0.07, z0, zs, TRIM_W, "FTLR")
    Fr.box(db, sc + hw, sc + hw + 0.07, 0.0, 0.07, z0, zs, TRIM_W, "FTLR")
    arch_band(Fr, db, sc, hw, zs, rise, 0.07, 0.0, 0.07, TRIM_W)
    zm = (z0 + zs) / 2 + 0.15
    Fr.box(db, sc - hw, sc + hw, 0.012, 0.05, zm - 0.03, zm + 0.03, TRIM_W, "FTD")
    Fr.box(db, sc - 0.02, sc + 0.02, 0.012, 0.045, z0, zs + rise - 0.03, TRIM_W, "FLR")
    # stone sill and the white arched hood moulding with drop ears
    Fr.box(mb, sc - hw - 0.13, sc + hw + 0.13, 0.0, 0.12, z0 - 0.12, z0, TRIM_W, "FTDLR")
    arch_band(Fr, db, sc, hw, zs, rise, 0.13, 0.0, 0.14, TRIM_W, ext=0.0)
    _, (zc, R, half) = arch(sc, hw, zs, rise)
    for sg in (-1, 1):
        xe = sc + sg * (R + 0.065) * math.sin(half)
        ze = zc + (R + 0.065) * math.cos(half)
        Fr.box(db, xe - 0.08, xe + 0.08, 0.0, 0.14, ze - 0.22, ze + 0.02, TRIM_W, "FTDLR")


for b in OH_WIN_B:
    oh_window(FE, E_mb, E_db, sE(b))

# downpipes (dark) from the cornice to the addition roof
for b in (-13.6, -6.7):
    sc = sE(b)
    zr = Z(add_roof_h(*FE.xy(sc, 0.3)))
    FE.box(E_db, sc - 0.05, sc + 0.05, 0.02, 0.12, zr - 0.05, 13.62, TRIM_D, "FLRT")

# cornice: dark frieze band under the slab and brackets (E, N and W; the S wall is inside the corner block)
CORN_BOT = Z(NS["CORN_BOT"])                               # 13.87


def oh_frieze_and_brackets(Fr, mb, db, s0, s1, step, sf=None):
    """frieze from sf (default s0) to s1; brackets every ~step from s0 + 0.25 to s1 - 0.25"""
    sf = s0 if sf is None else sf
    Fr.box(mb, sf, s1, 0.0, 0.06, CORN_BOT - 0.27, CORN_BOT, TRIM_D, "FDL" if sf > 0 else "FD")
    n = max(1, int(round((s1 - s0) / step)))
    for k in range(n + 1):
        x = s0 + 0.25 + (s1 - s0 - 0.5) * k / n
        Fr.box(db, x - 0.07, x + 0.07, 0.06, 0.24, CORN_BOT - 0.36, CORN_BOT, TRIM_D, "FTDLR")


# E face: the frieze starts at s 0.04 (clear of the corner block cornice return's 0.04 frieze) and the first bracket at
# s 0.30 (clear of its corona, b -17.00..-16.78), so the two cornices share no planes (review defect 5)
oh_frieze_and_brackets(FE, E_mb, E_db, 0.12, FE.L, 1.2, sf=0.04)

# central brick cross gable in the E mansard (apex Z 16.97, base half width 2.2), brick wall + slate rakes
GB_B, GB_HW, GB_Z0, GB_APEX, GB_D = -8.9, 2.2, Z(NS["CORN_TOP"]) - 0.02, 16.97, 1.6
sg_ = sE(GB_B)
FE.prof_prism(E_mb, [(sg_ - GB_HW, GB_Z0), (sg_ + GB_HW, GB_Z0), (sg_, GB_APEX - 0.03)], -GB_D, 0.0, BRICK, BRICK)
slope = (GB_APEX - GB_Z0) / GB_HW
for sgn in (-1, 1):                                       # rake roofs: 0.16 thick slabs, white front edge
    e0 = sg_ + sgn * (GB_HW + 0.18)
    ze = GB_Z0 - 0.18 * slope + 0.02
    zr = GB_APEX
    T = 0.16
    pts = [(e0, ze), (sg_, zr), (sg_, zr + T), (e0, ze + T)]
    if sgn < 0:
        pts = pts[::-1]
    FE.prof_prism(E_mb, pts, -GB_D, 0.18, TRIM_W, SLATE)
oh_window(FE, E_mb, E_db, sg_, hw=0.30, z0=14.65, zs=15.85, rise=0.30)

# ---- mansard dormers (round-arched, white fronts, slate cheeks / barrel tops)
DM_HW, DM_Z0, DM_ZS, DM_DEPTH = 0.55, Z(NS["CORN_TOP"]), 15.95, 1.1


def dormer(Fr, mb, db, sc, wf=-0.05, hw=DM_HW, z0=DM_Z0, zs=DM_ZS, depth=DM_DEPTH):
    prof = arched_shape(sc, hw, z0, zs, hw, n=6)
    Fr.prof_prism(mb, prof, wf - depth, wf, TRIM_W, lambda i: TRIM_W if i == 0 else SLATE)
    arch_band(Fr, db, sc, hw, zs, hw, 0.06, wf, wf + 0.06, TRIM_W)          # arched hood edge
    g = arched_shape(sc, 0.31, z0 + 0.28, zs - 0.08, 0.31, n=6)
    Fr.quad(db, [(a, wf + 0.012, z) for a, z in g], (0, 1, 0), GLASS)
    Fr.box(db, sc - 0.31, sc + 0.31, wf, wf + 0.05, z0 + 0.82, z0 + 0.87, TRIM_W, "FTD")   # meeting rail


for b in (-12.0, -5.4, -2.7):
    dormer(FE, E_mb, E_db, sE(b))
emit(E_mb, "F_OldE_skin", "FACADE_E")
emit(E_db, "F_OldE_detail", DETAIL, collide=False)

# ---- N face (over Subway; the street tree hides the wall: plain brick, frieze + brackets, two dormers)
FN = F(H(ME, MN), H(MW, MN))                               # s = ME - a
N_mb, N_db = MB(), MB()
oh_frieze_and_brackets(FN, N_mb, N_db, 0.0, FN.L, 1.2)
for a in (2.4, 4.6):
    dormer(FN, N_mb, N_db, ME - a)
emit(N_mb, "F_OldN_skin", "FACADE_N")
emit(N_db, "F_OldN_detail", DETAIL, collide=False)

# ---- W face (0.6 m gap to the Forbes-Craig Apartments): plain brick + frieze
FW = F(H(MW, MN), H(MW, MSB))
W_mb = MB()
FW.box(W_mb, 0.0, FW.L, 0.0, 0.06, CORN_BOT - 0.27, CORN_BOT, TRIM_D, "FD")
emit(W_mb, "F_OldW_skin", "FACADE_W")

# ---- S slope dormer (over the corner block roof) and the SW pavilion's arched window
FS_old = F(H(MW, MSB), H(ME, MSB))                         # s = a - MW
S_mb, S_db = MB(), MB()
dormer(FS_old, S_mb, S_db, 6.1 - MW)
FP = F(H(MW, NS["PAV"][2]), H(ME, NS["PAV"][2]))           # pavilion S face, b -16.60
pc = (NS["PAV"][0] + NS["PAV"][1]) / 2 - MW
dormer(FP, S_mb, S_db, pc, wf=0.12, hw=0.60, z0=16.25, zs=17.85, depth=0.15)

# ---- chimneys: corbelled caps
for nm in ("M_Chimney_E", "M_Chimney_N"):
    _, a0, a1, b0, b1, t = [c for c in NS["CHIMNEYS"] if c[0] == nm][0]
    zt = Z(t)
    wprism(DET_ROOF, NS["rectH"](a0 - 0.07, a1 + 0.07, b0 - 0.07, b1 + 0.07), zt - 0.30, zt, BRICK)
    wprism(DET_ROOF, NS["rectH"](a0 - 0.035, a1 + 0.035, b0 - 0.035, b1 + 0.035), zt - 0.55, zt - 0.30, BRICK,
           top=False)
# the E chimney's street stack: Street View 255 shows it rising from the cornice in front of the mansard (the lidar
# cluster at a 8.38..8.99 is only its set-back top), with two rows of two tall arched panels and a corbelled cap
CH_A1 = 9.45
wprism(S_mb, NS["rectH"](9.05, CH_A1, -15.00, -13.15), Z(NS["CORN_TOP"]) - 0.02, 17.55, BRICK)
wprism(S_mb, NS["rectH"](9.00, CH_A1 + 0.06, -15.06, -13.09), 17.35, 17.60, BRICK)
FCH = F(H(CH_A1, -15.00), H(CH_A1, -13.15))
for sc in (0.55, 1.30):
    for z0, zs in ((14.45, 15.45), (15.85, 16.95)):
        sh_ = arched_shape(sc, 0.22, z0, zs, 0.22)
        FCH.quad(S_db, [(a, 0.008, z) for a, z in sh_], (0, 1, 0), MEMB)
# mansard curb: a thin dark band along the deck edge
DE_PTS = [H(NS["DW"], NS["DS"]), H(NS["DE"], NS["DS"]), H(NS["DE"], NS["DN"]), H(NS["DW"], NS["DN"])]
strips(DET_ROOF, DE_PTS + [DE_PTS[0]], 0.04, Z(NS["D_EDGE"]) - 0.14, Z(NS["D_EDGE"]) + 0.02, TRIM_D)

# ================================================================== CORNER BLOCK
# ---- S face (Forbes Ave): s = a - MW (a -0.30 .. 9.77)
FS = F(CB[0], CB[1])
sA = lambda a: a - MW
S2_mb, S2_db = MB(), MB()
L_S = FS.L
G_FORBES = ground_f(FS, 0.0, L_S)
Z_PLINTH, Z_GW0, Z_GW1 = 5.00, 5.12, 7.94                  # stall riser top, ground-window sill / head
Z_BELT0, Z_BELT1 = 8.36, 8.79                              # belt course
Z_UW0, Z_UW1 = 10.90, 12.74                                # upper windows
Z_SIGN0, Z_SIGN1 = 9.77, 10.62                             # CHASE letters
ROWS4 = [Z_GW0 + (Z_GW1 - Z_GW0) * k / 4 for k in (1, 2, 3)]


def pier(Fr, mb, s0, s1, z0, z1, sides="FLRT"):
    Fr.box(mb, s0, s1, 0.0, 0.08, z0, z1, STUCCO, sides)


def cb_ground_window(Fr, mb, db, s0, s1, ncol):
    grid_glass(Fr, mb, db, s0, s1, Z_GW0, Z_GW1, ncol, ROWS4, GLASS, TRIM_W, w=0.012, fw=0.07, bw=0.04)
    Fr.box(mb, s0 - 0.02, s1 + 0.02, 0.0, 0.10, Z_GW0 - 0.06, Z_GW0, CAST, "FTLR")   # sill


def cb_upper_window(Fr, mb, db, s0, s1, mull=False, gm=GLASS):
    Fr.rect_w(mb, s0, s1, Z_UW0, Z_UW1, 0.012, gm)
    Fr.box(db, s0, s1, 0.012, 0.05, Z_UW0, Z_UW0 + 0.06, TRIM_W, "FT")
    Fr.box(db, s0, s1, 0.012, 0.05, Z_UW1 - 0.06, Z_UW1, TRIM_W, "FD")
    Fr.box(db, s0, s0 + 0.06, 0.012, 0.05, Z_UW0, Z_UW1, TRIM_W, "FR")
    Fr.box(db, s1 - 0.06, s1, 0.012, 0.05, Z_UW0, Z_UW1, TRIM_W, "FL")
    if mull:
        x = (s0 + s1) / 2
        Fr.box(db, x - 0.04, x + 0.04, 0.012, 0.05, Z_UW0, Z_UW1, TRIM_W, "FLR")
    # stucco surround (reads as the reveal) and a sill
    Fr.box(mb, s0 - 0.12, s0, 0.0, 0.07, Z_UW0, Z_UW1 + 0.12, STUCCO, "FLRT")
    Fr.box(mb, s1, s1 + 0.12, 0.0, 0.07, Z_UW0, Z_UW1 + 0.12, STUCCO, "FLRT")
    Fr.box(mb, s0, s1, 0.0, 0.07, Z_UW1, Z_UW1 + 0.12, STUCCO, "FTD")
    Fr.box(mb, s0 - 0.17, s1 + 0.17, 0.0, 0.11, Z_UW0 - 0.10, Z_UW0, STUCCO, "FTDLR")


# piers (ground floor), stall risers, windows
pier(FS, S2_mb, sA(-0.30), sA(0.62), Z_BASE, Z_BELT0)                  # W pilaster
pier(FS, S2_mb, sA(8.18), sA(8.42), Z_BASE, Z_BELT0)
# the corner pier (wraps onto the Craig face) is one mitred run with the Craig half: see "SE corner" below
FS.box(S2_mb, sA(1.81), sA(8.18), 0.0, 0.05, Z_BASE, Z_PLINTH, CAST, "FLRT")
FS.box(S2_mb, sA(8.42), sA(9.44), 0.0, 0.05, Z_BASE, Z_PLINTH, CAST, "FT")
cb_ground_window(FS, S2_mb, S2_db, sA(5.23), sA(8.18), 4)
cb_ground_window(FS, S2_mb, S2_db, sA(8.42), sA(9.44), 2)
# grey metal panel infill with the high dark window. The panel is split around the window so the glass sits in a
# reveal (w 0.012, frame 0.012..0.042) instead of 2 mm in front of the panel (review defect 3: z-fighting at range)
PW0, PW1, PZ0, PZ1 = sA(3.48), sA(4.90), 6.95, 7.85
FS.box(S2_mb, sA(2.60), sA(5.16), 0.0, 0.03, Z_PLINTH, PZ0, MGREY, "FLRT")
FS.box(S2_mb, sA(2.60), sA(5.16), 0.0, 0.03, PZ1, Z_GW1, MGREY, "FLRTD")
FS.box(S2_mb, sA(2.60), PW0, 0.0, 0.03, PZ0, PZ1, MGREY, "FLR")
FS.box(S2_mb, PW1, sA(5.16), 0.0, 0.03, PZ0, PZ1, MGREY, "FLR")
for a in (3.45, 4.30):
    FS.box(S2_db, sA(a) - 0.01, sA(a) + 0.01, 0.03, 0.04, Z_PLINTH, 6.90, TRIM_D, "FLR")
FS.box(S2_db, sA(2.60), sA(5.16), 0.03, 0.04, 6.00, 6.02, TRIM_D, "FTD")
grid_glass(FS, S2_mb, S2_db, PW0, PW1, PZ0, PZ1, 1, [], GLASS, TRIM_D, w=0.012, fw=0.05, d=0.03)
# frieze between the ground windows and the belt, and the belt course: one mitred run along Forbes and S Craig (with
# the corner pier below), so the obtuse SE corner closes (review defect 2); built after the Craig face, see below
# upper floor
cb_upper_window(FS, S2_mb, S2_db, sA(2.17), sA(3.07))
cb_upper_window(FS, S2_mb, S2_db, sA(3.87), sA(6.52), mull=True, gm=GLIGHT)
cb_upper_window(FS, S2_mb, S2_db, sA(7.32), sA(8.22))

# "4551" office door in its recess (a 0.62..1.81, 0.60 deep), dark awning with the number on its valance
FD = F(H(DOOR_F[0], CS + DOOR_F_D), H(DOOR_F[1], CS + DOOR_F_D))      # the door wall, outward = -b
zs_f = round(max(ground_z(*FD.xy(x, w)) for x in (0.1, 0.6, 1.1) for w in (0.05, 0.3, 0.62)) + 0.01, 3)
LD = FD.L
FD.box(S2_mb, 0.0, LD, 0.0, DOOR_F_D + 0.001, Z_BASE, zs_f - 0.01, CONC, "T")    # recess floor (walkable)
FD.rect_w(S2_mb, 0.12, LD - 0.12, zs_f, 6.30, 0.012, GLASS)                       # glass door leaf
FD.box(S2_db, 0.12, LD - 0.12, 0.012, 0.06, 6.22, 6.30, TRIM_D, "FD")
for x0, x1 in ((0.0, 0.12), (LD - 0.12, LD)):
    FD.box(S2_mb, x0, x1, 0.0, 0.07, zs_f, 6.60, TRIM_D, "FLRT")
FD.box(S2_db, 0.24, LD - 0.24, 0.012, 0.05, zs_f + 0.06, zs_f + 0.28, TRIM_D, "FTD")   # kick plate
FD.box(S2_db, LD - 0.30, LD - 0.26, 0.06, 0.11, zs_f + 0.90, zs_f + 1.30, SILVER, "FTDLR")  # pull
FD.rect_w(S2_mb, 0.12, LD - 0.12, 6.30, 6.60, 0.012, GLASS)                       # transom
FD.box(S2_mb, 0.0, LD, -0.01, 0.07, zs_f - 0.03, zs_f + 0.01, CONC, "FT")        # threshold
# lintel closing the notch above the door head
FD.box(S2_mb, 0.0, LD, 0.0, DOOR_F_D, 6.60, Z(CB_LOW) - 0.005, STUCCO, "FD")
# awning (from the wall at Z 7.94 down to 7.25, 0.9 m out; valance to 6.95)
AW0, AW1 = sA(DOOR_F[0] - 0.07), sA(DOOR_F[1] + 0.07)
FS.quad(S2_db, [(AW0, 0.0, 7.94), (AW1, 0.0, 7.94), (AW1, 0.90, 7.25), (AW0, 0.90, 7.25)], (0, 0.6, 1), TRIM_D)
FS.quad(S2_db, [(AW0, 0.0, 7.94), (AW1, 0.0, 7.94), (AW1, 0.90, 7.25), (AW0, 0.90, 7.25)], (0, -0.6, -1), TRIM_D)
FS.rect_w(S2_db, AW0, AW1, 6.95, 7.25, 0.90, TRIM_D)
FS.rect_w(S2_db, AW0, AW1, 6.95, 7.25, 0.90 - 0.002, TRIM_D, sign=-1)
for x, sg in ((AW0, -1), (AW1, 1)):
    FS.quad(S2_db, [(x, 0.0, 7.94), (x, 0.90, 7.25), (x, 0.90, 6.95)], (sg, 0, 0), TRIM_D)
    FS.quad(S2_db, [(x, 0.0, 7.94), (x, 0.90, 7.25), (x, 0.90, 6.95)], (-sg, 0, 0), TRIM_D)
sign("SIGN_4", FS, sA(0.90), sA(1.53), 6.99, 7.21, "4551", TRIM_D, 0.90, 0.012)
sign("SIGN_5", FS, sA(1.97), sA(2.45), 5.55, 6.25, "(white tenant plaque: Ellen Freeman law office, small print)",
     WPANEL, 0.0, 0.02)
sign("SIGN_1", FS, sA(3.08), sA(7.12), Z_SIGN0, Z_SIGN1, "CHASE", STUCCO, 0.0, 0.05)
emit(S2_mb, "F_CornerS_skin", "FACADE_S")
emit(S2_db, "F_CornerS_detail", DETAIL, collide=False)

# ---- E face (S Craig St): v -19.36 (SE corner) .. -12.84 (NE corner)
FC = F(CB[1], CB[2])
sV = lambda v: FC.s_of(*G(CB_FACE(v), v))
C_mb, C_db = MB(), MB()
L_C = FC.L
pier(FC, C_mb, sV(-17.60), sV(-17.20), Z_BASE, Z_BELT0)
pier(FC, C_mb, sV(-13.90), L_C, Z_BASE, Z_BELT0, sides="FLT")
FC.box(C_mb, sV(-19.00), sV(-13.90), 0.0, 0.05, Z_BASE, Z_PLINTH, CAST, "FT")
cb_ground_window(FC, C_mb, C_db, sV(-19.00), sV(-17.60), 2)
cb_ground_window(FC, C_mb, C_db, sV(-17.20), sV(-13.90), 4)
# SE corner: corner pier (0.08 proud), frieze (0.03) and belt course (0.12) as mitred runs around the obtuse corner
strips(C_mb, [FS.xy(sA(9.44)), CB[1], FC.xy(sV(-19.00))], 0.08, Z_BASE, Z_BELT0, STUCCO)
strips(C_mb, [CB[0], CB[1], CB[2]], 0.03, Z_GW1, Z_BELT0, STUCCO)
strips(C_mb, [CB[0], CB[1], CB[2]], 0.12, Z_BELT0, Z_BELT1, STUCCO)
cb_upper_window(FC, C_mb, C_db, sV(-18.78), sV(-17.93))
cb_upper_window(FC, C_mb, C_db, sV(-17.43), sV(-14.78), mull=True, gm=GLIGHT)
cb_upper_window(FC, C_mb, C_db, sV(-14.28), sV(-13.43))
sign("SIGN_2", FC, sV(-18.40), sV(-14.30), Z_SIGN0, Z_SIGN1, "CHASE", STUCCO, 0.0, 0.05)
sign("SIGN_3", FC, sV(-17.20), sV(-15.00), 12.88, 13.36,
     "(white panel: ELLEN FREEMAN / IMMIGRATION LAW, blue letters)", WPANEL, 0.0, 0.03)
emit(C_mb, "F_CornerE_skin", "FACADE_E")
emit(C_db, "F_CornerE_detail", DETAIL, collide=False)

# ---- top cornice: frieze, bed moulding, corona along Forbes, S Craig and the short N return (proud kept small: the
#      lidar face lines are taken at cornice height, so the cornice's outer edge is already near the massing face)
CB_LINE = [CB[0], CB[1], CB[2], H(ME, CN)]
CORN_MB = MB()
strips(CORN_MB, CB_LINE, 0.04, 13.70, 13.98, STUCCO)
strips(CORN_MB, CB_LINE, 0.12, 13.98, 14.17, STUCCO)
strips(CORN_MB, CB_LINE, 0.22, 14.17, 14.55, STUCCO)
emit(CORN_MB, "F_CornerCornice", "FACADE_S")

# ================================================================== FRONT ADDITION (S Craig St)
FA = F(ADD[1], ADD[2])                                     # SE (on the corner block's N line) -> NE (G v = 0)
sAV = lambda v: FA.s_of(*G(ADD_FACE(v), v))
V_SE = to_G(*ADD[1])[1]
A_mb, A_db = MB(), MB()
L_A = FA.L
Z_BAND0, Z_BAND1, Z_TRANS, Z_STORE1 = 7.75, 8.35, 7.05, 7.75
Z_FAS_TOP = Z(NS["ADD_FASCIA_TOP"])                        # 10.09


def store(v0, v1, ncol):
    s0, s1 = sAV(v0), sAV(v1)
    zb = round(ground_f(FA, s0, s1) + 0.35, 3)
    FA.box(A_mb, s0, s1, 0.0, 0.03, Z_BASE, zb, CONC, "FT")
    rows = [r for r in (zb + (Z_TRANS - zb) / 3, zb + 2 * (Z_TRANS - zb) / 3, Z_TRANS) if r < Z_STORE1 - 0.1]
    grid_glass(FA, A_mb, A_db, s0, s1, zb, Z_STORE1, ncol, rows, GLASS, SILVER, w=0.012, fw=0.07, bw=0.05)


# piers
FA.box(A_mb, 0.0, sAV(-12.51), 0.0, 0.05, Z_BASE, Z_BAND0, WPANEL, "FRT")
FA.box(A_mb, sAV(-7.30), sAV(-6.47), 0.0, 0.05, Z_BASE, Z_BAND0, WPANEL, "FLRT")
FA.box(A_mb, sAV(-0.72), L_A, 0.0, 0.05, Z_BASE, Z_BAND0, WPANEL, "FLT")
store(-12.51, -7.30, 5)
store(-6.47, -2.64, 4)
store(-1.52, -0.72, 1)
# the "420" door (Chase branch entrance): single glass leaf with a silver frame, transom with the number
DS0, DS1 = sAV(-2.64), sAV(-1.52)
zs_a = round(max(ground_z(*FA.xy(x, w)) for x in (DS0, (DS0 + DS1) / 2, DS1) for w in (0.05, 0.3, 0.6)) + 0.01, 3)
for x0, x1 in ((DS0, DS0 + 0.07), (DS1 - 0.07, DS1)):
    FA.box(A_mb, x0, x1, 0.0, 0.07, Z_BASE, Z_STORE1, SILVER, "FLRT")
grid_glass(FA, A_mb, A_db, DS0 + 0.07, DS1 - 0.07, zs_a, Z_TRANS, 1, [], GLASS, SILVER, w=0.012, fw=0.09)
FA.box(A_db, DS0 + 0.16, DS1 - 0.16, 0.012, 0.05, zs_a + 0.06, zs_a + 0.26, SILVER, "FTD")     # bottom rail
FA.box(A_db, DS0 + 0.17, DS0 + 0.21, 0.06, 0.12, zs_a + 0.85, zs_a + 1.35, SILVER, "FTDLR")    # pull (S stile)
FA.box(A_mb, DS0, DS1, -0.01, 0.10, zs_a - 0.04, zs_a + 0.005, CONC, "FTLR")                  # threshold
grid_glass(FA, A_mb, A_db, DS0 + 0.07, DS1 - 0.07, Z_TRANS, Z_STORE1, 1, [], GLASS, SILVER, w=0.012, fw=0.05)
FA.box(A_mb, DS0, DS1, 0.0, 0.08, Z_TRANS - 0.04, Z_TRANS + 0.04, SILVER, "FTD")             # door head
sign("SIGN_6", FA, (DS0 + DS1) / 2 - 0.20, (DS0 + DS1) / 2 + 0.20, 7.24, 7.46, "420", GLASS, 0.013, 0.004)
# projecting light band (lidar strip h ~3.66 in front of the fascia), white panel fascia with joints, coping
FA.box(A_mb, 0.0, L_A, 0.0, 0.25, Z_BAND0, Z_BAND1, WPANEL, "FTDLR")
NJ = 10
for k in range(1, NJ):
    x = L_A * k / NJ
    FA.box(A_db, x - 0.012, x + 0.012, 0.0, 0.012, Z_BAND1, Z_FAS_TOP - 0.08, SILVER, "FLR")
FA.box(A_db, 0.0, L_A, -0.02, 0.04, Z_FAS_TOP - 0.06, Z_FAS_TOP + 0.03, SILVER, "FTDLR")
emit(A_mb, "F_AddE_skin", "FACADE_E")
emit(A_db, "F_AddE_detail", DETAIL, collide=False)

# ================================================================== roofs / small parts
emit(S_mb, "F_OldS_skin", "ROOFS")
emit(S_db, "F_OldS_detail", DETAIL, collide=False)
emit(DET_ROOF, "F_Roof_detail", DETAIL, collide=False)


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

# ------------------------------------------------------------------ report, verify, save
print("SILLS", {"420_door": zs_a, "4551_door": zs_f}, "G_FORBES", round(G_FORBES, 2))
print("DOORS", {"420": [round(c, 2) for c in FA.xy((DS0 + DS1) / 2)],
                "4551": [round(c, 2) for c in FD.xy(LD / 2)]})
print("ADD", "V_SE", round(V_SE, 2), "L_A", round(L_A, 2), "L_C", round(L_C, 2), "L_S", round(L_S, 2))
print("WALK_CRAIG", [round(ground_z(*FA.xy(x, 0.8)), 2) for x in (0.5, 3, 6, 9, 12)],
      "WALK_FORBES", [round(ground_z(*FS.xy(x, 0.8)), 2) for x in (0.5, 3, 6, 9)])
dg = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
mats_used = set()
for c in [top] + list(top.children):
    t = 0
    for o in c.objects:
        if o.type != "MESH":
            continue
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        mats_used |= {m.name for m in o.data.materials if m}
        e.to_mesh_clear()
    tris[c.name] = t
    total += t
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats_used), sorted(mats_used))
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
r.pop("lidar_only_sample_xy", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

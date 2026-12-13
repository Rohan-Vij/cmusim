# 418 South Craig Street, Subway (OSM way/272917029, NOT CMU): facades and roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_418.blend \
#       --python blender/reference/craig_418/src/facades.py
# 1. re-execs massing.py (rebuilds CRAIG_418_MASSING, no verify / save), then edits the massing:
#    - the N party line follows craig_414's S wall (its grid line v' = -0.25) instead of the OSM line v = 10.4. Both
#      agree at the front (v 10.42), but the OSM line runs up to 1.07 m into craig_414's model at the rear. The lidar
#      cannot split the two roofs (one continuous membrane), so we give way to the neighbour hero: otherwise the two
#      roofs would z-fight in a 9 m^2 wedge and the shared units would be built twice.
#      M_RTU_1b lies wholly past that line (it is craig_414's M_RTU_3) and is dropped; M_RTU_1 / _3 / _4 are clipped
#      to it (their N ends are craig_414's M_Vent_1 / M_RTU_2 and an unmodelled strip);
#    - M_Main's front wall moves back to the storefront planes, 0.45 m (south bay) and 0.38 m (north bay) behind the
#      fascia face, as in Street View (the piers' side faces and the fascia soffits show in both obliques);
#    - M_Parapet_S / _N (the grey siding fascias) reach down to their real bottom edges, Z 7.84 (south, with the dark
#      lip) and 8.28 (north), so they overhang the recessed storefronts. Their tops and faces are unchanged;
#    - walls repainted: MAT_PaintedMasonry is the dark painted block of the rear and party walls (same colour as
#      craig_414); the fascias are MAT_SidingGrey; MAT_Brick is only the red brick piers.
# 2. rebuilds every other child collection of CRAIG_418 (FACADE_E, FACADE_W, ROOFS, TRIM_DETAIL, SIGN_DETAIL);
# 3. box UVs, 4. lidar check, save.
#
# Evidence (reference only, nothing saved or traced; NOTES.md "Facades"): Street View Sep 2026 from the east kerb:
#   - the 416 S Craig pano (frontal, heading 272, pitch 8, vfov 80 at 1536x695). Camera fitted on the two pier pairs
#     (x residuals <= 7 px; camera at about W (-270.9, -26.4), Z 6.8). Heights are rescaled per bay between the
#     sidewalk and the lidar fascia tops (10.19 / 10.36), so they are good to about +/-0.15 m;
#   - the 420 S Craig pano (heading 320): the south bay's siding fascia is vertical (not mansard), with a soffit and a
#     dark lip under it, the recessed storefront, the door with a pull on the north stile, the white jamb panel by the
#     middle pier, and the Chase addition's white pilaster at the south end (no brick pier on our side);
#   - the 411 S Craig pano (heading 215): the north faces of the piers (storefront recess ~0.38 m), the green transom.
#   EAST (S Craig St front), south to north (v = grid v along the front, u = 14.05 - 0.067 v):
#   - v 0.00..0.12  light return panel against the Chase one-storey addition (theirs, white pilaster);
#   - v 0.12..4.93  south bay (green-trimmed seating room, no sign): low dark base, a narrow pane to v 0.58, a big pane
#     to 2.82, single glass door 2.82..3.86 (top 6.80, transom over it), sidelight to 4.60, white jamb panel to 4.93;
#     dark header 7.12..7.26, transom glass 7.26..7.84, dark lip 7.84..8.11, grey lap siding 8.11..10.19;
#   - v 4.93..5.47  red brick pier, full height (cap at 10.36);
#   - v 5.47..10.10 north bay, SUBWAY: two panes split at v 7.00, glass door 8.55..9.34 (top 6.85, transom), sidelight to
#     10.10; dark header 7.12..7.40, dark-green transom glass 7.40..8.28, dark trim 8.28..8.40, grey lap siding to 10.36
#     with the SUBWAY letters (v 6.44..9.46, Z 8.52..9.13) and an "Open" sign on the glass by the door;
#   - v 10.10..10.40 our half of the red brick Subway / Rose Tea pier (craig_414 models the other half).
#   SOUTH / NORTH: party walls (Chase; the continuous Rose Tea roof): massing faces.
#   WEST (rear, yard): dark painted block, no openings seen (the tree hides it; no public view): massing faces with a
#     metal roof-edge flashing (no proud skin, so the verify's model-only count stays 0).
#   ROOF: dark membrane, white-sealed curb rectangle round the unit cluster (Google top-down), unit louvres / fans.
# Frames: G = building grid (massing.py): u east (toward S Craig St), v north, TH 1.1 deg.
# Wall frame: s along a->b, w outward (right of a->b seen from above), z = world Z; for the front w = 0 is the fascia
# face (the lidar front line).
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "craig_418", "CRAIG_418"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, Z, H0 = MS["G"], MS["Z"], MS["H0"]
roof, dem_at, front_u, rear_u = MS["roof"], MS["dem_at"], MS["front_u"], MS["rear_u"]
Z_BASE, hb = MS["Z_BASE"], MS["hb"]
OX, OY, TH = MS["OX"], MS["OY"], MS["TH"]
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def invG(x, y):
    dx, dy = x - OX, y - OY
    return dx * _c + dy * _s, -dx * _s + dy * _c


def rz(u, v):
    """world Z of the roof membrane at grid (u, v)"""
    return Z(roof(u, v))


# ------------------------------------------------------------------ the N party line = craig_414's S wall
# craig_414 grid: origin (-302.996, -26.889), TH 4.7 deg; its S wall is v' = -0.25 (Street View fit of the Subway /
# Rose Tea pier, NOTES.md of craig_414). Mapped into our grid it is a straight line v = NA + NB u.
_c4, _s4 = math.cos(math.radians(4.7)), math.sin(math.radians(4.7))


def G414(u, v):
    return (-302.996 + u * _c4 - v * _s4, -26.889 + u * _s4 + v * _c4)


(_ua, _va), (_ub, _vb) = invG(*G414(0.0, -0.25)), invG(*G414(21.2, -0.25))
NB = (_vb - _va) / (_ub - _ua)
NA = _va - NB * _ua


def nline(u):
    return NA + NB * u


KF = math.hypot(1.0, (MS["FRONT_N"] - MS["FRONT_S"]) / 10.4)   # length of the front per unit v (1.0022)


def front_at_n(d):
    """grid point where the line d metres (perpendicular) behind the front meets the N party line"""
    v = 10.4
    for _ in range(30):
        u = front_u(v) - d * KF
        v = nline(u)
    return (front_u(v) - d * KF, v)


def rear_at_n():
    v = 10.4
    for _ in range(30):
        v = nline(rear_u(v))
    return (rear_u(v), v)


NW = rear_at_n()                                   # (-3.61, 9.36)
NE_F = front_at_n(0.0)                             # (13.35, 10.42)
V_NF = NE_F[1]

RS, RN = 0.45, 0.38                                # storefront recess behind the fascia face: south / north bay
VP0, VP1 = 4.93, 5.47                              # middle pier
VNP = 10.10                                        # south face of the Subway / Rose Tea pier
V_NP1 = 10.40                                      # our half ends here (craig_414 takes the rest)
Z_S_TOP, Z_N_TOP = Z(MS["PARA"][0][2]), Z(MS["PARA"][1][2])  # 10.19 / 10.36
Z_S_LIP0, Z_S_SID0 = 7.84, 8.11                    # south: dark lip bottom, siding bottom
Z_N_TRIM0, Z_N_SID0 = 8.28, 8.40                   # north: trim bottom, siding bottom
Z_HDR = 7.12                                       # storefront header bottom (both bays)
OFFG = 0.02                                        # glass plane in front of the storefront wall

BRICK, MASON, SIDING, MEMB, METAL = "MAT_Brick", "MAT_PaintedMasonry", "MAT_SidingGrey", "MAT_RoofMembraneDark", \
    "MAT_MetalGrey"
GLASS, GGREEN, DARK, COPING = "MAT_GlassDark", "MAT_GlassGreenDark", "MAT_MullionDark", "MAT_MetalCoping"
WHITE, CONC = "MAT_WhitePanel", "MAT_Concrete"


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


mat(BRICK, (0.47, 0.20, 0.14), 0.85)                      # red-orange brick piers (shared with craig_414)
mat(MASON, (0.30, 0.29, 0.28), 0.85)                      # dark painted block: rear and party walls (craig_414)
mat(SIDING, (0.70, 0.70, 0.68), 0.75)                     # light grey lap siding of the fascias (craig_414)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)     # dark shop glazing (shared)
mat(GGREEN, (0.05, 0.19, 0.12), 0.08, 0.2, cull=False)    # Subway's dark-green transom glazing
mat(DARK, (0.13, 0.13, 0.14), 0.45, 0.5)                  # dark storefront frames, header, lip (shared)
mat(COPING, (0.78, 0.78, 0.76), 0.5, 0.5)                 # light metal coping / flashing (shared)
mat(WHITE, (0.86, 0.85, 0.81), 0.6)                       # white jamb panel, return, roof seal curbs (shared)
mat(CONC, (0.62, 0.61, 0.58), 0.85)                       # recess floors (shared)
for n in (MEMB, METAL):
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


for nm in ["M_Main", "M_Parapet_S", "M_Parapet_N"] + [u[0] for u in MS["UNITS"]]:
    drop(nm)
prism = MS["prism"]
fS = lambda v: front_u(v) - RS * KF
fN = lambda v: front_u(v) - RN * KF
POLY2 = [(0.0, 0.0), (fS(0.0), 0.0), (fS(5.2), 5.2), (fN(5.2), 5.2), front_at_n(RN), NW]
prism("M_Main", POLY2, hb, roof, [MASON, MEMB], side_mat=0, top_mat=1)

PD = MS["PARA_D"]                                         # 0.6 m deep fascia / parapet
fF = lambda v, d: front_u(v) - d * KF
prism("M_Parapet_S", [(fF(0, PD), 0.0), (fF(0, 0), 0.0), (fF(5.2, 0), 5.2), (fF(5.2, PD), 5.2)],
      Z_S_LIP0 + 0.005 - H0, MS["PARA"][0][2], [SIDING])       # review: the facade lip / soffit own the underside
prism("M_Parapet_N", [(fF(5.2, PD), 5.2), (fF(5.2, 0), 5.2), front_at_n(0.0), front_at_n(PD)],
      Z_N_TRIM0 + 0.005 - H0, MS["PARA"][1][2], [SIDING])

UNITS = []
CLIP = {"M_RTU_1": 9.55, "M_RTU_3": 9.85, "M_RTU_4": 10.12}   # N ends at the party line (minus ~0.03..0.1)
for nm, a0, a1, b0, b1, dh in MS["UNITS"]:
    if nm == "M_RTU_1b":
        continue                                          # wholly past the party line: craig_414's M_RTU_3
    b1 = min(b1, CLIP.get(nm, b1))
    assert b1 < nline(a0) and b1 < nline(a1), nm
    top = roof((a0 + a1) / 2, (b0 + b1) / 2) + dh         # same top rule as massing.py (centre of the clipped box)
    prism(nm, [(a0, b0), (a1, b0), (a1, b1), (a0, b1)], lambda u, v: roof(u, v) - 0.15, top, [METAL])
    UNITS.append((nm, a0, a1, b0, b1, Z(top)))            # world Z (review: h-vs-Z mix-up skipped every louvre)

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


class Wall:
    """A facade plane between grid points a=(u,v) and b=(u,v); outward = right of a->b seen from above.
    Local coordinates (s, w, z): s along a->b, w outward, z world Z."""

    def __init__(s, name, a, b, side):
        s.name, s.side = name, side
        s.p0 = Vector((*G(*a), 0.0))
        s.p1 = Vector((*G(*b), 0.0))
        d = s.p1 - s.p0
        s.L = d.length
        s.t = d / s.L
        s.n = Vector((s.t.y, -s.t.x, 0.0))
        s.mb, s.db = MB(), MB()          # facade (collides), non-colliding detail

    def P(s, sc, w, z):
        return s.p0 + s.t * sc + s.n * w + Vector((0, 0, z))

    def N(s, ds, dw, dz):
        return s.t * ds + s.n * dw + Vector((0, 0, dz))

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


def emit_wall(W):
    emit(W.mb, f"F_{W.name}_skin", f"FACADE_{W.side}")
    emit(W.db, f"F_{W.name}_detail", DETAIL, collide=False)


def gbox(mb, u0, u1, v0, v1, z0, z1, m, sides="TDNESW"):
    P = [G(u0, v0), G(u1, v0), G(u1, v1), G(u0, v1)]
    b = [Vector((x, y, z0)) for x, y in P]
    t = [Vector((x, y, z1)) for x, y in P]
    if "T" in sides:
        mb.face(t, (0, 0, 1), m)
    if "D" in sides:
        mb.face(b[::-1], (0, 0, -1), m)
    for i, sd in enumerate("SENW"):
        if sd not in sides:
            continue
        j = (i + 1) % 4
        c = (b[i] + b[j]) / 2 - (b[0] + b[2]) / 2
        mb.face([b[i], b[j], t[j], t[i]], c, m)


# ================================================================== EAST: the S Craig St front
E = Wall("E", (front_u(0.0), 0.0), NE_F, "E")
se = lambda v: v * KF                                       # s along the front of grid v (front starts at v 0)


def walk(v):
    """S Craig St sidewalk (DEM 0.8 m out of the fascia face); report only"""
    u = front_u(v) + 0.8
    return dem_at(*G(u, v))


_TER = bpy.data.objects.get("REF_terrain")         # the sim's ground surface (REF, never exported)
_TBVH = None
if _TER is not None:
    from mathutils.bvhtree import BVHTree
    _TBVH = BVHTree.FromObject(_TER, bpy.context.evaluated_depsgraph_get())


def ground_z(u, v):
    """REF_terrain height at grid (u, v) (falls back to the 1 m lidar DEM)"""
    if _TBVH is not None:
        M = _TER.matrix_world
        Mi = M.inverted()
        hit = _TBVH.ray_cast(Mi @ Vector((*G(u, v), 100.0)), (Mi.to_3x3() @ Vector((0, 0, -1))).normalized())
        if hit[0] is not None:
            return (M @ hit[0]).z
    return dem_at(*G(u, v))


def recess_ground(v, d):
    """highest terrain across the recess at front station v: w = -d + 0.02, -d / 2 and 0 (fascia face)"""
    return max(ground_z(front_u(v) + w * KF, v) for w in (-d + 0.02, -d / 2, 0.0))


def sill(a, b, d):
    """door sill: the highest terrain in the recess at both jambs and the middle of the doorway + 0.01
    (review: sampling the DEM 0.8 m out on the sidewalk buried the thresholds 6-14 cm, the DEM rises toward the face)"""
    return round(max(recess_ground(v, d) for v in (a, (a + b) / 2, b)) + 0.01, 3)


def floor_slab(v0, v1, d, breaks=()):
    """recess floor (concrete) from the storefront plane w = -d to the fascia face; piecewise along the front with
    each station's top = the highest terrain across the recess there + 0.01 (never under the sim's ground); collides
    (the approach to the doors). Returns the floor top as a function of v (piecewise linear)."""
    vs = sorted({v0, v1, *[b for b in breaks if v0 < b < v1],
                 *[v0 + (v1 - v0) * k / 6 for k in range(1, 6)]})
    zt = [recess_ground(v, d) + 0.01 for v in vs]
    for i in range(len(vs) - 1):
        a, b, za, zb = se(vs[i]), se(vs[i + 1]), zt[i], zt[i + 1]
        E.quad(E.mb, [(a, -d, za), (b, -d, zb), (b, 0.0, zb), (a, 0.0, za)], (0, 0, 1), CONC)
        E.quad(E.mb, [(a, 0.0, Z_BASE), (b, 0.0, Z_BASE), (b, 0.0, zb), (a, 0.0, za)], (0, 1, 0), CONC)
    a, b = se(v0), se(v1)
    E.quad(E.mb, [(a, -d, Z_BASE), (a, 0.0, Z_BASE), (a, 0.0, zt[0]), (a, -d, zt[0])], (-1, 0, 0), CONC)
    E.quad(E.mb, [(b, -d, Z_BASE), (b, 0.0, Z_BASE), (b, 0.0, zt[-1]), (b, -d, zt[-1])], (1, 0, 0), CONC)

    def f(v):
        v = min(max(v, vs[0]), vs[-1])
        for i in range(len(vs) - 1):
            if v <= vs[i + 1]:
                return zt[i] + (zt[i + 1] - zt[i]) * (v - vs[i]) / (vs[i + 1] - vs[i])
        return zt[-1]
    f.vs, f.zt = vs, zt
    return f


def fmax(f, a, b):
    """highest floor top over a..b (includes the stations in between)"""
    return max([f(a), f(b)] + [z for v, z in zip(f.vs, f.zt) if a <= v <= b])


def frame(a, b, za, zt, w, fw=0.06, d=0.05, bars_z=(), bars_s=(), m=DARK):
    """frame on the glass plane w: sill / head / jambs, optional transoms (z) and mullions (s)"""
    E.box(E.db, a, b, w, w + d, za, za + fw, m, "FT")
    E.box(E.db, a, a + fw, w, w + d, za, zt, m, "FR")
    E.box(E.db, b - fw, b, w, w + d, za, zt, m, "FL")
    E.box(E.db, a, b, w, w + d, zt - fw, zt, m, "FD")
    for z in bars_z:
        E.box(E.db, a + fw, b - fw, w, w + d * 0.8, z - 0.03, z + 0.03, m, "FTD")
    for x in bars_s:
        E.box(E.db, x - 0.03, x + 0.03, w, w + d * 0.8, za + fw, zt - fw, m, "FLR")


def glass(a, b, za, zt, w, gm=GLASS, **kw):
    E.rect_w(E.mb, a, b, za, zt, w, gm)
    frame(a, b, za, zt, w, **kw)


def door(a, b, zs, zt, w, pull_right=True):
    """single glass door leaf a..b (s), sill zs, head zt, on plane w; threshold + frame + rails + pull"""
    E.rect_w(E.mb, a, b, zs, zt, w, GLASS)
    frame(a, b, zs, zt, w, fw=0.09, m=DARK)
    E.box(E.db, a + 0.09, b - 0.09, w, w + 0.04, zs + 0.06, zs + 0.24, DARK, "FTD")     # bottom rail
    px = (b - 0.17, b - 0.14) if pull_right else (a + 0.14, a + 0.17)
    E.box(E.db, px[0], px[1], w + 0.05, w + 0.11, zs + 0.85, zs + 1.25, DARK, "FTDLR")  # pull
    E.box(E.mb, a, b, w - 0.02, w + 0.08, zs - 0.06, zs + 0.01, DARK, "FTLR")            # threshold


def coping(a, b, w0, w1, z):
    E.box(E.mb, a, b, w0, w1, z, z + 0.05, COPING, "FBTDLR")


# ---- piers (red brick), faces 0.03 proud of the fascias
def pier(v0, v1, d, ztop, sides="FTLR"):
    E.box(E.mb, se(v0), se(v1), -d, 0.03, Z_BASE, ztop, BRICK, sides)
    coping(se(v0) - 0.02, se(v1) + 0.02, -0.62, 0.06, ztop)


pier(VP0, VP1, RS, Z_N_TOP, sides="FBTLR")           # back face (review: open slot above M_Parapet_S)
pier(VNP, V_NP1, RN, Z_N_TOP, sides="FTL")            # the N face is the party line (craig_414's half beyond)

# ---- fascias: lap siding lines (exposure 0.15 m), dark bottom lip / trim, soffits, copings
def siding(v0, v1, z0, z1):
    z = z0 + 0.15
    while z < z1 - 0.08:
        E.box(E.db, se(v0), se(v1), 0.0, 0.02, z - 0.025, z, SIDING, "FD")
        z += 0.15


siding(0.0, VP0, Z_S_SID0, Z_S_TOP)
siding(VP1, VNP, Z_N_SID0, Z_N_TOP)
E.box(E.mb, se(0.0), se(VP0), -0.10, 0.015, Z_S_LIP0, Z_S_SID0, DARK, "FTDL")          # south: dark lip band
E.rect_z(E.mb, se(0.0), se(VP0), -RS, -0.10, Z_S_LIP0, -1, SIDING)                      # south soffit
E.box(E.db, se(VP1), se(VNP), 0.0, 0.015, Z_N_TRIM0, Z_N_SID0, DARK, "FTD")             # north: dark trim board
E.rect_z(E.mb, se(VP1), se(VNP), -RN, 0.0, Z_N_TRIM0, -1, SIDING)                       # north soffit
coping(se(0.0), se(VP0), -PD - 0.02, 0.04, Z_S_TOP)
coping(se(VP1), se(VNP), -PD - 0.02, 0.04, Z_N_TOP)

# ---- south return against the Chase addition (light panel, like the addition's white pilaster)
E.box(E.mb, se(0.0), se(0.12), -RS, 0.0, Z_BASE, Z_S_LIP0, WHITE, "FTR")

# ---- south bay (no sign; green-trimmed seating room, tenant not confirmed), storefront plane w = -RS
fz = floor_slab(0.12, VP0, RS, breaks=(0.58, 2.82, 3.86, 4.60))
w = -RS + OFFG
SD = (2.82, 3.86)
kS = lambda a, b: E.box(E.mb, se(a), se(b), -RS, w + 0.05, Z_BASE, fmax(fz, a, b) + 0.12, DARK, "FT")
kS(0.12, SD[0])
kS(SD[1], 4.60)
glass(se(0.12), se(SD[0]), fmax(fz, 0.12, SD[0]) + 0.12, Z_HDR, w, bars_s=[se(0.58)])
zs_s = max(sill(*SD, RS), fmax(fz, *SD))
ZH_S = max(6.80, round(zs_s + 2.05, 3))                                                   # leaf >= 2.0 m
E.box(E.mb, se(SD[0]) - 0.06, se(SD[0]), -RS, w + 0.06, Z_BASE, Z_HDR, DARK, "FTLR")   # door posts
E.box(E.mb, se(SD[1]), se(SD[1]) + 0.06, -RS, w + 0.06, Z_BASE, Z_HDR, DARK, "FTLR")
door(se(SD[0]), se(SD[1]), zs_s, ZH_S, w, pull_right=True)
glass(se(SD[0]), se(SD[1]), ZH_S, Z_HDR, w, fw=0.05)                                    # door transom
glass(se(SD[1]) + 0.06, se(4.60), fmax(fz, SD[1], 4.60) + 0.12, Z_HDR, w)              # sidelight
E.box(E.mb, se(4.60), se(VP0), -RS, w + 0.04, Z_BASE, Z_HDR, WHITE, "FTL")             # white jamb panel
E.box(E.mb, se(0.12), se(VP0), -RS, w + 0.08, Z_HDR, 7.26, DARK, "FTD")                # header
glass(se(0.12), se(VP0), 7.26, Z_S_LIP0, w, fw=0.05, bars_s=[se(0.58), se(SD[0]), se(SD[1]), se(4.60)])

# ---- north bay: SUBWAY, storefront plane w = -RN
ND = (8.55, 9.34)
fz = floor_slab(VP1, VNP, RN, breaks=(7.00, ND[0] - 0.06, ND[0], ND[1], ND[1] + 0.06))
w = -RN + OFFG
kN = lambda a, b: E.box(E.mb, se(a), se(b), -RN, w + 0.05, Z_BASE, fmax(fz, a, b) + 0.12, DARK, "FT")
kN(VP1, ND[0] - 0.06)
kN(ND[1] + 0.06, VNP)
glass(se(VP1), se(ND[0]) - 0.06, fmax(fz, VP1, ND[0]) + 0.12, Z_HDR, w, bars_s=[se(7.00)])
zs_n = max(sill(*ND, RN), fmax(fz, *ND))
ZH_N = max(6.85, round(zs_n + 2.05, 3))
E.box(E.mb, se(ND[0]) - 0.06, se(ND[0]), -RN, w + 0.06, Z_BASE, Z_HDR, DARK, "FTLR")
E.box(E.mb, se(ND[1]), se(ND[1]) + 0.06, -RN, w + 0.06, Z_BASE, Z_HDR, DARK, "FTLR")
door(se(ND[0]), se(ND[1]), zs_n, ZH_N, w, pull_right=False)
glass(se(ND[0]), se(ND[1]), ZH_N, Z_HDR, w, fw=0.05)
glass(se(ND[1]) + 0.06, se(VNP), fmax(fz, ND[1], VNP) + 0.12, Z_HDR, w)
E.box(E.mb, se(VP1), se(VNP), -RN, w + 0.08, Z_HDR, 7.40, DARK, "FTD")                 # header
glass(se(VP1), se(VNP), 7.40, Z_N_TRIM0, w, gm=GGREEN, fw=0.05, bars_s=[se(7.00), se(ND[0])])   # green transom


# ---- signs (wording read in Street View, Sep 2026)
def sign(name, a, b, z0, z1, text, m, w0, d):
    sg = MB()
    E.box(sg, a, b, w0, w0 + d, z0, z1, m, "FTDLR")
    ob = emit(sg, name, "SIGN_DETAIL", collide=False)
    ob["text"] = text
    return ob


sign("SIGN_1", se(6.44), se(9.46), 8.52, 9.13, "SUBWAY", SIDING, 0.0, 0.04)
sign("SIGN_2", se(7.86), se(8.24), 6.70, 6.83, "Open", DARK, w + 0.012, 0.008)
emit_wall(E)

# ================================================================== WEST: rear wall (massing face) + roof-edge flashing
Ww = Wall("W", NW, (0.0, 0.0), "W")
# one sloped strip (review: 4 flat segments stepped ~2.4 cm); the roof is a plane and the rear wall straight, so the
# per-end Z is exact
za, zb = rz(*NW) + 0.02, rz(0.0, 0.0) + 0.02
Ww.quad(Ww.db, [(0.0, 0.015, za - 0.20), (Ww.L, 0.015, zb - 0.20), (Ww.L, 0.015, zb), (0.0, 0.015, za)], (0, 1, 0), COPING)
Ww.quad(Ww.db, [(0.0, 0.0, za), (Ww.L, 0.0, zb), (Ww.L, 0.015, zb), (0.0, 0.015, za)], (0, 0, 1), COPING)
emit_wall(Ww)

# ================================================================== ROOFS: seal curbs, unit louvres / fan grilles
RD_ = MB()
# white-sealed curb rectangle round the unit cluster (Google top-down): low strips on the membrane
CU0, CU1, CV0, CV1, CW = 3.0, 11.0, 2.0, 7.0, 0.14


def sloped_box(mb, u0, u1, v0, v1, zf, d0, d1, m):
    """closed box over grid rect u0..u1 x v0..v1 whose bottom / top follow zf(u, v) + d0 / d1 per corner (planar)"""
    C = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    b = [Vector((*G(u, v), zf(u, v) + d0)) for u, v in C]
    t = [Vector((*G(u, v), zf(u, v) + d1)) for u, v in C]
    mb.face(t, (0, 0, 1), m)
    mb.face(b[::-1], (0, 0, -1), m)
    ctr = sum(b, Vector((0, 0, 0))) / 4
    for i in range(4):
        j = (i + 1) % 4
        c = (b[i] + b[j]) / 2 - ctr
        mb.face([b[i], b[j], t[j], t[i]], Vector((c.x, c.y, 0)), m)


# review: flat boxes floated up to 0.24 m on the 0.31 m roof fall; now they follow the membrane (+0.06 / -0.06).
# The E/W strips stop at the N/S strips so no faces overlap.
for (u0, u1, v0, v1) in ((CU0, CU1, CV0, CV0 + CW), (CU0, CU1, CV1 - CW, CV1),
                         (CU0, CU0 + CW, CV0 + CW, CV1 - CW), (CU1 - CW, CU1, CV0 + CW, CV1 - CW)):
    sloped_box(RD_, u0, u1, v0, v1, rz, -0.06, 0.06, WHITE)
for nm, u0, u1, v0, v1, zt in UNITS:
    zb = max(rz(u0, v0), rz(u1, v1)) + 0.12
    if zt - zb < 0.4:
        continue
    # louvre panel on the E face (toward the street), fan grille on top of the bigger units
    P0, P1 = Vector((*G(u1 + 0.012, v0 + 0.10), 0)), Vector((*G(u1 + 0.012, v1 - 0.10), 0))
    RD_.face([P0 + Vector((0, 0, zb)), P1 + Vector((0, 0, zb)), P1 + Vector((0, 0, zt - 0.15)),
              P0 + Vector((0, 0, zt - 0.15))], Vector((*G(1, 0), 0)) - Vector((*G(0, 0), 0)), DARK)
    if (u1 - u0) * (v1 - v0) > 1.2:
        r = min(0.4, min(u1 - u0, v1 - v0) * 0.33)
        fu, fv = (u0 + u1) / 2, (v0 + v1) / 2
        gbox(RD_, fu - r, fu + r, fv - r, fv + r, zt, zt + 0.02, DARK, "T")
emit(RD_, "F_Roof_detail", DETAIL, collide=False)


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
print("NLINE v = %.4f + %.5f u" % (NA, NB), "NW", [round(c, 3) for c in NW], "NE_F", [round(c, 3) for c in NE_F],
      "NE_store", [round(c, 3) for c in front_at_n(RN)])
print("SILLS", {"south": zs_s, "subway": zs_n},
      "WALK", [round(walk(v), 2) for v in (0.2, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)])
print("DOORS", {k: [round(c, 2) for c in G(front_u((d[0] + d[1]) / 2) - r * KF, (d[0] + d[1]) / 2)]
                for k, d, r in (("south", SD, RS), ("subway", ND, RN))})
print("UNITS", [(u[0], round(u[4], 2), round(u[5], 2)) for u in UNITS])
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

# 4615 Forbes Avenue (OSM way/44157444) facades + roofs for CMU Sim. Re-runnable:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_4615.blend \
#       --python blender/reference/forbes_4615/src/facades.py
# 1. re-execs massing.py (rebuilds FORBES_4615_MASSING; no verify / save) and recesses its two bands by BAND_IN,
# 2. rebuilds every other child collection of FORBES_4615 (facades, roofs, detail) and SIGN_1, 3. box UVs (1 unit = 1 m),
# 4. lidar check, save.
#
# Imagery (reference only; Street View Nov 2024: head-on from Forbes Ave at the stair (h 0 / h 350, fov 60-90), the SE
# corner from 4621 Forbes (h 315), the E half from 4634 Forbes looking W (h 270), the SW from 4609 Forbes (h 40);
# Google top-down 3D for the roof):
#   Upper storey: an egg-crate of white precast. Deep fins, wedge-shaped in plan (wide where they meet the glass,
#       narrow at the face: seen head-on each fin shows a lit and a shaded flank), flaring at head and foot so the
#       tall dark windows have chamfered corners. Each fin runs into a projecting block in both bands (the "teeth":
#       the bands read as a row of blocks with shadow gaps between them under a continuous coping line, sloped
#       soffit on the top blocks). Solid corner piers. Head-on count: about 4.3 windows per 8 m column bay, i.e. a
#       1.86 m module: 17 windows between the corner piers on Forbes, 16 on the 31 m side faces. A low transom
#       (the blinds line) in every window.
#   Ground floor: dark-framed glass wall on the landing, 4 white columns (head-on: u 2.8 / 10.85 / 18.85 / 26.8)
#       just in front of it, a central bank of 4 dark bronze glass doors under a white "4615 FORBES" panel. White tube
#       railings on the terrace edges, dark handrails on the stair (both cheeks and a centre rail), a low brick wall
#       with a pipe rail along the sidewalk west of the stair, in front of the higher brick planter tier.
#   East side (4621 / 4634 Forbes): glass at the south end of the recessed ground floor, then red-brown brick; columns
#       along the box edge; the terrace railing on the podium edge.
#   West side (Zebina Way) and rear (Flossie Way): not seen at street level (the alley is tight to the Chipotle
#       building; Street View does not drive Flossie Way). Assumed: same fins, ground floor mirrored from the east
#       (glass at the south end, then brick), rear ground floor brick with a service door under the canopy the lidar
#       sees at 6.8-7.0 east of the west tower; the rear end bays beside the towers solid precast (Google 3D).
# Frames: G = building grid (massing.py): u east along Forbes, v north; the FRONT is the south face (v = BOX v0).
# Face frame: s along the face (counter-clockwise seen from above), w outward (w = 0 is the lidar fin face), z = Z.
import json
import math

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP = "forbes_4615", "FORBES_4615"
SRC = ROOT + f"/blender/reference/{SLUG}/src/"

MS = {"__name__": "__v__"}
exec(open(SRC + "massing.py").read(), MS)          # fresh massing (no verify / save)
G, dem_at = MS["G"], MS["dem_at"]
OX, OY, TH = MS["OX"], MS["OY"], MS["TH"]
BOX, CORE_IN = MS["BOX"], MS["CORE_IN"]
ROOF_Z, COPING_Z, COPING_W = MS["ROOF_Z"], MS["COPING_Z"], MS["COPING_W"]
CORNICE_BOT, LEDGE_TOP, SOFFIT_Z = MS["CORNICE_BOT"], MS["LEDGE_TOP"], MS["SOFFIT_Z"]
TOWERS, TOWER_N = MS["TOWERS"], MS["TOWER_N"]
GF, GF_Z, PODIUM, STAIR, SIDEWALK_Z = MS["GF"], MS["GF_Z"], MS["PODIUM"], MS["STAIR"], MS["SIDEWALK_Z"]
Z_BASE, RTUS = MS["Z_BASE"], MS["RTUS"]
LAND_Z, LAND_U, RECESSES, RECESS_Z = MS["LAND_Z"], MS["LAND_U"], MS["RECESSES"], MS["RECESS_Z"]
RECESS_V0, RECESS_V1 = MS["RECESS_V0"], MS["RECESS_V1"]
bu0, bu1, bv0, bv1 = BOX
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))

BAND_IN = 0.30        # the two bands sit back behind the teeth (shadow gaps between the blocks, head-on and oblique)
CP = CORE_IN          # solid corner piers, as deep as the fins (0.90 x 0.90 in plan)
MODULE = 1.86         # window module (head-on: ~4.3 windows per 8 m column bay)
FIN_LEVELS = ((LEDGE_TOP - 0.15, 0.66, 0.32), (LEDGE_TOP + 0.40, 0.42, 0.15),
              (CORNICE_BOT - 0.40, 0.42, 0.15), (CORNICE_BOT + 0.18, 0.66, 0.32))   # (z, half-width at glass, at face)
TOOTH_HW = 0.34       # half-width of a band block at the face (the fin flare runs into it)
TRANSOM_Z = 9.80      # blinds line / low transom of each window (head-on: ~1/4 of the window height)

PRECAST, GLASS, BRICK, CONC = "MAT_PrecastWhite", "MAT_Glass", "MAT_Brick", "MAT_Concrete"
BRONZE, WHITE_RAIL, RTU = "MAT_DarkBronze", "MAT_WhiteSteel", "MAT_RooftopMetal"


def inv_g(x, y):
    dx, dy = x - OX, y - OY
    return dx * _c + dy * _s, -dx * _s + dy * _c


def gz(u, v):
    return dem_at(*G(u, v))


# ------------------------------------------------------------------ clean the previous facade pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(bpy.data.objects):
    if o.name.startswith("SIGN_") and not o.users_collection:
        bpy.data.objects.remove(o)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)


# ------------------------------------------------------------------ materials (names shared with other heroes)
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


for n in (PRECAST, GLASS, BRICK, CONC, RTU, "MAT_RoofMembrane"):
    assert n in bpy.data.materials, n                  # from massing.py
mat(BRONZE, (0.12, 0.10, 0.08), 0.5, 0.4)              # window transoms, glass-wall mullions, doors, handrails
mat(WHITE_RAIL, (0.86, 0.86, 0.84), 0.4, 0.1)          # white tube terrace railings
mat("MAT_SignWhite", (0.88, 0.88, 0.86), 0.5)          # "4615 FORBES" panel


# ------------------------------------------------------------------ mesh builder (grid G coords -> world)
def W3(p):
    x, y = G(p[0], p[1])
    return Vector((x, y, p[2]))


class MB:
    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, out, m):
        """pts in G (u, v, z); out: a point the face must look away from (the solid's centre)."""
        P = [W3(p) for p in pts]
        n = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            n += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if n.length < 1e-10:
            return
        c = sum(P, Vector((0, 0, 0))) / len(P)
        if n.dot(c - W3(out)) < 0:
            P = P[::-1]
        i = len(s.v)
        s.v += P
        s.f.append(tuple(range(i, i + len(P))))
        s.m.append(s._mi(m))

    def loft(s, rings, m, caps=(True, True), mats=None):
        """Closed solid through rings of equal vertex count (each ring a convex polygon in G 3D)."""
        def cen(*rs):                                   # each segment is convex: orient against its own centre
            pts = [p for r in rs for p in r]
            return tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))
        n = len(rings[0])
        for a, b in zip(rings, rings[1:]):
            c = cen(a, b)
            for i in range(n):
                j = (i + 1) % n
                s.face([a[i], a[j], b[j], b[i]], c, mats[i] if mats else m)
        if caps[0]:
            s.face(rings[0], cen(rings[0], rings[1]), m)
        if caps[1]:
            s.face(rings[-1], cen(rings[-2], rings[-1]), m)

    def box(s, u0, u1, v0, v1, z0, z1, m, top=None, bottom=True):
        if u1 - u0 < 1e-4 or v1 - v0 < 1e-4 or z1 - z0 < 1e-4:
            return
        r0 = [(u0, v0, z0), (u1, v0, z0), (u1, v1, z0), (u0, v1, z0)]
        r1 = [(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)]
        cen = ((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
        for i in range(4):
            j = (i + 1) % 4
            s.face([r0[i], r0[j], r1[j], r1[i]], cen, m)
        s.face(r1, cen, top or m)
        if bottom:
            s.face(r0, cen, m)

    def bar(s, a, b, hw, hz, m):
        """Straight bar from a to b (G 3D), square-ish section: hw across (horizontal), hz up."""
        d = Vector(b) - Vector(a)
        h = Vector((d.x, d.y, 0.0))
        side = Vector((-h.y, h.x, 0.0)).normalized() * hw if h.length > 1e-6 else Vector((hw, 0, 0))
        up = Vector((0, 0, hz))

        def ring(p):
            p = Vector(p)
            return [tuple(p + side + up), tuple(p - side + up), tuple(p - side - up), tuple(p + side - up)]
        s.loft([ring(a), ring(b)], m)

    def cyl(s, u, v, z0, z1, r, m, n=12):
        r0 = [(u + r * math.cos(2 * math.pi * k / n), v + r * math.sin(2 * math.pi * k / n), z0) for k in range(n)]
        r1 = [(p[0], p[1], z1) for p in r0]
        s.loft([r0, r1], m)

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
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


def emit(mb, name, cname, nocollide=False):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(cname).objects.link(ob)
    if nocollide:
        ob["cm_collide"] = 0
    return ob


class Face:
    """Upper-box face: origin o (G uv), unit tangent t, outward n, length L."""

    def __init__(s, side, o, t, L):
        s.side, s.o, s.t, s.L = side, o, t, L
        s.n = (t[1], -t[0])                            # right of t seen from above = outward (CCW walk)

    def uv(s, sd, w):
        return (s.o[0] + s.t[0] * sd + s.n[0] * w, s.o[1] + s.t[1] * sd + s.n[1] * w)

    def p(s, sd, w, z):
        return (*s.uv(sd, w), z)

    def box(s, mb, s0, s1, w0, w1, z0, z1, m):
        a, b = s.uv(s0, w0), s.uv(s1, w1)
        mb.box(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), z0, z1, m)

    def prism(s, mb, s0, s1, prof, m):
        """profile [(w, z), ...] (convex) extruded along s from s0 to s1"""
        mb.loft([[s.p(s0, w, z) for w, z in prof], [s.p(s1, w, z) for w, z in prof]], m)


LS, LE = bu1 - bu0, bv1 - bv0
FACES = {
    "S": Face("S", (bu0, bv0), (1, 0), LS),
    "E": Face("E", (bu1, bv0), (0, 1), LE),
    "N": Face("N", (bu1, bv1), (-1, 0), LS),
    "W": Face("W", (bu0, bv1), (0, -1), LE),
}


# ------------------------------------------------------------------ massing edits: recess both bands by BAND_IN
def inset_band(name, d):
    o = bpy.data.objects[name]
    for v in o.data.vertices:
        u, vv = inv_g(v.co.x, v.co.y)
        u = bu0 + d if abs(u - bu0) < 0.05 else (bu1 - d if abs(u - bu1) < 0.05 else u)
        vv = bv0 + d if abs(vv - bv0) < 0.05 else (bv1 - d if abs(vv - bv1) < 0.05 else vv)
        v.co.x, v.co.y = G(u, vv)
    o.data.update()


inset_band("M_Upper_Ledge", BAND_IN)
inset_band("M_Upper_Cornice", BAND_IN)


# ------------------------------------------------------------------ UPPER STOREY: fins, teeth, corner piers, windows
def tower_span(f):
    """s ranges of the N face covered by the rear towers (no fins / teeth there)"""
    if f.side != "N":
        return []
    return [(bu1 - t1, bu1 - t0) for t0, t1 in TOWERS]


SOLID_SIDE_BAYS = 3   # REVIEW 3: blank precast panel at the S (Forbes) end of the E and W faces, ~3 modules wide
#                       (Street View from 4634 Forbes h 320 and 4608 Forbes h 35); the N ends are not seen: left glazed


def solid_end_bays(f):
    """Solid precast infill spans (s0, s1): N face end bays beside the towers (Google 3D); the S end of E and W."""
    p = (f.L - 2 * CP) / round((f.L - 2 * CP) / MODULE)
    if f.side == "N":
        return [(CP, bu1 - TOWERS[1][1]), (bu1 - TOWERS[0][0], f.L - CP)]
    if f.side == "E":
        return [(CP, CP + SOLID_SIDE_BAYS * p)]
    if f.side == "W":
        return [(f.L - CP - SOLID_SIDE_BAYS * p, f.L - CP)]
    return []


TOOTH_BOT = [(-BAND_IN - 0.02, SOFFIT_Z), (0.0, SOFFIT_Z), (0.0, LEDGE_TOP - 0.15), (-BAND_IN - 0.02, LEDGE_TOP + 0.02)]
TOOTH_TOP = [(-BAND_IN - 0.02, CORNICE_BOT - 0.02), (0.0, CORNICE_BOT + 0.18), (0.0, COPING_Z - 0.13),
             (-BAND_IN - 0.02, COPING_Z - 0.13)]
COUNT = {"fins": 0, "teeth": 0, "windows": 0}

for side, f in FACES.items():
    fins, det = MB(), MB()
    nb = round((f.L - 2 * CP) / MODULE)
    p = (f.L - 2 * CP) / nb
    skip = tower_span(f)
    for k in range(1, nb):
        sc = CP + k * p
        if any(a - 0.6 < sc < b + 0.6 for a, b in skip):
            continue
        if any(a + 0.3 < sc < b - 0.3 for a, b in solid_end_bays(f)):
            f.prism(fins, sc - TOOTH_HW, sc + TOOTH_HW, TOOTH_BOT, PRECAST)     # teeth stay over the infill
            f.prism(fins, sc - TOOTH_HW, sc + TOOTH_HW, TOOTH_TOP, PRECAST)
            COUNT["teeth"] += 2
            continue
        rings = []
        for z, hb, hf in FIN_LEVELS:
            rings.append([f.p(sc - hb, -CORE_IN - 0.02, z), f.p(sc + hb, -CORE_IN - 0.02, z),
                          f.p(sc + hf, 0.0, z), f.p(sc - hf, 0.0, z)])
        fins.loft(rings, PRECAST)
        f.prism(fins, sc - TOOTH_HW, sc + TOOTH_HW, TOOTH_BOT, PRECAST)
        f.prism(fins, sc - TOOTH_HW, sc + TOOTH_HW, TOOTH_TOP, PRECAST)
        COUNT["fins"] += 1
        COUNT["teeth"] += 2
    # windows: one per bay (minus tower / solid bays); low transom bar across the face behind the fins
    for k in range(nb):
        a, b = CP + k * p, CP + (k + 1) * p
        if any(x0 - 0.3 < (a + b) / 2 < x1 + 0.3 for x0, x1 in skip + solid_end_bays(f)):
            continue
        f.box(det, a + 0.30, b - 0.30, -CORE_IN, -CORE_IN + 0.05, TRANSOM_Z - 0.03, TRANSOM_Z + 0.03, BRONZE)
        f.box(det, a + 0.30, b - 0.30, -CORE_IN, -CORE_IN + 0.08, LEDGE_TOP + 0.20, LEDGE_TOP + 0.26, BRONZE)  # sill
        COUNT["windows"] += 1
    for a, b in solid_end_bays(f):                   # solid precast infill of the rear end bays
        f.box(fins, a, b, -CORE_IN - 0.02, -CORE_IN + 0.10, LEDGE_TOP - 0.02, CORNICE_BOT + 0.02, PRECAST)
    # corner pier + corner band blocks at the start of this face (the face before closes the other side)
    f.box(fins, 0.0, CP, -CP, 0.0, SOFFIT_Z, COPING_Z - 0.13, PRECAST)
    emit(fins, f"F_Upper_{side}", f"FACADE_{side}")
    emit(det, f"F_Upper_{side}_frames", "FRAME_DETAIL", nocollide=True)


# ------------------------------------------------------------------ GROUND FLOOR (recessed under the box)
gu0, gu1, gv0, gv1 = GF
Z_HEAD = 7.45                                          # door head / transom of the glass wall
ZS = SOFFIT_Z


def glass_wall_u(mb, v_face, sgn, u0, u1, n, low=None):
    """dark bronze mullion grid on a glass wall along u at v = v_face (outward = sgn * v); low = (ua, ub, z): a bay
    whose sill drops to z (the lowered entry)."""
    vv = sorted((v_face, v_face + sgn * 0.10))
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        z0 = low[2] if low and low[0] - 0.05 <= u <= low[1] + 0.05 else GF_Z
        mb.box(u - 0.04, u + 0.04, *vv, z0, ZS, BRONZE)
    for z0, z1 in ((Z_HEAD, Z_HEAD + 0.07), (ZS - 0.15, ZS)):
        mb.box(u0, u1, *vv, z0, z1, BRONZE)
    if low:
        mb.box(u0, low[0], *vv, GF_Z, GF_Z + 0.12, BRONZE)
        mb.box(low[0], low[1], *vv, low[2], low[2] + 0.12, BRONZE)
        mb.box(low[1], u1, *vv, GF_Z, GF_Z + 0.12, BRONZE)
    else:
        mb.box(u0, u1, *vv, GF_Z, GF_Z + 0.12, BRONZE)


def glass_wall_v(mb, u_face, sgn, v0, v1, n):
    for k in range(n + 1):
        v = v0 + (v1 - v0) * k / n
        mb.box(*sorted((u_face, u_face + sgn * 0.10)), v - 0.04, v + 0.04, GF_Z, ZS, BRONZE)
    for z0, z1 in ((GF_Z, GF_Z + 0.12), (Z_HEAD, Z_HEAD + 0.07), (ZS - 0.15, ZS)):
        mb.box(*sorted((u_face, u_face + sgn * 0.10)), v0, v1, z0, z1, BRONZE)


gs, gsd = MB(), MB()                                   # ground floor solids / detail
# front glass wall (v = gv0): 22 lites of ~1.36 m (head-on: 6 lites per column bay), doors in the centre
# entry bay u 8.58..20.83 (mullions 7..16) drops to the landing at LAND_Z (REVIEW 2)
glass_wall_u(gsd, gv0, -1, gu0, gu1, 22, low=(LAND_U[0], LAND_U[1], LAND_Z))
DOOR = (12.90, 16.50)                                  # 4 leaves of 0.90 under the sign (head-on)
Z_DOOR = LAND_Z + 2.30                                 # door head 6.85; glass transom above up to the 7.45 line
for k in range(5):
    u = DOOR[0] + 0.90 * k
    gsd.box(u - 0.06, u + 0.06, gv0 - 0.12, gv0, LAND_Z, Z_HEAD, BRONZE)            # stiles (to the transom line)
gsd.box(DOOR[0] - 0.06, DOOR[1] + 0.06, gv0 - 0.12, gv0, Z_DOOR, Z_DOOR + 0.10, BRONZE)   # door head bar
for k in range(4):
    u = DOOR[0] + 0.90 * k
    gsd.box(u + 0.06, u + 0.84, gv0 - 0.12, gv0, LAND_Z, LAND_Z + 0.25, BRONZE)    # bottom rails
    gsd.box(u + 0.06, u + 0.84, gv0 - 0.12, gv0, Z_DOOR - 0.12, Z_DOOR, BRONZE)    # top rails
    gsd.box(u + 0.15, u + 0.75, gv0 - 0.16, gv0 - 0.12, LAND_Z + 0.95, LAND_Z + 1.02, BRONZE)  # push bars
# front columns (head-on), just in front of the glass; the middle two stand on the lowered landing
COL = 0.55
for uc in (2.80, 10.85, 18.85, 26.80):
    zc = LAND_Z if LAND_U[0] < uc < LAND_U[1] else GF_Z
    gs.box(uc - COL / 2, uc + COL / 2, gv0 - 0.65, gv0 - 0.10, zc - 0.05, ZS + 0.02, PRECAST, bottom=False)
# sunken recesses (REVIEW 1): a lower-storey glass wall with a door against the podium at v RECESS_V1, under a white
# precast parapet / spandrel (top 5.80) that guards the terrace edge above it
for k, (r0, r1) in enumerate(RECESSES):
    zf = RECESS_Z[k]
    zp = 4.85
    gs.box(r0, r1, RECESS_V1 - 0.12, RECESS_V1 - 0.02, zf - 0.05, zp, GLASS, bottom=False)
    n = 3
    for i in range(n + 1):
        u = r0 + 0.05 + (r1 - r0 - 0.10) * i / n
        gsd.box(u - 0.04, u + 0.04, RECESS_V1 - 0.20, RECESS_V1 - 0.12, zf, zp, BRONZE)
    gsd.box(r0, r1, RECESS_V1 - 0.20, RECESS_V1 - 0.12, zf, zf + 0.12, BRONZE)
    um = (r0 + r1) / 2
    gs.box(um - 0.50, um + 0.50, RECESS_V1 - 0.26, RECESS_V1 - 0.20, zf, zf + 2.20, BRONZE)   # door leaf
    gsd.box(um - 0.58, um + 0.58, RECESS_V1 - 0.28, RECESS_V1 - 0.12, zf + 2.20, zf + 2.30, BRONZE)
    gs.box(r0, r1, RECESS_V1 - 0.35, RECESS_V1 + 0.02, zp, 5.80, PRECAST)
# east / west columns along the box edge, same 8 m rhythm from the front (4621 / 4634 Forbes views)
for vc in (10.25, 18.25, 26.25):
    gs.box(bu1 - 1.07, bu1 - 0.52, vc - COL / 2, vc + COL / 2, GF_Z - 0.05, ZS + 0.02, PRECAST, bottom=False)
    gs.box(bu0 + 0.50, bu0 + 1.05, vc - COL / 2, vc + COL / 2, GF_Z - 0.05, ZS + 0.02, PRECAST, bottom=False)
# east wall (u = gu1): glass at the south end, then red-brown brick; west mirrored (assumed)
V_GLASS_END = 10.30
glass_wall_v(gsd, gu1, 1, gv0, V_GLASS_END, 6)
glass_wall_v(gsd, gu0, -1, gv0, V_GLASS_END, 6)
gs.box(gu1, gu1 + 0.05, V_GLASS_END, gv1, GF_Z - 0.05, ZS, BRICK)
gs.box(gu0 - 0.05, gu0, V_GLASS_END, gv1, GF_Z - 0.05, ZS, BRICK)
# rear (north, Flossie Way): brick, a service door under the striped canopy east of the west tower (lidar 6.75-7.0)
gs.box(gu0, gu1, gv1, gv1 + 0.05, GF_Z - 0.05, ZS, BRICK)
zd = round(gz(5.8, gv1 + 1.2), 2)
gs.box(5.30, 6.30, gv1 + 0.05, gv1 + 0.09, zd, zd + 2.10, BRONZE)                    # door leaf
gsd.box(5.22, 6.38, gv1 + 0.05, gv1 + 0.11, zd + 2.10, zd + 2.18, BRONZE)            # door head
gs.box(4.10, 7.40, gv1 + 0.05, gv1 + 2.20, 6.88, 7.02, RTU)                           # metal canopy
for u in (4.25, 7.25):                                                               # canopy hangers
    gsd.bar((u, gv1 + 2.10, 7.02), (u, gv1 + 0.06, 8.30), 0.02, 0.02, BRONZE)
# REVIEW 5: a second flat hood at 8.8-8.97 east of tower N1 (u 4.0..7.8, lidar out to v 32.3-32.8), off the ledge band
gs.box(4.00, 7.80, gv1 - 0.20, 32.80, 8.80, 8.95, PRECAST)
# REVIEW 7: the rear towers carry two dark horizontal bands each (Google 3D from the north; lidar ledges at 6.67-7.07
# and 10.5-10.95 on N1's face): dark bronze louvre bands over precast sills
for t0, t1 in TOWERS:
    for zs in (6.90, 10.80):
        gs.box(t0 + 0.25, t1 - 0.25, TOWER_N - 0.02, TOWER_N + 0.03, zs, zs + 0.80, BRONZE)
        gs.box(t0 + 0.15, t1 - 0.15, TOWER_N - 0.02, TOWER_N + 0.15, zs - 0.15, zs, PRECAST)
        for i in range(1, 8):                                                       # louvre blades
            gsd.box(t0 + 0.25, t1 - 0.25, TOWER_N + 0.03, TOWER_N + 0.07, zs + 0.1 * i - 0.02, zs + 0.1 * i, BRONZE)
emit(gs, "F_Ground", "FACADE_S")
emit(gsd, "F_Ground_frames", "FRAME_DETAIL", nocollide=True)

# SIGN_1: white panel on the glass over the doors (head-on: "4615 FORBES", ~2.6 x 0.55 m)
sg = MB()
sg.box(13.40, 16.00, gv0 - 0.20, gv0 - 0.14, 7.55, 8.10, "MAT_SignWhite")
ob = emit(sg, "SIGN_1", "FACADE_S", nocollide=True)
ob["text"] = "4615 FORBES"


# ------------------------------------------------------------------ PODIUM: railings, stair rails, sidewalk wall
rails, frt = MB(), MB()
pu0, pu1, pv0, pv1 = PODIUM
su0, su1, sv0, sv1 = STAIR
RAIL_H, POST = 1.05, 0.025


def tube_rail(mb, a, b, z, m=WHITE_RAIL, h=RAIL_H, spacing=1.8, mid=True):
    """white tube railing from a to b (G uv) on a deck at z: posts, top rail, mid rail."""
    L = math.dist(a, b)
    n = max(1, math.ceil(L / spacing))
    for k in range(n + 1):
        t = k / n
        u, v = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        mb.box(u - POST, u + POST, v - POST, v + POST, z, z + h - 0.02, m, bottom=False)
    mb.bar((*a, z + h), (*b, z + h), 0.03, 0.03, m)
    if mid:
        mb.bar((*a, z + h * 0.5), (*b, z + h * 0.5), 0.02, 0.02, m)


# REVIEW 4: the terrace edges are solid parapets topped at 5.75 (lidar line 5.69-5.83 at u 31..32 over all v, at
# u -4..-2.5 for v 0..19 and at v -1.5..-1.0 west of the stair; never 6.2). Front-west and west: white precast blocks
# (Street View head-on / 4608 Forbes). East and front-east: brick with a concrete cap, the white tube rail on top and
# white planter boxes at the SE corner (4634 Forbes). Tube rails only where no parapet line is seen.
PAR_Z = 5.75
par = MB()
EP = (pu1 - 0.55, pu1)                                                       # east parapet u 31.45..32.00


def precast_blocks(mb, a, b, thick, z1, joint=2.4):
    """white precast parapet blocks along a straight run a -> b (G uv), with 0.03 m open joints"""
    L = math.dist(a, b)
    n = max(1, round(L / joint))
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    nrm = (-d[1], d[0])
    for i in range(n):
        t0, t1 = i * L / n + 0.015, (i + 1) * L / n - 0.015
        p0 = (a[0] + d[0] * t0 - nrm[0] * thick / 2, a[1] + d[1] * t0 - nrm[1] * thick / 2)
        p1 = (a[0] + d[0] * t1 + nrm[0] * thick / 2, a[1] + d[1] * t1 + nrm[1] * thick / 2)
        mb.box(min(p0[0], p1[0]), max(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[1], p1[1]), GF_Z - 0.02, z1, PRECAST,
               bottom=False)


ru0w, ru1w = RECESSES[0]
ru0e, ru1e = RECESSES[1]
precast_blocks(par, (pu0, RECESS_V0 + 0.18), (ru0w, RECESS_V0 + 0.18), 0.36, PAR_Z)          # front-west edge
precast_blocks(par, (pu0 + 0.18, RECESS_V0 + 0.36), (pu0 + 0.18, 19.0), 0.36, PAR_Z)         # west edge
# east + front-east: brick parapet with a concrete cap
par.box(EP[0], EP[1], pv0, pv1, GF_Z - 0.02, PAR_Z - 0.08, BRICK, bottom=False)
par.box(EP[0] - 0.03, EP[1] + 0.03, pv0 - 0.03, pv1, PAR_Z - 0.08, PAR_Z, CONC, bottom=False)
par.box(ru1e, EP[0], pv0, pv0 + 0.55, GF_Z - 0.02, PAR_Z - 0.08, BRICK, bottom=False)
par.box(ru1e - 0.03, EP[0], pv0 - 0.03, pv0 + 0.58, PAR_Z - 0.08, PAR_Z, CONC, bottom=False)
par.box(ru1e, ru1e + 0.50, pv0 + 0.55, RECESS_V1 - 0.35, GF_Z - 0.02, PAR_Z - 0.08, BRICK, bottom=False)  # E recess
par.box(ru1e - 0.03, ru1e + 0.53, pv0 + 0.55, RECESS_V1 - 0.35, PAR_Z - 0.08, PAR_Z, CONC, bottom=False)
# white planter boxes at the SE corner, on the terrace against the parapets
for a in ((28.10, 29.30, pv0 + 0.60, pv0 + 1.15), (29.70, 30.90, pv0 + 0.60, pv0 + 1.15),
          (EP[0] - 0.60, EP[0] - 0.05, 1.60, 2.80), (EP[0] - 0.60, EP[0] - 0.05, 3.40, 4.60)):
    par.box(*a, GF_Z - 0.02, GF_Z + 0.60, PRECAST, bottom=False)
emit(par, "F_Parapets", "FACADE_S")

E_RAIL, W_RAIL, F_RAIL = (EP[0] + EP[1]) / 2, pu0 + 0.15, pv0 + 0.08
tube_rail(rails, (E_RAIL, pv0 + 0.10), (E_RAIL, pv1 - 0.10), PAR_Z, h=0.45)  # tube rail on the east parapet
tube_rail(rails, (W_RAIL, 19.0), (W_RAIL, 25.0), GF_Z)                        # west edge where no parapet is seen
#                                                                               (grade reaches the terrace at v ~ 25)
# guards along the recess sides and the cheek terraces' front edges (rails: not resolved by the lidar)
tube_rail(rails, (ru0w - 0.10, RECESS_V0 + 0.40), (ru0w - 0.10, RECESS_V1 - 0.40), GF_Z)
tube_rail(rails, (ru1w + 0.10, pv0 + 0.10), (ru1w + 0.10, RECESS_V1 - 0.40), GF_Z)
tube_rail(rails, (ru1w + 0.10, F_RAIL), (LAND_U[0], F_RAIL), GF_Z)
tube_rail(rails, (ru0e - 0.10, pv0 + 0.10), (ru0e - 0.10, RECESS_V1 - 0.40), GF_Z)
tube_rail(rails, (LAND_U[1], F_RAIL), (ru0e - 0.10, F_RAIL), GF_Z)
# stair handrails: both cheeks and a centre rail, dark metal (head-on)
for u in (su0 + 0.12, (su0 + su1) / 2, su1 - 0.12):
    a, b = (u, sv0 + 0.15, SIDEWALK_Z + 0.90), (u, sv1 - 0.05, LAND_Z + 0.90)
    rails.bar(a, b, 0.025, 0.025, BRONZE)
    for t in (0.0, 0.5, 1.0):
        pu = a[1] + (b[1] - a[1]) * t
        pz = a[2] + (b[2] - a[2]) * t
        rails.box(u - 0.025, u + 0.025, pu - 0.025, pu + 0.025, pz - 0.90, pz, BRONZE, bottom=False)
emit(rails, "F_Railings", "RAIL_DETAIL", nocollide=True)

# low brick wall with a pipe rail along the sidewalk west of the stair, in front of the higher planter tier
LW = (pu0, su0 - 0.05, sv0 - 0.30, -1.60, 3.60)
frt.box(LW[0], LW[1], LW[2], LW[3], Z_BASE, LW[4], BRICK, top=CONC)
emit(frt, "F_SidewalkWall", "FACADE_S")
pr = MB()
tube_rail(pr, (LW[0] + 0.1, LW[2] + 0.12), (LW[1] - 0.1, LW[2] + 0.12), LW[4], m=BRONZE, h=0.45, spacing=2.2,
          mid=False)
emit(pr, "F_SidewalkWall_rail", "RAIL_DETAIL", nocollide=True)


# ------------------------------------------------------------------ ROOFS
rf, rfd = MB(), MB()
# light raised curb runs (REVIEW 6, satellite top-down): two open runs off the north parapet, not a closed rectangle:
#   u 3.1 from the north parapet down to v 20.2, then east to RTU_H; u 23.4 down to v 27.7, then east to the parapet
CW, CH = 0.20, 0.10
NP = bv1 - COPING_W
EPAR = bu1 - COPING_W
for a in ((3.10 - CW / 2, 3.10 + CW / 2, 20.20 - CW / 2, NP), (3.10 - CW / 2, RTUS["M_RTU_H"][0], 20.20 - CW / 2, 20.20 + CW / 2),
          (23.40 - CW / 2, 23.40 + CW / 2, 27.70 - CW / 2, NP), (23.40 - CW / 2, EPAR, 27.70 - CW / 2, 27.70 + CW / 2)):
    rf.box(*a, ROOF_Z - 0.02, ROOF_Z + CH, CONC, bottom=False)
# condenser fans on unit G (top-down: a white unit with two dark fan rings)
g = RTUS["M_RTU_G"]
for u in (g[0] + 0.95, g[1] - 0.95):
    rfd.cyl(u, (g[2] + g[3]) / 2, g[4] - 0.02, g[4] + 0.06, 0.55, BRONZE)
# air handler: intake louvre on its south face, access door seams on the north
a = RTUS["M_RTU_AHU"]
rfd.box(a[0] + 0.5, a[1] - 0.5, a[2] - 0.05, a[2], ROOF_Z + 0.6, a[4] - 0.5, BRONZE)
for u in (a[0] + 1.6, a[0] + 3.3):
    rfd.box(u - 0.02, u + 0.02, a[3], a[3] + 0.03, ROOF_Z + 0.2, a[4] - 0.2, BRONZE)
# skylight / hatch: glazed top (Google top-down: a dark pane in a light frame)
k = RTUS["M_Skylight"]
rf.box(k[0] + 0.25, k[1] - 0.25, k[2] + 0.25, k[3] - 0.25, k[4] - 0.02, k[4] + 0.04, GLASS, bottom=False)
emit(rf, "F_Roof", "ROOFS")
emit(rfd, "F_Roof_detail", "ROOFS", nocollide=True)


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
print("COUNT", json.dumps(COUNT))

# ------------------------------------------------------------------ report, verify, save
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
g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
r = dict(g["result"])
r.pop("worst_cells", None)
print("VERIFY", json.dumps(r))
bpy.ops.wm.save_mainfile()

"""Highmark Center PASS 2: facades + roofs. Re-runnable; run headless after massing.py:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/highmark_center.blend \
        --python blender/reference/highmark_center/src/facades.py

Re-runs massing.py in-process (no save) so the massing is always fresh, rebuilds HIGHMARK_CENTER_FACADE_<SIDE>,
HIGHMARK_CENTER_ROOFS, HIGHMARK_CENTER_COURT and the *_DETAIL collections, and saves.

The massing stays on the lidar line. Every facade sits PROUD of it (the massing is never inset): masonry / metal skins
are P = 0.30 m thick (outer face w = P), punched glass sits at w = GW = 0.10 inside the reveal, curtain walls sit at
w 0.08..0.20 and the white fins reach w 0.75 (< 1 m, so cells_model_only_beyond_1m cannot grow).

Frame: X east, Y north, Z = NAVD88 - 272. Plan numbers are (u, v) in the grid frame G of massing.py (TH = -15.5 deg,
u ESE, v NNE). Each wall is a local frame (u along the wall, w outward, z up); a wall p0 -> p1 has its outside on the
right of the walking direction.

Evidence (reference only, never saved): Street View on Tech St, Nov 2024, panos at G (414.5, -325.1) and
(411.5, -375.3), headings 60 / 72 / 95 / 105 / 135; BCJ / CMU text (NOTES.md). Composition:
  * West, north of the mid-block entry (v -281..-328.5) and the NW slant: a four-storey curtain wall of dark glass
    behind deep white vertical fins (~1.2 m module) that wraps the NW corner. Its underside is a long white diagonal
    soffit that cascades from the mid-block canopy (27.6) down to the NW corner; under it a recessed glazed storey over
    a silver vertical-seam metal base (the base top steps down with the soffit).
  * Mid-block entry (v -328.5..-346.5): storefront glazing and doors under a thin white canopy (M_LedgeN 27.6); the
    finned glass band continues above it on the slanted recess face; the canopy rises on the ramp (M_LedgeRamp).
  * South block (v -346.5..-384): folded silver metal panels (the lidar steps 428.8 / 428.1 / 427.0 are the folds),
    one long storefront window and the sign "Carnegie Mellon University / HIGHMARK CENTER FOR HEALTH, WELLNESS AND
    ATHLETICS" on the metal beside it; plain metal south end and band above (u 431).
  * Above the concourse roof: the halls' tan brick with terracotta relief ("heartbeat" panels) and a few small square
    windows. The same brick and relief wrap the new north gym's east wall (service, dock: one overhead door and a
    personnel door under M_DockCanopy, white fascia on the slab), with high clerestory windows.
  * South (Frew St): the retained 1923 Skibo Gymnasium (M_HallS; Street View 5299 Frew St, Sep 2022): buff brick, six
    round-arched windows with green multi-light sash, light string course, dark-brown brick frieze, projecting green
    tile eave with cresting, small hip behind it. Same treatment on its west (SW corner) and east walls (unverified).
  * North bar (Margaret Morrison St): light brick with a regular punched-window grid, glass corner volume at the NW
    (meeting rooms above the main entrance) with the same fins.
  * Court: warm brick walls with ribbon windows over the 4th-floor wellness garden, glazed lower court storey, sloped
    atrium glazing on M_CourtS, planting and a glass guard on the garden edge.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/highmark_center/src"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
P = 0.30                     # proud skin depth (masonry / metal reveal)
GW = 0.10                    # punched glass plane (inside the reveal, 0.10 in front of the massing face)
PARENT = "HIGHMARK_CENTER"
PFX = PARENT + "_"

# ---- rebuild the massing first (in-process, no save) so this script is idempotent
_g = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}
exec((SRC / "massing.py").read_text(encoding="utf-8"), _g)
Z0 = _g["Z0"]


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


_ref = json.load(open(ROOT / "blender/reference/highmark_center/ref.json"))
_dem = _ref["dem"]


def gz(x, y):
    i = int(round((x - _dem["x0"]) / _dem["cell"]))
    j = int(round((y - _dem["y0"]) / _dem["cell"]))
    i = min(max(i, 0), _dem["nx"] - 1)
    j = min(max(j, 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


# ------------------------------------------------------------------ materials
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


mat("MAT_Glass", (0.10, 0.14, 0.18), 0.08, 0.2, cull=False)         # dark blue-grey reflective glazing (Street View)
mat("MAT_WhiteMetal", (0.88, 0.88, 0.86), 0.45, 0.3)                # white aluminium fins, soffits, canopy, copings
mat("MAT_MullionSilver", (0.62, 0.64, 0.66), 0.4, 0.6)              # silver mullions / frames / metal seams
mat("MAT_TerraCotta", (0.76, 0.66, 0.52), 0.8)                      # extruded terracotta relief ("heartbeat")
mat("MAT_GlassRail", (0.45, 0.56, 0.60), 0.1, 0.1, cull=False)       # garden-edge guard
mat("MAT_AtriumGlass", (0.30, 0.38, 0.42), 0.1, 0.2, cull=False)     # sloped court glazing over the stair
mat("MAT_Louvre", (0.30, 0.31, 0.31), 0.6, 0.4)                     # RTU louvres, overhead doors
# 1923 Skibo Gymnasium (Frew St face, Street View Sep 2022): names shared with the other Hornbostel-era heroes
mat("MAT_SashGreen", (0.10, 0.22, 0.17), 0.5)   # green multi-light sash (not "WindowFrame": glazingRole() matches "window")
mat("MAT_BrickBrown", (0.30, 0.245, 0.215), 0.9)                    # dark-brown brick frieze under the eave
mat("MAT_CastStone", (0.80, 0.77, 0.69), 0.85)                      # light string course, window sills
mat("MAT_GreenTile", (0.20, 0.36, 0.26), 0.45, 0.0)                 # projecting green glazed-tile eave with cresting
for n in ("MAT_BuffBrick", "MAT_RoofMembrane", "MAT_MetalPanel", "MAT_Paving", "MAT_GreenRoof"):
    assert n in bpy.data.materials, n
BRICK, GLASS, WHITE, MULL, TC = "MAT_BuffBrick", "MAT_Glass", "MAT_WhiteMetal", "MAT_MullionSilver", "MAT_TerraCotta"
METAL, PAVE, GREEN, RAILG, ATRIUM, LOUV = ("MAT_MetalPanel", "MAT_Paving", "MAT_GreenRoof", "MAT_GlassRail",
                                           "MAT_AtriumGlass", "MAT_Louvre")
SASH, BROWN, CAST, GTILE = "MAT_SashGreen", "MAT_BrickBrown", "MAT_CastStone", "MAT_GreenTile"


# ------------------------------------------------------------------ mesh builder (wall-local (u, w, z))
def V(u, w, z):
    return Vector((u, -w, z))


class MB:
    def __init__(s, mapf=V):
        s.v, s.f, s.m, s.mats = [], [], [], []
        s.mapf = mapf

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def face(s, pts, nrm, m):
        Pp = [s.mapf(*p) for p in pts]
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        N = s.mapf(c[0] + 0.01 * nrm[0], c[1] + 0.01 * nrm[1], c[2] + 0.01 * nrm[2]) - s.mapf(*c)
        cr = Vector((0, 0, 0))
        for i in range(1, len(Pp) - 1):
            cr += (Pp[i] - Pp[0]).cross(Pp[i + 1] - Pp[0])
        if cr.length < 1e-10:
            return
        if cr.dot(N) < 0:
            Pp = Pp[::-1]
        i = len(s.v)
        s.v += Pp
        s.f.append(tuple(range(i, i + len(Pp))))
        s.m.append(s._mi(m))

    def rect_w(s, u0, u1, z0, z1, w, sign, m):
        if u1 - u0 > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)], (0, sign, 0), m)

    def rect_z(s, u0, u1, w0, w1, z, sign, m):
        if u1 - u0 > 1e-4 and abs(w1 - w0) > 1e-4:
            s.face([(u0, w0, z), (u1, w0, z), (u1, w1, z), (u0, w1, z)], (0, 0, sign), m)

    def rect_u(s, u, w0, w1, z0, z1, sign, m):
        if abs(w1 - w0) > 1e-4 and z1 - z0 > 1e-4:
            s.face([(u, w0, z0), (u, w1, z0), (u, w1, z1), (u, w0, z1)], (sign, 0, 0), m)

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.rect_u(u0, w0, w1, z0, z1, -1, m)
        if "R" in sides: s.rect_u(u1, w0, w1, z0, z1, 1, m)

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
        box_uv(me)
        return me


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m (object space)."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def WMB():
    """Builder in world coordinates (x, y, z)."""
    return MB(mapf=lambda x, y, z: Vector((x, y, z)))


# ------------------------------------------------------------------ collections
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
    keep = {PFX + "MASSING"}
    for c in list(bpy.data.collections):
        if c.name.startswith(PFX) and c.name not in keep:
            for o in list(c.objects):
                bpy.data.objects.remove(o, do_unlink=True)
    for o in list(bpy.data.objects):
        if o.name.startswith("SIGN_") and not o.users_collection:
            bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def emit(name, mb, M, key, collide=True):
    if not mb.f:
        return None
    ob = bpy.data.objects.new(name, mb.mesh(name))
    coll(key).objects.link(ob)
    ob.matrix_world = M
    if not collide:
        ob["cm_collide"] = 0
    return ob


clear_colls()


# ------------------------------------------------------------------ walls
class Wall:
    def __init__(s, name, p0, p1, key, e0=0.0, e1=0.0):
        """Face from G point p0 to p1 (outside on the right). Local u 0..L along it; the skin runs -e0 .. L + e1
        (e = +P at a convex corner the wall owns, -P at a concave corner where the other wall runs through)."""
        s.name, s.key = name, key
        A, B = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = B - A
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, A.x), (t.y, -n.y, 0, A.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.p0, s.p1 = p0, p1
        s.U0, s.U1 = -e0, s.L + e1
        s.mb, s.trim, s.det, s.fin, s.rib = MB(), MB(), MB(), MB(), MB()
        s.holes = []

    def g(s, u):
        """DEM grade 1.5 m outside the wall at local u."""
        p = s.M @ V(min(max(u, 0.0), s.L), 1.5, 0)
        return gz(p.x, p.y)

    def gv(s, u):
        """G (u, v) of local u along the wall line."""
        f = u / s.L
        return (s.p0[0] + (s.p1[0] - s.p0[0]) * f, s.p0[1] + (s.p1[1] - s.p0[1]) * f)

    def finish(s):
        emit(f"F_{s.name}_Skin", s.mb, s.M, s.key)
        emit(f"F_{s.name}_Trim", s.trim, s.M, s.key)
        emit(f"F_{s.name}_Mullions", s.det, s.M, "MULLION_DETAIL", collide=False)
        emit(f"F_{s.name}_Fins", s.fin, s.M, "FIN_DETAIL", collide=False)
        emit(f"F_{s.name}_Relief", s.rib, s.M, "RELIEF_DETAIL", collide=False)


def skin(w, z0, z1, m=BRICK, caps=(True, True), top=None, coping=None):
    """Proud skin over u U0..U1 (outer face w = P, inner w = 0 on the massing face), rectangular holes
    w.holes = (u0, u1, za, zb, jamb). caps: draw the end faces (convex ends only)."""
    U0, U1 = w.U0, w.U1
    H = [(max(h[0], U0), min(h[1], U1), max(h[2], z0), min(h[3], z1), h[4]) for h in w.holes]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = U0
        for a, b in cut + [(U1, U1)]:
            if a - u > 1e-4:
                w.mb.rect_w(u, a, za, zb, P, 1, m)
            u = max(u, b)
        for end, ue, sg in ((0, U0, -1), (1, U1, 1)):
            if caps[end] and not any(h[2] <= zm <= h[3] and abs((h[0] if end == 0 else h[1]) - ue) < 1e-4 for h in H):
                w.mb.rect_u(ue, 0.0, P, za, zb, sg, m)
    for (a, b, za, zb, jm) in H:
        if a > U0 + 1e-4:
            w.mb.rect_u(a, 0.0, P, za, zb, 1, jm)
        if b < U1 - 1e-4:
            w.mb.rect_u(b, 0.0, P, za, zb, -1, jm)
        w.mb.rect_z(a, b, 0.0, P, za, 1, MULL)              # sill flashing
        w.mb.rect_z(a, b, 0.0, P, zb, -1, jm)
    w.mb.rect_z(U0, U1, 0.0, P, z1, 1, top or m)
    if coping:
        w.trim.box(U0, U1, -0.05, P + 0.05, z1, z1 + 0.12, coping, "FBTLR")


def glaze(w, a, b, za, zb, pitch=1.5, transoms=(), glass=GLASS, hole=True, jamb=MULL, frame=0.06, gw=GW, mull=0.05,
          depth=0.07, doors=()):
    """Glazed opening u a..b, z za..zb: hole in the skin, glass plane at gw, perimeter frame and mullions on a
    ~pitch module, transoms at the given z. doors: (u0, u1, zh) door leaves (frame + mid stile)."""
    if hole:
        w.holes.append((a, b, za, zb, jamb))
    w.mb.rect_w(a, b, za, zb, gw, 1, glass)
    t, f = w.det, gw + depth
    t.box(a, b, gw, f, za, za + frame, MULL, "FTLR")
    t.box(a, b, gw, f, zb - frame, zb, MULL, "FDLR")
    t.box(a, a + frame, gw, f, za + frame, zb - frame, MULL, "FR")
    t.box(b - frame, b, gw, f, za + frame, zb - frame, MULL, "FL")
    n = max(1, round((b - a) / pitch))
    for i in range(1, n):
        u = a + (b - a) * i / n
        t.box(u - mull / 2, u + mull / 2, gw, f, za + frame, zb - frame, MULL, "FLR")
    for z in transoms:
        t.box(a + frame, b - frame, gw, f - 0.02, z - mull / 2, z + mull / 2, MULL, "FTD")
    for (u0, u1, zh) in doors:
        t.box(u0, u1, gw, f + 0.02, zh - 0.08, zh, MULL, "FTD")
        t.box(u0, u0 + 0.08, gw, f + 0.02, za, zh, MULL, "FLR")
        t.box(u1 - 0.08, u1, gw, f + 0.02, za, zh, MULL, "FLR")
        um = (u0 + u1) / 2
        t.box(um - 0.04, um + 0.04, gw, f + 0.02, za, zh, MULL, "FLR")


def lin(u0, z0, u1, z1):
    """z(u) linear through (u0, z0), (u1, z1)."""
    k = (z1 - z0) / (u1 - u0)
    return lambda u: z0 + (u - u0) * k


def curtain(w, a, b, zlo, zhi, gw=0.08, pitch=1.5, levels=(), glass=GLASS, mull=0.06, depth=0.10, caps=(False, False),
            doors=()):
    """Curtain wall in front of the massing face (no hole): glass at gw over u a..b, bottom zlo (number or linear
    function of u), top zhi; mullions on ~pitch, transoms (slab lines) at levels, cavity end caps from w 0..gw."""
    f = zlo if callable(zlo) else (lambda u: zlo)
    w.mb.face([(a, gw, f(a)), (b, gw, f(b)), (b, gw, zhi), (a, gw, zhi)], (0, 1, 0), glass)
    t, fr = w.det, gw + depth
    n = max(1, round((b - a) / pitch))
    for i in range(0, n + 1):
        u = a + (b - a) * i / n
        u0, u1 = max(a, u - mull / 2), min(b, u + mull / 2)
        t.box(u0, u1, gw, fr, f(u), zhi, MULL, "FLR")
    for z in levels:
        # u-range where the glass is above zlo at this level
        ua, ub = a, b
        if callable(zlo):
            za_, zb_ = f(a), f(b)
            if abs(zb_ - za_) > 1e-6:
                uc = a + (z - za_) / (zb_ - za_) * (b - a)
                if za_ < zb_:
                    ub = min(b, uc)
                else:
                    ua = max(a, uc)
            elif z <= za_:
                continue
        if ub - ua > 0.3 and z < zhi - 0.2:
            t.box(ua, ub, gw, fr - 0.02, z - 0.12, z + 0.12, MULL, "FTD")      # slab-edge spandrel band
    t.box(a, b, gw, fr, zhi - 0.08, zhi, MULL, "FD")
    for (u0, u1, zh) in doors:
        z = f((u0 + u1) / 2)
        t.box(u0, u1, gw, fr + 0.02, zh - 0.08, zh, MULL, "FTD")
        t.box(u0, u0 + 0.08, gw, fr + 0.02, z, zh, MULL, "FLR")
        t.box(u1 - 0.08, u1, gw, fr + 0.02, z, zh, MULL, "FLR")
        t.box((u0 + u1) / 2 - 0.04, (u0 + u1) / 2 + 0.04, gw, fr + 0.02, z, zh, MULL, "FLR")
    if caps[0]:
        w.trim.face([(a, 0.0, f(a)), (a, gw, f(a)), (a, gw, zhi), (a, 0.0, zhi)], (-1, 0, 0), MULL)
    if caps[1]:
        w.trim.face([(b, 0.0, f(b)), (b, gw, f(b)), (b, gw, zhi), (b, 0.0, zhi)], (1, 0, 0), MULL)


def fins(w, a, b, zlo, zhi, pitch=0.9, w0=0.20, w1=0.75, th=0.10):
    """Deep white vertical aluminium fins (BCJ: sunshade fins over the fritted concourse glass). The end fins are inset
    0.06 m so their side faces never lie in the plane of the curtain wall's end mullions (review defect 6)."""
    f = zlo if callable(zlo) else (lambda u: zlo)
    n = max(1, round((b - a) / pitch))
    ins = 0.06
    for i in range(0, n + 1):
        u = a + (b - a) * i / n
        u = min(max(u, a + ins + th / 2), b - ins - th / 2)
        u0, u1 = u - th / 2, u + th / 2
        z0 = f(u)
        if zhi - z0 > 0.3:
            w.fin.box(u0, u1, w0, w1, z0, zhi, WHITE, "FTDLR")


def relief(w, a, b, z0, z1, pitch=0.6, wid=0.10, proud=0.10, period=13.0, phase=0.0, m=TC):
    """BCJ 'heartbeat' terracotta: vertical extruded terracotta pieces on the brick whose length swells and shrinks in
    a sine wave along the wall (centred in the band), broken around openings."""
    u = a + pitch / 2
    zc, hh = (z0 + z1) / 2, (z1 - z0) / 2
    while u < b - wid:
        k = 0.25 + 0.70 * (0.5 + 0.5 * math.sin(2 * math.pi * (u / period) + phase))
        za, zb = zc - hh * k, zc + hh * k
        if not any(h[0] - 0.15 < u + wid and h[1] + 0.15 > u and h[2] < zb and h[3] > za for h in w.holes):
            w.rib.box(u, u + wid, P, P + proud, za, zb, m, "FTDLR")
        u += pitch


def seams(w, a, b, z0, z1, pitch=1.0, proud=0.025, wid=0.04):
    """Standing seams on the vertical-seam silver metal panels (front face only), broken around openings."""
    u = a + pitch
    while u < b - 0.05:
        cuts = sorted((h[2], h[3]) for h in w.holes if h[0] < u + wid and h[1] > u)
        z = z0
        for za, zb in cuts + [(z1, z1)]:
            if za - z > 0.2:
                w.rib.box(u, u + wid, P, P + proud, z, min(za, z1), MULL, "FLR")
            z = max(z, zb)
        u += pitch


def sloped_top_skin(w, a, b, z0, za, zb, m, caps=(False, False)):
    """Proud skin over u a..b whose top runs linearly za (at a) -> zb (at b)."""
    w.mb.face([(a, P, z0), (b, P, z0), (b, P, zb), (a, P, za)], (0, 1, 0), m)
    w.mb.face([(a, 0.0, za), (b, 0.0, zb), (b, P, zb), (a, P, za)], (0, 0, 1), m)
    if caps[0]:
        w.mb.rect_u(a, 0.0, P, z0, za, -1, m)
    if caps[1]:
        w.mb.rect_u(b, 0.0, P, z0, zb, 1, m)


# ------------------------------------------------------------------ 1923 Skibo Gymnasium (review defect 1)
SK_SILL, SK_SPRING, SK_R = 32.3, 34.0, 1.5      # round-arched windows: 3.0 m wide, sill 32.3, semicircular head to 35.5
SK_COURSE, SK_FRIEZE = (36.50, 36.60), (36.60, 37.40)
SK_EAVE_B, SK_EAVE_F, SK_EAVE_W = 37.45, 37.62, P + 0.55     # tile eave: soffit, front top, reach (w <= 0.85)


def arch_win(w, c, sill=SK_SILL, spring=SK_SPRING, r=SK_R, nseg=12):
    """Round-arched window centred at local u c: hole, arched glass at GW, brick spandrels + intrados, green
    multi-light sash, cast-stone sill. Returns False (nothing built) when the grade is too high for it."""
    s0, sill = sill, max(sill, w.g(c) + 0.3)
    if sill > s0 + 0.4:                       # grade too high here for the standard window
        return False
    a, b, top = c - r, c + r, spring + r
    w.holes.append((a, b, sill, top, BRICK))
    arc = [(c - r * math.cos(math.pi * k / nseg), spring + r * math.sin(math.pi * k / nseg)) for k in range(nseg + 1)]
    w.mb.face([(a, GW, sill), (b, GW, sill)] + [(u, GW, z) for (u, z) in reversed(arc)], (0, 1, 0), GLASS)
    for k in range(nseg):                                                   # spandrels (fans from the corners)
        cu = a if k < nseg // 2 else b
        (u0, z0), (u1, z1) = arc[k], arc[k + 1]
        w.mb.face([(cu, P, top), (u0, P, z0), (u1, P, z1)], (0, 1, 0), BRICK)
        um, zm = (u0 + u1) / 2, (z0 + z1) / 2                               # intrados, facing the arch centre
        w.mb.face([(u0, 0.0, z0), (u1, 0.0, z1), (u1, P, z1), (u0, P, z0)], (c - um, 0, spring - zm), BRICK)
    t, f, bw = w.det, GW + 0.05, 0.07                                       # sash
    t.box(a, b, GW, f, sill, sill + bw, SASH, "FT")
    t.box(a, a + bw, GW, f, sill + bw, spring, SASH, "FR")
    t.box(b - bw, b, GW, f, sill + bw, spring, SASH, "FL")
    t.box(a + bw, b - bw, GW, f, spring - 0.04, spring + 0.04, SASH, "FTD")
    for k in range(nseg):                                                   # arched head frame (front faces)
        (u0, z0), (u1, z1) = arc[k], arc[k + 1]
        s = (r - bw) / r
        i0 = (c + (u0 - c) * s, spring + (z0 - spring) * s)
        i1 = (c + (u1 - c) * s, spring + (z1 - spring) * s)
        t.face([(u0, f, z0), (u1, f, z1), (i1[0], f, i1[1]), (i0[0], f, i0[1])], (0, 1, 0), SASH)
    for d in (-0.75, 0.0, 0.75):                                            # vertical muntins, up into the arch
        zt = spring + math.sqrt(r * r - d * d) - bw
        t.box(c + d - 0.02, c + d + 0.02, GW, f - 0.01, sill + bw, zt, SASH, "FLR")
    for z in (sill + (spring - sill) / 2, spring + 0.75):                   # horizontal muntins
        hw = r - bw if z <= spring else math.sqrt(r * r - (z - spring) ** 2) - bw
        t.box(c - hw, c + hw, GW, f - 0.01, z - 0.02, z + 0.02, SASH, "FTD")
    w.trim.box(a - 0.10, b + 0.10, P, P + 0.06, sill - 0.12, sill + 0.03, CAST, "FTDLR")
    return True


def skibo_trim(w, a, b, ea=0.0, eb=0.0, cap_a=True, cap_b=True, xa=0.0, xb=0.0):
    """Light string course, dark-brown brick frieze and the projecting green tile eave (with cresting) over u a..b;
    the eave runs ea / eb further to wrap a corner the wall owns. xa / xb: the course runs on (frieze xa - 0.03)
    round an outer corner the other wall owns, uncapped, so it closes against that wall's course."""
    tr = w.trim
    ca, cb = cap_a and xa == 0, cap_b and xb == 0
    tr.box(a - xa, b + xb, 0.0, P + 0.06, *SK_COURSE, CAST, "FTD" + ("L" if ca else "") + ("R" if cb else ""))
    tr.box(a - max(0.0, xa - 0.03), b + max(0.0, xb - 0.03), 0.0, P + 0.03, *SK_FRIEZE, BROWN,
           "FT" + ("L" if ca else "") + ("R" if cb else ""))
    a2, b2, w0, w1 = a - ea, b + eb, -0.05, SK_EAVE_W
    tr.rect_z(a2, b2, w0, w1, SK_EAVE_B, -1, GTILE)                                      # soffit
    tr.rect_w(a2, b2, SK_EAVE_B, SK_EAVE_F, w1, 1, GTILE)                                # front edge
    tr.face([(a2, w1, SK_EAVE_F), (b2, w1, SK_EAVE_F), (b2, w0, Z_EAVE), (a2, w0, Z_EAVE)], (0, 1, 3), GTILE)
    for (ue, sg, cap) in ((a2, -1, cap_a), (b2, 1, cap_b)):
        if cap:
            tr.face([(ue, w0, SK_EAVE_B), (ue, w1, SK_EAVE_B), (ue, w1, SK_EAVE_F), (ue, w0, Z_EAVE)], (sg, 0, 0), GTILE)
    w.rib.box(a2, b2, 0.0, 0.10, Z_EAVE - 0.02, Z_EAVE + 0.16, GTILE, "FTLR")             # cresting


SIGNS = []


def sign(w, n, a, b, za, zb, text, m=METAL):
    sg = MB()
    sg.box(a, b, P, P + 0.03, za, zb, m, "FTDLR")
    ob = emit(f"SIGN_{n}", sg, w.M, w.key, collide=False)
    ob["text"] = text
    SIGNS.append((ob.name, text))


# ------------------------------------------------------------------ plan + levels (massing.py)
U_NW, V_N, U_NE, U_NE2, V_NE2, V_NES = _g["U_NW"], _g["V_N"], _g["U_NE"], _g["U_NE2"], _g["V_NE2"], _g["V_NES"]
U_HW, U_HE, V_NWS, V_HALLN, TOOTH = _g["U_HW"], _g["U_HE"], _g["V_NWS"], _g["V_HALLN"], _g["TOOTH"]
V_J1, V_J0, V_S = _g["V_J1"], _g["V_J0"], _g["V_S"]
Z_N, Z_HN, Z_J, Z_EAVE, Z_RIDGE, U_RIDGE = _g["Z_N"], _g["Z_HN"], _g["Z_J"], _g["Z_EAVE"], _g["Z_RIDGE"], _g["U_RIDGE"]
U_W1, U_W3, V_E1, V_E0, V_WS = _g["U_W1"], _g["U_W3"], _g["V_E1"], _g["V_E0"], _g["V_WS"]
Z_W_WEST, Z_W_EAST, Z_LEDGE, Z_LEDGE_N = _g["Z_W_WEST"], _g["Z_W_EAST"], _g["Z_LEDGE"], _g["Z_LEDGE_N"]
U_CW, U_CE, U_CE2, V_CB, V_CN, V_GS, V_CS = _g["U_CW"], _g["U_CE"], _g["U_CE2"], _g["V_CB"], _g["V_CN"], _g["V_GS"], _g["V_CS"]
V_SLOPE_TOP, V_RING_S = _g["V_SLOPE_TOP"], _g["V_RING_S"]
Z_GARDEN, Z_SLOT, Z_RIM, Z_SLOPE0 = _g["Z_GARDEN"], _g["Z_SLOT"], _g["Z_RIM"], _g["Z_SLOPE0"]
RAMP = _g["RAMP"]
SLOPE_W = (Z_W_EAST - Z_W_WEST) / (U_HW - U_W1)


def z_conc(gu):
    """Concourse mono-pitch roof height at G u."""
    return Z_W_WEST + (gu - U_W1) * SLOPE_W


# derived floor levels (NOTES.md): L1 ~19, L2 23.6, L3 27.7, L4 31.8 (garden), roof 36.6 / 33.85
L2, L3, L4 = 23.6, 27.7, 31.8

# ================================================================== WEST: Tech St
# --- the cascading diagonal: white soffit from the NW corner (18.4 at u_local 6 on the main face) up to the mid-block
# canopy (27.6 at v -328.5). Under it a recessed glazed storey over the silver metal base (base top = soffit - 3.8).
WM = Wall("W_Main", (U_W1 - 0.2, -281.05), (U_W1, V_E1), "FACADE_W")      # u 0 at the NW slant corner -> L 47.45
ZD = lin(6.0, 18.4, WM.L, Z_LEDGE_N)
CW_GW, FASCIA = 0.20, 0.55                                                 # upper glass plane, soffit fascia height


def zd(u):
    return max(ZD(u), WM.g(u) - 0.2)


ZTOP_W = Z_W_WEST + 0.05
# lower storey + base, under the soffit (per 2 m strip so the base follows the grade and the soffit line)
STEP = WM.L / 24
for i in range(24):
    a, b = i * STEP, (i + 1) * STEP
    zda, zdb = zd(a), zd(b)
    zba, zbb = max(WM.g(a), zda - 3.8), max(WM.g(b), zdb - 3.8)
    if zda - zba > 0.4 or zdb - zbb > 0.4:
        WM.mb.face([(a, 0.08, zba), (b, 0.08, zbb), (b, 0.08, zdb), (a, 0.08, zda)], (0, 1, 0), GLASS)
        WM.det.box((a + b) / 2 - 0.03, (a + b) / 2 + 0.03, 0.08, 0.15, (zba + zbb) / 2, (zda + zdb) / 2, MULL, "FLR")
    # metal base from below grade to the base top
    WM.mb.face([(a, 0.25, Z0), (b, 0.25, Z0), (b, 0.25, zbb), (a, 0.25, zba)], (0, 1, 0), METAL)
    WM.mb.face([(a, 0.0, zba), (b, 0.0, zbb), (b, 0.25, zbb), (a, 0.25, zba)], (0, 0, 1), MULL)
# white diagonal soffit (underside w 0.08..0.75) + fascia (0.55 tall) at w 0.75, then the finned curtain wall above
WM.trim.face([(0.0, 0.0, zd(0.0)), (WM.L, 0.0, zd(WM.L)), (WM.L, 0.75, zd(WM.L)), (0.0, 0.75, zd(0.0))], (0, 0, -1), WHITE)
WM.trim.face([(0.0, 0.75, zd(0.0)), (WM.L, 0.75, zd(WM.L)), (WM.L, 0.75, zd(WM.L) + FASCIA), (0.0, 0.75, zd(0.0) + FASCIA)],
             (0, 1, 0), WHITE)
WM.trim.face([(0.0, CW_GW, zd(0.0) + FASCIA), (WM.L, CW_GW, zd(WM.L) + FASCIA), (WM.L, 0.75, zd(WM.L) + FASCIA),
              (0.0, 0.75, zd(0.0) + FASCIA)], (0, 0, 1), WHITE)
ZCW0 = lambda u: zd(u) + FASCIA
curtain(WM, 0.0, WM.L, ZCW0, ZTOP_W, gw=CW_GW, pitch=1.2, levels=(L2, L3, L4))
fins(WM, 0.0, WM.L, ZCW0, ZTOP_W + 0.25)
WM.trim.box(-0.3, WM.L, -0.1, 0.85, ZTOP_W, ZTOP_W + 0.30, WHITE, "FTDLR")      # white roof-edge coping
for (d0, d1) in ((15.0, 16.8), (17.1, 18.9)):                               # doors under the soffit (v ~-297)
    gd = WM.g((d0 + d1) / 2)
    WM.det.box(d0, d1, 0.08, 0.17, gd + 2.4, gd + 2.5, MULL, "FTD")
    for uu in (d0, (d0 + d1) / 2 - 0.04, d1 - 0.08):
        WM.det.box(uu, uu + 0.08, 0.08, 0.17, gd, gd + 2.4, MULL, "FLR")
# the soffit's south end returns into the canopy (cap the curtain-wall cavity there)
WM.trim.face([(WM.L, 0.0, zd(WM.L)), (WM.L, 0.75, zd(WM.L)), (WM.L, 0.75, ZTOP_W), (WM.L, 0.0, ZTOP_W)], (1, 0, 0), WHITE)
WM.finish()

# --- NW slant (the corner toward Tech x Margaret Morrison): main entrance under the finned glass
NS = Wall("W_NWSlant", (U_NW, -278.95), (U_W1 - 0.2, -281.05), "FACADE_W")   # u 0 at u 436.9 -> L 7.8
g_ns = min(NS.g(u) for u in (0.5, NS.L / 2, NS.L - 0.5))
curtain(NS, 0.0, NS.L, g_ns - 0.3, ZTOP_W, gw=CW_GW, pitch=1.2, levels=(21.4, L2, L3, L4),
        doors=((2.0, 3.9, g_ns + 2.6), (4.2, 6.1, g_ns + 2.6)))
fins(NS, 0.0, NS.L, g_ns + 3.2, ZTOP_W + 0.25)
NS.trim.box(0.0, NS.L + 0.3, -0.1, 0.85, ZTOP_W, ZTOP_W + 0.30, WHITE, "FTDLR")
NS.trim.box(0.0, NS.L, 0.0, 1.0, g_ns + 3.0, g_ns + 3.25, WHITE, "FTDLR")       # entrance canopy edge
NS.finish()

# --- north-bar west face: the glass corner volume (meeting rooms above the main entrance), full height at the corner,
# a glass band above the concourse roof further south
NBW = Wall("W_NorthBar", (U_NW, V_N), (U_NW, -278.95), "FACADE_W")         # u 0 at v -270.2 -> L 8.75
g_nb = min(NBW.g(u) for u in (0.5, NBW.L / 2, NBW.L - 0.5))
curtain(NBW, 0.0, NBW.L, g_nb - 0.3, Z_N - 0.1, gw=CW_GW, pitch=1.2, levels=(21.4, L2, L3, L4))
fins(NBW, 0.0, NBW.L, g_nb + 3.2, Z_N + 0.1)
NBW.trim.box(-0.3, NBW.L, -0.1, 0.85, Z_N - 0.1, Z_N + 0.2, WHITE, "FTDLR")
NBW.finish()
NBU = Wall("W_NorthBarUpper", (U_NW, -278.95), (U_NW, V_NWS), "FACADE_W")  # above the concourse roof 33.85 -> 36.6
curtain(NBU, 0.0, NBU.L, ZTOP_W + 0.3, Z_N - 0.1, gw=CW_GW, pitch=1.2)
fins(NBU, 0.0, NBU.L, ZTOP_W + 0.3, Z_N + 0.1)
NBU.trim.box(0.0, NBU.L, -0.1, 0.85, Z_N - 0.1, Z_N + 0.2, WHITE, "FTDLR")
NBU.finish()

# --- mid-block entry: storefront under the white canopy (M_LedgeN west face u 428.2, v -328.5..-342.5)
_, LNU0, LNU1, LNV0, LNV1 = _g["LEDGE_N"]
EN = Wall("W_Entry", (LNU0, LNV1), (LNU0, LNV0), "FACADE_W")               # u 0 at v -328.5 -> L 14.0
g_en = [EN.g(u) for u in (1.0, EN.L / 2, EN.L - 1.0)]
ge = min(g_en)
# Street View (heading 105): glazing under the canopy over a silver metal base with two dark strip windows
ZEB = 23.3
EN.holes += [(1.2, 5.6, 21.55, 22.35, METAL), (7.4, 13.2, 21.55, 22.35, METAL)]
for (a, b) in ((1.2, 5.6), (7.4, 13.2)):
    EN.mb.rect_w(a, b, 21.55, 22.35, GW, 1, GLASS)
EN.U0, EN.U1 = 0.0, EN.L
skin(EN, Z0, ZEB, m=METAL, caps=(False, False), top=MULL)
seams(EN, 0.0, EN.L, ge - 0.2, ZEB, pitch=0.9)
curtain(EN, 0.0, EN.L, ZEB, Z_LEDGE_N - 0.6, gw=0.08, pitch=1.5, levels=())
EN.trim.box(-0.3, EN.L + 0.6, 0.0, 0.95, Z_LEDGE_N - 0.6, Z_LEDGE_N, WHITE, "FTDLR")   # thin white canopy fascia
EN.finish()
ENN = Wall("N_EntryReturn", (U_W1, V_E1), (LNU0, V_E1), "FACADE_W")        # north return of the canopy block
curtain(ENN, 0.0, ENN.L, lambda u: ENN.g(u) - 0.05, Z_LEDGE_N - 0.6, gw=0.08, pitch=1.4)
ENN.trim.box(0.0, ENN.L + 0.3, 0.0, 0.6, Z_LEDGE_N - 0.6, Z_LEDGE_N, WHITE, "FTDLR")
ENN.finish()

# --- finned glass band above the canopy on the slanted recess face (M_West west face v -328.5..-346.5)
ru0, ru1, rv0, rv1 = RAMP


def z_canopy(v):
    """Top of the canopy / ramp in front of the recess face at G v."""
    if v >= rv1:
        return Z_LEDGE_N
    if v <= rv0:
        return Z_LEDGE
    return Z_LEDGE_N + (rv1 - v) / (rv1 - rv0) * (Z_LEDGE - Z_LEDGE_N)


REC = [(U_W1, V_E1), (432.0, -333.0), (432.4, -341.0), (431.4, -344.5), (U_W3, V_E0)]
for k in range(len(REC) - 1):
    R = Wall(f"W_Recess{k}", REC[k], REC[k + 1], "FACADE_W")
    zlo = lin(0.0, z_canopy(REC[k][1]) + 0.05, R.L, z_canopy(REC[k + 1][1]) + 0.05)
    zt = min(z_conc(REC[k][0]), z_conc(REC[k + 1][0])) + 0.05
    curtain(R, 0.0, R.L, zlo, zt, gw=CW_GW, pitch=1.2, levels=(L4,))
    fins(R, 0.0, R.L, zlo, zt + 0.25)
    R.trim.box(0.0, R.L, -0.1, 0.85, zt, zt + 0.30, WHITE, "FTDLR")
    R.finish()

# --- the cascading canopy rising over the ramp (M_LedgeRamp west face u 428.8, v -342.5 -> -346.5): white
RW = Wall("W_Ramp", (ru0, rv1), (ru0, rv0), "FACADE_W")
sloped_top_skin(RW, 0.0, RW.L, Z0, Z_LEDGE_N, Z_LEDGE, WHITE, caps=(True, False))
RW.finish()

# --- south block: folded silver metal panels (M_Ledge west faces) with the long window and the sign
ZL = Z_LEDGE
LA = Wall("W_MetalA", (428.8, V_E0), (428.8, -363.0), "FACADE_W")            # u 0 at v -346.5 -> L 16.5
LB = Wall("W_MetalB", (428.1, -363.0), (428.1, -371.0), "FACADE_W")          # L 8.0
LC = Wall("W_MetalC", (427.0, -371.0), (427.0, -384.0), "FACADE_W", e1=0.0)  # L 13.0
SILL, HEAD = 22.75, 25.55
# long storefront window v -352.5 .. -375 across the folds (Street View, heading 72 / 95)
glaze(LA, 6.0, LA.L, SILL, HEAD, pitch=2.9, transoms=(), jamb=METAL)
glaze(LB, 0.0, LB.L, SILL, HEAD, pitch=2.7, jamb=METAL)
glaze(LC, 0.0, 4.0, SILL, HEAD, pitch=2.0, jamb=METAL)
for w_, caps in ((LA, (False, False)), (LB, (False, False)), (LC, (False, False))):
    skin(w_, Z0, ZL, m=METAL, caps=caps, coping=MULL)
    seams(w_, w_.U0, w_.U1, max(w_.g(0), w_.g(w_.L)) - 0.2, ZL, pitch=0.9)
    for zf in (26.9, 28.9):                                                       # the horizontal folds of the panels
        w_.rib.box(w_.U0, w_.U1, P, P + 0.06, zf - 0.04, zf + 0.04, MULL, "FTD")
sign(LA, 1, 0.8, 5.6, 23.15, 24.75,
     "^^Carnegie Mellon University\nHIGHMARK CENTER FOR HEALTH, WELLNESS AND ATHLETICS")
for w_ in (LA, LB, LC):
    w_.finish()
# north-facing fold returns at v -363 and v -371
for name, p0, p1 in (("N_Fold1", (428.8, -363.0), (428.1, -363.0)), ("N_Fold2", (428.1, -371.0), (427.0, -371.0))):
    F_ = Wall(name, p0, p1, "FACADE_W", e0=0.0, e1=P)
    glaze(F_, 0.0, F_.L, SILL, HEAD, pitch=2.0, jamb=METAL)
    skin(F_, Z0, ZL, m=METAL, caps=(False, True), coping=MULL)
    F_.finish()
# metal band of the concourse above the block (u 431, v -346.5..-383, 30.65 -> 33.85)
MB_ = Wall("W_MetalUpper", (U_W3, V_E0), (U_W3, V_WS), "FACADE_W")
skin(MB_, ZL - 0.3, z_conc(U_W3), m=METAL, caps=(False, False), coping=WHITE)
seams(MB_, 0.0, MB_.L, ZL, z_conc(U_W3), pitch=0.9)
MB_.finish()

# ================================================================== SOUTH (Frew St side)
LS = Wall("S_Metal", (427.0, -384.0), (U_W3, -384.0), "FACADE_S", e0=P, e1=P)
skin(LS, Z0, ZL, m=METAL, caps=(True, True), coping=MULL)
seams(LS, LS.U0, LS.U1, LS.g(0) - 0.2, ZL, pitch=0.9)
LS.finish()
CS = Wall("S_Concourse", (U_W3, V_WS), (U_HW, V_WS), "FACADE_S", e0=0.0, e1=0.0)
skin(CS, Z0, z_conc(U_HW) + 0.05, m=METAL, caps=(True, False), coping=WHITE)
seams(CS, 0.0, CS.L, min(CS.g(u) for u in (1, 9, 17)) - 0.2, z_conc(U_HW), pitch=0.9)
CS.finish()

# The 1923 Skibo Gymnasium (M_HallS, retained as the field house). Street View 5299 Frew St (Sep 2022): buff brick,
# six large round-arched windows with green multi-light sash (sill ~2 m above the sidewalk), a dark-brown brick frieze
# over a light string course, a projecting green tile eave with cresting, no door. The west (SW corner, v -383..-397.6)
# and east (v -397.6..-340.4) walls get the same treatment: UNVERIFIED (trees / no imagery), see NOTES.md.
HWL = Wall("W_HallLow", (U_HW, V_WS), (U_HW, V_S), "FACADE_W", e0=-P, e1=0.0)   # u 0 at v -383 -> L 14.6
SKIBO_LOG = {}
SKIBO_LOG["W_HallLow"] = [(c, round(HWL.g(c), 2), arch_win(HWL, c)) for c in (5.1, 9.5)]
skin(HWL, Z0, Z_EAVE, caps=(False, False))
skibo_trim(HWL, HWL.U0, HWL.L - 0.05, xb=0.05 + P + 0.06)                  # course / frieze close on HS's
HWL.finish()

HS = Wall("S_Skibo", (U_HW, V_S), (U_HE, V_S), "FACADE_S", e0=P, e1=P)       # u 0 at u 449.2 -> L 29.6
SKIBO_LOG["S_Skibo"] = [(c, round(HS.g(c), 2), arch_win(HS, c)) for c in (4.0, 8.4, 12.8, 17.2, 21.6, 26.0)]
skin(HS, Z0, Z_EAVE, caps=(True, True))
skibo_trim(HS, HS.U0, HS.U1, ea=SK_EAVE_W - P, eb=SK_EAVE_W - P)             # eave wraps the SW and SE corners
HS.finish()

# ================================================================== hall brick band above the concourse (seen from Tech St)
HWB = Wall("W_HallBand", (U_HW, V_NWS), (U_HW, V_WS), "FACADE_W", e0=0.0, e1=P)   # u 0 at v -302.4 -> L 80.6
for c in (18.0, 41.0, 63.0, 74.0):
    glaze(HWB, c - 0.9, c + 0.9, 34.9, 36.7, pitch=1.8)                        # small square windows (Street View)
skin(HWB, z_conc(U_HW) - 0.25, Z_HN, caps=(False, False), coping=MULL)
relief(HWB, 0.0, HWB.L, z_conc(U_HW) + 0.3, Z_HN - 0.35, period=12.0)
HWB.finish()
HWT = Wall("W_HallTop", (U_HW, V_HALLN), (U_HW, V_NWS), "FACADE_W", e0=0.0, e1=0.0)   # above the north-bar roof
skin(HWT, Z_N - 0.2, Z_HN, caps=(True, False), coping=MULL)
HWT.finish()

# ================================================================== NORTH: Margaret Morrison St (north bar)
NN = Wall("N_Bar", (U_NE, V_N), (U_NW, V_N), "FACADE_N", e0=P, e1=0.0)      # u 0 at u 490.2 (NE) -> L 53.3 (NW)
GLASS_CORNER = 10.0                                                         # finned glass corner volume at the NW end
Z_PAR = Z_N + 0.35                     # parapet top: lidar returns 36.91-37.11 along the north edge (review defect 5)


def parapet(w, caps, i0=0.0, i1=None):
    """North-bar brick skin up to the parapet, coping Z_PAR..+0.12, and the inner return face over the roof."""
    skin(w, Z0, Z_PAR, caps=caps, coping=MULL)
    w.mb.rect_w(i0, w.L if i1 is None else i1, Z_N, Z_PAR, 0.0, -1, BRICK)


NN.holes.append((NN.L - GLASS_CORNER, NN.L, Z0, Z_PAR, MULL))
curtain(NN, NN.L - GLASS_CORNER, NN.L, lambda u: NN.g(u) - 0.3, Z_N - 0.1, gw=CW_GW, pitch=1.2, levels=(21.4, L2, L3, L4))
fins(NN, NN.L - GLASS_CORNER, NN.L, lambda u: NN.g(u) + 3.2, Z_N + 0.1)
NN.trim.box(NN.L - GLASS_CORNER, NN.L + 0.3, -0.1, 0.85, Z_N - 0.1, Z_N + 0.2, WHITE, "FTDLR")
# punched windows: 3.0 m grid, 1.6 m wide; four upper floors; a glazed ground storey where the grade is low
FLOORS_N = ((L2 - 3.0, L2 - 0.7), (L2 + 0.9, L3 - 0.5), (L3 + 0.9, L4 - 0.5), (L4 + 0.9, Z_N - 1.3))
c = 2.4
while c < NN.L - GLASS_CORNER - 1.5:
    for (za, zb) in FLOORS_N:
        if za > NN.g(c) + 0.8:
            glaze(NN, c - 0.8, c + 0.8, za, zb, pitch=1.6, transoms=())
    c += 3.0
parapet(NN, (True, False), 0.0, NN.L - GLASS_CORNER)
for zb_ in (L2 - 0.2, L3 - 0.2, L4 - 0.2):                                    # terracotta string courses
    NN.rib.box(NN.U0, NN.L - GLASS_CORNER, P, P + 0.06, zb_ - 0.15, zb_ + 0.15, TC, "FTDL")
NN.finish()

# east arm faces (u 490.2 / 488.4) and its south face, the tooth
NE1 = Wall("E_Bar", (U_NE, V_NE2), (U_NE, V_N), "FACADE_E", e0=P, e1=0.0)   # u 0 at v -290 -> L 19.8
for c in (2.5, 5.5, 8.5, 11.5, 14.5, 17.5):
    for (za, zb) in FLOORS_N:
        if za > NE1.g(c) + 0.8:
            glaze(NE1, c - 0.8, c + 0.8, za, zb, pitch=1.6)
parapet(NE1, (True, False))
NE1.finish()
NES_ = Wall("S_BarStep", (U_NE2, V_NE2), (U_NE, V_NE2), "FACADE_S", e0=-P, e1=P)
parapet(NES_, (False, True))
NES_.finish()
NE2 = Wall("E_BarArm", (U_NE2, V_NES), (U_NE2, V_NE2), "FACADE_E", e0=P, e1=0.0)   # u 0 at v -297.6 -> L 7.6
for c in (2.2, 5.2):
    for (za, zb) in FLOORS_N:
        if za > NE2.g(c) + 0.8:
            glaze(NE2, c - 0.8, c + 0.8, za, zb, pitch=1.6)
parapet(NE2, (True, False))
NE2.finish()
NS2 = Wall("S_BarArm", (TOOTH[1], V_NES), (U_NE2, V_NES), "FACADE_S", e0=-P, e1=0.0)
for c in (1.6, 4.6):
    for (za, zb) in FLOORS_N:
        if za > NS2.g(c) + 0.8:
            glaze(NS2, c - 0.6, c + 0.6, za, zb, pitch=1.2)
parapet(NS2, (False, False), P)
NS2.finish()
TS = Wall("S_Tooth", (U_HE, TOOTH[2]), (TOOTH[1], TOOTH[2]), "FACADE_E", e0=-P, e1=P)
skin(TS, Z0, Z_HN, caps=(False, True), coping=MULL)
TS.finish()
TE = Wall("E_Tooth", (TOOTH[1], TOOTH[2]), (TOOTH[1], V_NES), "FACADE_E", e0=0.0, e1=0.0)
glaze(TE, 1.0, 4.4, TE.g(2.7) + 0.0, TE.g(2.7) + 3.0, pitch=1.7, doors=((1.8, 3.6, TE.g(2.7) + 2.4),))   # service door
skin(TE, Z0, Z_HN, caps=(False, True), coping=MULL)     # cap: the skin stops 0.4 m short of the tooth corner
TE.finish()

# ================================================================== EAST: the long hall wall (service side, Park Mansions)
# the Skibo gym's east wall (v -397.6 .. -340.4): arched windows, frieze and eave as on Frew St (UNVERIFIED)
HEG = Wall("E_Skibo", (U_HE, V_S), (U_HE, V_J0), "FACADE_E", e0=0.0, e1=0.0)     # u 0 at v -397.6 -> L 57.2
SKIBO_LOG["E_Skibo"] = [(round(c, 1), round(HEG.g(c), 2), arch_win(HEG, c)) for c in [4.0 + 4.4 * k for k in range(12)]]
skin(HEG, Z0, Z_EAVE, caps=(False, False))
skibo_trim(HEG, 0.05, HEG.L, cap_a=True, cap_b=True, xa=0.05 + P + 0.06)
HEG.finish()

# the new north gym's east wall (v -340.4 .. -302.8): service side with the dock, tan brick + relief, clerestories
HE = Wall("E_Hall", (U_HE, V_J0), (U_HE, TOOTH[2]), "FACADE_E", e0=0.0, e1=0.0)  # u 0 at v -340.4 -> L 37.6
CANOPY = _g["CANOPY"]
cv0, cv1 = CANOPY[3], CANOPY[4]                                                # v -316.2 .. -311.0
uc0, uc1 = cv0 - V_J0, cv1 - V_J0                                              # local u of the canopy edges
# one 3.4 m overhead door (head under the canopy slab 26.6) and a personnel door beside it (review defect 4)
od0, od1 = -315.4 - V_J0, -312.0 - V_J0
gd = HE.g((od0 + od1) / 2)
hd = min(gd + 3.6, CANOPY[5] - 0.25)
HE.holes.append((od0, od1, Z0, hd, METAL))
HE.mb.rect_w(od0, od1, Z0, hd, 0.06, 1, LOUV)
z = gd + 0.55
while z < hd - 0.1:
    HE.det.box(od0, od1, 0.06, 0.10, z - 0.03, z + 0.03, MULL, "FTD")
    z += 0.55
pd0, pd1 = -311.8 - V_J0, -310.8 - V_J0
gp = HE.g((pd0 + pd1) / 2)
HE.holes.append((pd0, pd1, Z0, gp + 2.2, METAL))
HE.mb.rect_w(pd0, pd1, Z0, gp + 2.2, 0.06, 1, METAL)
HE.det.box(pd0, pd1, 0.06, 0.12, gp + 2.12, gp + 2.2, MULL, "FTD")
for uu in (pd0, pd1 - 0.08):
    HE.det.box(uu, uu + 0.08, 0.06, 0.12, gp, gp + 2.12, MULL, "FLR")
DOCK_LOG = {"grade_overhead": round(gd, 2), "head_overhead": round(hd, 2), "grade_personnel": round(gp, 2)}
# clerestory: high window band along the north gym (not over the dock or the joint)
c = 6.8
while c < HE.L - 2.0:
    if not (uc0 - 2.5 < c < uc1 + 2.5):
        glaze(HE, c - 1.6, c + 1.6, 34.6, 36.6, pitch=1.6)
    c += 6.0
skin(HE, Z0, Z_HN, caps=(False, False), coping=MULL)
relief(HE, 0.0, HE.L, 31.4, 34.2, period=12.0, phase=2.0 + 2 * math.pi * (V_J0 - V_S) / 12.0)
HE.finish()
# canopy posts (outer corners) and the white fascia round the slab's three free edges (z 26.6 .. 27.15)
cp = WMB()
_, cu0, cu1, cvv0, cvv1, czb, czt = CANOPY
fx = WMB()


def gbox(mb, u0, u1, v0, v1, z0, z1, m, skip=()):
    """Closed box in G (u, v) x z; skip: any of 'u0','u1','v0','v1' faces to leave out."""
    Q = [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]
    for k, key in enumerate(("v0", "u1", "v1", "u0")):
        if key in skip:
            continue
        a, b = Q[k], Q[(k + 1) % 4]
        mx, my = (a[0] + b[0]) / 2 - (Q[0][0] + Q[2][0]) / 2, (a[1] + b[1]) / 2 - (Q[0][1] + Q[2][1]) / 2
        mb.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mx, my, 0), m)
    mb.face([(p[0], p[1], z1) for p in Q], (0, 0, 1), m)
    mb.face([(p[0], p[1], z0) for p in Q], (0, 0, -1), m)


FT = 0.06
gbox(fx, cu1, cu1 + FT, cvv0 - FT, cvv1 + FT, czb, czt + 0.05, WHITE, skip=("u0",))
gbox(fx, cu0, cu1, cvv0 - FT, cvv0, czb, czt + 0.05, WHITE, skip=("v1", "u0"))
gbox(fx, cu0, cu1, cvv1, cvv1 + FT, czb, czt + 0.05, WHITE, skip=("v0", "u0"))
emit("F_Dock_Fascia", fx, Matrix.Identity(4), "FACADE_E", collide=False)
for (pu, pv) in ((cu1 - 0.3, cvv0 + 0.3), (cu1 - 0.3, cvv1 - 0.3)):
    x, y = W(pu, pv)
    g_ = gz(x, y)
    for k in range(4):
        a_, b_ = k * math.pi / 2, (k + 1) * math.pi / 2
        pa = (x + 0.16 * math.cos(a_ + math.pi / 4), y + 0.16 * math.sin(a_ + math.pi / 4))
        pb = (x + 0.16 * math.cos(b_ + math.pi / 4), y + 0.16 * math.sin(b_ + math.pi / 4))
        cp.face([(pa[0], pa[1], g_ - 0.3), (pb[0], pb[1], g_ - 0.3), (pb[0], pb[1], czb), (pa[0], pa[1], czb)],
                (math.cos((a_ + b_) / 2 + math.pi / 4), math.sin((a_ + b_) / 2 + math.pi / 4), 0), MULL)
emit("F_Dock_Posts", cp, Matrix.Identity(4), "FACADE_E")

# joint clerestory: the 37.17 strip between the gyms shows glazing on the two step faces
for name, p0, p1, ztop in (("S_JointN", (U_HW, V_J1), (U_HE, V_J1), Z_HN), ("N_JointS", (U_HE, V_J0), (U_HW, V_J0), Z_EAVE)):
    J = Wall(name, p0, p1, "ROOFS")
    J.mb.rect_w(0.0, J.L, Z_J, ztop - 0.1, 0.05, 1, GLASS)
    J.trim.box(0.0, J.L, 0.0, 0.15, ztop - 0.1, ztop + 0.05, MULL, "FTD")
    J.finish()

# ================================================================== COURT (wellness garden, 4th floor)
def court_wall(name, p0, p1, floor, top, e0=0.0, e1=0.0, glazed=False):
    Cw = Wall(name, p0, p1, "COURT", e0=e0, e1=e1)
    if glazed:                                                        # fully glazed lower court storey
        curtain(Cw, 0.0, Cw.L, floor, top - 0.5, gw=0.08, pitch=1.5)
        Cw.trim.box(0.0, Cw.L, 0.0, 0.3, top - 0.5, top, BRICK, "FTD")
    else:
        if Cw.L > 3.0:
            glaze(Cw, 0.6, Cw.L - 0.6, floor + 0.9, floor + 3.3, pitch=1.5)    # ribbon windows over the garden
        if floor < L3 + 0.5 and Cw.L > 3.0:
            glaze(Cw, 0.6, Cw.L - 0.6, L4 + 0.9, L4 + 3.3, pitch=1.5)
        skin(Cw, floor - 0.2, top, caps=(False, False), coping=MULL)
    Cw.finish()
    return Cw


court_wall("C_West", (U_CW, V_GS), (U_CW, V_CN), Z_GARDEN, Z_HN, e0=0.0, e1=-P)
court_wall("C_WestSlot", (U_CW, V_CS), (U_CW, V_GS), Z_SLOT, Z_HN, e0=0.0, e1=0.0)
court_wall("C_North", (U_CW, V_CN), (U_CE2, V_CN), Z_GARDEN, Z_RIM, e0=0.0, e1=-P)
court_wall("C_EastUpper", (U_CE2, V_CN), (U_CE2, V_CB), Z_GARDEN, Z_RIM, e0=0.0, e1=0.0)
court_wall("C_EastStep", (U_CE, V_CB), (U_CE2, V_CB), Z_GARDEN, Z_RIM, e0=0.0, e1=0.0)
court_wall("C_EastLower", (U_CE, V_CB), (U_CE, V_CS), Z_SLOT, Z_RIM, e0=-P, e1=0.0)
court_wall("C_GardenEdge", (U_CW, V_GS), (U_CE, V_GS), Z_SLOT, Z_GARDEN, glazed=True)   # faces the slot (south)
# sloped atrium glazing over the stair on M_CourtS (35.5 at v -297.3 -> 37.82 at v -299.7), 0.12 m above the slope
ag = WMB()
q = [W(U_CW + 0.2, V_CS - 0.05), W(U_CE - 0.2, V_CS - 0.05), W(U_CE - 0.2, V_SLOPE_TOP + 0.05), W(U_CW + 0.2, V_SLOPE_TOP + 0.05)]
zq = [Z_SLOPE0 + 0.12, Z_SLOPE0 + 0.12, Z_HN + 0.08, Z_HN + 0.08]
ag.face([(q[i][0], q[i][1], zq[i]) for i in range(4)], (0, 0.7, 0.7), ATRIUM)
emit("F_Court_Atrium", ag, Matrix.Identity(4), "COURT")
am = WMB()
nb = 10
for i in range(nb + 1):
    f = i / nb
    gu = U_CW + 0.2 + (U_CE - U_CW - 0.4) * f
    a_, b_ = W(gu - 0.04, V_CS - 0.05), W(gu + 0.04, V_CS - 0.05)
    c_, d_ = W(gu + 0.04, V_SLOPE_TOP + 0.05), W(gu - 0.04, V_SLOPE_TOP + 0.05)
    am.face([(a_[0], a_[1], zq[0] + 0.06), (b_[0], b_[1], zq[0] + 0.06), (c_[0], c_[1], zq[2] + 0.06), (d_[0], d_[1], zq[2] + 0.06)],
            (0, 0, 1), MULL)
emit("F_Court_AtriumMullions", am, Matrix.Identity(4), "MULLION_DETAIL", collide=False)

# garden: paving paths, planting mounds and small trees (no collision), glass guard on the slot edge
gd_ = WMB()
for (pu0, pu1, pv0, pv1) in ((U_CW + 0.5, U_CE2 - 0.5, -289.2, -287.8), (463.5, 465.0, V_GS + 0.4, V_CN - 0.4)):
    pts = [W(pu0, pv0), W(pu1, pv0), W(pu1, pv1), W(pu0, pv1)]
    gd_.face([(p[0], p[1], Z_GARDEN + 0.03) for p in pts], (0, 0, 1), PAVE)
emit("F_Court_Paths", gd_, Matrix.Identity(4), "COURT")
pl = WMB()


def blob(mb, gu, gv, zb, top, r, m=GREEN, n=6):
    x, y = W(gu, gv)
    zm = zb + (top - zb) * 0.45
    ring = [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n), zm) for k in range(n)]
    for k in range(n):
        a_, b_ = ring[k], ring[(k + 1) % n]
        mx, my = (a_[0] + b_[0]) / 2 - x, (a_[1] + b_[1]) / 2 - y
        mb.face([a_, b_, (x, y, top)], (mx, my, 0.6), m)
        mb.face([b_, a_, (x, y, zb)], (mx, my, -0.6), m)


for (gu, gv, h, r) in ((458.5, -286.2, 1.1, 1.0), (461.0, -291.0, 0.8, 0.9), (468.0, -286.0, 1.0, 1.1),
                       (470.0, -291.2, 0.7, 0.8), (474.5, -286.5, 2.6, 1.3), (457.2, -290.8, 2.2, 1.1),
                       (466.8, -291.0, 0.6, 0.7), (473.5, -289.5, 0.8, 0.8)):
    blob(pl, gu, gv, Z_GARDEN, Z_GARDEN + h, r)
emit("F_Court_Planting", pl, Matrix.Identity(4), "PLANT_DETAIL", collide=False)

# ================================================================== guard rails
rl = WMB()


def seg_bar(mb, p0, p1, z0, z1, t, m):
    """Thin bar between G points p0 -> p1, thickness t (plan), z0..z1."""
    (u0, v0), (u1, v1) = p0, p1
    du, dv = u1 - u0, v1 - v0
    ln = math.hypot(du, dv)
    nu, nv = -dv / ln * t / 2, du / ln * t / 2
    Q = [W(u0 + nu, v0 + nv), W(u1 + nu, v1 + nv), W(u1 - nu, v1 - nv), W(u0 - nu, v0 - nv)]
    for k in range(4):
        a, b = Q[k], Q[(k + 1) % 4]
        mx, my = (a[0] + b[0]) / 2 - (Q[0][0] + Q[2][0]) / 2, (a[1] + b[1]) / 2 - (Q[0][1] + Q[2][1]) / 2
        mb.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mx, my, 0), m)
    mb.face([(p[0], p[1], z1) for p in Q], (0, 0, 1), m)


def rail(p0, p1, za, h=1.07):
    (u0, v0), (u1, v1) = p0, p1
    a, b = W(u0, v0), W(u1, v1)
    du, dv = u1 - u0, v1 - v0
    ln = math.hypot(du, dv)
    nx, ny = W(-dv / ln, du / ln)
    rl.face([(a[0], a[1], za + 0.08), (b[0], b[1], za + 0.08), (b[0], b[1], za + h - 0.06), (a[0], a[1], za + h - 0.06)],
            (nx, ny, 0), RAILG)
    seg_bar(rl, p0, p1, za + h - 0.06, za + h, 0.06, MULL)


rail((U_CW + 0.3, V_GS + 0.15), (U_CE - 0.1, V_GS + 0.15), Z_GARDEN)
emit("F_Rails", rl, Matrix.Identity(4), "RAIL_DETAIL", collide=False)

# ================================================================== roofs: RTU louvres, vents, hatches, ridge cap
rf = WMB()
for name, u0, u1, v0, v1, zt in _g["RTUS"]:
    # louvre slats on the long faces of each unit
    for vv, sgn in ((v0 - 0.02, -1), (v1 + 0.02, 1)):
        z = Z_HN + 0.25
        while z < zt - 0.25:
            a_, b_ = W(u0 + 0.15, vv), W(u1 - 0.15, vv)
            rf.face([(a_[0], a_[1], z), (b_[0], b_[1], z), (b_[0], b_[1], z + 0.08), (a_[0], a_[1], z + 0.08)],
                    (*W(0, sgn), 0), LOUV)
            z += 0.22
emit("F_Roof_RTULouvres", rf, Matrix.Identity(4), "ROOF_DETAIL", collide=False)
rx = WMB()


def roof_box(mb, u0, u1, v0, v1, zb, zt, m):
    Q = [W(u0, v0), W(u1, v0), W(u1, v1), W(u0, v1)]
    for k in range(4):
        a, b = Q[k], Q[(k + 1) % 4]
        mx, my = (a[0] + b[0]) / 2 - (Q[0][0] + Q[2][0]) / 2, (a[1] + b[1]) / 2 - (Q[0][1] + Q[2][1]) / 2
        mb.face([(a[0], a[1], zb), (b[0], b[1], zb), (b[0], b[1], zt), (a[0], a[1], zt)], (mx, my, 0), m)
    mb.face([(p[0], p[1], zt) for p in Q], (0, 0, 1), m)


# Only what the lidar sees (review defect 2): the earlier north-bar AHU / hatch / exhaust caps and the four hall-roof
# vents had no return and are gone. Clusters of returns > 0.25 m over the 36.6 north-bar roof (0.5 m cells, max z):
for (u0, u1, v0, v1, zt) in ((444.5, 446.0, -296.0, -295.0, 38.05),       # cells u 444.5-446 v -296..-295, 38.05
                             (447.0, 448.0, -286.0, -285.0, 38.07),       # cells u 447-448 v -286..-285, 38.07
                             (477.0, 478.0, -281.5, -280.5, 37.75)):      # cells u 477-478 v -281.5..-280.5, 37.77
    roof_box(rx, u0, u1, v0, v1, Z_N - 0.05, zt, LOUV)
roof_box(rx, 471.9, 472.5, -280.3, -279.7, Z_N - 0.05, 37.75, METAL)       # vent pipe (single return 37.79)
_pu0, _pu1, _pv0, _pv1, _pz = _g["PENTHOUSE"][1:]
roof_box(rx, 478.5, 480.0, -296.5, -295.5, _pz - 0.05, 39.5, METAL)        # exhaust stack on M_Penthouse (39.17-39.54)
emit("F_Roof_Vents", rx, Matrix.Identity(4), "ROOFS", collide=False)
# ridge cap on the Skibo gym roof (stops at the south hip)
rc = WMB()
for gu in (U_RIDGE,):
    seg_bar(rc, (gu, V_S + _g["HIP"]), (gu, V_J0), Z_RIDGE - 0.02, Z_RIDGE + 0.10, 0.5, MULL)
emit("F_Roof_Ridge", rc, Matrix.Identity(4), "ROOFS", collide=False)

# ------------------------------------------------------------------ report + save
for c in bpy.data.collections:
    if c.name.startswith(PFX) and c.name.endswith("_DETAIL"):
        c["cm_collide"] = 0
dg = bpy.context.evaluated_depsgraph_get()
tot = 0
per = {}
for cn in [PFX + "MASSING"] + sorted(COLLS):
    cobj = bpy.data.collections[cn]
    k = 0
    for o in cobj.objects:
        if o.type == "MESH" and not o.hide_render:
            e = o.evaluated_get(dg)
            me = e.to_mesh()
            me.calc_loop_triangles()
            k += len(me.loop_triangles)
            e.to_mesh_clear()
    per[cn] = (len(cobj.objects), k)
    tot += k
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("SIGNS", SIGNS)
print("SKIBO (u, grade, built)", json.dumps(SKIBO_LOG))
print("DOCK", json.dumps(DOCK_LOG))
bpy.ops.wm.save_mainfile()

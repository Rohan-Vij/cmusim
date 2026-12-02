"""ANSYS Hall PASS 2: facades + roofs. Re-runnable; run headless after massing.py:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/ansys_hall.blend \
        --python blender/reference/ansys_hall/src/facades.py

Re-runs massing.py in-process (no save) so the massing is always fresh, pushes the skinned wall faces of M_Main in
by the skin depth D, rebuilds ANSYS_HALL_FACADE_<SIDE>, ANSYS_HALL_ROOFS and the *_DETAIL collections, and saves.
The outer wall plane of every skin stays on the lidar-true massing line (w = 0), so openings get real reveals.

Frame: X east, Y north, Z = NAVD88 - 272. Plan numbers are in the grid frame G of massing.py (TH = -15.5 deg,
u ESE, v NNE). Each wall is a local frame (u along the wall, w outward, z up).

Composition (BCJ photos 2019 + Google 3D, NOTES.md "Facades"):
  * west (Maker Court) face, north part: a buff masonry panel with two tall two-storey window slots over a glazed
    ground floor, a recessed glass top storey under a thin dark eave, and a full-height glass strip by the prow;
  * west prow (steps out 1.4 m): a curtain-wall bay screened by horizontal terra-cotta baguettes on floors 2-4,
    running up past the roof as an open baguette screen, then a full-height buff block with one tall slot and the
    "Carnegie Mellon University / ANSYS HALL" lettering over the glass entrance;
  * north face over the Mall-level deck: glazed deck storey, then two storeys of curtain wall behind dense vertical
    baguette fins, clear glass at the corner lounges;
  * east / light-gap faces (above Porter): buff with tall slot windows and the glass top storey;
  * the high bay / deck west faces: storefront glazing with an overhead door, glass guardrails on the deck edges,
    the walkway and its ramp.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/ansys_hall/src"
TH = -15.5
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
D = 0.30                     # skin depth (masonry reveal)
PARENT = "ANSYS_HALL"
PFX = PARENT + "_"

# ---- rebuild the massing first (in-process, no save) so this script is idempotent
_g = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}
exec((SRC / "massing.py").read_text(encoding="utf-8"), _g)
Z0 = _g["Z0"]
Z_ROOF = _g["Z_ROOF"]


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


_ref = json.load(open(ROOT / "blender/reference/ansys_hall/ref.json"))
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


mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)           # dark reflective glazing (BCJ photos)
mat("MAT_MullionDark", (0.15, 0.16, 0.17), 0.45, 0.5)                # dark grey mullions, eave fascia, door frames
mat("MAT_TerraCottaBaguette", (0.60, 0.57, 0.52), 0.75)              # grey-taupe terra-cotta baguettes (prow, N fins)
mat("MAT_GlassRail", (0.45, 0.56, 0.60), 0.1, 0.1, cull=False)       # deck / walkway glass guards
for n in ("MAT_BuffBrick", "MAT_RoofMembrane", "MAT_MetalPanel", "MAT_Paving"):
    assert n in bpy.data.materials, n
BRICK, GLASS, MULL, BAG, RAILG = "MAT_BuffBrick", "MAT_Glass", "MAT_MullionDark", "MAT_TerraCottaBaguette", "MAT_GlassRail"
METAL, PAVE = "MAT_MetalPanel", "MAT_Paving"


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


# ------------------------------------------------------------------ walls (G-frame faces)
class Wall:
    def __init__(s, name, side, g, a, b, key):
        """A face on the G-plane u = g (side E/W) or v = g (side N/S), spanning a..b along the other axis.
        Wall u runs so that w (outward) is to the right of the walking direction seen from outside."""
        s.name, s.side, s.key = name, side, key
        if side == "N":
            p0, p1 = (b, g), (a, g)
        elif side == "S":
            p0, p1 = (a, g), (b, g)
        elif side == "E":
            p0, p1 = (g, a), (g, b)
        else:
            p0, p1 = (g, b), (g, a)
        A, B = Vector((*W(*p0), 0)), Vector((*W(*p1), 0))
        d = B - A
        s.L = d.length
        t = d / s.L
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, A.x), (t.y, -n.y, 0, A.y), (0, 0, 1, 0), (0, 0, 0, 1)))
        s.mb, s.trim, s.det, s.lou, s.rib = MB(), MB(), MB(), MB(), MB()
        s.holes = []
        zz = []
        for k in range(int(s.L) + 1):
            p = s.M @ V(min(k + 0.5, s.L), 1.5, 0)
            zz.append(gz(p.x, p.y))
        s.grade = sorted(zz)[len(zz) // 2]

    def finish(s):
        emit(f"F_{s.name}_Skin", s.mb, s.M, s.key)
        emit(f"F_{s.name}_Trim", s.trim, s.M, s.key)
        emit(f"F_{s.name}_Mullions", s.det, s.M, "MULLION_DETAIL", collide=False)
        emit(f"F_{s.name}_Baguettes", s.lou, s.M, "BAGUETTE_DETAIL", collide=False)
        emit(f"F_{s.name}_Relief", s.rib, s.M, "BRICK_DETAIL", collide=False)


def relief(w, a, b, z0, z1, pitch=0.5, wid=0.06, proud=0.035):
    """Projecting-brick relief (BCJ: Hornbostel-style 'relief and niche'): thin vertical brick ribs on the buff
    panels at ~pitch, broken around the openings."""
    u = a + pitch / 2
    while u < b - wid:
        cuts = sorted((h[2], h[3]) for h in w.holes if h[0] - 0.12 < u + wid and h[1] + 0.12 > u)
        z = z0
        for za, zb in cuts + [(z1, z1)]:
            if za - z > 0.3:
                w.rib.box(u, u + wid, 0.0, proud, z, min(za, z1), BRICK, "FLRTD")
            z = max(z, zb)
            if z >= z1:
                break
        u += pitch


def skin(w, z0, z1, ends=(True, True), m=BRICK, top=None):
    """Masonry skin over wall u 0..L: outer face w=0, inner w=-D, rectangular holes w.holes = (u0,u1,za,zb,jamb).
    Holes may touch the wall ends; the end caps are drawn only where no hole touches that end."""
    L = w.L
    H = [(max(h[0], 0.0), min(h[1], L), max(h[2], z0), min(h[3], z1), h[4]) for h in w.holes]
    zs = sorted({z0, z1} | {h[2] for h in H} | {h[3] for h in H})
    for za, zb in zip(zs, zs[1:]):
        zm = (za + zb) / 2
        cut = sorted((h[0], h[1]) for h in H if h[2] <= zm <= h[3])
        u = 0.0
        for a, b in cut + [(L, L)]:
            if a - u > 1e-4:
                w.mb.rect_w(u, a, za, zb, 0.0, 1, m)
            u = max(u, b)
        for end, ue, sg in ((0, 0.0, -1), (1, L, 1)):
            if ends[end] and not any(h[2] <= zm <= h[3] and abs((h[0] if end == 0 else h[1]) - ue) < 1e-4 for h in H):
                w.mb.rect_u(ue, 0.0, -D, za, zb, sg, m)
    for (a, b, za, zb, jm) in H:
        if a > 1e-4 or not ends[0]:
            w.mb.rect_u(a, 0.0, -D, za, zb, 1, jm)
        else:
            w.mb.rect_u(a, 0.0, -D, za, zb, -1, jm)        # hole at the end: the jamb closes the corner
        if b < L - 1e-4 or not ends[1]:
            w.mb.rect_u(b, 0.0, -D, za, zb, -1, jm)
        else:
            w.mb.rect_u(b, 0.0, -D, za, zb, 1, jm)
        w.mb.rect_z(a, b, 0.0, -D, za, 1, METAL)          # metal sill flashing
        w.mb.rect_z(a, b, 0.0, -D, zb, -1, jm)
    w.mb.rect_z(0.0, L, 0.0, -D, z1, 1, top or m)


GW = -0.08                     # glass plane 8 cm inside the reveal, 0.22 m in front of the inset massing face
                               # (review 3: at 6 cm it depth-fought the buff core from ~320 m)


def glaze(w, a, b, za, zb, pitch=1.5, transoms=(), glass=GLASS, hole=True, jamb=MULL, frame=0.07, gw=GW, mull=0.06,
          depth=0.10, doors=()):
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
        t.box(u0 + 0.08, u1 - 0.08, gw, f, za, za + 0.25, MULL, "FT")              # kick plates


def spandrel(w, a, b, z, h=0.45, gw=GW):
    """Dark metal floor-edge band inside a curtain wall (slab edge)."""
    w.det.box(a, b, gw, gw + 0.10, z - h / 2, z + h / 2, MULL, "FTD")


# ------------------------------------------------------------------ plan (massing.py)
U_W, U_WP, V_WSTEP, V_WS = _g["U_W"], _g["U_WP"], _g["V_WSTEP"], _g["V_WS"]
U_SW, V_S, U_SE, V_SE = _g["U_SW"], _g["V_S"], _g["U_SE"], _g["V_SE"]
U_E, U_EP, V_ESTEP, V_N = _g["U_E"], _g["U_EP"], _g["V_ESTEP"], _g["V_N"]
U_DW, U_DE, U_DM_E, Z_DM = _g["U_DW"], _g["U_DE"], _g["U_DM_E"], _g["Z_DM"]
Z_DS = _g["DECK_S"][4]
V_SLOT_N, SLOT_S, V_DN_N, Z_WALK = _g["V_SLOT_N"], _g["SLOT_S"], _g["V_DN_N"], _g["Z_WALK"]
WALK_E = _g["WALK_E"]

# storeys (west court grade 8.0; BCJ photo: glazed ground floor, two-storey slots on floors 2-3, glass top storey)
L1, L2, L3, L4 = 8.0, 12.7, 17.2, 21.7
TOP0, TOP1 = 22.0, 26.40           # glass top storey band; under the eave soffit (26.40), dark fascia 26.40 -> 26.72
SLOT = (13.0, 21.3)                # two-storey window slots (floors 2-3)


# ------------------------------------------------------------------ push the skinned M_Main faces in by D
def inset_main(d=D):
    o = bpy.data.objects["M_Main"]
    # (axis, plane value, delta): faces that get a skin; the south face on Porter's link strip stays
    planes = [("u", U_W, d), ("u", U_WP, d), ("v", V_WSTEP, -d), ("v", V_WS, d), ("u", U_SW, d),
              ("u", U_SE, -d), ("v", V_SE, d), ("u", U_EP, -d), ("v", V_ESTEP, d), ("u", U_E, -d), ("v", V_N, -d)]
    for vx in o.data.vertices:
        gu, gv = G(vx.co.x, vx.co.y)
        nu, nv = gu, gv
        for ax, val, dl in planes:
            if ax == "u" and abs(gu - val) < 0.02:
                nu = gu + dl
            if ax == "v" and abs(gv - val) < 0.02:
                nv = gv + dl
        vx.co.x, vx.co.y = W(nu, nv)
    o.data.update()


inset_main()

# ================================================================== WEST (Maker Court)
# north part u -15.25, v -343.8 -> -359.5 (15.7 m). Corner NW owned by the north wall: start D in.
WN = Wall("W_North", "W", U_W, V_WSTEP, V_N - D, "FACADE_W")       # u 0 at v -344.1 (north) -> L 15.4 (to v -359.5)
PANEL_END = WN.L - 2.4                                             # full-height glass strip by the prow, 2.4 m
g0 = L1
glaze(WN, 0.0, PANEL_END - 0.3, g0, L2 - 0.4, pitch=1.6, transoms=(10.9,), doors=((5.4, 7.2, 10.6),))   # glazed ground floor
for c in (0.31 * PANEL_END, 0.70 * PANEL_END):                     # two tall slots (photo: 31% / 70% across the panel)
    glaze(WN, c - 1.1, c + 1.1, SLOT[0], SLOT[1], pitch=1.1, transoms=(L3 - 0.1,))
    spandrel(WN, c - 1.1, c + 1.1, L3 - 0.1, 0.5)
glaze(WN, 0.0, PANEL_END - 0.3, TOP0, TOP1, pitch=1.5)                   # recessed glass top storey (wraps the NW corner)
glaze(WN, PANEL_END, WN.L, g0, TOP1, pitch=1.2, transoms=(10.9, L2, L3, L4))
for z in (L2, L3, L4):
    spandrel(WN, PANEL_END, WN.L, z, 0.5)
relief(WN, 0.0, PANEL_END - 0.3, L2 - 0.4, TOP0)
skin(WN, Z0, Z_ROOF, ends=(False, False))
WN.finish()

# prow step return (north-facing, 1.4 m): full-height glass (side of the baguette bay)
PS = Wall("W_ProwStep", "N", V_WSTEP, U_WP + D, U_W, "FACADE_W")   # u 0 at G u -15.25 -> 1.1 (stops D short of the prow face)
glaze(PS, 0.0, PS.L, g0, TOP1, pitch=1.2, transoms=(10.9, L2, L3, L4))
skin(PS, Z0, Z_ROOF, ends=(False, False))
PS.finish()

# prow face u -16.65, v -359.5 -> -369.0: baguette bay (5.3 m) + buff block with the lettering (to the SW corner)
PW = Wall("W_Prow", "W", U_WP, V_WS + D, V_WSTEP, "FACADE_W")      # u 0 at v -359.5, L 9.2 (SW corner owned by the S face)
BAY = 5.3
glaze(PW, 0.0, BAY, g0, TOP1, pitch=1.3, transoms=(10.9,), doors=((1.6, 3.6, 10.6),))   # main west entrance
for z in (L2, L3, L4):
    spandrel(PW, 0.0, BAY, z, 0.5)
# horizontal terra-cotta baguettes on floors 2-4 (in front of the glass, inside the massing line + 0.2)
PITCH, BH, BD = 0.24, 0.07, 0.12
for z0b, z1b in ((L2 + 2.1, L3 - 0.05), (L3 + 2.1, L4 - 0.05), (L4 + 2.1, TOP1 - 0.1)):
    z = z0b
    while z < z1b:
        PW.lou.box(0.10, BAY - 0.10, 0.06, 0.06 + BD, z, z + BH, BAG, "FTDLR")     # clear of the side carriers
        z += PITCH
    for u in (0.0, BAY - 0.08):                                     # side carriers
        PW.det.box(u, u + 0.08, -D + 0.06, 0.20, z0b - 0.1, z1b + 0.1, MULL, "FLR")
# roof screen: the baguette bay runs up past the roof as an open screen (photos), 26.62 -> 27.9
z = Z_ROOF + 0.15
while z < 27.85:
    PW.lou.box(0.10, BAY - 0.10, -0.12, 0.0, z, z + BH, BAG, "FTDLRB")
    z += PITCH
for u in (0.0, BAY - 0.08):
    PW.det.box(u, u + 0.08, -0.25, -0.12, Z_ROOF, 27.95, MULL, "FBLRT")
PW.det.box(BAY / 2 - 0.04, BAY / 2 + 0.04, -0.25, -0.13, Z_ROOF, 27.95, MULL, "FBLRT")   # behind the bars
# buff block: entrance glass + lettering, one tall slot near the south edge (floors 2-4)
glaze(PW, 8.0, 9.0, g0, g0 + 2.3, pitch=1.0)                     # single side door at v ~-368 (BCJ court photo)
PW.det.box(8.07, 8.93, GW, GW + 0.10, g0, g0 + 0.25, MULL, "FT")       # kick plate
PW.det.box(8.75, 8.8, GW, GW + 0.16, g0 + 0.9, g0 + 1.1, METAL, "FTDLR")  # pull
glaze(PW, PW.L - 1.7, PW.L - 0.7, SLOT[0], 25.4, pitch=1.0, transoms=(L3 - 0.1, L4 - 0.1))
relief(PW, BAY + 0.3, PW.L, 12.6, TOP1)
skin(PW, Z0, Z_ROOF, ends=(False, False))
PW.finish()
SIGNS = []
sg = MB()
sg.box(BAY + 0.15, BAY + 2.55, 0.0, 0.03, 11.7, 12.6, BRICK, "FTDLR")      # 2.4 x 0.9 m, v -364.95..-367.35
ob = emit("SIGN_1", sg, PW.M, "FACADE_W", collide=False)
ob["text"] = "^^Carnegie Mellon University\nANSYS HALL"
SIGNS.append(("SIGN_1", ob["text"]))

# prow south face v -369.0, u -16.65 -> -13.0 (owns the SW corner); plain buff
PSo = Wall("S_Prow", "S", V_WS, U_WP, U_SW, "FACADE_S")
skin(PSo, Z0, Z_ROOF, ends=(True, False))
PSo.finish()
# small west-facing return u -13.0, v -370.9 -> -369.0 (meets Porter's link strip)
PR = Wall("W_Return", "W", U_SW, V_S, V_WS, "FACADE_W")
skin(PR, Z0, Z_ROOF, ends=(False, True))
PR.finish()

# ================================================================== NORTH (over the Mall-level deck)
# BCJ dusk photo from Hamerschlag (NW, high): glazed deck storey behind the high-bay roof rail, a buff panel with three
# tall two-storey slots, the glass top storey under the eave, and a full-height glass strip at the east end.
NW_ = Wall("N_Main", "N", V_N, U_W, U_E, "FACADE_N")               # u 0 at G u 7.3 (NE corner) -> 22.55 (NW corner)
NL = NW_.L
N_DECK1 = 16.9
glaze(NW_, 1.6, NL, Z_DS, N_DECK1, pitch=1.5, transoms=(16.0,), doors=((NL - 8.0, NL - 6.2, 16.9),))   # deck storey
glaze(NW_, 0.5, 1.3, Z_DS, TOP1, pitch=1.0, transoms=(L3, L4))                                            # east glass strip
for c in (4.6, 11.6, 18.3):                                         # three tall slots (photo: evenly across the panel)
    glaze(NW_, c - 1.05, c + 1.05, 17.3, 21.6, pitch=1.05, transoms=(19.45,))
glaze(NW_, 1.6, NL, TOP0, TOP1, pitch=1.5)                          # glass top storey (wraps the NW corner)
relief(NW_, 1.6, NL, N_DECK1, TOP0)
skin(NW_, Z0, Z_ROOF, ends=(True, True))
NW_.finish()

# ================================================================== EAST (above Porter's terrace / pavilion)
E1 = Wall("E_North", "E", U_E, V_ESTEP + D, V_N - D, "FACADE_E")  # u 0 at v -357.2 -> v -344.1
for c in (2.3, 5.0, 7.7, 10.4):
    glaze(E1, c - 0.7, c + 0.7, SLOT[0], SLOT[1], pitch=1.4, transoms=(L3 - 0.1,))
glaze(E1, 0.0, E1.L, TOP0, TOP1, pitch=1.5)
skin(E1, Z0, Z_ROOF, ends=(False, False))
E1.finish()
ES = Wall("S_EastStep", "S", V_ESTEP, U_EP, U_E, "FACADE_S")       # owns the corner at (7.3, -357.5)
skin(ES, Z0, Z_ROOF, ends=(False, True))
ES.finish()
E2 = Wall("E_South", "E", U_EP, V_SE + D, V_ESTEP, "FACADE_E")    # u 0 at v -368.1 -> -357.5
for c in (2.4, 5.1, 7.8):
    glaze(E2, c - 0.7, c + 0.7, SLOT[0], SLOT[1], pitch=1.4, transoms=(L3 - 0.1,))
glaze(E2, 0.0, E2.L, TOP0, TOP1, pitch=1.5)
skin(E2, Z0, Z_ROOF, ends=(False, False))
E2.finish()
# light gap to Porter (south-facing v -368.4, u 1.5 -> 6.0; east-facing u 1.5, v -370.9 -> -368.4)
LS = Wall("S_Gap", "S", V_SE, U_SE, U_EP, "FACADE_S")
glaze(LS, 1.6, 2.9, SLOT[0], 25.4, pitch=1.3, transoms=(L3 - 0.1, L4 - 0.1))
skin(LS, Z0, Z_ROOF, ends=(False, True))
LS.finish()
LE = Wall("E_Gap", "E", U_SE, V_S, V_SE, "FACADE_E")
skin(LE, Z0, Z_ROOF, ends=(True, False))
LE.finish()

# ================================================================== eave / coping ring (dark fascia, 26.0 -> 26.75)
RING = [(U_W, V_N), (U_W, V_WSTEP), (U_WP, V_WSTEP), (U_WP, V_WS), (U_SW, V_WS), (U_SW, V_S),
        (U_SE, V_S), (U_SE, V_SE), (U_EP, V_SE), (U_EP, V_ESTEP), (U_E, V_ESTEP), (U_E, V_N)]
# outward offset per edge (edge i runs RING[i] -> RING[i+1]); small where a neighbour hero is close
OFF = [0.40, 0.40, 0.40, 0.25, 0.10, 0.0, 0.10, 0.10, 0.15, 0.15, 0.15, 1.00]


def offset_ring(ring, off):
    n = len(ring)
    out = []
    for i in range(n):
        ep, ei = (i - 1) % n, i
        res = [None, None]
        for e in (ep, ei):
            (u0, v0), (u1, v1) = ring[e], ring[(e + 1) % n]
            du, dv = u1 - u0, v1 - v0
            ln = math.hypot(du, dv)
            nu, nv = dv / ln, -du / ln                 # outward for a counter-clockwise ring
            if abs(du) < 1e-6:
                res[0] = u0 + nu * off[e]
            else:
                res[1] = v0 + nv * off[e]
        out.append((res[0], res[1]))
    return out


OUT = offset_ring(RING, OFF)
ZE0, ZE1 = TOP1, Z_ROOF + 0.10          # 26.40 -> 26.72
eb = WMB()
O_ = [W(u, v) for u, v in OUT]
I_ = [W(u, v) for u, v in RING]
n = len(O_)
for i in range(n):
    a, b = O_[i], O_[(i + 1) % n]
    ia, ib = I_[i], I_[(i + 1) % n]
    du, dv = RING[(i + 1) % n][0] - RING[i][0], RING[(i + 1) % n][1] - RING[i][1]
    nx, ny = W(dv, -du)
    if OFF[i] > 0:
        eb.face([(a[0], a[1], ZE0), (b[0], b[1], ZE0), (b[0], b[1], ZE1), (a[0], a[1], ZE1)], (nx, ny, 0), MULL)
        eb.face([(a[0], a[1], ZE0), (b[0], b[1], ZE0), (ib[0], ib[1], ZE0), (ia[0], ia[1], ZE0)], (0, 0, -1), METAL)  # pale soffit
    eb.face([(a[0], a[1], ZE1), (b[0], b[1], ZE1), (ib[0], ib[1], ZE1), (ia[0], ia[1], ZE1)], (0, 0, 1), MULL)
    eb.face([(ia[0], ia[1], Z_ROOF), (ib[0], ib[1], Z_ROOF), (ib[0], ib[1], ZE1), (ia[0], ia[1], ZE1)], (-nx, -ny, 0), MULL)
emit("F_Roof_Eave", eb, Matrix.Identity(4), "ROOFS")

# ================================================================== roof: equipment fence, hatch, vents
rf = WMB()
FEN = (-6.7, 1.9, -368.7, -359.6)                       # fenced enclosure around the rooftop units (Google 3D)
FZ1 = Z_ROOF + 1.8


def seg_bar(mb, p0, p1, z0, z1, t, m):
    """Thin bar between G points p0 -> p1, thickness t (plan), z0..z1."""
    (u0, v0), (u1, v1) = p0, p1
    du, dv = u1 - u0, v1 - v0
    ln = math.hypot(du, dv)
    nu, nv = -dv / ln * t / 2, du / ln * t / 2
    P = [W(u0 + nu, v0 + nv), W(u1 + nu, v1 + nv), W(u1 - nu, v1 - nv), W(u0 - nu, v0 - nv)]
    for k in range(4):
        a, b = P[k], P[(k + 1) % 4]
        mx, my = (a[0] + b[0]) / 2 - (P[0][0] + P[2][0]) / 2, (a[1] + b[1]) / 2 - (P[0][1] + P[2][1]) / 2
        mb.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], (mx, my, 0), m)
    mb.face([(p[0], p[1], z1) for p in P], (0, 0, 1), m)


fu0, fu1, fv0, fv1 = FEN
corners = [(fu0, fv0), (fu1, fv0), (fu1, fv1), (fu0, fv1)]
for k in range(4):
    p0, p1 = corners[k], corners[(k + 1) % 4]
    ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    m_ = max(1, round(ln / 2.4))
    for i in range(m_):
        t0 = i / m_
        pu, pv = p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0
        seg_bar(rf, (pu - 0.04, pv), (pu + 0.04, pv), Z_ROOF - 0.05, FZ1, 0.08, MULL)       # posts
    for zr in (Z_ROOF + 0.15, Z_ROOF + 0.95, FZ1 - 0.05):
        seg_bar(rf, p0, p1, zr - 0.04, zr + 0.04, 0.05, MULL)                               # rails
emit("F_Roof_Fence", rf, Matrix.Identity(4), "FENCE_DETAIL", collide=False)

rx = WMB()
VENTS = ((-11.0, -350.0, 0.55), (-11.0, -362.0, 0.55), (-2.0, -350.5, 0.55),          # vent caps (u, v, height);
         (-7.0, -353.0, 0.45), (-7.0, -356.0, 0.70), (-7.5, -359.0, 0.95))               # last 3 on lidar spikes
for (cu, cv, vh) in VENTS:
    x, y = W(cu, cv)
    P = [(x + 0.18 * math.cos(2 * math.pi * k / 8), y + 0.18 * math.sin(2 * math.pi * k / 8)) for k in range(8)]
    for k in range(8):
        a, b = P[k], P[(k + 1) % 8]
        ang = 2 * math.pi * (k + 0.5) / 8
        rx.face([(a[0], a[1], Z_ROOF - 0.05), (b[0], b[1], Z_ROOF - 0.05), (b[0], b[1], Z_ROOF + vh),
                 (a[0], a[1], Z_ROOF + vh)], (math.cos(ang), math.sin(ang), 0), METAL)
    rx.face([(p[0], p[1], Z_ROOF + vh) for p in P], (0, 0, 1), METAL)
hx = (-9.5, -8.4, -347.5, -346.4)                                                               # roof hatch
P = [W(hx[0], hx[2]), W(hx[1], hx[2]), W(hx[1], hx[3]), W(hx[0], hx[3])]
for k in range(4):
    a, b = P[k], P[(k + 1) % 4]
    mx, my = (a[0] + b[0]) / 2 - sum(p[0] for p in P) / 4, (a[1] + b[1]) / 2 - sum(p[1] for p in P) / 4
    rx.face([(a[0], a[1], Z_ROOF - 0.05), (b[0], b[1], Z_ROOF - 0.05), (b[0], b[1], Z_ROOF + 0.45),
             (a[0], a[1], Z_ROOF + 0.45)], (mx, my, 0), METAL)
rx.face([(p[0], p[1], Z_ROOF + 0.45) for p in P], (0, 0, 1), METAL)
emit("F_Roof_Vents", rx, Matrix.Identity(4), "ROOFS", collide=False)


# ================================================================== high bay + deck faces (glass on the lidar line)
# Review 3: the deck blocks are inset CAV = 0.3 m behind their glazing (the glass stays on the lidar line), so glass
# never depth-fights the buff core. Fascias are flush with the glass (w -CAV..0) and close the cavity tops; the
# deck slab / bridge close it over the walkway. Review 10: glass runs down to 7.85 (DEM 7.98-8.03).
CAV = _g["CAV"]
Z_SLAB, U_BRIDGE, V_BR = _g["Z_SLAB"], _g["U_BRIDGE"], _g["V_BR"]
GZ = 7.85


def inset_obj(name, planes):
    o = bpy.data.objects[name]
    for vx in o.data.vertices:
        gu, gv = G(vx.co.x, vx.co.y)
        nu, nv = gu, gv
        for ax, val, dl in planes:
            if ax == "u" and abs(gu - val) < 0.02:
                nu = gu + dl
            if ax == "v" and abs(gv - val) < 0.02:
                nv = gv + dl
        vx.co.x, vx.co.y = W(nu, nv)
    o.data.update()


inset_obj("M_DeckS", [("u", U_DW, CAV)])
inset_obj("M_DeckM", [("u", U_DW, CAV), ("v", SLOT_S[0][1], -CAV)])
inset_obj("M_DeckN", [("u", U_DW, CAV), ("v", V_SLOT_N, CAV)])
inset_obj("M_DeckSlab", [("u", U_DW, CAV)])
inset_obj("M_DeckSE", [("v", -337.8, -CAV)])


def proud_glaze(w, a, b, za, zb, pitch=1.5, transoms=(), doors=(), fascia=None, caps=(False, False)):
    """Glazing on the wall line (w = 0) in front of a massing face inset by CAV; caps close the cavity ends."""
    glaze(w, a, b, za, zb, pitch=pitch, transoms=transoms, hole=False, gw=0.0, doors=doors, depth=0.12)
    if fascia:
        w.trim.box(a, b, -CAV, 0.0, fascia[0], fascia[1], MULL, "FTD")
    ztop = fascia[1] if fascia else zb
    if caps[0]:
        w.trim.rect_u(a, -CAV, 0.0, za, ztop, -1, MULL)
    if caps[1]:
        w.trim.rect_u(b, -CAV, 0.0, za, ztop, 1, MULL)


HB = Wall("W_HighBay", "W", U_DW, -343.6, -337.8, "FACADE_W")       # u 0 at v -337.8 (north) -> 5.8
proud_glaze(HB, 0.0, HB.L, GZ, Z_DS - 0.55, pitch=1.45, transoms=(11.6,), fascia=(Z_DS - 0.55, Z_DS), caps=(False, True))
# sectional overhead door to the Maker Court (BCJ photo: glazed panels in dark frames), review 10
HB.det.box(1.3, 1.45, 0.0, 0.20, GZ, 12.3, MULL, "FTLR")
HB.det.box(4.35, 4.5, 0.0, 0.20, GZ, 12.3, MULL, "FTLR")
HB.det.box(1.3, 4.5, 0.0, 0.20, 12.15, 12.3, MULL, "FTDLR")
for z in (8.75, 9.45, 10.15, 10.85, 11.55):
    HB.det.box(1.45, 4.35, 0.13, 0.17, z - 0.04, z + 0.04, MULL, "FTD")
for u in (2.25, 3.05, 3.65):
    HB.det.box(u - 0.03, u + 0.03, 0.13, 0.17, GZ, 12.15, MULL, "FLR")
HB.finish()
DM = Wall("W_DeckMid", "W", U_DW, -337.8, SLOT_S[0][1], "FACADE_W")
proud_glaze(DM, 0.0, DM.L, GZ, Z_DM - 0.55, pitch=1.4, transoms=(11.6,), fascia=(Z_DM - 0.55, Z_DM))
DM.finish()
DN = Wall("W_DeckNorth", "W", U_DW, V_SLOT_N, V_DN_N, "FACADE_W")  # u 0 at v -329.85 -> -333.8
proud_glaze(DN, 0.0, DN.L, GZ, Z_DM - 0.55, pitch=1.3, transoms=(11.6,), doors=((1.2, 3.0, 10.6),),
            fascia=(Z_DM - 0.55, Z_DM), caps=(True, False))
DN.finish()
# review 2: both sides of the walkway are glazed (north deck block, and the high bay's walkway face, BCJ: visitors on
# the "elevated outdoor bridge" see into the high bay). Glass 11.5 -> 14.4 (the slab / bridge underside).
SL = Wall("S_WalkGlass", "S", V_SLOT_N, U_DW, U_DM_E, "FACADE_S")   # u 0 at G u -14.5
proud_glaze(SL, 0.0, SL.L, Z_WALK, Z_SLAB, pitch=1.5, caps=(False, True))
SL.trim.box(0.0, U_BRIDGE - U_DW, -CAV, 0.0, Z_SLAB, Z_DM, MULL, "FTD")      # fascia west of the bridge
SL.finish()
SN = Wall("N_WalkGlass", "N", SLOT_S[0][1], U_DW, U_DM_E, "FACADE_N")  # u 0 at G u 0.3 (east end)
proud_glaze(SN, 0.0, SN.L, Z_WALK, Z_SLAB, pitch=1.5, caps=(True, False))
SN.finish()
# north face of the high bay over the walkway landing (v -337.8, u 0.3 -> 6.5)
HN = Wall("N_HighBay", "N", -337.8, U_DM_E, U_DE, "FACADE_N")
proud_glaze(HN, 0.0, HN.L, Z_WALK, Z_DS - 0.45, pitch=1.55, doors=((2.2, 4.0, 13.8),), fascia=(Z_DS - 0.45, Z_DS),
            caps=(True, False))
HN.finish()

# shrubs in the deck planter on the DSM spikes inside the rim (review 5): low octahedral blobs, no collision
sh = WMB()
for (cu, cv, top, r) in ((-8.0, -341.0, 15.6, 0.55), (-7.0, -342.0, 15.8, 0.6), (-6.0, -342.9, 16.0, 0.6),
                         (-10.5, -340.0, 15.4, 0.45), (-3.5, -340.5, 15.4, 0.45)):
    x, y = W(cu, cv)
    zb, zm = _g["PLANTER"][4] - 0.05, (_g["PLANTER"][4] + top) / 2
    ring = [(x + r * math.cos(2 * math.pi * k / 6), y + r * math.sin(2 * math.pi * k / 6), zm) for k in range(6)]
    for k in range(6):
        a_, b_ = ring[k], ring[(k + 1) % 6]
        mx, my = (a_[0] + b_[0]) / 2 - x, (a_[1] + b_[1]) / 2 - y
        sh.face([a_, b_, (x, y, top)], (mx, my, 0.6), "MAT_GreenRoof")
        sh.face([b_, a_, (x, y, zb)], (mx, my, -0.6), "MAT_GreenRoof")
emit("F_Deck_Shrubs", sh, Matrix.Identity(4), "PLANT_DETAIL", collide=False)

# cover strip over the 0.2 m gap between the main block's north wall and the high-bay deck (+ the skin depth)
cs = WMB()
P = [W(U_DW, V_N), W(U_DE, V_N), W(U_DE, V_N + 0.2), W(U_DW, V_N + 0.2)]
cs.face([(p[0], p[1], Z_DS) for p in P], (0, 0, 1), PAVE)
emit("F_Deck_GapCover", cs, Matrix.Identity(4), "ROOFS")

# ================================================================== guardrails (glass on the decks, steel on the ramp)
rl = WMB()


def rail(p0, p1, za, zb=None, h=1.07, glass=True):
    """Guard along G points p0 -> p1 from deck level za (zb at p1 for a stair): glass panes between posts (none behind
    a post, so nothing depth-fights), dark cap rail and posts."""
    zb = za if zb is None else zb
    (u0, v0), (u1, v1) = p0, p1
    a, b = W(u0, v0), W(u1, v1)
    du, dv = u1 - u0, v1 - v0
    ln = math.hypot(du, dv)
    nx, ny = W(-dv / ln, du / ln)
    nposts = max(1, round(ln / 1.5))
    if glass:
        gap = 0.04 / ln
        for i in range(nposts):
            f0, f1 = i / nposts + gap, (i + 1) / nposts - gap
            q0 = (a[0] + (b[0] - a[0]) * f0, a[1] + (b[1] - a[1]) * f0, za + (zb - za) * f0)
            q1 = (a[0] + (b[0] - a[0]) * f1, a[1] + (b[1] - a[1]) * f1, za + (zb - za) * f1)
            rl.face([(q0[0], q0[1], q0[2] + 0.08), (q1[0], q1[1], q1[2] + 0.08), (q1[0], q1[1], q1[2] + h - 0.06),
                     (q0[0], q0[1], q0[2] + h - 0.06)], (nx, ny, 0), RAILG)
    # cap rail as a sloped bar
    t = 0.05
    P = [(a[0] + t * nx, a[1] + t * ny, za + h - 0.06), (b[0] + t * nx, b[1] + t * ny, zb + h - 0.06),
         (b[0] - t * nx, b[1] - t * ny, zb + h - 0.06), (a[0] - t * nx, a[1] - t * ny, za + h - 0.06)]
    Q = [(p[0], p[1], p[2] + 0.06) for p in P]
    rl.face(Q, (0, 0, 1), MULL)
    rl.face([P[0], P[1], Q[1], Q[0]], (nx, ny, 0), MULL)
    rl.face([P[3], P[2], Q[2], Q[3]], (-nx, -ny, 0), MULL)
    for i in range(nposts + 1):
        f = i / nposts
        cu, cv = u0 + du * f, v0 + dv * f
        zc = za + (zb - za) * f
        seg_bar(rl, (cu - du / ln * 0.025, cv - dv / ln * 0.025), (cu + du / ln * 0.025, cv + dv / ln * 0.025),
                zc, zc + h - 0.06, 0.05, MULL)


(su0, sv0), (su1, sv1) = SLOT_S
(eu0, ev0), (eu1, ev1) = _g["DECK_EDGE"]
rail((U_DW + 0.1, -343.5), (U_DW + 0.1, -337.8), Z_DS)                 # high-bay deck, west edge
rail((U_DW + 0.1, -337.8), (U_DW + 0.1, sv0 - 0.05), Z_DM)              # deck strip, west edge
rail((U_DW + 0.1, V_SLOT_N + 0.05), (U_DW + 0.1, V_DN_N + 0.1), Z_DM)   # north deck, west edge
rail((U_DW + 0.1, ev0 - 0.1), (U_BRIDGE, V_BR - 0.1), Z_DM)            # open slot, south side (slanted deck edge)
rail((U_BRIDGE + 0.1, V_BR - 0.1), (U_BRIDGE + 0.1, V_SLOT_N + 0.1), Z_DM)   # bridge, west edge over the slot
rail((U_DW + 0.1, V_SLOT_N + 0.1), (U_BRIDGE + 0.1, V_SLOT_N + 0.1), Z_DM)  # open slot, north side
rail((U_DM_E - 0.1, -337.8), (U_DM_E - 0.1, V_DN_N + 0.1), Z_DM)       # deck strip, bridge, north deck: east edge
rail((U_DM_E, -337.9), (U_DE - 0.1, -337.9), Z_DS)                      # high-bay deck over the landing
rail((U_DE - 0.1, -343.5), (U_DE - 0.1, -337.9), Z_DS)                  # high-bay deck, east edge (Porter gap)
wu0, wu1, wv0, wv1 = WALK_E
rail((wu1 - 0.1, wv0), (wu1 - 0.1, wv1), Z_WALK)                        # walkway landing, east edge
rail((wu0, wv1 - 0.1), (wu1, wv1 - 0.1), Z_WALK)                        # walkway landing over the stair well
# court stair handrails, both sides (review 1), along the tread nosings
stu0, stu1, stv0, stv1, stz0, stz1, stn = _g["STAIR"]
rise, run = (stz1 - stz0) / stn, (stu1 - stu0) / stn
rail((stu0 + 0.15, stv0 + 0.1), (stu1 - run, stv0 + 0.1), stz0 + rise, stz1, h=1.0, glass=False)
rail((stu0 + 0.15, stv1 - 0.1), (stu1 - run, stv1 - 0.1), stz0 + rise, stz1, h=1.0, glass=False)
emit("F_Rails", rl, Matrix.Identity(4), "RAIL_DETAIL", collide=False)

# ------------------------------------------------------------------ report + save
for o in bpy.data.collections[PFX + "MASSING"].objects:      # M_Main was inset above: re-project its UVs
    box_uv(o.data)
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
bpy.ops.wm.save_mainfile()

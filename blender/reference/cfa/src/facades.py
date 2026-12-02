"""College of Fine Arts PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/cfa.blend \
        --python blender/reference/cfa/src/facades.py

Rebuilds CFA > CFA_FACADE_{NORTH,SOUTH,EAST,WEST}, CFA_ROOFS, CFA_TRIM_DETAIL, re-applies the massing edits below
(idempotent: every edited massing object is rebuilt from the massing.py constants) and saves the .blend. The block
list is read from massing.py itself. Plan numbers are in the campus grid G (TH = -15.04), as in massing.py:
u runs ESE from the Mall front (-u) to the Kraus Campo back (+u); v runs NNE from the Hunt side (-v) to the lot (+v).

Evidence (viewed only, never saved; see NOTES.md "Facades"): Street View Oct 2015 / Jul 2015 / Nov 2017 on the Mall,
Jun 2013 from the north (Fine Arts) parking lot and from the Hunt/Posner garden on the south, plus the massing pass's
Google 3D obliques.
  - Mall front: five deep round-arched niches (semicircular apses with half domes, carved Gothic-style colonnettes,
    canopies and statues on a curved stone base; the middle one is the entrance with dark doors and a carved panel),
    moulded brick archivolts running down to the base, a carved frieze with panels over the arches, a cornice + parapet.
    Pavilion fronts: granite base, three recessed blind brick panels (diamond bond) with small carved-surround windows
    above, a belt, then pilasters framing a central pair of tall stacked windows, a heavy modillioned cornice.
  - North / south end elevations: 6 bays; granite base storey (green-framed windows, a door on the north), tall 3-light
    windows, a mezzanine of paired small lights, an ornamented frieze belt, two-storey stacked window units with a carved
    spandrel, heavy cornice with modillions. The south has its entrance at first-floor level up a short stair.
  - Walls cream-buff brick, trim cream terra cotta / cast stone; base course grey granite; roofs pale grey-green metal.

Massing edits:
  - EAVES. The lidar wall lines are cornice edges. On the outer sides of the pavilions (Mall, ends, back) and the back
    range's Kraus Campo side the wall moves in OVH = 0.9 m under a cap that keeps the full lidar roof (stone fascia
    43.1 -> eave ~44.1, stone soffit). Courtyard sides (above the central block roof) keep the lidar line + a cornice band.
  - CENTRAL BLOCK. Its Mall wall sits 0.6 m inside the lidar cornice line (U_WALL_CB). The front 1.6 m becomes the
    arcade wall `M_CentralArcade` (in CFA_MASSING so the shadow proxy keeps it) with the five arched niche openings; the
    body starts behind it; the front strip and parapet become the cornice cap from Z_CB_SOFF.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/cfa"
PARENT = "CFA"

# ------------------------------------------------------------------ massing constants (read from massing.py)
_src = (HERE / "src/massing.py").read_text(encoding="utf-8")
NS = {"math": math, "np": np}
exec(_src[_src.index("\nTH = "):_src.index("\nMATS = {")], NS)
TH, W, ROOF_LIFT, BLOCKS, ZBOT = NS["TH"], NS["W"], NS["ROOF_LIFT"], NS["BLOCKS"], NS["ZBOT"]
C_, S_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(x, y):
    return (x * C_ + y * S_, -x * S_ + y * C_)


_ref = json.load(open(HERE / "ref.json"))
_dem = _ref["dem"]


def gz(x, y):
    i = int(round((x - _dem["x0"]) / _dem["cell"]))
    j = int(round((y - _dem["y0"]) / _dem["cell"]))
    i = min(max(i, 0), _dem["nx"] - 1)
    j = min(max(j, 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


def gzu(u, v):
    return gz(*W(u, v))


def ground_min(u0, u1, v0, v1, buf=1.5):           # same as massing.py (block bottoms)
    best = None
    for a in np.linspace(u0 - buf, u1 + buf, 12):
        for b in np.linspace(v0 - buf, v1 + buf, 12):
            z = gzu(a, b)
            best = z if best is None else min(best, z)
    return best


# ------------------------------------------------------------------ blocks
class Blk:
    def __init__(s, name, rect, planes, wm, rm):
        u0, u1, v0, v1 = rect
        s.name, s.wm, s.rm = name, wm, rm
        s.r = (min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1))
        s.br = s.r                                   # body rect (walls)
        s.P = []
        for (z0, b, c, ur, vr) in planes:
            if abs(b) > 0.2 or abs(c) > 0.2:
                z0 += ROOF_LIFT
            s.P.append((z0 - b * ur - c * vr, b, c))
        s.pitched = any(abs(b) > 0.2 or abs(c) > 0.2 for _, b, c in s.P)
        s.zbot = ZBOT.get(name, ground_min(*s.r) - 1.0)

    def h(s, u, v):
        return min(a + b * u + c * v for a, b, c in s.P)

    def top_plane(s, u, v):
        return min(range(len(s.P)), key=lambda i: s.P[i][0] + s.P[i][1] * u + s.P[i][2] * v)

    def has(s, u, v, tol=0.0):
        u0, u1, v0, v1 = s.r
        return u0 - tol <= u <= u1 + tol and v0 - tol <= v <= v1 + tol

    def has_body(s, u, v):
        u0, u1, v0, v1 = s.br
        return u0 <= u <= u1 and v0 <= v <= v1


BL = [Blk(*b) for b in BLOCKS]
BY = {b.name: b for b in BL}

# ------------------------------------------------------------------ key levels (z = NAVD88 - 272)
OVH = 0.9                    # main cornice overhang (pavilions, back range)
Z_SOFF = 43.1                # main cornice soffit (eaves 44.0-44.2 -> ~1 m stone fascia)
U_WALL_CB = 291.45           # central block Mall wall (lidar cornice line 290.85 - 0.6 m overhang)
U_BLOCK = 291.15             # central cornice blocking course (parapet front), set back behind the corona (review)
ARC_D = 1.6                  # arcade wall depth (= niche depth + 0.1)
U_ARC_BACK = U_WALL_CB + ARC_D
Z_CB_SOFF = 32.9             # central block cornice soffit
T_TERR = 22.95               # Mall terrace (DEM: 22.9-23.0 from u ~284 to the wall)
Z_FLOOR = 23.3               # first floor (south entrance sill)
Z_GRANITE = 24.1             # top of the grey granite base course, all round
BELT = (32.6, 33.6)          # ornamented frieze belt on the pavilions / back (central block cornice line)
FRIEZE_TOP = (42.5, Z_SOFF)  # frieze band under the main cornice
HI_WALL = 42.4               # highest window head + lintel under the main frieze

# window rows on the plain elevations (absolute sill z, light height, module)
ROW_BASE = (20.0, 3.2, "w3g")    # granite base storey (north lot, NE corner only: the ground is higher elsewhere)
ROW_2 = (25.0, 3.9, "w3")        # first floor: tall 3-light windows
ROW_M = (30.8, 1.4, "pair")      # mezzanine: paired small lights
ROW_45 = (34.6, 7.2, "tall2")    # second + third floor: stacked unit with a carved spandrel
# back range courtyard face (review, Oct 2015 h 80): tall 2-light units, an ornamented band at 39.5-40.5, then squat
# attic pairs under a modillioned cornice
ROWS_ATTIC = [(34.6, 4.4, "tall2n"), (40.95, 1.3, "pair")]


# ------------------------------------------------------------------ materials (shared vocabulary)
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


mat("MAT_BuffBrick", (0.80, 0.72, 0.56), 0.85)          # cream-buff Hornbostel brick (same as Baker)
mat("MAT_CastStone", (0.80, 0.77, 0.69), 0.85)          # cream terra cotta / stone trim, cornices, niche apses
mat("MAT_StoneCarved", (0.70, 0.68, 0.62), 0.9)         # carved panels, sculpture, colonnettes, spandrels
mat("MAT_TerraCottaBand", (0.70, 0.64, 0.53), 0.8)      # ornamented frieze belts, diamond-bond blind panels
mat("MAT_StonePanelGrey", (0.66, 0.64, 0.60), 0.85)     # grey granite base course
mat("MAT_MetalRoof", (0.60, 0.61, 0.58), 0.55, 0.3)     # pale grey-green standing-seam roofs
mat("MAT_RoofMembrane", (0.45, 0.45, 0.44), 0.9)        # central block flat roof
mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)
mat("MAT_SkylightGlass", (0.78, 0.82, 0.85), 0.1, 0.1, cull=False)
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)    # dark green sashes (Street View, north base storey)
mat("MAT_DarkBronze", (0.12, 0.10, 0.08), 0.45, 0.6)    # main entrance doors
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.9)            # steps
mat("MAT_RailSteel", (0.16, 0.17, 0.18), 0.5, 0.6)


# ------------------------------------------------------------------ mesh builder (local (u, w, z), w outward)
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

    def box(s, u0, u1, w0, w1, z0, z1, m, sides="FBTDLR"):
        if "F" in sides: s.rect_w(u0, u1, z0, z1, w1, 1, m)
        if "B" in sides: s.rect_w(u0, u1, z0, z1, w0, -1, m)
        if "T" in sides: s.rect_z(u0, u1, w0, w1, z1, 1, m)
        if "D" in sides: s.rect_z(u0, u1, w0, w1, z0, -1, m)
        if "L" in sides: s.face([(u0, w0, z0), (u0, w1, z0), (u0, w1, z1), (u0, w0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(u1, w0, z0), (u1, w1, z0), (u1, w1, z1), (u1, w0, z1)], (1, 0, 0), m)

    def prism(s, pts, z0, z1, m, top=True, bottom=False, nrm_out=None):
        """vertical prism over the closed (u, w) polygon pts (CCW or CW), sides facing away from its centroid."""
        cu = sum(p[0] for p in pts) / len(pts)
        cw = sum(p[1] for p in pts) / len(pts)
        n = len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            s.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)],
                   ((a[0] + b[0]) / 2 - cu, (a[1] + b[1]) / 2 - cw, 0), m)
        if top:
            s.face([(p[0], p[1], z1) for p in pts], (0, 0, 1), m)
        if bottom:
            s.face([(p[0], p[1], z0) for p in pts], (0, 0, -1), m)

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
        box_uv(me)
        me.update()
        return me


def box_uv(me):
    """Box-projected UVs, 1 unit = 1 m, in the mesh's local frame."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def G3(u, v, z):
    return Vector((*W(u, v), z))


def XYZ(x, y, z):
    return Vector((x, y, z))


def arc_pts(cu, cz, r, a0, a1, n):
    return [(cu + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


# ------------------------------------------------------------------ collections
KEYS = {"S": "CFA_FACADE_SOUTH", "N": "CFA_FACADE_NORTH", "E": "CFA_FACADE_EAST", "W": "CFA_FACADE_WEST",
        "ROOFS": "CFA_ROOFS", "DETAIL": "CFA_TRIM_DETAIL"}
COLLS = {}


def coll(key):
    name = KEYS[key]
    if name not in COLLS:
        c = bpy.data.collections.get(name)
        if c is None:
            c = bpy.data.collections.new(name)
            bpy.data.collections[PARENT].children.link(c)
        COLLS[name] = c
    return COLLS[name]


def clear_colls():
    for name in KEYS.values():
        c = bpy.data.collections.get(name)
        if c is not None:
            for o in list(c.objects):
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


def place(name, me, M, u, w, z, key, count=1, pitch=0.0, collide=False):
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    ob.matrix_world = M @ Matrix.Translation(V(u, w, z))
    if count > 1:
        md = ob.modifiers.new("Array", "ARRAY")
        md.use_relative_offset = False
        md.use_constant_offset = True
        md.constant_offset_displace = (pitch, 0, 0)
        md.count = count
    if not collide:
        ob["cm_collide"] = 0
    return ob


# ------------------------------------------------------------------ convex solids (as massing.py)
def convex_into(bm, H):
    """Add the convex solid {n . (u, v, z) <= d for (n, d) in H} to bm (world coords); returns its faces."""
    N = np.array([h[0] for h in H], float)
    D = np.array([h[1] for h in H], float)
    pts = []
    n = len(H)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                A = N[[i, j, k]]
                if abs(np.linalg.det(A)) < 1e-9:
                    continue
                p = np.linalg.solve(A, D[[i, j, k]])
                if np.all(N @ p <= D + 1e-6) and not any(np.linalg.norm(p - q) < 1e-4 for q in pts):
                    pts.append(p)
    if len(pts) < 4:
        return []
    tmp = bmesh.new()
    vs = [tmp.verts.new((*W(p[0], p[1]), p[2])) for p in pts]
    bmesh.ops.convex_hull(tmp, input=vs)
    bmesh.ops.dissolve_limit(tmp, angle_limit=math.radians(0.5), verts=tmp.verts, edges=tmp.edges)
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    me = bpy.data.meshes.new("_tmp")
    tmp.to_mesh(me)
    tmp.free()
    n0 = len(bm.faces)
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    bm.faces.ensure_lookup_table()
    return list(bm.faces)[n0:]


def rect_H(r, zb, zt=None):
    u0, u1, v0, v1 = r
    H = [((-1, 0, 0), -u0), ((1, 0, 0), u1), ((0, -1, 0), -v0), ((0, 1, 0), v1), ((0, 0, -1), -zb)]
    if zt is not None:
        H.append(((0, 0, 1), zt))
    return H


def plane_H(P):
    return [((-b, -c, 1.0), a) for a, b, c in P]


def set_mesh(obj_name, bm, mats):
    o = bpy.data.objects[obj_name]
    me = bpy.data.meshes.new(obj_name)
    bm.to_mesh(me)
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    old = o.data
    o.data = me
    o.matrix_world = Matrix.Identity(4)
    if old.users == 0:
        bpy.data.meshes.remove(old)
    me.name = obj_name
    box_uv(me)
    return me


# ------------------------------------------------------------------ sides / wall frames
SIDES = "SENW"
NRM = {"S": (0, -1), "N": (0, 1), "E": (1, 0), "W": (-1, 0)}


def side_line(r, side):
    """(p0, p1) in G, left -> right seen from outside (outward normal on the right of the walk)."""
    u0, u1, v0, v1 = r
    return {"N": ((u1, v1), (u0, v1)), "S": ((u0, v0), (u1, v0)),
            "E": ((u1, v0), (u1, v1)), "W": ((u0, v1), (u0, v0))}[side]


class Frame:
    """Wall-local frame on side `side` of G rect r: u along the wall (0..L), w outward, z = world Z."""

    def __init__(s, r, side):
        (a0, a1), (b0, b1) = side_line(r, side)
        s.side = side
        s.g0 = (a0, a1)
        s.L = math.hypot(b0 - a0, b1 - a1)
        s.t = ((b0 - a0) / s.L, (b1 - a1) / s.L)
        s.n = NRM[side]
        a = Vector((*W(a0, a1), 0))
        b = Vector((*W(b0, b1), 0))
        t = (b - a) / (b - a).length
        n = Vector((t.y, -t.x, 0))
        s.M = Matrix(((t.x, -n.x, 0, a.x), (t.y, -n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1)))

    def g(s, u, w=0.0):
        return (s.g0[0] + s.t[0] * u + s.n[0] * w, s.g0[1] + s.t[1] * u + s.n[1] * w)

    def world(s, u, w=0.0, z=0.0):
        return s.M @ V(u, w, z)


# ================================================================== build
clear_colls()
REPORT = {}

# ---- 1. massing edits: eave caps over inset walls (pavilions, back range)
INSET = {"M_NorthPavilion": "WNE", "M_SouthPavilion": "WSE", "M_BackRange": "E"}
# (review hygiene) the back range's wall body stops at the pavilions' courtyard walls, so its east wall no longer
# duplicates theirs; b.br keeps the full span because cover() uses it for the pavilions' courtyard faces
BODY_V = {"M_BackRange": (NS["V_SP_IN"], NS["V_NP_IN"])}
for name, sides in INSET.items():
    b = BY[name]
    u0, u1, v0, v1 = b.r
    b.br = (u0 + (OVH if "W" in sides else 0), u1 - (OVH if "E" in sides else 0),
            v0 + (OVH if "S" in sides else 0), v1 - (OVH if "N" in sides else 0))
    mr = (b.br[0], b.br[1], *BODY_V[name]) if name in BODY_V else b.br
    bm = bmesh.new()
    convex_into(bm, rect_H(mr, b.zbot, Z_SOFF) + plane_H(b.P))
    cap = set(convex_into(bm, rect_H(b.r, Z_SOFF) + plane_H(b.P)))
    for f in bm.faces:
        nz = f.normal.z
        f.material_index = 1 if nz > 0.3 else (2 if f in cap else 0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    set_mesh(name, bm, ["MAT_BuffBrick", "MAT_MetalRoof", "MAT_CastStone"])
    bm.free()

# ---- 2. central block: body behind the arcade wall; front strip + parapet become the cornice cap
CB = BY["M_CentralBlock"]
CB.br = (U_ARC_BACK, CB.r[1], CB.r[2], CB.r[3])
bm = bmesh.new()
for f in convex_into(bm, rect_H(CB.br, CB.zbot) + plane_H(CB.P)):
    f.material_index = 1 if f.normal.z > 0.3 else 0
set_mesh("M_CentralBlock", bm, ["MAT_BuffBrick", "MAT_RoofMembrane"])
bm.free()
# (review) the parapet is the cornice's blocking course, set back to U_BLOCK behind a detail corona on the lidar line;
# the strip starts behind the parapet so their fronts no longer overlap
for nm, top_m, ua in (("M_CentralFrontStrip", "MAT_RoofMembrane", BY["M_CentralParapet"].r[1]),
                      ("M_CentralParapet", "MAT_CastStone", U_BLOCK)):
    b = BY[nm]
    b.zbot = Z_CB_SOFF
    b.r = b.br = (ua, b.r[1], b.r[2], b.r[3])
    bm = bmesh.new()
    for f in convex_into(bm, rect_H(b.r, Z_CB_SOFF) + plane_H(b.P)):
        f.material_index = 1 if f.normal.z > 0.3 else 0
    set_mesh(nm, bm, ["MAT_CastStone", top_m])
    bm.free()
# the attic band's pale coping: stone, not metal; its back face (coplanar with the strip's back) stone as well
_at = bpy.data.objects["M_CentralAttic"].data
for i, m in enumerate(_at.materials):
    if m is not None and m.name == "MAT_MetalRoof":
        _at.materials[i] = bpy.data.materials["MAT_CastStone"]
_ci = [m.name for m in _at.materials].index("MAT_CastStone")
_ud = Vector((C_, S_, 0))
for p in _at.polygons:
    if p.normal.dot(_ud) > 0.9:
        p.material_index = _ci

# ---- 3. glazing on the massing roof features: lantern sides, the two ridged skylights
for nm in ("M_Lantern", "M_SkylightS", "M_SkylightN"):
    me = bpy.data.objects[nm].data
    names = [m.name for m in me.materials]
    if "MAT_SkylightGlass" not in names:
        me.materials.append(bpy.data.materials["MAT_SkylightGlass"])
        names.append("MAT_SkylightGlass")
    gi = names.index("MAT_SkylightGlass")
    for p in me.polygons:
        if p.normal.z > 0.3 and (nm != "M_Lantern" or p.normal.z < 0.98):
            p.material_index = gi
for o in bpy.data.collections["CFA_MASSING"].objects:
    box_uv(o.data)

# ---- 4. the arcade wall with its five arched openings (CFA_MASSING: lidar volume, shadow + collider source)
ARC_R = 2.5                                   # niche half-width (5.0 m openings, Street View Oct 2015)
ARC_P = 6.75                                  # niche pitch
ZS = T_TERR + 4.9                             # spring line (crown T + 7.4 ~ 30.35)
FB = Z_GRANITE                                # bench niches: floor on the curved stone base
ARC_N = 12
afr = Frame((U_WALL_CB, U_ARC_BACK, CB.r[2], CB.r[3]), "W")    # u 0 at the north end (v -292.3)
AL = afr.L
ARCS = [AL / 2 + k * ARC_P for k in (-2, -1, 0, 1, 2)]
ENTR = 2                                       # the middle niche is the entrance
zb_arc = CB.zbot


def pieces(excl, L):
    out = [(0.0, L)]
    for g0, g1 in excl:
        nxt = []
        for a, c in out:
            if g1 <= a or g0 >= c:
                nxt.append((a, c))
                continue
            if g0 > a:
                nxt.append((a, g0))
            if g1 < c:
                nxt.append((g1, c))
        out = nxt
    return [(a, c) for a, c in out if c - a > 1e-3]


old = bpy.data.objects.get("M_CentralArcade")
if old is not None:
    om = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    if om is not None and om.users == 0:
        bpy.data.meshes.remove(om)
am = MB()
BR_ = "MAT_BuffBrick"
am.rect_w(0, AL, zb_arc, T_TERR, 0, 1, BR_)
# (review: every niche is open to the terrace down to the paving, the bench sits inside the apse)
for a, c in pieces([(x - ARC_R, x + ARC_R) for x in ARCS], AL):
    am.rect_w(a, c, T_TERR, FB, 0, 1, BR_)
    am.rect_w(a, c, FB, ZS, 0, 1, BR_)
    am.rect_w(a, c, ZS, Z_CB_SOFF, 0, 1, BR_)
for x in ARCS:
    pts = arc_pts(x, ZS, ARC_R, math.pi, 0, ARC_N)
    for i in range(ARC_N):
        (p0, q0), (p1, q1) = pts[i], pts[i + 1]
        am.face([(p0, 0, q0), (p1, 0, q1), (p1, 0, Z_CB_SOFF), (p0, 0, Z_CB_SOFF)], (0, 1, 0), BR_)
for uu in (0.0, AL):
    am.face([(uu, -ARC_D, zb_arc), (uu, 0, zb_arc), (uu, 0, Z_CB_SOFF), (uu, -ARC_D, Z_CB_SOFF)],
            (-1 if uu == 0 else 1, 0, 0), BR_)
ao = bpy.data.objects.new("M_CentralArcade", am.mesh("M_CentralArcade"))
bpy.data.collections["CFA_MASSING"].objects.link(ao)
ao.matrix_world = afr.M

# ---- 5. niches: semi-elliptic apse (half-width ARC_R, depth NICHE_D) + quarter-ellipsoid half dome.
#      Review fixes (REVIEW.md defects 1, 2, 7): every niche floor is the terrace. N1/N2/N4/N5 have a low concave bench
#      inside the apse (seat T + 0.48, 0.06 m lip) under a plain cast-stone dado up to ZD = T + 1.5, capped by a shallow
#      ledge. Each niche has its own programme (Street View Oct 2015 h 95 / 80, Jun 2013 h 165, Jul 2015 inside N1):
#        N1 Gothic: colonnettes, a canopy band, three figures on pedestals;
#        N2 classical aedicule: four columns on pedestals, entablatures, a fluted shell half dome;
#        N3 entrance: coffered half dome, a column each side, glazed bronze double doors under a tall transom;
#        N4 a carved screen of arcading (3 x 2 arched panels with relief figures);
#        N5 a flatter carved screen of rectangular panels (2 x 3).
NICHE_D = ARC_D - 0.1
NT, NPH = 10, 4
Z_SEAT = T_TERR + 0.48
ZD = T_TERR + 1.5
nm_ = MB()
dm = MB()                                      # carved decoration (DETAIL)
BZ = "MAT_DarkBronze"
SC = "MAT_StoneCarved"
CS = "MAT_CastStone"


def apse_pt(c, t, ph=0.0, zs=ZS):
    return (c + ARC_R * math.cos(t) * math.cos(ph), -NICHE_D * math.sin(t) * math.cos(ph), zs + ARC_R * math.sin(ph))


def apse_off(c, t, d):
    """plan point on the apse curve at angle t, d m in from the back wall (d < 0: behind it)."""
    return (c + (ARC_R - d) * math.cos(t), -(NICHE_D - d) * math.sin(t))


def hexprism(mb, cu, cw, r0, r1, z0, z1, m, n=6):
    b = [(cu + r0 * math.cos(2 * math.pi * i / n), cw + r0 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    t = [(cu + r1 * math.cos(2 * math.pi * i / n), cw + r1 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        mb.face([(b[i][0], b[i][1], z0), (b[j][0], b[j][1], z0), (t[j][0], t[j][1], z1), (t[i][0], t[i][1], z1)],
                ((b[i][0] + b[j][0]) / 2 - cu, (b[i][1] + b[j][1]) / 2 - cw, 0), m)
    mb.face([(p[0], p[1], z1) for p in t], (0, 0, 1), m)


def band(mb, c, d0, d1, z0, z1, m, faces="F", ends=False, t0=0.0, t1=math.pi, n=NT):
    """curved band following the apse, between d0 (back) and d1 (front) in from the wall, z0..z1."""
    ts_ = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
    for i in range(n):
        a0, b0 = apse_off(c, ts_[i], d0), apse_off(c, ts_[i + 1], d0)
        a1, b1 = apse_off(c, ts_[i], d1), apse_off(c, ts_[i + 1], d1)
        mid = ((a1[0] + b1[0]) / 2, (a1[1] + b1[1]) / 2)
        if "F" in faces:
            mb.face([(a1[0], a1[1], z0), (b1[0], b1[1], z0), (b1[0], b1[1], z1), (a1[0], a1[1], z1)],
                    (c - mid[0], -mid[1], 0), m)
        for f_, z_, sg in (("T", z1, 1), ("D", z0, -1)):
            if f_ in faces:
                mb.face([(a0[0], a0[1], z_), (b0[0], b0[1], z_), (b1[0], b1[1], z_), (a1[0], a1[1], z_)], (0, 0, sg), m)
    if ends:
        for t, sg in ((t0, 1), (t1, -1)):
            p0, p1 = apse_off(c, t, d0), apse_off(c, t, d1)
            mb.face([(p0[0], p0[1], z0), (p1[0], p1[1], z0), (p1[0], p1[1], z1), (p0[0], p0[1], z1)],
                    (sg * ARC_R * math.sin(t), sg * NICHE_D * math.cos(t), 0), m)


def shell_pt(c, a, ph):
    """point of the half dome in 'shell' angles: a = 0..pi round the front arch, ph = 0 (arch) .. pi/2 (back pole)."""
    return Vector((c + ARC_R * math.cos(ph) * math.cos(a), -NICHE_D * math.sin(ph), ZS + ARC_R * math.cos(ph) * math.sin(a)))


def dome_in(c, p):
    return Vector((-(p.x - c) / ARC_R ** 2, -p.y / NICHE_D ** 2, -(p.z - ZS) / ARC_R ** 2)).normalized()


def ribline(mb, c, P, wd, h, m):
    """raised rib of width wd, h proud of the ideal dome, along the polyline P (local (u, w, z) Vectors)."""
    Nn = [dome_in(c, p) for p in P]
    for i in range(len(P) - 1):
        p0, p1, n0, n1 = P[i], P[i + 1], Nn[i], Nn[i + 1]
        nn = (n0 + n1).normalized()
        s = (p1 - p0).cross(nn).normalized() * (wd / 2)
        a0, a1, b0, b1 = p0 - s, p1 - s, p0 + s, p1 + s
        mb.face([a0, a1, a1 + n1 * h, a0 + n0 * h], tuple(-s), m)
        mb.face([b0, b1, b1 + n1 * h, b0 + n0 * h], tuple(s), m)
        mb.face([a0 + n0 * h, a1 + n1 * h, b1 + n1 * h, b0 + n0 * h], tuple(nn), m)


RIB_PH = [math.radians(x) for x in (85, 60, 30, 0)]


def screen(c, t_list, zb, zt, m=SC, d=0.15):
    """flat carved slab facets on the chords of the apse curve d m in from the wall; returns the facet frames."""
    P = [apse_off(c, t, d) for t in t_list]
    Q = [apse_off(c, t, -0.15) for t in t_list]
    out = []
    for i in range(len(P) - 1):
        A, B = Vector((P[i][0], P[i][1], 0)), Vector((P[i + 1][0], P[i + 1][1], 0))
        L = (B - A).length
        T = (B - A) / L
        N = Vector((T.y, -T.x, 0))
        if N.dot(Vector((c, 0, 0)) - (A + B) / 2) < 0:
            N = -N
        dm.face([(A.x, A.y, zb), (B.x, B.y, zb), (B.x, B.y, zt), (A.x, A.y, zt)], tuple(N), m)
        dm.face([(P[i][0], P[i][1], zt), (P[i + 1][0], P[i + 1][1], zt), (Q[i + 1][0], Q[i + 1][1], zt),
                 (Q[i][0], Q[i][1], zt)], (0, 0, 1), m)
        out.append((A, T, N, L))
    for t, sg in ((t_list[0], 1), (t_list[-1], -1)):
        p0, p1 = apse_off(c, t, -0.15), apse_off(c, t, d)
        dm.face([(p0[0], p0[1], zb), (p1[0], p1[1], zb), (p1[0], p1[1], zt), (p0[0], p0[1], zt)],
                (sg * ARC_R * math.sin(t), sg * NICHE_D * math.cos(t), 0), m)
    return out


def fpt(F, s, z, dd):
    A, T, N, _ = F
    return (A.x + T.x * s + N.x * dd, A.y + T.y * s + N.y * dd, z)


def fbox(F, s0, s1, z0, z1, d0, d1, m, sides="FTDLR"):
    """box on a screen facet: s along it, z up, d proud of it."""
    _, T, N, _ = F
    q = lambda s, z, dd: fpt(F, s, z, dd)
    if "F" in sides: dm.face([q(s0, z0, d1), q(s1, z0, d1), q(s1, z1, d1), q(s0, z1, d1)], tuple(N), m)
    if "T" in sides: dm.face([q(s0, z1, d0), q(s1, z1, d0), q(s1, z1, d1), q(s0, z1, d1)], (0, 0, 1), m)
    if "D" in sides: dm.face([q(s0, z0, d0), q(s1, z0, d0), q(s1, z0, d1), q(s0, z0, d1)], (0, 0, -1), m)
    if "L" in sides: dm.face([q(s0, z0, d0), q(s0, z0, d1), q(s0, z1, d1), q(s0, z1, d0)], tuple(-T), m)
    if "R" in sides: dm.face([q(s1, z0, d0), q(s1, z0, d1), q(s1, z1, d1), q(s1, z1, d0)], tuple(T), m)


def arch_panel(F, z0, z1, mg=0.16, fw=0.1, pr=0.07):
    """arched panel framed by a raised cast-stone arcade, with a carved relief figure inside (N4)."""
    _, T, N, L = F
    a, b = mg, L - mg
    ra = (b - a) / 2
    sm = (a + b) / 2
    zs_ = z1 - ra
    fbox(F, a - fw, a, z0, zs_, 0, pr, CS, "FTLR")
    fbox(F, b, b + fw, z0, zs_, 0, pr, CS, "FTLR")
    fbox(F, a - fw, b + fw, z0 - fw, z0, 0, pr, CS, "FTDLR")
    for i in range(4):
        a0, a1 = math.pi * (1 - i / 4), math.pi * (1 - (i + 1) / 4)
        pts = [(sm + r * math.cos(an), zs_ + r * math.sin(an)) for r, an in ((ra, a0), (ra, a1), (ra + fw, a1), (ra + fw, a0))]
        dm.face([fpt(F, s_, z_, pr) for s_, z_ in pts], tuple(N), CS)
        am_ = (a0 + a1) / 2
        o0, o1 = pts[3], pts[2]
        dm.face([fpt(F, o0[0], o0[1], 0), fpt(F, o1[0], o1[1], 0), fpt(F, o1[0], o1[1], pr), fpt(F, o0[0], o0[1], pr)],
                tuple(T * math.cos(am_) + Vector((0, 0, math.sin(am_)))), CS)
    fbox(F, sm - 0.17, sm + 0.17, z0 + 0.05, zs_ + 0.45 * ra, 0, 0.1, SC, "FTLR")


for k, c in enumerate(ARCS):
    zf = T_TERR
    ts = [math.pi * i / NT for i in range(NT + 1)]
    for i in range(NT):
        a, b = apse_pt(c, ts[i]), apse_pt(c, ts[i + 1])
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        nm_.face([(a[0], a[1], zf), (b[0], b[1], zf), (b[0], b[1], ZS), (a[0], a[1], ZS)],
                 (c - mid[0], -mid[1], 0), CS)
    for j in range(NPH):
        p0, p1 = math.pi / 2 * j / NPH, math.pi / 2 * (j + 1) / NPH
        for i in range(NT):
            A, B = apse_pt(c, ts[i], p0), apse_pt(c, ts[i + 1], p0)
            Cc, D_ = apse_pt(c, ts[i + 1], p1), apse_pt(c, ts[i], p1)
            mc = [(A[q] + B[q] + Cc[q] + D_[q]) / 4 for q in range(3)]
            nrm = (c - mc[0], -mc[1], ZS - mc[2])
            if j == NPH - 1:
                nm_.face([A, B, Cc], nrm, CS)
            else:
                nm_.face([A, B, Cc, D_], nrm, CS)
    nm_.face([(p[0], p[1], zf) for p in (apse_pt(c, t) for t in ts)], (0, 0, 1), CS)
    # moulded brick archivolt in two orders, carried down the jambs to the terrace
    for (r0, r1, wd) in ((ARC_R, ARC_R + 0.3, 0.22), (ARC_R + 0.3, ARC_R + 0.6, 0.11)):
        for sg in (-1, 1):
            ua, ub = sorted((c + sg * r0, c + sg * r1))
            dm.box(ua, ub, 0.0, wd, zf, ZS, BR_, "FLR")
        P0 = arc_pts(c, ZS, r0, math.pi, 0, ARC_N)
        P1 = arc_pts(c, ZS, r1, math.pi, 0, ARC_N)
        for i in range(ARC_N):
            dm.face([(P0[i][0], wd, P0[i][1]), (P0[i + 1][0], wd, P0[i + 1][1]), (P1[i + 1][0], wd, P1[i + 1][1]),
                     (P1[i][0], wd, P1[i][1])], (0, 1, 0), BR_)
            dm.face([(P1[i][0], 0, P1[i][1]), (P1[i + 1][0], 0, P1[i + 1][1]), (P1[i + 1][0], wd, P1[i + 1][1]),
                     (P1[i][0], wd, P1[i][1])], ((P1[i][0] + P1[i + 1][0]) / 2 - c, 0, (P1[i][1] + P1[i + 1][1]) / 2 - ZS), BR_)
            if r0 == ARC_R:
                dm.face([(P0[i][0], 0, P0[i][1]), (P0[i + 1][0], 0, P0[i + 1][1]), (P0[i + 1][0], wd, P0[i + 1][1]),
                         (P0[i][0], wd, P0[i][1])], (c - (P0[i][0] + P0[i + 1][0]) / 2, 0, ZS - (P0[i][1] + P0[i + 1][1]) / 2), BR_)

    if k == ENTR:
        # N3 entrance: stone screen across the apse back with a door opening; dark lobby behind (collidable)
        W_SC, W_LOB, Z_DO = -1.28, -1.45, T_TERR + 3.95
        for (u0_, u1_, z0_, z1_) in ((c - 1.35, c - 1.05, T_TERR, ZS), (c + 1.05, c + 1.35, T_TERR, ZS),
                                     (c - 1.05, c + 1.05, Z_DO, ZS)):
            nm_.rect_w(u0_, u1_, z0_, z1_, W_SC, 1, CS)
        nm_.rect_z(c - 1.35, c + 1.35, -NICHE_D, W_SC, ZS, 1, CS)
        nm_.rect_w(c - 1.05, c + 1.05, T_TERR, Z_DO, W_LOB, 1, BZ)
        dm.face([(c - 1.05, W_LOB, T_TERR), (c - 1.05, W_SC, T_TERR), (c - 1.05, W_SC, Z_DO), (c - 1.05, W_LOB, Z_DO)],
                (1, 0, 0), CS)
        dm.face([(c + 1.05, W_LOB, T_TERR), (c + 1.05, W_SC, T_TERR), (c + 1.05, W_SC, Z_DO), (c + 1.05, W_LOB, Z_DO)],
                (-1, 0, 0), CS)
        dm.rect_z(c - 1.05, c + 1.05, W_LOB, W_SC, Z_DO, -1, CS)
        # glazed double doors in bronze frames (0.12 m stiles) under a tall glazed transom (Oct 2015)
        WG, WF = -1.38, -1.36
        for a_, b_ in ((c - 1.05, c), (c, c + 1.05)):
            dm.rect_w(a_ + 0.12, b_ - 0.12, T_TERR + 0.25, T_TERR + 2.88, WG, 1, "MAT_Glass")
            dm.rect_w(a_, a_ + 0.12, T_TERR, T_TERR + 3.0, WF, 1, BZ)
            dm.rect_w(b_ - 0.12, b_, T_TERR, T_TERR + 3.0, WF, 1, BZ)
            dm.rect_w(a_ + 0.12, b_ - 0.12, T_TERR, T_TERR + 0.25, WF, 1, BZ)
            dm.rect_w(a_ + 0.12, b_ - 0.12, T_TERR + 2.88, T_TERR + 3.0, WF, 1, BZ)
        dm.rect_w(c - 1.05, c + 1.05, T_TERR + 3.0, T_TERR + 3.12, WF, 1, BZ)
        dm.rect_w(c - 1.05, c + 1.05, T_TERR + 3.12, Z_DO, WG, 1, "MAT_Glass")
        for x_ in (c - 0.35, c + 0.35):
            dm.rect_w(x_ - 0.04, x_ + 0.04, T_TERR + 3.12, Z_DO, WF, 1, BZ)
        dm.box(c - 1.25, c + 1.25, W_SC, W_SC + 0.1, T_TERR + 4.05, ZS - 0.05, SC, "FTD")
        # a column each side of the doorway, on a plinth, with a block capital
        for sg in (-1, 1):
            cu, cw = c + sg * 1.25, -1.0
            dm.box(cu - 0.27, cu + 0.27, cw - 0.27, cw + 0.27, T_TERR, T_TERR + 0.45, CS, "FTLR")
            hexprism(dm, cu, cw, 0.2, 0.17, T_TERR + 0.45, T_TERR + 3.9, CS, n=8)
            dm.box(cu - 0.28, cu + 0.28, cw - 0.28, cw + 0.28, T_TERR + 3.9, T_TERR + 4.15, CS, "FTDLR")
        # coffered half dome: two rings parallel to the arch, eight radial ribs
        for phd in (30, 60):
            ph = math.radians(phd)
            ribline(dm, c, [shell_pt(c, math.pi * i / NT, ph) for i in range(NT + 1)], 0.12, 0.12, CS)
        for i in range(1, 9):
            ribline(dm, c, [shell_pt(c, math.pi * i / 9, ph) for ph in RIB_PH], 0.12, 0.12, CS)
        continue

    # bench niches: a low concave bench inside the apse (collidable), plain dado, a shallow ledge at ZD
    band(nm_, c, 0.0, 0.6, T_TERR, Z_SEAT - 0.06, CS, "F", ends=True)
    band(nm_, c, 0.0, 0.66, Z_SEAT - 0.06, Z_SEAT, CS, "FT", ends=True)
    band(nm_, c, 0.6, 0.66, Z_SEAT - 0.06, Z_SEAT, CS, "D")
    band(dm, c, 0.0, 0.3, ZD - 0.15, ZD, CS, "FTD", ends=True)
    if k == 0:
        # N1 Gothic (Jul 2015 inside the niche): colonnettes, a canopy band, three figures on tall pedestals
        for td in (22, 56, 90, 124, 158):
            t = math.radians(td)
            cu, cw = apse_off(c, t, 0.2)
            hexprism(dm, cu, cw, 0.09, 0.09, ZD, ZD + 2.6, SC)
        band(dm, c, 0.12, 0.45, ZD + 2.6, ZD + 3.2, SC, "FTD")
        for td in (39, 90, 141):
            t = math.radians(td)
            cu, cw = apse_off(c, t, 0.55)
            hexprism(dm, cu, cw, 0.26, 0.26, T_TERR, ZD + 0.35, SC, n=4)
            hexprism(dm, cu, cw, 0.2, 0.15, ZD + 0.35, ZD + 2.1, SC, n=6)
            hexprism(dm, cu, cw, 0.11, 0.1, ZD + 2.1, ZD + 2.4, SC, n=6)
    elif k == 1:
        # N2 classical aedicule: paired columns on pedestals each side, an entablature over each pair, shell dome
        ZE = ZS - 0.65
        for sg in (-1, 1):
            for du in (1.1, 1.5):
                cu = c + sg * du
                cw = -(NICHE_D - 0.3) * math.sqrt(max(0.0, 1 - (du / (ARC_R - 0.3)) ** 2))
                dm.box(cu - 0.22, cu + 0.22, cw - 0.22, cw + 0.22, Z_SEAT, ZD + 0.4, CS, "FTLR")
                hexprism(dm, cu, cw, 0.18, 0.16, ZD + 0.4, ZE, CS, n=8)
                dm.box(cu - 0.22, cu + 0.22, cw - 0.22, cw + 0.22, ZE, ZE + 0.15, CS, "FDLR")
            ua, ub = sorted((c + sg * 0.85, c + sg * 1.75))
            dm.box(ua, ub, -1.45, -0.62, ZE + 0.15, ZE + 0.6, CS, "FTDLR")
        for i in range(1, 12):
            ribline(dm, c, [shell_pt(c, math.radians(15 * i), ph) for ph in RIB_PH], 0.09, 0.1, SC)
    elif k == 3:
        # N4 carved screen: 3 x 2 arched panels framed by a raised arcade, a relief figure in each
        ZT = ZS - 0.25
        for F in screen(c, [math.radians(x) for x in (30, 70, 110, 150)], ZD, ZT):
            for z0_, z1_ in ((ZD + 0.3, ZD + 1.45), (ZD + 1.7, ZT - 0.15)):
                arch_panel(F, z0_, z1_)
    else:
        # N5 flatter screen: 2 x 3 rectangular carved panels, each with a raised field
        ZT = ZS - 0.25
        for F in screen(c, [math.radians(x) for x in (35, 90, 145)], ZD, ZT):
            L_ = F[3]
            for z0_, z1_ in ((ZD + 0.25, ZD + 1.0), (ZD + 1.2, ZD + 1.95), (ZD + 2.15, ZT - 0.2)):
                fbox(F, 0.15, L_ - 0.15, z0_, z1_, 0, 0.05, CS)
                fbox(F, 0.35, L_ - 0.35, z0_ + 0.15, z1_ - 0.15, 0.05, 0.09, SC)
emit("FAC_Arcade_Niches", nm_, afr.M, "W", collide=True)

# carved frieze over the arches, granite base, cornice modillions (arcade face)
Z_FR = (31.05, 32.3)
dm.box(0, AL, 0, 0.1, Z_FR[0], Z_FR[1], "MAT_TerraCottaBand", "FTD")
dm.box(0, AL, 0, 0.12, Z_FR[1], Z_FR[1] + 0.12, CS, "FTD")
for a, c in pieces([(x - ARC_R - 0.6, x + ARC_R + 0.6) for x in ARCS], AL):
    dm.box(a, c, 0, 0.06, T_TERR - 0.3, FB, "MAT_StonePanelGrey", "FTLR")
nmod = int(AL / 0.9)
for i in range(nmod + 1):
    uc = 0.3 + (AL - 0.6) * i / nmod
    dm.box(uc - 0.07, uc + 0.07, 0, 0.5, Z_CB_SOFF - 0.2, Z_CB_SOFF, CS, "FDLR")
# moulded cornice (review defect 5): corona on the lidar line, a cymatium, then the blocking course (the massing
# parapet, set back to U_BLOCK) carrying an ornamented relief strip
W_BLK, W_COR = U_WALL_CB - U_BLOCK, U_WALL_CB - NS["U_FRONT_CB"]
dm.box(0, AL, W_BLK, W_COR, Z_CB_SOFF, 33.55, CS, "FTDLR")
dm.box(0, AL, W_BLK, W_BLK + 0.18, 33.55, 33.65, CS, "FTLR")
dm.box(0.4, AL - 0.4, W_BLK, W_BLK + 0.04, 33.85, 34.45, "MAT_TerraCottaBand", "FTDLR")
emit("FAC_Arcade_Detail", dm, afr.M, "DETAIL", collide=False)
# inscription tablets over the arches: one SIGN_ panel each (review defect 6; Oct 2015 Mall pano)
SIGN_TEXT = ["PAINTING", "SCVLPTVRE", "ARCHITECTVRE",
             "(N4 tablet: probably MUSIC, not legible in the Oct 2015 pano)",
             "(N5 tablet: name of an art, not legible in the Oct 2015 pano)"]
for k, c in enumerate(ARCS):
    sb = MB()
    sb.box(c - 1.8, c + 1.8, 0.1, 0.18, Z_FR[0] + 0.1, Z_FR[1] - 0.1, SC, "FTDLR")
    so = emit(f"SIGN_{k + 1}", sb, afr.M, "DETAIL", collide=False)
    so["text"] = SIGN_TEXT[k]
REPORT["arcade"] = dict(L=round(AL, 2), spring=round(ZS, 2), crown=round(ZS + ARC_R, 2),
                        entrance=[round(v, 2) for v in afr.world(ARCS[ENTR], 0, T_TERR)[:2]])

# ---- 6. Mall terrace steps (the lawn 22.35 -> terrace 22.95 edge, DEM u 282-284) across the central block
#      (review hygiene: one closed stair, each step a riser + tread, no stacked boxes sharing faces)
st = MB(mapf=G3)
ST_V0, ST_V1, ST_U1, ST_Z0 = -333.0, -290.3, 284.8, 22.0
STEPS = ((282.0, 22.55, "MAT_Concrete"), (282.8, 22.75, "MAT_Concrete"), (283.6, 22.95, "MAT_StonePanelGrey"))
zp = ST_Z0
for i, (ua, zt, m) in enumerate(STEPS):
    ub = STEPS[i + 1][0] if i + 1 < len(STEPS) else ST_U1
    st.face([(ua, ST_V0, zp), (ua, ST_V1, zp), (ua, ST_V1, zt), (ua, ST_V0, zt)], (-1, 0, 0), m)
    st.rect_z(ua, ub, ST_V0, ST_V1, zt, 1, m)
    st.rect_w(ua, ub, ST_Z0, zt, ST_V0, -1, m)
    st.rect_w(ua, ub, ST_Z0, zt, ST_V1, 1, m)
    zp = zt
st.face([(ST_U1, ST_V0, ST_Z0), (ST_U1, ST_V1, ST_Z0), (ST_U1, ST_V1, zp), (ST_U1, ST_V0, zp)], (1, 0, 0), "MAT_Concrete")
emit("FAC_Terrace_Steps", st, Matrix.Identity(4), "W", collide=True)


# ------------------------------------------------------------------ window modules (shared mesh data)
MODS = {}
DR = 0.15                                      # surround depth = visible reveal (glass at w = 0.02)
FRAME = "MAT_WindowFrameGreen"


def opening(mb, a, b, H, nl, transoms, jamb="MAT_BuffBrick", head="MAT_CastStone", sill=True, f=0.14):
    mb.rect_w(a - f, a, 0, H, DR, 1, jamb)
    mb.rect_w(b, b + f, 0, H, DR, 1, jamb)
    mb.rect_w(a - f, b + f, H, H + f, DR, 1, head)
    mb.face([(a - f, 0, 0), (a - f, DR, 0), (a - f, DR, H + f), (a - f, 0, H + f)], (-1, 0, 0), jamb)
    mb.face([(b + f, 0, 0), (b + f, DR, 0), (b + f, DR, H + f), (b + f, 0, H + f)], (1, 0, 0), jamb)
    mb.rect_z(a - f, b + f, 0, DR, H + f, 1, head)
    mb.face([(a, 0.02, 0), (a, DR, 0), (a, DR, H), (a, 0.02, H)], (1, 0, 0), jamb)
    mb.face([(b, 0.02, 0), (b, DR, 0), (b, DR, H), (b, 0.02, H)], (-1, 0, 0), jamb)
    mb.rect_z(a, b, 0.02, DR, H, -1, jamb)
    mb.rect_w(a, b, 0, H, 0.02, 1, "MAT_Glass")
    for k in range(1, nl):
        mu = a + (b - a) * k / nl
        mb.rect_w(mu - 0.04, mu + 0.04, 0, H, 0.06, 1, FRAME)
    for zt in transoms:
        mb.rect_w(a, b, zt - 0.04, zt + 0.04, 0.065, 1, FRAME)
    if sill:
        mb.box(a - f - 0.04, b + f + 0.04, 0.0, DR + 0.06, -0.12, 0.0, head, "FTDLR")


WIDTH = {"w3": 2.4, "w3g": 2.4, "pair": 2.3, "tall2": 2.4, "tall2n": 1.5, "small": 1.1}


def module(kind, H, cut=0.0):
    """cut: the sill was raised by `cut` (head fixed), so the transoms and spandrel keep their absolute levels."""
    key = f"FAC_Win_{kind}_{H:.2f}" + (f"_c{cut:.2f}" if cut > 1e-3 else "")
    if key in MODS:
        return MODS[key]
    mb = MB()
    ww = WIDTH[kind]
    if kind in ("w3", "w3g"):
        opening(mb, -ww / 2, ww / 2, H, 3, [H - 0.85])
    elif kind == "pair":                               # two 0.85 m lights either side of a brick pier
        for cx in (-0.7, 0.7):
            opening(mb, cx - 0.425, cx + 0.425, H, 1, [H * 0.5])
    elif kind in ("tall2", "tall2n") and H + cut < 5.5:  # one tall storey (back range courtyard face)
        opening(mb, -ww / 2, ww / 2, H, 3 if kind == "tall2" else 2, [H - 0.9], jamb="MAT_CastStone")
    elif kind in ("tall2", "tall2n"):                  # two floors in one recessed unit, carved spandrel between
        nl = 3 if kind == "tall2" else 2
        HF = H + cut
        tr = [t - cut for t in (2.9, 3.8, 4.6, HF - 0.7) if 0.3 < t - cut < H - 0.3]
        opening(mb, -ww / 2, ww / 2, H, nl, tr, jamb="MAT_CastStone")
        z0s, z1s = max(0.1, 3.8 - cut), 4.6 - cut
        if z1s - z0s > 0.2:
            mb.box(-ww / 2, ww / 2, 0.02, 0.09, z0s, z1s, "MAT_StoneCarved", "FTD")
        if kind == "tall2":                            # carved head panel up into the frieze zone (Jun 2013 lot pano)
            mb.box(-ww / 2 - 0.1, ww / 2 + 0.1, 0.0, 0.1, H + 0.14, H + 0.68, "MAT_StoneCarved", "FTLR")
    elif kind == "small":                              # small light in a carved surround (pavilion fronts)
        opening(mb, -ww / 2, ww / 2, H, 1, [], jamb="MAT_StoneCarved", head="MAT_StoneCarved")
        mb.box(-ww / 2 - 0.3, ww / 2 + 0.3, 0.0, 0.1, H + 0.14, H + 0.45, "MAT_StoneCarved", "FTDLR")
    me = mb.mesh(key)
    MODS[key] = me
    return me


def wtop(kind, H):
    return H + (0.45 if kind == "small" else 0.14)


# ------------------------------------------------------------------ wall sampling
ARC_RECT = (U_WALL_CB, U_ARC_BACK, CB.r[2], CB.r[3])


def cover(u, v, me=None):
    """highest solid over (u, v) from the other blocks' bodies (caps excluded) and the arcade wall."""
    best = -1e9
    for b in BL:
        if b is me:
            continue
        if b.has_body(u, v):
            best = max(best, b.h(u, v))
    if ARC_RECT[0] <= u <= ARC_RECT[1] and ARC_RECT[2] <= v <= ARC_RECT[3]:
        best = max(best, Z_CB_SOFF)
    return best


def ground_out(fr, u):
    return max(gzu(*fr.g(u, d)) for d in (0.3, 1.0, 2.0))


def profile(b, fr):
    us = np.arange(0.125, fr.L, 0.25)
    lo = np.array([max(ground_out(fr, u), cover(*fr.g(u, 0.3), me=b)) for u in us])
    return us, lo


def runs_of(mask_us):
    out, cur = [], []
    for u, ok in mask_us:
        if ok:
            cur.append(u)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def gapped(mb, u0, u1, w0, w1, z0, z1, m, sides, gaps):
    for a, c in pieces([(g0 - u0, g1 - u0) for g0, g1 in gaps], u1 - u0):
        mb.box(u0 + a, u0 + c, w0, w1, z0, z1, m, sides)


# ------------------------------------------------------------------ plain elevations (ends, back, courtyard faces)
# (block, side, rows, bay pitch target, exposure threshold, key[, face rect]); the back range's Kraus Campo face is
# only the span between the pavilions (its body runs on into them, where the pavilions' own back faces take over)
U_COURT_, V_SP_IN_, V_NP_IN_ = NS["U_COURT"], NS["V_SP_IN"], NS["V_NP_IN"]
OVH_BACK = NS["U_BACK"] - OVH
GROUND_ROWS = [ROW_BASE, ROW_2, ROW_M, ROW_45]
FACES = [
    ("M_NorthPavilion", "N", GROUND_ROWS, 6.3, 31.0, "N"),
    ("M_SouthPavilion", "S", GROUND_ROWS, 6.3, 31.0, "S"),
    ("M_NorthPavilion", "E", GROUND_ROWS, 6.3, 31.0, "E"),
    ("M_SouthPavilion", "E", GROUND_ROWS, 6.3, 31.0, "E"),
    ("M_BackRange", "E", GROUND_ROWS, 6.3, 31.0, "E", (U_COURT_, OVH_BACK, V_SP_IN_, V_NP_IN_)),
    ("M_NorthPavilion", "S", [ROW_45], 6.3, 36.5, "S"),       # courtyard faces above the central block roof
    ("M_SouthPavilion", "N", [ROW_45], 6.3, 36.5, "N"),
    ("M_BackRange", "W", ROWS_ATTIC, 4.3, 36.5, "W"),
]
# (review) pavilion courtyard faces: where the attic band / north skylight rise in front of a bay, its sill is raised
# above them and the unit shortened from the bottom (head fixed, >= 5.5 m), instead of dropping the bay
COURT = {("M_NorthPavilion", "S"), ("M_SouthPavilion", "N")}
ATTIC_FACE = ("M_BackRange", "W")
# doors replace a row in one bay: (block, side, bay index from the left seen from outside, row replaced)
DOORS = {("M_NorthPavilion", "N"): (4, ROW_BASE), ("M_SouthPavilion", "S"): (3, ROW_2)}
GRANITE_GAPS = {}
BAYS = {}
nwin = 0
for bn, sd, rows, pitch, thr, key, *rect in FACES:
    b = BY[bn]
    fr = Frame(rect[0] if rect else b.br, sd)
    us, lo = profile(b, fr)
    runs = [r for r in runs_of([(u, l < thr) for u, l in zip(us, lo)]) if r[-1] - r[0] > 3.0]
    cs = []
    for r in runs:
        a, c = r[0] - 0.125, r[-1] + 0.125
        n = max(1, int(round((c - a) / pitch)))
        p = (c - a) / n
        cs.append((a, p, [a + p * (i + 0.5) for i in range(n)]))
    BAYS[(bn, sd)] = [[round(x, 2) for x in c3] for _, _, c3 in cs]
    dr = DOORS.get((bn, sd))
    allc = [x for _, _, c3 in cs for x in c3]
    door_c = allc[dr[0]] if dr and dr[0] < len(allc) else None
    gaps = []
    for ri, (sill0, H0, kind) in enumerate(rows):
        for a, p, c3 in cs:
            res = []
            for c in c3:
                ww = WIDTH[kind]
                m = (us >= c - ww / 2 - 0.35) & (us <= c + ww / 2 + 0.35)
                sill, H = sill0, H0
                if kind == "w3g":                       # base storey: rides up the slope, head fixed
                    sill = max(sill0, float(np.max(lo[m])) + 0.4)
                    H = sill0 + H0 - sill
                elif (bn, sd) in COURT and kind == "tall2" and float(np.max(lo[m])) > sill0 - 0.3:
                    sill = round(float(np.max(lo[m])) + 0.4, 2)
                    H = sill0 + H0 - sill
                ok = ((kind != "w3g" or H >= 2.2) and (sill == sill0 or kind == "w3g" or H >= 5.5)
                      and float(np.max(lo[m])) <= sill - 0.3 and sill + wtop(kind, H) <= HI_WALL
                      and not (door_c is not None and abs(c - door_c) < 0.1 and (sill0, H0, kind) == dr[1]))
                res.append((round(sill, 2), round(H, 2)) if ok else None)
                if ok and kind == "w3g":
                    gaps.append((c - ww / 2 - 0.25, c + ww / 2 + 0.25))
            i = 0
            while i < len(c3):
                if res[i] is None:
                    i += 1
                    continue
                j = i
                while j + 1 < len(c3) and res[j + 1] == res[i]:
                    j += 1
                cut = round(res[i][0] - sill0, 3) if kind.startswith("tall2") else 0.0
                place(f"FAC_{bn[2:]}_{sd}_R{ri}_{i}", module(kind, res[i][1], cut), fr.M, c3[i], 0, res[i][0], key,
                      j - i + 1, p)
                nwin += j - i + 1
                i = j + 1
    GRANITE_GAPS[(bn, sd)] = gaps
    # bands: granite base, frieze belt + moulding, frieze under the main cornice, modillions / courtyard cornice
    mb = MB()
    inset = sd in INSET.get(bn, "")
    for run in runs_of([(u, l < Z_GRANITE - 0.3) for u, l in zip(us, lo)]):
        if len(run) >= 4:
            ua, ub = run[0] - 0.125, run[-1] + 0.125
            zl = float(min(lo[(us >= ua) & (us <= ub)])) - 0.3
            g = list(gaps)
            if door_c is not None:
                g.append((door_c - 1.5, door_c + 1.5))
            gapped(mb, ua, ub, 0, 0.06, zl, Z_GRANITE, "MAT_StonePanelGrey", "FTLR", g)
    for run in runs_of([(u, l < BELT[0] - 0.3) for u, l in zip(us, lo)]):
        if len(run) >= 4:
            ua, ub = run[0] - 0.125, run[-1] + 0.125
            mb.box(ua, ub, 0, 0.08, BELT[0], BELT[1], "MAT_TerraCottaBand", "FDLR")
            mb.box(ua, ub, 0, 0.25, BELT[1], BELT[1] + 0.25, "MAT_CastStone", "FTDLR")
    for run in runs_of([(u, l < FRIEZE_TOP[0] - 1.0) for u, l in zip(us, lo)]):
        if len(run) < 4:
            continue
        ua, ub = run[0] - 0.125, run[-1] + 0.125
        mb.box(ua, ub, 0, 0.06, FRIEZE_TOP[0], FRIEZE_TOP[1] - (0 if inset else 0.1), "MAT_TerraCottaBand", "FDLR")
        k = int((ub - ua - 0.3) // 0.9)
        if inset:
            for i in range(k + 1):
                uc = ua + 0.15 + (ub - ua - 0.3) * (i / k if k else 0.5)
                mb.box(uc - 0.08, uc + 0.08, 0, OVH - 0.1, Z_SOFF - 0.25, Z_SOFF, "MAT_CastStone", "FDLR")
        elif (bn, sd) == ATTIC_FACE:
            # ornamented band under the attic windows, then modillions under a projecting corona (review defect 4)
            mb.box(ua, ub, 0, 0.08, 39.5, 40.5, "MAT_TerraCottaBand", "FTDLR")
            mb.box(ua, ub, 0, 0.2, 40.5, 40.65, "MAT_CastStone", "FTDLR")
            for i in range(k + 1):
                uc = ua + 0.15 + (ub - ua - 0.3) * (i / k if k else 0.5)
                mb.box(uc - 0.08, uc + 0.08, 0, 0.55, 43.0, 43.35, "MAT_CastStone", "FDLR")
            mb.box(ua, ub, 0, 0.7, 43.35, 44.0, "MAT_CastStone", "FBTDLR")
        else:
            mb.box(ua, ub, 0, 0.5, 43.0, 44.0, "MAT_CastStone", "FTDLR")
    if (bn, sd) == ("M_NorthPavilion", "N"):
        # two full-height downpipes (Jun 2013 lot pano, ~1/6 and ~2/3 of the width), between bays
        mids = sorted(allc)
        mids = [(x + y) / 2 for x, y in zip(mids, mids[1:])] or [fr.L / 6, fr.L * 2 / 3]
        for fx in (1 / 6, 2 / 3):
            uc = min(mids, key=lambda x: abs(x - fr.L * fx))
            mb.box(uc - 0.06, uc + 0.06, 0.08, 0.2, ground_out(fr, uc) - 0.1, Z_SOFF, "MAT_RailSteel", "FLR")
    emit(f"FAC_{bn[2:]}_{sd}_Bands", mb, fr.M, "DETAIL", collide=False)
    # doors
    if door_c is not None:
        dmb, smb = MB(), MB()
        if (bn, sd) == ("M_NorthPavilion", "N"):        # green glazed double door in the granite base storey
            zd = max(gzu(*fr.g(door_c + du, w)) for du in (-0.8, 0, 0.8) for w in (0.5, 1.5)) + 0.1
            zh = ROW_BASE[0] + ROW_BASE[1]
            opening(dmb, door_c - 1.0, door_c + 1.0, zh - zd, 2, [zh - zd - 0.8], jamb="MAT_StonePanelGrey", sill=False)
            dmb.v = [Vector((p.x, p.y, p.z + zd)) for p in dmb.v]
            smb.box(door_c - 1.4, door_c + 1.4, 0, 1.4, zd - 0.5, zd, "MAT_Concrete", "FTLR")
        else:                                           # south: first-floor door up a five-riser stair
            zd = Z_FLOOR
            zg = min(gzu(*fr.g(door_c + du, w)) for du in (-1.2, 0, 1.2) for w in (0.5, 2.5))
            opening(dmb, door_c - 1.1, door_c + 1.1, ROW_2[0] + ROW_2[1] - zd, 2, [3.0, ROW_2[0] + ROW_2[1] - zd - 0.85],
                    jamb="MAT_CastStone", sill=False)
            dmb.v = [Vector((p.x, p.y, p.z + zd)) for p in dmb.v]
            dmb.rect_w(door_c - 1.1, door_c + 1.1, zd, zd + 3.0, 0.03, 1, "MAT_WindowFrameGreen")
            smb.box(door_c - 1.6, door_c + 1.6, 0, 1.4, zg - 0.4, zd, "MAT_Concrete", "FTLR")
            nr = max(1, int(round((zd - zg) / 0.16)))
            for i in range(nr):
                zt = zd - (i + 1) * (zd - zg) / nr
                if zt <= zg + 0.02:
                    break
                smb.box(door_c - 1.6, door_c + 1.6, 1.4 + 0.32 * i, 1.4 + 0.32 * (i + 1), zg - 0.4, zt, "MAT_Concrete", "FTLR")
            rl = MB()
            for sg in (-1, 1):
                x = door_c + sg * 1.55
                rl.face([(x, 1.4, zd + 0.95), (x, 1.4 + 0.32 * nr, zg + 0.95), (x, 1.4 + 0.32 * nr, zg + 0.9),
                         (x, 1.4, zd + 0.9)], (sg, 0, 0), "MAT_RailSteel")
                rl.box(x - 0.025, x + 0.025, 1.4 + 0.32 * nr - 0.05, 1.4 + 0.32 * nr, zg, zg + 0.95, "MAT_RailSteel", "FBLR")
            emit(f"FAC_{bn[2:]}_{sd}_Rail", rl, fr.M, "DETAIL", collide=False)
        emit(f"FAC_{bn[2:]}_{sd}_Door", dmb, fr.M, key, collide=False)
        emit(f"FAC_{bn[2:]}_{sd}_Steps", smb, fr.M, key, collide=True)
        REPORT.setdefault("doors", []).append(dict(face=f"{bn}:{sd}", sill=round(zd, 2),
                                                   world=[round(v, 2) for v in fr.world(door_c)[:2]]))
REPORT["bays"] = {f"{k[0]}:{k[1]}": v for k, v in BAYS.items()}
REPORT["windows"] = nwin

# ------------------------------------------------------------------ pavilion Mall fronts
for bn in ("M_NorthPavilion", "M_SouthPavilion"):
    b = BY[bn]
    fr = Frame(b.br, "W")
    L = fr.L
    us, lo = profile(b, fr)
    mb = MB()
    zl = float(min(lo)) - 0.3
    mb.box(0, L, 0, 0.06, zl, Z_GRANITE, "MAT_StonePanelGrey", "FTLR")
    pc = [L / 2 - 5.6, L / 2, L / 2 + 5.6]
    for c in pc:                                       # recessed blind panels, diamond-bond brick (Nov 2017)
        a, d = c - 1.5, c + 1.5
        z0, z1 = 24.6, 29.2
        mb.box(a - 0.22, a, 0, 0.12, z0 - 0.22, z1 + 0.22, BR_, "FTDL")
        mb.box(d, d + 0.22, 0, 0.12, z0 - 0.22, z1 + 0.22, BR_, "FTDR")
        mb.box(a, d, 0, 0.12, z1, z1 + 0.22, BR_, "FT")
        mb.box(a, d, 0, 0.12, z0 - 0.22, z0, BR_, "FT")
        mb.rect_w(a, d, z0, z1, 0.03, 1, "MAT_TerraCottaBand")
        mb.face([(a, 0.03, z0), (a, 0.12, z0), (a, 0.12, z1), (a, 0.03, z1)], (1, 0, 0), BR_)
        mb.face([(d, 0.03, z0), (d, 0.12, z0), (d, 0.12, z1), (d, 0.03, z1)], (-1, 0, 0), BR_)
        mb.rect_z(a, d, 0.03, 0.12, z1, -1, BR_)
        place(f"FAC_{bn[2:]}_W_Small_{int(c)}", module("small", 1.4), fr.M, c, 0, 29.8, "W")
    mb.box(0, L, 0, 0.08, BELT[0], BELT[1], "MAT_TerraCottaBand", "FDLR")
    mb.box(0, L, 0, 0.25, BELT[1], BELT[1] + 0.25, "MAT_CastStone", "FTDLR")
    for (p0, p1) in ((0.0, 1.2), (L / 2 - 3.6 - 0.45, L / 2 - 3.6 + 0.45), (L / 2 + 3.6 - 0.45, L / 2 + 3.6 + 0.45),
                     (L - 1.2, L)):
        mb.box(p0, p1, 0, 0.22, BELT[1] + 0.25, 42.1, "MAT_CastStone", "FLR")
        mb.box(p0 - 0.1, p1 + 0.1, 0, 0.32, 42.1, FRIEZE_TOP[0], "MAT_CastStone", "FTDLR")
    for c in (L / 2 - 1.3, L / 2 + 1.3):
        place(f"FAC_{bn[2:]}_W_Tall_{int(c)}", module("tall2n", ROW_45[1]), fr.M, c, 0, ROW_45[0], "W")
    mb.box(0, L, 0, 0.06, FRIEZE_TOP[0], FRIEZE_TOP[1], "MAT_TerraCottaBand", "FDLR")
    k = int((L - 0.3) // 0.9)
    for i in range(k + 1):
        uc = 0.15 + (L - 0.3) * i / k
        mb.box(uc - 0.08, uc + 0.08, 0, OVH - 0.1, Z_SOFF - 0.25, Z_SOFF, "MAT_CastStone", "FDLR")
    emit(f"FAC_{bn[2:]}_W_Front", mb, fr.M, "DETAIL", collide=False)

coll("DETAIL")["cm_collide"] = 0

# ------------------------------------------------------------------ roofs
ROOF_BLOCKS = [BY[n] for n in ("M_NorthPavilion", "M_SouthPavilion", "M_BackRange")]
ALL_ROOF = [b for b in BL]


def top_at(u, v):
    """(z, block, plane index) of the highest roof over (u, v), or None."""
    best = None
    for b in ALL_ROOF:
        if b.has(u, v):
            z = b.h(u, v)
            if best is None or z > best[0]:
                best = (z, b, b.top_plane(u, v))
    return best


# ---- skylight glazing on the metal slopes: studio band on the back range's Kraus Campo slope, the panels on the
#      south pavilion's courtyard slope (top-down imagery, massing pass); 1 m tiles laid on whichever plane is on top
SKY_REGIONS = [((324.5, 329.0), (-329.5, -294.0), 1.1, 1.25), ((314.5, 321.5), (-336.0, -331.4), 1.0, 1.0)]
sky = MB(mapf=G3)
SKY_CELLS = []
ntile = 0
for (ua, ub), (va, vb), du, dv in SKY_REGIONS:
    u = ua
    while u + du <= ub + 1e-6:
        v = va
        while v + dv <= vb + 1e-6:
            a0, a1, b0, b1 = u + 0.08, u + du - 0.08, v + 0.08, v + dv - 0.08
            tops = [top_at(x, y) for x, y in ((a0, b0), (a1, b0), (a1, b1), (a0, b1), ((a0 + a1) / 2, (b0 + b1) / 2))]
            if all(t is not None and t[1] is tops[0][1] and t[2] == tops[0][2] for t in tops) and tops[0][1] in ROOF_BLOCKS:
                A, pb, pc = tops[0][1].P[tops[0][2]]
                if math.hypot(pb, pc) > 0.2:
                    zf = lambda x, y: A + pb * x + pc * y + 0.06
                    sky.face([(x, y, zf(x, y)) for x, y in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))], (-pb, -pc, 1),
                             "MAT_SkylightGlass")
                    SKY_CELLS.append((u, u + du, v, v + dv))
                    ntile += 1
            v += dv
        u += du
emit("ROOF_Skylights", sky, Matrix.Identity(4), "ROOFS", collide=False)
REPORT["skylight_tiles"] = ntile

# ---- standing-seam ribs on every visible pitched metal plane (0.6 m)
rib = MB(mapf=G3)
RIB_P, RIB_W, RIB_H = 0.6, 0.04, 0.04
nrib = 0


def rib_seg(P, p0, p1):
    global nrib
    a, pb, pc = P
    (u0, v0), (u1, v1) = p0, p1
    Ls = math.hypot(u1 - u0, v1 - v0)
    if Ls < 0.6:
        return
    du, dv = (u1 - u0) / Ls, (v1 - v0) / Ls
    su, sv = -dv * RIB_W / 2, du * RIB_W / 2
    z0, z1 = a + pb * u0 + pc * v0, a + pb * u1 + pc * v1
    A = [(u0 - su, v0 - sv), (u1 - su, v1 - sv)]
    B_ = [(u0 + su, v0 + sv), (u1 + su, v1 + sv)]
    for (pa, pq), sg_ in ((A, -1), (B_, 1)):
        rib.face([(pa[0], pa[1], z0 - 0.01), (pq[0], pq[1], z1 - 0.01), (pq[0], pq[1], z1 + RIB_H), (pa[0], pa[1], z0 + RIB_H)],
                 (-dv * sg_, du * sg_, 0), "MAT_MetalRoof")
    rib.face([(A[0][0], A[0][1], z0 + RIB_H), (A[1][0], A[1][1], z1 + RIB_H), (B_[1][0], B_[1][1], z1 + RIB_H),
              (B_[0][0], B_[0][1], z0 + RIB_H)], (0, 0, 1), "MAT_MetalRoof")
    nrib += 1


def in_sky(u, v):
    return any(a - 0.05 <= u <= b + 0.05 and c - 0.05 <= v <= d + 0.05 for a, b, c, d in SKY_CELLS)


for b in ROOF_BLOCKS:
    u0, u1, v0, v1 = b.r
    for P in b.P:
        a, pb, pc = P
        g = math.hypot(pb, pc)
        if g < 0.05:
            continue
        d = (-pb / g, -pc / g)
        p = (-d[1], d[0])
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        Rr = math.hypot(u1 - u0, v1 - v0) / 2 + 1
        t = -Rr + RIB_P / 2
        while t < Rr:
            pts = []
            s_ = -Rr
            while s_ <= Rr:
                uu, vv = cu + p[0] * t + d[0] * s_, cv + p[1] * t + d[1] * s_
                ok = b.has(uu, vv, -0.08)
                if ok:
                    zz = a + pb * uu + pc * vv
                    ok = zz <= b.h(uu, vv) + 1e-6 and not in_sky(uu, vv)
                    if ok:
                        for o in BL:
                            if o is not b and o.has(uu, vv, 0.05) and o.h(uu, vv) > zz - 0.02:
                                ok = False
                                break
                pts.append((uu, vv) if ok else None)
                s_ += 0.25
            run = []
            for q in pts + [None]:
                if q is not None:
                    run.append(q)
                elif run:
                    rib_seg(P, run[0], run[-1])
                    run = []
            t += RIB_P
emit("ROOF_SeamRibs", rib, Matrix.Identity(4), "ROOFS", collide=False)
REPORT["ribs"] = nrib

# ---- glazing bars on the lantern and the two ridged skylights (along the fall line, ~0.9 m)
gb = MB(mapf=XYZ)


def bar3d(p0, p1, nrm, w=0.05, h=0.06, m="MAT_RailSteel"):
    d = (p1 - p0)
    if d.length < 0.2:
        return
    s = d.cross(nrm).normalized() * (w / 2)
    hn = nrm * h
    a0, a1, b0, b1 = p0 - s, p1 - s, p0 + s, p1 + s
    gb.face([a0, a1, a1 + hn, a0 + hn], tuple(-s), m)
    gb.face([b0, b1, b1 + hn, b0 + hn], tuple(s), m)
    gb.face([a0 + hn, a1 + hn, b1 + hn, b0 + hn], tuple(nrm), m)


nbar = 0
for nm in ("M_Lantern", "M_SkylightS", "M_SkylightN"):
    o = bpy.data.objects[nm]
    me = o.data
    for poly in me.polygons:
        if me.materials[poly.material_index].name != "MAT_SkylightGlass":
            continue
        vs = [o.matrix_world @ me.vertices[i].co for i in poly.vertices]
        n = (o.matrix_world.to_3x3() @ poly.normal).normalized()
        for i in range(len(vs)):
            bar3d(vs[i], vs[(i + 1) % len(vs)], n)
            nbar += 1
        if len(vs) == 4:
            zs = sorted(range(4), key=lambda i: vs[i].z)
            lo2, hi2 = zs[:2], zs[2:]
            # pair each top vertex with its neighbouring bottom vertex (polygon order)
            t0, t1 = hi2
            bt0 = min(lo2, key=lambda i: (vs[i] - vs[t0]).length)
            bt1 = [i for i in lo2 if i != bt0][0]
            top_len = (vs[t1] - vs[t0]).length
            nb = max(1, int(round(max(top_len, (vs[bt1] - vs[bt0]).length) / 0.9)))
            for k in range(1, nb):
                s = k / nb
                bar3d(vs[t0].lerp(vs[t1], s), vs[bt0].lerp(vs[bt1], s), n)
                nbar += 1
emit("ROOF_GlazingBars", gb, Matrix.Identity(4), "ROOFS", collide=False)
REPORT["glazing_bars"] = nbar

# ------------------------------------------------------------------ report + save
dg = bpy.context.evaluated_depsgraph_get()
tot = 0
per = {}
for cn in ["CFA_MASSING"] + list(KEYS.values()):
    c = bpy.data.collections.get(cn)
    if c is None:
        continue
    n = 0
    for o in c.objects:
        if o.type == "MESH":
            e = o.evaluated_get(dg)
            n += sum(len(p.vertices) - 2 for p in e.data.polygons)
    per[cn] = (len(c.objects), n)
    tot += n
print("FACADES", json.dumps(per), "TOTAL_TRIS", tot)
print("REPORT", json.dumps(REPORT, default=str))
bpy.ops.wm.save_mainfile()

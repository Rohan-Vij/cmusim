"""Doherty Hall PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    blender -b blender/doherty_hall.blend --python blender/reference/doherty_hall/src/facades.py

Rebuilds DOHERTY_HALL > DOHERTY_HALL_FACADE_{SOUTH,NORTH,EAST,WEST}, DOHERTY_HALL_ROOFS, DOHERTY_HALL_DETAIL and
re-applies the massing edits below, then saves the .blend. The block list (rectangles + lidar roof planes) is read
from massing.py itself, so the two scripts never drift apart. Plan numbers are in the building grid G (TH = -15.04).

Massing edits (idempotent: every edited object is rebuilt from the massing.py constants on each run):
  - EAVES. The lidar wall lines are the roof edges. On each exposed eave side of the 1908/1950 hip and gable blocks the
    wall is moved in by OVH under a cap that keeps the full lidar roof (green fascia, dark soffit), as on Smith Hall.
    Pockets left by the inset next to a touching block are filled up to that block's top, so no slot opens up.
  - SLOT BRIDGE. Street View (Nov 2017, from the Mall) shows a round-headed archway through the light slot under the
    bridge, not a solid block. M_Slot_Bridge = upper bridge + arch spandrels; M_Slot_Passage = the ramped passage floor
    between the two slot decks (19.95 -> 21.27).
  - EASTLIP. The 1.8 m flat at 35.45 along the east face is the east block's deep eave/box gutter, not wall: it is
    cut down to a cap above the east block's soffit.
  - Materials renamed to the shared vocabulary (MAT_BuffBrick, MAT_SeamRoofGrey, MAT_MetalPanel ...).

Evidence (Google Maps 3D obliques at 4 headings + Street View Nov 2017 / Jun 2013 from the Mall and Sep 2023 from the
north drive; viewed only, never saved): pale buff brick with stone base and belt courses, green multi-light sashes in
paired bays, deep eaves with green-painted fascia, pale grey standing-seam roofs (not tile), a planted green roof in
the Mall forecourt between the 1950 wings, an arched east entrance in the east gable, a dark glazed lift/stair tower
on the NE corner, a glazed stair on the 2001 tower's north face, a pale precast-panel lab block with tall green
windows and a louvre band on the north courtyard infill, north-light glazing on its sawtooth. See NOTES.md "Facades".
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/doherty_hall"
PARENT = "DOHERTY_HALL"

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
_dsm = _ref["dsm"]


def gz(x, y):
    i = int(round((x - _dem["x0"]) / _dem["cell"]))
    j = int(round((y - _dem["y0"]) / _dem["cell"]))
    i = min(max(i, 0), _dem["nx"] - 1)
    j = min(max(j, 0), _dem["ny"] - 1)
    return _dem["z"][j * _dem["nx"] + i]


def ground_min(u0, u1, v0, v1, buf=1.5):           # same as massing.py (block bottoms)
    best = None
    for a in np.linspace(u0 - buf, u1 + buf, 12):
        for b in np.linspace(v0 - buf, v1 + buf, 12):
            z = gz(*W(a, b))
            best = z if best is None else min(best, z)
    return best


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


NEIGH = [(n["outer"], n["top"]) for n in _ref["neighbors"]]


# ------------------------------------------------------------------ blocks
class Blk:
    def __init__(s, name, rect, planes, wm, rm):
        u0, u1, v0, v1 = rect
        s.name, s.wm, s.rm = name, wm, rm
        s.r = (min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1))
        s.P = []
        for (z0, b, c, ur, vr) in planes:
            if abs(b) > 0.2 or abs(c) > 0.2:
                z0 += ROOF_LIFT
            s.P.append((z0 - b * ur - c * vr, b, c))
        s.pitched = any(abs(b) > 0.2 or abs(c) > 0.2 for _, b, c in s.P)
        s.zbot = ZBOT.get(name, ground_min(*s.r) - 1.0)

    def h(s, u, v):
        return min(a + b * u + c * v for a, b, c in s.P)

    def has(s, u, v, tol=0.0):
        u0, u1, v0, v1 = s.r
        return u0 - tol <= u <= u1 + tol and v0 - tol <= v <= v1 + tol


BL = [Blk(*b) for b in BLOCKS]
BY = {b.name: b for b in BL}
SKIP_COVER = set()                                  # filled after the cap edits (EastLip below the soffit is gone)


def ncover(u, v):
    best = -1e9
    x, y = W(u, v)
    for ring, top in NEIGH:
        if pip(x, y, ring):
            best = max(best, top)
    return best


def cover(u, v, me=None, z=None, du=0.0, dv=0.0):
    """Highest solid over G point (u, v) from the other blocks and the neighbours (Wean Hall abuts the west face).
    (du, dv): the outward step used for a second neighbour test 1.3 m further out, because the OSM outline of Wean
    is ragged along the party wall (gaps < 1.5 m there are not real light wells)."""
    best = ncover(u + du * 1.3, v + dv * 1.3) if (du or dv) else -1e9
    for b in BL:
        if b is me or b.name in SKIP_COVER:
            continue
        if b.has(u, v):
            best = max(best, b.h(u, v))
    x, y = W(u, v)
    for ring, top in NEIGH:
        if pip(x, y, ring):
            best = max(best, top)
    return best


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


mat("MAT_BuffBrick", (0.78, 0.68, 0.52), 0.85)          # Hornbostel buff brick (Street View: warm tan; Smith/Hamburg name)
mat("MAT_SeamRoofGrey", (0.64, 0.64, 0.60), 0.55, 0.3)  # pale grey standing-seam roofs (Google 3D top-down)
mat("MAT_CorniceGreen", (0.20, 0.34, 0.28), 0.55, 0.2)  # green-painted cornice / fascia (Street View)
mat("MAT_Soffit", (0.20, 0.25, 0.22), 0.7)              # dark green eave soffit (Smith's name + colour)
mat("MAT_CastStone", (0.80, 0.77, 0.69), 0.85)          # base, belt courses, sills, arch ring
mat("MAT_TerraCottaBand", (0.70, 0.64, 0.53), 0.8)      # frieze under the eaves (CMU Magazine: terra-cotta bands)
mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)       # old sash glass (as Smith/Hamburg)
mat("MAT_GlassDark", (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # NE lift tower + 2001 stair curtain walls
mat("MAT_GlassLight", (0.38, 0.50, 0.52), 0.06, 0.3, cull=False)  # north-light sawtooth glazing
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)    # green multi-light sashes
mat("MAT_DoorGreen", (0.12, 0.24, 0.19), 0.5)
mat("MAT_MullionDark", (0.15, 0.16, 0.17), 0.5, 0.4)
mat("MAT_RoofMembrane", (0.45, 0.45, 0.44), 0.9)
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.9)
mat("MAT_GreenRoof", (0.24, 0.34, 0.15), 0.95)          # forecourt sedum roof (Google 3D)
mat("MAT_WhitePanel", (0.86, 0.85, 0.81), 0.8)          # north infill precast panels (Street View Sep 2023)
mat("MAT_Louvre", (0.30, 0.31, 0.31), 0.6, 0.3)
mat("MAT_MetalPanel", (0.70, 0.71, 0.71), 0.5, 0.3)     # rooftop units, west penthouse
mat("MAT_MetalPanelDark", (0.30, 0.31, 0.32), 0.5, 0.3) # east-middle monitor enclosure (Google 3D: dark)
mat("MAT_RailSteel", (0.16, 0.17, 0.18), 0.5, 0.6)
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)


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


# ------------------------------------------------------------------ collections
KEYS = {"S": "DOHERTY_HALL_FACADE_SOUTH", "N": "DOHERTY_HALL_FACADE_NORTH", "E": "DOHERTY_HALL_FACADE_EAST",
        "W": "DOHERTY_HALL_FACADE_WEST", "ROOFS": "DOHERTY_HALL_ROOFS", "DETAIL": "DOHERTY_HALL_DETAIL"}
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
        m = {"MAT_Brick": "MAT_BuffBrick", "MAT_RoofTile": "MAT_SeamRoofGrey"}.get(m, m)   # re-runs without massing.py
        me.materials.append(bpy.data.materials[m])
    old = o.data
    o.data = me
    o.matrix_world = Matrix.Identity(4)
    if old.users == 0:
        bpy.data.meshes.remove(old)
    me.name = obj_name
    return me


# ------------------------------------------------------------------ sides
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


# ------------------------------------------------------------------ build
clear_colls()
REPORT = {"inset": {}, "windows": {}}
OVH = 0.75                       # eave overhang (Street View: deep cornice; Smith's walls are 1.1 m inside its eaves)
EAVE_BLOCKS = ("M_BarWest", "M_BarEast", "M_NWWing", "M_NEWing", "M_EastBlock", "M_EastMiddle", "M_SWWing", "M_SMidWing")

# ---- 1. which eave sides are exposed (wall moves in under a cap)
INSET = {}                       # block -> {side: True}
SOFF = {}                        # block -> soffit plane (a, b, c)
for name in EAVE_BLOCKS:
    b = BY[name]
    sides = {}
    eaves = []
    for sd in SIDES:
        fr = Frame(b.r, sd)
        nu, nv = fr.n
        # an eave side: some roof plane falls toward it
        if not any(-(pb * nu + pc * nv) > 0.2 for _, pb, pc in b.P):
            continue
        us = np.linspace(0.6, fr.L - 0.6, max(4, int(fr.L / 0.5)))
        ze = [b.h(*fr.g(u, -0.05)) for u in us]
        e = float(np.median(ze))
        exp = np.mean([cover(*fr.g(u, 0.3), me=b, du=fr.n[0], dv=fr.n[1]) < e - 1.2 for u in us])
        REPORT["inset"].setdefault(name, {})[sd] = (round(e, 2), round(float(exp), 2))
        if exp >= 0.5:
            sides[sd] = True
            mu, mv = fr.g(fr.L / 2, 0)
            eaves.append((mu, mv, e - 0.35))
    if not sides:
        continue
    INSET[name] = sides
    A = np.array([[1, p[0], p[1]] for p in eaves])
    z = np.array([p[2] for p in eaves])
    if len(eaves) == 1:
        SOFF[name] = (eaves[0][2], 0.0, 0.0)
    elif len(eaves) == 2 and (abs(eaves[0][0] - eaves[1][0]) < 1 or abs(eaves[0][1] - eaves[1][1]) < 1):
        # two opposite sides: tilt only across them
        if abs(eaves[0][0] - eaves[1][0]) < 1:   # N/S pair -> slope in v
            c = (eaves[1][2] - eaves[0][2]) / (eaves[1][1] - eaves[0][1])
            SOFF[name] = (eaves[0][2] - c * eaves[0][1], 0.0, c)
        else:
            bb = (eaves[1][2] - eaves[0][2]) / (eaves[1][0] - eaves[0][0])
            SOFF[name] = (eaves[0][2] - bb * eaves[0][0], bb, 0.0)
    elif len(eaves) == 2:
        SOFF[name] = (min(p[2] for p in eaves), 0.0, 0.0)
    else:
        sol, *_ = np.linalg.lstsq(A, z, rcond=None)
        SOFF[name] = tuple(float(x) for x in sol)


def soff(name, u, v):
    a, b, c = SOFF[name]
    return a + b * u + c * v


def body_rect(b):
    u0, u1, v0, v1 = b.r
    s = INSET.get(b.name, {})
    return (u0 + (OVH if "W" in s else 0), u1 - (OVH if "E" in s else 0),
            v0 + (OVH if "S" in s else 0), v1 - (OVH if "N" in s else 0))


# ---- 2. rebuild the inset blocks: body (inset rect, up to the soffit plane) + cap (full rect, soffit .. roof)
#      + fillers in the strip where another block touches the inset side
for name, sides in INSET.items():
    b = BY[name]
    a_, sb, sc = SOFF[name]
    soffH = ((sb, sc, -1.0), -a_)                     # z >= a + b u + c v
    soffT = ((-sb, -sc, 1.0), a_)                     # z <= ...
    bm = bmesh.new()
    br = body_rect(b)
    body = convex_into(bm, rect_H(br, b.zbot) + [soffT] + plane_H(b.P))
    # cap faces sit 2 cm inside the lidar edge on inset sides so a block projecting flush with that edge (the east
    # gable) covers them instead of z-fighting with them
    cr = (b.r[0] + (0.02 if "W" in sides else 0), b.r[1] - (0.02 if "E" in sides else 0),
          b.r[2] + (0.02 if "S" in sides else 0), b.r[3] - (0.02 if "N" in sides else 0))
    cap = convex_into(bm, rect_H(cr, b.zbot) + [soffH] + plane_H(b.P))
    fill = []
    for sd in sides:
        fr = Frame(b.r, sd)
        us = np.arange(0.25, fr.L, 0.5)
        runs = []
        for u in us:
            pu, pv = fr.g(u, 0.3)
            hit = None
            for o in BL:
                if o is not b and o.has(pu, pv):
                    hit = o if hit is None or o.h(pu, pv) > hit.h(pu, pv) else hit
            key = hit.name if hit else None
            if runs and runs[-1][0] == key and abs(runs[-1][2] - (u - 0.25)) < 1e-6:
                runs[-1][2] = u + 0.25
                runs[-1][3].append(u)
            else:
                runs.append([key, u - 0.25, u + 0.25, [u]])
        for key, ua, ub, uu in runs:
            if key is None:
                continue
            o = BY[key]
            ztop = min(min(o.h(*fr.g(u, 0.3)) for u in uu), min(soff(name, *fr.g(u, -0.4)) for u in uu))
            pa, pb = fr.g(max(ua, 0), 0), fr.g(min(ub, fr.L), 0)
            qa, qb = fr.g(max(ua, 0), -OVH - 0.02), fr.g(min(ub, fr.L), -OVH - 0.02)
            us_ = [p[0] for p in (pa, pb, qa, qb)]
            vs_ = [p[1] for p in (pa, pb, qa, qb)]
            fr_r = (min(us_), max(us_), min(vs_), max(vs_))
            fill += convex_into(bm, rect_H(fr_r, b.zbot, ztop))
            REPORT["inset"].setdefault(name + "_fill", []).append((sd, key, round(ua, 1), round(ub, 1), round(ztop, 2)))
    mats = [b.wm, b.rm, "MAT_Soffit", "MAT_CorniceGreen"]
    for f in bm.faces:
        n = f.normal
        c = f.calc_center_median()
        cu, cv = G(c.x, c.y)
        if n.z > 0.3:
            f.material_index = 1
        elif n.z < -0.9:
            f.material_index = 2 if f in cap else 0
        else:
            f.material_index = 0
            if f in cap:
                for sd in sides:
                    nu, nv = NRM[sd]
                    edge = {"S": b.r[2], "N": b.r[3], "E": b.r[1], "W": b.r[0]}[sd]
                    pos = cv if sd in "SN" else cu
                    if abs(pos - edge) < 0.05 and abs(n.x * W(nu, nv)[0] + n.y * W(nu, nv)[1]) > 0.9:
                        f.material_index = 3
    for f in fill:
        if f.is_valid and f.normal.z > 0.3:
            f.material_index = 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    set_mesh(name, bm, mats)
    bm.free()

# ---- 3. east lip = the east block's box gutter: cap only, above the east block's soffit
if "M_EastBlock" in SOFF:
    b = BY["M_EastBlock_EastLip"]
    zs = max(soff("M_EastBlock", b.r[1], (b.r[2] + b.r[3]) / 2), b.h(0, 0) - 0.9)
    bm = bmesh.new()
    # the gutter breaks around the projecting east gable (its roof, >= 36.0, hides the lidar lip there anyway)
    cg = BY["M_EastBlock_CrossGable"].r
    fs = convex_into(bm, rect_H((b.r[0], b.r[1], b.r[2], cg[2]), zs) + plane_H(b.P))
    fs += convex_into(bm, rect_H((b.r[0], b.r[1], cg[3], b.r[3]), zs) + plane_H(b.P))
    for f in fs:
        f.material_index = 1 if f.normal.z > 0.3 else 2 if f.normal.z < -0.9 else 3
    set_mesh(b.name, bm, [b.wm, "MAT_SeamRoofGrey", "MAT_Soffit", "MAT_CorniceGreen"])
    bm.free()
    b.zbot = zs
    SKIP_COVER.add(b.name)

# ---- 4. slot bridge: arch through the light slot (Street View Nov 2017) + ramped passage floor
SB = BY["M_Slot_Bridge"]
UA, UB = NS["U_SLOT_W"], NS["U_SLOT_E"]           # inner slot walls 141.0 / 146.4
UM = (UA + UB) / 2
Z_SPRING, Z_CROWN = 22.25, 24.45
bm = bmesh.new()
upper = convex_into(bm, rect_H(SB.r, Z_CROWN) + plane_H(SB.P))


def prism(bm, poly, v0, v1):
    """Extrude a (u, z) polygon (CCW seen from -v) along v0..v1 into bm."""
    lo = [bm.verts.new(G3(u, v0, z)) for u, z in poly]
    hi = [bm.verts.new(G3(u, v1, z)) for u, z in poly]
    fs = [bm.faces.new(lo), bm.faces.new(hi[::-1])]
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        fs.append(bm.faces.new((lo[i], hi[i], hi[j], lo[j])))
    return fs


arch = [(UM + (UM - UA) * math.cos(t), Z_SPRING + (Z_CROWN - Z_SPRING) * math.sin(t))
        for t in np.linspace(math.pi, 0, 13)]
# spandrels: the solid above the arch curve, below the crown, from the bridge's rect edge to the crown line
prism(bm, [(SB.r[0], Z_CROWN), (SB.r[0], Z_SPRING)] + arch[:7], SB.r[2], SB.r[3])
prism(bm, arch[6:] + [(SB.r[1], Z_SPRING), (SB.r[1], Z_CROWN)], SB.r[2], SB.r[3])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    f.material_index = 1 if f.normal.z > 0.3 else 0
set_mesh("M_Slot_Bridge", bm, ["MAT_BuffBrick", "MAT_SeamRoofGrey"])
bm.free()
mcoll = bpy.data.collections["DOHERTY_HALL_MASSING"]
old = bpy.data.objects.get("M_Slot_Passage")
if old is not None:
    bpy.data.objects.remove(old, do_unlink=True)
z_s, z_n = 19.95, 21.27
v_s, v_n = SB.r[2], SB.r[3]
k = (z_n - z_s) / (v_n - v_s)
bm = bmesh.new()
convex_into(bm, rect_H((SB.r[0], SB.r[1], v_s, v_n), ground_min(*SB.r) - 1.0) + [((0, -k, 1.0), z_s - k * v_s)])
me = bpy.data.meshes.new("M_Slot_Passage")
bm.to_mesh(me)
bm.free()
me.materials.append(bpy.data.materials["MAT_Concrete"])
po = bpy.data.objects.new("M_Slot_Passage", me)
mcoll.objects.link(po)
# ---- 5. material vocabulary on the massing
SWAP = {"MAT_Brick": "MAT_BuffBrick", "MAT_RoofTile": "MAT_SeamRoofGrey"}
WALLMAT = {"M_WestTower_Penthouse": "MAT_MetalPanel", "M_EastMiddle_Monitor": "MAT_MetalPanelDark"}
for o in mcoll.objects:
    me = o.data
    for i, m in enumerate(me.materials):
        if m is not None and m.name in SWAP:
            me.materials[i] = bpy.data.materials[SWAP[m.name]]
    if o.name in WALLMAT:
        me.materials[0] = bpy.data.materials[WALLMAT[o.name]]
    box_uv(me)
for n in ("MAT_Brick", "MAT_RoofTile"):
    m = bpy.data.materials.get(n)
    if m is not None and m.users == 0:
        bpy.data.materials.remove(m)


# ------------------------------------------------------------------ window modules (shared mesh data)
MODS = {}
DR = 0.15                                  # surround depth = visible reveal (glass sits at w = 0.02)


def win_module(kind, H):
    """Window bay in bay-local coords: u centred on 0, z from the sill (0) to the head (H), w outward.
    pair: two 1.05 m lights with a 0.45 m pier (1908 paired bays); single: one 1.25 m light (1950 wings);
    punch: 1.5 m light, thin surround (2001 tower, NE block). Brick surround DR proud = the reveal; green sash bars
    (mullion + transom) on dark glass; cast-stone sill nose."""
    key = f"FAC_Win_{kind}_{H:.2f}"
    if key in MODS:
        return MODS[key]
    ww, pier, f = {"pair": (1.05, 0.45, 0.14), "single": (1.25, 0.0, 0.14), "punch": (1.5, 0.0, 0.10),
                   "slim": (0.95, 0.0, 0.12), "tall3": (1.6, 0.0, 0.14), "panel": (1.25, 0.0, 0.14)}[kind]
    n = 2 if kind == "pair" else 1
    Wt = n * ww + (n - 1) * pier
    x0 = -Wt / 2
    ops = [(x0 + i * (ww + pier), x0 + i * (ww + pier) + ww) for i in range(n)]
    mb = MB()
    br = "MAT_BuffBrick"
    o0, o1 = x0 - f, -x0 + f
    # surround front faces (around and between the lights) + outer edges
    mb.rect_w(o0, x0, 0, H, DR, 1, br)
    mb.rect_w(-x0, o1, 0, H, DR, 1, br)
    mb.rect_w(o0, o1, H, H + f, DR, 1, br)
    for i in range(n - 1):
        mb.rect_w(ops[i][1], ops[i + 1][0], 0, H, DR, 1, br)
    mb.face([(o0, 0, 0), (o0, DR, 0), (o0, DR, H + f), (o0, 0, H + f)], (-1, 0, 0), br)
    mb.face([(o1, 0, 0), (o1, DR, 0), (o1, DR, H + f), (o1, 0, H + f)], (1, 0, 0), br)
    mb.rect_z(o0, o1, 0, DR, H + f, 1, br)
    wb = 0.05 if kind == "panel" else 0.02                # back plane: recessed stone panel or glass
    for a, b in ops:                                       # reveals
        mb.face([(a, wb, 0), (a, DR, 0), (a, DR, H), (a, wb, H)], (1, 0, 0), br)
        mb.face([(b, wb, 0), (b, DR, 0), (b, DR, H), (b, wb, H)], (-1, 0, 0), br)
        mb.rect_z(a, b, wb, DR, H, -1, br)
        if kind == "panel":                                # blank recessed cast-stone panel (mid wing top floor)
            mb.rect_w(a, b, 0, H, wb, 1, "MAT_CastStone")
            continue
        mb.rect_w(a, b, 0, H, 0.02, 1, "MAT_Glass")
        if kind == "tall3":                                # 3 x 3 lights
            for k in (1, 2):
                um = a + (b - a) * k / 3
                mb.rect_w(um - 0.035, um + 0.035, 0, H, 0.06, 1, "MAT_WindowFrameGreen")
                zt = H * k / 3
                mb.rect_w(a, b, zt - 0.035, zt + 0.035, 0.065, 1, "MAT_WindowFrameGreen")
            continue
        um = (a + b) / 2
        mb.rect_w(um - 0.035, um + 0.035, 0, H, 0.06, 1, "MAT_WindowFrameGreen")
        zt = H - min(0.75, H * 0.35)
        mb.rect_w(a, b, zt - 0.035, zt + 0.035, 0.065, 1, "MAT_WindowFrameGreen")
    mb.box(o0 - 0.04, o1 + 0.04, 0.0, DR + 0.06, -0.12, 0.0, "MAT_CastStone", "FTDLR")   # sill
    me = mb.mesh(key)
    MODS[key] = me
    return me


STYLE = {
    # storey grid z0 + k * pitch (Mall level 20.0 is a floor; north grade ~ -1), sill offset, light height, bay pitch
    "1908": dict(z0=0.2, pitch=4.0, sill=0.95, H=2.45, bay=4.2, kind="pair", short=1.3),
    "1950": dict(z0=0.2, pitch=4.0, sill=0.95, H=2.30, bay=3.6, kind="single", short=1.3),
    "2001": dict(z0=0.4, pitch=4.6, sill=1.0, H=2.30, bay=3.1, kind="punch", short=None),
    "ne": dict(z0=0.2, pitch=4.0, sill=1.0, H=2.20, bay=3.0, kind="punch", short=None),
}
BSTYLE = {"M_BarWest": "1908", "M_BarEast": "1908", "M_NWWing": "1908", "M_NEWing": "1908", "M_EastBlock": "1908",
          "M_EastMiddle": "1908", "M_EastBlock_CrossGable": "1908", "M_SWWing": "1950", "M_SMidWing": "1950",
          "M_WestTower": "2001", "M_NEFlat": "ne", "M_NEStrip_NorthEnd": "ne"}
SIDEKEY = {"S": "S", "N": "N", "E": "E", "W": "W"}


def ground_out(fr, u):
    """terrain a wall bay must clear: the max of the DEM 0.3, 1.0 and 2.0 m out (review defect 10: the DEM 0.3 m out
    is lower than the terrain 1-2 m out on sloping walks, and bottom rows were cut by it)."""
    return max(gz(*W(*fr.g(u, d))) for d in (0.3, 1.0, 2.0))


def profile(b, fr, inset):
    """low(u) / high(u) of the exposed wall along a frame, sampled every 0.25 m.
    On an inset (eave) side the wall sits OVH inside the lidar edge, so a neighbouring block that starts at the eave
    line is OVH further out: cover() is probed both 0.3 m out and OVH + 0.3 m out (review defect 5)."""
    us = np.arange(0.125, fr.L, 0.25)
    lo, hi = [], []
    for u in us:
        pu, pv = fr.g(u, 0.3)
        g = ground_out(fr, u)
        c = cover(pu, pv, me=b, du=fr.n[0], dv=fr.n[1])
        if inset:
            c = max(c, cover(*fr.g(u, OVH + 0.3), me=b, du=fr.n[0], dv=fr.n[1]))
        lo.append(max(g, c))
        qu, qv = fr.g(u, -0.05)
        hi.append(soff(b.name, qu, qv) if inset else b.h(qu, qv))
    return us, np.array(lo), np.array(hi)


def span_ok(us, lo, hi, a, bb, zlo, zhi):
    m = (us >= a) & (us <= bb)
    if not m.any():
        return False
    return bool(np.all(lo[m] <= zlo) and np.all(hi[m] >= zhi))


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


BAND_GAPS = {}                               # (block, side) -> [(u0, u1)] where belt and plinth break (doors)


def gapped(mb, u0, u1, w0, w1, z0, z1, m, sides, gaps):
    """mb.box split around the door gaps along u."""
    pieces = [(u0, u1)]
    for g0, g1 in gaps:
        nxt = []
        for a, c in pieces:
            if g1 <= a or g0 >= c:
                nxt.append((a, c))
                continue
            if g0 > a:
                nxt.append((a, g0))
            if g1 < c:
                nxt.append((g1, c))
        pieces = nxt
    for a, c in pieces:
        if c - a > 0.05:
            mb.box(a, c, w0, w1, z0, z1, m, sides)


def bands(b, fr, us, lo, hi, inset, key, M):
    """stone water table at Mall level, stone plinth at grade, terra-cotta frieze under the soffit (eave sides)."""
    mb = MB()
    step = 0.25
    gaps = BAND_GAPS.get((b.name, fr.side), ())
    # Mall-level belt / water table 19.95..20.35
    for run in runs_of([(u, l <= 19.95 and h >= 21.0) for u, l, h in zip(us, lo, hi)]):
        if len(run) >= 4:
            gapped(mb, run[0] - step / 2, run[-1] + step / 2, 0, 0.07, 19.95, 20.35, "MAT_CastStone", "FTDLR", gaps)
    # plinth at grade (where the wall meets the ground, not a roof): runs of similar ground level. It runs from below the
    # ground at the wall foot to 0.75 above the outer ground (lo uses the max of the DEM 0.3 / 1 / 2 m out).
    cur = None
    for u, l, h in zip(us, lo, hi):
        g = ground_out(fr, u)
        gw = gz(*W(*fr.g(u, 0.3)))
        ok = abs(l - g) < 0.05 and h > l + 3
        if ok and cur is not None and abs(g - cur[2]) < 0.3:
            cur[1] = u
            cur[3] = min(cur[3], gw)
            continue
        if cur is not None and cur[1] - cur[0] >= 0.75:
            gapped(mb, cur[0] - step / 2, cur[1] + step / 2, 0, 0.05, cur[3] - 0.4, cur[2] + 0.75, "MAT_CastStone", "FTLR", gaps)
        cur = [u, u, g, gw] if ok else None
    if cur is not None and cur[1] - cur[0] >= 0.75:
        gapped(mb, cur[0] - step / 2, cur[1] + step / 2, 0, 0.05, cur[3] - 0.4, cur[2] + 0.75, "MAT_CastStone", "FTLR", gaps)
    if inset:
        for run in runs_of([(u, l < h - 2.0) for u, l, h in zip(us, lo, hi)]):
            if len(run) >= 4:
                zt = float(min(hi[(us >= run[0]) & (us <= run[-1])]))
                mb.box(run[0] - step / 2, run[-1] + step / 2, 0, 0.04, zt - 1.15, zt - 0.70, "MAT_TerraCottaBand", "FTDLR")
    emit(f"FAC_{b.name[2:]}_{fr.side}_Bands", mb, M, "DETAIL", collide=False)


def louvre_band(name, fr, ua, ub, za, zb, key):
    mb = MB()
    mb.box(ua, ub, 0, 0.06, za, zb, "MAT_Louvre", "FTDLR")
    k = 0
    z = za + 0.15
    while z < zb - 0.1 and k < 12:
        mb.box(ua, ub, 0.06, 0.10, z, z + 0.05, "MAT_Louvre", "FTD")
        z += 0.25
        k += 1
    return emit(name, mb, fr.M, key, collide=False)


AVOID = {}                                   # (block, side) -> [(u0, u1, z0, z1)] kept clear of windows (entrances)
_cg = BY["M_EastBlock_CrossGable"]
_fe = Frame(_cg.r, "E")
E_UC = _fe.L / 2
E_G = round(max(gz(*W(*_fe.g(E_UC + d, 1.5))) for d in (-1.5, 0, 1.5)), 2)
# Street View Jun 2013 (frontal, review defect 3): a two-storey arch (crown ~g_e + 6) with only one row of 5 single
# lights high in the gable and a medallion in the pediment. The grid bays are kept off the whole gable face (the arch
# zone is u +- 2.6, z <= g_e + 6.8; the rows above it are replaced by the hand-placed top row in "entrances").
E_R, E_PIER = 1.7, 0.45
AVOID[(_cg.name, "E")] = [(E_UC - 2.6, E_UC + 2.6, -99, E_G + 6.8), (-1e9, 1e9, -99, 99)]
BAND_GAPS[(_cg.name, "E")] = [(E_UC - E_R - E_PIER - 0.05, E_UC + E_R + E_PIER + 0.05)]


def _mall_door_u():
    fr_ = Frame(body_rect(BY["M_SWWing"]), "S")
    S_ = STYLE["1950"]
    n_ = int((fr_.L - 2.4) // S_["bay"]) + 1
    return [fr_.L / 2 + (i - (n_ - 1) / 2) * S_["bay"] for i in range(n_)][3]


MALL_UD = _mall_door_u()
BAND_GAPS[("M_SWWing", "S")] = [(MALL_UD - 1.1, MALL_UD + 1.1)]

# per-row overrides of the storey grid (review defect 9; Street View Nov 2017 / Jun 2013):
#   mid wing S face: the top floor (row 7) is blank recessed stone panels, not windows
#   mid wing W face (over the forecourt): tall 3 x 3-light windows on the forecourt floor (row 5), and a large dark
#   louvre panel high on the face (row 7, first bay from the north)
ROWSPEC = {("M_SMidWing", "S"): {7: dict(kind="panel")},
           ("M_SMidWing", "W"): {5: dict(kind="tall3", sill=0.45, H=3.0), 7: dict(louvre=(0,))}}
WW = {"pair": 2.83, "single": 1.53, "punch": 1.70, "slim": 1.19, "tall3": 1.88, "panel": 1.53}


def windows(b, fr, us, lo, hi, inset, st, M, key, skip=()):
    """Place window bays where the wall is exposed; runs of equal bays become one arrayed object."""
    L = fr.L
    S = STYLE[st]
    ww = {"pair": 2.83, "single": 1.53, "punch": 1.70}[S["kind"]]
    n = int((L - 2.4) // S["bay"]) + 1
    if n <= 0 or L < ww + 1.0:
        return 0
    cs = [L / 2 + (i - (n - 1) / 2) * S["bay"] for i in range(n)]
    cs = [c for c in cs if ww / 2 + 0.5 <= c <= L - ww / 2 - 0.5]
    top = 1.15 if inset else 0.6
    placed = 0
    for kk in range(-1, 12):
        fl = S["z0"] + kk * S["pitch"]
        sp = ROWSPEC.get((b.name, fr.side), {}).get(kk, {})
        kind = sp.get("kind", S["kind"])
        sill = fl + sp.get("sill", S["sill"])
        HH = sp.get("H", S["H"])
        wr = WW[kind]
        row = []
        for i, c in enumerate(cs):
            if (kk, i) in skip:
                row.append(None)
                continue
            a, bb = c - wr / 2 - 0.3, c + wr / 2 + 0.3
            if any(a < q1 and bb > q0 and sill < z1 and sill + HH > z0 for q0, q1, z0, z1 in AVOID.get((b.name, fr.side), ())):
                row.append(None)
                continue
            Hh = None
            if span_ok(us, lo, hi, a, bb, sill - 0.5, sill + HH + top):
                Hh = HH
            elif S["short"] and "H" not in sp and span_ok(us, lo, hi, a, bb, sill - 0.5, sill + S["short"] + top):
                Hh = S["short"]
            if Hh is not None and i in sp.get("louvre", ()):
                louvre_band(f"FAC_{b.name[2:]}_{fr.side}_W{kk}_{i}_Louvre", fr, c - 1.1, c + 1.1, sill - 0.2, sill + Hh + 0.2, key)
                placed += 1
                Hh = None
            row.append(Hh)
        # arrayed runs of consecutive bays with equal height
        i = 0
        while i < len(cs):
            if row[i] is None:
                i += 1
                continue
            j = i
            while j + 1 < len(cs) and row[j + 1] == row[i]:
                j += 1
            me = win_module(kind, row[i])
            place(f"FAC_{b.name[2:]}_{fr.side}_W{kk}_{i}", me, M, cs[i], 0, sill, key, j - i + 1, S["bay"])
            placed += j - i + 1
            i = j + 1
    return placed


FACE_OBJS = {}
for b in BL:
    st = BSTYLE.get(b.name)
    if st is None:
        continue
    br = body_rect(b) if b.name in INSET else b.r
    for sd in SIDES:
        fr = Frame(br, sd)
        inset = b.name in INSET and sd in INSET[b.name]
        us, lo, hi = profile(b, fr, inset)
        if not np.any(hi - lo > 2.0):
            continue
        skip = ()
        if b.name == "M_SWWing" and sd == "S":
            skip = ((5, 3),)                     # Mall door bay (see doors)
        cnt = windows(b, fr, us, lo, hi, inset, st, fr.M, SIDEKEY[sd], skip)
        REPORT["windows"][f"{b.name}:{sd}"] = cnt
        if st in ("1908", "1950"):
            bands(b, fr, us, lo, hi, inset, SIDEKEY[sd], fr.M)
        FACE_OBJS[(b.name, sd)] = (fr, us, lo, hi)


# ------------------------------------------------------------------ special elevations
def glass_wall(name, fr, ua, ub, za, zb, key, glass="MAT_GlassDark", pitch=1.5, rows=None, mull="MAT_MullionDark"):
    """curtain / strip glazing proud of the wall by 0.03 with a mullion grid."""
    mb = MB()
    mb.rect_w(ua, ub, za, zb, 0.03, 1, glass)
    n = max(1, int(round((ub - ua) / pitch)))
    for i in range(n + 1):
        u = ua + (ub - ua) * i / n
        mb.box(u - 0.04, u + 0.04, 0.03, 0.12, za, zb, mull, "FLR")
    zs = rows or [za, zb]
    for z in zs:
        mb.box(ua, ub, 0.03, 0.12, z - 0.04, z + 0.04, mull, "FTD")
    return emit(name, mb, fr.M, key, collide=False)


def exposed(b, sd, rect=None):
    fr = Frame(rect or b.r, sd)
    us, lo, hi = profile(b, fr, False)
    return fr, us, lo, hi


# NE lift/stair tower (M_NEPenthouse runs to grade on its east side): dark curtain wall on its east face
b = BY["M_NEPenthouse"]
fr, us, lo, hi = exposed(b, "E")
m = hi - lo > 2
if m.any():
    za = float(np.max(lo[m])) + 3.0
    glass_wall("FAC_NELiftTower_E_Curtain", fr, 1.4, fr.L - 1.4, za, float(np.min(hi[m])) - 1.2, "E",
               rows=list(np.arange(za, float(np.min(hi[m])) - 1.2, 4.0)) + [float(np.min(hi[m])) - 1.2])
for sd in "NS":
    fr, us, lo, hi = exposed(b, sd)
    for run in runs_of([(u, h - l > 2.5) for u, l, h in zip(us, lo, hi)]):
        if run[-1] - run[0] > 1.5:
            zl = float(max(lo[(us >= run[0]) & (us <= run[-1])])) + 0.6
            louvre_band(f"FAC_NEPenthouse_{sd}_Louvre", fr, run[0] + 0.4, run[-1] - 0.4, zl, min(zl + 1.6, float(min(hi)) - 0.5), sd)

# 2001 north stair projection: full-height glass strip on its north face
b = BY["M_WestTower_NorthStair"]
fr, us, lo, hi = exposed(b, "N")
glass_wall("FAC_TowerStair_N_Glass", fr, 0.5, fr.L - 0.5, float(np.median(lo)) + 0.4, float(np.min(hi)) - 0.8, "N",
           pitch=1.1, rows=list(np.arange(float(np.median(lo)) + 0.4, float(np.min(hi)) - 0.8, 4.6)))

# penthouses / monitor: louvre bands on the exposed faces
for name in ("M_WestTower_Penthouse", "M_EastMiddle_Monitor"):
    b = BY[name]
    for sd in SIDES:
        fr, us, lo, hi = exposed(b, sd)
        for run in runs_of([(u, h - l > 1.2) for u, l, h in zip(us, lo, hi)]):
            if run[-1] - run[0] > 1.2:
                m = (us >= run[0]) & (us <= run[-1])
                zl = float(max(lo[m])) + 0.3
                zh = float(min(hi[m])) - 0.35
                if zh - zl > 0.6:
                    louvre_band(f"FAC_{name[2:]}_{sd}_Louvre", fr, run[0] + 0.3, run[-1] - 0.3, zl, zh, sd)

# courtyard infill, north face (Street View Sep 2023): pale precast panels on a concrete base, one row of tall green
# windows (a door near the east end), louvre band near the top. Sawtooth steps facing north: north-light glazing.
INF = BY["M_Infill_NorthParapet"]                       # same u range as the infill, top 10.3 = the face top
fr = Frame(INF.r, "N")
us, lo, hi = profile(INF, fr, False)
g0 = float(np.median([gz(*W(*fr.g(u, 1.0))) for u in us]))
zt = float(np.min(hi))
pm = MB()
pm.rect_w(0.0, fr.L, g0 + 2.4, zt, 0.04, 1, "MAT_WhitePanel")
pm.box(0.0, fr.L, 0.0, 0.06, g0 - 0.5, g0 + 2.4, "MAT_Concrete", "FTLR")
for k in range(1, int(fr.L / 1.25)):                                      # panel joints
    pm.rect_w(k * 1.25 - 0.012, k * 1.25 + 0.012, g0 + 2.4, zt, 0.045, 1, "MAT_Concrete")
for z in np.arange(g0 + 2.4 + 1.25, zt, 1.25):
    pm.rect_w(0.0, fr.L, z - 0.012, z + 0.012, 0.045, 1, "MAT_Concrete")
emit("FAC_Infill_N_Panels", pm, fr.M, "N", collide=False)
nwin = int((fr.L - 2.0) // 2.5)
cs = [fr.L / 2 + (i - (nwin - 1) / 2) * 2.5 for i in range(nwin)]
DOOR_I = 2                                                                 # 3rd bay from the east end
# The door floor follows the ground in front of the door, not the face's median grade (it was 0.15-0.47 m under the
# DEM): max DEM 0-1.5 m out across the door + 0.15. The landing sits at that floor and side steps run down toward the
# lower ground (the DEM falls to the west here: -0.3 at 1 m out, 2 m west of the door, vs +0.1 to the east).
wm = MB()
dst = MB()
for i, c in enumerate(cs):
    a, bb = c - 0.6, c + 0.6
    if i == DOOR_I:
        zf = max(gz(*W(*fr.g(c + du, w))) for du in (-0.6, 0.0, 0.6) for w in (0.0, 0.5, 1.0, 1.5)) + 0.15
        g_lo = {sg: min(gz(*W(*fr.g(c + sg * 2.4, w))) for w in (0.4, 0.8, 1.2)) for sg in (-1, 1)}
        ssg = min(g_lo, key=g_lo.get)
        wm_door = (a, bb)
        wm.rect_w(a, bb, zf, zf + 2.4, 0.065, 1, "MAT_DoorGreen")
        wm.rect_w(a + 0.1, bb - 0.1, zf + 2.4, zf + 3.15, 0.065, 1, "MAT_Glass")
        wm.rect_w(a + 0.15, bb - 0.15, zf + 1.1, zf + 2.15, 0.07, 1, "MAT_Glass")
        g_land = min(gz(*W(*fr.g(c + du, w))) for du in (-1.3, 0.0, 1.3) for w in (0.0, 0.8, 1.6))
        dst.box(a - 0.7, bb + 0.7, 0.0, 1.6, g_land - 0.4, zf, "MAT_Concrete", "FTLR")             # landing
        nst = max(1, int(math.ceil((zf - g_lo[ssg]) / 0.17)))
        rise = (zf - g_lo[ssg]) / nst
        e0 = bb + 0.7 if ssg > 0 else a - 0.7
        for kk in range(1, nst + 1):                                                           # side steps
            s0, s1 = sorted((e0 + ssg * 0.3 * (kk - 1), e0 + ssg * 0.3 * kk))
            dst.box(s0, s1, 0.0, 1.6, g_lo[ssg] - 0.4, zf - rise * kk, "MAT_Concrete", "FT" + ("R" if ssg > 0 else "L"))
        REPORT["infill_door"] = dict(floor=round(zf, 2), steps=nst, side="west" if ssg > 0 else "east", foot=round(g_lo[ssg], 2))
        continue
    wm.rect_w(a, bb, g0 + 2.9, g0 + 5.6, 0.05, 1, "MAT_Glass")
    for uu in (a, c, bb):
        wm.box(uu - 0.04, uu + 0.04, 0.05, 0.11, g0 + 2.9, g0 + 5.6, "MAT_WindowFrameGreen", "FLR")
    for z in (g0 + 2.9, g0 + 4.0, g0 + 5.0, g0 + 5.6):
        wm.box(a, bb, 0.05, 0.11, z - 0.04, z + 0.04, "MAT_WindowFrameGreen", "FTD")
    wm.box(a - 0.05, bb + 0.05, 0.04, 0.14, g0 + 2.82, g0 + 2.9, "MAT_WhitePanel", "FTD")
emit("FAC_Infill_N_Windows", wm, fr.M, "N", collide=False)
emit("FAC_Infill_N_DoorSteps", dst, fr.M, "N", collide=True)
louvre_band("FAC_Infill_N_Louvre", fr, 0.4, fr.L - 0.4, zt - 2.3, zt - 1.2, "N")
REPORT["infill_N"] = dict(grade=round(g0, 2), top=round(zt, 2), door_world=[round(c, 2) for c in (fr.M @ V(cs[DOOR_I], 0, 0))[:2]])
for name in ("M_Infill_S", "M_Infill_M"):
    b = BY[name]
    fr, us, lo, hi = exposed(b, "N")
    m = hi - lo > 0.8
    if m.any():
        glass_wall(f"FAC_{name[2:]}_N_Sawtooth", fr, 0.3, fr.L - 0.3, float(np.max(lo[m])) + 0.15, float(np.min(hi[m])) - 0.12,
                   "N", glass="MAT_GlassLight", pitch=1.6)

# ------------------------------------------------------------------ entrances
SIGNS = []
# (1) east entrance pavilion = the east gable of the east block (Street View Jun 2013, frontal; review defect 3):
#     a two-storey round arch (R 1.7, spring g_e + 4.3, crown g_e + 6.0) in a deep stone surround with a keystone,
#     tall glazed doors to g_e + 2.7 under a transom bar and a tall radial fanlight; a full-width flight of 5 risers
#     (0.18 x 0.35) with three handrails down to the walk ~0.9 m lower; one row of 5 single lights high in the gable
#     and a round stone medallion in the pediment; the blue name plaque right (north) of the arch at door-head height.
CG = BY["M_EastBlock_CrossGable"]
fr = Frame(CG.r, "E")
uc, g_e = E_UC, E_G
R, PIER = E_R, E_PIER
zf = g_e + 0.04                                       # landing / door floor (DEM 21.39-21.52 over the landing)
zs = g_e + 4.3                                        # spring line
z_tr = g_e + 2.7                                      # transom
em = MB()
ring = [(uc + R * math.cos(t), zs + R * math.sin(t)) for t in np.linspace(math.pi, 0, 13)]
outer = [(uc + (R + PIER) * math.cos(t), zs + (R + PIER) * math.sin(t)) for t in np.linspace(math.pi, 0, 13)]
D_ = 0.35
for i in range(12):                                   # voussoir ring front + intrados + extrados
    (a0, z0), (a1, z1) = ring[i], ring[i + 1]
    (b0, y0), (b1, y1) = outer[i], outer[i + 1]
    em.face([(a0, D_, z0), (a1, D_, z1), (b1, D_, y1), (b0, D_, y0)], (0, 1, 0), "MAT_CastStone")
    em.face([(a0, 0.02, z0), (a1, 0.02, z1), (a1, D_, z1), (a0, D_, z0)], (uc - (a0 + a1) / 2, 0, zs - (z0 + z1) / 2), "MAT_CastStone")
    em.face([(b0, 0, y0), (b1, 0, y1), (b1, D_, y1), (b0, D_, y0)], ((b0 + b1) / 2 - uc, 0, (y0 + y1) / 2 - zs), "MAT_CastStone")
for sgn in (-1, 1):                                   # jambs (from below the landing to the spring)
    ua, ub = sorted((uc + sgn * R, uc + sgn * (R + PIER)))
    em.box(ua, ub, 0.0, D_, zf - 0.05, zs, "MAT_CastStone", "FLR")
    em.box(ua - 0.05, ub + 0.05, 0.0, D_ + 0.05, zs - 0.25, zs, "MAT_CastStone", "FTDLR")   # impost
em.box(uc - 0.22, uc + 0.22, D_, D_ + 0.08, zs + R - 0.1, zs + R + PIER + 0.1, "MAT_CastStone", "FTDLR")   # keystone
NLEAF = 4                                             # tall glazed doors (green frames)
lw = 2 * R / NLEAF
em.rect_w(uc - R, uc + R, zf, z_tr, 0.04, 1, "MAT_DoorGreen")
for k in range(NLEAF):
    l0 = uc - R + k * lw
    em.rect_w(l0 + 0.12, l0 + lw - 0.12, zf + 0.45, z_tr - 0.15, 0.045, 1, "MAT_Glass")
em.rect_w(uc - R, uc + R, zs - 0.03, zs + 0.03, 0.05, 1, "MAT_WindowFrameGreen")         # spring bar
em.rect_w(uc - R, uc + R, z_tr - 0.07, z_tr + 0.07, 0.05, 1, "MAT_WindowFrameGreen")      # transom bar
em.rect_w(uc - R, uc + R, z_tr + 0.07, zs, 0.03, 1, "MAT_Glass")                         # fanlight: lower panes
em.face([(p[0], 0.03, p[1]) for p in ring], (0, 1, 0), "MAT_Glass")                       # fanlight: half round
for k in range(1, NLEAF):                                                                  # muntins
    um = uc - R + k * lw
    em.rect_w(um - 0.035, um + 0.035, z_tr + 0.07, zs, 0.05, 1, "MAT_WindowFrameGreen")
for k in range(1, 6):                                                                      # radial bars
    t = math.pi * k / 6
    em.face([(uc - 0.04, 0.05, zs), (uc + 0.04, 0.05, zs), (uc + R * math.cos(t) + 0.03, 0.05, zs + R * math.sin(t)),
             (uc + R * math.cos(t) - 0.03, 0.05, zs + R * math.sin(t))], (0, 1, 0), "MAT_WindowFrameGreen")
# one row of 5 single lights at the top floor of the gable + a round stone medallion in the pediment
_hi = [CG.h(*fr.g(u, -0.05)) for u in np.linspace(0.1, fr.L - 0.1, 41)]
E_EAVE, E_RIDGE = min(_hi), max(_hi)
HT = 2.2
sill_t = max(0.2 + 4.0 * k + 0.95 for k in range(12) if 0.2 + 4.0 * k + 0.95 + HT + 0.5 <= E_EAVE)
place("FAC_EastBlock_CrossGable_E_TopRow", win_module("slim", HT), fr.M, uc - 2 * 1.6, 0, sill_t, "E", 5, 1.6)
z_med = E_EAVE + 0.85
for rr, w0, w1 in ((0.6, 0.0, 0.10), (0.38, 0.10, 0.16)):
    pts = [(uc + rr * math.cos(t), z_med + rr * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]]
    em.face([(p[0], w1, p[1]) for p in pts], (0, 1, 0), "MAT_CastStone")
    for i in range(16):
        (a0, z0), (a1, z1) = pts[i], pts[(i + 1) % 16]
        em.face([(a0, w0, z0), (a1, w0, z1), (a1, w1, z1), (a0, w1, z0)], ((a0 + a1) / 2 - uc, 0, (z0 + z1) / 2 - z_med), "MAT_CastStone")
emit("FAC_East_Entrance", em, fr.M, "E", collide=False)
# landing + 5 risers (0.18 x 0.35), full pavilion width; collide (walkable)
SW_ = 3.0                                             # half width of the flight
LAND = 2.4                                            # landing depth (DEM is flat at ~21.5 for 2 m out)
NR, RISE, TREAD = 5, 0.18, 0.35
z_foot = zf - NR * RISE
stp = MB()
stp.box(uc - SW_, uc + SW_, 0.0, LAND, z_foot - 0.5, zf, "MAT_CastStone", "FTLR")
for k in range(1, NR):
    stp.box(uc - SW_, uc + SW_, LAND + TREAD * (k - 1), LAND + TREAD * k, z_foot - 0.5, zf - RISE * k, "MAT_CastStone", "FTLR")
emit("FAC_East_Steps", stp, fr.M, "E", collide=True)
# three handrails (DETAIL): posts on the landing and at the foot, sloped rail between, short level return on the landing
rl = MB()
w_top, w_bot = LAND - 0.25, LAND + TREAD * (NR - 1) + 0.25


def rail_bar(mb, u, w0, z0, w1, z1, t, m):
    h = t / 2
    mb.face([(u - h, w0, z0 + h), (u + h, w0, z0 + h), (u + h, w1, z1 + h), (u - h, w1, z1 + h)], (0, 0, 1), m)
    mb.face([(u - h, w0, z0 - h), (u + h, w0, z0 - h), (u + h, w1, z1 - h), (u - h, w1, z1 - h)], (0, 0, -1), m)
    mb.face([(u - h, w0, z0 - h), (u - h, w1, z1 - h), (u - h, w1, z1 + h), (u - h, w0, z0 + h)], (-1, 0, 0), m)
    mb.face([(u + h, w0, z0 - h), (u + h, w1, z1 - h), (u + h, w1, z1 + h), (u + h, w0, z0 + h)], (1, 0, 0), m)


for ur in (uc - SW_ + 0.15, uc, uc + SW_ - 0.15):
    rail_bar(rl, ur, w_top - 0.6, zf + 0.9, w_top, zf + 0.9, 0.05, "MAT_RailSteel")
    rail_bar(rl, ur, w_top, zf + 0.9, w_bot, z_foot + 0.9, 0.05, "MAT_RailSteel")
    for wp, zp in ((w_top - 0.6, zf), (w_top, zf), (w_bot, z_foot)):
        rl.box(ur - 0.025, ur + 0.025, wp - 0.025, wp + 0.025, zp, zp + 0.9, "MAT_RailSteel", "FBLR")
emit("FAC_East_StepRails", rl, fr.M, "DETAIL", collide=False)
sg = MB()
sg.box(uc + R + PIER + 0.45, uc + R + PIER + 1.25, 0.0, 0.04, g_e + 1.7, g_e + 2.3, "MAT_SignPanel", "FTDLR")
so = emit("SIGN_1", sg, fr.M, "E", collide=False)
so["text"] = "Doherty Hall"
SIGNS.append(so.name)
REPORT["east_entrance"] = dict(grade=g_e, floor=round(zf, 2), foot=round(z_foot, 2), spring=round(zs, 2),
                               crown=round(zs + R, 2), top_row_sill=sill_t, medallion=round(z_med, 2),
                               world=[round(c, 2) for c in (fr.M @ V(uc, 0, 0))[:2]],
                               dem_foot=[round(gz(*W(*fr.g(uc + du, w_bot))), 2) for du in (-2.5, 0, 2.5)])

# (2) Mall door in the SW 1950 wing's south face (Street View Nov 2017): green door, stone surround, at Mall level
b = BY["M_SWWing"]
fr, us, lo, hi = FACE_OBJS[("M_SWWing", "S")]
S = STYLE["1950"]
n = int((fr.L - 2.4) // S["bay"]) + 1
cs = [fr.L / 2 + (i - (n - 1) / 2) * S["bay"] for i in range(n)]
ud = cs[3]
assert abs(ud - MALL_UD) < 1e-6
# sill from the walk in front (DEM 18.95 / 18.90 / 18.84 at 1 / 2 / 3 m out; it was hard-coded 20.05 and floated 1.1 m)
zd = max(gz(*W(*fr.g(ud + du, w))) for du in (-0.8, 0.0, 0.8) for w in (1.0, 2.0, 3.0)) + 0.12
dm = MB()
dm.box(ud - 1.05, ud + 1.05, 0.0, 0.22, zd - 0.3, zd + 3.0, "MAT_CastStone", "FTLR")
dm.box(ud - 1.2, ud + 1.2, 0.22, 0.75, zd - 0.45, zd, "MAT_CastStone", "FTLR")                      # threshold slab
dm.rect_w(ud - 0.8, ud + 0.8, zd, zd + 2.45, 0.226, 1, "MAT_DoorGreen")
dm.rect_w(ud - 0.7, ud + 0.7, zd + 2.5, zd + 2.9, 0.226, 1, "MAT_Glass")
for du in (-0.4, 0.4):
    dm.rect_w(ud + du - 0.25, ud + du + 0.25, zd + 1.1, zd + 2.2, 0.23, 1, "MAT_Glass")
dm.box(ud - 1.4, ud + 1.4, 0.22, 0.42, zd + 3.0, zd + 3.15, "MAT_CastStone", "FTDLR")
emit("FAC_SWWing_S_MallDoor", dm, fr.M, "S", collide=False)
REPORT["mall_door"] = dict(sill=round(zd, 2), world=[round(c, 2) for c in (fr.M @ V(ud, 0, 0))[:2]])

# ------------------------------------------------------------------ forecourt green roof, slot rails, arch ring
FC = BY["M_Forecourt"]
z_fc = FC.h(0, 0)
# DSM (1 m): the planted roof is flat at 20.0-20.1 right up to the walls; its Mall edge is a raised kerb/planter wall
# at v -285...-283 (20.3-20.5) above the Mall walk (19.1). No parapets inside (a 0.85 m wall at v -277.6 in the first
# draft made 7 model-only verify cells and is not in the DSM).
# The planted surface is the deck's own top face (an overlay even 3 cm higher tips one verify cell over the DEM pit).
_fo = bpy.data.objects["M_Forecourt"].data
if "MAT_GreenRoof" not in [m.name for m in _fo.materials]:
    _fo.materials.append(bpy.data.materials["MAT_GreenRoof"])
_gi = [m.name for m in _fo.materials].index("MAT_GreenRoof")
for _p in _fo.polygons:
    if _p.normal.z > 0.9:
        _p.material_index = _gi
pw = MB(mapf=lambda u, v, z: G3(u, v, z))


def gbox(mb, u0, u1, v0, v1, z0, z1, m, top=True):
    if top:
        mb.face([(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)], (0, 0, 1), m)
    mb.face([(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)], (0, -1, 0), m)
    mb.face([(u0, v1, z0), (u1, v1, z0), (u1, v1, z1), (u0, v1, z1)], (0, 1, 0), m)
    mb.face([(u0, v0, z0), (u0, v1, z0), (u0, v1, z1), (u0, v0, z1)], (-1, 0, 0), m)
    mb.face([(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)], (1, 0, 0), m)


# Mall edge retaining wall (DSM top 20.45): buff brick with a 0.1 m cast-stone coping and small vent grilles
# (Street View Jun 2013; review defect 6). The top stays at 20.45 so no verify cell moves.
gbox(pw, FC.r[0], FC.r[1], -284.6, FC.r[2] + 0.02, 18.6, 20.35, "MAT_BuffBrick", top=False)
gbox(pw, FC.r[0], FC.r[1], -284.6, FC.r[2] + 0.02, 20.35, 20.45, "MAT_CastStone")
vg = MB(mapf=lambda u, v, z: G3(u, v, z))
for uu in np.linspace(FC.r[0] + 3.0, FC.r[1] - 3.0, 4):
    zg = max(gz(*W(uu + d, -285.4)) for d in (-0.4, 0.4))
    if zg + 0.95 < 20.2:
        gbox(vg, uu - 0.35, uu + 0.35, -284.63, -284.6, zg + 0.45, zg + 0.85, "MAT_Louvre")
emit("FAC_Forecourt_WallVents", vg, Matrix.Identity(4), "DETAIL", collide=False)
# slot: parapet at the north end of the north deck (the deck ends at a ~12 m drop to the infill roofs)
ND = BY["M_Slot_NorthDeck"]
gbox(pw, ND.r[0], ND.r[1], ND.r[3] - 0.25, ND.r[3], ND.h(0, 0), ND.h(0, 0) + 1.05, "MAT_Concrete")
emit("FAC_Forecourt_Parapets", pw, Matrix.Identity(4), "S", collide=True)
# arch ring (cast stone) on the bridge's south and north faces
ar = MB(mapf=lambda u, v, z: G3(u, v, z))
for vv, sgn in ((SB.r[2], -1), (SB.r[3], 1)):
    for i in range(12):
        (a0, z0), (a1, z1) = arch[i], arch[i + 1]
        k0 = ((a0 - UM) / (UM - UA), (z0 - Z_SPRING) / (Z_CROWN - Z_SPRING))
        k1 = ((a1 - UM) / (UM - UA), (z1 - Z_SPRING) / (Z_CROWN - Z_SPRING))
        o0 = (a0 + 0.4 * k0[0], z0 + 0.4 * k0[1])
        o1 = (a1 + 0.4 * k1[0], z1 + 0.4 * k1[1])
        w = vv + sgn * 0.05
        ar.face([(a0, w, z0), (a1, w, z1), (o1[0], w, o1[1]), (o0[0], w, o0[1])], (0, sgn, 0), "MAT_CastStone")
emit("FAC_Slot_ArchRing", ar, Matrix.Identity(4), "DETAIL", collide=False)

# ------------------------------------------------------------------ roofs: standing-seam ribs on every pitched plane
rib = MB(mapf=lambda u, v, z: G3(u, v, z))
RIB_P, RIB_W, RIB_H = 0.55, 0.04, 0.04
nrib = 0


def top_h(b, u, v):
    """height of block b's roof surface over (u, v) (caps keep the full rect)."""
    return b.h(u, v)


def rib_seg(b, P, p0, p1):
    global nrib
    a, pb, pc = P
    (u0, v0), (u1, v1) = p0, p1
    L = math.hypot(u1 - u0, v1 - v0)
    if L < 0.6:
        return
    du, dv = (u1 - u0) / L, (v1 - v0) / L
    su, sv = -dv * RIB_W / 2, du * RIB_W / 2
    z0, z1 = a + pb * u0 + pc * v0, a + pb * u1 + pc * v1
    A = [(u0 - su, v0 - sv), (u1 - su, v1 - sv)]
    B_ = [(u0 + su, v0 + sv), (u1 + su, v1 + sv)]
    for (pa, pq), sg in ((A, -1), (B_, 1)):
        rib.face([(pa[0], pa[1], z0 - 0.01), (pq[0], pq[1], z1 - 0.01), (pq[0], pq[1], z1 + RIB_H), (pa[0], pa[1], z0 + RIB_H)],
                 (-dv * sg, du * sg, 0), "MAT_SeamRoofGrey")
    rib.face([(A[0][0], A[0][1], z0 + RIB_H), (A[1][0], A[1][1], z1 + RIB_H), (B_[1][0], B_[1][1], z1 + RIB_H),
              (B_[0][0], B_[0][1], z0 + RIB_H)], (0, 0, 1), "MAT_SeamRoofGrey")
    nrib += 1


for b in BL:
    if b.rm != "MAT_RoofTile" or not b.pitched:
        continue
    u0, u1, v0, v1 = b.r
    for P in b.P:
        a, pb, pc = P
        g = math.hypot(pb, pc)
        if g < 0.05:                                # the 0.09-0.10 low-hip plateaus of the 1950 wings are seamed too
            continue
        d = (-pb / g, -pc / g)                      # downslope
        p = (-d[1], d[0])
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        R = math.hypot(u1 - u0, v1 - v0) / 2 + 1
        t = -R + RIB_P / 2
        while t < R:
            pts = []
            s_ = -R
            while s_ <= R:
                uu, vv = cu + p[0] * t + d[0] * s_, cv + p[1] * t + d[1] * s_
                ok = b.has(uu, vv, -0.08)
                if ok:
                    zz = a + pb * uu + pc * vv
                    ok = zz <= b.h(uu, vv) + 1e-6
                    if ok:
                        for o in BL:
                            if o is not b and o.name not in SKIP_COVER and o.has(uu, vv, 0.05) and o.h(uu, vv) > zz - 0.02:
                                ok = False
                                break
                pts.append((uu, vv) if ok else None)
                s_ += 0.25
            run = []
            for q in pts + [None]:
                if q is not None:
                    run.append(q)
                elif run:
                    rib_seg(b, P, run[0], run[-1])
                    run = []
            t += RIB_P
emit("ROOF_SeamRibs", rib, Matrix.Identity(4), "DETAIL", collide=False)

# ------------------------------------------------------------------ rooftop mechanical from the lidar DSM (flat roofs)
FLAT = [b for b in BL if not b.pitched and b.rm == "MAT_RoofMembrane" and (b.r[1] - b.r[0]) > 3 and (b.r[3] - b.r[2]) > 3]
cells = {}
nx, ny, cs_ = _dsm["nx"], _dsm["ny"], _dsm["cell"]
for j in range(ny):
    for i in range(nx):
        x, y = _dsm["x0"] + i * cs_, _dsm["y0"] + j * cs_
        u, v = G(x, y)
        tops = [o for o in BL if o.has(u, v)]
        if not tops:
            continue
        o = max(tops, key=lambda q: q.h(u, v))
        if o not in FLAT or not o.has(u, v, -1.2):
            continue
        dz = _dsm["z"][j * nx + i] - o.h(u, v)
        if 0.6 <= dz <= 6.0:
            cells[(i, j)] = (_dsm["z"][j * nx + i], o.h(u, v))
mech = MB(mapf=lambda x, y, z: Vector((x, y, z)))
used = set()
nbox = 0
for (i, j) in sorted(cells):
    if (i, j) in used:
        continue
    zt, zb = cells[(i, j)]
    k = i
    while (k + 1, j) in cells and (k + 1, j) not in used and abs(cells[(k + 1, j)][0] - zt) < 0.5:
        k += 1
    for q in range(i, k + 1):
        used.add((q, j))
    ztop = max(cells[(q, j)][0] for q in range(i, k + 1)) - 0.05
    x0, x1 = _dsm["x0"] + (i - 0.45) * cs_, _dsm["x0"] + (k + 0.45) * cs_
    y0, y1 = _dsm["y0"] + (j - 0.45) * cs_, _dsm["y0"] + (j + 0.45) * cs_
    z0 = zb - 0.05
    mech.face([(x0, y0, ztop), (x1, y0, ztop), (x1, y1, ztop), (x0, y1, ztop)], (0, 0, 1), "MAT_MetalPanel")
    mech.face([(x0, y0, z0), (x1, y0, z0), (x1, y0, ztop), (x0, y0, ztop)], (0, -1, 0), "MAT_MetalPanel")
    mech.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, ztop), (x0, y1, ztop)], (0, 1, 0), "MAT_MetalPanel")
    mech.face([(x0, y0, z0), (x0, y1, z0), (x0, y1, ztop), (x0, y0, ztop)], (-1, 0, 0), "MAT_MetalPanel")
    mech.face([(x1, y0, z0), (x1, y1, z0), (x1, y1, ztop), (x1, y0, ztop)], (1, 0, 0), "MAT_MetalPanel")
    nbox += 1
emit("ROOF_MechUnits", mech, Matrix.Identity(4), "ROOFS", collide=False)
REPORT["mech_cells"] = len(cells)
REPORT["mech_boxes"] = nbox
REPORT["ribs"] = nrib

coll("DETAIL")["cm_collide"] = 0

# ------------------------------------------------------------------ report + save
dg = bpy.context.evaluated_depsgraph_get()
tot = 0
per = {}
for cn in ["DOHERTY_HALL_MASSING"] + list(KEYS.values()):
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
print("SIGNS", SIGNS)
print("REPORT", json.dumps(REPORT, default=str))
bpy.ops.wm.save_mainfile()

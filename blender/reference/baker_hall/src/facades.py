"""Baker Hall PASS 2: facades + roofs. Re-runnable; run in background Blender after massing.py:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/baker_hall.blend \
        --python blender/reference/baker_hall/src/facades.py

Rebuilds BAKER_HALL > BAKER_HALL_FACADE_{NORTH,SOUTH,EAST,WEST}, BAKER_HALL_ROOFS, BAKER_HALL_TRIM_DETAIL, re-applies the
massing edits below and saves the .blend. The block list (rectangles + lidar roof planes) is read from massing.py
itself, so the two scripts never drift apart. Plan numbers are in the campus grid G (TH = -15.04), as in massing.py.

Evidence (viewed only, never saved): Google Maps 3D obliques from the Mall (N), Frew St (S) and above; Street View
Nov 2017 from the N1/N2 Mall courtyard and from the east plaza facing the entrance; Street View Nov 2024 from Frew St.
  - pale cream-buff Hornbostel brick, cast-stone plinth and belt courses; deep overhanging eaves with a green-painted
    cornice/fascia on brackets; pale grey standing-seam metal roofs (NOT clay tile) on every pitched plane
  - Mall and Frew St wings (N1-N3, S1, S2): two tall storeys over a low plinth: large rectangular multi-light windows,
    stone belt, then tall round-arched windows with fanlights on the upper floor; 3 bays on each end face
  - bar faces in the courtyards: three rows of rectangular windows + a row of small attic windows in the frieze
  - cross-gables over every wing axis: pediment gables with a small window (oculus here)
  - S3 (taller, later-looking wing; Street View Nov 2024 frontal from Frew St): smooth pale cream walls, a thin flat
    light-grey eave slab (no brackets), a continuous ribbon of top-storey windows under it, two floors of wide 3-light
    windows, and a dark red-brown brick base storey partly below the Frew St sidewalk with small basement lights
  - east pavilion (faces Hunt Library): central pedimented frontispiece with a red-brick tympanum, a two-storey
    round-arched entrance (glazed doors, fanlight, brick intrados) between stone pilasters, tall windows either side,
    a stone entablature below the attic windows; the hipped side blocks have round-arched ground-floor windows;
    entrance at plaza grade (herringbone brick paving, no steps)

Massing edits (idempotent: every edited object is rebuilt from the massing.py constants on each run):
  - EAVES. Lidar wall lines are roof edges. On each exposed eave side the wall moves in by OVH under a cap that keeps
    the full lidar roof (green fascia, dark soffit), as on Doherty / Smith. The bar's north eave strips between the
    wings (NorthEave*, NorthLip) are pure overhang: they become caps only, so the bar's north brick face sits at
    V_WALL_N = -356.6 (massing NOTES §3). B3's NorthShelf is a projecting bay (review defect 4): it keeps a body with
    its own north wall under a normal 0.9 m cap.
  - Materials renamed to the shared vocabulary (MAT_BuffBrick, MAT_SeamRoofGrey).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
HERE = ROOT / "blender/reference/baker_hall"
PARENT = "BAKER_HALL"

# ------------------------------------------------------------------ massing constants (read from massing.py)
_src = (HERE / "src/massing.py").read_text(encoding="utf-8")
NS = {"math": math, "np": np}
exec(_src[_src.index("\nTH = "):_src.index("\nMATS = {")], NS)
TH, W, ROOF_LIFT, BLOCKS, ZBOT = NS["TH"], NS["W"], NS["ROOF_LIFT"], NS["BLOCKS"], NS["ZBOT"]
V_WALL_N, U_W = NS["V_WALL_N"], NS["U_W"]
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


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


# Neighbours. Porter Hall's OSM outline carries the same ~+7.7 m u offset as Baker's (its shared edge is at u 76.3,
# the lidar party wall at 68.6), so it is shifted back before it is used as cover (NOTES §2).
PORTER_SHIFT = 7.7
NEIGH = []
for _n in _ref["neighbors"]:
    ring = [tuple(p) for p in _n["outer"]]
    if _n.get("name") == "Porter Hall":
        ring = [W(G(x, y)[0] - PORTER_SHIFT, G(x, y)[1]) for x, y in ring]
    NEIGH.append((ring, _n["top"]))


# ------------------------------------------------------------------ blocks
class Blk:
    def __init__(s, name, rect, planes, wm, rm):
        u0, u1, v0, v1 = rect
        s.name, s.wm, s.rm = name, wm, rm
        s.r = (min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1))
        s.br = s.r                                   # body rect (walls); None = cap only
        s.soff = None                                # soffit plane (a, b, c) when the block has a cap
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

    def has_body(s, u, v):
        if s.br is None:
            return False
        u0, u1, v0, v1 = s.br
        return u0 <= u <= u1 and v0 <= v <= v1

    def sz(s, u, v):
        a, b, c = s.soff
        return a + b * u + c * v


BL = [Blk(*b) for b in BLOCKS]
BY = {b.name: b for b in BL}


def ncover(u, v):
    best = -1e9
    x, y = W(u, v)
    for ring, top in NEIGH:
        if pip(x, y, ring):
            best = max(best, top)
    return best


def cover(u, v, me=None, du=0.0, dv=0.0, full=False):
    """Highest solid over G point (u, v) from the other blocks' bodies (full=True: whole lidar rects) and the
    neighbours; (du, dv) adds a second neighbour probe 1.3 m further out (ragged OSM party lines)."""
    best = ncover(u + du * 1.3, v + dv * 1.3) if (du or dv) else -1e9
    for b in BL:
        if b is me:
            continue
        if (b.has(u, v) if full else b.has_body(u, v)):
            best = max(best, b.h(u, v))
    return max(best, ncover(u, v))


def cap_clip(u, v, me=None, sd=None, fu=None, fv=None):
    """(lowest soffit, overhang) of another block's overhanging cap over (u, v): the wall below it stops there.
    overhang = distance from the wall face point (fu, fv) to that cap's outer edge on side sd."""
    z, d = 1e9, 0.0
    for b in BL:
        if b is me or b.soff is None:
            continue
        if b.has(u, v) and not b.has_body(u, v) and b.sz(u, v) < z:
            z = b.sz(u, v)
            if sd is not None:
                d = {"N": b.r[3] - fv, "S": fv - b.r[2], "E": b.r[1] - fu, "W": fu - b.r[0]}[sd]
    return z, d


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


mat("MAT_BuffBrick", (0.80, 0.72, 0.56), 0.85)          # pale cream-buff Hornbostel brick (Street View; Baker is paler than Doherty)
mat("MAT_SeamRoofGrey", (0.64, 0.64, 0.60), 0.55, 0.3)  # pale grey standing-seam roofs (Google 3D obliques)
mat("MAT_CorniceGreen", (0.20, 0.34, 0.28), 0.55, 0.2)  # green-painted cornice / fascia / brackets (Street View)
mat("MAT_Soffit", (0.20, 0.25, 0.22), 0.7)              # dark green eave soffit
mat("MAT_CastStone", (0.80, 0.77, 0.69), 0.85)          # plinth, belts, sills, arch rings, pilasters, entablature
mat("MAT_TerraCottaBand", (0.70, 0.64, 0.53), 0.8)      # frieze band under the cornice
mat("MAT_FrameTerracotta", (0.62, 0.42, 0.27), 0.8)     # red-brick tympanum + entrance arch intrados (Street View)
mat("MAT_Glass", (0.11, 0.14, 0.15), 0.08, 0.2, cull=False)
mat("MAT_WindowFrameGreen", (0.10, 0.22, 0.17), 0.5)    # dark green multi-light sashes
mat("MAT_DoorGreen", (0.12, 0.24, 0.19), 0.5)
mat("MAT_RailSteel", (0.16, 0.17, 0.18), 0.5, 0.6)
mat("MAT_SignPanel", (0.10, 0.10, 0.11), 0.4)
mat("MAT_Concrete", (0.62, 0.61, 0.58), 0.9)
mat("MAT_MetalPanel", (0.70, 0.71, 0.71), 0.5, 0.3)    # S3 thin flat eave slab (shared name/colour)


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


def arc_pts(cu, cz, r, a0, a1, n):
    return [(cu + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


# ------------------------------------------------------------------ collections
KEYS = {"S": "BAKER_HALL_FACADE_SOUTH", "N": "BAKER_HALL_FACADE_NORTH", "E": "BAKER_HALL_FACADE_EAST",
        "W": "BAKER_HALL_FACADE_WEST", "ROOFS": "BAKER_HALL_ROOFS", "DETAIL": "BAKER_HALL_TRIM_DETAIL"}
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


SWAP = {"MAT_Brick": "MAT_BuffBrick", "MAT_RoofTile": "MAT_SeamRoofGrey"}


def set_mesh(obj_name, bm, mats):
    o = bpy.data.objects[obj_name]
    me = bpy.data.meshes.new(obj_name)
    bm.to_mesh(me)
    for m in mats:
        me.materials.append(bpy.data.materials[SWAP.get(m, m)])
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

    def fu(s, gu, gv):
        """wall-u of a G point."""
        return (gu - s.g0[0]) * s.t[0] + (gv - s.g0[1]) * s.t[1]


# ------------------------------------------------------------------ build
clear_colls()
REPORT = {"inset": {}, "windows": {}, "datum": {}}
OVH = 0.9                        # eave overhang (Street View: deep bracketed cornice, ~1 m)
NO_EAVE = ("Cross", "Chimney", "Flue")
FLAT_EAVE = {"M_B1_SouthShelf": "S", "M_B2_SouthShelf": "S", "M_B3_SouthEave": "S", "M_S3_Gutter": "WE",
             "M_B1_NorthLip": "N", "M_B2_NorthLip": "N", "M_B3_NorthShelf": "N"}
NORTH_STRIPS = ("NorthEave", "NorthLip")   # bar north overhang between the wings: wall at V_WALL_N
S3_BLOCKS = ("M_S3", "M_S3_Deck", "M_S3_Ridge", "M_S3_Gutter")   # later wing: thin flat slab eave, no green cornice
S3_SLAB = 0.25


def ovh(b, sd):
    if sd == "N" and any(k in b.name for k in NORTH_STRIPS):
        return b.r[3] - V_WALL_N
    return OVH


# ---- 1. which eave sides are exposed (wall moves in under a cap); full lidar rects, before any edit
INSET = {}
for b in BL:
    if any(k in b.name for k in NO_EAVE):
        continue
    sides = {}
    eaves = []
    for sd in SIDES:
        fr = Frame(b.r, sd)
        nu, nv = fr.n
        falls = any(-(pb * nu + pc * nv) > 0.2 for _, pb, pc in b.P) or sd in FLAT_EAVE.get(b.name, "")
        if any(k in b.name for k in NORTH_STRIPS) and sd != "N":
            falls = False                              # the strips only overhang the bar's north wall
        if not falls:
            continue
        us = np.linspace(0.6, fr.L - 0.6, max(4, int(fr.L / 0.5)))
        ze = [b.h(*fr.g(u, -0.05)) for u in us]
        e = float(np.median(ze))
        exp = np.mean([cover(*fr.g(u, 0.3), me=b, du=fr.n[0], dv=fr.n[1], full=True) < e - 1.2 for u in us])
        REPORT["inset"].setdefault(b.name, {})[sd] = (round(e, 2), round(float(exp), 2))
        if exp >= 0.5:
            sides[sd] = ovh(b, sd)
            mu, mv = fr.g(fr.L / 2, 0)
            eaves.append((mu, mv, e - (S3_SLAB if b.name in S3_BLOCKS else 0.35)))
    if not sides:
        continue
    INSET[b.name] = sides
    if len(eaves) == 1:
        b.soff = (eaves[0][2], 0.0, 0.0)
    elif len(eaves) == 2 and (abs(eaves[0][0] - eaves[1][0]) < 1 or abs(eaves[0][1] - eaves[1][1]) < 1):
        if abs(eaves[0][0] - eaves[1][0]) < 1:          # opposite N/S pair -> slope in v
            c = (eaves[1][2] - eaves[0][2]) / (eaves[1][1] - eaves[0][1])
            b.soff = (eaves[0][2] - c * eaves[0][1], 0.0, c)
        else:
            bb = (eaves[1][2] - eaves[0][2]) / (eaves[1][0] - eaves[0][0])
            b.soff = (eaves[0][2] - bb * eaves[0][0], bb, 0.0)
    elif len(eaves) == 2:
        b.soff = (min(p[2] for p in eaves), 0.0, 0.0)
    else:
        A = np.array([[1, p[0], p[1]] for p in eaves])
        sol, *_ = np.linalg.lstsq(A, np.array([p[2] for p in eaves]), rcond=None)
        b.soff = tuple(float(x) for x in sol)
    u0, u1, v0, v1 = b.r
    br = (u0 + sides.get("W", 0), u1 - sides.get("E", 0), v0 + sides.get("S", 0), v1 - sides.get("N", 0))
    b.br = br if (br[1] - br[0] > 0.05 and br[3] - br[2] > 0.05) else None

# ---- 2. rebuild the inset blocks: body (inset rect, up to the soffit) + cap (full rect, soffit .. roof)
#      + fillers in the strip where another block touches the inset side
for name, sides in INSET.items():
    b = BY[name]
    a_, sb, sc = b.soff
    soffH = ((sb, sc, -1.0), -a_)                     # z >= soffit
    soffT = ((-sb, -sc, 1.0), a_)                     # z <= soffit
    bm = bmesh.new()
    if b.br is not None:
        convex_into(bm, rect_H(b.br, b.zbot) + [soffT] + plane_H(b.P))
    cr = (b.r[0] + (0.02 if "W" in sides else 0), b.r[1] - (0.02 if "E" in sides else 0),
          b.r[2] + (0.02 if "S" in sides else 0), b.r[3] - (0.02 if "N" in sides else 0))
    cap = convex_into(bm, rect_H(cr, b.zbot) + [soffH] + plane_H(b.P))
    fill = []
    for sd, d in sides.items():
        fr = Frame(b.r, sd)
        us = np.arange(0.25, fr.L, 0.5)
        runs = []
        for u in us:
            pu, pv = fr.g(u, 0.3)
            hit = None
            for o in BL:
                if o is not b and o.has(pu, pv) and not any(k in o.name for k in NORTH_STRIPS):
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
            ztop = min(min(o.h(*fr.g(u, 0.3)) for u in uu), min(b.sz(*fr.g(u, -0.4)) for u in uu))
            pa, pb = fr.g(max(ua, 0), 0), fr.g(min(ub, fr.L), 0)
            qa, qb = fr.g(max(ua, 0), -d - 0.02), fr.g(min(ub, fr.L), -d - 0.02)
            us_ = [p[0] for p in (pa, pb, qa, qb)]
            vs_ = [p[1] for p in (pa, pb, qa, qb)]
            fill += convex_into(bm, rect_H((min(us_), max(us_), min(vs_), max(vs_)), b.zbot, ztop))
            REPORT["inset"].setdefault(name + "_fill", []).append((sd, key, round(ua, 1), round(ub, 1), round(ztop, 2)))
    mats = ([b.wm, b.rm, "MAT_Soffit", "MAT_CorniceGreen"] if name not in S3_BLOCKS
            else ["MAT_CastStone", b.rm, "MAT_MetalPanel", "MAT_MetalPanel"])
    cap_set = set(cap)
    for f in bm.faces:
        n = f.normal
        c = f.calc_center_median()
        cu, cv = G(c.x, c.y)
        if n.z > 0.3:
            f.material_index = 1
        elif n.z < -0.9:
            f.material_index = 2 if f in cap_set else 0
        else:
            f.material_index = 0
            if f in cap_set:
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
    if b.br is None:
        b.zbot = min(b.sz(u, v) for u in b.r[:2] for v in b.r[2:])

# ---- 3. material vocabulary on the massing
mcoll = bpy.data.collections["BAKER_HALL_MASSING"]
for o in mcoll.objects:
    me = o.data
    for i, m in enumerate(me.materials):
        if m is not None and m.name in SWAP:
            me.materials[i] = bpy.data.materials[SWAP[m.name]]
    box_uv(me)
for n in ("MAT_Brick", "MAT_RoofTile"):
    m = bpy.data.materials.get(n)
    if m is not None and m.users == 0:
        bpy.data.materials.remove(m)


# ------------------------------------------------------------------ window modules (shared mesh data)
MODS = {}
DR = 0.15                                  # surround depth = visible reveal (glass sits at w = 0.02)
WIDTH = {"rect": 1.5, "tall": 1.2, "small": 0.9, "arch": 1.8, "wide": 2.2}
FRAME = "MAT_WindowFrameGreen"


def rect_module(kind, H, br="MAT_BuffBrick"):
    """Rectangular window: wall-material surround DR proud (the reveal), glass, green sash bars, cast-stone sill.
    rect: 1.5 m, mullion + transom (big multi-light windows); tall: 1.2 m, mullion + 2 transoms; small: attic light;
    wide: 2.2 m 3-light (S3), two mullions + transom."""
    key = f"FAC_Win_{kind}_{H:.2f}" + ("" if br == "MAT_BuffBrick" else "_" + br[4:])
    if key in MODS:
        return MODS[key]
    ww, f = WIDTH[kind], 0.14
    a, b = -ww / 2, ww / 2
    mb = MB()
    o0, o1 = a - f, b + f
    mb.rect_w(o0, a, 0, H, DR, 1, br)
    mb.rect_w(b, o1, 0, H, DR, 1, br)
    mb.rect_w(o0, o1, H, H + f, DR, 1, "MAT_CastStone")              # flat stone lintel
    mb.face([(o0, 0, 0), (o0, DR, 0), (o0, DR, H + f), (o0, 0, H + f)], (-1, 0, 0), br)
    mb.face([(o1, 0, 0), (o1, DR, 0), (o1, DR, H + f), (o1, 0, H + f)], (1, 0, 0), br)
    mb.rect_z(o0, o1, 0, DR, H + f, 1, "MAT_CastStone")
    mb.face([(a, 0.02, 0), (a, DR, 0), (a, DR, H), (a, 0.02, H)], (1, 0, 0), br)
    mb.face([(b, 0.02, 0), (b, DR, 0), (b, DR, H), (b, 0.02, H)], (-1, 0, 0), br)
    mb.rect_z(a, b, 0.02, DR, H, -1, br)
    mb.rect_w(a, b, 0, H, 0.02, 1, "MAT_Glass")
    if kind == "wide":
        for mu in (-ww / 6, ww / 6):
            mb.rect_w(mu - 0.035, mu + 0.035, 0, H, 0.06, 1, FRAME)
    elif kind != "small" or H > 1.0:
        mb.rect_w(-0.035, 0.035, 0, H, 0.06, 1, FRAME)
    zs = [H - min(0.8, H * 0.3)] if kind in ("rect", "wide") else [H / 3, 2 * H / 3] if kind == "tall" else []
    for zt in zs:
        mb.rect_w(a, b, zt - 0.035, zt + 0.035, 0.065, 1, FRAME)
    mb.box(o0 - 0.04, o1 + 0.04, 0.0, DR + 0.06, -0.12, 0.0, "MAT_CastStone", "FTDLR")   # sill
    me = mb.mesh(key)
    MODS[key] = me
    return me


ARCN = 8


def arch_module(H):
    """Round-arched window (upper floor of the wings, ground floor of the pavilion): 1.8 m light, rectangle H then a
    semicircle; brick jambs DR proud, cast-stone archivolt + keystone, glass, mullion, transom at the springing,
    three fanlight bars, stone sill."""
    key = f"FAC_Win_arch_{H:.2f}"
    if key in MODS:
        return MODS[key]
    r = WIDTH["arch"] / 2
    f = 0.16
    mb = MB()
    br, st = "MAT_BuffBrick", "MAT_CastStone"
    mb.rect_w(-r - f, -r, 0, H, DR, 1, br)
    mb.rect_w(r, r + f, 0, H, DR, 1, br)
    mb.face([(-r - f, 0, 0), (-r - f, DR, 0), (-r - f, DR, H), (-r - f, 0, H)], (-1, 0, 0), br)
    mb.face([(r + f, 0, 0), (r + f, DR, 0), (r + f, DR, H), (r + f, 0, H)], (1, 0, 0), br)
    mb.face([(-r, 0.02, 0), (-r, DR, 0), (-r, DR, H), (-r, 0.02, H)], (1, 0, 0), br)
    mb.face([(r, 0.02, 0), (r, DR, 0), (r, DR, H), (r, 0.02, H)], (-1, 0, 0), br)
    P1 = arc_pts(0, H, r, math.pi, 0, ARCN)
    P2 = arc_pts(0, H, r + f, math.pi, 0, ARCN)
    for i in range(ARCN):
        p, q, p2, q2 = P1[i], P1[i + 1], P2[i], P2[i + 1]
        mb.face([(p[0], DR, p[1]), (q[0], DR, q[1]), (q2[0], DR, q2[1]), (p2[0], DR, p2[1])], (0, 1, 0), st)
        mb.face([(p2[0], 0, p2[1]), (q2[0], 0, q2[1]), (q2[0], DR, q2[1]), (p2[0], DR, p2[1])],
                ((p2[0] + q2[0]) / 2, 0, (p2[1] + q2[1]) / 2 - H), st)
        mb.face([(p[0], 0.02, p[1]), (q[0], 0.02, q[1]), (q[0], DR, q[1]), (p[0], DR, p[1])],
                (-(p[0] + q[0]) / 2, 0, H - (p[1] + q[1]) / 2), br)
    mb.box(-0.16, 0.16, DR, DR + 0.05, H + r - 0.08, H + r + f + 0.06, st, "FTDLR")      # keystone
    mb.rect_w(-r, r, 0, H, 0.02, 1, "MAT_Glass")
    mb.face([(0, 0.02, H)] + [(p[0], 0.02, p[1]) for p in P1], (0, 1, 0), "MAT_Glass")
    mb.rect_w(-0.035, 0.035, 0, H, 0.06, 1, FRAME)
    mb.rect_w(-r, r, H - 0.04, H + 0.04, 0.065, 1, FRAME)
    for k in (1, 2, 3):
        t = math.pi * k / 4
        c, s = math.cos(t), math.sin(t)
        mb.face([(-0.03 * s, 0.06, H + 0.03 * c), (0.03 * s, 0.06, H - 0.03 * c),
                 (r * c + 0.03 * s, 0.06, H + r * s - 0.03 * c), (r * c - 0.03 * s, 0.06, H + r * s + 0.03 * c)],
                (0, 1, 0), FRAME)
    mb.rect_w(-r, r, H * 0.5 - 0.035, H * 0.5 + 0.035, 0.065, 1, FRAME)
    mb.box(-r - f - 0.04, r + f + 0.04, 0.0, DR + 0.06, -0.12, 0.0, st, "FTDLR")          # sill
    me = mb.mesh(key)
    MODS[key] = me
    return me


def module(kind, H, br="MAT_BuffBrick"):
    return arch_module(H) if kind == "arch" else rect_module(kind, H, br)


def wtop(kind, H):
    return H + (WIDTH["arch"] / 2 + 0.22 if kind == "arch" else 0.14)


# ------------------------------------------------------------------ storey grids (offsets above the block datum)
#   rows: (sill offset, light height, kind); belts: (z0, z1) offsets; frieze: band offset below the soffit;
#   attic: a row of small lights in the frieze right under the cornice brackets (inset sides only)
#   court: the bar walls in the Mall courtyards and the Frew St yards (review defect 2, Street View Nov 2017): two tall
#     rows lined up with the wings' storeys, a short squarer top row right under the cornice, belt level with the wings'
#   s3: the later S3 wing (defect 3): basement lights in a red-brick base, two rows of wide 3-light windows, a ribbon
#     row under the slab eave (built separately), no frieze or brackets; walls MAT_CastStone (smooth pale cream)
STYLE = {
    "wing": dict(bay=5.0, rows=[(1.3, 2.9, "rect"), (6.4, 2.4, "arch")], belts=[(5.5, 5.8)], frieze=1.05, attic=False),
    "bar": dict(bay=3.4, rows=[(1.0, 2.6, "rect"), (5.0, 2.6, "rect"), (9.0, 2.5, "rect")], belts=[(4.3, 4.55)],
                frieze=2.0, attic=True),
    "court": dict(bay=3.8, rows=[(0.9, 3.6, "rect"), (6.0, 3.6, "rect"), (11.0, 2.2, "rect")], belts=[(5.3, 5.6)],
                  frieze=0.85, attic=False),
    "s3": dict(bay=5.0, rows=[(0.6, 0.9, "small", "MAT_FrameTerracotta"), (3.8, 2.8, "wide", "MAT_CastStone"),
                              (7.8, 2.8, "wide", "MAT_CastStone")], belts=[], frieze=0.0, attic=False, base=3.2),
    "pav": dict(bay=3.6, rows=[(0.9, 2.3, "arch"), (5.4, 2.6, "rect")], belts=[(4.55, 4.85), (9.0, 9.6)],
                frieze=2.0, attic=True),
}
BSTYLE = {"M_B1": "court", "M_B2": "court", "M_B3": "court", "M_B3_NorthShelf": "court", "M_S3": "s3",
          "M_N1": "wing", "M_N2": "wing", "M_N3": "wing", "M_S1": "wing", "M_S2": "wing",
          "M_B4": "pav", "M_EW": "pav"}
SIDEKEY = {"S": "S", "N": "N", "E": "E", "W": "W"}
ATTIC_H, ATTIC_DROP = 0.85, 1.45
BRK_H = 0.22                                         # cornice bracket depth under the soffit


def ground_out(fr, u):
    """terrain a wall bay must clear: the max of the DEM 0.3, 1.0 and 2.0 m out."""
    return max(gzu(*fr.g(u, d)) for d in (0.3, 1.0, 2.0))


DATUM = {}
for b in BL:
    if b.name in BSTYLE:
        gs = [gzu(*Frame(b.r, sd).g(u, 1.5)) for sd in SIDES for u in np.linspace(0.5, Frame(b.r, sd).L - 0.5, 9)]
        DATUM[b.name] = round(float(np.median(gs)), 2)
DATUM["M_B3_NorthShelf"] = DATUM["M_B3"]          # the bay's floors are the bar's floors
REPORT["datum"] = DATUM


def profile(b, fr, inset, d):
    """low(u) / high(u) of the exposed wall along a body frame, sampled every 0.25 m. lo: ground or the other blocks
    (probed 0.3 m out of the wall and 0.3 m out of the lidar edge on an inset side); hi: own soffit / roof, clipped by
    another block's overhanging cap. clip: True where that other cap (not this block's own soffit) sets hi."""
    us = np.arange(0.125, fr.L, 0.25)
    lo, hi, capd, clip = [], [], [], []
    for u in us:
        pu, pv = fr.g(u, 0.3)
        c = max(ground_out(fr, u), cover(pu, pv, me=b, du=fr.n[0], dv=fr.n[1]))
        if inset:
            c = max(c, cover(*fr.g(u, d + 0.3), me=b, du=fr.n[0], dv=fr.n[1]))
        lo.append(c)
        qu, qv = fr.g(u, -0.05)
        z = b.sz(qu, qv) if inset else b.h(qu, qv)
        zc, dc = cap_clip(pu, pv, me=b, sd=fr.side, fu=fr.g(u)[0], fv=fr.g(u)[1])
        hi.append(min(z, zc))
        capd.append(dc if zc < z else 0.0)
        clip.append(bool(zc < z - 0.05))
    return us, np.array(lo), np.array(hi), np.array(capd), np.array(clip)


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


AVOID = {}                                   # (block, side) -> [(u0, u1, z0, z1)] kept clear of windows (doors)
BAND_GAPS = {}                               # (block, side) -> [(u0, u1)] where belt and plinth break (doors)
PLINTH_GAPS = {}                             # (block, side) -> [(u0, u1)] plinth only, under a ground-row window
_PR = {}


def plinth_runs(b, fr, us, lo, hi, step=0.25):
    """[(u0, u1, z_bottom, z_top)] of the cast-stone plinth: runs where the wall stands on the ground (not a roof),
    0.9 m above the outer ground at the run start; a run breaks where the ground steps 0.3 m. Shared by windows()
    (the ground row's sill clears it, review defect 5) and bands() (draws it)."""
    key = (b.name, fr.side)
    if key in _PR:
        return _PR[key]
    out, cur = [], None
    for u, l, h in zip(us, lo, hi):
        g = ground_out(fr, u)
        gw = gzu(*fr.g(u, 0.3))
        ok = abs(l - g) < 0.05 and h > l + 3
        if ok and cur is not None and abs(g - cur[2]) < 0.3:
            cur[1] = u
            cur[3] = min(cur[3], gw)
            continue
        if cur is not None and cur[1] - cur[0] >= 0.75:
            out.append((cur[0] - step / 2, cur[1] + step / 2, cur[3] - 0.4, cur[2] + 0.9))
        cur = [u, u, g, gw] if ok else None
    if cur is not None and cur[1] - cur[0] >= 0.75:
        out.append((cur[0] - step / 2, cur[1] + step / 2, cur[3] - 0.4, cur[2] + 0.9))
    _PR[key] = out
    return out


def ribbon(name, fr, ua, ub, z0, z1, key):
    """S3 top storey: one continuous band of glass under the slab eave, cast-stone jambs/head/sill, frames every ~1.1 m."""
    mb = MB()
    st = "MAT_CastStone"
    mb.rect_w(ua, ub, z0, z1, 0.02, 1, "MAT_Glass")
    mb.box(ua - 0.04, ub + 0.04, 0.0, DR + 0.06, z0 - 0.12, z0, st, "FTDLR")                  # sill
    mb.box(ua - 0.04, ub + 0.04, 0.0, DR, z1, z1 + 0.12, st, "FDLR")                         # head
    for e0, e1 in ((ua - 0.3, ua), (ub, ub + 0.3)):
        mb.box(e0, e1, 0.0, DR, z0, z1, st, "FLR")
    n = max(1, int(round((ub - ua) / 1.1)))
    for i in range(1, n):
        mu = ua + (ub - ua) * i / n
        mb.rect_w(mu - 0.04, mu + 0.04, z0, z1, 0.06, 1, FRAME)
    emit(name, mb, fr.M, key, collide=False)


def windows(b, fr, us, lo, hi, inset, st, key):
    """Place window bays where the wall is exposed; runs of equal bays become one arrayed object. The ground row
    rides up a sloping walk (up to 1 m) and clears the plinth top; where it cannot, the plinth breaks under the window.
    The attic row sits in the frieze under the cornice (inset sides only); style s3 adds the ribbon row."""
    S = STYLE[st]
    dat = DATUM[b.name]
    L = fr.L
    n = int((L - 2.4) // S["bay"]) + 1
    if n <= 0:
        return 0
    cs = [L / 2 + (i - (n - 1) / 2) * S["bay"] for i in range(n)]
    av = AVOID.get((b.name, fr.side), ())
    rows = [(dat + r[0],) + tuple(r[1:]) for r in S["rows"]]
    top_reg = max(r[0] + wtop(r[2], r[1]) for r in rows)
    specs = rows + ([None] if (S["attic"] and inset) else [])
    prs = plinth_runs(b, fr, us, lo, hi) if st != "s3" else []
    belt0 = dat + min([z0 for z0, _ in S["belts"]] + [99.0])
    placed = 0
    for kk, spec in enumerate(specs):
        kd0 = spec[2] if spec else "small"
        wmat = spec[3] if spec is not None and len(spec) > 3 else "MAT_BuffBrick"
        res = []
        pend = {}
        for c in cs:
            ww = WIDTH[kd0] + 0.6
            a, bb = c - ww / 2, c + ww / 2
            m = (us >= a) & (us <= bb)
            if a < 0.4 or bb > L - 0.4 or not m.any():
                res.append(None)
                continue
            if spec is not None:
                sill, Hh, kd = spec[:3]
                if kk == 0:
                    sill = max(sill, float(np.max(lo[m])) + 0.6)
                    if sill > spec[0] + 1.0:
                        res.append(None)
                        continue
                    pa, pb_ = c - WIDTH[kd] / 2 - 0.25, c + WIDTH[kd] / 2 + 0.25
                    ptop = max([zt for q0, q1, _, zt in prs if q0 < pb_ and q1 > pa] + [-1e9])
                    if ptop + 0.12 > sill:
                        if ptop + 0.12 <= spec[0] + 1.0 and ptop + 0.12 + wtop(kd, Hh) <= belt0 - 0.05:
                            sill = ptop + 0.12              # stone sill sits on the plinth
                        else:
                            pend[len(res)] = (pa, pb_)      # plinth breaks under this window
                    if sill + wtop(kd, Hh) > belt0 - 0.05:   # a walk-riding ground row stops under the belt
                        h2 = belt0 - 0.05 - (wtop(kd, Hh) - Hh) - sill
                        if h2 < 0.6 * Hh:
                            res.append(None)
                            pend.pop(len(res) - 1, None)
                            continue
                        Hh = round(h2, 2)
                margin = 0.9 if inset else 0.6
            else:
                sill, Hh, kd = float(np.min(hi[m])) - ATTIC_DROP, ATTIC_H, "small"
                if sill < top_reg + 0.6:
                    res.append(None)
                    continue
                margin = 0.3                            # top of the lintel stays under the brackets
            if any(a < q1 and bb > q0 and sill < z1 and sill + wtop(kd, Hh) > z0 for q0, q1, z0, z1 in av):
                res.append(None)
                continue
            if span_ok(us, lo, hi, a, bb, sill - 0.5, sill + wtop(kd, Hh) + margin):
                res.append((round(sill, 3), Hh, kd))
            else:
                res.append(None)
        for i, gp in pend.items():
            if res[i] is not None:
                PLINTH_GAPS.setdefault((b.name, fr.side), []).append(gp)
        i = 0
        while i < len(cs):
            if res[i] is None:
                i += 1
                continue
            j = i
            while j + 1 < len(cs) and res[j + 1] == res[i]:
                j += 1
            sill, Hh, kd = res[i]
            place(f"FAC_{b.name[2:]}_{fr.side}_W{kk}_{i}", module(kd, Hh, wmat), fr.M, cs[i], 0, sill, key, j - i + 1,
                  S["bay"])
            placed += j - i + 1
            i = j + 1
    if st == "s3":
        for run in runs_of([(u, l < top_reg - 0.5) for u, l in zip(us, lo)]):
            ua, ub = run[0] - 0.125 + 0.7, run[-1] + 0.125 - 0.7
            if ub - ua < 3.0:
                continue
            m = (us >= ua) & (us <= ub)
            z1 = float(np.min(hi[m])) - 0.25
            z0 = max(z1 - 1.25, top_reg + 0.4)
            if z1 - z0 < 0.6:
                continue
            ribbon(f"FAC_{b.name[2:]}_{fr.side}_Ribbon", fr, ua, ub, z0, z1, key)
            REPORT.setdefault("ribbons", []).append((b.name, fr.side, round(ua, 2), round(ub, 2), round(z0, 2), round(z1, 2)))
            placed += 1
    return placed


def gapped(mb, u0, u1, w0, w1, z0, z1, m, sides, gaps):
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


def sband(mb, ua, ub, za, zb, h, w, m):
    """band h tall whose bottom edge runs (ua, za) -> (ub, zb), w proud (follows a sloped soffit)."""
    mb.face([(ua, w, za), (ub, w, zb), (ub, w, zb + h), (ua, w, za + h)], (0, 1, 0), m)
    mb.face([(ua, 0, za + h), (ub, 0, zb + h), (ub, w, zb + h), (ua, w, za + h)], (0, 0, 1), m)
    mb.face([(ua, 0, za), (ub, 0, zb), (ub, w, zb), (ua, w, za)], (0, 0, -1), m)
    mb.face([(ua, 0, za), (ua, w, za), (ua, w, za + h), (ua, 0, za + h)], (-1, 0, 0), m)
    mb.face([(ub, 0, zb), (ub, w, zb), (ub, w, zb + h), (ub, 0, zb + h)], (1, 0, 0), m)


def cornice_runs(us, lo, hi, clip, own, jump=0.3):
    """index runs of exposed wall under one continuous soffit: on an own-eave side the samples clipped by another
    block's cap (the wing-corner strips) are dropped, and a run breaks wherever the soffit jumps > jump (review defect 1)."""
    ok = (lo < hi - 2.5) & (~clip if own else np.ones(len(us), bool))
    out, cur = [], []
    for i in range(len(us)):
        if ok[i] and cur and abs(hi[i] - hi[cur[-1]]) > jump:
            out.append(cur)
            cur = []
        if ok[i]:
            cur.append(i)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [r for r in out if len(r) >= 4]


def bands(b, fr, us, lo, hi, clip, inset, own, st, d):
    """plinth at grade (s3: red-brick base storey), stone belts, frieze band under the soffit, cornice brackets at the
    local soffit height, brick corner piers."""
    S = STYLE[st]
    dat = DATUM[b.name]
    mb = MB()
    step = 0.25
    gaps = BAND_GAPS.get((b.name, fr.side), ())
    for z0, z1 in S["belts"]:
        for run in runs_of([(u, l <= dat + z0 - 0.05 and h >= dat + z1 + 0.3) for u, l, h in zip(us, lo, hi)]):
            if len(run) >= 4:
                gapped(mb, run[0] - step / 2, run[-1] + step / 2, 0, 0.08, dat + z0, dat + z1, "MAT_CastStone", "FTDLR", gaps)
    pgaps = list(gaps) + PLINTH_GAPS.get((b.name, fr.side), [])
    for ua, ub, zb, zt in plinth_runs(b, fr, us, lo, hi):
        if st == "s3":
            gapped(mb, ua, ub, 0, 0.06, zb, dat + S["base"], "MAT_FrameTerracotta", "FTLR", gaps)
        else:
            gapped(mb, ua, ub, 0, 0.06, zb, zt, "MAT_CastStone", "FTLR", pgaps)
    nb = 0
    if inset and S["frieze"] > 0:
        top_head = dat + max(r[0] + wtop(r[2], r[1]) for r in S["rows"])
        for idx in cornice_runs(us, lo, hi, clip, own):
            uu, hh = us[idx], hi[idx]
            ua, ub = float(uu[0]) - step / 2, float(uu[-1]) + step / 2
            k1, k0 = np.polyfit(uu, hh, 1)
            za, zb = k0 + k1 * ua, k0 + k1 * ub
            fa, fb = za - S["frieze"] - 0.25, zb - S["frieze"] - 0.25
            sh = max(0.0, top_head + 0.1 - min(fa, fb))
            fa, fb = fa + sh, fb + sh
            if fa + 0.25 <= za - BRK_H - 0.02 and fb + 0.25 <= zb - BRK_H - 0.02:
                sband(mb, ua, ub, fa, fb, 0.25, 0.06, "MAT_TerraCottaBand")
            # cornice brackets (modillions) every ~0.9 m, each up to the local soffit, the full overhang deep
            k = int((ub - ua - 0.3) // 0.9)
            for i in range(k + 1):
                uc = ua + 0.15 + (ub - ua - 0.3) * (i / k if k else 0.5)
                zt = float(np.interp(uc, uu, hh))
                mb.box(uc - 0.07, uc + 0.07, 0, d - 0.12, zt - BRK_H, zt, "MAT_CorniceGreen", "FDLR")
                nb += 1
            # brick corner piers at the ends of a wing face run
            if st == "wing":
                zl = float(max(lo[idx]))
                for p0, p1 in ((ua, ua + 0.75), (ub - 0.75, ub)):
                    zt = min(float(np.interp(p0, uu, hh)), float(np.interp(p1, uu, hh)))
                    mb.box(p0, p1, 0, 0.07, zl - 0.3, zt - BRK_H, "MAT_BuffBrick", "FLR")
    emit(f"FAC_{b.name[2:]}_{fr.side}_Bands", mb, fr.M, "DETAIL", collide=False)
    return nb


# ------------------------------------------------------------------ doors (kept clear of the window grid)
# Street View Nov 2017 (N1/N2 courtyard): a green door in the bar's north wall next to N1, reached by the courtyard walk.
# The other courtyards are assumed to repeat it (same plan); a door into the S2/S3 Frew St yard (plaza) is assumed too.
DOORS = [("M_B1", "N", NS["N1U"][1] + 2.4), ("M_B2", "N", NS["N2U"][1] + 2.4),
         ("M_B3_NorthShelf", "N", NS["N3U"][1] + 2.4), ("M_B3", "S", 155.5)]
DOOR_FR = {}
for bn, sd, gu in DOORS:
    b = BY[bn]
    fr = Frame(b.br, sd)
    uc = fr.fu(gu, fr.g0[1])
    DOOR_FR[(bn, sd, gu)] = (fr, uc)
    AVOID.setdefault((bn, sd), []).append((uc - 1.4, uc + 1.4, -99, DATUM[bn] + 4.2))
    BAND_GAPS.setdefault((bn, sd), []).append((uc - 1.25, uc + 1.25))

# east frontispiece (M_EW east face): hand-built below; no grid there, and none of M_B4's east-face attic lights or
# belt across its span (review defect 7: the attic zone above the entablature is blank)
AVOID[("M_EW", "E")] = [(-1e9, 1e9, -99, 99)]
BAND_GAPS[("M_EW", "E")] = [(-1e9, 1e9)]          # the frontispiece has its own plinth and entablature (no belt across the arch)
_fb4 = Frame(BY["M_B4"].br, "E")
_q = sorted(_fb4.fu(BY["M_B4"].br[1], v) for v in (NS["V_EWS"], NS["V_EWN"]))
AVOID[("M_B4", "E")] = [(_q[0], _q[1], -99, 99)]
BAND_GAPS[("M_B4", "E")] = [(_q[0], _q[1])]

FACE = {}
NBRK = 0
for b in BL:
    st = BSTYLE.get(b.name)
    if st is None or b.br is None:
        continue
    sides = INSET.get(b.name, {})
    for sd in SIDES:
        if sd == "W" and abs(b.r[0] - U_W) < 0.05:
            continue                                   # Porter party wall: blank brick
        fr = Frame(b.br, sd)
        inset = sd in sides
        d = sides.get(sd, 0.0)
        us, lo, hi, capd, clip = profile(b, fr, inset, d)
        if not np.any(hi - lo > 2.0):
            continue
        ex = hi - lo > 2.5
        under = inset or (ex.any() and float(np.mean(capd[ex] > 0.3)) > 0.5)
        if not inset and under:
            d = float(np.median(capd[ex & (capd > 0.3)]))
        cnt = windows(b, fr, us, lo, hi, under, st, SIDEKEY[sd])
        REPORT["windows"][f"{b.name}:{sd}"] = cnt
        NBRK += bands(b, fr, us, lo, hi, clip, under, inset, st, d)
        FACE[(b.name, sd)] = (fr, us, lo, hi)
REPORT["brackets"] = NBRK


def door(name, fr, uc, zd, key, width=1.7):
    """green double door with a glazed transom in a cast-stone surround; low threshold slab (walkable)."""
    dm = MB()
    hw = width / 2
    dm.box(uc - hw - 0.3, uc + hw + 0.3, 0.0, 0.2, zd - 0.2, zd + 3.3, "MAT_CastStone", "FLR")
    dm.box(uc - hw - 0.45, uc + hw + 0.45, 0.0, 0.32, zd + 3.3, zd + 3.55, "MAT_CastStone", "FTDLR")   # cornice head
    dm.rect_w(uc - hw, uc + hw, zd, zd + 2.45, 0.205, 1, "MAT_DoorGreen")
    dm.rect_w(uc - 0.02, uc + 0.02, zd, zd + 2.45, 0.21, 1, "MAT_WindowFrameGreen")
    for du in (-hw / 2, hw / 2):
        dm.rect_w(uc + du - 0.25, uc + du + 0.25, zd + 1.0, zd + 2.2, 0.21, 1, "MAT_Glass")
    dm.rect_w(uc - hw, uc + hw, zd + 2.55, zd + 3.15, 0.205, 1, "MAT_Glass")
    dm.rect_w(uc - hw, uc + hw, zd + 2.45, zd + 2.55, 0.21, 1, "MAT_WindowFrameGreen")
    emit(name, dm, fr.M, key, collide=False)
    st = MB()
    st.box(uc - hw - 0.5, uc + hw + 0.5, 0.0, 1.1, zd - 0.5, zd, "MAT_CastStone", "FTLR")
    emit(name + "_Step", st, fr.M, key, collide=True)


for (bn, sd, gu), (fr, uc) in DOOR_FR.items():
    zd = max(gzu(*fr.g(uc + du, w)) for du in (-0.8, 0.0, 0.8) for w in (0.5, 1.0, 1.5)) + 0.12
    door(f"FAC_{bn[2:]}_{sd}_Door", fr, uc, zd, SIDEKEY[sd])
    REPORT.setdefault("doors", []).append(dict(block=bn, side=sd, sill=round(zd, 2),
                                               world=[round(c, 2) for c in (fr.M @ V(uc, 0, 0))[:2]]))


# ------------------------------------------------------------------ gables: raking cornices, oculi
def gable_runs(b, fr):
    us = np.arange(0.125, fr.L, 0.25)
    lo = np.array([max(gzu(*fr.g(u, 0.3)), cover(*fr.g(u, 0.3), me=b, full=True)) for u in us])
    hi = np.array([b.h(*fr.g(u, -0.05)) for u in us])
    return us, lo, hi


def rake(mb, u0, z0, u1, z1, d=0.38, t=0.42, m="MAT_CorniceGreen"):
    """sloped cornice band (u0, z0) -> (u1, z1) along the top edge of a gable, d proud, t deep."""
    mb.face([(u0, d, z0 - t), (u1, d, z1 - t), (u1, d, z1 + 0.06), (u0, d, z0 + 0.06)], (0, 1, 0), m)
    mb.face([(u0, 0, z0 + 0.06), (u1, 0, z1 + 0.06), (u1, d, z1 + 0.06), (u0, d, z0 + 0.06)], (0, 0, 1), m)
    mb.face([(u0, 0, z0 - t), (u1, 0, z1 - t), (u1, d, z1 - t), (u0, d, z0 - t)], (0, 0, -1), m)


def disc(mb, uc, zc, r, w, m, n=12, ring=None):
    pts = [(uc + r * math.cos(2 * math.pi * i / n), zc + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    mb.face([(p[0], w, p[1]) for p in pts], (0, 1, 0), m)
    if ring:
        r2, w2, m2 = ring
        q = [(uc + r2 * math.cos(2 * math.pi * i / n), zc + r2 * math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            mb.face([(pts[i][0], w2, pts[i][1]), (pts[j][0], w2, pts[j][1]), (q[j][0], w2, q[j][1]), (q[i][0], w2, q[i][1])],
                    (0, 1, 0), m2)
            mb.face([(q[i][0], 0, q[i][1]), (q[j][0], 0, q[j][1]), (q[j][0], w2, q[j][1]), (q[i][0], w2, q[i][1])],
                    ((q[i][0] + q[j][0]) / 2 - uc, 0, (q[i][1] + q[j][1]) / 2 - zc), m2)


NGAB = 0
for b in BL:
    if not b.pitched or any(k in b.name for k in NORTH_STRIPS) or b.name in ("M_S3_Ridge", "M_S3_Deck", "M_B3_NorthShelf"):
        continue
    for sd in SIDES:
        fr0 = Frame(b.r, sd)
        nu, nv = fr0.n
        if any(-(pb * nu + pc * nv) > 0.2 for _, pb, pc in b.P):
            continue                                   # eave side, not a gable
        us, lo, hi = gable_runs(b, fr0)
        for run in runs_of([(u, h > l + 0.5) for u, l, h in zip(us, lo, hi)]):
            if len(run) < 8:
                continue
            m = (us >= run[0]) & (us <= run[-1])
            hu, hh, hl = us[m], hi[m], lo[m]
            ir = int(np.argmax(hh))
            if hh[ir] - min(hh[0], hh[-1]) < 1.0:
                continue
            mb = MB()
            ua, ub, ur = float(hu[0]) - 0.125, float(hu[-1]) + 0.125, float(hu[ir])
            if ur - ua > 0.6:
                rake(mb, ua, float(hh[0]), ur, float(hh[ir]))
            if ub - ur > 0.6:
                rake(mb, ur, float(hh[ir]), ub, float(hh[-1]))
            gh = float(hh[ir] - hl[ir])
            ocu = None
            if gh > 3.2 and "Cross" in b.name:         # pediment windows over the wing axes (obliques)
                zc = float(hl[ir]) + gh * 0.4
                disc(mb, ur, zc, 0.5, 0.03, "MAT_Glass", ring=(0.78, 0.12, "MAT_CastStone"))
                mb.rect_w(ur - 0.03, ur + 0.03, zc - 0.5, zc + 0.5, 0.06, 1, FRAME)
                mb.rect_w(ur - 0.5, ur + 0.5, zc - 0.03, zc + 0.03, 0.06, 1, FRAME)
                ocu = round(zc, 2)
            emit(f"FAC_{b.name[2:]}_{sd}_Gable{NGAB}", mb, fr0.M, "DETAIL", collide=False)
            REPORT.setdefault("gables", []).append((b.name, sd, round(ur, 1), round(float(hh[ir]), 2), round(gh, 2), ocu))
            NGAB += 1

# ------------------------------------------------------------------ east frontispiece (M_EW east face, faces Hunt Library)
EW = BY["M_EW"]
fr = Frame(EW.r, "E")
L = fr.L
uc = L / 2
g_e = round(max(gzu(*fr.g(uc + du, 1.5)) for du in (-1.5, 0, 1.5)), 2)
_hi = [EW.h(*fr.g(u, -0.05)) for u in np.linspace(0.1, L - 0.1, 41)]
E_EAVE, E_RIDGE = min(_hi), max(_hi)
z_ped = E_EAVE - 0.3                                   # pediment base cornice
R, PIER = 1.75, 0.45
zf = g_e + 0.04
zs = g_e + 5.0                                         # spring line (crown g_e + 6.75: a two-storey arch)
z_tr = g_e + 3.0
em = MB()
ring = arc_pts(uc, zs, R, math.pi, 0, 12)
outer = arc_pts(uc, zs, R + PIER, math.pi, 0, 12)
D_ = 0.35
for i in range(12):
    (a0, z0), (a1, z1) = ring[i], ring[i + 1]
    (b0, y0), (b1, y1) = outer[i], outer[i + 1]
    em.face([(a0, D_, z0), (a1, D_, z1), (b1, D_, y1), (b0, D_, y0)], (0, 1, 0), "MAT_CastStone")
    em.face([(a0, 0.02, z0), (a1, 0.02, z1), (a1, D_, z1), (a0, D_, z0)], (uc - (a0 + a1) / 2, 0, zs - (z0 + z1) / 2),
            "MAT_FrameTerracotta")
    em.face([(b0, 0, y0), (b1, 0, y1), (b1, D_, y1), (b0, D_, y0)], ((b0 + b1) / 2 - uc, 0, (y0 + y1) / 2 - zs), "MAT_CastStone")
for sgn in (-1, 1):
    ua, ub = sorted((uc + sgn * R, uc + sgn * (R + PIER)))
    em.box(ua, ub, 0.0, D_, zf - 0.05, zs, "MAT_CastStone", "F" + ("L" if sgn < 0 else "R"))
    em.face([(uc + sgn * R, 0.02, zf), (uc + sgn * R, D_, zf), (uc + sgn * R, D_, zs), (uc + sgn * R, 0.02, zs)],
            (-sgn, 0, 0), "MAT_FrameTerracotta")       # deep brick reveal (Street View: red-brick intrados)
    em.box(ua - 0.05, ub + 0.05, 0.0, D_ + 0.05, zs - 0.25, zs, "MAT_CastStone", "FTDLR")   # impost
em.box(uc - 0.22, uc + 0.22, D_, D_ + 0.08, zs + R - 0.1, zs + R + PIER + 0.1, "MAT_CastStone", "FTDLR")   # keystone
NLEAF = 4
lw = 2 * R / NLEAF
em.rect_w(uc - R, uc + R, zf, z_tr, 0.03, 1, "MAT_DoorGreen")
for k in range(NLEAF):
    l0 = uc - R + k * lw
    em.rect_w(l0 + 0.12, l0 + lw - 0.12, zf + 0.45, z_tr - 0.15, 0.035, 1, "MAT_Glass")
em.rect_w(uc - R, uc + R, z_tr - 0.07, z_tr + 0.07, 0.05, 1, FRAME)
em.rect_w(uc - R, uc + R, z_tr + 0.07, zs, 0.03, 1, "MAT_Glass")
em.face([(p[0], 0.03, p[1]) for p in ring], (0, 1, 0), "MAT_Glass")
for k in range(1, NLEAF):
    um = uc - R + k * lw
    em.rect_w(um - 0.035, um + 0.035, z_tr + 0.07, zs, 0.05, 1, FRAME)
for k in range(1, 6):
    t = math.pi * k / 6
    em.face([(uc - 0.04, 0.05, zs), (uc + 0.04, 0.05, zs), (uc + R * math.cos(t) + 0.03, 0.05, zs + R * math.sin(t)),
             (uc + R * math.cos(t) - 0.03, 0.05, zs + R * math.sin(t))], (0, 1, 0), FRAME)
em.rect_w(uc - R, uc + R, zs - 0.03, zs + 0.03, 0.05, 1, FRAME)
# stone pilasters flanking the arch and at the frontispiece corners, up to the entablature
Z_ENT0, Z_ENT1 = g_e + 9.0, g_e + 9.6
for pc in (uc - 2.6, uc + 2.6, 0.45, L - 0.45):
    em.box(pc - 0.38, pc + 0.38, 0.0, 0.16, zf - 0.3, Z_ENT0, "MAT_CastStone", "FLR")
em.box(-0.05, L + 0.05, 0.0, 0.28, Z_ENT0, Z_ENT1, "MAT_CastStone", "FTDLR")                 # entablature
em.box(-0.05, L + 0.05, 0.0, 0.08, zf - 0.4, zf + 0.9, "MAT_CastStone", "FTLR")              # plinth
# pediment: horizontal cornice, red-brick tympanum, raking cornices come from the gable pass
em.box(-0.1, L + 0.1, 0.0, 0.45, z_ped - 0.32, z_ped + 0.06, "MAT_CorniceGreen", "FTDLR")
_to = [(0.9, z_ped + 0.1), (L - 0.9, z_ped + 0.1), (uc, E_RIDGE - 0.75)]          # tympanum (outer)
_la = [math.dist(_to[(i + 1) % 3], _to[(i + 2) % 3]) for i in range(3)]          # incentre / inradius: frame 0.6 m wide
_cx = sum(_la[i] * _to[i][0] for i in range(3)) / sum(_la)
_cz = sum(_la[i] * _to[i][1] for i in range(3)) / sum(_la)
_ar = abs((_to[1][0] - _to[0][0]) * (_to[2][1] - _to[0][1]) - (_to[2][0] - _to[0][0]) * (_to[1][1] - _to[0][1])) / 2
_k = max(0.2, 1 - 0.6 / (2 * _ar / sum(_la)))
_ti = [(_cx + (q[0] - _cx) * _k, _cz + (q[1] - _cz) * _k) for q in _to]
for i in range(3):                                                                # stone frame (ring), 0.12 proud
    a0, a1, b0, b1 = _to[i], _to[(i + 1) % 3], _ti[i], _ti[(i + 1) % 3]
    em.face([(a0[0], 0.12, a0[1]), (a1[0], 0.12, a1[1]), (b1[0], 0.12, b1[1]), (b0[0], 0.12, b0[1])], (0, 1, 0), "MAT_CastStone")
    em.face([(a0[0], 0.0, a0[1]), (a1[0], 0.0, a1[1]), (a1[0], 0.12, a1[1]), (a0[0], 0.12, a0[1])],
            ((a0[0] + a1[0]) / 2 - _cx, 0, (a0[1] + a1[1]) / 2 - _cz), "MAT_CastStone")
    em.face([(b0[0], 0.03, b0[1]), (b1[0], 0.03, b1[1]), (b1[0], 0.12, b1[1]), (b0[0], 0.12, b0[1])],
            (_cx - (b0[0] + b1[0]) / 2, 0, _cz - (b0[1] + b1[1]) / 2), "MAT_CastStone")
em.face([(p[0], 0.03, p[1]) for p in _ti], (0, 1, 0), "MAT_FrameTerracotta")          # recessed brick panel
em.box(uc - 2.2, uc + 2.2, 0.0, 0.1, z_ped + 0.2, z_ped + 0.45, "MAT_CastStone", "FTDLR")    # tympanum sill panel
emit("FAC_East_Entrance", em, fr.M, "E", collide=False)
# windows between the pilasters: tall lights on the ground and first floors, small attic lights in the frieze
for cw in (uc - 5.25, uc + 5.25):
    place(f"FAC_East_Tall0_{int(cw)}", rect_module("tall", 3.3), fr.M, cw, 0, g_e + 1.0, "E")
    place(f"FAC_East_Tall1_{int(cw)}", rect_module("tall", 2.5), fr.M, cw, 0, g_e + 5.6, "E")
    place(f"FAC_East_Attic_{int(cw)}", rect_module("small", ATTIC_H), fr.M, cw, 0, z_ped - 0.35 - ATTIC_DROP + 0.15, "E")
th = MB()
th.box(uc - R - 0.6, uc + R + 0.6, 0.0, 1.4, g_e - 0.5, zf, "MAT_CastStone", "FTLR")
emit("FAC_East_Threshold", th, fr.M, "E", collide=True)
sg = MB()
sg.box(uc + R + PIER + 0.5, uc + R + PIER + 1.3, 0.0, 0.04, g_e + 1.7, g_e + 2.3, "MAT_SignPanel", "FTDLR")
so = emit("SIGN_1", sg, fr.M, "E", collide=False)
so["text"] = "Baker Hall"
REPORT["east_entrance"] = dict(grade=g_e, spring=round(zs, 2), crown=round(zs + R, 2), eave=round(E_EAVE, 2),
                               ridge=round(E_RIDGE, 2), world=[round(c, 2) for c in (fr.M @ V(uc, 0, 0))[:2]])

# ------------------------------------------------------------------ yard skylights (review defect 9, Street View Nov 2024)
# low glazed pyramids at grade in the S3 / pavilion yard lighting a basement under it: 2 x 2, cast-stone curbs
sk = MB(mapf=lambda u, v, z: G3(u, v, z))
for su in (188.6, 193.4):
    for sv in (-386.2, -389.8):
        zg = max(gzu(su + a, sv + c) for a in (-1, 0, 1) for c in (-1, 0, 1))
        hb, zc = 0.95, zg + 0.35
        sk.box(su - hb - 0.15, su + hb + 0.15, sv - hb - 0.15, sv + hb + 0.15, zg - 0.3, zc, "MAT_CastStone", "TLR")
        sk.face([(su - hb - 0.15, sv - hb - 0.15, zg - 0.3), (su + hb + 0.15, sv - hb - 0.15, zg - 0.3),
                 (su + hb + 0.15, sv - hb - 0.15, zc), (su - hb - 0.15, sv - hb - 0.15, zc)], (0, -1, 0), "MAT_CastStone")
        sk.face([(su - hb - 0.15, sv + hb + 0.15, zg - 0.3), (su + hb + 0.15, sv + hb + 0.15, zg - 0.3),
                 (su + hb + 0.15, sv + hb + 0.15, zc), (su - hb - 0.15, sv + hb + 0.15, zc)], (0, 1, 0), "MAT_CastStone")
        cn = [(su - hb, sv - hb), (su + hb, sv - hb), (su + hb, sv + hb), (su - hb, sv + hb)]
        for i in range(4):
            (a0, b0), (a1, b1) = cn[i], cn[(i + 1) % 4]
            sk.face([(a0, b0, zc + 0.01), (a1, b1, zc + 0.01), (su, sv, zc + 0.85)],
                    ((a0 + a1) / 2 - su, (b0 + b1) / 2 - sv, 0.5), "MAT_Glass")
emit("FAC_Yard_Skylights", sk, Matrix.Identity(4), "DETAIL", collide=False)

coll("DETAIL")["cm_collide"] = 0

# ------------------------------------------------------------------ roofs: standing-seam ribs on every pitched plane
rib = MB(mapf=lambda u, v, z: G3(u, v, z))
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
                 (-dv * sg_, du * sg_, 0), "MAT_SeamRoofGrey")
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
                    ok = zz <= b.h(uu, vv) + 1e-6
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
ro = emit("ROOF_SeamRibs", rib, Matrix.Identity(4), "ROOFS", collide=False)
REPORT["ribs"] = nrib

# ------------------------------------------------------------------ report + save
dg = bpy.context.evaluated_depsgraph_get()
tot = 0
per = {}
for cn in ["BAKER_HALL_MASSING"] + list(KEYS.values()):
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

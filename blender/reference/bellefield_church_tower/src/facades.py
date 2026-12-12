"""Bellefield Presbyterian Church bell tower, PASS 2: facades + roofs. Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/bellefield_church_tower.blend \
        --python blender/reference/bellefield_church_tower/src/facades.py

1. re-runs massing.py in-process (no save), so the massing is always fresh, then reworks three massing objects:
   - M_Shaft is rebuilt with real recessed openings (portal, windows, 3-light bands, belfry, gallery): every opening is a
     hole in the wall face with stone jambs and a back plane (stone, glass, louvre, door), so the shaft stays one closed
     solid (shadow + collider source) and no pane lies on top of a wall (no z-fighting);
   - M_Parapet is cut down to the crenel sills (43.08) and the merlons are separate closed blocks to 43.63;
   - M_Turret stops at 44.20 under a corbelled crown drum with four merlons to 46.13 (lidar max 46.15);
2. rebuilds BELLEFIELD_CHURCH_TOWER_FACADE_{S,N,E,W}, _ROOFS, _TRIM_DETAIL, _TURRET_DETAIL, _RAIL_DETAIL,
3. box UVs (1 unit = 1 m), saves.

Plan frame from massing.py: TH = 20 deg, u ENE along the Fifth Ave (S) face, v NNW along the N Bellefield Ave (W) face.
Each face has a frame (s along the face, left to right seen from outside; w outward; z up): P(side, s, w, z).

Survey (Google Street View Nov / Dec 2024, reference only, nothing saved or traced; panos 31H568cjlQKls4xLpEC9Tw Fifth Ave E,
bzzuajGfai6RSms8Weqmkw Fifth / Bellefield corner, 3JJnbQdbLjvNSQrbWl9miw N Bellefield Ave, rh7RWkweeNXNsdY2Mcn95w Fifth Ave
straight in front of the portal):
  S face (Fifth Ave): the portal is centred on the face: a moulded pointed arch with jamb colonnettes, a red panelled double
  door and a glazed wheel-traceried tympanum, under a gabled hood whose apex reaches nearly to the 3-light band. A broad
  flight of about six steps faces Fifth Ave straight in front of the door (a landing about 1 m deep at the sill), with a
  handrail; its lower steps spread wider.
  W face (N Bellefield): a pointed window with a rose in its traceried head over two small square-headed lights split by a
  colonnette, hood mould; plinth hidden by a clipped hedge.
  Every face: a 3-light band of small square-headed windows between colonnettes on a corbelled shelf (lidar: the N-face
  shelf / lintel returns at 22.2-22.5), the belfry (one big pointed arch with hood mould and jamb colonnettes over two
  louvred lancets and an oculus; lidar recess 28-32, hood apex returns 34.5-34.7 on N), a gallery of 4 tall round-headed
  arches between colonnettes (Fifth Ave E view; lidar recess 38-40 on N lies inside it), a corbel table under the cornice, a crenellated parapet (merlons 43.6, crenels 43.0-43.2).
  SW turret: round stair turret with string rings and slit lights, corbelled crenellated crown to 46.1 with a gargoyle to
  the SSW at about 42.7 (3 lidar returns).
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector, geometry

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/bellefield_church_tower/src"
PARENT = "BELLEFIELD_CHURCH_TOWER"

# ------------------------------------------------------------------ fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
W = NS["W"]
U0, U1, V0, V1 = NS["U0"], NS["U1"], NS["V0"], NS["V1"]
ROOF, PARAPET_TOP, PARAPET_W = NS["ROOF"], NS["PARAPET_TOP"], NS["PARAPET_W"]
G = NS["g"]
TURRET, BUTTS, BUTT_W, BUTT_STAGES = NS["TURRET"], NS["BUTTS"], NS["BUTT_W"], NS["BUTT_STAGES"]
MCOLL = NS["coll"]
dem = NS["dem"]
DZ = NS["DZ"]
TH = NS["TH"]
CT, ST = math.cos(TH), math.sin(TH)


def grade(u, v):
    """bilinear lidar ground (the REF_terrain source) at plan point (u, v)"""
    x, y = W(u, v)
    fi = min(max((x - dem["x0"]) / dem["cell"], 0.0), dem["nx"] - 1.001)
    fj = min(max((y - dem["y0"]) / dem["cell"], 0.0), dem["ny"] - 1.001)
    i0, j0 = int(math.floor(fi)), int(math.floor(fj))
    a, b = fi - i0, fj - j0
    return float(DZ[j0, i0] * (1 - a) * (1 - b) + DZ[j0, i0 + 1] * a * (1 - b) + DZ[j0 + 1, i0] * (1 - a) * b
                 + DZ[j0 + 1, i0 + 1] * a * b)


# ------------------------------------------------------------------ materials (7 of 8)
def mat(name, rgb, rough=0.8, metal=0.0, cull=True):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except AttributeError:
        pass
    b = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.roughness = rough
    m.metallic = metal
    m.use_backface_culling = cull
    return m


STONE, DRESS, MEMB = "MAT_SandstoneRough", "MAT_SandstoneDressed", "MAT_RoofMembraneDark"
GLASS, RED, LOUV, IRON = "MAT_StainedGlass", "MAT_DoorRed", "MAT_Louvre", "MAT_IronBlack"
mat(STONE, (0.62, 0.55, 0.45), 0.9)                       # rock-faced buff / grey-brown sandstone (massing value)
mat(DRESS, (0.69, 0.62, 0.51), 0.75)                      # smoother dressed trim: hoods, strings, colonnettes, copings
mat(GLASS, (0.05, 0.06, 0.09), 0.08, 0.2, cull=False)     # leaded / stained glass, near-black from outside (as st_paul)
mat(RED, (0.50, 0.07, 0.08), 0.55)                        # red-painted panelled portal doors (as heinz_memorial_chapel)
mat(LOUV, (0.16, 0.17, 0.18), 0.5, 0.3)                   # dark belfry louvres (as gates_hillman's dark value)
mat(IRON, (0.06, 0.06, 0.06), 0.5, 0.6)                   # handrail; the dark backs of the open gallery arches


# ------------------------------------------------------------------ geometry builder
def newell(P):
    n = Vector((0.0, 0.0, 0.0))
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


class MB:
    """one output object"""

    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def _add(s, P, m):
        base = len(s.v)
        s.v += [tuple(p) for p in P]
        s.f.append(tuple(range(base, base + len(P))))
        s.m.append(s._mi(m))

    def poly(s, pts, m, hint):
        """one face, oriented so that its normal points along hint"""
        P = [Vector(p) for p in pts]
        n = newell(P)
        if n.length < 1e-12:
            return
        if n.dot(Vector(hint)) < 0:
            P = P[::-1]
        s._add(P, m)

    def solid(s, pts, faces, m, cen=None):
        """faces of a convex solid, each oriented away from the centroid"""
        P = [Vector(p) for p in pts]
        c = Vector(cen) if cen is not None else sum(P, Vector()) / len(P)
        for f in faces:
            fp = [P[i] for i in f]
            n = newell(fp)
            if n.length < 1e-12:
                continue
            fc = sum(fp, Vector()) / len(fp)
            if n.dot(fc - c) < 0:
                fp = fp[::-1]
            s._add(fp, m)

    def mesh(s, name, coll, props=None, clean=False):
        """clean: dissolve zero-area faces / zero-length edges and, if the result is a closed manifold, make the
        winding consistent and outward (review defect 6: M_Shaft slivers feed the collider and shadow proxy)"""
        if not s.f:
            return None
        old = bpy.data.objects.get(name)
        if old is not None:
            me_old = old.data
            bpy.data.objects.remove(old, do_unlink=True)
            if me_old is not None and me_old.users == 0:
                bpy.data.meshes.remove(me_old)
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        if clean:
            ng0 = [f for f in bm.faces if len(f.verts) > 4]
            if ng0:
                bmesh.ops.triangulate(bm, faces=ng0, quad_method="BEAUTY", ngon_method="BEAUTY")
            for _ in range(3):
                bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-4)
                bad = [f for f in bm.faces if f.calc_area() < 1e-7]
                if not bad:
                    break
                for f in bad:                                  # collinear sliver: flip its longest edge (shape kept)
                    if f.is_valid:
                        e = max(f.edges, key=lambda e_: e_.calc_length())
                        print(f"  sliver: longest edge {e.calc_length():.3f} at {tuple(round(c, 2) for c in f.calc_center_median())}")
                        bmesh.ops.rotate_edges(bm, edges=[e], use_ccw=False)
            loose = [v for v in bm.verts if not v.link_faces]
            if loose:
                bmesh.ops.delete(bm, geom=loose, context="VERTS")
            if all(e.is_manifold for e in bm.edges):
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
                s.clean_report = "manifold, normals recalculated"
            else:
                s.clean_report = f"NOT manifold ({sum(not e.is_manifold for e in bm.edges)} edges), normals kept"
        ng = [f for f in bm.faces if len(f.verts) > 4]
        if ng:
            bmesh.ops.triangulate(bm, faces=ng, quad_method="BEAUTY", ngon_method="BEAUTY")
        bm.to_mesh(me)
        bm.free()
        me.update()
        box_uv(me)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        for k, v in (props or {}).items():
            ob[k] = v
        return ob


def box_uv(me):
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def prism_faces(n):
    return [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]


# face frames: origin (u, v), direction of s, outward normal (all in plan u, v)
SIDES = {"S": ((0.0, V0), (1.0, 0.0), (0.0, -1.0)), "N": ((0.0, V1), (-1.0, 0.0), (0.0, 1.0)),
         "E": ((U1, 0.0), (0.0, 1.0), (1.0, 0.0)), "W": ((U0, 0.0), (0.0, -1.0), (-1.0, 0.0))}
SPAN = {"S": (U0, U1), "N": (-U1, -U0), "E": (V0, V1), "W": (-V1, -V0)}


def uv_of(side, s, w):
    o, d, n = SIDES[side]
    return (o[0] + s * d[0] + w * n[0], o[1] + s * d[1] + w * n[1])


def P(side, s, w, z):
    return (*W(*uv_of(side, s, w)), z)


def nvec(side):
    n = SIDES[side][2]
    return (n[0] * CT - n[1] * ST, n[0] * ST + n[1] * CT, 0.0)


def ext(mb, side, poly_sz, w0, w1, m):
    """convex polygon in (s, z) extruded from w0 to w1"""
    pts = [P(side, a, w0, z) for a, z in poly_sz] + [P(side, a, w1, z) for a, z in poly_sz]
    mb.solid(pts, prism_faces(len(poly_sz)), m)


def ext_wz(mb, side, poly_wz, s0, s1, m):
    """convex polygon in (w, z) extruded along the face from s0 to s1"""
    pts = [P(side, s0, w, z) for w, z in poly_wz] + [P(side, s1, w, z) for w, z in poly_wz]
    mb.solid(pts, prism_faces(len(poly_wz)), m)


def box(mb, side, s0, s1, w0, w1, z0, z1, m):
    if s1 - s0 > 1e-4 and w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
        ext(mb, side, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], w0, w1, m)


def box_uv_plan(mb, corners_uv, z0, z1, m):
    """convex plan polygon [(u, v), ...] extruded z0..z1"""
    pts = [(*W(u, v), z0) for u, v in corners_uv] + [(*W(u, v), z1) for u, v in corners_uv]
    mb.solid(pts, prism_faces(len(corners_uv)), m)


def frustum(mb, cu, cv, r0, r1, n, z0, z1, m, rot=0.0):
    a = [rot + 2 * math.pi * k / n for k in range(n)]
    pts = [(*W(cu + r0 * math.cos(t), cv + r0 * math.sin(t)), z0) for t in a] + \
          [(*W(cu + r1 * math.cos(t), cv + r1 * math.sin(t)), z1) for t in a]
    mb.solid(pts, prism_faces(n), m)


# ------------------------------------------------------------------ arches
def arch_R(a, zs, za):
    h = za - zs
    return (a * a + h * h) / (2 * a)


def arch_pts(sc, a, zs, za, n=6, o=0.0):
    """the arch curve (offset o outward, concentric) from the left springer over the apex to the right springer.
    Two-centred pointed arch (h > a) or semicircle (h = a)."""
    R = arch_R(a, zs, za)
    cl = sc - a + R
    ta = math.acos(max(-1.0, min(1.0, -(R - a) / (R + o))))
    left = [(cl + (R + o) * math.cos(t), zs + (R + o) * math.sin(t)) for t in np.linspace(math.pi, ta, n + 1)]
    right = [(2 * sc - s, z) for s, z in reversed(left[:-1])]
    return left + right


def arch_hw(a, zs, za, z):
    """half width of the arch opening at height z"""
    if z <= zs:
        return a
    R = arch_R(a, zs, za)
    dz = z - zs
    if dz >= za - zs:
        return 0.0
    return max(0.0, math.sqrt(max(R * R - dz * dz, 0.0)) - (R - a))


def dedupe(poly):
    out = []
    for p in poly:
        if not out or abs(out[-1][0] - p[0]) > 1e-6 or abs(out[-1][1] - p[1]) > 1e-6:
            out.append(p)
    if abs(out[0][0] - out[-1][0]) < 1e-6 and abs(out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    return out


def arch_poly(sc, a, z0, zs, za, n=6):
    """CCW (s, z) outline of a pointed / round-headed opening"""
    return dedupe([(sc - a, z0), (sc + a, z0)] + list(reversed(arch_pts(sc, a, zs, za, n))))


def rect(s0, s1, z0, z1):
    return [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]


def circ(sc, zc, r, n=12):
    return [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def arch_ring(mb, side, sc, a, zs, za, o1, o2, w0, w1, m, n=6):
    """moulding (hood / archivolt) between the arch offsets o1 and o2, standing w0..w1"""
    A, B = arch_pts(sc, a, zs, za, n, o1), arch_pts(sc, a, zs, za, n, o2)
    for i in range(len(A) - 1):
        q = [A[i], A[i + 1], B[i + 1], B[i]]
        ext(mb, side, q, w0, w1, m)


def bar(mb, side, p0, p1, t, w0, w1, m):
    """straight bar of width t between (s, z) points p0 and p1"""
    ds, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(ds, dz)
    ns, nz = -dz / L * t / 2, ds / L * t / 2
    ext(mb, side, [(p0[0] - ns, p0[1] - nz), (p1[0] - ns, p1[1] - nz), (p1[0] + ns, p1[1] + nz),
                   (p0[0] + ns, p0[1] + nz)], w0, w1, m)


def colonnette(mb, side, s, z0, z1, w0, w1, wd=0.13, m=DRESS):
    """shaft with a base and a capital block"""
    box(mb, side, s - wd / 2, s + wd / 2, w0, w1, z0 + 0.12, z1 - 0.12, m)
    box(mb, side, s - wd / 2 - 0.04, s + wd / 2 + 0.04, w0, w1 + 0.04, z0, z0 + 0.12, m)
    box(mb, side, s - wd / 2 - 0.05, s + wd / 2 + 0.05, w0, w1 + 0.05, z1 - 0.12, z1, m)


# ------------------------------------------------------------------ collections
def coll_of(name):
    full = f"{PARENT}_{name}"
    c = bpy.data.collections.get(full)
    if c is None:
        c = bpy.data.collections.new(full)
        bpy.data.collections[PARENT].children.link(c)
    for o in list(c.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    return c


def drop_massing(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


COLLS = {k: coll_of(k) for k in ("FACADE_S", "FACADE_N", "FACADE_E", "FACADE_W", "ROOFS", "TRIM_DETAIL",
                                 "TURRET_DETAIL", "RAIL_DETAIL")}
for k in ("TRIM_DETAIL", "TURRET_DETAIL", "RAIL_DETAIL"):
    COLLS[k]["cm_collide"] = 0

# ------------------------------------------------------------------ the numbers
# face centres for the stacked openings (s in each face frame). S and N: lidar hood-mould apex returns on N centre near
# u +0.2; Street View from straight in front shows the S portal, band and belfry on one axis near the face centre.
SC = {"S": 0.20, "N": -0.20, "E": -0.40, "W": 0.35}
SILL = 10.80                       # portal door sill (Street View: ~6 risers above the Fifth Ave sidewalk at 9.7)
LANDING = SILL - 0.02
PORTAL = dict(a=1.05, zs=13.45, za=15.60, depth=0.55)
DOOR = (0.95, SILL + 0.02, 13.25)  # half width, bottom, top
TYMP = dict(a=0.90, z0=13.45, zs=13.45, za=15.25)
WWIN = dict(a=1.10, z0=11.85, zs=14.20, za=16.20, depth=0.30)
LANCET_NE = dict(a=0.30, z0=12.60, zs=14.10, za=14.75, depth=0.25)
BAND = dict(z0=20.75, z1=21.95, hw=0.21, offs=(-0.6, 0.0, 0.6), depth=0.22)
BELFRY = dict(a=1.45, z0=27.55, zs=31.70, za=34.30, depth=0.40)
BLANCET = dict(off=0.62, a=0.42, z0=27.85, zs=31.10, za=32.45, depth=0.12)
OCULUS = dict(zc=33.15, r=0.33, depth=0.12)
# gallery: Street View from Fifth Ave E shows four tall round-headed arches filling the stage between the belfry
# hood and the corbel table (lidar recess 38-40 on N lies inside it)
GALLERY = dict(offs=(-1.26, -0.42, 0.42, 1.26), a=0.32, z0=37.10, zs=39.68, za=40.00, depth=0.40)
STRINGS = [(27.30, 27.55), (36.82, 37.07)]
CORBEL_Z = (40.55, 40.95)
Z_CREN = 43.08                     # crenel sills (rim returns 43.0-43.2)
TUR_TOP = 44.20                    # turret shaft top, under the corbelled crown
CROWN = dict(r=0.92, z_corbel=44.65, z_deck=45.70, r_in=0.52)
GARGOYLE_DIR = (-0.65, -1.35)      # from the turret centre toward the 3 returns at 42.65-42.72 (1.3 m SSW)

cu_t, cv_t, r_t = TURRET["cu"], TURRET["cv"], TURRET["r"]


def in_turret(side, s, w=0.0, pad=0.1):
    u, v = uv_of(side, s, w)
    return math.hypot(u - cu_t, v - cv_t) < r_t + pad


# ------------------------------------------------------------------ 1. M_Shaft with recessed openings
def openings(side):
    sc = SC[side]
    hs = []
    if side == "S":
        p = PORTAL
        hs.append(dict(poly=arch_poly(sc, p["a"], SILL, p["zs"], p["za"]), depth=p["depth"], mat=STONE, kids=[
            dict(poly=rect(sc - DOOR[0], sc + DOOR[0], DOOR[1], DOOR[2]), depth=0.06, mat=RED),
            dict(poly=arch_poly(sc, TYMP["a"], TYMP["z0"], TYMP["zs"], TYMP["za"]), depth=0.05, mat=GLASS)]))
    elif side == "W":
        p = WWIN
        hs.append(dict(poly=arch_poly(sc, p["a"], p["z0"], p["zs"], p["za"]), depth=p["depth"], mat=STONE, kids=[
            dict(poly=rect(sc - 0.75, sc - 0.15, 12.05, 13.05), depth=0.06, mat=GLASS),
            dict(poly=rect(sc + 0.15, sc + 0.75, 12.05, 13.05), depth=0.06, mat=GLASS),
            dict(poly=arch_poly(sc, 0.95, 13.35, 14.20, 15.95), depth=0.06, mat=GLASS)]))
    else:
        p = LANCET_NE
        hs.append(dict(poly=arch_poly(sc, p["a"], p["z0"], p["zs"], p["za"], 4), depth=p["depth"], mat=GLASS))
    for off in BAND["offs"]:
        hs.append(dict(poly=rect(sc + off - BAND["hw"], sc + off + BAND["hw"], BAND["z0"], BAND["z1"]),
                       depth=BAND["depth"], mat=GLASS))
    b, l = BELFRY, BLANCET
    hs.append(dict(poly=arch_poly(sc, b["a"], b["z0"], b["zs"], b["za"], 6), depth=b["depth"], mat=STONE, kids=[
        dict(poly=arch_poly(sc - l["off"], l["a"], l["z0"], l["zs"], l["za"]), depth=l["depth"], mat=LOUV),
        dict(poly=arch_poly(sc + l["off"], l["a"], l["z0"], l["zs"], l["za"]), depth=l["depth"], mat=LOUV),
        dict(poly=circ(sc, OCULUS["zc"], OCULUS["r"]), depth=OCULUS["depth"], mat=LOUV)]))
    g = GALLERY
    for off in g["offs"]:
        hs.append(dict(poly=arch_poly(sc + off, g["a"], g["z0"], g["zs"], g["za"], 4), depth=g["depth"], mat=IRON))
    return hs


def wall(mb, side, outer, holes, w, m):
    """face polygon `outer` (s, z) at plane w with holes; each hole gets jambs to its depth and a back plane (recursive)"""
    loops = [[Vector(P(side, s, w, z)) for s, z in outer]] + \
            [[Vector(P(side, s, w, z)) for s, z in h["poly"]] for h in holes]
    flat = [p for L in loops for p in L]
    hint = nvec(side)
    for t in geometry.tessellate_polygon(loops):
        mb.poly([flat[i] for i in t], m, hint)
    for h in holes:
        wb = w - h["depth"]
        poly = h["poly"]
        n = len(poly)
        cs, cz = sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            quad = [P(side, a[0], w, a[1]), P(side, b[0], w, b[1]), P(side, b[0], wb, b[1]), P(side, a[0], wb, a[1])]
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            hv = Vector(P(side, cs, 0.0, cz)) - Vector(P(side, mid[0], 0.0, mid[1]))
            mb.poly(quad, h.get("jamb", STONE), hv)
        wall(mb, side, poly, h.get("kids", []), wb, h["mat"])


drop_massing("M_Shaft")
shaft = MB()
for side in SIDES:
    s0, s1 = SPAN[side]
    wall(shaft, side, rect(s0, s1, G, ROOF), openings(side), 0.0, STONE)
corners = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
shaft.poly([(*W(u, v), ROOF) for u, v in corners], MEMB, (0, 0, 1))
shaft.poly([(*W(u, v), G) for u, v in corners], STONE, (0, 0, -1))
shaft.mesh("M_Shaft", MCOLL, {"cm_part": "massing"}, clean=True)
print("M_Shaft clean:", getattr(shaft, "clean_report", "?"))

# ------------------------------------------------------------------ 2. parapet: crenels cut, merlons as blocks
drop_massing("M_Parapet")
NS["ring"]("M_Parapet", NS["rect"](U0, U1, V0, V1),
           NS["rect"](U0 + PARAPET_W, U1 - PARAPET_W, V0 + PARAPET_W, V1 - PARAPET_W), ROOF - 0.10, Z_CREN)
MERLONS = []                                                     # plan rects (u0, u1, v0, v1)
CORNER = 1.0
for (cu, cv) in corners:
    a, b = (cu, cu + CORNER) if cu == U0 else (cu - CORNER, cu)
    c, d = (cv, cv + CORNER) if cv == V0 else (cv - CORNER, cv)
    MERLONS.append((a, b, c, d))
MID = 0.85
for side in SIDES:
    s0, s1 = SPAN[side]
    L = s1 - s0
    cren = (L - 2 * CORNER - 2 * MID) / 3
    for k in range(2):
        sa = s0 + CORNER + cren * (k + 1) + MID * k
        p0, p1 = uv_of(side, sa, 0.0), uv_of(side, sa + MID, -PARAPET_W)
        MERLONS.append((min(p0[0], p1[0]), max(p0[0], p1[0]), min(p0[1], p1[1]), max(p0[1], p1[1])))
for i, (a, b, c, d) in enumerate(MERLONS):
    NS["prism"](f"M_Merlon_{i}", NS["rect"](a, b, c, d), Z_CREN - 0.02, PARAPET_TOP)

# ------------------------------------------------------------------ 3. turret: shaft, corbelled crown, merlons
drop_massing("M_Turret")
NS["prism"]("M_Turret", NS["circle"](cu_t, cv_t, r_t, 16), G, TUR_TOP)
bm = bmesh.new()
lo = [bm.verts.new((cu_t + r_t * math.cos(2 * math.pi * k / 16), cv_t + r_t * math.sin(2 * math.pi * k / 16), TUR_TOP - 0.02))
      for k in range(16)]
hi = [bm.verts.new((cu_t + CROWN["r"] * math.cos(2 * math.pi * k / 16), cv_t + CROWN["r"] * math.sin(2 * math.pi * k / 16),
                    CROWN["z_corbel"])) for k in range(16)]
bm.faces.new(list(reversed(lo)))
bm.faces.new(hi)
for k in range(16):
    j = (k + 1) % 16
    bm.faces.new((lo[k], lo[j], hi[j], hi[k]))
NS["finish"]("M_TurretCorbel", bm, roof_mat=False)
NS["prism"]("M_TurretCrown", NS["circle"](cu_t, cv_t, CROWN["r"], 16), CROWN["z_corbel"] - 0.02, CROWN["z_deck"],
            roof_mat=False)
TOP = TURRET["top"]
for k in range(4):
    t0 = math.radians(45 + 90 * k - 30)
    t1 = math.radians(45 + 90 * k + 30)
    ts = np.linspace(t0, t1, 5)
    poly = [(cu_t + CROWN["r"] * math.cos(t), cv_t + CROWN["r"] * math.sin(t)) for t in ts] + \
           [(cu_t + CROWN["r_in"] * math.cos(t), cv_t + CROWN["r_in"] * math.sin(t)) for t in reversed(ts)]
    NS["prism"](f"M_TurretMerlon_{k}", poly, CROWN["z_deck"] - 0.02, TOP, roof_mat=False)

for o in MCOLL.objects:
    o["cm_part"] = "massing"
    box_uv(o.data)

# ------------------------------------------------------------------ 4. facades: trims, tracery, louvres per side
for side in SIDES:
    sc = SC[side]
    trim, trc = MB(), MB()
    # --- ground stage
    if side == "S":
        p = PORTAL
        a, zs, za = p["a"], p["zs"], p["za"]
        for sg in (-1, 1):                                          # jamb colonnettes and label stops
            colonnette(trim, side, sc + sg * (a + 0.10), SILL, zs, 0.0, 0.16, 0.16)
            box(trim, side, sc + sg * (a + 0.37) - 0.09, sc + sg * (a + 0.37) + 0.09, 0.0, 0.18, zs - 0.35, zs, DRESS)
        arch_ring(trim, side, sc, a, zs, za, 0.0, 0.22, 0.0, 0.10, DRESS, 8)      # archivolt
        arch_ring(trim, side, sc, a, zs, za, 0.30, 0.46, 0.0, 0.18, DRESS, 8)     # hood mould
        apex = 18.90                                                # gabled hood over the portal
        bar(trim, side, (sc - a - 0.75, zs + 0.70), (sc, apex), 0.24, 0.0, 0.20, DRESS)
        bar(trim, side, (sc + a + 0.75, zs + 0.70), (sc, apex), 0.24, 0.0, 0.20, DRESS)
        box(trim, side, sc - 0.12, sc + 0.12, 0.0, 0.24, apex - 0.10, apex + 0.55, DRESS)   # finial
        for sg in (-1, 1):                                          # gable feet on small corbels
            box(trim, side, sc + sg * (a + 0.75) - 0.16, sc + sg * (a + 0.75) + 0.16, 0.0, 0.24, zs + 0.40, zs + 0.82,
                DRESS)
        # door leaves: frame rails / stiles on the red plane (w = -0.61)
        wd = -p["depth"] - 0.06
        d_hw, d0, d1 = DOOR
        box(trc, side, sc - 0.035, sc + 0.035, wd, wd + 0.04, d0, d1, RED)
        for z in (d0 + 0.05, 12.05, 12.95, d1 - 0.10):
            box(trc, side, sc - d_hw, sc + d_hw, wd, wd + 0.03, z, z + 0.08, RED)
        for s_ in (sc - d_hw + 0.05, sc - 0.48, sc + 0.48, sc + d_hw - 0.05):
            box(trc, side, s_ - 0.04, s_ + 0.04, wd, wd + 0.03, d0, d1, RED)
        box(trc, side, sc + 0.10, sc + 0.16, wd + 0.03, wd + 0.10, 12.0, 12.35, IRON)    # handle
        box(trc, side, sc - 0.16, sc - 0.10, wd + 0.03, wd + 0.10, 12.0, 12.35, IRON)
        # tympanum wheel tracery (glass plane w = -0.60, back plane -0.55)
        wg, wbk = -p["depth"] - 0.05, -p["depth"]
        t = TYMP
        for k in range(7):                                          # spokes from the hub at the door head
            ang = math.radians(15 + 25 * k)
            r_max = 0.05
            while r_max < 2.0:
                z_ = t["z0"] + r_max * math.sin(ang)
                if abs(r_max * math.cos(ang)) > arch_hw(t["a"], t["zs"], t["za"], z_) - 0.02:
                    break
                r_max += 0.02
            bar(trc, side, (sc + 0.14 * math.cos(ang), t["z0"] + 0.14 * math.sin(ang)),
                (sc + r_max * math.cos(ang), t["z0"] + r_max * math.sin(ang)), 0.06, wg, wbk, DRESS)
        for r_ in (0.14, 0.62):                                     # hub and wheel rim (half circles)
            pts_in = [(sc + (r_ - 0.03) * math.cos(a_), t["z0"] + (r_ - 0.03) * math.sin(a_))
                      for a_ in np.linspace(0.0, math.pi, 9)]
            pts_out = [(sc + (r_ + 0.03) * math.cos(a_), t["z0"] + (r_ + 0.03) * math.sin(a_))
                       for a_ in np.linspace(0.0, math.pi, 9)]
            for i in range(8):
                ext(trc, side, [pts_in[i], pts_in[i + 1], pts_out[i + 1], pts_out[i]], wg, wbk, DRESS)
    elif side == "W":
        p = WWIN
        a, zs, za = p["a"], p["zs"], p["za"]
        for sg in (-1, 1):
            colonnette(trim, side, sc + sg * (a + 0.08), p["z0"], zs, 0.0, 0.14)
            box(trim, side, sc + sg * (a + 0.30) - 0.08, sc + sg * (a + 0.30) + 0.08, 0.0, 0.15, zs - 0.30, zs, DRESS)
        arch_ring(trim, side, sc, a, zs, za, 0.10, 0.25, 0.0, 0.15, DRESS, 8)
        box(trim, side, sc - a - 0.25, sc + a + 0.25, 0.0, 0.14, p["z0"] - 0.16, p["z0"] + 0.02, DRESS)   # sill
        wbk = -p["depth"]
        wg = wbk - 0.06
        colonnette(trc, side, sc, 12.05, 13.05, wbk, wbk + 0.12, 0.12)           # between the two small lights
        # dressed transom / sill band across the recess: the pair of small lights reads as separate openings under
        # the traceried head (review defect 5; Street View bzzuajGf, zoomed)
        box(trc, side, sc - p["a"], sc + p["a"], wbk, wbk + 0.16, 13.14, 13.30, DRESS)
        box(trc, side, sc - p["a"], sc + p["a"], wbk, wbk + 0.19, 13.10, 13.15, DRESS)   # its drip
        box(trc, side, sc - 0.05, sc + 0.05, wg, wbk, 13.35, 14.45, DRESS)       # head: centre mullion
        zc, rr = 14.95, 0.42                                                     # rose with six spokes
        ring_in = [(sc + (rr - 0.04) * math.cos(a_), zc + (rr - 0.04) * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 13)]
        ring_out = [(sc + (rr + 0.04) * math.cos(a_), zc + (rr + 0.04) * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 13)]
        for i in range(12):
            ext(trc, side, [ring_in[i], ring_in[i + 1], ring_out[i + 1], ring_out[i]], wg, wbk, DRESS)
        for k in range(6):
            ang = math.radians(30 + 60 * k)
            bar(trc, side, (sc, zc), (sc + (rr - 0.04) * math.cos(ang), zc + (rr - 0.04) * math.sin(ang)), 0.05, wg, wbk,
                DRESS)
        for sg in (-1, 1):                                                       # two sub-arches over the mullion
            pts = arch_pts(sc + sg * 0.47, 0.42, 14.2, 14.55, 4)
            for i in range(len(pts) - 1):
                bar(trc, side, pts[i], pts[i + 1], 0.06, wg, wbk, DRESS)
    else:
        p = LANCET_NE
        arch_ring(trim, side, sc, p["a"], p["zs"], p["za"], 0.06, 0.16, 0.0, 0.10, DRESS, 4)
        box(trim, side, sc - p["a"] - 0.12, sc + p["a"] + 0.12, 0.0, 0.10, p["z0"] - 0.14, p["z0"], DRESS)
    # --- 3-light band on a corbelled shelf
    hw = 1.05
    box(trim, side, sc - hw, sc + hw, 0.0, 0.20, 20.45, 20.72, DRESS)
    box(trim, side, sc - hw, sc + hw, 0.0, 0.16, 22.07, 22.32, DRESS)
    for off in (-0.9, -0.3, 0.3, 0.9):
        box(trim, side, sc + off - 0.07, sc + off + 0.07, 0.0, 0.16, 20.20, 20.45, DRESS)
        colonnette(trim, side, sc + off, 20.72, 22.07, 0.0, 0.10, 0.12)
    # --- belfry: hood, jamb colonnettes, centre colonnette, louvre slats
    b, l = BELFRY, BLANCET
    arch_ring(trim, side, sc, b["a"], b["zs"], b["za"], 0.10, 0.26, 0.0, 0.15, DRESS, 8)
    # receding orders of the belfry arch (review defect 3: Street View Dec 2024 shows 2-3 moulded orders on clustered
    # colonnettes): an outer archivolt flush with the face and an inner order stepped back into the reveal, springing
    # from the jamb colonnette capitals
    arch_ring(trim, side, sc, b["a"], b["zs"], b["za"], -0.02, 0.08, -0.06, 0.02, DRESS, 8)
    arch_ring(trim, side, sc, b["a"], b["zs"], b["za"], -0.16, -0.04, -0.18, -0.08, DRESS, 8)
    for sg in (-1, 1):
        box(trim, side, sc + sg * (b["a"] + 0.18) - 0.09, sc + sg * (b["a"] + 0.18) + 0.09, 0.0, 0.15,
            b["zs"] - 0.40, b["zs"], DRESS)
        colonnette(trim, side, sc + sg * (b["a"] - 0.09), b["z0"], b["zs"], -0.18, -0.02, 0.14)
    wbk = -b["depth"]
    colonnette(trc, side, sc, l["z0"], l["zs"], wbk, wbk + 0.12, 0.13)
    wl = wbk - l["depth"]
    for sg in (-1, 1):
        lc = sc + sg * l["off"]
        arch_ring(trim, side, lc, l["a"], l["zs"], l["za"], 0.0, 0.08, wbk, wbk + 0.05, DRESS, 6)
        z = l["z0"] + 0.18
        while z < l["za"] - 0.12:
            h_ = arch_hw(l["a"], l["zs"], l["za"], z + 0.03) - 0.01
            if h_ > 0.05:
                ext_wz(trc, side, [(wl + 0.01, z), (wbk - 0.01, z - 0.10), (wbk - 0.01, z - 0.06), (wl + 0.01, z + 0.04)],
                       lc - h_, lc + h_, LOUV)
            z += 0.22
    rr = OCULUS["r"]                                                 # oculus: moulded ring + quatrefoil cusps
    ring_in = [(sc + rr * math.cos(a_), OCULUS["zc"] + rr * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 13)]
    ring_out = [(sc + (rr + 0.08) * math.cos(a_), OCULUS["zc"] + (rr + 0.08) * math.sin(a_)) for a_ in np.linspace(0, 2 * math.pi, 13)]
    for i in range(12):
        ext(trim, side, [ring_in[i], ring_in[i + 1], ring_out[i + 1], ring_out[i]], wbk, wbk + 0.05, DRESS)
    for k in range(4):
        ang = math.radians(45 + 90 * k)
        bar(trc, side, (sc, OCULUS["zc"]), (sc + rr * math.cos(ang), OCULUS["zc"] + rr * math.sin(ang)), 0.05,
            wbk - OCULUS["depth"], wbk, DRESS)
    # --- gallery: colonnettes, little hoods
    g = GALLERY
    for off in (-1.68, -0.84, 0.0, 0.84, 1.68):
        colonnette(trim, side, sc + off, g["z0"] - 0.03, g["zs"] + 0.08, 0.0, 0.10, 0.12)
    for off in g["offs"]:
        arch_ring(trim, side, sc + off, g["a"], g["zs"], g["za"], 0.05, 0.14, 0.0, 0.08, DRESS, 4)
    trim.mesh(f"Trim_{side}", COLLS[f"FACADE_{side}"], {"cm_collide": 0})
    trc.mesh(f"Tracery_{side}", COLLS[f"FACADE_{side}"], {"cm_collide": 0})

# ------------------------------------------------------------------ 5. entrance: landing + steps to Fifth Ave (collide)
ent = MB()
sc = SC["S"]
STEP_U = (sc - 1.80, U1 + 0.25)          # landing / top-step extent along the face (turret edge to past the SE corner)
LAND_D = 1.00                            # landing depth in front of the plinth line
TREAD = 0.33
N_RISERS = 6
v_land = V0 - LAND_D
v_bottom = v_land - (N_RISERS - 1) * TREAD
z_foot = grade(sc + 0.8, v_bottom - 0.15)
RISE = (LANDING - z_foot) / N_RISERS
box_uv_plan(ent, [(STEP_U[0], v_land), (STEP_U[1], v_land), (STEP_U[1], V0), (STEP_U[0], V0)], G, LANDING, STONE)
for k in range(1, N_RISERS):
    ztop = LANDING - k * RISE
    u0, u1 = STEP_U[0] - 0.10 * k, STEP_U[1] + 0.10 * k           # the lower steps spread wider
    va, vb = v_land - k * TREAD, v_land - (k - 1) * TREAD + 0.02
    box_uv_plan(ent, [(u0, va), (u1, va), (u1, vb), (u0, vb)], G, ztop, STONE)
ent.mesh("Entrance_S_Steps", COLLS["FACADE_S"])
STAIR = dict(landing=LANDING, rise=round(RISE, 3), risers=N_RISERS, foot=round(z_foot, 2), v_bottom=v_bottom)

# stone cheek walls at both ends of the flight (review defect 2; Street View rh7RWkwe / bzzuajGf: the steps are closed by
# low dressed-stone cheeks). Each cheek is a flat block beside the landing (tucked 0.05 into the wall / buttress, which
# also closes the W notch to the turret base) and a sloped block down the flight whose inner edge follows the widening
# treads, so every tread end is buried in stone and the treads keep their full width. Both collide; the caps are dressed.
CHEEK_T = 0.45                     # cheek thickness
CHEEK_H = 0.37                     # top of the cheek over the landing (11.15), dressed cap 0.08 on top
CHEEK_FOOT_H = 0.40                # top of the cheek over the paving at the foot


def cheek(name, sgn):
    """sgn -1 = W end (turret side), +1 = E end"""
    mb = MB()
    u_in_top = (STEP_U[0] + 0.05) if sgn < 0 else (STEP_U[1] - 0.05)
    u_in_bot = u_in_top + sgn * 0.10 * (N_RISERS - 1)
    v_end = v_bottom - 0.05
    z_top, z_bot = LANDING + CHEEK_H, z_foot + CHEEK_FOOT_H

    def quad(ui0, ui1, va, vb, za0, za1, zb0, zb1, m, pad=0.0):
        """plan parallelogram from v = va (inner edge ui0) to v = vb (inner edge ui1), thickness CHEEK_T outward;
        bottom z za0 / zb0 and top z za1 / zb1 at va / vb"""
        lo_a, lo_b = ui0 - sgn * pad, ui1 - sgn * pad
        hi_a, hi_b = ui0 + sgn * (CHEEK_T + pad), ui1 + sgn * (CHEEK_T + pad)
        plan = [(lo_a, va, za0, za1), (hi_a, va, za0, za1), (hi_b, vb, zb0, zb1), (lo_b, vb, zb0, zb1)]
        pts = [(*W(u, v), z0) for u, v, z0, _ in plan] + [(*W(u, v), z1) for u, v, _, z1 in plan]
        mb.solid(pts, prism_faces(4), m)

    # flat block beside the landing, into the wall face (v V0 + 0.05) or the E-face SE buttress
    quad(u_in_top, u_in_top, V0 + 0.05, v_land, G, z_top, G, z_top, STONE)
    quad(u_in_top, u_in_top, V0 + 0.05, v_land - 0.04, z_top - 0.02, z_top + 0.08, z_top - 0.02, z_top + 0.08, DRESS,
         0.04)
    # sloped block down the flight
    quad(u_in_top, u_in_bot, v_land, v_end, G, z_top, G, z_bot, STONE)
    quad(u_in_top, u_in_bot, v_land - 0.04, v_end - 0.04, z_top - 0.06, z_top + 0.08, z_bot - 0.06, z_bot + 0.08,
         DRESS, 0.04)
    mb.mesh(name, COLLS["FACADE_S"])


cheek("Entrance_S_Cheek_W", -1)
cheek("Entrance_S_Cheek_E", +1)

# central handrail (Street View: one rail down the middle-right of the flight)
rail = MB()
u_r = sc + 1.20


def rail_post(u, v, z0, z1):
    box_uv_plan(rail, [(u - 0.025, v - 0.025), (u + 0.025, v - 0.025), (u + 0.025, v + 0.025), (u - 0.025, v + 0.025)],
                z0, z1, IRON)


v_top, v_low = v_land + 0.30, v_bottom + 0.15
z_top_n, z_low_n = LANDING, LANDING - (N_RISERS - 1) * RISE
for v_, z_ in ((v_top, z_top_n), (v_land - 0.05, z_top_n), (v_low, z_low_n)):
    rail_post(u_r, v_, z_ - 0.02, z_ + 0.92)
pts = [(v_top, z_top_n + 0.92), (v_land - 0.05, z_top_n + 0.92), (v_low, z_low_n + 0.92)]
for (va, za_), (vb, zb_) in zip(pts[:-1], pts[1:]):
    seg = [(u_r - 0.025, va), (u_r + 0.025, va), (u_r + 0.025, vb), (u_r - 0.025, vb)]
    q = [(*W(u, v), (za_ if abs(v - va) < 1e-9 else zb_) - 0.025) for u, v in seg] + \
        [(*W(u, v), (za_ if abs(v - va) < 1e-9 else zb_) + 0.025) for u, v in seg]
    rail.solid(q, prism_faces(4), IRON)
rail.mesh("Handrail_S", COLLS["RAIL_DETAIL"], {"cm_collide": 0})

# ------------------------------------------------------------------ 6. trim detail: strings, corbel table, buttress caps
td = MB()
for z0, z1 in STRINGS:
    for side in SIDES:
        s0, s1 = SPAN[side]
        box(td, side, s0 - 0.10, s1 + 0.10, -0.05, 0.10, z0, z1, DRESS)
for side in SIDES:
    s0, s1 = SPAN[side]
    n = int((s1 - s0 - 0.3) / 0.45) + 1
    for k in range(n):
        s = s0 + 0.15 + k * (s1 - s0 - 0.3) / (n - 1)
        if in_turret(side, s, 0.1, 0.05):
            continue
        box(td, side, s - 0.09, s + 0.09, 0.0, 0.20, CORBEL_Z[0], CORBEL_Z[1], DRESS)
        ext_wz(td, side, [(0.0, CORBEL_Z[0] - 0.12), (0.12, CORBEL_Z[0]), (0.0, CORBEL_Z[0])], s - 0.09, s + 0.09, DRESS)
SIDE_OF = {(-1, 0): "W", (1, 0): "E", (0, 1): "N", (0, -1): "S"}
(t0, p0), (t1, p1) = BUTT_STAGES
for name, ((nu, nv), cu, cv, sgn) in BUTTS.items():
    side = SIDE_OF[(nu, nv)]
    if nu:
        r_ = sorted((cv, cv + sgn * BUTT_W))
        ss = sorted([r_[0], r_[1]]) if side == "E" else sorted([-r_[0], -r_[1]])
    else:
        r_ = sorted((cu, cu + sgn * BUTT_W))
        ss = sorted([r_[0], r_[1]]) if side == "S" else sorted([-r_[0], -r_[1]])
    sa, sb = ss
    ext_wz(td, side, [(p1, t0), (p0 + 0.03, t0), (p0 + 0.03, t0 + 0.06), (p1, t0 + 0.36)], sa, sb, DRESS)   # set-off
    ext_wz(td, side, [(0.0, t1), (p1 + 0.03, t1), (p1 + 0.03, t1 + 0.06), (0.0, t1 + 0.42)], sa, sb, DRESS)
    ext(td, side, [(sa, t1), (sb, t1), ((sa + sb) / 2, t1 + 0.62)], p1 - 0.06, p1 + 0.03, DRESS)          # gablet
td.mesh("Trim_Strings_Corbels", COLLS["TRIM_DETAIL"])

# carved lattice (diaper) frieze between the belfry hood and the gallery string (review defect 3; Street View Dec 2024,
# zoomed): a dressed panel 0.03 proud with fillets, and two staggered rows of lozenges in relief. Detail only.
FRIEZE = dict(z0=35.70, z1=36.70, pitch=0.30, hw=0.15, hh=0.24)
fz = MB()
for side in SIDES:
    s0, s1 = SPAN[side]
    ext_s = 0.03 if side in ("S", "N") else 0.0            # S / N panels wrap the corner, E / W stop at it (no coplanar ends)
    ss = [s for s in np.linspace(s0 - ext_s, s1 + ext_s, 400) if not in_turret(side, s, 0.03, 0.12)]
    sa, sb = min(ss), max(ss)
    box(fz, side, sa, sb, 0.0, 0.03, FRIEZE["z0"], FRIEZE["z1"], DRESS)
    for z0, z1 in ((FRIEZE["z0"] - 0.08, FRIEZE["z0"]), (FRIEZE["z1"], FRIEZE["z1"] + 0.08)):
        box(fz, side, sa, sb, 0.0, 0.06, z0, z1, DRESS)
    zc0 = (FRIEZE["z0"] + FRIEZE["z1"]) / 2
    for row, zc in enumerate((zc0 - FRIEZE["hh"], zc0 + FRIEZE["hh"])):
        n = int((sb - sa) / FRIEZE["pitch"]) + 2
        for k in range(-1, n):
            c = sa + 0.08 + FRIEZE["hw"] + k * FRIEZE["pitch"] + (FRIEZE["pitch"] / 2 if row else 0.0)
            if c - FRIEZE["hw"] < sa + 0.02 or c + FRIEZE["hw"] > sb - 0.02:
                continue
            h = FRIEZE["hh"] - 0.02
            ext(fz, side, [(c - FRIEZE["hw"] + 0.02, zc), (c, zc - h), (c + FRIEZE["hw"] - 0.02, zc), (c, zc + h)],
                0.03, 0.065, DRESS)
fz.mesh("Trim_Frieze", COLLS["TRIM_DETAIL"], {"cm_collide": 0})

# ------------------------------------------------------------------ 7. roofs: merlon copings, deck hatch
rf = MB()
for a, b, c, d in MERLONS:
    box_uv_plan(rf, [(a - 0.04, c - 0.04), (b + 0.04, c - 0.04), (b + 0.04, d + 0.04), (a - 0.04, d + 0.04)],
                PARAPET_TOP - 0.12, PARAPET_TOP + 0.02, DRESS)
for side in SIDES:                                              # crenel sill copings
    s0, s1 = SPAN[side]
    box(rf, side, s0, s1, -PARAPET_W, 0.04, Z_CREN - 0.02, Z_CREN + 0.04, DRESS)
rf.mesh("Roof_Copings", COLLS["ROOFS"], {"cm_collide": 0})

# ------------------------------------------------------------------ 8. turret detail: rings, slit lights, gargoyle
tt = MB()
for z0, z1 in [(10.55, 10.75), (20.45, 20.72)] + STRINGS:
    frustum(tt, cu_t, cv_t, r_t + 0.08, r_t + 0.08, 16, z0, z1, DRESS)
frustum(tt, cu_t, cv_t, r_t + 0.15, r_t + 0.15, 16, G + 0.3, 10.55, STONE)          # turret plinth
frustum(tt, cu_t, cv_t, CROWN["r"] + 0.04, CROWN["r"] + 0.04, 16, CROWN["z_deck"] - 0.12, CROWN["z_deck"] + 0.02,
        DRESS)
ang = math.radians(213.75)                                     # facet centre facing SW
ap = r_t * math.cos(math.pi / 16)
du, dv = math.cos(ang), math.sin(ang)
pu, pv = -dv, du
for z0, z1 in ((13.0, 13.9), (17.6, 18.6), (23.6, 24.6), (29.4, 30.4), (34.6, 35.5)):
    for hw_, w0_, w1_, m_ in ((0.16, ap - 0.02, ap + 0.05, DRESS), (0.07, ap + 0.05, ap + 0.06, IRON)):
        q = [(cu_t + du * w0_ - pu * hw_, cv_t + dv * w0_ - pv * hw_), (cu_t + du * w1_ - pu * hw_, cv_t + dv * w1_ - pv * hw_),
             (cu_t + du * w1_ + pu * hw_, cv_t + dv * w1_ + pv * hw_), (cu_t + du * w0_ + pu * hw_, cv_t + dv * w0_ + pv * hw_)]
        box_uv_plan(tt, q, z0 - (0.08 if m_ == DRESS else 0.0), z1 + (0.08 if m_ == DRESS else 0.0), m_)
gl = math.hypot(*GARGOYLE_DIR)
du, dv = GARGOYLE_DIR[0] / gl, GARGOYLE_DIR[1] / gl
pu, pv = -dv, du


def g_box(r0, r1, hw_, z0, z1, z0b=None, z1b=None):
    z0b = z0 if z0b is None else z0b
    z1b = z1 if z1b is None else z1b
    q = [(cu_t + du * r0 - pu * hw_, cv_t + dv * r0 - pv * hw_), (cu_t + du * r1 - pu * hw_, cv_t + dv * r1 - pv * hw_),
         (cu_t + du * r1 + pu * hw_, cv_t + dv * r1 + pv * hw_), (cu_t + du * r0 + pu * hw_, cv_t + dv * r0 + pv * hw_)]
    zz0 = [z0, z0b, z0b, z0]
    zz1 = [z1, z1b, z1b, z1]
    pts = [(*W(u, v), z) for (u, v), z in zip(q, zz0)] + [(*W(u, v), z) for (u, v), z in zip(q, zz1)]
    tt.solid(pts, prism_faces(4), DRESS)


g_box(0.55, 1.35, 0.12, 42.52, 42.84, 42.60, 42.80)            # body, tapering down to the snout
g_box(1.30, 1.58, 0.15, 42.48, 42.90, 42.55, 42.78)            # head
g_box(0.60, 0.95, 0.16, 42.30, 42.52)                          # haunch / bracket under it
tt.mesh("Turret_Detail", COLLS["TURRET_DETAIL"])

# ------------------------------------------------------------------ report + save
tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print(f"FACADES model triangles {tris}; stair {STAIR}")
bpy.ops.wm.save_mainfile()

"""Heinz Memorial Chapel PASS 2: facades + roofs. Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/heinz_memorial_chapel.blend \
        --python blender/reference/heinz_memorial_chapel/src/facades.py

1. re-runs massing.py in-process (no save), so the massing is always fresh (the massing walls are the wall planes),
2. rebuilds HEINZ_MEMORIAL_CHAPEL_FACADE_{W,S,N,E}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _FLECHE_DETAIL,
3. box UVs (1 unit = 1 m), saves.

Plan frame from massing.py (TH = 43.26 deg; u NE along the nave, v NW). Every wall is a local frame (s along the
wall, w outward from the massing wall plane, z up); the outward normal of a CCW (u, v) edge is (dv, -du).
Openings are built proud of the massing walls: dark stained glass on the wall plane, then limestone surrounds
(one or two stepped orders, 0.3-0.5 m deep) so every window reads as a deep reveal, mullions and Y / oculus
tracery, transoms, sills. The west porch is really open (massing piers + block over the arch) with three
stepped archivolt orders, colonnettes, the tympanum, the trumeau and the two pairs of red doors with iron straps.

Imagery (reference only, nothing saved or traced): the head-on west-front photo (Commons "Heinz Memorial Chapel,
exterior.jpg", Dec 2015, pre-scaffold) scaled at 0.085 m/px between the lawn (7.7) and the porch gable (23.2,
lidar), which also fixed the flèche stages; the head-on south-transept photo (Commons, Aug 2026) at 0.094 m/px
between the grade (7.3) and the transept-gable pinnacles (42.0, lidar); the Google 3D views (north transept, apse)
and Street View from the Cathedral lawn and Fifth Ave. Pitt lists the accessible entrance on the north side, off a
level walk from Fifth Ave, with an automatic door.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/heinz_memorial_chapel/src"
PARENT = "HEINZ_MEMORIAL_CHAPEL"

# ---- fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
NAVE_WP, AISLE_LP, TRANS, TROOF = NS["NAVE_WP"], NS["AISLE_LP"], NS["TRANS"], NS["TROOF"]
PORTAL, PORTAL_OPEN, SACRISTY, FLECHE = NS["PORTAL"], NS["PORTAL_OPEN"], NS["SACRISTY"], NS["FLECHE"]
WALL_TOP, AISLE_EAVE = NS["WALL_TOP"], NS["AISLE_EAVE"]
dem = NS["dem"]
DZ = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def grade(u, v):
    """bilinear lidar ground (REF_terrain source) at plan point (u, v)"""
    x, y = W(u, v)
    fi, fj = (x - dem["x0"]) / dem["cell"], (y - dem["y0"]) / dem["cell"]
    i0, j0 = int(math.floor(fi)), int(math.floor(fj))
    a, b = fi - i0, fj - j0
    return float(DZ[j0, i0] * (1 - a) * (1 - b) + DZ[j0, i0 + 1] * a * (1 - b) + DZ[j0 + 1, i0] * (1 - a) * b
                 + DZ[j0 + 1, i0 + 1] * a * b)


# ------------------------------------------------------------------ materials (<= 8: the pack's mesh budget)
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


LIME, SLATE, LEAD = "MAT_Limestone", "MAT_Slate", "MAT_LeadCopper"
GLASS, RED, IRON, OAK = "MAT_StainedGlass", "MAT_DoorRed", "MAT_IronBlack", "MAT_DoorOak"
mat(GLASS, (0.05, 0.06, 0.09), 0.08, 0.2, cull=False)    # Connick stained glass: near-black from outside, leaded
mat(RED, (0.50, 0.07, 0.08), 0.55)                       # the west doors are painted red (photos)
mat(IRON, (0.06, 0.06, 0.06), 0.5, 0.6)                  # wrought-iron straps, lanterns, louvres
mat(OAK, (0.33, 0.22, 0.13), 0.6)                        # oak doors at the north (accessible) entrance


# ------------------------------------------------------------------ geometry builder
class Fr:
    """wall frame: origin (u, v), unit direction d along the wall, outward normal n = (dv, -du)"""

    def __init__(s, p0, p1=None, d=None):
        if d is None:
            du, dv = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(du, dv)
            d = (du / L, dv / L)
            s.L = L
        s.o, s.d, s.n = p0, d, (d[1], -d[0])

    def uv(s, ss, w):
        return (s.o[0] + ss * s.d[0] + w * s.n[0], s.o[1] + ss * s.d[1] + w * s.n[1])

    def P(s, ss, w, z):
        return (*W(*s.uv(ss, w)), z)


class MB:
    """one output object; faces of convex solids, each face oriented away from its solid's centroid"""

    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def solid(s, pts, faces, m):
        P = [np.array(p, float) for p in pts]
        cen = sum(P) / len(P)
        mi = s._mi(m)
        for f in faces:
            fp = [P[i] for i in f]
            nrm = np.zeros(3)
            for i in range(1, len(fp) - 1):
                nrm += np.cross(fp[i] - fp[0], fp[i + 1] - fp[0])
            if np.linalg.norm(nrm) < 1e-10:
                continue
            fc = sum(fp) / len(fp)
            if nrm @ (fc - cen) < 0:
                f = f[::-1]
            base = len(s.v)
            s.v += [tuple(P[i]) for i in f]
            s.f.append(tuple(range(base, base + len(f))))
            s.m.append(mi)

    def mesh(s, name, coll, props=None):
        if not s.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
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


def ext(mb, fr, poly_sz, w0, w1, m):
    """convex polygon in (s, z) extruded from w0 to w1"""
    pts = [fr.P(a, w0, z) for a, z in poly_sz] + [fr.P(a, w1, z) for a, z in poly_sz]
    mb.solid(pts, prism_faces(len(poly_sz)), m)


def ext_wz(mb, fr, poly_wz, s0, s1, m):
    """convex polygon in (w, z) extruded along the wall from s0 to s1"""
    pts = [fr.P(s0, w, z) for w, z in poly_wz] + [fr.P(s1, w, z) for w, z in poly_wz]
    mb.solid(pts, prism_faces(len(poly_wz)), m)


def box(mb, fr, s0, s1, w0, w1, z0, z1, m):
    if s1 - s0 > 1e-4 and w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
        ext(mb, fr, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], w0, w1, m)


def wbox(mb, u0, u1, v0, v1, z0, z1, m):
    """axis box in the plan frame"""
    fr = Fr((u0, v0), d=(1.0, 0.0))     # n = (0, -1): w = v0 - v
    box(mb, fr, 0, u1 - u0, -(v1 - v0), 0, z0, z1, m)


def ngon_pts(cu, cv, r, n, rot=0.0):
    return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cv + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def vfrustum(mb, cu, cv, r0, r1, n, z0, z1, m, rot=0.0):
    b = ngon_pts(cu, cv, r0, n, rot)
    if r1 <= 1e-6:
        pts = [(*W(u, v), z0) for u, v in b] + [(*W(cu, cv), z1)]
        faces = [list(range(n))] + [[i, (i + 1) % n, n] for i in range(n)]
    else:
        t = ngon_pts(cu, cv, r1, n, rot)
        pts = [(*W(u, v), z0) for u, v in b] + [(*W(u, v), z1) for u, v in t]
        faces = prism_faces(n)
    mb.solid(pts, faces, m)


# ------------------------------------------------------------------ pointed arches
def arch(sc, a, zs, za, n):
    """pointed (two-centred) arch from (sc - a, zs) over the apex (sc, za) to (sc + a, zs): 2n + 1 points"""
    h = za - zs
    R = (a * a + h * h) / (2 * a)
    cl = sc - a + R
    t_end = math.acos(max(-1.0, min(1.0, (sc - cl) / R)))
    left = [(cl + R * math.cos(math.pi + (t_end - math.pi) * k / n), zs + R * math.sin(math.pi + (t_end - math.pi) * k / n))
            for k in range(n + 1)]
    left[-1] = (sc, za)
    right = [(2 * sc - x, z) for x, z in reversed(left[:-1])]
    return left + right


def arch_poly(sc, a, z0, zs, za, n):
    """closed convex outline: sill line + jambs + pointed head"""
    return [(sc - a, z0), (sc + a, z0)] + list(reversed(arch(sc, a, zs, za, n)))


def ring(mb, fr, sc, a_in, a_out, zs, za_in, za_out, w0, w1, m, n=8, z_jamb0=None):
    """arch moulding between two pointed arches (+ jambs down to z_jamb0)"""
    A, B = arch(sc, a_in, zs, za_in, n), arch(sc, a_out, zs, za_out, n)
    for k in range(len(A) - 1):
        ext(mb, fr, [A[k], A[k + 1], B[k + 1], B[k]], w0, w1, m)
    if z_jamb0 is not None:
        box(mb, fr, sc - a_out, sc - a_in, w0, w1, z_jamb0, zs, m)
        box(mb, fr, sc + a_in, sc + a_out, w0, w1, z_jamb0, zs, m)


def circle_ring(mb, fr, sc, zc, r_in, r_out, w0, w1, m, n=12):
    for k in range(n):
        t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        ext(mb, fr, [(sc + r_in * math.cos(t0), zc + r_in * math.sin(t0)), (sc + r_out * math.cos(t0), zc + r_out * math.sin(t0)),
                     (sc + r_out * math.cos(t1), zc + r_out * math.sin(t1)), (sc + r_in * math.cos(t1), zc + r_in * math.sin(t1))],
            w0, w1, m)


def window(det, fr, sc, width, z0, zs, za, lights=2, transoms=(), orders=((0.28, 0.32),), n=8, oculus=True):
    """gothic window on wall frame fr: glass on the wall plane, stepped surrounds, mullions + Y/oculus tracery"""
    a = width / 2
    ext(det, fr, arch_poly(sc, a, z0, zs, za, n), 0.0, 0.06, GLASS)
    a_in, za_in = a, za
    for fw, proj in orders:                         # stepped reveal orders, outermost projects most
        ring(det, fr, sc, a_in, a_in + fw, zs, za_in, za_in + fw * 1.15, 0.0, proj, LIME, n, z_jamb0=z0)
        a_in, za_in = a_in + fw, za_in + fw * 1.15
    proj_max = max(p for _, p in orders)
    ext_wz(det, fr, [(0.0, z0 - 0.32), (proj_max + 0.12, z0 - 0.32), (proj_max + 0.12, z0 - 0.18), (0.0, z0 + 0.02)],
           sc - a_in - 0.12, sc + a_in + 0.12, LIME)                 # weathered sill
    if lights > 1:
        lw = width / lights
        sub_rise = min((za - zs) * 0.55, lw * 0.9)
        for i in range(1, lights):
            s_i = sc - a + i * lw
            box(det, fr, s_i - 0.08, s_i + 0.08, 0.0, 0.18, z0, zs + sub_rise * 0.5, LIME)
        for j in range(lights):
            c = sc - a + (j + 0.5) * lw
            aj = lw / 2 - 0.08
            ring(det, fr, c, aj, aj + 0.08, zs, zs + sub_rise, zs + sub_rise + 0.1, 0.0, 0.16, LIME, max(4, n // 2))
        if oculus:
            top = zs + sub_rise + 0.1
            room = za - top
            r = min(a * 0.42, room * 0.42)
            if r > 0.2:
                circle_ring(det, fr, sc, top + room * 0.45, r - 0.1, r, 0.0, 0.16, LIME, 10)
    for zt in transoms:
        box(det, fr, sc - a, sc + a, 0.0, 0.16, zt - 0.08, zt + 0.08, LIME)


# ------------------------------------------------------------------ collections
def coll_of(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.data.collections[PARENT].children.link(c)
    for o in list(c.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    return c


COLLS = {k: coll_of(f"{PARENT}_{k}") for k in
         ("FACADE_W", "FACADE_S", "FACADE_N", "FACADE_E", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL", "FLECHE_DETAIL")}
B = {k: MB() for k in COLLS}
WD, TD, FD = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["FLECHE_DETAIL"]

# ------------------------------------------------------------------ wall frames
NE = [Fr(NAVE_WP[i], NAVE_WP[(i + 1) % 8]) for i in range(8)]
# 0 S clerestory, 1 SE chancel chamfer, 2 chancel E face, 3 NE chamfer, 4 N clerestory, 5 NW chamfer, 6 west face, 7 SW chamfer
AE = [Fr(AISLE_LP[i], AISLE_LP[(i + 1) % 6]) for i in range(6)]
# 0 S aisle, 1 SE ambulatory, 2 E ambulatory, 3 NE ambulatory, 4 N aisle, 5 west end (u -394.1)
T_S = Fr((TRANS["u0"], TRANS["v0"]), (TRANS["u1"], TRANS["v0"]))       # S transept face v 382.6 (s = u + 380)
T_N = Fr((TRANS["u1"], TRANS["v1"]), (TRANS["u0"], TRANS["v1"]))       # N transept face v 399.4 (s = -367.6 - u)
SAC = SACRISTY
SAC_N = Fr((SAC["u1"], SAC["v1"]), (SAC["u0"], SAC["v1"]))             # sacristy N face v 406.4 (s = -362.4 - u)
SAC_W = Fr((SAC["u0"], SAC["v1"]), (SAC["u0"], SAC["v0"]))             # sacristy W face u -370.0
SAC_E = Fr((SAC["u1"], SAC["v0"]), (SAC["u1"], SAC["v1"]))             # sacristy E face u -362.4
PF = Fr((PORTAL["u0"], PORTAL["v1"]), (PORTAL["u0"], PORTAL["v0"]))    # porch front u -395.5 (s = 395.5 - v)


def s_of_u(fr, u):
    """s on a wall frame whose direction is along +-u"""
    return (u - fr.o[0]) * fr.d[0]


Z_CL0, Z_CLS, Z_CLA = 17.6, 25.0, 27.5      # clerestory / chancel window sill, springing, apex
Z_AL0, Z_ALS, Z_ALA = 9.0, 12.0, 13.4       # aisle window sill, springing, apex

# ---------------------------------------------------------------- upper windows (clerestory, chancel, west gallery)
for fr, u in ((NE[0], -385.98), (NE[0], -360.8), (NE[4], -385.98), (NE[4], -360.8)):
    window(WD, fr, s_of_u(fr, u), 2.6, Z_CL0, Z_CLS, Z_CLA, 2, transoms=(21.3,))
for i in (1, 3, 5, 7):                                   # chamfer windows: chancel (1, 3) and west gallery (5, 7)
    window(WD, NE[i], NE[i].L / 2, 2.3, Z_CL0, Z_CLS, Z_CLA, 2, transoms=(21.3,))
window(WD, NE[2], NE[2].L / 2, 3.5, Z_CL0, Z_CLS - 0.4, Z_CLA + 0.3, 3, transoms=(21.3,))     # chancel E window
window(WD, NE[6], NE[6].L / 2, 2.8, 19.6, 25.6, 28.0, 2, transoms=(22.6,))                   # west window over the porch

# TransLat blocks: the deep two-order arches seen beside the transepts (upper) and the aisle-level windows (lower)
TL_N = Fr((-358.0, 399.3), (-394.1, 399.3))              # the N TransLat screens stand 5 cm proud of the aisle wall
for fr, side in ((AE[0], "S"), (TL_N, "N")):
    for u0, u1 in NS["TLAT_U"]:
        s0, s1 = sorted((s_of_u(fr, u0), s_of_u(fr, u1)))
        sc, wd = 0.5 * (s0 + s1), (s1 - s0) - 1.6
        window(WD, fr, sc, wd, 17.2, 24.4, 26.6, 2, transoms=(20.8,), orders=((0.3, 0.25), (0.35, 0.5)))
        if not (side == "N" and u0 > -370):                # the NE one is behind the sacristy annex
            window(WD, fr, sc, min(2.2, wd), Z_AL0, Z_ALS, Z_ALA, 2)

# aisle windows: five a side (west bay, bay between buttress and TransLat, TransLat (above), east bay)
for fr in (AE[0], AE[4]):
    for u in (-391.6, -386.0, -360.6):
        window(WD, fr, s_of_u(fr, u), 2.0, Z_AL0, Z_ALS, Z_ALA, 2)
for v0, v1 in ((382.65, 385.2), (396.9, 399.25)):        # single lancets in the low west ends of the aisles
    window(WD, AE[5], 399.25 - 0.5 * (v0 + v1), 0.9, 9.4, 12.2, 13.3, 1, n=6)
for i in (1, 2, 3):                                     # ambulatory round the chancel
    window(WD, AE[i], AE[i].L / 2, 2.0, Z_AL0, Z_ALS, Z_ALA, 2)
# sacristy annex: small lancets
window(WD, SAC_W, 3.5, 1.0, 9.2, 11.6, 12.4, 1, n=6)
window(WD, SAC_E, 3.5, 1.0, 9.2, 11.6, 12.4, 1, n=6)
for s in (1.3, 6.3):
    window(WD, SAC_N, s, 0.9, 9.2, 11.6, 12.4, 1, n=6)

# ---------------------------------------------------------------- transept ends: the 73-ft windows + gables
for fr in (T_S, T_N):
    # the south-transept photo: a containing arch (moulding, apex 36.3) over two separate 2.8 m lancets (8.6 to
    # 31.0) with a ~2 m stone pier between them, and a rosette (r 1.6, centre 33.2) in the head
    sc = fr.L / 2
    a = 4.3
    z0, zs, za = 8.6, 29.0, 36.3
    ring(WD, fr, sc, a, a + 0.35, zs, za, za + 0.4, 0.0, 0.3, LIME, 12, z_jamb0=z0)
    ring(WD, fr, sc, a + 0.35, a + 0.75, zs, za + 0.4, za + 0.85, 0.0, 0.55, LIME, 12, z_jamb0=z0 - 0.4)
    for side in (-1, 1):
        window(WD, fr, sc + side * 2.4, 2.8, z0, 28.6, 31.0, 2, transoms=(12.8, 17.0, 21.2, 25.2),
               orders=((0.22, 0.28),), n=8)
    ext(WD, fr, ngon_pts(sc, 33.2, 1.6, 16), 0.0, 0.06, GLASS)                     # rosette
    circle_ring(WD, fr, sc, 33.2, 1.6, 1.85, 0.0, 0.3, LIME, 16)
    circle_ring(WD, fr, sc, 33.2, 0.45, 0.6, 0.0, 0.18, LIME, 10)
    for k in range(6):
        t = math.pi * k / 3
        box(WD, fr, sc + 1.05 * math.cos(t) - 0.06, sc + 1.05 * math.cos(t) + 0.06, 0.0, 0.16,
            33.2 + 1.05 * math.sin(t) - 0.06, 33.2 + 1.05 * math.sin(t) + 0.06, LIME)
    c_u, c_v = fr.uv(sc, 0.38)                                                     # statue on the central pier
    vfrustum(TD, c_u, c_v, 0.12, 0.4, 8, 14.1, 14.7, LIME)                         # corbel
    vfrustum(TD, c_u, c_v, 0.3, 0.25, 8, 14.7, 16.9, LIME)                         # figure
    vfrustum(TD, c_u, c_v, 0.2, 0.12, 8, 16.9, 17.15, LIME)                        # head
    for sd in (-1, 1):                                                              # niche side shafts
        box(TD, fr, sc + sd * 0.62 - 0.07, sc + sd * 0.62 + 0.07, 0.0, 0.78, 14.4, 17.3, LIME)
    box(TD, fr, sc - 0.72, sc + 0.72, 0.0, 0.85, 17.3, 17.45, LIME)                # hood soffit slab
    ext(TD, fr, [(sc - 0.72, 17.45), (sc + 0.72, 17.45), (sc, 18.45)], 0.0, 0.85, LIME)   # gabled hood
    # gable: coping on both rakes, inner blind gable with a quatrefoil roundel, apex finial
    s_e0, s_e1 = s_of_u(fr, TROOF["u0"]), s_of_u(fr, TROOF["u1"])
    s_ap = s_of_u(fr, TROOF["uc"])
    for se in (s_e0, s_e1):
        ext(TD, fr, [(se, 37.7), (s_ap, TROOF["ridge"]), (s_ap, TROOF["ridge"] + 0.6), (se, 38.3)], -0.7, 0.12, LIME)
    for se in (s_e0, s_e1):                              # inner blind gable
        sm = s_ap + (se - s_ap) * 0.62
        ext(TD, fr, [(sm, 38.4), (s_ap, 44.2), (s_ap, 44.5), (sm, 38.7)], 0.0, 0.1, LIME)
    box(TD, fr, min(s_e0, s_e1) + 1.5, max(s_e0, s_e1) - 1.5, 0.0, 0.1, 38.25, 38.45, LIME)
    circle_ring(TD, fr, s_ap, 40.4, 0.85, 1.0, 0.0, 0.1, LIME, 12)
    c_u, c_v = fr.uv(s_ap, -0.3)
    vfrustum(TD, c_u, c_v, 0.3, 0.3, 4, TROOF["ridge"] + 0.3, 48.3, LIME, math.pi / 4)
    vfrustum(TD, c_u, c_v, 0.38, 0.0, 4, 48.3, 49.4, LIME, math.pi / 4)
    # parapet cornice at the transept walk (37.7)
    ext_wz(TD, fr, [(0.0, 36.95), (0.3, 37.1), (0.3, 37.35), (0.0, 37.35)], 0.0, fr.L, LIME)

# ---------------------------------------------------------------- nave cornice, pierced parapet, string courses
for i, fr in enumerate(NE):
    ext_wz(TD, fr, [(0.0, 27.75), (0.3, 27.95), (0.3, 28.3), (0.0, 28.3)], 0.0, fr.L, LIME)          # cornice
    ext_wz(TD, fr, [(0.0, 29.85), (0.14, 29.85), (0.14, 30.12), (0.0, 30.12)], 0.0, fr.L, LIME)      # coping
    npan = max(1, int(round(fr.L / 1.45)))
    pw = fr.L / npan
    for k in range(npan + 1):
        box(TD, fr, k * pw - 0.09, k * pw + 0.09, 0.0, 0.1, 28.3, 29.85, LIME)                         # parapet posts
    for k in range(npan):
        circle_ring(TD, fr, (k + 0.5) * pw, 29.07, 0.36, 0.5, 0.0, 0.08, LIME, 8)                     # quatrefoil roundels
for i in (5, 6, 7):                                        # string course over the porch across the west end
    ext_wz(TD, NE[i], [(0.0, 18.4), (0.28, 18.55), (0.28, 18.9), (0.0, 18.9)], 0.0, NE[i].L, LIME)
AISLE_CORNICE_SPANS = {0: ((0.0, 14.1), (26.5, None)), 4: ((0.0, 9.6), (22.0, None)),   # broken by the transept ends
                       5: ((0.0, 399.25 - 395.5), (399.25 - 386.4, None))}                # and by the porch
for i, fr in enumerate(AE):                               # aisle eaves cornice
    for s0, s1 in AISLE_CORNICE_SPANS.get(i, ((0.0, None),)):
        ext_wz(TD, fr, [(0.0, 13.75), (0.22, 13.85), (0.22, 14.15), (0.0, 14.15)], s0, fr.L if s1 is None else s1, LIME)


# ---------------------------------------------------------------- water table (meets the grade all round)
def water_table(mb, fr, s0, s1, step=4.0):
    n = max(1, int(math.ceil((s1 - s0) / step)))
    for k in range(n):
        a, b = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
        g = min(grade(*fr.uv(a, 0.4)), grade(*fr.uv(b, 0.4)), grade(*fr.uv(0.5 * (a + b), 0.4)))
        ext_wz(mb, fr, [(0.0, g - 0.35), (0.16, g - 0.35), (0.16, g + 0.72), (0.0, g + 0.86)], a, b, LIME)


for i, fr in enumerate(AE):
    side = {0: "FACADE_S", 1: "FACADE_E", 2: "FACADE_E", 3: "FACADE_E", 4: "FACADE_N", 5: "FACADE_W"}[i]
    if i == 5:
        water_table(B[side], fr, 0.0, 399.25 - 395.5)
        water_table(B[side], fr, 399.25 - 386.4, fr.L)
    elif i == 4:                                          # skip behind the sacristy
        s_a, s_b = sorted((s_of_u(fr, SAC["u0"]), s_of_u(fr, SAC["u1"])))
        water_table(B[side], fr, 0.0, s_a)
        water_table(B[side], fr, s_b, fr.L)
    else:
        water_table(B[side], fr, 0.0, fr.L)
for fr in (SAC_W, SAC_E):
    water_table(B["FACADE_N"], fr, 0.0, fr.L)
water_table(B["FACADE_N"], SAC_N, 0.0, 2.45)              # broken at the accessible door surround (s 2.45..5.15):
water_table(B["FACADE_N"], SAC_N, 5.15, SAC_N.L)          # review: the band covered the foot of the oak doors
for fr in (Fr((PORTAL["u0"], PORTAL["v0"]), (PORTAL["u1"], PORTAL["v0"])), Fr((PORTAL["u1"], PORTAL["v1"]), (PORTAL["u0"], PORTAL["v1"]))):
    water_table(B["FACADE_W"], fr, 0.0, fr.L)               # porch flanks
water_table(B["FACADE_W"], PF, 0.0, PORTAL["v1"] - 390.95 - PORTAL_OPEN["a"])        # porch piers' fronts
water_table(B["FACADE_W"], PF, 395.5 - 390.95 + PORTAL_OPEN["a"], PF.L)

# ---------------------------------------------------------------- west front: porch, archivolts, doors, steps
FW = B["FACADE_W"]
SC = 395.5 - 0.5 * (PORTAL["v0"] + PORTAL["v1"])          # porch axis on PF (s = 4.55)
Z_LAND = 7.85                                             # landing / door sill (lidar ground 7.71 at the threshold)
Z_TOPB = PORTAL_OPEN["top"]                               # underside of the massing block over the arch
W_DOOR = -1.4                                             # door plane = the aisle west face (u -394.1)
ORD = [(3.5, 16.7, 0.0, -0.45), (3.05, 16.2, -0.45, -0.9), (2.6, 15.75, -0.9, W_DOOR)]   # (a, apex, w front, w back)
Z_SPR = 12.4
for a, za, wf, wb in ORD:
    pts = arch(SC, a, Z_SPR, za, 10)
    for k in range(len(pts) - 1):
        (s0, z0), (s1, z1) = pts[k], pts[k + 1]
        ext(FW, PF, [(s0, z0), (s1, z1), (s1, Z_TOPB), (s0, Z_TOPB)], wb, wf, LIME)
    if a < 3.49:
        box(FW, PF, SC - 3.5, SC - a, wb, wf, Z_LAND - 0.05, Z_TOPB, LIME)
        box(FW, PF, SC + a, SC + 3.5, wb, wf, Z_LAND - 0.05, Z_TOPB, LIME)
    for sd in (-1, 1):                                    # colonnettes with capitals and bases at each order
        c_u, c_v = PF.uv(SC + sd * (a - 0.02), wf - 0.02)
        vfrustum(TD, c_u, c_v, 0.13, 0.13, 8, Z_LAND + 0.45, Z_SPR - 0.35, LIME)
        vfrustum(TD, c_u, c_v, 0.2, 0.2, 8, Z_LAND, Z_LAND + 0.45, LIME)
        vfrustum(TD, c_u, c_v, 0.13, 0.22, 8, Z_SPR - 0.35, Z_SPR, LIME)
    ring(TD, PF, SC, a - 0.02, a + 0.12, Z_SPR, za - 0.02, za + 0.12, wf - 0.02, wf + 0.04, LIME, 10)   # roll moulding
# tympanum, lintel, trumeau and the two red double doors with strap hinges
Z_LINT = 12.0
a3 = ORD[-1][0]
ext(FW, PF, [(SC - a3, Z_LINT), (SC + a3, Z_LINT)] + list(reversed(arch(SC, a3, Z_SPR, ORD[-1][1], 10))), W_DOOR, W_DOOR + 0.12, LIME)
box(FW, PF, SC - a3, SC + a3, W_DOOR, W_DOOR + 0.32, Z_LINT - 0.4, Z_LINT, LIME)
for k in range(5):                                        # tympanum: carved figures under little canopied niches
    s = SC - 1.7 + 0.85 * k
    hi = 0.75 if k == 2 else (0.3 if k in (1, 3) else 0.0)
    ring(TD, PF, s, 0.3, 0.38, Z_LINT + 1.25 + hi, Z_LINT + 1.6 + hi, Z_LINT + 1.72 + hi, W_DOOR + 0.12, W_DOOR + 0.24,
         LIME, 4, z_jamb0=Z_LINT + 0.1)
    vfrustum(TD, *PF.uv(s, W_DOOR + 0.24), 0.17, 0.13, 6, Z_LINT + 0.15, Z_LINT + 1.15 + hi, LIME)
box(FW, PF, SC - 0.3, SC + 0.3, W_DOOR, W_DOOR + 0.4, Z_LAND, Z_LINT - 0.4, LIME)                     # trumeau
c_u, c_v = PF.uv(SC, W_DOOR + 0.55)
vfrustum(TD, c_u, c_v, 0.3, 0.3, 6, Z_LINT - 2.9, Z_LINT - 2.6, LIME)                                    # figure corbel
vfrustum(TD, c_u, c_v, 0.22, 0.18, 8, Z_LINT - 2.6, Z_LINT - 0.75, LIME)                                 # trumeau figure
for sd in (-1, 1):
    d0, d1 = (SC + 0.3, SC + a3) if sd > 0 else (SC - a3, SC - 0.3)
    box(FW, PF, d0, d1, W_DOOR, W_DOOR + 0.1, Z_LAND, Z_LINT - 0.4, RED)
    mid = 0.5 * (d0 + d1)
    box(TD, PF, mid - 0.02, mid + 0.02, W_DOOR + 0.1, W_DOOR + 0.12, Z_LAND, Z_LINT - 0.4, IRON)           # leaf meeting
    for zh in (8.35, 9.3, 10.25, 11.2):
        box(TD, PF, d0 + 0.05, mid - 0.25, W_DOOR + 0.1, W_DOOR + 0.13, zh - 0.05, zh + 0.05, IRON)       # strap hinges
        box(TD, PF, mid + 0.25, d1 - 0.05, W_DOOR + 0.1, W_DOOR + 0.13, zh - 0.05, zh + 0.05, IRON)
    for dz in (9.6,):
        for s in (mid - 0.16, mid + 0.16):
            box(TD, PF, s - 0.04, s + 0.04, W_DOOR + 0.1, W_DOOR + 0.18, dz - 0.2, dz + 0.2, IRON)       # ring pulls
# landing inside the porch and a level apron in front of it, then five risers down to the lawn walk.
# Export-pass fix (review): the old flight (treads 0.38 from w 1.0) sat below the lidar ground, which rises from 7.18
# at w 4.0 to 7.82 at w 0.8 (max across the central 6 m, src/fix/stair_fit.py). The apron now runs to w 1.9 and four
# 0.52 m treads go down to the foot at w 3.98 (u -399.48, grade 7.18): every tread top is 0.05-0.09 m above the
# ground at its inner (highest) edge, so nothing is buried or flush, and each riser is 0.134 m.
A_APRON, T_TREAD, NR = 1.9, 0.52, 5
STEP_END = A_APRON + T_TREAD * (NR - 1)                   # w of the last riser (the foot of the flight)
G_WALK = grade(PORTAL["u0"] - STEP_END - 0.1, 390.95)
rise = (Z_LAND - G_WALK) / NR
box(FW, PF, SC - 3.5, SC + 3.5, W_DOOR, 0.0, G_WALK - 0.4, Z_LAND, LIME)
box(FW, PF, SC - 4.55, SC + 4.55, 0.0, A_APRON, G_WALK - 0.4, Z_LAND, LIME)
for k in range(1, NR):
    box(FW, PF, SC - 4.55, SC + 4.55, A_APRON + T_TREAD * (k - 1), A_APRON + T_TREAD * k, G_WALK - 0.4, Z_LAND - rise * k, LIME)
for k in range(1, NR):                                    # report: tread top vs the highest ground under it
    w_in = A_APRON + T_TREAD * (k - 1)
    gmax = max(grade(*PF.uv(SC + d_, w_in)) for d_ in np.linspace(-3.0, 3.0, 13))
    print(f"west stair tread {k}: top {Z_LAND - rise * k:.3f} ground max {gmax:.3f} margin {Z_LAND - rise * k - gmax:+.3f}")
# porch gable: coping on the rakes + crocketed finial; flanking lanterns; buttresses of the central west bay
pg = PORTAL
for ve in (pg["gv0"], pg["gv1"]):
    s_e, s_a = 395.5 - ve, 395.5 - 0.5 * (pg["gv0"] + pg["gv1"])
    ext(TD, PF, [(s_e, pg["top"]), (s_a, pg["ridge"]), (s_a, pg["ridge"] + 0.35), (s_e, pg["top"] + 0.35)], -0.3, 0.1, LIME)
c_u, c_v = PF.uv(SC, -0.2)
vfrustum(TD, c_u, c_v, 0.22, 0.22, 4, pg["ridge"], pg["ridge"] + 0.7, LIME, math.pi / 4)
vfrustum(TD, c_u, c_v, 0.3, 0.0, 4, pg["ridge"] + 0.7, pg["ridge"] + 1.6, LIME, math.pi / 4)
for sd in (-1, 1):                                        # wall lanterns on the porch piers
    c_u, c_v = PF.uv(SC + sd * 4.02, 0.38)
    box(TD, PF, SC + sd * 4.02 - 0.05, SC + sd * 4.02 + 0.05, 0.0, 0.32, 10.95, 11.05, IRON)
    vfrustum(TD, c_u, c_v, 0.2, 0.2, 6, 10.2, 10.95, IRON)
    vfrustum(TD, c_u, c_v, 0.26, 0.0, 6, 10.95, 11.3, IRON)
fr6 = NE[6]
for s in (0.55, fr6.L - 0.55):                            # buttresses flanking the west window, porch top to the pinnacles
    for prof in ([(0.0, 18.5), (0.75, 18.5), (0.75, 24.0), (0.0, 24.0)], [(0.0, 24.0), (0.75, 24.0), (0.45, 25.2), (0.0, 25.2)],
                 [(0.0, 25.2), (0.45, 25.2), (0.45, 28.8), (0.0, 30.0)]):
        ext_wz(FW, fr6, prof, s - 0.35, s + 0.35, LIME)
# west-window hood: a crocketed gable over the arch
sw = fr6.L / 2
for se in (sw - 2.05, sw + 2.05):
    ext(TD, fr6, [(se, 25.4), (sw, 29.4), (sw, 29.75), (se, 25.75)], 0.0, 0.3, LIME)
# dedication plaque on the north porch pier (wording on the plaque: THE HEINZ MEMORIAL CHAPEL ...)
sign = MB()
box(sign, PF, 0.15, 0.9, 0.0, 0.04, 8.55, 9.35, IRON)

# ---------------------------------------------------------------- north (accessible) entrance in the sacristy annex
FN = B["FACADE_N"]
G_ACC = grade(*SAC_N.uv(3.8, 1.5))
_g_in = max(grade(*SAC_N.uv(s_, w_)) for s_ in np.linspace(2.4, 5.2, 8) for w_ in (0.0, 0.3, 0.6))
_g_out = max(grade(*SAC_N.uv(s_, 1.8)) for s_ in np.linspace(2.4, 5.2, 8))
Z_ACC = round(_g_in + 0.075, 2)                           # review: was 0.02-0.06 above the terrain (flicker)
Z_ACC_OUT = round(max(_g_out + 0.06, Z_ACC - 0.04), 2)    # landing falls ~2 % outward; outer riser < 0.1 m
ring(FN, SAC_N, 3.8, 1.0, 1.35, 9.75, 10.75, 11.15, 0.0, 0.4, LIME, 8, z_jamb0=Z_ACC)
ext(WD, SAC_N, list(reversed(arch(3.8, 1.0, 9.75, 10.75, 8))), 0.0, 0.05, GLASS)                     # glazed tympanum
box(FN, SAC_N, 2.8, 4.8, 0.0, 0.1, 9.55, 9.75, LIME)                                                  # transom bar
for s0, s1 in ((2.8, 3.79), (3.81, 4.8)):
    box(FN, SAC_N, s0, s1, 0.0, 0.07, Z_ACC, 9.55, OAK)
    box(TD, SAC_N, s0 + 0.2, s1 - 0.2, 0.07, 0.09, 8.2, 9.2, GLASS)                                    # vision lites
ext_wz(FN, SAC_N, [(0.0, G_ACC - 0.3), (1.8, G_ACC - 0.3), (1.8, Z_ACC_OUT), (0.0, Z_ACC)], 2.4, 5.2, LIME)   # landing
pp = MB()                                                                                             # push-plate post
box(pp, SAC_N, 5.55, 5.67, 1.1, 1.22, Z_ACC, Z_ACC + 1.0, IRON)
box(pp, SAC_N, 5.53, 5.69, 1.08, 1.12, Z_ACC + 0.75, Z_ACC + 0.95, "MAT_Limestone")

# ---------------------------------------------------------------- roofs: copper ridge rolls
RF = B["ROOFS"]
nr = NS["NAVE_ROOF"]
Fr_ridge = Fr((-388.3, 391.02), (-358.4, 391.02))
box(RF, Fr_ridge, 0.0, Fr_ridge.L, -0.18, 0.18, 37.38, 37.68, LEAD)
Fr_tr = Fr((TROOF["uc"], TRANS["v0"]), (TROOF["uc"], TRANS["v1"]))
box(RF, Fr_tr, 0.0, Fr_tr.L, -0.18, 0.18, TROOF["ridge"] - 0.12, TROOF["ridge"] + 0.18, LEAD)

# ---------------------------------------------------------------- the flèche (lead-coated copper)
fu, fv = FLECHE["u"], FLECHE["v"]
R0, Z0, Z1, R2, Z2, R1, ZN, ZT = (FLECHE[k] for k in ("r0", "z0", "z1", "r2", "z2", "r1", "needle", "tip"))
ap0, ap2 = R0 * math.cos(math.pi / 8), R2 * math.cos(math.pi / 8)
for k in range(8):
    t = k * math.pi / 4                                   # face normal angle (faces normal to u / v / diagonals)
    nrm = (math.cos(t), math.sin(t))
    d = (-nrm[1], nrm[0])
    # stage 1 face frame: origin at the face centre, w = 0 on the face
    f1 = Fr((fu + ap0 * nrm[0], fv + ap0 * nrm[1]), d=(nrm[1], -nrm[0]))
    f1.n = nrm
    ext(FD, f1, arch_poly(0.0, 0.5, 47.4, 51.4, 52.6, 5), 0.0, 0.05, IRON)                     # open lancet (louvred)
    ring(FD, f1, 0.0, 0.5, 0.66, 51.4, 52.6, 52.8, 0.0, 0.14, LEAD, 5, z_jamb0=47.4)
    ext(FD, f1, [(-0.85, 53.0), (0.85, 53.0), (0.0, 55.9)], -0.05, 0.12, LEAD)                 # gablet
    c_u, c_v = fu + R0 * 1.02 * math.cos(t + math.pi / 8), fv + R0 * 1.02 * math.sin(t + math.pi / 8)
    vfrustum(FD, c_u, c_v, 0.17, 0.17, 4, 47.5, 55.4, LEAD, t + math.pi / 8 + math.pi / 4)      # corner pinnacles
    vfrustum(FD, c_u, c_v, 0.22, 0.0, 4, 55.4, 57.4, LEAD, t + math.pi / 8 + math.pi / 4)
    gu, gv = math.cos(t + math.pi / 8), math.sin(t + math.pi / 8)                                  # gargoyles
    for zg in (52.4,):
        fg = Fr((fu + R0 * gu, fv + R0 * gv), d=(gv, -gu))
        fg.n = (gu, gv)
        box(FD, fg, -0.08, 0.08, 0.0, 0.6, zg - 0.1, zg + 0.08, LEAD)
    # stage 2: tall open panels and small corner pinnacles
    f2 = Fr((fu + ap2 * nrm[0], fv + ap2 * nrm[1]), d=(nrm[1], -nrm[0]))
    f2.n = nrm
    ext(FD, f2, arch_poly(0.0, 0.36, 55.2, 57.4, 58.1, 4), 0.0, 0.04, IRON)
    c_u, c_v = fu + R2 * 1.03 * math.cos(t + math.pi / 8), fv + R2 * 1.03 * math.sin(t + math.pi / 8)
    vfrustum(FD, c_u, c_v, 0.11, 0.11, 4, 57.0, 59.3, LEAD, t + math.pi / 8 + math.pi / 4)
    vfrustum(FD, c_u, c_v, 0.14, 0.0, 4, 59.3, 60.6, LEAD, t + math.pi / 8 + math.pi / 4)
    fg = Fr((fu + R2 * gu, fv + R2 * gv), d=(gv, -gu))
    fg.n = (gu, gv)
    box(FD, fg, -0.07, 0.07, 0.0, 0.8, 58.2, 58.36, LEAD)
    # crockets up the needle's arrises
    for zc in np.arange(61.0, ZN - 2.0, 2.4):
        rr = R1 * (ZN - zc) / (ZN - Z2)
        fc = Fr((fu + rr * gu, fv + rr * gv), d=(gv, -gu))
        fc.n = (gu, gv)
        box(FD, fc, -0.06, 0.06, -0.05, 0.28, zc, zc + 0.22, LEAD)
for zb in (63.4, 69.2, 75.0):                             # collars on the needle
    rr = R1 * (ZN - zb) / (ZN - Z2) + 0.12
    vfrustum(FD, fu, fv, rr, rr - 0.04, 8, zb, zb + 0.3, LEAD, math.pi / 8)
vfrustum(FD, fu, fv, R0 + 0.12, R0 + 0.12, 8, Z1 - 0.25, Z1 + 0.15, LEAD, math.pi / 8)            # stage cornices
vfrustum(FD, fu, fv, R2 + 0.1, R2 + 0.1, 8, Z2 - 0.2, Z2 + 0.12, LEAD, math.pi / 8)
vfrustum(FD, fu, fv, 0.05, 0.05, 6, ZN - 0.3, ZT - 0.35, LEAD)                                     # finial rod
vfrustum(FD, fu, fv, 0.16, 0.16, 8, ZN - 0.05, ZN + 0.2, LEAD)                                     # knop
fx = Fr((fu, fv), d=(0.0, 1.0))
box(FD, fx, -0.035, 0.035, -0.035, 0.035, ZN + 0.2, ZT, LEAD)                                      # cross
box(FD, fx, -0.035, 0.035, -0.25, 0.25, ZT - 0.38, ZT - 0.3, LEAD)

# ---------------------------------------------------------------- build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "FLECHE_DETAIL"}
for k, mb in B.items():
    mb.mesh(f"{PARENT}_{k}", COLLS[k])
ob = sign.mesh("SIGN_1", COLLS["FACADE_W"], {"text": "THE HEINZ\nMEMORIAL CHAPEL", "cm_collide": 0})
ob = pp.mesh("HEINZ_ACCESS_PUSHPLATE", COLLS["TRIM_DETAIL"], {"cm_collide": 0})
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print(f"facades: model triangles {tris}; steps end at w {STEP_END:.2f} (walk {G_WALK:.2f}, rise {rise:.3f}); "
      f"accessible sill {Z_ACC}, landing edge {Z_ACC_OUT} (ground in {_g_in:.3f} out {_g_out:.3f})")
bpy.ops.wm.save_mainfile()

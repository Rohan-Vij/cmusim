"""Saint Paul Cathedral PASS 2: facades + roofs. Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/st_paul_cathedral.blend \
        --python blender/reference/st_paul_cathedral/src/facades.py

1. re-runs massing.py in-process (no save), so the massing is always fresh (the massing walls are the wall planes),
2. rebuilds ST_PAUL_CATHEDRAL_FACADE_{S,E,W,N}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _SPIRE_DETAIL, _RAIL_DETAIL,
3. box UVs (1 unit = 1 m), saves.

Plan frame from massing.py (TH = 5.4 deg; u ~east along Fifth Ave, v ~north along the nave). Every wall is a local
frame (s along the wall, w outward from the massing wall plane, z up). F(side, c) gives the frame of an axis wall:
'S' (v = c, s = u), 'N' (v = c, s = -u), 'E' (u = c, s = v), 'W' (u = c, s = -v).

Openings are built proud of the massing walls: dark stained glass on the wall plane, then limestone surrounds
(stepped orders) so every window reads as a deep reveal, with mullions, sub-arches and an oculus / rose in the head.

Survey (Google Street View Dec 2024 from Fifth Ave head-on, from Fifth & Craig, from Fifth & Dithridge, and Nov 2024
from N Craig St; reference only, nothing saved or traced):
  Fifth Ave front: a projecting group of three gabled portals between the towers (centre: oak double doors with
  iron strap hinges; sides: oak leaves folded back on glazed inner doors), pinnacles with statues on the four piers,
  traceried tympana; a door in the base of each tower (oak, traceried tympanum). An arcaded gallery runs across the
  whole front over the portals. Above: the great 4-light west window with rose tracery, statues on the flanking
  buttresses, the gable with three lancets and a cross. Towers: stage 2 a 2-light window with statues on the corner
  buttresses, stage 3 paired tall lancets, a pierced balustrade at the shaft top, a belfry of four tall louvred lancets
  a face, a second balustrade, the octagon with corner pinnacles and gablets, the crocketed stone spire.
  Approach: from the Fifth Ave sidewalk a lower flight, a broad landing between planters, an upper flight up to a
  terrace in front of all five doors (4 handrails). Two notice boards on the wall either side of the portal group.
  East transept (N Craig St): a traceried door with an upper flight, landing and lower flight down to the Craig St
  walk, single lancets either side, an arcade under the great window, three lancets in the gable, corner turrets.
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector, geometry

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/st_paul_cathedral/src"
PARENT = "ST_PAUL_CATHEDRAL"

# ---- fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
AX, FRONT, EAVE, RIDGE = NS["AX"], NS["FRONT"], NS["EAVE"], NS["RIDGE"]
NAVE_W, NAVE_E, APSE_V0, APSE_END, APSE_U = NS["NAVE_W"], NS["NAVE_E"], NS["APSE_V0"], NS["APSE_END"], NS["APSE_U"]
TRANS, GABLE_TOP, TOWERS, TOWER = NS["TRANS"], NS["GABLE_TOP"], NS["TOWERS"], NS["TOWER"]
TURRETS, TURRET, STAIR_E, TURRET_V = NS["TURRETS"], NS["TURRET"], NS["STAIR_E"], NS["TURRET_V"]
ANNEX_W, ANNEX_E, PORCHES, AISLE_TOP = NS["ANNEX_W"], NS["ANNEX_E"], NS["PORCHES"], NS["AISLE_TOP"]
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


LIME, SLATE, LEAD = "MAT_Limestone", "MAT_SlateBrown", "MAT_LeadCopper"
GLASS, IRON, OAK, GDARK = "MAT_StainedGlass", "MAT_IronBlack", "MAT_DoorOak", "MAT_GlassDark"
mat(GLASS, (0.05, 0.06, 0.09), 0.08, 0.2, cull=False)    # stained glass (2020 restoration): near-black from outside
mat(IRON, (0.06, 0.06, 0.06), 0.5, 0.6)                  # strap hinges, belfry louvres, railings, lanterns
mat(OAK, (0.42, 0.27, 0.14), 0.6)                        # the oak doors read warm mid-brown in Street View
mat(GDARK, (0.08, 0.09, 0.10), 0.1, 0.3, cull=False)     # glazed inner vestibule doors of the side portals
mat(LEAD, (0.22, 0.24, 0.25), 0.5, 0.6)                  # metal ridge rolls on the slate roofs
SIGNW = "MAT_SignWhite"
mat(SIGNW, (0.88, 0.88, 0.86), 0.5)                      # the two notice boards: white panels (review defect 7; shared name)


# ------------------------------------------------------------------ geometry builder (as heinz_memorial_chapel)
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


def F(side, c):
    return {"S": lambda: Fr((0.0, c), d=(1.0, 0.0)), "N": lambda: Fr((0.0, c), d=(-1.0, 0.0)),
            "E": lambda: Fr((c, 0.0), d=(0.0, 1.0)), "W": lambda: Fr((c, 0.0), d=(0.0, -1.0))}[side]()


def S(side, coord):
    """s on an axis frame for a plan coordinate along it (u for S/N walls, v for E/W walls)"""
    return {"S": coord, "N": -coord, "E": coord, "W": -coord}[side]


class MB:
    """one output object; faces of convex solids, each face oriented away from its solid's centroid"""

    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def solid(s, pts, faces, m, cen=None):
        P = [np.array(p, float) for p in pts]
        cen = sum(P) / len(P) if cen is None else np.array(cen, float)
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


def ext(mb, fr, poly_sz, w0, w1, m, back=True):
    """convex polygon in (s, z) extruded from w0 to w1 (back=False drops the w0 cap that sits on the wall)"""
    pts = [fr.P(a, w0, z) for a, z in poly_sz] + [fr.P(a, w1, z) for a, z in poly_sz]
    f = prism_faces(len(poly_sz))
    mb.solid(pts, f if back else f[1:], m)


PANES = []      # (mb, frame, poly, w, material): knifed into the massing wall at the end (knife_panes)


def pane(mb, fr, poly_sz, w, m):
    """glass / louvre polygon on the wall plane of frame fr. Recorded and knifed into the massing face it lies on at the
    end of the script (review defect 1: a pane laid 3 cm over a solid wall z-fights from ~230 m), so the glass IS the
    wall surface; only a pane that lies on no massing face is built as a loose polygon at w (pane_loose)."""
    PANES.append((mb, fr, list(poly_sz), w, m))


def pane_loose(mb, fr, poly_sz, w, m):
    """single front-facing polygon at w, facing +w"""
    sc_ = sum(a for a, _ in poly_sz) / len(poly_sz)
    zc_ = sum(z for _, z in poly_sz) / len(poly_sz)
    mb.solid([fr.P(a, w, z) for a, z in poly_sz], [list(range(len(poly_sz)))], m, cen=fr.P(sc_, w - 1.0, zc_))


def seg(mb, fr, a0, a1, b0, b1, w0, w1, m, top=False):
    """one segment of a moulding between inner points a0-a1 and outer points b0-b1: front, inner and outer faces only
    (the radial joints are shared with the neighbours and the back sits on the wall)"""
    pts = [fr.P(p[0], w0, p[1]) for p in (a0, a1, b1, b0)] + [fr.P(p[0], w1, p[1]) for p in (a0, a1, b1, b0)]
    cen = [sum(c) / 8 for c in zip(*pts)]
    mb.solid(pts, [[4, 5, 6, 7], [0, 1, 5, 4], [3, 2, 6, 7]], m, cen=cen)


def ext_wz(mb, fr, poly_wz, s0, s1, m):
    """convex polygon in (w, z) extruded along the wall from s0 to s1"""
    pts = [fr.P(s0, w, z) for w, z in poly_wz] + [fr.P(s1, w, z) for w, z in poly_wz]
    mb.solid(pts, prism_faces(len(poly_wz)), m)


def box(mb, fr, s0, s1, w0, w1, z0, z1, m):
    if s1 - s0 > 1e-4 and w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
        ext(mb, fr, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], w0, w1, m)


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


def pinnacle(mb, cu, cv, half, z0, z1, z2, m=LIME, crown=True):
    """square pinnacle (axis-aligned in the plan frame): shaft half-width `half` z0..z1, gabled crown, spirelet to z2"""
    r = half * math.sqrt(2)
    vfrustum(mb, cu, cv, r, r, 4, z0, z1, m, math.pi / 4)
    if crown:
        vfrustum(mb, cu, cv, r * 1.18, r * 1.18, 4, z1, z1 + 0.18, m, math.pi / 4)
    vfrustum(mb, cu, cv, r * 0.95, 0.0, 4, z1 + (0.18 if crown else 0.0), z2, m, math.pi / 4)


def statue(mb, cu, cv, z0, h=1.9, canopy=True):
    """figure on a corbel under a little canopy (8-sided stacks)"""
    vfrustum(mb, cu, cv, 0.14, 0.34, 8, z0 - 0.45, z0, LIME)              # corbel
    vfrustum(mb, cu, cv, 0.27, 0.22, 8, z0, z0 + h * 0.82, LIME)          # robed figure
    vfrustum(mb, cu, cv, 0.13, 0.1, 6, z0 + h * 0.82, z0 + h, LIME)       # head
    if canopy:
        vfrustum(mb, cu, cv, 0.38, 0.38, 6, z0 + h + 0.15, z0 + h + 0.4, LIME)
        vfrustum(mb, cu, cv, 0.4, 0.0, 6, z0 + h + 0.4, z0 + h + 1.3, LIME)


# ------------------------------------------------------------------ pointed arches
def arch(sc, a, zs, za, n):
    """pointed (two-centred) arch from (sc - a, zs) over the apex (sc, za) to (sc + a, zs): 2n + 1 points
    (za - zs = a gives a semicircle)"""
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
        seg(mb, fr, A[k], A[k + 1], B[k], B[k + 1], w0, w1, m)
    if z_jamb0 is not None:
        box(mb, fr, sc - a_out, sc - a_in, w0, w1, z_jamb0, zs, m)
        box(mb, fr, sc + a_in, sc + a_out, w0, w1, z_jamb0, zs, m)


def arch_fill(mb, fr, sc, a, zs, za, ztop, w0, w1, m, n=8):
    """solid spandrel between a pointed arch and the level ztop (per arch segment: a convex quad up to ztop)"""
    pts = arch(sc, a, zs, za, n)
    for k in range(len(pts) - 1):
        (s0, z0), (s1, z1) = pts[k], pts[k + 1]
        seg(mb, fr, (s0, z0), (s1, z1), (s0, ztop), (s1, ztop), w0, w1, m)


def circle_ring(mb, fr, sc, zc, r_in, r_out, w0, w1, m, n=12):
    for k in range(n):
        t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        seg(mb, fr, (sc + r_in * math.cos(t0), zc + r_in * math.sin(t0)), (sc + r_in * math.cos(t1), zc + r_in * math.sin(t1)),
            (sc + r_out * math.cos(t0), zc + r_out * math.sin(t0)), (sc + r_out * math.cos(t1), zc + r_out * math.sin(t1)),
            w0, w1, m)


def window(det, fr, sc, width, z0, zs, za, lights=2, transoms=(), orders=((0.25, 0.3),), n=6, oculus=True,
           glass=GLASS, sill=True):
    """gothic window on wall frame fr: glass on the wall plane, stepped surrounds, mullions + Y/oculus tracery"""
    a = width / 2
    pane(det, fr, arch_poly(sc, a, z0, zs, za, n), 0.03, glass)
    a_in, za_in = a, za
    for fw, proj in orders:                         # stepped reveal orders, outermost projects most
        ring(det, fr, sc, a_in, a_in + fw, zs, za_in, za_in + fw * 1.15, 0.0, proj, LIME, n, z_jamb0=z0)
        a_in, za_in = a_in + fw, za_in + fw * 1.15
    proj_max = max(p for _, p in orders)
    if sill:
        ext_wz(det, fr, [(0.0, z0 - 0.3), (proj_max + 0.1, z0 - 0.3), (proj_max + 0.1, z0 - 0.17), (0.0, z0 + 0.02)],
               sc - a_in - 0.1, sc + a_in + 0.1, LIME)                 # weathered sill
    if lights > 1:
        lw = width / lights
        sub_rise = min((za - zs) * 0.55, lw * 0.9)
        for i in range(1, lights):
            s_i = sc - a + i * lw
            box(det, fr, s_i - 0.07, s_i + 0.07, 0.0, 0.16, z0, zs + sub_rise * 0.5, LIME)
        for j in range(lights):
            c = sc - a + (j + 0.5) * lw
            aj = lw / 2 - 0.07
            ring(det, fr, c, aj, aj + 0.07, zs, zs + sub_rise, zs + sub_rise + 0.09, 0.0, 0.14, LIME, max(3, n // 2))
        if oculus:
            top = zs + sub_rise + 0.1
            room = za - top
            r = min(a * 0.45, room * 0.45)
            if r > 0.2:
                circle_ring(det, fr, sc, top + room * 0.45, r - 0.09, r, 0.0, 0.14, LIME, 10 if r < 1.0 else 16)
                if r > 0.9:                         # rose: spokes
                    zc = top + room * 0.45
                    for k in range(8):
                        t = math.pi * k / 4
                        ext(det, fr, [(sc + 0.18 * math.cos(t - 0.12), zc + 0.18 * math.sin(t - 0.12)),
                                      (sc + (r - 0.09) * math.cos(t - 0.03), zc + (r - 0.09) * math.sin(t - 0.03)),
                                      (sc + (r - 0.09) * math.cos(t + 0.03), zc + (r - 0.09) * math.sin(t + 0.03)),
                                      (sc + 0.18 * math.cos(t + 0.12), zc + 0.18 * math.sin(t + 0.12))], 0.0, 0.12, LIME)
                    circle_ring(det, fr, sc, zc, 0.12, 0.3, 0.0, 0.14, LIME, 8)
    for zt in transoms:
        box(det, fr, sc - a, sc + a, 0.0, 0.14, zt - 0.07, zt + 0.07, LIME)


def lancet(det, fr, sc, width, z0, za, mat_=GLASS, proj=0.22, n=4):
    """single lancet: equilateral-ish head (springing = apex - 0.9 * width)"""
    window(det, fr, sc, width, z0, za - width * 0.9, za, 1, orders=((0.16, proj),), n=n, glass=mat_)


def roundwin(det, fr, sc, width, z0, zs, n=5):
    """round-headed window (the rear annexes; shallow, the annex walls sit on the lidar edge)"""
    window(det, fr, sc, width, z0, zs, zs + width / 2, 1, orders=((0.18, 0.12),), n=n, sill=False)
    box(det, fr, sc - width / 2 - 0.2, sc + width / 2 + 0.2, 0.0, 0.12, z0 - 0.22, z0, LIME)


def arcade(mb, fr, s0, s1, z0, z1, w1=0.35, pitch=0.85, m=LIME):
    """the arcaded gallery band: base course, posts, little pointed arches, coping"""
    box(mb, fr, s0, s1, 0.0, w1 + 0.08, z0, z0 + 0.28, m)
    box(mb, fr, s0, s1, 0.0, w1 + 0.12, z1 - 0.3, z1, m)
    box(mb, fr, s0, s1, 0.0, 0.06, z0, z1, m)             # back panel (shadowed reveal)
    n = max(1, int(round((s1 - s0) / pitch)))
    p = (s1 - s0) / n
    zh = z1 - 0.3
    for k in range(n + 1):
        box(mb, fr, s0 + k * p - 0.07, s0 + k * p + 0.07, 0.06, w1, z0 + 0.28, zh, m)
    for k in range(n):
        c = s0 + (k + 0.5) * p
        a = p / 2 - 0.07
        arch_fill(mb, fr, c, a, zh - a * 1.5, zh - 0.06, zh, 0.06, w1, m, 2)     # 2 segments a side (tri budget)


def balustrade(mb, fr, s0, s1, z0, h=0.95, w0=-0.3, w1=0.0, pitch=0.7, m=LIME):
    """pierced parapet on a ledge: posts and coping (on the outer edge, w0..w1)"""
    box(mb, fr, s0, s1, w0, w1 + 0.05, z0 + h - 0.16, z0 + h, m)
    box(mb, fr, s0, s1, w0, w1, z0, z0 + 0.14, m)
    n = max(1, int(round((s1 - s0) / pitch)))
    p = (s1 - s0) / n
    for k in range(n + 1):
        box(mb, fr, s0 + k * p - 0.08, s0 + k * p + 0.08, w0 + 0.05, w1 - 0.05, z0 + 0.14, z0 + h - 0.16, m)


def gable_coping(mb, fr, s_e0, s_e1, z_e, z_ap, w0, w1, t=0.35, crockets=4, m=LIME):
    """coping on both rakes of a gable (s_e0 / s_e1 eaves at z_e, apex at the middle) with crockets"""
    s_ap = 0.5 * (s_e0 + s_e1)
    for se in (s_e0, s_e1):
        ext(mb, fr, [(se, z_e), (s_ap, z_ap), (s_ap, z_ap + t), (se, z_e + t)], w0, w1, m)
        for k in range(1, crockets + 1):
            f = k / (crockets + 1)
            sc_, zc_ = se + (s_ap - se) * f, z_e + (z_ap - z_e) * f + t
            box(mb, fr, sc_ - 0.1, sc_ + 0.1, w0 + 0.1, w1 - 0.05, zc_ - 0.05, zc_ + 0.22, m)


def water_table(mb, fr, s0, s1, step=4.0, z_floor=None):
    """battered base course that follows the lidar ground along the wall"""
    n = max(1, int(math.ceil((s1 - s0) / step)))
    for k in range(n):
        a, b = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
        g = min(grade(*fr.uv(a, 0.4)), grade(*fr.uv(b, 0.4)), grade(*fr.uv(0.5 * (a + b), 0.4)))
        top = (z_floor if z_floor is not None else g) + 0.75
        ext_wz(mb, fr, [(0.0, g - 0.35), (0.18, g - 0.35), (0.18, top), (0.0, top + 0.16)], a, b, LIME)


def flight(mb, fr, s0, s1, w_start, z_top, rise=0.17, tread=0.33, m=LIME, label="", clear=0.04, w_max=8.0):
    """stone steps going down outward (w increasing) from a level z_top that ends at w_start. Each riser is put
    where the lidar ground (max across the flight) has dropped `clear` below the tread it leads to, so no tread is
    buried and long treads become landings. Returns the list of (w0, w1, top) and the foot w."""
    def gmax(w):
        return max(grade(*fr.uv(s, w)) for s in np.linspace(s0, s1, 9))
    out, z, w = [], z_top, w_start
    while True:
        zt = z - rise
        ahead = [gmax(x) for x in np.arange(w, w_max, 0.1)]
        if not ahead or min(ahead) > zt - clear:            # the ground ahead never drops a riser: the foot
            break
        wr = w
        while gmax(wr) > zt - clear:
            wr += 0.05
        if out:
            out[-1] = (out[-1][0], wr, out[-1][2])       # the tread above runs on to this riser (landing)
        out.append((wr, wr + tread, zt))
        z, w = zt, wr + tread
    for k, (a, b, top) in enumerate(out):
        box(mb, fr, s0, s1, a, b, min(gmax(a), gmax(b)) - 0.4, top, m)
    foot = out[-1][1] if out else w_start
    # where the walk falls away across the width (Fifth Ave slopes down to the east), the flight carries on down
    # in that part of the width until the last riser is under ~0.2 m (the collider climbs 0.36 m)
    nch = max(1, int(round((s1 - s0) / 2.4)))
    extra = 0
    for c in range(nch):
        c0, c1 = s0 + (s1 - s0) * c / nch, s0 + (s1 - s0) * (c + 1) / nch
        gl = lambda w_: max(grade(*fr.uv(s_, w_)) for s_ in np.linspace(c0, c1, 4))
        z, w = (out[-1][2] if out else z_top), foot
        while z - gl(w + 0.15) > 0.2 and extra < 40:
            box(mb, fr, c0, c1, w, w + tread, min(gl(w), gl(w + tread)) - 0.4, z - rise, m)
            z, w, extra = z - rise, w + tread, extra + 1
        if z - gl(w + 0.15) > 0.3:
            print(f"  WARNING flight {label}: chunk {c} ends {z - gl(w + 0.15):.2f} above the walk")
    risers = [z_top - out[0][2]] + [out[k][2] - out[k + 1][2] for k in range(len(out) - 1)] if out else []
    last = (out[-1][2] - gmax(foot + 0.1)) if out else 0.0
    print(f"flight {label}: {len(out)} treads, rise {rise:.3f}, foot w {foot:.2f} ground {gmax(foot + 0.1):.2f}, "
          f"last riser {last:.3f}, landings {[round(b - a, 2) for a, b, _ in out if b - a > tread + 0.01]}")
    return out, foot


def handrail(mb, fr, s, pts_wz, m=IRON, posts=True):
    """rail along a polyline of (w, z) points at wall position s (z = the walking surface; rail 0.9 above)"""
    for (w0, z0), (w1, z1) in zip(pts_wz[:-1], pts_wz[1:]):
        ext_wz(mb, fr, [(w0, z0 + 0.86), (w1, z1 + 0.86), (w1, z1 + 0.92), (w0, z0 + 0.92)], s - 0.025, s + 0.025, m)
    if posts:
        for k, (w, z) in enumerate(pts_wz):
            if k % 3 and k != len(pts_wz) - 1:
                continue
            box(mb, fr, s - 0.03, s + 0.03, w - 0.03, w + 0.03, z - 0.05, z + 0.9, m)


def stair_rail_pts(treads, w_top, z_top):
    pts = [(w_top, z_top)]
    for a, b, top in treads:
        pts.append((a + 0.15, top))
    return pts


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


KEYS = ("FACADE_S", "FACADE_E", "FACADE_W", "FACADE_N", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL", "SPIRE_DETAIL",
        "RAIL_DETAIL")
COLLS = {k: coll_of(f"{PARENT}_{k}") for k in KEYS}
B = {k: MB() for k in COLLS}
WD, TD, SD, RD = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["SPIRE_DETAIL"], B["RAIL_DETAIL"]
FS, FE, FW, FN = B["FACADE_S"], B["FACADE_E"], B["FACADE_W"], B["FACADE_N"]

Z_SILL = 10.95          # floor / door sills (Street View: 5 risers above the landing at the front and at the east door)
TH_ = TOWER["half"]
TW = {k: (cu - TH_, cu + TH_) for k, (cu, cv) in TOWERS.items()}     # tower u extents
T_V0, T_V1 = FRONT, FRONT + 2 * TH_                                   # tower v extents (262.4 .. 271.4)
BAY_LINES = [271.4, 275.5, 280.6, 285.8, 291.0, 296.1, 300.6]          # lean-to pinnacles / aisle buttresses (lidar)
BAYS = [0.5 * (a + b) for a, b in zip(BAY_LINES[:-1], BAY_LINES[1:])]

# ================================================================ FIFTH AVE FRONT (south, v 262.4)
fs = F("S", FRONT)
fsp = F("S", FRONT + NS["PORCH_D"])         # recessed wall of the porch (massing M_FrontUpper above 22.9)
G_ARC0, G_ARC1 = 20.6, 22.9            # arcaded gallery band across the whole front (over the portals)
U0_ALL, U1_ALL = TW["W"][0], TW["E"][1]

# --- portal group: three gabled portals projecting 1.4 m, filling the nave width u -346.4 .. -331.4
PORT = [  # (centre u, opening half-width, springing, apex, door head, block top, gable apex, door kind)
    (AX, 1.65, 14.4, 17.2, 14.1, 18.4, 21.7, "oak"),
    (AX - 5.25, 1.15, 13.9, 16.0, 13.6, 17.2, 19.9, "glazed"),
    (AX + 5.25, 1.15, 13.9, 16.0, 13.6, 17.2, 19.9, "glazed"),
]
PIERS = [(AX - 3.4, AX - 2.55), (AX + 2.55, AX + 3.4), (NAVE_W, AX - 7.1), (AX + 7.1, NAVE_E)]
W_PORT = NS["PORCH_D"]                  # the portal fronts come out to the tower face line (v 262.4)
for cu, a, zs, za, zh, ztop, zg, kind in PORT:
    A_out = 2.55 if kind == "oak" else 1.85
    da = (A_out - a) / 2
    ords = [(a, za, 0.0, 0.47), (a + da, za + 0.4, 0.47, 0.94), (A_out, za + 0.8, 0.94, W_PORT)]
    for k, (ak, zak, w0, w1) in enumerate(ords):
        arch_fill(FS, fsp, cu, ak, zs, zak, ztop, w0, w1, LIME, 8)
        box(FS, fsp, cu - A_out, cu - ak, w0, w1, Z_SILL - 0.05, zs, LIME)
        box(FS, fsp, cu + ak, cu + A_out, w0, w1, Z_SILL - 0.05, zs, LIME)
        ring(TD, fsp, cu, ak - 0.02, ak + 0.1, zs, zak - 0.02, zak + 0.1, w1 - 0.02, w1 + 0.05, LIME, 8)   # roll moulding
        for sd in (-1, 1):                                    # colonnettes in the jambs
            c_u, c_v = fsp.uv(cu + sd * (ak + 0.02), w1 - 0.05)
            vfrustum(TD, c_u, c_v, 0.1, 0.1, 6, Z_SILL + 0.5, zs - 0.3, LIME)
            vfrustum(TD, c_u, c_v, 0.17, 0.17, 6, Z_SILL, Z_SILL + 0.5, LIME)
            vfrustum(TD, c_u, c_v, 0.1, 0.19, 6, zs - 0.3, zs, LIME)
    # lintel, traceried tympanum (dark glass behind stone tracery)
    box(FS, fsp, cu - a, cu + a, 0.0, 0.3, zh, zh + 0.3, LIME)
    pane(WD, fsp, arch_poly(cu, a, zh + 0.3, zs, za, 8), 0.0, GLASS)
    nl = 3 if kind == "oak" else 2
    lw = 2 * a / nl
    for j in range(1, nl):
        box(TD, fsp, cu - a + j * lw - 0.06, cu - a + j * lw + 0.06, 0.0, 0.14, zh + 0.3, zs + 0.5, LIME)
    for j in range(nl):
        c = cu - a + (j + 0.5) * lw
        ring(TD, fsp, c, lw / 2 - 0.06, lw / 2, zs, zs + lw * 0.55, zs + lw * 0.55 + 0.08, 0.0, 0.13, LIME, 3)
    circle_ring(TD, fsp, cu, zs + (za - zs) * 0.66, (za - zs) * 0.2 - 0.07, (za - zs) * 0.2, 0.0, 0.13, LIME, 10)
    # doors
    if kind == "oak":
        for sd in (-1, 1):
            d0, d1 = (cu, cu + a - 0.1) if sd > 0 else (cu - a + 0.1, cu)
            box(FS, fsp, d0, d1, 0.0, 0.1, Z_SILL, zh, OAK)
            for zz in (Z_SILL + 0.5, Z_SILL + 1.3, Z_SILL + 2.1, Z_SILL + 2.75):        # big iron strap hinges
                box(TD, fsp, d0 + 0.08, d1 - 0.08, 0.1, 0.13, zz - 0.06, zz + 0.06, IRON)
                for k in range(3):
                    sx = d0 + 0.35 + k * (d1 - d0 - 0.7) / 2
                    box(TD, fsp, sx - 0.09, sx + 0.09, 0.1, 0.14, zz - 0.17, zz + 0.17, IRON)
        box(TD, fsp, cu - 0.03, cu + 0.03, 0.1, 0.13, Z_SILL, zh, IRON)
    else:                                                     # glazed inner doors, oak leaves folded back on the reveal
        pane(FS, fsp, [(cu - a + 0.08, Z_SILL), (cu + a - 0.08, Z_SILL), (cu + a - 0.08, zh), (cu - a + 0.08, zh)], 0.0,
             GDARK)
        for sc in (cu - a + 0.08, cu - 0.04, cu + a - 0.08):
            box(TD, fsp, sc - 0.06, sc + 0.06, 0.0, 0.06, Z_SILL, zh, OAK)
        box(TD, fsp, cu - a + 0.08, cu + a - 0.08, 0.0, 0.06, zh - 0.12, zh, OAK)
        box(TD, fsp, cu - a + 0.08, cu + a - 0.08, 0.0, 0.06, Z_SILL, Z_SILL + 0.25, OAK)
        for s0_, s1_ in ((cu - a, cu - a + 0.08), (cu + a - 0.08, cu + a)):      # leaves open against the jambs
            box(FS, fsp, s0_, s1_, 0.14, 0.14 + a - 0.1, Z_SILL, zh, OAK)
    # gable over the portal: triangle, coping with crockets, cusped roundel, finial
    ext(FS, fsp, [(cu - A_out, ztop), (cu + A_out, ztop), (cu, zg)], 0.25, W_PORT - 0.05, LIME)
    gable_coping(TD, fsp, cu - A_out - 0.1, cu + A_out + 0.1, ztop, zg, 0.2, W_PORT, 0.3, 3)
    circle_ring(TD, fsp, cu, ztop + (zg - ztop) * 0.38, 0.45 * A_out / 2.55, 0.6 * A_out / 2.55, W_PORT - 0.12,
                W_PORT - 0.02, LIME, 10)
    c_u, c_v = fsp.uv(cu, W_PORT * 0.55)
    vfrustum(TD, c_u, c_v, 0.2, 0.2, 4, zg + 0.2, zg + 0.7, LIME, math.pi / 4)
    vfrustum(TD, c_u, c_v, 0.28, 0.0, 4, zg + 0.7, zg + 1.4, LIME, math.pi / 4)
# piers between and outside the portals: pinnacles rising past the gables, statues on the inner piers
for p0, p1 in PIERS:
    ztop = 18.4 if (p0 > AX - 4 and p1 < AX + 4) else 17.2
    box(FS, fsp, p0, p1, 0.0, W_PORT, Z_SILL - 0.05, ztop, LIME)
    hp = min(0.3, (p1 - p0) / 2)
    c_u, c_v = fsp.uv(0.5 * (p0 + p1), W_PORT - hp - 0.02)          # in front of the gallery ledge (w 0.95)
    pinnacle(TD, c_u, c_v, hp, ztop, 21.8, 23.4)
    if p1 - p0 > 0.6:
        c_u, c_v = fsp.uv(0.5 * (p0 + p1), W_PORT + 0.12)
        statue(TD, c_u, c_v, 14.9, 1.75)

# --- the lean-to strips each side of the portal group (u -348.85 .. -346.4 and -331.4 .. -328.87): notice boards
SIGNS = []
for sd, (s0_, s1_) in ((-1, (TW["W"][1], NAVE_W)), (1, (NAVE_E, TW["E"][0]))):
    sm = 0.5 * (s0_ + s1_)
    sg = MB()
    box(sg, fs, sm - 0.62, sm + 0.62, 0.0, 0.1, 11.65, 13.65, SIGNW)
    SIGNS.append(sg)
    for a_, b_, z0_, z1_ in ((sm - 0.74, sm - 0.62, 11.53, 13.77), (sm + 0.62, sm + 0.74, 11.53, 13.77),
                             (sm - 0.62, sm + 0.62, 11.53, 11.65), (sm - 0.62, sm + 0.62, 13.65, 13.77)):
        box(TD, fs, a_, b_, 0.0, 0.14, z0_, z1_, LIME)                  # stone frame
    lancet(WD, fs, sm, 0.8, 23.3, 25.9)

# --- gallery across the whole front
for a_, b_ in ((U0_ALL, NAVE_W), (NAVE_E, U1_ALL)):                         # on the towers and the lean-to strips
    arcade(TD, fs, a_, b_, G_ARC0, G_ARC1, 0.35, 0.82)
    box(FS, fs, a_, b_, 0.0, 0.25, G_ARC0 - 0.35, G_ARC0, LIME)                # string course under the gallery
# over the porch: the gallery stands back on a ledge behind the portal gables, under the 22.9 wall
box(FS, fsp, NAVE_W, NAVE_E, 0.0, 0.5, 16.9, G_ARC1, LIME)
box(FS, fsp, NAVE_W, NAVE_E, 0.5, 0.95, 16.9, G_ARC0, LIME)
arcade(TD, F("S", FRONT + NS["PORCH_D"] - 0.5), NAVE_W, NAVE_E, G_ARC0, G_ARC1 - 0.02, 0.4, 0.82)
box(FS, fsp, NAVE_W, NAVE_E, 0.0, W_PORT, Z_SILL - 0.6, Z_SILL, LIME)          # porch floor at the sill

# --- great west window, flanking buttresses with statues and pinnacles
window(WD, fs, AX, 5.6, 23.7, 29.9, 33.6, 4, transoms=(27.0,), orders=((0.3, 0.25), (0.35, 0.45)), n=10)
ring(TD, fs, AX, 3.6, 3.78, 29.9, 34.8, 35.05, 0.0, 0.5, LIME, 10)           # hood mould
for sd in (-1, 1):
    b0, b1 = sorted((AX + sd * 6.3, AX + sd * 7.45))
    for prof in ([(0.0, G_ARC1), (0.5, G_ARC1), (0.5, 29.0), (0.0, 29.0)], [(0.0, 29.0), (0.5, 29.0), (0.35, 29.8), (0.0, 29.8)],
                 [(0.0, 29.8), (0.35, 29.8), (0.35, 33.0), (0.0, 33.0)]):
        ext_wz(FS, fs, prof, b0, b1, LIME)
    c_u, c_v = fs.uv(0.5 * (b0 + b1), 0.62)
    statue(TD, c_u, c_v, 24.6, 1.9)
    c_u, c_v = fs.uv(0.5 * (b0 + b1), 0.18)
    pinnacle(TD, c_u, c_v, 0.18, 33.0, 35.4, 37.6)
c_u, c_v = fs.uv(AX, 0.4)
statue(TD, c_u, c_v, G_ARC1 + 0.45, 1.6, canopy=False)                           # figure at the window foot
# --- front gable: rakes, three lancets, cornice at the eaves; cross arms on the massing finial
gable_coping(TD, fs, NAVE_W - 0.2, NAVE_E + 0.2, EAVE + 0.55, GABLE_TOP + 0.05, -0.6, 0.2, 0.35, 6)
for s_, za_, wd_ in ((AX - 1.25, 40.0, 0.75), (AX, 41.2, 0.85), (AX + 1.25, 40.0, 0.75)):
    lancet(WD, fs, s_, wd_, 37.0, za_, n=4)
box(TD, fs, NAVE_W, AX - 3.95, 0.0, 0.3, EAVE - 0.55, EAVE + 0.1, LIME)
box(TD, fs, AX + 3.95, NAVE_E, 0.0, 0.3, EAVE - 0.55, EAVE + 0.1, LIME)
box(TD, fs, AX - 0.8, AX + 0.8, -0.85, -0.15, 45.0, 45.32, LIME)

# --- terrace across the front, upper flight, landing, lower flight to the Fifth Ave sidewalk (+ handrails)
W_TER = FRONT - 260.0                                                    # terrace 2.4 m deep in front of all five doors
U_T0, U_T1 = U0_ALL - 0.55, U1_ALL + 0.55
box(FS, fs, U_T0, U_T1, 0.0, W_TER, 9.4, Z_SILL, LIME)
box(FS, fs, U_T0, U_T1, W_TER - 0.25, W_TER, Z_SILL, Z_SILL + 0.06, LIME)     # nosing course
UP0, UP1 = AX - 9.6, AX + 9.6                                            # upper flight between the tower buttresses
treads_up, foot_up = flight(FS, fs, UP0, UP1, W_TER, Z_SILL, rise=0.18, tread=0.34, label="front upper+lower",
                            w_max=FRONT - 252.2)
for su in (AX - 3.0, AX + 3.0, AX - 8.4, AX + 8.4):                      # 4 handrails (Street View)
    handrail(RD, fs, su, stair_rail_pts(treads_up, W_TER - 0.3, Z_SILL))
for sd in (-1, 1):                                                       # cheek walls of the terrace beside the flight
    a_, b_ = sorted((AX + sd * 9.6, AX + sd * 9.95))
    box(FS, fs, a_, b_, W_TER, W_TER + 1.7, 9.4, Z_SILL + 0.1, LIME)

# ================================================================ TOWERS
STAGE = dict(s1=20.6, s2=32.0, s3=TOWER["shaft"])


def tower_buttress(mb, fr, s0, s1, z_base, P=(0.6, 0.45, 0.3)):
    """corner buttress with weathered set-offs; ends under the shaft balustrade. The lidar puts the tower faces at the
    buttress fronts (nothing over 1.5 m lies in front of v 262.4), so the projections stay shallow on the front"""
    for prof in ([(0.0, z_base), (P[0], z_base), (P[0], 20.4), (0.0, 20.4)], [(0.0, 20.4), (P[0], 20.4), (P[1], 21.2), (0.0, 21.2)],
                 [(0.0, 21.2), (P[1], 21.2), (P[1], 31.8), (0.0, 31.8)], [(0.0, 31.8), (P[1], 31.8), (P[2], 32.6), (0.0, 32.6)],
                 [(0.0, 32.6), (P[2], 32.6), (P[2], 42.6), (0.0, 42.6)], [(0.0, 42.6), (P[2], 42.6), (0.0, 43.2)]):
        ext_wz(mb, fr, prof, s0, s1, LIME)


for side, (cu, cv) in TOWERS.items():
    u0, u1 = TW[side]
    outer = "W" if side == "W" else "E"
    inner = "E" if side == "W" else "W"
    fo = F(outer, u0 if side == "W" else u1)
    fi = F(inner, u1 if side == "W" else u0)
    fb = F("N", T_V1)
    sfr = S("S", u0), S("S", u1)
    # buttresses: two on the front at the corners, two on the outer face (front and back corners)
    tower_buttress(FS, fs, u0, u0 + 1.3, Z_SILL - 0.05)
    tower_buttress(FS, fs, u1 - 1.3, u1, Z_SILL - 0.05)
    so0, so1 = sorted((S(outer, T_V0), S(outer, T_V1)))
    zb = min(grade(*fo.uv(so0, 1.0)), grade(*fo.uv(so1, 1.0))) - 0.3
    tower_buttress(B["FACADE_" + outer], fo, so0, so0 + 1.3, zb)
    tower_buttress(B["FACADE_" + outer], fo, so1 - 1.3, so1, zb)
    # statues in tabernacles on the front buttresses (stage 2) and pinnacles where the buttresses stop
    for sb in (u0 + 0.65, u1 - 0.65):
        c_u, c_v = fs.uv(sb, 0.72)
        statue(TD, c_u, c_v, 23.6, 1.9)
    # front: door, stage-2 window, stage-3 paired lancets
    a_, zs_, za_ = 1.25, 14.2, 16.6
    ring(FS, fs, cu, a_, a_ + 0.35, zs_, za_, za_ + 0.4, 0.0, 0.3, LIME, 8, z_jamb0=Z_SILL - 0.05)
    ring(FS, fs, cu, a_ + 0.35, a_ + 0.7, zs_, za_ + 0.4, za_ + 0.8, 0.0, 0.5, LIME, 8, z_jamb0=Z_SILL - 0.05)
    ring(TD, fs, cu, a_ + 0.7, a_ + 0.88, zs_, za_ + 0.8, za_ + 1.05, 0.0, 0.58, LIME, 8)          # hood mould
    box(FS, fs, cu - a_, cu + a_, 0.0, 0.25, 13.9, 14.2, LIME)
    pane(WD, fs, arch_poly(cu, a_, 14.2, zs_, za_, 8), 0.0, GLASS)
    for j in (-1, 1):
        ring(TD, fs, cu + j * a_ / 2, a_ / 2 - 0.06, a_ / 2, zs_, zs_ + 0.8, zs_ + 0.88, 0.0, 0.12, LIME, 3)
    circle_ring(TD, fs, cu, zs_ + 1.55, 0.36, 0.44, 0.0, 0.12, LIME, 10)
    box(FS, fs, cu - a_ + 0.05, cu - 0.01, 0.0, 0.1, Z_SILL, 13.9, OAK)
    box(FS, fs, cu + 0.01, cu + a_ - 0.05, 0.0, 0.1, Z_SILL, 13.9, OAK)
    for zz in (Z_SILL + 0.5, Z_SILL + 1.5, Z_SILL + 2.5):
        box(TD, fs, cu - a_ + 0.12, cu + a_ - 0.12, 0.1, 0.13, zz - 0.05, zz + 0.05, IRON)
    window(WD, fs, cu, 1.2, 23.4, 29.9, 31.0, 1, orders=((0.25, 0.25), (0.3, 0.42)), n=6)
    for j in (-1, 1):                                   # canopied statue niches either side of the stage-2 lancet
        sn = cu + j * 1.85
        ring(TD, fs, sn, 0.5, 0.64, 26.9, 27.7, 27.86, 0.0, 0.3, LIME, 4, z_jamb0=23.75)
        box(TD, fs, sn - 0.64, sn + 0.64, 0.0, 0.34, 23.55, 23.75, LIME)
        c_u, c_v = fs.uv(sn, 0.28)
        statue(TD, c_u, c_v, 24.2, 1.75, canopy=False)
        vfrustum(TD, c_u, c_v, 0.42, 0.0, 6, 26.4, 27.6, LIME)
    for j in (-1, 1):
        window(WD, fs, cu + j * 1.1, 1.05, 33.6, 39.9, 41.3, 1, orders=((0.2, 0.3),), n=5)
    ring(TD, fs, cu, 2.4, 2.58, 39.9, 42.0, 42.3, 0.0, 0.45, LIME, 6)                                  # hood over the pair
    # outer face: stage-1 lancet, stage-2 window, stage-3 pair (the east tower's lower east face has the stair turret)
    smid = 0.5 * (so0 + so1)
    if side == "W":
        lancet(WD, fo, smid, 1.3, 13.2, 18.6)
        window(WD, fo, smid, 2.3, 23.4, 29.2, 31.0, 2, orders=((0.25, 0.3), (0.3, 0.55)))
    for j in (-1, 1):
        window(WD, fo, smid + j * 1.1, 1.05, 33.6, 39.9, 41.3, 1, orders=((0.2, 0.3),), n=5)
    # inner (visible above the lean-to and the nave parapet) and back faces: stage-3 pair
    si0, si1 = sorted((S(inner, T_V0), S(inner, T_V1)))
    for j in (-1, 1):
        window(WD, fi, 0.5 * (si0 + si1) + j * 1.1, 1.05, 33.6, 39.9, 41.3, 1, orders=((0.2, 0.3),), n=5)
        window(WD, fb, S("N", cu) + j * 1.1, 1.05, 33.6, 39.9, 41.3, 1, orders=((0.2, 0.3),), n=5)
    # string courses at the stage lines on all four faces
    for fr_, a0, a1 in ((fs, u0, u1), (fo, so0, so1), (fi, si0, si1), (fb, S("N", u1), S("N", u0))):
        for zc in (32.0, 42.6):
            ext_wz(TD, fr_, [(0.0, zc - 0.2), (0.22, zc - 0.1), (0.22, zc + 0.12), (0.0, zc + 0.12)], a0, a1, LIME)
        balustrade(SD, fr_, a0, a1, TOWER["shaft"], 1.0, -0.32, 0.0, 0.8)
    # corner pinnacles of the shaft (on the buttresses)
    for du in (-1, 1):
        for dv in (-1, 1):
            pinnacle(SD, cu + du * (TH_ - 0.25), cv + dv * (TH_ - 0.25), 0.25, TOWER["shaft"], 47.6, 50.4)
    # belfry: four tall louvred lancets a face in two pairs under gablets
    bh = TOWER["bhalf"]
    for bside, c in (("S", cv - bh), ("N", cv + bh), ("E", cu + bh), ("W", cu - bh)):
        bf = F(bside, c)
        sc_ = S(bside, cu if bside in "SN" else cv)
        for j in (-1, 1):
            for k in (-1, 1):
                s_l = sc_ + j * 1.6 + k * 0.5
                window(SD, bf, s_l, 0.72, 45.0, 50.4, 51.5, 1, orders=((0.12, 0.2),), n=4, glass=IRON, sill=False)
            ring(SD, bf, sc_ + j * 1.6, 1.05, 1.2, 50.4, 51.9, 52.1, 0.0, 0.32, LIME, 5)
            ext(SD, bf, [(sc_ + j * 1.6 - 1.2, 51.6), (sc_ + j * 1.6 + 1.2, 51.6), (sc_ + j * 1.6, 54.3)], 0.0, 0.25, LIME)
        box(SD, bf, sc_ - bh, sc_ + bh, 0.0, 0.25, 44.6, 44.95, LIME)                                     # sill course
        box(SD, bf, sc_ - bh, sc_ + bh, 0.0, 0.3, TOWER["belfry"] - 0.45, TOWER["belfry"], LIME)          # cornice
        balustrade(SD, bf, sc_ - bh, sc_ + bh, TOWER["belfry"], 0.85, -0.35, 0.0, 0.72)
    for du in (-1, 1):                                       # belfry corner pinnacles beside the octagon
        for dv in (-1, 1):
            pinnacle(SD, cu + du * (bh - 0.35), cv + dv * (bh - 0.35), 0.33, TOWER["belfry"], 59.6, 63.4)
    # octagon: a tall open lancet under a gablet on each face; spire with bands, crockets, lucarnes; cross
    ap = TOWER["oct_a"]
    for k in range(8):
        t = k * math.pi / 4
        nrm = (math.cos(t), math.sin(t))
        fo8 = Fr((cu + ap * nrm[0], cv + ap * nrm[1]), d=(nrm[1], -nrm[0]))
        fo8.n = nrm
        fo8.d = (-nrm[1], nrm[0])
        window(SD, fo8, 0.0, 0.9, 54.8, 59.4, 60.4, 1, orders=((0.12, 0.2),), n=4, glass=IRON, sill=False)
        ext(SD, fo8, [(-1.05, 60.0), (1.05, 60.0), (0.0, 63.6)], 0.0, 0.22, LIME)
        gu, gv = math.cos(t + math.pi / 8), math.sin(t + math.pi / 8)
        ra = TOWER["spire_a"] / math.cos(math.pi / 8)
        for zc in np.arange(64.2, TOWER["apex"] - 2.0, 2.3):                   # crockets on the arrises
            rr = ra * (TOWER["apex"] - zc) / (TOWER["apex"] - TOWER["oct_top"])
            fc = Fr((cu + rr * gu, cv + rr * gv), d=(gv, -gu))
            fc.n = (gu, gv)
            box(SD, fc, -0.09, 0.09, -0.05, 0.32, zc, zc + 0.28, LIME)
        if k % 2 == 0:                                                         # lucarnes on the cardinal faces
            rr = TOWER["spire_a"] * (TOWER["apex"] - 66.5) / (TOWER["apex"] - TOWER["oct_top"])
            fl = Fr((cu + rr * nrm[0], cv + rr * nrm[1]), d=(nrm[1], -nrm[0]))
            fl.n = nrm
            fl.d = (-nrm[1], nrm[0])
            window(SD, fl, 0.0, 0.5, 65.6, 66.8, 67.3, 1, orders=((0.08, 0.35),), n=3, glass=IRON, sill=False)
            ext(SD, fl, [(-0.42, 67.0), (0.42, 67.0), (0.0, 68.3)], -0.2, 0.4, LIME)
    vfrustum(SD, cu, cv, ap * 1.1 / math.cos(math.pi / 8), ap * 1.1 / math.cos(math.pi / 8), 8, TOWER["oct_top"] - 0.4,
             TOWER["oct_top"], LIME, math.pi / 8)                                                           # octagon cornice
    for zb in (70.0, 76.5):                                                    # bands on the spire
        rr = TOWER["spire_a"] * (TOWER["apex"] - zb) / (TOWER["apex"] - TOWER["oct_top"]) + 0.12
        vfrustum(SD, cu, cv, rr / math.cos(math.pi / 8), (rr - 0.05) / math.cos(math.pi / 8), 8, zb, zb + 0.3, LIME,
                 math.pi / 8)
    fx = Fr((cu, cv), d=(1.0, 0.0))
    box(SD, fx, -0.42, 0.42, -0.06, 0.06, 84.75, 84.9, IRON)                    # cross arms on the finial
    # water table on the outer face (towers stand on the terrace at the front)
    water_table(B["FACADE_" + outer], fo, so0 + 1.3, so1 - 1.3)

# east stair turret: slit windows, cornice under the cone
st = STAIR_E
for k, zz in enumerate((13.0, 16.0, 19.0)):
    t = math.radians(-45 + 45 * k)
    nrm = (math.cos(t), math.sin(t))
    ft = Fr((st["u"] + st["r"] * nrm[0], st["v"] + st["r"] * nrm[1]), d=(nrm[1], -nrm[0]))
    ft.n, ft.d = nrm, (-nrm[1], nrm[0])
    lancet(WD, ft, 0.0, 0.35, zz, zz + 1.3, n=3)
vfrustum(TD, st["u"], st["v"], (st["r"] + 0.25) / math.cos(math.pi / 8), (st["r"] + 0.25) / math.cos(math.pi / 8), 8,
         st["wall"] - 0.45, st["wall"] - 0.1, LIME, math.pi / 8)

# ================================================================ NAVE / CHANCEL CLERESTORY, APSE
for side, uw in (("W", NAVE_W), ("E", NAVE_E)):
    fr = F(side, uw)
    for vc in BAYS:
        wd_ = 1.9 if vc < 274 else 2.3
        window(WD, fr, S(side, vc), wd_, 28.2, 32.2, 33.9, 2, orders=((0.22, 0.3),), n=6)
    for vc in (318.4, 322.4):                                    # chancel bays above the transept lean-tos
        window(WD, fr, S(side, vc), 2.0, 28.4, 32.2, 33.9, 2, orders=((0.22, 0.3),), n=6)
    for va, vb in ((271.4, TRANS["v0"]), (TRANS["v1"], APSE_V0)):      # broken by the transept
        a0, a1 = sorted((S(side, va), S(side, vb)))
        ext_wz(TD, fr, [(0.0, EAVE - 0.6), (0.3, EAVE - 0.45), (0.3, EAVE), (0.0, EAVE)], a0, a1, LIME)    # cornice
        balustrade(TD, fr, a0, a1, EAVE, 0.75, -0.25, 0.05, 0.75)
NR = NS["NAVE_RING"]
for i in (2, 3, 4):                                              # apse faces over the ambulatory
    fr = Fr(NR[i], NR[(i + 1) % len(NR)])
    window(WD, fr, fr.L / 2, 2.4, 19.8, 30.6, 33.4, 2, transoms=(23.6, 27.2), orders=((0.25, 0.3),), n=6)
    ext_wz(TD, fr, [(0.0, EAVE - 0.6), (0.3, EAVE - 0.45), (0.3, EAVE), (0.0, EAVE)], 0.0, fr.L, LIME)
    balustrade(TD, fr, 0.0, fr.L, EAVE, 0.75, -0.25, 0.05, 0.75)

# ================================================================ AISLES, LEAN-TOS
# lean-to outer walls (u -351.0 W, -326.9 E; 21.2 -> 25.3): small two-light windows, pinnacles at the bay lines
for side, ul in (("W", -351.0), ("E", -326.9)):
    fr = F(side, ul)
    for vc in BAYS[:-1]:
        window(WD, fr, S(side, vc), 1.7, 21.9, 23.9, 24.75, 2, orders=((0.15, 0.2),), n=4, oculus=False)
    for vb in BAY_LINES[1:]:
        pinnacle(TD, ul, vb, 0.32, 25.0, 27.6, 29.0)
    a0, a1 = sorted((S(side, 271.4), S(side, 295.1)))
    box(TD, fr, a0, a1, 0.0, 0.25, AISLE_TOP + 0.1, AISLE_TOP + 0.35, LIME)
# east aisle (u -322.6, with the 13.3 base ledge out to -321.7): tall two-light windows, buttresses with caps at 18.4
fe = F("E", -322.6)
fel = F("E", -321.7)
for vc in BAYS[:-1]:
    window(WD, fe, S("E", vc), 2.0, 14.0, 18.0, 19.6, 2, orders=((0.22, 0.3),), n=6)
    lancet(WD, fel, S("E", vc), 0.7, 11.3, 12.9, n=3)
for vb in BAY_LINES[1:-1]:
    zb = grade(-320.5, vb) - 0.3
    for prof in ([(0.0, zb), (0.9, zb), (0.9, 17.5), (0.0, 17.5)], [(0.0, 17.5), (0.9, 17.5), (0.0, 18.4)]):
        ext_wz(FE, fel, prof, S("E", vb) - 0.45, S("E", vb) + 0.45, LIME)
ext_wz(FE, fel, [(0.0, 13.1), (0.25, 13.0), (0.25, 13.3), (0.0, 13.45)], S("E", 271.4), S("E", 295.1), LIME)
ext_wz(TD, fe, [(0.0, AISLE_TOP - 0.55), (0.28, AISLE_TOP - 0.4), (0.28, AISLE_TOP), (0.0, AISLE_TOP)],
       S("E", 271.4), S("E", 295.1), LIME)
box(TD, fe, S("E", 271.4), S("E", 295.1), -0.3, 0.0, AISLE_TOP, AISLE_TOP + 0.22, LIME)            # parapet coping
water_table(FE, fel, S("E", 271.4), S("E", 295.1))
# west outer chapel row (u -361.7, base ledge to 17.7 out to -362.4): lower windows, upper two-lights, buttresses
fwl = F("W", -362.4)
fwu = F("W", -361.7)
for vc in (278.1, 283.2, 288.4):
    window(WD, fwl, S("W", vc), 2.0, 12.0, 15.4, 16.7, 2, orders=((0.22, 0.3),), n=6)
    window(WD, fwu, S("W", vc), 1.6, 18.1, 19.7, 20.5, 2, orders=((0.15, 0.2),), n=4, oculus=False)
lancet(WD, fwl, S("W", 291.6), 0.7, 12.4, 16.2, n=3)
for vb in (280.6, 285.8, 291.0):
    zb = grade(-363.0, vb) - 0.3
    for prof in ([(0.0, zb), (0.8, zb), (0.8, 16.9), (0.0, 16.9)], [(0.0, 16.9), (0.8, 16.9), (0.0, 17.7)]):
        ext_wz(FW, fwl, prof, S("W", vb) - 0.42, S("W", vb) + 0.42, LIME)
a0, a1 = sorted((S("W", 275.6), S("W", 292.6)))
ext_wz(FW, fwl, [(0.0, 17.45), (0.25, 17.35), (0.25, 17.65), (0.0, 17.75)], a0, a1, LIME)
box(TD, fwu, a0, a1, -0.3, 0.05, AISLE_TOP, AISLE_TOP + 0.24, LIME)
water_table(FW, fwl, a0, a1)
fso = F("S", 275.6)                                                 # south end of the outer row (beside the west tower)
# glazed double door at drive level under a round window with a pointed hood: the step-free side entrance (OSM
# wheelchair=yes; Street View Dec 2024 from Fifth & Dithridge, review defect 2). Door parts are detail (no collider growth)
SWD = -358.85
G_SWD = max(grade(*fso.uv(SWD + d_, w_)) for d_ in (-1.0, 0.0, 1.0) for w_ in (0.3, 1.0))
Z_SWD = round(G_SWD + 0.15, 2)
pane(FS, fso, [(SWD - 1.0, Z_SWD), (SWD + 1.0, Z_SWD), (SWD + 1.0, Z_SWD + 3.1), (SWD - 1.0, Z_SWD + 3.1)], 0.0, GDARK)
for s_ in (SWD - 1.0, SWD, SWD + 1.0):                                  # oak stiles
    box(TD, fso, s_ - 0.07, s_ + 0.07, 0.0, 0.08, Z_SWD, Z_SWD + 3.1, OAK)
for z_ in (Z_SWD, Z_SWD + 2.6, Z_SWD + 3.1):                            # bottom rail, transom bar, head
    box(TD, fso, SWD - 1.0, SWD + 1.0, 0.0, 0.08, z_ - (0.0 if z_ == Z_SWD else 0.1), z_ + (0.2 if z_ == Z_SWD else 0.0), OAK)
box(TD, fso, SWD - 1.0, SWD + 1.0, 0.0, 0.08, Z_SWD + 1.0, Z_SWD + 1.06, IRON)       # push bars
for sd in (-1, 1):                                                      # stone surround: jambs, lintel, label mould
    a_, b_ = sorted((SWD + sd * 1.0, SWD + sd * 1.3))
    box(TD, fso, a_, b_, 0.0, 0.25, Z_SWD - 0.15, Z_SWD + 3.1, LIME)
box(TD, fso, SWD - 1.3, SWD + 1.3, 0.0, 0.25, Z_SWD + 3.1, Z_SWD + 3.5, LIME)
box(TD, fso, SWD - 1.45, SWD + 1.45, 0.0, 0.33, Z_SWD + 3.5, Z_SWD + 3.65, LIME)
box(FS, fso, SWD - 1.3, SWD + 1.3, 0.0, 0.9, G_SWD - 0.35, Z_SWD, LIME)        # threshold step (0.15)
ZR, RR = 17.5, 1.1                                                      # round window
pane(WD, fso, [(SWD + RR * math.cos(2 * math.pi * k / 20), ZR + RR * math.sin(2 * math.pi * k / 20)) for k in range(20)],
     0.03, GLASS)
circle_ring(TD, fso, SWD, ZR, RR, RR + 0.28, 0.0, 0.3, LIME, 20)
circle_ring(TD, fso, SWD, ZR, 0.14, 0.32, 0.0, 0.14, LIME, 8)
for k in range(8):
    t_ = math.pi * k / 4
    ext(TD, fso, [(SWD + 0.3 * math.cos(t_ - 0.12), ZR + 0.3 * math.sin(t_ - 0.12)),
                  (SWD + (RR + 0.02) * math.cos(t_ - 0.05), ZR + (RR + 0.02) * math.sin(t_ - 0.05)),
                  (SWD + (RR + 0.02) * math.cos(t_ + 0.05), ZR + (RR + 0.02) * math.sin(t_ + 0.05)),
                  (SWD + 0.3 * math.cos(t_ + 0.12), ZR + 0.3 * math.sin(t_ + 0.12))], 0.0, 0.12, LIME)
ring(TD, fso, SWD, RR + 0.4, RR + 0.56, ZR, ZR + RR + 0.9, ZR + RR + 1.08, 0.0, 0.36, LIME, 6)   # pointed hood
box(TD, fso, -361.7, -356.0, -0.3, 0.05, AISLE_TOP, AISLE_TOP + 0.24, LIME)
water_table(FS, fso, -361.7, SWD - 1.3)
water_table(FS, fso, SWD + 1.3, -356.0)
fno = F("N", 292.6)
window(WD, fno, S("N", -359.1), 1.8, 12.6, 16.2, 17.5, 2, orders=((0.22, 0.3),), n=6)

# ================================================================ TRANSEPT ENDS, TURRETS
t = TRANS
for side, uf in (("W", t["u0"]), ("E", t["u1"])):
    fr = F(side, uf)
    BK = B["FACADE_" + side]
    sc = S(side, t["vc"])
    sv0, sv1 = sorted((S(side, t["v0"]), S(side, t["v1"])))
    # door: two orders, hood mould, traceried tympanum, oak double door
    a_, zs_, za_ = 1.4, 14.4, 16.6
    ring(BK, fr, sc, a_, a_ + 0.35, zs_, za_, za_ + 0.42, 0.0, 0.35, LIME, 8, z_jamb0=Z_SILL - 0.05)
    ring(BK, fr, sc, a_ + 0.35, a_ + 0.7, zs_, za_ + 0.42, za_ + 0.85, 0.0, 0.62, LIME, 8, z_jamb0=Z_SILL - 0.05)
    ring(TD, fr, sc, a_ + 0.7, a_ + 0.88, zs_, za_ + 0.85, za_ + 1.08, 0.0, 0.72, LIME, 8)
    box(BK, fr, sc - a_, sc + a_, 0.0, 0.25, 14.0, 14.4, LIME)
    pane(WD, fr, list(reversed(arch(sc, a_, zs_, za_, 8))), 0.0, GLASS)
    for j in (-1, 1):
        ring(TD, fr, sc + j * a_ / 2, a_ / 2 - 0.06, a_ / 2, zs_, zs_ + 0.8, zs_ + 0.88, 0.0, 0.12, LIME, 3)
    circle_ring(TD, fr, sc, zs_ + 1.6, 0.34, 0.42, 0.0, 0.12, LIME, 10)
    box(BK, fr, sc - a_ + 0.05, sc - 0.01, 0.0, 0.1, Z_SILL, 14.0, OAK)
    box(BK, fr, sc + 0.01, sc + a_ - 0.05, 0.0, 0.1, Z_SILL, 14.0, OAK)
    for zz in (Z_SILL + 0.5, Z_SILL + 1.5, Z_SILL + 2.5):
        box(TD, fr, sc - a_ + 0.12, sc + a_ - 0.12, 0.1, 0.13, zz - 0.05, zz + 0.05, IRON)
    for j in (-1, 1):                                           # single lancets either side of the door
        lancet(WD, fr, sc + j * 4.5, 1.1, 13.4, 17.6, n=5)
        lancet(WD, fr, sc + j * 6.4, 0.8, 24.0, 27.4, n=4)
    ext_wz(TD, fr, [(0.0, 18.5), (0.25, 18.6), (0.25, 18.85), (0.0, 18.85)], sv0, sv1, LIME)        # string course
    arcade(TD, fr, sv0, sv1, 20.2, 22.0, 0.35, 0.8)
    window(WD, fr, sc, 6.6, 22.5, 30.0, 35.1, 4, transoms=(26.2,), orders=((0.3, 0.3), (0.35, 0.6)), n=10)
    ring(TD, fr, sc, 3.95, 4.12, 30.0, 36.3, 36.55, 0.0, 0.72, LIME, 10)
    gable_coping(TD, fr, sv0 - 0.2, sv1 + 0.2, EAVE + 0.55, GABLE_TOP + 0.05, -0.6, 0.2, 0.35, 6)
    for s_, za2, wd_ in ((sc - 1.25, 40.0, 0.75), (sc, 41.2, 0.85), (sc + 1.25, 40.0, 0.75)):
        lancet(WD, fr, s_, wd_, 37.0, za2, n=4)
    fxa = Fr((uf + (0.5 if side == "W" else -0.5), t["vc"]), d=(0.0, 1.0))      # cross arms on the gable finial
    box(TD, fxa, -0.8, 0.8, -0.4, 0.4, 45.0, 45.32, LIME)
    water_table(BK, fr, sv0, sc - a_ - 0.75)
    water_table(BK, fr, sc + a_ + 0.75, sv1)
    # steps from the door down to the walk (east: N Craig St; west: the drive, assumed symmetric)
    w_land = 1.3
    box(BK, fr, sc - 2.3, sc + 2.3, 0.0, w_land, grade(*fr.uv(sc, 1.0)) - 0.5, Z_SILL, LIME)
    tr, foot = flight(BK, fr, sc - 2.3, sc + 2.3, w_land, Z_SILL, rise=0.165, tread=0.34, label=f"transept {side}",
                      w_max=9.0 if side == "E" else 6.0)
    for j in (-1, 1):
        handrail(RD, fr, sc + j * 2.15, stair_rail_pts(tr, w_land - 0.4, Z_SILL))
    for j in (-1, 1):                                           # cheek walls stepping down with the treads
        a2, b2 = sorted((sc + j * 2.3, sc + j * 2.6))
        box(BK, fr, a2, b2, 0.0, w_land, grade(*fr.uv(sc, 1.0)) - 0.5, Z_SILL + 0.35, LIME)
        for wa, wb, top in tr:
            box(BK, fr, a2, b2, wa, wb, min(grade(*fr.uv(sc + j * 2.45, wa)), grade(*fr.uv(sc + j * 2.45, wb))) - 0.4,
                top + 0.35, LIME)
# turrets: lancets on the outer faces at three levels, cornices, octagon lancets
for nm, (cu, cv) in TURRETS.items():
    h = TURRET["half"]
    faces = {"SW": ("W", "S"), "NW": ("W", "N"), "SE": ("E", "S"), "NE": ("E", "N")}[nm]
    vlo, vhi = TURRET_V[nm]                     # the body runs on in v to the transept wall (review defect 3)
    for fside in faces:
        c = {"W": cu - h, "E": cu + h, "S": vlo, "N": vhi}[fside]
        fr = F(fside, c)
        sc_ = S(fside, cu if fside in "SN" else cv)
        a0, a1 = sorted((S(fside, vlo), S(fside, vhi))) if fside in "EW" else (sc_ - h, sc_ + h)
        levels = (13.2, 23.4, 32.6) if fside in "EW" else (23.4, 32.6)
        for z0 in levels:
            lancet(WD, fr, sc_, 0.6, z0, z0 + 2.9, n=3)
        box(TD, fr, a0, a1, 0.0, 0.25, TURRET["body"] - 0.5, TURRET["body"] - 0.1, LIME)
        if fside in "EW":
            water_table(B["FACADE_" + fside], fr, a0, a1)
    for k in range(8):
        tt = k * math.pi / 4
        nrm = (math.cos(tt), math.sin(tt))
        f8 = Fr((cu + TURRET["oct_a"] * nrm[0], cv + TURRET["oct_a"] * nrm[1]), d=(nrm[1], -nrm[0]))
        f8.n, f8.d = nrm, (-nrm[1], nrm[0])
        lancet(SD, f8, 0.0, 0.45, 41.5, 43.3, mat_=IRON, proj=0.12, n=3)

# ================================================================ REAR: annexes, ambulatory, porches
for side, A, ufc in (("W", ANNEX_W, ANNEX_W["u0"]), ("E", ANNEX_E, ANNEX_E["u1"])):
    fr = F(side, ufc)
    for vc in (322.6, 325.0, 327.4):
        roundwin(WD, fr, S(side, vc), 1.0, 12.4, 15.0)
    a0, a1 = sorted((S(side, 321.5), S(side, A["v1"])))
    box(TD, fr, a0, a1, -0.3, 0.05, A["top"], A["top"] + 0.22, LIME)
    water_table(B["FACADE_" + side], fr, a0, a1)
fn = F("N", 329.0)
for uc in (-353.0, -350.6, -348.2, -329.6, -327.4, -319.2):
    roundwin(WD, fn, S("N", uc), 1.0, 12.4, 15.0)
for uc0, uc1 in ((-360.2, -358.3), (-355.0, NAVE_W), (NAVE_E, -325.2), (-321.0, -317.0)):
    water_table(FN, fn, S("N", uc1), S("N", uc0))
AMB = NS["AMBULATORY"]
for i in range(len(AMB)):
    p0, p1 = AMB[i], AMB[(i + 1) % len(AMB)]
    if min(p0[1], p1[1]) < 329.5 and not (p0[1] > 330 or p1[1] > 330):
        continue
    fr = Fr(p0, p1)
    if fr.L > 4:
        for f_ in (0.3, 0.7):
            roundwin(WD, fr, fr.L * f_, 1.0, 12.6, 15.2)
    elif fr.L > 1.5:
        roundwin(WD, fr, fr.L / 2, 0.9, 12.6, 15.0)
    water_table(FN, fr, 0.0, fr.L)
for nm, (u0, u1, v0, v1, top) in PORCHES.items():               # rear porch doors (north faces) with a step
    fp = F("N", v1)
    sc = S("N", 0.5 * (u0 + u1))
    g_ = max(grade(*fp.uv(sc + d_, w_)) for d_ in (-1.0, 0.0, 1.0) for w_ in (0.3, 1.2))
    z_s = round(g_ + 0.17, 2)
    box(FN, fp, sc - 0.9, sc + 0.9, 0.0, 0.08, z_s, z_s + 2.3, OAK)
    box(TD, fp, sc - 0.03, sc + 0.03, 0.08, 0.11, z_s, z_s + 2.3, IRON)
    box(FN, fp, sc - 1.15, sc + 1.15, 0.0, 0.2, z_s + 2.3, z_s + 2.55, LIME)
    box(FN, fp, sc - 1.2, sc + 1.2, 0.0, 1.2, g_ - 0.4, z_s, LIME)
    box(TD, fp, sc - (u1 - u0) / 2, sc + (u1 - u0) / 2, -0.2, 0.15, top - 0.05, top + 0.12, LIME)

# round chimney: cap band (review defect 6; the stack itself is the 16-sided massing M_Chimney)
vfrustum(TD, NS["CHIMNEY_C"][0], NS["CHIMNEY_C"][1], NS["CHIMNEY_R"] + 0.16, NS["CHIMNEY_R"] + 0.16, 16, 44.9, 45.2, LIME)
vfrustum(TD, NS["CHIMNEY_C"][0], NS["CHIMNEY_C"][1], NS["CHIMNEY_R"] + 0.1, NS["CHIMNEY_R"] + 0.1, 16, 44.2, 44.4, LIME)

# pinnacles in the four nave / transept re-entrant corners: lidar 0.5 m maxima 36.9-37.3 at (u -345.8, v 301.3),
# (-332.0, 301.3), (-346.0, 314.9), (-332.0, 315.0) over the 34.7 parapet (review defect 9; src/grid.py)
for pu, pv in ((-345.6, 301.6), (-332.2, 301.5), (-345.9, 314.9), (-332.4, 315.0)):   # ~1 m blobs in the lidar
    pinnacle(TD, pu, pv, 0.48, EAVE - 0.3, 35.9, 37.3)

# ================================================================ ROOFS: ridge rolls, transept/aisle copings
RF = B["ROOFS"]
fr_r = Fr((AX, FRONT + 1.0), (AX, 321.7))
RIDGE_CAP = [(-0.22, RIDGE - 0.31), (0.22, RIDGE - 0.31), (0.22, RIDGE - 0.247), (0.0, RIDGE + 0.04), (-0.22, RIDGE - 0.247)]   # metal ridge cap hugging the 52-deg slate, 4 cm proud
ext_wz(RF, fr_r, RIDGE_CAP, 0.0, fr_r.L, LEAD)
fr_t = Fr((t["u0"] + 1.0, t["vc"]), (t["u1"] - 1.0, t["vc"]))
ext_wz(RF, fr_t, RIDGE_CAP, 0.0, fr_t.L, LEAD)

# ================================================================ knife the panes into the massing walls
def _in_poly(p, poly):
    x, y = p
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def knife_panes():
    """Every recorded pane is cut into the massing face it lies on (same plane and facing, every vertex inside the face,
    no other coplanar face overlapping it): the face is re-triangulated around the hole (tessellate_polygon with holes)
    and the hole gets the pane's material, sharing its boundary vertices, so the massing stays closed, its shape (lidar,
    shadow, collider: the proxies dissolve coplanar faces) is unchanged and no glass lies over a wall. Returns the
    panes that lie on no massing face (built loose)."""
    mcoll = bpy.data.collections[PARENT + "_MASSING"]
    objs = [o for o in mcoll.objects if o.type == "MESH"]
    bms = {}
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.1), verts=bm.verts, edges=bm.edges,
                                 delimit={"MATERIAL"})
        bm.faces.ensure_lookup_table()
        bm.normal_update()
        bms[o.name] = bm
    holes, loose, problems = {}, [], []
    for rec in PANES:
        mb, fr, poly, w, m = rec
        nw = Vector((*W(*fr.n), 0.0)).normalized()
        e1 = Vector((*W(*fr.d), 0.0)).normalized()
        P = [Vector(fr.P(a, 0.0, z)) for a, z in poly]
        p2 = [(a, z) for a, z in poly]
        pb = (min(a for a, _ in p2), max(a for a, _ in p2), min(z for _, z in p2), max(z for _, z in p2))
        o0 = Vector(fr.P(0.0, 0.0, 0.0))
        hits = []
        for on, bm in bms.items():
            for f in bm.faces:
                if f.normal.dot(nw) < 0.9995 or abs(nw.dot(f.verts[0].co - P[0])) > 0.05:
                    continue
                f2 = [((v.co - o0).dot(e1), v.co.z) for v in f.verts]
                if (max(a for a, _ in f2) <= pb[0] + 1e-3 or min(a for a, _ in f2) >= pb[1] - 1e-3
                        or max(z for _, z in f2) <= pb[2] + 1e-3 or min(z for _, z in f2) >= pb[3] - 1e-3):
                    continue
                inside = all(_in_poly(q, f2) for q in p2) and not any(_in_poly(q, p2) for q in f2)
                hits.append((on, f, inside))
        if len(hits) == 1 and hits[0][2]:
            f = hits[0][1]                      # onto the face plane (the tower faces sit 2 cm behind v 262.4)
            P = [q - nw * nw.dot(q - f.verts[0].co) for q in P]
            holes.setdefault((hits[0][0], f), []).append((P, m))
        else:
            loose.append(rec)
            if hits:
                problems.append((m, [round(c, 2) for c in P[0]], [(h[0], h[2]) for h in hits]))
    for (on, f), hs in holes.items():
        bm = bms[on]
        me = bpy.data.objects[on].data
        n = f.normal.copy()
        loops = [[v.co.copy() for v in f.verts]] + [h[0] for h in hs]
        flat = [p for L in loops for p in L]
        nv = [bm.verts.new(p) for p in flat]
        for t in geometry.tessellate_polygon(loops):
            vs = [nv[i] for i in t]
            if (vs[1].co - vs[0].co).cross(vs[2].co - vs[0].co).dot(n) < 0:
                vs = vs[::-1]
            try:
                nf = bm.faces.new(vs)
                nf.material_index = f.material_index
            except ValueError:
                pass
        k = len(loops[0])
        for P, m in hs:
            if m not in [mt.name for mt in me.materials]:
                me.materials.append(bpy.data.materials[m])
            vs = nv[k:k + len(P)]
            k += len(P)
            if (vs[1].co - vs[0].co).cross(vs[2].co - vs[0].co).dot(n) < 0:
                vs = vs[::-1]
            gf = bm.faces.new(vs)
            gf.material_index = [mt.name for mt in me.materials].index(m)
        bmesh.ops.delete(bm, geom=[f], context="FACES_ONLY")
    for on, bm in bms.items():
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        ng = [f for f in bm.faces if len(f.verts) > 4]
        if ng:
            bmesh.ops.triangulate(bm, faces=ng, quad_method="BEAUTY", ngon_method="BEAUTY")
        me = bpy.data.objects[on].data
        bm.to_mesh(me)
        bm.free()
        me.update()
        box_uv(me)
    print(f"knife: {sum(len(h) for h in holes.values())} panes cut into {len(holes)} massing faces, {len(loose)} loose")
    for pr in problems:
        print("  KNIFE-PROBLEM", pr)
    for mb, fr, poly, w, m in loose:
        sc_, zc_ = sum(q[0] for q in poly) / len(poly), sum(q[1] for q in poly) / len(poly)
        print("  LOOSE", m, [round(c, 2) for c in fr.uv(sc_, 0.0)], round(zc_, 2))
    return loose


for mb_, fr_, poly_, w_, m_ in knife_panes():
    pane_loose(mb_, fr_, poly_, max(w_, 0.15), m_)                 # off every massing face (spire lucarnes)

# ================================================================ build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "SPIRE_DETAIL", "RAIL_DETAIL"}
for k, mb in B.items():
    mb.mesh(f"{PARENT}_{k}", COLLS[k])
TEXTS = ["(parish notice board, west of the portals: Mass and confession times; wording not legible in Street View)",
         "(parish notice board, east of the portals: parish information; wording not legible in Street View)"]
for i, (sg, tx) in enumerate(zip(SIGNS, TEXTS)):
    sg.mesh(f"SIGN_{i + 1}", COLLS["FACADE_S"], {"text": tx, "cm_collide": 0})
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print(f"facades: model triangles {tris}")
bpy.ops.wm.save_mainfile()

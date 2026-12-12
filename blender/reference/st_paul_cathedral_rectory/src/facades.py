"""St. Paul Cathedral Rectory PASS 2: facades + roofs.  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/st_paul_cathedral_rectory.blend \
        --python blender/reference/st_paul_cathedral_rectory/src/facades.py

1. re-runs massing.py in-process (no save), so the massing (the wall planes) is always fresh,
2. rebuilds ST_PAUL_CATHEDRAL_RECTORY_FACADE_{W,S,E,N}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _RAIL_DETAIL and SIGN_*,
3. knifes every window pane into the massing face it lies on, box UVs (1 unit = 1 m), saves.

Plan frame from massing.py (TH = 24.0 deg; u ~ENE from the N Dithridge St front toward the cathedral garden, v ~NNW along
Dithridge St from the Fifth Ave gable).  Each wall is a local frame (s along the wall, w outward, z up): F(side, c) is
'S' (v = c, s = u), 'N' (v = c, s = -u), 'E' (u = c, s = v), 'W' (u = c, s = -v).  The geometry helpers (frames, pointed
arches, knife-in panes, stone flights) are the ones the Saint Paul Cathedral lane uses, copied here.

Survey (Google Street View Nov 2024 along N Dithridge St, Dec 2024 from Fifth Ave and the cathedral lawn; reference only,
nothing saved or traced).  Tudor / Collegiate-Gothic house of rough-faced buff limestone with dressed trim and coped gables:
  Dithridge (W): north block of 3 storeys: 3 broad pointed-arch 2-light windows on the ground floor between low piers,
  rectangular stone-mullioned windows above, a string course under the 3rd-floor windows, a full-height pier at the
  porch, the open gabled stone porch (pointed arch, niche, corner buttresses, "108" on the south pier, 5 steps with rails),
  a stair window over the porch, a corbelled 2-light oriel south of the porch, a pointed 2-light window under it.  Then
  the 2-storey link (eave 17.55), the big coped cross gable (3-light window, slit in the apex) whose south rake runs down
  over the SW corner (catslide) to a corner buttress.  A free-standing "Rectory Entrance" sign stands in the bed.
  Fifth Ave (S): coped gable of the south wing with the 5-light x 3-tier bay window under a hipped lead roof, the tall
  SW chimney with a broad base, and a pointed-arch side door under the catslide.
  North end: TWIN coped gables (lidar apexes 24.0, valley 21.2), a pointed door in the east half, 2-light windows.
  Garden (E): cross-gable end with a big 4-light window (Google 3D), the flat-roofed link (skylight), the north block with
  a wall dormer (lidar 23.1 at v 404); window positions on this side are estimated (the garden is not in Street View).
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector, geometry

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/st_paul_cathedral_rectory/src"
PARENT = "ST_PAUL_CATHEDRAL_RECTORY"

# ---- fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
NB, PORCH, MID, MID_ROOF, CROSS, CROSS_E = NS["NB"], NS["PORCH"], NS["MID"], NS["MID_ROOF"], NS["CROSS"], NS["CROSS_E"]
SW, S_BAY, S_CHIM, E_CHIM, N_CHIM, CAT = NS["SW"], NS["S_BAY"], NS["S_CHIM"], NS["E_CHIM"], NS["N_CHIM"], NS["CATSLIDE"]
NB_VAL, PORCH_OPEN = NS["NB_VAL"], NS["PORCH_OPEN"]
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


# ------------------------------------------------------------------ materials (7: Limestone, SlateBrown, RoofMembraneDark
# from the massing, + these; names and colours shared with the cathedral hero)
LIME, SLATE, LEAD = "MAT_Limestone", "MAT_SlateBrown", "MAT_LeadCopper"
GLASS, IRON, OAK = "MAT_GlassDark", "MAT_IronBlack", "MAT_DoorOak"
mat(GLASS, (0.08, 0.09, 0.10), 0.1, 0.3, cull=False)    # leaded clear glazing reads near-black from the street
mat(IRON, (0.06, 0.06, 0.06), 0.5, 0.6)                  # handrails, the sign post
mat(OAK, (0.42, 0.27, 0.14), 0.6)                        # oak doors (warm mid-brown in Street View)
mat(LEAD, (0.22, 0.24, 0.25), 0.5, 0.6)                  # gutters, downpipes, ridge rolls, the bay and oriel roofs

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




KEYS = ("FACADE_W", "FACADE_S", "FACADE_E", "FACADE_N", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL", "RAIL_DETAIL")
COLLS = {k: coll_of(f"{PARENT}_{k}") for k in KEYS}
B = {k: MB() for k in COLLS}
FW, FS, FE, FN, RF = B["FACADE_W"], B["FACADE_S"], B["FACADE_E"], B["FACADE_N"], B["ROOFS"]
WD, TD, RD = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["RAIL_DETAIL"]
SIGNS = []          # (MB, text)

FF = PORCH_OPEN["floor"]        # ground floor / porch floor 11.35 (5 risers over the Dithridge walk at 10.5)
Z_ST1, Z_ST2 = 14.75, 18.2      # set-off over the ground floor; string course under the 3rd-floor windows


def sr(side, a, b):
    """sorted s range on an axis frame for two plan coordinates"""
    x, y = S(side, a), S(side, b)
    return (min(x, y), max(x, y))


# ------------------------------------------------------------------ rectory vocabulary
def tudor(fr, sc, width, z0, z1, lights=2, transoms=(), hood=True, sur=0.15, proj=0.1):
    """rectangular stone-mullioned window: glass knifed into the wall, dressed surround, mullions, transoms, sloped
    sill, label (hood) mould with returns"""
    a = width / 2
    pane(WD, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], 0.03, GLASS)
    box(WD, fr, sc - a - sur, sc - a, 0.0, proj, z0, z1, LIME)
    box(WD, fr, sc + a, sc + a + sur, 0.0, proj, z0, z1, LIME)
    box(WD, fr, sc - a - sur, sc + a + sur, 0.0, proj, z1, z1 + sur, LIME)
    ext_wz(WD, fr, [(0.0, z0 - 0.14), (proj + 0.07, z0 - 0.14), (proj + 0.07, z0 - 0.05), (0.0, z0 + 0.01)],
           sc - a - sur - 0.06, sc + a + sur + 0.06, LIME)
    lw = width / lights
    for i in range(1, lights):
        si = sc - a + i * lw
        box(WD, fr, si - 0.055, si + 0.055, 0.0, proj * 0.8, z0, z1, LIME)
    for zt in transoms:
        box(WD, fr, sc - a, sc + a, 0.0, proj * 0.8, zt - 0.05, zt + 0.05, LIME)
    if hood:
        h0 = z1 + sur + 0.03
        s0, s1 = sc - a - sur - 0.12, sc + a + sur + 0.12
        ext_wz(WD, fr, [(0.0, h0), (proj + 0.1, h0), (proj + 0.1, h0 + 0.08), (0.0, h0 + 0.16)], s0, s1, LIME)
        box(WD, fr, s0, s0 + 0.12, 0.0, proj + 0.1, h0 - 0.3, h0, LIME)
        box(WD, fr, s1 - 0.12, s1, 0.0, proj + 0.1, h0 - 0.3, h0, LIME)


def gothic2(fr, sc, width, z0=12.3, zs=13.5, za=14.25):
    """the broad pointed-arch 2-light ground-floor windows of the north block (transom, sub-arches, chamfered orders)"""
    window(WD, fr, sc, width, z0, zs, za, lights=2, transoms=(zs - 0.35,), orders=((0.13, 0.12), (0.15, 0.24)), n=5,
           oculus=False)


def course(mb, fr, s0, s1, z, proj=0.1, h=0.2):
    """string course / set-off with a weathered top"""
    if s1 - s0 > 0.05:
        ext_wz(mb, fr, [(0.0, z), (proj, z), (proj, z + h * 0.5), (0.0, z + h)], s0, s1, LIME)


def eave(fr, s0, s1, ze):
    """moulded stone eave course + lead gutter along a slate eave"""
    ext_wz(TD, fr, [(0.0, ze - 0.32), (0.1, ze - 0.32), (0.24, ze - 0.12), (0.24, ze), (0.0, ze)], s0, s1, LIME)
    ext_wz(TD, fr, [(0.24, ze - 0.15), (0.4, ze - 0.15), (0.42, ze + 0.04), (0.24, ze + 0.04)], s0, s1, LEAD)


def downpipe(fr, sc, zg, ze):
    box(TD, fr, sc - 0.05, sc + 0.05, 0.03, 0.14, zg, ze - 0.12, LEAD)
    box(TD, fr, sc - 0.07, sc + 0.07, 0.0, 0.42, ze - 0.24, ze - 0.12, LEAD)


def rake(mb, fr, pts, t=0.45, w0=-0.4, w1=0.07, kneel=True):
    """coped gable parapet along a polyline of (s, z) roof-edge points (top of the gable wall), with kneelers at the
    two eave ends and apex blocks"""
    for (s0, z0), (s1, z1) in zip(pts[:-1], pts[1:]):
        if abs(s1 - s0) < 1e-6:
            continue
        ext(mb, fr, [(s0, z0), (s1, z1), (s1, z1 + t), (s0, z0 + t)], w0, w1, LIME)
    for k in range(1, len(pts) - 1):           # apex / valley joints
        sk, zk = pts[k]
        if zk >= pts[k - 1][1] and zk >= pts[k + 1][1]:
            box(mb, fr, sk - 0.16, sk + 0.16, w0, w1, zk, zk + t + 0.06, LIME)
    if kneel:
        for (se, ze), (sn, _) in ((pts[0], pts[1]), (pts[-1], pts[-2])):
            d = 1.0 if sn > se else -1.0
            a, b = sorted((se - d * 0.05, se + d * 0.55))
            box(mb, fr, a, b, w0, w1 + 0.05, ze - 0.45, ze + t * 0.75, LIME)


def buttress(mb, fr, s0, s1, zg, stages):
    """stepped buttress: stages = [(z_top, projection), ...] from the bottom up, each with a weathered top"""
    z = zg - 0.3
    for zt, p in stages:
        box(mb, fr, s0, s1, 0.0, p, z, zt - 0.2, LIME)
        ext_wz(mb, fr, [(0.0, zt - 0.2), (p, zt - 0.2), (p, zt - 0.12), (0.0, zt + 0.08)], s0, s1, LIME)
        z = zt - 0.2


def pdoor(mb, fr, sc, a, z0, zs, za, orders=((0.14, 0.12), (0.14, 0.22))):
    """pointed-arch oak door in a moulded stone surround (the leaf 6 cm proud of the wall, iron ring handle)"""
    ext(mb, fr, arch_poly(sc, a, z0, zs, za, 5), 0.0, 0.06, OAK)
    box(TD, fr, sc + a * 0.45, sc + a * 0.55, 0.06, 0.1, z0 + 0.95, z0 + 1.1, IRON)
    a_in, za_in = a, za
    for fw, pj in orders:
        ring(mb, fr, sc, a_in, a_in + fw, zs, za_in, za_in + fw * 1.15, 0.0, pj, LIME, 5, z_jamb0=z0)
        a_in, za_in = a_in + fw, za_in + fw * 1.15


def framed_opening(mb, fr, outer, win, w0, w1, lights=2, transoms=(), gw=None):
    """a stone front slab (w0..w1) with one rectangular window: outer = (s0, s1, z0, z_eave, z_apex or None),
    win = (sa, sb, za, zb); glass recessed behind at w0 + 0.1 (loose: the slab is not massing), mullions"""
    s0, s1, z0, ze, zap = outer
    sa, sb, za, zb = win
    box(mb, fr, s0, s1, w0, w1, z0, za, LIME)
    box(mb, fr, s0, sa, w0, w1, za, zb, LIME)
    box(mb, fr, sb, s1, w0, w1, za, zb, LIME)
    if zap is None:
        box(mb, fr, s0, s1, w0, w1, zb, ze, LIME)
    else:
        ext(mb, fr, [(s0, zb), (s1, zb), (s1, ze), (0.5 * (s0 + s1), zap), (s0, ze)], w0, w1, LIME)
    gw = w0 + 0.1 if gw is None else gw
    pane_loose(WD, fr, [(sa, za), (sb, za), (sb, zb), (sa, zb)], gw, GLASS)
    lw = (sb - sa) / lights
    for i in range(1, lights):
        box(WD, fr, sa + i * lw - 0.055, sa + i * lw + 0.055, gw, w1 - 0.04, za, zb, LIME)
    for zt in transoms:
        box(WD, fr, sa, sb, gw, w1 - 0.04, zt - 0.05, zt + 0.05, LIME)
    ext_wz(WD, fr, [(w1 - 0.02, za - 0.12), (w1 + 0.07, za - 0.12), (w1 + 0.07, za - 0.04), (w1 - 0.02, za + 0.01)],
           sa - 0.06, sb + 0.06, LIME)


def ridge_roll(fr, L, R):
    """lead roll on a ~50 deg slate ridge (frame along the ridge line, w across it)"""
    ext_wz(RF, fr, [(-0.18, R - 0.25), (0.18, R - 0.25), (0.18, R - 0.18), (0.0, R + 0.05), (-0.18, R - 0.18)], 0.0, L,
           LEAD)


def chimney_cap(d, top):
    u0, u1, v0, v1 = d["u0"], d["u1"], d["v0"], d["v1"]
    for z0, z1, o in ((top - 0.55, top - 0.4, 0.1), (top - 0.25, top, 0.12)):
        pts = [(u0 - o, v0 - o), (u1 + o, v0 - o), (u1 + o, v1 + o), (u0 - o, v1 + o)]
        TD.solid([(*W(u, v), z0) for u, v in pts] + [(*W(u, v), z1) for u, v in pts], prism_faces(4), LIME)


# ================================================================ N DITHRIDGE ST (west)
# ---- north block, wall u -296.6, v 395.8 .. 415.4
fw = F("W", NB["u0"])
water_table(FW, fw, *sr("W", 415.4, 405.9))
water_table(FW, fw, *sr("W", 401.3, 395.8))
# ground floor: 3 broad pointed 2-light windows between low piers (north part), 1 south of the porch
for v in (413.35, 410.35, 407.3):
    gothic2(fw, S("W", v), 1.3)
# export pass (review): Street View shows TWO pointed 2-lights between the SW pier and the porch, the oriel corbelled
# out over the pier between them (pier v 398.43..398.97)
for v in (397.45, 399.95):
    gothic2(fw, S("W", v), 1.4)
for v in (411.85, 408.85):
    buttress(FW, fw, *sr("W", v + 0.22, v - 0.22), 10.9, [(13.2, 0.38), (14.6, 0.24)])
course(TD, fw, *sr("W", 415.4, 405.9), Z_ST1, 0.14, 0.26)        # set-off over the ground-floor arcade
course(TD, fw, *sr("W", 401.3, 395.8), Z_ST1, 0.1, 0.2)
course(TD, fw, *sr("W", 415.4, 395.8), Z_ST2)
# 2nd floor
tudor(fw, S("W", 412.7), 1.25, 15.5, 16.95)
tudor(fw, S("W", 410.2), 0.6, 15.5, 16.95, 1)
tudor(fw, S("W", 407.65), 1.3, 15.5, 16.95)
tudor(fw, S("W", 403.2), 0.42, 16.15, 16.85, 1, hood=False)       # small light just over the porch ridge
tudor(fw, S("W", 396.85), 0.45, 15.8, 16.9, 1)
# 3rd floor (on the string course)
for v in (412.7, 410.2, 407.7):
    tudor(fw, S("W", v), 1.2, 18.45, 19.75, hood=False)
tudor(fw, S("W", 403.5), 0.8, 17.0, 19.75, 2, transoms=(18.45,), hood=False)   # stair window over the porch
tudor(fw, S("W", 399.0), 1.9, 18.45, 19.75, 3, hood=False)
tudor(fw, S("W", 396.95), 0.42, 18.55, 19.7, 1, hood=False)
eave(fw, *sr("W", 415.4, 395.8), NB["eave"])
for v in (415.15, 405.65, 396.05):
    downpipe(fw, S("W", v), 10.6, NB["eave"])
# full-height pier at the porch (with the downpipe), NW angle buttress, pier at the SW corner of the block
box(FW, fw, *sr("W", 405.95, 405.4), 0.0, 0.2, 10.4, 19.85, LIME)
buttress(FW, fw, *sr("W", 415.4, 414.85), 10.9, [(13.0, 0.5), (15.6, 0.32)])
buttress(FW, fw, *sr("W", 396.35, 395.8), 10.7, [(13.6, 0.45), (17.0, 0.3)])

# ---- oriel south of the porch: corbelled out 0.7 m at the 2nd floor, 2-light front, lead roof under the string course
o_v0, o_v1, o_p = 397.6, 399.8, 0.7                 # centred on the pier v 398.7
fo = F("W", NB["u0"] - o_p)
os0, os1 = sr("W", o_v1, o_v0)
ext_wz(FW, fw, [(0.0, 14.6), (o_p, 14.6), (o_p, 14.75), (0.0, 14.75)], os0, os1, LIME)         # corbel table
ps0, ps1 = sr("W", 398.97, 398.43)
box(FW, fw, ps0, ps1, 0.0, 0.2, 12.3, 13.4, LIME)                                            # corbel stack on the pier
ext_wz(FW, fw, [(0.0, 13.4), (0.2, 13.4), (o_p, 14.6), (0.0, 14.6)], ps0, ps1, LIME)
framed_opening(FW, fw, (os0, os1, 14.75, 17.75, None), (os0 + 0.32, os1 - 0.32, 15.55, 17.3), 0.0, o_p,
               gw=o_p - 0.12)
course(TD, fo, os0 - 0.05, os1 + 0.05, 17.4, 0.08, 0.18)
ext_wz(TD, fw, [(0.0, 17.75), (o_p + 0.08, 17.75), (0.0, 18.15)], os0 - 0.05, os1 + 0.05, LEAD)          # lean-to

# ---- the open porch (front u -299.15, v 401.3 .. 405.9): pointed arch, coped gable, niche, corner buttresses
fp = F("W", PORCH["u0"])
pc = S("W", PORCH["vc"])
pa = (PORCH_OPEN["v1"] - PORCH_OPEN["v0"]) / 2
P_ZS, P_ZA = 12.85, PORCH_OPEN["ceil"]
arch_fill(FW, fp, pc, pa, P_ZS, P_ZA, P_ZA + 0.01, -0.45, 0.0, LIME, 6)            # head of the opening
ring(FW, fp, pc, pa, pa + 0.14, P_ZS, P_ZA, P_ZA + 0.16, 0.0, 0.1, LIME, 6, z_jamb0=FF)
ring(FW, fp, pc, pa + 0.14, pa + 0.3, P_ZS, P_ZA + 0.16, P_ZA + 0.34, 0.0, 0.2, LIME, 6, z_jamb0=FF)
rake(FW, fp, [(S("W", PORCH["v1"]), PORCH["eave"]), (pc, PORCH["ridge"]), (S("W", PORCH["v0"]), PORCH["eave"])],
     t=0.32, w0=-0.35, w1=0.06)
for v0_, v1_ in ((405.9, 405.4), (401.8, 401.3)):
    buttress(FW, fp, *sr("W", v0_, v1_), 10.5, [(12.3, 0.5), (13.7, 0.32), (14.4, 0.18)])
box(FW, fp, pc - 0.32, pc + 0.32, 0.0, 0.1, 14.45, 14.55, LIME)                     # niche: sill, jambs, pointed head
box(FW, fp, pc - 0.32, pc - 0.22, 0.0, 0.1, 14.55, 15.15, LIME)
box(FW, fp, pc + 0.22, pc + 0.32, 0.0, 0.1, 14.55, 15.15, LIME)
ring(FW, fp, pc, 0.22, 0.32, 15.15, 15.38, 15.5, 0.0, 0.1, LIME, 3)
course(TD, fp, S("W", 405.4), pc - pa - 0.3, 12.3, 0.08, 0.16)            # impost course, stops at the arch
course(TD, fp, pc + pa + 0.3, S("W", 401.8), 12.3, 0.08, 0.16)
_p0, _p1 = sr("W", PORCH["v1"], PORCH["v0"])          # export pass: stops at the arch opening (review defect 2)
water_table(FW, fp, _p0, pc - pa)
water_table(FW, fp, pc + pa, _p1)
water_table(FW, F("N", PORCH["v1"]), *sr("N", PORCH["u0"], NB["u0"]))
water_table(FW, F("S", PORCH["v0"]), *sr("S", PORCH["u0"], NB["u0"]))
eave(F("N", PORCH["v1"]), *sr("N", PORCH["u0"], NB["u0"]), PORCH["eave"])
eave(F("S", PORCH["v0"]), *sr("S", PORCH["u0"], NB["u0"]), PORCH["eave"])
tudor(F("S", PORCH["v0"]), S("S", -297.9), 0.4, 12.4, 13.4, 1, hood=False)          # side lights of the porch
tudor(F("N", PORCH["v1"]), S("N", -297.9), 0.4, 12.4, 13.4, 1, hood=False)
# house door at the back of the porch (the block wall u -296.6): oak, pointed head
pdoor(FW, fw, pc, 0.58, FF, 12.95, 13.55, orders=((0.12, 0.1),))
# bronze plaque on the north pier of the porch front, between the arch orders and the buttress (Street View; the wording
# cannot be read reliably, so it is a note, not drawn)
SIGNS.append((MB(), "(bronze plaque on the north porch pier; wording not legible in Street View)"))
box(SIGNS[-1][0], fp, S("W", 405.3), S("W", 404.85), 0.0, 0.03, 11.8, 12.25, IRON)
# steps: from the porch floor down to the Dithridge walk (handrails both sides)
st0, st1 = sr("W", PORCH_OPEN["v1"] - 0.02, PORCH_OPEN["v0"] + 0.02)
treads, foot = flight(FW, fp, st0 - 0.35, st1 + 0.35, 0.0, FF, rise=0.17, tread=0.32, label="porch", w_max=4.0)
for s_ in (st0 - 0.28, st1 + 0.28):           # rails start just clear of the arch orders (w 0.2)
    handrail(RD, fp, s_, stair_rail_pts(treads, 0.25, FF) + [(foot + 0.3, treads[-1][2] if treads else FF)])
# free-standing "Rectory Entrance" sign in the bed south of the porch (arched brown board on two posts)
sgn = MB()
fsg = Fr((-300.2, 398.6), d=(0.0, -1.0))
ext(sgn, fsg, [(-0.33, 11.25), (0.33, 11.25), (0.33, 11.9), (0.2, 12.02), (0.0, 12.07), (-0.2, 12.02), (-0.33, 11.9)],
    -0.025, 0.025, OAK)
SIGNS.append((sgn, "St. Paul Cathedral\nRectory\nEntrance"))
for s_ in (-0.36, 0.36):
    box(RD, fsg, s_ - 0.04, s_ + 0.04, -0.04, 0.04, 10.3, 12.0, OAK)

# ---- link range (u -296.3, v 390.7 .. 395.8, eave 17.55)
fm = F("W", MID["u0"])
water_table(FW, fm, *sr("W", 395.8, 390.7))
tudor(fm, S("W", 394.6), 0.55, 12.1, 13.45, 1)
tudor(fm, S("W", 392.4), 1.2, 12.1, 13.6)
tudor(fm, S("W", 394.3), 1.15, 15.2, 16.6)
tudor(fm, S("W", 392.2), 1.15, 15.2, 16.6)
course(TD, fm, *sr("W", 395.8, 390.7), Z_ST1, 0.1, 0.2)
eave(fm, *sr("W", 395.8, 390.7), MID_ROOF["eave"])

# ---- cross gable front (u -296.3, v 383.7 .. 390.7) and the catslide over the SW corner (to v 380.3, 13.65)
fx = F("W", CROSS["u0"])
water_table(FW, fx, *sr("W", 390.7, 380.3))
tudor(fx, S("W", 389.6), 0.55, 12.1, 13.45, 1)
tudor(fx, S("W", 387.4), 1.2, 12.1, 13.6)
tudor(fx, S("W", 385.3), 0.55, 12.1, 13.45, 1)
tudor(fx, S("W", 382.2), 0.45, 12.1, 13.1, 1, hood=False)
course(TD, fx, *sr("W", 390.7, 381.6), Z_ST1, 0.1, 0.2)
tudor(fx, S("W", 389.6), 0.55, 15.3, 16.7, 1)
tudor(fx, S("W", 387.3), 1.8, 15.2, 16.75, 3)
tudor(fx, S("W", 385.1), 0.55, 15.3, 16.7, 1)
lancet(WD, fx, S("W", CROSS["vc"]), 0.36, 19.6, 20.95, proj=0.12)
z_cat = NS["zc"]
rake(FW, fx, [(S("W", CROSS["v1"]), CROSS["eave"]), (S("W", CROSS["vc"]), CROSS["ridge"]),
              (S("W", CAT["v0"]), z_cat(CAT["v0"]))], t=0.5)
buttress(FW, fx, *sr("W", 380.85, 380.3), 10.4, [(12.2, 0.6), (13.5, 0.38)])

# ---- the catslide's south face (v 380.3, u -296.3 .. -294.2): narrow light, eave course, corner buttress
fcs = F("S", CAT["v0"])
water_table(FS, fcs, *sr("S", CAT["u0"], SW["u0"]))
tudor(fcs, S("S", -295.0), 0.4, 11.9, 12.95, 1, hood=False)
eave(fcs, *sr("S", CAT["u0"], SW["u0"]), z_cat(CAT["v0"]))
buttress(FS, fcs, *sr("S", CAT["u0"], CAT["u0"] + 0.5), 10.4, [(12.2, 0.55), (13.4, 0.35)])

# ---- south wing west wall (u -294.2, v 376.3 .. 380.3, eave 13.4) and the SW chimney
fsw = F("W", SW["u0"])
SD_V, SD_A, SD_O = 378.3, 0.5, 0.24      # side door centre, half-span, surround orders (export pass: course stops at it)
water_table(FW, fsw, *sr("W", 380.3, SD_V + SD_A + SD_O))
water_table(FW, fsw, *sr("W", SD_V - SD_A - SD_O, 376.3))
# pointed-arch side door facing Dithridge between the catslide and the chimney (Street View Nov 2024 from Dithridge
# at Fifth, and Dec 2024 from Fifth Ave: left of the chimney), one step up from the lawn walk
z_sd = 10.62
pdoor(FW, fsw, S("W", SD_V), SD_A, z_sd, 11.9, 12.75, orders=((0.12, 0.1), (0.12, 0.2)))     # pointed (rise 0.85 x span)
box(FW, fsw, S("W", SD_V) - SD_A - SD_O - 0.04, S("W", SD_V) + SD_A + SD_O + 0.04, 0.0, 0.5, z_sd - 0.35, z_sd,
    LIME)                                                                                   # threshold step at sill height
eave(fsw, *sr("W", 380.3, 376.3), SW["eave"])
ch = S_CHIM
FW.solid([(*W(u, v), z) for z in (10.0, 13.4) for u, v in ((ch["u0"] - 0.25, ch["v0"] - 0.25), (ch["u1"] + 0.2, ch["v0"] - 0.25),
                                                             (ch["u1"] + 0.2, ch["v1"] + 0.25), (ch["u0"] - 0.25, ch["v1"] + 0.25))],
         prism_faces(4), LIME)                                                               # broad chimney base
FW.solid([(*W(u, v), z) for u, v, z in ((ch["u0"] - 0.25, ch["v0"] - 0.25, 13.4), (ch["u1"] + 0.2, ch["v0"] - 0.25, 13.4),
                                         (ch["u1"] + 0.2, ch["v1"] + 0.25, 13.4), (ch["u0"] - 0.25, ch["v1"] + 0.25, 13.4),
                                         (ch["u0"], ch["v0"], 14.3), (ch["u1"], ch["v0"], 14.3), (ch["u1"], ch["v1"], 14.3),
                                         (ch["u0"], ch["v1"], 14.3))], prism_faces(4), LIME)   # weathered shoulder
chimney_cap(S_CHIM, S_CHIM["top"])

# ================================================================ FIFTH AVE (south)
fs = F("S", SW["v0"])
water_table(FS, fs, *sr("S", SW["u0"], S_BAY["u0"]))
water_table(FS, fs, *sr("S", S_BAY["u1"], SW["u1"]))
rake(FS, fs, [(S("S", SW["u0"]), SW["eave"]), (S("S", SW["uc"]), SW["ridge"]), (S("S", SW["u1"]), SW["eave"])], t=0.4)
box(FS, fs, S("S", SW["uc"]) - 0.17, S("S", SW["uc"]) + 0.17, -0.3, 0.07, SW["ridge"] + 0.4, SW["ridge"] + 0.75, LIME)
buttress(FS, fs, *sr("S", SW["u1"] - 0.5, SW["u1"]), 10.5, [(12.4, 0.5), (13.2, 0.3)])
# the bay: 5 lights x 3 tiers on the front, 1 x 3 on each side, cornice, base
fb = F("S", S_BAY["v0"])
bs0, bs1 = sr("S", S_BAY["u0"], S_BAY["u1"])
water_table(FS, fb, bs0, bs1)
tudor(fb, 0.5 * (bs0 + bs1), 3.5, 11.75, 14.85, 5, transoms=(12.8, 13.85), hood=False, sur=0.12)
for side, c, a_, b_ in (("W", S_BAY["u0"], S_BAY["v1"] - 0.2, S_BAY["v0"]), ("E", S_BAY["u1"], S_BAY["v0"], S_BAY["v1"] - 0.2)):
    fbs = F(side, c)
    s0_, s1_ = sr(side, a_, b_)
    tudor(fbs, 0.5 * (s0_ + s1_), 0.5, 11.75, 14.85, 1, transoms=(12.8, 13.85), hood=False, sur=0.08)
    e0, e1 = (s0_, s1_ + 0.18) if side == "W" else (s0_ - 0.18, s1_)        # wrap the front corner
    water_table(FS, fbs, e0, e1)
    ext_wz(TD, fbs, [(0.0, 15.0), (0.14, 15.0), (0.14, 15.12), (0.0, 15.25)], min(e0, s0_), max(e1, s1_), LIME)
ext_wz(TD, fb, [(0.0, 15.0), (0.14, 15.0), (0.14, 15.12), (0.0, 15.25)], bs0 - 0.14, bs1 + 0.14, LIME)

# ---- south wing east wall (u -285.8, v 374.4 .. 383.7, eave 13.4)
fse = F("E", SW["u1"])
water_table(FE, fse, *sr("E", SW["v0"], CROSS["v0"]))
tudor(fse, S("E", 377.0), 1.1, 11.95, 13.0, hood=False)
tudor(fse, S("E", 380.9), 1.1, 11.95, 13.0, hood=False)
eave(fse, *sr("E", SW["v0"], CROSS["v0"]), SW["eave"])
downpipe(fse, S("E", 383.4), 10.6, SW["eave"])

# ================================================================ GARDEN (east)
# ---- cross gable: south face east of the wing (v 383.7, u -285.8 .. -281.0), the lower extension and the gable ends
fxs = F("S", CROSS["v0"])
water_table(FS, fxs, *sr("S", SW["u1"], CROSS["u1"]))
tudor(fxs, S("S", -283.4), 1.2, 12.1, 13.6)
tudor(fxs, S("S", -283.4), 1.2, 15.2, 16.6)
course(TD, fxs, *sr("S", SW["u1"], CROSS["u1"]), Z_ST1, 0.1, 0.2)
eave(fxs, *sr("S", SW["u1"], CROSS["u1"]), CROSS["eave"])
fxes = F("S", CROSS_E["v0"])
water_table(FS, fxes, *sr("S", CROSS["u1"], CROSS_E["u1"]))
tudor(fxes, S("S", -279.4), 1.1, 12.1, 13.6)
eave(fxes, *sr("S", CROSS["u1"], CROSS_E["u1"]), CROSS_E["eave"])
fxen = F("N", CROSS_E["v1"])
water_table(FN, fxen, *sr("N", CROSS_E["u1"], CROSS["u1"]))
tudor(fxen, S("N", -279.4), 1.1, 12.1, 13.6)
eave(fxen, *sr("N", CROSS_E["u1"], CROSS["u1"]), CROSS_E["eave"])
fxn = F("N", CROSS["v1"])
water_table(FN, fxn, *sr("N", CROSS["u1"], MID["u1"]))
tudor(fxn, S("N", -282.5), 0.55, 15.3, 16.7, 1)
eave(fxn, *sr("N", CROSS["u1"], MID["u1"]), CROSS["eave"])
fxe = F("E", CROSS_E["u1"])
water_table(FE, fxe, *sr("E", CROSS_E["v0"], CROSS_E["v1"]))
tudor(fxe, S("E", CROSS_E["vc"]), 3.0, 11.8, 14.35, 4, transoms=(13.25,), hood=True)        # the big garden window
tudor(fxe, S("E", CROSS_E["vc"]), 0.8, 16.2, 17.6, 2, hood=False)
rake(FE, fxe, [(S("E", CROSS_E["v0"]), CROSS_E["eave"]), (S("E", CROSS_E["vc"]), CROSS_E["ridge"]),
               (S("E", CROSS_E["v1"]), CROSS_E["eave"])], t=0.4)
fxe2 = F("E", CROSS["u1"])
rake(FE, fxe2, [(S("E", CROSS["v0"]), CROSS["eave"]), (S("E", CROSS["vc"]), CROSS["ridge"]),
                (S("E", CROSS["v1"]), CROSS["eave"])], t=0.5)
lancet(WD, fxe2, S("E", CROSS["vc"]), 0.36, 19.65, 20.9, proj=0.12)
chimney_cap(E_CHIM, E_CHIM["top"])

# ---- link, garden side (u -284.0, v 390.7 .. 395.8, flat roof 17.9 with a stone parapet coping and a skylight)
fme = F("E", MID["u1"])
water_table(FE, fme, *sr("E", CROSS["v1"], NB["v0"]))
tudor(fme, S("E", 393.3), 1.2, 12.1, 13.6)
tudor(fme, S("E", 393.3), 1.2, 15.2, 16.6)
course(TD, fme, *sr("E", CROSS["v1"], NB["v0"]), Z_ST1, 0.1, 0.2)
box(TD, fme, *sr("E", CROSS["v1"], NB["v0"]), -0.3, 0.06, MID["top"] - 0.05, MID["top"] + 0.12, LIME)
sk = [(-289.2, 392.2), (-287.4, 392.2), (-287.4, 394.4), (-289.2, 394.4)]
RF.solid([(*W(u, v), z) for z in (MID["top"] - 0.1, MID["top"] + 0.2) for u, v in sk], prism_faces(4), LEAD)
RF.solid([(*W(u, v), MID["top"] + 0.2) for u, v in sk] + [(*W(-288.6, 393.3), MID["top"] + 0.55),
                                                         (*W(-288.0, 393.3), MID["top"] + 0.55)],
         [[0, 1, 2, 3], [0, 1, 5, 4], [1, 2, 5], [2, 3, 4, 5], [3, 0, 4]], GLASS)

# ---- north block, garden side (u -283.9, v 395.8 .. 415.4) with the wall dormer at v 404 (lidar 23.1)
fe = F("E", NB["u1"])
water_table(FE, fe, *sr("E", NB["v0"], NB["v1"]))
for v in (398.5, 404.0, 408.5, 412.5):
    tudor(fe, S("E", v), 1.2, 12.2, 13.8)
    tudor(fe, S("E", v), 1.2, 15.4, 16.9)
for v in (398.5, 408.5, 412.5):
    tudor(fe, S("E", v), 1.2, 18.45, 19.75, hood=False)
course(TD, fe, *sr("E", NB["v0"], NB["v1"]), Z_ST1, 0.1, 0.2)
course(TD, fe, *sr("E", NB["v0"], NB["v1"]), Z_ST2)
dv0, dv1, d_ap = 402.9, 405.1, 22.95
ds0, ds1 = sr("E", dv0, dv1)
ext(FE, fe, [(ds0, NB["eave"] - 0.3), (ds1, NB["eave"] - 0.3), (ds1, 21.6), (0.5 * (ds0 + ds1), d_ap), (ds0, 21.6)],
    -2.3, -0.25, LIME)                                                                      # dormer body
framed_opening(FE, fe, (ds0, ds1, NB["eave"] - 0.3, 21.6, d_ap), (ds0 + 0.5, ds1 - 0.5, 20.15, 21.15), -0.25, 0.08,
               2)
tudor(fe, S("E", 404.0), 1.2, 18.45, 19.75, hood=False)
rake(FE, fe, [(ds0, 21.6), (0.5 * (ds0 + ds1), d_ap), (ds1, 21.6)], t=0.3, w0=-2.3, w1=0.1)
eave(fe, *sr("E", NB["v0"], dv0), NB["eave"])
eave(fe, *sr("E", dv1, NB["v1"]), NB["eave"])
for v in (396.1, 415.1):
    downpipe(fe, S("E", v), 10.7, NB["eave"])

# ================================================================ NORTH END (v 415.4) and the block's south end over the link
def twin(fr, side):
    """the coped twin-gable parapet over an end wall of the north block"""
    P = [(NB["u1"], NB["eave"]), (NB["d1"], NB["deck"]), (NB_VAL["b"], NB_VAL["z"]), (NB_VAL["a"], NB_VAL["z"]),
         (NB["d0"], NB["deck"]), (NB["u0"], NB["eave"])]
    rake(FN if side == "N" else FS, fr, [(S(side, u), z) for u, z in P], t=0.48)


fn = F("N", NB["v1"])
ND_U, ND_A, ND_O = -288.4, 0.55, 0.28     # north door centre, half-span, surround orders (export pass: course stops at it)
water_table(FN, fn, *sr("N", NB["u1"], ND_U + ND_A + ND_O))
water_table(FN, fn, *sr("N", ND_U - ND_A - ND_O, NB["u0"]))
twin(fn, "N")
uw, ue = NB["d0"], NB["d1"]                     # the apexes of the two gables
tudor(fn, S("N", uw), 1.2, 12.2, 13.8)
tudor(fn, S("N", uw), 1.2, 15.4, 16.9)
tudor(fn, S("N", uw), 1.2, 18.45, 19.75, hood=False)
tudor(fn, S("N", ue), 1.2, 15.4, 16.9)
tudor(fn, S("N", ue), 1.2, 18.45, 19.75, hood=False)
tudor(fn, S("N", -285.4), 0.55, 12.2, 13.6, 1)
for u_ in (uw, ue):
    lancet(WD, fn, S("N", u_), 0.34, 20.55, 22.0, proj=0.12)
z_nd = 11.0
pdoor(FN, fn, S("N", ND_U), ND_A, z_nd, 12.95, 13.88)                                   # pointed (rise 0.85 x span)
box(FN, fn, S("N", ND_U) - ND_A - ND_O - 0.04, S("N", ND_U) + ND_A + ND_O + 0.04, 0.0, 0.45, z_nd - 0.4, z_nd,
    LIME)                                                                                   # threshold step at sill height
course(TD, fn, *sr("N", NB["u1"], NB["u0"]), Z_ST1, 0.1, 0.2)
course(TD, fn, *sr("N", NB["u1"], NB["u0"]), Z_ST2)
buttress(FN, fn, *sr("N", NB["u0"] + 0.55, NB["u0"]), 10.9, [(13.0, 0.5), (15.6, 0.32)])
fsn = F("S", NB["v0"])
twin(fsn, "S")
tudor(fsn, S("S", ue), 1.2, 18.5, 19.75, hood=False)
course(TD, fsn, *sr("S", MID["u1"] - 6.8, NB["u1"]), Z_ST2)

# ================================================================ ROOFS: lead ridge rolls, chimney caps
for (pu0, pv0), (pu1, pv1), R in (((CROSS["u0"], CROSS["vc"]), (CROSS["u1"], CROSS["vc"]), CROSS["ridge"]),
                                 ((CROSS_E["u0"], CROSS_E["vc"]), (CROSS_E["u1"], CROSS_E["vc"]), CROSS_E["ridge"]),
                                 ((SW["uc"], SW["v0"]), (SW["uc"], CROSS["v0"] + 0.5), SW["ridge"]),
                                 ((MID_ROOF["uc"], CROSS["v1"]), (MID_ROOF["uc"], NB["v0"]), MID_ROOF["ridge"]),
                                 ((PORCH["u0"], PORCH["vc"]), (PORCH["u1"], PORCH["vc"]), PORCH["ridge"])):
    fr_ = Fr((pu0, pv0), (pu1, pv1))
    ridge_roll(fr_, fr_.L, R)
chimney_cap(N_CHIM, N_CHIM["top"])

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
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "RAIL_DETAIL"}
for k, mb in B.items():
    mb.mesh(f"{PARENT}_{k}", COLLS[k])
for i, (sg, tx) in enumerate(SIGNS):
    sg.mesh(f"SIGN_{i + 1}", COLLS["FACADE_W"], {"text": tx, "cm_collide": 0})
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print(f"facades: model triangles {tris}")
bpy.ops.wm.save_mainfile()

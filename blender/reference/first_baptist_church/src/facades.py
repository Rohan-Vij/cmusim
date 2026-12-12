"""First Baptist Church PASS 2: facades + roofs. Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/first_baptist_church.blend \
        --python blender/reference/first_baptist_church/src/facades.py

1. re-runs massing.py in-process (no save), so the massing is always fresh (the massing walls are the wall planes and
   every window pane is knifed into the massing face it lies on),
2. rebuilds FIRST_BAPTIST_CHURCH_FACADE_{NE,SE,NW,SW}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _SPIRE_DETAIL, _RAIL_DETAIL,
3. box UVs (1 unit = 1 m), saves.

Plan frame from massing.py (TH = 43.5 deg): u runs NE along the nave (NE gable on the Bellefield Ave side at u -232.75),
v runs NW across it (Bayard St side). Every wall is a local frame (s along the wall, w outward, z up). F(side, c) gives
the frame of an axis wall: 'S' (v = c, the SE side, s = u), 'N' (v = c, the NW / Bayard side, s = -u), 'E' (u = c, the NE
end, s = v), 'W' (u = c, the SW end, s = -v).

Survey (Google Street View Nov 2024 from N Bellefield Ave in front of the NE gable and at the SE corner, and from Bayard St
at three points; reference only, nothing saved or traced):
  NE gable (Bellefield): a broad limestone front between clasping corner buttresses that end in octagonal pinnacles just
  over the eave; one huge 6-light Perpendicular window with two transoms and panel tracery under a hood mould; a band of
  seven small lancets high in the gable; plain coping, small cross finial. Across its foot a one-storey entrance porch:
  a deep moulded four-centred portal with a pair of panelled oak doors and a hanging lantern, a carved frieze of eight
  canopied panels over it, and a polygonal turret either side with a slit light and a carved shield. Six steps with two
  handrails lead up from a paved landing, which is reached from the Bellefield sidewalk by a broad flight through the
  lawn's retaining wall (landscape).
  Nave sides (SE and NW): four bays of tall 4-light Perpendicular windows with transoms between slim buttresses that run
  from the ground to the eave; green copper lean-to roofs over the low aisles, one slit light per bay in the aisle wall;
  stone cornice with a copper gutter at the eave. The NW side has a gabled porch near the NE end with a big open arch on
  its NE side and a pointed door in its gable to Bayard St; the SE side has a small gabled porch with a pointed oak door
  whose steps run down along the aisle wall to the SW, a flat-roofed vestibule with a door and steps on its NE face, and a
  small white gabled shed in front of the vestibule.
  Transepts: a broad 5-light window in each gable, a lancet in the gable top, corner pinnacles.
  Crossing: copper fleche, an octagonal lantern stage with tall louvred lancets and pinnacles at its corners, a needle
  spire with bands, a ball and cross.
  Parish-house wing (Bayard St): slate ranges with copper gutters; the front range has four mullioned rectangular windows
  under the eave and pointed 2-light windows and a rectangular one on the ground floor; the west range shows its gable to
  Bayard St with a corbelled oriel at the upper floor and a 3-light window under it.
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector, geometry

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/first_baptist_church/src"
PARENT = "FIRST_BAPTIST_CHURCH"

# ---- fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
NAVE, CHANCEL, TRANS, SPIRE, STACK = NS["NAVE"], NS["CHANCEL"], NS["TRANS"], NS["SPIRE"], NS["STACK"]
AISLE_S, AISLE_N, VEST_SE, LEANTO_SW = NS["AISLE_S"], NS["AISLE_N"], NS["VEST_SE"], NS["LEANTO_SW"]
WING, WING_W, WING_N, WING_E, CHIMNEYS = NS["WING"], NS["WING_W"], NS["WING_N"], NS["WING_E"], NS["CHIMNEYS"]
PORCH_NE, PORCH_N, PORCH_S, LOW_SW, BAY_W, ANNEX_SW = (NS["PORCH_NE"], NS["PORCH_N"], NS["PORCH_S"], NS["LOW_SW"],
                                                       NS["BAY_W"], NS["ANNEX_SW"])
GABLE_T, COPING, SLOPE, G0 = NS["GABLE_T"], NS["COPING"], NS["SLOPE"], NS["G"]
dem = NS["dem"]
DZ = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def grade(u, v):
    """bilinear lidar ground (REF_terrain source) at plan point (u, v); clamped at the DEM edge (Bayard St side)"""
    x, y = W(u, v)
    fi = min(max((x - dem["x0"]) / dem["cell"], 0.0), dem["nx"] - 1.001)
    fj = min(max((y - dem["y0"]) / dem["cell"], 0.0), dem["ny"] - 1.001)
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


LIME, SLATE, COPPER, MEMB = "MAT_Limestone", "MAT_SlateBrown", "MAT_CopperRoof", "MAT_RoofMembraneDark"
GLASS, IRON, OAK = "MAT_StainedGlass", "MAT_IronBlack", "MAT_DoorOak"
mat(GLASS, (0.05, 0.06, 0.09), 0.08, 0.2, cull=False)    # Connick stained / leaded glass: near-black from outside (as st_paul)
mat(IRON, (0.06, 0.06, 0.06), 0.5, 0.6)                  # lantern louvres, handrails, cross, porch-arch shadow
mat(OAK, (0.42, 0.27, 0.14), 0.6)                        # panelled oak doors (same name and value as st_paul_cathedral)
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


def four_centred(sc, a, zs, za, n, k=0.35, apex_deg=9.0):
    """low four-centred (Tudor) arch with the same 2n + 1 points as arch(): a shoulder arc of radius k * a turning up
    from each springing, then a large-radius arc tangent to it that still rises apex_deg at the apex (a slight point).
    The shoulder turn is found by bisection; review defect 1 (the NE portal read as a round two-centred arch)."""
    h = za - zs
    r1 = k * a

    def solve(phi):
        u = (-math.cos(phi), math.sin(phi))
        c1 = (sc - a + r1, zs)
        T = (c1[0] + r1 * u[0], c1[1] + r1 * u[1])
        d = (T[0] - sc, T[1] - za)
        den = 2 * (u[0] * d[0] + u[1] * d[1])
        if den <= 1e-9:
            return None
        R2 = (d[0] ** 2 + d[1] ** 2) / den
        C2 = (T[0] - R2 * u[0], T[1] - R2 * u[1])
        rise = -math.degrees(math.atan2(sc - C2[0], za - C2[1]))     # > 0: the left arc still rises at the apex
        return rise, c1, T, R2, C2

    lo, hi = math.radians(5.0), math.radians(88.0)
    if solve(lo) is None or solve(lo)[0] > apex_deg:
        return arch(sc, a, zs, za, n)                                  # too steep for a four-centred head
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        s_ = solve(mid)
        if s_ is None or s_[0] > apex_deg:
            hi = mid
        else:
            lo = mid
    phi = lo
    _, c1, T, R2, C2 = solve(phi)
    n1 = max(2, n // 2)
    left = [(c1[0] - r1 * math.cos(phi * j / n1), zs + r1 * math.sin(phi * j / n1)) for j in range(n1 + 1)]
    t0 = math.atan2(T[1] - C2[1], T[0] - C2[0])
    t1 = math.atan2(za - C2[1], sc - C2[0])
    n2 = n - n1
    left += [(C2[0] + R2 * math.cos(t0 + (t1 - t0) * j / n2), C2[1] + R2 * math.sin(t0 + (t1 - t0) * j / n2))
             for j in range(1, n2 + 1)]
    left[-1] = (sc, za)
    right = [(2 * sc - x, z) for x, z in reversed(left[:-1])]
    return left + right


def arch_poly(sc, a, z0, zs, za, n, curve=arch):
    """closed convex outline: sill line + jambs + pointed head"""
    return [(sc - a, z0), (sc + a, z0)] + list(reversed(curve(sc, a, zs, za, n)))


def ring(mb, fr, sc, a_in, a_out, zs, za_in, za_out, w0, w1, m, n=8, z_jamb0=None, curve=arch):
    """arch moulding between two pointed arches (+ jambs down to z_jamb0)"""
    A, B = curve(sc, a_in, zs, za_in, n), curve(sc, a_out, zs, za_out, n)
    for k in range(len(A) - 1):
        seg(mb, fr, A[k], A[k + 1], B[k], B[k + 1], w0, w1, m)
    if z_jamb0 is not None:
        box(mb, fr, sc - a_out, sc - a_in, w0, w1, z_jamb0, zs, m)
        box(mb, fr, sc + a_in, sc + a_out, w0, w1, z_jamb0, zs, m)


def arch_fill(mb, fr, sc, a, zs, za, ztop, w0, w1, m, n=8, curve=arch):
    """solid spandrel between a pointed arch and the level ztop (per arch segment: a convex quad up to ztop)"""
    pts = curve(sc, a, zs, za, n)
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



# ------------------------------------------------------------------ First Baptist helpers
OCT_R = 1.0 / math.cos(math.pi / 8)       # octagon apothem -> circumradius (faces on the u / v axes)

def arch_z(sc, a, zs, za, s):
    """height of the pointed arch (sc, a, zs, za) at wall position s (|s - sc| <= a)"""
    h = za - zs
    R = (a * a + h * h) / (2 * a)
    cl = sc - a + R if s <= sc else sc + a - R
    return zs + math.sqrt(max(R * R - (s - cl) ** 2, 0.0))


def perp_window(det, fr, sc, width, z0, zs, za, lights, transoms=(), orders=((0.22, 0.2), (0.28, 0.38)), n=8,
                glass=GLASS, hood=True, sill=True, loose_w=None):
    """Perpendicular window: glass on the wall plane, stepped reveal orders, mullions running straight up into the head,
    transoms, a cusped sub-arch at the head of every light under the springing and under each transom, hood mould.
    loose_w: build the glass as a loose pane at w (on non-massing walls) instead of knifing it into the massing."""
    a = width / 2
    poly = arch_poly(sc, a, z0, zs, za, n)
    if loose_w is None:
        pane(det, fr, poly, 0.03, glass)
    else:
        pane_loose(det, fr, poly, loose_w, glass)
    a_in, za_in = a, za
    for fw, proj in orders:
        ring(det, fr, sc, a_in, a_in + fw, zs, za_in, za_in + fw * 1.1, 0.0, proj, LIME, n, z_jamb0=z0)
        a_in, za_in = a_in + fw, za_in + fw * 1.1
    pmax = max(p for _, p in orders)
    if sill:
        ext_wz(det, fr, [(0.0, z0 - 0.28), (pmax + 0.08, z0 - 0.28), (pmax + 0.08, z0 - 0.16), (0.0, z0 + 0.02)],
               sc - a_in - 0.08, sc + a_in + 0.08, LIME)
    if hood:
        ring(det, fr, sc, a_in, a_in + 0.14, zs, za_in, za_in + 0.17, 0.0, pmax + 0.1, LIME, n)
        for sd in (-1, 1):                                          # label stops
            box(det, fr, sc + sd * (a_in + 0.07) - 0.1, sc + sd * (a_in + 0.07) + 0.1, 0.0, pmax + 0.12, zs - 0.35, zs,
                LIME)
    lw = width / lights
    for i in range(1, lights):                                      # mullions into the head
        s_i = sc - a + i * lw
        box(det, fr, s_i - 0.06, s_i + 0.06, 0.0, 0.15, z0, arch_z(sc, a, zs, za, s_i) - 0.04, LIME)
    for zt in transoms:
        box(det, fr, sc - a, sc + a, 0.0, 0.14, zt - 0.06, zt + 0.06, LIME)
    heads = [zs - 0.05] + [zt - 0.06 for zt in transoms]
    for zh in heads:                                                # cusped light heads
        for j in range(lights):
            c = sc - a + (j + 0.5) * lw
            aj = lw / 2 - 0.06
            if aj < 0.08:
                continue
            ring(det, fr, c, aj, aj + 0.06, zh - min(0.45, aj * 1.1), zh - 0.05, zh, 0.0, 0.12, LIME, 3)
    if lights >= 4:                                                 # panel tracery in the head: a sub-arch over each half
        half = lights // 2
        for sd in (-1, 1):
            c = sc + sd * a / 2
            top = arch_z(sc, a, zs, za, c) - 0.35
            if top - zs > 0.6:
                ring(det, fr, c, a / 2 - 0.06, a / 2, zs, top, top + 0.08, 0.0, 0.13, LIME, max(3, n // 2))


def rect_window(det, fr, sc, width, z0, z1, lights, transom=None, proj=0.12, hood=True, loose_w=None, pointed=False):
    """mullioned rectangular window (stone surround, mullions, optional transom, label mould); pointed=True gives
    each light a pointed head (the wing's ground-floor windows)"""
    a = width / 2
    lw = width / lights
    if pointed:
        for j in range(lights):
            c = sc - a + (j + 0.5) * lw
            poly = arch_poly(c, lw / 2 - 0.05, z0, z1 - (lw / 2) * 1.2, z1, 4)
            pane(det, fr, poly, 0.03, GLASS) if loose_w is None else pane_loose(det, fr, poly, loose_w, GLASS)
            ring(det, fr, c, lw / 2 - 0.05, lw / 2 + 0.05, z1 - (lw / 2) * 1.2, z1, z1 + 0.12, 0.0, proj, LIME, 4,
                 z_jamb0=z0)
        box(det, fr, sc - a - 0.15, sc + a + 0.15, 0.0, proj + 0.06, z0 - 0.2, z0, LIME)
        if hood:
            box(det, fr, sc - a - 0.2, sc + a + 0.2, 0.0, proj + 0.08, z1 + 0.15, z1 + 0.3, LIME)
        return
    poly = [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)]
    pane(det, fr, poly, 0.03, GLASS) if loose_w is None else pane_loose(det, fr, poly, loose_w, GLASS)
    box(det, fr, sc - a - 0.15, sc - a, 0.0, proj, z0, z1, LIME)
    box(det, fr, sc + a, sc + a + 0.15, 0.0, proj, z0, z1, LIME)
    box(det, fr, sc - a - 0.15, sc + a + 0.15, 0.0, proj, z1, z1 + 0.15, LIME)
    box(det, fr, sc - a - 0.2, sc + a + 0.2, 0.0, proj + 0.06, z0 - 0.2, z0, LIME)
    for i in range(1, lights):
        s_i = sc - a + i * lw
        box(det, fr, s_i - 0.05, s_i + 0.05, 0.0, proj - 0.03, z0, z1, LIME)
    if transom:
        box(det, fr, sc - a, sc + a, 0.0, proj - 0.03, transom - 0.05, transom + 0.05, LIME)
    if hood:
        box(det, fr, sc - a - 0.28, sc + a + 0.28, 0.0, proj + 0.1, z1 + 0.15, z1 + 0.32, LIME)
        for sd in (-1, 1):
            box(det, fr, sc + sd * (a + 0.2) - 0.08, sc + sd * (a + 0.2) + 0.08, 0.0, proj + 0.1, z1 - 0.25, z1 + 0.15,
                LIME)


def plan_prism(mb, fr, poly_sw, z0, z1, m, poly_top=None):
    """prism over a convex (s, w) polygon on frame fr from z0 to z1 (optional different top polygon: corbels)"""
    top = poly_top or poly_sw
    pts = [fr.P(s, w, z0) for s, w in poly_sw] + [fr.P(s, w, z1) for s, w in top]
    mb.solid(pts, prism_faces(len(poly_sw)), m)


def ridge_cap(mb, u0, v0, u1, v1, R, sl_a, sl_b, m=COPPER):
    """metal ridge roll on a ridge from (u0, v0) to (u1, v1) at height R; slopes sl_a / sl_b on the w- / w+ side"""
    fr = Fr((u0, v0), (u1, v1))
    hw = 0.2
    ext_wz(mb, fr, [(-hw, R - sl_a * hw - 0.02), (hw, R - sl_b * hw - 0.02), (hw, R - sl_b * hw + 0.04), (0.0, R + 0.06),
                    (-hw, R - sl_a * hw + 0.04)], 0.0, fr.L, m)


def gutter(mb, fr, s0, s1, z_eave, proj=0.28, m=COPPER):
    """copper eaves gutter (the wing ranges, the nave eave)"""
    ext_wz(mb, fr, [(0.0, z_eave - 0.18), (proj, z_eave - 0.12), (proj, z_eave + 0.04), (0.0, z_eave + 0.04)], s0, s1, m)


def cross(mb, cu, cv, z0, h, arm, t=0.07, m=IRON, along_u=True):
    """small latin cross: shaft z0..z0+h, arms at 0.68 h"""
    fr = Fr((cu, cv), d=(1.0, 0.0) if along_u else (0.0, 1.0))
    box(mb, fr, -t, t, -t, t, z0, z0 + h, m)
    za = z0 + 0.68 * h
    box(mb, fr, -arm, arm, -t, t, za - t, za + t, m)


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


KEYS = ("FACADE_NE", "FACADE_SE", "FACADE_NW", "FACADE_SW", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL", "SPIRE_DETAIL",
        "RAIL_DETAIL")
COLLS = {k: coll_of(f"{PARENT}_{k}") for k in KEYS}
B = {k: MB() for k in COLLS}
WD, TD, SD, RD = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["SPIRE_DETAIL"], B["RAIL_DETAIL"]
FNE, FSE, FNW, FSW = B["FACADE_NE"], B["FACADE_SE"], B["FACADE_NW"], B["FACADE_SW"]
FAC = {"E": FNE, "S": FSE, "N": FNW, "W": FSW}

Z_FL = 16.05            # church floor and door sills: six risers over the NE landing (lidar ground 15.05-15.1)
EAVE = NAVE["eave"]

# nave bays (lidar: north buttress tops 33.6 at u -256.5..-254.5, -250.0, -245.0..-244.0, -240.0, -235.5..-234.5;
# the SE side is under trees and taken as the mirror)
BUTT = [-255.3, -249.75, -244.75, -239.75, -235.0]
BAYS = [(-254.85, -250.2), (-249.3, -245.2), (-244.3, -240.2), (-239.3, -235.45)]
SPORCH = dict(u0=-239.2, u1=-235.2, v0=639.6, ridge=21.4, eave=19.6)       # SE gabled porch (Street View; not in massing)

# ================================================================ NAVE SIDES (SE v 643.3 / NW v 657.3)
for side, vw, va in (("S", NAVE["v0"], AISLE_S["v0"]), ("N", NAVE["v1"], AISLE_N["v1"])):
    fw = F(side, vw)                    # nave wall over the aisle
    fa = F(side, va)                    # aisle wall
    FB = FAC[side]
    a_u0 = AISLE_S["u0"] if side == "S" else -250.3          # the wing's east range covers the NW aisle west of -250.3
    # buttresses: ground to the eave with set-offs, gabled caps at the eave (lidar 33.6)
    for bu in BUTT:
        s0, s1 = sorted((S(side, bu - 0.45), S(side, bu + 0.45)))
        ext_wz(FB, fw, [(0.0, 21.0), (0.55, 21.0), (0.55, 30.4), (0.0, 30.4)], s0, s1, LIME)
        ext_wz(FB, fw, [(0.0, 30.4), (0.55, 30.4), (0.32, 31.0), (0.0, 31.0)], s0, s1, LIME)
        ext_wz(FB, fw, [(0.0, 31.0), (0.32, 31.0), (0.32, 33.3), (0.0, 33.3)], s0, s1, LIME)
        ext_wz(TD, fw, [(0.0, 33.3), (0.4, 33.3), (0.4, 33.42), (0.0, 33.95)], s0, s1, LIME)
        low_ok = (bu > a_u0 + 0.5 and not (side == "S" and SPORCH["u0"] - 0.6 < bu < SPORCH["u1"] + 0.6)
                  and not (side == "N" and PORCH_N["u0"] - 0.3 < bu < PORCH_N["u1"] + 0.3)
                  and not (side == "S" and bu < -249.0))
        if low_ok:                                            # the lower stage through the lean-to, down to the ground
            zg = min(grade(*fa.uv(0.5 * (s0 + s1), 0.3)), grade(*fa.uv(0.5 * (s0 + s1), 0.8))) - 0.3
            ext_wz(FB, fa, [(0.0, zg), (0.6, zg), (0.6, 19.4), (0.0, 19.4)], s0, s1, LIME)
            ext_wz(FB, fa, [(0.0, 19.4), (0.6, 19.4), (0.0, 20.9)], s0, s1, LIME)
    # the four great windows (sill over the lean-to; NW bay 1 over the wing's east range, ridge 25.0)
    for k, (b0, b1) in enumerate(BAYS):
        uc = 0.5 * (b0 + b1)
        wdt = min(3.2, (b1 - b0) - 1.3)
        z0 = 25.5 if (side == "N" and k == 0) else 22.75
        perp_window(WD, fw, S(side, uc), wdt, z0, 30.2, 32.55, 4, transoms=((26.6, 29.0) if z0 < 24 else (28.4,)))
        # aisle wall: one slit light per bay
        if uc > a_u0 + 0.5 and not (side == "S" and SPORCH["u0"] - 0.3 < uc < SPORCH["u1"] + 0.3) and not (
                side == "N" and PORCH_N["u0"] - 0.3 < uc < PORCH_N["u1"] + 0.3):
            lancet(WD, fa, S(side, uc), 0.36, 17.6, 19.3, proj=0.14, n=3)
    # nave west of the transept: one window a side (SE over the lean-to, NW over the wing's west range)
    if side == "S":
        perp_window(WD, fw, S(side, -272.2), 2.5, 22.9, 30.2, 32.4, 3, transoms=(26.6,))
    else:
        perp_window(WD, fw, S(side, -271.4), 2.4, 26.6, 30.4, 32.4, 3, transoms=())
    # eave: stone cornice and copper gutter along the whole nave side (lidar gutter 33.7)
    for a0, a1 in ((NAVE["u0"], TRANS["u0"]), (TRANS["u1"], NAVE["u1"] - 0.3)):
        s0, s1 = sorted((S(side, a0), S(side, a1)))
        ext_wz(TD, fw, [(0.0, 32.95), (0.18, 33.05), (0.18, 33.4), (0.0, 33.4)], s0, s1, LIME)
        gutter(TD, fw, s0, s1, EAVE - 0.05, 0.26)
    # aisle eave: stone coping under the copper lean-to
    s0, s1 = sorted((S(side, a_u0), S(side, AISLE_S["u1"])))
    lo = AISLE_S["lo"] if side == "S" else AISLE_N["lo"]
    ext_wz(TD, fa, [(0.0, lo - 0.45), (0.16, lo - 0.4), (0.16, lo - 0.1), (0.0, lo - 0.1)], s0, s1, LIME)
    # water table along the aisle wall
    if side == "S":
        water_table(FB, fa, S(side, -247.4), S(side, SPORCH["u0"]))
        water_table(FB, fa, S(side, SPORCH["u1"]), S(side, AISLE_S["u1"]))
    else:
        a, b = sorted((S(side, -250.3), S(side, PORCH_N["u0"])))
        water_table(FB, fa, a, b)

# ================================================================ NE GABLE FRONT (Bellefield side, u -232.75)
fe = F("E", NAVE["u1"])
VC = NAVE["vr"]                                   # 650.4, the axis
GAP = NAVE["ridge"] + COPING                      # massing gable apex 41.91
# clasping corner buttresses (lidar: nothing tall projects past v 643.0 / u -232.5) and octagonal corner pinnacles
for sd, (v0, v1) in ((-1, (NAVE["v0"], NAVE["v0"] + 1.5)), (1, (NAVE["v1"] - 1.5, NAVE["v1"]))):
    zg = grade(*fe.uv(0.5 * (v0 + v1), 0.5)) - 0.3
    for prof in ([(0.0, zg), (0.4, zg), (0.4, 27.5), (0.0, 27.5)], [(0.0, 27.5), (0.4, 27.5), (0.25, 28.1), (0.0, 28.1)],
                 [(0.0, 28.1), (0.25, 28.1), (0.25, 33.1), (0.0, 33.1)]):
        ext_wz(FNE, fe, prof, v0, v1, LIME)
    side = "S" if sd < 0 else "N"
    fs_ = F(side, NAVE["v0"] if sd < 0 else NAVE["v1"])
    a0, a1 = sorted((S(side, NAVE["u1"] - 1.3), S(side, NAVE["u1"])))
    zg = grade(*fs_.uv(0.5 * (a0 + a1), 0.5)) - 0.3
    ext_wz(FAC[side], fs_, [(0.0, zg), (0.3, zg), (0.3, 33.1), (0.0, 33.1)], a0, a1, LIME)
    pu, pv = NAVE["u1"] - 0.6, (NAVE["v0"] + 0.62) if sd < 0 else (NAVE["v1"] - 0.62)
    vfrustum(TD, pu, pv, 0.78, 0.78, 8, 32.9, 35.0, LIME, math.pi / 8)
    vfrustum(TD, pu, pv, 0.86, 0.86, 8, 35.0, 35.25, LIME, math.pi / 8)
    vfrustum(TD, pu, pv, 0.66, 0.0, 8, 35.25, 36.6, LIME, math.pi / 8)
    for k in range(4):                                       # little blind arches on the pinnacle shaft
        t = math.pi / 4 + k * math.pi / 2
        nrm = (math.cos(t), math.sin(t))
        f8 = Fr((pu + 0.72 * nrm[0], pv + 0.72 * nrm[1]), d=(nrm[1], -nrm[0]))
        f8.n, f8.d = nrm, (-nrm[1], nrm[0])
        box(TD, f8, -0.12, 0.12, 0.0, 0.05, 33.4, 34.6, IRON)
# the great window: 6 lights, two transoms, hood mould (Street View: half the front's width, sill over the porch frieze)
perp_window(WD, fe, VC, 6.4, 23.3, 31.4, 35.9, 6, transoms=(26.5, 29.4), orders=((0.3, 0.25), (0.35, 0.5)), n=10)
ext_wz(TD, fe, [(0.0, 22.6), (0.3, 22.7), (0.3, 22.95), (0.0, 22.95)], NAVE["v0"] + 1.5, NAVE["v1"] - 1.5, LIME)
# string course across the gable, the band of seven small lancets, coping, cross
hw = (GAP - 36.7) / SLOPE - 0.35
box(TD, fe, VC - hw, VC + hw, 0.0, 0.16, 36.45, 36.7, LIME)
for g in (-1, 1):                          # review: 6 lights in two groups of 3 with a centre pier (Street View)
    for j in range(3):
        lancet(WD, fe, VC + g * (0.55 + 0.8 * j), 0.46, 36.9, 38.6, proj=0.12, n=3)
gable_coping(TD, fe, NAVE["v0"] - 0.1, NAVE["v1"] + 0.1, EAVE - 0.1, GAP + 0.02, -GABLE_T, 0.14, 0.32, 0)
cross(TD, NAVE["u1"] - 0.35, VC, GAP + 0.3, 1.1, 0.33, along_u=False)
box(TD, fe, VC - 0.25, VC + 0.25, -0.6, 0.0, GAP + 0.1, GAP + 0.35, LIME)

# --- entrance porch across the gable foot (massing M_PorchNE, front u -230.9, top 22.3)
fp = F("E", PORCH_NE["u1"])
PV0, PV1 = PORCH_NE["v0"], PORCH_NE["v1"]
TUR = [(PV0 + 0.8, -1), (PV1 - 0.8, 1)]          # polygonal turrets at the porch corners
def slit_turret(mb, det, cu, cv, r, z0, z1, slit_ks, hw=0.11, zlo=18.0, zhi=19.9, depth=0.11, m=LIME):
    """octagonal turret prism (faces normal to k * pi / 4, as vfrustum(rot = pi / 8)) whose faces in slit_ks have a
    slit light cut into them: the face is built round the opening (mb) and the recess jambs, head, sill and the glass at
    its back go in det (review defect 2: the slit glass was laid 2 cm proud of the stone and z-fought from ~200 m)"""
    ap, hl = r * math.cos(math.pi / 8), r * math.sin(math.pi / 8)
    cen = (*W(cu, cv), 0.5 * (z0 + z1))
    vt = ngon_pts(cu, cv, r, 8, math.pi / 8)
    mb.solid([(*W(u, v), z0) for u, v in vt] + [(*W(u, v), z1) for u, v in vt], [list(range(8)), list(range(8, 16))], m,
             cen=cen)
    for i in range(8):
        k = (i + 1) % 8
        kk = k - 8 if k > 4 else k
        t = k * math.pi / 4
        nrm = (math.cos(t), math.sin(t))
        f8 = Fr((cu + ap * nrm[0], cv + ap * nrm[1]), d=(nrm[1], -nrm[0]))
        f8.n, f8.d = nrm, (-nrm[1], nrm[0])
        if kk not in slit_ks:
            polys = [[(-hl, z0), (hl, z0), (hl, z1), (-hl, z1)]]
        else:
            polys = [[(-hl, z0), (hl, z0), (hl, zlo), (hw, zlo), (-hw, zlo), (-hl, zlo)],
                     [(-hl, zhi), (-hw, zhi), (hw, zhi), (hl, zhi), (hl, z1), (-hl, z1)],
                     [(-hl, zlo), (-hw, zlo), (-hw, zhi), (-hl, zhi)],
                     [(hw, zlo), (hl, zlo), (hl, zhi), (hw, zhi)]]
            zc = 0.5 * (zlo + zhi)
            for sd_, cs in ((-1, -0.4), (1, 0.4)):                                  # jambs, facing into the slit
                det.solid([f8.P(sd_ * hw, 0.0, zlo), f8.P(sd_ * hw, -depth, zlo), f8.P(sd_ * hw, -depth, zhi),
                           f8.P(sd_ * hw, 0.0, zhi)], [[0, 1, 2, 3]], m, cen=f8.P(cs, -depth / 2, zc))
            for zz, cz in ((zlo, zlo - 0.4), (zhi, zhi + 0.4)):                     # sill (up) and head (down)
                det.solid([f8.P(-hw, 0.0, zz), f8.P(hw, 0.0, zz), f8.P(hw, -depth, zz), f8.P(-hw, -depth, zz)],
                          [[0, 1, 2, 3]], m, cen=f8.P(0.0, -depth / 2, cz))
            det.solid([f8.P(-hw, -depth, zlo), f8.P(hw, -depth, zlo), f8.P(hw, -depth, zhi), f8.P(-hw, -depth, zhi)],
                      [[0, 1, 2, 3]], GLASS, cen=f8.P(0.0, -depth - 0.5, zc))      # the glass at the back
        for poly in polys:
            mb.solid([f8.P(a, 0.0, z) for a, z in poly], [list(range(len(poly)))], m, cen=cen)


for tv, sd in TUR:
    tu = PORCH_NE["u1"] - 0.35
    zg = grade(tu + 0.6, tv) - 0.35
    ks = (0, 1) if sd > 0 else (-1, 0)                       # slit lights on the three outer faces
    slit_turret(FNE, WD, tu, tv, 0.98, zg, 22.55, ks)
    vfrustum(TD, tu, tv, 1.06, 1.06, 8, 22.55, 22.85, LIME, math.pi / 8)
    vfrustum(FNE, tu, tv, 1.08, 1.08, 8, zg, zg + 1.05, LIME, math.pi / 8)            # plinth
    for k in (-1, 0, 1):
        t = k * math.pi / 4
        nrm = (math.cos(t), math.sin(t))
        if sd < 0 and k == 1 or sd > 0 and k == -1:
            continue
        f8 = Fr((tu + 0.905 * nrm[0], tv + 0.905 * nrm[1]), d=(nrm[1], -nrm[0]))
        f8.n, f8.d = nrm, (-nrm[1], nrm[0])
        box(TD, f8, -0.2, 0.2, 0.0, 0.08, 17.85, 18.0, LIME)
        if k == 0:
            box(TD, f8, -0.28, 0.28, 0.0, 0.12, 20.75, 21.55, LIME)                    # carved shield
            box(TD, f8, -0.2, 0.2, 0.12, 0.17, 20.95, 21.45, LIME)
# the portal: three moulded orders stepping out, a four-centred head, oak doors
# review defect 1: a low four-centred (Tudor) head, not the near-round two-centred one (Street View Nov 2024, zoomed)
PA, PZS, PZA, PTOP = 1.25, 18.75, 19.30, 20.15
ORD = [(PA, PZA, 0.0, 0.22), (PA + 0.3, PZA + 0.2, 0.22, 0.42), (PA + 0.6, PZA + 0.4, 0.42, 0.6)]
for ak, zak, w0, w1 in ORD:
    arch_fill(FNE, fp, VC, ak, PZS, zak, PTOP, w0, w1, LIME, 8, curve=four_centred)
    box(FNE, fp, VC - (PA + 0.9), VC - ak, w0, w1, Z_FL - 0.05, PZS, LIME)
    box(FNE, fp, VC + ak, VC + (PA + 0.9), w0, w1, Z_FL - 0.05, PZS, LIME)
    ring(TD, fp, VC, ak - 0.02, ak + 0.08, PZS, zak - 0.02, zak + 0.08, w1 - 0.02, w1 + 0.04, LIME, 8,
         curve=four_centred)
box(FNE, fp, TUR[0][0] + 0.9, VC - (PA + 0.9), 0.0, 0.6, Z_FL - 0.05, PTOP, LIME)          # wall each side of the portal
box(FNE, fp, VC + (PA + 0.9), TUR[1][0] - 0.9, 0.0, 0.6, Z_FL - 0.05, PTOP, LIME)
ext(FNE, fp, arch_poly(VC, PA, Z_FL, PZS, PZA, 8, curve=four_centred), 0.0, 0.07, OAK)                         # the pair of oak doors
box(TD, fp, VC - 0.03, VC + 0.03, 0.07, 0.1, Z_FL, PZA - 0.05, IRON)
for zz in (Z_FL + 0.25, Z_FL + 1.1, Z_FL + 2.0):                                          # panel rails
    box(TD, fp, VC - PA + 0.1, VC + PA - 0.1, 0.07, 0.1, zz, zz + 0.12, OAK)
for sv in (VC - PA * 0.5, VC + PA * 0.5):                                                  # ring handles
    box(TD, fp, sv - 0.06, sv + 0.06, 0.07, 0.13, Z_FL + 1.0, Z_FL + 1.15, IRON)
box(TD, fp, VC - 0.13, VC + 0.13, 0.25, 0.5, PZA - 0.75, PZA - 0.35, IRON)                 # hanging lantern
box(TD, fp, VC - 0.02, VC + 0.02, 0.36, 0.4, PZA - 0.35, PZA + 0.05, IRON)
# the floor of the portal recess at the sill
box(FNE, fp, VC - (PA + 0.9), VC + (PA + 0.9), -0.3, 0.6, Z_FL - 0.6, Z_FL, LIME)
# carved frieze of eight canopied panels over the portal, coping at the porch top (lidar 22.3-22.5)
FV0, FV1 = TUR[0][0] + 0.9, TUR[1][0] - 0.9
box(FNE, fp, FV0, FV1, 0.0, 0.5, PTOP, 20.4, LIME)
box(FNE, fp, FV0, FV1, 0.0, 0.34, 20.4, 22.0, LIME)
pw = (FV1 - FV0) / 8
for k in range(9):
    box(TD, fp, FV0 + k * pw - 0.06, FV0 + k * pw + 0.06, 0.34, 0.48, 20.4, 22.0, LIME)
for k in range(8):
    c = FV0 + (k + 0.5) * pw
    ring(TD, fp, c, pw / 2 - 0.12, pw / 2 - 0.06, 21.45, 21.8, 21.86, 0.34, 0.46, LIME, 3)
    box(TD, fp, c - 0.17, c + 0.17, 0.34, 0.48, 20.55, 21.35, LIME)                         # carved figure
    box(TD, fp, c - 0.1, c + 0.1, 0.34, 0.52, 21.35, 21.55, LIME)
box(TD, fp, FV0 - 0.05, FV1 + 0.05, 0.0, 0.55, 22.0, 22.25, LIME)
box(TD, fp, PV0, PV1, -0.2, 0.25, 22.25, 22.45, LIME)                                     # porch coping
# steps from the landing up to the door (six risers in Street View) with two handrails
def straight_flight(mb, fr, s0, s1, w_start, z_top, n_risers, tread=0.33, label=""):
    """a plain flight of n equal risers going down outward from z_top at w_start to the lidar ground in front of it
    (the DEM holds a bump where the real steps are, which would make flight() put a landing half way)"""
    z_foot = max(grade(*fr.uv(s, w_start + n_risers * tread + 0.4)) for s in np.linspace(s0, s1, 7))
    rise = (z_top - z_foot) / n_risers
    out = []
    for k in range(1, n_risers):
        w0, w1 = w_start + (k - 1) * tread, w_start + k * tread
        top = z_top - k * rise
        box(mb, fr, s0, s1, w0, w1, z_foot - 0.4, top, LIME)
        out.append((w0, w1, top))
    print(f"straight flight {label}: {n_risers} risers of {rise:.3f}, foot ground {z_foot:.2f} at w {w_start + (n_risers - 1) * tread:.2f}")
    return out, w_start + (n_risers - 1) * tread


tr_ne, foot_ne = straight_flight(FNE, fp, VC - 3.6, VC + 3.6, 0.6, Z_FL, 6, label="NE portal")
for sv in (VC - 1.85, VC + 1.85):
    handrail(RD, fp, sv, stair_rail_pts(tr_ne, 0.3, Z_FL))
water_table(FNE, fe, NAVE["v0"] + 1.5, PV0 - 0.3)
water_table(FNE, fe, PV1 + 0.3, NAVE["v1"] - 1.5)

# ================================================================ NW PORCH (M_PorchN, open arch to the NE, door to Bayard St)
PN = PORCH_N
fpe = F("E", PN["u1"])                                  # NE side: the big open arch
VCN = 0.5 * (PN["v0"] + PN["v1"]) + 0.3
pane(WD, fpe, arch_poly(VCN, 1.35, Z_FL - 0.3, 17.55, 18.75, 8), 0.0, IRON)                  # the shadowed porch inside
ring(FNW, fpe, VCN, 1.35, 1.6, 17.55, 18.75, 19.0, 0.0, 0.25, LIME, 8, z_jamb0=Z_FL - 0.3)
ring(TD, fpe, VCN, 1.6, 1.72, 17.55, 19.0, 19.13, 0.0, 0.32, LIME, 8)
gutter(TD, fpe, PN["v0"], PN["v1"], PN["eave"], 0.22)
tr_pn, _ = flight(FNW, fpe, VCN - 1.3, VCN + 1.3, 0.0, Z_FL - 0.3, rise=0.16, tread=0.32, label="NW porch arch",
                  w_max=4.0)
water_table(FNW, fpe, PN["v0"] + 0.2, VCN - 1.7)
water_table(FNW, fpe, VCN + 1.7, PN["v1"])
fpn = F("N", PN["v1"])                                  # gable end to Bayard St: pointed oak door, carved panel, coping
sc = S("N", PN["ur"])
s_e0, s_e1 = sorted((S("N", PN["u0"]), S("N", PN["u1"])))
ext(FNW, fpn, arch_poly(sc, 0.75, Z_FL, 18.1, 18.75, 6), 0.0, 0.06, OAK)
ring(FNW, fpn, sc, 0.75, 1.0, 18.1, 18.75, 19.0, 0.0, 0.3, LIME, 6, z_jamb0=Z_FL - 0.05)
box(TD, fpn, sc - 0.03, sc + 0.03, 0.06, 0.09, Z_FL, 18.65, IRON)
box(TD, fpn, sc - 0.45, sc + 0.45, 0.0, 0.14, 19.45, 20.25, LIME)                           # carved panel in the gable
gable_coping(TD, fpn, s_e0 - 0.1, s_e1 + 0.1, PN["eave"] - 0.05, PN["ridge"] + 0.05, -0.3, 0.12, 0.28, 0)
cross(TD, PN["ur"], PN["v1"] - 0.15, PN["ridge"] + 0.3, 0.75, 0.22)
box(FNW, fpn, sc - 1.0, sc + 1.0, 0.0, 1.2, grade(*fpn.uv(sc, 0.6)) - 0.4, Z_FL, LIME)    # landing
tr_pb, _ = flight(FNW, fpn, sc - 1.0, sc + 1.0, 1.2, Z_FL, rise=0.16, tread=0.32, label="NW porch Bayard door", w_max=5.0)
fpw = F("W", PN["u0"])                                  # SW side: one lancet
lancet(WD, fpw, S("W", 0.5 * (PN["v0"] + PN["v1"])), 0.45, 16.9, 18.6, proj=0.12, n=3)

# ================================================================ SE PORCH (gabled, pointed oak door, steps down to the SW)
SP = SPORCH
fsa = F("S", AISLE_S["v0"])
DEP = AISLE_S["v0"] - SP["v0"]                          # 1.8 m deep
SUC = 0.5 * (SP["u0"] + SP["u1"])
zg = min(grade(u, v) for u in (SP["u0"], SP["u1"]) for v in (SP["v0"], AISLE_S["v0"])) - 0.3
box(FSE, fsa, SP["u0"], SP["u1"], 0.0, DEP, zg, SP["eave"], LIME)
ext(FSE, fsa, [(SP["u0"], SP["eave"]), (SP["u1"], SP["eave"]), (SUC, SP["ridge"] - 0.1)], 0.2, DEP, LIME)
slp = (SP["ridge"] - SP["eave"]) / (SUC - SP["u0"])
for sd in (-1, 1):                                       # slate planes with a small overhang
    e = SP["u0"] - 0.2 if sd < 0 else SP["u1"] + 0.2
    ze = SP["eave"] - 0.2 * slp
    ext(FSE, fsa, [(e, ze - 0.05), (SUC, SP["ridge"] - 0.05), (SUC, SP["ridge"] + 0.13), (e, ze + 0.13)], 0.0, DEP + 0.15,
        SLATE)
fsp = F("S", SP["v0"])
ext(FSE, fsp, arch_poly(SUC, 0.68, Z_FL, 18.15, 18.8, 6), 0.0, 0.06, OAK)
ring(FSE, fsp, SUC, 0.68, 0.95, 18.15, 18.8, 19.05, 0.0, 0.28, LIME, 6, z_jamb0=Z_FL - 0.05)
box(TD, fsp, SUC - 0.03, SUC + 0.03, 0.06, 0.09, Z_FL, 18.7, IRON)
gable_coping(TD, fsp, SP["u0"] - 0.12, SP["u1"] + 0.12, SP["eave"] - 0.05, SP["ridge"] + 0.05, -0.25, 0.12, 0.28, 0)
cross(TD, SUC, SP["v0"] + 0.1, SP["ridge"] + 0.3, 0.7, 0.2)
box(TD, fsp, SUC - 0.08, SUC + 0.08, 0.0, 0.25, 19.5, 19.62, IRON)                          # lamp bracket
box(TD, fsp, SUC - 0.12, SUC + 0.12, 0.1, 0.35, 19.15, 19.5, IRON)
# landing in front of the door, then the flight down along the aisle wall to the SW, cheek wall on the outer side
LW = 1.25
box(FSE, fsp, SP["u0"], SP["u1"] + 0.3, 0.0, LW, zg, Z_FL, LIME)
box(FSE, fsp, SP["u1"], SP["u1"] + 0.3, 0.0, LW, Z_FL, Z_FL + 0.7, LIME)                    # parapet at the NE end
fsw = F("W", SP["u0"])
sw0, sw1 = sorted((S("W", SP["v0"] - LW), S("W", SP["v0"] - 0.05)))
tr_sp, foot_sp = flight(FSE, fsw, sw0, sw1, 0.0, Z_FL, rise=0.165, tread=0.32, label="SE porch", w_max=4.5)
cs0, cs1 = sorted((S("W", SP["v0"] - LW - 0.3), S("W", SP["v0"] - LW)))
box(FSE, fsp, SP["u0"], SP["u1"] + 0.3, LW, LW + 0.3, zg, Z_FL + 0.7, LIME)                 # cheek wall along the landing
for wa, wb, top in tr_sp:
    box(FSE, fsw, cs0, cs1, wa, wb, grade(*fsw.uv(0.5 * (cs0 + cs1), wb)) - 0.4, top + 0.7, LIME)
handrail(RD, fsw, 0.5 * (cs0 + cs1) + 0.05, stair_rail_pts(tr_sp, 0.0, Z_FL))

# ================================================================ SE VESTIBULE (door on its NE face) and the white shed
fv = F("E", VEST_SE["u1"])
DV = 640.05
ext(FSE, fv, arch_poly(DV, 0.6, Z_FL, 18.0, 18.6, 6), 0.0, 0.06, OAK)
ring(FSE, fv, DV, 0.6, 0.85, 18.0, 18.6, 18.85, 0.0, 0.25, LIME, 6, z_jamb0=Z_FL - 0.05)
box(TD, fv, DV - 0.03, DV + 0.03, 0.06, 0.09, Z_FL, 18.5, IRON)
box(FSE, fv, VEST_SE["v0"], AISLE_S["v0"] - 0.02, 0.0, 1.0, grade(*fv.uv(DV, 0.5)) - 0.4, Z_FL, LIME)
tr_v, _ = flight(FSE, fv, VEST_SE["v0"] + 0.3, AISLE_S["v0"] - 0.02, 1.0, Z_FL, rise=0.165, tread=0.32,
                 label="SE vestibule", w_max=5.0)
for wa, wb, top in [(0.0, 1.0, Z_FL)] + tr_v:                                              # cheek wall (lidar ~17)
    box(FSE, fv, VEST_SE["v0"], VEST_SE["v0"] + 0.3, wa, wb, grade(*fv.uv(VEST_SE["v0"] + 0.15, wb)) - 0.4, top + 0.9,
        LIME)
fvs = F("S", VEST_SE["v0"])
for uc in (-255.6, -250.7):                                                                # small lights either side of the shed
    rect_window(WD, fvs, uc, 0.5, 18.4, 19.9, 1)
box(TD, fvs, VEST_SE["u0"], VEST_SE["u1"], -0.2, 0.18, VEST_SE["top"] - 0.05, VEST_SE["top"] + 0.15, LIME)
box(TD, fv, VEST_SE["v0"], AISLE_S["v0"], -0.2, 0.18, VEST_SE["top"] - 0.05, VEST_SE["top"] + 0.15, LIME)
fsh = F("E", PORCH_S["u1"])                                                                # shed door (NE face)
box(FSE, fsh, 636.3, 637.2, 0.0, 0.05, grade(PORCH_S["u1"] + 0.3, 636.8) + 0.05, grade(PORCH_S["u1"] + 0.3, 636.8) + 2.0,
    OAK)

# ================================================================ TRANSEPTS
T = TRANS
for side, vg in (("S", T["v0"]), ("N", T["v1"])):
    fr = F(side, vg)
    FB = FAC[side]
    sc = S(side, T["ur"])
    s_e0, s_e1 = sorted((S(side, T["u0"]), S(side, T["u1"])))
    z0 = 24.2 if side == "S" else 26.6                 # the NW one sits over the wing's flat roof (23.17)
    perp_window(WD, fr, sc, 4.6, z0, 31.2, 35.1, 5, transoms=((27.6, 30.0) if side == "S" else (29.4,)),
                orders=((0.28, 0.25), (0.3, 0.45)), n=10)
    lancet(WD, fr, sc, 0.5, 36.6, 38.0, proj=0.14, n=3)
    gable_coping(TD, fr, s_e0 - 0.1, s_e1 + 0.1, EAVE - 0.1, T["ridge"] + COPING + 0.02, -GABLE_T, 0.14, 0.32, 0)
    cross(TD, T["ur"], vg + (-0.4 if side == "S" else 0.4) * -1, T["ridge"] + COPING + 0.3, 1.0, 0.3)
    for cu in (T["u0"] + 0.4, T["u1"] - 0.4):          # corner pinnacles (lidar 33.6 at the gable corners)
        cv = vg + (0.4 if side == "S" else -0.4)
        pinnacle(TD, cu, cv, 0.3, 32.6, 33.9, 35.0)
    if side == "S":                                     # the S gable comes to the ground: two lancets low down
        for du in (-1.6, 1.6):
            lancet(WD, fr, sc + du, 0.75, 17.2, 20.6, proj=0.2, n=4)
        ext_wz(TD, fr, [(0.0, 22.2), (0.2, 22.3), (0.2, 22.55), (0.0, 22.55)], s_e0, s_e1, LIME)
        water_table(FB, fr, s_e0, s_e1)
        for su in (s_e0, s_e1 - 0.8):                   # clasping corner buttresses
            zb = grade(*fr.uv(su + 0.4, 0.5)) - 0.3
            ext_wz(FB, fr, [(0.0, zb), (0.45, zb), (0.45, 29.5), (0.0, 29.5)], su, su + 0.8, LIME)
            ext_wz(FB, fr, [(0.0, 29.5), (0.45, 29.5), (0.0, 30.4)], su, su + 0.8, LIME)
    # side walls of the arms (above the vestibule / wing): a lancet in each
    for fside, uc in (("E", T["u1"]), ("W", T["u0"])):
        fa = F(fside, uc)
        vm = 0.5 * (T["v0"] + GABLE_T + NAVE["v0"]) if side == "S" else 0.5 * (NAVE["v1"] + T["v1"] - GABLE_T)
        if side == "S" and fside == "W":
            continue                                    # the stack stands against it
        z0_ = 23.0 if side == "S" else 26.8
        lancet(WD, fa, S(fside, vm), 0.9, z0_, 31.6, proj=0.2, n=4)
    for fside, uc in (("E", T["u1"]), ("W", T["u0"])):  # eave cornices of the arms
        fa = F(fside, uc)
        a0, a1 = sorted((S(fside, T["v0"] if side == "S" else NAVE["v1"]), S(fside, NAVE["v0"] if side == "S" else T["v1"])))
        ext_wz(TD, fa, [(0.0, 32.95), (0.18, 33.05), (0.18, 33.4), (0.0, 33.4)], a0, a1, LIME)
        gutter(TD, fa, a0, a1, EAVE - 0.05, 0.26)

# ================================================================ CHANCEL, ANNEX, LOW SW BLOCK
CH = CHANCEL
for side, vc in (("S", CH["v0"]), ("N", CH["v1"])):
    fr = F(side, vc)
    perp_window(WD, fr, S(side, 0.5 * (CH["u0"] + CH["u1"])), 1.7, 24.6, 30.6, 32.3, 2, transoms=(27.8,),
                orders=((0.2, 0.2),), n=6)
fcw = F("W", CH["u0"])
perp_window(WD, fcw, S("W", NAVE["vr"]), 3.2, 25.0, 31.0, 33.4, 4, transoms=(28.2,), orders=((0.25, 0.22), (0.25, 0.4)))
AN = ANNEX_SW
for side, vc in (("S", AN["v0"]), ("N", AN["v1"])):
    fr = F(side, vc)
    for uc in (-285.6, -282.0):
        rect_window(WD, fr, S(side, uc), 1.3, 18.3, 20.0, 2)
    a0, a1 = sorted((S(side, AN["u0"]), S(side, AN["u1"])))
    gutter(TD, fr, a0, a1, AN["eave"], 0.22)
faw = F("W", AN["u0"])
rect_window(WD, faw, S("W", AN["vr"]), 1.8, 18.3, 20.0, 3)
fls = F("S", LOW_SW["v0"])
box(TD, fls, LOW_SW["u0"], LOW_SW["u1"], -0.25, 0.12, LOW_SW["top"] - 0.05, LOW_SW["top"] + 0.15, LIME)
rect_window(WD, fls, -281.45, 1.1, 15.9, 17.2, 2)

# ================================================================ STACK
K = STACK
for z0_, z1_, grow in ((38.6, 38.85, 0.12), (39.3, 39.62, 0.16)):
    fr = F("S", K["v0"])
    plan_prism(TD, fr, [(K["u0"] - grow, grow), (K["u1"] + grow, grow), (K["u1"] + grow, -(K["v1"] - K["v0"]) - grow),
                        (K["u0"] - grow, -(K["v1"] - K["v0"]) - grow)], z0_, z1_, LIME)
fk = F("S", K["v0"])
box(TD, fk, K["u0"] + 0.35, K["u1"] - 0.35, -(K["v1"] - K["v0"]) + 0.35, -0.35, K["top"] + 0.12, K["top"] + 0.14, IRON)
for side, c in (("S", K["v0"]), ("E", K["u1"])):    # tall blind panels on the shaft
    fr = F(side, c)
    sc = S(side, 0.5 * (K["u0"] + K["u1"]) if side == "S" else 0.5 * (K["v0"] + NAVE["v0"]))
    if side == "E":
        continue
    lancet(TD, fr, sc, 0.7, 34.0, 37.8, mat_=LIME, proj=0.12, n=3)
water_table(FSE, F("S", K["v0"]), K["u0"], K["u1"])

# ================================================================ PARISH-HOUSE WING (Bayard St)
fwn = F("N", WING_N["v1"])
Z_W1 = 19.75
for uc, wdt, nl in ((-252.4, 1.6, 2), (-256.2, 2.3, 3), (-260.2, 2.3, 3), (-264.2, 2.3, 3)):     # upper floor
    rect_window(WD, fwn, S("N", uc), wdt, Z_W1 + 0.15, 21.45, nl)
rect_window(WD, fwn, S("N", -252.4), 1.6, 17.0, 18.9, 2, transom=18.4)                         # ground floor
for uc in (-256.2, -260.2, -264.2):
    rect_window(WD, fwn, S("N", uc), 1.7, 17.0, 19.1, 2, pointed=True)
ext_wz(TD, fwn, [(0.0, Z_W1 - 0.1), (0.12, Z_W1 - 0.05), (0.12, Z_W1 + 0.08), (0.0, Z_W1 + 0.08)],
       *sorted((S("N", WING_N["u0"]), S("N", WING_N["u1"]))), LIME)
gutter(TD, fwn, *sorted((S("N", WING_N["u0"]), S("N", WING_N["u1"]))), WING_N["eave_o"])
water_table(FNW, fwn, *sorted((S("N", WING_N["u0"]), S("N", WING_N["u1"]))))
# west range: gable end to Bayard St with the corbelled oriel, a 3-light window under it, a light in the gable
sc = S("N", WING_W["ur"])
OR = [(sc - 1.4, 0.0), (sc + 1.4, 0.0), (sc + 0.9, 0.8), (sc - 0.9, 0.8)]
OR_C = [(sc - 0.5, 0.0), (sc + 0.5, 0.0), (sc + 0.3, 0.25), (sc - 0.3, 0.25)]
plan_prism(FNW, fwn, OR_C, 18.6, 19.45, LIME, poly_top=OR)                                       # corbel
# the oriel body: caps, and its front and side faces built round the window openings, the glass filling each opening
# in the face plane (review defect 2: the panes were laid 2 cm over solid stone faces and z-fought from ~200 m)
OZ0, OZ1, OWZ0, OWZ1 = 19.45, 22.25, 19.9, 21.7
OCEN = fwn.P(sc, 0.4, 0.5 * (OZ0 + OZ1))
FNW.solid([fwn.P(a, w, OZ0) for a, w in OR] + [fwn.P(a, w, OZ1) for a, w in OR], [[0, 1, 2, 3], [4, 5, 6, 7]], LIME,
          cen=OCEN)


def holed_face(mb, fr, L, hole_hw, m, cen):
    """the face s 0..L, z OZ0..OZ1 of frame fr with the window opening s L/2 +- hole_hw, z OWZ0..OWZ1 left open"""
    c = L / 2
    loops = [[Vector(fr.P(a, 0.0, z)) for a, z in ((0.0, OZ0), (L, OZ0), (L, OZ1), (0.0, OZ1))],
             [Vector(fr.P(a, 0.0, z)) for a, z in ((c - hole_hw, OWZ0), (c + hole_hw, OWZ0), (c + hole_hw, OWZ1),
                                                    (c - hole_hw, OWZ1))]]
    flat = [q for lp in loops for q in lp]
    for t in geometry.tessellate_polygon(loops):
        mb.solid([flat[i] for i in t], [[0, 1, 2]], m, cen=cen)


fo_front = Fr(fwn.uv(sc + 0.9, 0.8), fwn.uv(sc - 0.9, 0.8))
if Vector((*W(*fo_front.n), 0)).dot(Vector((*W(*fwn.n), 0))) < 0:
    fo_front = Fr(fwn.uv(sc - 0.9, 0.8), fwn.uv(sc + 0.9, 0.8))
holed_face(FNW, fo_front, fo_front.L, 0.75, LIME, OCEN)
rect_window(WD, fo_front, fo_front.L / 2, 1.5, OWZ0, OWZ1, 3, transom=21.0, proj=0.08, hood=False, loose_w=0.0)
for sd in (-1, 1):
    p0, p1 = fwn.uv(sc + sd * 1.4, 0.0), fwn.uv(sc + sd * 0.9, 0.8)
    fo_s = Fr(p0, p1)
    ou, ov = fwn.uv(sc, 0.4)
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    if fo_s.n[0] * (mid[0] - ou) + fo_s.n[1] * (mid[1] - ov) < 0:
        fo_s = Fr(p1, p0)
    holed_face(FNW, fo_s, fo_s.L, 0.25, LIME, OCEN)
    rect_window(WD, fo_s, fo_s.L / 2, 0.5, OWZ0, OWZ1, 1, proj=0.08, hood=False, loose_w=0.0)
rect_window(WD, fwn, sc, 2.2, 17.0, 18.9, 3, transom=18.4)
lancet(WD, fwn, sc, 0.42, 23.7, 25.0, proj=0.12, n=3)
s_e0, s_e1 = sorted((S("N", WING_W["u0"]), S("N", WING_W["u1"])))
gable_coping(TD, fwn, s_e0 - 0.1, s_e1 + 0.1, WING_W["eave_o"] - 0.1, WING_W["ridge"] + 0.05, -0.35, 0.12, 0.28, 0)
water_table(FNW, fwn, s_e0, s_e1)
# west face of the west range (and the one-storey bay on it)
fww = F("W", WING_W["u0"])
for vc in (660.0, 671.0):
    rect_window(WD, fww, S("W", vc), 1.6, Z_W1 + 0.15, 21.5, 2)
    rect_window(WD, fww, S("W", vc), 1.6, 17.2, 18.9, 2)
gutter(TD, fww, *sorted((S("W", WING["v0"]), S("W", WING["v1"]))), WING_W["eave_o"])
fbw = F("W", BAY_W["u0"])
rect_window(WD, fbw, S("W", 0.5 * (BAY_W["v0"] + BAY_W["v1"])), 2.3, 17.2, 19.4, 3, transom=18.7)
box(TD, fbw, *sorted((S("W", BAY_W["v0"]), S("W", BAY_W["v1"]))), -0.2, 0.12, BAY_W["top"] - 0.05, BAY_W["top"] + 0.15,
    LIME)
# east face of the east range: two upper windows, a ground window and a side door with two steps
fwe = F("E", WING_E["u1"])
for vc in (661.6, 667.2):
    rect_window(WD, fwe, vc, 1.6, Z_W1 + 0.15, 21.9, 2)
rect_window(WD, fwe, 667.2, 1.6, 17.2, 18.9, 2)
gutter(TD, fwe, WING_E["v0"], WING_E["v1"] - 2.2, WING_E["eave_o"])
zgd = grade(*fwe.uv(663.6, 0.6))
Z_WD = round(zgd + 0.34, 2)
ext(FNW, fwe, arch_poly(663.6, 0.55, Z_WD, 17.6 + (Z_WD - 15.8), 18.15 + (Z_WD - 15.8), 6), 0.0, 0.06, OAK)
ring(FNW, fwe, 663.6, 0.55, 0.78, 17.6 + (Z_WD - 15.8), 18.15 + (Z_WD - 15.8), 18.4 + (Z_WD - 15.8), 0.0, 0.22, LIME, 6,
     z_jamb0=Z_WD - 0.05)
box(FNW, fwe, 662.8, 664.4, 0.0, 0.9, zgd - 0.4, Z_WD, LIME)
flight(FNW, fwe, 662.8, 664.4, 0.9, Z_WD, rise=0.17, tread=0.32, label="wing side door", w_max=3.0)
water_table(FNW, fwe, WING_E["v0"], 662.6)
water_table(FNW, fwe, 664.6, WING_N["v1"])
# chimney caps
for nm, (u0, u1, v0, v1, top) in CHIMNEYS.items():
    fr = F("S", v0)
    plan_prism(TD, fr, [(u0 - 0.12, 0.12), (u1 + 0.12, 0.12), (u1 + 0.12, -(v1 - v0) - 0.12), (u0 - 0.12, -(v1 - v0) - 0.12)],
               top - 0.3, top - 0.05, LIME)
    box(TD, fr, u0 + 0.3, u1 - 0.3, -(v1 - v0) + 0.3, -0.3, top + 0.01, top + 0.03, IRON)
# flat wing roof: parapet coping round the raised centre block
fwc = F("S", 663.5)
box(TD, fwc, -264.3, -260.3, -0.1, 0.1, 24.5, 24.75, LIME)

# ================================================================ SPIRE (copper fleche over the crossing)
SPu, SPv = SPIRE["u"], SPIRE["v"]
LA = SPIRE["lant_a"]
for k in range(8):
    t = k * math.pi / 4
    nrm = (math.cos(t), math.sin(t))
    f8 = Fr((SPu + LA * nrm[0], SPv + LA * nrm[1]), d=(nrm[1], -nrm[0]))
    f8.n, f8.d = nrm, (-nrm[1], nrm[0])
    window(SD, f8, 0.0, 0.62, 43.2, 49.1, 50.0, 1, orders=((0.1, 0.12),), n=4, glass=IRON, sill=False)
    for zl in np.arange(43.6, 49.0, 0.55):                                                  # louvre blades
        box(SD, f8, -0.3, 0.3, 0.0, 0.07, zl, zl + 0.06, COPPER)
    ext(SD, f8, [(-0.55, 49.9), (0.55, 49.9), (0.0, 51.2)], 0.0, 0.1, COPPER)               # gablet over the opening
    pc = (math.cos(t + math.pi / 8), math.sin(t + math.pi / 8))                            # corner pinnacles
    rr = LA * OCT_R + 0.05
    pinnacle(SD, SPu + rr * pc[0], SPv + rr * pc[1], 0.12, 50.2, 52.4, 54.2, m=COPPER)
for z0_, z1_, a_ in ((40.6, 40.85, LA + 0.1), (42.6, 42.85, LA + 0.1), (51.6, 52.05, LA + 0.14)):
    vfrustum(SD, SPu, SPv, a_ * OCT_R, a_ * OCT_R, 8, z0_, z1_, COPPER, math.pi / 8)
SA, AP, LT = SPIRE["a"], SPIRE["apex"], SPIRE["lant_top"]
for zb in (55.0, 58.5, 62.0, 65.2):                                                          # bands on the needle
    ab = SA * (AP - zb) / (AP - LT) + 0.06
    vfrustum(SD, SPu, SPv, ab * OCT_R, (ab - 0.02) * OCT_R, 8, zb - 0.1, zb + 0.12, COPPER, math.pi / 8)
for k in range(8):                                                                           # crockets on the arrises
    t = k * math.pi / 4 + math.pi / 8
    gu, gv = math.cos(t), math.sin(t)
    for zc in np.arange(53.4, AP - 2.5, 2.6):
        rr = SA * OCT_R * (AP - zc) / (AP - LT)
        fc = Fr((SPu + rr * gu, SPv + rr * gv), d=(gv, -gu))
        fc.n = (gu, gv)
        box(SD, fc, -0.06, 0.06, -0.04, 0.2, zc, zc + 0.22, COPPER)
vfrustum(SD, SPu, SPv, 0.16, 0.16, 8, AP - 0.15, AP + 0.15, COPPER)                         # ball and cross (NOTES:
cross(SD, SPu, SPv, AP + 0.12, 0.85, 0.24, t=0.04)                                         # cross over the 69.5 return)

# ================================================================ ROOFS: copper ridge rolls, wing gutters
RF = B["ROOFS"]
ridge_cap(RF, CH["u0"] + (NAVE["ridge"] - CH["end_eave"]) / SLOPE, NAVE["vr"], NAVE["u1"] - GABLE_T, NAVE["vr"], NAVE["ridge"], SLOPE, SLOPE)
ridge_cap(RF, T["ur"], T["v0"] + GABLE_T, T["ur"], T["v1"] - GABLE_T, T["ridge"], SLOPE, SLOPE)
sl_wa = (WING_W["ridge"] - WING_W["eave_o"]) / (WING_W["ur"] - WING_W["u0"])
sl_wb = (WING_W["ridge"] - WING_W["eave_i"]) / (WING_W["u1"] - WING_W["ur"])
ridge_cap(RF, WING_W["ur"], WING["v0"], WING_W["ur"], WING["v1"], WING_W["ridge"], sl_wa, sl_wb)
sl_na = (WING_N["ridge"] - WING_N["eave_i"]) / (WING_N["vr"] - WING_N["v0"])
sl_nb = (WING_N["ridge"] - WING_N["eave_o"]) / (WING_N["v1"] - WING_N["vr"])
ridge_cap(RF, WING_N["u0"], WING_N["vr"], WING_N["u1"], WING_N["vr"], WING_N["ridge"], sl_nb, sl_na)
sl_ea = (WING_E["ridge"] - WING_E["eave_i"]) / (WING_E["ur"] - WING_E["u0"])
sl_eb = (WING_E["ridge"] - WING_E["eave_o"]) / (WING_E["u1"] - WING_E["ur"])
ridge_cap(RF, WING_E["ur"], WING_E["v0"], WING_E["ur"], WING_E["v1"], WING_E["ridge"], sl_ea, sl_eb)
sl_p = (PN["ridge"] - PN["eave"]) / (PN["ur"] - PN["u0"])
ridge_cap(RF, PN["ur"], PN["v0"], PN["ur"], PN["v1"], PN["ridge"], sl_p, sl_p)
sl_an = (AN["ridge"] - AN["eave"]) / max(AN["vr"] - AN["v0"], AN["v1"] - AN["vr"])
ridge_cap(RF, AN["u0"], AN["vr"], AN["u1"], AN["vr"], AN["ridge"], sl_an, sl_an)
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
    pane_loose(mb_, fr_, poly_, max(w_, 0.15), m_)

# ================================================================ build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "SPIRE_DETAIL", "RAIL_DETAIL"}
for k, mb in B.items():
    mb.mesh(f"{PARENT}_{k}", COLLS[k])
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print(f"facades: model triangles {tris}")
bpy.ops.wm.save_mainfile()

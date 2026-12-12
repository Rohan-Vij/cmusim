"""Rodef Shalom Congregation PASS 2: facades + roofs. Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/rodef_shalom.blend \
        --python blender/reference/rodef_shalom/src/facades.py

1. re-runs massing.py in-process (no verify, no save), so the massing is always fresh; every window / door pane is
   knifed into the massing face it lies on (the glass IS the wall surface, as first_baptist_church),
2. rebuilds RODEF_SHALOM_FACADE_{S,E,W,N}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _RAIL_DETAIL and SIGN_1,
3. box UVs (1 unit = 1 m), saves.

Frame L from massing.py: u ~east (Morewood Ave), v ~north (away from Fifth Ave); z = NAVD88 - 272.
Wall frames: F('S', v) faces -v (s = u), F('N', v) faces +v (s = -u), F('E', u) faces +u (s = v), F('W', u) faces -u
(s = -v); Fr(p0, p1) for a wall from p0 to p1 with the outside on the right (CCW rings).

Survey (Google Street View, reference only, nothing saved or traced):
  Fifth Ave (Sep 2026): the whole temple front is one flat cream terra-cotta and buff-brick frontispiece with a
  segmental top and a diamond-pattern frieze band following the curve. One great round arch: an inscribed archivolt
  (Isaiah 56:7) round a semicircular glazed lunette with a radial fan of mullions, springing from a band of coloured
  terra-cotta panels; a gabled aedicule with a menorah relief over the middle door; three tall dark doors with grille
  tympana between decorated pilasters; big pedestal blocks at the arch feet; four steps the width of the arch with
  two handrails, red-brick paving to the sidewalk. Side bays: one small window, a square medallion, stone plinth.
  East side (from Fifth Ave): sanctuary wall with three tall round-headed windows under a giant arch; the hall
  pavilion in front of the social hall with a perforated block screen over a three-bay entrance (red side doors);
  the 1950s east wing with square windows in recessed frames.
  Devonshire St (Sep 2025): the 1938 school wing's entrance: three round-arched doorways (oak double doors, arched
  grilled transoms) with deep stepped reveals, a tall slit window either side, two roundels high up; a broad flight
  of steps with four handrails and cheek walls; basement windows to the north.
  Morewood Ave (Sep 2023): flat concrete portico on eight square piers, three doors with transoms behind.
  Parking lot (Nov 2020): the chapel's green ribbed vaults over a buff-brick wall with a cornice; the porte-cochere
  (canopy on brick piers) in front of the chapel entrance; the three-storey north block with punched windows.
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector, geometry

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/rodef_shalom/src"
PARENT = "RODEF_SHALOM"

# ---- fresh massing (in-process; __name__ "__v__" skips its lidar check and save)
NS = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}
exec((SRC / "massing.py").read_text(encoding="utf-8"), NS)
W = NS["L"]
VOLS = {v["name"]: v for v in NS["V"]}
dem = NS["dem"]
DZ = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])


def grade(u, v):
    """bilinear lidar ground (REF_terrain source) at plan point (u, v)"""
    x, y = W(u, v)
    fi = min(max((x - dem["x0"]) / dem["cell"], 0.0), dem["nx"] - 1.001)
    fj = min(max((y - dem["y0"]) / dem["cell"], 0.0), dem["ny"] - 1.001)
    i0, j0 = int(math.floor(fi)), int(math.floor(fj))
    a, b = fi - i0, fj - j0
    return float(DZ[j0, i0] * (1 - a) * (1 - b) + DZ[j0, i0 + 1] * a * (1 - b) + DZ[j0 + 1, i0] * (1 - a) * b
                 + DZ[j0 + 1, i0 + 1] * a * b)


# ------------------------------------------------------------------ materials (8 = the pack's mesh budget)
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


BRICK, TC, TILE, DARK = "MAT_BuffBrick", "MAT_TerraCotta", "MAT_GlazedTileGreen", "MAT_RoofMembraneDark"
SKY, METAL, GLASS, OAK = "MAT_SkylightGlass", "MAT_MetalPanel", "MAT_GlassDark", "MAT_DoorOak"
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3)        # shared: windows and the lunette read dark in every pano
mat(OAK, (0.42, 0.27, 0.14), 0.6)                # shared (st_paul / first_baptist): oak and bronze doors


# ------------------------------------------------------------------ geometry builder (as first_baptist_church)
class Fr:
    """wall frame: origin (u, v), unit direction d along the wall, outward normal n = (dv, -du)"""

    def __init__(s, p0, p1=None, d=None):
        if d is None:
            du, dv = p1[0] - p0[0], p1[1] - p0[1]
            ln = math.hypot(du, dv)
            d = (du / ln, dv / ln)
            s.L = ln
        s.o, s.d, s.n = p0, d, (d[1], -d[0])

    def uv(s, ss, w):
        return (s.o[0] + ss * s.d[0] + w * s.n[0], s.o[1] + ss * s.d[1] + w * s.n[1])

    def P(s, ss, w, z):
        return (*W(*s.uv(ss, w)), z)


def F(side, c):
    return {"S": lambda: Fr((0.0, c), d=(1.0, 0.0)), "N": lambda: Fr((0.0, c), d=(-1.0, 0.0)),
            "E": lambda: Fr((c, 0.0), d=(0.0, 1.0)), "W": lambda: Fr((c, 0.0), d=(0.0, -1.0))}[side]()


def S(side, coord):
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
    """convex polygon in (s, z) extruded from w0 to w1"""
    pts = [fr.P(a, w0, z) for a, z in poly_sz] + [fr.P(a, w1, z) for a, z in poly_sz]
    f = prism_faces(len(poly_sz))
    mb.solid(pts, f if back else f[1:], m)


def ext_wz(mb, fr, poly_wz, s0, s1, m):
    """convex polygon in (w, z) extruded along the wall from s0 to s1"""
    pts = [fr.P(s0, w, z) for w, z in poly_wz] + [fr.P(s1, w, z) for w, z in poly_wz]
    mb.solid(pts, prism_faces(len(poly_wz)), m)


def box(mb, fr, s0, s1, w0, w1, z0, z1, m):
    if s1 - s0 > 1e-4 and w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
        ext(mb, fr, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], w0, w1, m)


def seg(mb, fr, a0, a1, b0, b1, w0, w1, m):
    """one segment of a moulding between inner points a0-a1 and outer points b0-b1 (front, inner, outer faces)"""
    pts = [fr.P(p[0], w0, p[1]) for p in (a0, a1, b1, b0)] + [fr.P(p[0], w1, p[1]) for p in (a0, a1, b1, b0)]
    cen = [sum(c) / 8 for c in zip(*pts)]
    mb.solid(pts, [[4, 5, 6, 7], [0, 1, 5, 4], [3, 2, 6, 7]], m, cen=cen)


def ngon_pts(cu, cv, r, n, rot=0.0):
    return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cv + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def disc(mb, fr, sc, zc, r, w0, w1, m, n=12):
    ext(mb, fr, [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)],
        w0, w1, m)


def semi(sc, zs, r, n):
    """semicircle points from the left springing over the top to the right springing"""
    return [(sc - r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def round_poly(sc, a, z0, zs, n=8):
    """round-headed opening outline (convex): sill, jambs, semicircular head"""
    return [(sc - a, z0), (sc + a, z0)] + list(reversed(semi(sc, zs, a, n)))


def arch_ring(mb, fr, sc, r_in, r_out, zs, w0, w1, m, n=10, z_jamb0=None):
    A, B = semi(sc, zs, r_in, n), semi(sc, zs, r_out, n)
    for k in range(n):
        seg(mb, fr, A[k], A[k + 1], B[k], B[k + 1], w0, w1, m)
    if z_jamb0 is not None and zs - z_jamb0 > 1e-3:
        box(mb, fr, sc - r_out, sc - r_in, w0, w1, z_jamb0, zs, m)
        box(mb, fr, sc + r_in, sc + r_out, w0, w1, z_jamb0, zs, m)


PANES = []      # (mb, frame, poly, w, material): knifed into the massing wall at the end


def pane(mb, fr, poly_sz, m, w=0.03):
    PANES.append((mb, fr, list(poly_sz), w, m))


def pane_loose(mb, fr, poly_sz, w, m):
    sc_ = sum(a for a, _ in poly_sz) / len(poly_sz)
    zc_ = sum(z for _, z in poly_sz) / len(poly_sz)
    mb.solid([fr.P(a, w, z) for a, z in poly_sz], [list(range(len(poly_sz)))], m, cen=fr.P(sc_, w - 1.0, zc_))


def rect_win(mb, det, fr, sc, width, z0, z1, m=GLASS, frame=0.12, proj=0.1, sill=True, mull=0):
    """punched window: pane on the wall + a frame (det) + a projecting sill; mull = number of vertical mullions"""
    a = width / 2
    pane(det, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], m)
    if frame:
        box(det, fr, sc - a - frame, sc - a, 0.0, proj, z0, z1, TC)
        box(det, fr, sc + a, sc + a + frame, 0.0, proj, z0, z1, TC)
        box(det, fr, sc - a - frame, sc + a + frame, 0.0, proj, z1, z1 + frame, TC)
    if sill:
        box(mb, fr, sc - a - 0.12, sc + a + 0.12, 0.0, 0.16, z0 - 0.12, z0, TC)
    for i in range(1, mull + 1):
        s_ = sc - a + width * i / (mull + 1)
        box(det, fr, s_ - 0.04, s_ + 0.04, 0.0, 0.06, z0, z1, METAL)


def water_table(mb, fr, s0, s1, top_above, proj=0.12, step=4.0, z_top=None, m=TC):
    """base course that follows the lidar ground along the wall (top = ground + top_above, or z_top)"""
    n = max(1, int(math.ceil((s1 - s0) / step)))
    for k in range(n):
        a, b = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
        g = min(grade(*fr.uv(a, 0.4)), grade(*fr.uv(b, 0.4)), grade(*fr.uv(0.5 * (a + b), 0.4)))
        top = z_top if z_top is not None else g + top_above
        if top - g > 0.05:
            ext_wz(mb, fr, [(0.0, g - 0.35), (proj, g - 0.35), (proj, top), (0.0, top + 0.06)], a, b, m)


def flight(mb, fr, s0, s1, w_start, z_top, rise=0.17, tread=0.33, m=TC, label="", clear=0.04, w_max=10.0):
    """steps going down outward (w increasing) from a level z_top that ends at w_start; each riser is put where the
    lidar ground (max across the flight) has dropped `clear` below the tread it leads to. Returns treads, foot w."""
    def gmax(w):
        return max(grade(*fr.uv(s, w)) for s in np.linspace(s0, s1, 9))
    out, z, w = [], z_top, w_start
    while True:
        zt = z - rise
        ahead = [gmax(x) for x in np.arange(w, w_max, 0.1)]
        if not ahead or min(ahead) > zt - clear:
            break
        wr = w
        while gmax(wr) > zt - clear:
            wr += 0.05
        if out:
            out[-1] = (out[-1][0], wr, out[-1][2])
        out.append((wr, wr + tread, zt))
        z, w = zt, wr + tread
    for a, b, top in out:
        box(mb, fr, s0, s1, a, b, min(gmax(a), gmax(b)) - 0.4, top, m)
    foot = out[-1][1] if out else w_start
    last = (out[-1][2] - gmax(foot + 0.1)) if out else 0.0
    print(f"flight {label}: {len(out)} risers below z {z_top:.2f}, foot w {foot:.2f} ground {gmax(foot + 0.1):.2f}, "
          f"last riser {last:.3f}, treads {[round(b - a, 2) for a, b, _ in out]}")
    return out, foot


def even_flight(mb, fr, s0, s1, w_start, z_top, n, tread=0.36, m=TC, label=""):
    """n equal risers going down outward from z_top at w_start to the lidar ground at the foot (compact flight)"""
    foot = w_start + n * tread
    g_foot = max(grade(*fr.uv(s, foot + 0.2)) for s in np.linspace(s0, s1, 9))
    rise = (z_top - g_foot) / (n + 0.0)
    out = []
    for k in range(n - 1):
        a = w_start + k * tread
        top = z_top - rise * (k + 1)
        g = min(grade(*fr.uv(s, a + tread)) for s in np.linspace(s0, s1, 9))
        box(mb, fr, s0, s1, a, a + tread, g - 0.4, top, m)
        out.append((a, a + tread, top))
    print(f"flight {label}: {n} risers of {rise:.3f} below z {z_top:.2f}, foot w {foot:.2f} ground {g_foot:.2f}")
    return out, foot


def handrail(mb, fr, s, pts_wz, m=DARK):
    """rail along a polyline of (w, z) walking-surface points at wall position s (rail 0.9 above), with posts"""
    for (w0, z0), (w1, z1) in zip(pts_wz[:-1], pts_wz[1:]):
        ext_wz(mb, fr, [(w0, z0 + 0.86), (w1, z1 + 0.86), (w1, z1 + 0.92), (w0, z0 + 0.92)], s - 0.025, s + 0.025, m)
    for k, (w, z) in enumerate(pts_wz):
        if k % 2 and k != len(pts_wz) - 1:
            continue
        box(mb, fr, s - 0.03, s + 0.03, w - 0.03, w + 0.03, z - 0.05, z + 0.9, m)


def stair_rail_pts(treads, w_top, z_top):
    return [(w_top, z_top)] + [(a + 0.15, top) for a, b, top in treads]


def coping(mb, poly, ztop, proj=0.08, h=0.28, m=TC):
    """coping band round a CCW plan ring (outside on the right of each edge)"""
    ring = NS["ccw"](poly)
    ztop += 0.03
    for i in range(len(ring)):
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 0.3:
            continue
        fr = Fr(p0, p1)
        box(mb, fr, -proj, fr.L + proj, -0.02, proj, ztop - h, ztop, m)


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


KEYS = ("FACADE_S", "FACADE_E", "FACADE_W", "FACADE_N", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL", "RAIL_DETAIL",
        "SIGN_DETAIL")
COLLS = {k: coll_of(f"{PARENT}_{k}") for k in KEYS}
B = {k: MB() for k in KEYS if k != "SIGN_DETAIL"}
FS, FE, FW, FN, RF = B["FACADE_S"], B["FACADE_E"], B["FACADE_W"], B["FACADE_N"], B["ROOFS"]
WD, TD, RD = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["RAIL_DETAIL"]

# =====================================================================================================================
# FIFTH AVE FRONTISPIECE (S face of M_Front, v -27.8, u -1.1..22.3)
F_W, F_E, F_S = NS["F_W"], NS["F_E"], NS["F_S"]
fF = F("S", F_S)
AC = 10.60                 # axis of the front (attic crown 10.65, facade centre 10.6)
Z_FS = 6.95                # door sills: four risers over the red-brick paving (DEM 6.25 at the face)
Z_SP, R_L = 12.60, 5.50    # lunette springing and radius (top 18.1)
R_A = 6.60                 # archivolt outer radius (inscribed band 5.5..6.6)
# lunette: dark glazing knifed into the wall, radial fan of mullions + two concentric arcs, hub under the aedicule
pane(WD, fF, list(reversed(semi(AC, Z_SP, R_L, 16))), GLASS)
for k in range(1, 12):
    t = math.pi * k / 12
    c_, s_ = math.cos(t), math.sin(t)
    r0, r1 = 1.6, R_L - 0.05
    ext(WD, fF, [(AC - r0 * c_ - 0.06 * s_, Z_SP + r0 * s_ - 0.06 * c_), (AC - r1 * c_ - 0.06 * s_, Z_SP + r1 * s_ - 0.06 * c_),
                 (AC - r1 * c_ + 0.06 * s_, Z_SP + r1 * s_ + 0.06 * c_), (AC - r0 * c_ + 0.06 * s_, Z_SP + r0 * s_ + 0.06 * c_)],
        0.0, 0.1, METAL)
for r in (1.6, 3.0, 4.3):
    A_, B_ = semi(AC, Z_SP, r - 0.06, 16), semi(AC, Z_SP, r + 0.06, 16)
    for k in range(16):
        seg(WD, fF, A_[k], A_[k + 1], B_[k], B_[k + 1], 0.0, 0.1, METAL)
# archivolt (the Isaiah inscription band) + an outer roll, jambs down to the pedestals
arch_ring(FS, fF, AC, R_L, R_A, Z_SP, 0.0, 0.40, TC, n=16, z_jamb0=8.60)
arch_ring(TD, fF, AC, R_A, R_A + 0.35, Z_SP, 0.0, 0.55, TC, n=16)                         # outer roll: relief
for sg_ in (-1, 1):
    box(FS, fF, *sorted((AC + sg_ * R_A, AC + sg_ * (R_A + 0.35))), 0.0, 0.55, 8.60, Z_SP, TC)
box(FS, fF, AC - 0.65, AC + 0.65, 0.0, 0.65, Z_SP + R_A - 0.4, Z_SP + R_A + 1.2, TC)       # keystone cartouche
# pedestal blocks at the arch feet (project 0.9; the steps run between them)
for sgn in (-1, 1):
    s0, s1 = sorted((AC + sgn * (R_L - 0.30), AC + sgn * (R_A + 0.45)))
    g = min(grade(s0, F_S - 0.5), grade(s1, F_S - 0.5))
    box(FS, fF, s0, s1, 0.0, 0.90, g - 0.3, 8.60, TC)
    box(FS, fF, s0 - 0.08, s1 + 0.08, 0.0, 1.00, 8.60, 8.90, TC)                          # cap
# door zone inside the arch: three doors with grille tympana, decorated pilasters, coloured frieze, aedicule
DOORS_F = (AC - 3.70, AC, AC + 3.70)
for dc in DOORS_F:
    a = 1.25
    seg_top = [(dc + a, 10.20), (dc + a * 0.5, 10.75), (dc, 10.90), (dc - a * 0.5, 10.75), (dc - a, 10.20)]
    pane(WD, fF, [(dc - a, Z_FS), (dc + a, Z_FS)] + seg_top, DARK)                      # dark bronze (review)
    box(WD, fF, dc - a, dc + a, 0.0, 0.06, 10.14, 10.24, TC)                                # transom bar
    for i in range(1, 6):                                                                    # tympanum grille bars
        s_ = dc - a + 2 * a * i / 6
        box(WD, fF, s_ - 0.03, s_ + 0.03, 0.0, 0.05, 10.24, 10.85 - 0.5 * abs(s_ - dc) / a * 0.5, METAL)
    box(WD, fF, dc - 0.03, dc + 0.03, 0.0, 0.04, Z_FS, 10.14, TC)                          # meeting stile
for pc in (AC - 5.55, AC - 1.85, AC + 1.85, AC + 5.55):
    box(FS, fF, pc - 0.55, pc + 0.55, 0.0, 0.30, Z_FS, 11.00, TC)
    box(TD, fF, pc - 0.35, pc + 0.35, 0.30, 0.36, Z_FS + 0.6, 10.6, TC)                    # inlaid panel strip
box(FS, fF, AC - R_L, AC + R_L, 0.0, 0.32, 11.00, Z_SP, TC)                                 # coloured-panel frieze
for k in range(9):
    s_ = AC - R_L + 0.35 + k * (2 * R_L - 0.7) / 8
    box(TD, fF, s_ - 0.28, s_ + 0.28, 0.32, 0.38, 11.30, 12.30, TILE)                       # glazed panels in the band
ext(FS, fF, [(AC - 2.10, 11.00), (AC + 2.10, 11.00), (AC + 2.10, 13.10), (AC, 14.70), (AC - 2.10, 13.10)], 0.0, 0.48, TC)
ext(TD, fF, [(AC - 2.35, 13.00), (AC, 14.85), (AC, 15.05), (AC - 2.35, 13.20)], 0.0, 0.56, TC)   # aedicule raking
ext(TD, fF, [(AC + 2.35, 13.00), (AC + 2.35, 13.20), (AC, 15.05), (AC, 14.85)], 0.0, 0.56, TC)
# menorah relief on the aedicule
box(TD, fF, AC - 0.05, AC + 0.05, 0.48, 0.56, 11.55, 13.35, TILE)
box(TD, fF, AC - 0.5, AC + 0.5, 0.48, 0.56, 11.45, 11.6, TILE)
for k in (1, 2, 3):
    for sgn in (-1, 1):
        x_ = AC + sgn * 0.22 * k
        box(TD, fF, x_ - 0.04, x_ + 0.04, 0.48, 0.56, 12.3 - 0.12 * k, 13.35, TILE)
# landing + four risers to the paving (between the pedestals), two handrails
LAND = (AC - R_L + 0.30, AC + R_L - 0.30)
box(FS, fF, LAND[0], LAND[1], 0.0, 0.90, grade(AC, F_S - 0.5) - 0.4, Z_FS, TC)
tr, foot = even_flight(FS, fF, LAND[0], LAND[1], 0.90, Z_FS, 4, label="Fifth Ave portal")
for rs in (AC - 1.85, AC + 1.85):
    handrail(RD, fF, rs, stair_rail_pts(tr, 0.6, Z_FS))
# side bays: plinth, string course, small window with a frame, square medallion, corner strips
for s0, s1 in ((F_W, LAND[0] - 1.45), (LAND[1] + 1.45, F_E)):
    water_table(FS, fF, s0, s1, 0, z_top=7.90, proj=0.15)
for sc in (F_W + 2.6, F_E - 2.6):
    rect_win(FS, WD, fF, sc, 0.80, 8.60, 10.40, frame=0.18, proj=0.14)                      # level with the doors
    box(TD, fF, sc - 0.45, sc + 0.45, 0.0, 0.12, 12.40, 13.30, TC)
    box(TD, fF, sc - 0.25, sc + 0.25, 0.12, 0.18, 12.60, 13.10, TILE)
box(FS, fF, F_W - 0.05, AC - R_A - 0.35, 0.0, 0.18, 11.75, 12.25, TC)                     # string course
box(FS, fF, AC + R_A + 0.35, F_E + 0.05, 0.0, 0.18, 11.75, 12.25, TC)
for s0, s1 in ((F_W - 0.05, F_W + 0.75), (F_E - 0.75, F_E + 0.05)):
    box(FS, fF, s0, s1, 0.0, 0.15, 7.90, 22.40, TC)
# attic: diamond-pattern frieze band and coping following the segmental top (M_FrontAttic)
AT = dict(NS["F_ATTIC"])
_h, _w, _m = AT["zc"] - AT["zs"], (AT["b"] - AT["a"]) / 2, (AT["a"] + AT["b"]) / 2
_R = (_w * _w + _h * _h) / (2 * _h)


def attic_top(u):
    if u <= AT["a"] or u >= AT["b"]:
        return AT["zs"]
    return AT["zs"] + math.sqrt(max(_R * _R - (u - _m) ** 2, 0.0)) - (_R - _h)


us = [F_W - 0.05] + [AT["a"] + (AT["b"] - AT["a"]) * k / 16 for k in range(17)] + [F_E + 0.05]
for u0, u1 in zip(us[:-1], us[1:]):
    t0, t1 = attic_top(u0), attic_top(u1)
    seg(FS, fF, (u0, t0 - 0.30), (u1, t1 - 0.30), (u0, t0 + 0.02), (u1, t1 + 0.02), 0.0, 0.30, TC)      # coping
    seg(FS, fF, (u0, t0 - 2.75), (u1, t1 - 2.75), (u0, t0 - 2.05), (u1, t1 - 2.05), 0.0, 0.20, TC)      # frieze
    um, tm = 0.5 * (u0 + u1), attic_top(0.5 * (u0 + u1))
    ext(TD, fF, [(um - 0.32, tm - 2.40), (um, tm - 2.12), (um + 0.32, tm - 2.40), (um, tm - 2.68)], 0.20, 0.26, TILE)
box(FS, fF, F_W - 0.05, F_E + 0.05, 0.0, 0.22, 21.95, 22.45, TC)                          # band under the attic
SIGN_TEXT = ("(Isaiah 56:7 carved round the great arch of the Fifth Ave front: "
             "MY HOUSE SHALL BE CALLED A HOUSE OF PRAYER FOR ALL PEOPLES)")

# =====================================================================================================================
# SANCTUARY EAST AND WEST FACES (u 25.1 / -4.2): giant arch with three tall round-headed windows, corner piers
S_W, S_E, S_S, S_N = NS["S_W"], NS["S_E"], NS["S_S"], NS["S_N"]
VC = -5.50
SA = NS["S_ARCH"]
_sh, _sw, _sm = SA["zc"] - SA["zs"], (SA["b"] - SA["a"]) / 2, (SA["a"] + SA["b"]) / 2
_sR = (_sw * _sw + _sh * _sh) / (2 * _sh)


def sanct_top(v):
    """top of the E/W segmental arched parapet at v (massing S_ARCH)"""
    if v <= SA["a"] or v >= SA["b"]:
        return SA["zs"]
    return SA["zs"] + math.sqrt(max(_sR * _sR - (v - _sm) ** 2, 0.0)) - (_sR - _sh)


for side, uc, FB in (("E", S_E, FE), ("W", S_W, FW)):
    fr = F(side, uc)
    sc = S(side, VC)
    g0 = grade(uc + (0.6 if side == "E" else -0.6), VC)
    arch_ring(TD, fr, sc, 5.40, 6.20, 17.20, 0.0, 0.32, TC, n=12)          # giant arch: relief (collider budget)
    for sg_ in (-1, 1):
        box(FB, fr, *sorted((sc + sg_ * 5.40, sc + sg_ * 6.20)), 0.0, 0.32, g0 + 1.2, 17.20, TC)
    for k in (-1, 0, 1):
        wc = sc + 2.30 * k
        pane(WD, fr, round_poly(wc, 0.75, 10.20, 19.10, 8), GLASS)
        arch_ring(WD, fr, wc, 0.75, 0.95, 19.10, 0.0, 0.18, TC, n=8, z_jamb0=10.20)
        box(FB, fr, wc - 0.95, wc + 0.95, 0.0, 0.22, 9.90, 10.20, TC)                       # sill
        box(WD, fr, wc - 0.75, wc + 0.75, 0.0, 0.06, 15.40, 15.50, METAL)                   # transom
        box(WD, fr, wc - 0.03, wc + 0.03, 0.0, 0.06, 10.20, 19.10, METAL)                   # mullion
    box(FB, fr, sc - 5.4, sc + 5.4, 0.0, 0.18, 8.60, 9.00, TC)                              # band under the windows
    # corner piers rising above the arched parapet (massing piers to 26.0)
    s_lo, s_hi = sorted((S(side, S_S), S(side, S_N)))
    for p0, p1 in ((s_lo - 0.02, s_lo + 1.60), (s_hi - 1.60, s_hi + 0.02)):
        box(FB, fr, p0, p1, 0.0, 0.30, g0 - 0.3, NS["Z_PIER"] - 0.25, TC)
    water_table(FB, fr, s_lo, s_hi, 1.2, proj=0.14)
    # cornice, coping and modillions following the segmental top (review defect 1); relief only (TRIM_DETAIL)
    vs_ = sorted(set([S_S + NS["PIER"], S_N - NS["PIER"]] + [SA["a"] + (SA["b"] - SA["a"]) * k / 12 for k in range(13)]))
    for v0, v1 in zip(vs_[:-1], vs_[1:]):
        t0, t1 = sanct_top(v0), sanct_top(v1)
        a0, a1 = S(side, v0), S(side, v1)
        seg(TD, fr, (a0, t0 - 0.95), (a1, t1 - 0.95), (a0, t0 + 0.03), (a1, t1 + 0.03), -0.02, 0.42, TC)   # cornice
    nmod = int((S_N - S_S - 2 * NS["PIER"]) / 0.9)
    for k in range(nmod):                                                                     # modillions
        v_ = S_S + NS["PIER"] + 0.45 + 0.9 * k
        t_ = sanct_top(v_)
        box(TD, fr, S(side, v_) - 0.09, S(side, v_) + 0.09, 0.0, 0.30, t_ - 1.20, t_ - 0.95, TC)
for nm in ("M_SanctuaryPierWS", "M_SanctuaryPierWN", "M_SanctuaryPierES", "M_SanctuaryPierEN"):
    coping(RF, VOLS[nm]["poly"], NS["Z_PIER"], proj=0.15, h=0.35)
# the sanctuary's south face either side of the front (corner towers) + its cornice
fSS = F("S", S_S)
for s0, s1 in ((S_W - 0.45, F_W), (F_E, S_E + 0.45)):
    box(FS, fSS, s0, s1, -0.02, 0.50, 23.60, 24.30, TC)
    water_table(FS, fSS, max(s0, S_W), min(s1, S_E), 1.2, proj=0.14)

# =====================================================================================================================
# DOME: terra-cotta ribs on the four green-tile faces (4 per face + the hips), crown drum pilasters
dv = VOLS["M_Dome"]
outer, inner, prof = NS["ccw"](dv["outer"]), NS["ccw"](dv["inner"]), dv["profile"]
rings = [(NS["lerp_rect"](outer, inner, t), z) for t, z in prof]


def rib_strip(mb, pts, hgt=0.14, m=TC):
    """raised strip over the dome surface; pts = [(u, v, z, t, o, d0, d1)]: the strip runs from (u, v) + d0 t to
    (u, v) + d1 t on the face (t along the ring edge) and is lifted by o (unit outward surface normal) x hgt"""
    for p, q in zip(pts[:-1], pts[1:]):
        P_ = []
        for (u, v, z, t, o, d0, d1) in (p, q):
            for d in (d0, d1):
                for h in (0.0, hgt):
                    P_.append((*W(u + d * t[0] + o[0] * h, v + d * t[1] + o[1] * h), z + o[2] * h - 0.02))
        # order per end: (d0,0) (d0,h) (d1,0) (d1,h)
        mb.solid(P_, [[1, 3, 7, 5], [0, 1, 5, 4], [2, 3, 7, 6]], m, cen=[sum(c) / 8 for c in zip(*P_)])


K0 = 1 if prof[0][0] == prof[1][0] else 0          # skip the vertical foot band behind the arched parapets
for e in range(4):
    strips = {"h0": [], "h1": [], "f1": [], "f2": []}
    for k in range(K0, len(rings)):
        rg, z = rings[k]
        a, b = rg[e], rg[(e + 1) % 4]
        tu, tv = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tu, tv)
        t = (tu / ln, tv / ln)
        n = (t[1], -t[0])                           # CCW ring: outward on the right
        k0, k1 = max(k - 1, K0), min(k + 1, len(rings) - 1)
        ra, rb = rings[k0][0][e], rings[k1][0][e]
        dr = abs((rb[0] - ra[0]) * n[0] + (rb[1] - ra[1]) * n[1])     # inward run between the rings
        dz = rings[k1][1] - rings[k0][1]
        ln2 = math.hypot(dr, dz)
        o = (n[0] * dz / ln2, n[1] * dz / ln2, dr / ln2)
        hh = 0.65 + (0.30 - 0.65) * prof[k][0]      # hip half-width: 0.65 at the foot -> 0.30 at the crown
        strips["h0"].append((a[0], a[1], z, t, o, -0.06, hh))              # this face's half of the start hip
        strips["h1"].append((a[0], a[1], z, t, o, ln - hh, ln + 0.06))     # ... and of the end hip
        for key, f in (("f1", 1 / 3), ("f2", 2 / 3)):
            strips[key].append((a[0], a[1], z, t, o, f * ln - 0.35, f * ln + 0.35))
    for pts in strips.values():
        rib_strip(RF, pts)
cr = NS["CROWN"]
for side, c in (("S", cr[2]), ("N", cr[3]), ("E", cr[1]), ("W", cr[0])):
    fr = F(side, c)
    lo, hi = sorted((S(side, cr[0] if side in "SN" else cr[2]), S(side, cr[1] if side in "SN" else cr[3])))
    for k in range(7):
        s_ = lo + (hi - lo) * k / 6
        box(TD, fr, s_ - 0.25, s_ + 0.25, 0.0, 0.18, 31.50, 34.00, TC)
    box(TD, fr, lo - 0.2, hi + 0.2, 0.0, 0.25, 33.70, 34.05, TC)

# =====================================================================================================================
# 1938 SCHOOL WING, DEVONSHIRE ST ENTRANCE (west face of M_WestWing, u -28.2..-28.27, v 21.86..43.41)
WEST = NS["WEST"]
fWW = Fr((-28.20, 43.41), (-28.27, 21.86))            # s = 43.41 - v, outside = -u
VW = 30.75                                            # entrance axis = the raised block's centre (DEM stair bump)
sW = 43.41 - VW
Z_WS = 4.45                                           # door sills on the landing (seven risers from the walk)
Z_WSP = 9.60                                          # springing of the glazed arched heads (crown 10.55; review)
for k in (-1, 0, 1):
    dc = sW + 3.40 * k
    pane(WD, fWW, [(dc - 0.95, Z_WS), (dc + 0.95, Z_WS), (dc + 0.95, 7.05), (dc - 0.95, 7.05)], OAK)
    pane(WD, fWW, [(dc - 0.95, 7.15), (dc + 0.95, 7.15)] + list(reversed(semi(dc, Z_WSP, 0.95, 8))), GLASS)
    box(WD, fWW, dc - 0.95, dc + 0.95, 0.0, 0.06, 7.05, 7.15, OAK)                       # door head
    box(WD, fWW, dc - 0.03, dc + 0.03, 0.0, 0.05, Z_WS, 7.05, METAL)
    for i in (-1, 0, 1):
        box(WD, fWW, dc + 0.45 * i - 0.025, dc + 0.45 * i + 0.025, 0.0, 0.05, 7.15,
            Z_WSP + math.sqrt(0.95 ** 2 - (0.45 * i) ** 2) - 0.03, METAL)
    for zb in (8.30, Z_WSP):                                                             # glazing bars
        box(WD, fWW, dc - 0.95, dc + 0.95, 0.0, 0.05, zb - 0.03, zb + 0.03, METAL)
    arch_ring(FW, fWW, dc, 0.95, 1.20, Z_WSP, 0.0, 0.25, BRICK, n=8, z_jamb0=Z_WS)      # stepped brick reveals
    arch_ring(FW, fWW, dc, 1.20, 1.45, Z_WSP, 0.0, 0.45, BRICK, n=8, z_jamb0=Z_WS)
    if k:
        disc(TD, fWW, dc, 14.30, 0.38, 0.0, 0.10, TC)                                    # roundels over the outer arches
for k in (-1, 1):
    sc = sW + 8.10 * k
    pane(WD, fWW, [(sc - 0.28, 5.00), (sc + 0.28, 5.00), (sc + 0.28, 11.60), (sc - 0.28, 11.60)], GLASS)
    for z_ in np.arange(5.6, 11.6, 0.6):
        box(WD, fWW, sc - 0.28, sc + 0.28, 0.0, 0.05, z_ - 0.03, z_ + 0.03, METAL)
    box(FW, fWW, sc - 0.45, sc + 0.45, 0.0, 0.14, 4.85, 5.00, TC)
water_table(FW, fWW, 0.0, fWW.L, 0, z_top=4.30, proj=0.10)
box(FW, fWW, sW - 6.6, sW + 6.6, 0.0, 0.12, 12.90, 13.20, TC)                           # band under the raised parapet
# landing + flight + cheek walls + four rails
LW = (sW - 6.0, sW + 6.0)
box(FW, fWW, LW[0], LW[1], 0.0, 2.0, grade(-29.5, VW) - 0.4, Z_WS, TC)
trW, footW = flight(FW, fWW, LW[0], LW[1], 2.0, Z_WS, rise=0.17, label="Devonshire entrance")
for s0, s1 in ((LW[0] - 0.45, LW[0]), (LW[1], LW[1] + 0.45)):
    gl = grade(*fWW.uv(0.5 * (s0 + s1), footW))
    ext_wz(FW, fWW, [(0.0, gl - 0.5), (footW, gl - 0.5), (footW, gl + 0.55), (2.0, Z_WS + 0.55), (0.0, Z_WS + 0.55)],
           s0, s1, TC)
for rs in (sW - 1.70, sW + 1.70, LW[0] + 0.25, LW[1] - 0.25):
    handrail(RD, fWW, rs, stair_rail_pts(trW, 1.4, Z_WS))
# basement windows north of the steps (north segment of the west face) and the other west wing faces
fWN = Fr((-27.61, 50.70), (-27.57, 43.41))
for sc in (1.6, 4.2):
    rect_win(FW, WD, fWN, sc, 1.0, 3.25, 3.95, frame=0.08, proj=0.08)
box(FW, fWN, 0.0, fWN.L, 0.0, 0.10, 4.10, 4.35, TC)
fWS = Fr((-27.53, 21.85), (-27.26, 11.30))
water_table(FW, fWS, 0.0, fWS.L, 0, z_top=4.30, proj=0.10)
for sc in (2.6, 5.3, 8.0):
    rect_win(FW, WD, fWS, sc, 1.5, 5.4, 7.9, mull=1)
    rect_win(FW, WD, fWS, sc, 1.5, 9.0, 11.6, mull=1)
# south face of the west wing on the garden (v 11.3) and north face on the lot (v 50.7)
fWg = F("S", 11.30)
water_table(FS, fWg, -27.26, -4.20, 0, z_top=4.60, proj=0.10)
for k in range(6):
    sc = -24.6 + 3.4 * k
    rect_win(FS, WD, fWg, sc, 1.6, 5.6, 8.0, mull=1)
    rect_win(FS, WD, fWg, sc, 1.6, 9.2, 11.8, mull=1)
fWl = F("N", 50.70)                                    # s = -u
box(FN, fWl, -1.30, 27.61, 0.0, 0.10, 4.10, 4.35, TC)
for k in range(7):
    sc = S("N", -25.0 + 3.5 * k)
    rect_win(FN, WD, fWl, sc, 1.5, 5.2, 7.7, mull=1)
    rect_win(FN, WD, fWl, sc, 1.5, 9.0, 11.6, mull=1)
    if grade(-25.0 + 3.5 * k, 51.3) < 2.95:
        rect_win(FN, WD, fWl, sc, 1.1, 3.1, 3.8, frame=0.0, sill=False)

# =====================================================================================================================
# HALL PAVILION ON THE FIFTH AVE LAWN (S face of M_Hall, v 6.2, u 28..39.15): perforated block screen over a
# three-bay entrance (red side doors, glazed centre), flush piers
fH = F("S", 6.20)
Z_HS = grade(33.5, 5.6) + 0.05
pane(WD, fH, [(28.45, 11.70), (38.70, 11.70), (38.70, 16.10), (28.45, 16.10)], GLASS)
for i in range(11):
    for j in range(7):
        s_ = 28.75 + i * 0.97
        z_ = 11.95 + j * 0.62
        box(TD, fH, s_ - 0.36, s_ + 0.36, 0.0, 0.26, z_ - 0.20, z_ + 0.20, TC)
box(FS, fH, 28.0, 39.15, 0.0, 0.30, 11.10, 11.70, TC)                                      # lintel beam
for p0, p1 in ((28.0, 28.6), (31.55, 32.25), (34.90, 35.60), (38.55, 39.15)):
    box(FS, fH, p0, p1, 0.0, 0.30, Z_HS - 0.3, 11.10, TC)
pane(WD, fH, [(32.55, Z_HS), (34.60, Z_HS), (34.60, 9.30), (32.55, 9.30)], GLASS)
pane(WD, fH, [(32.55, 9.50), (34.60, 9.50), (34.60, 10.80), (32.55, 10.80)], GLASS)
for d0, d1 in ((29.20, 31.00), (36.15, 37.95)):
    pane(WD, fH, [(d0, Z_HS), (d1, Z_HS), (d1, 8.90), (d0, 8.90)], OAK)
box(FS, fH, 28.6, 38.55, 0.0, 0.6, Z_HS - 0.4, Z_HS, TC)                                    # entrance landing
# hall link (u 24.6..28) and east wing south faces on the lawn (v 12.45): two rows of square windows
fE1 = F("S", 12.45)
for u0, u1, top in ((43.0, 59.3, 14.8), (59.3, 64.2, 14.45), (64.2, 74.1, 12.05)):
    water_table(FS, fE1, u0, u1, 0.9, proj=0.10)
    n = max(1, int((u1 - u0) / 3.6))
    for k in range(n):
        sc = u0 + (u1 - u0) * (k + 0.5) / n
        rect_win(FS, WD, fE1, sc, 1.5, 7.0, 9.4)
        if top > 12.5:
            rect_win(FS, WD, fE1, sc, 1.4, 10.4, 11.8, frame=0.2, proj=0.16)
fE1b = F("S", 12.45)
rect_win(FS, WD, fE1b, 41.0, 1.6, 7.0, 9.4)

# =====================================================================================================================
# MOREWOOD AVE PORTICO (east face; wall at u 73.92, slab M_EastPortico to u 75.77, v 18.4..36.0)
fP = F("E", 73.92)
Z_PS = grade(74.8, 27.2) + 0.15
PIERS = [18.70 + k * (35.70 - 18.70) / 7 for k in range(8)]
for vc in PIERS:
    box(FE, F("E", 73.92), vc - 0.24, vc + 0.24, 1.10, 1.58, Z_PS - 0.4, 11.72, TC)
box(FE, fP, 18.40, 36.0, 0.0, 1.85, Z_PS - 0.45, Z_PS, TC)                                   # porch floor
for k in range(7):
    v0, v1 = PIERS[k], PIERS[k + 1]
    vc = 0.5 * (v0 + v1)
    if k in (2, 3, 4):
        pane(WD, fP, [(vc - 0.85, Z_PS), (vc + 0.85, Z_PS), (vc + 0.85, Z_PS + 2.5), (vc - 0.85, Z_PS + 2.5)], OAK)
        pane(WD, fP, [(vc - 0.85, Z_PS + 2.8), (vc + 0.85, Z_PS + 2.8), (vc + 0.85, Z_PS + 4.1), (vc - 0.85, Z_PS + 4.1)], GLASS)
    else:
        pane(WD, fP, [(vc - 0.55, Z_PS + 2.8), (vc + 0.55, Z_PS + 2.8), (vc + 0.55, Z_PS + 4.1), (vc - 0.55, Z_PS + 4.1)], GLASS)
box(FE, fP, 18.40, 36.0, 1.85, 1.90, 11.70, 12.85, TC)                                       # fascia lip

# =====================================================================================================================
# NORTH SIDE: the three-storey north block on the lot (M_North, v 51, u 28..53.8), east wing N face (v 42.1)
fNb = F("N", 51.0)
for u0_, u1_ in ((53.8, 45.8), (43.8, 28.0)):                 # leave the service door (u 43.9..45.7) clear
    water_table(FN, fNb, S("N", u0_), S("N", u1_), 0.6, proj=0.10)
for k in range(8):
    uc = 29.8 + 3.0 * k
    if k == 5:
        pane(WD, fNb, [(S("N", uc) - 0.9, grade(uc, 51.6) + 0.05), (S("N", uc) + 0.9, grade(uc, 51.6) + 0.05),
                       (S("N", uc) + 0.9, grade(uc, 51.6) + 2.4), (S("N", uc) - 0.9, grade(uc, 51.6) + 2.4)], OAK)
    else:
        rect_win(FN, WD, fNb, S("N", uc), 1.2, 6.3, 7.8)
    rect_win(FN, WD, fNb, S("N", uc), 1.2, 9.2, 10.7)
    rect_win(FN, WD, fNb, S("N", uc), 1.2, 12.1, 13.6)
fNe = F("N", 42.10)
for uc in (56.5, 62.0, 67.0, 71.0):
    rect_win(FN, WD, fNe, S("N", uc), 1.2, 7.0, 8.6)
    rect_win(FN, WD, fNe, S("N", uc), 1.2, 9.6, 11.0)
# chapel: cornice, pilaster strips, chamfer read; porch entrance doors under the porte-cochere, brick piers
CH = (12.75, 32.60, 55.80, 67.30)
for side, c, lo, hi in (("N", CH[3], -CH[1], -CH[0]), ("E", CH[1], CH[2], CH[3]), ("W", CH[0], -CH[3], -CH[2])):
    fr = F(side, c)
    box(FN, fr, lo - 0.3, hi + 0.3, -0.02, 0.30, 12.95, 13.45, TC)
    for k in range(5):
        s_ = lo + (hi - lo) * k / 4
        box(FN, fr, s_ - 0.35, s_ + 0.35, 0.0, 0.14, grade(*fr.uv(s_, 0.5)) - 0.3, 12.95, BRICK)
    water_table(FN, fr, lo, hi, 0.7, proj=0.10)
fCP = F("N", 69.30)
Z_CS = grade(22.0, 69.8) + 0.12
pane(WD, fCP, [(S("N", 23.1), Z_CS), (S("N", 20.9), Z_CS), (S("N", 20.9), Z_CS + 2.6), (S("N", 23.1), Z_CS + 2.6)], GLASS)
pane(WD, fCP, [(S("N", 23.1), Z_CS + 2.8), (S("N", 20.9), Z_CS + 2.8), (S("N", 20.9), Z_CS + 3.6), (S("N", 23.1), Z_CS + 3.6)], GLASS)
box(FN, fCP, S("N", 23.6), S("N", 20.4), 0.0, 2.9, Z_CS - 0.4, Z_CS, TC)                   # entrance slab
for u0, u1 in ((18.55, 19.65), (24.35, 25.45)):
    box(FN, F("N", 69.30), S("N", u1), S("N", u0), 1.6, 3.0, grade(0.5 * (u0 + u1), 71.6) - 0.3, 8.86, BRICK)
box(FN, F("N", 72.30), S("N", 25.55), S("N", 18.45), -0.02, 0.10, 8.55, 9.40, TC)          # canopy fascia band
box(FN, F("N", 69.30), S("N", 28.2), S("N", 18.0), -0.02, 0.15, 12.60, 13.00, TC)          # porch cornice
# chapel vault ribs (green tile, cream ribs)
for nm in ("M_ChapelVaultW", "M_ChapelVaultE"):
    av = VOLS[nm]
    a, b, zs, zc = av["a"], av["b"], av["zs"], av["zc"]
    h, w_ = zc - zs, (b - a) / 2
    R = (w_ * w_ + h * h) / (2 * h)
    for vr in np.linspace(56.3, 66.8, 8):
        fr = F("N", vr)
        pts = []
        for k in range(9):
            u_ = a + (b - a) * k / 8
            pts.append((S("N", u_), zs + math.sqrt(max(R * R - (u_ - (a + b) / 2) ** 2, 0)) - (R - h)))
        for (s0, z0), (s1, z1) in zip(pts[:-1], pts[1:]):
            seg(RF, fr, (s0, z0 - 0.02), (s1, z1 - 0.02), (s0, z0 + 0.10), (s1, z1 + 0.10), -0.12, 0.12, TC)

# =====================================================================================================================
# COPINGS on the flat roofs, chimney cap, hall skylight glazing bars, rooftop-unit louvres
for nm in ("M_WestStrip", "M_WestUpper", "M_Middle", "M_RearOrgan", "M_RearUpper", "M_RearEast", "M_StairTower",
           "M_HallLink", "M_Hall", "M_HallN", "M_HallTower", "M_E1", "M_E1b", "M_EastWing", "M_EastWing2",
           "M_EastWing3", "M_EastWing3N", "M_EastWing3S", "M_North", "M_Neck", "M_ChapelPorch", "M_MidRaised",
           "M_HallRidge"):
    vol = VOLS[nm]
    coping(RF, vol["poly"], vol["top"])
coping(RF, WEST, 15.10)
ch = VOLS["M_Chimney"]
coping(RF, ch["poly"], ch["top"], proj=0.15, h=0.45)
sk = VOLS["M_HallSkylight"]                                 # glazing bars over the hipped skylight
for vline in np.linspace(20.4, 34.5, 12):
    fr = F("N", vline)
    prof_ = [(30.2, 16.75), (32.8, 18.30), (34.2, 18.30), (36.8, 16.75)]
    for (u0, z0), (u1, z1) in zip(prof_[:-1], prof_[1:]):
        seg(RF, fr, (S("N", u0), z0 - 0.01), (S("N", u1), z1 - 0.01), (S("N", u0), z0 + 0.07), (S("N", u1), z1 + 0.07),
            -0.04, 0.04, METAL)

# =====================================================================================================================
# knife the panes into the massing walls (as first_baptist_church)
def _in_poly(p, poly):
    x, y = p
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def knife_panes():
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
        nw = Vector((*[a - b for a, b in zip(W(*fr.n), W(0, 0))], 0.0)).normalized()
        e1 = Vector((*[a - b for a, b in zip(W(*fr.d), W(0, 0))], 0.0)).normalized()
        P = [Vector(fr.P(a, 0.0, z)) for a, z in poly]
        p2 = [(a, z) for a, z in poly]
        pb = (min(a for a, _ in p2), max(a for a, _ in p2), min(z for _, z in p2), max(z for _, z in p2))
        o0 = Vector(fr.P(0.0, 0.0, 0.0))
        hits = []
        for on, bm in bms.items():
            for f in bm.faces:
                if f.normal.dot(nw) < 0.9995 or abs(nw.dot(f.verts[0].co - P[0])) > 0.06:
                    continue
                f2 = [((v.co - o0).dot(e1), v.co.z) for v in f.verts]
                if (max(a for a, _ in f2) <= pb[0] + 1e-3 or min(a for a, _ in f2) >= pb[1] - 1e-3
                        or max(z for _, z in f2) <= pb[2] + 1e-3 or min(z for _, z in f2) >= pb[3] - 1e-3):
                    continue
                inside = all(_in_poly(q, f2) for q in p2) and not any(_in_poly(q, p2) for q in f2)
                hits.append((on, f, inside))
        if len(hits) == 1 and hits[0][2]:
            f = hits[0][1]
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
        flat = [p for L_ in loops for p in L_]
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
    pane_loose(mb_, fr_, poly_, max(w_, 0.05), m_)

# ================================================================ build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "RAIL_DETAIL", "ROOFS"}   # ROOFS = ribs, copings, glazing bars: relief only
                                                                  # (the massing roofs collide; collider headroom)
for k, mb in B.items():
    mb.mesh(f"{PARENT}_{k}", COLLS[k])
for k in DETAIL | {"SIGN_DETAIL"}:
    COLLS[k]["cm_collide"] = 0

# SIGN_1: the archivolt inscription (curved; a note panel, not drawn) on the arch crown, flush with the archivolt
sg = MB()
box(sg, fF, AC - 1.90, AC - 1.10, 0.400, 0.405, 18.21, 18.71, TC)    # radial centre of the band (r 5.5..6.6) at s AC-1.5
ob = sg.mesh("SIGN_1", COLLS["SIGN_DETAIL"])
ob["text"] = SIGN_TEXT
ob["cm_collide"] = 0

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print(f"facades: model triangles {tris}")
bpy.ops.wm.save_mainfile()

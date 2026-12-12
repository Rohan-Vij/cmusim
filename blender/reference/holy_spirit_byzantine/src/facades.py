"""Holy Spirit Byzantine Catholic Church PASS 2: facades + roofs. Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/holy_spirit_byzantine.blend \
        --python blender/reference/holy_spirit_byzantine/src/facades.py

1. re-runs massing.py in-process (no save) so the massing is always fresh; rebuilds the six onion domes at 16 sides
   (same lathe profile and lidar tops) and recolours the rectory roof to the grey roof material (keeps the model at 8
   materials). Export pass: the west gable stays brick (the stone recolour is gone), the rectory skirt is massing,
2. rebuilds HOLY_SPIRIT_BYZANTINE_FACADE_{W,S,N,E,RECTORY}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _CROSS_DETAIL,
   _RAIL_DETAIL; window panes are knifed into the massing face they lie on (no glass laid over a wall),
3. box UVs (1 unit = 1 m), saves.

Plan frame from massing.py (TH = 35.2 deg): u runs along the nave from the mosaic (west) front to the east end, v runs
along the transept from the Fifth Ave (south) entrance to the north (parking) entrance. Every wall is a frame whose
s coordinate IS the plan coordinate along the wall (u for walls at v = c, v for walls at u = c), w points out of the
wall, z up.

Survey (Google Street View Sep 2026 from Fifth Ave at three points and Sep 2022 from the Fifth / Clyde corner;
reference only, nothing saved or traced):
  Nave sides: tan brick; a corbel-table frieze of small round arches on stone corbels under the eave; limestone
  pilasters at the corners and at the middle bay division, dark downpipes at the other two. South side west of the
  transept: a wide blank west bay, then three bays with one tall round-headed stained-glass window each (lead grid,
  one central bar), a limestone apron panel under each window, a stone base course.
  West (mosaic) front: the gable is faced in light stone; three round-headed arches hold the Venetian-glass mosaic
  triptych (the centre one wider and taller, starting over the door canopy; the side ones down to the landing); a flat
  stone canopy with five small relief crosses over the wooden doors; three-bar cross on the apex. Wide steps down to a
  brick plaza with globe lamps.
  South transept front (Fifth Ave): stone corner pilasters and rake coping; a tall round-headed window (white
  mullions, 4 lights) over the entrance block; a big blind round arch either side outlined in brick; the entrance
  block ("tray") in light stone with five relief crosses on its fascia and three aluminium onion domes with three-bar
  crosses; wooden double doors; about eight steps to the lawn walk and an aluminium-railed ramp to the east.
  Rectory: two storeys of tan brick, regular rectangular windows in two rows, a wide pale fascia at the roof.
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector, geometry

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/holy_spirit_byzantine/src"
PARENT = "HOLY_SPIRIT_BYZANTINE"

# ---- fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
NAVE, TRANS, RIDGE, SLOPE = NS["NAVE"], NS["TRANS"], NS["RIDGE"], NS["SLOPE"]
NAVE_EAVE, TRANS_EAVE, TRAY_TOP = NS["NAVE_EAVE"], NS["TRANS_EAVE"], NS["TRAY_TOP"]
S_PORCH, N_PORCH, DOMES_S, DOMES_N = NS["S_PORCH"], NS["N_PORCH"], NS["DOMES_S"], NS["DOMES_N"]
W_LANDING, W_CANOPY, SAC_S, SAC_N = NS["W_LANDING"], NS["W_CANOPY"], NS["SAC_S"], NS["SAC_N"]
CHIMNEY, RECTORY, RECT_RING_XY, RECT_CHIMNEY_XY = NS["CHIMNEY"], NS["RECTORY"], NS["RECT_RING_XY"], NS["RECT_CHIMNEY_XY"]
pq_to_uv = NS["pq_to_uv"]
MCOLL = NS["coll"]
dem = NS["dem"]
DZ = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])


def W(u, v):
    return (u * C_ - v * S_, u * S_ + v * C_)


def grade(u, v):
    """bilinear lidar ground (REF_terrain source) at plan point (u, v)"""
    x, y = W(u, v)
    fi = min(max((x - dem["x0"]) / dem["cell"], 0.0), dem["nx"] - 1.001)
    fj = min(max((y - dem["y0"]) / dem["cell"], 0.0), dem["ny"] - 1.001)
    i0, j0 = int(math.floor(fi)), int(math.floor(fj))
    a, b = fi - i0, fj - j0
    return float(DZ[j0, i0] * (1 - a) * (1 - b) + DZ[j0, i0 + 1] * a * (1 - b) + DZ[j0 + 1, i0] * (1 - a) * b
                 + DZ[j0 + 1, i0 + 1] * a * b)


# ------------------------------------------------------------------ materials (8 in all: the pack's mesh budget)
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


BRICK, LIME, SHINGLE, SILVER = "MAT_BuffBrick", "MAT_Limestone", "MAT_RoofShingleGrey", "MAT_DomeSilver"
GLASS, IRON, OAK, MOSAIC = "MAT_StainedGlass", "MAT_IronBlack", "MAT_DoorOak", "MAT_Mosaic"
mat(GLASS, (0.06, 0.08, 0.12), 0.08, 0.2, cull=False)   # stained / leaded glass: dark blue-grey from outside
mat(IRON, (0.06, 0.06, 0.06), 0.5, 0.6)                 # lead bars, downpipes, relief crosses, lamp posts
mat(OAK, (0.42, 0.27, 0.14), 0.6)                       # wooden doors (same name / value as st_paul, first_baptist)
mat(MOSAIC, (0.80, 0.60, 0.26), 0.35, 0.2)              # Venetian-glass mosaic triptych: deep gold ground (review)


# ------------------------------------------------------------------ massing touch-ups (no shape change)
def _swap_slot(ob, old, new):
    me = ob.data
    for i, m in enumerate(me.materials):
        if m is not None and m.name == old:
            me.materials[i] = bpy.data.materials[new]


def _recolour(ob, normal_uv, new, tol=0.995):
    """faces of a massing object whose outward normal is normal_uv (plan frame) get material `new`"""
    me = ob.data
    names = [m.name for m in me.materials]
    if new not in names:
        me.materials.append(bpy.data.materials[new])
        names.append(new)
    nx, ny = W(*normal_uv)
    for p in me.polygons:
        if p.normal.x * nx + p.normal.y * ny > tol:
            p.material_index = names.index(new)


for _n in ("M_Rectory", "M_RectoryLink"):
    _swap_slot(bpy.data.objects[_n], "MAT_RoofMembraneDark", SHINGLE)
# smoother onion domes (16 sides; same lathe profile, centres and lidar tops as the massing)
for o in [o for o in MCOLL.objects if o.name.startswith("M_Dome_")]:
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me.users == 0:
        bpy.data.meshes.remove(me)
for tag, domes in (("S", DOMES_S), ("N", DOMES_N)):
    for k, (cu, cv, r, top) in enumerate(domes, 1):
        NS["onion"](f"M_Dome_{tag}{k}", cu, cv, r, TRAY_TOP - 0.05, top, n=16)
for o in MCOLL.objects:
    o["cm_massing"] = 1


# ------------------------------------------------------------------ geometry builder (as first_baptist_church)
class Fr:
    """wall frame: origin (u, v), unit direction d along the wall, outward normal n"""

    def __init__(s, p0, p1=None, d=None, n=None):
        if d is None:
            du, dv = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(du, dv)
            d = (du / L, dv / L)
            s.L = L
        s.o, s.d = p0, d
        s.n = n if n is not None else (d[1], -d[0])

    def uv(s, ss, w):
        return (s.o[0] + ss * s.d[0] + w * s.n[0], s.o[1] + ss * s.d[1] + w * s.n[1])

    def P(s, ss, w, z):
        return (*W(*s.uv(ss, w)), z)


def FV(c, sign):
    """wall at v = c facing sign * v; s = u"""
    return Fr((0.0, c), d=(1.0, 0.0), n=(0.0, float(sign)))


def FU(c, sign):
    """wall at u = c facing sign * u; s = v"""
    return Fr((c, 0.0), d=(0.0, 1.0), n=(float(sign), 0.0))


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


def ext(mb, fr, poly_sz, w0, w1, m):
    """convex polygon in (s, z) extruded from w0 to w1"""
    pts = [fr.P(a, w0, z) for a, z in poly_sz] + [fr.P(a, w1, z) for a, z in poly_sz]
    mb.solid(pts, prism_faces(len(poly_sz)), m)


def ext_wz(mb, fr, poly_wz, s0, s1, m):
    """convex polygon in (w, z) extruded along the wall from s0 to s1"""
    pts = [fr.P(s0, w, z) for w, z in poly_wz] + [fr.P(s1, w, z) for w, z in poly_wz]
    mb.solid(pts, prism_faces(len(poly_wz)), m)


def box(mb, fr, s0, s1, w0, w1, z0, z1, m):
    s0, s1 = min(s0, s1), max(s0, s1)
    if s1 - s0 > 1e-4 and w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
        ext(mb, fr, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], w0, w1, m)


def plan_box(mb, u0, u1, v0, v1, z0, z1, m):
    box(mb, FV(0.0, -1), u0, u1, -v1, -v0, z0, z1, m)


def seg(mb, fr, a0, a1, b0, b1, w0, w1, m):
    """one segment of a moulding between inner points a0-a1 and outer points b0-b1: front, inner and outer faces"""
    pts = [fr.P(p[0], w0, p[1]) for p in (a0, a1, b1, b0)] + [fr.P(p[0], w1, p[1]) for p in (a0, a1, b1, b0)]
    cen = [sum(c) / 8 for c in zip(*pts)]
    mb.solid(pts, [[4, 5, 6, 7], [0, 1, 5, 4], [3, 2, 6, 7]], m, cen=cen)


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


def rarch(sc, a, zs, n):
    """round (semicircular) arch head from (sc - a, zs) over (sc, zs + a) to (sc + a, zs): 2n + 1 points"""
    return [(sc - a * math.cos(math.pi * k / (2 * n)), zs + a * math.sin(math.pi * k / (2 * n))) for k in range(2 * n + 1)]


def arch_poly(sc, a, z0, zs, n):
    """closed convex outline: sill line + jambs + round head"""
    return [(sc - a, z0), (sc + a, z0)] + list(reversed(rarch(sc, a, zs, n)))


def ring(mb, fr, sc, a_in, a_out, zs, w0, w1, m, n=8, z_jamb0=None):
    """round arch moulding between radii a_in and a_out (+ jambs down to z_jamb0)"""
    A, B = rarch(sc, a_in, zs, n), rarch(sc, a_out, zs, n)
    for k in range(len(A) - 1):
        seg(mb, fr, A[k], A[k + 1], B[k], B[k + 1], w0, w1, m)
    if z_jamb0 is not None:
        box(mb, fr, sc - a_out, sc - a_in, w0, w1, z_jamb0, zs, m)
        box(mb, fr, sc + a_in, sc + a_out, w0, w1, z_jamb0, zs, m)


def arch_fill_to(mb, fr, sc, a, zs, top, w0, w1, m, n=8):
    """solid spandrel between a round arch and the line z = top(s) (per arch segment a convex quad)"""
    pts = rarch(sc, a, zs, n)
    for k in range(len(pts) - 1):
        (s0, z0), (s1, z1) = pts[k], pts[k + 1]
        seg(mb, fr, (s0, z0), (s1, z1), (s0, top(s0)), (s1, top(s1)), w0, w1, m)


PANES = []      # (mb, frame, poly, material): knifed into the massing wall at the end (knife_panes)


def pane(mb, fr, poly_sz, m):
    PANES.append((mb, fr, list(poly_sz), m))


def pane_loose(mb, fr, poly_sz, w, m):
    """single front-facing polygon at w, facing +w"""
    sc_ = sum(a for a, _ in poly_sz) / len(poly_sz)
    zc_ = sum(z for _, z in poly_sz) / len(poly_sz)
    mb.solid([fr.P(a, w, z) for a, z in poly_sz], [list(range(len(poly_sz)))], m, cen=fr.P(sc_, w - 1.0, zc_))


def three_bar_cross(mb, cu, cv, z0, h, along, m=SILVER, t=None):
    """Byzantine (three-bar) cross standing at (cu, cv) from z0, height h; the bars run along `along` ('u' or 'v'):
    a short titulus at 0.87 h, the main bar at 0.68 h, the slanted foot bar at 0.22 h (raised on the viewer's left)."""
    t = t or max(0.03, 0.035 * h)
    fr = Fr((cu, cv), d=(1.0, 0.0) if along == "u" else (0.0, 1.0))
    box(mb, fr, -t, t, -t, t, z0, z0 + h, m)
    for zb, half in ((0.87 * h, 0.15 * h), (0.68 * h, 0.27 * h)):
        box(mb, fr, -half, half, -t, t, z0 + zb - t, z0 + zb + t, m)
    zf, half, k = z0 + 0.22 * h, 0.17 * h, 0.35
    ext(mb, fr, [(-half, zf - t - k * half), (half, zf - t + k * half), (half, zf + t + k * half),
                 (-half, zf + t - k * half)], -t, t, m)
    for sd in (-1, 1):                                       # little ball finials on the bar ends
        box(mb, fr, sd * 0.27 * h - t * 1.6 * sd, sd * 0.27 * h + t * 0.6 * sd, -t * 1.3, t * 1.3,
            z0 + 0.68 * h - t * 1.3, z0 + 0.68 * h + t * 1.3, m)


def relief_cross(mb, fr, sc, zc, h, w0, m=IRON):
    """small Greek cross in relief on a fascia (the canopy and the trays)"""
    t = h * 0.14
    box(mb, fr, sc - t, sc + t, w0, w0 + 0.03, zc - h / 2, zc + h / 2, m)
    box(mb, fr, sc - h / 2, sc + h / 2, w0, w0 + 0.03, zc - t, zc + t, m)


def water_table(mb, fr, s0, s1, h=0.55, proj=0.06, step=1.5):
    """stone base course that follows the lidar ground along the wall: sloped segments whose top runs with the grade
    at both ends (export pass: no more 3 m stair-steps down the sloping east grade)"""
    n = max(1, int(math.ceil((s1 - s0) / step)))
    for k in range(n):
        a, b = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
        ga, gb = grade(*fr.uv(a, 0.4)), grade(*fr.uv(b, 0.4))
        sec = lambda g: [(0.0, g - 0.4), (proj, g - 0.4), (proj, g + h), (0.0, g + h + 0.06)]
        pts = [fr.P(a, w, z) for w, z in sec(ga)] + [fr.P(b, w, z) for w, z in sec(gb)]
        mb.solid(pts, prism_faces(4), LIME)


def gutter(mb, fr, s0, s1, z_eave, proj=0.2, m=SHINGLE):
    ext_wz(mb, fr, [(0.0, z_eave - 0.2), (proj, z_eave - 0.16), (proj, z_eave + 0.02), (0.0, z_eave + 0.02)], s0, s1, m)


def downpipe(mb, fr, s, z_top):
    g = grade(*fr.uv(s, 0.3))
    box(mb, fr, s - 0.06, s + 0.06, 0.02, 0.14, g - 0.05, z_top - 0.15, IRON)


def frieze(mb, stone, fr, s0, s1, n_arch, z_eave, proj=0.08):
    """corbel table: n_arch small round arches on stone corbels between s0 and s1, the field above them projecting
    `proj` up to a band under the eave (Street View: three arches a bay)"""
    p = (s1 - s0) / n_arch
    a = p / 2 - 0.11
    zc0, zs, zb = 12.55, 12.85, 13.95
    for k in range(n_arch + 1):
        sk = s0 + k * p
        box(stone, fr, sk - 0.11, sk + 0.11, 0.0, proj + 0.06, zc0, zs, LIME)          # corbel
        box(mb, fr, max(s0, sk - 0.11), min(s1, sk + 0.11), 0.0, proj, zs, zb, BRICK)
    for k in range(n_arch):
        arch_fill_to(mb, fr, s0 + (k + 0.5) * p, a, zs, lambda s: zb, 0.0, proj, BRICK, 4)
    box(mb, fr, s0, s1, 0.0, proj + 0.04, zb, z_eave - 0.2, BRICK)                     # top band


def round_window(det, fr, sc, width, z0, zs, bars=(), glass=GLASS, mullion=True, ring_w=0.12, apron=None):
    """tall round-headed window: glass knifed into the wall, stone surround, lead grid (one bar + transoms)"""
    a = width / 2
    pane(det, fr, arch_poly(sc, a, z0, zs, 6), glass)
    ring(det, fr, sc, a, a + ring_w, zs, 0.0, 0.07, LIME, 6, z_jamb0=z0)
    box(det, fr, sc - a - ring_w - 0.05, sc + a + ring_w + 0.05, 0.0, 0.1, z0 - 0.12, z0, LIME)    # sill
    if mullion:
        box(det, fr, sc - 0.025, sc + 0.025, 0.0, 0.04, z0, zs + a - 0.02, IRON)
    for zt in bars:
        box(det, fr, sc - a, sc + a, 0.0, 0.04, zt - 0.025, zt + 0.025, IRON)
    if apron is not None:                                    # limestone panel under the window down to apron
        box(det, fr, sc - a - ring_w, sc + a + ring_w, 0.0, 0.06, apron, z0 - 0.12, LIME)


def rect_window(det, fr, sc, width, z0, z1, rail=True):
    """rectangular window (rectory, sacristies): glass knifed in, stone sill and lintel, meeting rail"""
    a = width / 2
    pane(det, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], GLASS)
    box(det, fr, sc - a - 0.1, sc + a + 0.1, 0.0, 0.1, z0 - 0.12, z0, LIME)
    box(det, fr, sc - a - 0.1, sc + a + 0.1, 0.0, 0.05, z1, z1 + 0.2, LIME)
    box(det, fr, sc - a, sc - a + 0.06, 0.0, 0.04, z0, z1, LIME)
    box(det, fr, sc + a - 0.06, sc + a, 0.0, 0.04, z0, z1, LIME)
    if rail:
        zm = 0.5 * (z0 + z1)
        box(det, fr, sc - a, sc + a, 0.0, 0.04, zm - 0.03, zm + 0.03, LIME)


def door(mb, det, fr, sc, width, z0, h, leaves=2, depth=0.1, surround=0.18, sproj=0.22):
    """wooden door (leaves split by dark joints) on the wall plane with a stone surround that projects past it"""
    a = width / 2
    box(mb, fr, sc - a, sc + a, 0.0, depth, z0, z0 + h, OAK)
    for i in range(1, leaves):
        s_i = sc - a + i * width / leaves
        box(det, fr, s_i - 0.015, s_i + 0.015, depth, depth + 0.01, z0, z0 + h, IRON)
    box(mb, fr, sc - a - surround, sc - a, 0.0, sproj, z0, z0 + h + surround, LIME)
    box(mb, fr, sc + a, sc + a + surround, 0.0, sproj, z0, z0 + h + surround, LIME)
    box(mb, fr, sc - a, sc + a, 0.0, sproj, z0 + h, z0 + h + surround, LIME)


def steps_down(mb, fr, s0, s1, w_start, z_top, n, rise, tread=0.3, m=LIME):
    """n straight steps going out (w increasing) from a landing at z_top ending at w_start; returns the foot w"""
    for k in range(n):
        w0, w1 = w_start + k * tread, w_start + (k + 1) * tread
        top = z_top - (k + 1) * rise
        g = min(grade(*fr.uv(s, w)) for s in (s0, s1) for w in (w0, w1))
        box(mb, fr, s0, s1, w0, w1, g - 0.4, top, m)
    return w_start + n * tread


def rail(mb, pts, h=0.9, m=SILVER, post_every=1.6):
    """handrail along a plan polyline of (u, v, z_walk): top rail + posts (cm_collide = 0 collection)"""
    for (u0, v0, z0), (u1, v1, z1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(u1 - u0, v1 - v0)
        fr = Fr((u0, v0), (u1, v1))
        ext(mb, fr, [(0.0, z0 + h - 0.03), (L, z1 + h - 0.03), (L, z1 + h + 0.03), (0.0, z0 + h + 0.03)], -0.025, 0.025, m)
        ext(mb, fr, [(0.0, z0 + 0.45), (L, z1 + 0.45), (L, z1 + 0.48), (0.0, z0 + 0.48)], -0.015, 0.015, m)
        n = max(1, int(math.ceil(L / post_every)))
        for k in range(n + 1):
            t = k / n
            box(mb, fr, t * L - 0.025, t * L + 0.025, -0.025, 0.025, z0 + (z1 - z0) * t - 0.05,
                z0 + (z1 - z0) * t + h, m)


def plan_quad_solid(mb, quad_uv, zb, ztops, m):
    """solid over a plan quad (u, v) from zb up to per-corner tops (a ramp run)"""
    pts = [(*W(u, v), zb) for u, v in quad_uv] + [(*W(u, v), zt) for (u, v), zt in zip(quad_uv, ztops)]
    mb.solid(pts, prism_faces(4), m)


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


KEYS = ("FACADE_W", "FACADE_S", "FACADE_N", "FACADE_E", "FACADE_RECTORY", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL",
        "CROSS_DETAIL", "RAILS")
# export pass: the rails collide now (review: a player could walk off the open side of the S ramp), so they live in a
# non-DETAIL collection; drop the old RAIL_DETAIL collection
_old = bpy.data.collections.get(f"{PARENT}_RAIL_DETAIL")
if _old is not None:
    for o in list(_old.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(_old)
COLLS = {k: coll_of(f"{PARENT}_{k}") for k in KEYS}
B = {k: MB() for k in COLLS}
WD, TD, CD, RD = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["CROSS_DETAIL"], B["RAILS"]
FW_, FS_, FN_, FE_, FR_, RF = (B["FACADE_W"], B["FACADE_S"], B["FACADE_N"], B["FACADE_E"], B["FACADE_RECTORY"],
                               B["ROOFS"])

Z_FL = 5.9               # church floor / west and south door sills (massing landing top; ~9 risers from the plaza)
NV, TR = NAVE, TRANS


def nave_gable(v):
    return RIDGE - SLOPE * abs(v - NV["vc"])


def trans_gable(u):
    return RIDGE - SLOPE * abs(u - TR["uc"])


# ================================================================ NAVE SIDES (S v 192.65 faces Fifth Ave lawn, N v 206.55)
# bay divisions (Street View, Fifth Ave): stone corner pilaster, blank west bay, downpipe, window bay, stone pilaster,
# window bay, downpipe, window bay, transept. East of the transept: one bay above the sacristy roofs.
DIV = [186.7, 192.6, 198.08, 203.57, TR["u0"]]
WIN_U = [0.5 * (DIV[i] + DIV[i + 1]) for i in (1, 2, 3)]
WIN = dict(width=1.6, z0=6.8, zs=10.5)          # sill 6.8, springing 10.5, head 11.3 (Street View proportions)
for side, vw, sign, FB in (("S", NV["v0"], -1, FS_), ("N", NV["v1"], 1, FN_)):
    fr = FV(vw, sign)
    # corbel-table frieze, west of the transept (4 bays) and east of it (over the sacristy roofs)
    for i in range(len(DIV) - 1):
        frieze(TD, TD, fr, DIV[i], DIV[i + 1], 3, NAVE_EAVE)
    frieze(TD, TD, fr, TR["u1"], NV["u1"] - 0.3, 3, NAVE_EAVE)
    gutter(TD, fr, NV["u0"], TR["u0"], NAVE_EAVE)
    gutter(TD, fr, TR["u1"], NV["u1"], NAVE_EAVE)
    # west corner pilaster (stone, wraps the corner) and the middle stone pilaster
    g = grade(*fr.uv(186.2, 0.4))
    box(FB, fr, NV["u0"] - 0.25, DIV[0], 0.0, 0.12, g - 0.4, NAVE_EAVE - 0.2, LIME)
    g = grade(*fr.uv(198.08, 0.4))
    box(FB, fr, 198.08 - 0.3, 198.08 + 0.3, 0.0, 0.1, g - 0.4, 12.55, LIME)
    for su in (DIV[1], DIV[3]):
        downpipe(TD, fr, su, NAVE_EAVE)
    # the three stained-glass windows; limestone aprons down to the base course
    for uc in WIN_U:
        g = grade(*fr.uv(uc, 0.4))
        round_window(WD, fr, uc, WIN["width"], WIN["z0"], WIN["zs"], bars=(7.55, 8.3, 9.05, 9.8, 10.5),
                     apron=max(g + 0.6, 5.3))
    water_table(FB, fr, DIV[0], TR["u0"])
    # nave east of the sacristies (north side only shows past u 226.9)
    if side == "N":
        water_table(FB, fr, SAC_N["u1"], NV["u1"])

# transept arms' side walls (west faces u 209.05, east faces u 222.85 over the sacristies): frieze, corner pilasters
for vs0, vs1, front_v in ((TR["v0"], NV["v0"], TR["v0"]), (NV["v1"], TR["v1"], TR["v1"])):
    for uw, sign in ((TR["u0"], -1), (TR["u1"], 1)):
        fr = FU(uw, sign)
        a0, a1 = (vs0 + 0.7, vs1) if front_v == TR["v0"] else (vs0, vs1 - 0.7)
        frieze(TD, TD, fr, a0, a1, 3, TRANS_EAVE)
        gutter(TD, fr, vs0, vs1, TRANS_EAVE)
        pv0, pv1 = (TR["v0"] - 0.12, TR["v0"] + 0.7) if front_v == TR["v0"] else (TR["v1"] - 0.7, TR["v1"] + 0.12)
        g = grade(*fr.uv(0.5 * (pv0 + pv1), 0.4))
        FB = FS_ if front_v == TR["v0"] else FN_
        box(FB, fr, pv0, pv1, 0.0, 0.12, g - 0.4, TRANS_EAVE - 0.2, LIME)
        if uw == TR["u0"]:
            water_table(FB, fr, min(a0, a1), max(a0, a1))

# ================================================================ TRANSEPT FRONTS (S v 186.65 on Fifth Ave, N v 212.6)
UC = TR["uc"]
BIG = dict(a=1.9, z0=9.55, zs=14.3)             # head 16.2 (two-thirds of the way up the gable: Street View)
BLIND = dict(a=1.7, zs=13.2, centres=(TR["u0"] + 2.5, TR["u1"] - 2.5))
for side, vf, sign, FB, porch in (("S", TR["v0"], -1, FS_, S_PORCH), ("N", TR["v1"], 1, FN_, N_PORCH)):
    fr = FV(vf, sign)
    # corner pilasters on the front face
    for s0, s1 in ((TR["u0"] - 0.12, TR["u0"] + 0.7), (TR["u1"] - 0.7, TR["u1"] + 0.12)):
        g = grade(*fr.uv(0.5 * (s0 + s1), 0.4))
        box(FB, fr, s0, s1, 0.0, 0.12, g - 0.4, TRANS_EAVE - 0.2, LIME)
    # rake coping (stone) and the band at the eave line across the pilasters
    for se in (TR["u0"] - 0.12, TR["u1"] + 0.12):
        ze = trans_gable(se) - 0.05
        ext(TD, fr, [(se, ze), (UC, RIDGE - 0.05), (UC, RIDGE + 0.2), (se, ze + 0.25)], -0.35, 0.15, LIME)
    # the great round-headed window over the tray: 4 lights (white mullions), transoms; the glass below the eave seam
    # is knifed into the wall, the head (in front of the roof's gable end) is a loose pane behind the transom at 14.1
    a, z0, zs = BIG["a"], BIG["z0"], BIG["zs"]
    pane(WD, fr, [(UC - a, z0), (UC + a, z0), (UC + a, 14.1), (UC - a, 14.1)], GLASS)
    pane_loose(WD, fr, arch_poly(UC, a, 14.1, zs, 8), 0.08, GLASS)
    ring(WD, fr, UC, a, a + 0.3, zs, 0.0, 0.2, LIME, 8, z_jamb0=z0)
    box(WD, fr, UC - a - 0.3, UC + a + 0.3, 0.0, 0.25, TRAY_TOP - 0.02, z0, LIME)       # sill on the tray
    for i in (1, 2, 3):
        s_i = UC - a + i * a / 2
        zt = zs + math.sqrt(max(a * a - (s_i - UC) ** 2, 0.0)) - 0.03
        box(WD, fr, s_i - 0.05, s_i + 0.05, 0.0, 0.15, z0, zt, LIME)
    for zt in (10.75, 11.9, 13.0, 14.1):
        box(WD, fr, UC - a, UC + a, 0.0, 0.15, zt - 0.06, zt + 0.06, LIME)
    box(WD, fr, UC - 0.05, UC + 0.05, 0.0, 0.15, z0, zs + a - 0.03, LIME)                # centre mullion
    # the two big blind arches, outlined by a projecting brick order, down to the ground
    for sc in BLIND["centres"]:
        g = grade(*fr.uv(sc, 0.5))
        ring(FB, fr, sc, BLIND["a"], BLIND["a"] + 0.28, BLIND["zs"], 0.0, 0.1, BRICK, 8, z_jamb0=g - 0.3)
    water_table(FB, fr, TR["u0"] + 0.7, porch["u0"])
    water_table(FB, fr, porch["u1"], TR["u1"] - 0.7)
    # entrance block ("tray"): stone cornice slab with five relief crosses on its fascia (front and sides)
    pv_front = porch["v0"] if side == "S" else porch["v1"]
    fp = FV(pv_front, sign)
    depth = abs(porch["v1"] - porch["v0"])
    box(FB, fp, porch["u0"] - 0.22, porch["u1"] + 0.22, 0.0, 0.22, TRAY_TOP - 0.35, TRAY_TOP, LIME)
    for uside, us in ((porch["u0"], -1), (porch["u1"], 1)):
        fs = FU(uside, us)
        lo, hi = sorted((pv_front, pv_front - sign * depth))
        box(FB, fs, lo, hi, 0.0, 0.22, TRAY_TOP - 0.35, TRAY_TOP, LIME)
    pc = 0.5 * (porch["u0"] + porch["u1"])
    for k in range(5):
        relief_cross(TD, fp, pc + (k - 2) * 0.95, TRAY_TOP - 0.175, 0.24, 0.22)
    # three-bar crosses on the domes and on the gable apex (lidar apex tops 19.6 S / 19.5 N)
    for cu, cv, r, top in (DOMES_S if side == "S" else DOMES_N):
        three_bar_cross(CD, cu, cv, top - 0.05, 0.9 if r > 0.5 else 0.65, "u")
    if side == "S":
        three_bar_cross(CD, UC, 186.9, RIDGE + 0.15, 19.6 - RIDGE - 0.15, "u")
    else:
        three_bar_cross(CD, UC, 212.0, RIDGE + 0.15, 19.5 - RIDGE - 0.15, "u")

# ---- south (Fifth Ave) entrance: wooden double doors in the tray front, landing at the floor level, 8 steps, ramp
fp = FV(S_PORCH["v0"], -1)
pc = 0.5 * (S_PORCH["u0"] + S_PORCH["u1"])
door(FS_, TD, fp, pc, 2.4, Z_FL, 2.75, leaves=2, surround=0.3, sproj=0.25)
LAND_S = dict(u0=212.9, u1=219.2, w=1.8)                 # landing in front of the doors (v 182.95..184.75)
box(FS_, fp, LAND_S["u0"], LAND_S["u1"], 0.0, LAND_S["w"], min(grade(u, 183.5) for u in (213, 219)) - 0.4, Z_FL, LIME)
gS = grade(pc, 181.0)
nS = max(1, round((Z_FL - gS) / 0.18))
riseS = (Z_FL - gS) / nS
footS = steps_down(FS_, fp, 213.6, 218.5, LAND_S["w"], Z_FL, nS, riseS)
print(f"south steps: {nS} risers of {riseS:.3f}, foot v {S_PORCH['v0'] - footS:.2f}, grade {gS:.2f}")
for us in (213.75, 218.35):
    rail(RD, [(us, S_PORCH["v0"] - LAND_S["w"], Z_FL), (us, S_PORCH["v0"] - footS, Z_FL - nS * riseS)])
# ramp (Street View: aluminium-railed ramp from the landing east along the front, then down toward Fifth Ave)
RV0, RV1 = S_PORCH["v0"] - LAND_S["w"], S_PORCH["v0"] - LAND_S["w"] + 1.5      # run 1 width (v)
R1u0, R1u1 = LAND_S["u1"], 224.9
z1 = Z_FL - (R1u1 - R1u0) / 12.0
plan_quad_solid(FS_, [(R1u0, RV0), (R1u1, RV0), (R1u1, RV1), (R1u0, RV1)], grade(222, 183.5) - 0.4,
                [Z_FL, z1, z1, Z_FL], LIME)
L2 = dict(u0=R1u1, u1=226.4, v0=179.95, v1=RV1)
plan_box(FS_, L2["u0"], L2["u1"], L2["v0"], L2["v1"], grade(225.6, 182) - 0.4, z1, LIME)
# run 2 south at 1:12 until it meets the lawn
v, z = L2["v0"], z1
while z - grade(225.65, v - 0.1) > 0.02 and v > 160.0:
    v -= 0.1
    z -= 0.1 / 12.0
gR = grade(225.65, v)
plan_quad_solid(FS_, [(L2["u0"], v), (L2["u1"], v), (L2["u1"], L2["v0"]), (L2["u0"], L2["v0"])], gR - 0.4,
                [z, z, z1, z1], LIME)
print(f"ramp: run 1 {R1u1 - R1u0:.1f} m to {z1:.2f}, run 2 {L2['v0'] - v:.1f} m to v {v:.1f} z {z:.2f} (grade {gR:.2f})")
rail(RD, [(R1u0, RV0 + 0.05, Z_FL), (R1u1 - 0.05, RV0 + 0.05, z1)])
rail(RD, [(R1u0, RV1 - 0.05, Z_FL), (L2["u1"] - 0.05, RV1 - 0.05, z1), (L2["u1"] - 0.05, L2["v0"], z1),
          (L2["u1"] - 0.05, v, z)])
rail(RD, [(R1u1 - 0.05, RV0 + 0.05, z1), (L2["u0"] + 0.05, RV0 + 0.05, z1), (L2["u0"] + 0.05, L2["v0"], z1),
          (L2["u0"] + 0.05, v, z)])

# ---- north (parking lot) entrance: doors at the lot grade in the tray's north face (lidar only; see NOTES)
fpn = FV(N_PORCH["v1"], 1)
pcn = 0.5 * (N_PORCH["u0"] + N_PORCH["u1"])
gN = grade(pcn, N_PORCH["v1"] + 0.8)
box(FN_, fpn, pcn - 1.9, pcn + 1.9, 0.0, 1.2, gN - 0.4, gN + 0.15, LIME)                 # stoop
door(FN_, TD, fpn, pcn, 2.2, gN + 0.15, 2.6, leaves=2, surround=0.3, sproj=0.25)

# ================================================================ WEST (MOSAIC) FRONT, u 185.8, faces the Fifth / Clyde corner
fw = FU(NV["u0"], -1)                     # s = v
SKIN = 0.25                               # stone facing slab (w 0..0.25) with the three arch openings
ARCH_S = dict(sc=195.0, a=1.75, z0=6.15, zs=12.25)       # head 14.0
ARCH_C = dict(sc=NV["vc"], a=2.25, z0=9.45, zs=13.6)     # head 15.85, over the canopy
ARCH_N = dict(sc=204.2, a=1.75, z0=6.15, zs=12.25)
DOOR_W = (197.75, 201.45)                 # four oak leaves under the canopy


def gl(v):
    return nave_gable(min(max(v, NV["v0"]), NV["v1"]))


def pier(v0, v1, zb):
    ext(FW_, fw, [(v0, zb), (v1, zb), (v1, gl(v1)), (v0, gl(v0))], 0.0, SKIN, BRICK)


g_sw, g_nw = grade(NV["u0"] - 0.5, NV["v0"] + 0.3), grade(NV["u0"] - 0.5, NV["v1"] - 0.3)
pier(NV["v0"], ARCH_S["sc"] - ARCH_S["a"], min(g_sw, g_nw) - 0.4)
pier(ARCH_S["sc"] + ARCH_S["a"], ARCH_C["sc"] - ARCH_C["a"], Z_FL)
pier(ARCH_C["sc"] + ARCH_C["a"], ARCH_N["sc"] - ARCH_N["a"], Z_FL)
pier(ARCH_N["sc"] + ARCH_N["a"], NV["v1"], min(g_sw, g_nw) - 0.4)
for A in (ARCH_S, ARCH_C, ARCH_N):
    arch_fill_to(FW_, fw, A["sc"], A["a"], A["zs"], gl, 0.0, SKIN, BRICK, 8)
    ring(TD, fw, A["sc"], A["a"], A["a"] + 0.22, A["zs"], SKIN, SKIN + 0.08, LIME, 8, z_jamb0=A["z0"])
    pane_loose(WD, fw, arch_poly(A["sc"], A["a"], A["z0"], A["zs"], 10), 0.08, MOSAIC)
for A in (ARCH_S, ARCH_N):                # sill strip under the side arches
    box(FW_, fw, A["sc"] - A["a"], A["sc"] + A["a"], 0.0, SKIN + 0.06, Z_FL, A["z0"], BRICK)
# door zone under the centre arch: narrow piers, lintel behind the canopy, four oak leaves set back 0.15
box(FW_, fw, ARCH_C["sc"] - ARCH_C["a"], DOOR_W[0], 0.0, SKIN, Z_FL, ARCH_C["z0"], BRICK)
box(FW_, fw, DOOR_W[1], ARCH_C["sc"] + ARCH_C["a"], 0.0, SKIN, Z_FL, ARCH_C["z0"], BRICK)
box(FW_, fw, DOOR_W[0], DOOR_W[1], 0.0, SKIN, 8.75, ARCH_C["z0"], BRICK)
box(FW_, fw, DOOR_W[0], DOOR_W[1], 0.0, 0.1, Z_FL, 8.75, OAK)
for k in range(1, 4):
    s_k = DOOR_W[0] + k * (DOOR_W[1] - DOOR_W[0]) / 4
    box(TD, fw, s_k - (0.04 if k == 2 else 0.015), s_k + (0.04 if k == 2 else 0.015), 0.1, 0.12, Z_FL, 8.75, IRON)
# rake coping and the apex cross (lidar top 19.3 at u 186.1)
for se in (NV["v0"] - 0.12, NV["v1"] + 0.12):
    ze = nave_gable(se) - 0.05
    ext(TD, fw, [(se, ze), (NV["vc"], RIDGE - 0.05), (NV["vc"], RIDGE + 0.22), (se, ze + 0.27)], -0.35, SKIN + 0.12, LIME)
three_bar_cross(CD, 186.1, NV["vc"], RIDGE + 0.17, 19.3 - RIDGE - 0.17, "v")
# canopy (massing W_CANOPY): five small free-standing three-bar crosses on its front edge (Maps photo, Street View),
# a lamp on top behind them
for k in range(5):
    three_bar_cross(CD, W_CANOPY["u0"] + 0.15, NV["vc"] + (k - 2) * 1.05, W_CANOPY["top"], 0.45, "v", m=IRON)
vfrustum(TD, W_CANOPY["u0"] + 0.5, NV["vc"], 0.12, 0.12, 8, W_CANOPY["top"], W_CANOPY["top"] + 0.15, IRON)
vfrustum(TD, W_CANOPY["u0"] + 0.5, NV["vc"], 0.18, 0.05, 8, W_CANOPY["top"] + 0.15, W_CANOPY["top"] + 0.45, LIME)
# steps from the landing (massing W_LANDING, top 5.9) down to the corner plaza between stone cheek walls
fl = FU(W_LANDING["u0"], -1)
STEP_V = (196.6, 202.6)
gW = min(grade(W_LANDING["u0"] - x, v) for x in (2.0, 3.0) for v in STEP_V)
nW = max(1, round((Z_FL - gW) / 0.175))
riseW = (Z_FL - gW) / nW
footW = steps_down(FW_, fl, *STEP_V, 0.0, Z_FL, nW, riseW, tread=0.32)
for c0, c1 in ((STEP_V[0] - 0.4, STEP_V[0]), (STEP_V[1], STEP_V[1] + 0.4)):
    ext_wz(FW_, fl, [(0.0, gW - 0.4), (footW, gW - 0.4), (footW, gW + 0.3), (0.0, Z_FL + 0.3)], c0, c1, LIME)
print(f"west steps: {nW} risers of {riseW:.3f}, foot u {W_LANDING['u0'] - footW:.2f}, plaza {gW:.2f}")
# globe lamp posts on the plaza (lidar: a thin return at u 181, v 202.8) and its mirror
for lu, lv in ((181.0, 202.8), (181.0, 196.4)):
    g = grade(lu, lv)
    vfrustum(TD, lu, lv, 0.12, 0.12, 8, g - 0.1, g + 0.5, IRON)
    vfrustum(TD, lu, lv, 0.055, 0.045, 8, g + 0.5, g + 3.1, IRON)
    vfrustum(TD, lu, lv, 0.12, 0.24, 8, g + 3.1, g + 3.35, LIME)
    vfrustum(TD, lu, lv, 0.24, 0.0, 8, g + 3.35, g + 3.62, LIME)

# ================================================================ EAST END (u 228.9) and the SACRISTIES
fe = FU(NV["u1"], 1)
for se in (NV["v0"] - 0.12, NV["v1"] + 0.12):
    ze = nave_gable(se) - 0.05
    ext(TD, fe, [(se, ze), (NV["vc"], RIDGE - 0.05), (NV["vc"], RIDGE + 0.2), (se, ze + 0.25)], -0.35, 0.12, LIME)
water_table(FE_, fe, 196.6, NV["v1"])
# chimney: stone cap
plan_box(TD, CHIMNEY["u0"] - 0.08, CHIMNEY["u1"] + 0.08, CHIMNEY["v0"] - 0.08, CHIMNEY["v1"] + 0.08,
         CHIMNEY["top"] - 0.18, CHIMNEY["top"] + 0.03, LIME)       # cap proud of the stack top (no z-fight)
# south sacristy (faces Fifth Ave across the lawn): a side door at the lawn grade and a window; east face is the link
fss = FV(SAC_S["v0"], -1)
gss = grade(223.9, SAC_S["v0"] - 0.8)
box(FE_, fss, 223.1, 224.7, 0.0, 1.0, gss - 0.4, gss + 0.15, LIME)
door(FE_, TD, fss, 223.9, 1.0, gss + 0.15, 2.2, leaves=1, surround=0.15, sproj=0.12)
box(FE_, fss, 223.1, 224.7, 0.0, 1.1, gss + 2.6, gss + 2.75, LIME)                       # small flat hood
rect_window(WD, fss, 226.6, 1.2, 6.9, 8.5)
water_table(FE_, fss, SAC_S["u0"], 223.0)
water_table(FE_, fss, 224.8, SAC_S["u1"])
for fr_, s0, s1, eave in ((fss, SAC_S["u0"], SAC_S["u1"], SAC_S["eave"]),):
    gutter(TD, fr_, s0, s1, eave, 0.15)
# north sacristy: two windows on the lot side, one on its east face
fsn = FV(SAC_N["v1"], 1)
for uc in (223.9, 225.7):
    rect_window(WD, fsn, uc, 1.0, 6.9, 8.5)
water_table(FE_, fsn, SAC_N["u0"], SAC_N["u1"])
gutter(TD, fsn, SAC_N["u0"], SAC_N["u1"], SAC_N["eave"], 0.15)
fsne = FU(SAC_N["u1"], 1)
rect_window(WD, fsne, 208.5, 1.0, 6.9, 8.5)
water_table(FE_, fsne, SAC_N["v0"] + 0.2, SAC_N["v1"])

# ================================================================ RECTORY (parish house; not in OSM)
# Export pass: rebuilt on the world-aligned L plan of massing.py (RECT_RING_XY). Street View (Fifth Ave, Sep 2026): the
# west bay's front is a flat two-storey brick wall with tall single sash windows in groups (upper row 2 + 3 + 2), the east
# bay is set back with the front door in the re-entrant corner under a sloped canopy (lidar 8.5..9.05).
R = RECTORY
RU = [pq_to_uv(x, y) for x, y in RECT_RING_XY]
fr_SW, fr_EW, fr_SE, fr_E, fr_N, fr_W = (Fr(RU[i], RU[(i + 1) % len(RU)]) for i in range(len(RU)))
ZW1, ZW2 = (5.3, 7.0), (8.1, 9.8)         # sills / heads (review)
SASH = 0.9
for s in (1.05, 2.17, 3.6, 4.72, 5.84, 7.27, 8.39):           # west bay front, upper row 2 + 3 + 2
    rect_window(WD, fr_SW, s, SASH, *ZW2)
for s in (1.05, 2.17, 4.16, 5.28, 7.27, 8.39):                # ground row 2 + 2 + 2
    rect_window(WD, fr_SW, s, SASH, *ZW1)
rect_window(WD, fr_EW, 1.0, SASH, *ZW1)                         # wing's east return (the canopy covers its upper part)
for zz in (ZW1, ZW2):
    rect_window(WD, fr_SE, 3.3, SASH, *zz)                      # set-back east bay front, east of the canopy
    for s in (1.3, 2.42, 6.0, 7.12):                            # Devonshire side
        rect_window(WD, fr_E, s, SASH, *zz)
    for s in (2.0, 6.9, 11.8):                                  # back (north)
        rect_window(WD, fr_N, s, SASH, *zz)
    rect_window(WD, fr_W, 2.5, SASH, *zz)                       # west wall, in the gap past the church's east end
# front door in the set-back bay under the corner canopy, landing + steps down to the front walk
DS = 1.3
gD = grade(*fr_SE.uv(DS, 2.0))
nD = max(2, round(0.36 / 0.18))
R_FL = round(gD + nD * 0.18, 2)
door(FR_, TD, fr_SE, DS, 1.0, R_FL, 2.2, leaves=1, surround=0.15, sproj=0.12)
box(FR_, fr_SE, DS - 0.9, DS + 0.9, 0.0, 1.0, min(grade(*fr_SE.uv(DS + d, 0.6)) for d in (-0.9, 0.9)) - 0.4, R_FL, LIME)
footD = steps_down(FR_, fr_SE, DS - 0.9, DS + 0.9, 1.0, R_FL, nD, (R_FL - gD) / nD)
print(f"rectory door: grade {gD:.2f}, floor {R_FL:.2f}, {nD} risers, foot w {footD:.2f}")
# sloped canopy over the re-entrant corner: from the wing's east wall (s 0) to s 2.2, 9.05 at the wall to 8.5 3.3 m out
CW, CS = 3.3, 2.2
cpts = [fr_SE.P(a_, w_, z_) for a_, w_, z_ in ((0.0, 0.0, 9.05), (CS, 0.0, 9.05), (CS, CW, 8.5), (0.0, CW, 8.5))]
cpts += [(x_, y_, z_ - 0.15) for x_, y_, z_ in cpts]
FR_.solid(cpts, prism_faces(4), SHINGLE)
ext_wz(TD, fr_SE, [(CW - 0.02, 8.32), (CW + 0.04, 8.32), (CW + 0.04, 8.52), (CW - 0.02, 8.52)], 0.0, CS, SILVER)   # fascia
gP = grade(*fr_SE.uv(CS - 0.12, CW - 0.12))
box(FR_, fr_SE, CS - 0.17, CS - 0.07, CW - 0.17, CW - 0.07, gP - 0.1, 8.36, IRON)           # corner post
for fr_ in (fr_SW, fr_EW, fr_SE, fr_E, fr_N, fr_W):
    water_table(FR_, fr_, 0.0, fr_.L, h=0.4)
# rectory chimney cap (proud of the stack top)
_fx = Fr((0.0, 0.0), d=(C_, -S_))           # s = world x, w = -world y
c_ = RECT_CHIMNEY_XY
box(TD, _fx, c_["x0"] - 0.08, c_["x1"] + 0.08, -(c_["y1"] + 0.08), -(c_["y0"] - 0.08), c_["top"] - 0.18, c_["top"] + 0.03,
    LIME)

# ================================================================ ROOFS: ridge rolls on the nave and transept
for (u0, v0, u1, v1) in ((NV["u0"], NV["vc"], NV["u1"], NV["vc"]), (UC, TR["v0"], UC, TR["v1"])):
    fr_ = Fr((u0, v0), (u1, v1))
    hw = 0.18
    pts = [(-hw, RIDGE - SLOPE * hw - 0.02), (hw, RIDGE - SLOPE * hw - 0.02), (hw, RIDGE - SLOPE * hw + 0.03),
           (0.0, RIDGE + 0.05), (-hw, RIDGE - SLOPE * hw + 0.03)]
    ext_wz(RF, fr_, pts, 0.0, fr_.L, SHINGLE)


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
    no other coplanar face overlapping it): the face is re-triangulated around the hole and the hole gets the pane's
    material, so the massing stays closed, its shape (lidar, shadow, collider) is unchanged and no glass lies over a
    wall. Returns the panes that lie on no massing face (built loose)."""
    objs = [o for o in MCOLL.objects if o.type == "MESH"]
    bms = {}
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.1), verts=bm.verts, edges=bm.edges,
                                 delimit={"MATERIAL"})
        bm.faces.ensure_lookup_table()
        bm.normal_update()
        bms[o.name] = bm
    holes, loose = {}, []
    for rec in PANES:
        mb, fr, poly, m = rec
        nw = Vector((*W(*fr.n), 0.0)).normalized()
        e1 = Vector((*W(*fr.d), 0.0)).normalized()
        P = [Vector(fr.P(a, 0.0, z)) for a, z in poly]
        pb = (min(a for a, _ in poly), max(a for a, _ in poly), min(z for _, z in poly), max(z for _, z in poly))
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
                inside = all(_in_poly(q, f2) for q in poly) and not any(_in_poly(q, poly) for q in f2)
                hits.append((on, f, inside))
        if len(hits) == 1 and hits[0][2]:
            f = hits[0][1]
            P = [q - nw * nw.dot(q - f.verts[0].co) for q in P]
            holes.setdefault((hits[0][0], f), []).append((P, m))
        else:
            loose.append(rec)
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
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
        ng = [f for f in bm.faces if len(f.verts) > 4]
        if ng:
            bmesh.ops.triangulate(bm, faces=ng, quad_method="BEAUTY", ngon_method="BEAUTY")
        me = bpy.data.objects[on].data
        bm.to_mesh(me)
        bm.free()
        me.update()
        box_uv(me)
    print(f"knife: {sum(len(h) for h in holes.values())} panes cut into {len(holes)} massing faces, {len(loose)} loose")
    for mb, fr, poly, m in loose:
        sc_, zc_ = sum(q[0] for q in poly) / len(poly), sum(q[1] for q in poly) / len(poly)
        print("  LOOSE", m, [round(c, 2) for c in fr.uv(sc_, 0.0)], round(zc_, 2))
    return loose


for mb_, fr_, poly_, m_ in knife_panes():
    pane_loose(mb_, fr_, poly_, 0.08, m_)

# ================================================================ build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "CROSS_DETAIL"}
for k, mb in B.items():
    ob = mb.mesh(f"{PARENT}_{k}", COLLS[k])
    if ob is not None and k in DETAIL:
        ob["cm_collide"] = 0
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0

tris = 0
mats = set()
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH" and not o.hide_render:
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
            mats |= {m.name for m in o.data.materials if m}
print(f"facades: model triangles {tris}, materials {len(mats)} {sorted(mats)}")
bpy.ops.wm.save_mainfile()

"""St. Nicholas Greek Orthodox Cathedral PASS 2: facades + roofs. Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/st_nicholas_cathedral.blend \
        --python blender/reference/st_nicholas_cathedral/src/facades.py

1. re-runs massing.py in-process (no save), then adjusts the massing it owns:
   - M_Column_1..6 rebuilt as 16-sided tapered shafts (entasis) between the Ionic bases and capitals,
   - M_Acroterion cut down to the apex pedestal (the cross above it is detail),
   - massing materials folded into the 8 used here (CastStone -> Limestone on the rear block / connectors and
     BuffBrick on the split-face block hall, MetalGrey -> MetalRoof, RoofMembraneDark -> RoofMembrane), and the
     sanctuary's west (temple-front) wall face set to limestone;
2. rebuilds ST_NICHOLAS_CATHEDRAL_FACADE_{W,S,E,N}, _ROOFS, _WINDOW_DETAIL, _TRIM_DETAIL, _PORTICO_DETAIL,
   _RAIL_DETAIL and SIGN_1..4; every window / door pane is knifed into the massing face it lies on (as
   first_baptist_church), so glass is the wall surface and never floats over it;
3. box UVs (1 unit = 1 m), saves.

Plan frame from massing.py (TH = 5.0 deg CCW from east): u runs ~east along the Forbes Ave (south) side, v ~north along
the Dithridge St (west) front. Each wall is a local frame (s along the wall, w outward, z up): F('S', v) s = u,
F('N', v) s = -u, F('E', u) s = v, F('W', u) s = -v.

Survey (Google Street View, reference only, nothing saved or traced): Dithridge St Nov 2024 head-on at the portico and at
the glass entrance; Forbes Ave Sep 2026 from the far sidewalk (two panos); the east service lot Nov 2020; the hall's north
side Nov 2020 and Filmore St Nov 2024.
  West (Dithridge): hexastyle Ionic temple front, fluted columns on square plinths at the top of a full-width flight
  between two stone cheek blocks carrying globe lamps, two brass handrails on the centre bays; three-fascia architrave,
  frieze cut ST. NICHOLAS GREEK ORTHODOX CHURCH, dentil cornice, pediment with a carved cartouche, cross on the apex.
  Behind the columns: pilaster responds, a pair of panelled double doors with side lights and a transom under a cornice,
  a big semicircular window over them, pedimented lower and plain upper windows in the outer bays, a bronze plaque.
  North of it the 1960s-90s connector: a recessed three-storey glass entrance (No. 419) up five steps between
  planters, and a tall smooth ashlar block with ST. NICHOLAS GREEK / ORTHODOX CATHEDRAL / COMMUNITY CENTER in
  applied letters.
  South (Forbes): limestone front bay (pedimented lower window, plain upper window, small hooded basement door), the
  buff-brick nave wall with one huge round-arched stained-glass window, a pedimented brick pavilion at its east end,
  rusticated limestone basement with barred windows, modillion cornice; the east wing shows a flat-corniced middle
  with an arched basement doorway and a pedimented east pavilion with two plank doors at the basement.
  East (service lot): the wing's east wall with quoins, a large arched window, arched upper and square lower windows,
  a black steel fire escape; the cream ashlar rear block with two rows of windows and a steel service door.
  Hall (Filmore St lot): one-storey split-face block, metal coping, a single steel door near the north wall's west end
  (Street View Nov 2020 / Nov 2024; no canopy), steel double doors on the east side.
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector, geometry

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SRC = ROOT / "blender/reference/st_nicholas_cathedral/src"
PARENT = "ST_NICHOLAS_CATHEDRAL"

# ---- fresh massing (in-process, no save)
_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
TH = NS["TH"]
C_, S_ = math.cos(TH), math.sin(TH)
AXV, SANCT, PORTICO, PORCH_TOP = NS["AXV"], NS["SANCT"], NS["PORTICO"], NS["PORCH_TOP"]
COL_U, COL_V, ACRO, CHIMNEY, MONITOR = NS["COL_U"], NS["COL_V"], NS["ACRO"], NS["CHIMNEY"], NS["MONITOR"]
WING, WING_GABLE, CONN_A, CONN_B, CONN_B_SCREEN = NS["WING"], NS["WING_GABLE"], NS["CONN_A"], NS["CONN_B"], NS["CONN_B_SCREEN"]
CANOPY_N, HALL_RING, HALL_Z, HALL_CANOPY_N, BACK_TOP = (NS["CANOPY_N"], NS["HALL_RING"], NS["HALL_Z"], NS["HALL_CANOPY_N"],
                                                        NS["BACK_TOP"])
FRONT_BAY = NS["FRONT_BAY"]
dem = NS["dem"]
DZ = np.array(dem["z"]).reshape(dem["ny"], dem["nx"])
MCOLL = bpy.data.collections[PARENT + "_MASSING"]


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


# runtime terrain (public/data/terrain.u16d.bin, decoded as src/data.ts decodeTerrain): the ground the player walks on
# and that is drawn around the hero. It differs from the lidar DEM by a few cm, so sills, slabs and stair treads are set
# above max(DEM, runtime) (export pass, review defect 4: treads and sills 3-8 cm under the runtime ground).
_meta = json.loads((ROOT / "public/data/meta.json").read_text(encoding="utf-8"))["terrain"]
_raw = np.frombuffer((ROOT / "public/data" / _meta["file"]).read_bytes(), dtype=np.uint16).reshape(_meta["ny"], _meta["nx"])
RT = _meta.get("offset", _meta["min"]) + (np.cumsum(_raw.astype(np.int64), axis=1) & 0xFFFF) * _meta.get("scale", 0.01)


def rt(u, v):
    x, y = W(u, v)
    fx, fy = (x - _meta["x0"]) / _meta["cell"], (y - _meta["y0"]) / _meta["cell"]
    i, j = int(math.floor(fx)), int(math.floor(fy))
    a, b = fx - i, fy - j
    return float((RT[j, i] * (1 - a) + RT[j, i + 1] * a) * (1 - b) + (RT[j + 1, i] * (1 - a) + RT[j + 1, i + 1] * a) * b)


def gr(u, v):
    """walking ground: the higher of the lidar DEM and the runtime terrain"""
    return max(grade(u, v), rt(u, v))


def gr_max(fr, s0, s1, w0, w1, n=5):
    """highest walking ground over a slab s0..s1 x w0..w1 on wall frame fr (so a door slab never dips under it)"""
    return max(gr(*fr.uv(s_, w_)) for s_ in np.linspace(s0, s1, n) for w_ in np.linspace(w0, w1, n))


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


LIME, BRICK, MROOF, MEMB = "MAT_Limestone", "MAT_BuffBrick", "MAT_MetalRoof", "MAT_RoofMembrane"
GLASS, OAK, IRON, COPPER = "MAT_GlassDark", "MAT_DoorOak", "MAT_DarkBronze", "MAT_CopperRoof"
mat(LIME, (0.76, 0.72, 0.63), 0.8)                      # Indiana limestone portico, trim, ashlar (shared values)
mat(BRICK, (0.62, 0.52, 0.39), 0.85)                    # warm tan-brown brick (Street View Sep 2026, Forbes side)
mat(MROOF, (0.60, 0.61, 0.58), 0.6, 0.2)                # grey sheet-metal hip roofs, rooftop units (shared values)
mat(MEMB, (0.45, 0.45, 0.44), 0.9)                      # flat membrane roofs (shared values)
mat(GLASS, (0.09, 0.11, 0.13), 0.06, 0.3, cull=False)   # stained / leaded glass and the entrance curtain wall read dark
mat(OAK, (0.42, 0.27, 0.14), 0.6)                       # panelled oak doors (as st_paul_cathedral / first_baptist)
mat(IRON, (0.12, 0.10, 0.08), 0.5, 0.4)                 # brass-dark rails, lamp posts, fire escape, mullions, cross
mat(COPPER, (0.08, 0.30, 0.22), 0.55, 0.3)              # green copper gutters and ridge rolls (shared values)
GLASSM = GLASS

# ------------------------------------------------------------------ geometry builder (first_baptist_church kit)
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


def flight(mb, fr, s0, s1, w_start, z_top, rise=0.17, tread=0.33, m=LIME, label="", clear=0.04, w_max=8.0, gfun=None):
    """stone steps going down outward (w increasing) from a level z_top that ends at w_start. Each riser is put
    where the ground (max across the flight; gfun, default the lidar DEM) has dropped `clear` below the tread it leads
    to, so no tread is buried and long treads become landings. Returns the list of (w0, w1, top) and the foot w."""
    gf = gfun or grade

    def gmax(w):
        return max(gf(*fr.uv(s, w)) for s in np.linspace(s0, s1, 9))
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
        gl = lambda w_: max(gf(*fr.uv(s_, w_)) for s_ in np.linspace(c0, c1, 4))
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



def _in_poly(p, poly):
    x, y = p
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def fix_slivers(bm, name):
    """zero-area faces (vertices lying on the longest edge, left by tessellating a face boundary with collinear
    points; review defect 6): split the long edge at that vertex and weld, so the neighbour across it takes the vertex
    (a T-junction becomes a shared vertex) and the sliver vanishes"""
    n_fixed = 0
    for _ in range(50):
        bad = [f for f in bm.faces if f.is_valid and f.calc_area() < 1e-6]
        if not bad:
            break
        f = bad[0]
        e = max(f.edges, key=lambda e_: e_.calc_length())
        a_, b_ = e.verts
        c_ = next(v for v in f.verts if v not in (a_, b_))
        L = e.calc_length()
        if L < 1e-6:
            bmesh.ops.delete(bm, geom=[f], context="FACES_ONLY")
            continue
        fac = (c_.co - a_.co).length / L
        ne, nv = bmesh.utils.edge_split(e, a_, min(max(fac, 1e-4), 1 - 1e-4))
        bmesh.ops.weld_verts(bm, targetmap={nv: c_})
        n_fixed += 1
    left = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    if n_fixed or left:
        print(f"  slivers {name}: fixed {n_fixed}, left {left}")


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
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)      # review defect 6 (M_BackBlock slivers)
        ng = [f for f in bm.faces if len(f.verts) > 4]
        if ng:
            bmesh.ops.triangulate(bm, faces=ng, quad_method="BEAUTY", ngon_method="BEAUTY")
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
        fix_slivers(bm, on)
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


# ================================================================== St. Nicholas helpers
def clad(mb, fr, s0, s1, z0, z1, w0, w1, holes, m):
    """wall layer s0..s1 x z0..z1 (w0..w1) with rectangular holes (hs0, hs1, hz0, hz1): horizontal bands between the
    hole edges, a box between each pair of holes"""
    hs = [h for h in holes if h[1] > s0 and h[0] < s1 and h[3] > z0 and h[2] < z1]
    zs = sorted({z0, z1} | {min(max(h[2], z0), z1) for h in hs} | {min(max(h[3], z0), z1) for h in hs})
    for za, zb in zip(zs[:-1], zs[1:]):
        if zb - za < 1e-4:
            continue
        zm = 0.5 * (za + zb)
        act = sorted([h for h in hs if h[2] < zm < h[3]], key=lambda h: h[0])
        cur = s0
        for h in act:
            if h[0] > cur:
                box(mb, fr, cur, h[0], w0, w1, za, zb, m)
            cur = max(cur, h[1])
        if s1 > cur:
            box(mb, fr, cur, s1, w0, w1, za, zb, m)


def gmin_along(fr, s0, s1, w=0.5):
    return min(grade(*fr.uv(s, w)) for s in np.linspace(s0, s1, 12))


def rustic(mb, fr, s0, s1, ztop, holes, w=0.12, course=0.52, cap=0.25):
    """rusticated limestone basement: courses alternating 0.12 / 0.08 proud (the V-joints read as steps), holes cut,
    a moulded cap course on top"""
    z = gmin_along(fr, s0, s1) - 0.3
    k = 0
    while z < ztop - 1e-3:
        zt = min(z + course, ztop)
        clad(mb, fr, s0, s1, z, zt, 0.0, w if k % 2 == 0 else w - 0.04, holes, LIME)
        z, k = zt, k + 1
    box(mb, fr, s0 - 0.05, s1 + 0.05, 0.0, w + 0.1, ztop, ztop + cap, LIME)


def rect_win(det, fr, sc, wd, z0, z1, lights=1, glass=GLASS, sur=0.16, proj=0.1, reveal=0.0, hood=None, sill=True,
             transom=None, mb=None):
    """rectangular window: glass on the massing wall (knifed), stone surround on the face (reveal = cladding depth),
    mullions / transom in the reveal, flat or pedimented hood"""
    a = wd / 2
    pane(det, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], 0.03, glass)
    w0 = reveal
    box(det, fr, sc - a - sur, sc - a, w0, w0 + proj, z0, z1, LIME)
    box(det, fr, sc + a, sc + a + sur, w0, w0 + proj, z0, z1, LIME)
    box(det, fr, sc - a - sur, sc + a + sur, w0, w0 + proj, z1, z1 + sur, LIME)
    if sill:
        box(det, fr, sc - a - sur - 0.06, sc + a + sur + 0.06, 0.0, w0 + proj + 0.07, z0 - 0.16, z0, LIME)
    lw = wd / lights
    for i in range(1, lights):
        s_i = sc - a + i * lw
        box(det, fr, s_i - 0.05, s_i + 0.05, 0.0, 0.08, z0, z1, IRON if glass == GLASS else LIME)
    if transom:
        box(det, fr, sc - a, sc + a, 0.0, 0.08, transom - 0.05, transom + 0.05, IRON)
    zt = z1 + sur
    if hood in ("flat", "ped"):
        box(det, fr, sc - a - sur - 0.12, sc + a + sur + 0.12, w0, w0 + proj + 0.16, zt, zt + 0.18, LIME)
    if hood == "ped":
        ext(det, fr, [(sc - a - sur - 0.15, zt + 0.18), (sc + a + sur + 0.15, zt + 0.18), (sc, zt + 0.18 + 0.5)],
            w0, w0 + proj + 0.16, LIME)


def arch_z(sc, a, zs, s):
    return zs + math.sqrt(max(a * a - (s - sc) ** 2, 0.0))


def arch_win(det, fr, sc, a, z0, zs, glass=GLASS, sur=0.25, proj=0.12, reveal=0.0, lights=1, fan=0, transom=False,
             keystone=True, sill=True, n=8, mull=LIME, fan_r0=0.3):
    """round-headed window: glass knifed into the massing wall, archivolt + jambs, keystone, sill, mullions,
    transom at the springing, radial fan bars"""
    za = zs + a
    pane(det, fr, arch_poly(sc, a, z0, zs, za, n), 0.03, glass)
    ring(det, fr, sc, a, a + sur, zs, za, za + sur, reveal, reveal + proj, LIME, n, z_jamb0=z0)
    if keystone:
        box(det, fr, sc - 0.17, sc + 0.17, reveal, reveal + proj + 0.06, za - 0.08, za + sur + 0.14, LIME)
    if sill:
        box(det, fr, sc - a - sur - 0.06, sc + a + sur + 0.06, 0.0, reveal + proj + 0.07, z0 - 0.17, z0, LIME)
    lw = 2 * a / lights
    for i in range(1, lights):
        s_i = sc - a + i * lw
        top = arch_z(sc, a, zs, s_i) - 0.02 if fan == 0 else zs
        box(det, fr, s_i - 0.06, s_i + 0.06, 0.0, 0.1, z0, top, mull)
    if transom or fan:
        box(det, fr, sc - a, sc + a, 0.0, 0.1, zs - 0.06, zs + 0.06, mull)
    for k in range(1, fan):
        t = math.pi * k / fan
        c, s_ = math.cos(t), math.sin(t)
        r0, r1 = fan_r0, a - 0.02
        hw = 0.045
        ext(det, fr, [(sc + r0 * c - hw * s_, zs + r0 * s_ + hw * c), (sc + r1 * c - hw * s_, zs + r1 * s_ + hw * c),
                      (sc + r1 * c + hw * s_, zs + r1 * s_ - hw * c), (sc + r0 * c + hw * s_, zs + r0 * s_ - hw * c)],
            0.0, 0.09, mull)
    if fan:
        ring(det, fr, sc, fan_r0 - 0.08, fan_r0, zs, zs + fan_r0 - 0.08, zs + fan_r0, 0.0, 0.1, mull, 4)


def arch_hole(sc, a, z0, zs):
    return (sc - a, sc + a, z0, zs + a)


def arch_fills(mb, fr, specs, w0, w1, m):
    """fill the corners between each arched hole and the top of its rectangular cut (cladding layers)"""
    for sc, a, zs in specs:
        arch_fill(mb, fr, sc, a, zs, zs + a, zs + a, w0, w1, m, 8)


def cornice(mb, det, fr, s0, s1, zt, proj=0.42, mod=True, frieze=True, gut=False, ext_ends=True, m=LIME):
    """classical eaves cornice on a wall: frieze band, modillions, corona with a cyma soffit, optional copper gutter"""
    e = proj if ext_ends else 0.0
    ext_wz(mb, fr, [(0.0, zt - 0.55), (0.1, zt - 0.55), (proj, zt - 0.3), (proj, zt), (0.0, zt)], s0 - e, s1 + e, m)
    if frieze:
        box(mb, fr, s0, s1, 0.0, 0.06, zt - 1.25, zt - 0.8, m)
        box(mb, fr, s0, s1, 0.0, 0.1, zt - 0.8, zt - 0.7, m)
    if mod:
        n = max(1, int((s1 - s0) / 0.62))
        p = (s1 - s0) / n
        for k in range(n + 1):
            sc = s0 + k * p
            box(det, fr, sc - 0.07, sc + 0.07, 0.1, proj - 0.1, zt - 0.72, zt - 0.55, m)
    if gut:
        box(det, fr, s0 - e, s1 + e, proj - 0.14, proj + 0.05, zt - 0.02, zt + 0.12, COPPER)


def rake(mb, fr, s_e0, s_e1, z_e, s_ap, z_ap, proj=0.45, t=0.42, over=0.3, m=LIME):
    """raking cornices on both slopes of a pediment / gable face (top surface continues the roof plane)"""
    for se in (s_e0, s_e1):
        sg = -1.0 if se < s_ap else 1.0
        k = (z_ap - z_e) / abs(s_ap - se)
        so, zo = se + sg * over, z_e - k * over
        ext(mb, fr, [(so, zo - t), (s_ap, z_ap - t), (s_ap, z_ap + 0.06), (so, zo + 0.06)], 0.0, proj, m)


def quoins(mb, fr, s_edge, sgn, z0, z1, w0, w1, m=LIME, wide=0.62, narrow=0.38, h=0.46):
    """long-and-short quoins at a corner; sgn = +1 runs the blocks toward +s from s_edge"""
    z, k = z0, 0
    while z < z1 - 0.08:
        zt = min(z + h, z1)
        wd = wide if k % 2 == 0 else narrow
        a, b = sorted((s_edge, s_edge + sgn * wd))
        box(mb, fr, a, b, w0, w1, z + 0.02, zt - 0.02, m)
        z, k = zt, k + 1


def basement_win(det, fr, sc, z0, z1, wd=0.9, bars=4, reveal=0.12):
    a = wd / 2
    pane(det, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], 0.03, GLASS)
    for i in range(1, bars + 1):
        s_i = sc - a + i * wd / (bars + 1)
        box(det, fr, s_i - 0.025, s_i + 0.025, 0.02, 0.07, z0, z1, IRON)
    box(det, fr, sc - a, sc + a, 0.02, 0.07, 0.5 * (z0 + z1) - 0.025, 0.5 * (z0 + z1) + 0.025, IRON)


def plank_door(det, fr, sc, wd, z0, z1, leaves=2, m=OAK, glass_top=None):
    """door leaves knifed into the massing wall (OAK pane) + stiles, rails and a raised panel per leaf"""
    a = wd / 2
    pane(det, fr, [(sc - a, z0), (sc + a, z0), (sc + a, z1), (sc - a, z1)], 0.03, m)
    lw = wd / leaves
    for i in range(leaves):
        l0 = sc - a + i * lw
        box(det, fr, l0 + 0.12, l0 + lw - 0.12, 0.0, 0.05, z0 + 0.25, z0 + 0.45 * (z1 - z0), m)
        box(det, fr, l0 + 0.12, l0 + lw - 0.12, 0.0, 0.05, z0 + 0.52 * (z1 - z0), z1 - 0.25, m)
    if leaves > 1:
        box(det, fr, sc - 0.03, sc + 0.03, 0.0, 0.06, z0, z1, IRON)


def lamp(det, u, v, z0, h=1.75, r=0.21):
    """globe lamp on a post (the portico cheek blocks, Street View Nov 2024)"""
    vfrustum(det, u, v, 0.12, 0.08, 8, z0, z0 + 0.25, IRON)
    vfrustum(det, u, v, 0.05, 0.05, 6, z0 + 0.25, z0 + h, IRON)
    vfrustum(det, u, v, 0.08, r, 8, z0 + h, z0 + h + r, LIME)
    vfrustum(det, u, v, r, 0.07, 8, z0 + h + r, z0 + h + 2 * r, LIME)


def wall_light(det, fr, s, z):
    box(det, fr, s - 0.12, s + 0.12, 0.0, 0.22, z - 0.15, z + 0.15, IRON)


def new_massing_obj(name, mb):
    old = bpy.data.objects.get(name)
    if old is not None:
        me = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    ob = mb.mesh(name, MCOLL)
    ob["cm_massing"] = 1
    return ob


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


KEYS = ("FACADE_W", "FACADE_S", "FACADE_E", "FACADE_N", "ROOFS", "WINDOW_DETAIL", "TRIM_DETAIL", "PORTICO_DETAIL",
        "RAIL_DETAIL")
COLLS = {k: coll_of(f"{PARENT}_{k}") for k in KEYS}
B = {k: MB() for k in COLLS}
FW, FS, FE, FN, RF = B["FACADE_W"], B["FACADE_S"], B["FACADE_E"], B["FACADE_N"], B["ROOFS"]
WD, TD, PD, RD = B["WINDOW_DETAIL"], B["TRIM_DETAIL"], B["PORTICO_DETAIL"], B["RAIL_DETAIL"]
SIGNS = []          # (name, MB, props)

# ================================================================== MASSING ADJUSTMENTS
# materials: fold into the 8 above
REMAP = {"MAT_MetalGrey": MROOF, "MAT_RoofMembraneDark": MEMB}
for o in MCOLL.objects:
    if o.type != "MESH":
        continue
    me = o.data
    for i, slot in enumerate(me.materials):
        nm = slot.name if slot else None
        new = REMAP.get(nm)
        if nm == "MAT_CastStone":
            new = BRICK if o.name.startswith("M_Hall") else LIME
        if o.name.startswith(("M_ConnA", "M_ConnB")) and nm == "MAT_BuffBrick":
            new = LIME                                   # smooth light ashlar connectors (Street View Nov 2024)
        if new:
            me.materials[i] = bpy.data.materials[new]
for nm in ("MAT_MetalGrey", "MAT_RoofMembraneDark", "MAT_CastStone"):
    m_ = bpy.data.materials.get(nm)
    if m_ is not None and m_.users == 0:
        bpy.data.materials.remove(m_)

# the sanctuary's west wall (temple front behind the columns) is limestone, not brick
_ms_obj = bpy.data.objects["M_Sanctuary"]
_me = _ms_obj.data
if LIME not in [m_.name for m_ in _me.materials]:
    _me.materials.append(bpy.data.materials[LIME])
_li = [m_.name for m_ in _me.materials].index(LIME)
_wdir = Vector((-C_, -S_, 0.0))
for p in _me.polygons:
    if p.normal.dot(_wdir) > 0.99:
        p.material_index = _li
_me.update()

# columns: 16-sided shafts with entasis (bases and capitals are PORTICO_DETAIL)
Z_SH0, Z_SH1 = PORCH_TOP + 0.5, 16.05        # shaft between the Attic base (6.9..7.4) and the capital (16.05..16.9)
for k, cv in enumerate(COL_V, 1):
    # one closed solid (review defect 6: stacked frusta left duplicate inner caps / non-manifold rings): three rings,
    # side quads between them, an n-gon cap at each end
    mb = MB()
    zs_ = [Z_SH0, Z_SH0 + 3.0, Z_SH1]
    rs_ = [0.50, 0.50, 0.43]
    pts_ = [(*W(u_, v_), z_) for z_, r_ in zip(zs_, rs_) for u_, v_ in ngon_pts(COL_U, cv, r_, 16, math.pi / 16)]
    faces_ = [list(range(16)), list(range(32, 48))]
    for ring_ in (0, 16):
        faces_ += [[ring_ + i, ring_ + (i + 1) % 16, ring_ + 16 + (i + 1) % 16, ring_ + 16 + i] for i in range(16)]
    mb.solid(pts_, faces_, LIME)
    new_massing_obj(f"M_Column_{k}", mb)

# acroterion: the pedestal on the pediment apex (lidar max 24.49 is the cross on it, PORTICO_DETAIL)
mb = MB()
plan_box = Fr((0.0, AXV), d=(1.0, 0.0))
box(mb, plan_box, ACRO["u0"] - 0.15, ACRO["u1"] - 0.25, -0.5, 0.5, PORTICO["ridge"] - 0.5, 23.35, LIME)
new_massing_obj("M_Acroterion", mb)

# ================================================================== WEST: TEMPLE FRONT (Dithridge St)
P = PORTICO
fwp = F("W", P["u0"])                 # pediment / entablature face u -398.3 (s = -v)
s_l, s_r, s_ax = -P["v1"], -P["v0"], -AXV        # 12.3 .. 33.0, axis 22.65
EAVE_P, RIDGE_P, SOFF = P["eave"], P["ridge"], P["soffit"]

# architrave: three fasciae + taenia; frieze (SIGN_1); dentil cornice; raking cornices; tympanum cartouche
for fr_, a_, b_ in ((fwp, s_l, s_r), (F("S", P["v0"]), P["u0"], P["u1"]), (F("N", P["v1"]), -P["u1"], -P["u0"])):
    e0 = 0.0 if fr_ is fwp else 0.0
    box(FW, fr_, a_, b_, 0.0, 0.03, SOFF, SOFF + 0.25, LIME)
    box(FW, fr_, a_, b_, 0.0, 0.06, SOFF + 0.25, SOFF + 0.5, LIME)
    box(FW, fr_, a_, b_, 0.0, 0.09, SOFF + 0.5, SOFF + 0.75, LIME)
    box(FW, fr_, a_, b_, 0.0, 0.13, SOFF + 0.75, SOFF + 0.85, LIME)
    ext_wz(FW, fr_, [(0.0, 18.45), (0.24, 18.45), (0.24, 18.62), (0.0, 18.62)], a_, b_, LIME)       # bed / dentil band
    ext_wz(FW, fr_, [(0.0, 18.62), (0.14, 18.62), (0.55, 18.8), (0.55, EAVE_P), (0.0, EAVE_P)], a_ - 0.55, b_ + 0.55,
           LIME)                                                                                       # corona
    n = int((b_ - a_) / 0.24)
    for k in range(n + 1):
        sc = a_ + (b_ - a_) * k / n
        box(TD, fr_, sc - 0.055, sc + 0.055, 0.24, 0.33, 18.47, 18.6, LIME)                          # dentils
rake(FW, fwp, s_l, s_r, EAVE_P, s_ax, RIDGE_P, proj=0.55, t=0.5, over=0.55)
# dentils under the raking cornices
for se in (s_l, s_r):
    k_ = (RIDGE_P - EAVE_P) / abs(s_ax - se)
    for j in range(1, 40):
        sc = se + (s_ax - se) * j / 40
        zc = EAVE_P + k_ * abs(sc - se) - 0.58
        box(TD, fwp, sc - 0.06, sc + 0.06, 0.0, 0.3, zc - 0.07, zc + 0.07, LIME)
# cartouche: oval shield in a wreath with two scrolls (Street View Nov 2024)
zc_t = 20.35
oval = [(s_ax + 0.72 * math.cos(2 * math.pi * k / 12), zc_t + 0.55 * math.sin(2 * math.pi * k / 12)) for k in range(12)]
ext(TD, fwp, oval, 0.0, 0.16, LIME)
oval2 = [(s_ax + 0.45 * math.cos(2 * math.pi * k / 12), zc_t + 0.34 * math.sin(2 * math.pi * k / 12)) for k in range(12)]
ext(TD, fwp, oval2, 0.16, 0.26, LIME)
for sg in (-1, 1):
    ext(TD, fwp, [(s_ax + sg * 0.7, zc_t - 0.35), (s_ax + sg * 1.9, zc_t - 0.55), (s_ax + sg * 1.9, zc_t - 0.32),
                  (s_ax + sg * 0.7, zc_t + 0.05)], 0.0, 0.12, LIME)
# SIGN_1: frieze inscription
sb = MB()
box(sb, fwp, s_l + 0.6, s_r - 0.6, 0.0, 0.035, SOFF + 0.92, 18.38, LIME)
SIGNS.append(("SIGN_1", sb, {"text": "ST. NICHOLAS GREEK ORTHODOX CHURCH", "cm_collide": 0}))
# cross on the apex pedestal
crs = Fr((ACRO["u0"] + 0.35, AXV), d=(0.0, 1.0))
box(PD, crs, -0.07, 0.07, -0.07, 0.07, 23.35, 24.5, IRON)
box(PD, crs, -0.36, 0.36, -0.07, 0.07, 24.0, 24.13, IRON)
# ridge roll on the portico roof
# (ends pulled 0.02 back from the pediment and the back gable faces: review defect 7, flush end caps)
box(RF, Fr((P["u0"], AXV), d=(1.0, 0.0)), 0.02, P["u1"] - P["u0"] - 0.02, -0.12, 0.12, RIDGE_P - 0.06, RIDGE_P + 0.07,
    COPPER)

# Ionic orders: Attic bases and volute capitals on the six columns
for cv in COL_V:
    fc = Fr((COL_U, cv), d=(0.0, -1.0))           # s along -v, w toward -u (the street)
    box(PD, fc, -0.68, 0.68, -0.68, 0.68, PORCH_TOP, PORCH_TOP + 0.22, LIME)            # plinth
    vfrustum(PD, COL_U, cv, 0.64, 0.6, 16, PORCH_TOP + 0.22, PORCH_TOP + 0.34, LIME)    # lower torus
    vfrustum(PD, COL_U, cv, 0.55, 0.53, 16, PORCH_TOP + 0.34, PORCH_TOP + 0.42, LIME)   # scotia
    vfrustum(PD, COL_U, cv, 0.58, 0.52, 16, PORCH_TOP + 0.42, Z_SH0, LIME)              # upper torus
    vfrustum(PD, COL_U, cv, 0.46, 0.53, 16, Z_SH1, Z_SH1 + 0.2, LIME)                   # echinus
    box(PD, fc, -0.74, 0.74, -0.5, 0.5, Z_SH1 + 0.15, Z_SH1 + 0.6, LIME)                # volute bolster
    for sg in (-1, 1):                                                                  # volutes front and back
        for side in (-1, 1):
            cs = sg * 0.6
            pts = [(cs + 0.26 * math.cos(2 * math.pi * j / 10), Z_SH1 + 0.34 + 0.26 * math.sin(2 * math.pi * j / 10))
                   for j in range(10)]
            ext(PD, fc, pts, side * 0.5, side * 0.56, LIME)
    box(PD, fc, -0.7, 0.7, -0.7, 0.7, Z_SH1 + 0.6, SOFF, LIME)                          # abacus

# portico flight (Dithridge sidewalk 4.8 on the axis, 4.2 at the south end) between two cheek blocks with lamps
def sflight(mb, fr, s0, s1, w_start, z_top, n, z_foot, tread=0.34, label="", gfun=None, ext_clear=None, chunk=2.4):
    """n equal risers from z_top down to z_foot (the DEM smooths the real steps into a ramp, so flight() would put a
    landing in them); where the walk falls lower across the width the flight carries on down in that part"""
    gf = gfun or grade
    rise = (z_top - z_foot) / n
    out, clr = [], []
    for k in range(1, n + 1):
        w0, w1 = w_start + (k - 1) * tread, w_start + k * tread
        top = z_top - k * rise
        gl = min(gf(*fr.uv(s_, w_)) for s_ in np.linspace(s0, s1, 9) for w_ in (w0, w1))
        box(mb, fr, s0, s1, w0, w1, min(gl, top) - 0.4, top, LIME)
        out.append((w0, w1, top))
        clr.append(top - max(gf(*fr.uv(s_, w_)) for s_ in np.linspace(s0, s1, 9) for w_ in np.linspace(w0, w1, 4)))
    foot = w_start + n * tread
    nch = max(1, int(round((s1 - s0) / chunk)))
    extra = 0
    for c in range(nch):
        c0, c1 = s0 + (s1 - s0) * c / nch, s0 + (s1 - s0) * (c + 1) / nch
        gl = lambda w_: max(gf(*fr.uv(s_, w_)) for s_ in np.linspace(c0, c1, 4))
        z, w = out[-1][2], foot
        while z - gl(w + 0.15) > 0.2 and extra < 40:
            if ext_clear is not None and z - rise < max(gl(w), gl(w + tread)) + ext_clear:
                break                                   # the tread would lie at grade: the last riser goes to the walk
            box(mb, fr, c0, c1, w, w + tread, gl(w + tread) - 0.4, z - rise, LIME)
            z, w, extra = z - rise, w + tread, extra + 1
    print(f"straight flight {label}: {n} risers of {rise:.3f} to {z_foot:.2f} at w {foot:.2f}, {extra} extra treads, "
          f"tread clearance over the ground {[round(c, 3) for c in clr]}, last riser {out[-1][2] - gf(*fr.uv(0.5 * (s0 + s1), foot + 0.1)):.3f}")
    return out, foot


treads, foot = sflight(FW, fwp, s_l + 1.1, s_r - 1.1, 0.0, PORCH_TOP, 11, grade(*fwp.uv(s_ax, 3.9)), label="portico")
for c0, c1 in ((s_l, s_l + 1.1), (s_r - 1.1, s_r)):
    gl = gmin_along(fwp, c0, c1, 0.3)
    box(FW, fwp, c0, c1, 0.0, foot, gl - 0.4, PORCH_TOP + 0.7, LIME)
    box(TD, fwp, c0 - 0.06, c1 + 0.06, -0.06, foot + 0.06, PORCH_TOP + 0.7, PORCH_TOP + 0.85, LIME)
    lu, lv = fwp.uv(0.5 * (c0 + c1), 0.55)
    lamp(RD, lu, lv, PORCH_TOP + 0.85)
for s_h in (-COL_V[2], -COL_V[3]):            # two brass handrails on the centre bays
    handrail(RD, fwp, s_h, stair_rail_pts(treads, 0.0, PORCH_TOP), IRON)

# front wall behind the columns (u -394.6, limestone): responds, doors, arched window, outer-bay windows
fwf = F("W", SANCT["u0"])
for cv in [COL_V[0], COL_V[1], COL_V[4], COL_V[5]] + [SANCT["v0"] + 0.5, SANCT["v1"] - 0.5]:
    sc = -cv
    zb = PORCH_TOP if -33.0 <= cv <= -12.3 else grade(SANCT["u0"] - 0.5, cv) - 0.3
    box(FW, fwf, sc - 0.48, sc + 0.48, 0.0, 0.22, zb, SOFF, LIME)
    box(TD, fwf, sc - 0.58, sc + 0.58, 0.0, 0.3, zb, PORCH_TOP + 0.35, LIME)
    box(TD, fwf, sc - 0.6, sc + 0.6, 0.0, 0.32, SOFF - 0.45, SOFF, LIME)
# centre: panelled double doors, side lights, transom, cornice; the great arched window over them
plank_door(WD, fwf, s_ax, 2.0, PORCH_TOP, PORCH_TOP + 3.3, 2)
rect_win(WD, fwf, s_ax, 2.0, PORCH_TOP + 3.45, PORCH_TOP + 4.0, 3, sur=0.0, proj=0.0, sill=False)
box(WD, fwf, s_ax - 1.0, s_ax + 1.0, 0.0, 0.1, PORCH_TOP + 3.3, PORCH_TOP + 3.45, LIME)
for sg in (-1, 1):
    rect_win(WD, fwf, s_ax + sg * 1.72, 0.62, PORCH_TOP + 0.9, PORCH_TOP + 3.3, 1, sur=0.0, proj=0.0, sill=True)
    box(WD, fwf, s_ax + sg * 1.3 - 0.18, s_ax + sg * 1.3 + 0.18, 0.0, 0.18, PORCH_TOP, PORCH_TOP + 4.0, LIME)
    box(WD, fwf, s_ax + sg * 2.18 - 0.16, s_ax + sg * 2.18 + 0.16, 0.0, 0.16, PORCH_TOP, PORCH_TOP + 4.0, LIME)
box(WD, fwf, s_ax - 2.5, s_ax + 2.5, 0.0, 0.2, PORCH_TOP + 4.0, PORCH_TOP + 4.3, LIME)
box(WD, fwf, s_ax - 2.65, s_ax + 2.65, 0.0, 0.38, PORCH_TOP + 4.3, PORCH_TOP + 4.55, LIME)
arch_win(WD, fwf, s_ax, 1.7, 11.75, 13.3, sur=0.32, proj=0.15, lights=4, fan=6, transom=True, mull=LIME)
# outer bays: pedimented lower window, plain upper window
for sc in (-(AXV - 7.0), -(AXV + 7.0)):
    rect_win(WD, fwf, sc, 1.1, 8.0, 10.4, 2, hood="ped", transom=9.7)
    rect_win(WD, fwf, sc, 1.1, 13.3, 14.7, 2, hood="flat")
# dark landscape plaque right of the doors (gold Greek lettering, Street View Nov 2024, Dithridge pano heading 40),
# top ~0.3 below the door head, and the carved cartouche (open book) directly above it (review defect 3)
PLQ_S = -(-25.9)
pb = MB()
box(pb, fwf, PLQ_S - 0.675, PLQ_S + 0.675, 0.0, 0.04, 9.35, 9.87, IRON)
SIGNS.append(("SIGN_4", pb, {"text": "ΑΓΙΟΣ ΝΙΚΟΛΑΟΣ\n^ΕΛΛΗΝΙΚΟΣ ΟΡΘΟΔΟΞΟΣ\n^ΚΑΘΕΔΡΙΚΟΣ ΝΑΟΣ", "cm_collide": 0}))
ext(TD, fwf, [(PLQ_S + 0.35 * math.cos(2 * math.pi * k / 8), 10.42 + 0.36 * math.sin(2 * math.pi * k / 8))
              for k in range(8)], 0.0, 0.12, LIME)

# ================================================================== WEST: CONNECTORS (glass entrance No. 419, ashlar block)
fcg = F("W", CONN_A["u0"])                          # glass wall u -392.85, s = -v 4.0 .. 10.85
gs0, gs1 = -CONN_A["v1"], -CONN_A["v0"]
SILL_G = 6.70                                       # lidar ground at the doors 6.63, runtime terrain up to 6.665
# storefront: five bays, the middle three hold the doors; canopy (massing M_EntryCanopyN) over them
gb = np.linspace(gs0, gs1, 6)
for k in range(5):
    pane(WD, fcg, [(gb[k] + 0.05, SILL_G), (gb[k + 1] - 0.05, SILL_G), (gb[k + 1] - 0.05, CANOPY_N["z0"] - 0.05),
                   (gb[k] + 0.05, CANOPY_N["z0"] - 0.05)], 0.03, GLASS)
for s_ in gb:
    box(WD, fcg, s_ - 0.06, s_ + 0.06, 0.0, 0.12, SILL_G, CANOPY_N["z0"], IRON)
box(WD, fcg, gs0, gs1, 0.0, 0.12, SILL_G + 2.15, SILL_G + 2.25, IRON)          # door head / transom bar
for k in (1, 2, 3):
    for sg in (0.25, 0.75):
        sc = gb[k] + sg * (gb[k + 1] - gb[k])
        box(WD, fcg, sc - 0.02, sc + 0.02, 0.0, 0.1, SILL_G + 0.95, SILL_G + 1.05, IRON)   # pull bars
# curtain wall: three bays, two floors, dark spandrel at the floor line, coping
cb = np.linspace(gs0, gs1, 4)
for k in range(3):
    for z0_, z1_ in ((9.05, 12.75), (13.05, 16.8)):
        pane(WD, fcg, [(cb[k] + 0.06, z0_), (cb[k + 1] - 0.06, z0_), (cb[k + 1] - 0.06, z1_), (cb[k] + 0.06, z1_)],
             0.03, GLASS)
        box(WD, fcg, cb[k], cb[k + 1], 0.0, 0.1, 0.5 * (z0_ + z1_) - 0.04, 0.5 * (z0_ + z1_) + 0.04, IRON)
for s_ in cb:
    box(WD, fcg, s_ - 0.07, s_ + 0.07, 0.0, 0.16, 9.0, 16.85, IRON)
box(WD, fcg, gs0, gs1, 0.0, 0.14, 12.75, 13.05, IRON)
box(WD, fcg, gs0, gs1, 0.0, 0.14, 9.0, 9.05, IRON)
box(FW, fcg, gs0 - 0.0, gs1, -0.2, 0.18, 16.85, CONN_A["top"] + 0.08, IRON)
# "419" on the canopy fascia
fcn = F("W", CANOPY_N["u0"])
sb = MB()
box(sb, fcn, -CANOPY_N["v1"] + 2.1, -CANOPY_N["v1"] + 3.1, 0.0, 0.03, CANOPY_N["z0"] + 0.06, CANOPY_N["top"] - 0.06, IRON)
SIGNS.append(("SIGN_3", sb, {"text": "419", "cm_collide": 0}))
# landing, five-step flight and planters
LAND_U = -397.3                                     # landing out to where the walk starts to fall (runtime terrain 6.45)
box(FW, fcg, gs0, gs1, 0.0, CONN_A["u0"] - LAND_U, gmin_along(fcg, gs0, gs1, 2.0) - 0.4, SILL_G, LIME)
fgs = F("W", LAND_U)
# equal risers of 0.16 on 0.42 treads from the 6.70 landing (the walk falls ~0.3/m here and ~0.15 across the width,
# north side higher), carried on down where the walk is lower; every tread stays >= 3 cm above the runtime terrain and
# none lies at grade (review defect 4: treads were 6-7 cm under it and the landing within 2 cm of it)
g_tr, g_foot = sflight(FW, fgs, gs0 + 0.6, gs1 - 0.45, 0.0, SILL_G, 3, SILL_G - 0.48, tread=0.42, label="glass entrance",
                       gfun=gr, ext_clear=0.03, chunk=0.75)
handrail(RD, fgs, 0.5 * (gs0 + gs1) + 0.3, stair_rail_pts(g_tr, -0.5, SILL_G), IRON)
for c0, c1, w0_ in ((gs0 - 1.0, gs0 + 0.6, LAND_U - CONN_B_SCREEN["u0"]), (gs1 - 0.45, gs1 + 1.15, -2.4)):
    gl = gmin_along(fgs, c0, c1, 0.5 * g_foot)
    box(FW, fgs, c0, c1, w0_, g_foot, gl - 0.4, SILL_G + 0.65, LIME)
    box(TD, fgs, c0 - 0.05, c1 + 0.05, w0_, g_foot + 0.05, SILL_G + 0.65, SILL_G + 0.75, LIME)

# ashlar block (M_ConnB_Screen, u -394.5): coping and the name in applied letters (SIGN_2)
fsb = F("W", CONN_B_SCREEN["u0"])
bs0, bs1 = -CONN_B_SCREEN["v1"], -CONN_B_SCREEN["v0"]
box(FW, fsb, bs0, bs1 + 0.0, -0.95, 0.08, CONN_B_SCREEN["top"] - 0.15, CONN_B_SCREEN["top"] + 0.06, LIME)
sb = MB()
box(sb, fsb, -1.2, 2.9, 0.0, 0.03, 9.45, 11.4, LIME)
SIGNS.append(("SIGN_2", sb, {"text": "ST. NICHOLAS GREEK\nORTHODOX CATHEDRAL\n^COMMUNITY CENTER", "cm_collide": 0}))

# ================================================================== SOUTH (Forbes Ave)
fs = F("S", SANCT["v0"])              # sanctuary south wall v -34.45, s = u
FB0, FB1 = SANCT["u0"], FRONT_BAY["u1"]          # limestone front bay -394.6 .. -389.5
PAV0, PAV1, PAVC = -376.4, -369.4, -372.9        # brick pavilion under the cornice at the nave's east end
WTAB = 7.6                                       # top of the rusticated basement (cap to 7.85)
BIG = dict(sc=-383.2, a=3.0, z0=9.4, zs=13.3)
bw_s = [-392.9, -386.6, -384.2, -381.8, -378.9]
holes = [(s_ - 0.45, s_ + 0.45, 4.9, 5.9) for s_ in bw_s]
SDOOR = -390.6
g_sd = gr_max(F("S", SANCT["v0"]), SDOOR - 0.6, SDOOR + 0.6, 0.05, 0.5)
holes.append((SDOOR - 0.48, SDOOR + 0.48, g_sd + 0.02, g_sd + 2.15))
rustic(FS, fs, FB0, PAV0, WTAB, holes)
for s_ in bw_s:
    basement_win(WD, fs, s_, 4.9, 5.9)
plank_door(WD, fs, SDOOR, 0.96, g_sd + 0.02, g_sd + 2.15, 1)
box(FS, fs, SDOOR - 0.6, SDOOR + 0.6, 0.0, 0.5, g_sd - 0.3, g_sd + 0.02, LIME)                  # door step
ext(WD, fs, [(SDOOR - 0.75, g_sd + 2.3), (SDOOR + 0.75, g_sd + 2.3), (SDOOR, g_sd + 2.75)], 0.0, 0.85, LIME)
box(WD, fs, SDOOR - 0.75, SDOOR + 0.75, 0.0, 0.85, g_sd + 2.15, g_sd + 2.3, LIME)               # gabled hood
# front bay: limestone ashlar over the base, pedimented lower window, plain upper window, quoins at the corner
fb_c = -392.05
fb_holes = [(fb_c - 0.6, fb_c + 0.6, 8.7, 11.0), (fb_c - 0.6, fb_c + 0.6, 13.2, 14.9)]
clad(FS, fs, FB0, FB1, WTAB + 0.25, 17.75, 0.0, 0.2, fb_holes, LIME)
rect_win(WD, fs, fb_c, 1.2, 8.7, 11.0, 2, reveal=0.2, hood="ped", transom=10.3)
rect_win(WD, fs, fb_c, 1.2, 13.2, 14.9, 2, reveal=0.2, hood="flat")
box(FS, fs, FB0, FB0 + 0.8, 0.2, 0.3, WTAB + 0.25, 17.75, LIME)                               # corner pilaster
box(FS, fs, FB1 - 0.35, FB1, 0.0, 0.3, WTAB + 0.25, 17.75, LIME)
# the great round-arched stained-glass window in the nave wall
arch_win(WD, fs, BIG["sc"], BIG["a"], BIG["z0"], BIG["zs"], sur=0.5, proj=0.2, lights=3, fan=7, transom=True,
         mull=LIME, fan_r0=1.35)
ring(WD, fs, BIG["sc"], 1.27, 1.42, BIG["zs"], BIG["zs"] + 1.27, BIG["zs"] + 1.42, 0.0, 0.12, LIME, 6)
for sg in (-1, 1):                                       # flanking stone piers of the window composition
    box(WD, fs, BIG["sc"] + sg * 3.5 - 0.3, BIG["sc"] + sg * 3.5 + 0.3, 0.0, 0.18, BIG["z0"] - 0.2, BIG["zs"], LIME)
box(FS, fs, -376.75, -376.4, 0.0, 0.14, WTAB + 0.25, 17.75, BRICK)                          # pilaster strip
# pavilion (pedimented, brick on a stone base, quoins), projecting 0.3 under the nave cornice
PV = dict(w=0.3, eave=14.2, apex=15.75)
pav_low = [(-374.4 - 0.45, -374.4 + 0.45, 4.9, 5.9), (-371.4 - 0.45, -371.4 + 0.45, 4.9, 5.9)]
clad(FS, fs, PAV0, PAV1, gmin_along(fs, PAV0, PAV1) - 0.3, WTAB, 0.0, PV["w"] + 0.08, pav_low, LIME)
box(FS, fs, PAV0 - 0.05, PAV1 + 0.05, 0.0, PV["w"] + 0.18, WTAB, WTAB + 0.25, LIME)
for s_ in (-374.4, -371.4):
    basement_win(WD, fs, s_, 4.9, 5.9)
pv_holes = [(PAVC - 0.7, PAVC + 0.7, 7.8, 9.7), arch_hole(PAVC, 0.65, 11.0, 12.5)]
clad(FS, fs, PAV0, PAV1, WTAB + 0.25, PV["eave"] - 0.55, 0.0, PV["w"], pv_holes, BRICK)
arch_fills(FS, fs, [(PAVC, 0.65, 12.5)], 0.0, PV["w"], BRICK)
ext(FS, fs, [(PAV0, PV["eave"] - 0.55), (PAV1, PV["eave"] - 0.55), (PAV1, PV["eave"]), (PAVC, PV["apex"]),
             (PAV0, PV["eave"])], 0.0, PV["w"], BRICK)
cornice(FS, TD, Fr(fs.uv(0, PV["w"]), d=(1.0, 0.0)), PAV0, PAV1, PV["eave"], proj=0.35, frieze=False)
rake(FS, Fr(fs.uv(0, PV["w"]), d=(1.0, 0.0)), PAV0, PAV1, PV["eave"], PAVC, PV["apex"], proj=0.35, t=0.35, over=0.35)
rect_win(WD, fs, PAVC, 1.4, 7.8, 9.7, 2, reveal=PV["w"], transom=9.1)
arch_win(WD, fs, PAVC, 0.65, 11.0, 12.5, sur=0.22, reveal=PV["w"], lights=2, transom=True)
for se, sg in ((PAV0, 1), (PAV1, -1)):
    quoins(FS, fs, se, sg, WTAB + 0.25, PV["eave"] - 0.6, PV["w"], PV["w"] + 0.06)
# nave cornice (limestone, modillions, copper gutter) along the whole south wall
cornice(FS, TD, fs, SANCT["u0"], SANCT["u1"], SANCT["cornice"], proj=0.4, gut=True)

# east wing, south face v -34.3: flat-corniced middle, pedimented east pavilion (massing M_EastGable)
fws = F("S", WING["v0"])
MID_C, GB_C = -366.8, -361.2
d_s = [-362.6, -359.7]
g_w = grade(-363.0, WING["v0"] - 0.6)
ARCH_D = dict(sc=MID_C, a=0.65, z0=max(gr(MID_C, WING["v0"] - 0.2), gr(MID_C, WING["v0"] - 0.6)) + 0.03, zs=6.65)
w_holes = [arch_hole(ARCH_D["sc"], ARCH_D["a"], ARCH_D["z0"], ARCH_D["zs"])]
w_holes += [(s_ - 0.5, s_ + 0.5, gr_max(fws, s_ - 0.6, s_ + 0.6, 0.05, 0.45) + 0.03, 6.1) for s_ in d_s]
rustic(FS, fws, WING["u0"], WING["u1"], 7.4, w_holes)
arch_fills(FS, fws, [(ARCH_D["sc"], ARCH_D["a"], ARCH_D["zs"])], 0.0, 0.12, LIME)
plank_door(WD, fws, MID_C, 1.3, ARCH_D["z0"], 6.4, 2)
arch_win(WD, fws, MID_C, 0.65, 6.45, ARCH_D["zs"], sur=0.25, reveal=0.12, lights=2, fan=0, sill=False)
for s_ in d_s:
    gd = gr_max(fws, s_ - 0.6, s_ + 0.6, 0.05, 0.45)
    plank_door(WD, fws, s_, 1.0, gd + 0.03, 6.1, 2)
    box(WD, fws, s_ - 0.62, s_ + 0.62, 0.0, 0.24, 6.1, 6.32, LIME)
    box(FS, fws, s_ - 0.6, s_ + 0.6, 0.0, 0.45, gd - 0.3, gd + 0.03, LIME)
rect_win(WD, fws, MID_C, 1.5, 11.0, 12.9, 2, hood="flat")
rect_win(WD, fws, GB_C, 1.4, 7.8, 9.7, 2, transom=9.1)
arch_win(WD, fws, GB_C, 0.65, 11.0, 12.5, sur=0.22, lights=2, transom=True)
for se, sg in ((WING["u0"], 1), (WING_GABLE["u0"], 1), (WING["u1"], -1)):
    quoins(FS, fws, se, sg, 7.65, 13.5, 0.0, 0.07)
cornice(FS, TD, fws, WING["u0"], WING["u1"], WING_GABLE["eave"], proj=0.35, frieze=False)
rake(FS, fws, WING_GABLE["u0"], WING["u1"], WING_GABLE["eave"], WING_GABLE["uc"], WING_GABLE["ridge"], proj=0.35,
     t=0.35, over=0.35)
ext(TD, fws, [(GB_C - 0.38, 14.6), (GB_C + 0.38, 14.6), (GB_C + 0.38, 15.0), (GB_C - 0.38, 15.0)], 0.0, 0.08, LIME)

# ================================================================== EAST (service lot)
fe = F("E", WING["u1"])               # wing east wall u -357.7, s = v
e_bw = [-30.5, -26.0, -17.5, -12.8]
e_holes = [(s_ - 0.45, s_ + 0.45, 5.75, 6.75) for s_ in e_bw]
rustic(FE, fe, WING["v0"], WING["v1"], 7.4, e_holes)
for s_ in e_bw:
    basement_win(WD, fe, s_, 5.75, 6.75)
for s_ in (-31.4, -13.0):
    rect_win(WD, fe, s_, 1.3, 7.9, 9.8, 2, transom=9.2)
    arch_win(WD, fe, s_, 0.62, 11.0, 12.5, sur=0.22, lights=2, transom=True)
arch_win(WD, fe, -22.0, 1.4, 10.0, 11.85, sur=0.28, lights=3, fan=5, transom=True, mull=LIME, fan_r0=0.45)
for s_ in (-23.3, -20.7):
    rect_win(WD, fe, s_, 1.0, 7.9, 9.4, 1, hood="flat")
quoins(FE, fe, WING["v0"], 1, 7.65, 13.5, 0.0, 0.07)
cornice(FE, TD, fe, WING["v0"], WING["v1"], WING_GABLE["eave"], proj=0.35, frieze=False)
# black steel fire escape (Street View Nov 2020, east lot, headings 230 / 265; review defect 5): upper landing on the
# north part of the wall (11.8), a flight down southward to a mid landing in front of the great window (10.0), a second
# flight to the lower landing near v -30 (8.5) where the A/C unit hangs; rails, brackets, legs (no collision)
FE_LAND = [(-17.0, -11.0, 11.8), (-23.9, -20.1, 10.0), (-33.0, -26.6, 8.5)]
for s0_, s1_, zp in FE_LAND:
    box(RD, fe, s0_, s1_, 0.05, 1.05, zp - 0.08, zp, IRON)                          # grating
    box(RD, fe, s0_, s1_, 1.0, 1.05, zp + 0.95, zp + 1.0, IRON)                     # top rail
    box(RD, fe, s0_, s1_, 1.0, 1.05, zp + 0.45, zp + 0.48, IRON)                    # mid rail
    for s_ in np.linspace(s0_, s1_, max(2, int((s1_ - s0_) / 1.3) + 1)):
        box(RD, fe, s_ - 0.025, s_ + 0.025, 1.0, 1.05, zp - 0.08, zp + 0.95, IRON)
    for s_ in (s0_ + 0.1, s1_ - 0.1):                                                # wall brackets (diagonal struts)
        ext(RD, fe, [(s_ - 0.03, zp - 0.08), (s_ + 0.03, zp - 0.08), (s_ + 0.03, zp - 0.7), (s_ - 0.03, zp - 0.7)], 0.0,
            0.06, IRON)
        ext_wz(RD, fe, [(0.0, zp - 0.75), (0.08, zp - 0.75), (0.98, zp - 0.12), (0.9, zp - 0.12)], s_ - 0.03, s_ + 0.03,
               IRON)
for (sa, za), (sb, zb) in (((-17.0, 11.8), (-20.1, 10.0)), ((-23.9, 10.0), (-26.6, 8.5))):
    k_ = (zb - za) / (sb - sa)
    for w0_, w1_ in ((0.08, 0.12), (0.93, 0.97)):                                   # stringers
        ext(RD, fe, [(sa, za - 0.25), (sb, zb - 0.25), (sb, zb), (sa, za)], w0_, w1_, IRON)
    ext(RD, fe, [(sa, za + 0.9), (sb, zb + 0.9), (sb, zb + 0.95), (sa, za + 0.95)], 0.97, 1.01, IRON)  # stair rail
    n_ = max(1, int(round((za - zb) / 0.19)))
    for j in range(1, n_):                                                           # treads
        zt_ = za - (za - zb) * j / n_
        st_ = sa + (zt_ - za) / k_
        d_ = 0.24 if sa > sb else -0.24                                              # back toward the higher end
        box(RD, fe, min(st_, st_ + d_), max(st_, st_ + d_), 0.12, 0.93, zt_ - 0.03, zt_, IRON)
for sz in (-32.9, -26.7):                                # legs under the lower landing
    box(RD, fe, sz - 0.03, sz + 0.03, 0.98, 1.04, gr(*fe.uv(sz, 1.0)) - 0.1, 8.42, IRON)

# rear block east wall u -358.9 (cream ashlar): two rows of windows, steel service door, vents, coping
fbk = F("E", -358.9)
for s_ in (-7.5, -3.8, -0.2):
    rect_win(WD, fbk, s_, 1.2, 9.6, 11.0, 2, sur=0.1, proj=0.06)
    box(WD, fbk, s_ - 0.15, s_ + 0.15, 0.0, 0.05, 12.2, 12.4, IRON)
rect_win(WD, fbk, -7.5, 1.2, 6.5, 7.7, 2, sur=0.1, proj=0.06)
g_bd = gr_max(fbk, -4.5, -3.1, 0.05, 1.2)
plank_door(WD, fbk, -3.8, 1.0, g_bd + 0.03, g_bd + 2.13, 1, m=IRON)
box(FE, fbk, -4.5, -3.1, 0.0, 1.2, g_bd - 0.3, g_bd + 0.03, LIME)
wall_light(RD, fbk, -3.0, g_bd + 2.5)
box(RF, fbk, -9.8, 1.2, -0.3, 0.06, BACK_TOP - 0.15, BACK_TOP + 0.08, LIME)

# ================================================================== NORTH + HALL
fn = F("N", SANCT["v1"])              # sanctuary north wall v -10.85, s = -u
clad(FN, fn, -CONN_A["u0"], -SANCT["u0"], 7.85, 17.75, 0.0, 0.2, [], LIME)                   # front-bay strip
cornice(FN, TD, fn, -SANCT["u1"], -SANCT["u0"], SANCT["cornice"], proj=0.4, gut=True)
fse = F("E", SANCT["u1"])             # sanctuary east wall above the wing
cornice(FE, TD, fse, SANCT["v0"], SANCT["v1"], SANCT["cornice"], proj=0.4, gut=True)
fsw = F("W", SANCT["u0"])             # front corner piers beyond the portico: cornice return
for a_, b_ in ((-SANCT["v1"], -P["v1"]), (-P["v0"], -SANCT["v0"])):
    cornice(FW, TD, fsw, a_, b_, SANCT["cornice"], proj=0.4, mod=False, ext_ends=False)

# hall (split-face block): north door under the canopy, east door, metal coping
hn = Fr((HALL_RING[2][0], HALL_RING[2][1]), (HALL_RING[3][0], HALL_RING[3][1]))   # north edge, s from the NE corner
he = Fr((HALL_RING[1][0], HALL_RING[1][1]), (HALL_RING[2][0], HALL_RING[2][1]))   # east edge, s from the SE corner
hw_ = Fr((HALL_RING[3][0], HALL_RING[3][1]), (HALL_RING[0][0], HALL_RING[0][1]))  # west edge
# north wall (Filmore St lot): plain block wall, a single steel door ~1.1 m from the NW corner and three wall lights
# (Street View Nov 2020 and Nov 2024, 4536 Filmore St). No canopy: the lidar's "canopy" was a parked van (review defect 1).
HD = -381.3
s_hd = HALL_RING[2][0] - HD                    # s from the NE corner (the north edge runs along -u at v 34.0)
g_hd = max(gr(*hn.uv(s_hd + ds_, w_)) for ds_ in (-0.5, 0.0, 0.5) for w_ in (0.05, 0.5, 1.0))
plank_door(WD, hn, s_hd, 1.0, g_hd + 0.03, g_hd + 2.15, 1, m=IRON)
box(WD, hn, s_hd - 0.6, s_hd + 0.6, 0.0, 0.08, g_hd + 2.15, g_hd + 2.25, IRON)              # head
for sg in (-1, 1):
    box(WD, hn, s_hd + sg * 0.55 - 0.05, s_hd + sg * 0.55 + 0.05, 0.0, 0.08, g_hd + 0.03, g_hd + 2.2, IRON)
box(FN, hn, s_hd - 0.7, s_hd + 0.7, 0.0, 1.0, g_hd - 0.3, g_hd + 0.03, LIME)                # flush slab
for u_l in (-381.3, -370.0, -360.5):
    s_l_ = HALL_RING[2][0] - u_l
    wall_light(RD, hn, s_l_, (g_hd if u_l == HD else gr(*hn.uv(s_l_, 0.5))) + 2.55)
E_HD = 27.0
g_he = max(gr(*he.uv(E_HD + ds_, w_)) for ds_ in (-0.95, 0.0, 0.95) for w_ in (0.05, 0.7, 1.4))
plank_door(WD, he, E_HD, 1.9, g_he + 0.03, g_he + 2.15, 2, m=LIME)
box(WD, he, E_HD - 1.02, E_HD + 1.02, 0.0, 0.08, g_he + 2.15, g_he + 2.27, IRON)
box(FE, he, E_HD - 1.6, E_HD + 1.6, 0.0, 1.4, g_he - 0.3, g_he + 0.03, LIME)
wall_light(RD, he, E_HD + 1.5, g_he + 2.55)


def hall_z(u, v):
    z_s, z_n, v_s, v_n = HALL_Z
    return z_s + (z_n - z_s) * (v - v_s) / (v_n - v_s)


for fr_ in (hn, he, hw_):
    L = fr_.L
    a0, a1 = fr_.uv(0.0, 0.0), fr_.uv(L, 0.0)
    za_, zb_ = hall_z(*a0), hall_z(*a1)
    ext(RF, fr_, [(-0.06, za_ - 0.3), (L + 0.06, zb_ - 0.3), (L + 0.06, zb_ + 0.08), (-0.06, za_ + 0.08)], -0.3, 0.07,
        MROOF)

# ================================================================== ROOFS
# copper ridge rolls on the front-bay gable and the deck monitor, chimney cap, balustrade / attic copings
fb_ = FRONT_BAY
# front-bay roll starts inside the attic coping (u -393.4) and stops 0.02 short of the deck edge (review defect 7)
box(RF, Fr((-393.45, AXV), d=(1.0, 0.0)), 0.0, fb_["u1"] + 393.45 - 0.02, -0.12, 0.12, fb_["ridge"] - 0.06,
    fb_["ridge"] + 0.07, COPPER)
mo = MONITOR
box(RF, Fr((mo["u0"], AXV - 0.1), d=(1.0, 0.0)), -0.2, mo["u1"] - mo["u0"] + 0.2, -0.13, 0.13, mo["ridge"] - 0.06,
    mo["ridge"] + 0.07, COPPER)
ch = CHIMNEY
box(RF, Fr((ch["u0"], ch["v0"]), d=(1.0, 0.0)), -0.12, ch["u1"] - ch["u0"] + 0.12, -(ch["v1"] - ch["v0"]) - 0.12, 0.12,
    ch["top"] - 0.1, ch["top"] + 0.12, LIME)
fat = F("W", SANCT["u0"])
box(RF, fat, -SANCT["v1"], -SANCT["v0"], -1.2, 0.08, NS["ATTIC_TOP"] - 0.1, NS["ATTIC_TOP"] + 0.1, LIME)
for v0_, v1_ in ((-12.4, -11.9), (2 * AXV + 11.9, 2 * AXV + 12.4)):
    fbl = Fr((-393.5, v0_), d=(1.0, 0.0))
    box(RF, fbl, -0.08, 4.58, -(v1_ - v0_) - 0.1, 0.1, NS["BAL_TOP"] - 0.05, NS["BAL_TOP"] + 0.12, LIME)
    box(RF, fbl, -0.05, 4.55, -(v1_ - v0_) - 0.06, 0.06, SANCT["cornice"], SANCT["cornice"] + 0.3, LIME)
    for k in range(9):                                 # balusters standing proud on both faces
        s_ = 0.35 + k * 0.48
        for w0_, w1_ in ((0.0, 0.06), (-(v1_ - v0_) - 0.06, -(v1_ - v0_))):
            box(TD, fbl, s_ - 0.09, s_ + 0.09, w0_, w1_, SANCT["cornice"] + 0.35, NS["BAL_TOP"] - 0.15, LIME)

# ================================================================== knife the panes, build objects


for mb_, fr_, poly_, w_, m_ in knife_panes():
    pane_loose(mb_, fr_, poly_, max(w_, 0.15), m_)

# ================================================================== build objects
DETAIL = {"WINDOW_DETAIL", "TRIM_DETAIL", "PORTICO_DETAIL", "RAIL_DETAIL"}
for k, mb in B.items():
    mb.mesh(f"{PARENT}_{k}", COLLS[k])
for k in DETAIL:
    COLLS[k]["cm_collide"] = 0
for name, mb, props in SIGNS:
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    mb.mesh(name, COLLS["TRIM_DETAIL"], props)

tris = 0
for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive):
    for o in c.objects:
        if o.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
mats = {s.material.name for c in [bpy.data.collections[PARENT]] + list(bpy.data.collections[PARENT].children_recursive)
        for o in c.objects if o.type == "MESH" for s in o.material_slots if s.material}
print(f"facades: model triangles {tris}, materials {sorted(mats)}")
bpy.ops.wm.save_mainfile()

"""Oakland Post Office (USPS Oakland Station, 345-347 S Bouquet St; not CMU), PASS 2: facades, roofs, entrances.
Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/oakland_post_office.blend \
        --python blender/reference/oakland_post_office/src/facades.py

1. re-execs massing.py in-process (no verify, no save), then rebuilds M_Front / M_Main as inset volumes (MASS_IN =
   0.30 m = the parapet width behind every wall that carries openings), so each opening has a real reveal. The
   front block's NW party wall and the rear step wall stay on the wall line. The massing stays closed (shadow proxy);
2. wall slabs on the measured wall lines, tiled around the window / door holes, with full-depth reveals back to the
   inset massing: painted render (MAT_Stucco) on the two-storey Bouquet St front block, white-painted brick
   (MAT_PaintedMasonry) on the work-room block;
3. S Bouquet St face (Street View Nov 2022, head-on pano opposite No. 345): 11 upper openings (8 single double-hung
   windows, one two-light window, two glass-block panels), and on the ground floor NW -> SE: a blue single door and a
   blue double door with transoms, a window, a two-light storefront, four glass-block panels, the aluminium public
   door with transom and lamp, and the recessed SE corner bay with a blue double door. The three-line lettering
   (SIGN_1), the emblem plaque (SIGN_2), the drip line at 1.16 and the frieze line at 3.56, the coping lip;
4. SE end: render dado, a steel service door under the canopy; dock wall: three at-grade overhead doors with lamps;
   canopy: steel beams under the soffit, knee braces at the posts (Street View Bouquet St, Mar 2025);
5. work-room NW / NE faces: a row of small high clerestory windows (Street View Joncaire St, Mar 2025); the Joncaire
   tip: the garage door with its rusted steel lintel and lamp;
6. roof: small vents; the flagpole on the SE end wall; box UVs (1 unit = 1 m); report; save.

Plan frame (massing.py): grid G rotated +53.4 deg; u NE (S Bouquet St -> Yarrow Way), v NW (truck lot -> Joncaire St).
Face-local frame per elevation: s along the face, w outward from the wall line, z up.
Imagery is reference only (nothing saved or traced).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP = "oakland_post_office", "OAKLAND_POST_OFFICE"
SRC = ROOT / f"blender/reference/{SLUG}/src"

NS = {"__name__": "__v__", "__file__": str(SRC / "massing.py")}       # "__v__" skips massing's verify + save
exec((SRC / "massing.py").read_text(encoding="utf-8"), NS)
G, ground_min = NS["G"], NS["ground_min"]
U_FRONT, U_STEP, V_NW = NS["U_FRONT"], NS["U_STEP"], NS["V_NW"]
V_FRONT_SE, V_MAIN_SE, U_MAIN_JOG, V_MAIN_SE2 = NS["V_FRONT_SE"], NS["V_MAIN_SE"], NS["U_MAIN_JOG"], NS["V_MAIN_SE2"]
U_TIP, V_TIP, U_TIP_NW = NS["U_TIP"], NS["V_TIP"], NS["U_TIP_NW"]
Z_FDECK, Z_FPAR, Z_MDECK, Z_MPAR = NS["Z_FDECK"], NS["Z_FPAR"], NS["Z_MDECK"], NS["Z_MPAR"]
Z_CAN, Z_CAN_SOFFIT, V_CAN_SE, U_CAN_W = NS["Z_CAN"], NS["Z_CAN_SOFFIT"], NS["V_CAN_SE"], NS["U_CAN_W"]
u_ne, u_can_ne = NS["u_ne"], NS["u_can_ne"]
NX, NY, X0, Y0, CELL, DZ = NS["NX"], NS["NY"], NS["X0"], NS["Y0"], NS["C"], NS["DZ"]
MASS = bpy.data.collections[TOP + "_MASSING"]


def dem_xy(x, y):
    fx, fy = (x - X0) / CELL, (y - Y0) / CELL
    i, j = int(math.floor(fx)), int(math.floor(fy))
    tx, ty = fx - i, fy - j
    z = lambda a, b: DZ[min(max(b, 0), NY - 1) * NX + min(max(a, 0), NX - 1)]
    return (z(i, j) * (1 - tx) + z(i + 1, j) * tx) * (1 - ty) + (z(i, j + 1) * (1 - tx) + z(i + 1, j + 1) * tx) * ty


def dem_g(u, v):
    return dem_xy(*G(u, v))


# ------------------------------------------------------------------------------------------------ numbers
I = 0.30                       # massing inset behind the wall line (= parapet width, so parapets close the slab tops)
GLASS_REC = 0.12               # window glass behind the wall face
DOOR_W = -0.20                 # door leaves 0.20 behind the wall face (0.10 in front of the inset massing)
# S Bouquet St face (Street View Nov 2022 head-on; a face parallel to the image maps linearly, 31.7 px/m; heights
# scaled between the parapet top 4.75 and the sidewalk; EST +-0.3 m)
UP_Z = (2.17, 3.33)            # upper windows sill / head
UP_RAIL = 2.75                 # meeting rail of the double-hung sashes
GF_HEAD = -0.11                # ground-floor opening heads (one line across the face)
GF_SILL = -1.57                # ground-floor windows / glass block sills
DOOR_TRANSOM = -1.02           # blue doors: leaf head (transom glass above, to GF_HEAD)
PUB_TRANSOM = -0.56            # public door: leaf head
RECESS_HEAD = 0.41             # SE corner bay: recess head (Nov 2022 and Mar 2025 panos)
Z_DRIP = (1.10, 1.20)          # drip line where the lighter upper render meets the grey lower band
Z_FRIEZE = (3.52, 3.58)        # frieze line under the parapet band
SIGN_Z = (0.04, 1.05)          # three-line lettering on the grey band over the ground floor

MATS = {
    "MAT_Glass": ((0.20, 0.27, 0.33), 0.08, 0.0),          # dark window glass (Street View)
    "MAT_GlassBlock": ((0.50, 0.58, 0.60), 0.25, 0.0),     # glass-block panels (ground floor, two upper bays): grey-green, darker than the render
    "MAT_DoorBlue": ((0.07, 0.17, 0.55), 0.45, 0.2),       # USPS-blue steel doors (Street View 2022 / 2025)
}
for n, (rgb, rough, metal) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    if b:
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    m.use_backface_culling = True
STUCCO, BRICK, ROOF, METAL, DARK = "MAT_Stucco", "MAT_PaintedMasonry", "MAT_RoofMembraneDark", "MAT_MetalPanel", "MAT_TrimDark"
GLASS, GBLOCK, BLUE = "MAT_Glass", "MAT_GlassBlock", "MAT_DoorBlue"

# ------------------------------------------------------------------------------------------------ clean previous pass
top = bpy.data.collections[TOP]
for c in list(top.children):
    if c.name != TOP + "_MASSING":
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
for o in list(top.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for me in list(bpy.data.meshes):
    if me.users == 0:
        bpy.data.meshes.remove(me)

COLLS = {}


def coll(key):
    name = f"{TOP}_{key}"
    if name not in COLLS:
        c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
        if c.name not in top.children:
            top.children.link(c)
        COLLS[name] = c
    return COLLS[name]


# ------------------------------------------------------------------------------------------------ mesh builder
class MB:
    """Faces in a local frame mapped to world by mapf(a, b, c) -> Vector."""

    def __init__(s, mapf):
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

    def box(s, a0, a1, b0, b1, z0, z1, m, sides="FBTDLR", m_top=None):
        """Box in the local frame; F = +b face, B = -b, T = top, D = bottom, L = -a, R = +a."""
        if a1 - a0 < 1e-4 or b1 - b0 < 1e-4 or z1 - z0 < 1e-4:
            return
        if "F" in sides: s.face([(a0, b1, z0), (a1, b1, z0), (a1, b1, z1), (a0, b1, z1)], (0, 1, 0), m)
        if "B" in sides: s.face([(a0, b0, z0), (a1, b0, z0), (a1, b0, z1), (a0, b0, z1)], (0, -1, 0), m)
        if "T" in sides: s.face([(a0, b0, z1), (a1, b0, z1), (a1, b1, z1), (a0, b1, z1)], (0, 0, 1), m_top or m)
        if "D" in sides: s.face([(a0, b0, z0), (a1, b0, z0), (a1, b1, z0), (a0, b1, z0)], (0, 0, -1), m)
        if "L" in sides: s.face([(a0, b0, z0), (a0, b1, z0), (a0, b1, z1), (a0, b0, z1)], (-1, 0, 0), m)
        if "R" in sides: s.face([(a1, b0, z0), (a1, b1, z0), (a1, b1, z1), (a1, b0, z1)], (1, 0, 0), m)

    def hexa(s, bot, tp, m, sides="TDS"):
        """Convex 8-point solid: bot / tp are 4 (a, b, z) points each, in the same order around."""
        cen = [sum(p[k] for p in bot + tp) / 8 for k in range(3)]

        def out(pts):
            fc = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
            return tuple(fc[k] - cen[k] for k in range(3))
        if "T" in sides: s.face(list(tp), out(tp), m)
        if "D" in sides: s.face(list(bot), out(bot), m)
        if "S" in sides:
            for i in range(4):
                j = (i + 1) % 4
                q = [bot[i], bot[j], tp[j], tp[i]]
                s.face(q, out(q), m)


def box_uv(me):
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def emit(name, mb, key, collide=True, props=None):
    if not mb.f:
        return None
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in mb.v], [], mb.f)
    for mt in mb.mats:
        me.materials.append(bpy.data.materials[mt])
    for p, mi in zip(me.polygons, mb.m):
        p.material_index = mi
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me)
    bm.free()
    me.update()
    box_uv(me)
    ob = bpy.data.objects.new(name, me)
    coll(key).objects.link(ob)
    if not collide:
        ob["cm_collide"] = 0
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


def plan_map(u, v, z):
    return Vector((*G(u, v), z))


def remove_obj(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


# ================================================================================================ 1. massing edits
def signed_area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def mprism(name, ring_g, z0, z1, mat, roofmat):
    """Closed massing prism over a ring in G (same builder as massing.py), linked into _MASSING."""
    remove_obj(name)
    ring = [G(u, v) for u, v in ring_g]
    if signed_area(ring) < 0:
        ring = ring[::-1]
    if z0 == "ground":
        z0 = ground_min(ring) - 1.0
    mats = [mat] + ([roofmat] if roofmat != mat else [])
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in ring]
    tp = [bm.verts.new((x, y, z1)) for x, y in ring]
    bm.faces.new(bot[::-1])
    ft = bm.faces.new(tp)
    ft.material_index = mats.index(roofmat)
    n = len(ring)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], tp[(i + 1) % n], tp[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mn in mats:
        me.materials.append(bpy.data.materials[mn])
    ob = bpy.data.objects.new(name, me)
    ob["z_base"], ob["z_top"] = round(z0, 2), round(z1, 2)
    MASS.objects.link(ob)
    return ob


def inset_ring(ring, d):
    """CCW ring (G); edge i (ring[i] -> ring[i+1]) moved inward by d[i]; vertices at the offset lines' crossings."""
    n = len(ring)
    lines = []
    for i in range(n):
        p, q = ring[i], ring[(i + 1) % n]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        t = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        lines.append(((p[0] - t[1] * d[i], p[1] + t[0] * d[i]), t))
    out = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        den = t1[0] * t2[1] - t1[1] * t2[0]
        a = ((p2[0] - p1[0]) * t2[1] - (p2[1] - p1[1]) * t2[0]) / den
        out.append((p1[0] + a * t1[0], p1[1] + a * t1[1]))
    return out


remove_obj("M_Front")
remove_obj("M_Main")
# front block: inset on the Bouquet St (SW) and SE faces; NW party wall and the rear step wall stay on the line
mprism("M_Front", [(U_FRONT + I, V_FRONT_SE + I), (U_STEP, V_FRONT_SE + I), (U_STEP, V_NW), (U_FRONT + I, V_NW)],
       "ground", Z_FDECK, STUCCO, ROOF)
MAIN = [(U_STEP, V_MAIN_SE), (U_MAIN_JOG, V_MAIN_SE), (U_MAIN_JOG, V_MAIN_SE2), (u_ne(V_MAIN_SE2), V_MAIN_SE2),
        (U_TIP, V_TIP), (U_TIP_NW, V_NW), (U_STEP, V_NW)]
mprism("M_Main", inset_ring(MAIN, [I, I, I, I, I, I, 0.0]), "ground", Z_MDECK, BRICK, ROOF)


# ================================================================================================ 2. faces
class Face:
    """Face-local frame: s along the face from p0 in direction t, w outward along n (w 0 = wall line)."""

    def __init__(s, key, p0, p1, z0, z1, mat):
        s.key, s.p0, s.z0, s.z1, s.mat = key, p0, z0, z1, mat
        du, dv = p1[0] - p0[0], p1[1] - p0[1]
        s.L = math.hypot(du, dv)
        s.t = (du / s.L, dv / s.L)
        s.n = (s.t[1], -s.t[0])            # right normal = outward for a CCW ring

    def uv(s, a, w):
        return (s.p0[0] + a * s.t[0] + w * s.n[0], s.p0[1] + a * s.t[1] + w * s.n[1])

    def mapf(s, a, w, z):
        return plan_map(*s.uv(a, w), z)

    def grade(s, a, w=0.6):
        return dem_g(*s.uv(a, w))

    def world(s, a, w=0.0):
        return [round(c, 2) for c in G(*s.uv(a, w))]


def tile_wall(mb, F, holes, caps=(), wback=-I):
    """Wall slab: plane w = 0 over 0..L x z0..z1 with rectangular holes (a0, a1, b0, b1[, back]), full-depth reveals
    back to the inset massing, a top cap (under the parapet / coping) and end caps at the listed ends ('0', 'L')."""
    m = F.mat
    zs = sorted({F.z0, F.z1} | {h[k] for h in holes for k in (2, 3) if F.z0 < h[k] < F.z1})
    for za, zb in zip(zs, zs[1:]):
        cov = sorted((h[0], h[1]) for h in holes if h[2] <= za + 1e-6 and h[3] >= zb - 1e-6)
        x = 0.0
        for a0, a1 in cov + [(F.L, F.L)]:
            if a0 - x > 1e-4:
                mb.face([(x, 0, za), (a0, 0, za), (a0, 0, zb), (x, 0, zb)], (0, 1, 0), m)
            x = max(x, a1)
    for h in holes:
        a0, a1, b0, b1 = h[:4]
        wb = h[4] if len(h) > 4 else wback
        mb.face([(a0, wb, b0), (a0, 0, b0), (a0, 0, b1), (a0, wb, b1)], (1, 0, 0), m)     # jambs
        mb.face([(a1, wb, b0), (a1, 0, b0), (a1, 0, b1), (a1, wb, b1)], (-1, 0, 0), m)
        mb.face([(a0, wb, b0), (a1, wb, b0), (a1, 0, b0), (a0, 0, b0)], (0, 0, 1), m)     # sill / floor
        mb.face([(a0, wb, b1), (a1, wb, b1), (a1, 0, b1), (a0, 0, b1)], (0, 0, -1), m)    # head
    mb.face([(0, -I, F.z1), (F.L, -I, F.z1), (F.L, 0, F.z1), (0, 0, F.z1)], (0, 0, 1), m)
    if "0" in caps:
        mb.face([(0, -I, F.z0), (0, 0, F.z0), (0, 0, F.z1), (0, -I, F.z1)], (-1, 0, 0), m)
    if "L" in caps:
        mb.face([(F.L, -I, F.z0), (F.L, 0, F.z0), (F.L, 0, F.z1), (F.L, -I, F.z1)], (1, 0, 0), m)


def frame_box(fr, s0, s1, w, z0, z1, m=DARK, fw=0.06, depth=0.05, ncol=1, transoms=()):
    fr.box(s0, s1, w, w + depth, z0, z0 + fw, m, "FTD")
    fr.box(s0, s1, w, w + depth, z1 - fw, z1, m, "FTD")
    fr.box(s0, s0 + fw, w, w + depth, z0, z1, m, "FR")
    fr.box(s1 - fw, s1, w, w + depth, z0, z1, m, "FL")
    for k in range(1, ncol):
        x = s0 + (s1 - s0) * k / ncol
        fr.box(x - fw / 2, x + fw / 2, w, w + depth, z0, z1, m, "FLR")
    for z in transoms:
        if z0 + 0.05 < z < z1 - 0.05:
            fr.box(s0, s1, w, w + depth, z - fw / 2, z + fw / 2, m, "FTD")


def pane(mb, s0, s1, w, z0, z1, m):
    if s1 - s0 > 1e-3 and z1 - z0 > 1e-3:
        mb.face([(s0, w, z0), (s1, w, z0), (s1, w, z1), (s0, w, z1)], (0, 1, 0), m)


N_WIN = 0


class Elev:
    """Per-elevation builders: wall slab, glass, frames (detail), sills (detail), doors, signs."""

    def __init__(s, F, name):
        s.F, s.name = F, name
        s.holes = []
        s.sh, s.gl, s.fr, s.sl, s.dr, s.dd = (MB(F.mapf) for _ in range(6))

    def window(s, sc, wdt, z0, z1, ncol=1, transoms=(), sill=True, sill_mat=None):
        global N_WIN
        N_WIN += 1
        a0, a1 = sc - wdt / 2, sc + wdt / 2
        s.holes.append((a0, a1, z0, z1))
        pane(s.gl, a0, a1, -GLASS_REC, z0, z1, GLASS)
        frame_box(s.fr, a0, a1, -GLASS_REC, z0, z1, ncol=ncol, transoms=transoms)
        if sill:
            s.sill(a0, a1, z0, sill_mat)

    def glass_block(s, sc, wdt, z0, z1, unit=0.20):
        global N_WIN
        N_WIN += 1
        a0, a1 = sc - wdt / 2, sc + wdt / 2
        s.holes.append((a0, a1, z0, z1))
        wg = -GLASS_REC
        pane(s.gl, a0, a1, wg, z0, z1, GBLOCK)
        nu, nz = max(2, round((a1 - a0) / unit)), max(2, round((z1 - z0) / unit))
        for k in range(1, nu):                                   # grout joints (white), flat strips on the glass
            x = a0 + (a1 - a0) * k / nu
            s.fr.box(x - 0.008, x + 0.008, wg, wg + 0.006, z0, z1, BRICK, "F")
        for k in range(1, nz):
            z = z0 + (z1 - z0) * k / nz
            s.fr.box(a0, a1, wg, wg + 0.006, z - 0.008, z + 0.008, BRICK, "F")
        s.sill(a0, a1, z0)

    def sill(s, a0, a1, z0, mat=None):
        """Sill: top 1 cm above the opening bottom (no coplanar faces with the reveal floor), 4 cm into the reveal."""
        s.sl.box(a0 - 0.05, a1 + 0.05, 0.0, 0.05, z0 - 0.07, z0 + 0.01, mat or s.F.mat, "FTDLR")
        s.sl.box(a0, a1, -0.04, 0.0, z0, z0 + 0.01, mat or s.F.mat, "BT")

    def door(s, sc, wdt, sill, head, leaf_head, leaves=1, kind="blue", back=None):
        """Door in its own hole: leaves at DOOR_W (blue steel or aluminium-and-glass), transom glass over them."""
        a0, a1 = sc - wdt / 2, sc + wdt / 2
        if back is None:
            s.holes.append((a0, a1, sill, head))
        w = DOOR_W if back is None else back + 0.02
        fm = DARK if kind == "blue" else METAL
        if kind == "blue":
            ins = 0.0 if back is None else 0.02
            pane(s.dr, a0 + ins, a1 - ins, w, sill, leaf_head, BLUE)
        else:                                                   # aluminium leaf: glass with a stile-and-rail frame
            pane(s.gl, a0, a1, w, sill, leaf_head, GLASS)
            s.dd.box(a0, a1, w, w + 0.05, sill, sill + 0.25, METAL, "FT")
            s.dd.box(a0, a0 + 0.10, w, w + 0.05, sill, leaf_head, METAL, "FR")
            s.dd.box(a1 - 0.10, a1, w, w + 0.05, sill, leaf_head, METAL, "FL")
        if head - leaf_head > 0.05:
            pane(s.gl, a0, a1, w, leaf_head, head, GLASS)
            s.dd.box(a0, a1, w, w + 0.06, leaf_head - 0.03, leaf_head + 0.03, fm, "FTD")
        frame_box(s.dd, a0, a1, w, sill, head, m=fm, fw=0.07, depth=0.06, ncol=leaves)
        for k in range(leaves):                                 # handles / push bars
            la0, la1 = a0 + (a1 - a0) * k / leaves, a0 + (a1 - a0) * (k + 1) / leaves
            hx = la1 - 0.15 if (leaves == 1 or k == 0) else la0 + 0.15
            s.dd.box(hx - 0.02, hx + 0.02, w + 0.06, w + 0.11, sill + 0.90, sill + 1.15, METAL, "FLRTD")
        return round(sill, 2)

    def lamp(s, sc, z, wdt=0.26, w0=0.0):
        s.dd.box(sc - wdt / 2, sc + wdt / 2, w0, w0 + 0.16, z, z + 0.16, DARK, "FLRTD")
        s.dd.box(sc - wdt / 2 + 0.03, sc + wdt / 2 - 0.03, w0 + 0.02, w0 + 0.14, z - 0.02, z, METAL, "D")

    def finish(s, caps=()):
        tile_wall(s.sh, s.F, s.holes, caps)
        emit(f"F_{s.name}_Wall", s.sh, f"FACADE_{s.F.key}")
        emit(f"F_{s.name}_Glass", s.gl, f"FACADE_{s.F.key}")
        emit(f"F_{s.name}_Doors", s.dr, "ENTRANCE")
        emit(f"F_{s.name}_DoorDetail", s.dd, "DOOR_DETAIL", collide=False)
        emit(f"F_{s.name}_Frames", s.fr, "MULLION_DETAIL", collide=False)
        emit(f"F_{s.name}_Sills", s.sl, "SILL_DETAIL", collide=False)


def sign(name, F, a0, a1, z0, z1, text, mat=STUCCO, proud=0.02):
    mb = MB(F.mapf)
    mb.box(a0, a1, 0.0, proud, z0, z1, mat)
    return emit(name, mb, "SIGN_DETAIL", collide=False, props={"text": text})


ENTR = {}

# ---- S Bouquet St (SW, main public face), front block: s = V_NW - v, NW -> SE
F_SW = Face("SW", (U_FRONT, V_NW), (U_FRONT, V_FRONT_SE), -4.50, Z_FDECK, STUCCO)
sv = lambda v: V_NW - v
E = Elev(F_SW, "SW")
# upper floor: 8 single double-hung windows, one two-light window, two glass-block panels (SE end)
for v in (176.05, 173.65, 170.78, 168.42, 166.05, 163.75, 160.51, 158.39):
    E.window(sv(v), 0.85, *UP_Z, transoms=[UP_RAIL])
E.window(sv(156.06), 1.70, *UP_Z, ncol=2, transoms=[UP_RAIL])
for v in (153.60, 151.58):
    E.glass_block(sv(v), 0.95, *UP_Z)
# ground floor, NW -> SE
g = lambda v: F_SW.grade(sv(v))
ENTR["blue_single_NW"] = (sv(176.85), E.door(sv(176.85), 1.05, g(176.85) + 0.03, GF_HEAD, DOOR_TRANSOM, 1))
ENTR["blue_double_NW"] = (sv(175.20), E.door(sv(175.20), 1.90, g(175.20) + 0.03, GF_HEAD, DOOR_TRANSOM, 2))
E.lamp(sv(175.00), 0.10)
E.window(sv(172.99), 1.13, GF_SILL, GF_HEAD)
E.window(sv(170.18), 3.20, GF_SILL, GF_HEAD, ncol=2)
for v, w_ in ((165.93, 1.64), (161.17, 1.07), (158.93, 1.64), (156.50, 1.07)):
    E.glass_block(sv(v), w_, GF_SILL, GF_HEAD)
# public entrance: aluminium-and-glass door with transom, wall lamp over it (USPS collection boxes beside it on the
# sidewalk: landscape)
ENTR["public_main"] = (sv(155.09), E.door(sv(155.09), 1.13, g(155.09) + 0.03, GF_HEAD, PUB_TRANSOM, 1, kind="alu"))
E.lamp(sv(154.96), 0.12)
# SE corner bay: recessed to the inset massing (0.30) up to 0.41, a narrow corner pier, a blue double door inside
RA0, RA1 = sv(153.50), sv(150.40)
_rs = F_SW.grade((RA0 + RA1) / 2) + 0.03
E.holes.append((RA0, RA1, _rs, RECESS_HEAD, -I))
ENTR["blue_double_SE_recess"] = (sv(151.96), E.door(sv(151.96), 1.58, _rs, -0.40, -0.40, 2, back=-I))
E.lamp((RA0 + RA1) / 2 + 0.9, RECESS_HEAD - 0.16, w0=-I)
E.finish(caps="0")
# lettering and the emblem plaque
sign("SIGN_1", F_SW, sv(166.75), sv(160.30), *SIGN_Z,
     "UNITED STATES POST OFFICE\nOAKLAND STATION\nPITTSBURGH PENNSYLVANIA", mat=STUCCO, proud=0.015)
sign("SIGN_2", F_SW, sv(168.95), sv(168.00), 0.12, 0.98, "(round USPS / federal emblem plaque, not legible)",
     mat=METAL, proud=0.04)

# ---- SE end of the front block (truck lot side): render dado, steel service door under the canopy
F_SEF = Face("SE", (U_FRONT, V_FRONT_SE), (U_STEP, V_FRONT_SE), -3.60, Z_FDECK, STUCCO)
E = Elev(F_SEF, "SE_Front")
SD = 7.30                                                 # service door (EST, under the canopy, u -806.55)
ENTR["service_SE"] = (SD, E.door(SD, 1.00, F_SEF.grade(SD) + 0.02, -0.80, -0.80, 1))
E.lamp(SD, -0.55)
E.sh.box(0.0, U_CAN_W - U_FRONT - 0.10, 0.0, 0.03, -3.60, RECESS_HEAD, STUCCO, "FTR")   # grey render dado
E.finish(caps="L")

# ---- dock wall (work room SE, under the canopy): three at-grade overhead doors
F_DK = Face("SE", (U_STEP, V_MAIN_SE), (U_MAIN_JOG, V_MAIN_SE), -3.60, Z_MDECK, BRICK)
E = Elev(F_DK, "SE_Dock")
DOCK = []
for sc in (2.40, 6.65, 10.90):
    a0, a1 = sc - 1.50, sc + 1.50
    zg = F_DK.grade(sc) + 0.02
    zh = zg + 3.20
    # the DEM dips against the wall (door 3: -3.26 / -3.41 / -3.59 at the jambs and centre against -3.04 outside);
    # take the opening down to the lowest wall-line DEM so no strip of wall shows under the leaf
    zs = min(zg, min(F_DK.grade(a, 0.0) for a in (a0, sc, a1)) - 0.02)
    E.holes.append((a0, a1, zs, zh, -I))
    wl = -I + 0.04
    pane(E.dr, a0, a1, wl, zs, zh, METAL)                 # light grey sectional door
    for k in range(1, 8):
        z = zg + 3.20 * k / 8
        E.dd.box(a0, a1, wl, wl + 0.03, z - 0.02, z + 0.02, METAL, "FTD")
    E.dd.box(a0 + 0.9, a1 - 0.9, wl, wl + 0.02, zg + 1.72, zg + 1.96, GLASS, "F")   # vision lites, 2 cm proud
    E.lamp(sc, zh + 0.25)
    for s_ in (a0 - 0.25, a1 + 0.05):                     # steel jamb guards
        E.dd.box(s_, s_ + 0.20, 0.0, 0.20, zs - 0.02, zs + 1.10, DARK, "FLRT")
    DOCK.append(round(zs, 2))
E.finish()
F_JG = Face("SE", (U_MAIN_JOG, V_MAIN_SE), (U_MAIN_JOG, V_MAIN_SE2), -4.00, Z_MDECK, BRICK)
E = Elev(F_JG, "SE_Jog")
E.finish()
F_S2 = Face("SE", (U_MAIN_JOG, V_MAIN_SE2), (u_ne(V_MAIN_SE2), V_MAIN_SE2), -7.50, Z_MDECK, BRICK)
E = Elev(F_S2, "SE_East")
E.finish()
# upstand from the work-room deck up to the canopy soffit wherever the canopy meets the work-room walls (closed
# slab: dock wall, the jog incl. its inner corner pocket, the first 0.67 m of the E part)
up = MB(plan_map)
for F_, s0, s1, sides in ((F_DK, 0.0, F_DK.L, "FBT"), (F_JG, -I, F_JG.L, "FBT"),
                          (F_S2, I, u_can_ne(V_MAIN_SE2) - U_MAIN_JOG, "FBTR")):
    sub = MB(F_.mapf)
    sub.box(s0, s1, -I, 0.0, Z_MDECK, Z_CAN_SOFFIT, BRICK, sides)
    base = len(up.v)
    up.v += sub.v
    up.f += [tuple(i + base for i in f) for f in sub.f]
    up.m += [up._mi(sub.mats[mi]) for mi in sub.m]
emit("F_SE_Dock_Upstand", up, "FACADE_SE")

# ---- NE face (Yarrow Way): a row of small high clerestory windows (trees hide most of it; EST)
F_NE = Face("NE", (u_ne(V_MAIN_SE2), V_MAIN_SE2), (U_TIP, V_TIP), -15.30, Z_MDECK, BRICK)
E = Elev(F_NE, "NE")
for sc in (4.0, 9.0, 14.0, 19.0, 24.0):
    E.window(sc, 0.75, -1.30, -0.20, transoms=[-0.75])
E.finish()

# ---- Joncaire St tip: garage door (~3 x 3 m) with rusted steel lintel and a lamp over it (Street View Mar 2025)
F_TP = Face("TIP", (U_TIP, V_TIP), (U_TIP_NW, V_NW), -15.30, Z_MDECK, BRICK)
E = Elev(F_TP, "Tip")
tc = F_TP.L / 2
zt = F_TP.grade(tc) + 0.02
E.holes.append((tc - 1.50, tc + 1.50, zt, zt + 3.00, -I))
pane(E.dr, tc - 1.50, tc + 1.50, -I + 0.04, zt, zt + 3.00, METAL)
for k in range(1, 7):
    z = zt + 3.00 * k / 7
    E.dd.box(tc - 1.50, tc + 1.50, -I + 0.04, -I + 0.07, z - 0.02, z + 0.02, METAL, "FTD")
E.sh.box(tc - 1.70, tc + 1.70, 0.0, 0.06, zt + 3.00, zt + 3.25, DARK, "FTDLR")       # steel lintel
E.lamp(tc - 0.5, zt + 3.65)
ENTR["garage_tip"] = (tc, round(zt, 2))
E.finish()

# ---- NW face of the work room (over the lot behind the Joncaire St row): high clerestory windows near the top
F_NW = Face("NW", (U_TIP_NW, V_NW), (U_STEP, V_NW), -15.30, Z_MDECK, BRICK)
E = Elev(F_NW, "NW")
for u in (-774.0, -779.0, -784.0, -789.0, -794.0, -799.0):
    E.window(U_TIP_NW - u, 0.75, -1.30, -0.20, transoms=[-0.75])
E.finish()


# ================================================================================================ 3. bands, copings
def ring_band(mb, pts, closed, p, z0, z1, m):
    """Band p proud of a CCW polyline (G frame) from z0 to z1: outer faces, top and bottom, mitred corners;
    an open polyline gets end caps."""
    n = len(pts)
    segs = [(pts[i], pts[(i + 1) % n]) for i in range(n if closed else n - 1)]

    def nrm(a, b):
        du, dv = b[0] - a[0], b[1] - a[1]
        L = math.hypot(du, dv)
        return (dv / L, -du / L)
    ns = [nrm(a, b) for a, b in segs]
    Q = []
    for i in range(n):
        if closed:
            n1, n2 = ns[i - 1], ns[i]
        else:
            n1 = ns[max(i - 1, 0)]
            n2 = ns[min(i, len(ns) - 1)]
        d = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        Q.append((pts[i][0] + p * (n1[0] + n2[0]) / d, pts[i][1] + p * (n1[1] + n2[1]) / d))
    for k, (a, b) in enumerate(segs):
        i, j = k, (k + 1) % n
        nx_, ny_ = ns[k]
        mb.face([(*Q[i], z0), (*Q[j], z0), (*Q[j], z1), (*Q[i], z1)], (nx_, ny_, 0), m)
        mb.face([(*pts[i], z1), (*pts[j], z1), (*Q[j], z1), (*Q[i], z1)], (0, 0, 1), m)
        mb.face([(*pts[i], z0), (*pts[j], z0), (*Q[j], z0), (*Q[i], z0)], (0, 0, -1), m)
    if not closed:
        for i, sgn in ((0, -1), (n - 1, 1)):
            a, b = segs[0] if i == 0 else segs[-1]
            du, dv = b[0] - a[0], b[1] - a[1]
            L = math.hypot(du, dv)
            mb.face([(*pts[i], z0), (*Q[i], z0), (*Q[i], z1), (*pts[i], z1)], (sgn * du / L, sgn * dv / L, 0), m)


rb = MB(plan_map)
FRONT_OPEN = [(U_STEP, V_NW), (U_FRONT, V_NW), (U_FRONT, V_FRONT_SE), (U_STEP, V_FRONT_SE)]   # CCW: NW, SW, SE sides
ring_band(rb, FRONT_OPEN, False, 0.04, Z_FPAR - 0.12, Z_FPAR + 0.02, STUCCO)                 # parapet coping lip
ring_band(rb, [(U_FRONT, V_NW), (U_FRONT, V_FRONT_SE), (U_CAN_W - 0.10, V_FRONT_SE)], False, 0.05, *Z_DRIP, STUCCO)
ring_band(rb, [(U_FRONT, V_NW), (U_FRONT, V_FRONT_SE)], False, 0.02, *Z_FRIEZE, STUCCO)
MAIN_PAR = [(u_ne(V_MAIN_SE2), V_MAIN_SE2), (U_TIP, V_TIP), (U_TIP_NW, V_NW), (U_STEP, V_NW)]   # CCW: NE, tip, NW
ring_band(rb, MAIN_PAR, False, 0.04, Z_MPAR - 0.10, Z_MPAR + 0.02, BRICK)                    # work-room coping lip
emit("F_Bands", rb, "FACADE_BANDS")

# ================================================================================================ 4. canopy detail
cn = MB(plan_map)
POSTS = [-807.90, -803.40, -798.90, -795.20]
for u0 in POSTS:
    uc = u0 + 0.125
    vw = V_FRONT_SE if uc < U_STEP else V_MAIN_SE
    cn.box(uc - 0.10, uc + 0.10, V_CAN_SE + 0.05, vw, Z_CAN_SOFFIT - 0.30, Z_CAN_SOFFIT, DARK, "FBLRD")   # beams
    for sg in (-1, 1):                                    # knee braces post -> fascia, along the SE edge
        ua, ub = uc + sg * 0.10, uc + sg * 1.30
        va, vb = V_CAN_SE + 0.22, V_CAN_SE + 0.30
        cn.hexa([(ua, va, -0.20), (ua, vb, -0.20), (ua, vb, -0.08), (ua, va, -0.08)],
                [(ub, va, Z_CAN_SOFFIT - 0.12), (ub, vb, Z_CAN_SOFFIT - 0.12), (ub, vb, Z_CAN_SOFFIT),
                 (ub, va, Z_CAN_SOFFIT)], DARK, sides="S")
for uc in (-806.0, -801.0, -796.5):                       # soffit lights
    cn.box(uc - 0.30, uc + 0.30, 146.3, 146.6, Z_CAN_SOFFIT - 0.06, Z_CAN_SOFFIT, METAL, "FBLRD")
emit("F_Canopy_Detail", cn, "CANOPY_DETAIL", collide=False)

# ================================================================================================ 5. roof
rf = MB(plan_map)
# flagpole (review defect 1): mounted on the SE end wall of the front block, set back from Bouquet St, 0.25 m off
# the wall (Street View Mar 2025 from 362 S Bouquet; head-on Nov 2022 pano puts it at u -810.3). It hangs in front of
# the wall from a sleeve and two brackets at about z 1.9-3.2 up to about 8.5; flags not modelled.
FP_U, FP_V, FP_BOT, FP_TOP = -810.30, V_FRONT_SE - 0.25, 1.90, 8.50


def cyl(mb, u, v, z0, z1, r0, r1, m, n=8, caps=""):
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p = [(u + r0 * math.cos(a), v + r0 * math.sin(a)) for a in (a0, a1)]
        q = [(u + r1 * math.cos(a), v + r1 * math.sin(a)) for a in (a0, a1)]
        mb.face([(*p[0], z0), (*p[1], z0), (*q[1], z1), (*q[0], z1)],
                (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0), m)
    if "D" in caps:
        mb.face([(u + r0 * math.cos(2 * math.pi * k / n), v + r0 * math.sin(2 * math.pi * k / n), z0)
                 for k in range(n)], (0, 0, -1), m)
    if "T" in caps:
        mb.face([(u + r1 * math.cos(2 * math.pi * k / n), v + r1 * math.sin(2 * math.pi * k / n), z1)
                 for k in range(n)], (0, 0, 1), m)


cyl(rf, FP_U, FP_V, FP_BOT, FP_TOP, 0.06, 0.04, METAL, caps="D")                     # pole
cyl(rf, FP_U, FP_V, FP_BOT, 3.00, 0.08, 0.08, DARK, caps="DT")                        # 0.16 m sleeve
rf.box(FP_U - 0.08, FP_U + 0.08, FP_V - 0.08, FP_V + 0.08, FP_TOP, FP_TOP + 0.16, METAL, "FBLRTD")   # finial
WALL_FACE = V_FRONT_SE                                       # render face above the dado (dado tops out at 0.41)
for zb in (2.10, 3.20):                                                               # wall brackets
    rf.box(FP_U - 0.04, FP_U + 0.04, FP_V + 0.07, WALL_FACE - 0.01, zb - 0.05, zb + 0.05, DARK, "LRTD")
    rf.box(FP_U - 0.12, FP_U + 0.12, WALL_FACE - 0.01, WALL_FACE, zb - 0.15, zb + 0.15, DARK, "BLRTD")
# small roof vents on the work-room deck (massing NOTES, lidar 0.4 m blobs)
for u, v in ((-790.6, 168.0), (-784.1, 168.3), (-771.2, 170.0)):
    rf.box(u - 0.30, u + 0.30, v - 0.30, v + 0.30, Z_MDECK, Z_MDECK + 0.40, METAL, "FBLRT")
# roof hatch on the front deck (EST)
rf.box(-806.4, -805.4, 166.0, 167.0, Z_FDECK, Z_FDECK + 0.45, METAL, "FBLRT")
emit("F_Roof_Details", rf, "ROOF_DETAIL", collide=False)

# ------------------------------------------------------------------------------------------------ UVs, report, save
for o in MASS.objects:
    if o.type == "MESH":
        box_uv(o.data)


def all_objs(c):
    out = list(c.objects)
    for ch in c.children:
        out += all_objs(ch)
    return out


dg_ = bpy.context.evaluated_depsgraph_get()
tris, total = {}, 0
for c_ in [top] + list(top.children):
    t = 0
    for o in c_.objects:
        if o.type != "MESH":
            continue
        ev = o.evaluated_get(dg_)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        t += len(me.loop_triangles)
        ev.to_mesh_clear()
    tris[c_.name] = t
    total += t
mats = sorted({s.material.name for o in all_objs(top) if o.type == "MESH" for s in o.material_slots if s.material})
ent = {}
for k, (sc, sill) in ENTR.items():
    F_ = {"garage_tip": F_TP, "service_SE": F_SEF}.get(k, F_SW)
    ent[k] = {"world": F_.world(sc), "sill": sill, "grade_out": round(F_.grade(sc, 1.5), 2)}
print("ENTRANCES", json.dumps(ent))
print("DOCK_SILLS", DOCK)
print("POST5_GRADE", [round(dem_g(u, v), 2) for u, v in ((-790.70, 149.45), (-790.45, 149.70))])
print("WINDOWS", N_WIN)
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), mats)
bpy.ops.wm.save_mainfile()

"""Information Sciences Building (University of Pittsburgh), PASS 2: facades, roofs, entrances.  Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/information_sciences_building.blend \
        --python blender/reference/information_sciences_building/src/facades.py

1. re-execs massing.py in-process (no save), so the massing is always fresh; then pushes the window-wall massing
   back behind the glazing (M_Top / M_Boxes 0.30 behind CORE, M_Base 0.35 behind the base wall, M_BandRibbon 0.30
   behind the clerestory glass, the plinth under the door glass, the exit block 0.5 behind its face) so no glass has
   an opaque face within 0.2 m behind it (export-pass review fix; the massing stays closed = the shadow proxy);
2. window-box floors (24.0 .. 36.3): wedge fins in pairs (lidar positions, 2.8 m apart, tops 38.6, 0.4 m proud of
   the box faces); the wide slots and the corner slots carry a solid precast box on every floor (same columns,
   narrow glazed cheek slits 0.35 m back, a 5 cm joint between boxes, corner boxes wrap the corner); the pair slots
   carry full-height recessed framed glazing on the CORE line with a projecting sill ledge; continuous top ledge 36.3;
3. top floor (36.3 .. 39.5): solid panels 0.10 proud of CORE in the box columns, framed windows in the pair slots,
   the fin teeth, the roof coping (corners closed without stubs);
4. band floor: chamfered spandrel soffit, clerestory ribbon with mullions and corner posts;
5. two-storey base: base wall tiled around its window and door holes (full-depth reveals), raked piers on N/S/W,
   vertical piers either side of the Bellefield entrance, a raked pier at the SE corner; the entrance is a glazed
   pair with sidelights and a transom on the bay axis between the vertical piers;
6. east forecourt: central stair (12 risers of 0.1625) from the Bellefield sidewalk to the 14.05 landing with cheek
   walls and three bronze rails; a switchback ramp starting just north of the stair, rising north, turning and
   returning south to a top platform beside the landing; the EXIT and ENTER roll-up garage doors with their signs;
7. roof: penthouse louvres, coping, vents; box UVs (1 unit = 1 m); report; save.

Plan frame (massing.py): TH = 19.2 deg, origin world (-610, 264), u ENE (Bellefield front at +u), v NNW.
Face-local frame per elevation: s along the face (CCW around the plan), w outward from the CORE line, z up.
Materials (6): MAT_Concrete, MAT_RoofMembrane, MAT_Paving, MAT_GlassDark, MAT_DarkBronze, MAT_SignPanel.
Imagery (reference only, nothing saved or traced): Google Street View Nov 2024, 135 N Bellefield Ave head-on (pano at
u 32, v 4), 130 N Bellefield looking N (south face, raked piers, SE steps) and N Bellefield at the church looking SW
(east + north faces, raked north piers, ENTER sign, garage door).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
SLUG, TOP = "information_sciences_building", "INFORMATION_SCIENCES_BUILDING"
SRC = ROOT / f"blender/reference/{SLUG}/src"

_ms = (SRC / "massing.py").read_text(encoding="utf-8").replace("bpy.ops.wm.save_mainfile()", "pass")
NS = {"__name__": "__massing__", "__file__": str(SRC / "massing.py")}
exec(_ms, NS)
W, dem_at, mbox, inset = NS["W"], NS["dem_at"], NS["box"], NS["inset"]
CORE, OUT = NS["CORE"], NS["OUT"]
Z_ROOF, Z_RING, Z_SLAB_TOP, Z_SLAB_BOT = NS["Z_ROOF"], NS["Z_RING"], NS["Z_SLAB_TOP"], NS["Z_SLAB_BOT"]
Z_BAND_BOT, BAND_SET, BASE_SET, Z_LANDING = NS["Z_BAND_BOT"], NS["BAND_SET"], NS["BASE_SET"], NS["Z_LANDING"]
LANDING_E, EXIT_E, PENT_LO, PENT_HI = NS["LANDING_E"], NS["EXIT_E"], NS["PENT_LO"], NS["PENT_HI"]
PLINTH_E = NS["PLINTH_E"]
MASS = bpy.data.collections[TOP + "_MASSING"]
CU0, CU1, CV0, CV1 = CORE
OU0, OU1, OV0, OV1 = OUT

# ------------------------------------------------------------------------------------------------ numbers (facades)
FLOORS = [(24.00, 27.00), (27.00, 30.00), (30.00, 33.00), (33.00, Z_RING)]   # lidar box tops 27 / 30 / 33 / 36.3
FIN_T = 0.30                   # fin thickness along the face (EST, Street View)
FIN_PROUD = 0.40               # fin tips beyond the box faces (lidar)
FIN_TOP = 38.60                # lidar fin tops
SILL_H = 0.95                  # box sill (solid precast) height above the floor line (EST)
HEAD_H = 0.40                  # box head depth (EST)
WIN_REC = 0.30                 # window recess inside the box face (EST)
LEDGE = 0.30                   # top ledge depth (36.0 .. 36.3, lidar ring continuous on all four sides)
TOPWIN = (36.90, 38.90)        # top-floor glazing ribbon (EST, obliques)
COPING = 39.72                 # roof coping top (lidar 39.5-39.8 on the edge)
Z_RIBBON = (22.45, Z_SLAB_BOT)  # band clerestory ribbon under the heavy slab (EST, Street View head-on)
RIBBON_SET = 0.80              # ribbon glazing line behind OUT (0.3 m behind the band spandrel face)
CHAMFER_Z = 19.70              # band spandrel soffit chamfer meets the base wall here (EST)
PIER_W = 0.80                  # raked pier width along the face (EST)

# fins (lidar, plan coords): pairs per 6.45 m bay on N/S, per 6.4 m on E/W
FIN_U = [-14.6, -11.8, -8.1, -5.3, -1.7, 0.9, 4.7, 7.45, 11.2, 14.1]
FIN_V = [-7.55, -4.85, -1.1, 1.6, 5.2, 8.0]
# raked piers at the bay lines between fin pairs (EST: E pair seen either side of the doors)
PIER_U = [-9.95, -3.5, 2.8, 9.3]
PIER_V = [-2.975, 3.4]

MATS = {
    "MAT_GlassDark": ((0.07, 0.085, 0.095), 0.08, 0.0),     # dark tinted glass (Street View)
    "MAT_DarkBronze": ((0.16, 0.13, 0.10), 0.45, 0.6),      # bronze anodised frames, doors, louvres, rails
    "MAT_SignPanel": ((0.12, 0.12, 0.13), 0.5, 0.2),        # small dark sign plates (EXIT / ENTER)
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
_c = bpy.data.materials["MAT_Concrete"]               # light buff precast (OSM building:colour beige)
_c.diffuse_color = (0.70, 0.66, 0.58, 1)
_b = _c.node_tree.nodes.get("Principled BSDF") if _c.node_tree else None
if _b:
    _b.inputs["Base Color"].default_value = (0.70, 0.66, 0.58, 1)
CONC, ROOF, PAVE, GLASS, BRONZE, SIGNM = ("MAT_Concrete", "MAT_RoofMembrane", "MAT_Paving", "MAT_GlassDark",
                                          "MAT_DarkBronze", "MAT_SignPanel")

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

    def hexa(s, bot, tp, m, m_top=None, sides="TDS"):
        """Convex 8-point solid: bot / tp are 4 (a, b, z) points each, in the same order around."""
        cen = [sum(p[k] for p in bot + tp) / 8 for k in range(3)]

        def out(pts):
            fc = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
            return tuple(fc[k] - cen[k] for k in range(3))
        if "T" in sides: s.face(list(tp), out(tp), m_top or m)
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
    return Vector((*W(u, v), z))


def remove_obj(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


class Face:
    """Face-local frame: s along the face from the CORE corner p0 in direction t, w outward along n (w 0 = CORE)."""

    def __init__(s, side, p0, t, n, L, wout, wnext, fins, piers):
        s.side, s.p0, s.t, s.n, s.L, s.wout, s.wnext = side, p0, t, n, L, wout, wnext
        s.wprev = 0.0
        s.fins, s.piers = fins, piers

    def uv(s, a, w):
        return (s.p0[0] + a * s.t[0] + w * s.n[0], s.p0[1] + a * s.t[1] + w * s.n[1])

    def mapf(s, a, w, z):
        return plan_map(*s.uv(a, w), z)


# CCW around the plan: each face ends at the corner where the next one starts, so a corner box belongs to the face
# that ends there (no doubled geometry).
FACES = [
    Face("E", (CU1, CV0), (0, 1), (1, 0), CV1 - CV0, OU1 - CU1, OV1 - CV1, [v - CV0 for v in FIN_V],
         [v - CV0 for v in PIER_V]),
    Face("N", (CU1, CV1), (-1, 0), (0, 1), CU1 - CU0, OV1 - CV1, CU0 - OU0, sorted(CU1 - u for u in FIN_U),
         sorted(CU1 - u for u in PIER_U)),
    Face("W", (CU0, CV1), (0, -1), (-1, 0), CV1 - CV0, CU0 - OU0, CV0 - OV0, sorted(CV1 - v for v in FIN_V),
         sorted(CV1 - v for v in PIER_V)),
    Face("S", (CU0, CV0), (1, 0), (0, -1), CU1 - CU0, CV0 - OV0, OU1 - CU1, [u - CU0 for u in FIN_U],
         [u - CU0 for u in PIER_U]),
]

for _i, _F in enumerate(FACES):
    _F.wprev = FACES[_i - 1].wout

# ================================================================================================ 1. massing edits
# Review fix (z-fighting): no glass may sit within 0.2 m of an opaque face.  The window-wall massing is pushed back
# behind the glazing line so every pane has a real reveal with the massing >= 0.25 m behind it; the facade builds the
# visible wall plane itself (boxes, panels, tiled base walls with holes).  The massing stays closed (shadow proxy).
MASS_IN = 0.30                 # M_Boxes / M_Top behind CORE (pair-slot and top-floor glass on CORE)
BASE_IN = 0.35                 # M_Base behind the base wall face (base glass 0.10 behind the face)
RIB_IN = 0.30                  # M_BandRibbon behind the clerestory glass
BASE_GLASS_REC = 0.10          # base windows: glass 0.10 behind the wall face
gz_, rect_ = NS["gz"], NS["rect"]
remove_obj("M_Top")
mbox("M_Top", *inset(CORE, MASS_IN), Z_RING - 0.05, Z_ROOF)
remove_obj("M_Boxes")
mbox("M_Boxes", *inset(CORE, MASS_IN), Z_SLAB_TOP - 0.05, Z_RING)
remove_obj("M_Band")
mbox("M_Band", *inset(OUT, BAND_SET), Z_BAND_BOT, Z_RIBBON[0] + 0.02)
mbox("M_BandRibbon", *inset(OUT, RIBBON_SET + RIB_IN), Z_RIBBON[0], Z_SLAB_BOT + 0.05)
remove_obj("M_Base")
_base = inset(CORE, BASE_SET)
Z_BASE0 = gz_(rect_(*_base))
mbox("M_Base", *inset(CORE, BASE_SET + BASE_IN), Z_BASE0, Z_BAND_BOT + 0.05)
remove_obj("M_Plinth_E")
PLINTH_E = (CU1 - BASE_SET - BASE_IN - 0.05, PLINTH_E[1], PLINTH_E[2], PLINTH_E[3])   # runs under the door glass
mbox("M_Plinth_E", *PLINTH_E, gz_(rect_(*PLINTH_E)), Z_LANDING, "MAT_Concrete", "MAT_Paving")
# exit block: the east face moves back 0.5 m; the facade builds the jambs and head of the roll-up door
EXIT_FACE = EXIT_E[1]          # 22.20, the face line of the block (Street View)
remove_obj("M_Exit_E")
mbox("M_Exit_E", EXIT_E[0], EXIT_FACE - 0.50, EXIT_E[2], EXIT_E[3], gz_(rect_(*EXIT_E[:4])), EXIT_E[4],
     "MAT_Concrete", "MAT_Paving")


def prism(mb, pts, z0, z1, m, top=True, bottom=True):
    """Vertical prism over a convex polygon pts [(a, w), ...] in the face frame."""
    cen = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
    if top:
        mb.face([(a, w, z1) for a, w in pts], (0, 0, 1), m)
    if bottom:
        mb.face([(a, w, z0) for a, w in pts], (0, 0, -1), m)
    for i in range(len(pts)):
        p, q = pts[i], pts[(i + 1) % len(pts)]
        mid = ((p[0] + q[0]) / 2 - cen[0], (p[1] + q[1]) / 2 - cen[1])
        mb.face([(p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)], (mid[0], mid[1], 0), m)


def tile_wall(mb, s0, s1, z0, z1, w, wback, holes, m=CONC):
    """Wall plane w (facing +w) over s0..s1 x z0..z1 with rectangular holes (a0, a1, b0, b1); every hole gets
    full-depth reveals back to wback (the massing face), so nothing opaque sits behind the glass in it."""
    zs = sorted({z0, z1} | {h[k] for h in holes for k in (2, 3) if z0 < h[k] < z1})
    for za, zb in zip(zs, zs[1:]):
        cov = sorted((h[0], h[1]) for h in holes if h[2] <= za + 1e-6 and h[3] >= zb - 1e-6)
        x = s0
        for a0, a1 in cov + [(s1, s1)]:
            if a0 - x > 1e-4:
                mb.face([(x, w, za), (a0, w, za), (a0, w, zb), (x, w, zb)], (0, 1, 0), m)
            x = max(x, a1)
    for a0, a1, b0, b1 in holes:
        mb.face([(a0, wback, b0), (a0, w, b0), (a0, w, b1), (a0, wback, b1)], (1, 0, 0), m)     # jambs
        mb.face([(a1, wback, b0), (a1, w, b0), (a1, w, b1), (a1, wback, b1)], (-1, 0, 0), m)
        mb.face([(a0, wback, b0), (a1, wback, b0), (a1, w, b0), (a0, w, b0)], (0, 0, 1), m)     # sill
        mb.face([(a0, wback, b1), (a1, wback, b1), (a1, w, b1), (a0, w, b1)], (0, 0, -1), m)    # head


# ================================================================================================ 2. window boxes
def glazing(gl, fr, f, s0, s1, w, z0, z1, nmul, frame=0.06, depth=0.06):
    """Glass quad at w facing out, with a bronze frame and nmul - 1 vertical mullions (fr in a DETAIL collection)."""
    if s1 - s0 < 0.1 or z1 - z0 < 0.1:
        return
    gl.face([(s0, w, z0), (s1, w, z0), (s1, w, z1), (s0, w, z1)], (0, 1, 0), GLASS)
    fr.box(s0, s1, w, w + depth, z0, z0 + frame, BRONZE, "FTDLR")
    fr.box(s0, s1, w, w + depth, z1 - frame, z1, BRONZE, "FTDLR")
    fr.box(s0, s0 + frame, w, w + depth, z0, z1, BRONZE, "FLR")
    fr.box(s1 - frame, s1, w, w + depth, z0, z1, BRONZE, "FLR")
    for k in range(1, nmul):
        x = s0 + (s1 - s0) * k / nmul
        fr.box(x - frame / 2, x + frame / 2, w, w + depth, z0, z1, BRONZE, "FLR")


# Review fix: the boxes stack in the same columns on every floor (wide slots between fin pairs and the corner
# slots), each a solid precast front a full storey high with narrow glazed slits at the cheeks (glass 0.35 m back);
# the pair slots (between the two fins of a pair) carry full-height recessed framed glazing on the CORE line with a
# projecting sill ledge.  The top floor repeats the rhythm: solid panels 0.10 proud of CORE in the box columns,
# framed windows in the pair slots.  Fins are wedge blades (0.30 at the box face to 0.05 at the tip).
BOX_FLOORS = FLOORS[:-1] + [(FLOORS[-1][0], Z_RING - LEDGE)]   # the top box row stops under the 36.0-36.3 ledge
SLIT = 0.20                    # cheek slit width (Street View: narrow glazed slits beside the fins)
SLIT_REC = 0.35                # slit glass behind the box face
GROOVE = 0.05                  # horizontal joint between stacked boxes (0.06 deep)
PAIR_SILL = 0.35               # pair-slot sill ledge height
PAIR_LEDGE = 0.20              # sill ledge projection beyond CORE
PAIR_HEAD = 0.30               # slab edge over the pair-slot glazing
TOP_PROUD = 0.10               # top-floor panels in front of CORE
TOP_SILL = 0.45
FIN_TIP = 0.05
WB = -MASS_IN                  # back plane of the facade layer = the inset massing face

n_boxes = 0
for F in FACES:
    sh = MB(F.mapf)        # boxes, panels, ledges (concrete, collide)
    fin = MB(F.mapf)       # fins (collide: they stand out from the face)
    gl = MB(F.mapf)        # glass (collides as the window wall)
    fr = MB(F.mapf)        # frames + mullions (detail)
    s_hi = F.L + F.wnext   # this face's box layer runs to the OUT corner at its end
    edges = [MASS_IN] + [x for sf in F.fins for x in (sf - FIN_T / 2, sf + FIN_T / 2)] + [s_hi]
    slots = [(edges[2 * k], edges[2 * k + 1]) for k in range(len(edges) // 2)]
    nsl = len(slots)
    for sf in F.fins:      # wedge fin: full 0.30 inside the box layer, tapering to 0.05 at the tip
        h, t = FIN_T / 2, FIN_TIP / 2
        prism(fin, [(sf - h, WB), (sf + h, WB), (sf + h, F.wout), (sf + t, F.wout + FIN_PROUD),
                    (sf - t, F.wout + FIN_PROUD), (sf - h, F.wout)], Z_SLAB_BOT - 0.02, FIN_TOP, CONC)
    for k, (s0, s1) in enumerate(slots):
        pair_slot = k % 2 == 1
        first, last = k == 0, k == nsl - 1
        if pair_slot:
            for (z0, z1) in BOX_FLOORS:
                sh.box(s0, s1, WB, PAIR_LEDGE, z0, z0 + PAIR_SILL, CONC, "FTD")
                sh.box(s0, s1, WB, 0.05, z1 - PAIR_HEAD, z1, CONC, "FTD")
                glazing(gl, fr, F, s0, s1, 0.0, z0 + PAIR_SILL, z1 - PAIR_HEAD, 2)
            # top floor: framed window in the pair slot
            sh.box(s0, s1, WB, 0.15, Z_RING, Z_RING + TOP_SILL, CONC, "FTD")
            sh.box(s0, s1, WB, 0.05, TOPWIN[1], Z_ROOF - 0.30, CONC, "FTD")
            glazing(gl, fr, F, s0, s1, 0.0, Z_RING + TOP_SILL, TOPWIN[1], 2)
            continue
        slit_l, slit_r = not first, not last
        lr = ("" if first else "L") + "R"
        for (z0, z1) in BOX_FLOORS:
            n_boxes += 1
            zs0, zs1 = z0 + 0.50, z1 - 0.40
            sh.box(s0, s1 - (0.06 if last else 0.0), WB, F.wout - 0.06, z0, z0 + GROOVE, CONC, "F" + lr)
            c0, c1 = s0 + (SLIT if slit_l else 0.0), s1 - (SLIT if slit_r else 0.0)
            sh.box(c0, c1, WB, F.wout, z0 + GROOVE, z1, CONC, "FTD" + ("" if first else "L") + "R")
            for (a0, a1) in [p for p, on in (((s0, c0), slit_l), ((c1, s1), slit_r)) if on]:
                sh.box(a0, a1, WB, F.wout, z0 + GROOVE, zs0, CONC, "FTD")
                sh.box(a0, a1, WB, F.wout, zs1, z1, CONC, "FTD")
                gl.face([(a0, F.wout - SLIT_REC, zs0), (a1, F.wout - SLIT_REC, zs0), (a1, F.wout - SLIT_REC, zs1),
                         (a0, F.wout - SLIT_REC, zs1)], (0, 1, 0), GLASS)
        # top floor: solid panel 0.10 proud of CORE in the box column (corner panels close the corner)
        a0 = s0
        a1 = F.L + TOP_PROUD if last else s1
        sh.box(a0, a1, WB, TOP_PROUD, Z_RING, Z_ROOF - 0.30, CONC, "F" + ("" if first else "L") + "R")
    # continuous top ledge of the box layer (lidar ring 36.3 on all four sides)
    sh.box(MASS_IN, s_hi, WB, F.wout, Z_RING - LEDGE, Z_RING, CONC, "FTDR")
    # roof coping on the CORE edge; runs 0.35 .. L + 0.15 so the four corners close without stubs
    sh.box(MASS_IN + 0.05, F.L + 0.15, -0.35, 0.15, Z_ROOF - 0.30, COPING, CONC, "FBTDR")
    emit(f"F_{F.side}_Boxes", sh, f"FACADE_{F.side}")
    emit(f"F_{F.side}_Fins", fin, f"FACADE_{F.side}")
    emit(f"F_{F.side}_Glass", gl, f"FACADE_{F.side}")
    emit(f"F_{F.side}_Frames", fr, "MULLION_DETAIL", collide=False)

# ================================================================================================ 3. band + base
base_w = -BASE_SET
wgb = base_w - BASE_GLASS_REC
for F in FACES:
    sh, gl, fr = MB(F.mapf), MB(F.mapf), MB(F.mapf)
    wband = F.wout - BAND_SET
    wrib = F.wout - RIBBON_SET
    # band spandrel soffit chamfer: from the spandrel face at 20.5 back to the base wall at 19.7 (Street View)
    bs0_, bs1_ = BASE_SET, F.L - BASE_SET
    sh.hexa([(bs0_, base_w, CHAMFER_Z), (bs1_, base_w, CHAMFER_Z),
             (bs1_, base_w + 0.002, CHAMFER_Z), (bs0_, base_w + 0.002, CHAMFER_Z)],
            [(bs0_, base_w, Z_BAND_BOT), (bs1_, base_w, Z_BAND_BOT),
             (F.L + F.wnext - BAND_SET, wband, Z_BAND_BOT), (-(F.wprev - BAND_SET), wband, Z_BAND_BOT)],
            CONC, sides="DS")
    # clerestory ribbon (mullions every ~1.6 m), glass on the ribbon line with the massing 0.3 behind;
    # a 0.3 m concrete corner post closes each end
    r0, r1 = -(F.wprev - RIBBON_SET) + 0.3, F.L + (F.wnext - RIBBON_SET) - 0.3
    glazing(gl, fr, F, r0, r1, wrib, Z_RIBBON[0] + 0.02, Z_SLAB_BOT, max(1, round((r1 - r0) / 1.6)))
    sh.box(r1, r1 + 0.3, wrib - RIB_IN, wrib, Z_RIBBON[0], Z_SLAB_BOT + 0.02, CONC, "FBLR")
    holes = []
    if F.side == "E":
        # Review fix: the two piers beside the entrance are vertical square columns from the landing through the
        # band to the heavy slab (Street View head-on), standing in front of the base wall
        for sp in F.piers:
            sh.box(sp - PIER_W / 2, sp + PIER_W / 2, wband - 0.60, wband + 0.25, Z_LANDING, Z_SLAB_BOT + 0.02,
                   CONC, "FBLR")
    else:
        # raked piers: foot on the base wall at grade, leaning out to the band soffit, then straight up in front
        # of the band spandrel and the clerestory ribbon to the heavy slab
        for sp in F.piers:
            u_, v_ = F.uv(sp, base_w + 0.4)
            zf = dem_at(u_, v_) - 0.3
            a0, a1 = sp - PIER_W / 2, sp + PIER_W / 2
            wp0, wp1 = wband - 0.60, wband + 0.25
            sh.hexa([(a0, base_w, zf), (a1, base_w, zf), (a1, base_w + 0.85, zf), (a0, base_w + 0.85, zf)],
                    [(a0, wp0, Z_BAND_BOT), (a1, wp0, Z_BAND_BOT), (a1, wp1, Z_BAND_BOT),
                     (a0, wp1, Z_BAND_BOT)], CONC, sides="DS")
            sh.box(a0, a1, wp0, wp1, Z_BAND_BOT, Z_SLAB_BOT + 0.02, CONC, "FLR")
    bs0, bs1 = BASE_SET, F.L - BASE_SET
    cuts = [bs0] + [x for sp in F.piers for x in (sp - PIER_W / 2 - 0.4, sp + PIER_W / 2 + 0.4)] + [bs1]
    bays = [(cuts[2 * k] + 0.6, cuts[2 * k + 1] - 0.6) for k in range(len(cuts) // 2)]

    def win(a0, a1, z0, z1, nm):
        holes.append((a0, a1, z0, z1))
        glazing(gl, fr, F, a0, a1, wgb, z0, z1, nm)

    if F.side == "E":
        # storefront south of the doors (Street View: tall windows, dark frames), doors, high ribbon north
        # review: the doors sit on the axis of the bay between the two vertical piers (v 0.2) with the stair in
        # front of them; a glazed pair with sidelights (opening v -1.1 .. 1.7), a glazed panel either side
        s_d0, s_d1 = -1.10 - CV0, 1.70 - CV0
        win(-7.20 - CV0, -3.55 - CV0, Z_LANDING + 0.30, 16.80, 3)
        win(-2.35 - CV0, -1.45 - CV0, Z_LANDING + 0.30, 16.80, 1)
        win(2.05 - CV0, 2.80 - CV0, Z_LANDING + 0.30, 16.80, 1)
        win(3.95 - CV0, 8.80 - CV0, 15.90, 16.80, 4)
        win(-1.55 - CV0, 2.15 - CV0, 18.30, 18.90, 3)          # small strip over the doors
        # entrance: a glazed pair of doors with sidelights and a transom (Street View), sill 14.05 on the landing
        holes.append((s_d0 - 0.12, s_d1 + 0.12, Z_LANDING, 17.12))
        wd = base_w - 0.12
        dr, dg = MB(F.mapf), MB(F.mapf)
        dg.face([(s_d0, wd, Z_LANDING), (s_d1, wd, Z_LANDING), (s_d1, wd, 17.00), (s_d0, wd, 17.00)],
                (0, 1, 0), GLASS)
        dr.box(s_d0 - 0.12, s_d0, wd - 0.04, base_w, Z_LANDING, 17.12, BRONZE, "FR")
        dr.box(s_d1, s_d1 + 0.12, wd - 0.04, base_w, Z_LANDING, 17.12, BRONZE, "FL")
        dr.box(s_d0, s_d1, wd - 0.04, base_w, 17.00, 17.12, BRONZE, "FD")
        dr.box(s_d0, s_d1, wd, wd + 0.08, 16.30, 16.40, BRONZE, "FTD")                   # transom bar
        mid = (s_d0 + s_d1) / 2
        for x in (s_d0 + 0.40, mid, s_d1 - 0.40):                                       # sidelight + meeting stiles
            dr.box(x - 0.05, x + 0.05, wd, wd + 0.08, Z_LANDING, 16.30, BRONZE, "FLR")
        for x0, x1 in ((s_d0 + 0.40, mid), (mid, s_d1 - 0.40)):                         # push bars on the leaves
            dr.box(x0 + 0.12, x1 - 0.12, wd + 0.08, wd + 0.12, 15.00, 15.05, BRONZE, "FTDLR")
        dr.box(s_d0, s_d1, wd, wd + 0.06, Z_LANDING, Z_LANDING + 0.10, BRONZE, "FT")       # bottom rail
        for x in (s_d0 + 0.7, s_d1 - 0.7):                                              # downlights in the soffit
            dr.box(x - 0.15, x + 0.15, base_w + 0.3, base_w + 0.6, Z_BAND_BOT - 0.03, Z_BAND_BOT, BRONZE, "D")
        emit("F_E_MainDoors", dg, "ENTRANCE")
        emit("F_E_MainDoorFrames", dr, "DOOR_DETAIL", collide=False)
    else:
        g = {"N": 14.50, "W": 14.50, "S": 13.60}[F.side]       # typical grade along the face (DEM)
        for (a0, a1) in bays:
            if a1 - a0 > 1.0:
                win(a0, a1, g + 1.10, g + 2.10, max(1, round((a1 - a0) / 1.5)))
                win(a0 + 0.4, a1 - 0.4, 18.40, 19.00, max(1, round((a1 - a0) / 1.5)))
    # the base wall itself: tiles around the window / door holes, reveals back to the inset massing
    tile_wall(sh, bs0, bs1, Z_BASE0, CHAMFER_Z, base_w, base_w - BASE_IN, holes)
    emit(f"F_{F.side}_Base", sh, f"FACADE_{F.side}")
    emit(f"F_{F.side}_BaseGlass", gl, f"FACADE_{F.side}")
    emit(f"F_{F.side}_BaseFrames", fr, "MULLION_DETAIL", collide=False)

# Review fix: the one raked pier on the east front is a big diagonal at the SE corner, from the plinth beside the
# EXIT block up to the band's SE corner (Street View 130 N Bellefield, SE 3D oblique)
sp_ = MB(plan_map)
sp_.hexa([(18.60, -8.90, Z_LANDING - 0.05), (19.40, -8.90, Z_LANDING - 0.05), (19.40, -8.10, Z_LANDING - 0.05),
          (18.60, -8.10, Z_LANDING - 0.05)],
         [(17.10, -10.95, Z_BAND_BOT + 0.02), (17.90, -10.95, Z_BAND_BOT + 0.02), (17.90, -10.15, Z_BAND_BOT + 0.02),
          (17.10, -10.15, Z_BAND_BOT + 0.02)], CONC, sides="S")
emit("F_E_SEPier", sp_, "FACADE_E")

# ================================================================================================ 4. east forecourt
# Review fix: a straight central stair on the door axis rises west from the Bellefield sidewalk to the 14.05
# landing, with cheek walls and bronze rails (both sides + centre); the ramp starts just north of the stair, rises
# north along the street, turns at v 8.3 .. 9.9 and comes back south to a top platform beside the landing
# (Street View head-on, Nov 2024).  The plan is EST from that view.  The 1.85 m rise over the ~12 m of ramp the
# site allows is about 1:6.7 (steeper than 1:10: there is no room for a longer ramp between the stair and the
# garage drive).
pm = MB(plan_map)
rails = MB(plan_map)
ZB = min(dem_at(u, v) for u in (19.4, 21.0, 23.0, 25.0) for v in (-3.0, 0.0, 5.0, 10.0)) - 0.6
ST_V = (-1.00, 1.60)           # stair width (2.6 m, centred on the doors)
ST_TOP, ST_N, ST_T = 21.00, 12, 0.30
ST_FOOT = ST_TOP + (ST_N - 1) * ST_T          # 24.30: first riser
Z_SF = 12.10                   # sidewalk at the stair foot (DEM 12.06-12.2)
RISE = (Z_LANDING - Z_SF) / ST_N
R1 = (23.10, 24.70)            # ramp run 1 (u), 1.6 m clear
R2 = (21.25, 22.85)            # ramp run 2 (u)
V_RF, V_TURN0, V_TURN1, V_TOP = 1.85, 8.30, 9.90, 2.60
APRON = (ST_FOOT, 26.00, ST_V[0] - 0.25, 3.40)
Z_RF = 12.20                   # ramp foot (apron at v 1.85)
L1, L2 = V_TURN0 - V_RF, V_TURN0 - V_TOP
Z_TURN = Z_RF + (Z_LANDING - Z_RF) * L1 / (L1 + L2)


def z1(v):                     # run 1 walking surface
    t = min(max((v - V_RF) / (V_TURN0 - V_RF), 0.0), 1.0)
    return Z_RF + (Z_TURN - Z_RF) * t


def z2(v):                     # run 2 walking surface
    t = min(max((v - V_TOP) / (V_TURN0 - V_TOP), 0.0), 1.0)
    return Z_LANDING + (Z_TURN - Z_LANDING) * t


def slab(mb, u0, u1, v0, v1, za, zb_, m_top, m=CONC):
    """Walking slab from v0 (top za) to v1 (top zb_), sides down to ZB."""
    mb.hexa([(u0, v0, ZB), (u1, v0, ZB), (u1, v1, ZB), (u0, v1, ZB)],
            [(u0, v0, za), (u1, v0, za), (u1, v1, zb_), (u0, v1, zb_)], m, m_top=m_top, sides="TS")


def wall(mb, u0, u1, v0, v1, za, zb_):
    """Wall along v, top za at v0 .. zb_ at v1."""
    mb.hexa([(u0, v0, ZB), (u1, v0, ZB), (u1, v1, ZB), (u0, v1, ZB)],
            [(u0, v0, za), (u1, v0, za), (u1, v1, zb_), (u0, v1, zb_)], CONC, sides="TS")


def wall_u(mb, u0, u1, v0, v1, za, zb_):
    """Wall along u, top za at u0 .. zb_ at u1."""
    mb.hexa([(u0, v0, ZB), (u1, v0, ZB), (u1, v1, ZB), (u0, v1, ZB)],
            [(u0, v0, za), (u1, v0, zb_), (u1, v1, zb_), (u0, v1, za)], CONC, sides="TS")


def rail(mb, u0, u1, v0, v1, za, zb_, h=0.90):
    """Handrail bar (0.05 square) along v at h over the walking surface."""
    mb.hexa([(u0, v0, za + h - 0.05), (u1, v0, za + h - 0.05), (u1, v1, zb_ + h - 0.05), (u0, v1, zb_ + h - 0.05)],
            [(u0, v0, za + h), (u1, v0, za + h), (u1, v1, zb_ + h), (u0, v1, zb_ + h)], BRONZE, sides="TDS")


def rail_u(mb, u0, u1, v0, v1, za, zb_, h=0.90):
    """Handrail bar along u (za over the nosing at u0, zb_ at u1)."""
    mb.hexa([(u0, v0, za + h - 0.05), (u1, v0, zb_ + h - 0.05), (u1, v1, zb_ + h - 0.05), (u0, v1, za + h - 0.05)],
            [(u0, v0, za + h), (u1, v0, zb_ + h), (u1, v1, zb_ + h), (u0, v1, za + h)], BRONZE, sides="TDS")


# stair: 12 risers of RISE (<= 0.17) with 0.30 treads; the 12th riser lands on the 14.05 landing
for k in range(1, ST_N):
    ua, ub = ST_TOP + (ST_N - 1 - k) * ST_T, ST_TOP + (ST_N - k) * ST_T
    pm.box(ua, ub, ST_V[0], ST_V[1], ZB, Z_SF + k * RISE, CONC, "TRFB", m_top=PAVE)
# apron from the sidewalk to the stair foot and the ramp foot (follows the DEM at its street edge)
pm.hexa([(APRON[0], APRON[2], ZB), (APRON[1], APRON[2], ZB), (APRON[1], APRON[3], ZB), (APRON[0], APRON[3], ZB)],
        [(APRON[0], APRON[2], Z_SF), (APRON[1], APRON[2], dem_at(APRON[1], APRON[2]) + 0.02),
         (APRON[1], APRON[3], dem_at(APRON[1], APRON[3]) + 0.02), (APRON[0], APRON[3], z1(APRON[3]))],
        CONC, m_top=PAVE, sides="TS")
# cheek walls: north (stair | ramp top platform and run-1 foot), south (stair | street; solid at the landing end)
Z_G = Z_LANDING + 1.00
z_nose = lambda u: Z_SF + RISE * (ST_N - (u - ST_TOP) / ST_T)                     # stair nosing line
wall_u(pm, ST_TOP, R1[0], ST_V[1], ST_V[1] + 0.25, Z_G, Z_G)                       # guards the top platform
wall_u(pm, R1[0], ST_FOOT, ST_V[1], ST_V[1] + 0.25, z_nose(R1[0]) + 0.90, Z_SF + 0.90)
wall_u(pm, ST_TOP, 22.45, EXIT_E[3], ST_V[0], Z_G, Z_G)                            # solid end beside the landing
wall_u(pm, 22.45, ST_FOOT, ST_V[0] - 0.25, ST_V[0], z_nose(22.45) + 0.90, Z_SF + 0.90)
# ramp walking surfaces
slab(pm, *R1, V_RF, V_TURN0, Z_RF, Z_TURN, PAVE)                          # run 1 (rises north)
slab(pm, R2[0], R1[1], V_TURN0, V_TURN1, Z_TURN, Z_TURN, PAVE)            # turn platform
slab(pm, *R2, V_TOP, V_TURN0, Z_LANDING, Z_TURN, PAVE)                    # run 2 (rises south)
slab(pm, LANDING_E[1] - 0.05, R2[1], V_RF, V_TOP, Z_LANDING, Z_LANDING, PAVE)     # top platform beside the landing
slab(pm, LANDING_E[1] - 0.05, R2[0], V_TOP, LANDING_E[3], Z_LANDING, Z_LANDING, PAVE)
slab(pm, PLINTH_E[1] - 0.05, LANDING_E[1] + 0.25, LANDING_E[3], V_TURN1, Z_LANDING, Z_LANDING, PAVE)  # N terrace
# ramp guard walls (0.25 m precast panels, 1.0 m over the walking surface)
wall(pm, LANDING_E[1], R2[0], LANDING_E[3], V_TURN1, Z_G + 0.05, Z_G + 0.05)       # rear wall (level top, seen)
wall(pm, R2[1], R1[0], V_RF, V_TOP, Z_G, Z_G)                                       # middle wall
wall(pm, R2[1], R1[0], V_TOP, V_TURN0, z2(V_TOP) + 1.0, z2(V_TURN0) + 1.0)
wall(pm, R1[1], R1[1] + 0.25, APRON[3], V_TURN0, z1(APRON[3]) + 1.0, z1(V_TURN0) + 1.0)   # front wall (rises N)
wall(pm, R1[1], R1[1] + 0.25, V_TURN0, V_TURN1 + 0.25, Z_TURN + 1.0, Z_TURN + 1.0)
wall(pm, LANDING_E[1], R1[1] + 0.25, V_TURN1, V_TURN1 + 0.25, Z_TURN + 1.0, Z_TURN + 1.0)   # north end wall
emit("F_E_Ramp", pm, "ENTRANCE")
# handrails: stair both sides + centre (on three posts), both sides of both ramp runs
for v in (ST_V[0] + 0.08, ST_V[1] - 0.13):
    rail_u(rails, ST_TOP - 0.3, ST_FOOT + 0.3, v, v + 0.05, Z_LANDING, Z_SF)
vc = sum(ST_V) / 2
rail_u(rails, ST_TOP - 0.3, ST_FOOT + 0.3, vc - 0.025, vc + 0.025, Z_LANDING, Z_SF)
for u in (ST_TOP + 0.15, (ST_TOP + ST_FOOT) / 2, ST_FOOT - 0.15):
    zt = Z_SF + RISE * (ST_N - 1 - math.floor((u - ST_TOP) / ST_T))               # tread under the post
    rails.box(u - 0.025, u + 0.025, vc - 0.025, vc + 0.025, zt, z_nose(u) + 0.86, BRONZE, "FBLR")
rail(rails, R1[0] + 0.08, R1[0] + 0.13, V_RF + 0.3, V_TURN0, z1(V_RF + 0.3), Z_TURN)
rail(rails, R1[1] - 0.13, R1[1] - 0.08, APRON[3], V_TURN0, z1(APRON[3]), Z_TURN)
rail(rails, R2[0] + 0.08, R2[0] + 0.13, V_TOP, V_TURN0, Z_LANDING, Z_TURN)
rail(rails, R2[1] - 0.13, R2[1] - 0.08, V_TOP, V_TURN0, Z_LANDING, Z_TURN)
emit("F_E_RampRails", rails, "RAIL_DETAIL", collide=False)

# Review fix: the opening under the EXIT sign is the garage exit, a vehicle roll-up door ~3.0 x 2.4 m flush with the
# sidewalk (Street View 130 N Bellefield, yaw 215), paired with the ENTER door north of the ramp
EXV = (-5.90, -2.90)
z_ex = dem_at(EXIT_FACE + 0.4, -4.4)
eb = MB(plan_map)
eb.box(EXIT_FACE - 0.50, EXIT_FACE, EXIT_E[2], EXV[0], ZB, EXIT_E[4], CONC, "FBTR", m_top=PAVE)      # jambs
eb.box(EXIT_FACE - 0.50, EXIT_FACE, EXV[1], EXIT_E[3], ZB, EXIT_E[4], CONC, "FBTR", m_top=PAVE)
eb.box(EXIT_FACE - 0.50, EXIT_FACE, EXV[0], EXV[1], z_ex + 2.40, EXIT_E[4], CONC, "TDR", m_top=PAVE)  # head
emit("F_E_ExitBlock", eb, "ENTRANCE")
ed = MB(plan_map)
ed.box(EXIT_FACE - 0.25, EXIT_FACE - 0.20, EXV[0], EXV[1], z_ex, z_ex + 2.40, BRONZE, "R")
for k in range(1, 12):
    z = z_ex + 2.40 * k / 12
    ed.box(EXIT_FACE - 0.20, EXIT_FACE - 0.17, EXV[0], EXV[1], z - 0.02, z + 0.02, BRONZE, "RTD")
emit("F_E_ExitDoor", ed, "DOOR_DETAIL", collide=False)
edc = MB(plan_map)
edc.face([(EXIT_FACE - 0.22, EXV[0], z_ex), (EXIT_FACE - 0.22, EXV[1], z_ex), (EXIT_FACE - 0.22, EXV[1], z_ex + 2.40),
          (EXIT_FACE - 0.22, EXV[0], z_ex + 2.40)], (1, 0, 0), BRONZE)
emit("F_E_ExitDoorPanel", edc, "ENTRANCE")
sg = MB(plan_map)
_vc = sum(EXV) / 2
sg.box(EXIT_FACE, EXIT_FACE + 0.04, _vc - 0.45, _vc + 0.45, z_ex + 2.55, z_ex + 2.87, SIGNM)
emit("SIGN_1", sg, "SIGN_DETAIL", collide=False, props={"text": "EXIT"})

# G-level service block with the roll-up garage door north of the ramp (Street View: ENTER sign on the wall)
gb = MB(plan_map)
G_U0, G_U1, G_V0, G_V1 = PLINTH_E[0], PLINTH_E[1], CV1 - BASE_SET, 13.30
z_gd = 13.05                   # review fix: terrain at the door face (REF_terrain 13.00-13.14), not the drive DEM
z_gtop = max(15.40, z_gd + 2.95)
gb.box(G_U0, G_U1 - 0.45, G_V0, G_V1, ZB, z_gtop, CONC, "FBTLR")
gb.box(G_U1 - 0.45, G_U1, G_V0, 10.40, ZB, z_gtop, CONC, "FBTR")                                 # opening jambs
gb.box(G_U1 - 0.45, G_U1, 12.90, G_V1, ZB, z_gtop, CONC, "FBTR")
gb.box(G_U1 - 0.45, G_U1, 10.40, 12.90, z_gd + 2.45, z_gtop, CONC, "TDR")                         # head
emit("F_E_ServiceBlock", gb, "ENTRANCE")
gd = MB(plan_map)
gd.box(G_U1 - 0.25, G_U1 - 0.20, 10.40, 12.90, z_gd, z_gd + 2.45, BRONZE, "R")                   # roll-up door
for k in range(1, 12):
    z = z_gd + 2.40 * k / 12
    gd.box(G_U1 - 0.20, G_U1 - 0.17, 10.40, 12.90, z - 0.02, z + 0.02, BRONZE, "RTD")            # slat lines
emit("F_E_GarageDoor", gd, "DOOR_DETAIL", collide=False)
gdc = MB(plan_map)                                                                                # collider panel
gdc.face([(G_U1 - 0.22, 10.40, z_gd), (G_U1 - 0.22, 12.90, z_gd), (G_U1 - 0.22, 12.90, z_gd + 2.40),
          (G_U1 - 0.22, 10.40, z_gd + 2.40)], (1, 0, 0), BRONZE)
emit("F_E_GarageDoorPanel", gdc, "ENTRANCE")
sg2 = MB(plan_map)
sg2.box(G_U1, G_U1 + 0.04, 10.60, 11.70, z_gd + 2.55, z_gd + 2.88, SIGNM)
emit("SIGN_2", sg2, "SIGN_DETAIL", collide=False, props={"text": "ENTER"})

# ================================================================================================ 5. roof
rf = MB(plan_map)
pu0, pu1, pv0, pv1, ptop = PENT_LO
for (a0, a1, b0, b1) in ((pu0, pu1, pv1, pv1 + 0.05), (pu0, pu1, pv0 - 0.05, pv0),
                         (pu1, pu1 + 0.05, pv0, pv1), (pu0 - 0.05, pu0, pv0, pv1)):
    horiz = (a1 - a0) > (b1 - b0)
    L = (a1 - a0) if horiz else (b1 - b0)
    n = max(1, round(L / 2.2))
    for i in range(n):
        t0, t1 = (i + 0.1) / n, (i + 0.9) / n
        if horiz:
            rf.box(a0 + L * t0, a0 + L * t1, b0, b1, Z_ROOF + 0.6, ptop - 0.5, BRONZE, "FBLRT")
        else:
            rf.box(a0, a1, b0 + L * t0, b0 + L * t1, Z_ROOF + 0.6, ptop - 0.5, BRONZE, "FBLRT")
hu0, hu1, hv0, hv1, htop = PENT_HI
for (a0, a1) in ((hu0 + 1.4, hu0 + 3.2), (hu1 - 3.0, hu1 - 1.2)):                 # upper louvres, both long sides
    for b0, b1 in ((hv1, hv1 + 0.05), (hv0 - 0.05, hv0)):
        rf.box(a0, a1, b0, b1, ptop + 0.6, htop - 0.6, BRONZE, "FBLRT")
for (u, v) in ((11.0, -7.5), (-1.0, 3.5), (5.5, 3.5)):                            # vents (lidar 40.0-40.6)
    rf.box(u - 0.35, u + 0.35, v - 0.35, v + 0.35, Z_ROOF - 0.05, 40.30, CONC)
    rf.box(u - 0.45, u + 0.45, v - 0.45, v + 0.45, 40.30, 40.45, BRONZE)
# (no roof hatch: the lidar shows none)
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
print("ENTRANCES", json.dumps({"main_sill": Z_LANDING, "stair_foot": Z_SF, "riser": round(RISE, 4), "ramp_foot": Z_RF, "turn": round(Z_TURN, 3),
                               "exit_sill": round(z_ex, 2), "garage_sill": round(z_gd, 2), "ZB": round(ZB, 2)}))
print("BOXES", n_boxes)
print("TRIS", total, json.dumps(tris))
print("MATS", len(mats), mats)
bpy.ops.wm.save_mainfile()

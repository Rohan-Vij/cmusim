# 300 S. Craig St. (OSM way/34262288, CMU map code 3SC, CMU Police; 4551 Filmore St is its south block)
# massing for CMU Sim. Re-runnable; rebuilds CRAIG_300 > CRAIG_300_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_300.blend \
#       --python blender/reference/craig_300/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_300/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 6.40; src/map.py prints height maps,
# src/edges.py wall extents, src/prof2.py cross-wall profiles, src/stats.py region stats; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (-312.0, 57.0), rotated TH = 5.55 deg (the OSM north / south walls and the
#       lidar wall lines, which are straight in G to +-0.1 m). u = dx cos + dy sin (+u = E, toward S Craig St),
#       v = -dx sin + dy cos (+v = N, toward Winthrop St; -v = S, toward Filmore St).
#   All heights below are h = z - 6.40 (the median bare-earth level of ref.json); Z = 6.40 + h.
# Building: two joined red-brick blocks with grey standing-seam metal mansards, renovated 2007 (LEED Silver):
#   NORTH block (u -24.05..15.6, v 0.40..25.65, plus a west strip down to v -5.25): brick walls to h 13.65, then a
#     mansard storey (steep lower face to 17.0 at 0.95 m in, shallow upper slope to the 17.65 ridge at 2.45 m in),
#     flat roof 17.1 behind it; arched dormers in the mansard on S Craig St and the north side.
#   SOUTH block (4551 Filmore; u -17.45..22.65, v -23.95..0.50): brick walls to 13.65, a short steep standing-seam
#     mansard (ridge 15.9 at 0.6 m in) on Filmore St and S Craig St, a painted-brick parapet (16.05) on the west
#     and north; roof membrane 14.6 (W) .. 15.2 (E), falling west.
#   PENTHOUSE: a grey corrugated-metal box on the north block, flush with its south wall (u -17.95..6.4, v 0.40..16.75,
#     top 21.75), with two rooftop fan units.
#   EAST TOWER: a brick stair/entrance tower projecting 1.55 m into S Craig St (u 10.4..17.15, v 7.2..11.05) with a
#     steep metal cap to a flat top at 20.4. NW TOWER: brick stair tower behind the north mansard (top 20.15).
#   WEST ANNEX: a one-storey lean-to at the west re-entrant corner (6.85 at the wall falling to 4.4 at v -8.95).
#   Two entrance canopies (h ~4.0) on S Craig St, one each side of the east tower.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_300", "CRAIG_300", "CRAIG_300_MASSING"

OX, OY, TH = -312.0, 57.0, 5.55
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 6.40


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 6.40) ----------------
# Outer faces (edges.py, h > 11 returns; the 13.6-13.7 eave returns sit on the face):
#   north block W -24.05 (eave returns at -24.0, min -24.02), N 25.65 (eave 13.62 at 25.5, max 25.71),
#   E 15.6 (eave 13.68 at 15.25-15.5, max 15.59); west strip S -5.25 (min -5.26 over v -6..-4).
#   south block S -23.95, E 22.65 (eave 13.67 at 22.5, max 22.77), W -17.45 (min -17.48), N 0.50 (coping 16.05 at
#   v 0.0-0.3, max 0.78). The north block's south wall: v 0.40 (penthouse returns from v 0.45; 17.66 coping at
#   v 0.25 east of the penthouse). The OSM outline is 0.5-1.6 m inside these on N, W and E and is not used.
NB_W, NB_N, NB_E, NB_S, STRIP_S = -24.05, 25.65, 15.6, 0.40, -5.25
SB_W, SB_E, SB_S, SB_N = -17.45, 22.65, -23.95, 0.50

# North block mansard (prof2.py profiles across the N, E and W faces; d = inset from the outer face):
#   d 0: 13.65 (eave)   d 0.95: 17.0 (top of the steep face)   d 2.45: 17.65 (ridge)   d 2.9: 17.1 (flat roof)
#   N: 13.62 @0.15, 17.0 @1.15, 17.66 @2.4-2.65, 17.17 @3.15     E: 13.7 @0.2, 16.93 @1.1, 17.59 @2.6, 17.11 @3.35
#   W: 13.7 @0.05, 17.0 @0.8, 17.59 @2.3, 17.11 @2.8. Flat roof: 17.10 median over 2,100 returns (17.04-17.18).
NB_EAVE, NB_STEEP, NB_RIDGE, NB_ROOF = 13.65, 17.0, 17.65, 17.10
MANS = (0.0, 0.95, 2.45, 2.9)
# Other north-block faces: S main wall (v 0.40) straight up to the 17.66 coping, roof 17.1 by 0.8 m in;
#   west strip S face (v -5.25) straight to 17.0 (the annex abuts below), then 17.06 -> 17.45 over 1.5 m;
#   west strip E face (u -17.45) above the south block parapet.
PARA_S = (0.0, 0.0, 0.0, 0.8)
PARA_STRIP_S = (0.0, 0.0, 1.5, 1.65)
PARA_STRIP_E = (0.0, 0.0, 0.0, 0.5)

# South block: walls to 13.65; S and E faces: steep standing-seam mansard to a 15.85 ridge at d 0.6, roof by d 0.8;
#   W face: painted-brick parapet 16.05 (0.5 m wide); N face east of the north block: coping 16.05 at v 0-0.3.
#   Ridge level modelled 15.95 for all four sides (+-0.1). Roof membrane plane (prof2.py along u, 16 m wide strip):
#   14.59 @u -16 .. 14.86 @u 0 .. 15.20 @u 20 -> h = 14.86 + 0.0169 u (median |res| < 0.03).
SB_RIDGE = 15.95
SB_MANS = (0.0, 0.6, 0.8)
SB_PARA = (0.0, 0.0, 0.45)


def sb_roof(u, v):
    return 14.86 + 0.0169 * u


# Penthouse (edges.py, h > 20.9): u -17.95 (min -17.8..-18.05) .. 6.4 (max 6.2-6.6), v 0.40 .. 16.75
#   (v max 16.35-16.72); top 21.73 median over 2,280 returns, coping 21.9-22.0 along the edges.
PH = (-17.95, 6.4, NB_S, 16.75, 21.75)
# Fan units on it (h > 22.05): u -9.30..-5.95, v 11.80..14.53, top 22.26; u -14.89..-13.06, v 3.61..4.72, top 22.19.
# Review (export pass): the DSM fan tops cover 0.4-0.6 m more than these boxes on Fan_1's S, E and N sides and on
#   Fan_2's E side, so the curbs are widened to match.
FAN1 = (-9.40, -5.50, 11.40, 15.00, 22.28)
FAN2 = (-14.90, -12.60, 3.60, 4.75, 22.20)

# East tower (edges.py / prof2.py h > 19): u 10.4 .. 17.15, v 7.2 .. 11.05; top 20.2-20.35 inside a 20.6 rim; the
#   outer (E) face reaches 16.9 at u 17.0-17.25 and the cap rises to 20.6 by u 16.25.
TOWER_E = (10.40, 17.15, 7.20, 11.05)
TOWER_E_FACE_H, TOWER_E_CAP_IN, TOWER_E_TOP = 16.90, 16.40, 20.40
# NW tower (h > 18.5): u -17.9 .. -10.4, v 21.0 .. 24.95; top 20.0 median (rim 20.5). Review (Apr 2024 Winthrop panos,
#   Google 3D from the NW): it is a brick shaft from grade on the Winthrop face that breaks the mansard, so it runs
#   from the base with its N face on the wall line (v 25.65).
TOWER_NW = (-17.90, -10.40, 21.00, NB_N, 20.15)

# West annex lean-to (prof2.py along v over u -23.5..-18.5): 6.81 @v -5.25 falling linearly to 4.45 @v -8.75
#   (0.69 per m); extent u -23.65 .. -17.45 (the south block's west wall), v -8.95 .. -5.25.
ANNEX = (-23.65, SB_W, -8.95, STRIP_S, 4.35, 6.85)

# South-block rooftop unit (h > 15.8 away from the walls): u -4.00..-2.51, v -13.12..-8.68, top 16.32.
RTU_S = (-4.00, -2.50, -13.12, -8.68, 16.32)

# Entrance canopies on S Craig St (h 3.4-4.6 returns just outside the east wall): south of the tower
#   u 15.6..17.4, v 0.6..6.7 (p50 3.87, p90 4.12); north of it u 15.6..17.6, v 15.7..19.9 (p50 3.99, p90 4.29).
CAN_S = (NB_E, 17.40, 0.90, 6.70, 3.80, 4.10)
CAN_N = (NB_E, 17.55, 15.70, 19.90, 3.90, 4.25)

# Not modelled (NOTES.md): street trees along S Craig St (u 22-24, h 3-8) and Filmore St, the trees north of the
#   building (u 16-18 and -22..-18 at v 26-29, h to 29), the 18-20 m returns at the penthouse's north edge (its
#   coping / a rail), the 17 m returns in the penthouse's fan well.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(poly, off=1.0):
    out = []
    n = len(poly)
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        nu, nv = (v1 - v0) / L, -(u1 - u0) / L          # outward normal of a CCW polygon
        for t in range(21):
            f = t / 20
            out.append(dem_at(*G(u0 + (u1 - u0) * f + nu * off, v0 + (v1 - v0) * f + nv * off)))
    return out


NB_POLY = [(NB_W, STRIP_S), (SB_W, STRIP_S), (SB_W, NB_S), (NB_E, NB_S), (NB_E, NB_N), (NB_W, NB_N)]
SB_POLY = [(SB_W, SB_S), (SB_E, SB_S), (SB_E, SB_N), (SB_W, SB_N)]

# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (ground 6.0-6.9, falling to the S / E).
_g = ring_ground(NB_POLY) + ring_ground(SB_POLY)
Z_GROUND_MIN = min(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)
hb = Z_BASE - H0

parent = bpy.data.collections.get(TOP)
if parent is None:
    parent = bpy.data.collections.new(TOP)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)

MATS = {
    "MAT_BrickRed": ((0.36, 0.13, 0.09, 1), 0.9, 0.0),          # walls, towers: red brick
    "MAT_MetalRoof": ((0.40, 0.42, 0.43, 1), 0.45, 0.6),        # standing-seam mansards, tower cap
    "MAT_MetalPanel": ((0.52, 0.54, 0.55, 1), 0.5, 0.5),        # penthouse corrugated cladding
    "MAT_RoofMembraneDark": ((0.10, 0.10, 0.11, 1), 0.9, 0.0),  # flat roofs (black membrane)
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),         # fan units, rooftop unit, canopies, annex roof
}
for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met

built = []


def finish(name, bm, mats):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [v.co.z for v in me.vertices]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def offset_ring(poly, offs):
    """Inset a CCW polygon: edge k moves inward by offs[k]; vertices are the intersections of adjacent offset lines."""
    n = len(poly)
    lines = []
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        du, dv = (u1 - u0) / L, (v1 - v0) / L
        iu, iv = -dv, du                                   # inward (left) normal
        lines.append(((u0 + iu * offs[k], v0 + iv * offs[k]), (du, dv)))
    out = []
    for k in range(n):
        (pa, da), (pb, db) = lines[k - 1], lines[k]
        den = da[0] * db[1] - da[1] * db[0]
        t = ((pb[0] - pa[0]) * db[1] - (pb[1] - pa[1]) * db[0]) / den
        out.append((pa[0] + da[0] * t, pa[1] + da[1] * t))
    return out


def loft(name, poly, rings, mats, mat_fn, cap_mat):
    """Closed solid: rings = [(h or f(u, v), per-edge insets)], bottom ring first; base cap + top cap."""
    bm = bmesh.new()
    rv = []
    for h, offs in rings:
        pts = offset_ring(poly, offs)
        rv.append([bm.verts.new((*G(u, v), Z(h(u, v) if callable(h) else h))) for u, v in pts])
    n = len(poly)
    f = bm.faces.new(rv[0][::-1])
    f.material_index = 0
    for r in range(len(rings) - 1):
        a, b = rv[r], rv[r + 1]
        for k in range(n):
            f = bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
            f.material_index = mat_fn(r, k, rings[r][1][k], rings[r + 1][1][k])
    f = bm.faces.new(rv[-1])
    f.material_index = cap_mat
    return finish(name, bm, mats)


def prism_u(name, u0, u1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism: polygon prof [(v, h), ...] (counter-clockwise in v-h) extruded along u from u0 to u1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u0, v), Z(h))) for v, h in prof]
    b = [bm.verts.new((*G(u1, v), Z(h))) for v, h in prof]
    f = bm.faces.new(a)
    f.material_index = cap_mat
    f = bm.faces.new(b[::-1])
    f.material_index = cap_mat
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


def prism_v(name, v0, v1, prof, mats, cap_mat=0, mat_of_edge=None):
    """Closed prism: polygon prof [(u, h), ...] extruded along v from v0 to v1."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v0), Z(h))) for u, h in prof]
    b = [bm.verts.new((*G(u, v1), Z(h))) for u, h in prof]
    f = bm.faces.new(a)
    f.material_index = cap_mat
    f = bm.faces.new(b[::-1])
    f.material_index = cap_mat
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = mat_of_edge(i) if mat_of_edge else 0
    return finish(name, bm, mats)


def box(name, u0, u1, v0, v1, h0, h1, mats, top_mat=0, side_mat=0):
    return prism_u(name, u0, u1, [(v0, h0), (v1, h0), (v1, h1), (v0, h1)], mats,
                   cap_mat=side_mat, mat_of_edge=lambda i: top_mat if i == 2 else side_mat)


def wall_or_metal(r, k, o0, o1):
    # vertical segments are brick wall / parapet; sloped segments are the standing-seam metal mansard
    return 0 if abs(o0 - o1) < 1e-6 else 1


# ---- north block: walls + mansard storey + flat roof, one closed loft ----
# edges: 0 strip S, 1 strip E, 2 main S, 3 E (S Craig St), 4 N, 5 W
nb_edges = [PARA_STRIP_S, PARA_STRIP_E, PARA_S, MANS, MANS, MANS]
nb_rings = [(hb, [0.0] * 6)] + [(h, [e[i] for e in nb_edges]) for i, h in
                                enumerate((NB_EAVE, NB_STEEP, NB_RIDGE, NB_ROOF))]
loft("M_North", NB_POLY, nb_rings, ["MAT_BrickRed", "MAT_MetalRoof", "MAT_RoofMembraneDark"], wall_or_metal, 2)

# ---- south block (4551 Filmore): walls + short mansard (S, E) / parapet (W, N) + sloped membrane roof ----
# edges: 0 S (Filmore St), 1 E (S Craig St), 2 N, 3 W
sb_edges = [SB_MANS, SB_MANS, SB_PARA, SB_PARA]
sb_rings = [(hb, [0.0] * 4)] + [(h, [e[i] for e in sb_edges]) for i, h in enumerate((NB_EAVE, SB_RIDGE, sb_roof))]
loft("M_South", SB_POLY, sb_rings, ["MAT_BrickRed", "MAT_MetalRoof", "MAT_RoofMembraneDark"], wall_or_metal, 2)

# ---- penthouse (bottom buried in the north block) + fan units ----
pu0, pu1, pv0, pv1, ph = PH
# The S face starts at the north-block S wall's coping (h 17.63), and the underside follows the wall top's 0.8 m
# slope 0.02 m below it, so the penthouse and the brick wall no longer share a plane (review defect 5).
prism_u("M_Penthouse", pu0, pu1,
        [(pv0 + PARA_S[3], NB_ROOF - 0.3), (pv1, NB_ROOF - 0.3), (pv1, ph), (pv0, ph), (pv0, NB_RIDGE - 0.02),
         (pv0 + PARA_S[3], NB_ROOF - 0.02)],
        ["MAT_MetalPanel", "MAT_RoofMembraneDark"], cap_mat=0, mat_of_edge=lambda i: 1 if i == 2 else 0)
box("M_Fan_1", FAN1[0], FAN1[1], FAN1[2], FAN1[3], ph - 0.2, FAN1[4], ["MAT_MetalGrey"])
box("M_Fan_2", FAN2[0], FAN2[1], FAN2[2], FAN2[3], ph - 0.2, FAN2[4], ["MAT_MetalGrey"])

# ---- east tower: brick shaft from the ground, steep metal cap on the street face, flat top ----
tu0, tu1, tv0, tv1 = TOWER_E
prism_v("M_Tower_E", tv0, tv1,
        [(tu0, hb), (tu1, hb), (tu1, TOWER_E_FACE_H), (TOWER_E_CAP_IN, TOWER_E_TOP), (tu0, TOWER_E_TOP)],
        ["MAT_BrickRed", "MAT_MetalRoof", "MAT_RoofMembraneDark"], cap_mat=0,
        mat_of_edge=lambda i: {2: 1, 3: 2}.get(i, 0))

# ---- NW stair tower (brick shaft from the ground on the Winthrop wall line, breaking the mansard) ----
box("M_Tower_NW", TOWER_NW[0], TOWER_NW[1], TOWER_NW[2], TOWER_NW[3], hb, TOWER_NW[4],
    ["MAT_BrickRed", "MAT_RoofMembraneDark"], top_mat=1)

# ---- west annex lean-to ----
au0, au1, av0, av1, alo, ahi = ANNEX
prism_u("M_Annex_W", au0, au1, [(av0, hb), (av1, hb), (av1, ahi), (av0, alo)],
        ["MAT_BrickRed", "MAT_MetalGrey"], cap_mat=0, mat_of_edge=lambda i: 1 if i == 2 else 0)

# ---- south-block rooftop unit ----
box("M_RTU_S", RTU_S[0], RTU_S[1], RTU_S[2], RTU_S[3], sb_roof(RTU_S[0], 0) - 0.3, RTU_S[4], ["MAT_MetalGrey"])

# ---- entrance canopies on S Craig St (thin closed slabs, back edge buried 0.05 m in the wall) ----
for nm, (cu0, cu1, cv0, cv1, ch0, ch1) in (("M_Canopy_S", CAN_S), ("M_Canopy_N", CAN_N)):
    box(nm, cu0 - 0.05, cu1, cv0, cv1, ch0, ch1, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()

# S Craig St storefront, Rose Tea Cafe + A2 Tacos y Tequila (OSM way/324870282, building=yes, NOT CMU) massing for
# CMU Sim. Re-runnable; rebuilds CRAIG_414 > CRAIG_414_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_414.blend \
#       --python blender/reference/craig_414/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_414/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 6.02 and prints a height map; src/scan.py,
#  src/edges.py and src/rtu.py are the strip scans, edge / plane fits and rooftop-object clusters; NOTES.md has the
#  tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local building grid: origin O = (-302.996, -26.889) (the OSM SW node), rotated TH = 4.7 deg (the same
#       rotation as craig_410 next door, whose S party wall runs along it). u = dx cos + dy sin (+u = E, toward
#       S Craig St; the street front is the EAST face, u = 21.20), v = -dx sin + dy cos (+v = N, toward Caliban Book
#       Shop, craig_410; -v = S, toward Subway, way/272917029).
#   craig_410's grid G' maps to this one by u = u' - 8.198, v = v' + 10.546.
#   All heights below are h = z - 6.02 (the median bare-earth level of ref.json); Z = 6.02 + h.
# Building: a one-storey flat-roofed retail block, 412-414 S Craig St (A2 Tacos y Tequila, vacant in Sep 2026, and
#   Rose Tea Cafe), 10.25 m wide and ~21 m deep. Party walls N (Caliban, roof ~1 m lower) and S (Subway, the same roof
#   continues with no break). The membrane roof falls ~0.6 m from the front to the rear car park; a raised wedge in the
#   SW rear corner falls the other way. A 0.65 m deep fascia (the grey horizontal-siding sign band in Street View)
#   stands 0.7 m proud of the roof along the front; a low parapet runs along the N party wall.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_414", "CRAIG_414", "CRAIG_414_MASSING"

OX, OY, TH = -302.996, -26.889, 4.7
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 6.02


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 6.02) ----------------
# E (S Craig St front) 21.20: max u of roof returns 21.07-21.29 (p98 21.01-21.21) over the strips the street trees
#   leave clear (v -1..2, 7..9). OSM slants 20.59 (S) .. 21.32 (N); Caliban's front is at u 21.30.
# S -0.25: the roof is continuous with Subway's (same plane, median residual 0.013 m), so the lidar cannot split it.
#   The party line is placed from Street View (411 S Craig pano, fov fitted f = 414 px): the brick pier between Subway
#   and Rose Tea projects to v -0.28, which is also OSM's SE node (20.59, -0.24). Kept parallel to the N wall (OSM's
#   rear jog to (3.95, 0.85) is not in the lidar: the roof and the SW wedge run on south to v -1.0 at u 1..4).
# N 10.00: roof returns stop at v 9.75-9.85; a 0.25 m no-return band (the ~1 m drop face) separates them from Caliban's
#   roof (h 2.0-2.7 from v 10.1). A low parapet shows at v 9.3-9.75, 0.35-0.45 m above the roof (rtu.py clusters).
#   craig_410 models its S wall at v 10.146 and saw our parapet at v 9.55-9.95 (h 3.7-4.1).
# W (rear) u = 0.65 - 0.24 v: min u of roof returns 0.54 (v 0), 0.19 (v 2), -0.33 (v 3), -0.71 (v 5), -0.89 (v 6),
#   -1.25 (v 7), -1.13 (v 8); OSM's W line is u = -0.154 v.
# NW notch u < 2.20, v > 9.25: no returns at all over u -1.6..2.2, v 9.3..10.0 (the roof stops at v 9.1-9.3 there) and
#   the N parapet starts at u 2.3 (cluster u 2.32-2.82, v 9.24-9.33).
E_, S_, N_ = 21.20, -0.25, 10.00


def W_(v):
    return 0.65 - 0.24 * v


NOTCH_U, NOTCH_V = 2.20, 9.25


# Roof membrane plane (lstsq over 2,507 interior returns, median |res| 0.033 m, p90 0.103): falls to the rear,
#   h 3.66 at the front parapet foot, 3.0 at the rear wall.
def roof(u, v):
    return 3.059 + 0.03103 * u + 0.00393 * v


# SW rear wedge (u W..4.3, v -0.25..3.35): the roof here rises toward the rear wall instead, h 3.85 at u 0.3 down to
#   3.15-3.2 at u 4.3-4.6, where it meets the main plane (0.25 m strips). Its N side shows as a 0.44 m ridge
#   (cluster u 1.40-3.57, v 3.13-3.60); north of v 3.3 the rear is low again (h 2.82-2.95).
WEDGE_U1, WEDGE_V1 = 4.30, 3.35


def wedge(u, v):
    return 3.85 - 0.163 * (u - 0.3)


# Front fascia / sign band: roof returns jump from 3.70 to 4.33-4.45 at u 20.55-20.60 and stay there to the front
#   (p50 4.35-4.40 in every clear strip; 4.44 at v 9-9.8).
FASCIA_U0, FASCIA_TOP = 20.55, 4.40
# N parapet (0.45 m, top 0.42 m over the roof plane).
NPARA_W, NPARA_UP = 0.45, 0.42

# Rooftop units (rtu.py: returns > 0.3 m above the roof, clustered at 0.25 m; extents p2..p98, top ~ p90).
UNITS = [
    ("M_RTU_1", 9.95, 11.70, 1.14, 4.27, 4.92),    # main unit, 83 returns, p50 4.84 p90 4.94
    ("M_RTU_2", 12.70, 14.08, -0.20, 1.10, 4.44),  # on the S party line, 28 returns, p50 4.35 p90 4.46
    ("M_RTU_3", 8.83, 10.01, 0.32, 0.89, 4.53),    # 16 returns, p50 4.47 p90 4.55
    ("M_Unit_4", 16.72, 17.39, 7.74, 8.21, 4.62),  # 9 returns, p50 4.52 p90 4.65
    ("M_Vent_1", 7.81, 8.11, -0.07, 0.43, 4.44),   # 5 returns
    ("M_Vent_2", 4.35, 4.58, 6.32, 6.61, 4.19),    # 6 returns
    ("M_Vent_3", 13.08, 13.37, 1.99, 2.17, 4.32),  # 3 returns
]

# Not modelled: the S Craig street trees, the lamp post, the white dumpster enclosure behind the NW corner (outside the
# outline, no lidar returns > 1.5 m), the Subway roof south of v -0.25.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


POLY = [(W_(S_), S_), (E_, S_), (E_, N_), (NOTCH_U, N_), (NOTCH_U, NOTCH_V), (W_(NOTCH_V), NOTCH_V)]
# CCW; edges 0 S (Subway party wall), 1 E (S Craig St), 2 N (Caliban party wall), 3 notch E side, 4 notch S side,
# 5 W (rear, car park)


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


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (S Craig St sidewalk 4.7-5.2, falling S;
# the rear car park 6.2-6.3).
_g = ring_ground(POLY)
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
    "MAT_Brick": ((0.45, 0.22, 0.16, 1), 0.85, 0.0),            # walls (red brick piers / party walls; facade pass splits)
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.9, 0.0),  # flat roof (dark membrane)
    "MAT_SidingGrey": ((0.62, 0.62, 0.60, 1), 0.8, 0.0),        # front fascia (grey horizontal siding sign band)
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),         # rooftop units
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


def prism(name, poly, hbot, htop, mats, side_mat=0, top_mat=0, bot_mat=0):
    """Closed solid over a CCW polygon; hbot / htop are numbers or f(u, v) (planar per corner)."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v), Z(hbot(u, v) if callable(hbot) else hbot))) for u, v in poly]
    b = [bm.verts.new((*G(u, v), Z(htop(u, v) if callable(htop) else htop))) for u, v in poly]
    f = bm.faces.new(a[::-1])
    f.material_index = bot_mat
    f = bm.faces.new(b)
    f.material_index = top_mat
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = side_mat
    return finish(name, bm, mats)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def buried(d=0.15):
    return lambda u, v: roof(u, v) - d


# ---- main block: walls straight to the sloping membrane roof (one closed prism, planar top) ----
prism("M_Main", POLY, hb, roof, ["MAT_Brick", "MAT_RoofMembraneDark"], side_mat=0, top_mat=1)

# ---- SW rear wedge, rising to the rear wall (bottom buried 0.15 m in the main roof) ----
WPOLY = [(W_(S_), S_), (WEDGE_U1, S_), (WEDGE_U1, WEDGE_V1), (W_(WEDGE_V1), WEDGE_V1)]
prism("M_Wedge", WPOLY, buried(), wedge, ["MAT_Brick", "MAT_RoofMembraneDark"], side_mat=0, top_mat=1)

# ---- front fascia / sign band (front face 0.02 m behind the main front to avoid a shared face) ----
prism("M_Fascia", rect(FASCIA_U0, E_ - 0.02, S_ + 0.02, N_ - 0.02), buried(), FASCIA_TOP,
      ["MAT_SidingGrey"])

# ---- low N parapet on the Caliban party wall, from the notch to the fascia ----
prism("M_ParapetN", rect(NOTCH_U + 0.02, FASCIA_U0 - 0.01, N_ - NPARA_W, N_ - 0.02), buried(),
      lambda u, v: roof(u, v) + NPARA_UP, ["MAT_Brick"])

# ---- rooftop units (bottoms buried 0.15 m in the roof) ----
for nm, a0, a1, b0, b1, t in UNITS:
    prism(nm, rect(a0, a1, max(b0, S_ + 0.02), b1), buried(), t, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("corners W:", [tuple(round(c, 2) for c in G(u, v)) for u, v in POLY])

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()

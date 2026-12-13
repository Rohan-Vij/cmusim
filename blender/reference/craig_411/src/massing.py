# 411 South Craig Street (Grapow Asian Street Food; OSM way/172662340, NOT CMU) massing for CMU Sim. Re-runnable;
# rebuilds CRAIG_411 > CRAIG_411_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_411.blend \
#       --python blender/reference/craig_411/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_411/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 5.44 and prints a height map; NOTES.md has the
# tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = local grid, the SAME grid as craig_407 (its south neighbour wall is our north wall):
#       origin O = (-266.0, -8.75), rotated TH = 5.0 deg. u = dx cos + dy sin (+u = E, away from S Craig St),
#       v = -dx sin + dy cos (+v = N, toward 407 S Craig; -v = S, toward Union Grill way/172662341).
#   Heights h = z - 5.44 (the median bare-earth level of ref.json); Z = 5.44 + h.
# Building: a two-storey, flat-roofed, buff-brick commercial row building on the EAST side of S Craig St (front = the
#   WEST face, u = 1.0), between the white-painted 407 S Craig (CMU, N) and the one-storey front of Union Grill (S).
#   Bracketed sheet-metal cornice with a central triangular pediment over the street front; dark membrane roof with a
#   row of curb fans, a duct, and three HVAC units at the rear (east) end.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_411", "CRAIG_411", "CRAIG_411_MASSING"

OX, OY, TH = -266.0, -8.75, 5.0
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 5.44


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 5.44) ----------------
# Front (S Craig St): u = 1.00. Min u of roof / parapet returns per 0.5 m strip 0.64..1.5 (the cornice projects and a
#   street tree / awning smears the strip at v -4.5..-2); 407 S Craig's front, the same street wall, is at u 1.00.
FRONT = 1.00
# Rear (Zebina Way yard side): u = 38.25. Largest u of roof returns per 1 m strip 38.0..38.3, first ground return
#   38.2..38.5 (OSM: 37.3..37.4).
REAR = 38.25
# North: v = -1.25, craig_407's south wall line (its coping, h 8.33 here, starts at v -1.5; our roof h 7.55 runs up to
#   it). OSM puts the shared line at v 0 (1.25 m into 407).
NORTH = -1.25
# South (party wall above Union Grill's one-storey roof, h 3.5): lowest v of roof returns / highest v of the h<5
#   returns per 2 m strip: -8.65 at u 0..2 -> -8.2 at u 36..38, one straight line v = -8.62 + 0.011 u
#   (OSM: v -7.3, 1.3 m too far north).


def south_v(u):
    return -8.62 + 0.011 * u


# Roof membrane plane (lstsq over 1,769 interior returns, outliers > 0.15 m dropped, median |res| 0.026 m):
#   h = 7.674 - 0.00179 u + 0.02522 v, i.e. 7.45 at the S wall, 7.64 at the N wall: drains south.
def roof(u, v):
    return 7.674 - 0.00179 * u + 0.02522 * v


# Street-front parapet behind the cornice (Street View Sep 2026: buff brick parapet over a bracketed grey cornice).
#   Returns in u 0.9..1.9 sit at roof level + 0.05..0.15 away from the pediment and the end piers.
PARA_D, PARA_TOP = 0.45, 7.70
# Central pediment: profile maxima per 0.5 m strip rise 7.57 (v -7.25) -> 7.81 (-6.25) -> 8.11 (-5.25) -> 7.81 (-3.75)
#   -> 7.5 (-3.25): a gable ~4.6 m wide, peak h 8.20 at v -5.1 (the building centre line is v -4.95).
PED = (-7.40, -5.10, -2.80, 7.62, 8.20)    # v0, v peak, v1, eaves h, peak h
PED_D = 0.60
# End piers / cornice end blocks at both ends of the front: max 7.91 at v -8.75 (u 1.3..1.5), 7.97 at v -2.25.
PIERS = [(-8.62, -8.10, 7.90), (-2.45, -1.25, 7.95)]

# Rooftop units: connected components of the 0.25 m raster of h - roof > 0.3 (dh p50 / p90), boxes by eye on the
# 0.5 m map. Google top-down: a row of teal curb fans along the north half, a duct beside the first, a long box and
# two larger units at the east end.
UNITS = [
    # (name, u0, u1, v0, v1, top above the roof plane at the unit centre)
    ("M_RTU_SE", 34.25, 37.00, -7.50, -5.25, 1.76),   # 62 cells, dh p50 1.76 p90 1.84
    ("M_RTU_NE", 34.50, 36.50, -4.75, -2.00, 1.71),   # 58 cells, dh p50 1.71 p90 1.77
    ("M_RTU_Mid", 31.75, 33.75, -5.25, -3.50, 1.95),  # 24 cells, dh p50 1.91 p90 2.18
    ("M_Duct", 16.00, 16.70, -5.30, -1.75, 1.10),     # N-S run of returns at +1.02..1.25 (sparse: dark sheet metal)
    ("M_Fan_1", 14.15, 15.35, -3.80, -2.70, 0.22),    # curb fans: +0.1..0.25 (0.45 for Fan_5) in v -3.75..-2.75
    ("M_Fan_2", 17.15, 18.35, -3.80, -2.70, 0.22),
    ("M_Fan_3", 20.15, 21.35, -3.80, -2.70, 0.22),
    ("M_Fan_4", 22.90, 24.10, -3.80, -2.70, 0.22),
    ("M_Fan_5", 26.10, 27.40, -3.95, -2.45, 0.42),    # 17 cells, dh p50 0.39 p90 0.45
]
# Not modelled (NOTES.md): the street tree and the sidewalk awning / sign returns west of u 1, 407's coping (v > -1.5).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


POLY = [(FRONT, south_v(FRONT)), (REAR, south_v(REAR)), (REAR, NORTH), (FRONT, NORTH)]   # CCW: S, E, N, W edges


def ring_ground(poly, off=1.0):
    out = []
    n = len(poly)
    for k in range(n):
        (u0, v0), (u1, v1) = poly[k], poly[(k + 1) % n]
        L = math.hypot(u1 - u0, v1 - v0)
        nu, nv = (v1 - v0) / L, -(u1 - u0) / L
        for t in range(21):
            f = t / 20
            out.append(dem_at(*G(u0 + (u1 - u0) * f + nu * off, v0 + (v1 - v0) * f + nv * off)))
    return out


_g = ring_ground(POLY)
Z_GROUND_MIN = min(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)
hb = Z_BASE - H0
_front = [dem_at(*G(FRONT - 1.0, -8.6 + 7.35 * t / 20)) for t in range(21)]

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
    "MAT_BrickBuff": ((0.66, 0.57, 0.43, 1), 0.85, 0.0),        # buff brick front / walls (facade pass splits)
    "MAT_RoofMembraneDark": ((0.16, 0.16, 0.17, 1), 0.9, 0.0),  # flat roof
    "MAT_CorniceGrey": ((0.45, 0.48, 0.50, 1), 0.6, 0.1),       # sheet-metal cornice / pediment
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


def prism(name, poly, h0, h1, mats, top_mat=0, side_mat=0):
    """Closed prism over a CCW (u, v) polygon; h0 / h1 are numbers or f(u, v) (bottom / top)."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v), Z(h0(u, v) if callable(h0) else h0))) for u, v in poly]
    b = [bm.verts.new((*G(u, v), Z(h1(u, v) if callable(h1) else h1))) for u, v in poly]
    n = len(poly)
    f = bm.faces.new(a[::-1])
    f.material_index = side_mat
    f = bm.faces.new(b)
    f.material_index = top_mat
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]])
        f.material_index = side_mat
    return finish(name, bm, mats)


def gable(name, u0, u1, prof, mats):
    """Closed extrusion along u of a CCW (v, h) profile polygon (u0 = street face, u1 = back face)."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u0, v), Z(h))) for v, h in prof]
    b = [bm.verts.new((*G(u1, v), Z(h))) for v, h in prof]
    n = len(prof)
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([a[i], b[i], b[j], a[j]])
    return finish(name, bm, mats)


# ---- main block: walls to the roof plane, membrane roof draining south ----
prism("M_Main", POLY, hb, roof, ["MAT_BrickBuff", "MAT_RoofMembraneDark"], top_mat=1)

# ---- street-front parapet (outer face 0.02 m behind the front; bottom buried 0.15 m in the roof) ----
f0 = FRONT + 0.02
prism("M_Parapet_W", [(f0, south_v(f0)), (f0 + PARA_D, south_v(f0 + PARA_D)), (f0 + PARA_D, NORTH), (f0, NORTH)],
      lambda u, v: roof(u, v) - 0.15, PARA_TOP, ["MAT_BrickBuff"])

# ---- end piers over the cornice ends ----
for k, (v0, v1, top) in enumerate(PIERS):
    a0 = max(v0, south_v(f0))
    prism(f"M_Pier_{'SN'[k]}", [(f0, a0), (f0 + 0.6, a0), (f0 + 0.6, v1), (f0, v1)],
          lambda u, v: roof(u, v) - 0.15, top, ["MAT_BrickBuff"])

# ---- central pediment (triangular gable over the cornice) ----
pv0, pvp, pv1, pe, pp = PED
pb = roof(f0, pvp) - 0.15
gable("M_Pediment", f0, f0 + PED_D, [(pv0, pb), (pv1, pb), (pv1, pe), (pvp, pp), (pv0, pe)], ["MAT_CorniceGrey"])

# ---- rooftop units (bottoms buried 0.15 m in the roof; tops relative to the roof plane at the unit centre) ----
for nm, a0, a1, b0, b1, dh in UNITS:
    top = roof((a0 + a1) / 2, (b0 + b1) / 2) + dh
    prism(nm, [(a0, b0), (a1, b0), (a1, b1), (a0, b1)], lambda u, v: roof(u, v) - 0.15, top, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "TRIS", tris)
print("front sidewalk DEM S->N", [round(z, 2) for z in _front[::4]])
print("corners W:", [tuple(round(c, 2) for c in G(*p)) for p in POLY])

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()

# 413 South Craig Street, Union Grill (OSM way/172662341, amenity=restaurant, NOT CMU) massing for CMU Sim.
# Re-runnable; rebuilds CRAIG_413 > CRAIG_413_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_413.blend \
#       --python blender/reference/craig_413/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/craig_413/ref.json
# (src/prof.py -> _pts.npy, src/scan.py strip scans, src/rtu.py rooftop-object clusters; NOTES.md has the tables).
#
# Frame: grid G is the SAME grid as craig_411 / craig_407: origin O = (-266.0, -8.75), rotated 5.0 deg.
#   u = dx cos + dy sin (+u = east, away from S Craig St); v = -dx sin + dy cos (+v = north).
#   The front (S Craig St) is the WEST face at u = 1.00, the same street line as 411 and 407.
#   Heights h = Z - 5.44 (the craig_411 datum), Z = 5.44 + h.
#
# The building (Street View Sep 2026 + Google 3D obliques): a ONE-storey restaurant, 7.9 m wide and 32.6 m deep,
#   squeezed between 411 S Craig (Grapow, 2 storeys, N) and the 3-storey white corner block (Sushi Fuku / Starbucks, S).
#   Flat light membrane roof at h 3.45-3.55 with seven rooftop units, a navy sign-band parapet across the front
#   ("UNION * GRILL" in gold letters, h 4.33), a low rear parapet, and a small gabled shed (walk-in cooler / store)
#   plus a door canopy behind the rear wall, facing the Zebina Way service yard.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "craig_413", "CRAIG_413", "CRAIG_413_MASSING"

OX, OY, TH, H0 = -266.0, -8.75, math.radians(5.0), 5.44
_c, _s = math.cos(TH), math.sin(TH)


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G) ----------------
# Front: u 1.00 (411's front line; the first returns are at u 0.75-1.0 h 3.24 = the awning lip, the sign-band parapet
#   returns start at u 1.09).
FRONT = 1.00
# Rear wall: u 33.60 (main roof h 3.55 to u 33.0, rear parapet returns h 3.74-3.90 at u 32.92..33.58, the shed roof
#   h <= 3.12 from u 33.64).
REAR = 33.60


# North: the party wall with 411 = craig_411's south wall line v = -8.62 + 0.011 u (our roof returns end at v -8.1..-8.6
#   below 411's wall, 411's roof returns start at v -8.3..-8.7). 2 cm off it so the two models never share a plane.
def north_v(u):
    return -8.62 + 0.011 * u - 0.02


# South: the party wall with the white corner block (way/172661493). The neighbour's high returns (h 10.5-13) reach
#   v -16.5..-17.15 (median -16.8 over u 0..32) and our roof returns end at v -16.7..-16.9.
SOUTH = -16.80
# Faces that run along the south party wall above the roof (band, parapet, curb, copings, flashing) stop 3 cm short of
#   it, so they never share craig_417's north-wall plane (NORTH = -16.79 in craig_417/src/massing.py).
SOUTH_IN = SOUTH + 0.03


# Roof plane (lstsq over 2,763 returns, u 2.2..33, v -16..-9.3; median |res| 0.017 m, p95 0.078 m):
def roof_h(u, v):
    return 3.4132 + 0.0032 * u - 0.0021 * v


# Sign-band parapet across the front: returns u 1.09..1.93, v -16.25..-9.46, h p10 4.18 / p50 4.30 / p90 4.35.
SIGN_D, SIGN_TOP = 0.95, 4.33
# Rear parapet: u 32.92..33.58, h p50 3.81 / p90 3.90.
REAR_PARA_D, REAR_PARA_TOP = 0.60, 3.85
# South curb / cricket against the corner block's wall, rear half only: rises from h 3.66 at u 21 to 3.85-4.0 at u 24-30
#   over v -16.5..-16.0 (u < 21 the roof stays flat to the wall).
CURB = (22.0, REAR - REAR_PARA_D + 0.01, SOUTH_IN, -16.05, 3.88)
# Rooftop units (src/rtu.py clusters: n, u, v ranges, h p90):
RTUS = [
    ("M_RTU_1", 3.90, 6.95, -16.10, -13.55, 4.62),    # n 64, p50 4.52 p90 4.65 (two units side by side in the top-down)
    ("M_RTU_2", 12.95, 16.85, -14.20, -11.95, 4.68),  # n 97, p90 4.69
    ("M_RTU_3", 25.05, 27.70, -14.75, -12.50, 4.88),  # n 97, p90 4.90
    ("M_RTU_4", 25.60, 28.80, -11.70, -9.30, 4.70),   # n 124, p90 4.72
    ("M_RTU_5", 30.55, 31.60, -14.10, -12.85, 4.92),  # n 34, p90 4.94
    ("M_RTU_6", 30.70, 31.70, -11.40, -10.45, 4.80),  # n 17, p90 4.82
    ("M_RTU_7", 23.40, 24.30, -14.60, -14.25, 4.72),  # n 7, small curb fan / vent, p90 4.71
]
# Rear shed: gabled, ridge along u at v -12.65 (h 3.12), eaves h 2.40 at v -14.45 / -10.85 (lstsq over 149 returns:
#   h = 3.125 - 0.422 |v + 12.65|), from the rear wall to u 36.10 (last returns u 36.0-36.1).
SHED = (REAR - 0.02, 36.10, -14.45, -10.85, 2.40, 3.12)
# Rear door canopy: flat returns h 1.98-2.16 at u 33.5..34.3, v -10.8..-9.75.
CANOPY = (REAR - 0.02, 34.35, -10.85, -9.70, 1.92, 2.08)

# Not modelled: the S Craig street tree in front (h 13.5 at u -3..0, v -9..-10), the awning / gooseneck lamps / sidewalk
#   cafe railing west of u 1 (facade pass), the gutter flashing up 411's wall (h 3.6-3.8 at v -9.2..-8.6).

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json", encoding="utf-8"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int((x - X0) / C), 0), NX - 1)
    j = min(max(int((y - Y0) / C), 0), NY - 1)
    return DZ[j * NX + i]


POLY = [(FRONT, SOUTH), (REAR, SOUTH), (REAR, north_v(REAR)), (FRONT, north_v(FRONT))]   # CCW in G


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


# Base: 0.3 m below the lowest bare-earth cell within 1 m outside the walls (the S Craig sidewalk, 4.7-4.8).
_g = ring_ground(POLY)
Z_GROUND_MIN = min(_g)
Z_BASE = round(Z_GROUND_MIN - 0.3, 2)
_front = [dem_at(*G(FRONT - 1.0, SOUTH + (north_v(0) - SOUTH) * t / 20)) for t in range(21)]
_rear = [dem_at(*G(36.6, SOUTH + (north_v(36) - SOUTH) * t / 20)) for t in range(21)]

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
    "MAT_PaintedMasonry": ((0.62, 0.61, 0.58, 1), 0.85, 0.0),    # side / rear walls (grey painted block; facade splits)
    "MAT_PaintNavy": ((0.06, 0.08, 0.16, 1), 0.6, 0.0),          # the navy sign band and storefront surround
    "MAT_RoofMembraneLight": ((0.72, 0.68, 0.60, 1), 0.9, 0.0),  # tan / weathered light membrane (top-down)
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),          # rooftop units, shed roof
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


def prism(name, poly, h0, h1, mats, top_mat=0, side_mat=0, bot_mat=0):
    """Closed solid over a CCW polygon in G; h0 / h1 are heights h or f(u, v)."""
    bm = bmesh.new()
    a = [bm.verts.new((*G(u, v), Z(h0(u, v) if callable(h0) else h0))) for u, v in poly]
    b = [bm.verts.new((*G(u, v), Z(h1(u, v) if callable(h1) else h1))) for u, v in poly]
    f = bm.faces.new(a[::-1]); f.material_index = bot_mat
    f = bm.faces.new(b); f.material_index = top_mat
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new([a[i], a[j], b[j], b[i]]); f.material_index = side_mat
    return finish(name, bm, mats)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


hb = Z_BASE - H0

# ---- main one-storey block ----
prism("M_Main", POLY, hb, roof_h, ["MAT_PaintedMasonry", "MAT_RoofMembraneLight"], top_mat=1)

# ---- sign-band parapet across the front (navy, carries the UNION * GRILL letters in the facade pass) ----
f0, f1 = FRONT + 0.01, FRONT + SIGN_D
_sb = prism("M_SignBand", [(f0, SOUTH_IN), (f1, SOUTH_IN), (f1, north_v(f1) - 0.01), (f0, north_v(f0) - 0.01)],
      lambda u, v: roof_h(u, v) - 0.10, SIGN_TOP, ["MAT_PaintNavy", "MAT_PaintedMasonry"])
# the band's back (east) face, seen only from the roof and the neighbours' windows, is plain painted masonry
for _p in _sb.data.polygons:
    if _p.normal.x * _c + _p.normal.y * _s > 0.9:
        _p.material_index = 1

# ---- rear parapet ----
r0, r1 = REAR - REAR_PARA_D, REAR - 0.01
prism("M_Parapet_E", [(r0, SOUTH_IN), (r1, SOUTH_IN), (r1, north_v(r1) - 0.01), (r0, north_v(r0) - 0.01)],
      lambda u, v: roof_h(u, v) - 0.10, REAR_PARA_TOP, ["MAT_PaintedMasonry"])

# ---- south curb (rear half) ----
cu0, cu1, cv0, cv1, ct = CURB
prism("M_Curb_S", rect(cu0, cu1, cv0, cv1), lambda u, v: roof_h(u, v) - 0.10, ct, ["MAT_PaintedMasonry"])

# ---- rooftop units ----
for nm, u0, u1, v0, v1, t in RTUS:
    prism(nm, rect(u0, u1, v0, v1), lambda u, v: roof_h(u, v) - 0.10, t, ["MAT_MetalGrey"])

# ---- rear shed (gabled, ridge along u) ----
su0, su1, sv0, sv1, he, hr = SHED
vm = (sv0 + sv1) / 2
bm = bmesh.new()
prof = [(sv0, hb), (sv1, hb), (sv1, he), (vm, hr), (sv0, he)]      # CCW seen from +u (v across, h up)
A = [bm.verts.new((*G(su0, v), Z(h))) for v, h in prof]
B = [bm.verts.new((*G(su1, v), Z(h))) for v, h in prof]
bm.faces.new(A[::-1]).material_index = 0
bm.faces.new(B).material_index = 0
for i in range(5):
    j = (i + 1) % 5
    bm.faces.new([A[i], A[j], B[j], B[i]]).material_index = 1 if i in (2, 3) else 0
finish("M_Shed", bm, ["MAT_PaintedMasonry", "MAT_MetalGrey"])

# ---- rear door canopy (thin slab off the rear wall) ----
cu0, cu1, cv0, cv1, cb, ctop = CANOPY
prism("M_Canopy_E", rect(cu0, cu1, cv0, cv1), cb, ctop, ["MAT_MetalGrey"])

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("Z_GROUND_MIN", round(Z_GROUND_MIN, 2), "Z_BASE", Z_BASE, "front ground", round(min(_front), 2), round(max(_front), 2),
      "rear ground", round(min(_rear), 2), round(max(_rear), 2), "TRIS", tris)
print("CORNERS W", [tuple(round(c, 3) for c in G(u, v)) for u, v in POLY])

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    worst = r.pop("worst_cells", None)
    print("VERIFY", json.dumps(r))
    print("WORST", json.dumps(worst[:12] if worst else None))
    bpy.ops.wm.save_mainfile()

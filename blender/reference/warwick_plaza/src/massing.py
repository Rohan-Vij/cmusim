# Warwick Plaza (5048 Fifth Ave, OSM way/166507535) massing for CMU Sim. Not CMU (cmu:false).
# Re-runnable; rebuilds WARWICK_PLAZA > WARWICK_PLAZA_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/warwick_plaza.blend \
#       --python blender/reference/warwick_plaza/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/warwick_plaza/ref.json with
# src/fit.py (edge extremes per 1 m slice), src/zstat.py (z percentiles in a box), src/grid.py (coded height grids)
# and src/mask.py (flat-roof cell masks); see NOTES.md.
# Building: 1959 mid-century modern co-operative apartment block (listings: "built 1959", units 101 / 306 -> three
#   residential floors over a ground / garage level), tan-orange brick, flat roof with a thin projecting white eave,
#   vertical window stacks with sea-green spandrel panels, a long cantilevered canopy over the recessed ground
#   storey along Fifth Ave, stacked balconies on the E and W end walls, garage doors at both ends.
# Plan: two bars meeting at a shallow kink on the Fifth Ave front plus a short rear wing up the hill:
#   W bar   on grid A (rotated -6.0 deg: u = x cos + y sin, v = -x sin + y cos with TH = -6)
#   E bar   on grid B (rotated +17.3 deg), so the front bends ~23 deg at x ~474
#   S wing  roughly on world axes (S face +5.2 deg), x 465.3 .. 487.5 down to y ~234.3
# All outline lines are ROOF EAVE edges (the eave slab overhangs the brick walls; the facade pass sets the walls
# back). Frame: Blender X = east, Y = north, Z = NAVD88 - 272 m.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "warwick_plaza", "WARWICK_PLAZA", "WARWICK_PLAZA_MASSING"


def u_line(th, u):
    """grid line u = const (x cos + y sin = u): (point, direction)"""
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return (u * c, u * s), (-s, c)


def v_line(th, v):
    """grid line v = const (-x sin + y cos = v): (point, direction)"""
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return (-v * s, v * c), (c, s)


def two_pt(p, q):
    return p, (q[0] - p[0], q[1] - p[1])


def X(l1, l2):
    (p, r), (q, s) = l1, l2
    den = r[0] * s[1] - r[1] * s[0]
    t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
    return (p[0] + t * r[0], p[1] + t * r[1])


# ---------------- measured lines ----------------
# fit.py, roof band z 27.4-28.2, per-1 m slice extremes p50 [p10..p90] (trees excluded by the band / by inspection):
#   W bar N face (Fifth Ave)  grid A v 315.79 [315.61..315.99]   (u 421..443, very clean)
#   W bar W end               grid A u 421.75 [421.63..421.88]   (lower values are tree points west of the end)
#   W bar S face              grid A v 296.72 [296.62..296.84]   (u 422..437; trees over the S edge elsewhere)
#   E bar N face              grid B v 114.71 [114.60..114.86]   (u 533..549)
#   E bar E end               grid B u 553.25 [553.10..553.40]   (larger values = trees east of the end)
#   E bar S face              grid B v 95.60  [95.51..95.71]     (u 538..552)
#   S wing W face             world x 465.35 (465.14..465.52, y 234..241); W notch face x 466.85 (466.86..466.98,
#                             y 243..245), step at y 242.35 (OSM 242.4-242.6)
#   S wing S face             world: y 234.33 @ x 466.5 .. 235.55 @ x 480 (5.2 deg; trees hide x > 481)
#   S wing E face             world x 487.5 (487.6-487.8 @ y 239-241, 486.8-487.0 @ y 242-243; OSM 487.3-487.75)
#   wing/E bar step           y 244.15 (OSM 244.13-244.18) from x 487.5 back to x 485.05, then a face to x 484.55 at
#                             the E bar S face (lidar 484.97 @ y 244, 484.65 @ 246, 484.50 @ 249)
TH_A, TH_B = -6.0, 17.3
L_N1 = v_line(TH_A, 315.79)
L_W = u_line(TH_A, 421.75)
L_S1 = v_line(TH_A, 296.72)
L_N2 = v_line(TH_B, 114.71)
L_E = u_line(TH_B, 553.25)
L_S2 = v_line(TH_B, 95.60)
X_WN, Y_WSTEP, X_WS = 466.85, 242.35, 465.35
L_WS = two_pt((466.5, 234.33), (480.0, 235.55))
X_WE, Y_ESTEP = 487.5, 244.15
L_WE2 = two_pt((485.05, 244.15), (484.55, 251.05))

RING = [
    X(L_N1, L_W),                       # NW corner
    X(L_W, L_S1),                       # SW corner
    X(L_S1, ((X_WN, 0), (0, 1))),       # W bar S face meets the wing notch face
    (X_WN, Y_WSTEP),
    (X_WS, Y_WSTEP),
    X(((X_WS, 0), (0, 1)), L_WS),       # wing SW corner
    X(((X_WE, 0), (0, 1)), L_WS),       # wing SE corner
    (X_WE, Y_ESTEP),
    (485.05, Y_ESTEP),
    X(L_WE2, L_S2),                     # E bar S face starts
    X(L_S2, L_E),                       # SE corner of the E bar
    X(L_E, L_N2),                       # NE corner
    X(L_N2, L_N1),                      # the front kink
]

# Roof (zstat.py, z 26-29): membrane p50 27.72-27.75 everywhere (W bar 27.72, E bar 27.72, wing 27.76-27.77);
#   the edge ring is only 0.03-0.06 m higher (p50 27.75-27.80): a flat eave slab with a thin coping, no parapet.
Z_ROOF = 27.74
EAVE_T = 0.45            # white eave fascia depth (imagery); modelled as a slab band so the facade pass can reuse it

# Rooftop (mask.py / grid.py / zstat.py, world axes):
#   elevator overrun  x 474.5..479.6, y 249.3..252.9, top p50 32.64 (p95 32.73)
#   stair / machine penthouse x 476.0..479.6, y 252.9..260.2, top p50 30.13 (p95 30.19)
#   HVAC units: x 479.6..481.1, y 253.8..258.2 top 29.05; x 481.0..483.6, y 258.3..262.4 top 28.90;
#               x 464.0..466.5, y 255.6..262.0 top 28.85 (DSM 28.1-29.1 over the whole strip);
#               wing x 476.5..481.0, y 245.6..246.6 top 28.50 (points put it at x 475-479, the DSM at 478-481: split)
#   (imagery: two white-outlined membrane patches round the unit groups, a dark ponding patch west, a mast on the
#   overrun; units are left to the facade pass as detail)
BOXES = [  # (name, x0, x1, y0, y1, top, wall, roof)
    ("M_ElevOverrun", 474.5, 479.6, 249.3, 252.9, 32.64, "MAT_BuffBrick", "MAT_RoofMembraneDark"),
    ("M_Penthouse", 476.0, 479.6, 252.9, 260.2, 30.13, "MAT_BuffBrick", "MAT_RoofMembraneDark"),
    ("M_UnitE1", 479.6, 481.1, 253.8, 258.2, 29.05, "MAT_MetalPanel", "MAT_MetalPanel"),
    ("M_UnitE2", 481.0, 483.6, 258.3, 262.4, 28.90, "MAT_MetalPanel", "MAT_MetalPanel"),
    ("M_UnitW", 464.0, 466.5, 255.6, 262.0, 28.85, "MAT_MetalPanel", "MAT_MetalPanel"),
    ("M_UnitWing", 476.5, 481.0, 245.6, 246.6, 28.50, "MAT_MetalPanel", "MAT_MetalPanel"),
]

# Fifth Ave canopy (fit.py / zstat.py, band z 19.0-20.6): a thin cantilevered slab over the recessed ground storey,
#   top p50 19.55 (p25 19.52, p75 19.58), its N edge 1.0-1.45 m in front of the roof eave (W bar 269.8 @ x 463 vs eave
#   268.6; E bar 271.1 @ x 480 vs 269.6, 273.4 @ x 488 vs 272.1). Spans x ~454 .. ~492 (imagery: it stops short of
#   the brick end bays). Points at 18.9 (x 474-479) = a dip / entrance soffit; left to the facade pass.
CANOPY_TOP, CANOPY_T, CANOPY_OUT = 19.58, 0.30, 1.20
CANOPY_X0, CANOPY_X1 = 454.0, 492.0

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def pip(x, y, ring):
    ins = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            ins = not ins
    return ins


def ground_min(ring, buf=1.5):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    best = None
    for j in range(int((min(ys) - buf - Y0) / C), int((max(ys) + buf - Y0) / C) + 2):
        for i in range(int((min(xs) - buf - X0) / C), int((max(xs) + buf - X0) / C) + 2):
            if not (0 <= i < NX and 0 <= j < NY):
                continue
            x, y = X0 + i * C, Y0 + j * C
            if pip(x, y, ring) or any(pip(x + dx, y + dy, ring) for dx, dy in ((buf, 0), (-buf, 0), (0, buf), (0, -buf))):
                z = DZ[j * NX + i]
                best = z if best is None else min(best, z)
    return best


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
    "MAT_BuffBrick": ((0.66, 0.46, 0.31, 1), 0.85, 0.0),        # tan-orange 1959 brick (Street View Sep 2026)
    "MAT_RoofMembraneDark": ((0.22, 0.23, 0.25, 1), 0.85, 0.0),  # dark grey membrane, white seam outlines (3D)
    "MAT_TrimWhite": ((0.86, 0.86, 0.84, 1), 0.6, 0.0),          # eave fascia / coping (imagery)
    "MAT_Concrete": ((0.66, 0.65, 0.62, 1), 0.85, 0.0),          # canopy slab (dark grey soffit in imagery)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),         # rooftop units (shared name)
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


def add_mesh(name, verts, faces, mats, face_mats=None):
    bm = bmesh.new()
    bv = [bm.verts.new(p) for p in verts]
    for k, f in enumerate(faces):
        face = bm.faces.new([bv[i] for i in f])
        face.material_index = face_mats[k] if face_mats else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me)
    zs = [p[2] for p in verts]
    ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
    coll.objects.link(ob)
    built.append((name, round(min(zs), 2), round(max(zs), 2)))
    return ob


def prism(name, ring, z0, z1, wall, top, bottom=None):
    """closed vertical prism over a (possibly concave) CCW world-xy ring; slots: 0 walls, 1 top, 2 bottom.
    Caps are triangulated with bmesh so concave rings export cleanly."""
    n = len(ring)
    verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    ob = add_mesh(name, verts, faces, [wall, top, bottom or wall], fm)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    caps = [f for f in bm.faces if len(f.verts) > 4]
    if caps:
        bmesh.ops.triangulate(bm, faces=caps, quad_method="BEAUTY", ngon_method="EAR_CLIP")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ---- main volume (roof eave outline, ground to roof) ----
z_ground = ground_min(RING) - 1.0
prism("M_Main", RING, z_ground, Z_ROOF - EAVE_T, "MAT_BuffBrick", "MAT_RoofMembraneDark")
prism("M_Eave", RING, Z_ROOF - EAVE_T, Z_ROOF, "MAT_TrimWhite", "MAT_RoofMembraneDark", "MAT_TrimWhite")

# ---- Fifth Ave canopy: front edge 1.2 m beyond the eave, back edge 2 m inside the volume ----
def north_off(line, d):
    """line moved d metres to the north-ish normal (normal with +y component)"""
    (px, py), (dx, dy) = line
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    if ny < 0:
        nx, ny = -nx, -ny
    return (px + nx * d, py + ny * d), (dx, dy)


XW = ((CANOPY_X0, 0), (0, 1))
XE = ((CANOPY_X1, 0), (0, 1))
o1, o2 = north_off(L_N1, CANOPY_OUT), north_off(L_N2, CANOPY_OUT)
i1, i2 = north_off(L_N1, -2.0), north_off(L_N2, -2.0)
can_ring = [X(i1, XW), X(i1, i2), X(i2, XE), X(o2, XE), X(o1, o2), X(o1, XW)]
# make it CCW
area = sum(can_ring[k][0] * can_ring[(k + 1) % 6][1] - can_ring[(k + 1) % 6][0] * can_ring[k][1] for k in range(6))
if area < 0:
    can_ring.reverse()
prism("M_Canopy", can_ring, CANOPY_TOP - CANOPY_T, CANOPY_TOP, "MAT_Concrete", "MAT_Concrete")

# ---- rooftop ----
for nm, x0, x1, y0, y1, zt, wall, roof in BOXES:
    prism(nm, rect(x0, x1, y0, y1), Z_ROOF - 0.10, zt, wall, roof)

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("RING", [(round(x, 2), round(y, 2)) for x, y in RING])
print("Z_GROUND", round(z_ground, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()

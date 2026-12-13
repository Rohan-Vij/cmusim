# Forbes-Craig Apartments (4531 Forbes Ave / OSM way/810153981) massing for CMU Sim.
# Re-runnable; rebuilds FORBES_CRAIG_APARTMENTS > FORBES_CRAIG_APARTMENTS_MASSING, runs the lidar check, saves:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/forbes_craig_apartments.blend \
#       --python blender/reference/forbes_craig_apartments/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json (Apr-May 2024) with src/fit.py,
# src/zstat.py, src/prof.py and src/grid.py (TH = 18.7), checked against Google 3D obliques (8 headings + top-down,
# Dec 2026). University of Pittsburgh upper-class / Honors apartments (39 apartments, 102 students; acquired by Pitt
# in 1964; 6 floors, main entrance on Forbes Ave, stair A to the back alley on the east, stair B to the back patio).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid, rotated +18.7 deg (CCW) from world (the OSM N and S edges run at 18.7 deg):
#       u = x cos + y sin, v = -x sin + y cos;  x = u cos - v sin, y = u sin + v cos   (TH = 18.7)
#       u runs ENE along Forbes Ave, v NNW (Forbes Ave face = low v).
# The lidar puts the building ~1.8 m south and ~1-1.5 m east of the OSM outline (OSM S edge v 42.0-42.5, lidar
# 40.15; OSM E edge u -293.4, lidar -291.9). The model follows the lidar.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "forbes_craig_apartments", "FORBES_CRAIG_APARTMENTS", "FORBES_CRAIG_APARTMENTS_MASSING"

TH = 18.7
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines (grid G) ----------------
# MAIN BLOCK (red brick, 6 storeys, flat roof). Edge extremes of the roof band z 21-23.5 per 0.5 m slice:
#   S face (Forbes) v min 40.09..40.47 (p50 ~40.27) -> 40.15; N face v max 59.01..59.40 (p50 ~59.15) -> 59.20;
#   E face u max -291.87..-292.23 (p50 -292.02) -> -291.90 (party wall against 420 S Craig St / Chase, whose
#   parapet at z ~13.8 starts right at u -292); W face u min -327.6..-328.2 (p50 -327.95) -> -328.15.
#   NW corner chamfer (OSM has it too, edge at 35 deg world = 16.3 deg in G): v max per 1 m column 55.01 (u -327)
#   .. 58.02 (u -317), slope 0.29; then a 0.9 m step north to the N face at u -316.4 (row v 58.5 u min -316.2).
S_, N_, E_, W_ = 40.15, 59.20, -291.90, -328.15
MAIN_RING = [(W_, S_), (E_, S_), (E_, N_), (-316.40, N_), (-316.40, 58.35), (-317.05, 58.35), (W_, 54.80)]
# Roof 21.85 (p10/50/90 21.81/21.85/21.92 over the field), parapet ring top 22.35 (edge slices p90 22.28-22.37,
#   max 22.42-22.45 on all four sides), ~0.45 m wide (grid.py 0.5 m: one '5'/'6' cell on every edge).
Z_ROOF, Z_PARAPET, PARAPET_W = 21.85, 22.35, 0.45

# WEST BULKHEAD (brick stair head, stair B; Google 3D: brick box on the W wall): u -328.15 (flush with the W face)
#   .. -325.0 (u max -325.09..-325.41), v 46.35 .. 52.25 (v min 46.48-46.6, v max 51.98-52.19). Roof plane falls
#   east: p50 24.64 at u -328, 24.50 at -327, 24.34 at -325.5.
BULK = (W_, -325.00, 46.35, 52.25)


def zBulk(u, v):
    return 24.47 - 0.10 * (u + 326.6)


# ELEVATOR PENTHOUSE (brick, open-looking rim in the top-down = roof with a coping rim): u -310.45 .. -307.05
#   (u min -310.1..-310.35, u max -307.16..-307.57 per 0.5 m row), v 52.95 (v min 52.97-53.4) .. the N face.
#   Roof 27.10 (interior p10/50/90 27.07/27.11/27.18), rim 27.60 (rim slices p90 27.43-27.64, max 27.6-27.7).
PENT = (-310.45, -307.05, 52.95, N_)
Z_PENT_ROOF, Z_PENT_RIM, PENT_RIM_W = 27.10, 27.60, 0.25

# CHIMNEY (brick stack, Google 3D 180h / 315h: rises from the N face above the penthouse): cap points 28.2-28.4
#   (p50 28.32; one flue spike 29.22) over u -310.79..-309.21, v 58.6..59.93. Vertical columns of wall returns at
#   v 59.7-59.9 from z 6.9 to 21.9 (u -309.4 / -309.9 / -310.2 / -310.7): the stack projects ~0.75 m from the N
#   face all the way down.
CHIM = (-310.90, -309.15, 58.55, 59.95)
Z_CHIM = 28.35

# ROOFTOP VENT HOODS (pairs of tan mushroom vents in the top-down; lidar clusters z 22.4-24, p50 22.66-22.80,
#   max 22.77-22.95), extents padded 0.1 m.
VENTS = [(-316.35, -314.55, 47.63, 48.54), (-316.24, -314.65, 50.42, 51.43), (-296.35, -294.67, 47.74, 48.65),
         (-294.88, -293.01, 50.56, 51.39), (-304.96, -303.86, 50.75, 51.67), (-324.59, -323.43, 47.61, 48.66),
         (-305.25, -303.75, 47.56, 48.46)]
Z_VENT = 22.80        # lidar hood tops (the hoods themselves are built in facades.py as ROOFS detail)
Z_VENT_CURB = Z_ROOF + 0.25   # export pass: the massing keeps only the low curb under each pair of hoods

# Not modelled: street trees on Forbes Ave (v < 39.5, z to 13), the trees NW of the chamfer (v 59-64, z to 17),
#   the neighbouring 420 S Craig St (Chase) building east of u -291.9 (procedural, its own OSM way), a 0.4 m vent
#   pipe at (-312, 57.2) z 23.8.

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


def ground_min(ring_uv, buf=1.5):
    ring = [G(u, v) for u, v in ring_uv]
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
    "MAT_BrickRed": ((0.45, 0.20, 0.15, 1), 0.85, 0.0),          # red-brown brick, all elevations (Google 3D)
    "MAT_RoofMembraneDark": ((0.17, 0.17, 0.18, 1), 0.9, 0.0),   # black / dark grey flat roofs (top-down)
    "MAT_MetalGrey": ((0.55, 0.56, 0.56, 1), 0.5, 0.5),          # vent hoods (massing stand-in)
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
    """verts in world xyz; faces = vertex index loops; face_mats = material slot per face (default 0)."""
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


def prism(name, ring_uv, z0, ztop, wall, top, bottom=None):
    """closed vertical prism over a CCW ring in grid G; ztop is a number or f(u, v) (a plane);
    material slots: 0 walls, 1 top, 2 bottom."""
    n = len(ring_uv)
    f = ztop if callable(ztop) else (lambda u, v: ztop)
    z0f = z0 if callable(z0) else (lambda u, v: z0)
    verts = [(*G(u, v), z0f(u, v)) for u, v in ring_uv] + [(*G(u, v), f(u, v)) for u, v in ring_uv]
    faces = [list(range(n - 1, -1, -1)), list(range(n, 2 * n))]
    fm = [2, 1]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
        fm.append(0)
    return add_mesh(name, verts, faces, [wall, top, bottom or wall], fm)


def rect(u0, u1, v0, v1):
    return [(min(u0, u1), min(v0, v1)), (max(u0, u1), min(v0, v1)), (max(u0, u1), max(v0, v1)),
            (min(u0, u1), max(v0, v1))]


def inset(ring, d):
    """offset a CCW ring inward by d (edge lines shifted left of travel, re-intersected)."""
    n = len(ring)
    lines = []
    for i in range(n):
        (x1, y1), (x2, y2) = ring[i], ring[(i + 1) % n]
        L = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / L, (x2 - x1) / L          # left normal = inward for CCW
        lines.append(((x1 + nx * d, y1 + ny * d), (x2 - x1, y2 - y1)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        if abs(den) < 1e-9:
            out.append(q)
            continue
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


def ring_wall(name, outer, d, z0, z1, mat):
    """closed parapet ring: outer ring, inward offset by d, from z0 to z1 (numbers or f(u, v))."""
    inner = inset(outer, d)
    n = len(outer)
    f0 = z0 if callable(z0) else (lambda u, v: z0)
    f1 = z1 if callable(z1) else (lambda u, v: z1)
    V = ([(*G(u, v), f0(u, v)) for u, v in outer] + [(*G(u, v), f1(u, v)) for u, v in outer] +
         [(*G(u, v), f0(u, v)) for u, v in inner] + [(*G(u, v), f1(u, v)) for u, v in inner])
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append([o0 + i, o0 + j, o1 + j, o1 + i])
        F.append([i0 + j, i0 + i, i1 + i, i1 + j])
        F.append([o1 + i, o1 + j, i1 + j, i1 + i])
        F.append([o0 + j, o0 + i, i0 + i, i0 + j])
    return add_mesh(name, V, F, [mat])


# ---- main block ----
zg = ground_min(MAIN_RING) - 1.0
prism("M_Main", MAIN_RING, zg, Z_ROOF, "MAT_BrickRed", "MAT_RoofMembraneDark")
ring_wall("M_Parapet", MAIN_RING, PARAPET_W, Z_ROOF - 0.10, Z_PARAPET, "MAT_BrickRed")

# ---- west stair bulkhead (sits on the parapet line of the W face) ----
bu0, bu1, bv0, bv1 = BULK
prism("M_StairBulkhead", rect(bu0, bu1, bv0, bv1), Z_ROOF - 0.10, zBulk, "MAT_BrickRed", "MAT_RoofMembraneDark")

# ---- elevator penthouse ----
pu0, pu1, pv0, pv1 = PENT
_pent = rect(pu0, pu1, pv0, pv1)
prism("M_Penthouse", _pent, Z_ROOF - 0.10, Z_PENT_ROOF, "MAT_BrickRed", "MAT_RoofMembraneDark")
ring_wall("M_PenthouseRim", _pent, PENT_RIM_W, Z_PENT_ROOF - 0.10, Z_PENT_RIM, "MAT_BrickRed")

# ---- chimney (full height, projecting from the N face) ----
cu0, cu1, cv0, cv1 = CHIM
prism("M_Chimney", rect(cu0, cu1, cv0, cv1), ground_min(rect(cu0, cu1, cv0, cv1)) - 1.0, Z_CHIM, "MAT_BrickRed",
      "MAT_BrickRed")

# ---- vent curbs (the tan mushroom hoods on top are facades.py ROOFS detail) ----
for k, (a0, a1, b0, b1) in enumerate(VENTS):
    prism(f"M_Vent{k + 1}", rect(a0, a1, b0, b1), Z_ROOF - 0.05, Z_VENT_CURB, "MAT_MetalGrey", "MAT_MetalGrey")

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("Z_GROUND main", round(zg, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()

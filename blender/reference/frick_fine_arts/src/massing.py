"""Frick Fine Arts Building (University of Pittsburgh, Burton Kenneth Johnstone & Associates, 1962-65) massing (PASS 1).
Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/frick_fine_arts.blend \
        --python blender/reference/frick_fine_arts/src/massing.py

Rebuilds FRICK_FINE_ARTS > FRICK_FINE_ARTS_MASSING and saves the .blend.  Not a CMU building (cmu:false).

Plan frame, TH = 59.4 deg (CCW from east), along the OSM walls: u runs NE (toward the Carnegie Library), v runs NW
(toward Schenley Plaza and the Mary Schenley fountain; the front is the +v side).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH   (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
Every number below is from the 2024 USGS 3DEP lidar (src/grid.py, src/sec.py, src/edges.py, src/fit.py).

The building is a ring of two-storey wings with red-tile hip roofs (all slopes 0.40 = 21.8 deg, ridge 13.3) around
an open cloister.  Roof solids are convex hips over the EAVE outline (lidar edge); walls stand 0.65 m inside it (the
dentil cornice overhang seen in Street View; lidar facade points under the eaves agree, 0.55-0.7).
  M_Roof_Rear / M_Roof_RearCourt / M_Roof_SW / M_Roof_NE / M_Roof_Front   hip roofs (union of convex solids: the
                  valleys and hips fall out of the overlaps).  Rear wing has a flat deck at 13.3 along its ridge.
  M_Wall_*        wall blocks (ground -> 10.25, under the roof fascia).
  M_Cloister_*    lean-to arcade roofs round the open court (inner eave 7.9 at the court, 8.8-9.2 at the wings).
  M_CupolaBase / M_CupolaBaseRoof   square block over the rear centre (eave 14.7), low hip up to the drum.
  M_Drum / M_DrumEave / M_DrumRoof  octagonal cupola: walls apothem 5.8 to 19.45, eave apothem 6.25, pyramid apex 22.15.
  M_RearAnnex (+ _Par*)  flat-roofed one-storey block behind the cupola base, deck 6.25, parapet 7.75.
  M_SWAnnex       low flat block off the SW rear corner on the falling ground, top 1.95.
  M_NEAnnex       small flat block in the NE re-entrant corner, top 6.65.
"""
import itertools
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/frick_fine_arts/ref.json"
SLUG_COLL = "FRICK_FINE_ARTS"

TH = math.radians(59.4)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
ZR = 13.3            # every main ridge / the rear-wing ridge deck
SL = 0.40            # every main roof slope (robust plane fits 0.397-0.406)
ROOF_BOT = 10.15     # underside of the eave fascia
WALL_TOP = 10.25
OVH = 0.65           # cornice overhang: wall line = eave line moved 0.65 m inward (lidar facade points: 0.55-0.7)
OVH_CRT = 0.35       # court-side walls above the cloister lean-tos (facade points: 0.3)

# eave lines (lidar edges)
U_SW, U_SW_REAR, U_NE, U_NE_EXT = -587.2, -588.75, -541.75, -530.55
V_REAR, V_NE_EXT, V_STEP = 189.62, 206.0, 206.0
V_FRONT_SW, V_FRONT_NE, V_RECESS = 244.9, 244.7, 241.1
U_PAV_SW, U_PAV_NE = -574.0, -555.5        # pavilion inner faces = wing court-side eaves
# court-side eaves of the main roof
U_CRT_W, U_CRT_E, V_CRT_S, V_CRT_N = -574.0, -555.5, 209.7, 230.15
# ridge / 13.3 reach lines
R_SW, R_NE, R_FRONT = -580.46, -548.43, 234.3
R_SW_FRONT, R_NE_FRONT = 238.0, 237.8
R_REAR_S, R_REAR_N, R_REAR_W, R_REAR_E = 196.46, 199.18, -581.79, -537.44
R_CRT_N = 203.1
SL_FRONT_IN, SL_CRT_N = 0.737, 0.427       # the front wing's court slope is steeper; the rear court strip 0.427

# cloister court (inner eave of the lean-tos) and lean-to planes z = z0 - s * (distance toward the court from c0)
COURT = dict(u0=-569.3, u1=-559.8, v0=213.37, v1=226.44)
LEAN = dict(W=(8.94, 0.228, -574.0), E=(8.80, 0.227, -555.6), N=(8.76, 0.262, 229.9), S=(8.82, 0.267, 209.8))

CUP_BASE = dict(u0=-573.9, u1=-555.5, v0=189.0, v1=206.85, eave=14.7, ovh=0.6)
DRUM = dict(u=-564.68, v=197.99, a_wall=5.8, a_eave=6.25, top=19.45, eave=19.72, apex=22.15)
REAR_ANNEX = dict(u0=-572.4, u1=-557.1, v0=184.2, deck=6.25, par=7.75, t=0.6, ts=0.7)
SW_ANNEX = dict(u0=-607.6, u1=-588.0, v0=195.8, v1=202.85, top=1.95)
NE_ANNEX = dict(u0=-541.05, u1=-535.8, v0=205.3, v1=209.8, top=6.65)

MATS = {
    "MAT_Limestone": (0.78, 0.74, 0.66, 1),     # limestone walls (shared name)
    "MAT_RoofTileRed": (0.50, 0.24, 0.17, 1),   # red terracotta tile hips (shared name)
    "MAT_RoofMembraneLight": (0.62, 0.62, 0.60, 1),   # flat roofs of the annexes (shared name)
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min_uv(pts_uv, buf=1.0):
    us, vs = [p[0] for p in pts_uv], [p[1] for p in pts_uv]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 16):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 16):
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best)


def gz(ring_uv):
    return ground_min_uv(ring_uv) - 1.0


# ------------------------------------------------------------------------------------------------ collections
parent = bpy.data.collections.get(SLUG_COLL)
if parent is None:
    parent = bpy.data.collections.new(SLUG_COLL)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(SLUG_COLL + "_MASSING")
if coll is None:
    coll = bpy.data.collections.new(SLUG_COLL + "_MASSING")
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

for n, col in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    try:
        if not m.use_nodes:
            m.use_nodes = True
    except AttributeError:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.85


def finish(name, bm, wall_mat, roof_mat):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        f.material_index = 1 if f.normal.z > 0.3 else 0
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall_mat])
    me.materials.append(bpy.data.materials[roof_mat])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def mesh(name, verts_uvz, faces, wall_mat="MAT_Limestone", roof_mat="MAT_RoofTileRed"):
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in verts_uvz]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    return finish(name, bm, wall_mat, roof_mat)


def prism(name, ring, z0, ztop, wall_mat="MAT_Limestone", roof_mat="MAT_Limestone"):
    """ring CCW in (u, v); ztop(u, v) must be planar over the ring (or constant)"""
    n = len(ring)
    vs = [(u, v, z0) for u, v in ring] + [(u, v, ztop(u, v)) for u, v in ring]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall_mat="MAT_Limestone", roof_mat="MAT_Limestone"):
    return prism(name, rect(u0, u1, v0, v1), z0, lambda u, v: z1, wall_mat, roof_mat)


def convex(name, halfspaces, wall_mat="MAT_Limestone", roof_mat="MAT_RoofTileRed"):
    """Closed convex solid = intersection of half-spaces a.(u, v, z) <= b, given in the plan frame."""
    H = [(np.array(a, float), float(b)) for a, b in halfspaces]
    pts = []
    for (a1, b1), (a2, b2), (a3, b3) in itertools.combinations(H, 3):
        M = np.array([a1, a2, a3])
        if abs(np.linalg.det(M)) < 1e-9:
            continue
        p = np.linalg.solve(M, [b1, b2, b3])
        if all(a @ p <= b + 1e-6 for a, b in H):
            if not any(np.linalg.norm(p - q) < 1e-5 for q in pts):
                pts.append(p)
    faces = []
    for a, b in H:
        on = [i for i, p in enumerate(pts) if abs(a @ p - b) < 1e-5]
        if len(on) < 3:
            continue
        cen = np.mean([pts[i] for i in on], axis=0)
        nrm = a / np.linalg.norm(a)
        e1 = np.cross(nrm, [0, 0, 1.0]) if abs(nrm[2]) < 0.9 else np.cross(nrm, [1.0, 0, 0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(nrm, e1)
        on.sort(key=lambda i: math.atan2((pts[i] - cen) @ e2, (pts[i] - cen) @ e1))
        faces.append(on)
    bm = bmesh.new()
    bv = [bm.verts.new((*W(p[0], p[1]), p[2])) for p in pts]
    for f in faces:
        try:
            bm.faces.new([bv[i] for i in f])
        except ValueError:
            pass
    return finish(name, bm, wall_mat, roof_mat)


SIDES = {"W": (-1.0, 0.0), "E": (1.0, 0.0), "S": (0.0, -1.0), "N": (0.0, 1.0)}


def hip_rect(name, u0, u1, v0, v1, sides, zbot=ROOF_BOT, cap=ZR, zr=ZR, roof_mat="MAT_RoofTileRed"):
    """Convex hip block over a plan rectangle.  sides: {W/E/S/N: (reach, slope)} where `reach` is the u or v line
    on which that roof plane reaches zr (z = zr - slope * outward distance past it); a side left out is a vertical
    end (it must be hidden inside a neighbouring solid)."""
    edge = {"W": u0, "E": u1, "S": v0, "N": v1}
    hs = [((0, 0, -1), -zbot), ((0, 0, 1), cap)]
    for k, (nu, nv) in SIDES.items():
        e = edge[k]
        # containment: n.(u, v) <= n.edge
        hs.append(((nu, nv, 0.0), (nu if nu else nv) * e))
        if k in sides:
            reach, s = sides[k]
            # z + s * n.p <= zr + s * n.q   (q on the reach line)
            hs.append(((s * nu, s * nv, 1.0), zr + s * (nu if nu else nv) * reach))
    return convex(name, hs, "MAT_Limestone", roof_mat)


def ngon(cu, cv, r, n, rot=0.0):
    return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cv + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def frustum(name, cu, cv, r0, r1, n, z0, z1, wall_mat, roof_mat, rot=0.0):
    """n-sided frustum r0 at z0 -> r1 at z1 (r1 = 0 gives a pyramid); r = vertex radius"""
    b = ngon(cu, cv, r0, n, rot)
    if r1 <= 1e-6:
        vs = [(u, v, z0) for u, v in b] + [(cu, cv, z1)]
        faces = [list(range(n))[::-1]] + [(i, (i + 1) % n, n) for i in range(n)]
    else:
        t = ngon(cu, cv, r1, n, rot)
        vs = [(u, v, z0) for u, v in b] + [(u, v, z1) for u, v in t]
        faces = [list(range(n))[::-1], list(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


# ------------------------------------------------------------------------------------------------ roofs
hip_rect("M_Roof_Rear", U_SW_REAR, U_NE_EXT, V_REAR, V_NE_EXT,
         {"S": (R_REAR_S, SL), "N": (R_REAR_N, 0.405), "W": (R_REAR_W, 0.395), "E": (R_REAR_E, 0.393)})
hip_rect("M_Roof_RearCourt", R_SW, R_NE, 199.0, V_CRT_S, {"N": (R_CRT_N, SL_CRT_N)})
hip_rect("M_Roof_SW", U_SW, U_PAV_SW, 197.0, V_FRONT_SW, {"W": (R_SW, SL), "E": (R_SW, SL), "N": (R_SW_FRONT, SL)})
hip_rect("M_Roof_NE", U_PAV_NE, U_NE, 197.0, V_FRONT_NE, {"W": (R_NE, SL), "E": (R_NE, SL), "N": (R_NE_FRONT, SL)})
hip_rect("M_Roof_Front", R_SW, R_NE, V_CRT_N, V_RECESS, {"S": (R_FRONT, SL_FRONT_IN), "N": (R_FRONT, 0.406)})

# ------------------------------------------------------------------------------------------------ walls
o = OVH
WU_SW, WU_SWR, WU_NE, WU_NEX = U_SW + o, U_SW_REAR + o, U_NE - o, U_NE_EXT - o
WV_R, WV_NEX = V_REAR + o, V_NE_EXT - o
WV_FSW, WV_FNE, WV_REC = V_FRONT_SW - o, V_FRONT_NE - o, V_RECESS - o
WU_CW, WU_CE, WV_CS, WV_CN = U_CRT_W - OVH_CRT, U_CRT_E + OVH_CRT, V_CRT_S - OVH_CRT, V_CRT_N + OVH_CRT   # court walls (behind the lean-tos)


def wall(name, u0, u1, v0, v1):
    r = rect(u0, u1, v0, v1)
    return box(name, u0, u1, v0, v1, gz(r), WALL_TOP)


wall("M_Wall_Rear", WU_SWR, WU_NEX, WV_R, WV_NEX)
wall("M_Wall_RearCourt", WU_CW, WU_CE, WV_NEX - 0.3, WV_CS)
wall("M_Wall_SW", WU_SW, WU_CW, WV_NEX - 0.3, WV_FSW)
wall("M_Wall_NE", WU_CE, WU_NE, WV_NEX - 0.3, WV_FNE)
wall("M_Wall_Front", WU_CW - 0.1, WU_CE + 0.1, WV_CN, WV_REC)

# ------------------------------------------------------------------------------------------------ cloister lean-tos
c = COURT


def lean(side):
    z0, s, c0 = LEAN[side]
    if side == "W":
        return lambda u, v: z0 - s * (u - c0)
    if side == "E":
        return lambda u, v: z0 - s * (c0 - u)
    if side == "N":
        return lambda u, v: z0 - s * (c0 - v)
    return lambda u, v: z0 - s * (v - c0)


g_c = gz(rect(WU_CW, WU_CE, WV_CS, WV_CN))
prism("M_Cloister_W", [(WU_CW, WV_CS), (c["u0"], c["v0"]), (c["u0"], c["v1"]), (WU_CW, WV_CN)], g_c, lean("W"),
      "MAT_Limestone", "MAT_RoofTileRed")
prism("M_Cloister_E", [(c["u1"], c["v0"]), (WU_CE, WV_CS), (WU_CE, WV_CN), (c["u1"], c["v1"])], g_c, lean("E"),
      "MAT_Limestone", "MAT_RoofTileRed")
prism("M_Cloister_S", [(WU_CW, WV_CS), (WU_CE, WV_CS), (c["u1"], c["v0"]), (c["u0"], c["v0"])], g_c, lean("S"),
      "MAT_Limestone", "MAT_RoofTileRed")
prism("M_Cloister_N", [(c["u0"], c["v1"]), (c["u1"], c["v1"]), (WU_CE, WV_CN), (WU_CW, WV_CN)], g_c, lean("N"),
      "MAT_Limestone", "MAT_RoofTileRed")

# ------------------------------------------------------------------------------------------------ cupola
b = CUP_BASE
bo = b["ovh"]
r_ = rect(b["u0"] + bo, b["u1"] - bo, b["v0"] + bo, b["v1"] - bo)
box("M_CupolaBase", b["u0"] + bo, b["u1"] - bo, b["v0"] + bo, b["v1"] - bo, gz(r_), b["eave"] - 0.2)
# low hip from the eave line rising at 0.40 (lidar 0.39-0.45) up under the drum
inw = (b["eave"] + SL * 6.0)          # cap well inside the drum
hip_rect("M_CupolaBaseRoof", b["u0"], b["u1"], b["v0"], b["v1"],
         {"W": (b["u0"], SL), "E": (b["u1"], SL), "S": (b["v0"], SL), "N": (b["v1"], SL)},
         zbot=b["eave"] - 0.3, cap=inw, zr=b["eave"])

d = DRUM
rw = d["a_wall"] / math.cos(math.pi / 8)
re = d["a_eave"] / math.cos(math.pi / 8)
frustum("M_Drum", d["u"], d["v"], rw, rw, 8, b["eave"] - 0.5, d["top"], "MAT_Limestone", "MAT_Limestone", rot=math.pi / 8)
frustum("M_DrumEave", d["u"], d["v"], re, re, 8, d["top"] - 0.1, d["eave"], "MAT_Limestone", "MAT_RoofTileRed", rot=math.pi / 8)
frustum("M_DrumRoof", d["u"], d["v"], re, 0.0, 8, d["eave"], d["apex"], "MAT_RoofTileRed", "MAT_RoofTileRed", rot=math.pi / 8)

# ------------------------------------------------------------------------------------------------ annexes
a = REAR_ANNEX
v1a = b["v0"] + bo + 0.2               # tucks into the cupola-base wall
g_a = gz(rect(a["u0"], a["u1"], a["v0"], v1a))
box("M_RearAnnex", a["u0"], a["u1"], a["v0"], v1a, g_a, a["deck"], "MAT_Limestone", "MAT_RoofMembraneLight")
t = a["t"]
box("M_RearAnnex_ParS", a["u0"], a["u1"], a["v0"], a["v0"] + a["ts"], a["deck"] - 0.2, a["par"])
box("M_RearAnnex_ParW", a["u0"], a["u0"] + t, a["v0"] + a["ts"], v1a, a["deck"] - 0.2, a["par"])
box("M_RearAnnex_ParE", a["u1"] - t, a["u1"], a["v0"] + a["ts"], v1a, a["deck"] - 0.2, a["par"])

s_ = SW_ANNEX
r_ = rect(s_["u0"], s_["u1"] + 0.3, s_["v0"], s_["v1"])
box("M_SWAnnex", s_["u0"], s_["u1"] + 0.3, s_["v0"], s_["v1"], gz(r_), s_["top"], "MAT_Limestone", "MAT_RoofMembraneLight")

n_ = NE_ANNEX
r_ = rect(n_["u0"] - 0.3, n_["u1"], n_["v0"] - 0.3, n_["v1"])
box("M_NEAnnex", n_["u0"] - 0.3, n_["u1"], n_["v0"] - 0.3, n_["v1"], gz(r_), n_["top"], "MAT_Limestone", "MAT_RoofMembraneLight")

tris = sum(sum(len(pl.vertices) - 2 for pl in o_.data.polygons) for o_ in coll.objects)
print(f"massing: {len(coll.objects)} objects, {tris} triangles")
bpy.ops.wm.save_mainfile()

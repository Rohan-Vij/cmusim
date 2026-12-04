"""Central Catholic High School (main building, 4720 Fifth Ave, 1927) massing (PASS 1). Re-runnable:

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/central_catholic.blend \
        --python blender/reference/central_catholic/src/massing.py

Rebuilds CENTRAL_CATHOLIC > CENTRAL_CATHOLIC_MASSING and saves the .blend.  Not a CMU building.

Plan frame G, TH = 5.1 deg (CCW from east): u runs ENE along Fifth Ave, v runs NNW (north = Fifth Ave front).
  x = u cos TH - v sin TH,  y = u sin TH + v cos TH   (u = x cos TH + y sin TH,  v = -x sin TH + y cos TH)
Every wall line below is from the 2024 USGS 3DEP lidar (src/fit_edges.py, src/turrets.py, src/lidar_probe.py);
the OSM outline is ~0.6-1.6 m off in places (front of the tower drawn 1.8 m too far north).

  M_Main          the long Fifth Ave block, u -43.95..28.20 x v 198.35..218.70, slate gable roof along u:
                  eaves 22.86, ridge 27.88 at v 208.55 (slope 0.495; vs raw points med |r| 0.09).
  M_GableW/E      brick gable parapets on both ends (0.85 m thick), apex 30.40, slope 0.65.
  M_Pinn_*        four octagonal corner pinnacles on the gable ends, top 28.8.
  M_Tower         central entrance tower, u -15.60..-0.35 x v 196.40..220.40, walls to the 26.0 parapet.
  M_TowerRoof     steep slate hip roof, base u -14.285..-1.415 x v 197.515..219.085 at 26.0, ridge 41.765 along v
                  (v 203.95..212.65), slope 2.45 (robust per-face fits 2.44-2.49, src/point_residual.py).
  M_Lantern / M_LanternCap / M_Spire   octagonal lantern on the ridge (to 50.0), flat cap r 1.45 to 51.0, spire to 53.6.
  M_Turret_*      four round corner turrets r 2.35 at u -13.35 / -2.40, v 197.05 / 219.85, wall top 26.3,
  M_TurretCap_*   conical slate caps r 2.50 to apex 32.0.
  M_Portal        stone entrance porch on Fifth Ave between the N turrets, u -11.3..-4.4 x v 220.4..221.75,
                  eave 12.2, gable apex 14.6.
  M_VestW / M_VestE   one-storey gabled vestibules on the W and E ends of the main block.
  M_Wing          south wing (u 10.10..27.85 x v 155.20..193.80), slate gable along v: eaves 14.2, ridge 18.7.
  M_WingGableS    south gable parapet, M_WingPinn_SW/SE its corner pinnacles (top 19.5).
  M_Link*, M_LeanTo*  the low link between the wing's north gable and the main block.
  M_StairLink / M_StairTurret / M_StairCap   round stair turret on the wing's east side (cone apex 20.4); its cross
                  gable (ridge 16.1 along u at v 186.4) runs into the wing roof from u 24.2.
  M_StairVest     shed-roofed entry north of the stair turret.
  M_AnnexSE / M_AnnexSE_Low   one-storey annex on the wing's SE corner (OSM building:part way/1010489886).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np

ROOT = Path(r"C:/Users/Rohan/Documents/code/2026/cmusim")
REF = ROOT / "blender/reference/central_catholic/ref.json"
SLUG_COLL = "CENTRAL_CATHOLIC"

TH = math.radians(5.1)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return (u * C - v * S, u * S + v * C)


# ------------------------------------------------------------------------------------------------ numbers
MAIN = dict(u0=-43.95, u1=28.20, v0=198.35, v1=218.70, eave=22.86, ridge=27.88, vr=208.55)
GABLE_T, GABLE_APEX, GABLE_SLOPE = 0.85, 30.40, 0.65
PINN = [(-42.45, 200.20), (-42.45, 216.90), (26.80, 200.20), (26.80, 216.90)]

TOWER = dict(u0=-15.60, u1=-0.35, v0=196.40, v1=220.40, top=26.0)
TROOF = dict(u0=-14.285, u1=-1.415, v0=197.515, v1=219.085, base=26.0, ridge=41.765)  # plane lifted 0.085 to the raw-point median
AXIS_U, AXIS_V = -7.85, 208.40
TURRETS = {"NW": (-13.35, 219.85), "NE": (-2.40, 219.85), "SW": (-13.35, 197.05), "SE": (-2.40, 197.05)}
TUR_R, TUR_TOP, TUR_CAP_R, TUR_APEX = 2.35, 26.3, 2.50, 32.0

WING = dict(u0=10.10, u1=27.85, v0=155.20, v1=193.80, eave=14.2, ridge=18.7)
WING_UC = 0.5 * (WING["u0"] + WING["u1"])

MATS = {
    "MAT_BrickRed": (0.45, 0.20, 0.15, 1),      # red-brown face brick (shared: Alumni Hall, Zupancic STEM, E-Tower)
    "MAT_Slate": (0.33, 0.35, 0.37, 1),         # grey slate roofs (shared name)
    "MAT_Limestone": (0.78, 0.74, 0.66, 1),     # stone trim, portal, copings (shared name)
    "MAT_MetalGrey": (0.42, 0.44, 0.45, 1),     # lantern / spire sheet metal
}

ref = json.load(open(REF))
dem = ref["dem"]
NX, NY, X0, Y0, CELL = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = np.array(dem["z"]).reshape(NY, NX)


def ground_min_uv(pts_uv, buf=1.5):
    us, vs = [p[0] for p in pts_uv], [p[1] for p in pts_uv]
    best = 1e9
    for u in np.linspace(min(us) - buf, max(us) + buf, 14):
        for v in np.linspace(min(vs) - buf, max(vs) + buf, 14):
            x, y = W(u, v)
            i, j = int(round((x - X0) / CELL)), int(round((y - Y0) / CELL))
            if 0 <= i < NX and 0 <= j < NY:
                best = min(best, DZ[j, i])
    return float(best)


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


def mesh(name, verts_uvz, faces, wall_mat, roof_mat):
    """Closed solid from (u, v, z) verts and index faces; faces with normal z > 0.3 get roof_mat."""
    bm = bmesh.new()
    bv = [bm.verts.new((*W(u, v), z)) for u, v, z in verts_uvz]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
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


def prism(name, ring, z0, ztop, wall_mat, roof_mat):
    """Vertical prism over a CCW (u, v) ring; ztop(u, v) gives the top (flat or a plane)."""
    n = len(ring)
    vs = [(u, v, z0) for u, v in ring] + [(u, v, ztop(u, v)) for u, v in ring]
    faces = [list(range(n))[::-1], list(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def box(name, u0, u1, v0, v1, z0, z1, wall_mat="MAT_BrickRed", roof_mat="MAT_Slate"):
    return prism(name, rect(u0, u1, v0, v1), z0, lambda u, v: z1, wall_mat, roof_mat)


def gable(name, u0, u1, v0, v1, z0, eave, ridge, along, wall_mat="MAT_BrickRed", roof_mat="MAT_Slate", rc=None):
    """Gabled block: ridge along 'u' or 'v' at the centre (or at rc)."""
    if along == "u":
        rc = 0.5 * (v0 + v1) if rc is None else rc
        sec = [(v0, z0), (v1, z0), (v1, eave), (rc, ridge), (v0, eave)]
        vs = [(u0, a, z) for a, z in sec] + [(u1, a, z) for a, z in sec]
    else:
        rc = 0.5 * (u0 + u1) if rc is None else rc
        sec = [(u0, z0), (u1, z0), (u1, eave), (rc, ridge), (u0, eave)]
        vs = [(a, v0, z) for a, z in sec] + [(a, v1, z) for a, z in sec]
    n = 5
    faces = [list(range(n)), list(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def hip(name, u0, u1, v0, v1, base, ridge, wall_mat="MAT_Slate", roof_mat="MAT_Slate"):
    """Hip roof solid; ridge along the longer side (v here), equal slopes."""
    hu = 0.5 * (u1 - u0)
    uc = 0.5 * (u0 + u1)
    vs = [(u0, v0, base), (u1, v0, base), (u1, v1, base), (u0, v1, base),
          (uc, v0 + hu, ridge), (uc, v1 - hu, ridge)]
    faces = [(3, 2, 1, 0), (0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
    return mesh(name, vs, faces, wall_mat, roof_mat)


def ngon(cu, cv, r, n, rot=0.0):
    return [(cu + r * math.cos(rot + 2 * math.pi * k / n), cv + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def cyl(name, cu, cv, r, n, z0, z1, wall_mat="MAT_BrickRed", roof_mat="MAT_Limestone", rot=0.0):
    return prism(name, ngon(cu, cv, r, n, rot), z0, lambda u, v: z1, wall_mat, roof_mat)


def cone(name, cu, cv, r, n, z0, apex, mat="MAT_Slate", rot=0.0):
    ring = ngon(cu, cv, r, n, rot)
    vs = [(u, v, z0) for u, v in ring] + [(cu, cv, apex)]
    faces = [list(range(n))[::-1]] + [(i, (i + 1) % n, n) for i in range(n)]
    return mesh(name, vs, faces, mat, mat)


def gz(ring_uv):
    return ground_min_uv(ring_uv) - 1.0


built = []
# ---- main block ------------------------------------------------------------------------------------
m = MAIN
built.append(gable("M_Main", m["u0"], m["u1"], m["v0"], m["v1"], gz(rect(m["u0"], m["u1"], m["v0"], m["v1"])),
                   m["eave"], m["ridge"], "u", rc=m["vr"]))
g_e = GABLE_APEX - GABLE_SLOPE * (m["vr"] - m["v0"])
built.append(gable("M_GableW", m["u0"], m["u0"] + GABLE_T, m["v0"], m["v1"], m["eave"] - 1.0, g_e, GABLE_APEX, "u",
                   rc=m["vr"], roof_mat="MAT_Limestone"))
built.append(gable("M_GableE", m["u1"] - GABLE_T, m["u1"], m["v0"], m["v1"], m["eave"] - 1.0, g_e, GABLE_APEX, "u",
                   rc=m["vr"], roof_mat="MAT_Limestone"))
for k, (pu, pv) in enumerate(PINN):
    nm = ["WS", "WN", "ES", "EN"][k]
    built.append(cyl(f"M_Pinn_{nm}", pu, pv, 0.90, 8, m["eave"] - 0.5, 27.3, rot=math.pi / 8))
    built.append(cone(f"M_PinnCap_{nm}", pu, pv, 0.95, 8, 27.3, 28.8, rot=math.pi / 8))

# ---- central tower ---------------------------------------------------------------------------------
t = TOWER
built.append(box("M_Tower", t["u0"], t["u1"], t["v0"], t["v1"], gz(rect(t["u0"], t["u1"], t["v0"], t["v1"])), t["top"],
                 roof_mat="MAT_Limestone"))
r = TROOF
built.append(hip("M_TowerRoof", r["u0"], r["u1"], r["v0"], r["v1"], r["base"], r["ridge"]))
built.append(cyl("M_Lantern", AXIS_U, AXIS_V, 1.15, 8, r["ridge"] - 2.0, 50.0, wall_mat="MAT_MetalGrey",
                 roof_mat="MAT_MetalGrey", rot=math.pi / 8))
# review defect 3 (raw-point profile): a flat cap r <= 1.44 at z 50-51, then a slender spire r 0.75 at 51 -> apex 53.6
built.append(cyl("M_LanternCap", AXIS_U, AXIS_V, 1.45, 8, 50.0, 51.0, wall_mat="MAT_MetalGrey",
                 roof_mat="MAT_MetalGrey", rot=math.pi / 8))
built.append(cone("M_Spire", AXIS_U, AXIS_V, 0.75, 8, 51.0, 53.6, mat="MAT_MetalGrey", rot=math.pi / 8))
for nm, (cu, cv) in TURRETS.items():
    built.append(cyl(f"M_Turret_{nm}", cu, cv, TUR_R, 16, gz(ngon(cu, cv, TUR_R, 8)), TUR_TOP))
    built.append(cone(f"M_TurretCap_{nm}", cu, cv, TUR_CAP_R, 16, TUR_TOP, TUR_APEX))
built.append(gable("M_Portal", -11.30, -4.40, 220.40, 221.75, gz(rect(-11.3, -4.4, 220.4, 221.75)), 12.2, 14.6, "v",
                   wall_mat="MAT_Limestone", roof_mat="MAT_Limestone", rc=AXIS_U))

# ---- end vestibules --------------------------------------------------------------------------------
built.append(gable("M_VestW", -46.10, m["u0"] + 0.2, 207.00, 211.90, gz(rect(-46.1, -43.9, 207.0, 211.9)), 7.7, 9.1, "u"))
built.append(gable("M_VestE", m["u1"] - 0.2, 30.40, 207.30, 212.30, gz(rect(28.0, 30.4, 207.3, 212.3)), 6.6, 9.2, "u"))

# ---- south wing ------------------------------------------------------------------------------------
w = WING
built.append(gable("M_Wing", w["u0"], w["u1"], w["v0"], w["v1"], gz(rect(w["u0"], w["u1"], w["v0"], w["v1"])),
                   w["eave"], w["ridge"], "v", rc=WING_UC))
built.append(gable("M_WingGableS", w["u0"], w["u1"], w["v0"], w["v0"] + 0.8, w["eave"] - 1.0, 14.5, 19.0, "v",
                   rc=WING_UC, roof_mat="MAT_Limestone"))
for nm, pu in (("SW", 11.55), ("SE", 26.40)):
    built.append(cyl(f"M_WingPinn_{nm}", pu, 157.10, 0.80, 8, w["eave"] - 0.5, 18.0, rot=math.pi / 8))
    built.append(cone(f"M_WingPinnCap_{nm}", pu, 157.10, 0.85, 8, 18.0, 19.5, rot=math.pi / 8))

# link between the wing's north gable and the main block
LV0, LV1 = w["v1"] - 0.3, m["v0"] + 0.1
built.append(box("M_Link", 15.60, 19.90, LV0, LV1, gz(rect(15.6, 19.9, LV0, LV1)), 17.15))
built.append(box("M_LinkE", 19.90, 21.50, LV0, LV1, gz(rect(19.9, 21.5, LV0, LV1)), 15.5))


def shed(z_a, z_b, v_a, v_b):
    return lambda u, v: z_a + (z_b - z_a) * (v - v_a) / (v_b - v_a)


built.append(prism("M_LeanToW", rect(10.90, 15.60, LV0, 196.60), gz(rect(10.9, 15.6, LV0, 196.6)),
                   shed(12.3, 8.7, LV0, 196.6), "MAT_BrickRed", "MAT_Slate"))
built.append(prism("M_LeanToE", rect(21.50, 25.40, LV0, 196.60), gz(rect(21.5, 25.4, LV0, 196.6)),
                   shed(11.0, 8.7, LV0, 196.6), "MAT_BrickRed", "MAT_Slate"))

# stair turret on the wing's east side
SC_U, SC_V, SC_R = 32.30, 186.40, 2.60
built.append(gable("M_StairLink", 24.20, SC_U, 183.60, 189.20, gz(rect(27.6, 32.3, 183.6, 189.2)), 12.9, 16.1, "u",
                   rc=SC_V))
built.append(cyl("M_StairTurret", SC_U, SC_V, SC_R, 16, gz(ngon(SC_U, SC_V, SC_R, 8)), 12.9))
built.append(cone("M_StairCap", SC_U, SC_V, 2.75, 16, 12.9, 20.4))
built.append(prism("M_StairVest", rect(w["u1"] - 0.3, 32.60, 189.20, 192.80), gz(rect(27.6, 32.6, 189.2, 192.8)),
                   shed(11.6, 7.3, 189.2, 192.8), "MAT_BrickRed", "MAT_Slate"))

# SE annex (OSM building:part way/1010489886)
built.append(box("M_AnnexSE", w["u1"] - 0.3, 31.50, 159.90, 165.30, gz(rect(27.6, 31.5, 159.9, 165.3)), 3.2,
                 roof_mat="MAT_Limestone"))
built.append(box("M_AnnexSE_Low", w["u1"] - 0.3, 31.50, 157.80, 159.90, gz(rect(27.6, 31.5, 157.8, 159.9)), 1.7,
                 roof_mat="MAT_Limestone"))

tris = 0
for ob in built:
    t_ = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    tris += t_
    zs = [v.co.z for v in ob.data.vertices]
    print("  %-18s z %6.2f .. %6.2f  tris %d" % (ob.name, min(zs), max(zs), t_))
print("massing objects", len(built), "triangles", tris)
bpy.ops.wm.save_mainfile()

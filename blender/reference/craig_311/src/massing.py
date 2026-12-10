# 311 S. Craig St. (CMU map code CA, leased) massing for CMU Sim: OSM way/44156182 (building=university, 602 m2).
# A plain four-storey cream-painted masonry box behind the Craig Center row (craig_center hero, way/543159680), its
# south face on Filmore St (Street View "4612 Filmore St"), its east face on the Zebina Way parking lot.
# Re-runnable; rebuilds CRAIG_311 > CRAIG_311_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/craig_311.blend \
#       --python blender/reference/craig_311/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in ref.json with src/ana.py / src/edges.py
# (edge extremes per slice, z percentiles in a box, ASCII height maps); see NOTES.md.
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = the S Craig St grid shared with craig_center, rotated +5.05 deg (CCW) from world:
#       u = x cos + y sin, v = -x sin + y cos;  x = u cos - v sin, y = u sin + v cos.
#       u runs east (away from Craig St), v north (toward Winthrop St). OSM edges are within 0.1 deg of it.
import json
import math
import os

import bpy
import bmesh

ROOT = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), ".."))
SLUG, TOP, COLL = "craig_311", "CRAIG_311", "CRAIG_311_MASSING"

TH = 5.05
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))


def G(u, v):
    """grid G -> world xy"""
    return (u * _c - v * _s, u * _s + v * _c)


# ---------------- measured lines and levels (grid G, z in the Z frame) ----------------
# Ground (DEM): falls from 5.6 along the W (Craig Center) side and 5.0-5.5 on Filmore St (S) to 3.6 at the NE
# corner (Zebina Way lot). Roof 17.62 -> 12.0 m above Filmore St, 14.0 m above the NE corner.
#
# Main block: W u -241.05 (roof-edge umin -240.97 .. -241.02 per 2 m slice; craig_center's massing stops at
#   u -241.15, so the shared wall is not doubled), E u -222.05 (wall-face umax -221.98 .. -222.24, roof edge
#   -221.9 .. -222.1), S v 60.85 (wall-face p50 60.93 .. 61.34, roof-edge vmin 60.73 .. 60.82; OSM 61.5 is 0.6 m short),
#   N v 96.05 (wall-face p50 95.89 .. 96.07, roof-edge vmax 96.06 .. 96.22; OSM 95.1 is 1 m short).
#   OSM's 0.5 m kink in the W edge at v 75.56 is not in the lidar (roof edge -240.9 .. -241.0 all along).
MAIN = (-241.05, -222.05, 60.85, 96.05)
#   Flat roof inside the parapet p50 17.62 (p5 17.51, p95 17.70; n 7743), parapet ring top p50 18.15 (18.13-18.20),
#   one 0.5 m cell wide in the 0.5 m map: modelled 0.30 m thick.
ROOF, PARAPET, PAR_T = 17.62, 18.15, 0.30
#   Two rooftop air handlers side by side (Google 3D: two grey boxes with fan grilles, mid-roof):
#   u -236.6 .. -232.5 (top p50 19.70) and u -231.2 .. -226.7 (top p50 19.62), both v 78.2 .. 80.7
#   (a lower 19.1-19.3 link in the u -232.0 .. -231.2 gap: ducts, not modelled).
UNITS = [(-236.6, -232.5, 78.2, 80.7, 19.70), (-231.2, -226.7, 78.2, 80.7, 19.62)]
#   A raised block on the W side of the roof at parapet height (18.16 p50, n 101): u -240.75 .. -237.6, v 73.5 .. 75.9
#   (roof hatch / stair bulkhead curb; Google 3D too soft to tell).
CURB = (-240.75, -237.6, 73.5, 75.9, 18.15)
#
# (facades pass) Corner loggias. Street View Nov 2024 (Filmore St) and Nov 2020 (Zebina Way lot): at each corner a
# stack of three open bays, one per storey above the block plinth, open on BOTH faces at the corner (Craig Center's
# brick, the red-brick house and the sky show through them) with a slim pier at the very corner, the floor bands
# solid between them. The lidar cannot see into them (the roof over them is unchanged), but a closed box would hide
# them, so M_Main is cut: CW x CW square at each corner minus the PIER x PIER corner pier, storeys F_LV .. + VOID_H.
# NW: open to the N only (the W side backs onto Craig Center's strip / party side; assumed, not seen).
F_LV, VOID_H = (6.90, 10.35, 13.80), 2.70    # floor lines and storey band height (kept for reference)
# (export pass, review defect 2) Street View: the openings sit inside the window band, ~1.95 m tall: sill 0.15 m above the
# window sills, head 0.25 m below the window heads -> fz + 0.35 .. fz + 2.30; corner pier ~0.6 m, opening ~1.9 m wide.
L_SILL, L_HEAD = 0.35, 2.30                  # opening sill / head above each floor line
CW, PIER = 2.50, 0.60
#   corner: (u corner, v corner, inward du, inward dv, open sides) ; sides: "u" = the u-constant face (W/E) is open,
#   "v" = the v-constant face (S/N) is open
VOIDS = {"SW": (MAIN[0], MAIN[2], 1, 1, "uv"), "SE": (MAIN[1], MAIN[2], -1, 1, "uv"),
         "NE": (MAIN[1], MAIN[3], -1, -1, "uv"), "NW": (MAIN[0], MAIN[3], 1, -1, "v")}


def void_boxes(key, z0, z1, e=0.15):
    """cutter boxes (u0, u1, v0, v1, z0, z1) of one corner void, overlapping, extended e past the open faces."""
    uc, vc, su, sv, op = VOIDS[key]

    def gb(a0, a1, b0, b1):
        us = sorted((uc + su * a0, uc + su * a1))
        vs = sorted((vc + sv * b0, vc + sv * b1))
        return (us[0], us[1], vs[0], vs[1], z0, z1)
    out = []
    a_lo = -e if "u" in op else PIER      # along u inward (a), along v inward (b)
    b_lo = -e if "v" in op else PIER
    out.append(gb(PIER, CW, b_lo, CW))
    if "u" in op:
        out.append(gb(a_lo, PIER + 0.05, PIER, CW))
    return out
#
# Not modelled: Craig Center (craig_center hero, u < -241.15), the red-brick house E of the S end (way/543159691,
#   u -218.6 .. -211.8), the small buildings N (way/543159678/9) and the rear-yard tree SW (u -243 .. -241, v 62-71).

# =====================================================================================================
ref = json.load(open(os.path.join(ROOT, "blender", "reference", SLUG, "ref.json")))
Z_BASE = ref["ground"]["min"] - 1.0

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
    "MAT_PaintedMasonry": ((0.82, 0.78, 0.70, 1), 0.85, 0.0),  # warm cream paint, 2024 panos (shared name; colour per hero)
    "MAT_RoofMembrane": ((0.82, 0.82, 0.80, 1), 0.85, 0.0),    # light flat roof (shared name)
    "MAT_MetalPanel": ((0.70, 0.71, 0.72, 1), 0.4, 0.6),       # rooftop units (shared name)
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


def box(name, u0, u1, v0, v1, z0, z1, wall, roof):
    """closed box in grid G; sides + bottom take `wall`, the top `roof`."""
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    verts = [(*G(u, v), z0) for u, v in ring] + [(*G(u, v), z1) for u, v in ring]
    faces = [[3, 2, 1, 0], [4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)]
    return add_mesh(name, verts, faces, [wall, roof], [0, 1, 0, 0, 0, 0])


u0, u1, v0, v1 = MAIN
# main block up to the roof deck
main = box("M_Main", u0, u1, v0, v1, Z_BASE, ROOF, "MAT_PaintedMasonry", "MAT_RoofMembrane")
# cut the corner loggias (one EXACT boolean per cutter box; the cutters are temporary and removed again)
cutters = []
for key in VOIDS:
    for fz in F_LV:
        for k, b in enumerate(void_boxes(key, fz + L_SILL, fz + L_HEAD)):
            ring = [(b[0], b[2]), (b[1], b[2]), (b[1], b[3]), (b[0], b[3])]
            vs = [(*G(u, v), b[4]) for u, v in ring] + [(*G(u, v), b[5]) for u, v in ring]
            fs = [[3, 2, 1, 0], [4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)]
            cme = bpy.data.meshes.new(f"_cut_{key}_{fz}_{k}")
            cme.from_pydata(vs, [], fs)
            cme.materials.append(bpy.data.materials["MAT_PaintedMasonry"])
            cob = bpy.data.objects.new(cme.name, cme)
            bpy.context.scene.collection.objects.link(cob)
            cutters.append(cob)
            md = main.modifiers.new(cme.name, "BOOLEAN")
            md.operation, md.object = "DIFFERENCE", cob
            md.solver = "EXACT"
            md.material_mode = "TRANSFER"
dg_ = bpy.context.evaluated_depsgraph_get()
new_me = bpy.data.meshes.new_from_object(main.evaluated_get(dg_))
old_me = main.data
main.modifiers.clear()
main.data = new_me
bpy.data.meshes.remove(old_me)
new_me.name = "M_Main"
for cob in cutters:
    cme = cob.data
    bpy.data.objects.remove(cob, do_unlink=True)
    bpy.data.meshes.remove(cme)
bm_ = bmesh.new()
bm_.from_mesh(new_me)
bmesh.ops.dissolve_limit(bm_, angle_limit=0.0005, verts=bm_.verts, edges=bm_.edges, delimit={"MATERIAL"})
bmesh.ops.dissolve_degenerate(bm_, dist=1e-4, edges=bm_.edges)   # review defect 6: zero-area faces from the booleans
bmesh.ops.triangulate(bm_, faces=[f for f in bm_.faces if len(f.verts) > 4])
bm_.to_mesh(new_me)
bm_.free()
# parapet ring as four closed boxes sitting on the deck (S and N full width, W and E between them)
t = PAR_T
box("M_ParapetS", u0, u1, v0, v0 + t, ROOF, PARAPET, "MAT_PaintedMasonry", "MAT_PaintedMasonry")
box("M_ParapetN", u0, u1, v1 - t, v1, ROOF, PARAPET, "MAT_PaintedMasonry", "MAT_PaintedMasonry")
box("M_ParapetW", u0, u0 + t, v0 + t, v1 - t, ROOF, PARAPET, "MAT_PaintedMasonry", "MAT_PaintedMasonry")
box("M_ParapetE", u1 - t, u1, v0 + t, v1 - t, ROOF, PARAPET, "MAT_PaintedMasonry", "MAT_PaintedMasonry")
for k, a in enumerate(UNITS):
    box(f"M_RoofUnit{k}", a[0], a[1], a[2], a[3], ROOF, a[4], "MAT_MetalPanel", "MAT_MetalPanel")
a = CURB
box("M_RoofCurb", a[0], a[1], a[2], a[3], ROOF, a[4], "MAT_PaintedMasonry", "MAT_RoofMembrane")

tris = 0
for o in coll.objects:
    tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
for b in built:
    print("built", b)
print("Z_BASE", round(Z_BASE, 2), "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": os.path.join(ROOT, "blender", "reference", SLUG, "ref.json"), "MODEL_COLLECTION": TOP,
         "__name__": "__v__"}
    exec(open(os.path.join(ROOT, "blender", "scripts", "verify_against_lidar.py")).read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()

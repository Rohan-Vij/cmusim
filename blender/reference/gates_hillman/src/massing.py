"""Build GATES_HILLMAN > GATES_HILLMAN_MASSING from massing_spec.json (written by extract.py). Re-runnable.

    "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/gates_hillman.blend \
        --python blender/reference/gates_hillman/src/massing.py [-- --verify]

Every prism: outer ring + holes (lightwell), side walls, cap tessellated with mathutils (holes respected),
flat top or a fitted plane (Hillman skylight monitor). Tiers run from below grade to their roof; roof elements
sit on their host roof (base 5 cm below it).
"""
import json
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SRC = ROOT + "/blender/reference/gates_hillman/src"
sys.path.insert(0, SRC)
import p4  # noqa: E402  (pass-4 overrides: lightwell hole, clean rooftop boxes, podium, SW ramp, north low roof)

spec = p4.load_spec()
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

parent = bpy.data.collections["GATES_HILLMAN"]
coll = bpy.data.collections.get("GATES_HILLMAN_MASSING")
if coll is None:
    coll = bpy.data.collections.new("GATES_HILLMAN_MASSING")
    parent.children.link(coll)
for nm in ("FAC_orig_M_Gates_Main", "FAC_orig_M_Gates_SWWing"):   # facades.py snapshots; stale once massing changes
    if nm in bpy.data.meshes:
        bpy.data.meshes.remove(bpy.data.meshes[nm])
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)

# Gates/Hillman: black diamond zinc shingles, silver zinc window surrounds, curtain wall in the connector
MATS = {
    "MAT_ZincDark": ((0.17, 0.175, 0.18, 1), 0.55, 0.6),   # mid charcoal in the sunlit panos (review: 0.11 read black)
    "MAT_Concrete": ((0.62, 0.61, 0.58, 1), 0.8, 0.0),
    "MAT_GlassCurtain": ((0.34, 0.44, 0.48, 1), 0.05, 0.3),
    "MAT_ZincSilver": ((0.62, 0.63, 0.63, 1), 0.4, 0.8),
    "MAT_Glass": ((0.20, 0.27, 0.30, 1), 0.08, 0.3),
    "MAT_RoofMembrane": ((0.80, 0.79, 0.76, 1), 0.85, 0.0),
    "MAT_MetalPanel": ((0.70, 0.71, 0.71, 1), 0.45, 0.5),
}
for n, (col, rough, metal) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal


def signed_area(r):
    return 0.5 * sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))


def prism(name, rings, z0, ztop, wall, roof, plane=None, parts=None):
    """rings[0] outer (CCW), rings[1:] holes (CW). ztop flat or plane=[a,bx,cy] (clamped to >= z0+0.3).
    parts: optional list of (rings, z0, ztop, plane) merged into the same object (one roof-element blob)."""
    bm = bmesh.new()
    for pr in (parts or [(rings, z0, ztop, plane)]):
        add_prism(bm, *pr)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bpy.data.materials[wall])
    if roof != wall:
        me.materials.append(bpy.data.materials[roof])
    else:
        for p in me.polygons:
            p.material_index = 0
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def add_prism(bm, rings, z0, ztop, plane=None):
    rings = [list(r) for r in rings]
    if signed_area(rings[0]) < 0:
        rings[0].reverse()
    for h in rings[1:]:
        if signed_area(h) > 0:
            h.reverse()
    topz = (lambda x, y: max(plane[0] + plane[1] * x + plane[2] * y, z0 + 0.3)) if plane else (lambda x, y: ztop)
    bots, tops = [], []
    for r in rings:
        bots.append([bm.verts.new((x, y, z0)) for x, y in r])
        tops.append([bm.verts.new((x, y, topz(x, y))) for x, y in r])
    for b, t in zip(bots, tops):
        n = len(b)
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((b[i], b[j], t[j], t[i]))
            f.material_index = 0
    flat_t = [v for t in tops for v in t]
    flat_b = [v for b in bots for v in b]
    tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in r] for r in rings])
    for a, b_, c in tris:
        for verts, top in ((flat_t, True), (flat_b, False)):
            tri = (verts[a], verts[b_], verts[c])
            nrm = (tri[1].co - tri[0].co).cross(tri[2].co - tri[0].co)
            if (nrm.z < 0) == top:
                tri = tri[::-1]
            try:
                f = bm.faces.new(tri)
                f.material_index = 1 if top else 0
            except ValueError:
                pass


built = []
for t in spec["tiers"]:
    roof = {"MAT_Glass": "MAT_MetalPanel", "MAT_GlassCurtain": "MAT_MetalPanel", "MAT_Concrete": "MAT_Concrete"}.get(
        t["mat"], "MAT_RoofMembrane")
    ob = prism(t["name"], t["rings"], t["bottom"], t["top"], t["mat"], roof, plane=t.get("plane"))
    ob["src"] = t["src"]
    built.append(ob)
groups = {}
for r in spec["roof"]:
    groups.setdefault(r.get("group", r["name"]), []).append(r)
for gname, rs in groups.items():
    wall = "MAT_MetalPanel"   # rooftop penthouses / raised roof bands: light metal panel (refine in the facade pass)
    ob = prism(gname, None, None, None, wall, "MAT_RoofMembrane",
               parts=[(r["rings"], r["base"], r["top"], r.get("plane")) for r in rs])
    ob["top_median"] = sorted(r["top"] for r in rs)[len(rs) // 2]
    built.append(ob)

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
print(f"GATES_HILLMAN_MASSING: {len(built)} objects, {tris} tris")
bpy.ops.wm.save_mainfile()

if "--verify" in argv:
    g = {"REF_JSON": ROOT + "/blender/reference/gates_hillman/ref.json", "MODEL_COLLECTION": "GATES_HILLMAN",
         "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    res = g["result"]
    print("VERIFY", json.dumps(res))
    json.dump(res, open(SRC + "/verify_last.json", "w"), indent=1)

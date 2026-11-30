"""Build a REF collection in Blender from blender/reference/<slug>/ref.json.

Run inside Blender (e.g. via the MCP execute tool):
    REF_JSON = r"C:/.../blender/reference/tepper/ref.json"
    exec(open(r"C:/.../blender/scripts/import_reference.py").read())

Creates (all in the shared local frame, metres; Blender X = east, Y = north, Z = elev - elevOffset):
  REF_footprint  OSM outline as an edge loop at ground-min height
  REF_lidar      lidar returns as a vertex-only mesh, attribute "hag" (z - ground min)
  REF_dsm        1 m max-surface grid (wireframe-ish reference surface)
  REF_terrain    1 m bare-earth patch
  REF_neighbors  context prisms of neighbouring procedural buildings
The REF collection is excluded from glTF export by the export script.
"""
import json

import bpy

ref = json.load(open(REF_JSON))  # noqa: F821  (REF_JSON injected by caller)

scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.unit_settings.length_unit = "METERS"

col = bpy.data.collections.get("REF") or bpy.data.collections.new("REF")
if col.name not in scene.collection.children:
    scene.collection.children.link(col)
for o in list(col.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def add_obj(name, mesh):
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.hide_select = True
    return obj


g0 = ref["ground"]["min"]

# footprint loops
verts, edges = [], []
for ring in ref["footprint"] + [h for hs in ref["footprintHoles"] for h in hs]:
    base = len(verts)
    verts += [(x, y, g0) for x, y in ring]
    edges += [(base + k, base + (k + 1) % len(ring)) for k in range(len(ring))]
m = bpy.data.meshes.new("REF_footprint")
m.from_pydata(verts, edges, [])
add_obj("REF_footprint", m)

# lidar points
p = ref["points"]
pts = [(p[k], p[k + 1], p[k + 2]) for k in range(0, len(p), 3)]
m = bpy.data.meshes.new("REF_lidar")
m.from_pydata(pts, [], [])
attr = m.attributes.new("hag", "FLOAT", "POINT")
attr.data.foreach_set("value", [z - g0 for _, _, z in pts])
add_obj("REF_lidar", m)


def grid(name, g):
    if not g:
        return None
    nx, ny, c = g["nx"], g["ny"], g["cell"]
    z = g["z"]
    vs = [(g["x0"] + i * c, g["y0"] + j * c, z[j * nx + i]) for j in range(ny) for i in range(nx)]
    fs = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
          for j in range(ny - 1) for i in range(nx - 1)]
    mm = bpy.data.meshes.new(name)
    mm.from_pydata(vs, [], fs)
    return add_obj(name, mm)


dsm = grid("REF_dsm", ref.get("dsm"))
if dsm:
    dsm.display_type = "WIRE"
grid("REF_terrain", ref["dem"])

# neighbours as simple prisms
vs, fs = [], []
for n in ref["neighbors"]:
    ring = n["outer"]
    k = len(ring)
    b0 = len(vs)
    vs += [(x, y, n["bottom"]) for x, y in ring] + [(x, y, n["top"]) for x, y in ring]
    fs.append(tuple(b0 + k + i for i in range(k)))
    fs += [(b0 + i, b0 + (i + 1) % k, b0 + k + (i + 1) % k, b0 + k + i) for i in range(k)]
m = bpy.data.meshes.new("REF_neighbors")
m.from_pydata(vs, [], fs)
nb = add_obj("REF_neighbors", m)
nb.display_type = "WIRE"

result = {
    "collection": col.name,
    "objects": [o.name for o in col.objects],
    "pointCount": len(pts),
    "groundMin": g0,
    "footprintArea": ref["footprintArea"],
}

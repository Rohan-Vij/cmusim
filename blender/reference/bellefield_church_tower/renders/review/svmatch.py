"""Matched Street View cameras (pano position, heading, pitch, horizontal fov), 1536x639. Read-only."""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/bellefield_church_tower/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1); j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects: o.hide_render = o.name != "REF_terrain"
bpy.ops.import_scene.gltf(filepath=ROOT + "/public/models/bellefield_towers.glb")
for o in bpy.data.objects:
    if o.name.startswith(("COLLIDER_", "SHADOW_")) and "BELLEFIELD_TOWERS" in o.name: o.hide_render = True
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam); scene.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 24; cam.data.clip_start = 0.05
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True
scene.render.resolution_x, scene.render.resolution_y = 1536, 639; scene.render.resolution_percentage = 100
for name, x, y, hdg, pitch, fov in [("sv_sw_match", -549.84, 187.43, 30, 25, 60), ("sv_portal_match", -534.50, 169.22, 346.63, 24.54, 61.9)]:
    e = mathutils.Vector((x, y, gz(x, y) + 2.5))
    h, p = math.radians(hdg), math.radians(pitch)
    dvec = mathutils.Vector((math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), math.sin(p)))
    cam.location = e; cam.rotation_euler = dvec.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 12 / math.tan(math.radians(fov) / 2)
    scene.render.filepath = f"{OUT}/{name}.png"; bpy.ops.render.render(write_still=True); print("rendered", name)

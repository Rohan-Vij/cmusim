"""Independent review: model views matched to Street View panos (read-only, never saves).
blender -b blender/greek_house_27630030.blend --python <this> -- <outdir> name:x:y:world_heading:pitch:hfov [...]"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/greek_house_27630030/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
sc = bpy.context.scene
for o in bpy.data.collections["REF"].objects: o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMM", bpy.data.cameras.new("CAMM")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_end = 3000; cam.data.sensor_fit = "HORIZONTAL"
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1536, 639, 100
for spec in argv[1:]:
    n, x, y, h, p, fov = spec.split(":"); x, y, h, p, fov = map(float, (x, y, h, p, fov))
    z = gz(x, y) + 2.5
    dx, dy = math.sin(math.radians(h)) * math.cos(math.radians(p)), math.cos(math.radians(h)) * math.cos(math.radians(p))
    dz = math.sin(math.radians(p))
    cam.location = (x, y, z)
    cam.rotation_euler = mathutils.Vector((dx, dy, dz)).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle = math.radians(fov)
    sc.render.filepath = f"{OUT}/{n}.png"; bpy.ops.render.render(write_still=True); print("rendered", n)

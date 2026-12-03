"""Render the model from the two Street View pano spots with the browser's view (vertical fov 90, 1536x695), for
side-by-side checks against Street View (viewed only, nothing saved). Read-only: never saves the .blend.
    blender -b blender/delta_tau_delta_house.blend --python .../renders/review/pano.py -- <outdir>   (inside the render lock)
Env NB=1 also links McGill House / Margaret Morrison Apts / Boss House from their .blend files."""
import bpy, math, json, sys, os, mathutils
OUT = sys.argv[sys.argv.index("--") + 1]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
d = json.load(open(ROOT + "/blender/reference/delta_tau_delta_house/ref.json"))["dem"]
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects: o.hide_render = o.name != "REF_terrain"
if os.environ.get("NB"):
    for slug in ("mcgill_house", "margaret_morrison_apts", "boss_house"):
        with bpy.data.libraries.load(f"{ROOT}/blender/{slug}.blend", link=True) as (src, dst): dst.collections = [slug.upper()]
        for c in dst.collections:
            if c: scene.collection.children.link(c)
cam = bpy.data.objects.new("CAMP", bpy.data.cameras.new("CAMP")); scene.collection.objects.link(cam); scene.camera = cam
cam.data.sensor_fit = "VERTICAL"; cam.data.angle_y = math.radians(90); cam.data.clip_end = 3000
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1536, 695, 100
for name, x, y, hdg, pitch in (("pano_A", 549.51, -327.82, 152, 10), ("pano_B", 540.54, -332.69, 125, 5)):
    z = gz(x, y) + 2.5
    h, p = math.radians(hdg), math.radians(pitch)
    dirv = mathutils.Vector((math.sin(h) * math.cos(p), math.cos(h) * math.cos(p), math.sin(p)))
    cam.location = (x, y, z)
    cam.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = f"{OUT}/{name}.png"
    bpy.ops.render.render(write_still=True); print("rendered", name)

"""Review renders for hillman_library (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire hillman_library
    blender -b blender/hillman_library.blend --python blender/reference/hillman_library/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release hillman_library
Plan frame (u, v) from NOTES.md (TH 18.95 deg, no offset). Eye-level headings are in the plan frame
(0 = +v NNW toward Forbes, 90 = +u ENE toward Schenley Dr); world heading = plan heading - 18.95.
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(18.95); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/hillman_library/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; cam.data.clip_start = 0.1; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(-775.0, -18.0)
V = {}
V["top"] = ((cx, cy + 0.01, 230), (cx, cy, 0), 35, (1200, 1100))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 120 * math.sin(math.radians(h + 180)), cy + 120 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 95), (cx, cy, 10), 30, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6, z=None):
    x, y = W(u, v); ze = (gz(x, y) if z is None else z) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("forbes_front", -785.0, 38.0, 180, 12, 16)       # across Forbes, head-on to the block
eyelvl("forbes_ne", -712.0, 32.0, 228, 10, 18)          # Forbes / Schenley Dr / Bigelow corner
eyelvl("forbes_nw", -840.0, 30.0, 135, 9, 18)           # west end of the Forbes frontage
eyelvl("plaza_main", -712.0, 1.0, 270, 8, 18)           # Schenley Plaza: main entrance square-on
eyelvl("plaza_se", -710.0, -35.0, 300, 9, 18)           # east terrace, arcade, SE corner
eyelvl("main_close", -722.0, -1.0, 278, 6, 20)          # walking up to the main doors
eyelvl("ne_close", -738.0, 27.0, 168, 8, 20)            # NE corner doors from the Forbes sidewalk
eyelvl("ramp_foot", -834.0, 23.0, 105, 5, 18)           # Forbes sidewalk at the ramp foot
eyelvl("ramp_up", -819.0, 16.6, 90, 3, 18, z=4.2)       # on the ramp, looking up it
eyelvl("terrace_doors", -790.0, 16.0, 150, 8, 16, z=5.55)  # north terrace: Forbes terrace doors
eyelvl("west", -850.0, -20.0, 90, 12, 18)               # west face, stair tower
eyelvl("south", -790.0, -80.0, 0, 12, 18)               # south (Posvar side)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)

"""Review renders for heinz_memorial_chapel (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire heinz_memorial_chapel
    blender -b blender/heinz_memorial_chapel.blend --python blender/reference/heinz_memorial_chapel/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release heinz_memorial_chapel
Plan frame (u, v): TH 43.26 deg, u NE along the nave, v NW. Eye-level headings in the plan frame (0 = +v, 90 = +u).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(43.26); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/heinz_memorial_chapel/ref.json"))["dem"]
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(-373.5, 390.9)
V = {}
V["top"] = ((cx, cy + 0.01, 160), (cx, cy, 20), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 95 * math.sin(math.radians(h + 180)), cy + 95 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 75), (cx, cy, 30), 30, (1280, 960))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6, size=(1280, 900)):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, size)
eyelvl("west_lawn", -450.0, 390.95, 90, 22, 26, size=(900, 1280))   # west front from the Cathedral lawn, flèche in frame
eyelvl("west_porch", -410.0, 389.0, 90, 12, 20)                  # porch, steps, doors
eyelvl("porch_close", -401.5, 390.95, 90, 8, 16)                 # steps and doors close-up
eyelvl("south", -373.8, 340.0, 0, 24, 24, size=(900, 1280))      # south transept (parterre side)
eyelvl("south_obl", -405.0, 355.0, 40, 16, 22)                   # SW: west front + south side
eyelvl("north", -373.8, 440.0, 180, 22, 24, size=(900, 1280))    # north transept from Fifth Ave
eyelvl("north_acc", -366.2, 418.0, 180, 8, 18)                   # accessible entrance (sacristy N face)
eyelvl("north_acc_close", -366.2, 411.0, 180, 4, 18)
eyelvl("east", -320.0, 390.9, 270, 18, 24)                       # chancel apse
eyelvl("ne", -335.0, 425.0, 228, 16, 22)                         # NE: apse + sacristy
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)

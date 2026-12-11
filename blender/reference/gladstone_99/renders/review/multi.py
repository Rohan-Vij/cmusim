"""Review renders for gladstone_99 (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire gladstone_99
    blender -b blender/gladstone_99.blend --python blender/reference/gladstone_99/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release gladstone_99
Plan coordinates (u, v) are grid G (NOTES.md: origin (654.745, -379.095), +28.87 deg; +u NE along Gladstone Rd, +v NW
away from the street). Eye-level headings are in grid G (0 = +v, toward the rear; 90 = +u, NE).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(28.87); C, S = math.cos(TH), math.sin(TH); OX, OY = 654.745, -379.095
d = json.load(open(ROOT + "/blender/reference/gladstone_99/ref.json"))["dem"]
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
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
cx, cy = W(7.0, 4.0)
V = {}
V["top"] = ((cx, cy + 0.01, 70), (cx, cy, 30), 35, (1200, 900))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 38 * math.sin(math.radians(h + 180)), cy + 38 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 70), (cx, cy, 38), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("front", 7.0, -11.0, 0, 2, 18)          # Gladstone Rd, SE front square on (SV 2011 head-on)
eyelvl("front_sw", -9.0, -9.0, 45, 3, 18)      # road bend: front + SW end + chimney
eyelvl("front_ne", 22.0, -8.0, 305, 3, 18)     # NE: corner window, NE end (SV 2019)
eyelvl("door", 8.4, -5.5, 0, 12, 20)           # entry close: stoop, hood, "99"
eyelvl("sw_end", -11.0, 3.0, 90, 8, 18)        # SW end square on
eyelvl("ne_end", 23.0, 3.0, 270, 8, 18)        # NE end square on
eyelvl("rear", 7.0, 18.0, 180, 10, 18)         # rear (walk-out), from the slope
eyelvl("rear_w", -7.0, 15.0, 135, 10, 18)      # rear from the W: wing, flat porch roof
eyelvl("rear_ne", 20.0, 14.0, 225, 10, 18)     # rear from the NE: porch addition
eyelvl("annex", 19.4, 31.0, 180, 5, 20)        # annex from the downhill side
eyelvl("annex_up", 19.4, 12.0, 0, -15, 20)     # annex from the house side
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)

"""Review renders for boss_house (read-only: never saves the .blend). Adapted from the Henderson House review.

    node scripts/render-lock.mjs acquire boss_house
    blender -b blender/boss_house.blend --python blender/reference/boss_house/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release boss_house
Plan coordinates (u, v) are grid G (+29.4 deg, NOTES.md). Eye-level headings are in grid G (0 = +v NNW along the bar, 90 = +u ENE, the courtyard side).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(29.4); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/boss_house/ref.json"))["dem"]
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
CU, CV = 271.9, -586.9
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy + 0.01, 110), (cx, cy, 20), 35, (1200, 800))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 70 * math.sin(math.radians(h + 180)), cy + 70 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 70), (cx, cy, 28), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("n_street", 271.9, -553.0, 180, 12, 18)   # Margaret Morrison St, N gable square on
eyelvl("n_close", 268.0, -562.0, 165, 16, 18)    # N gable close: stone storey, rows, vent
eyelvl("nw", 255.0, -560.0, 140, 10, 18)         # NW: N gable + W face (pano B direction)
eyelvl("w_mid", 252.0, -587.0, 90, 10, 18)       # W face square on: chimney breast
eyelvl("sw", 256.0, -612.0, 40, 10, 18)          # SW corner, S gable
eyelvl("s_gap", 272.0, -606.6, 0, 30, 16)        # in the S gap, looking up the S gable
eyelvl("se", 290.0, -612.0, 315, 10, 18)         # SE corner, courtyard
eyelvl("e_court", 293.0, -587.0, 270, 10, 18)    # E face from the courtyard: stair hall arch + door
eyelvl("e_door", 284.0, -589.0, 270, 6, 18)      # E door close
eyelvl("ne", 289.0, -560.0, 220, 10, 18)         # NE corner
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)

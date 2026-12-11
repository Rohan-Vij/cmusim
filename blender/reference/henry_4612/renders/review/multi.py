"""Review renders for henry_4612 (read-only: never saves the .blend). Adapted from the Boss House review.

    node scripts/render-lock.mjs acquire henry_4612
    blender -b blender/henry_4612.blend --python blender/reference/henry_4612/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release henry_4612
Plan coordinates (u, v) are grid G (NOTES.md: origin (-245.064, 131.335), +4.96 deg). Eye-level headings are in grid G
(0 = +v, Henry St / N; 90 = +u, Zebina Way / E).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(4.96); C, S = math.cos(TH), math.sin(TH); OX, OY = -245.064, 131.335
d = json.load(open(ROOT + "/blender/reference/henry_4612/ref.json"))["dem"]
def W(u, v): return (OX + u * C - v * S, OY + u * S + v * C)
def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return d["z"][j * d["nx"] + i]
scene = bpy.context.scene
for o in bpy.data.collections["REF"].objects:
    o.hide_render = o.name != "REF_terrain"
cam = bpy.data.objects.new("CAMX", bpy.data.cameras.new("CAMX")); scene.collection.objects.link(cam)
cam.data.clip_start = 0.05; cam.data.clip_end = 3000; scene.camera = cam
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_shadows = True; sh.show_cavity = True
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = "PNG"
cx, cy = W(4.6, 7.6)
V = {}
V["top"] = ((cx, cy + 0.01, 60), (cx, cy, 10), 35, (1000, 1000))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 30 * math.sin(math.radians(h + 180)), cy + 30 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 32), (cx, cy, 11), 35, (1280, 900))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1280, 720))
eyelvl("n_street", 5.4, 27.0, 180, 9, 18)     # across Henry St, front square on
eyelvl("n_close", 6.0, 19.5, 185, 14, 16)     # front from the sidewalk
eyelvl("entry", 8.5, 19.6, 180, 6, 28)        # entrance close: door, stoop, rails, awning frame
eyelvl("ne", 17.0, 22.0, 225, 10, 18)         # Henry St at Zebina Way: front + E gable (SV heading 225)
eyelvl("e_alley", 13.5, 7.0, 270, 12, 16)     # E gable square on from Zebina Way
eyelvl("se", 15.0, -7.0, 310, 10, 18)         # Zebina Way S of the house (SV 2020 heading 290/310)
eyelvl("s_rear", 5.0, -9.0, 0, 12, 18)        # back yard: rear wing S face
eyelvl("sw", -3.0, -7.0, 25, 12, 18)          # SW: porch, rear wing W
eyelvl("w_gap", -2.6, 18.0, 165, 14, 16)      # NW, along the W gable (side yard)
eyelvl("porch", -2.6, 9.0, 160, 20, 16)       # in the side yard: stair and porch
eyelvl("nw", -8.0, 25.0, 140, 10, 18)         # Henry St W (SV pano oNHb... heading 140)
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)

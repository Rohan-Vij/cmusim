"""Review renders for langley_hall (read-only: never saves the .blend).

    node scripts/render-lock.mjs acquire langley_hall
    blender -b blender/langley_hall.blend --python blender/reference/langley_hall/renders/review/multi.py -- <outdir> [view ...]
    node scripts/render-lock.mjs release langley_hall
Plan (u, v): TH 42.9 deg (NOTES.md), +u NE (Ruskin Ave), +v NW (Crawford). Eye-level headings in the plan frame (0 = +v, 90 = +u).
"""
import bpy, math, json, sys, mathutils
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; which = argv[1:]
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
TH = math.radians(42.9); C, S = math.cos(TH), math.sin(TH)
d = json.load(open(ROOT + "/blender/reference/langley_hall/ref.json"))["dem"]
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
CU, CV = -385.0, 603.0
cx, cy = W(CU, CV)
V = {}
V["top"] = ((cx, cy - 0.01, 220), (cx, cy, 0), 35, (1200, 1200))
for k in range(8):
    h = k * 45  # world heading the camera looks toward (0 = north)
    ex, ey = cx + 120 * math.sin(math.radians(h + 180)), cy + 120 * math.cos(math.radians(h + 180))
    V[f"obl{h:03d}"] = ((ex, ey, 90), (cx, cy, 18), 30, (1400, 1000))
def eyelvl(name, u, v, hdg, pitch, lens, dz=1.6):
    x, y = W(u, v); ze = gz(x, y) + dz
    du, dv = math.sin(math.radians(hdg)), math.cos(math.radians(hdg))
    tx, ty = W(u + 30 * du * math.cos(math.radians(pitch)), v + 30 * dv * math.cos(math.radians(pitch)))
    V[name] = ((x, y, ze), (tx, ty, ze + 30 * math.sin(math.radians(pitch))), lens, (1400, 900))
eyelvl("ne_front", -338.0, 612.0, 270, 18, 12)       # across Ruskin Ave, head-on
eyelvl("ne_south", -345.0, 570.0, 300, 16, 14)       # Ruskin Ave at the bridge, looking NW along the face
eyelvl("ne_north", -345.0, 650.0, 240, 16, 14)       # Ruskin Ave by Crawford, looking S
eyelvl("bridge", -348.0, 566.0, 270, 22, 16)         # the bridge head-on from Ruskin Ave
eyelvl("svc_drive", -371.0, 563.0, 0, 6, 14)         # under the bridge, toward the service door
eyelvl("court", -392.0, 648.0, 170, 10, 14)          # court N of wing A, toward the canopy entrance
eyelvl("canopy", -386.5, 641.0, 180, 6, 18)          # main entrance under the canopy
eyelvl("w_entrance", -426.0, 611.0, 90, 10, 16)      # Tennyson lawn, head-on to the W bump entrance
eyelvl("w_lawn", -440.0, 585.0, 50, 12, 12)          # Tennyson lawn from the SW
eyelvl("wingA_n", -404.0, 642.0, 180, 4, 18)         # wing A N side door
eyelvl("sw_bar", -405.0, 650.0, 120, 22, 12)         # SW face of the bar above wing B
V["roof"] = (W(-330.0, 540.0) + (75.0,), W(-375.0, 605.0) + (32.0,), 22, (1400, 900))
V["roofw"] = (W(-440.0, 660.0) + (60.0,), W(-385.0, 610.0) + (24.0,), 20, (1400, 900))
for n in (which or list(V)):
    eye, tgt, lens, (w, h) = V[n]
    cam.location = mathutils.Vector(eye)
    cam.rotation_euler = (mathutils.Vector(tgt) - mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.filepath = f"{OUT}/{n}.png"
    bpy.ops.render.render(write_still=True)
    print("rendered", n)
